"""单只股票历史市值与估值（数据中心 RPT_VALUEANALYSIS_DET）。

目标地址：https://data.eastmoney.com/gzfx/detail/300766.html
字段样本：tests/fixtures/eastmoney/corporate_actions.json（2026-12-07 在线上游响应，保留请求 / 原始行 / 响应哈希）
限量：上游全列报表，自动翻完全部页
最近人工校验：2026-12-07（在线响应与字段映射复核）
"""

from em.channels.eastmoney.datacenter import (
    Column,
    between,
    date_span,
    day,
    number,
    record_request,
    safe_value,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockValuationQuery

_FIELDS = (
    Column("date", "TRADE_DATE", day),
    Column("close", "CLOSE_PRICE", number),
    Column("change_pct", "CHANGE_RATE", number),
    Column("market_cap", "TOTAL_MARKET_CAP", number),
    Column("float_market_cap", "NOTLIMITED_MARKETCAP_A", number),
    Column("total_shares", "TOTAL_SHARES", number),
    Column("float_shares", "FREE_SHARES_A", number),
    Column("pe_ttm", "PE_TTM", number),
    Column("pe_static", "PE_LAR", number),
    Column("pb", "PB_MRQ", number),
    Column("peg", "PEG_CAR", number),
    Column("pcf", "PCF_OCF_TTM", number),
    Column("ps", "PS_TTM", number),
)


def stock_valuation_request(query: StockValuationQuery) -> DatacenterRequest[DataRecord]:
    validate_text_query(query)
    code = safe_value(query.code, "code")
    if len(code) != 6 or not code.isdigit():
        raise ValueError(f"code 必须是 6 位 A 股代码，收到 {query.code!r}")
    span = date_span(query.start_date, query.end_date)
    filter_text = f'(SECURITY_CODE="{code}")' + (between("TRADE_DATE", *span) if span else "")
    return record_request(
        "RPT_VALUEANALYSIS_DET",
        _FIELDS,
        filter=filter_text,
        sort=(("TRADE_DATE", -1),),
        identity_columns=("SECURITY_CODE", "TRADE_DATE"),
    )


__all__ = ["stock_valuation_request"]
