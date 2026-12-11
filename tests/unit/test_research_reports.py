"""研究数据的真实字段回归。"""

from __future__ import annotations

import copy
import gzip
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from em.application import registry
from em.application.research import fetch_research_reports
from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
    _fetch_research_report_chunk,
    fetch_research_report_page,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.core.errors import IncompleteReportError, InvalidContentError
from em.domain.models import DataRecordPage
from em.domain.queries import StockProfitForecastQuery, StockResearchReportQuery

_FIXTURE = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures/eastmoney/research_reports_live.json"
    ).read_text(encoding="utf-8")
)
_PAGINATION_FIXTURE = json.loads(
    gzip.decompress(
        (
            Path(__file__).resolve().parents[1]
            / "fixtures/eastmoney/research_reports_pagination_probe.json.gz"
        ).read_bytes()
    )
)


class _StaticClient:
    def __init__(self, response: dict) -> None:
        self.response = response

    def get_text(self, *_args, **_kwargs):
        return json.dumps(self.response, ensure_ascii=False)


def test_profit_forecast_keeps_actual_and_estimate_years_eps_units_and_nulls() -> None:
    sample = _FIXTURE["profit_forecast"]
    request = replace(
        registry.stock_profit_forecast_request(StockProfitForecastQuery()), page_size=2
    )
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    first = chunk.items[0].as_dict()

    assert chunk.total == 2775
    assert (first["code"], first["name"], first["research_count"]) == (
        "600519",
        "贵州茅台",
        43,
    )
    assert (first["year_1"], first["year_mark_1"], first["eps_1"]) == (
        2025,
        "A",
        pytest.approx(65.851754826108),
    )
    assert (first["year_2"], first["year_mark_2"], first["eps_2"]) == (
        2026,
        "E",
        pytest.approx(66.897906976744),
    )
    assert first["neutral_rating_count"] is None
    assert first["industry"] == "白酒Ⅱ"


def test_research_report_maps_real_publish_date_forecast_and_pdf_identity() -> None:
    sample = _FIXTURE["research_report"]
    request = replace(
        registry.stock_research_report_request(StockResearchReportQuery()), page_size=2
    )

    class FixtureClient:
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            assert url == sample["request"]["url"]
            assert params == sample["request"]["params"]
            body = json.dumps(sample["response"], ensure_ascii=False)
            assert validator is None or validator(body)
            return body

    page = fetch_research_report_page(FixtureClient(), request)
    first = page.items[0].as_dict()

    assert page.total == 227
    assert first["sequence"] == 1
    assert (first["code"], first["name"]) == ("000001", "平安银行")
    assert first["publish_date"] == "2026-08-25"
    assert first["forecast_base_year"] == 2026
    assert first["eps_this_year"] == pytest.approx(2.15)
    assert first["pe_this_year"] == pytest.approx(5.17)
    assert first["pdf_url"] == ("https://pdf.dfcfw.com/pdf/H3_AP202608251828402313_1.pdf")
    assert request.identity_columns == ("infoCode",)


def test_research_report_rejects_missing_mapped_fields() -> None:
    sample = _FIXTURE["research_report"]
    response = json.loads(json.dumps(sample["response"]))
    del response["data"][0]["publishDate"]

    class FixtureClient:
        def get_text(self, *_args, **_kwargs):
            return json.dumps(response, ensure_ascii=False)

    request = replace(
        registry.stock_research_report_request(StockResearchReportQuery()), page_size=2
    )
    with pytest.raises(InvalidContentError, match="publishDate"):
        fetch_research_report_page(FixtureClient(), request)


def _research_response(page: int, rows: list[dict], *, hits: int = 3) -> dict:
    response = copy.deepcopy(_FIXTURE["research_report"]["response"])
    response["hits"] = hits
    response["TotalPage"] = (hits + 1) // 2
    response["pageNo"] = page
    response["size"] = len(rows)
    response["data"] = rows
    return response


