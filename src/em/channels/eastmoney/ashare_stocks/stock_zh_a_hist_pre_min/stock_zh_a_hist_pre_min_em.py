"""含盘前集合竞价分钟的当日分时行情（trends2，iscr=1）。

目标地址：https://quote.eastmoney.com/concept/sh603777.html?from=classic
字段样本：tests/fixtures/eastmoney/stock_pre_min_trends.json（pre_min 案例）
限量：单次返回当日全部分时点（实测 256 点，09:15–15:00），无分页
最近人工校验：2026-12-12
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text, validate_text_query
from em.channels.eastmoney.request import TrendsRequest
from em.domain.queries import PreMinTrendQuery


def stock_zh_a_hist_pre_min_request(query: PreMinTrendQuery) -> TrendsRequest:
    """构造 iscr=1 的当日分时请求，返回包含 09:15 起盘前点的全部分时。"""
    validate_text_query(query)
    code = validate_required_text(query.code, "code").strip()
    if not code.isdigit() or len(code) != 6:
        raise ValueError(f"股票代码必须是 6 位数字：{query.code!r}")
    return TrendsRequest(
        host=config.KLINE_HOST,
        secid=f"{config.MARKET_IDS.get(query.market, '0')}.{code}",
        ndays=1,
        iscr=1,
        iscca=0,
    )


__all__ = ["stock_zh_a_hist_pre_min_request"]
