"""个股历史资金流（fflow/daykline，日线）。

目标地址：https://data.eastmoney.com/zjlx/000001.html
字段样本：tests/fixtures/eastmoney/fund_flow_daily.json（个股资金流案例）
限量：单次返回全部历史资金流，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.request import FundFlowRequest
from em.domain.queries import FundFlowQuery


def secid_of(query: FundFlowQuery) -> str:
    """把「市场 + 代码」拼成东财 secid；未知市场回退深市。"""
    return f"{config.MARKET_IDS.get(query.market, '0')}.{query.code}"


def fund_flow_request(query: FundFlowQuery) -> FundFlowRequest:
    return FundFlowRequest(
        host=config.KLINE_HOST,
        secid=secid_of(query),
        market=query.market,
    )
