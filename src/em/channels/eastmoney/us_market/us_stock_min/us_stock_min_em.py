"""东方财富美股最近窗口分钟行情（北京时间显示，仅最近 5 个交易日）。

目标地址：https://quote.eastmoney.com/us/ATER.html
字段样本：tests/fixtures/eastmoney/us_stock_min_live.json（TSLA 最近 5 个交易日）
限量：单次返回最近 5 个交易日全部分钟点，无分页；起止时间只做本地筛选
最近人工校验：2026-12-18
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.mapping import (
    is_ok,
    is_security_not_found,
    parse_jsonp,
    to_us_minute_series,
)
from em.channels.eastmoney.request import UsMinuteRequest
from em.core.errors import InvalidContentError, SecurityNotFoundError
from em.core.transport import HttpClient
from em.domain.models import UsMinuteSeries
from em.domain.queries import UsMinuteQuery

_SECID_RE = re.compile(r"^\d+\.[A-Za-z0-9_]+$")
_DATETIME_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M")


def _validate_secid(secid: object) -> str:
    value = validate_required_text(secid, "secid")
    if not _SECID_RE.fullmatch(value):
        raise ValueError(f"secid 必须是 f13.f12 形式（如 105.TSLA），收到 {value!r}")
    return value


def _parse_window_time(value: str | None, name: str) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{name} 必须是 YYYY-MM-DD HH:MM[:SS] 文本，收到 {value!r}")
    for fmt in _DATETIME_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"{name} 必须是 YYYY-MM-DD HH:MM[:SS]，收到 {value!r}")


def _window(query: UsMinuteQuery) -> tuple[datetime | None, datetime | None]:
    start = _parse_window_time(query.start_date, "start_date")
    end = _parse_window_time(query.end_date, "end_date")
    if start is not None and end is not None and start > end:
        raise ValueError(f"start_date {query.start_date} 晚于 end_date {query.end_date}")
    return start, end


def us_stock_min_request(query: UsMinuteQuery | None = None) -> UsMinuteRequest:
    """构造美股最近 5 个交易日分钟请求；起止日期仅用于本地筛选。"""
    query = query or UsMinuteQuery()
    secid = _validate_secid(query.secid)
    _window(query)
    return UsMinuteRequest(secid=secid, ndays=config.US_MIN_NDAYS)


def _is_valid(text: str) -> bool:
    data = parse_jsonp(text)
    return is_ok(data) or is_security_not_found(data)


def _filter_points(
    series: UsMinuteSeries, start: datetime | None, end: datetime | None
) -> UsMinuteSeries:
    if start is None and end is None:
        return series
    kept = []
    for point in series.items:
        try:
            timestamp = datetime.strptime(point.time, "%Y-%m-%d %H:%M")
        except ValueError:
            timestamp = datetime.strptime(point.time, "%Y-%m-%d %H:%M:%S")
        if start is not None and timestamp < start:
            continue
        if end is not None and timestamp > end:
            continue
        kept.append(point)
    return UsMinuteSeries(
        code=series.code,
        name=series.name,
        market=series.market,
        pre_close=series.pre_close,
        items=tuple(kept),
    )


def fetch_us_stock_min(client: HttpClient, query: UsMinuteQuery | None = None) -> UsMinuteSeries:
    """抓取美股最近窗口分钟并映射为美元/股口径的 ``UsMinuteSeries``。"""
    query = query or UsMinuteQuery()
    request = us_stock_min_request(query)
    start, end = _window(query)
    text = client.get_text(
        request.url(),
        request.params(),
        config.HEADERS,
        validator=_is_valid,
    )
    payload: Any = parse_jsonp(text)
    if not isinstance(payload, dict):
        raise InvalidContentError("美股分钟响应不是有效 JSON / JSONP")
    if is_security_not_found(payload):
        raise SecurityNotFoundError(
            f"证券不存在：secid={request.secid}（上游 rc={payload.get('rc')}）"
        )
    if not is_ok(payload):
        raise InvalidContentError(f"美股分钟响应失败：{str(payload)[:120]}")
    return _filter_points(to_us_minute_series(payload), start, end)


__all__ = ["fetch_us_stock_min", "us_stock_min_request"]
