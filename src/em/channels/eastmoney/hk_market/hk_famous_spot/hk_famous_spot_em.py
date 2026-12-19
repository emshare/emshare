"""东方财富知名港股实时行情快照（push2 子域 clist）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#hk_wellknown
字段样本：tests/fixtures/eastmoney/hk_famous_spot_live.json（两页真实响应）
限量：上游单页上限 100 条，total=111 需要翻 2 页；应用层翻完并校验代码唯一
最近人工校验：2026-12-18
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import parse_jsonp, to_hk_stock_list_page
from em.channels.eastmoney.request import ClistRequest
from em.core.errors import IncompleteSnapshotError, InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import HkQuote, HkStockListPage
from em.domain.queries import HkFamousSpotQuery

_SUBJECT = "知名港股快照"


@dataclass(frozen=True)
class HkFamousSpotRequest:
    """知名港股快照请求句柄：单页上限 100 条。"""

    page_size: int = config.HK_FAMOUS_PAGE_SIZE


def hk_famous_spot_request(query: HkFamousSpotQuery | None = None) -> HkFamousSpotRequest:
    """校验并构造知名港股快照请求；查询当前无可变参数。"""
    del query
    return HkFamousSpotRequest(page_size=config.HK_FAMOUS_PAGE_SIZE)


def famous_spot_request(page: int = 1, page_size: int = config.HK_FAMOUS_PAGE_SIZE) -> ClistRequest:
    """构造知名港股 clist 单页请求；上游单页上限 100 条。"""
    return ClistRequest(
        host=config.HK_FAMOUS_HOST,
        fs=config.HK_FAMOUS_FS,
        fields=config.HK_FAMOUS_FIELDS,
        fid="f3",
        page=page,
        page_size=min(page_size, config.HK_FAMOUS_PAGE_SIZE),
    )


def _is_valid(text: str) -> bool:
    return isinstance(parse_jsonp(text), dict)


def _fetch_page(
    client: HttpClient, page: int, page_size: int
) -> tuple[HkStockListPage, dict[str, Any]]:
    request = famous_spot_request(page, page_size)
    text = client.get_text(request.url(), request.params(), config.HEADERS, validator=_is_valid)
    payload = parse_jsonp(text)
    if not isinstance(payload, dict):
        raise InvalidContentError("知名港股行情响应不是有效 JSON 对象")
    if payload.get("rc") != 0:
        raise InvalidContentError(
            f"知名港股行情响应失败：rc={payload.get('rc')!r} "
            f"{str(payload.get('message') or '')[:120]}".rstrip()
        )
    raw_block = payload.get("data")
    if raw_block is not None and not isinstance(raw_block, dict):
        raise InvalidContentError("知名港股行情响应 data 不是对象")
    if isinstance(raw_block, dict):
        diff = raw_block.get("diff")
        if diff is not None and not isinstance(diff, list):
            raise InvalidContentError("知名港股行情响应 data.diff 不是列表")
    return to_hk_stock_list_page(payload), payload


def fetch_hk_famous_spot_request(
    client: HttpClient, request: HkFamousSpotRequest
) -> HkStockListPage:
    """按已校验请求翻完知名港股全部页并校验总数、页长与代码唯一。"""
    page_size = request.page_size
    first, first_payload = _fetch_page(client, 1, page_size)
    total = first.total
    if total < 0:
        raise InvalidContentError(f"知名港股快照 total 非法：{total}")
    if total == 0:
        if first.items:
            raise IncompleteSnapshotError(
                HkStockListPage(total=0, items=()),
                0,
                total,
                subject=f"{_SUBJECT}（total=0 但返回 {len(first.items)} 行）",
            )
        raw_block = first_payload.get("data") or {}
        diff = raw_block.get("diff") if isinstance(raw_block, dict) else None
        if diff not in (None, []):
            raise InvalidContentError("知名港股快照 total=0 但 data.diff 非空")
        return HkStockListPage(total=0, items=())
    pages = math.ceil(total / page_size)
    expected_first = min(page_size, total)
    items: list[HkQuote] = list(first.items)
    codes = {item.code for item in items}
    partial = HkStockListPage(total=total, items=tuple(items))
    if len(items) != expected_first or len(codes) != len(items):
        raise IncompleteSnapshotError(partial, len(items), total, subject=_SUBJECT)
    for page_number in range(2, pages + 1):
        chunk, _ = _fetch_page(client, page_number, page_size)
        expected = min(page_size, total - (page_number - 1) * page_size)
        if chunk.total != total or len(chunk.items) != expected:
            raise IncompleteSnapshotError(
                HkStockListPage(total=total, items=tuple(items)),
                len(items),
                total,
                subject=_SUBJECT,
            )
        for item in chunk.items:
            if item.code in codes:
                raise IncompleteSnapshotError(
                    HkStockListPage(total=total, items=tuple(items)),
                    len(items),
                    total,
                    subject=_SUBJECT,
                )
            codes.add(item.code)
            items.append(item)
    if len(items) != total:
        raise IncompleteSnapshotError(
            HkStockListPage(total=total, items=tuple(items)),
            len(items),
            total,
            subject=_SUBJECT,
        )
    return HkStockListPage(total=total, items=tuple(items))


def fetch_hk_famous_spot(
    client: HttpClient, query: HkFamousSpotQuery | None = None
) -> HkStockListPage:
    """兼容入口：构造请求后翻完知名港股全部页。"""
    return fetch_hk_famous_spot_request(client, hk_famous_spot_request(query))


__all__ = [
    "HkFamousSpotRequest",
    "famous_spot_request",
    "fetch_hk_famous_spot",
    "fetch_hk_famous_spot_request",
    "hk_famous_spot_request",
]
