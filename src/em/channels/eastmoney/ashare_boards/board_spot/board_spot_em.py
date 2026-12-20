"""单板块完整实时指标（push2 stock/get）。

目标地址：https://quote.eastmoney.com/bk/90.BK0438.html
字段样本：tests/fixtures/eastmoney/board_spot_live.json（BK0438 案例）
限量：单次只查一个板块，每次调用只发一个请求，无分页
最近人工校验：2026-12-19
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
    to_board_spot,
)
from em.channels.eastmoney.request import BoardSpotRequest
from em.core.errors import InvalidContentError, SecurityNotFoundError
from em.core.transport import HttpClient
from em.domain.models import BoardSpot
from em.domain.queries import BoardSpotQuery

_CODE_RE = re.compile(r"^BK\d+$")


def board_spot_request(query: BoardSpotQuery) -> BoardSpotRequest:
    """校验板块代码并构造单板块实时指标请求。"""
    code = validate_required_text(query.code, "code")
    if not _CODE_RE.fullmatch(code):
        raise ValueError(f"code 必须是 BK 开头的板块代码，收到 {query.code!r}")
    return BoardSpotRequest(code=code)


def _is_valid_payload(text: str) -> bool:
    data = parse_jsonp(text)
    return is_ok(data) or is_security_not_found(data)


def fetch_board_spot_request(client: HttpClient, request: BoardSpotRequest) -> BoardSpot:
    """按已校验请求获取单板块实时指标。"""
    text = client.get_text(request.url(), request.params(), config.HEADERS, _is_valid_payload)
    data: dict[str, Any] | None = parse_jsonp(text)
    if data is None:
        raise InvalidContentError("板块行情响应不是 JSON 对象")
    if is_security_not_found(data):
        raise SecurityNotFoundError(
            f"板块不存在：secid={request.secid}（上游 rc={data.get('rc')}）"
        )
    if not is_ok(data):
        raise InvalidContentError(f"板块行情响应异常：rc={data.get('rc')!r}")
    return to_board_spot(data, request.code)


def fetch_board_spot(client: HttpClient, query: BoardSpotQuery) -> BoardSpot:
    """按查询句柄获取单板块实时指标。"""
    return fetch_board_spot_request(client, board_spot_request(query))


__all__ = [
    "BoardSpotRequest",
    "board_spot_request",
    "fetch_board_spot",
    "fetch_board_spot_request",
]
