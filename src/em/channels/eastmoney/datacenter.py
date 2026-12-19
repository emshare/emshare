"""数据中心（datacenter-web）报表的公共部分：按列声明的行映射、单位换算、过滤条件、单页解析。

每个报表接口只声明“领域字段 ← 上游列 + 换算”（``Column``），本模块据此生成要请求的列与行映射，
几十张报表不再各写一遍解析代码。
"""

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, fields
from datetime import date, datetime, timedelta, timezone
from typing import Any, Generic, TypeVar

from em.channels.eastmoney import config
from em.channels.eastmoney.request import DatacenterRequest, unique_columns
from em.core.errors import InvalidContentError, UpstreamBusyError
from em.domain.models import DataRecord
from em.domain.units import YUAN_PER_WAN, YUAN_PER_YI, as_float

T = TypeVar("T")

# ---------------------------------------------------------------- 字段换算


def text(value: Any) -> str | None:
    """文本：None、空串、``-`` 映射为 None。"""
    if value is None:
        return None
    s = str(value).strip()
    return s if s and s != "-" else None


def required_text(value: Any) -> str:
    """必填文本（代码 / 名称）：缺失时为空串，与其他模型的 code / name 一致。"""
    return text(value) or ""


def number(value: Any) -> float | None:
    return as_float(value)


def integer(value: Any) -> int | None:
    f = as_float(value)
    return int(f) if f is not None else None


def day(value: Any) -> str | None:
    """日期截断：``2026-11-06 00:00:00`` → ``2026-11-06``。"""
    s = text(value)
    return s[:10] if s else None


def month(value: Any) -> str | None:
    """月度日期截断：``2023-08`` / ``2023-08-01 00:00:00`` → ``2023-08``。"""
    s = text(value)
    return s[:7] if s else None


def pct_of_ratio(value: Any) -> float | None:
    """比例 → %（``0.0215`` → ``2.15``）：数据中心有的列给比例、有的给 %，统一成本工程的 % 口径。"""
    f = as_float(value)
    return None if f is None else round(f * 100, 10)


def pct_from_hundred(value: Any) -> float | None:
    """上游将百分数放大 100 倍时，除以 100 还原为普通百分比。"""
    f = as_float(value)
    return None if f is None else round(f / 100, 10)


def from_wan(value: Any) -> float | None:
    """万元 / 万股 → 元 / 股。"""
    f = as_float(value)
    return None if f is None else round(f * YUAN_PER_WAN, 4)


def from_yi(value: Any) -> float | None:
    """亿元 → 元。"""
    f = as_float(value)
    return None if f is None else round(f * YUAN_PER_YI, 4)


def market_of(value: Any) -> str | None:
    """``SECUCODE`` 后缀 → 领域市场：``000525.SZ`` → ``sz``，可连同代码传给 ``stock_kline_em``。"""
    s = text(value)
    if not s or "." not in s:
        return None
    suffix = s.rsplit(".", 1)[1].lower()
    return suffix if suffix in ("sh", "sz", "bj") else None


def codes_of(value: Any) -> tuple[str, ...]:
    """空格分隔的 ``SECUCODE`` 列表 → 代码元组：``600127.SH 600261.SH`` → ``("600127", "600261")``。"""
    s = text(value)
    return tuple(token.split(".", 1)[0] for token in s.split()) if s else ()


def required_day(value: Any) -> str:
    """必填日期（一天一行的报表以日期为键）：缺失时为空串。"""
    return day(value) or ""


def _pairs(value: Any) -> list[tuple[str, str]]:
    """``000338|潍柴动力,000725|京东方A`` → ``[("000338", "潍柴动力"), ("000725", "京东方A")]``。"""
    s = text(value)
    if not s:
        return []
    pairs: list[tuple[str, str]] = []
    for item in s.split(","):
        code, _, name = item.strip().partition("|")
        if code:
            pairs.append((code, name.strip()))
    return pairs


