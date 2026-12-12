"""56 个新增接口分支的真实小页响应回放；不触网、不使用代理凭证。"""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from em.application.dataframe import to_data_record_dataframe, to_stock_notices_dataframe
from em.channels.eastmoney.ashare_notices.stock_notice.stock_notice_em import stock_notice_request
from em.channels.eastmoney.ashare_pledge.pledge_data.pledge_data_em import pledge_request
from em.channels.eastmoney.ashare_shareholders.shareholder_data.shareholder_data_em import (
    shareholder_request,
)
from em.channels.eastmoney.source import EastMoneySource
from em.channels.eastmoney.stock_connect.stock_connect_em import stock_connect_request
from em.core.errors import InvalidContentError
from em.domain.models import DataRecordPage, ReportPage
from em.domain.queries import PledgeQuery, ShareholderQuery, StockConnectQuery, StockNoticeQuery

FIXTURE = (
    Path(__file__).resolve().parents[1] / "fixtures/eastmoney/unified_reports_comprehensive.json"
)
CASES = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]


class ReplayClient:
    def __init__(self, case: dict[str, Any]) -> None:
        self.calls = case["calls"]
        self.sent = 0

    def get_text(self, url, params, _headers, validator, *, read_timeout=None) -> str:
        expected = self.calls[self.sent]
        self.sent += 1
        assert url == expected["url"]
        assert params == expected["params"]
        body = json.dumps(expected["payload"], ensure_ascii=False)
        if not validator(body):
            raise InvalidContentError("真实上游响应未通过协议校验")
        return body


def _request(name, case):
    query = case["query"]
    if name.startswith("shareholder_"):
        request = shareholder_request(ShareholderQuery(**query))
    elif name.startswith("pledge_"):
        request = pledge_request(PledgeQuery(**query))
    elif name.startswith("connect_"):
        request = stock_connect_request(StockConnectQuery(**query))
    else:
        request = stock_notice_request(StockNoticeQuery(**query))
    return (
        request
        if name == "connect_flow_summary"
        else replace(request, page_size=case.get("page_size", 2))
    )


@pytest.mark.parametrize("name", sorted(CASES))
def test_all_new_interface_branches_from_live_responses(name: str) -> None:
    case = CASES[name]
    client = ReplayClient(case)
    source = EastMoneySource(client)
    request = _request(name, case)
    if case["status"] == "error":
        assert name in {"connect_daily_north", "connect_daily_sh", "connect_daily_sz"}
        assert case["calls"][0]["payload"]["code"] == 9701
        with pytest.raises(InvalidContentError):
            source.fetch_report_page(request)
        return

    for page_number, recorded_call in enumerate(case["calls"], 1):
        page_request = request.with_page(page_number)
        if name.startswith("notice_"):
            total, items = source.fetch_notice_page(page_request)
            frame = to_stock_notices_dataframe(ReportPage(total, items))
            rows = recorded_call["payload"]["data"]["list"]
            assert [item.title for item in items] == [row["title"] for row in rows]
            assert list(frame.columns) == [
                "代码",
                "名称",
                "公告标题",
                "公告类型",
                "公告日期",
                "网址",
            ]
            assert all(case["query"]["code"] in (None, item.code) for item in items)
            assert len(frame) == len(items) == len(rows) > 0
        else:
            chunk = source.fetch_report_page(page_request)
            raw = recorded_call["payload"]["result"]["data"]
            assert chunk.total >= len(chunk.items) > 0
            assert len(chunk.items) == len(raw)
            page = DataRecordPage(request.result_fields, chunk.total, chunk.items)
            frame = to_data_record_dataframe(page)
            assert list(frame.columns) == list(request.result_fields)
            assert len(frame) == len(chunk.items)
            for item in chunk.items:
                assert item.fields == request.result_fields
                values = item.as_dict()
                code = case["query"].get("code")
                if code and "code" in values:
                    assert values["code"] == code
                if name.startswith("shareholder_change_"):
                    assert values["change_type"] == case["query"]["change_type"]
    assert client.sent == len(case["calls"])


def test_analysis_live_computed_columns_have_real_returns() -> None:
    case = CASES["shareholder_holder_analysis"]
    request = _request("shareholder_holder_analysis", case)
    chunk = EastMoneySource(ReplayClient(case)).fetch_report_page(request)
    row = chunk.items[0].as_dict()
    assert ";D10_ADJCHRATE,D30_ADJCHRATE,D60_ADJCHRATE" in request.params()["columns"]
    assert row["change_after_10d"] == 5.42986425
    assert row["change_after_30d"] == 19.53846154
    assert row["change_after_60d"] == 19.53846154


@pytest.mark.parametrize("market", ["north", "south", "sh", "sz"])
def test_institution_live_stock_count_uses_hold_num(market: str) -> None:
    name = f"connect_institution_{market}"
    case = CASES[name]
    request = _request(name, case)
    chunk = EastMoneySource(ReplayClient(case)).fetch_report_page(request)
    for item, raw in zip(chunk.items, case["calls"][0]["payload"]["result"]["data"], strict=True):
        assert "HOLD_STOCK_NUM" not in raw
        assert item.as_dict()["stock_count"] == raw["HOLD_NUM"] > 0


def test_9701_evidence_contains_three_real_proxy_routes_with_controls() -> None:
    path = FIXTURE.with_name("unified_reports_routes.json")
    evidence = json.loads(path.read_text(encoding="utf-8"))
    routes = set()
    for trial in evidence["proxy_rounds"]:
        results = trial["results"]
        assert len(results) == 8
        assert results[0]["code"] == results[-1]["code"] == 0
        assert all(result["code"] == 9701 for result in results[1:-1])
        assert all(
            result["proxy_attempts"] == 1 and result["direct_attempts"] == 0 for result in results
        )
        ip_ids = {call["route"]["ip_id"] for result in results for call in result["calls"]}
        assert len(ip_ids) == 1
        assert all(
            call["route"]["kind"] == "proxy" for result in results for call in result["calls"]
        )
        routes.update(ip_ids)
    assert len(routes) == 3
    assert len(evidence["direct"]["results"]) == 10
    assert all(result["code"] == 9701 for result in evidence["direct"]["results"])
    assert all(entry["status"] == "passed" for entry in evidence["public_entries"]["results"])
