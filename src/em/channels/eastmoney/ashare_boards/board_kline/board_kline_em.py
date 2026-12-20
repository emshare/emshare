"""板块历史 K 线（push2his，行业 / 概念 / 地域板块，日 / 周 / 月 / 分钟）。

目标地址：https://quote.eastmoney.com/bk/90.BK0438.html
字段样本：tests/fixtures/eastmoney/board_kline_daily.json（日 K 案例）
限量：单次返回区间内全部 K 线，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.request import KlineRequest, check_kline_range
from em.domain.queries import BoardKlineQuery

# 板块是指数，复权无意义：固定不复权（实测 fqt=0 / fqt=1 返回一致）
_ADJUST = "none"


def secid_of(query: BoardKlineQuery) -> str:
    """把板块代码拼成东财 secid；板块统一 90 前缀。"""
    return f"{config.BOARD_MARKET_ID}.{query.board}"


def normalize_period(period: str) -> str:
    """把周期规范为已知值；兼容上游 daily/weekly/monthly 别名，未知回退日 K。"""
    normalized = config.KLT_PERIOD_ALIASES.get(period, period)
    return normalized if normalized in config.KLT_PERIODS else "day"


def board_kline_request(query: BoardKlineQuery) -> KlineRequest:
    check_kline_range(query.beg, query.end)
    period = normalize_period(query.period)
    return KlineRequest(
        host=config.KLINE_HOST,
        secid=secid_of(query),
        klt=config.KLT_PERIODS[period],
        fqt=config.FQT_ADJUSTS[_ADJUST],
        beg=query.beg,
        end=query.end,
        period=period,
        adjust=_ADJUST,
    )
