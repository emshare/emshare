"""东方财富两网及退市行情快照（当前板块，非全部历史退市名录）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#staq_net_board
字段样本：tests/fixtures/eastmoney/stock_a_stop_live.json（两网及退市四页）
限量：上游每页 100 条，应用层自动翻页并校验代码（f12）唯一
最近人工校验：2026-12-18
"""

from __future__ import annotations

from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.clist_snapshot import fetch_clist_snapshot
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.request import ClistRequest
from em.core.transport import HttpClient
from em.domain.models import DataRecordPage
from em.domain.queries import StockAStopQuery
from em.domain.units import as_float

_FIELDS = (
    "sequence",
    "code",
    "name",
    "price",
    "change_pct",
    "change",
    "volume",
    "turnover",
    "amplitude",
    "high",
    "low",
    "open",
    "pre_close",
    "volume_ratio",
    "turnover_rate",
    "pe_dynamic",
    "pb",
)
_SOURCE_FIELDS = (
    "f12",
    "f14",
    "f2",
    "f3",
    "f4",
    "f5",
    "f6",
    "f7",
    "f15",
    "f16",
    "f17",
    "f18",
    "f10",
    "f8",
    "f9",
    "f23",
)


def _map_row(row: dict[str, Any], sequence: int) -> tuple[Any, ...]:
    return (
        sequence,
        str(row.get("f12") or ""),
        str(row.get("f14") or ""),
        as_float(row.get("f2")),
        as_float(row.get("f3")),
        as_float(row.get("f4")),
        as_float(row.get("f5")),
        as_float(row.get("f6")),
        as_float(row.get("f7")),
        as_float(row.get("f15")),
        as_float(row.get("f16")),
        as_float(row.get("f17")),
        as_float(row.get("f18")),
        as_float(row.get("f10")),
        as_float(row.get("f8")),
        as_float(row.get("f9")),
        as_float(row.get("f23")),
    )


def stock_a_stop_request(
    query: StockAStopQuery | None = None,
    page: int = 1,
    page_size: int = config.STOCK_LIST_PAGE_SIZE,
) -> ClistRequest:
    """构造两网及退市行情单页请求；单页上限 100 条。"""
    query = query or StockAStopQuery()
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset != "all":
        raise ValueError(f"未知两网及退市行情数据集：{dataset!r}（仅支持 all）")
    return ClistRequest(
        host=config.A_STOP_HOST,
        fs=config.STOCK_A_STOP_FS,
        fields=config.STOCK_A_STOP_FIELDS,
        fid=config.STOCK_A_STOP_FID,
        page=page,
        page_size=min(page_size, config.STOCK_LIST_PAGE_SIZE),
        fltt="2",
        ut=config.CLIST_GUEST_UT,
        compact=True,
        compact_invt=True,
    )


def fetch_stock_a_stop(client: HttpClient, query: StockAStopQuery | None = None) -> DataRecordPage:
    """翻完两网及退市当前板块行情并返回完整记录页。"""
    query = query or StockAStopQuery()
    request = stock_a_stop_request(query)
    return fetch_clist_snapshot(
        client,
        request,
        subject="两网及退市行情快照",
        fields=_FIELDS,
        mapper=_map_row,
        required_fields=_SOURCE_FIELDS,
    )


__all__ = ["fetch_stock_a_stop", "stock_a_stop_request"]
