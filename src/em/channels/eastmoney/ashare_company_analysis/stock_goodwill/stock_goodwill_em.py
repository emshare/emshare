"""A 股商誉专题（东方财富数据中心），覆盖个股明细、行业、市场概况与减值预期。

目标地址：https://data.eastmoney.com/sy/ https://data.eastmoney.com/sy/scqx.html
字段样本：tests/fixtures/eastmoney/stock_goodwill_peer.json（goodwill_* 案例）
限量：数据中心单页最多 500 条，自动翻完全部页；report_date 留空取最新报告期，market 不使用报告期
最近人工校验：2026-12-12
"""

from __future__ import annotations

from em.channels.eastmoney.datacenter import (
    Column,
    day,
    integer,
    number,
    on,
    pct_of_ratio,
    record_request,
    report_period,
    required_text,
    text,
    validate_optional_text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockGoodwillQuery

DETAIL_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("market", "TRADE_BOARD", text),
    Column("org_code", "ORG_CODE", text),
    Column("listing_date", "LISTING_DATE", day),
    Column("industry", "INDUSTRY_CFT", text),
    Column("industry_code", "INDUSTRY_CFTCODE", text),
    Column("report_date", "REPORT_DATE", day),
    Column("notice_date", "NOTICE_DATE", day),
    Column("goodwill", "GOODWILL", number),
    Column("previous_goodwill", "GOODWILL_PRE", number),
    Column("goodwill_change", "GOODWILL_CHANGE", number),
    Column("net_assets", "SUMSHEQUITY", number),
    Column("goodwill_ratio", "SUMSHEQUITY_RATIO", pct_of_ratio),
    Column("net_profit", "PARENTNETPROFIT", number),
    Column("net_profit_change_pct", "PNP_CHANGE_RATIO", pct_of_ratio),
    Column("net_profit_yoy_pct", "PNP_YOY_RATIO", pct_of_ratio),
)

INDUSTRY_FIELDS = (
    Column("report_date", "REPORT_DATE", day),
    Column("industry_name", "INDUSTRY_NAME", required_text),
    Column("industry_code", "INDUSTRY_CODE", text),
    Column("company_count", "ORG_NUM", integer),
    Column("goodwill", "GOODWILL", number),
    Column("goodwill_change", "GOODWILL_CHANGE", number),
    Column("net_assets", "SUMSHEQUITY", number),
    Column("goodwill_ratio", "SUMSHEQUITY_RATIO", pct_of_ratio),
    Column("net_profit", "PARENTNETPROFIT", number),
    Column("net_profit_change_pct", "PNP_CHANGE_RATIO", pct_of_ratio),
)

MARKET_FIELDS = (
    Column("market", "TRADE_BOARD", required_text),
    Column("report_date", "REPORT_DATE", day),
    Column("goodwill", "GOODWILL", number),
    Column("goodwill_change", "GOODWILL_CHANGE", number),
    Column("net_assets", "SUMSHEQUITY", number),
    Column("goodwill_ratio", "SUMSHEQUITY_RATIO", pct_of_ratio),
    Column("net_assets_change_pct", "SUMSHEQUITY_CHANGE_RATIO", pct_of_ratio),
    Column("net_profit", "PARENTNETPROFIT", number),
    Column("net_profit_change_pct", "PNP_CHANGE_RATIO", pct_of_ratio),
    Column("goodwill_state", "GOODWILL_STATE", text),
    Column("impairment_state", "IMPAIRMENT_STATE", text),
)