def pair_codes(value: Any) -> tuple[str, ...]:
    """逗号分隔的 ``代码|简称`` 列表里的代码：``000338|潍柴动力,000725|京东方A`` → ``("000338", "000725")``。"""
    return tuple(code for code, _ in _pairs(value))


def pair_names(value: Any) -> str | None:
    """逗号分隔的 ``代码|简称`` 列表里的简称，空格分隔（写法同龙虎榜活跃营业部的股票列表）。"""
    names = [name for _, name in _pairs(value) if name]
    return " ".join(names) if names else None


# ---------------------------------------------------------------- 列声明


@dataclass(frozen=True)
class Column:
    """一列映射：领域字段 ← 上游列经 ``convert`` 换算；``source`` 为元组时把几列的值一起交给 ``convert``。"""

    field: str
    source: str | tuple[str, ...]
    convert: Callable[[Any], Any] = text

    def sources(self) -> tuple[str, ...]:
        return self.source if isinstance(self.source, tuple) else (self.source,)


# 过滤条件里的列名：(COL>='x') / (COL="x") / (COL in (...)) / ( | COL="x")
_FILTER_COLUMN_RE = re.compile(r"\(\s*\|?\s*([A-Z][A-Z0-9_]*)\s*(?:>=|<=|<>|!=|=|>|<|\s+in\b)")


def filter_columns(filter: str) -> tuple[str, ...]:
    """过滤条件引用的列。这些列要一并请求：上游对拼错的过滤字段静默忽略（返回整张表），
    对拼错的返回列则报 9501，借此把上游改名暴露出来。"""
    return unique_columns(_FILTER_COLUMN_RE.findall(filter))


def _require_response_columns(row: dict[str, Any], columns: Iterable[str]) -> None:
    missing = [column for column in columns if column not in row]
    if missing:
        raise InvalidContentError(f"报表响应缺少请求字段：{', '.join(missing)}")


@dataclass(frozen=True)
class ReportSpec(Generic[T]):
    """一张数据中心报表：报表名、模型、列映射、默认排序。各接口据此拼请求，解析由 ``map_row`` 完成。

    ``key_columns`` 是不映射、但用来区分行的列（如龙虎榜的 ``TRADE_ID``），一并请求，
    保证整行去重时不会把两条真实记录当成一条。``distinct`` 只对已知会重复返回同一行的报表打开。
    """

    report: str
    model: Callable[..., T]
    columns: tuple[Column, ...]
    sort: tuple[tuple[str, int], ...] = ()  # (列, 1 升序 / -1 降序)
    key_columns: tuple[str, ...] = ()
    distinct: bool = False
    identity_columns: tuple[str, ...] = ()

    def map_row(self, row: dict[str, Any]) -> T:
        if self.identity_columns:
            _require_response_columns(
                row,
                unique_columns(
                    (source for column in self.columns for source in column.sources()),
                    self.identity_columns,
                ),
            )
        values: dict[str, Any] = {}
        for column in self.columns:
            if isinstance(column.source, tuple):
                values[column.field] = column.convert(tuple(row.get(s) for s in column.source))
            else:
                values[column.field] = column.convert(row.get(column.source))
        return self.model(**values)

    def request(self, filter: str = "", latest_of: str = "") -> DatacenterRequest[T]:
        """拼单页请求；``latest_of`` 非空表示查询没给日期，取该列最新的一天（见 ``DatacenterRequest``）。"""
        response_columns = unique_columns(
            *(column.sources() for column in self.columns),
            self.key_columns,
            filter_columns(filter),
            self.identity_columns,
            (latest_of,) if latest_of else (),
        )

        def map_row(row: dict[str, Any]) -> T:
            if self.identity_columns:
                _require_response_columns(row, response_columns)
            return self.map_row(row)

        return DatacenterRequest(
            report=self.report,
            columns=unique_columns(
                *(c.sources() for c in self.columns),
                self.key_columns,
                filter_columns(filter),
                self.identity_columns,
                (latest_of,) if latest_of else (),
            ),
            mapper=map_row,
            filter=filter,
            sort_columns=tuple(c for c, _ in self.sort),
            sort_types=tuple(t for _, t in self.sort),
            latest_of=latest_of,
            distinct=self.distinct,
            identity_columns=self.identity_columns,
        )


