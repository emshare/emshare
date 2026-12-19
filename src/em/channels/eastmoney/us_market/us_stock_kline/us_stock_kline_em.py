"""东方财富美股历史 K 线（显式 secid，美元计价、成交量为股）。

目标地址：https://quote.eastmoney.com/us/ENTX.html#fullScreenChart
字段样本：tests/fixtures/eastmoney/us_stock_kline_live.json（NVDA 日线前复权窗口）
限量：单次返回请求区间内全部 K 线，无分页；复权参数 none/qfq/hfq 实际生效
最近人工校验：2026-12-18
"""

from __future__ import annotations

import re
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.mapping import (
    is_ok,
    is_security_not_found,
    parse_jsonp,
    to_us_kline_series,
)
from em.channels.eastmoney.request import UsKlineRequest, check_kline_range
from em.core.errors import InvalidContentError, SecurityNotFoundError
from em.core.transport import HttpClient
from em.domain.models import UsKlineSeries
from em.domain.queries import UsKlineQuery

_SECID_RE = re.compile(r"^\d+\.[A-Za-z0-9_]+$")
_PERIODS = {
    "day": "day",
    "weekly": "week",
    "week": "week",
    "month": "month",
    "monthly": "month",
    "daily": "day",
}
_ADJUSTS = {"none": "none", "": "none", "qfq": "qfq", "hfq": "hfq"}


def _validate_secid(secid: object) -> str:
    value = validate_required_text(secid, "secid")
    if not _SECID_RE.fullmatch(value):
        raise ValueError(
            f"secid 必须是 f13.f12 形式（如 105.NVDA，含下划线 ticker 如 105.BRK_A），收到 {value!r}"
        )
    return value


def normalize_us_period(period: object) -> str:
    """规范化美股周期 day/week/month；非法值显式报错，不静默回退。"""
    if not isinstance(period, str) or period not in _PERIODS:
        raise ValueError(f"period 必须是 day / week / month，收到 {period!r}")
    return _PERIODS[period]


def normalize_us_adjust(adjust: object) -> str:
    """规范化美股复权 none/qfq/hfq；非法值显式报错。"""
    if not isinstance(adjust, str) or adjust not in _ADJUSTS:
        raise ValueError(f"adjust 必须是 none / qfq / hfq，收到 {adjust!r}")
    return _ADJUSTS[adjust]


def us_stock_kline_request(query: UsKlineQuery | None = None) -> UsKlineRequest:
    """构造美股 K 线请求；显式校验 secid、周期、复权与日期区间。"""
    query = query or UsKlineQuery()
    secid = _validate_secid(query.secid)
    period = normalize_us_period(query.period)
    adjust = normalize_us_adjust(query.adjust)
    check_kline_range(query.beg, query.end)
    return UsKlineRequest(
        secid=secid,
        klt=config.KLT_PERIODS[period],
        fqt=config.FQT_ADJUSTS[adjust],
        beg=query.beg,
        end=query.end,
        period=period,
        adjust=adjust,
    )


def _is_valid(text: str) -> bool:
    data = parse_jsonp(text)
    return is_ok(data) or is_security_not_found(data)


def fetch_us_stock_kline(client: HttpClient, query: UsKlineQuery | None = None) -> UsKlineSeries:
    """抓取美股 K 线并映射为美元/股口径的 ``UsKlineSeries``。"""
    query = query or UsKlineQuery()
    request = us_stock_kline_request(query)
    text = client.get_text(
        request.url(),
        request.params(),
        config.HEADERS,
        validator=_is_valid,
        read_timeout=config.KLINE_READ_TIMEOUT_SEC,
    )
    payload: Any = parse_jsonp(text)
    if not isinstance(payload, dict):
        raise InvalidContentError("美股 K 线响应不是有效 JSON / JSONP")
    if is_security_not_found(payload):
        raise SecurityNotFoundError(
            f"证券不存在：secid={request.secid}（上游 rc={payload.get('rc')}）"
        )
    if not is_ok(payload):
        raise InvalidContentError(f"美股 K 线响应失败：{str(payload)[:120]}")
    return to_us_kline_series(payload, request.period, request.adjust)


__all__ = [
    "fetch_us_stock_kline",
    "normalize_us_adjust",
    "normalize_us_period",
    "us_stock_kline_request",
]
