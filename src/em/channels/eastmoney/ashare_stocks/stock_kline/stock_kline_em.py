"""个股 / 指数 / 基金 / 港股历史 K 线（push2his，日 / 周 / 月 / 分钟，前 / 后 / 不复权）。

目标地址：https://quote.eastmoney.com/sz000001.html#fullScreenChart
字段样本：tests/fixtures/eastmoney/kline_daily.json（日 K 案例）
限量：单次返回区间内全部 K 线，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.request import KlineRequest, check_kline_range
from em.domain.queries import KlineQuery


def secid_of(query: KlineQuery) -> str:
    """把「市场 + 代码」拼成东财 secid；未知市场回退深市。

    除沪深京外还支持 ``csi`` 中证指数（如 932000）与 ``hk`` 港股（如 00700），
    便于直接衔接 ``index_list_em`` / ``hk_stock_list_em`` 的结果。
    """
    return f"{config.KLINE_MARKET_IDS.get(query.market, '0')}.{query.code}"


def normalize_period(period: str) -> str:
    """把周期规范为已知值；兼容上游 daily/weekly/monthly 别名，未知回退日 K。"""
    normalized = config.KLT_PERIOD_ALIASES.get(period, period)
    return normalized if normalized in config.KLT_PERIODS else "day"


def normalize_adjust(adjust: str) -> str:
    """把复权方式规范为已知值；兼容上游空字符串不复权，未知回退前复权。"""
    normalized = config.FQT_ADJUST_ALIASES.get(adjust, adjust)
    return normalized if normalized in config.FQT_ADJUSTS else "qfq"


def kline_request(query: KlineQuery) -> KlineRequest:
    check_kline_range(query.beg, query.end)
    period = normalize_period(query.period)
    adjust = normalize_adjust(query.adjust)
    return KlineRequest(
        host=config.KLINE_HOST,
        secid=secid_of(query),
        klt=config.KLT_PERIODS[period],
        fqt=config.FQT_ADJUSTS[adjust],
        beg=query.beg,
        end=query.end,
        period=period,
        adjust=adjust,
    )
