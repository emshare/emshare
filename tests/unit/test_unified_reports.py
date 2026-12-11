"""四个统一报表入口的请求、映射和 DataFrame 行为锁（离线）。"""

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any

import pytest

import em
from em.application import market_data
from em.application.dataframe import to_data_record_dataframe, to_stock_notices_dataframe
from em.application.reports import fetch_report
from em.channels.eastmoney import datacenter
from em.channels.eastmoney.ashare_notices.stock_notice.stock_notice_em import stock_notice_request
from em.channels.eastmoney.ashare_pledge.pledge_data.pledge_data_em import pledge_request
from em.channels.eastmoney.ashare_shareholders.shareholder_data.shareholder_data_em import (
    shareholder_request,
)
from em.channels.eastmoney.source import EastMoneySource, _is_valid_notice
from em.channels.eastmoney.stock_connect.stock_connect_em import stock_connect_request
from em.core.errors import IncompleteReportError, InvalidContentError
from em.core.settings import Settings
from em.domain.models import DataRecord, DataRecordPage, ReportPage
from em.domain.queries import PledgeQuery, ShareholderQuery, StockConnectQuery, StockNoticeQuery


def _quote_alias(column: str) -> str:
    parts = column.split("~")
    return parts[-1] if len(parts) >= 4 else parts[0]


def _requested_columns(params: dict[str, Any]) -> list[str]:
    columns = [
        column for column in str(params.get("columns", "")).split(",") if column and column != "ALL"
    ]
    columns.extend(
        _quote_alias(column) for column in str(params.get("quoteColumns", "")).split(",") if column
    )
    return columns


def _request_row(request: Any, values: dict[str, Any]) -> dict[str, Any]:
    names = [
        *request.columns,
        *(_quote_alias(item) for item in request.quote_columns.split(",") if item),
    ]
    return {**dict.fromkeys(names, None), **values}


