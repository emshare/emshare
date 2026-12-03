"""2026-12-03 小页真实响应回放，防止合成数据掩盖字段与单位错误。"""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from em.application.dataframe import to_data_record_dataframe, to_stock_notices_dataframe
from em.application.reports import fetch_data_records, fetch_notices
from em.channels.eastmoney.ashare_notices.stock_notice.stock_notice_em import stock_notice_request
from em.channels.eastmoney.ashare_pledge.pledge_data.pledge_data_em import pledge_request
from em.channels.eastmoney.source import EastMoneySource, _is_valid_datacenter
from em.channels.eastmoney.stock_connect.stock_connect_em import stock_connect_request
from em.core.errors import InvalidContentError
from em.domain.queries import PledgeQuery, StockConnectQuery, StockNoticeQuery

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/unified_reports_live.json"


def _case(name: str) -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"][name]


class ReplayClient:
    def __init__(self, name: str) -> None:
        self.calls = _case(name)["calls"]
        self.sent = 0

    def get_text(self, url, params, _headers, validator, *, read_timeout=None) -> str:
        expected = self.calls[self.sent]
        self.sent += 1
        assert url == expected["url"]
        assert params == expected["params"]
        body = json.dumps(expected["payload"], ensure_ascii=False)
        if not validator(body):
            raise InvalidContentError("真实响应未通过协议校验")
        return body


def test_history_requests_only_columns_in_live_upstream_schema() -> None:
    schema = _case("flow_history_schema")["calls"][0]["payload"]["result"]["data"][0]
    request = replace(
        stock_connect_request(
            StockConnectQuery(
                start_date="20240801",
                end_date="20240802",
            )
        ),
        page_size=2,
    )
    # ALL 响应来自真实上游，包含完整列；旧版误混入汇总表四列会在此失败。
    assert set(request.columns) <= set(schema)
    client = ReplayClient("flow_history")
    page = fetch_data_records(client, request)
    assert page.total == len(page.items) == 2
    row = page.items[0].as_dict()
    assert row["trade_date"] == "2024-08-02"
    assert row["mutual_type"] == "005"
    assert row["net_buy"] == -3229.73
    assert row["holding_market_value"] == 1954423268751.44
    assert client.sent == 1


def test_summary_live_response_keeps_all_derived_columns() -> None:
    request = stock_connect_request(StockConnectQuery(dataset="flow_summary"))
    page = fetch_data_records(ReplayClient("flow_summary"), request)
    frame = to_data_record_dataframe(page)
    assert len(frame) == page.total == 4
    row = frame.iloc[0]
    assert row["status"] == 3
    assert row["quota_threshold"] == 5200000
    assert row["up_count"] == 1033
    assert row["down_count"] == 556
    assert row["index_change_pct"] == -0.1
    assert row["net_buy"] == row["fund_inflow"] == row["quota_balance"] == 0
    assert {"BOARD_CODE", "INDEX_CODE"} <= set(request.columns)
    assert "BOARD_CODE" not in frame.columns


@pytest.mark.parametrize("kind, total", [("bank", 42), ("securities", 39)])
def test_institution_live_filter_and_percentage(kind: str, total: int) -> None:
    request = replace(
        pledge_request(PledgeQuery(dataset="institutions", institution_type=kind)), page_size=2
    )
    page = EastMoneySource(ReplayClient(f"pledge_{kind}")).fetch_report_page(request)
    assert page.total == total and len(page.items) == 2
    row = page.items[0].as_dict()
    raw = _case(f"pledge_{kind}")["calls"][0]["payload"]["result"]["data"][0]
    assert raw["PFORG_TYPE"] == {"bank": "银行Ⅱ", "securities": "证券Ⅱ"}[kind]
    assert sum(
        row[field] for field in ("below_warning_ratio", "warning_ratio", "closeout_ratio")
    ) == pytest.approx(100)
    if kind == "bank":
        assert row["pledged_shares"] == 958776.8317  # 万股；网页乘 10000 显示股
        assert row["below_warning_ratio"] == pytest.approx(65.0273224044)


@pytest.mark.parametrize(
    "dataset, shares, market_value",
    [("profile", 27815119.65, 225622098.8676), ("industry", 304735.73, 1128558.0188)],
)
def test_pledge_live_values_keep_wan_shares_and_wan_yuan(
    dataset: str,
    shares: float,
    market_value: float,
) -> None:
    request = replace(pledge_request(PledgeQuery(dataset=dataset)), page_size=2)
    page = EastMoneySource(ReplayClient(f"pledge_{dataset}")).fetch_report_page(request)
    row = page.items[0].as_dict()
    assert row["pledged_shares"] == shares
    assert row["pledged_market_value"] == market_value
    if dataset == "profile":
        assert row["pledge_ratio"] == pytest.approx(2.6295444888)


@pytest.mark.parametrize(
    "name, query, shares",
    [
        (
            "daily_south",
            StockConnectQuery(dataset="daily_holdings", market="south", end_date="20261112"),
            64216571,
        ),
        (
            "individual_hk",
            StockConnectQuery(dataset="individual_history", code="00700", end_date="20261112"),
            1087407551,
        ),
    ],
)
def test_hong_kong_live_shares_times_price_equals_market_value(
    name: str,
    query: StockConnectQuery,
    shares: int,
) -> None:
    request = replace(stock_connect_request(query), page_size=2)
    page = EastMoneySource(ReplayClient(name)).fetch_report_page(request)
    row = page.items[0].as_dict()
    assert row["shares"] == shares
    assert row["shares"] * row["close"] == pytest.approx(row["market_value"])
    if name == "daily_south":
        assert row["code"] == "00001"
        assert row["market_value"] == 4453419198.85


def test_notice_live_three_pages_are_complete_and_ordered() -> None:
    request = replace(
        stock_notice_request(
            StockNoticeQuery(
                notice_type="财务报告",
                end_date="20261202",
            )
        ),
        page_size=10,
    )
    client = ReplayClient("notice_all")
    page = fetch_notices(client, request)
    assert client.sent == 3
    assert page.total == len(page.items) == 24
    assert len({item.url for item in page.items}) == 24
    assert all(item.notice_date == "2026-12-02" for item in page.items)
    expected_titles = [
        item["title"] for call in client.calls for item in call["payload"]["data"]["list"]
    ]
    assert [item.title for item in page.items] == expected_titles
    frame = to_stock_notices_dataframe(page)
    assert list(frame.columns) == ["代码", "名称", "公告标题", "公告类型", "公告日期", "网址"]
    assert len(frame) == 24


@pytest.mark.parametrize("market", ["sh", "sz"])
def test_busy_northbound_live_response_is_not_an_empty_page(market: str) -> None:
    case = _case(f"daily_{market}")
    payload = case["calls"][0]["payload"]
    assert payload["code"] == 9701
    assert not _is_valid_datacenter(json.dumps(payload))
    request = replace(
        stock_connect_request(
            StockConnectQuery(
                dataset="daily_holdings",
                market=market,
                end_date="20240816",
            )
        ),
        page_size=2,
    )
    with pytest.raises(InvalidContentError):
        EastMoneySource(ReplayClient(f"daily_{market}")).fetch_report_page(request)
