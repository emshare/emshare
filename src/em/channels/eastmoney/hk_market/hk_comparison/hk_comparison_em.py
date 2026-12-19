"""东方财富港股行业对比：成长性、估值与规模比较。

目标地址：https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html
字段样本：tests/fixtures/eastmoney/hk_comparison_live.json（三个 dataset 案例）
限量：每页 500 条自动翻完；过滤只用目标 SECUCODE，不再叠加 CORRE_SECUCODE 双重过滤
最近人工校验：2026-12-18
"""

from __future__ import annotations

import re

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    integer,
    number,
    text,
    validate_required_text,
)
from em.channels.eastmoney.hk_market.hk_datacenter import f10_record_request
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import HkComparisonQuery

_DATASETS = {"growth", "valuation", "scale"}
_CODE_RE = re.compile(r"^\d{5}$")

_IDENTITY_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", text),
    Column("peer_code", "CORRE_SECURITY_CODE", text),
    Column("peer_secucode", "CORRE_SECUCODE", text),
    Column("peer_name", "CORRE_SECURITY_NAME", text),
)

_INDUSTRY_COLUMNS = (
    Column("type_id", "TYPE_ID", text),
    Column("type_type", "TYPE_TYPE", text),
    Column("industry_name", "TYPE_NAME", text),
    Column("industry_name_en", "TYPE_NAME_EN", text),
)

_GROWTH_COLUMNS = (
    *_IDENTITY_COLUMNS,
    Column("report_date", "REPORT_DATE", day),
    *_INDUSTRY_COLUMNS,
    Column("eps_yoy", "EPS_YOY", number),
    Column("eps_yoy_rank", "EPS_YOY_RANK", integer),
    Column("revenue_yoy", "OPERATE_INCOME_YOY", number),
    Column("revenue_yoy_rank", "OPINCOME_YOY_RANK", integer),
    Column("operating_profit_yoy", "OPERATE_PROFIT_YOY", number),
    Column("operating_profit_yoy_rank", "OPROFIT_YOY_RANK", integer),
    Column("total_asset_yoy", "TOTAL_ASSET_YOY", number),
    Column("total_asset_yoy_rank", "TOASSET_YOY_RANK", integer),
)

_VALUATION_COLUMNS = (
    *_IDENTITY_COLUMNS,
    Column("report_date", "REPORT_DATE", day),
    *_INDUSTRY_COLUMNS,
    Column("pe_ttm", "PE_TTM", number),
    Column("pe_ttm_rank", "PE_TTM_RANK", integer),
    Column("pe_lyr", "PE_LYR", number),
    Column("pe_lyr_rank", "PE_LYR_RANK", integer),
    Column("pb_mrq", "PB_MQR", number),
    Column("pb_mrq_rank", "PB_MQR_RANK", integer),
    Column("pb_lyr", "PB_LYR", number),
    Column("pb_lyr_rank", "PB_LYR_RANK", integer),
    Column("ps_ttm", "PS_TTM", number),
    Column("ps_ttm_rank", "PS_TTM_RANK", integer),
    Column("ps_lyr", "PS_LYR", number),
    Column("ps_lyr_rank", "PS_LYR_RANK", integer),
    Column("pce_ttm", "PCE_TTM", number),
    Column("pce_ttm_rank", "PCE_TTM_RANK", integer),
    Column("pce_lyr", "PCE_LYR", number),
    Column("pce_lyr_rank", "PCE_LYR_RANK", integer),
)

_SCALE_COLUMNS = (
    *_IDENTITY_COLUMNS,
    Column("report_date", "MAXSTDREPORTDATE", day),
    *_INDUSTRY_COLUMNS,
    Column("hk_market_value", "HKSDQMV", number),
    Column("hk_market_value_rank", "HKSDQMV_RANK", integer),
    Column("total_market_cap", "HKTOTAL_MARKET_CAP", number),
    Column("total_market_cap_rank", "HKTOTAL_CAP_RANK", integer),
    Column("operate_income", "OPERATE_INCOME", number),
    Column("operate_income_rank", "OPERATE_INCOME_RANK", integer),
    Column("net_profit", "GROSS_PROFIT", number),
    Column("net_profit_rank", "GROSS_PROFIT_RANK", integer),
)


def _validate(query: HkComparisonQuery) -> tuple[str, str]:
    dataset = validate_required_text(query.dataset, "dataset")
    code = validate_required_text(query.code, "code")
    if dataset not in _DATASETS:
        raise ValueError(f"未知港股同行比较数据集：{dataset!r}")
    if not _CODE_RE.fullmatch(code):
        raise ValueError(f"code 必须是 5 位港股代码（保留前导零），收到 {code!r}")
    return dataset, code


def hk_comparison_request(query: HkComparisonQuery) -> DatacenterRequest[DataRecord]:
    """构造港股同行比较单页请求；不再使用 CORRE_SECUCODE 过滤目标自身。"""
    dataset, code = _validate(query)
    filter_text = f'(SECUCODE="{code}.HK")'
    if dataset == "growth":
        return f10_record_request(
            "RPT_PCF10_INDUSTRY_HKGROWTH",
            _GROWTH_COLUMNS,
            filter=filter_text,
            page_size=config.DATACENTER_PAGE_SIZE,
            identity_columns=("REPORT_DATE", "CORRE_SECURITY_CODE"),
            strict_pagination=True,
        )
    if dataset == "valuation":
        return f10_record_request(
            "RPT_PCF10_INDUSTRY_HKCVALUE",
            _VALUATION_COLUMNS,
            filter=filter_text,
            page_size=config.DATACENTER_PAGE_SIZE,
            identity_columns=("REPORT_DATE", "CORRE_SECURITY_CODE"),
            strict_pagination=True,
        )
    return f10_record_request(
        "RPT_PCF10_INDUSTRY_SCALE",
        _SCALE_COLUMNS,
        filter=filter_text,
        page_size=config.DATACENTER_PAGE_SIZE,
        identity_columns=("MAXSTDREPORTDATE", "CORRE_SECURITY_CODE"),
        strict_pagination=True,
    )


__all__ = ["hk_comparison_request"]
