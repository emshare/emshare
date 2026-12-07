"""A 股分红配送预案和个股历史分红（数据中心 RPT_SHAREBONUS_DET）。

目标地址：https://data.eastmoney.com/yjfp/
字段样本：tests/fixtures/eastmoney/corporate_actions.json（2026-12-07 在线上游响应，保留请求 / 原始行 / 响应哈希）
限量：上游全列报表，自动翻完全部页
最近人工校验：2026-12-07（在线响应与字段映射复核）
"""

from em.channels.eastmoney.datacenter import (
    all_columns_record_request,
    dash_date,
    day,
    number,
    pct_of_ratio,
    report_period,
    required_text,
    safe_value,
    text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockDividendQuery

_RAW_COLUMNS = (
    "SECUCODE",
    "SECURITY_NAME_ABBR",
    "SECURITY_INNER_CODE",
    "ORG_CODE",
    "SECURITY_CODE",
    "BONUS_IT_RATIO",
    "BONUS_RATIO",
    "IT_RATIO",
    "PRETAX_BONUS_RMB",
    "PLAN_NOTICE_DATE",
    "EQUITY_RECORD_DATE",
    "EX_DIVIDEND_DATE",
    "REPORT_DATE",
    "ASSIGN_PROGRESS",
    "IMPL_PLAN_PROFILE",
    "NOTICE_DATE",
    "MARKET_TYPE",
    "EX_DIVIDEND_DAYS",
    "IS_KCB",
    "BASIC_EPS",
    "BVPS",
    "PER_CAPITAL_RESERVE",
    "PER_UNASSIGN_PROFIT",
    "PNP_YOY_RATIO",
    "TOTAL_SHARES",
    "PUBLISH_DATE",
    "DIVIDENT_RATIO",
    "D10_CLOSE_ADJCHRATE",
    "BD10_CLOSE_ADJCHRATE",
    "D30_CLOSE_ADJCHRATE",
)

_REPORT_FIELDS = (
    ("code", 4, required_text),
    ("name", 1, required_text),
    ("total_bonus_ratio", 5, number),
    ("stock_bonus_ratio", 6, number),
    ("transfer_ratio", 7, number),
    ("cash_dividend_ratio", 8, number),
    ("dividend_yield", 26, pct_of_ratio),
    ("eps", 19, number),
    ("bps", 20, number),
    ("reserve_per_share", 21, number),
    ("undistributed_profit_per_share", 22, number),
    ("net_profit_yoy", 23, number),
    ("total_shares", 24, number),
    ("plan_notice_date", 9, day),
    ("record_date", 10, day),
    ("ex_dividend_date", 11, day),
    ("progress", 13, text),
    ("latest_notice_date", 15, day),
)

_DETAIL_FIELDS = (
    ("report_date", 12, day),
    ("performance_notice_date", 25, day),
    ("total_bonus_ratio", 5, number),
    ("stock_bonus_ratio", 6, number),
    ("transfer_ratio", 7, number),
    ("cash_dividend_ratio", 8, number),
    ("cash_dividend_desc", 14, text),
    ("dividend_yield", 26, pct_of_ratio),
    ("eps", 19, number),
    ("bps", 20, number),
    ("reserve_per_share", 21, number),
    ("undistributed_profit_per_share", 22, number),
    ("net_profit_yoy", 23, number),
    ("total_shares", 24, number),
    ("plan_notice_date", 9, day),
    ("record_date", 10, day),
    ("ex_dividend_date", 11, day),
    ("progress", 13, text),
    ("latest_notice_date", 15, day),
)


def stock_dividend_request(query: StockDividendQuery) -> DatacenterRequest[DataRecord]:
    validate_text_query(query)
    if query.dataset == "report":
        if query.report_date:
            period = dash_date(query.report_date, "report_date")
            if period[5:] not in ("06-30", "12-31"):
                raise ValueError("report_date 必须是半年末或年末（0630 / 1231）")
        else:
            period = report_period(None)
            if period.endswith("-03-31"):
                period = f"{int(period[:4]) - 1}-12-31"
            elif period.endswith("-09-30"):
                period = period[:4] + "-06-30"
        return all_columns_record_request(
            "RPT_SHAREBONUS_DET",
            _REPORT_FIELDS,
            raw_columns=_RAW_COLUMNS,
            filter=f"(REPORT_DATE='{period}')",
            sort=(("PLAN_NOTICE_DATE", -1), ("SECURITY_CODE", 1), ("REPORT_DATE", -1)),
            identity_columns=("SECURITY_CODE", "REPORT_DATE"),
        )
    if query.dataset == "detail":
        code = safe_value(query.code or "", "code")
        if len(code) != 6 or not code.isdigit():
            raise ValueError(f"detail dataset 需要 6 位 A 股 code，收到 {query.code!r}")
        return all_columns_record_request(
            "RPT_SHAREBONUS_DET",
            _DETAIL_FIELDS,
            raw_columns=_RAW_COLUMNS,
            filter=f'(SECURITY_CODE="{code}")',
            sort=(("REPORT_DATE", -1), ("PLAN_NOTICE_DATE", -1)),
            identity_columns=("SECURITY_CODE", "REPORT_DATE"),
        )
    raise ValueError(f"dataset 必须是 report 或 detail，收到 {query.dataset!r}")


__all__ = ["stock_dividend_request"]
