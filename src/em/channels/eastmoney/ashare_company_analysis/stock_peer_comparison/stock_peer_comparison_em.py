"""A 股同行比较（东方财富 F10），覆盖杜邦、成长性、规模与估值四类比较。

目标地址：https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/Index?type=web&code=SZ000895
字段样本：tests/fixtures/eastmoney/stock_goodwill_peer.json（peer_* 案例）
限量：一次取该股同行全部记录，无分页；规模比较按总市值降序，包含行业平均/中值行
最近人工校验：2026-12-12
"""

from __future__ import annotations

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    from_yi,
    integer,
    number,
    record_request,
    required_text,
    text,
    validate_a_share_market,
    validate_required_text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockPeerComparisonQuery


def _code_of_secucode(value: object) -> str:
    """``000895.SZ`` → ``000895``；同行报表只有目标 SECUCODE，没有独立的目标代码列。"""
    s = text(value) or ""
    return s.split(".", 1)[0]


DUPONT_FIELDS = (
    Column("target_secucode", "SECUCODE", required_text),
    Column("target_code", "SECUCODE", _code_of_secucode),
    Column("peer_code", "CORRE_SECURITY_CODE", required_text),
    Column("peer_name", "CORRE_SECURITY_NAME", text),
    Column("roe_l3", "ROEPJ_L3", number),
    Column("roe_l2", "ROEPJ_L2", number),
    Column("roe_l1", "ROEPJ_L1", number),
    Column("roe_avg", "ROE_AVG", number),
    Column("net_margin_l3", "XSJLL_L3", number),
    Column("net_margin_l2", "XSJLL_L2", number),
    Column("net_margin_l1", "XSJLL_L1", number),
    Column("net_margin_avg", "XSJLL_AVG", number),
    Column("asset_turnover_l3", "TOAZZL_L3", number),
    Column("asset_turnover_l2", "TOAZZL_L2", number),
    Column("asset_turnover_l1", "TOAZZL_L1", number),
    Column("asset_turnover_avg", "TOAZZL_AVG", number),
    Column("equity_multiplier_l3", "QYCS_L3", number),
    Column("equity_multiplier_l2", "QYCS_L2", number),
    Column("equity_multiplier_l1", "QYCS_L1", number),
    Column("equity_multiplier_avg", "QYCS_AVG", number),
    # 行业平均/中值行上游省略 PAIMING 键，按可选列处理。
    Column("ranking", "PAIMING", number),
    Column("report_date", "REPORT_DATE", day),
    Column("peer_count", "TOTAL_COUNT", integer),
)

GROWTH_FIELDS = (
    Column("target_secucode", "SECUCODE", required_text),
    Column("target_code", "SECUCODE", _code_of_secucode),
    Column("peer_code", "CORRE_SECURITY_CODE", required_text),
    Column("peer_name", "CORRE_SECURITY_NAME", text),
    Column("revenue_yoy", "YYSRTB", number),
    Column("eps_yoy", "MGSYTB", number),
    Column("net_profit_yoy", "JLRTB", number),
    Column("net_profit_3y", "JLR_3Y", number),
    Column("revenue_3y", "YYSR_3Y", number),
    Column("eps_3y", "MGSY_3Y", number),
    Column("revenue_ttm", "YYSRTTM", number),
    Column("eps_ttm", "MGSYTTM", number),
    Column("net_profit_ttm", "JLRTTM", number),
    Column("eps_forecast_1y", "MGSY_1E", number),
    Column("eps_forecast_2y", "MGSY_2E", number),
    Column("eps_forecast_3y", "MGSY_3E", number),
    Column("net_profit_forecast_1y", "JLR_1E", number),
    Column("net_profit_forecast_2y", "JLR_2E", number),
    Column("net_profit_forecast_3y", "JLR_3E", number),
    Column("revenue_forecast_1y", "YYSR_1E", number),
    Column("revenue_forecast_2y", "YYSR_2E", number),
    Column("revenue_forecast_3y", "YYSR_3E", number),
    Column("ranking", "PAIMING", number),
    Column("report_date", "REPORT_DATE", day),
    Column("peer_count", "TOTAL_COUNT", integer),
)

