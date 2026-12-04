"""板块历史资金流（fflow/daykline，行业 / 概念 / 地域板块，日线）。

目标地址：https://data.eastmoney.com/bkzj/BK0438.html
字段样本：tests/fixtures/eastmoney/board_fund_flow_daily.json（板块资金流案例）
限量：单次返回全部历史资金流，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.request import FundFlowRequest
from em.domain.queries import BoardFundFlowQuery


def secid_of(query: BoardFundFlowQuery) -> str:
    """把板块代码拼成东财 secid；板块统一 90 前缀。"""
    return f"{config.BOARD_MARKET_ID}.{query.board}"


def board_fund_flow_request(query: BoardFundFlowQuery) -> FundFlowRequest:
    return FundFlowRequest(
        host=config.KLINE_HOST,
        secid=secid_of(query),
        market="bk",
    )
