"""东方财富个股人气榜：榜单、飙升、历史趋势、粉丝特征、实时、最新、相关股票与热词。

目标地址：https://guba.eastmoney.com/rank/
字段样本：tests/fixtures/eastmoney/stock_hot_rank_live.json（八个 dataset 案例）
限量：榜单/飙升每次返回前 100 名；其余接口按单只证券返回上游当前窗口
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
from em.domain.queries import StockHotRankQuery

_DATASETS = {"rank", "up", "history", "profile", "realtime", "latest", "relate", "keyword"}
_CODE_RE = re.compile(r"^(SZ|SH|BJ)\d{6}$")

_RANK_FIELDS = ("rank", "code", "name", "price", "change_pct", "change_amount")
_UP_FIELDS = (
    "up_rank",
    "rank",
    "rank_change",
    "code",
    "name",
    "price",
    "change_pct",
    "change_amount",
)
_HISTORY_FIELDS = ("calc_date", "rank", "code")
_PROFILE_FIELDS = (
    "calc_time",
    "code",
    "fan_count",
    "new_fan_ratio_pct",
    "new_fan_change_pct",
    "loyal_fan_ratio_pct",
    "loyal_fan_change_pct",
)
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
_RELATE_FIELDS = ("calc_time", "code", "related_code", "related_rate_pct")
_KEYWORD_FIELDS = ("calc_time", "code", "concept_name", "concept_id", "hit_count")


def _is_hot_payload(text: str) -> bool:
    payload = parse_jsonp(text)
    return isinstance(payload, dict) and payload.get("code") == 0


def _is_quote_payload(text: str) -> bool:
    payload = parse_jsonp(text)
    return isinstance(payload, dict) and payload.get("rc") == 0


def _number(value: Any) -> float | None:
    if value in (None, "-", ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _percent(value: Any) -> float | None:
    if isinstance(value, str):
        value = value.strip().removesuffix("%")
    return _number(value)


def _post(client: HttpClient, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    text = client.post_text(
        f"{config.EMAPPDATA_HOST}{path}",
        payload,
        config.HEADERS,
        validator=_is_hot_payload,
    )
    data = parse_jsonp(text)
    if not isinstance(data, dict) or data.get("code") != 0:
        raise InvalidContentError(f"人气榜响应失败：{str(data)[:120]}")
    return data


def _rank_payload(code: str | None = None, *, page_size: int = 100) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "appId": config.STOCK_RANK_APP_ID,
        "globalId": config.STOCK_RANK_GLOBAL_ID,
        "marketType": "",
        "pageNo": 1,
        "pageSize": page_size,
    }
    if code is not None:
        payload["srcSecurityCode"] = code
    return payload


def _quote_map(client: HttpClient, rows: list[Any]) -> dict[str, dict[str, Any]]:
    secids = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        code = str(row.get("sc") or "")
        if len(code) < 3:
            continue
        market = {"SH": "1", "SZ": "0", "BJ": "0"}.get(code[:2])
        if market is None:
            continue
        secids.append(f"{market}.{code[2:]}")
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
    payload = parse_jsonp(text) or {}
    rows_out = (payload.get("data") or {}).get("diff") or []
    return {
        str(item.get("f12")): item
        for item in rows_out
        if isinstance(item, dict) and item.get("f12") is not None
    }


def _record(fields: tuple[str, ...], values: tuple[Any, ...]) -> DataRecord:
    return DataRecord(fields, values)


def _page(fields: tuple[str, ...], items: list[DataRecord]) -> DataRecordPage:
    return DataRecordPage(fields, len(items), tuple(items))


def _rank_items(client: HttpClient, rows: list[Any]) -> list[DataRecord]:
    quotes = _quote_map(client, rows)
    items: list[DataRecord] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        code = str(row.get("sc") or "")
        quote = quotes.get(code[2:], {})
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


def _up_items(client: HttpClient, rows: list[Any]) -> list[DataRecord]:
    quotes = _quote_map(client, rows)
    items: list[DataRecord] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        code = str(row.get("sc") or "")
        quote = quotes.get(code[2:], {})
        price = _number(quote.get("f2"))
        change_pct = _number(quote.get("f3"))
        change_amount = (
            round(price * change_pct / 100, 6)
            if price is not None and change_pct is not None
            else None
        )
        items.append(
            _record(
                _UP_FIELDS,
                (
                    row.get("hrcrk"),
                    row.get("rk"),
                    row.get("hrc"),
                    code,
                    quote.get("f14"),
                    price,
                    change_pct,
                    change_amount,
                ),
            )
        )
    return items


def fetch_hot_rank(client: HttpClient, query: StockHotRankQuery) -> DataRecordPage:
    """按 dataset 取个股人气榜数据；榜单/飙升会补一次行情请求。"""
    dataset = query.dataset
    if not isinstance(dataset, str) or dataset not in _DATASETS:
        raise ValueError(f"未知人气榜数据集：{dataset!r}")
    code = query.code
    if dataset in {"rank", "up"}:
        pass
    elif not isinstance(code, str) or not _CODE_RE.fullmatch(code):
        raise ValueError(f"{dataset} 的 code 必须是 SZ/SH/BJ 加 6 位代码，收到 {code!r}")

    if dataset in {"rank", "up"}:
        path = (
            config.STOCK_RANK_ALL_CURRENT_PATH
            if dataset == "rank"
            else config.STOCK_RANK_ALL_HIS_RC_PATH
        )
        payload = _post(client, path, _rank_payload(page_size=100))
        rows = payload.get("data") or []
        items = _rank_items(client, rows) if dataset == "rank" else _up_items(client, rows)
        return _page(_RANK_FIELDS if dataset == "rank" else _UP_FIELDS, items)

    if dataset == "history":
        payload = _post(client, config.STOCK_RANK_HISTORY_PATH, _rank_payload(code))
        rows = payload.get("data") or []
        return _page(
            _HISTORY_FIELDS,
            [
                _record(_HISTORY_FIELDS, (row.get("calcTime"), row.get("rank"), code))
                for row in rows
                if isinstance(row, dict)
            ],
        )

    if dataset == "profile":
        payload = _post(client, config.STOCK_RANK_HISTORY_PROFILE_PATH, _rank_payload(code))
        rows = payload.get("data") or []
        return _page(
            _PROFILE_FIELDS,
            [
                _record(
                    _PROFILE_FIELDS,
                    (
                        row.get("calcTime"),
                        code,
                        row.get("uidCount"),
                        _percent(row.get("newUidRate")),
                        _percent(row.get("newUidChangeRank")),
                        _percent(row.get("oldUidRate")),
                        _percent(row.get("oldUidChangeRank")),
                    ),
                )
                for row in rows
                if isinstance(row, dict)
            ],
        )

    if dataset == "realtime":
        payload = _post(client, config.STOCK_RANK_CURRENT_PATH, _rank_payload(code))
        rows = payload.get("data") or []
        return _page(
            _REALTIME_FIELDS,
            [
                _record(_REALTIME_FIELDS, (row.get("calcTime"), row.get("rank")))
                for row in rows
                if isinstance(row, dict)
            ],
        )

    if dataset == "latest":
        payload = _post(client, config.STOCK_RANK_CURRENT_LATEST_PATH, _rank_payload(code))
        row = payload.get("data") or {}
        if not isinstance(row, dict) or not row:
            return _page(_LATEST_FIELDS, [])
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
                        row.get("srcSecurityCode"),
                        row.get("rank"),
                        row.get("rankChange"),
                        row.get("hisRankChange"),
                        row.get("hisRankChange_rank"),
                        row.get("flag"),
                    ),
                )
            ],
        )

    if dataset == "relate":
        payload = _post(client, config.STOCK_RANK_FOLLOW_PATH, _rank_payload(code))
        rows = payload.get("data") or []
        return _page(
            _RELATE_FIELDS,
            [
                _record(
                    _RELATE_FIELDS,
                    (
                        row.get("calcTime"),
                        row.get("srcSecurityCode"),
                        row.get("followSrcSecurityCode"),
                        _percent(row.get("rate")),
                    ),
                )
                for row in rows
                if isinstance(row, dict)
            ],
        )

    payload = _post(client, config.STOCK_RANK_KEYWORD_PATH, _rank_payload(code))
    rows = payload.get("data") or []
    return _page(
        _KEYWORD_FIELDS,
        [
            _record(
                _KEYWORD_FIELDS,
                (
                    row.get("calcTime"),
                    row.get("srcSecurityCode"),
                    row.get("conceptName"),
                    row.get("conceptId"),
                    row.get("hitCount"),
                ),
            )
            for row in rows
            if isinstance(row, dict)
        ],
    )


__all__ = ["fetch_hot_rank"]
