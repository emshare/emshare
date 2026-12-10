"""clist 资金流排行的请求构造。

汇总五个资金流排行接口共用的字段集、周期映射与分页模板；
各接口模块仅从本模块转出所需构造器。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import integer, number, text
from em.channels.eastmoney.mapping import is_ok, parse_jsonp
from em.channels.eastmoney.request import positive_int
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord
from em.domain.queries import (
    BoardFundFlowComponentQuery,
    BoardFundFlowRankQuery,
    StockFundFlowRankQuery,
    StockMainFundFlowQuery,
)

_CLIST_URL = f"{config.QUOTE_HOST}{config.CLIST_PATH}"
# 自动翻页使用代码稳定排序，避免盘中资金流值变化导致跨页重复/漏行；
# 收齐后再由应用层按目标指标重排。单页模式仍按上游指标排序。
_SNAPSHOT_SORT_FIELD = "f12"
# 排行页使用采集到的上游 clist token；历史资金流请求沿用既有 daykline 实现的标准 token。
_FLOW_UT = "b2884a393da1ad64002292a3e90d46a5"
_ALL_STOCKS = (
    "m:0+t:6+f:!2,m:0+t:13+f:!2,m:0+t:80+f:!2,m:1+t:2+f:!2,m:1+t:23+f:!2,m:0+t:7+f:!2,m:1+t:3+f:!2"
)
_INDIVIDUAL_METRICS = {
    "今日": (
        "f62",
        "f3",
        "f62,f184,f66,f69,f72,f75,f78,f81,f84,f87",
    ),
    "3日": (
        "f267",
        "f127",
        "f267,f268,f269,f270,f271,f272,f273,f274,f275,f276",
    ),
    "5日": (
        "f164",
        "f109",
        "f164,f165,f166,f167,f168,f169,f170,f171,f172,f173",
    ),
    "10日": (
        "f174",
        "f160",
        "f174,f175,f176,f177,f178,f179,f180,f181,f182,f183",
    ),
}
_INDIVIDUAL_FIELDS = {
    "今日": ("f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87,f204,f205,f124",),
    "3日": ("f12,f14,f2,f127,f267,f268,f269,f270,f271,f272,f273,f274,f275,f276,f257,f258,f124",),
    "5日": ("f12,f14,f2,f109,f164,f165,f166,f167,f168,f169,f170,f171,f172,f173,f257,f258,f124",),
    "10日": ("f12,f14,f2,f160,f174,f175,f176,f177,f178,f179,f180,f181,f182,f183,f260,f261,f124",),
}
_SECTOR_FIELDS = {
    "今日": ("f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87,f204,f205,f124",),
    "5日": ("f12,f14,f2,f109,f164,f165,f166,f167,f168,f169,f170,f171,f172,f173,f257,f258,f124",),
    "10日": ("f12,f14,f2,f160,f174,f175,f176,f177,f178,f179,f180,f181,f182,f183,f260,f261,f124",),
}
_SECTOR_TYPE_IDS = {"行业资金流": "2", "概念资金流": "3", "地域资金流": "1"}
_MAIN_SYMBOLS = {
    "全部股票": _ALL_STOCKS,
    "沪深A股": "m:0+t:6+f:!2,m:0+t:13+f:!2,m:0+t:80+f:!2,m:1+t:2+f:!2,m:1+t:23+f:!2",
    "沪市A股": "m:1+t:2+f:!2,m:1+t:23+f:!2",
    "科创板": "m:1+t:23+f:!2",
    "深市A股": "m:0+t:6+f:!2,m:0+t:13+f:!2,m:0+t:80+f:!2",
    "创业板": "m:0+t:80+f:!2",
    "沪市B股": "m:1+t:3+f:!2",
    "深市B股": "m:0+t:7+f:!2",
}


@dataclass(frozen=True)
class FundFlowRankRequest:
    """资金流排行的单页请求，附稳定的请求模板。"""

    report: str
    url: str
    base_params: tuple[tuple[str, str], ...]
    page: int = 1
    page_size: int = 100
    automatic: bool = True
    indicator: str = "今日"

    def with_page(self, page: int) -> FundFlowRankRequest:
        positive_int(page, "page")
        return replace(self, page=page)

    def params(self) -> dict[str, Any]:
        result = dict(self.base_params)
        result["pn"] = str(self.page)
        result["pz"] = str(self.page_size)
        if self.automatic:
            result["fid"] = _SNAPSHOT_SORT_FIELD
            result["po"] = "0"
        return result


@dataclass(frozen=True)
class IndexFundFlowRequest:
    """大盘主要指数资金流日线请求。"""

    host: str
    limit: int = 0
    indices: tuple[str, str] = ("1.000001", "0.399001")

    def url(self) -> str:
        return f"{self.host}{config.FFLOW_PATH}"

    def params(self) -> dict[str, Any]:
        if len(self.indices) != 2:
            raise ValueError("indices 必须按上证、深证顺序提供两个指数代码")
        return {
            "lmt": str(self.limit),
            "klt": "101",
            "secid": self.indices[0],
            "secid2": self.indices[1],
            "fields1": config.FFLOW_FIELDS1,
            "fields2": config.FFLOW_FIELDS2,
            "ut": _FLOW_UT,
        }


def _validate_page(query: Any) -> tuple[int, bool]:
    if query.page is not None:
        positive_int(query.page, "page")
    positive_int(query.size, "size")
    if query.size > 100:
        raise ValueError("size 不能超过资金流排行应用页长上限 100")
    return query.page or 1, query.page is None


def stock_fund_flow_individual_rank_request(query: StockFundFlowRankQuery) -> FundFlowRankRequest:
    if not isinstance(query.indicator, str) or query.indicator not in _INDIVIDUAL_METRICS:
        raise ValueError("indicator 必须是 今日 / 3日 / 5日 / 10日")
    page, automatic = _validate_page(query)
    fid, _, _ = _INDIVIDUAL_METRICS[query.indicator]
    fields = _INDIVIDUAL_FIELDS[query.indicator][0]
    params = {
        "po": "1",
        "np": "1",
        "fltt": "2",
        "invt": "2",
        "ut": _FLOW_UT,
        "fid": fid,
        "fs": _ALL_STOCKS,
        "fields": fields,
    }
    return FundFlowRankRequest(
        "STOCK_FUND_FLOW_INDIVIDUAL_RANK",
        _CLIST_URL,
        tuple(params.items()),
        page,
        query.size,
        automatic,
        query.indicator,
    )


def stock_fund_flow_main_request(query: StockMainFundFlowQuery) -> FundFlowRankRequest:
    if not isinstance(query.symbol, str) or query.symbol not in _MAIN_SYMBOLS:
        raise ValueError(f"symbol 必须是以下范围之一：{', '.join(_MAIN_SYMBOLS)}")
    page, automatic = _validate_page(query)
    params = {
        "po": "1",
        "np": "1",
        "fltt": "2",
        "invt": "2",
        "ut": _FLOW_UT,
        "fid": "f184",
        "fs": _MAIN_SYMBOLS[query.symbol],
        "fields": "f2,f3,f12,f13,f14,f62,f184,f225,f165,f263,f109,f175,f264,f160,f100,f124,f265,f1",
    }
    return FundFlowRankRequest(
        "STOCK_FUND_FLOW_MAIN", _CLIST_URL, tuple(params.items()), page, query.size, automatic
    )


def board_fund_flow_rank_request(
    query: BoardFundFlowRankQuery,
) -> FundFlowRankRequest:
    if not isinstance(query.indicator, str) or query.indicator not in {"今日", "5日", "10日"}:
        raise ValueError("indicator 必须是 今日 / 5日 / 10日")
    if not isinstance(query.sector_type, str) or query.sector_type not in _SECTOR_TYPE_IDS:
        raise ValueError("sector_type 必须是 行业资金流 / 概念资金流 / 地域资金流")
    page, automatic = _validate_page(query)
    fid, stat = {
        "今日": ("f62", "1"),
        "5日": ("f164", "5"),
        "10日": ("f174", "10"),
    }[query.indicator]
    params = {
        "po": "1",
        "np": "1",
        "ut": _FLOW_UT,
        "fltt": "2",
        "invt": "2",
        "fid": fid,
        "fs": f"m:90 t:{_SECTOR_TYPE_IDS[query.sector_type]}",
        "stat": stat,
        "fields": _SECTOR_FIELDS[query.indicator][0],
        "rt": "52975239",
    }
    return FundFlowRankRequest(
        "STOCK_FUND_FLOW_SECTOR_RANK",
        _CLIST_URL,
        tuple(params.items()),
        page,
        query.size,
        automatic,
        query.indicator,
    )


def board_fund_flow_component_request(
    query: BoardFundFlowComponentQuery,
) -> FundFlowRankRequest:
    if not isinstance(query.symbol, str) or not query.symbol.strip():
        raise ValueError("symbol 必须是板块代码，如 BK1034")
    if not isinstance(query.indicator, str) or query.indicator not in {"今日", "5日", "10日"}:
        raise ValueError("indicator 必须是 今日 / 5日 / 10日")
    page, automatic = _validate_page(query)
    fid = {"今日": "f62", "5日": "f164", "10日": "f174"}[query.indicator]
    fields = _SECTOR_FIELDS[query.indicator][0]
    params = {
        "fid": fid,
        "po": "1",
        "np": "2",
        "fltt": "2",
        "invt": "2",
        "fs": f"b:{query.symbol.strip()}",
        "fields": f"{fields},f1,f13",
    }
    return FundFlowRankRequest(
        "STOCK_FUND_FLOW_SECTOR_SUMMARY",
        _CLIST_URL,
        tuple(params.items()),
        page,
        query.size,
        automatic,
        query.indicator,
    )


def index_fund_flow_request(query: Any) -> IndexFundFlowRequest:
    if not isinstance(query.period, str) or query.period != "daily":
        raise ValueError("period 仅支持 daily 日线")
    if not isinstance(query.limit, int) or isinstance(query.limit, bool) or query.limit < 0:
        raise ValueError("limit 不能小于 0；0 表示全部可用交易日")
    if not isinstance(query.indices, (tuple, list)) or tuple(query.indices) != (
        "1.000001",
        "0.399001",
    ):
        raise ValueError("indices 固定为上证 1.000001 与深证 0.399001")
    return IndexFundFlowRequest(config.KLINE_HOST, query.limit, tuple(query.indices))


_CLIST_COMMON_HEADERS = config.HEADERS

_FLOW_FIELDS = (
    "sequence",
    "code",
    "name",
    "price",
    "change_pct",
    "main_net_inflow",
    "main_net_pct",
    "xlarge_net_inflow",
    "xlarge_net_pct",
    "large_net_inflow",
    "large_net_pct",
    "medium_net_inflow",
    "medium_net_pct",
    "small_net_inflow",
    "small_net_pct",
)

_SECTOR_RANK_FIELDS = (*_FLOW_FIELDS, "leader_name", "leader_code")

_MAIN_FIELDS = (
    "sequence",
    "code",
    "name",
    "price",
    "today_main_net_pct",
    "today_rank",
    "today_change_pct",
    "five_day_main_net_pct",
    "five_day_rank",
    "five_day_change_pct",
    "ten_day_main_net_pct",
    "ten_day_rank",
    "ten_day_change_pct",
    "industry",
)

_PERIOD_SOURCE_FIELDS = {
    "今日": ("f3", "f62", "f184", "f66", "f69", "f72", "f75", "f78", "f81", "f84", "f87"),
    "3日": ("f127", "f267", "f268", "f269", "f270", "f271", "f272", "f273", "f274", "f275", "f276"),
    "5日": ("f109", "f164", "f165", "f166", "f167", "f168", "f169", "f170", "f171", "f172", "f173"),
    "10日": (
        "f160",
        "f174",
        "f175",
        "f176",
        "f177",
        "f178",
        "f179",
        "f180",
        "f181",
        "f182",
        "f183",
    ),
}


def _as_rows(diff: Any) -> list[dict[str, Any]]:
    if diff is None:
        return []
    if isinstance(diff, list):
        rows = diff
    elif isinstance(diff, dict):
        rows = list(diff.values())
    else:
        raise InvalidContentError("资金流排行响应 data.diff 不是列表或对象")
    if any(not isinstance(row, dict) for row in rows):
        raise InvalidContentError("资金流排行响应含非对象记录")
    return rows


def _request_page(
    client: HttpClient, request: FundFlowRankRequest
) -> tuple[int, list[dict[str, Any]]]:
    raw_text = client.get_text(
        request.url,
        request.params(),
        _CLIST_COMMON_HEADERS,
        lambda body: is_ok(parse_jsonp(body)),
    )
    payload = parse_jsonp(raw_text)
    if not isinstance(payload, dict) or not is_ok(payload):
        raise InvalidContentError("资金流排行上游未返回 rc=0 的 JSON 响应")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise InvalidContentError("资金流排行响应缺少 data")
    total = integer(data.get("total"))
    if total is None or total < 0:
        raise InvalidContentError("资金流排行响应缺少有效 total")
    rows = _as_rows(data.get("diff"))
    requested_fields = str(request.params()["fields"]).split(",")
    for row in rows:
        missing = [field for field in requested_fields if field not in row]
        if missing:
            raise InvalidContentError(f"资金流排行响应缺少请求字段：{', '.join(missing)}")
    expected = min(request.page_size, max(0, total - (request.page - 1) * request.page_size))
    if len(rows) != expected:
        raise InvalidContentError(
            f"资金流排行第 {request.page} 页条数不匹配：收到 {len(rows)}，预期 {expected}"
        )
    return total, rows


def _flow_record(
    row: dict[str, Any], request: FundFlowRankRequest, sequence: int, *, sector_rank: bool = False
) -> DataRecord:
    required = ("f12", "f14", "f2", *_PERIOD_SOURCE_FIELDS[request.indicator])
    missing = [field for field in required if field not in row]
    leader_fields = {
        "今日": ("f204", "f205"),
        "5日": ("f257", "f258"),
        "10日": ("f260", "f261"),
    }
    if sector_rank:
        missing.extend(field for field in leader_fields[request.indicator] if field not in row)
    if missing:
        raise InvalidContentError(f"资金流排行响应缺少字段：{', '.join(missing)}")
    (
        change,
        main,
        main_pct,
        xlarge,
        xlarge_pct,
        large,
        large_pct,
        medium,
        medium_pct,
        small,
        small_pct,
    ) = _PERIOD_SOURCE_FIELDS[request.indicator]
    fields = _SECTOR_RANK_FIELDS if sector_rank else _FLOW_FIELDS
    values: tuple[Any, ...] = (
        sequence,
        text(row.get("f12")),
        text(row.get("f14")),
        number(row.get("f2")),
        number(row.get(change)),
        number(row.get(main)),
        number(row.get(main_pct)),
        number(row.get(xlarge)),
        number(row.get(xlarge_pct)),
        number(row.get(large)),
        number(row.get(large_pct)),
        number(row.get(medium)),
        number(row.get(medium_pct)),
        number(row.get(small)),
        number(row.get(small_pct)),
    )
    identity = text(row.get("f12"))
    if identity is None:
        raise InvalidContentError("资金流排行响应缺少有效 f12 记录身份")
    if sector_rank:
        leader_name, leader_code = leader_fields[request.indicator]
        values += (text(row.get(leader_name)), text(row.get(leader_code)))
    return DataRecord(fields, values)


def _main_record(row: dict[str, Any], sequence: int) -> DataRecord:
    required = (
        "f12",
        "f14",
        "f2",
        "f184",
        "f225",
        "f3",
        "f165",
        "f263",
        "f109",
        "f175",
        "f264",
        "f160",
        "f100",
    )
    missing = [field for field in required if field not in row]
    if missing:
        raise InvalidContentError(f"主力净流入排名响应缺少字段：{', '.join(missing)}")
    if text(row.get("f12")) is None:
        raise InvalidContentError("主力净流入排名响应缺少有效 f12 记录身份")
    values = (
        sequence,
        text(row.get("f12")),
        text(row.get("f14")),
        number(row.get("f2")),
        number(row.get("f184")),
        integer(row.get("f225")),
        number(row.get("f3")),
        number(row.get("f165")),
        integer(row.get("f263")),
        number(row.get("f109")),
        number(row.get("f175")),
        integer(row.get("f264")),
        number(row.get("f160")),
        text(row.get("f100")),
    )
    return DataRecord(_MAIN_FIELDS, values)


def _fetch_rank_page(
    client: HttpClient,
    request: FundFlowRankRequest,
    mapper: Callable[[dict[str, Any], int], DataRecord],
) -> tuple[int, tuple[DataRecord, ...]]:
    total, rows = _request_page(client, request)
    offset = (request.page - 1) * request.page_size
    items = tuple(mapper(row, offset + i) for i, row in enumerate(rows, start=1))
    return total, items


__all__ = [
    "FundFlowRankRequest",
    "IndexFundFlowRequest",
    "board_fund_flow_component_request",
    "board_fund_flow_rank_request",
    "index_fund_flow_request",
    "stock_fund_flow_individual_rank_request",
    "stock_fund_flow_main_request",
]
