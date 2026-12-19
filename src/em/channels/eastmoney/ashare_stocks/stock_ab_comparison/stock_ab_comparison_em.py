"""东方财富 AB 股比价快照（clist 游客接口，全部 AB 股比价）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#ab_comparison
字段样本：tests/fixtures/eastmoney/stock_ab_comparison_live.json（全部 AB 股一页）
限量：上游每页 100 条，应用层自动翻页并校验主证券代码（f12）唯一
最近人工校验：2026-12-18
"""

from __future__ import annotations

from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.clist_snapshot import fetch_clist_snapshot
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.request import ClistRequest
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecordPage
from em.domain.queries import StockAbComparisonQuery
from em.domain.units import scaled

_FIELDS = (
    "sequence",
    "b_code",
    "b_name",
    "b_price",
    "b_change_pct",
    "a_code",
    "a_name",
    "a_price",
    "a_change_pct",
    "a_change",
    "ratio",
)
_SOURCE_FIELDS = (
    "f201",
    "f203",
    "f196",
    "f197",
    "f12",
    "f14",
    "f2",
    "f3",
    "f4",
    "f199",
)


def _b_price_factor(code: str) -> float:
    if not code:
        raise InvalidContentError("AB 股比价记录缺少 B 股代码（f201）")
    if code.startswith("900"):
        return 1000.0
    if code.startswith(("200", "201")):
        return 100.0
    raise InvalidContentError(f"无法识别 B 股代码所属市场：{code!r}")


def _map_row(row: dict[str, Any], sequence: int) -> tuple[Any, ...]:
    b_code = str(row.get("f201") or "")
    return (
        sequence,
        b_code,
        str(row.get("f203") or ""),
        scaled(row.get("f196"), _b_price_factor(b_code)),
        scaled(row.get("f197")),
        str(row.get("f12") or ""),
        str(row.get("f14") or ""),
        scaled(row.get("f2")),
        scaled(row.get("f3")),
        scaled(row.get("f4")),
        scaled(row.get("f199")),
    )


def stock_ab_comparison_request(
    query: StockAbComparisonQuery | None = None,
    page: int = 1,
    page_size: int = config.STOCK_LIST_PAGE_SIZE,
) -> ClistRequest:
    """构造全部 AB 股比价单页请求；单页上限 100 条。"""
    query = query or StockAbComparisonQuery()
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset != "all":
        raise ValueError(f"未知 AB 股比价数据集：{dataset!r}（仅支持 all）")
    return ClistRequest(
        host=config.QUOTE_HOST,
        fs=config.STOCK_AB_COMPARISON_FS,
        fields=config.STOCK_AB_COMPARISON_FIELDS,
        fid=config.STOCK_AB_COMPARISON_FID,
        page=page,
        page_size=min(page_size, config.STOCK_LIST_PAGE_SIZE),
        fltt="1",
        include_ut=False,
    )


def fetch_stock_ab_comparison(
    client: HttpClient, query: StockAbComparisonQuery | None = None
) -> DataRecordPage:
    """翻完全部 AB 股比价并返回完整记录页。"""
    query = query or StockAbComparisonQuery()
    request = stock_ab_comparison_request(query)
    return fetch_clist_snapshot(
        client,
        request,
        subject="AB 股比价快照",
        fields=_FIELDS,
        mapper=_map_row,
        required_fields=_SOURCE_FIELDS,
    )


__all__ = ["fetch_stock_ab_comparison", "stock_ab_comparison_request"]