SCALE_FIELDS = (
    Column("target_secucode", "SECUCODE", required_text),
    Column("target_code", "SECURITY_CODE", required_text),
    Column("target_name", "SECURITY_NAME_ABBR", text),
    Column("peer_secucode", "CORRE_SECUCODE", required_text),
    Column("peer_code", "CORRE_SECURITY_CODE", required_text),
    Column("peer_name", "CORRE_SECURITY_NAME", text),
    Column("total_market_cap", "TOTAL_CAP", number),
    Column("free_market_cap", "FREECAP", from_yi),
    Column("operating_income", "TOTAL_OPERATEINCOME", number),
    Column("net_profit", "NETPROFIT", number),
    Column("report_type", "REPORT_TYPE", text),
    Column("total_market_cap_rank", "TOTAL_CAP_RANK", number),
    Column("free_market_cap_rank", "FREECAP_RANK", number),
    Column("operating_income_rank", "TOTAL_OPERATEINCOME_RANK", number),
    Column("net_profit_rank", "NETPROFIT_RANK", number),
)

VALUATION_FIELDS = (
    Column("target_secucode", "SECUCODE", required_text),
    Column("target_code", "SECUCODE", _code_of_secucode),
    Column("peer_code", "CORRE_SECURITY_CODE", required_text),
    Column("peer_name", "CORRE_SECURITY_NAME", text),
    Column("pe", "PE", number),
    Column("pe_ttm", "PE_TTM", number),
    Column("pe_1y", "PE_1Y", number),
    Column("pe_2y", "PE_2Y", number),
    Column("pe_3y", "PE_3Y", number),
    Column("ps", "PS", number),
    Column("ps_ttm", "PS_TTM", number),
    Column("ps_1y", "PS_1Y", number),
    Column("ps_2y", "PS_2Y", number),
    Column("ps_3y", "PS_3Y", number),
    Column("pb", "PB", number),
    Column("pb_mrq", "PB_MRQ", number),
    Column("pce_ttm", "PCE_TTM", number),
    Column("pce", "PCE", number),
    Column("pcf_ttm", "PCF_TTM", number),
    Column("pcf", "PCF", number),
    # QYBS 上游名为“企业倍数”，经东财 F10 估值比较页核对为 EV/EBITDA，不是权益乘数。
    Column("ev_ebitda", "QYBS", number),
    Column("peg", "PEG", number),
    # 行业平均/中值行上游省略 PAIMING 键，按可选列处理。
    Column("ranking", "PAIMING", number),
    Column("report_date", "REPORT_DATE", day),
    Column("peer_count", "TOTAL_COUNT", integer),
)

_REPORTS = {
    "dupont": ("RPT_PCF10_INDUSTRY_DBFX", DUPONT_FIELDS, "PAIMING"),
    "growth": ("RPT_PCF10_INDUSTRY_GROWTH", GROWTH_FIELDS, "PAIMING"),
    "scale": ("RPT_PCF10_INDUSTRY_MARKET", SCALE_FIELDS, "TOTAL_CAP"),
    "valuation": ("RPT_PCF10_INDUSTRY_CVALUE", VALUATION_FIELDS, "PAIMING"),
}

__all__ = [
    "DUPONT_FIELDS",
    "GROWTH_FIELDS",
    "SCALE_FIELDS",
    "VALUATION_FIELDS",
    "stock_peer_comparison_request",
]


def stock_peer_comparison_request(
    query: StockPeerComparisonQuery,
) -> DatacenterRequest[DataRecord]:
    """构造同行比较请求；code 必须是 6 位 A 股代码，未知 market 回退深市。"""
    validate_text_query(query)
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset not in _REPORTS:
        raise ValueError(f"未知同行比较类型：{dataset}")
    code = validate_required_text(query.code, "code").strip()
    if not code.isdigit() or len(code) != 6:
        raise ValueError(f"股票代码必须是 6 位 A 股代码：{query.code!r}")
    market = query.market if query.market in {"sh", "sz", "bj"} else "sz"
    validate_a_share_market(code, market)
    report, fields, sort_column = _REPORTS[dataset]
    secucode = f"{code}.{market.upper()}"
    identity = (
        ("SECUCODE", "CORRE_SECUCODE", "REPORT_TYPE")
        if dataset == "scale"
        else (
            "SECUCODE",
            "CORRE_SECUCODE",
            "REPORT_DATE",
        )
    )
    return record_request(
        report,
        fields,
        filter=f'(SECUCODE="{secucode}")',
        sort=((sort_column, -1 if dataset == "scale" else 1),),
        page_size=500,
        strict_pagination=True,
        identity_columns=identity,
        optional_columns=("PAIMING",) if dataset in {"dupont", "growth", "valuation"} else (),
        host=config.SECURITIES_DATACENTER_HOST,
    )
