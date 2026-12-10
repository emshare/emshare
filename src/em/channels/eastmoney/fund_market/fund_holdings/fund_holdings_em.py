"""机构投资者与基金持仓（数据中心）报表接口。

目标地址：https://data.eastmoney.com/zlsj/ https://datacenter-web.eastmoney.com/api/data/v1/get
字段样本：tests/fixtures/eastmoney/research_holdings_behavior.json
限量：market 500 条/页；fund_detail 500 条/页；自动翻页并验证原始证券身份
最近人工校验：2026-12-08（真实响应；字段映射与数量单位核对）
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    integer,
    number,
    record_request,
    report_period,
    required_text,
    safe_value,
    text,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.core.errors import InvalidContentError, QueryRejectedError
from em.domain.models import DataRecord
from em.domain.queries import FundHoldingsQuery

_INVESTOR_TYPES = {
    "基金持仓": 1,
    "QFII持仓": 2,
    "社保持仓": 3,
    "券商持仓": 4,
    "保险持仓": 5,
    "信托持仓": 6,
}

_INDEX_FUND_FLOW_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("fund_count", "HOULD_NUM", integer),
    Column("shares", "TOTAL_SHARES", integer),
    Column("market_value", "HOLD_VALUE", number),
    Column("change_type", "HOLDCHA", text),
    Column("shares_change", "HOLDCHA_NUM", integer),
    Column("shares_change_pct", "HOLDCHA_RATIO", number),
)

_FUND_DETAIL_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("shares", "TOTAL_SHARES", number),
    Column("market_value", "HOLD_MARKET_CAP", number),
    Column("total_shares_pct", "TOTAL_SHARES_RATIO", number),
    Column("float_shares_pct", "FREE_SHARES_RATIO", number),
)


def _limit(value: int | None) -> int:
    if value is None:
        return 0
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"limit 必须是非负整数，收到 {value!r}")
    return 0 if value == 0 else value


@dataclass(frozen=True)
class FundMarketPage:
    """旧版 ``dataapi/zlsj/list`` 响应中的一页。"""

    page: int
    pages: int
    items: tuple[DataRecord, ...]
    identities: tuple[str, ...]
    reported_total: int | None


@dataclass(frozen=True)
class FundMarketRequest:
    """旧版基金持仓端点请求（不是 ``DatacenterRequest``）。

    该端点返回顶层 ``data/pages/success``，而不是 ``DatacenterRequest``
    使用的 ``result.data/count/pages`` 包络。
    """

    page: int
    page_size: int
    investor_type: str
    report_date: str
    max_items: int
    result_fields: tuple[str, ...]
    mapper: Callable[[dict[str, Any]], DataRecord]
    latest_of: str = ""
    distinct: bool = False
    identity_columns: tuple[str, ...] = (
        "SECURITY_INNER_CODE",
        "SECURITY_CODE",
        "SECUCODE",
    )
    report: str = "stock_report_fund_hold"
    host: str = config.DATA_HOST

    def url(self) -> str:
        return f"{self.host}{config.FUND_HOLDINGS_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "date": self.report_date,
            "type": str(_INVESTOR_TYPES[self.investor_type]),
            "zjc": "0",
            "sortField": "HOULD_NUM",
            "sortDirec": "1",
            "pageNum": str(self.page),
            "pageSize": str(self.page_size),
            "p": str(self.page),
            "pageNo": str(self.page),
        }

    def with_page(self, page: int) -> "FundMarketRequest":
        from dataclasses import replace

        return replace(self, page=page)


def is_fund_market_envelope(payload: Any) -> bool:
    """判断载荷是否为应答包络，包含上游错误应答。"""
    return isinstance(payload, dict) and isinstance(payload.get("success"), bool)


def parse_fund_market_page(payload: dict[str, Any], request: FundMarketRequest) -> FundMarketPage:
    """先校验原始记录身份与字段齐全，再映射为领域记录。"""
    if payload.get("success") is not True:
        message = (
            payload.get("message") or payload.get("msg") or payload.get("code") or "上游查询失败"
        )
        raise QueryRejectedError(f"基金持仓汇总查询被上游拒绝：{message}")

    pages_value = payload.get("pages")
    if not isinstance(pages_value, int) or isinstance(pages_value, bool) or pages_value < 0:
        raise InvalidContentError("基金持仓汇总响应缺少有效 pages")
    pages = pages_value
    rows_value = payload.get("data")
    if not isinstance(rows_value, list) or any(not isinstance(row, dict) for row in rows_value):
        raise InvalidContentError("基金持仓汇总响应的 data 不是对象数组")
    rows: list[dict[str, Any]] = rows_value

    if pages == 0:
        if rows or request.page != 1:
            raise InvalidContentError("基金持仓汇总 pages=0 但响应仍有记录或请求页码不为 1")
    elif request.page > pages or not rows:
        raise InvalidContentError(
            f"基金持仓汇总第 {request.page} 页无记录，但上游报告 pages={pages}"
        )
    if len(rows) > request.page_size:
        raise InvalidContentError(
            f"基金持仓汇总第 {request.page} 页返回 {len(rows)} 条，超过 page_size={request.page_size}"
        )

    fields = tuple(column.field for column in _INDEX_FUND_FLOW_FIELDS)
    raw_columns = tuple(column.sources()[0] for column in _INDEX_FUND_FLOW_FIELDS)
    required_columns = tuple(dict.fromkeys((*raw_columns, *request.identity_columns)))
    mapped: list[DataRecord] = []
    identities: list[str] = []
    for row in rows:
        missing = [column for column in required_columns if column not in row]
        if missing:
            raise InvalidContentError("基金持仓汇总响应缺少请求字段：" + ", ".join(missing))
        values = tuple(row[column] for column in request.identity_columns)
        if any(value is None or not str(value).strip() for value in values):
            raise InvalidContentError("基金持仓汇总响应的原始身份字段为空")

        # SECURITY_CODE 与 SECUCODE 需共同证明对外代码来自同一原始行；
        # 翻页比对保留原始值。
        security_code = str(row["SECURITY_CODE"]).strip()
        secucode = str(row["SECUCODE"]).strip()
        if len(secucode) < len(security_code) or not secucode.startswith(security_code):
            raise InvalidContentError(
                f"基金持仓汇总身份列不一致：SECURITY_CODE={security_code!r}, SECUCODE={secucode!r}"
            )

        mapped.append(
            DataRecord(
                fields,
                tuple(
                    column.convert(row[column.sources()[0]]) for column in _INDEX_FUND_FLOW_FIELDS
                ),
            )
        )
        identities.append(
            json.dumps(values, ensure_ascii=False, separators=(",", ":"), default=str)
        )

    reported_total: int | None = None
    for key in ("total", "count", "totalCount", "total_count"):
        if key in payload:
            raw_total = payload[key]
            if not isinstance(raw_total, int) or isinstance(raw_total, bool) or raw_total < 0:
                raise InvalidContentError(f"基金持仓汇总响应的 {key} 不是非负整数")
            reported_total = raw_total
            break

    return FundMarketPage(
        page=request.page,
        pages=pages,
        items=tuple(mapped),
        identities=tuple(identities),
        reported_total=reported_total,
    )


def fund_holdings_request(
    query: FundHoldingsQuery,
) -> DatacenterRequest[DataRecord] | FundMarketRequest:
    """构造机构持仓汇总或单只基金持仓明细请求。"""
    for field in ("dataset", "report_date", "code", "investor_type"):
        value = getattr(query, field)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field} 必须是字符串或 None，收到 {value!r}")
    if not isinstance(query.dataset, str):
        raise ValueError("dataset 必须是字符串")
    max_items = _limit(query.limit)
    report_date = report_period(query.report_date)

    if query.dataset == "fund_detail":
        code = safe_value(query.code or "", "code")
        if len(code) != 6 or not code.isdigit():
            raise ValueError("fund_detail dataset 需要 6 位基金 code")
        return record_request(
            "RPT_MAINDATA_MAIN_POSITIONDETAILS",
            _FUND_DETAIL_FIELDS,
            filter=f"(HOLDER_CODE=\"{code}\")(REPORT_DATE='{report_date}')",
            sort=(("SECURITY_CODE", -1),),
            page_size=config.DATACENTER_PAGE_SIZE,
            max_items=max_items,
            identity_columns=("SECURITY_CODE",),
        )

    if query.dataset != "market":
        raise ValueError(f"dataset 必须是 market 或 fund_detail，收到 {query.dataset!r}")
    investor_type = safe_value(query.investor_type, "investor_type")
    if investor_type not in _INVESTOR_TYPES:
        raise ValueError(f"不支持的 investor_type：{investor_type!r}")

    def map_row(row: dict[str, Any]) -> DataRecord:
        fields = tuple(column.field for column in _INDEX_FUND_FLOW_FIELDS)
        values = tuple(
            column.convert(row.get(column.sources()[0])) for column in _INDEX_FUND_FLOW_FIELDS
        )
        return DataRecord(fields, values)

    return FundMarketRequest(
        page=1,
        page_size=500,
        investor_type=investor_type,
        report_date=report_date,
        max_items=max_items,
        result_fields=tuple(column.field for column in _INDEX_FUND_FLOW_FIELDS),
        mapper=map_row,
    )


__all__ = [
    "FundMarketPage",
    "FundMarketRequest",
    "fund_holdings_request",
    "is_fund_market_envelope",
    "parse_fund_market_page",
]
