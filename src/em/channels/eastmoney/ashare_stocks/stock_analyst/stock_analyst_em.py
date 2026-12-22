"""东方财富分析师：年度排行、最新/历史跟踪成分股与历史指数。

目标地址：https://data.eastmoney.com/invest/invest/list.html
字段样本：tests/fixtures/eastmoney/stock_analyst_live.json（四个 dataset 案例）
限量：排行按年度取前 100 人；详情按分析师代码翻完全部页
最近人工校验：2026-12-13
"""

from __future__ import annotations

import re
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import StockAnalystQuery

_DATASETS = {"rank", "latest", "history", "index"}
_YEAR_RE = re.compile(r"^\d{4}$")

_RANK_FIELDS = (
    "analyst_id",
    "analyst_name",
    "update_date",
    "year",
    "org_name",
    "org_code",
    "index_value",
    "year_yield",
    "yield_3m",
    "yield_6m",
    "yield_12m",
    "stock_count",
    "latest_stock_name",
    "secucode",
    "latest_stock_code",
    "newest_stock_rating",
    "industry_code",
    "industry_name",
)
_LATEST_FIELDS = (
    "rating_date",
    "trade_market_code",
    "analyst_id",
    "analyst_name",
    "trade_date",
    "stock_code",
    "secucode",
    "stock_name",
    "change_date",
    "rating_name",
    "close_forward_adjprice",
    "new_price",
    "current_change_pct",
)
_HISTORY_FIELDS = (
    "trade_market_code",
    "analyst_id",
    "analyst_name",
    "stock_code",
    "secucode",
    "stock_name",
    "change_date",
    "bfchange_date",
    "rating_name",
    "reason",
    "change_rate",
)
_INDEX_FIELDS = (
    "analyst_id",
    "analyst_name",
    "org_code",
    "org_name",
    "index_pvalue",
    "index_value",
    "trade_date",
    "update_date",
    "index_hvalue",
    "index_change",
    "index_change_pct",
)


_SOURCES = {
    "latest": (
        "RATING_DATE",
        "TRADE_MARKET_CODE",
        "ANALYST_CODE",
        "ANALYST_NAME",
        "TRADE_DATE",
        "SECURITY_CODE",
        "SECUCODE",
        "SECURITY_NAME_ABBR",
        "CHANGE_DATE",
        "RATING_NAME",
        "CLOSE_FORWARD_ADJPRICE",
        "NEW_PRICE",
        "CURRENT_CHANGE",
    ),
    "history": (
        "TRADE_MARKET_CODE",
        "ANALYST_CODE",
        "ANALYST_NAME",
        "SECURITY_CODE",
        "SECUCODE",
        "SECURITY_NAME_ABBR",
        "CHANGE_DATE",
        "BFCHANGE_DATE",
        "RATING_NAME",
        "REASON",
        "CHANGE_RATE",
    ),
    "index": (
        "ANALYST_CODE",
        "ANALYST_NAME",
        "ORG_CODE",
        "ORG_NAME",
        "INDEX_PVALUE",
        "INDEX_VALUE",
        "TRADE_DATE",
        "UPDATE_DATE",
        "INDEX_HVALUE",
        "INDEX_CHANGE",
        "INDEX_CHANGE_RATE",
    ),
}


def _get(client: HttpClient, url: str, params: dict[str, Any]) -> dict[str, Any]:
    text = client.get_text(
        url, params, config.HEADERS, validator=lambda raw: isinstance(parse_jsonp(raw), dict)
    )
    payload = parse_jsonp(text)
    if not isinstance(payload, dict):
        raise InvalidContentError("分析师响应不是 JSON")
    return payload


def _result(payload: dict[str, Any], label: str) -> dict[str, Any]:
    result = payload.get("result")
    if result is None:
        message = str(payload.get("message") or "")
        if message and "为空" not in message:
            raise InvalidContentError(f"{label}：{message}")
        return {}
    if not isinstance(result, dict):
        raise InvalidContentError(f"{label} result 结构异常")
    return result


def _page(fields: tuple[str, ...], items: list[DataRecord]) -> DataRecordPage:
    return DataRecordPage(fields, len(items), tuple(items))


