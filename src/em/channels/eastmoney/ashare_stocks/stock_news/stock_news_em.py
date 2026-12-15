"""东方财富资讯：财经早餐、全球财经快讯与个股新闻搜索。

目标地址：https://finance.eastmoney.com/
字段样本：tests/fixtures/eastmoney/stock_news_live.json（三个 dataset 案例）
限量：财经早餐按 200 条/页翻到末页；全球快讯最近 200 条；个股新闻按关键词最多 100 条
最近人工校验：2026-12-13
"""

from __future__ import annotations

import json
import re
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import StockNewsQuery

_DATASETS = {"breakfast", "global", "stock"}
_TAG_RE = re.compile(r"</?em>")

_BREAKFAST_FIELDS = ("code", "published_at", "title", "summary", "media_name", "url")
_GLOBAL_FIELDS = ("code", "published_at", "title", "summary", "stock_list")
_STOCK_FIELDS = ("code", "published_at", "title", "content", "media_name", "url")


def _clean(value: Any) -> str:
    return _TAG_RE.sub("", str(value or ""))


def _get(client: HttpClient, url: str, params: dict[str, Any]) -> dict[str, Any]:
    text = client.get_text(
        url, params, config.HEADERS, validator=lambda raw: isinstance(parse_jsonp(raw), dict)
    )
    payload = parse_jsonp(text)
    if not isinstance(payload, dict):
        raise InvalidContentError("资讯响应不是 JSON")
    return payload


def _page(fields: tuple[str, ...], items: list[DataRecord]) -> DataRecordPage:
    return DataRecordPage(fields, len(items), tuple(items))


def fetch_news(client: HttpClient, query: StockNewsQuery) -> DataRecordPage:
    """按 dataset 抓取资讯；财经早餐自动翻到末页，个股新闻要求 keyword。"""
    dataset = query.dataset
    if dataset not in _DATASETS:
        raise ValueError(f"未知资讯数据集：{dataset!r}")
    if dataset == "breakfast":
        items: list[DataRecord] = []
        page = 1
        while True:
            payload = _get(
                client,
                f"{config.NEWS_LIST_HOST}{config.NEWS_LIST_PATH}",
                {
                    "client": "web",
                    "biz": "web_news_col",
                    "column": "1207",
                    "order": "1",
                    "needInteractData": "0",
                    "page_index": str(page),
                    "page_size": "200",
                    "req_trace": "1710314682980",
                    "fields": "code,showTime,title,mediaName,summary,image,url,uniqueUrl,Np_dst",
                },
            )
            data = payload.get("data")
            if not isinstance(data, dict):
                raise InvalidContentError("财经早餐响应缺少 data")
            rows = data.get("list") or []
            items.extend(
                _record(
                    _BREAKFAST_FIELDS,
                    (
                        row.get("code"),
                        row.get("showTime"),
                        _clean(row.get("title")),
                        _clean(row.get("summary")),
                        row.get("mediaName"),
                        row.get("url") or row.get("uniqueUrl"),
                    ),
                )
                for row in rows
                if isinstance(row, dict)
            )
            if len(rows) < 200:
                break
            page += 1
            if page > 20:
                raise InvalidContentError("财经早餐分页超过 20 页")
        return _page(_BREAKFAST_FIELDS, items)

    if dataset == "global":
        payload = _get(
            client,
            f"{config.NEWS_GLOBAL_HOST}{config.NEWS_GLOBAL_PATH}",
            {
                "client": "web",
                "biz": "web_724",
                "fastColumn": "102",
                "sortEnd": "",
                "pageSize": "200",
                "req_trace": "1710315450384",
            },
        )
        data = payload.get("data")
        if not isinstance(data, dict):
            raise InvalidContentError("全球快讯响应缺少 data")
        rows = data.get("fastNewsList") or []
        return _page(
            _GLOBAL_FIELDS,
            [
                _record(
                    _GLOBAL_FIELDS,
                    (
                        row.get("code"),
                        row.get("showTime"),
                        _clean(row.get("title")),
                        _clean(row.get("summary")),
                        ",".join(row.get("stockList") or []),
                    ),
                )
                for row in rows
                if isinstance(row, dict)
            ],
        )

    keyword = (query.keyword or "").strip()
    if not keyword:
        raise ValueError("stock 资讯必须提供 keyword")
    inner = {
        "uid": "",
        "keyword": keyword,
        "type": ["cmsArticleWebOld"],
        "client": "web",
        "clientType": "web",
        "clientVersion": "curr",
        "param": {
            "cmsArticleWebOld": {
                "searchScope": "default",
                "sort": "default",
                "pageIndex": 1,
                "pageSize": 100,
                "preTag": "<em>",
                "postTag": "</em>",
            }
        },
    }
    text = client.get_text(
        f"{config.NEWS_SEARCH_HOST}{config.NEWS_SEARCH_PATH}",
        {
            "cb": "jQuery35101792940631092459_1764599530165",
            "param": json.dumps(inner, ensure_ascii=False),
            "_": "1764599530176",
        },
        config.HEADERS,
        validator=lambda raw: isinstance(parse_jsonp(raw), dict),
    )
    payload = parse_jsonp(text) or {}
    result = payload.get("result")
    if not isinstance(result, dict):
        raise InvalidContentError("个股新闻响应缺少 result")
    rows = result.get("cmsArticleWebOld") or []
    return _page(
        _STOCK_FIELDS,
        [
            _record(
                _STOCK_FIELDS,
                (
                    row.get("code"),
                    row.get("date"),
                    _clean(row.get("title")),
                    _clean(row.get("content")),
                    row.get("mediaName"),
                    row.get("url"),
                ),
            )
            for row in rows
            if isinstance(row, dict)
        ],
    )


def _record(fields: tuple[str, ...], values: tuple[Any, ...]) -> DataRecord:
    return DataRecord(fields, values)


__all__ = ["fetch_news"]
