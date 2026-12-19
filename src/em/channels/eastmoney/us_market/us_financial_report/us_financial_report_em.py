"""东方财富美股三表（资产负债表/综合损益表/现金流量表 × 年报/单季报/累计季报）。

目标地址：https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx
字段样本：tests/fixtures/eastmoney/us_financial_report_live.json
限量：每页 500 条自动翻完全部页；按 REPORT 期与 STD_ITEM_CODE 排序，保留 REPORT 标签
最近人工校验：2026-12-18
"""

from __future__ import annotations

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    number,
    record_request,
    required_text,
    text,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.channels.eastmoney.us_market.us_datacenter import (
    fetch_us_datacenter_records,
    resolve_us_secucode,
    validate_us_ticker,
)
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import UsFinancialReportQuery

_REPORT_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("report_date", "REPORT_DATE", day),
    Column("report_type", "REPORT_TYPE", text),
    Column("report", "REPORT", required_text),
    Column("std_item_code", "STD_ITEM_CODE", required_text),
    Column("amount", "AMOUNT", number),
    Column("item_name", "ITEM_NAME", text),
)
_DATE_FILTERS = {
    "annual": '(DATE_TYPE_CODE="001")',
    "single": '(DATE_TYPE_CODE in ("003","006","007","008"))',
    "cumulative": '(DATE_TYPE_CODE in ("002","004"))',
}
_REPORT_NAMES = {
    "balance": "RPT_USF10_FN_BALANCE",
    "income": "RPT_USF10_FN_INCOME",
    "cashflow": "RPT_USSK_FN_CASHFLOW",
}
_DATASETS: dict[str, tuple[str, str]] = {
    f"{statement}_{period}": (
        _REPORT_NAMES[statement],
        _DATE_FILTERS[period],
    )
    for statement in ("balance", "income", "cashflow")
    for period in ("annual", "single", "cumulative")
}


def _validate(query: UsFinancialReportQuery) -> tuple[str, str]:
    dataset = query.dataset
    if not isinstance(dataset, str) or dataset not in _DATASETS:
        raise ValueError(
            f"未知美股三表数据集：{dataset!r}（仅支持 balance/income/cashflow 与 "
            "annual/single/cumulative 组合）"
        )
    return dataset, validate_us_ticker(query.code)


def _report_request(secucode: str, report: str, date_filter: str) -> DatacenterRequest[DataRecord]:
    return record_request(
        report,
        _REPORT_COLUMNS,
        filter=f'(SECUCODE="{secucode}"){date_filter}',
        sort=(("STD_ITEM_CODE", 1), ("REPORT_DATE", -1)),
        page_size=config.DATACENTER_PAGE_SIZE,
        identity_columns=(
            "SECUCODE",
            "DATE_TYPE_CODE",
            "REPORT_DATE",
            "STD_ITEM_CODE",
        ),
        strict_pagination=True,
        host=config.SECURITIES_DATACENTER_HOST,
        path=config.SECURITIES_DATACENTER_PATH,
        source="SECURITIES",
        client="PC",
        version=config.US_F10_DATACENTER_VERSION,
    )


def fetch_us_financial_report(
    client: HttpClient, query: UsFinancialReportQuery | None = None
) -> DataRecordPage:
    """按 ticker 与 dataset 读取美股三表；先经 profile 解析 SECUCODE。"""
    query = query or UsFinancialReportQuery()
    dataset, code = _validate(query)
    report, date_filter = _DATASETS[dataset]
    secucode = resolve_us_secucode(client, code)
    page = fetch_us_datacenter_records(client, _report_request(secucode, report, date_filter))
    return DataRecordPage(page.fields, page.total, page.items)


__all__ = ["fetch_us_financial_report"]
