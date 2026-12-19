"""东方财富港股历史主要指标：年度与全部报告期，币种用同报告期摘要覆盖。

目标地址：https://emweb.securities.eastmoney.com/PC_HKF10/NewFinancialAnalysis/index?type=web&code=00700
字段样本：tests/fixtures/eastmoney/hk_financial_indicator_live.json（年度与报告期案例）
限量：每页 500 条自动翻完全部页；年度过滤 DATE_TYPE_CODE=001，报告期不按类型过滤
最近人工校验：2026-12-18
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    number,
    required_text,
    text,
    validate_required_text,
)
from em.channels.eastmoney.hk_market.hk_datacenter import (
    fetch_datacenter_records,
    fetch_hk_report_currencies,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import HkFinancialIndicatorQuery

_DATASETS = {"annual", "period"}
_CODE_RE = re.compile(r"^\d{5}$")


@dataclass(frozen=True)
class HkFinancialIndicatorRequest:
    """港股历史指标请求句柄：dataset（annual / period）与 5 位港股代码。"""

    dataset: str
    code: str


_INDICATOR_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("org_code", "ORG_CODE", text),
    Column("report_date", "REPORT_DATE", day),
    Column("date_type_code", "DATE_TYPE_CODE", text),
    Column("per_netcash_operate", "PER_NETCASH_OPERATE", number),
    Column("per_oi", "PER_OI", number),
    Column("bps", "BPS", number),
    Column("basic_eps", "BASIC_EPS", number),
    Column("diluted_eps", "DILUTED_EPS", number),
    Column("operate_income", "OPERATE_INCOME", number),
    Column("operate_income_yoy", "OPERATE_INCOME_YOY", number),
    Column("gross_profit", "GROSS_PROFIT", number),
    Column("gross_profit_yoy", "GROSS_PROFIT_YOY", number),
    Column("holder_profit", "HOLDER_PROFIT", number),
    Column("holder_profit_yoy", "HOLDER_PROFIT_YOY", number),
    Column("gross_profit_ratio", "GROSS_PROFIT_RATIO", number),
    Column("eps_ttm", "EPS_TTM", number),
    Column("operate_income_qoq", "OPERATE_INCOME_QOQ", number),
    Column("net_profit_ratio", "NET_PROFIT_RATIO", number),
    Column("roe_avg", "ROE_AVG", number),
    Column("gross_profit_qoq", "GROSS_PROFIT_QOQ", number),
    Column("roa", "ROA", number),
    Column("holder_profit_qoq", "HOLDER_PROFIT_QOQ", number),
    Column("roe_yearly", "ROE_YEARLY", number),
    Column("roic_yearly", "ROIC_YEARLY", number),
    Column("tax_ebt", "TAX_EBT", number),
    Column("ocf_sales", "OCF_SALES", number),
    Column("debt_asset_ratio", "DEBT_ASSET_RATIO", number),
    Column("current_ratio", "CURRENT_RATIO", number),
    Column("currentdebt_debt", "CURRENTDEBT_DEBT", number),
    Column("start_date", "START_DATE", day),
    Column("fiscal_year", "FISCAL_YEAR", text),
    Column("is_cny_code", "IS_CNY_CODE", text),
)

_RAW_FIELDS = tuple(column.field for column in _INDICATOR_COLUMNS)
_FINAL_FIELDS = (*_RAW_FIELDS[:-1], "currency", _RAW_FIELDS[-1])


def _validate(query: HkFinancialIndicatorQuery) -> tuple[str, str]:
    dataset = validate_required_text(query.dataset, "dataset")
    code = validate_required_text(query.code, "code")
    if dataset not in _DATASETS:
        raise ValueError(f"未知港股历史指标数据集：{dataset!r}")
    if not _CODE_RE.fullmatch(code):
        raise ValueError(f"code 必须是 5 位港股代码（保留前导零），收到 {code!r}")
    return dataset, code


def _map_row(row: dict[str, Any]) -> DataRecord:
    missing = [column.source for column in _INDICATOR_COLUMNS if column.source not in row]
    if missing:
        raise InvalidContentError(f"港股历史指标响应缺少字段：{', '.join(map(str, missing))}")
    values: list[Any] = []
    for column in _INDICATOR_COLUMNS:
        values.append(column.convert(row.get(str(column.source))))
    return DataRecord(_RAW_FIELDS, tuple(values))


def _indicator_request(dataset: str, code: str) -> DatacenterRequest[DataRecord]:
    filter_text = f'(SECUCODE="{code}.HK")'
    if dataset == "annual":
        filter_text += '(DATE_TYPE_CODE="001")'
    return DatacenterRequest(
        report="RPT_HKF10_FN_MAININDICATOR",
        columns=("HKF10_FN_MAININDICATOR",),
        mapper=_map_row,
        filter=filter_text,
        sort_columns=("STD_REPORT_DATE",),
        sort_types=(-1,),
        result_fields=_RAW_FIELDS,
        page_size=config.DATACENTER_PAGE_SIZE,
        identity_columns=("DATE_TYPE_CODE", "REPORT_DATE"),
        host=config.SECURITIES_DATACENTER_HOST,
        path=config.SECURITIES_DATACENTER_PATH,
        source="F10",
        client="PC",
        version=config.F10_DATACENTER_VERSION,
    )


def hk_financial_indicator_request(query: HkFinancialIndicatorQuery) -> HkFinancialIndicatorRequest:
    """校验并构造港股历史指标请求。"""
    dataset, code = _validate(query)
    return HkFinancialIndicatorRequest(dataset=dataset, code=code)


def fetch_hk_financial_indicator_request(
    client: HttpClient, request: HkFinancialIndicatorRequest
) -> DataRecordPage:
    """按已校验请求读取港股历史主要指标，并用摘要币种覆盖。"""
    page = fetch_datacenter_records(client, _indicator_request(request.dataset, request.code))
    if not page.items:
        return DataRecordPage(_FINAL_FIELDS, 0, ())
    currencies = fetch_hk_report_currencies(client, request.code)
    items: list[DataRecord] = []
    for item in page.items:
        report_date = item.as_dict().get("report_date")
        currency = currencies.get(str(report_date))
        if currency is None:
            raise InvalidContentError(f"港股财报摘要缺少报告期 {report_date!r} 的币种")
        items.append(
            DataRecord(
                _FINAL_FIELDS,
                (*item.values[:-1], currency, item.values[-1]),
            )
        )
    return DataRecordPage(_FINAL_FIELDS, page.total, tuple(items))


def fetch_hk_financial_indicator(
    client: HttpClient, query: HkFinancialIndicatorQuery
) -> DataRecordPage:
    """兼容入口：校验查询后读取港股历史主要指标。"""
    return fetch_hk_financial_indicator_request(client, hk_financial_indicator_request(query))


__all__ = [
    "HkFinancialIndicatorRequest",
    "fetch_hk_financial_indicator",
    "fetch_hk_financial_indicator_request",
    "hk_financial_indicator_request",
]
