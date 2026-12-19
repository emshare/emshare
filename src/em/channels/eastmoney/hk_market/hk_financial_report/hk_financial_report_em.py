"""东方财富港股三表：资产负债表、利润表与现金流量表（年度 / 全部报告期）。

目标地址：https://emweb.securities.eastmoney.com/PC_HKF10/FinancialAnalysis/index?type=web&code=00700
字段样本：tests/fixtures/eastmoney/hk_financial_report_live.json（六个 dataset 案例）
限量：每页 500 条自动翻完全部页；年度过滤 DATE_TYPE_CODE=001，报告期不按类型过滤
最近人工校验：2026-12-18
"""

from __future__ import annotations

import re

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    number,
    required_text,
    text,
    validate_required_text,
)
from em.channels.eastmoney.hk_market.hk_datacenter import f10_record_request
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import HkFinancialReportQuery

_DATASETS = {
    "balance_annual",
    "balance_period",
    "income_annual",
    "income_period",
    "cashflow_annual",
    "cashflow_period",
}
_CODE_RE = re.compile(r"^\d{5}$")

_BALANCE_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("org_code", "ORG_CODE", text),
    Column("report_date", "REPORT_DATE", day),
    Column("date_type_code", "DATE_TYPE_CODE", text),
    Column("fiscal_year", "FISCAL_YEAR", text),
    Column("std_item_code", "STD_ITEM_CODE", required_text),
    Column("std_item_name", "STD_ITEM_NAME", text),
    Column("amount", "AMOUNT", number),
    Column("std_report_date", "STD_REPORT_DATE", day),
)

_FLOW_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("org_code", "ORG_CODE", text),
    Column("report_date", "REPORT_DATE", day),
    Column("date_type_code", "DATE_TYPE_CODE", text),
    Column("fiscal_year", "FISCAL_YEAR", text),
    Column("start_date", "START_DATE", day),
    Column("std_item_code", "STD_ITEM_CODE", required_text),
    Column("std_item_name", "STD_ITEM_NAME", text),
    Column("amount", "AMOUNT", number),
)

_SPECS = {
    "balance_annual": ("RPT_HKF10_FN_BALANCE_PC", _BALANCE_COLUMNS, True),
    "balance_period": ("RPT_HKF10_FN_BALANCE_PC", _BALANCE_COLUMNS, False),
    "income_annual": ("RPT_HKF10_FN_INCOME_PC", _FLOW_COLUMNS, True),
    "income_period": ("RPT_HKF10_FN_INCOME_PC", _FLOW_COLUMNS, False),
    "cashflow_annual": ("RPT_HKF10_FN_CASHFLOW_PC", _FLOW_COLUMNS, True),
    "cashflow_period": ("RPT_HKF10_FN_CASHFLOW_PC", _FLOW_COLUMNS, False),
}


def hk_financial_report_request(query: HkFinancialReportQuery) -> DatacenterRequest[DataRecord]:
    """构造港股三表单页请求；按 dataset 选择报表、字段与年度/报告期过滤。"""
    dataset = validate_required_text(query.dataset, "dataset")
    code = validate_required_text(query.code, "code")
    if dataset not in _DATASETS:
        raise ValueError(f"未知港股三表数据集：{dataset!r}")
    if not _CODE_RE.fullmatch(code):
        raise ValueError(f"code 必须是 5 位港股代码（保留前导零），收到 {code!r}")
    report, columns, annual = _SPECS[dataset]
    filter_text = f'(SECUCODE="{code}.HK")'
    if annual:
        filter_text += '(DATE_TYPE_CODE="001")'
    return f10_record_request(
        report,
        columns,
        filter=filter_text,
        sort=(("REPORT_DATE", -1), ("STD_ITEM_CODE", 1)),
        page_size=config.DATACENTER_PAGE_SIZE,
        identity_columns=("DATE_TYPE_CODE", "REPORT_DATE", "STD_ITEM_CODE"),
        strict_pagination=True,
    )


__all__ = ["hk_financial_report_request"]