def record_request(
    report: str,
    columns: tuple[Column, ...],
    *,
    derived_columns: tuple[Column, ...] = (),
    computed_columns: tuple[Column, ...] = (),
    required_columns: tuple[str, ...] = (),
    filter: str = "",
    sort: tuple[tuple[str, int], ...] = (),
    page_size: int = config.DATACENTER_PAGE_SIZE,
    quote_columns: str = "",
    latest_of: str = "",
    latest_filter: str | None = None,
    max_items: int = 0,
    identity_columns: tuple[str, ...] = (),
    optional_columns: tuple[str, ...] = (),
    strict_pagination: bool = False,
    distinct: bool = False,
    host: str = config.DATACENTER_HOST,
    path: str = config.DATACENTER_PATH,
    source: str = "WEB",
    client: str = "WEB",
    version: str = "",
) -> DatacenterRequest[DataRecord]:
    """构造有序记录请求。

    ``computed_columns`` 使用上游分号后的计算列语法；``derived_columns`` 由 quoteColumns 提供。
    ``required_columns`` 补充计算依赖、不公开输出的上游列；``latest_of`` 指定日期留空时先取该列最新值。
    ``latest_filter`` 覆盖“取最新值”那一步的过滤条件；``max_items`` 最多返回的条数（0 表示不限制）。
    ``optional_columns`` 是上游只对部分行返回的列（如同行比较的 ``PAIMING``）：仍会请求，
    缺失时映射为 ``None``，不参与响应列完整性检查。
    ``strict_pagination`` 对未声明身份的报表启用响应列完整性、页数、页长和跨页重复行校验。
    """

    output_columns = (*columns, *computed_columns, *derived_columns)
    quote_response_columns = tuple(
        _quote_response_column(column) for column in quote_columns.split(",") if column
    )
    response_columns = unique_columns(
        *(column.sources() for column in output_columns),
        required_columns,
        filter_columns(filter),
        identity_columns,
        quote_response_columns,
    )
    optional = frozenset(optional_columns)
    strict_columns = tuple(column for column in response_columns if column not in optional)

    def map_row(row: dict[str, Any]) -> DataRecord:
        if identity_columns or strict_pagination:
            _require_response_columns(row, strict_columns)
        values: list[Any] = []
        for column in output_columns:
            if isinstance(column.source, tuple):
                values.append(column.convert(tuple(row.get(source) for source in column.source)))
            else:
                values.append(column.convert(row.get(column.source)))
        return DataRecord(tuple(column.field for column in output_columns), tuple(values))

    return DatacenterRequest(
        report=report,
        columns=unique_columns(
            *(column.sources() for column in columns),
            required_columns,
            filter_columns(filter),
            identity_columns,
        ),
        mapper=map_row,
        filter=filter,
        sort_columns=tuple(column for column, _ in sort),
        sort_types=tuple(direction for _, direction in sort),
        result_fields=tuple(column.field for column in output_columns),
        page_size=page_size,
        quote_columns=quote_columns,
        computed_columns=unique_columns(*(column.sources() for column in computed_columns)),
        latest_of=latest_of,
        latest_filter=latest_filter,
        max_items=max_items,
        identity_columns=identity_columns,
        optional_columns=optional_columns,
        strict_pagination=strict_pagination,
        distinct=distinct,
        host=host,
        path=path,
        source=source,
        client=client,
        version=version,
    )


def _quote_response_column(column: str) -> str:
    """返回 ``quoteColumns`` 实际输出的字段名。

    三段式条目用第一段作为结果别名（例如 ``status~07~BOARD_CODE``）；
    四段式条目用末段显式别名（例如 ``f2~01~SECURITY_CODE~CLOSE_PRICE``）。
    """
    parts = column.split("~")
    return parts[-1] if len(parts) >= 4 else parts[0]


