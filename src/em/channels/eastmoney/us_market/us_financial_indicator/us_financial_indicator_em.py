"""东方财富美股历史主要指标（年报/单季报/累计季报，普通与下划线 ticker 双报表）。

目标地址：https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx
字段样本：tests/fixtures/eastmoney/us_financial_indicator_live.json
限量：每页 500 条自动翻完全部页；按 dataset 对应 DATE_TYPE_CODE 过滤
最近人工校验：2026-12-18
"""

from __future__ import annotations

from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import day, number, text
from em.channels.eastmoney.request import DatacenterRequest
from em.channels.eastmoney.us_market.us_datacenter import (
    US_INDICATOR_FIELDS,
    fetch_us_datacenter_records,
    resolve_us_secucode,
    validate_us_ticker,
)
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import UsFinancialIndicatorQuery

_DATASETS = {"annual", "single", "cumulative"}
_DATE_FILTERS = {
    "annual": '(DATE_TYPE_CODE="001")',
    "single": '(DATE_TYPE_CODE in ("003","006","007","008"))',
    "cumulative": '(DATE_TYPE_CODE in ("002","004"))',
}
_IMAIN_COLUMNS = (
    "ORG_CODE,SECURITY_CODE,SECUCODE,SECURITY_NAME_ABBR,SECURITY_INNER_CODE,"
    "STD_REPORT_DATE,REPORT_DATE,DATE_TYPE,DATE_TYPE_CODE,REPORT_TYPE,REPORT_DATA_TYPE,"
    "FISCAL_YEAR,START_DATE,NOTICE_DATE,ACCOUNT_STANDARD,ACCOUNT_STANDARD_NAME,CURRENCY,"
    "CURRENCY_NAME,ORGTYPE,TOTAL_INCOME,TOTAL_INCOME_YOY,PREMIUM_INCOME,PREMIUM_INCOME_YOY,"
    "PARENT_HOLDER_NETPROFIT,PARENT_HOLDER_NETPROFIT_YOY,BASIC_EPS_CS,BASIC_EPS_CS_YOY,"
    "DILUTED_EPS_CS,PAYOUT_RATIO,CAPITIAL_RATIO,ROE,ROE_YOY,ROA,ROA_YOY,DEBT_RATIO,"
    "DEBT_RATIO_YOY,EQUITY_RATIO"
)


def _validate(query: UsFinancialIndicatorQuery) -> tuple[str, str]:
    dataset = query.dataset
    if not isinstance(dataset, str) or dataset not in _DATASETS:
        raise ValueError(
            f"未知美股财务指标数据集：{dataset!r}（仅支持 annual / single / cumulative）"
        )
    return dataset, validate_us_ticker(query.code)


