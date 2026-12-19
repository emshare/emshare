"""沪深京 clist 板块快照的通用翻页与完整性校验。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.request import ClistRequest
from em.core.errors import IncompleteSnapshotError, InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.units import as_float

RowMapper = Callable[[dict[str, Any], int], tuple[Any, ...]]


def _is_valid(text: str) -> bool:
    """传输层只判断可解析为 JSON 对象；业务 rc 错误留给页面解析显式报错，不当作代理劫持重试。"""
    return isinstance(parse_jsonp(text), dict)


def _fetch_page(client: HttpClient, request: ClistRequest, subject: str) -> dict[str, Any]:
    text = client.get_text(request.url(), request.params(), config.HEADERS, validator=_is_valid)
    payload = parse_jsonp(text)
    if not isinstance(payload, dict):
        raise InvalidContentError(f"{subject}响应不是有效 JSON 对象")
    if payload.get("rc") != 0:
        message = str(payload.get("message") or "")[:120]
        raise InvalidContentError(f"{subject}响应失败：rc={payload.get('rc')!r} {message}".rstrip())
    return payload


def _sorted_rows(rows: list[dict[str, Any]], sort_desc_by: str | None) -> list[dict[str, Any]]:
    if sort_desc_by is None:
        return rows

    def key(row: dict[str, Any]) -> tuple[bool, float]:
        value = as_float(row.get(sort_desc_by))
        return (value is None, -(value or 0.0))

    return sorted(rows, key=key)


def _page(
    fields: tuple[str, ...],
    total: int,
    rows: list[dict[str, Any]],
    mapper: RowMapper,
    sort_desc_by: str | None,
) -> DataRecordPage:
    ordered = _sorted_rows(rows, sort_desc_by)
    items = tuple(
        DataRecord(fields, mapper(row, sequence)) for sequence, row in enumerate(ordered, start=1)
    )
    return DataRecordPage(fields=fields, total=total, items=items)


def fetch_clist_snapshot(
    client: HttpClient,
    request: ClistRequest,
    *,
    subject: str,
    fields: tuple[str, ...],
    mapper: RowMapper,
    identity_field: str | tuple[str, ...] = "f12",
    sort_desc_by: str | None = "f3",
    required_fields: tuple[str, ...] = (),
) -> DataRecordPage:
    """按上游 100 条/页翻完全部页，校验总数、页长与证券代码唯一。

    身份键默认取主证券代码 ``f12``；多市场合并且 ticker 可能重复时传列元组
    （如美股全市场 ``("f13", "f12")`` 组成 f13.f12）。缺页、总数漂移、行列长度
    不符或跨页重复均抛 ``IncompleteSnapshotError``，并在 ``partial`` 保留已映射记录。
    """
    first = _fetch_page(client, request, subject)
    raw_block = first.get("data")
    if raw_block is None:
        block: dict[str, Any] = {}
    elif isinstance(raw_block, dict):
        block = raw_block
    else:
        raise InvalidContentError(f"{subject}响应 data 不是对象")
    total = int(block.get("total") or 0)
    if total < 0:
        raise InvalidContentError(f"{subject}响应 total 非法：{total}")
    if total == 0:
        diff = block.get("diff")
        if diff not in (None, []):
            if not isinstance(diff, list):
                raise InvalidContentError(f"{subject}响应 data.diff 不是列表")
            raise IncompleteSnapshotError(
                DataRecordPage(fields=fields, total=0, items=()),
                0,
                total,
                subject=f"{subject}（total=0 但返回 {len(diff)} 行）",
            )
        return DataRecordPage(fields=fields, total=0, items=())
    page_size = request.page_size
    pages = (total + page_size - 1) // page_size
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()

    def partial() -> DataRecordPage:
        return _page(fields, total, rows, mapper, sort_desc_by)

    identity_fields = (identity_field,) if isinstance(identity_field, str) else identity_field

    def _identity(row: dict[str, Any]) -> str:
        parts: list[str] = []
        for field in identity_fields:
            raw = row.get(field)
            part = "" if raw is None else str(raw).strip()
            if not part or part == "-":
                return ""
            parts.append(part)
        return ".".join(parts)

    def append_page(payload: dict[str, Any], expected: int) -> None:
        block = payload.get("data") or {}
        if int(block.get("total") or 0) != total:
            raise IncompleteSnapshotError(partial(), len(rows), total, subject=subject)
        diff = block.get("diff") or []
        if not isinstance(diff, list) or len(diff) != expected:
            raise IncompleteSnapshotError(partial(), len(rows), total, subject=subject)
        for row in diff:
            if not isinstance(row, dict):
                raise IncompleteSnapshotError(partial(), len(rows), total, subject=subject)
            missing = [field for field in required_fields if field not in row]
            if missing:
                raise InvalidContentError(f"{subject}响应行缺少上游列：{', '.join(missing[:8])}")
            code = _identity(row)
            if not code or code in seen:
                raise IncompleteSnapshotError(partial(), len(rows), total, subject=subject)
            seen.add(code)
            rows.append(row)

    append_page(first, min(page_size, total))
    for page_number in range(2, pages + 1):
        payload = _fetch_page(client, replace(request, page=page_number), subject)
        expected = min(page_size, total - (page_number - 1) * page_size)
        append_page(payload, expected)
    if len(rows) != total:
        raise IncompleteSnapshotError(partial(), len(rows), total, subject=subject)
    return _page(fields, total, rows, mapper, sort_desc_by)


__all__ = ["fetch_clist_snapshot"]