def all_columns_record_request(
    report: str,
    fields: tuple[tuple[str, int, Callable[[Any], Any]], ...],
    *,
    raw_columns: tuple[str, ...],
    filter: str = "",
    sort: tuple[tuple[str, int], ...] = (),
    page_size: int = config.DATACENTER_PAGE_SIZE,
    quote_columns: str = "",
    latest_of: str = "",
    latest_filter: str | None = None,
    identity_columns: tuple[str, ...] = (),
) -> DatacenterRequest[DataRecord]:
    """按上游 ``columns=ALL`` 的列顺序映射字段。

    少数东财报表只提供全列查询，且上游接口本身按列位置命名输出。固定原始列宽，
    若列名或顺序改变则显式失败，避免列数不变时静默把数据映射到错误字段。
    """
    result_fields = tuple(field for field, _, _ in fields)
    if len(result_fields) != len(set(result_fields)):
        raise ValueError(f"{report} 的领域字段重复")
    raw_width = len(raw_columns)
    if raw_width != len(set(raw_columns)):
        raise ValueError(f"{report} 的上游列名重复")
    if raw_width < 1 or any(index < 0 or index >= raw_width for _, index, _ in fields):
        raise ValueError(f"{report} 的全列位置超出范围")

    def map_row(row: dict[str, Any]) -> DataRecord:
        values = tuple(row.values())
        if len(values) != raw_width:
            raise InvalidContentError(
                f"数据中心报表 {report} 的列数变化：预期 {raw_width}，实际 {len(values)}"
            )
        if tuple(row) != raw_columns:
            raise InvalidContentError(f"数据中心报表 {report} 的列名或顺序变化，拒绝按位置映射")
        return DataRecord(
            result_fields,
            tuple(convert(values[index]) for _, index, convert in fields),
        )

    return DatacenterRequest(
        report=report,
        columns=("ALL",),
        mapper=map_row,
        filter=filter,
        sort_columns=tuple(column for column, _ in sort),
        sort_types=tuple(direction for _, direction in sort),
        result_fields=result_fields,
        page_size=page_size,
        quote_columns=quote_columns,
        latest_of=latest_of,
        latest_filter=latest_filter,
        identity_columns=identity_columns,
    )


# ---------------------------------------------------------------- 查询条件

_YMD_RE = re.compile(r"^\d{8}$")
_SAFE_VALUE_RE = re.compile(r"^[^\"'()]+$")
_BEIJING = timezone(timedelta(hours=8))
_QUARTER_ENDS = ("0331", "0630", "0930", "1231")


def validate_text_query(query: Any) -> None:
    """本批纯文本查询在应用默认值前校验，避免 0 / False 被误认成未传。"""
    for field in fields(query):
        value = getattr(query, field.name)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field.name} 必须是字符串或 None，收到 {value!r}")


def validate_required_text(value: Any, name: str) -> str:
    """必填文本参数：非字符串直接报错，避免 0 / False 被当成未传。"""
    if not isinstance(value, str):
        raise ValueError(f"{name} 必须是字符串，收到 {value!r}")
    return value


def validate_optional_text(value: Any, name: str) -> None:
    """可选文本参数：只接受字符串或 None。"""
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{name} 必须是字符串或 None，收到 {value!r}")


_A_SHARE_MARKET_PREFIXES = {
    "sh": ("60", "68", "69", "90"),
    "sz": ("00", "20", "30"),
    "bj": ("43", "83", "87", "88", "92"),
}


def validate_a_share_market(code: str, market: str) -> None:
    """A 股代码必须与市场匹配；前缀明确属于其他市场时本地报错，避免上游静默返回空页。"""
    if market not in _A_SHARE_MARKET_PREFIXES:
        raise ValueError(f"market 必须是 sh / sz / bj，收到 {market!r}")
    for other, prefixes in _A_SHARE_MARKET_PREFIXES.items():
        if other != market and code.startswith(prefixes):
            raise ValueError(f"code {code} 属于 {other} 市场，与 market={market!r} 不匹配")


