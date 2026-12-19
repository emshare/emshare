"""A 股主营构成：按产品分类、产品、地区等口径披露的收入、成本、利润与毛利率。

目标地址：https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600519#/jyfx/zygcfx
字段样本：tests/fixtures/eastmoney/stock_business_composition.json
限量：单请求返回上游全部报告期，不分页
最近人工校验：2026-12-10
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    day,
    integer,
    number,
    required_text,
    text,
    validate_a_share_market,
    validate_text_query,
)
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import StockBusinessCompositionQuery

COMPOSITION_TYPES = {"1": "产品分类", "2": "产品", "3": "地区", "4": "销售模式"}
COMPOSITION_FIELDS = (
    "code",
    "report_date",
    "composition_type",
    "item_name",
    "main_business_income",
    "income_ratio",
    "main_business_cost",
    "cost_ratio",
    "main_business_profit",
    "profit_ratio",
    "gross_profit_ratio",
    "rank",
)


@dataclass(frozen=True)
class BusinessCompositionRequest:
    """东方财富 F10 主营构成单次请求。"""

    code: str
    market: str
    host: str = config.EMWEB_HOST
    path: str = "/PC_HSF10/BusinessAnalysis/PageAjax"

    def url(self) -> str:
        return f"{self.host}{self.path}"

    def params(self) -> dict[str, str]:
        return {"code": f"{self.market.upper()}{self.code}"}


def _composition_type(value: Any) -> str | None:
    name = text(value)
    return COMPOSITION_TYPES.get(name, name) if name else None


def _map_row(row: dict[str, Any]) -> DataRecord:
    for field in ("SECUCODE", "REPORT_DATE", "ITEM_NAME"):
        if field not in row:
            raise InvalidContentError(f"主营构成响应缺少字段：{field}")
    return DataRecord(
        COMPOSITION_FIELDS,
        (
            required_text(row.get("SECUCODE")),
            day(row.get("REPORT_DATE")),
            _composition_type(row.get("MAINOP_TYPE")),
            required_text(row.get("ITEM_NAME")),
            number(row.get("MAIN_BUSINESS_INCOME")),
            number(row.get("MBI_RATIO")),
            number(row.get("MAIN_BUSINESS_COST")),
            number(row.get("MBC_RATIO")),
            number(row.get("MAIN_BUSINESS_RPOFIT")),
            number(row.get("MBR_RATIO")),
            number(row.get("GROSS_RPOFIT_RATIO")),
            integer(row.get("RANK")),
        ),
    )


def parse_business_composition_page(payload: dict[str, Any]) -> DataRecordPage:
    """解析 ``zygcfx`` 数组；上游没有分页，一次返回全部报告期。"""
    rows = payload.get("zygcfx")
    if rows is None:
        rows = []
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise InvalidContentError("主营构成响应 zygcfx 不是对象数组")
    items = tuple(_map_row(row) for row in rows)
    return DataRecordPage(COMPOSITION_FIELDS, len(items), items)


def fetch_business_composition(
    client: HttpClient, request: BusinessCompositionRequest
) -> DataRecordPage:
    """请求并解析单只 A 股的主营构成。"""
    body = client.get_text(request.url(), request.params(), config.HEADERS)
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise InvalidContentError("主营构成响应不是 JSON") from exc
    if not isinstance(payload, dict):
        raise InvalidContentError("主营构成响应结构异常")
    error = payload.get("msg") or payload.get("message")
    code_value = payload.get("code", payload.get("rc"))
    if error and (payload.get("success") is False or code_value not in (None, 0, "0")):
        raise InvalidContentError(f"主营构成查询失败：{error}")
    return parse_business_composition_page(payload)


def stock_business_composition_request(
    query: StockBusinessCompositionQuery,
) -> BusinessCompositionRequest:
    """构造单只 A 股的主营构成请求；代码与市场在本地校验。"""
    validate_text_query(query)
    code = query.code
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        raise ValueError(f"code 必须是 6 位 A 股代码，收到 {code!r}")
    validate_a_share_market(code, query.market)
    return BusinessCompositionRequest(code, query.market)


__all__ = [
    "COMPOSITION_FIELDS",
    "COMPOSITION_TYPES",
    "BusinessCompositionRequest",
    "fetch_business_composition",
    "parse_business_composition_page",
    "stock_business_composition_request",
]
