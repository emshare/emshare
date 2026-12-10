"""机构调研（数据中心）报表接口。

目标地址：https://data.eastmoney.com/jgdy/xx.html
字段样本：tests/fixtures/eastmoney/research_holdings_behavior.json
限量：detail 50 条/页；statistics 500 条/页；自动翻页
最近人工校验：2026-12-08（真实响应字段与日期核对；单位仍需结合展示约定）
"""

from dataclasses import replace
from datetime import date as date_type
from datetime import timedelta
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    beijing_today,
    dash_date,
    day,
    integer,
    number,
    record_request,
    required_text,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import InstitutionResearchQuery

_DETAIL_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("institution", "RECEIVE_OBJECT"),
    Column("institution_type", "ORG_TYPE"),
    Column("investigators", "INVESTIGATORS"),
    Column("reception_method", "RECEIVE_WAY_EXPLAIN"),
    Column("receptionist", "RECEPTIONIST"),
    Column("venue", "RECEIVE_PLACE"),
    Column("research_date", "RECEIVE_START_DATE", day),
    Column("notice_date", "NOTICE_DATE", day),
)

_STATISTICS_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("institution_count", "SUM", integer),
    Column("reception_method", "RECEIVE_WAY_EXPLAIN"),
    Column("receptionist", "RECEPTIONIST"),
    Column("venue", "RECEIVE_PLACE"),
    Column("research_date", "RECEIVE_START_DATE", day),
    Column("notice_date", "NOTICE_DATE", day),
)

_QUOTE_COLUMNS = "f2~01~SECURITY_CODE~CLOSE_PRICE,f3~01~SECURITY_CODE~CHANGE_RATE"
_DETAIL_IDENTITY = (
    "SECURITY_CODE",
    "RECEIVE_START_DATE",
    "RECEIVE_OBJECT",
    "ORG_TYPE",
    "INVESTIGATORS",
    "RECEIVE_WAY_EXPLAIN",
    "RECEPTIONIST",
    "RECEIVE_PLACE",
    "NOTICE_DATE",
    "NUMBERNEW",
)
_STATISTICS_IDENTITY = (
    "SECURITY_CODE",
    "RECEIVE_START_DATE",
    "NOTICE_DATE",
    "SUM",
    "RECEIVE_WAY_EXPLAIN",
    "RECEPTIONIST",
    "RECEIVE_PLACE",
)

_DETAIL_OUTPUT_ORDER = (
    "code",
    "name",
    "latest_price",
    "change_pct",
    "institution",
    "institution_type",
    "investigators",
    "reception_method",
    "receptionist",
    "venue",
    "research_date",
    "notice_date",
)
_STATISTICS_OUTPUT_ORDER = (
    "code",
    "name",
    "latest_price",
    "change_pct",
    "institution_count",
    "reception_method",
    "receptionist",
    "venue",
    "research_date",
    "notice_date",
)


def _limit(value: int | None) -> int:
    if value is None:
        return 0
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"limit 必须是非负整数，收到 {value!r}")
    return 0 if value == 0 else value


def _resolved_date(value: str | None) -> str:
    if value is not None:
        return dash_date(value, "date")
    # 上游默认只取最近一小段窗口；这里用滚动的 30 天下界，
    # 既让无参调用有界，又不把日期写死。
    today = date_type.fromisoformat(beijing_today())
    return (today - timedelta(days=30)).isoformat()


def _ordered_request(
    request: DatacenterRequest[DataRecord], order: tuple[str, ...]
) -> DatacenterRequest[DataRecord]:
    mapper = request.mapper

    def map_row(row: dict[str, Any]) -> DataRecord:
        values = mapper(row).as_dict()
        return DataRecord(order, tuple(values[field] for field in order))

    return replace(request, mapper=map_row, result_fields=order)


def institution_research_request(
    query: InstitutionResearchQuery,
) -> DatacenterRequest[DataRecord]:
    """构造两类机构调研报表之一的请求；页长与上游一致。"""
    if not isinstance(query.dataset, str):
        raise ValueError("dataset 必须是字符串")
    lower = _resolved_date(query.date)
    max_items = _limit(query.limit)

    if query.dataset == "detail":
        request = record_request(
            "RPT_ORG_SURVEY",
            _DETAIL_FIELDS,
            derived_columns=(
                Column("latest_price", "CLOSE_PRICE", number),
                Column("change_pct", "CHANGE_RATE", number),
            ),
            filter=f"(IS_SOURCE=\"1\")(RECEIVE_START_DATE>'{lower}')",
            sort=(
                ("NOTICE_DATE", -1),
                ("RECEIVE_START_DATE", -1),
                ("SECURITY_CODE", 1),
                ("NUMBERNEW", -1),
                ("RECEIVE_OBJECT", 1),
                ("ORG_TYPE", 1),
                ("INVESTIGATORS", 1),
                ("RECEIVE_WAY_EXPLAIN", 1),
                ("RECEPTIONIST", 1),
                ("RECEIVE_PLACE", 1),
            ),
            page_size=50,
            quote_columns=_QUOTE_COLUMNS,
            max_items=max_items,
            identity_columns=_DETAIL_IDENTITY,
        )
        return _ordered_request(request, _DETAIL_OUTPUT_ORDER)

    if query.dataset == "statistics":
        request = record_request(
            "RPT_ORG_SURVEYNEW",
            _STATISTICS_FIELDS,
            derived_columns=(
                Column("latest_price", "CLOSE_PRICE", number),
                Column("change_pct", "CHANGE_RATE", number),
            ),
            filter=f'(NUMBERNEW="1")(IS_SOURCE="1")(NOTICE_DATE>\'{lower}\')',
            sort=(
                ("NOTICE_DATE", -1),
                ("SUM", -1),
                ("RECEIVE_START_DATE", -1),
                ("SECURITY_CODE", 1),
                ("RECEIVE_WAY_EXPLAIN", 1),
                ("RECEPTIONIST", 1),
                ("RECEIVE_PLACE", 1),
            ),
            page_size=config.DATACENTER_PAGE_SIZE,
            quote_columns=_QUOTE_COLUMNS,
            max_items=max_items,
            identity_columns=_STATISTICS_IDENTITY,
        )
        return _ordered_request(request, _STATISTICS_OUTPUT_ORDER)

    raise ValueError(f"dataset 必须是 detail 或 statistics，收到 {query.dataset!r}")


__all__ = ["institution_research_request"]
