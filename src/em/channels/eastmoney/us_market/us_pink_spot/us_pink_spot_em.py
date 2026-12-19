"""东方财富美股粉单市场行情（10 页自动翻完；fltt=1 下 ÷1000/÷100 还原）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#us_pink
字段样本：tests/fixtures/eastmoney/us_pink_spot_live.json（完整 10 页真实响应）
限量：每页 100 条共 10 页；仅 all 数据集，价格美元、大量 0/空值保留为空
最近人工校验：2026-12-19
"""

from __future__ import annotations

from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.clist_snapshot import fetch_clist_snapshot
from em.channels.eastmoney.request import ClistRequest
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import UsPinkSpotQuery
from em.domain.units import as_float, scaled

_DATASETS = {"all"}
US_PINK_SPOT_FIELDS = (
    "sequence",
    "name",
    "price",
    "change",
    "change_pct",
    "open",
    "high",
    "low",
    "pre_close",
    "total_market_cap",
    "pe",
    "code",
)
_SOURCE_FIELDS = (
    "f14",
    "f2",
    "f4",
    "f3",
    "f17",
    "f15",
    "f16",
    "f18",
    "f20",
    "f9",
    "f13",
    "f12",
)


def _validate(query: UsPinkSpotQuery) -> None:
    if not isinstance(query.dataset, str) or query.dataset not in _DATASETS:
        raise ValueError(f"未知美股粉单数据集：{query.dataset!r}（仅支持 all）")


def _code(row: dict[str, Any]) -> str:
    market = row.get("f13")
    ticker = row.get("f12")
    return f"{market}.{ticker}" if market is not None and ticker else ""


def _map_pink_row(row: dict[str, Any], sequence: int) -> tuple[Any, ...]:
    # 粉单上游固定以 ÷1000 放大价格/涨跌额/昨收，÷100 放大涨跌幅（不是按 f1 缩放）
    return (
        sequence,
        str(row.get("f14") or ""),
        scaled(row.get("f2"), 1000),
        scaled(row.get("f4"), 1000),
        scaled(row.get("f3"), 100),
        scaled(row.get("f17"), 1000),
        scaled(row.get("f15"), 1000),
        scaled(row.get("f16"), 1000),
        scaled(row.get("f18"), 1000),
        as_float(row.get("f20")),
        as_float(row.get("f9")),
        _code(row),
    )


def to_us_pink_page(payload: dict[str, Any]) -> DataRecordPage:
    """解析单页粉单响应（用于首/末页证据与文档样例展示）。"""
    block = payload.get("data") or {}
    total = int(block.get("total") or 0)
    rows = [row for row in (block.get("diff") or []) if isinstance(row, dict)]
    items = tuple(
        DataRecord(US_PINK_SPOT_FIELDS, _map_pink_row(row, index))
        for index, row in enumerate(rows, start=1)
    )
    return DataRecordPage(US_PINK_SPOT_FIELDS, total, items)


def us_pink_spot_request(query: UsPinkSpotQuery | None = None) -> ClistRequest:
    """构造粉单市场单页请求（fltt=1、invt=1、不含 wbp2u、含 dect）。"""
    query = query or UsPinkSpotQuery()
    _validate(query)
    return ClistRequest(
        host=config.US_PINK_HOST,
        fs=config.US_PINK_FS,
        fields=config.US_LIST_FIELDS,
        fid=config.US_PINK_FID,
        page=1,
        page_size=config.US_SPOT_PAGE_SIZE,
        fltt="1",
        ut=config.CLIST_GUEST_UT,
        invt="1",
        include_wbp2u=False,
    )


def fetch_us_pink_spot(client: HttpClient, query: UsPinkSpotQuery | None = None) -> DataRecordPage:
    """抓取全部粉单市场行情，自动翻完 10 页并校验总数与代码唯一。"""
    query = query or UsPinkSpotQuery()
    request = us_pink_spot_request(query)
    return fetch_clist_snapshot(
        client,
        request,
        subject="美股粉单行情",
        fields=US_PINK_SPOT_FIELDS,
        mapper=_map_pink_row,
        identity_field=("f13", "f12"),
        sort_desc_by=None,
        required_fields=_SOURCE_FIELDS,
    )


__all__ = [
    "US_PINK_SPOT_FIELDS",
    "fetch_us_pink_spot",
    "to_us_pink_page",
    "us_pink_spot_request",
]
