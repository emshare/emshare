"""板块成分股完整行情（clist，fltt=2；概念与行业板块通用）。

目标地址：https://quote.eastmoney.com/center/boardlist.html#boards-BK0438
字段样本：tests/fixtures/eastmoney/board_constituent_full_live.json（BK0438 案例）
限量：默认 20 条/页，上游单页硬上限 100；单页取数，不自动翻页
最近人工校验：2026-12-19
"""

from __future__ import annotations

import re

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.mapping import (
    is_clist_empty,
    is_ok,
    parse_jsonp,
    to_board_constituent_full_page,
)
from em.channels.eastmoney.request import ClistRequest
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import BoardConstituentPage
from em.domain.queries import BoardConstituentFullQuery

_BOARD_RE = re.compile(r"^BK\d+$")
_SORT_RE = re.compile(r"^f\d+$")


def board_constituent_full_request(query: BoardConstituentFullQuery) -> ClistRequest:
    """校验查询并构造板块成分股完整行情单页请求。"""
    board = validate_required_text(query.board, "board")
    if not _BOARD_RE.fullmatch(board):
        raise ValueError(f"board 必须是 BK 开头的板块代码，收到 {query.board!r}")
    sort = validate_required_text(query.sort, "sort")
    if not _SORT_RE.fullmatch(sort):
        raise ValueError(f"sort 必须是上游 f* 排序字段，收到 {query.sort!r}")
    for name, value, upper in (("page", query.page, None), ("size", query.size, 100)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} 必须是正整数，收到 {value!r}")
        if upper is not None and value > upper:
            raise ValueError(f"{name} 不能超过 {upper}，收到 {value!r}")
    return ClistRequest(
        host=config.QUOTE_HOST,
        fs=f"b:{board} f:!50",
        fields=config.BOARD_CONSTITUENT_FULL_FIELDS,
        fid=sort,
        page=query.page,
        page_size=query.size,
        fltt="2",
    )


def _is_valid_payload(value: str) -> bool:
    data = parse_jsonp(value)
    return is_ok(data) or is_clist_empty(data)


def fetch_board_constituent_full_request(
    client: HttpClient, request: ClistRequest
) -> BoardConstituentPage:
    """按已校验请求获取板块成分股完整行情单页。"""
    text = client.get_text(request.url(), request.params(), config.HEADERS, _is_valid_payload)
    data = parse_jsonp(text)
    if data is None or not (is_ok(data) or is_clist_empty(data)):
        rc = data.get("rc") if data else None
        raise InvalidContentError(f"板块成分行情响应异常：rc={rc!r}")
    return to_board_constituent_full_page(data, request.page, request.page_size)


def fetch_board_constituent_full(
    client: HttpClient, query: BoardConstituentFullQuery
) -> BoardConstituentPage:
    """按查询句柄获取板块成分股完整行情单页。"""
    return fetch_board_constituent_full_request(client, board_constituent_full_request(query))


__all__ = [
    "board_constituent_full_request",
    "fetch_board_constituent_full",
    "fetch_board_constituent_full_request",
]
