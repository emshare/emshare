"""个股 / 指数分时行情（trends2，ndays 日分时）。

目标地址：https://quote.eastmoney.com/sz000001.html#fullScreenChart
字段样本：tests/fixtures/eastmoney/trends_intraday.json（trends 案例）
限量：单次返回 ndays 日全部分时点，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.request import TrendsRequest, positive_int
from em.domain.queries import TrendQuery


def secid_of(query: TrendQuery) -> str:
    """把「市场 + 代码」拼成东财 secid；未知市场回退深市。

    除沪深京外，支持 ``bk`` 板块（90.BKxxxx）与 ``hk`` 港股（116.xxxxx），
    分别覆盖上游板块 1 分钟分时与港股 1 分钟分时分支。
    """
    return f"{config.TREND_MARKET_IDS.get(query.market, '0')}.{query.code}"


def trends_request(query: TrendQuery) -> TrendsRequest:
    positive_int(query.ndays, "ndays")
    return TrendsRequest(
        host=config.KLINE_HOST,
        secid=secid_of(query),
        ndays=query.ndays,
        iscr=query.iscr,
        iscca=query.iscca,
    )