def dash_date(value: str, name: str = "date") -> str:
    """``YYYYMMDD`` → ``YYYY-MM-DD``。格式不对在本地报错：上游对其他写法只回 9501 语法错误。"""
    if not isinstance(value, str) or not _YMD_RE.fullmatch(value):
        raise ValueError(f"{name} 必须是 YYYYMMDD 格式，收到 {value!r}")
    try:
        datetime.strptime(value, "%Y%m%d")
    except ValueError:
        raise ValueError(f"{name} 不是有效日期，收到 {value!r}") from None
    return f"{value[:4]}-{value[4:6]}-{value[6:]}"


def beijing_today(now: datetime | None = None) -> str:
    """北京时间今天，返回 ``YYYY-MM-DD``，供按日查询和默认日期上限使用。"""
    return (now or datetime.now(_BEIJING)).astimezone(_BEIJING).date().isoformat()


def date_span(
    start: str | None, end: str | None, now: datetime | None = None
) -> tuple[str, str] | None:
    """日期区间 ``YYYYMMDD`` → ``(YYYY-MM-DD, YYYY-MM-DD)``。

    都留空返回 None（调用方决定取全部历史或最近一天）；只给 ``start`` 时取到北京时间今天；
    只给 ``end`` 时只取那一天。
    """
    for value, name in ((start, "start_date"), (end, "end_date")):
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{name} 必须是字符串或 None，收到 {value!r}")
    if not start and not end:
        return None
    if start:
        first = dash_date(start, "start_date")
        if end:
            last = dash_date(end, "end_date")
        else:
            last = (now or datetime.now(_BEIJING)).astimezone(_BEIJING).date().isoformat()
    else:
        first = last = dash_date(end or "", "end_date")
    if first > last:
        raise ValueError(f"start_date {first} 晚于 end_date {last}")
    return first, last


def report_period(value: str | None, now: datetime | None = None) -> str:
    """报告期 ``YYYYMMDD``（季末）→ ``YYYY-MM-DD``；留空取北京时间今天之前最近的季末。"""
    if value is not None and not isinstance(value, str):
        raise ValueError(f"report_date 必须是字符串或 None，收到 {value!r}")
    if not value:
        today = (now or datetime.now(_BEIJING)).astimezone(_BEIJING).date()
        return last_quarter_end(today).isoformat()
    dashed = dash_date(value, "report_date")
    if value[4:] not in _QUARTER_ENDS:
        raise ValueError(f"report_date 必须是季末（0331 / 0630 / 0930 / 1231），收到 {value!r}")
    return dashed


def last_quarter_end(today: date) -> date:
    """今天之前（不含今天）最近的季末：季度最后一天当天数据还没出齐。"""
    for month, mday in ((12, 31), (9, 30), (6, 30), (3, 31)):
        candidate = date(today.year, month, mday)
        if candidate < today:
            return candidate
    return date(today.year - 1, 12, 31)


def safe_value(value: str, name: str) -> str:
    """拼进过滤条件的取值（代码 / 名称）：不得含引号或括号，否则会改写过滤语法。"""
    if not isinstance(value, str) or not value or not _SAFE_VALUE_RE.fullmatch(value):
        raise ValueError(f"{name} 不合法：{value!r}")
    return value


def between(column: str, first: str, last: str) -> str:
    return f"({column}>='{first}')({column}<='{last}')"


def on(column: str, dashed: str) -> str:
    return f"({column}='{dashed}')"


def equals(column: str, value: str) -> str:
    return f'({column}="{value}")'


def scope_filter(scope: str) -> str:
    """市场范围 → 过滤条件；未知回退 all（不过滤）。"""
    return config.DATACENTER_SCOPE_FILTERS.get(scope, "")


