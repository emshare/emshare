"""公司行动与估值报表的请求构造和字段映射（纯本地，不触网）。"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

import em
from em.channels.eastmoney.ashare_corporate_actions.stock_dividend.stock_dividend_em import (
    stock_dividend_request,
)
from em.channels.eastmoney.ashare_corporate_actions.stock_repurchase.stock_repurchase_em import (
    stock_repurchase_request,
)
from em.channels.eastmoney.ashare_corporate_actions.stock_restricted_release.stock_restricted_release_em import (
    stock_restricted_release_request,
)
from em.channels.eastmoney.ashare_corporate_actions.stock_suspension.stock_suspension_em import (
    stock_suspension_request,
)
from em.channels.eastmoney.ashare_stocks.stock_valuation.stock_valuation_em import (
    stock_valuation_request,
)
from em.core.errors import InvalidContentError
from em.domain.queries import (
    StockDividendQuery,
    StockRepurchaseQuery,
    StockRestrictedReleaseQuery,
    StockSuspensionQuery,
    StockValuationQuery,
)

_FIXTURE = json.loads(
    gzip.decompress(
        (
            Path(__file__).resolve().parents[1]
            / "fixtures/eastmoney/corporate_actions_regression.json.gz"
        ).read_bytes()
    )
)


def _raw_row(key: str) -> dict[str, object]:
    """直接使用在线原始行，禁止在此拼造文档示例。"""
    return _FIXTURE[key]["response"]["result"]["data"][0]


def test_new_interfaces_are_exported() -> None:
    for name in (
        "stock_valuation_em",
        "df_stock_valuation_em",
        "stock_dividend_em",
        "df_stock_dividend_em",
        "stock_repurchase_em",
        "df_stock_repurchase_em",
        "stock_restricted_release_em",
        "df_stock_restricted_release_em",
        "stock_suspension_em",
        "df_stock_suspension_em",
    ):
        assert name in em.__all__
        assert callable(getattr(em, name))


def test_valuation_uses_named_columns_and_validates_code() -> None:
    request = stock_valuation_request(StockValuationQuery(code="300766"))
    assert request.report == "RPT_VALUEANALYSIS_DET"
    assert request.filter == '(SECURITY_CODE="300766")'
    assert request.sort_columns == ("TRADE_DATE",)
    assert request.columns == (
        "TRADE_DATE",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "TOTAL_MARKET_CAP",
        "NOTLIMITED_MARKETCAP_A",
        "TOTAL_SHARES",
        "FREE_SHARES_A",
        "PE_TTM",
        "PE_LAR",
        "PB_MRQ",
        "PEG_CAR",
        "PCF_OCF_TTM",
        "PS_TTM",
        "SECURITY_CODE",
    )
    row = request.mapper(_raw_row("valuation"))
    assert row.as_dict()["date"] == "2026-12-04"
    assert row.as_dict()["close"] == 19.37
    assert row.as_dict()["market_cap"] == 8_544_000_329.41

    with pytest.raises(ValueError, match="6 位"):
        stock_valuation_request(StockValuationQuery(code="30076x"))


def test_dividend_report_maps_raw_all_columns() -> None:
    request = stock_dividend_request(StockDividendQuery(dataset="report", report_date="20251231"))
    assert request.report == "RPT_SHAREBONUS_DET"
    assert request.filter == "(REPORT_DATE='2025-12-31')"
    row = request.mapper(_raw_row("dividend_report"))
    assert row.as_dict() == {
        "code": "300789",
        "name": "唐源电气",
        "total_bonus_ratio": None,
        "stock_bonus_ratio": None,
        "transfer_ratio": None,
        "cash_dividend_ratio": 1.3,
        "dividend_yield": 0.7869249395,
        "eps": 0.1826,
        "bps": 7.2348696712,
        "reserve_per_share": 2.319500415008,
        "undistributed_profit_per_share": 3.594296837413,
        "net_profit_yoy": -63.975626454047,
        "total_shares": 143_849_057.0,
        "plan_notice_date": "2026-06-30",
        "record_date": "2026-07-28",
        "ex_dividend_date": "2026-07-29",
        "progress": "实施分配",
        "latest_notice_date": "2026-07-21",
    }


def test_dividend_detail_maps_raw_columns_and_rejects_short_row() -> None:
    request = stock_dividend_request(StockDividendQuery(dataset="detail", code="600000"))
    assert request.filter == '(SECURITY_CODE="600000")'
    values = _raw_row("dividend_detail")
    item = request.mapper(values).as_dict()
    assert item["report_date"] == "2025-12-31"
    assert item["performance_notice_date"] == "2026-03-31"
    assert item["cash_dividend_desc"] == "10派4.20元(含税,扣税后3.78元)"
    assert item["plan_notice_date"] == "2026-03-31"
    assert item["dividend_yield"] == 4.5112781955
    # 同一份真实报表的另一个证券中，两种公告日期不同，能检出字段互换。
    other = request.mapper(_raw_row("dividend_report")).as_dict()
    assert other["performance_notice_date"] == "2026-04-29"
    assert other["plan_notice_date"] == "2026-06-30"
    with pytest.raises(InvalidContentError, match="列数变化"):
        request.mapper({"only": "one"})
    with pytest.raises(ValueError, match="6 位"):
        stock_dividend_request(StockDividendQuery(dataset="detail", code="60000"))


def test_repurchase_maps_status_and_dates() -> None:
    request = stock_repurchase_request(StockRepurchaseQuery())
    assert request.report == "RPTA_WEB_GETHGLIST_NEW"
    item = request.mapper(_raw_row("repurchase")).as_dict()
    assert item["code"] == "688797"
    assert item["name"] == "臻宝科技"
    assert item["progress"] == "董事会预案"
    assert item["start_date"] is None
    assert item["planned_amount_min"] == 80_000_000
    assert item["planned_amount_max"] == 120_000_000
    assert item["repurchased_shares"] is None
    assert item["repurchased_amount"] is None


def test_restricted_release_dataset_filters() -> None:
    summary = stock_restricted_release_request(
        StockRestrictedReleaseQuery(
            dataset="summary", market="创业板", start_date="20261201", end_date="20261205"
        )
    )
    assert summary.report == "RPT_LIFTDAY_STA"
    assert summary.filter == (
        "(INDEX_CODE=\"399006\")(FREE_DATE>='2026-12-01')(FREE_DATE<='2026-12-05')"
    )
    assert summary.latest_of == ""

    queue = stock_restricted_release_request(
        StockRestrictedReleaseQuery(dataset="queue", code="600000")
    )
    assert queue.report == "RPT_LIFT_STAGE"
    assert queue.filter == '(SECURITY_CODE="600000")'
    queue_item = queue.mapper(_raw_row("restricted_queue")).as_dict()
    assert queue_item["planned_shares"] == 1_248_316_498
    assert queue_item["actual_shares"] == 1_248_316_498
    assert queue_item["actual_market_value"] == 12_570_547_134.86

    detail = stock_restricted_release_request(
        StockRestrictedReleaseQuery(dataset="detail", start_date="20261201", end_date="20261201")
    )
    assert detail.filter == "(FREE_DATE>='2026-12-01')(FREE_DATE<='2026-12-01')"
    # 明确数值断言使用归档的真实证据；文档样本可随采集日刷新。
    detail_sample_query = StockRestrictedReleaseQuery(dataset="detail")
    detail_sample_request = stock_restricted_release_request(detail_sample_query)
    detail_sample_request = detail_sample_request.on_day(
        _FIXTURE["restricted_detail"]["resolved_date"]
    )
    detail_item = detail_sample_request.mapper(_raw_row("restricted_detail")).as_dict()
    assert detail_item["code"] == "920924"
    assert detail_item["planned_shares"] == 275_000
    assert detail_item["actual_shares"] == 143_750
    assert detail_item["actual_market_value"] == 2_149_062.5

    summary_sample_request = stock_restricted_release_request(
        StockRestrictedReleaseQuery(dataset="summary")
    ).on_day(_FIXTURE["restricted_summary"]["resolved_date"])
    summary_item = summary_sample_request.mapper(_raw_row("restricted_summary")).as_dict()
    assert summary_item["planned_shares"] == 104_922_724
    assert summary_item["actual_shares"] == 104_791_474
    assert summary_item["actual_market_value"] == 940_216_771.34
    assert summary_item["index_price"] == 4005.79
    assert summary_item["index_change_pct"] == -1.33

    stockholders = stock_restricted_release_request(
        StockRestrictedReleaseQuery(dataset="stockholders", code="600000", free_date="20200904")
    )
    assert stockholders.report == "RPT_LIFT_GD"
    assert stockholders.filter == "(SECURITY_CODE=\"600000\")(FREE_DATE='2020-09-04')"
    holder_item = stockholders.mapper(_raw_row("restricted_stockholders")).as_dict()
    assert holder_item["holder_name"] == "上海国际集团有限公司"
    assert holder_item["planned_shares"] == 842_003_367
    assert holder_item["market_value"] == 8_478_973_905.69

    with pytest.raises(ValueError, match="free_date"):
        stock_restricted_release_request(
            StockRestrictedReleaseQuery(dataset="stockholders", code="600000")
        )


def test_default_date_lookup_rejects_missing_date_field() -> None:
    request = stock_restricted_release_request(StockRestrictedReleaseQuery(dataset="detail"))
    with pytest.raises(InvalidContentError, match="默认日期响应缺少请求字段：FREE_DATE"):
        request.latest_lookup().mapper({})


def test_suspension_today_and_explicit_day_requests(monkeypatch) -> None:
    monkeypatch.setattr(
        "em.channels.eastmoney.ashare_corporate_actions.stock_suspension.stock_suspension_em.beijing_today",
        lambda: "2026-12-06",
    )
    today = stock_suspension_request(StockSuspensionQuery())
    assert today.report == "RPT_CUSTOM_SUSPEND_DATA_INTERFACE"
    assert today.filter == (
        "(MARKET=\"全部\")(DATETIME='2026-12-06')(SUSPEND_START_DATE<='2026-12-06')"
    )
    assert today.latest_of == ""

    dated = stock_suspension_request(StockSuspensionQuery(date="20261202"))
    assert dated.filter == (
        "(MARKET=\"全部\")(DATETIME='2026-12-02')(SUSPEND_START_DATE<='2026-12-02')"
    )
    assert dated.latest_of == ""
    item = dated.mapper(_raw_row("suspension")).as_dict()
    assert item["code"] == "000698"
    assert item["name"] == "ST沈化"
    assert item["suspend_start_date"] == "2026-12-02"
    assert item["expected_resume_date"] == "2026-12-03"

    with pytest.raises(ValueError, match="有效日期"):
        stock_suspension_request(StockSuspensionQuery(date="20260230"))
