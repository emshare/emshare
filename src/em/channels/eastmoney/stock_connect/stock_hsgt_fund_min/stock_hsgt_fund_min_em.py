"""沪深港通资金分时（东方财富行情 kamtbs.rtmin）。

目标地址：https://data.eastmoney.com/hsgt/hsgtDetail/scgk.html
字段样本：tests/fixtures/eastmoney/stock_hsgt_fund_min.json（south 案例）
限量：单次返回当日全部分时点，无分页；北向 s2n 当前上游全为 0，南向 n2s 有实时数值
最近人工校验：2026-12-12
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.request import HsgtFundMinRequest
from em.domain.queries import HsgtFundMinQuery

_MARKETS = frozenset({"north", "south"})


def stock_hsgt_fund_min_request(query: HsgtFundMinQuery) -> HsgtFundMinRequest:
    """构造成交金额分时请求；``market`` 只接受 north / south。"""
    market = validate_required_text(query.market, "market").strip().lower()
    if market not in _MARKETS:
        raise ValueError(f"market 必须是 north / south，收到 {query.market!r}")
    return HsgtFundMinRequest(
        host=config.QUOTE_HOST,
        path=config.HSGT_FUND_MIN_PATH,
        market=market,
    )


__all__ = ["stock_hsgt_fund_min_request"]
