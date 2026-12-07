"""A 股停复牌记录（数据中心 RPT_CUSTOM_SUSPEND_DATA_INTERFACE）。

目标地址：https://data.eastmoney.com/tfpxx/
字段样本：tests/fixtures/eastmoney/corporate_actions.json（2026-12-07 在线上游响应，保留请求 / 原始行 / 响应哈希）
限量：上游全列报表，自动翻完全部页
最近人工校验：2026-12-07（在线响应与字段映射复核）
"""

from em.channels.eastmoney.datacenter import (
    all_columns_record_request,
    beijing_today,
    dash_date,
    day,
    equals,
    required_text,
    text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockSuspensionQuery

_RAW_COLUMNS = (
    "SECURITY_CODE",
    "SECURITY_NAME_ABBR",
    "SUSPEND_START_TIME",
    "SUSPEND_END_TIME",
    "SUSPEND_EXPIRE",
    "SUSPEND_REASON",
    "TRADE_MARKET",
    "SUSPEND_START_DATE",
    "PREDICT_RESUME_DATE",
    "TRADE_MARKET_CODE",
    "SECURITY_TYPE_CODE",
    "SECUCODE",
)

_FIELDS = (
    ("code", 0, required_text),
    ("name", 1, text),
    ("suspend_start_date", 2, day),
    ("suspend_end_date", 3, day),
    ("duration", 4, text),
    ("reason", 5, text),
    ("market", 6, text),
    ("expected_resume_date", 8, day),
)


def stock_suspension_request(query: StockSuspensionQuery) -> DatacenterRequest[DataRecord]:
    validate_text_query(query)
    date = dash_date(query.date, "date") if query.date else beijing_today()
    # DATETIME 是本表必填的特殊参数，单独使用会混入查询日之后才开始的停牌。
    # 保留上游当日预计复牌的事件，并在上游排除未来才开始的停牌，确保分页总数一致。
    date_filter = f"(DATETIME='{date}')(SUSPEND_START_DATE<='{date}')"
    return all_columns_record_request(
        "RPT_CUSTOM_SUSPEND_DATA_INTERFACE",
        _FIELDS,
        raw_columns=_RAW_COLUMNS,
        filter=equals("MARKET", "全部") + date_filter,
        sort=(("SUSPEND_START_DATE", -1),),
        identity_columns=("SECURITY_CODE", "SUSPEND_START_TIME"),
    )


__all__ = ["stock_suspension_request"]
