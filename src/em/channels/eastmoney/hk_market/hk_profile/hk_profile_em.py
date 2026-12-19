"""东方财富港股 F10：证券资料、公司资料、分红派息与最新指标。

目标地址：https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html
字段样本：tests/fixtures/eastmoney/hk_profile_live.json（四个 dataset 案例）
限量：每页 500 条自动翻完全部页；最新指标币种用同报告期财报摘要覆盖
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
    integer,
    number,
    required_text,
    text,
)
from em.channels.eastmoney.hk_market.hk_datacenter import (
    f10_record_request,
    fetch_datacenter_records,
    fetch_hk_report_currencies,
)
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import HkProfileQuery

_DATASETS = {"security", "company", "dividend", "indicator"}
_CODE_RE = re.compile(r"^\d{5}$")
_DATE_TOKEN_RE = re.compile(r"\d{4}[/-]\d{1,2}[/-]\d{1,2}")
_RANGE_SPLIT_RE = re.compile(r"\s*[-~]\s*")


@dataclass(frozen=True)
class HkProfileRequest:
    """港股资料请求句柄：dataset 与 5 位港股代码。"""

    dataset: str
    code: str


def _hk_date(value: Any) -> str | None:
    """``YYYY/MM/DD`` 或 ``YYYY-MM-DD HH:MM:SS`` → ``YYYY-MM-DD``。"""
    s = text(value)
    if not s:
        return None
    match = _DATE_TOKEN_RE.search(s)
    if match:
        return match.group(0).replace("/", "-")
    return s[:10].replace("/", "-")


def _hk_date_range(value: Any) -> str | None:
    """区间日期规范化：识别 ``/`` 或 ``-`` 完整日期，输出 ``YYYY-MM-DD~YYYY-MM-DD``。

    不再按单个 ``-`` 盲目拆分 ISO 日期（``2025-06-27`` 不会再被拆成三段）。
    """
    s = text(value)
    if not s:
        return None
    tokens = _DATE_TOKEN_RE.findall(s)
    if tokens:
        return "~".join(token.replace("/", "-") for token in tokens)
    parts = [part for part in _RANGE_SPLIT_RE.split(s) if part]
    return "~".join(part[:10].replace("/", "-") for part in parts)


_SECURITY_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", text),
    Column("security_type", "SECURITY_TYPE", text),
    Column("listing_date", "LISTING_DATE", day),
    Column("isin_code", "ISIN_CODE", text),
    Column("board", "BOARD", text),
    Column("trade_unit", "TRADE_UNIT", integer),
    Column("trade_market", "TRADE_MARKET", text),
    Column("sh_connect", "GANGGUTONGBIAODISHEN", text),
    Column("sz_connect", "GANGGUTONGBIAODIHU", text),
    Column("par_value", "PAR_VALUE", text),
    Column("issue_price", "ISSUE_PRICE", number),
    Column("issue_num", "ISSUE_NUM", number),
    Column("year_settle_day", "YEAR_SETTLE_DAY", text),
)

_COMPANY_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("org_name", "ORG_NAME", text),
    Column("org_en_abbr", "ORG_EN_ABBR", text),
    Column("belong_industry", "BELONG_INDUSTRY", text),
    Column("found_date", "FOUND_DATE", day),
    Column("chairman", "CHAIRMAN", text),
    Column("secretary", "SECRETARY", text),
    Column("account_firm", "ACCOUNT_FIRM", text),
    Column("reg_address", "REG_ADDRESS", text),
    Column("address", "ADDRESS", text),
    Column("year_settle_day", "YEAR_SETTLE_DAY", text),
    Column("emp_num", "EMP_NUM", integer),
    Column("org_tel", "ORG_TEL", text),
    Column("org_fax", "ORG_FAX", text),
    Column("org_email", "ORG_EMAIL", text),
    Column("org_web", "ORG_WEB", text),
    Column("org_profile", "ORG_PROFILE", text),
    Column("reg_place", "REG_PLACE", text),
)

_DIVIDEND_COLUMNS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("update_date", "UPDATE_DATE", day),
    Column("report_type", "REPORT_TYPE", text),
    Column("year", "YEAR", text),
    Column("plan_explain", "PLAN_EXPLAIN", text),
    Column("ex_dividend_date", "EX_DIVIDEND_DATE", _hk_date),
    Column("transfer_end_date", "TRANSFER_END_DATE", _hk_date_range),
    Column("dividend_date", "DIVIDEND_DATE", _hk_date),
)

_INDICATOR_COLUMNS = (
    Column("org_code", "ORG_CODE", text),
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("security_inner_code", "SECURITY_INNER_CODE", text),
    Column("report_date", "REPORT_DATE", day),
    Column("basic_eps", "BASIC_EPS", number),
    Column("per_netcash_operate", "PER_NETCASH_OPERATE", number),
    Column("bps", "BPS", number),
    Column("bps_nediluted", "BPS_NEDILUTED", number),
    Column("authorized_shares", "COMMON_ACS", number),
    Column("per_shares", "PER_SHARES", integer),
    Column("issued_common_shares", "ISSUED_COMMON_SHARES", number),
    Column("hk_common_shares", "HK_COMMON_SHARES", number),
    Column("total_market_cap", "TOTAL_MARKET_CAP", number),
    Column("hk_market_cap", "HKSK_MARKET_CAP", number),
    Column("operate_income", "OPERATE_INCOME", number),
    Column("operate_income_sq", "OPERATE_INCOME_SQ", number),
    Column("operate_income_qoq", "OPERATE_INCOME_QOQ", number),
    Column("operate_income_qoq_sq", "OPERATE_INCOME_QOQ_SQ", number),
    Column("holder_profit", "HOLDER_PROFIT", number),
    Column("holder_profit_sq", "HOLDER_PROFIT_SQ", number),
    Column("holder_profit_qoq", "HOLDER_PROFIT_QOQ", number),
    Column("holder_profit_qoq_sq", "HOLDER_PROFIT_QOQ_SQ", number),
    Column("pe_ttm", "PE_TTM", number),
    Column("pe_ttm_sq", "PE_TTM_SQ", number),
    Column("pb_ttm", "PB_TTM", number),
    Column("pb_ttm_sq", "PB_TTM_SQ", number),
    Column("net_profit_ratio", "NET_PROFIT_RATIO", number),
    Column("net_profit_ratio_sq", "NET_PROFIT_RATIO_SQ", number),
    Column("roe_avg", "ROE_AVG", number),
    Column("roe_avg_sq", "ROE_AVG_SQ", number),
    Column("roa", "ROA", number),
    Column("roa_sq", "ROA_SQ", number),
    Column("dividend_ttm", "DIVIDEND_TTM", number),
    Column("dividend_lfy", "DIVIDEND_LFY", number),
    Column("divi_ratio", "DIVI_RATIO", number),
    Column("dividend_rate", "DIVIDEND_RATE", number),
    Column("is_cny_code", "IS_CNY_CODE", text),
)

_INDICATOR_FIELDS = (*tuple(column.field for column in _INDICATOR_COLUMNS), "currency")
_SECURITY_FIELDS = tuple(column.field for column in _SECURITY_COLUMNS)
_COMPANY_FIELDS = tuple(column.field for column in _COMPANY_COLUMNS)
_DIVIDEND_FIELDS = tuple(column.field for column in _DIVIDEND_COLUMNS)


def _validate(query: HkProfileQuery) -> tuple[str, str]:
    dataset = query.dataset
    if not isinstance(dataset, str) or dataset not in _DATASETS:
        raise ValueError(f"未知港股资料数据集：{dataset!r}")
    code = query.code
    if not isinstance(code, str) or not _CODE_RE.fullmatch(code):
        raise ValueError(f"{dataset} 的 code 必须是 5 位港股代码（保留前导零），收到 {code!r}")
    return dataset, code


def _indicator_page(client: HttpClient, code: str) -> DataRecordPage:
    request = f10_record_request(
        "RPT_CUSTOM_HKF10_FN_MAININDICATORMAX",
        _INDICATOR_COLUMNS,
        filter=f'(SECUCODE="{code}.HK")',
        sort=(("REPORT_DATE", -1),),
        page_size=config.DATACENTER_PAGE_SIZE,
        identity_columns=("REPORT_DATE",),
        strict_pagination=True,
    )
    page = fetch_datacenter_records(client, request)
    if not page.items:
        return DataRecordPage(_INDICATOR_FIELDS, 0, ())
    currencies = fetch_hk_report_currencies(client, code)
    items: list[DataRecord] = []
    for item in page.items:
        report_date = item.as_dict().get("report_date")
        currency = currencies.get(str(report_date))
        if currency is None:
            raise InvalidContentError(f"财报摘要缺少报告期 {report_date!r} 的币种")
        items.append(DataRecord(_INDICATOR_FIELDS, (*item.values, currency)))
    return DataRecordPage(_INDICATOR_FIELDS, page.total, tuple(items))


def hk_profile_request(query: HkProfileQuery) -> HkProfileRequest:
    """校验并构造港股资料请求。"""
    dataset, code = _validate(query)
    return HkProfileRequest(dataset=dataset, code=code)


def fetch_hk_profile_request(client: HttpClient, request: HkProfileRequest) -> DataRecordPage:
    """按已校验的请求读取港股证券资料、公司资料、分红派息或最新指标。"""
    dataset, code = request.dataset, request.code
    if dataset == "security":
        dc_request = f10_record_request(
            "RPT_HKF10_INFO_SECURITYINFO",
            _SECURITY_COLUMNS,
            filter=f'(SECUCODE="{code}.HK")',
            page_size=config.DATACENTER_PAGE_SIZE,
            identity_columns=("SECUCODE",),
            strict_pagination=True,
        )
        return fetch_datacenter_records(client, dc_request)
    if dataset == "company":
        dc_request = f10_record_request(
            "RPT_HKF10_INFO_ORGPROFILE",
            _COMPANY_COLUMNS,
            filter=f'(SECUCODE="{code}.HK")',
            page_size=config.DATACENTER_PAGE_SIZE,
            identity_columns=("SECUCODE",),
            strict_pagination=True,
        )
        return fetch_datacenter_records(client, dc_request)
    if dataset == "dividend":
        dc_request = f10_record_request(
            "RPT_HKF10_MAIN_DIVBASIC",
            _DIVIDEND_COLUMNS,
            filter=f'(SECURITY_CODE="{code}")(IS_BFP="0")',
            sort=(("NOTICE_DATE", -1), ("EX_DIVIDEND_DATE", -1)),
            page_size=config.DATACENTER_PAGE_SIZE,
            identity_columns=(
                "SECURITY_CODE",
                "UPDATE_DATE",
                "YEAR",
                "REPORT_TYPE",
                "EX_DIVIDEND_DATE",
            ),
            strict_pagination=True,
        )
        return fetch_datacenter_records(client, dc_request)
    return _indicator_page(client, code)


def fetch_hk_profile(client: HttpClient, query: HkProfileQuery) -> DataRecordPage:
    """兼容入口：校验查询后按 dataset 读取港股资料。"""
    return fetch_hk_profile_request(client, hk_profile_request(query))


__all__ = ["HkProfileRequest", "fetch_hk_profile", "fetch_hk_profile_request", "hk_profile_request"]
