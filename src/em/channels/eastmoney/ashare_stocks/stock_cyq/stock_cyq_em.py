"""个股筹码分布（由东方财富日 K 在本地按上游算法计算）。

目标地址：https://quote.eastmoney.com/concept/sz000001.html
字段样本：tests/fixtures/eastmoney/stock_cyq_kline.json（cyq 案例）
限量：先取最近 210 根日 K，单次请求无分页；返回最后 90 个交易日的筹码指标
最近人工校验：2026-12-12
"""

import math

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text, validate_text_query
from em.channels.eastmoney.request import KlineRequest
from em.domain.models import ChipDistributionPoint, Kline
from em.domain.queries import ChipDistributionQuery

_ADJUSTS = {"qfq": 1, "hfq": 2, "none": 0}
# 上游算法固定 150 个价格档
_CHIP_FACTOR = 150
# 上游只展示最近 90 个交易日
_VISIBLE_DAYS = 90
# 计算窗口：上游固定取最近 210 根日 K
_LOOKBACK_BARS = 210


def stock_cyq_request(query: ChipDistributionQuery) -> KlineRequest:
    """构造筹码计算所需的最近 210 根日 K 请求。"""
    validate_text_query(query)
    code = validate_required_text(query.code, "code").strip()
    if not code.isdigit() or len(code) != 6:
        raise ValueError(f"股票代码必须是 6 位数字：{query.code!r}")
    if query.adjust not in _ADJUSTS:
        raise ValueError(f"adjust 必须是 qfq / hfq / none，收到 {query.adjust!r}")
    return KlineRequest(
        host=config.KLINE_HOST,
        secid=f"{config.MARKET_IDS.get(query.market, '0')}.{code}",
        klt=101,
        fqt=_ADJUSTS[query.adjust],
        lmt=_LOOKBACK_BARS,
        period="day",
        adjust=query.adjust,
    )


def calculate_chip_distribution(klines: tuple[Kline, ...]) -> tuple[ChipDistributionPoint, ...]:
    """按上游三角分布 + 换手衰减算法逐日计算，返回最后 90 个交易日。

    只使用最近 210 根 K 线：上游页面固定该窗口，超出部分会同时改变筹码分布与计算耗时。
    """
    bars = list(klines)[-_LOOKBACK_BARS:]
    # 只计算最终会返回的最后 90 个交易日，避免为被丢弃的前 120 个点重复跑
    # 150 档三角分布；每个点的计算仍使用该点之前的全部 K 线，结果不变。
    start = max(0, len(bars) - _VISIBLE_DAYS)
    points = tuple(_calculate_day(bars, index) for index in range(start, len(bars)))
    return points


def _calculate_day(bars: list[Kline], index: int) -> ChipDistributionPoint:
    window = bars[: index + 1]
    max_price = max(_required(bar.high) for bar in window)
    min_price = min(_required(bar.low) for bar in window)
    accuracy = max(0.01, (max_price - min_price) / (_CHIP_FACTOR - 1))
    chips = [0.0] * _CHIP_FACTOR

    for bar in window:
        open_price = _required(bar.open)
        close_price = _required(bar.close)
        high = _required(bar.high)
        low = _required(bar.low)
        average = (open_price + close_price + high + low) / 4
        turnover = min(1.0, (bar.turnover_rate or 0.0) / 100)
        high_index = math.floor((high - min_price) / accuracy)
        low_index = math.ceil((low - min_price) / accuracy)
        average_index = math.floor((average - min_price) / accuracy)
        for i in range(_CHIP_FACTOR):
            chips[i] *= 1 - turnover
        if high == low:
            # 一字板：矩形面积是三角形的 2 倍
            if 0 <= average_index < _CHIP_FACTOR:
                chips[average_index] += (_CHIP_FACTOR - 1) * turnover / 2
            continue
        slope = 2 / (high - low)
        for j in range(low_index, high_index + 1):
            if not 0 <= j < _CHIP_FACTOR:
                continue
            price = min_price + accuracy * j
            if price <= average:
                ratio = 1.0 if abs(average - low) < 1e-8 else (price - low) / (average - low)
            else:
                ratio = 1.0 if abs(high - average) < 1e-8 else (high - price) / (high - average)
            chips[j] += ratio * slope * turnover

    total = sum(_precision(chip) for chip in chips)
    close = _required(window[-1].close)
    below = sum(
        _precision(chip) for i, chip in enumerate(chips) if close >= min_price + accuracy * i
    )
    range_70 = _percent_range(chips, total, 0.7, min_price, accuracy)
    range_90 = _percent_range(chips, total, 0.9, min_price, accuracy)
    return ChipDistributionPoint(
        date=window[-1].date,
        # 比例字段按 12 位有效数字输出，避免 Python 小版本间浮点末位差异导致
        # 文档样例在 3.10/3.11/3.12/3.13 之间不一致。
        benefit_part=_precision(0.0 if total == 0 else below / total),
        average_cost=_fixed2(_cost_by_chip(chips, total * 0.5, min_price, accuracy)),
        cost_90_low=_fixed2(range_90[0]),
        cost_90_high=_fixed2(range_90[1]),
        concentration_90=_precision(range_90[2]),
        cost_70_low=_fixed2(range_70[0]),
        cost_70_high=_fixed2(range_70[1]),
        concentration_70=_precision(range_70[2]),
    )


def _percent_range(
    chips: list[float],
    total: float,
    percent: float,
    min_price: float,
    accuracy: float,
) -> tuple[float, float, float]:
    lower = _cost_by_chip(chips, total * (1 - percent) / 2, min_price, accuracy)
    upper = _cost_by_chip(chips, total * (1 + percent) / 2, min_price, accuracy)
    concentration = 0.0 if lower + upper == 0 else (upper - lower) / (lower + upper)
    return lower, upper, concentration


def _cost_by_chip(chips: list[float], chip: float, min_price: float, accuracy: float) -> float:
    accumulated = 0.0
    for i, value in enumerate(chips):
        current = _precision(value)
        if accumulated + current > chip:
            return min_price + i * accuracy
        accumulated += current
    return 0.0


def _precision(value: float) -> float:
    """对齐上游 JS 的 ``toPrecision(12)``。"""
    return float(f"{value:.12g}")


def _fixed2(value: float) -> float:
    """对齐上游 JS 的 ``toFixed(2)``（返回数值，便于 DataFrame 比较）。"""
    return float(f"{value:.2f}")


def _required(value: float | None) -> float:
    if value is None:
        raise ValueError("K 线缺少价格字段，无法计算筹码分布")
    return float(value)


__all__ = ["calculate_chip_distribution", "stock_cyq_request"]
