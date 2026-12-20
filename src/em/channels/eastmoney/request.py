"""请求构建：把查询句柄翻译为东财 clist 的渠道参数（渠道键空间只在此出现）。"""

import functools
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Generic, TypeVar

from em.channels.eastmoney import config
from em.core.errors import InvalidContentError

T = TypeVar("T")


@dataclass(frozen=True)
class ClistRequest:
    """clist 接口请求句柄：host/fs/fields/fid/分页。

    ``fltt`` 默认 1（价格放大）；港股通成分扩展字段使用 ``fltt="2"``（价格已是原值）。
    ``compact`` 为 True 时使用上游同类接口的 8 参数形态（不含 invt/dect/wbp2u），
    ``compact_invt`` 可在 compact 形态补回 ``invt``；``include_ut=False`` 时不下发 ``ut``。
    """

    host: str
    fs: str
    fields: str
    fid: str = "f3"
    page: int = 1
    page_size: int = 20
    fltt: str = "1"
    ut: str = config.UT
    compact: bool = False
    compact_invt: bool = False
    include_ut: bool = True
    invt: str = "2"
    np: str = "1"
    include_wbp2u: bool = True

    def __post_init__(self) -> None:
        positive_int(self.page, "page")
        positive_int(self.page_size, "size")

    def url(self) -> str:
        return f"{self.host}{config.CLIST_PATH}"

    def params(self) -> dict[str, Any]:
        if self.compact:
            params: dict[str, Any] = {
                "pn": str(self.page),
                "pz": str(self.page_size),
                "po": "1",
                "np": self.np,
                "ut": self.ut,
                "fltt": self.fltt,
                "fid": self.fid,
                "fields": self.fields,
                "fs": self.fs,
            }
            if self.compact_invt:
                params["invt"] = self.invt
            return params
        params = {
            "np": self.np,
            "fltt": self.fltt,
            "invt": self.invt,
            "fs": self.fs,
            "fields": self.fields,
            "fid": self.fid,
            "pn": str(self.page),
            "pz": str(self.page_size),
            "po": "1",
            "dect": "1",
            "ut": self.ut,
            "wbp2u": "|0|0|0|web",
        }
        if not self.include_ut:
            del params["ut"]
        if not self.include_wbp2u:
            del params["wbp2u"]
        return params


@dataclass(frozen=True)
class KlineRequest:
    """kline 接口请求句柄：host/secid/klt/fqt/期间。

    ``period`` 与 ``adjust`` 为规范化后的领域值，仅用于回填 ``KlineSeries`` 元数据。
    """

    host: str
    secid: str
    klt: int
    fqt: int
    beg: str = "0"
    end: str = "20500101"
    period: str = "day"
    adjust: str = "qfq"
    rtntype: str = "6"
    lmt: int = 0  # >0 时只取最近 N 根，附加到请求参数；0 表示不限

    def url(self) -> str:
        return f"{self.host}{config.KLINE_PATH}"

    def params(self) -> dict[str, Any]:
        params = {
            "fields1": config.KLINE_FIELDS1,
            "fields2": config.KLINE_FIELDS2,
            "ut": config.UT,
            "klt": str(self.klt),
            "fqt": str(self.fqt),
            "secid": self.secid,
            "end": self.end,
            "rtntype": self.rtntype,
        }
        # lmt 与 beg 同时出现时上游忽略 lmt 返回全历史（实测），按 lmt 取最近 N 根时不传 beg。
        if self.lmt > 0:
            params["lmt"] = str(self.lmt)
        else:
            params["beg"] = self.beg
        return params


@dataclass(frozen=True)
class UsKlineRequest:
    """美股 K 线请求句柄：secid 显式形如 ``105.NVDA``，美元计价。"""

    secid: str
    klt: int
    fqt: int
    beg: str
    end: str
    period: str = "day"
    adjust: str = "none"
    lmt: str = config.US_KLINE_LMT
    host: str = config.US_KLINE_HOST

    def url(self) -> str:
        return f"{self.host}{config.KLINE_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "secid": self.secid,
            "fields1": config.US_KLINE_FIELDS1,
            "fields2": config.US_KLINE_FIELDS2,
            "klt": str(self.klt),
            "fqt": str(self.fqt),
            "beg": self.beg,
            "end": self.end,
            "lmt": self.lmt,
        }