def _fill_requested_columns(params: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    result = payload.get("result")
    if not isinstance(result, dict) or not isinstance(result.get("data"), list):
        return payload
    names = _requested_columns(params)
    for row in result["data"]:
        if isinstance(row, dict):
            for name in names:
                row.setdefault(name, None)
    return payload


def test_record_request_preserves_derived_fields() -> None:
    request = stock_connect_request(StockConnectQuery(dataset="flow_summary"))
    params = request.params()
    assert {"MUTUAL_TYPE", "BOARD_CODE", "INDEX_CODE"} <= set(params["columns"].split(","))
    assert "netBuyAmt" not in params["columns"].split(",")
    assert "netBuyAmt~07~BOARD_CODE" in params["quoteColumns"]
    assert "f3~03~INDEX_CODE~INDEX_f3" in params["quoteColumns"]
    row = {
        "TRADE_DATE": "2026-12-03T00:00:00.000",
        "MUTUAL_TYPE_NAME": "沪港通",
        "BOARD_TYPE": "沪股通",
        "FUNDS_DIRECTION": "北向",
        "INDEX_NAME": "上证指数",
        "status": 1,
        "netBuyAmt": 12.5,
        "dayNetAmtIn": 20,
        "dayAmtRemain": 30,
        "dayAmtThreshold": 40,
        "f104": 10,
        "f105": 2,
        "f106": 1,
        "INDEX_f3": 0.5,
    }
    item = request.mapper(_request_row(request, row))
    assert item.fields == request.result_fields
    assert item.as_dict()["net_buy"] == pytest.approx(12.5)
    assert len(item.values) == len(request.result_fields)


def test_shareholder_datasets_use_their_actual_report_columns() -> None:
    change = shareholder_request(ShareholderQuery(dataset="holder_change", report_date="20260930"))
    assert change.report == "RPT_HOLDERS_BASIC_INFO"
    assert {"HOLDER_NUM", "HOLDADD_NUM", "HOLDDOWN_NUM", "SEAB_JOIN"} <= set(change.columns)
    assert "SECURITY_CODE" not in change.key_columns

    teamwork = shareholder_request(ShareholderQuery(dataset="holder_teamwork", holder_type="全部"))
    assert teamwork.report == "RPT_TENHOLDERS_COOPHOLDERS"
    assert {"COOPERAT_HOLDER_NAME", "COOPERAT_HOLDER_TYPE", "COOPERAT_NUM"} <= set(teamwork.columns)
    assert teamwork.filter == ""


def test_shareholder_analysis_requests_computed_columns_after_semicolon() -> None:
    request = shareholder_request(
        ShareholderQuery(dataset="holder_analysis", report_date="20260930")
    )
    columns = request.params()["columns"]
    base, computed = columns.split(";")
    assert computed == "D10_ADJCHRATE,D30_ADJCHRATE,D60_ADJCHRATE"
    assert "D10_ADJCHRATE" not in base.split(",")
    assert {"SECURITY_CODE", "END_DATE", "HOLDER_TYPE_ORG"} <= set(base.split(","))
    assert request.result_fields[-3:] == (
        "change_after_10d",
        "change_after_30d",
        "change_after_60d",
    )
    assert request.with_page(2).params()["columns"] == columns


@pytest.mark.parametrize(
    "dataset",
    ["holdings", "free_holdings", "holder_change", "holder_analysis", "holder_statistics"],
)
def test_shareholder_market_wide_blank_report_date_uses_last_quarter_end(dataset: str) -> None:
    request = shareholder_request(ShareholderQuery(dataset=dataset))
    expected = datacenter.report_period(None)
    assert request.latest_of == ""
    assert f"(END_DATE='{expected}')" in request.filter
    assert expected.endswith(("03-31", "06-30", "09-30", "12-31"))


@pytest.mark.parametrize("dataset", ["holdings", "free_holdings", "holder_analysis"])
def test_shareholder_blank_report_date_with_code_uses_stock_latest(dataset: str) -> None:
    request = shareholder_request(ShareholderQuery(dataset=dataset, code="600519"))
    assert request.latest_of == "END_DATE"
    assert "END_DATE='" not in request.filter


def test_shareholder_holdings_uses_upstream_page_limit() -> None:
    request = shareholder_request(ShareholderQuery(dataset="holdings"))
    assert request.page_size == 50
    assert request.params()["pageSize"] == "50"


def test_shareholder_holdings_latest_lookup_ignores_result_filters() -> None:
    request = shareholder_request(ShareholderQuery(dataset="holdings", code="600519"))
    assert '(HOLDER_NEWTYPE="个人")' in request.filter
    assert '(HOLDNUM_CHANGE_NAME="新进")' in request.filter
    lookup = request.latest_lookup()
    assert "HOLDER_NEWTYPE" not in lookup.filter
    assert "HOLDNUM_CHANGE_NAME" not in lookup.filter
    assert lookup.filter == '(SECURITY_CODE="600519")'


def test_shareholder_holder_type_alias_uses_upstream_spelling() -> None:
    holdings = shareholder_request(ShareholderQuery(dataset="holdings", holder_type="其它"))
    assert '(HOLDER_NEWTYPE="其他")' in holdings.filter
    teamwork = shareholder_request(ShareholderQuery(dataset="holder_teamwork", holder_type="其它"))
    assert '(HOLDER_TYPE="其他")' in teamwork.filter
    padded = shareholder_request(ShareholderQuery(dataset="holdings", holder_type=" 其它 "))
    assert '(HOLDER_NEWTYPE="其他")' in padded.filter


def test_shareholder_analysis_latest_lookup_keeps_required_end_date() -> None:
    request = shareholder_request(ShareholderQuery(dataset="holder_analysis", code="600519"))
    lookup = request.latest_lookup()
    assert "(END_DATE>='1990-01-01')" in lookup.filter
    assert '(SECURITY_CODE="600519")' in lookup.filter


def test_shareholder_large_datasets_have_safe_default_limits() -> None:
    for dataset, expected in (
        ("holdings", 10000),
        ("free_holdings", 10000),
        ("holder_analysis", 10000),
        ("holder_change", 10000),
        ("holder_statistics", 10000),
        ("holder_teamwork", 5000),
    ):
        assert shareholder_request(ShareholderQuery(dataset=dataset)).max_items == expected
        assert shareholder_request(ShareholderQuery(dataset=dataset, limit=0)).max_items == 0
        assert shareholder_request(ShareholderQuery(dataset=dataset, limit=100)).max_items == 100
    assert shareholder_request(ShareholderQuery(dataset="count")).max_items == 0


def test_shareholder_limit_rejects_negative() -> None:
    with pytest.raises(ValueError, match="limit"):
        shareholder_request(ShareholderQuery(dataset="count", limit=-1))


def test_shareholder_count_and_teamwork_do_not_use_latest_lookup() -> None:
    assert shareholder_request(ShareholderQuery(dataset="count")).latest_of == ""
    assert shareholder_request(ShareholderQuery(dataset="holder_teamwork")).latest_of == ""


def test_pledge_blank_date_uses_latest_available_day() -> None:
    assert pledge_request(PledgeQuery(dataset="ratio")).latest_of == "TRADE_DATE"
    assert pledge_request(PledgeQuery(dataset="ratio", date="20261127")).latest_of == ""
    assert pledge_request(PledgeQuery(dataset="details")).latest_of == "NOTICE_DATE"
    assert pledge_request(PledgeQuery(dataset="details", code="600370")).latest_of == ""


@pytest.mark.parametrize(
    "dataset, code", [("individual_history", "600519.SH"), ("individual_detail", "00700")]
)
def test_stock_connect_rejects_invalid_code_for_dataset(dataset: str, code: str) -> None:
    with pytest.raises(ValueError):
        stock_connect_request(StockConnectQuery(dataset=dataset, code=code))


def test_notice_rejects_non_a_share_code() -> None:
    with pytest.raises(ValueError):
        stock_notice_request(StockNoticeQuery(code="00700"))


@pytest.mark.parametrize("kind, 上游", [("bank", "银行Ⅱ"), ("securities", "证券Ⅱ")])
def test_pledge_institution_filter_matches_上游(kind: str, 上游: str) -> None:
    # 2026-12-03 的成功实测请求使用带罗马数字后缀的机构分类。
    request = pledge_request(PledgeQuery(dataset="institutions", institution_type=kind))
    assert request.filter == f'(PFORG_TYPE="{上游}")'
    assert request.params()["filter"] == request.filter


def test_stock_connect_history_honors_date_range() -> None:
    request = stock_connect_request(
        StockConnectQuery(
            dataset="flow_history", market="north", start_date="20260101", end_date="20260131"
        )
    )
    assert '(MUTUAL_TYPE="005")' in request.filter
    assert "TRADE_DATE>='2026-01-01'" in request.filter
    assert "TRADE_DATE<='2026-01-31'" in request.filter


def test_notice_request_validates_and_maps_payload() -> None:
    request = stock_notice_request(
        StockNoticeQuery(code="600519", notice_type="财务报告", start_date="20260101")
    )
    assert request.params()["stock_list"] == "600519"
    assert request.params()["f_node"] == "1"
    payload = {
        "success": 1,
        "data": {
            "total_hits": 1,
            "list": [
                {
                    "art_code": "AN202601010001",
                    "title": "测试公告",
                    "notice_date": "2026-01-01T00:00:00.000",
                    "columns": [{"column_name": "财务报告"}],
                    "codes": [{"ann_type": "A", "stock_code": "600519", "short_name": "贵州茅台"}],
                }
            ],
        },
    }

    class Client:
        def get_text(self, *_args: object, **_kwargs: object) -> str:
            return json.dumps(payload, ensure_ascii=False)

    assert _is_valid_notice(json.dumps(payload))
    page_total, items = EastMoneySource(Client()).fetch_notice_page(request)
    assert page_total == 1 and len(items) == 1
    assert items[0].url.endswith("/600519/AN202601010001.html")
    assert items[0].notice_date == "2026-01-01"


def test_dynamic_dataframe_columns() -> None:
    page = DataRecordPage(
        fields=("code", "value"),
        total=1,
        items=(DataRecord(("code", "value"), ("600519", 1.5)),),
    )
    frame = to_data_record_dataframe(page, {"code": "代码"})
    assert list(frame.columns) == ["代码", "value"]
    assert frame.iloc[0]["代码"] == "600519"


@pytest.mark.parametrize("market, 上游", [("sh", "001"), ("sz", "003")])
def test_daily_holdings_uses_padded_market_codes(market: str, 上游: str) -> None:
    request = stock_connect_request(
        StockConnectQuery(dataset="daily_holdings", market=market, end_date="20240816")
    )
    assert f'(MUTUAL_TYPE="{上游}")' in request.params()["filter"]
    assert "TRADE_DATE>='2024-08-16'" in request.filter
    assert "TRADE_DATE<='2024-08-16'" in request.filter


def test_pledge_institution_ratios_are_percentages() -> None:
    request = pledge_request(PledgeQuery(dataset="institutions", institution_type="bank"))
    # 比例样本取自银行分布实测，三个值相加为 1；领域结果应相加为 100%。
    row = request.mapper(
        _request_row(
            request,
            {
                "WARNING_STATE_1_RATE": 0.650273224,
                "WARNING_STATE_2_RATE": 0.0601092896,
                "WARNING_STATE_3_RATE": 0.2896174863,
            },
        )
    ).as_dict()
    assert row["below_warning_ratio"] == pytest.approx(65.0273224)
    assert row["warning_ratio"] == pytest.approx(6.01092896)
    assert row["closeout_ratio"] == pytest.approx(28.96174863)
    assert sum(
        row[field] for field in ("below_warning_ratio", "warning_ratio", "closeout_ratio")
    ) == pytest.approx(100)
    missing = request.mapper(
        _request_row(request, {"WARNING_STATE_1_RATE": "-", "WARNING_STATE_2_RATE": None})
    ).as_dict()
    assert all(
        missing[field] is None
        for field in ("below_warning_ratio", "warning_ratio", "closeout_ratio")
    )


@pytest.mark.parametrize(
    "dataset, source, value, field, expected",
    [
        ("profile", "PM_RATIO", 673.19480677, "pledge_ratio", 6.7319480677),
        ("ratio", "PLEDGE_RATIO", 78.74, "pledge_ratio", 78.74),
        ("details", "PF_HOLD_RATIO", 10.02, "holder_pledge_ratio", 10.02),
        ("industry", "AVERAGE_PLEDGE_RATIO", 26.844, "average_pledge_ratio", 26.844),
    ],
)
def test_pledge_percentage_scales_by_dataset(
    dataset: str,
    source: str,
    value: float,
    field: str,
    expected: float,
) -> None:
    request = pledge_request(PledgeQuery(dataset=dataset))
    assert request.mapper(_request_row(request, {source: value})).as_dict()[field] == pytest.approx(
        expected
    )


@pytest.mark.parametrize("date", ["20260230", "20261301", "2026-01-01", "bad"])
def test_pledge_rejects_invalid_calendar_dates(date: str) -> None:
    with pytest.raises(ValueError):
        pledge_request(PledgeQuery(date=date))


@pytest.mark.parametrize(
    "start, end, expected",
    [
        (None, None, None),
        ("20240101", None, ("2024-01-01", "2024-08-17")),
        (None, "20240816", ("2024-08-16", "2024-08-16")),
        ("20240812", "20240816", ("2024-08-12", "2024-08-16")),
    ],
)
def test_notice_and_connect_share_date_rules(
    monkeypatch: pytest.MonkeyPatch,
    start: str | None,
    end: str | None,
    expected: tuple[str, str] | None,
) -> None:
    class Clock(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> datetime:
            # UTC 仍为 16 日；北京时间已到 17 日。
            return datetime(2024, 8, 16, 17, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(datacenter, "datetime", Clock)
    notice = stock_notice_request(StockNoticeQuery(start_date=start, end_date=end)).params()
    connect = stock_connect_request(StockConnectQuery(start_date=start, end_date=end))
    if expected is None:
        assert "begin_time" not in notice and "end_time" not in notice
        assert "TRADE_DATE>=" not in connect.filter and connect.latest_of == ""
    else:
        assert (notice["begin_time"], notice["end_time"]) == expected
        assert f"TRADE_DATE>='{expected[0]}'" in connect.filter
        assert f"TRADE_DATE<='{expected[1]}'" in connect.filter


def test_daily_holdings_blank_dates_use_latest_trade_date() -> None:
    request = stock_connect_request(StockConnectQuery(dataset="daily_holdings", market="south"))
    assert request.latest_of == "TRADE_DATE"
    assert "TRADE_DATE>=" not in request.filter
    assert stock_connect_request(StockConnectQuery()).latest_of == ""

    dated = stock_connect_request(
        StockConnectQuery(dataset="daily_holdings", market="south", end_date="20261112")
    )
    assert dated.latest_of == ""
    assert "(TRADE_DATE<='2026-11-12')" in dated.filter


@pytest.mark.parametrize(
    "start, end",
    [("20260230", None), (None, "20261301"), ("20240817", "20240816")],
)
def test_notice_rejects_invalid_date_ranges(start: str | None, end: str | None) -> None:
    with pytest.raises(ValueError):
        stock_notice_request(StockNoticeQuery(start_date=start, end_date=end))


class OfflineClient:
    """经过真实 request.params、来源解析、应用翻页和 DataFrame 的离线传输替身。"""

    def __init__(self, respond: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        self.respond = respond
        self.calls: list[dict[str, Any]] = []

    def get_text(
        self,
        _url: str,
        params: dict[str, Any],
        _headers: dict[str, str],
        validator: Callable[[str], bool],
        *,
        read_timeout: float | None = None,
    ) -> str:
        self.calls.append(params)
        payload = _fill_requested_columns(params, self.respond(params))
        body = json.dumps(payload, ensure_ascii=False)
        assert validator(body)
        return body

    def available_proxies(self, _url: str) -> int:
        return 0


def test_flow_summary_public_dataframe_keeps_derived_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        assert {"BOARD_CODE", "INDEX_CODE", "MUTUAL_TYPE"} <= set(params["columns"].split(","))
        assert params["reportName"] == "RPT_MUTUAL_QUOTA"
        assert params["pageSize"] == "2000"
        assert "netBuyAmt~07~BOARD_CODE" in params["quoteColumns"]
        return {
            "code": 0,
            "result": {
                "count": 1,
                "pages": 1,
                "data": [
                    {
                        "TRADE_DATE": "2026-12-03 00:00:00",
                        "MUTUAL_TYPE_NAME": "沪港通",
                        "BOARD_CODE": "HSGT",
                        "INDEX_CODE": "000001",
                        "MUTUAL_TYPE": "001",
                        "netBuyAmt": 12500,
                        "INDEX_f3": -0.03,
                        "f104": 1184,
                    }
                ],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    frame = em.df_stock_connect_em(StockConnectQuery(dataset="flow_summary"), Settings())
    assert frame.iloc[0]["net_buy"] == 12500
    assert frame.iloc[0]["index_change_pct"] == -0.03
    assert frame.iloc[0]["up_count"] == 1184
    assert "BOARD_CODE" not in frame.columns
    assert len(client.calls) == 1


def test_public_daily_holdings_blank_dates_use_latest_trade_date(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        if params["pageSize"] == "1":
            return {
                "code": 0,
                "result": {
                    "count": 1,
                    "pages": 1,
                    "data": [{"TRADE_DATE": "2026-11-12 00:00:00"}],
                },
            }
        assert "(TRADE_DATE='2026-11-12')" in params["filter"]
        return {
            "code": 0,
            "result": {
                "count": 1,
                "pages": 1,
                "data": [
                    {
                        "SECURITY_CODE": "00700",
                        "TRADE_DATE": "2026-11-12 00:00:00",
                    }
                ],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    page = em.stock_connect_em(
        StockConnectQuery(dataset="daily_holdings", market="south"),
        Settings(),
    )
    assert page.total == len(page.items) == 1
    assert [call["pageSize"] for call in client.calls] == ["1", "1000"]


@pytest.mark.parametrize("kind, 上游", [("bank", "银行Ⅱ"), ("securities", "证券Ⅱ")])
def test_public_pledge_passes_correct_filter_and_percentage(
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    上游: str,
) -> None:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        assert params["reportName"] == "RPT_GDZY_ZYJG_SUM"
        assert params["filter"] == f'(PFORG_TYPE="{上游}")'
        assert "PFORG_TYPE" in params["columns"].split(",")
        return {
            "code": 0,
            "result": {
                "count": 1,
                "pages": 1,
                "data": [
                    {
                        "SECURITY_NAME_ABBR": "测试机构",
                        "WARNING_STATE_1_RATE": 0.65,
                        "WARNING_STATE_2_RATE": 0.1,
                        "WARNING_STATE_3_RATE": 0.25,
                    }
                ],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    frame = em.df_pledge_data_em(
        PledgeQuery(dataset="institutions", institution_type=kind),
        Settings(),
    )
    assert frame.iloc[0]["institution"] == "测试机构"
    assert list(frame.iloc[0][["below_warning_ratio", "warning_ratio", "closeout_ratio"]]) == [
        65,
        10,
        25,
    ]


def test_public_shareholder_dataframe_merges_pages_with_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        assert params["reportName"] == "RPT_HOLDERNUM_DET"
        assert params["filter"] == "(END_DATE='2026-09-30')"
        assert params["pageSize"] == "500"
        page_number = int(params["pageNumber"])
        return {
            "code": 0,
            "result": {
                "count": 501,
                "pages": 2,
                "data": [
                    {
                        "SECURITY_CODE": f"{i:06d}",
                        "HOLDER_NUM": 100 + i,
                        "END_DATE": "2026-09-30 00:00:00",
                    }
                    for i in range((page_number - 1) * 500, min(page_number * 500, 501))
                ],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    frame = em.df_shareholder_data_em(
        ShareholderQuery(dataset="count", report_date="20260930"),
        Settings(),
        {"code": "代码"},
    )
    assert len(frame) == 501
    assert list(frame.columns)[:3] == ["代码", "name", "report_date"]
    assert frame.iloc[0]["代码"] == "000000"
    assert frame.iloc[-1]["代码"] == "000500"
    assert frame.iloc[-1]["holder_count"] == 600
    assert frame.iloc[-1]["report_date"] == "2026-09-30"
    assert [call["pageNumber"] for call in client.calls] == ["1", "2"]


def test_public_shareholder_blank_period_with_code_uses_latest_lookup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        if params["pageSize"] == "1":
            assert params["columns"] == "END_DATE"
            return {
                "code": 0,
                "result": {
                    "count": 1,
                    "pages": 1,
                    "data": [{"END_DATE": "2026-09-30 00:00:00"}],
                },
            }
        assert "(END_DATE='2026-09-30')" in params["filter"]
        return {
            "code": 0,
            "result": {
                "count": 1,
                "pages": 1,
                "data": [
                    {
                        "SECURITY_CODE": "600519",
                        "SECURITY_NAME_ABBR": "贵州茅台",
                        "HOLDER_NAME": "测试股东",
                        "HOLDER_NEWTYPE": "个人",
                        "RANK": 1,
                        "END_DATE": "2026-09-30 00:00:00",
                        "HOLD_NUM": 100,
                        "HOLD_NUM_CHANGE": 10,
                        "HOLD_RATIO_CHANGE": 1.0,
                        "HOLDNUM_CHANGE_NAME": "新进",
                        "HOLDER_MARKET_CAP": 1000,
                        "NOTICE_DATE": "2026-10-01 00:00:00",
                    }
                ],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    page = em.shareholder_data_em(ShareholderQuery(code="600519"), Settings())
    assert page.total == len(page.items) == 1
    assert page.items[0].as_dict()["code"] == "600519"
    assert len(client.calls) == 2


def test_public_shareholder_market_blank_period_uses_last_quarter_end(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = datacenter.report_period(None)
    calls: list[dict[str, Any]] = []

    def respond(params: dict[str, Any]) -> dict[str, Any]:
        calls.append(params)
        assert params["pageSize"] == "50"
        assert f"(END_DATE='{expected}')" in params["filter"]
        return {
            "code": 0,
            "result": {
                "count": 1,
                "pages": 1,
                "data": [
                    {
                        "SECURITY_CODE": "600519",
                        "SECURITY_NAME_ABBR": "贵州茅台",
                        "HOLDER_NAME": "测试股东",
                        "HOLDER_NEWTYPE": "个人",
                        "RANK": 1,
                        "END_DATE": f"{expected} 00:00:00",
                        "HOLD_NUM": 100,
                        "HOLD_NUM_CHANGE": 10,
                        "HOLD_RATIO_CHANGE": 1.0,
                        "HOLDNUM_CHANGE_NAME": "新进",
                        "HOLDER_MARKET_CAP": 1000,
                        "NOTICE_DATE": "2026-10-01 00:00:00",
                    }
                ],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    page = em.shareholder_data_em(ShareholderQuery(), Settings())
    assert page.total == len(page.items) == 1
    assert len(calls) == 1


def test_public_shareholder_limit_stops_extra_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        assert params["pageSize"] == "50"
        page_number = int(params["pageNumber"])
        return {
            "code": 0,
            "result": {
                "count": 1000,
                "pages": 20,
                "data": [
                    {
                        "SECURITY_CODE": f"{i:06d}",
                        "SECURITY_NAME_ABBR": "测试",
                        "END_DATE": "2026-09-30 00:00:00",
                    }
                    for i in range((page_number - 1) * 50, min(page_number * 50, 1000))
                ],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    page = em.shareholder_data_em(
        ShareholderQuery(dataset="holdings", report_date="20260930", limit=3),
        Settings(),
    )
    assert len(page.items) == 3
    assert page.total == 1000
    assert [call["pageNumber"] for call in client.calls] == ["1"]


def _notice(number: int) -> dict[str, Any]:
    return {
        "art_code": f"AN{number:08d}",
        "title": f"公告 {number}",
        "notice_date": "2026-01-01 00:00:00",
        "columns": [{"column_name": "财务报告"}],
        "codes": [{"ann_type": "A", "stock_code": "600519", "short_name": "贵州茅台"}],
    }


@pytest.mark.parametrize(
    "total, expected_pages", [(0, [1]), (100, [1]), (101, [1, 2]), (201, [1, 2, 3])]
)
def test_public_notice_pagination_and_dataframe(
    monkeypatch: pytest.MonkeyPatch,
    total: int,
    expected_pages: list[int],
) -> None:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        page = int(params["page_index"])
        assert params["page_size"] == "100"
        assert params["stock_list"] == "600519" and params["f_node"] == "1"
        assert params["begin_time"] == params["end_time"] == "2026-01-01"
        return {
            "success": 1,
            "data": {
                "total_hits": total,
                "list": [_notice(i) for i in range((page - 1) * 100, min(page * 100, total))],
            },
        }

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    query = StockNoticeQuery(code="600519", notice_type="财务报告", end_date="20260101")
    page = em.stock_notices_em(query, Settings())
    assert page.total == len(page.items) == total
    assert [int(call["page_index"]) for call in client.calls] == expected_pages
    assert [notice.title for notice in page.items] == [f"公告 {i}" for i in range(total)]
    frame = to_stock_notices_dataframe(page)
    assert list(frame.columns) == ["代码", "名称", "公告标题", "公告类型", "公告日期", "网址"]
    assert len(frame) == total
    client.calls.clear()
    renamed = em.df_stock_notices_em(query, Settings(), {"title": "标题"})
    assert list(renamed.columns) == ["代码", "名称", "标题", "公告类型", "公告日期", "网址"]
    assert [int(call["page_index"]) for call in client.calls] == expected_pages
    if total:
        assert renamed.iloc[-1]["标题"] == f"公告 {total - 1}"
        assert renamed.iloc[0]["公告日期"] == "2026-01-01"
        assert renamed.iloc[0]["网址"].endswith("/600519/AN00000000.html")
    else:
        assert frame.empty and renamed.empty


def test_empty_notice_dataframe_keeps_schema() -> None:
    assert list(to_stock_notices_dataframe(ReportPage(total=0, items=())).columns) == [
        "代码",
        "名称",
        "公告标题",
        "公告类型",
        "公告日期",
        "网址",
    ]


def test_notice_blank_dates_use_latest_day(monkeypatch: pytest.MonkeyPatch) -> None:
    def item(number: int, date: str) -> dict[str, Any]:
        return {
            "art_code": f"AN{number:08d}",
            "title": f"公告 {number}",
            "notice_date": f"{date} 00:00:00",
            "columns": [{"column_name": "财务报告"}],
            "codes": [{"ann_type": "A", "stock_code": "600519", "short_name": "贵州茅台"}],
        }

    def respond(params: dict[str, Any]) -> dict[str, Any]:
        if "begin_time" not in params:
            return {
                "success": 1,
                "data": {
                    "total_hits": 3,
                    "list": [item(1, "2026-01-02"), item(2, "2026-01-01")],
                },
            }
        assert params["begin_time"] == params["end_time"] == "2026-01-02"
        return {"success": 1, "data": {"total_hits": 1, "list": [item(1, "2026-01-02")]}}

    client = OfflineClient(respond)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    page = em.stock_notices_em(StockNoticeQuery(), Settings())
    assert page.total == len(page.items) == 1
    assert [call.get("begin_time") for call in client.calls] == [None, "2026-01-02"]


def _paged_client(total: int, pages: int, rows: dict[int, list[dict[str, Any]]]) -> OfflineClient:
    def respond(params: dict[str, Any]) -> dict[str, Any]:
        return {
            "code": 0,
            "result": {
                "count": total,
                "pages": pages,
                "data": rows.get(int(params["pageNumber"]), []),
            },
        }

    return OfflineClient(respond)


def _shareholder_rows(start: int, count: int) -> list[dict[str, Any]]:
    return [{"SECURITY_CODE": f"{index:06d}"} for index in range(start, start + count)]


def test_strict_request_rejects_missing_response_column() -> None:
    request = shareholder_request(ShareholderQuery(dataset="count", report_date="20260930"))
    row = _request_row(request, {"SECURITY_CODE": "600519"})
    del row["HOLDER_NUM"]
    with pytest.raises(InvalidContentError, match="HOLDER_NUM"):
        request.mapper(row)


def test_strict_pagination_rejects_missing_page_without_identity() -> None:
    request = replace(
        shareholder_request(ShareholderQuery(dataset="count", report_date="20260930")),
        page_size=2,
    )
    client = _paged_client(3, 2, {1: _shareholder_rows(0, 2), 2: []})
    with pytest.raises(IncompleteReportError, match="第 2 页条数"):
        fetch_report(client, request)
    assert len(client.calls) == 4


def test_strict_pagination_rejects_exact_duplicate_page() -> None:
    request = replace(
        shareholder_request(ShareholderQuery(dataset="holdings", report_date="20260930", limit=0)),
        page_size=2,
    )
    rows = _shareholder_rows(0, 2)
    client = _paged_client(4, 2, {1: rows, 2: rows})
    with pytest.raises(IncompleteReportError, match="完全相同的原始行"):
        fetch_report(client, request)
    assert len(client.calls) == 4


def test_strict_pagination_checks_limit_prefix() -> None:
    request = replace(
        shareholder_request(ShareholderQuery(dataset="holdings", report_date="20260930", limit=3)),
        page_size=2,
    )
    client = _paged_client(10, 5, {1: _shareholder_rows(0, 2), 2: []})
    with pytest.raises(IncompleteReportError, match="第 2 页条数"):
        fetch_report(client, request)


def test_strict_pagination_accepts_limit_prefix() -> None:
    request = replace(
        shareholder_request(ShareholderQuery(dataset="holdings", report_date="20260930", limit=3)),
        page_size=2,
    )
    client = _paged_client(
        10,
        5,
        {1: _shareholder_rows(0, 2), 2: _shareholder_rows(2, 2)},
    )
    page = fetch_report(client, request)
    assert page.total == 10
    assert len(page.items) == 3


def test_strict_pagination_accepts_complete_result() -> None:
    request = replace(
        shareholder_request(ShareholderQuery(dataset="count", report_date="20260930")),
        page_size=2,
    )
    client = _paged_client(3, 2, {1: _shareholder_rows(0, 2), 2: _shareholder_rows(2, 1)})
    page = fetch_report(client, request)
    assert page.total == len(page.items) == 3


def test_unified_requests_enable_strict_pagination() -> None:
    requests = [
        *(
            shareholder_request(ShareholderQuery(dataset=name))
            for name in (
                "count",
                "holdings",
                "free_holdings",
                "holder_change",
                "holder_analysis",
                "holder_statistics",
                "holder_teamwork",
            )
        ),
        *(
            pledge_request(PledgeQuery(dataset=name))
            for name in (
                "profile",
                "ratio",
                "details",
                "industry",
                "institutions",
            )
        ),
        stock_connect_request(StockConnectQuery(dataset="flow_history", market="north")),
        stock_connect_request(StockConnectQuery(dataset="flow_summary", market="north")),
        stock_connect_request(StockConnectQuery(dataset="daily_holdings", market="south")),
        stock_connect_request(StockConnectQuery(dataset="institution_statistics", market="north")),
        stock_connect_request(StockConnectQuery(dataset="individual_history", code="600519")),
        stock_connect_request(StockConnectQuery(dataset="individual_detail", code="600519")),
    ]
    assert all(request.strict_pagination for request in requests)


@pytest.mark.parametrize(
    "builder,query,field",
    [
        (shareholder_request, ShareholderQuery(dataset=None), "dataset"),
        (shareholder_request, ShareholderQuery(holder_type=123), "holder_type"),
        (shareholder_request, ShareholderQuery(change_type=None), "change_type"),
        (shareholder_request, ShareholderQuery(report_date=False), "report_date"),
        (shareholder_request, ShareholderQuery(code=0), "code"),
        (shareholder_request, ShareholderQuery(limit=1.5), "limit"),
        (shareholder_request, ShareholderQuery(limit=True), "limit"),
        (pledge_request, PledgeQuery(dataset=None), "dataset"),
        (pledge_request, PledgeQuery(institution_type=None), "institution_type"),
        (pledge_request, PledgeQuery(date=False), "date"),
        (pledge_request, PledgeQuery(code=0), "code"),
        (stock_connect_request, StockConnectQuery(dataset=None), "dataset"),
        (stock_connect_request, StockConnectQuery(market=None), "market"),
        (stock_connect_request, StockConnectQuery(code=0), "code"),
        (stock_connect_request, StockConnectQuery(start_date=False), "start_date"),
        (stock_notice_request, StockNoticeQuery(code=0), "code"),
        (stock_notice_request, StockNoticeQuery(notice_type=[]), "notice_type"),
    ],
)
def test_unified_queries_reject_non_text_fields(builder, query, field) -> None:
    with pytest.raises(ValueError, match=field):
        builder(query)