def test_research_report_fetches_all_pages_preserving_order_and_global_sequence() -> None:
    sample_rows = _FIXTURE["research_report"]["response"]["data"]
    third = copy.deepcopy(sample_rows[0])
    third["infoCode"] = "AP202608151000000003"
    third["title"] = "第三条真实响应结构的分页回归记录"
    responses = {1: _research_response(1, sample_rows), 2: _research_response(2, [third])}
    calls: list[int] = []

    class FixtureClient:
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            page_number = int(params["pageNo"])
            calls.append(page_number)
            response = responses[page_number]
            body = json.dumps(response, ensure_ascii=False)
            assert validator is None or validator(body)
            return body

    request = replace(
        registry.stock_research_report_request(StockResearchReportQuery()), page_size=2
    )
    page = fetch_research_reports(FixtureClient(), request)

    assert calls == [1, 2]
    assert page.total == len(page.items) == 3
    assert [item.as_dict()["sequence"] for item in page.items] == [1, 2, 3]
    assert [item.as_dict()["title"] for item in page.items] == [
        row["title"] for row in [*sample_rows, third]
    ]


def test_research_report_rejects_cross_page_duplicate_and_keeps_partial() -> None:
    rows = _FIXTURE["research_report"]["response"]["data"]
    responses = {1: _research_response(1, rows), 2: _research_response(2, [copy.deepcopy(rows[0])])}

    class FixtureClient:
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            body = json.dumps(responses[int(params["pageNo"])], ensure_ascii=False)
            assert validator is None or validator(body)
            return body

    request = replace(
        registry.stock_research_report_request(StockResearchReportQuery()), page_size=2
    )
    with pytest.raises(IncompleteReportError, match="infoCode 重复") as error:
        fetch_research_reports(FixtureClient(), request)
    assert error.value.fetched == 2
    assert isinstance(error.value.partial, DataRecordPage)
    assert len(error.value.partial.items) == 2


def test_live_pagination_probe_replays_all_upstream_pages_and_hashes() -> None:
    """完整分页证据须与正式请求构造器和正式映射逐页相符。"""
    from em.domain.queries import StockProfitForecastQuery, StockResearchReportQuery

    evidence = _PAGINATION_FIXTURE
    profit_query = StockProfitForecastQuery(**evidence["profit_forecast"]["query"])
    profit_base = registry.stock_profit_forecast_request(profit_query)
    profit_request = replace(profit_base, page_size=evidence["profit_forecast"]["page_size"])
    profit_rows: list[dict] = []
    profit_ids: list[str] = []
    profit_page_lengths: list[int] = []
    for page_number, record in enumerate(evidence["profit_forecast"]["pages"], start=1):
        payload = json.dumps(record["response"], ensure_ascii=False, separators=(",", ":"))
        assert hashlib.sha256(payload.encode("utf-8")).hexdigest() == record["response_sha256"]
        request = replace(profit_request, page=page_number)
        assert record["request"] == {"url": request.url(), "params": request.params()}
        chunk = to_report_chunk(record["response"], request.mapper, request.identity_columns)
        assert chunk.total == evidence["profit_forecast"]["total"]
        assert chunk.pages == len(evidence["profit_forecast"]["pages"])
        profit_page_lengths.append(len(chunk.items))
        profit_rows.extend(item.as_dict() for item in chunk.items)
        profit_ids.extend(chunk.identities)
    assert len(profit_rows) == len(profit_ids) == 2775
    assert profit_page_lengths == [500, 500, 500, 500, 500, 275]
    assert len(set(profit_ids)) == len(profit_ids)
    assert (profit_rows[0]["code"], profit_rows[0]["eps_1"], profit_rows[0]["year_mark_1"]) == (
        "600519",
        pytest.approx(65.851754826108),
        "A",
    )

    report_query = StockResearchReportQuery(**evidence["research_report"]["query"])
    report_base = registry.stock_research_report_request(report_query)
    report_request = replace(report_base, page_size=evidence["research_report"]["page_size"])
    responses: dict[int, dict] = {}
    expected_items: list[dict] = []
    report_ids: list[str] = []
    report_page_lengths: list[int] = []
    for page_number, record in enumerate(evidence["research_report"]["pages"], start=1):
        payload = json.dumps(record["response"], ensure_ascii=False, separators=(",", ":"))
        assert hashlib.sha256(payload.encode("utf-8")).hexdigest() == record["response_sha256"]
        request = report_request.with_page(page_number)
        assert record["request"] == {"url": request.url(), "params": request.params()}
        responses[page_number] = record["response"]
        page, total_pages, year, identities = _fetch_research_report_chunk(
            _StaticClient(record["response"]), request
        )
        assert page.total == evidence["research_report"]["total"]
        assert total_pages == len(evidence["research_report"]["pages"])
        assert year == evidence["research_report"]["current_year"] == 2026
        report_page_lengths.append(len(page.items))
        expected_items.extend(item.as_dict() for item in page.items)
        report_ids.extend(identities)

    class CapturedPageClient:
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            page_number = int(params["pageNo"])
            response = responses[page_number]
            body = json.dumps(response, ensure_ascii=False)
            assert validator is None or validator(body)
            return body

    complete = fetch_research_reports(CapturedPageClient(), report_request)
    assert report_page_lengths == [100, 100, 27]
    assert complete.total == len(complete.items) == 227
    assert len(set(report_ids)) == len(report_ids) == 227
    actual_items = [item.as_dict() for item in complete.items]
    assert actual_items == expected_items
    assert actual_items[0]["sequence"] == 1
    assert actual_items[-1]["sequence"] == 227
    assert (actual_items[0]["code"], actual_items[0]["publish_date"]) == (
        "000001",
        "2026-08-25",
    )