@dataclass(frozen=True)
class UsMinuteRequest:
    """美股最近窗口分钟请求句柄：secid 显式形如 ``105.TSLA``。"""

    secid: str
    ndays: int = config.US_MIN_NDAYS
    host: str = config.US_MIN_HOST

    def url(self) -> str:
        return f"{self.host}{config.TRENDS_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "fields1": config.US_MIN_FIELDS1,
            "fields2": config.US_MIN_FIELDS2,
            "iscr": "0",
            "ndays": str(self.ndays),
            "secid": self.secid,
        }


@dataclass(frozen=True)
class TrendsRequest:
    """trends2 接口请求句柄：host/secid/ndays。"""

    host: str
    secid: str
    ndays: int = 1
    iscr: int = 0
    iscca: int = 0

    def url(self) -> str:
        return f"{self.host}{config.TRENDS_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "fields1": config.TRENDS_FIELDS1,
            "fields2": config.TRENDS_FIELDS2,
            "ut": config.UT,
            "secid": self.secid,
            "ndays": str(self.ndays),
            "iscr": str(self.iscr),
            "iscca": str(self.iscca),
        }


@dataclass(frozen=True)
class IntradayRequest:
    """details/get 当日逐笔快照请求句柄：host/secid，一次返回采集时点前的全部逐笔。"""

    host: str
    secid: str

    def url(self) -> str:
        return f"{self.host}{config.INTRADAY_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "fields1": config.INTRADAY_FIELDS1,
            "fields2": config.INTRADAY_FIELDS2,
            "ut": config.INTRADAY_UT,
            "fltt": "2",
            "pos": "-0",
            "secid": self.secid,
        }


@dataclass(frozen=True)
class HsgtFundMinRequest:
    """沪深港通资金分时请求句柄：host/path，一次返回北向与南向当日全部分时点。"""

    host: str
    path: str
    market: str = "south"

    def url(self) -> str:
        return f"{self.host}{self.path}"

    def params(self) -> dict[str, Any]:
        return {
            "fields1": config.HSGT_FUND_MIN_FIELDS1,
            "fields2": config.HSGT_FUND_MIN_FIELDS2,
            "ut": config.HSGT_FUND_MIN_UT,
        }


@dataclass(frozen=True)
class FundFlowRequest:
    """fflow/daykline 接口请求句柄：host/secid/lmt/klt。

    ``market`` 为规范化后的领域值，仅用于回填 ``FundFlowSeries`` 元数据。
    """

    host: str
    secid: str
    market: str = "sz"
    lmt: int = 0
    klt: int = 101

    def url(self) -> str:
        return f"{self.host}{config.FFLOW_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "lmt": str(self.lmt),
            "klt": str(self.klt),
            "fields1": config.FFLOW_FIELDS1,
            "fields2": config.FFLOW_FIELDS2,
            "ut": config.FFLOW_UT,
            "secid": self.secid,
        }


@dataclass(frozen=True)
class LimitPoolRequest:
    """push2ex 涨跌停股池请求句柄：host/path/sort/date，一次取整池。

    ``pool_type`` 与 ``date`` 为规范化后的领域值，用于回填 ``LimitPoolPage``。
    """

    host: str
    path: str
    sort: str
    date: str  # YYYYMMDD
    pool_type: str = "limit_up"
    page_size: int = config.LIMIT_POOL_PAGE_SIZE

    def url(self) -> str:
        return f"{self.host}{self.path}"

    def params(self) -> dict[str, Any]:
        return {
            "ut": config.PUSH2EX_UT,
            "dpt": "wz.ztzt",
            "Pageindex": "0",
            "pagesize": str(self.page_size),
            "sort": self.sort,
            "date": self.date,
        }


@dataclass(frozen=True)
class StockGetRequest:
    """push2 ``stock/get`` 单只证券请求句柄：host/secid/fields。

    ``fields`` 为 None 时不传该参数，上游返回默认字段集——五档盘口只在默认字段集里，
    显式列出 f11–f40 反而一个都拿不到（实测）。``market`` 为规范化后的领域值，仅用于回填模型。
    """

    host: str
    secid: str
    fields: str | None = None
    market: str | None = None

    def url(self) -> str:
        return f"{self.host}{config.STOCK_GET_PATH}"

    def params(self) -> dict[str, Any]:
        params: dict[str, Any] = {"fltt": "1", "invt": "2", "secid": self.secid}
        if self.fields is not None:
            params["fields"] = self.fields
        return params


