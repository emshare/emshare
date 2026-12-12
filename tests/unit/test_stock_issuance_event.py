"""发行与公司事件接口的请求构造与参数校验。"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from em.channels.eastmoney.ashare_company_events.stock_company_event import (
    stock_company_event_em as company_event_module,
)
from em.channels.eastmoney.ashare_company_events.stock_company_event.stock_company_event_em import (
    stock_company_event_request,
)
from em.channels.eastmoney.ashare_issuance.stock_issuance.stock_issuance_em import (
    APPLY_BJ_FIELDS,
    APPLY_FIELDS,
    stock_issuance_request,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.domain.queries import StockCompanyEventQuery, StockIssuanceQuery

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/stock_issuance_events.json"


def test_apply_routes_shanghai_and_beijing_to_different_reports() -> None:
    sh = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="sh"))
    assert sh.report == "RPTA_APP_IPOAPPLY"
    assert 'TRADE_MARKET_CODE in ("069001001001","069001001003","069001001006")' in sh.filter
    assert sh.identity_columns == ("SECURITY_CODE",)

    bj = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="bj"))
    assert bj.report == "RPT_NEEQ_ISSUEINFO_LIST"
    assert bj.identity_columns == ("SECURITY_CODE",)
    assert tuple(bj.result_fields) == tuple(column.field for column in APPLY_BJ_FIELDS)


def test_apply_bj_keeps_same_output_fields_as_main_report() -> None:
    main = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="all"))
    bj = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="bj"))
    assert main.result_fields == bj.result_fields
    assert "ipo_yield" in main.result_fields
    assert tuple(column.field for column in APPLY_FIELDS) == main.result_fields


def test_apply_covers_offer_and_subscription_fields() -> None:
    """申购覆盖上市/发行、网上与网下申购、首日表现与北交所资金指标；两报表同序。"""
    fields = tuple(column.field for column in APPLY_FIELDS)
    assert len(fields) == 44
    assert fields[:9] == (
        "code",
        "name",
        "market",
        "apply_code",
        "apply_date",
        "result_date",
        "ballot_num_date",
        "ballot_pay_date",
        "listing_date",
    )
    assert {
        "issue_shares",
        "online_apply_upper",
        "top_apply_market_cap",
        "issue_pe",
        "online_valid_shares",
        "online_valid_accounts",
        "online_oversubscribe",
        "offline_lottery_rate",
        "offline_valid_shares",
        "offline_valid_accounts",
        "offline_oversubscribe",
        "inquiry_multiple",
        "offline_quote_count",
        "first_day_open_premium_pct",
        "first_day_high_change_pct",
        "first_day_average_price",
        "profit_per_lot",
        "apply_fund_upper",
        "apply_fund_100",
        "profit_per_100_shares",
        "annualized_return_pct",
        "apply_fund",
        "apply_account_count",
        "fund_lock_days",
    } <= set(fields)
    assert tuple(column.field for column in APPLY_BJ_FIELDS) == fields


@pytest.mark.parametrize(
    ("case", "share_field", "wan_units"),
    [
        ("issuance_apply", "ISSUE_NUM", True),
        ("issuance_apply_bj", "EXPECT_ISSUE_NUM", False),
    ],
)
def test_apply_normalizes_units_from_real_response(
    case: str, share_field: str, wan_units: bool
) -> None:
    """沪深发行总数为万股、顶格市值为万元；北交所同名列已是股，不能重复放大。"""
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))[case]
    request = replace(stock_issuance_request(StockIssuanceQuery(**sample["query"])), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    raw_rows = sample["response"]["result"]["data"]
    factor = 10_000 if wan_units else 1
    scaled = {"issue_shares": share_field}
    plain = {
        "online_apply_upper": "ONLINE_APPLY_UPPER" if wan_units else "APPLY_NUM_UPPER",
        "issue_pe": "AFTER_ISSUE_PE" if wan_units else "ISSUE_PE_RATIO",
        "latest_price": "LATELY_PRICE" if wan_units else "NEWEST_PRICE",
        "inquiry_multiple": "INITIAL_MULTIPLE",
        "first_day_average_price": "LD_AVERAGE_PRICE" if wan_units else "AVERAGE_PRICE",
    }
    if wan_units:
        scaled.update(
            {
                "top_apply_market_cap": "TOP_APPLY_MARKETCAP",
                "online_valid_shares": "ONLINE_VA_SHARES",
                "offline_valid_shares": "OFFLINE_VATS",
            }
        )
        plain.update(
            {
                "online_valid_accounts": "ONLINE_VA_NUM",
                "offline_quote_count": "OFFLINE_EP_OBJECT",
                "profit_per_lot": "PROFIT",
                "first_day_high_change_pct": "LD_HIGH_CHANG",
            }
        )
    else:
        plain.update(
            {
                "apply_fund_upper": "APPLY_AMT_UPPER",
                "apply_fund_100": "APPLY_AMT_100",
                "profit_per_100_shares": "PER_SHARES_INCOME",
                "annualized_return_pct": "CAPTURE_PROFIT",
                "apply_fund": "VA_AMT",
                "apply_account_count": "ORG_VAN",
                "fund_lock_days": "TAKE_UP_TIME",
            }
        )
    for item, row in zip(chunk.items, raw_rows, strict=True):
        record = item.as_dict()
        for field, source in scaled.items():
            value = row[source]
            assert record[field] == (None if value is None else pytest.approx(value * factor))
        for field, source in plain.items():
            value = row[source]
            assert record[field] == (None if value is None else pytest.approx(value))
        listing = row["LISTING_DATE" if wan_units else "SELECT_LISTING_DATE"]
        assert record["listing_date"] == (None if listing is None else listing[:10])
        if not wan_units:
            for field in (
                "top_apply_market_cap",
                "online_valid_shares",
                "offline_valid_shares",
                "offline_lottery_rate",
                "online_valid_accounts",
                "offline_quote_count",
                "ipo_yield",
                "profit_per_lot",
                "first_day_high_change_pct",
            ):
                assert record[field] is None


def test_apply_bj_funding_metrics_match_real_values() -> None:
    """北交所资金申购指标可用原始列复算：顶格资金、稳获百股资金、每百股获利与年化收益。"""
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))["issuance_apply_bj"]
    request = replace(stock_issuance_request(StockIssuanceQuery(**sample["query"])), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    raw_rows = sample["response"]["result"]["data"]
    checked = 0
    for item, row in zip(chunk.items, raw_rows, strict=True):
        record = item.as_dict()
        issue_price = row["ISSUE_PRICE"]
        assert record["apply_fund_upper"] == pytest.approx(
            row["APPLY_NUM_UPPER"] * issue_price, rel=1e-9
        )
        assert record["apply_fund"] == pytest.approx(
            row["ONLINE_ISSUE_NUM"] / (row["ONLINE_ISSUE_LWR"] / 100) * issue_price, rel=1e-3
        )
        assert record["apply_fund_100"] == pytest.approx(
            100 / (row["ONLINE_ISSUE_LWR"] / 100) * issue_price, rel=1e-3
        )
        if row["PER_SHARES_INCOME"] is None:
            continue
        checked += 1
        assert record["profit_per_100_shares"] == pytest.approx(
            (row["AVERAGE_PRICE"] - issue_price) * 100, rel=1e-6
        )
        assert record["annualized_return_pct"] == pytest.approx(
            row["PER_SHARES_INCOME"] / row["APPLY_AMT_100"] * 365 / row["TAKE_UP_TIME"] * 100,
            rel=1e-4,
        )
    assert checked >= 1


def test_unknown_market_falls_back_to_all() -> None:
    request = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="unknown"))
    assert request.filter == "(APPLY_DATE>'2010-01-01')"


def test_register_market_filters() -> None:
    bj = stock_issuance_request(StockIssuanceQuery(dataset="register", market="bj"))
    assert bj.report == "RPT_IPO_INFOALLNEW"
    assert bj.filter == '(PREDICT_LISTING_MARKET="北交所")'
    assert bj.identity_columns == ("SECURITY_CODE",)


def test_allotment_and_seasoned_issue_identity() -> None:
    allotment = stock_issuance_request(StockIssuanceQuery(dataset="allotment"))
    seasoned = stock_issuance_request(StockIssuanceQuery(dataset="seasoned_issue"))
    assert allotment.report == "RPT_IPO_ALLOTMENT"
    assert seasoned.report == "RPT_SEO_DETAIL"
    assert allotment.identity_columns == ("FINANCE_CODE",)
    assert seasoned.identity_columns == ("FINANCE_CODE",)


def test_unknown_issuance_dataset_raises() -> None:
    with pytest.raises(ValueError, match="未知发行数据类型"):
        stock_issuance_request(StockIssuanceQuery(dataset="unknown"))


def test_calendar_without_date_uses_latest_trade_date() -> None:
    request = stock_company_event_request(StockCompanyEventQuery(dataset="calendar"))
    assert request.latest_of == "TRADE_DATE"
    assert request.filter == ""
    assert request.identity_columns == ("SECURITY_CODE", "EVENT_TYPE", "EVENT_CONTENT")


def test_calendar_with_date_filters_that_day() -> None:
    request = stock_company_event_request(
        StockCompanyEventQuery(dataset="calendar", date="20261210")
    )
    assert request.latest_of == ""
    assert "(TRADE_DATE='2026-12-10')" in request.filter


def test_broker_monthly_without_date_uses_latest_end_date() -> None:
    request = stock_company_event_request(StockCompanyEventQuery(dataset="broker_monthly"))
    assert request.report == "RPT_PERFORMANCE"
    assert request.latest_of == "END_DATE"


def test_contract_defaults_to_last_year(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(company_event_module, "beijing_today", lambda: "2026-12-11")
    request = stock_company_event_request(StockCompanyEventQuery(dataset="major_contract"))
    assert "(DIM_RDATE>='2025-12-11')" in request.filter
    assert "(DIM_RDATE<='2026-12-11')" in request.filter


def test_contract_explicit_range() -> None:
    request = stock_company_event_request(
        StockCompanyEventQuery(dataset="major_contract", start_date="20261201", end_date="20261211")
    )
    assert "(DIM_RDATE>='2026-12-01')" in request.filter
    assert "(DIM_RDATE<='2026-12-11')" in request.filter


def test_invalid_date_and_unknown_event_dataset_raise() -> None:
    with pytest.raises(ValueError, match="date"):
        stock_company_event_request(StockCompanyEventQuery(dataset="calendar", date="2026-12-10"))
    with pytest.raises(ValueError, match="未知公司事件类型"):
        stock_company_event_request(StockCompanyEventQuery(dataset="unknown"))
