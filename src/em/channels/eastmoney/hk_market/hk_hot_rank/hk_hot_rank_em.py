"""东方财富港股个股人气榜：榜单、历史趋势、实时变动与最新排名。

目标地址：https://guba.eastmoney.com/rank/
字段样本：tests/fixtures/eastmoney/hk_hot_rank_live.json（四个 dataset 案例）
限量：榜单单次返回前 100 名（另补一次行情请求）；其余按单只港股返回上游当前窗口
最近人工校验：2026-12-18
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import HkHotRankQuery
from em.domain.units import as_float

_DATASETS = {"rank", "history", "realtime", "latest"}
_CODE_RE = re.compile(r"^\d{5}$")


@dataclass(frozen=True)
class HkHotRankRequest:
    """港股人气榜请求句柄：dataset 与（非榜单时的）5 位港股代码。"""

    dataset: str
    code: str | None = None


def hk_hot_rank_request(query: HkHotRankQuery) -> HkHotRankRequest:
    """校验并构造港股人气榜请求。"""
    dataset = query.dataset
    if not isinstance(dataset, str) or dataset not in _DATASETS:
        raise ValueError(f"未知港股人气榜数据集：{dataset!r}")
    code = query.code
    if dataset != "rank" and (not isinstance(code, str) or not _CODE_RE.fullmatch(code)):
        raise ValueError(f"{dataset} 的 code 必须是 5 位港股代码（保留前导零），收到 {code!r}")
    return HkHotRankRequest(dataset=dataset, code=None if dataset == "rank" else code)


_RANK_FIELDS = ("rank", "code", "name", "price", "change_pct", "change_amount")
_HISTORY_FIELDS = ("calc_date", "rank", "code")
_REALTIME_FIELDS = ("calc_time", "rank")
_LATEST_FIELDS = (
    "market_type",
    "market_all_count",
    "calc_time",
    "inner_code",
    "code",
    "rank",
    "rank_change",
    "history_rank_change",
    "history_rank_change_rank",
    "flag",
)


def _is_hot_payload(text: str) -> bool:
    payload = parse_jsonp(text)
    return isinstance(payload, dict)


def _is_quote_payload(text: str) -> bool:
    payload = parse_jsonp(text)
    return isinstance(payload, dict)


def _number(value: Any) -> float | None:
    return as_float(value)


def _hk_code(value: Any) -> str:
    """上游 ``HK|00700`` / ``00700.HK`` → 5 位港股代码；保持前导零。"""
    s = str(value or "").strip()
    if s.startswith("HK|"):
        s = s[3:]
    if s.endswith(".HK"):
        s = s[:-3]
    return s


def _post(client: HttpClient, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    text = client.post_text(
        f"{config.EMAPPDATA_HOST}{path}",
        payload,
        config.HEADERS,
        validator=_is_hot_payload,
    )
    data = parse_jsonp(text)
    if not isinstance(data, dict) or data.get("code") != 0:
        raise InvalidContentError(f"港股人气榜响应失败：{str(data)[:120]}")
    return data


def _rank_payload(
    code: str | None = None, *, page_size: int = 100, page_no: int = 1
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "appId": config.STOCK_RANK_APP_ID,
        "globalId": config.STOCK_RANK_GLOBAL_ID,
        "marketType": config.HK_STOCK_RANK_MARKET_TYPE,
        "pageNo": page_no,
        "pageSize": page_size,
    }
    if code is not None:
        payload["srcSecurityCode"] = f"HK|{code}"
    return payload


def _quote_map(client: HttpClient, rows: list[Any]) -> dict[str, dict[str, Any]]:
    secids: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        code = _hk_code(row.get("sc"))
        if not _CODE_RE.fullmatch(code):
            continue
        secids.append(f"{config.HK_MARKET_ID}.{code}")
    if not secids:
        return {}
    text = client.get_text(
        f"{config.QUOTE_HOST}{config.ULIST_PATH}",
        {
            "ut": "f057cbcbce2a86e2866ab8877db1d059",
            "fltt": "2",
            "invt": "2",
            "fields": "f14,f3,f12,f2",
            "secids": ",".join(secids),
        },
        config.HEADERS,
        validator=_is_quote_payload,
    )
    payload = parse_jsonp(text)
    if not isinstance(payload, dict) or payload.get("rc") != 0:
        raise InvalidContentError(f"港股人气榜行情响应失败：{str(payload)[:120]}")
    data = payload.get("data")
    if data is not None and not isinstance(data, dict):
        raise InvalidContentError("港股人气榜行情响应 data 不是对象")
    rows_out = (data or {}).get("diff") or []
    if not isinstance(rows_out, list):
        raise InvalidContentError("港股人气榜行情响应 data.diff 不是列表")
    return {
        str(item.get("f12")): item
        for item in rows_out
        if isinstance(item, dict) and item.get("f12") is not None
    }


def _record(fields: tuple[str, ...], values: tuple[Any, ...]) -> DataRecord:
    return DataRecord(fields, values)


def _page(fields: tuple[str, ...], items: list[DataRecord]) -> DataRecordPage:
    return DataRecordPage(fields, len(items), tuple(items))


def _list_rows(payload: dict[str, Any], dataset: str) -> list[dict[str, Any]]:
    data = payload.get("data")
    if data is None:
        return []
    if not isinstance(data, list):
        raise InvalidContentError(f"港股人气榜 {dataset} 的 data 不是列表")
    if any(not isinstance(row, dict) for row in data):
        raise InvalidContentError(f"港股人气榜 {dataset} 的 data 含非对象行")
    return data


def _declared_total(payload: dict[str, Any]) -> int | None:
    """读取可选的分页总数元数据；当前上游单窗口响应不带该字段。"""
    for key in ("total", "count", "totalCount"):
        value = payload.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            return value
    return None


def _fetch_rows(
    client: HttpClient,
    *,
    path: str,
    code: str | None,
    dataset: str,
    key_getter: Callable[[dict[str, Any]], Any],
) -> list[dict[str, Any]]:
    """取一个数据集的完整窗口；若上游未来带 total/count 分页元数据则自动补页。

    当前上游忽略 ``pageNo``（history 固定返回窗口 120 条，真实榜单第 2 页为空），
    因此无总数元数据时严格保持单次请求，并校验天然唯一键避免静默重复。
    """
    page_size = 100
    payload = _post(client, path, _rank_payload(code, page_size=page_size))
    rows = _list_rows(payload, dataset)
    declared = _declared_total(payload)
    page_no = 1
    max_pages = 1 if declared is None else max(1, (declared + page_size - 1) // page_size) + 1
    while declared is not None and len(rows) < declared:
        page_no += 1
        if page_no > max_pages:
            raise InvalidContentError(
                f"港股人气榜 {dataset} 分页不足：期望 {declared} 条，仅取到 {len(rows)} 条"
            )
        next_payload = _post(
            client,
            path,
            _rank_payload(code, page_size=page_size, page_no=page_no),
        )
        next_total = _declared_total(next_payload)
        if next_total is not None and next_total != declared:
            raise InvalidContentError(
                f"港股人气榜 {dataset} 翻页期间总数变化：{declared} → {next_total}"
            )
        more = _list_rows(next_payload, dataset)
        if not more:
            raise InvalidContentError(
                f"港股人气榜 {dataset} 第 {page_no} 页为空，已取 {len(rows)}/{declared} 条"
            )
        rows.extend(more)
    if declared is not None and len(rows) != declared:
        raise InvalidContentError(
            f"港股人气榜 {dataset} 返回条数 {len(rows)} 与声明总数 {declared} 不一致"
        )
    seen: set[Any] = set()
    for row in rows:
        key = key_getter(row)
        if key in (None, "") or key in seen:
            raise InvalidContentError(f"港股人气榜 {dataset} 出现缺失或重复记录键：{key!r}")
        seen.add(key)
    return rows


def _rank_items(client: HttpClient, rows: list[Any]) -> list[DataRecord]:
    quotes = _quote_map(client, rows)
    items: list[DataRecord] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        code = _hk_code(row.get("sc"))
        quote = quotes.get(code, {})
        price = _number(quote.get("f2"))
        change_pct = _number(quote.get("f3"))
        change_amount = (
            round(price * change_pct / 100, 6)
            if price is not None and change_pct is not None
            else None
        )
        items.append(
            _record(
                _RANK_FIELDS,
                (
                    row.get("rk"),
                    code,
                    quote.get("f14"),
                    price,
                    change_pct,
                    change_amount,
                ),
            )
        )
    return items


def fetch_hk_hot_rank_request(client: HttpClient, request: HkHotRankRequest) -> DataRecordPage:
    """按已校验的请求取港股人气榜数据；榜单会补一次 ``push2`` 行情请求。"""
    dataset = request.dataset
    code = request.code

    if dataset == "rank":
        rows = _fetch_rows(
            client,
            path=config.STOCK_HK_RANK_ALL_CURRENT_PATH,
            code=None,
            dataset=dataset,
            key_getter=lambda row: _hk_code(row.get("sc")),
        )
        return _page(_RANK_FIELDS, _rank_items(client, rows))

    if dataset == "history":
        rows = _fetch_rows(
            client,
            path=config.STOCK_HK_RANK_HISTORY_PATH,
            code=code,
            dataset=dataset,
            key_getter=lambda row: row.get("calcTime"),
        )
        return _page(
            _HISTORY_FIELDS,
            [
                _record(_HISTORY_FIELDS, (row.get("calcTime"), row.get("rank"), code))
                for row in rows
            ],
        )

    if dataset == "realtime":
        rows = _fetch_rows(
            client,
            path=config.STOCK_HK_RANK_CURRENT_PATH,
            code=code,
            dataset=dataset,
            key_getter=lambda row: row.get("calcTime"),
        )
        return _page(
            _REALTIME_FIELDS,
            [_record(_REALTIME_FIELDS, (row.get("calcTime"), row.get("rank"))) for row in rows],
        )

    payload = _post(client, config.STOCK_HK_RANK_CURRENT_LATEST_PATH, _rank_payload(code))
    data = payload.get("data")
    if data is None or data == {}:
        return _page(_LATEST_FIELDS, [])
    if not isinstance(data, dict):
        raise InvalidContentError("港股人气榜 latest 的 data 不是对象")
    row = data
    response_code = _hk_code(row.get("srcSecurityCode"))
    if response_code != code:
        raise InvalidContentError(
            f"港股人气榜 latest 返回证券 {response_code!r} 与请求 {code!r} 不一致"
        )
    return _page(
        _LATEST_FIELDS,
        [
            _record(
                _LATEST_FIELDS,
                (
                    row.get("marketType"),
                    row.get("marketAllCount"),
                    row.get("calcTime"),
                    row.get("innerCode"),
                    response_code,
                    row.get("rank"),
                    row.get("rankChange"),
                    row.get("hisRankChange"),
                    row.get("hisRankChange_rank"),
                    row.get("flag"),
                ),
            )
        ],
    )


def fetch_hot_rank(client: HttpClient, query: HkHotRankQuery) -> DataRecordPage:
    """兼容入口：校验查询后按 dataset 取港股人气榜数据。"""
    return fetch_hk_hot_rank_request(client, hk_hot_rank_request(query))


__all__ = ["HkHotRankRequest", "fetch_hk_hot_rank_request", "fetch_hot_rank", "hk_hot_rank_request"]
