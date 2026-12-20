"""A 股 F10 单股十大股东与十大流通股东。

目标地址：https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/Index?type=web&code=SH600519#sdgd-0
字段样本：tests/fixtures/eastmoney/shareholder_top10_live.json（holding / free_holding 案例）
限量：单次返回指定股票与报告期的前 10 名股东，无分页；报告期须为季末，留空取最近已结束季末
最近人工校验：2026-12-19
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    number,
    report_period,
    required_text,
    text,
    validate_required_text,
)
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import ShareholderTop10Query

_DATASETS = {"holding", "free_holding"}
_ENDPOINTS = {"holding": "PageSDGD", "free_holding": "PageSDLTGD"}
_RESPONSE_KEYS = {"holding": "sdgd", "free_holding": "sdltgd"}
_CODE_RE = re.compile(r"^\d{6}$")

_HOLDING_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("report_date", "END_DATE", day),
    Column("rank", "HOLDER_RANK", number),
    Column("holder_name", "HOLDER_NAME", text),
    Column("share_type", "SHARES_TYPE", text),
    Column("shares", "HOLD_NUM", number),
    Column("shares_ratio", "HOLD_NUM_RATIO", number),
    Column("shares_change", "HOLD_NUM_CHANGE", text),
    Column("shares_change_pct", "CHANGE_RATIO", number),
)

_FREE_HOLDING_COLUMNS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("report_date", "END_DATE", day),
    Column("rank", "HOLDER_RANK", number),
    Column("holder_name", "HOLDER_NAME", text),
    Column("holder_type", "HOLDER_TYPE", text),
    Column("share_type", "SHARES_TYPE", text),
    Column("shares", "HOLD_NUM", number),
    Column("shares_ratio", "FREE_HOLDNUM_RATIO", number),
    Column("shares_change", "HOLD_NUM_CHANGE", text),
    Column("shares_change_pct", "CHANGE_RATIO", number),
)

_COLUMNS = {"holding": _HOLDING_COLUMNS, "free_holding": _FREE_HOLDING_COLUMNS}
_FIELDS = {
    dataset: tuple(column.field for column in columns) for dataset, columns in _COLUMNS.items()
}


@dataclass(frozen=True)
class ShareholderTop10Request:
    """F10 十大股东请求句柄：dataset、带市场前缀的代码与 YYYY-MM-DD 报告期。"""

    dataset: str
    market_code: str
    report_date: str

    def url(self) -> str:
        return f"{config.EMWEB_HOST}{config.SHAREHOLDER_F10_PAGE_PATH}/{_ENDPOINTS[self.dataset]}"

    def params(self) -> dict[str, str]:
        return {"code": self.market_code, "date": self.report_date}


def _market_prefix(code: str) -> str:
    """按 A 股代码前缀补 F10 所需市场前缀：SH / SZ / BJ。"""
    if code.startswith(("60", "68", "69", "90")):
        return "SH"
    if code.startswith(("00", "20", "30")):
        return "SZ"
    if code.startswith(("43", "83", "87", "88", "92")):
        return "BJ"
    raise ValueError(f"code 无法识别所属市场：{code!r}")


def shareholder_top10_request(query: ShareholderTop10Query) -> ShareholderTop10Request:
    """校验并构造 F10 十大股东请求；report_date 留空取最近已结束季末。"""
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset not in _DATASETS:
        raise ValueError(f"dataset 必须是 holding / free_holding，收到 {query.dataset!r}")
    code = validate_required_text(query.code, "code")
    if not _CODE_RE.fullmatch(code):
        raise ValueError(f"code 必须是 6 位 A 股代码，收到 {query.code!r}")
    prefix = _market_prefix(code)
    report_date = report_period(query.report_date)
    return ShareholderTop10Request(
        dataset=dataset,
        market_code=f"{prefix}{code}",
        report_date=report_date,
    )


def _is_json_object(value: str) -> bool:
    try:
        payload = json.loads(value)
    except (TypeError, ValueError):
        return False
    return isinstance(payload, dict)


def _map_row(
    row: dict[str, Any], columns: tuple[Column, ...], fields: tuple[str, ...]
) -> DataRecord:
    missing = [str(column.source) for column in columns if column.source not in row]
    if missing:
        raise InvalidContentError(f"十大股东响应缺少字段：{', '.join(missing)}")
    return DataRecord(
        fields,
        tuple(column.convert(row.get(str(column.source))) for column in columns),
    )


def fetch_shareholder_top10_request(
    client: HttpClient, request: ShareholderTop10Request
) -> DataRecordPage:
    """按已校验请求获取指定股票与报告期的前 10 名股东。"""
    text_payload = client.get_text(
        request.url(),
        request.params(),
        config.HEADERS,
        _is_json_object,
    )
    payload = json.loads(text_payload)
    if not isinstance(payload, dict):
        raise InvalidContentError("十大股东响应不是 JSON 对象")
    if payload.get("status") not in (None, 0):
        message = payload.get("message") or payload.get("status")
        raise InvalidContentError(f"十大股东接口返回错误：{message}")
    key = _RESPONSE_KEYS[request.dataset]
    rows = payload.get(key)
    if not isinstance(rows, list):
        message = payload.get("message") or f"缺少列表 {key}"
        raise InvalidContentError(f"十大股东响应异常：{message}")
    columns = _COLUMNS[request.dataset]
    fields = _FIELDS[request.dataset]
    items: list[DataRecord] = []
    for row in rows:
        if not isinstance(row, dict):
            raise InvalidContentError(f"十大股东响应 {key} 含非对象行")
        items.append(_map_row(row, columns, fields))
    return DataRecordPage(fields, len(items), tuple(items))


def fetch_shareholder_top10(client: HttpClient, query: ShareholderTop10Query) -> DataRecordPage:
    """按查询句柄读取十大股东或十大流通股东。"""
    return fetch_shareholder_top10_request(client, shareholder_top10_request(query))


__all__ = [
    "ShareholderTop10Request",
    "fetch_shareholder_top10",
    "fetch_shareholder_top10_request",
    "shareholder_top10_request",
]