def normalize_scope(scope: str) -> str:
    return scope if scope in config.DATACENTER_SCOPE_FILTERS else "all"


def report_period_filter(column: str, report_date: str | None, scope: str) -> str:
    """业绩与财报类报表的公共过滤：A 股与存托凭证 + 市场范围 + 报告期（各报表的报告期列名不同）。"""
    return (
        config.DATACENTER_A_SHARE_FILTER
        + scope_filter(scope)
        + on(column, report_period(report_date))
    )


def normalize_period(period: str) -> str:
    """龙虎榜统计周期；未知回退 1mo。"""
    return period if period in config.BILLBOARD_PERIODS else "1mo"


def period_filter(column: str, period: str) -> str:
    """龙虎榜统计周期 → 过滤条件（各报表的周期列名不同：STATISTICS_CYCLE / STATISTICSCYCLE）。"""
    return equals(column, config.BILLBOARD_PERIODS[normalize_period(period)])


# ---------------------------------------------------------------- 单页解析


def _code(data: dict[str, Any]) -> int | None:
    """返回码：一般是整数，参数类型错误时上游给字符串 ``"200"``（实测），统一成整数。"""
    value = data.get("code")
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    return None


def is_busy(data: Any) -> bool:
    """上游 9701 服务器繁忙：单独识别，避免被当作代理劫持页反复换 IP。"""
    return isinstance(data, dict) and _code(data) == config.DATACENTER_BUSY


def is_answer(data: Any) -> bool:
    """协议校验：code 0（有数据）/ 9201（查无数据）/ 9501、200（查询写错）都是上游的正常答复。

    9701 服务器繁忙、未知 code、HTML 劫持页、非 JSON 一律判失败，由传输层换 IP 重试。
    """
    if not isinstance(data, dict):
        return False
    code = _code(data)
    if code == config.DATACENTER_OK:
        return isinstance(data.get("result"), dict)
    return code == config.DATACENTER_EMPTY or code in config.DATACENTER_QUERY_ERRORS


def is_query_error(data: dict[str, Any]) -> bool:
    return _code(data) in config.DATACENTER_QUERY_ERRORS


def validate_datacenter(text: str) -> bool:
    """数据中心传输层校验：9701 单独抛 ``UpstreamBusyError``，其余按协议判断。"""
    from em.channels.eastmoney.mapping import parse_jsonp

    data = parse_jsonp(text)
    if is_busy(data):
        raise UpstreamBusyError("数据中心返回 9701 服务器繁忙")
    return is_answer(data)


@dataclass(frozen=True)
class ReportChunk(Generic[T]):
    """一页的映射结果：上游总条数 / 总页数，本页各行及其整行去重键（上游原始行的规范化 JSON）。"""

    total: int
    pages: int
    items: tuple[T, ...]
    keys: tuple[str, ...]
    identities: tuple[str, ...] = ()


def to_report_chunk(
    data: dict[str, Any],
    mapper: Callable[[dict[str, Any]], T],
    identity_columns: tuple[str, ...] = (),
) -> ReportChunk[T]:
    """把单页响应映射为 ``ReportChunk``；9201 查无数据时 ``result`` 为 null，映射为空页。"""
    result = data.get("result")
    if not isinstance(result, dict):
        return ReportChunk(total=0, pages=0, items=(), keys=())
    rows = [row for row in (result.get("data") or []) if isinstance(row, dict)]
    if any(column not in row for row in rows for column in identity_columns):
        raise InvalidContentError("报表响应缺少记录身份列，无法校验分页完整性")
    return ReportChunk(
        total=int(result.get("count") or 0),
        pages=int(result.get("pages") or 0),
        items=tuple(mapper(row) for row in rows),
        keys=tuple(
            json.dumps(row, sort_keys=True, ensure_ascii=False, default=str) for row in rows
        ),
        identities=tuple(
            json.dumps(
                [row[column] for column in identity_columns], ensure_ascii=False, default=str
            )
            for row in rows
        )
        if identity_columns
        else (),
    )