def _record(fields: tuple[str, ...], values: tuple[Any, ...]) -> DataRecord:
    return DataRecord(fields, values)


def _fetch_rank(client: HttpClient, year: str) -> DataRecordPage:
    items: list[DataRecord] = []
    page = 1
    while page <= 20:
        payload = _get(
            client,
            f"{config.ANALYST_RANK_HOST}{config.ANALYST_RANK_PATH}",
            {
                "sortColumns": "YEAR_YIELD",
                "sortTypes": "-1",
                "pageSize": "500",
                "pageNumber": str(page),
                "reportName": "RPT_ANALYST_INDEX_RANK",
                "columns": "ALL",
                "source": "WEB",
                "client": "WEB",
                "filter": f'(YEAR="{year}")',
                "distinct": "ANALYST_CODE",
                "limit": "top100",
            },
        )
        result = _result(payload, "分析师排行响应")
        rows = result.get("data") or []
        items.extend(
            _record(
                _RANK_FIELDS,
                (
                    row.get("ANALYST_CODE"),
                    row.get("ANALYST_NAME"),
                    row.get("TRADE_DATE"),
                    row.get("YEAR"),
                    row.get("ORG_NAME"),
                    row.get("ORG_CODE"),
                    row.get("INDEX_VALUE"),
                    row.get("YEAR_YIELD"),
                    row.get("YIELD_3"),
                    row.get("YIELD_6"),
                    row.get("YIELD_12"),
                    row.get("SECURITY_COUNT"),
                    row.get("SECURITY_NAME_ABBR"),
                    row.get("SECUCODE"),
                    row.get("SECURITY_CODE"),
                    row.get("NEWEST_STOCK_RATING"),
                    row.get("INDUSTRY_CODE"),
                    row.get("INDUSTRY_NAME"),
                ),
            )
            for row in rows
            if isinstance(row, dict)
        )
        pages = int(result.get("pages") or 1)
        if pages > 20:
            raise InvalidContentError("分析师排行分页超过 20 页")
        if page >= pages:
            break
        page += 1
    return _page(_RANK_FIELDS, items)


def fetch_analyst(client: HttpClient, query: StockAnalystQuery) -> DataRecordPage:
    """按 dataset 抓取分析师排行或 F10 详情。"""
    dataset = query.dataset
    if dataset not in _DATASETS:
        raise ValueError(f"未知分析师数据集：{dataset!r}")
    if dataset == "rank":
        if not _YEAR_RE.fullmatch(query.year or ""):
            raise ValueError(f"year 必须是 4 位年份，收到 {query.year!r}")
        return _fetch_rank(client, query.year)

    analyst_id = (query.analyst_id or "").strip()
    if not analyst_id:
        raise ValueError("分析师详情必须提供 analyst_id")
    reports = {
        "latest": ("RPT_RESEARCHER_NTCSTOCK", "CHANGE_DATE", _LATEST_FIELDS),
        "history": ("RPT_RESEARCHER_HISTORYSTOCK", "CHANGE_DATE", _HISTORY_FIELDS),
        "index": ("RPT_RESEARCHER_DETAILS", "TRADE_DATE", _INDEX_FIELDS),
    }
    report, sort_column, fields = reports[dataset]
    items: list[DataRecord] = []
    page = 1
    while page <= 200:
        payload = _get(
            client,
            f"{config.ANALYST_DETAIL_HOST}{config.ANALYST_DETAIL_PATH}",
            {
                "reportName": report,
                "columns": "ALL",
                "source": "WEB",
                "client": "WEB",
                "sortColumns": sort_column,
                "sortTypes": "-1",
                "pageNumber": str(page),
                "pageSize": "500",
                "filter": f'(ANALYST_CODE="{analyst_id}")',
            },
        )
        result = _result(payload, "分析师详情响应")
        rows = result.get("data") or []
        items.extend(
            _record(fields, tuple(row.get(source) for source in _SOURCES[dataset]))
            for row in rows
            if isinstance(row, dict)
        )
        pages = int(result.get("pages") or 1)
        if pages > 200:
            raise InvalidContentError("分析师详情分页超过 200 页")
        if page >= pages:
            break
        page += 1
    return _page(fields, items)


__all__ = ["fetch_analyst"]
