"""个股资金流接口族：历史资金流、资金流排行与主力净流入排名。

本模块统一构建三类个股资金流请求：

- ``stock_fund_flow_em``：个股历史资金流（fflow/daykline，日线，单次返回全部历史）。
- ``stock_fund_flow_individual_rank_em``：个股资金流排行（clist，今日 / 3日 / 5日 / 10日）。
- ``stock_fund_flow_main_em``：主力净流入排名（clist，今日 / 5日 / 10日主力净占比与排名）。

历史资金流的请求句柄在本模块实现；排行与主力排名的字段集、周期映射和分页模板
在 ``em.channels.eastmoney.fund_flow_rankings`` 中维护，本模块转出对应构造器。
各接口的目标地址、样本与限量差异由 ``tools/gen_interface_doc.py`` 的按接口溯源覆盖登记。

目标地址：https://data.eastmoney.com/zjlx/000001.html
字段样本：tests/fixtures/eastmoney/fund_flow_daily.json（个股资金流案例）
限量：单次返回全部历史资金流，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.fund_flow_rankings import (
    stock_fund_flow_individual_rank_request,
    stock_fund_flow_main_request,
)
from em.channels.eastmoney.request import FundFlowRequest
from em.domain.queries import FundFlowQuery

__all__ = [
    "fund_flow_request",
    "secid_of",
    "stock_fund_flow_individual_rank_request",
    "stock_fund_flow_main_request",
]


def secid_of(query: FundFlowQuery) -> str:
    """把「市场 + 代码」拼成东财 secid；未知市场回退深市。"""
    return f"{config.MARKET_IDS.get(query.market, '0')}.{query.code}"


def fund_flow_request(query: FundFlowQuery) -> FundFlowRequest:
    return FundFlowRequest(
        host=config.KLINE_HOST,
        secid=secid_of(query),
        market=query.market,
    )
