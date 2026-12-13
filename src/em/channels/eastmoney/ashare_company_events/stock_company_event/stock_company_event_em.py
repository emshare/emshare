"""公司动态、重大合同与券商业绩月报（东方财富数据中心），按 dataset 选择报表。

目标地址：https://data.eastmoney.com/gsrl/gsdt.html https://data.eastmoney.com/zdht/mx.html https://data.eastmoney.com/other/qsjy.html
字段样本：tests/fixtures/eastmoney/stock_issuance_events.json（各 dataset 前两条）
限量：数据中心单页最多 500 条，自动翻完全部页；calendar 未给日期时先取最近交易日，major_contract 两端留空取最近一年
最近人工校验：2026-12-11
"""

from __future__ import annotations

from datetime import date, timedelta

from em.channels.eastmoney.datacenter import (
    Column,
    beijing_today,
    between,
    dash_date,
    date_span,
    day,
    number,
    on,
    record_request,
    required_text,
    text,
    validate_optional_text,
    validate_required_text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockCompanyEventQuery

CALENDAR_FIELDS = (
    Column("trade_date", "TRADE_DATE", day),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", text),
    Column("event_type", "EVENT_TYPE", text),
    Column("event_code", "EVENT_CODE", text),
    Column("content", "EVENT_CONTENT", text),
)

CONTRACT_FIELDS = (
    Column("code", "SECURITYCODE", required_text),
    Column("name", "SECURITYSHORTNAME", text),
    Column("contract_name", "CONTRACTNAME", text),
    Column("contract_type", "CONTRACTTYPENAME", text),
    Column("counterparty", "COUNTERPARTY", text),
    Column("counterparty_relation", "COUNTERPARTYRELNAME", text),
    Column("signatory", "SIGNATORY", text),
    Column("signatory_relation", "SIGNATORYRELNAME", text),
    Column("amount", "AMOUNTS", number),
    Column("year", "YEAR", text),
    Column("sign_date", "SIGNDATE", day),
    Column("notice_date", "DIM_RDATE", day),
    Column("update_date", "UPDATEDATE", day),
    Column("content", "CONTENTS", text),
    Column("effect", "SIGNEFFECT", text),
    Column("is_abolished", "ISABOLISHED", text),
    Column("remark", "REMARK", text),
    Column("recent_1d_change_pct", "RCHANGE1DC", number),
    Column("recent_20d_change_pct", "RCHANGE20DC", number),
    Column("last_year_revenue", "SNDYYSR", number),
    Column("operating_revenue", "OPERATEREVE", number),
    Column("amount_to_revenue_pct", "ZSNDYYSRBL", number),
)

BROKER_MONTHLY_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("end_date", "END_DATE", day),
    Column("net_profit", "NETPROFIT", number),
    Column("net_profit_yoy", "NP_YOY", number),
    Column("net_profit_qoq", "NP_QOQ", number),
    Column("accum_net_profit", "ACCUMPROFIT", number),
    Column("accum_net_profit_yoy", "ACCUMPROFIT_YOY", number),
    Column("operating_income", "OPERATE_INCOME", number),
    Column("operating_income_yoy", "OI_YOY", number),
    Column("operating_income_qoq", "OI_QOQ", number),
    Column("accum_operating_income", "ACCUMOI", number),
    Column("accum_operating_income_yoy", "ACCUMOI_YOY", number),
    Column("net_assets", "NET_ASSETS", number),
    Column("net_assets_yoy", "NA_YOY", number),
)

_DATASETS = {"calendar", "major_contract", "broker_monthly"}

__all__ = [
    "BROKER_MONTHLY_FIELDS",
    "CALENDAR_FIELDS",
    "CONTRACT_FIELDS",
    "stock_company_event_request",
]


def _contract_span(query: StockCompanyEventQuery) -> tuple[str, str]:
    """重大合同日期范围：两端留空取最近一年；单边留空沿用 ``date_span`` 规则。"""
    span = date_span(query.start_date, query.end_date)
    if span is not None:
        return span
    last = beijing_today()
    first = (date.fromisoformat(last) - timedelta(days=365)).isoformat()
    return first, last


def stock_company_event_request(
    query: StockCompanyEventQuery,
) -> DatacenterRequest[DataRecord]:
    """按 dataset 构造公司事件请求；calendar / broker_monthly 未给日期时取最新可用日期。"""
    validate_text_query(query)
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset not in _DATASETS:
        raise ValueError(f"未知公司事件类型：{dataset}")
    validate_optional_text(query.date, "date")
    validate_optional_text(query.start_date, "start_date")
    validate_optional_text(query.end_date, "end_date")
    if dataset == "calendar":
        return record_request(
            "RPT_ORGOP_ALL",
            CALENDAR_FIELDS,
            filter=on("TRADE_DATE", dash_date(query.date)) if query.date else "",
            sort=(("SECURITY_CODE", 1),),
            latest_of="" if query.date else "TRADE_DATE",
            strict_pagination=True,
            identity_columns=("SECURITY_CODE", "EVENT_TYPE", "EVENT_CONTENT"),
        )
    if dataset == "major_contract":
        first, last = _contract_span(query)
        return record_request(
            "RPTA_WEB_ZDHT_LIST",
            CONTRACT_FIELDS,
            filter=between("DIM_RDATE", first, last),
            sort=(("DIM_RDATE", -1),),
            strict_pagination=True,
            identity_columns=(
                "DIM_SCODE",
                "DIM_RDATE",
                "CONTRACTNAME",
                "COUNTERPARTY",
                "AMOUNTS",
            ),
        )
    return record_request(
        "RPT_PERFORMANCE",
        BROKER_MONTHLY_FIELDS,
        filter=on("END_DATE", dash_date(query.date)) if query.date else "",
        sort=(("END_DATE", -1), ("SECURITY_CODE", 1)),
        latest_of="" if query.date else "END_DATE",
        strict_pagination=True,
        identity_columns=("SECURITY_CODE", "END_DATE"),
    )
