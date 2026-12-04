"""个股五档盘口（push2 stock/get，默认字段集）。

目标地址：https://quote.eastmoney.com/sz000001.html
字段样本：tests/fixtures/eastmoney/stock_get.json（bid_ask 案例）
限量：单次只查一只股票，每次调用只发一个请求，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.stock_info.stock_info_em import normalize_market
from em.channels.eastmoney.request import StockGetRequest
from em.domain.queries import StockBidAskQuery


def secid_of(query: StockBidAskQuery) -> str:
    """把「市场 + 代码」拼成东财 secid；未知市场回退深市。"""
    return f"{config.MARKET_IDS[normalize_market(query.market)]}.{query.code}"


def stock_bid_ask_request(query: StockBidAskQuery) -> StockGetRequest:
    # 不传 fields：五档 f11–f40 只在默认字段集里，显式列出反而拿不到（实测）
    return StockGetRequest(
        host=config.GUEST_HOST,
        secid=secid_of(query),
        fields=None,
        market=normalize_market(query.market),
    )
