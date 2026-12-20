"""港股实时列表完整上游列（clist，fltt=2；覆盖全部 / 主板 / 创业板）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#hk_stocks
字段样本：tests/fixtures/eastmoney/hk_stock_list_full_live.json（all 案例）
限量：默认 20 条/页，单页上限 100；单页取数，不自动翻页
最近人工校验：2026-12-20
"""

from __future__ import annotations

import re

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.mapping import (
    is_clist_empty,
    is_ok,
    parse_jsonp,
    to_hk_stock_list_full_page,
)
from em.channels.eastmoney.request import ClistRequest
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import HkStockListFullPage
from em.domain.queries import HkStockListFullQuery

_SORT_RE = re.compile(r"^f\d+$")

# 范围 -> fs：all 对齐上游港股实时全量（主板 + 创业板 + ETF/基金 + 债券）
_SCOPE_FS = {
    "all": "m:128 t:3,m:128 t:4,m:128 t:1,m:128 t:2",
    "main": "m:128 t:3",
    "gem": "m:128 t:4",
}


def normalize_scope(scope: str) -> str:
    """把范围规范为已知值；未知回退 all。"""
    return scope if scope in _SCOPE_FS else "all"


def scope_fs(scope: str) -> str:
    """范围 -> 上游 fs 过滤串。"""
    return _SCOPE_FS[normalize_scope(scope)]


def hk_stock_list_full_request(query: HkStockListFullQuery) -> ClistRequest:
    """校验查询并构造港股全字段实时列表单页请求。"""
    sort = validate_required_text(query.sort, "sort")
    if not _SORT_RE.fullmatch(sort):
        raise ValueError(f"sort 必须是上游 f* 排序字段，收到 {query.sort!r}")
    for name, value, upper in (("page", query.page, None), ("size", query.size, 100)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} 必须是正整数，收到 {value!r}")
        if upper is not None and value > upper:
            raise ValueError(f"{name} 不能超过 {upper}，收到 {value!r}")
    return ClistRequest(
        host=config.HK_QUOTE_HOST,
        fs=scope_fs(query.scope),
        fields=config.HK_STOCK_LIST_FULL_FIELDS,
        fid=sort,
        page=query.page,
        page_size=query.size,
        fltt="2",
    )


def _is_valid_payload(value: str) -> bool:
    data = parse_jsonp(value)
    return is_ok(data) or is_clist_empty(data)


def fetch_hk_stock_list_full_request(
    client: HttpClient, request: ClistRequest
) -> HkStockListFullPage:
    """按已校验请求获取港股全字段实时列表单页。"""
    text = client.get_text(request.url(), request.params(), config.HEADERS, _is_valid_payload)
    data = parse_jsonp(text)
    if data is None or not (is_ok(data) or is_clist_empty(data)):
        rc = data.get("rc") if data else None
        raise InvalidContentError(f"港股列表响应异常：rc={rc!r}")
    return to_hk_stock_list_full_page(data, request.page, request.page_size)


def fetch_hk_stock_list_full(
    client: HttpClient, query: HkStockListFullQuery
) -> HkStockListFullPage:
    """按查询句柄获取港股全字段实时列表单页。"""
    return fetch_hk_stock_list_full_request(client, hk_stock_list_full_request(query))


__all__ = [
    "fetch_hk_stock_list_full",
    "fetch_hk_stock_list_full_request",
    "hk_stock_list_full_request",
    "normalize_scope",
    "scope_fs",
]
