"""当日逐笔成交快照（东方财富 details/get，非 SSE 流）。

目标地址：https://quote.eastmoney.com/f1.html?newcode=0.000001
字段样本：tests/fixtures/eastmoney/stock_intraday_ticks.json（intraday 案例）
限量：单次返回采集时点前的当日全部逐笔（实测收盘后 4786 条），无分页；盘中为截至采集时
最近人工校验：2026-12-12
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text, validate_text_query
from em.channels.eastmoney.request import IntradayRequest
from em.domain.queries import IntradayQuery


def stock_intraday_request(query: IntradayQuery) -> IntradayRequest:
    """构造逐笔快照请求；``market`` 未知时回退深市，与分时接口一致。"""
    validate_text_query(query)
    code = validate_required_text(query.code, "code").strip()
    if not code.isdigit() or len(code) != 6:
        raise ValueError(f"股票代码必须是 6 位数字：{query.code!r}")
    return IntradayRequest(
        host=config.QUOTE_HOST,
        secid=f"{config.MARKET_IDS.get(query.market, '0')}.{code}",
    )


__all__ = ["stock_intraday_request"]