@dataclass(frozen=True)
class BoardSpotRequest:
    """push2 ``stock/get`` 单板块实时指标请求句柄。"""

    code: str
    host: str = config.QUOTE_HOST

    @property
    def secid(self) -> str:
        return f"90.{self.code}"

    def url(self) -> str:
        return f"{self.host}{config.STOCK_GET_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "fields": config.BOARD_SPOT_FIELDS,
            "mpi": "1000",
            "invt": "2",
            "fltt": "1",
            "secid": self.secid,
        }


def _changes_params(page_size: int) -> dict[str, Any]:
    """盘口异动 / 板块异动的公共参数：从第 0 页取，``page_size`` 足够大即一次取全量。"""
    return {
        "ut": config.PUSH2EX_UT,
        "dpt": "wzchanges",
        "pageindex": "0",
        "pagesize": str(page_size),
    }


@dataclass(frozen=True)
class StockChangesRequest:
    """push2ex 盘口异动请求句柄：host/上游 type，一次取最近交易日该类异动的全部记录。

    ``change_type`` 为规范化后的领域值，用于回填 ``StockChangesPage``；``type_code`` 是它的上游代码。
    """

    host: str
    type_code: int
    change_type: str
    page_size: int = config.CHANGES_PAGE_SIZE

    def url(self) -> str:
        return f"{self.host}{config.STOCK_CHANGES_PATH}"

    def params(self) -> dict[str, Any]:
        return {"type": str(self.type_code), **_changes_params(self.page_size)}


@dataclass(frozen=True)
class BoardChangesRequest:
    """push2ex 板块异动请求句柄：一次取最近交易日全部有异动的板块。"""

    host: str
    page_size: int = config.CHANGES_PAGE_SIZE

    def url(self) -> str:
        return f"{self.host}{config.BOARD_CHANGES_PATH}"

    def params(self) -> dict[str, Any]:
        return _changes_params(self.page_size)


@dataclass(frozen=True)
class DatacenterRequest(Generic[T]):
    """数据中心报表的单页请求句柄：报表名 / 列 / 过滤 / 排序 / 页码，``mapper`` 把一行映射为领域模型。

    ``columns`` 只列要用到的列（单页体积可降一个数量级），并包含 ``filter`` 用到的列：上游对
    拼错的过滤字段静默忽略、返回整张表，而拼错的返回列会报 9501，借此把上游改名暴露出来。
    ``latest_of`` 非空表示查询没给日期：先取该日期列的最新值（``latest_lookup``），
    再用 ``on_day`` 过滤到那一天；``latest_filter`` 可替换取最新值时的过滤条件
    （例如排除只用于结果过滤的股东类型）；``max_items`` 为最多返回条数，0 表示不限制。
    ``distinct`` 为 True 时整行去重（只对已知会重复返回同一行的报表打开）。
    ``identity_columns`` 声明原始记录身份，分页后检查唯一性；持续不完整时显式失败。
    ``optional_columns`` 是上游只对部分行返回的列（如同行比较的 ``PAIMING``）：
    仍会请求并映射，缺失时按 ``None`` 处理，不触发响应列完整性检查。
    """

    report: str
    columns: tuple[str, ...]
    mapper: Callable[[dict[str, Any]], T]
    filter: str = ""
    sort_columns: tuple[str, ...] = ()
    sort_types: tuple[int, ...] = ()
    key_columns: tuple[str, ...] = ()
    result_fields: tuple[str, ...] = ()
    latest_of: str = ""
    latest_filter: str | None = None
    max_items: int = 0
    distinct: bool = False
    page: int = 1
    page_size: int = config.DATACENTER_PAGE_SIZE
    quote_columns: str = ""
    host: str = config.DATACENTER_HOST
    computed_columns: tuple[str, ...] = ()
    identity_columns: tuple[str, ...] = ()
    optional_columns: tuple[str, ...] = ()
    strict_pagination: bool = False
    path: str = config.DATACENTER_PATH
    source: str = "WEB"
    client: str = "WEB"
    version: str = ""

    def url(self) -> str:
        return f"{self.host}{self.path}"

    def params(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "reportName": self.report,
            "columns": ",".join(self.columns),
            "pageNumber": str(self.page),
            "pageSize": str(self.page_size),
            "source": self.source,
            "client": self.client,
        }
        if self.computed_columns:
            params["columns"] += ";" + ",".join(self.computed_columns)
        if self.sort_columns:
            params["sortColumns"] = ",".join(self.sort_columns)
            params["sortTypes"] = ",".join(str(t) for t in self.sort_types)
        if self.filter:
            params["filter"] = self.filter
        if self.quote_columns:
            params["quoteColumns"] = self.quote_columns
        elif self.version:
            params["quoteColumns"] = ""
        if self.version:
            params["v"] = self.version
        return params

    def with_page(self, page: int) -> "DatacenterRequest[T]":
        return replace(self, page=page)

    def latest_lookup(self) -> "DatacenterRequest[str | None]":
        """取 ``latest_of`` 列的最新值：只请求该列，按它倒序取 1 行，过滤条件同本请求。

        ``latest_filter`` 非 None 时用它代替 ``filter``：部分报表要求日期过滤必须存在，
        或取最新报告期时不能带上结果页才用的股东类型过滤。
        """
        return DatacenterRequest(
            report=self.report,
            columns=(self.latest_of,),
            mapper=functools.partial(_day_of, self.latest_of),
            filter=self.latest_filter if self.latest_filter is not None else self.filter,
            sort_columns=(self.latest_of,),
            sort_types=(-1,),
            page_size=1,
            host=self.host,
        )

    def on_day(self, day: str) -> "DatacenterRequest[T]":
        """把 ``latest_of`` 列过滤到 ``day``（``YYYY-MM-DD``），得到可以直接翻页的请求。"""
        return replace(
            self,
            filter=f"{self.filter}({self.latest_of}='{day}')",
            columns=(
                self.columns
                if "ALL" in self.columns
                else unique_columns(self.columns, (self.latest_of,))
            ),
            latest_of="",
            latest_filter=None,
        )


