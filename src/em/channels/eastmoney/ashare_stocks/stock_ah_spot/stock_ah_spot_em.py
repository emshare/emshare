"""东方财富 AH 股比价实时行情快照（clist 游客接口，延迟约 15 分钟）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#ah_comparison
字段样本：tests/fixtures/eastmoney/stock_ah_spot_live.json（全部 AH 股三页）
限量：上游每页 100 条，应用层自动翻页并校验 H 股代码（f12）唯一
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
from em.domain.queries import StockAhSpotQuery
from em.domain.units import scaled

_FIELDS = (
    "sequence",
    "h_name",
    "h_code",
    "h_price_hkd",
    "h_change_pct",
    "h_change_hkd",
    "a_code",
    "a_name",
    "a_price_rmb",
    "a_change_pct",
    "ratio",
    "premium_pct",
)
_SOURCE_FIELDS = (
    "f14",
    "f12",
    "f2",
    "f3",
    "f4",
    "f191",
    "f193",
    "f186",
    "f187",
    "f189",
    "f188",
)


def _map_row(row: dict[str, Any], sequence: int) -> tuple[Any, ...]:
    return (
        sequence,
        str(row.get("f14") or ""),
        str(row.get("f12") or ""),
        scaled(row.get("f2"), 1000.0),
        scaled(row.get("f3")),
        scaled(row.get("f4"), 1000.0),
        str(row.get("f191") or ""),
        str(row.get("f193") or ""),
        scaled(row.get("f186")),
        scaled(row.get("f187")),
        scaled(row.get("f189")),
        scaled(row.get("f188")),
    )


def stock_ah_spot_request(
    query: StockAhSpotQuery | None = None,
    page: int = 1,
    page_size: int = config.STOCK_LIST_PAGE_SIZE,
) -> ClistRequest:
    """构造全部 AH 股比价单页请求；单页上限 100 条。"""
    query = query or StockAhSpotQuery()
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset != "all":
        raise ValueError(f"未知 AH 股比价数据集：{dataset!r}（仅支持 all）")
    return ClistRequest(
        host=config.PUSH2_DELAY_HOST,
        fs=config.STOCK_AH_SPOT_FS,
        fields=config.STOCK_AH_SPOT_FIELDS,
        fid=config.STOCK_AH_SPOT_FID,
        page=page,
        page_size=min(page_size, config.STOCK_LIST_PAGE_SIZE),
        fltt="1",
        include_ut=False,
    )


def fetch_stock_ah_spot(
    client: HttpClient, query: StockAhSpotQuery | None = None
) -> DataRecordPage:
    """翻完全部 AH 股比价并返回完整记录页。"""
    query = query or StockAhSpotQuery()
    request = stock_ah_spot_request(query)
    return fetch_clist_snapshot(
        client,
        request,
        subject="AH 股比价快照",
        fields=_FIELDS,
        mapper=_map_row,
        required_fields=_SOURCE_FIELDS,
    )


__all__ = ["fetch_stock_ah_spot", "stock_ah_spot_request"]
