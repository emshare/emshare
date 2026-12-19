"""东方财富知名美股六类行情（单页返回，代码统一 f13.f12，美元/股）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#us_wellknown
字段样本：tests/fixtures/eastmoney/us_famous_spot_live.json（六类真实响应）
限量：单页最多 500 只；按 category 选择六类之一，价格美元、成交量不输出
最近人工校验：2026-12-18
"""

from __future__ import annotations

from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import is_ok, parse_jsonp
from em.channels.eastmoney.request import ClistRequest
from em.core.errors import IncompleteSnapshotError, InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import UsFamousSpotQuery
from em.domain.units import as_float

US_FAMOUS_SPOT_FIELDS = (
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
    "f13",
    "f12",
)
_CATEGORY_KEYS = tuple(config.US_FAMOUS_CATEGORIES)


def normalize_famous_category(value: object) -> str:
    """校验知名美股类别：支持英文键与六类中文名，非法值显式报错。"""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"未知知名美股类别：{value!r}（仅支持六类）")
    token = value.strip()
    if token in config.US_FAMOUS_ALIASES:
        return config.US_FAMOUS_ALIASES[token]
    lowered = token.lower()
    if lowered not in config.US_FAMOUS_CATEGORIES:
        raise ValueError(
            f"未知知名美股类别：{value!r}（仅支持 {', '.join(_CATEGORY_KEYS)} 或对应中文名）"
        )
    return lowered


def us_famous_spot_request(query: UsFamousSpotQuery | None = None) -> ClistRequest:
    """构造知名美股单页请求（np=2、pz=500、fltt=2 原值）。"""
    query = query or UsFamousSpotQuery()
    category = normalize_famous_category(query.category)
    _, market_code = config.US_FAMOUS_CATEGORIES[category]
    return ClistRequest(
        host=config.US_FAMOUS_HOST,
        fs=f"b:MK{market_code}",
        fields=config.US_LIST_FIELDS,
        fid="f3",
        page=1,
        page_size=config.US_FAMOUS_PAGE_SIZE,
        fltt="2",
        ut=config.CLIST_GUEST_UT,
        compact=True,
        compact_invt=True,
        np="2",
    )


def _code(row: dict[str, Any]) -> str:
    market = row.get("f13")
    ticker = row.get("f12")
    return f"{market}.{ticker}" if market is not None and ticker else ""


def _map_famous_row(row: dict[str, Any], sequence: int) -> DataRecord:
    values = (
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
        _code(row),
    )
    return DataRecord(US_FAMOUS_SPOT_FIELDS, values)


def _is_valid(text: str) -> bool:
    return is_ok(parse_jsonp(text))


def fetch_us_famous_spot(
    client: HttpClient, query: UsFamousSpotQuery | None = None
) -> DataRecordPage:
    """抓取某一类知名美股；diff 为 dict 时按 0..N 键顺序映射。"""
    query = query or UsFamousSpotQuery()
    request = us_famous_spot_request(query)
    text = client.get_text(request.url(), request.params(), config.HEADERS, validator=_is_valid)
    payload: Any = parse_jsonp(text)
    if not isinstance(payload, dict) or not is_ok(payload):
        raise InvalidContentError(f"知名美股响应失败：{str(payload)[:120]}")
    raw_block = payload.get("data")
    if raw_block is None:
        block: dict[str, Any] = {}
    elif isinstance(raw_block, dict):
        block = raw_block
    else:
        raise InvalidContentError("知名美股响应 data 不是对象")
    total = int(block.get("total") or 0)
    diff = block.get("diff")
    if diff is None:
        diff = {}
    if isinstance(diff, dict):
        try:
            sorted_items = sorted(
                ((int(key), value) for key, value in diff.items()),
                key=lambda item: item[0],
            )
        except (TypeError, ValueError) as exc:
            raise InvalidContentError(f"知名美股 diff 索引不是整数键：{str(diff)[:120]}") from exc
        if any(not isinstance(value, dict) for _, value in sorted_items):
            raise InvalidContentError("知名美股 diff 含非对象行")
        rows = [value for _, value in sorted_items]
    elif isinstance(diff, list):
        if any(not isinstance(row, dict) for row in diff):
            raise InvalidContentError("知名美股 diff 含非对象行")
        rows = list(diff)
    else:
        raise InvalidContentError("知名美股 diff 既不是 dict 也不是 list")
    if total < 0:
        raise InvalidContentError(f"知名美股响应 total 非法：{total}")
    if total == 0:
        if rows:
            raise IncompleteSnapshotError(
                DataRecordPage(US_FAMOUS_SPOT_FIELDS, 0, ()),
                0,
                total,
                subject=f"知名美股行情（total=0 但返回 {len(rows)} 行）",
            )
        return DataRecordPage(US_FAMOUS_SPOT_FIELDS, 0, ())
    for row in rows:
        missing = [field for field in _SOURCE_FIELDS if field not in row]
        if missing:
            raise InvalidContentError(f"知名美股响应行缺少上游列：{', '.join(missing[:8])}")
    items = tuple(_map_famous_row(row, index) for index, row in enumerate(rows, start=1))
    if len(items) != total:
        partial = DataRecordPage(US_FAMOUS_SPOT_FIELDS, total, items)
        raise IncompleteSnapshotError(partial, len(items), total, subject="知名美股行情")
    return DataRecordPage(US_FAMOUS_SPOT_FIELDS, total, items)


__all__ = [
    "US_FAMOUS_SPOT_FIELDS",
    "fetch_us_famous_spot",
    "normalize_famous_category",
    "us_famous_spot_request",
]
