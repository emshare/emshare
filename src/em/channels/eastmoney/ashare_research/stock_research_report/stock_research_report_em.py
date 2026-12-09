"""东方财富个股研报（reportapi.eastmoney.com）。

目标地址：https://data.eastmoney.com/report/stock.jshtml
字段样本：tests/fixtures/eastmoney/research_reports_live.json（research_report）
限量：pageSize 实测上游封顶 100，默认自动翻完所有页；历史起点为 2000-01-01
最近人工校验：2026-12-07
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import day, integer, number, text
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.request import positive_int
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import StockResearchReportQuery


@dataclass(frozen=True)
class StockResearchReportRequest:
    """reportapi.eastmoney.com 个股研报分页请求。"""

    code: str
    page: int = 1
    page_size: int = 100
    end_time: str = ""
    identity_columns: tuple[str, ...] = ("infoCode",)

    def with_page(self, page: int) -> StockResearchReportRequest:
        """返回同查询范围内的指定页请求。"""
        positive_int(page, "page")
        return replace(self, page=page)

    def url(self) -> str:
        return f"{config.REPORT_API_HOST}{config.REPORT_LIST_PATH}"

    def params(self) -> dict[str, Any]:
        return {
            "industryCode": "*",
            "pageSize": str(self.page_size),
            "industry": "*",
            "rating": "*",
            "ratingChange": "*",
            "beginTime": "2000-01-01",
            "endTime": self.end_time,
            "pageNo": str(self.page),
            "fields": "",
            "qType": "0",
            "orgCode": "",
            "code": self.code,
            "rcode": "",
            "p": str(self.page),
            "pageNum": str(self.page),
            "pageNumber": str(self.page),
        }


def stock_research_report_request(query: StockResearchReportQuery) -> StockResearchReportRequest:
    """构造指定股票的研报分页；默认从 2000 年起查到下一自然年年初。"""
    if not isinstance(query.code, str) or len(query.code) != 6 or not query.code.isdigit():
        raise ValueError("code 必须是 6 位 A 股代码")
    if query.page is not None:
        positive_int(query.page, "page")
    positive_int(query.size, "size")
    if query.size > 100:
        raise ValueError("size 不能超过研报接口 pageSize 上限 100")
    return StockResearchReportRequest(
        code=query.code,
        page=query.page or 1,
        page_size=query.size,
        end_time=f"{datetime.now().year + 1}-01-01",
    )


_RESEARCH_BASE_FIELDS = (
    "sequence",
    "code",
    "name",
    "title",
    "rating",
    "organization",
    "monthly_report_count",
    "forecast_base_year",
    "eps_this_year",
    "pe_this_year",
    "eps_next_year",
    "pe_next_year",
    "eps_year_after_next",
    "pe_year_after_next",
    "industry",
    "publish_date",
    "pdf_url",
)

_RESEARCH_REQUIRED_COLUMNS = (
    "infoCode",
    "stockCode",
    "stockName",
    "title",
    "emRatingName",
    "orgSName",
    "count",
    "predictThisYearEps",
    "predictThisYearPe",
    "predictNextYearEps",
    "predictNextYearPe",
    "predictNextTwoYearEps",
    "predictNextTwoYearPe",
    "indvInduName",
    "publishDate",
)


def _valid_research_report(text_value: str) -> bool:
    return isinstance(parse_jsonp(text_value), dict)


def _fetch_research_report_chunk(
    client: HttpClient, request: StockResearchReportRequest
) -> tuple[DataRecordPage, int, int, tuple[str, ...]]:
    raw = parse_jsonp(
        client.get_text(request.url(), request.params(), config.HEADERS, _valid_research_report)
    )
    if not isinstance(raw, dict):
        raise InvalidContentError("研报响应不是 JSON 对象")
    rows = raw.get("data")
    total = integer(raw.get("hits"))
    year = integer(raw.get("currentYear"))
    total_pages = integer(raw.get("TotalPage"))
    response_page = integer(raw.get("pageNo"))
    response_size = integer(raw.get("size"))
    if (
        not isinstance(rows, list)
        or total is None
        or year is None
        or total_pages is None
        or response_page is None
        or response_size is None
    ):
        raise InvalidContentError(
            "研报响应缺少 data / hits / TotalPage / pageNo / size / currentYear"
        )
    if response_page != request.page or response_size != len(rows):
        raise InvalidContentError(
            f"研报响应分页元数据不匹配：请求 page={request.page}；"
            f"响应 page={response_page}, size={response_size}, rows={len(rows)}"
        )
    expected_pages = (total + request.page_size - 1) // request.page_size
    if total_pages != expected_pages:
        raise InvalidContentError(
            f"研报响应页数与 hits 不匹配：TotalPage={total_pages}, expected={expected_pages}"
        )
    expected_rows = min(request.page_size, max(0, total - (request.page - 1) * request.page_size))
    if len(rows) != expected_rows:
        raise InvalidContentError(
            f"研报响应行数与 hits 不匹配：page={request.page}, rows={len(rows)}, "
            f"expected={expected_rows}"
        )
    if any(not isinstance(row, dict) for row in rows):
        raise InvalidContentError("研报响应 data 含非对象行")
    for row in rows:
        missing = [key for key in _RESEARCH_REQUIRED_COLUMNS if key not in row]
        if missing:
            raise InvalidContentError(f"研报响应缺少请求字段：{', '.join(missing)}")
    identities = [text(row.get("infoCode")) for row in rows]
    if any(not identity for identity in identities) or len(set(identities)) != len(identities):
        raise InvalidContentError("研报响应 infoCode 缺失或重复")

    items: list[DataRecord] = []
    first_rank = (request.page - 1) * request.page_size
    for offset, row in enumerate(rows, start=1):
        info_code = text(row.get("infoCode"))
        values: tuple[Any, ...] = (
            first_rank + offset,
            text(row.get("stockCode")),
            text(row.get("stockName")),
            text(row.get("title")),
            text(row.get("emRatingName")),
            text(row.get("orgSName")),
            integer(row.get("count")),
            year,
            number(row.get("predictThisYearEps")),
            number(row.get("predictThisYearPe")),
            number(row.get("predictNextYearEps")),
            number(row.get("predictNextYearPe")),
            number(row.get("predictNextTwoYearEps")),
            number(row.get("predictNextTwoYearPe")),
            text(row.get("indvInduName")),
            day(row.get("publishDate")),
            config.REPORT_PDF_URL.format(info_code=info_code),
        )
        items.append(DataRecord(_RESEARCH_BASE_FIELDS, values))
    return (
        DataRecordPage(_RESEARCH_BASE_FIELDS, total, tuple(items)),
        total_pages,
        year,
        tuple(identity for identity in identities if identity is not None),
    )


def fetch_research_report_page(
    client: HttpClient, request: StockResearchReportRequest
) -> DataRecordPage:
    """取指定个股研报的单页，用于单页样本与映射核对。"""
    return _fetch_research_report_chunk(client, request)[0]


def research_report_fields() -> tuple[str, ...]:
    """字段顺序供 catalog / 文档元数据使用。"""
    return _RESEARCH_BASE_FIELDS


__all__ = [
    "StockResearchReportRequest",
    "fetch_research_report_page",
    "research_report_fields",
    "stock_research_report_request",
]
