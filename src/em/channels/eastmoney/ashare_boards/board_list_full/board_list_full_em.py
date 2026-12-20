"""板块列表完整上游列（clist，fltt=2；概念 / 行业 / 地域板块）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#industry_board
字段样本：tests/fixtures/eastmoney/board_list_full_live.json（concept / industry 案例）
限量：默认 20 条/页，单页上限 100；单页取数，不自动翻页
最近人工校验：2026-12-20
"""

from __future__ import annotations

import re

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_boards.board_industry_list.board_industry_list_em import fs_of
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.mapping import (
    is_clist_empty,
    is_ok,
    parse_jsonp,
    to_board_list_full_page,
)
from em.channels.eastmoney.request import ClistRequest
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import BoardListFullPage
from em.domain.queries import BoardListQuery

_SORT_RE = re.compile(r"^f\d+$")


def board_list_full_request(query: BoardListQuery) -> ClistRequest:
    """校验排序/分页并构造板块列表完整上游列请求。"""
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
        fs=fs_of(query),
        fields=config.BOARD_LIST_FULL_FIELDS,
        fid=sort,
        page=query.page,
        page_size=query.size,
        fltt="2",
    )


def _is_valid_payload(value: str) -> bool:
    data = parse_jsonp(value)
    return is_ok(data) or is_clist_empty(data)


def fetch_board_list_full_request(client: HttpClient, request: ClistRequest) -> BoardListFullPage:
    """按已校验请求获取板块列表完整上游列单页。"""
    text = client.get_text(request.url(), request.params(), config.HEADERS, _is_valid_payload)
    data = parse_jsonp(text)
    if data is None or not (is_ok(data) or is_clist_empty(data)):
        rc = data.get("rc") if data else None
        raise InvalidContentError(f"板块列表响应异常：rc={rc!r}")
    return to_board_list_full_page(data, request.page, request.page_size)


def fetch_board_list_full(client: HttpClient, query: BoardListQuery) -> BoardListFullPage:
    """按查询句柄获取板块列表完整上游列单页。"""
    return fetch_board_list_full_request(client, board_list_full_request(query))


__all__ = [
    "board_list_full_request",
    "fetch_board_list_full",
    "fetch_board_list_full_request",
]
