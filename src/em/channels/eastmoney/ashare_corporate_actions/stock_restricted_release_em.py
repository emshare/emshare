"""A 股限售股解禁日历、个股解禁批次和股东明细。

目标地址：https://data.eastmoney.com/dxf/marketStatistics.html
字段样本：tests/fixtures/eastmoney/corporate_actions.json（2026-12-06 在线上游响应，保留请求 / 原始行 / 响应哈希）
限量：数据中心自动翻完全部页
最近人工校验：2026-12-06（在线响应与字段映射复核）
"""

from em.channels.eastmoney.datacenter import (
    Column,
    beijing_today,
    between,
    dash_date,
    date_span,
    day,
    equals,
    from_wan,
    number,
    record_request,
    required_text,
    safe_value,
    text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockRestrictedReleaseQuery

_MARKETS = {
    "全部股票": "000300",
    "沪市A股": "000001",
    "科创板": "000688",
    "深市A股": "399001",
    "创业板": "399006",
    "京市A股": "999999",
}

_SUMMARY_FIELDS = (
    Column("free_date", "FREE_DATE", day),
    Column("company_count", "LIFT_ORG_NUM", number),
    Column("planned_shares", "PLAN_LIFT_NUM", from_wan),
    Column("actual_shares", "LIFT_NUM", from_wan),
    Column("actual_market_value", "MARKET_CAP", from_wan),
    Column("index_price", "f2", number),
    Column("index_change_pct", "f3", number),
)

_DETAIL_COLUMNS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("free_date", "FREE_DATE", day),
    Column("category", "FREE_SHARES_TYPE", text),
    Column("planned_shares", "ABLE_FREE_SHARES", from_wan),
    Column("actual_shares", "CURRENT_FREE_SHARES", from_wan),
    Column("actual_market_value", "LIFT_MARKET_CAP", from_wan),
    Column("float_market_cap_pct", "FREE_RATIO", number),
    Column("pre_free_close", "NEW", number),
    Column("change_before_20d", "B20_ADJCHRATE", number),
    Column("change_after_20d", "A20_ADJCHRATE", number),
)

_QUEUE_COLUMNS = (
    Column("free_date", "FREE_DATE", day),
    Column("shareholder_count", "BATCH_HOLDER_NUM", number),
    Column("planned_shares", "ABLE_FREE_SHARES", from_wan),
    Column("actual_shares", "CURRENT_FREE_SHARES", from_wan),
    Column("remaining_shares", "NON_FREE_SHARES", from_wan),
    Column("actual_market_value", "LIFT_MARKET_CAP", from_wan),
    Column("total_market_cap_pct", "TOTAL_RATIO", number),
    Column("float_market_cap_pct", "FREE_RATIO", number),
    Column("pre_free_close", "NEW", number),
    Column("category", "FREE_SHARES_TYPE", text),
    Column("change_before_20d", "B20_ADJCHRATE", number),
    Column("change_after_20d", "A20_ADJCHRATE", number),
)

_STOCKHOLDER_COLUMNS = (
    Column("holder_name", "LIMITED_HOLDER_NAME", text),
    Column("planned_shares", "ADD_LISTING_SHARES", number),
    Column("actual_shares", "ACTUAL_LISTED_SHARES", number),
    Column("market_value", "ADD_LISTING_CAP", number),
    Column("lock_months", "LOCK_MONTH", number),
    Column("remaining_shares", "RESIDUAL_LIMITED_SHARES", number),
    Column("category", "FREE_SHARES_TYPE", text),
    Column("progress", "PLAN_FEATURE", text),
)

_QUOTE_COLUMNS = "f2~03~INDEX_CODE,f3~03~INDEX_CODE,f124~03~INDEX_CODE"


def _code(value: str | None) -> str:
    code = safe_value(value or "", "code")
    if len(code) != 6 or not code.isdigit():
        raise ValueError(f"该 dataset 需要 6 位 A 股 code，收到 {value!r}")
    return code


def stock_restricted_release_request(
    query: StockRestrictedReleaseQuery,
) -> DatacenterRequest[DataRecord]:
    validate_text_query(query)
    if query.dataset == "summary":
        market_code = _MARKETS.get(query.market)
        if market_code is None:
            raise ValueError(f"market 必须是 {', '.join(_MARKETS)}，收到 {query.market!r}")
        market_filter = equals("INDEX_CODE", market_code)
        span = date_span(query.start_date, query.end_date)
        filter_text = market_filter + (between("FREE_DATE", *span) if span else "")
        return record_request(
            "RPT_LIFTDAY_STA",
            _SUMMARY_FIELDS[:5],
            derived_columns=_SUMMARY_FIELDS[5:],
            filter=filter_text,
            sort=(("FREE_DATE", 1),),
            quote_columns=_QUOTE_COLUMNS,
            identity_columns=("INDEX_CODE", "FREE_DATE"),
            latest_of="" if span else "FREE_DATE",
            latest_filter=(
                market_filter + f"(FREE_DATE<='{beijing_today()}')" if not span else None
            ),
        )
    if query.dataset == "detail":
        span = date_span(query.start_date, query.end_date)
        filter_text = between("FREE_DATE", *span) if span else ""
        return record_request(
            "RPT_LIFT_STAGE",
            _DETAIL_COLUMNS,
            filter=filter_text,
            sort=(("FREE_DATE", 1), ("CURRENT_FREE_SHARES", 1)),
            latest_of="" if span else "FREE_DATE",
            latest_filter=f"(FREE_DATE<='{beijing_today()}')" if not span else None,
            identity_columns=("SECURITY_CODE", "FREE_DATE", "FREE_SHARES_TYPE"),
        )
    if query.dataset == "queue":
        code = _code(query.code)
        return record_request(
            "RPT_LIFT_STAGE",
            _QUEUE_COLUMNS,
            filter=f'(SECURITY_CODE="{code}")',
            sort=(("FREE_DATE", -1),),
            identity_columns=("SECURITY_CODE", "FREE_DATE", "FREE_SHARES_TYPE"),
        )
    if query.dataset == "stockholders":
        code = _code(query.code)
        free_date = dash_date(query.free_date, "free_date") if query.free_date else None
        if free_date is None:
            raise ValueError("stockholders dataset 需要 free_date（YYYYMMDD）")
        return record_request(
            "RPT_LIFT_GD",
            _STOCKHOLDER_COLUMNS,
            filter=f"(SECURITY_CODE=\"{code}\")(FREE_DATE='{free_date}')",
            sort=(("ADD_LISTING_SHARES", -1),),
            identity_columns=("SECURITY_CODE", "FREE_DATE", "HOLDER_CODE", "FREE_SHARES_TYPE"),
        )
    raise ValueError(
        f"dataset 必须是 summary、detail、queue 或 stockholders，收到 {query.dataset!r}"
    )


__all__ = ["stock_restricted_release_request"]
