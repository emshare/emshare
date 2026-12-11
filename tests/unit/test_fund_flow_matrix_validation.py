"""资金流参数矩阵与研报筛选的真实响应验收。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from em.application import registry
from em.application.fund_flows import fetch_flow_rank
from em.channels.eastmoney.ashare_indices.index_fund_flow.index_fund_flow_em import (
    _INDEX_FUND_FLOW_FIELDS,
    fetch_index_fund_flow,
)
from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
    fetch_research_report_page,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.fund_flow_rankings import (
    _FLOW_FIELDS,
    _MAIN_FIELDS,
    _PERIOD_SOURCE_FIELDS,
    _SECTOR_RANK_FIELDS,
    _flow_record,
    _main_record,
    board_fund_flow_component_request,
    board_fund_flow_rank_request,
    index_fund_flow_request,
    stock_fund_flow_individual_rank_request,
    stock_fund_flow_main_request,
)
from em.domain.queries import (
    BoardFundFlowComponentQuery,
    BoardFundFlowRankQuery,
    IndexFundFlowQuery,
    StockFundFlowRankQuery,
    StockMainFundFlowQuery,
    StockProfitForecastQuery,
    StockResearchReportQuery,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"
_FLOW_DATA = json.loads(
    (_FIXTURES / "fund_flow_rankings_matrix_2026-12-10.json").read_text(encoding="utf-8")
)
_RESEARCH_DATA = json.loads(
    (_FIXTURES / "research_reports_validation_2026-12-10.json").read_text(encoding="utf-8")
)

_QUERY_TYPES = {
    "stock_fund_flow_individual_rank_em": StockFundFlowRankQuery,
    "stock_fund_flow_main_em": StockMainFundFlowQuery,
    "board_fund_flow_rank_em": BoardFundFlowRankQuery,
    "board_fund_flow_component_em": BoardFundFlowComponentQuery,
    "index_fund_flow_em": IndexFundFlowQuery,
}
_BUILDERS = {
    "stock_fund_flow_individual_rank_em": stock_fund_flow_individual_rank_request,
    "stock_fund_flow_main_em": stock_fund_flow_main_request,
    "board_fund_flow_rank_em": board_fund_flow_rank_request,
    "board_fund_flow_component_em": board_fund_flow_component_request,
    "index_fund_flow_em": index_fund_flow_request,
}


class _Replay:
    def __init__(self, responses: dict[int, str]) -> None:
        self.responses = responses
        self.pages: list[int] = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        page = int(params.get("pn", params.get("pageNo", 1)))
        self.pages.append(page)
        body = self.responses[page]
        if validator is not None and not validator(body):
            raise AssertionError("replay response failed protocol validation")
        return body

    def available_proxies(self, _url: str) -> int:
        return 0


def _query(case: dict):
    values = dict(case["query"])
    if case["endpoint"] == "index_fund_flow_em" and isinstance(values.get("indices"), list):
        values["indices"] = tuple(values["indices"])
    return _QUERY_TYPES[case["endpoint"]](**values)


def _parse_case(case: dict):
    endpoint = case["endpoint"]
    assert hashlib.sha256(case["response_text"].encode()).hexdigest() == case["response_sha256"]
    request = _BUILDERS[endpoint](_query(case))
    url = request.url() if callable(getattr(request, "url", None)) else request.url
    assert url == case["request"]["url"]
    assert request.params() == case["request"]["params"]
    replay = _Replay({1: case["response_text"]})
    if endpoint == "index_fund_flow_em":
        return fetch_index_fund_flow(replay, request), case
    if endpoint == "stock_fund_flow_individual_rank_em":
        page = fetch_flow_rank(
            replay,
            request,
            lambda row, sequence: _flow_record(row, request, sequence),
            _FLOW_FIELDS,
        )
    elif endpoint == "stock_fund_flow_main_em":
        page = fetch_flow_rank(replay, request, _main_record, _MAIN_FIELDS)
    elif endpoint == "board_fund_flow_rank_em":
        page = fetch_flow_rank(
            replay,
            request,
            lambda row, sequence: _flow_record(row, request, sequence, sector_rank=True),
            _SECTOR_RANK_FIELDS,
        )
    else:
        page = fetch_flow_rank(
            replay,
            request,
            lambda row, sequence: _flow_record(row, request, sequence),
            _FLOW_FIELDS,
        )
    return page, case


def _flow_cases():
    return [case for case in _FLOW_DATA["cases"] if case["endpoint"] != "index_fund_flow_em"]


@pytest.mark.parametrize(
    "case", _FLOW_DATA["cases"], ids=[f"{c['endpoint']}-{c['query']}" for c in _FLOW_DATA["cases"]]
)
def test_live_fund_flow_matrix_matches_formal_request_and_parser(case: dict) -> None:
    page, _ = _parse_case(case)
    if case["endpoint"] == "index_fund_flow_em":
        payload = json.loads(case["response_text"])
        assert page.fields == _INDEX_FUND_FLOW_FIELDS
        assert page.total == len(page.items) == len(payload["data"]["klines"])
        dates = [item.as_dict()["date"] for item in page.items]
        assert dates == sorted(dates)
        assert all(item.as_dict()["main_net_inflow"] is not None for item in page.items)
        return
    payload = json.loads(case["response_text"])
    rows = payload["data"]["diff"]
    rows = list(rows.values()) if isinstance(rows, dict) else rows
    assert page.total == payload["data"]["total"]
    assert len(page.items) == len(rows) == case["rows"]
    assert [item.as_dict()["sequence"] for item in page.items] == list(range(1, len(rows) + 1))
    first_raw = rows[0]
    first = page.items[0].as_dict()
    if case["endpoint"] == "stock_fund_flow_main_em":
        assert page.fields == _MAIN_FIELDS
        assert first["code"] == first_raw["f12"]
        assert first["industry"] == first_raw["f100"]
        assert first["today_rank"] == int(first_raw["f225"])
        assert first["five_day_rank"] == int(first_raw["f263"])
        assert first["ten_day_rank"] == int(first_raw["f264"])
        assert first["today_main_net_pct"] == first_raw["f184"]
        return
    assert first["code"] == first_raw["f12"]
    assert first["price"] == first_raw["f2"]
    assert first["change_pct"] == first_raw[_PERIOD_SOURCE_FIELDS[case["query"]["indicator"]][0]]
    assert first["main_net_inflow"] == pytest.approx(
        first["xlarge_net_inflow"] + first["large_net_inflow"]
    )
    assert first["main_net_pct"] == pytest.approx(
        first["xlarge_net_pct"] + first["large_net_pct"], abs=0.02
    )
    if case["endpoint"] == "board_fund_flow_rank_em":
        assert page.fields == _SECTOR_RANK_FIELDS
        assert first["code"].startswith("BK")
        leader_name, leader_code = {
            "今日": ("f204", "f205"),
            "5日": ("f257", "f258"),
            "10日": ("f260", "f261"),
        }[case["query"]["indicator"]]
        assert first["leader_name"] == first_raw[leader_name]
        assert first["leader_code"] == first_raw[leader_code]
    elif case["endpoint"] == "board_fund_flow_component_em":
        assert len(first["code"]) == 6 and first["code"].isdigit()
    else:
        assert len(first["code"]) == 6 and first["code"].isdigit()


def test_automatic_rank_requests_use_code_stable_pagination() -> None:
    cases = [
        (
            stock_fund_flow_individual_rank_request,
            StockFundFlowRankQuery(page=None, size=100),
        ),
        (stock_fund_flow_main_request, StockMainFundFlowQuery(page=None, size=100)),
        (
            board_fund_flow_rank_request,
            BoardFundFlowRankQuery(page=None, size=100),
        ),
        (
            board_fund_flow_component_request,
            BoardFundFlowComponentQuery(page=None, size=100),
        ),
    ]
    for builder, query in cases:
        automatic = builder(query).params()
        explicit = builder(
            type(query)(
                **{
                    **vars(query),
                    "page": 1,
                }
            )
        ).params()
        assert automatic["fid"] == "f12" and automatic["po"] == "0"
        assert explicit["fid"] != "f12" and explicit["po"] == "1"


def test_board_rank_full_pagination_replays_real_five_pages() -> None:
    full = _FLOW_DATA["board_rank_industry_today_full"]
    request = board_fund_flow_rank_request(
        BoardFundFlowRankQuery(indicator="今日", sector_type="行业资金流", page=None, size=100)
    )
    assert full["pages"][0]["request"]["params"] == request.params()
    assert request.params()["fid"] == "f12" and request.params()["po"] == "0"
    responses = {
        page_number: record["response_text"]
        for page_number, record in enumerate(full["pages"], start=1)
    }
    replay = _Replay(responses)
    page = fetch_flow_rank(
        replay,
        request,
        lambda row, sequence: _flow_record(row, request, sequence, sector_rank=True),
        _SECTOR_RANK_FIELDS,
        rank_field="main_net_inflow",
    )
    assert sorted(replay.pages) == [1, 2, 3, 4, 5]
    assert page.total == len(page.items) == 496
    codes = [item.as_dict()["code"] for item in page.items]
    assert len(set(codes)) == 496
    assert [item.as_dict()["sequence"] for item in page.items] == list(range(1, 497))
    amounts = [item.as_dict()["main_net_inflow"] for item in page.items]
    assert amounts == sorted(amounts, reverse=True)
    for record in full["pages"]:
        assert (
            hashlib.sha256(record["response_text"].encode()).hexdigest()
            == record["response_sha256"]
        )


def test_profit_forecast_industry_filter_returns_only_that_industry() -> None:
    sample = _RESEARCH_DATA["profit_forecast_industry"]
    text = sample["response_text"]
    assert hashlib.sha256(text.encode()).hexdigest() == sample["response_sha256"]
    response = json.loads(text)
    request = registry.stock_profit_forecast_request(StockProfitForecastQuery(**sample["query"]))
    assert request.params() == sample["request"]["params"]
    assert request.params()["filter"] == '(INDUSTRY_BOARD="白酒Ⅱ")'
    chunk = to_report_chunk(response, request.mapper, request.identity_columns)
    assert chunk.total == len(chunk.items) == 18
    rows = [item.as_dict() for item in chunk.items]
    assert {row["industry"] for row in rows} == {"白酒Ⅱ"}
    assert rows[0]["code"] == "600519"
    assert rows[0]["year_1"] == 2025 and rows[0]["year_mark_1"] == "A"
    assert rows[0]["eps_1"] == pytest.approx(65.851754826108)
    assert all(row["year_mark_1"] in {"A", "E"} for row in rows)


def test_research_report_stock_filter_matches_formal_page() -> None:
    sample = _RESEARCH_DATA["research_report_stock"]
    body = sample["response_text"]
    assert hashlib.sha256(body.encode()).hexdigest() == sample["response_sha256"]
    request = registry.stock_research_report_request(StockResearchReportQuery(**sample["query"]))
    assert request.params() == sample["request"]["params"]
    page = fetch_research_report_page(_Replay({1: body}), request)
    assert page.total == 783
    assert len(page.items) == 2
    first = page.items[0].as_dict()
    assert first["code"] == "600519"
    assert first["forecast_base_year"] == 2026
    assert first["eps_this_year"] is not None
    assert first["pe_this_year"] is not None
    assert first["publish_date"] == "2026-11-19"