@dataclass(frozen=True)
class NoticeRequest:
    """东方财富公告 API 请求句柄，分页与响应映射由渠道来源负责。"""

    code: str | None = None
    notice_type: str = "全部"
    start_date: str | None = None
    end_date: str | None = None
    ann_type: str = "A"
    page: int = 1
    page_size: int = 100
    host: str = config.NOTICE_HOST
    path: str = config.NOTICE_PATH

    def url(self) -> str:
        return f"{self.host}{self.path}"

    def params(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "sr": "-1",
            "page_size": str(self.page_size),
            "page_index": str(self.page),
            "ann_type": self.ann_type,
            "client_source": "web",
            "f_node": config.NOTICE_TYPE_CODES[self.notice_type],
            "s_node": "0",
        }
        if self.code:
            params["stock_list"] = self.code
        if self.start_date:
            params["begin_time"] = self.start_date
        if self.end_date:
            params["end_time"] = self.end_date
        return params

    def with_page(self, page: int) -> "NoticeRequest":
        return replace(self, page=page)


def positive_int(value: Any, name: str) -> int:
    """校验正整数参数；``bool`` 虽是 ``int`` 子类，也视为非法。"""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} 必须是整数，收到 {value!r}")
    if value < 1:
        raise ValueError(f"{name} 必须从 1 起，收到 {value}")
    return value


def check_kline_range(beg: str, end: str) -> None:
    """校验 K 线起止日期：``beg="0"`` 表示不限，其余必须是有效 ``YYYYMMDD`` 且不晚于 ``end``。"""
    last = _yyyymmdd(end, "end")
    if beg == "0":
        return
    first = _yyyymmdd(beg, "beg")
    if first > last:
        raise ValueError(f"beg {first} 晚于 end {last}")


def _yyyymmdd(value: str, name: str) -> str:
    try:
        datetime.strptime(value, "%Y%m%d")
    except (TypeError, ValueError):
        raise ValueError(f"{name} 必须是有效的 YYYYMMDD 日期，收到 {value!r}") from None
    return value


def unique_columns(*groups: Iterable[str]) -> tuple[str, ...]:
    """合并几组列名，去重并保持首次出现的顺序。"""
    return tuple(dict.fromkeys(c for group in groups for c in group))


def _day_of(column: str, row: dict[str, Any]) -> str | None:
    """日期截断：``2026-11-06 00:00:00`` → ``2026-11-06``。"""
    if column not in row:
        raise InvalidContentError(f"默认日期响应缺少请求字段：{column}")
    value = row[column]
    return str(value)[:10] if value else None
