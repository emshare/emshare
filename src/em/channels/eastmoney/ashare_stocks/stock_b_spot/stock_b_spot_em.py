"""东方财富 B 股实时行情快照（沪深 B 股，clist 游客接口）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#hs_b_board
字段样本：tests/fixtures/eastmoney/stock_b_spot_live.json（全部 B 股两页）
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
from em.domain.queries import StockBSpotQuery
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
    "total_market_cap",
    "float_market_cap",
    "change_speed",
    "change_5m",
    "change_60d",
    "change_ytd",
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
    "f20",
    "f21",
    "f22",
    "f11",
    "f24",
    "f25",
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
        as_float(row.get("f20")),
        as_float(row.get("f21")),
        as_float(row.get("f22")),
        as_float(row.get("f11")),
        as_float(row.get("f24")),
        as_float(row.get("f25")),
    )


def stock_b_spot_request(
    query: StockBSpotQuery | None = None,
    page: int = 1,
    page_size: int = config.STOCK_LIST_PAGE_SIZE,
) -> ClistRequest:
    """构造 B 股实时行情单页请求；单页上限 100 条。"""
    query = query or StockBSpotQuery()
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset != "all":
        raise ValueError(f"未知 B 股行情数据集：{dataset!r}（仅支持 all）")
    return ClistRequest(
        host=config.B_SPOT_HOST,
        fs=config.STOCK_B_SPOT_FS,
        fields=config.STOCK_B_SPOT_FIELDS,
        fid=config.STOCK_B_SPOT_FID,
        page=page,
        page_size=min(page_size, config.STOCK_LIST_PAGE_SIZE),
        fltt="2",
        ut=config.CLIST_GUEST_UT,
        compact=True,
        compact_invt=True,
    )


def fetch_stock_b_spot(client: HttpClient, query: StockBSpotQuery | None = None) -> DataRecordPage:
    """翻完全部 B 股行情并返回完整记录页。"""
    query = query or StockBSpotQuery()
    request = stock_b_spot_request(query)
    return fetch_clist_snapshot(
        client,
        request,
        subject="B 股行情快照",
        fields=_FIELDS,
        mapper=_map_row,
        required_fields=_SOURCE_FIELDS,
    )


__all__ = ["fetch_stock_b_spot", "stock_b_spot_request"]