def test_public_research_entries_replay_all_captured_pages(monkeypatch) -> None:
    """全量公开入口实际消费每个已采集页，并返回全量和稳定顺序。"""
    from em.application import market_data
    from em.core.settings import Settings

    pages_by_url = {
        "https://datacenter-web.eastmoney.com/api/data/v1/get": {
            int(page["request"]["params"]["pageNumber"]): page
            for page in _PAGINATION_FIXTURE["profit_forecast"]["pages"]
        },
        "https://reportapi.eastmoney.com/report/list": {
            int(page["request"]["params"]["pageNo"]): page
            for page in _PAGINATION_FIXTURE["research_report"]["pages"]
        },
    }
    seen: dict[str, list[int]] = {url: [] for url in pages_by_url}

    class ReplayClient:
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            page_param = "pageNumber" if "datacenter-web" in url else "pageNo"
            page_number = int(params[page_param])
            record = pages_by_url[url][page_number]
            assert params == record["request"]["params"]
            seen[url].append(page_number)
            body = json.dumps(record["response"], ensure_ascii=False)
            assert validator is None or validator(body)
            return body

        def available_proxies(self, _host: str) -> int:
            return 0

    client = ReplayClient()
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    profit = market_data.stock_profit_forecast_em(StockProfitForecastQuery(), Settings())
    research = market_data.stock_research_report_em(StockResearchReportQuery(), Settings())

    assert sorted(seen["https://datacenter-web.eastmoney.com/api/data/v1/get"]) == list(range(1, 7))
    assert seen["https://reportapi.eastmoney.com/report/list"] == [1, 2, 3]
    assert profit.total == len(profit.items) == 2775
    assert research.total == len(research.items) == 227
    assert [item.as_dict()["sequence"] for item in research.items[:2]] == [1, 2]
    assert [item.as_dict()["sequence"] for item in research.items[-2:]] == [226, 227]


def test_research_request_end_time_uses_beijing_year(monkeypatch) -> None:
    monkeypatch.setattr(
        "em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em.beijing_today",
        lambda: "2026-12-31",
    )
    request = registry.stock_research_report_request(StockResearchReportQuery(code="000001"))
    assert request.end_time == "2027-01-01"