def _map_indicator_row(row: dict[str, Any]) -> DataRecord:
    is_imain = "ACCOUNT_STANDARD_NAME" in row or "TOTAL_INCOME" in row
    values: dict[str, Any] = dict.fromkeys(US_INDICATOR_FIELDS)
    values.update(
        {
            "secucode": text(row.get("SECUCODE")),
            "code": text(row.get("SECURITY_CODE")),
            "name": text(row.get("SECURITY_NAME_ABBR")),
            "org_code": text(row.get("ORG_CODE")),
            "inner_code": text(row.get("SECURITY_INNER_CODE")),
            "notice_date": day(row.get("NOTICE_DATE")),
            "start_date": day(row.get("START_DATE")),
            "report_date": day(row.get("REPORT_DATE")),
            "std_report_date": day(row.get("STD_REPORT_DATE")),
            "date_type": text(row.get("DATE_TYPE")),
            "date_type_code": text(row.get("DATE_TYPE_CODE")),
            "report_type": text(row.get("REPORT_TYPE")),
            "report_data_type": text(row.get("REPORT_DATA_TYPE")),
            "orgtype": text(row.get("ORGTYPE")),
            "parent_holder_netprofit": number(row.get("PARENT_HOLDER_NETPROFIT")),
            "parent_holder_netprofit_yoy": number(row.get("PARENT_HOLDER_NETPROFIT_YOY")),
            "roa": number(row.get("ROA")),
            "roa_yoy": number(row.get("ROA_YOY")),
            "equity_ratio": number(row.get("EQUITY_RATIO")),
        }
    )
    if is_imain:
        values.update(
            {
                "accounting_standard": text(row.get("ACCOUNT_STANDARD_NAME")),
                "accounting_standard_code": text(row.get("ACCOUNT_STANDARD")),
                "fiscal_year": text(row.get("FISCAL_YEAR")),
                "currency": text(row.get("CURRENCY_NAME")),
                "currency_code": text(row.get("CURRENCY")),
                "total_income": number(row.get("TOTAL_INCOME")),
                "total_income_yoy": number(row.get("TOTAL_INCOME_YOY")),
                "premium_income": number(row.get("PREMIUM_INCOME")),
                "premium_income_yoy": number(row.get("PREMIUM_INCOME_YOY")),
                "basic_eps": number(row.get("BASIC_EPS_CS")),
                "basic_eps_yoy": number(row.get("BASIC_EPS_CS_YOY")),
                "diluted_eps": number(row.get("DILUTED_EPS_CS")),
                "payout_ratio": number(row.get("PAYOUT_RATIO")),
                "capital_ratio": number(row.get("CAPITIAL_RATIO")),
                "roe": number(row.get("ROE")),
                "roe_yoy": number(row.get("ROE_YOY")),
                "debt_ratio": number(row.get("DEBT_RATIO")),
                "debt_ratio_yoy": number(row.get("DEBT_RATIO_YOY")),
            }
        )
    else:
        values.update(
            {
                "accounting_standard": text(row.get("ACCOUNTING_STANDARDS")),
                "fiscal_year": text(row.get("FINANCIAL_DATE")),
                "currency": text(row.get("CURRENCY")),
                "currency_code": text(row.get("CURRENCY_ABBR")),
                "operate_income": number(row.get("OPERATE_INCOME")),
                "operate_income_yoy": number(row.get("OPERATE_INCOME_YOY")),
                "gross_profit": number(row.get("GROSS_PROFIT")),
                "gross_profit_yoy": number(row.get("GROSS_PROFIT_YOY")),
                "gross_profit_ratio": number(row.get("GROSS_PROFIT_RATIO")),
                "net_profit_ratio": number(row.get("NET_PROFIT_RATIO")),
                "accounts_rece_tr": number(row.get("ACCOUNTS_RECE_TR")),
                "inventory_tr": number(row.get("INVENTORY_TR")),
                "total_assets_tr": number(row.get("TOTAL_ASSETS_TR")),
                "accounts_rece_tdays": number(row.get("ACCOUNTS_RECE_TDAYS")),
                "inventory_tdays": number(row.get("INVENTORY_TDAYS")),
                "total_assets_tdays": number(row.get("TOTAL_ASSETS_TDAYS")),
                "roe_avg": number(row.get("ROE_AVG")),
                "roe_avg_yoy": number(row.get("ROE_AVG_YOY")),
                "current_ratio": number(row.get("CURRENT_RATIO")),
                "speed_ratio": number(row.get("SPEED_RATIO")),
                "ocf_liqdebt": number(row.get("OCF_LIQDEBT")),
                "debt_asset_ratio": number(row.get("DEBT_ASSET_RATIO")),
                "debt_asset_ratio_yoy": number(row.get("DEBT_ASSET_RATIO_YOY")),
                "current_ratio_yoy": number(row.get("CURRENT_RATIO_YOY")),
                "speed_ratio_yoy": number(row.get("SPEED_RATIO_YOY")),
                "gross_profit_ratio_yoy": number(row.get("GROSS_PROFIT_RATIO_YOY")),
                "net_profit_ratio_yoy": number(row.get("NET_PROFIT_RATIO_YOY")),
                "basic_eps": number(row.get("BASIC_EPS")),
                "basic_eps_yoy": number(row.get("BASIC_EPS_YOY")),
                "diluted_eps": number(row.get("DILUTED_EPS")),
            }
        )
    return DataRecord(US_INDICATOR_FIELDS, tuple(values[f] for f in US_INDICATOR_FIELDS))


def _indicator_request(dataset: str, secucode: str) -> DatacenterRequest[DataRecord]:
    use_imain = "_" in secucode
    if use_imain:
        report = "RPT_USF10_FN_IMAININDICATOR"
        columns = tuple(part.strip() for part in _IMAIN_COLUMNS.split(","))
    else:
        report = "RPT_USF10_FN_GMAININDICATOR"
        # 上游以固定 token 请求普通企业主指标全列。
        columns = ("USF10_FN_GMAININDICATOR",)
    return DatacenterRequest(
        report=report,
        columns=columns,
        mapper=_map_indicator_row,
        filter=f'(SECUCODE="{secucode}"){_DATE_FILTERS[dataset]}',
        sort_columns=("REPORT_DATE",),
        sort_types=(-1,),
        page_size=config.DATACENTER_PAGE_SIZE,
        result_fields=US_INDICATOR_FIELDS,
        identity_columns=("SECUCODE", "REPORT_DATE", "DATE_TYPE_CODE"),
        host=config.SECURITIES_DATACENTER_HOST,
        path=config.SECURITIES_DATACENTER_PATH,
        source="SECURITIES",
        client="PC",
        version=config.US_F10_DATACENTER_VERSION,
    )


def fetch_us_financial_indicator(
    client: HttpClient, query: UsFinancialIndicatorQuery | None = None
) -> DataRecordPage:
    """按 ticker 与 dataset 读取美股历史主要指标；先经 profile 解析 SECUCODE。"""
    query = query or UsFinancialIndicatorQuery()
    dataset, code = _validate(query)
    secucode = resolve_us_secucode(client, code)
    page = fetch_us_datacenter_records(client, _indicator_request(dataset, secucode))
    return DataRecordPage(US_INDICATOR_FIELDS, page.total, page.items)


__all__ = ["fetch_us_financial_indicator"]
