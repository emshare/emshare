"""东方财富美股全市场实时行情（140 页自动翻完，代码统一 f13.f12，美元/股）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#us_stocks
字段样本：tests/fixtures/eastmoney/us_stock_spot_live.json（完整 140 页真实响应）
限量：每页 100 条自动翻完全部页；仅 all 数据集，价格美元、成交量股
最近人工校验：2026-12-19
"""

from __future__ import annotations

from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.clist_snapshot import fetch_clist_snapshot
from em.channels.eastmoney.request import ClistRequest
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import UsStockSpotQuery
from em.domain.units import as_float

_DATASETS = {"all"}
US_STOCK_SPOT_FIELDS = (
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
    "volume",
    "turnover",
    "amplitude",
    "turnover_rate",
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
    "f5",
    "f6",
    "f7",
    "f8",
    "f13",
    "f12",
)


def _validate(query: UsStockSpotQuery) -> None:
    if not isinstance(query.dataset, str) or query.dataset not in _DATASETS:
        raise ValueError(f"未知美股全市场数据集：{query.dataset!r}（仅支持 all）")


def _code(row: dict[str, Any]) -> str:
    market = row.get("f13")
    ticker = row.get("f12")
    return f"{market}.{ticker}" if market is not None and ticker else ""


def _map_spot_row(row: dict[str, Any], sequence: int) -> tuple[Any, ...]:
    return (
        sequence,
        str(row.get("f14") or ""),
        as_float(row.get("f2")),
        as_float(row.get("f4")),
        as_float(row.get("f3")),
        as_float(row.get("f17")),
        as_float(row.get("f15")),
        as_float(row.get("f16")),
        as_float(row.get("f18")),
        as_float(row.get("f20")),
        as_float(row.get("f9")),
        as_float(row.get("f5")),
        as_float(row.get("f6")),
        as_float(row.get("f7")),
        as_float(row.get("f8")),
        _code(row),
    )


def to_us_spot_page(payload: dict[str, Any]) -> DataRecordPage:
    """解析单页美股全市场响应（用于首/末页证据与文档样例展示）。"""
    block = payload.get("data") or {}
    total = int(block.get("total") or 0)
    rows = [row for row in (block.get("diff") or []) if isinstance(row, dict)]
    items = tuple(
        DataRecord(US_STOCK_SPOT_FIELDS, _map_spot_row(row, index))
        for index, row in enumerate(rows, start=1)
    )
    return DataRecordPage(US_STOCK_SPOT_FIELDS, total, items)


def us_stock_spot_request(query: UsStockSpotQuery | None = None) -> ClistRequest:
    """构造美股全市场行情单页请求（fltt=2 原值、每页 100 条、紧凑 10 参数）。"""
    query = query or UsStockSpotQuery()
    _validate(query)
    return ClistRequest(
        host=config.US_SPOT_HOST,
        fs=config.US_SPOT_FS,
        fields=config.US_LIST_FIELDS,
        fid=config.US_SPOT_FID,
        page=1,
        page_size=config.US_SPOT_PAGE_SIZE,
        fltt="2",
        ut=config.CLIST_GUEST_UT,
        compact=True,
        compact_invt=True,
    )


def fetch_us_stock_spot(
    client: HttpClient, query: UsStockSpotQuery | None = None
) -> DataRecordPage:
    """抓取全部美股实时行情，自动翻完 140 页并校验总数与代码唯一。"""
    query = query or UsStockSpotQuery()
    request = us_stock_spot_request(query)
    return fetch_clist_snapshot(
        client,
        request,
        subject="美股全市场行情",
        fields=US_STOCK_SPOT_FIELDS,
        mapper=_map_spot_row,
        identity_field=("f13", "f12"),
        sort_desc_by=None,
        required_fields=_SOURCE_FIELDS,
    )


__all__ = [
    "US_STOCK_SPOT_FIELDS",
    "fetch_us_stock_spot",
    "to_us_spot_page",
    "us_stock_spot_request",
]