FORECAST_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("org_code", "ORG_CODE", text),
    Column("market", "TRADE_MARKET", text),
    Column("industry", "INDUSTRY_NAME", text),
    Column("notice_date", "NOTICE_DATE", day),
    Column("report_date", "REPORT_DATE", day),
    Column("predict_period", "PREDICT_PERIOD", text),
    Column("forecast_report_date", "PE_REPORT_DATE", day),
    Column("newest_report_date", "NEWEST_REPORT_DATE", day),
    Column("predict_net_profit_lower", "PREDICT_NETPROFIT_LOWER", number),
    Column("predict_net_profit_upper", "PREDICT_NETPROFIT_UPPER", number),
    Column("change_upper_pct", "PERFORM_CHANGE_UPPER", number),
    Column("change_lower_pct", "PERFORM_CHANGE_LOWER", number),
    Column("forecast_summary", "PERFORM_CHANGE", text),
    Column("forecast_reason", "PERFORM_CHANGE_EXPLAIN", text),
    Column("forecast_type", "PREDICT_TYPE", text),
    Column("same_period_report_date", "PE_SAMEREPORT_DATE", day),
    Column("same_period_net_profit", "PE_SAMEREPORT_NETPROFIT", number),
    Column("net_profit", "NETPROFIT", number),
    Column("goodwill", "PE_GOODWILL", number),
    Column("newest_goodwill", "NEWEST_GOODWILL", number),
    # 同一公司可能按多个行业层级重复返回；保留行业代码便于区分真实记录。
    Column("industry_code", "INDUSTRY_CODE", text),
)

_DATASETS = {"detail", "industry", "market", "forecast"}

__all__ = [
    "DETAIL_FIELDS",
    "FORECAST_FIELDS",
    "INDUSTRY_FIELDS",
    "MARKET_FIELDS",
    "stock_goodwill_request",
]


def stock_goodwill_request(query: StockGoodwillQuery) -> DatacenterRequest[DataRecord]:
    """按 dataset 构造商誉请求；有报告期的报表留空时先取最新报告期。"""
    validate_text_query(query)
    dataset = query.dataset
    if dataset not in _DATASETS:
        raise ValueError(f"未知商誉数据类型：{dataset}")
    validate_optional_text(query.report_date, "report_date")
    if dataset == "market":
        return record_request(
            "RPT_GOODWILL_MARKETSTATISTICS",
            MARKET_FIELDS,
            filter='((GOODWILL_STATE="1")( | IMPAIRMENT_STATE="1"))(TRADE_BOARD="all")',
            sort=(("REPORT_DATE", -1),),
            strict_pagination=True,
            identity_columns=("TRADE_BOARD", "REPORT_DATE"),
        )
    report = report_period(query.report_date) if query.report_date else None
    latest = "" if report else "REPORT_DATE"
    report_filter = on("REPORT_DATE", report) if report else ""
    if dataset == "detail":
        return record_request(
            "RPT_GOODWILL_STOCKDETAILS",
            DETAIL_FIELDS,
            filter=report_filter,
            sort=(("NOTICE_DATE", -1), ("SECURITY_CODE", -1)),
            latest_of=latest,
            strict_pagination=True,
            identity_columns=("SECURITY_CODE", "REPORT_DATE"),
        )
    if dataset == "industry":
        return record_request(
            "RPT_GOODWILL_INDUSTATISTICS",
            INDUSTRY_FIELDS,
            filter=report_filter,
            sort=(("SUMSHEQUITY_RATIO", -1),),
            latest_of=latest,
            strict_pagination=True,
            identity_columns=("INDUSTRY_CODE", "REPORT_DATE"),
        )
    return record_request(
        "RPT_GOODWILL_STOCKPREDICT",
        FORECAST_FIELDS,
        filter=report_filter,
        sort=(("NOTICE_DATE", -1), ("SECURITY_CODE", -1)),
        latest_of=latest,
        strict_pagination=True,
        # 上游对同一股票、同一行业代码会按行业层级名（Ⅱ/Ⅲ/一级）重复返回，
        # 身份必须带上 INDUSTRY_NAME，否则完整翻页会被误判为记录重复。
        identity_columns=("SECURITY_CODE", "REPORT_DATE", "INDUSTRY_CODE", "INDUSTRY_NAME"),
    )
