"""股东大会、流通股东专题及董监高持股变化数据。

目标地址：https://data.eastmoney.com/gdfx/ https://data.eastmoney.com/executive/ https://data.eastmoney.com/gddh/
字段样本：tests/fixtures/eastmoney/research_holdings_behavior.json
限量：数据中心报表及一致行动人 500 条/页；自动翻页
最近人工校验：2026-12-08（真实响应；字段映射、股数与比例单位核对）
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    ReportChunk,
    day,
    number,
    record_request,
    report_period,
    required_text,
    safe_value,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.core.errors import InvalidContentError
from em.domain.models import DataRecord
from em.domain.queries import ShareholderBehaviorQuery

_FREE_ANALYSIS_FIELDS = (
    Column("rank", "HOLDER_RANK", number),
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_TYPE"),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("report_date", "END_DATE", day),
    Column("shares", "HOLD_NUM", number),
    Column("shares_change", "HOLD_NUM_CHANGE", number),
    Column("shares_change_pct", "HOLD_RATIO_CHANGE", number),
    Column("change_type", "HOLDNUM_CHANGE_NAME"),
    Column("market_value", "HOLDER_MARKET_CAP", number),
    Column("notice_date", "NOTICE_DATE", day),
    Column("change_after_10d", "D10_ADJCHRATE", number),
    Column("change_after_30d", "D30_ADJCHRATE", number),
    Column("change_after_60d", "D60_ADJCHRATE", number),
)

_FREE_CHANGE_FIELDS = (
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_TYPE"),
    Column("total_holdings", "HOLDER_NUM", number),
    Column("new_holdings", "HOLDADD_NUM", number),
    Column("increased_holdings", "HOLDUP_NUM", number),
    Column("unchanged_holdings", "HOLDUNCHANGED_NUM", number),
    Column("reduced_holdings", "HOLDDOWN_NUM", number),
    Column("market_value", "HOLDER_MARKET_CAP", number),
    Column("stocks", "SEAB_JOIN"),
)

_FREE_STATISTICS_FIELDS = (
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_TYPE"),
    Column("statistics_count", "STATISTICS_TIMES", number),
    Column("avg_change_10d", "AVG_CHANGE_10TD", number),
    Column("max_change_10d", "MAX_CHANGE_10TD", number),
    Column("min_change_10d", "MIN_CHANGE_10TD", number),
    Column("avg_change_30d", "AVG_CHANGE_30TD", number),
    Column("max_change_30d", "MAX_CHANGE_30TD", number),
    Column("min_change_30d", "MIN_CHANGE_30TD", number),
    Column("avg_change_60d", "AVG_CHANGE_60TD", number),
    Column("max_change_60d", "MAX_CHANGE_60TD", number),
    Column("min_change_60d", "MIN_CHANGE_60TD", number),
    Column("stocks", "SEAB_JOIN"),
)

_FREE_TEAMWORK_FIELDS = (
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_TYPE"),
    Column("co_holder_name", "COOPERAT_HOLDER_NAME"),
    Column("co_holder_type", "COOPERAT_HOLDER_TYPE"),
    Column("cooperation_count", "COOPERAT_NUM", number),
    Column("stocks", "COOPERAT_SECURITYDATE"),
)

_MEETING_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("meeting_title", "MEETING_TITLE"),
    Column("start_date", "START_ADJUST_DATE", day),
    Column("equity_record_date", "EQUITY_RECORD_DATE", day),
    Column("onsite_record_date", "ONSITE_RECORD_DATE", day),
    Column("decision_notice_date", "DECISION_NOTICE_DATE", day),
    Column("notice_date", "NOTICE_DATE", day),
    Column("web_start_date", "WEB_START_DATE", day),
    Column("web_end_date", "WEB_END_DATE", day),
    Column("serial_number", "SERIAL_NUM"),
    Column("proposal", "PROPOSAL"),
)

_EXECUTIVE_CHANGE_BASE_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
)
_EXECUTIVE_CHANGE_QUOTE_FIELDS = (
    Column("price", "NEWEST_PRICE", number),
    Column("change_pct", "CHANGE_RATE_QUOTES", number),
)
_EXECUTIVE_CHANGE_FIELDS = (
    *_EXECUTIVE_CHANGE_BASE_FIELDS,
    *_EXECUTIVE_CHANGE_QUOTE_FIELDS,
    Column("holder_name", "HOLDER_NAME"),
    Column("change_direction", "DIRECTION"),
    Column("shares_change_wan", "CHANGE_NUM", number),
    Column("shares_change_total_pct", "AFTER_CHANGE_RATE", number),
    Column("shares_change_float_pct", "CHANGE_FREE_RATIO", number),
    Column("shares_after_wan", "AFTER_HOLDER_NUM", number),
    Column("shares_after_total_pct", "HOLD_RATIO", number),
    Column("float_shares_after_wan", "FREE_SHARES", number),
    Column("float_shares_after_pct", "FREE_SHARES_RATIO", number),
    Column("change_start_date", "START_DATE", day),
    Column("change_end_date", "END_DATE", day),
    Column("notice_date", "NOTICE_DATE", day),
)

_MANAGEMENT_FIELDS = (
    Column("date", "CHANGE_DATE", day),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME", required_text),
    Column("person", "PERSON_NAME"),
    Column("shares_change", "CHANGE_SHARES", number),
    Column("average_price", "AVERAGE_PRICE", number),
    Column("amount", "CHANGE_AMOUNT", number),
    Column("reason", "CHANGE_REASON"),
    Column("change_pct", "CHANGE_RATIO", number),
    Column("shares_after", "CHANGE_AFTER_HOLDNUM", number),
    Column("share_type", "HOLD_TYPE"),
    Column("executive_name", "DSE_PERSON_NAME"),
    Column("position", "POSITION_NAME"),
    Column("relationship", "PERSON_DSE_RELATION"),
    Column("shares_before", "BEGIN_HOLD_NUM", number),
    Column("shares_end", "END_HOLD_NUM", number),
)

_ACTION_IN_CONCERT_FIELDS = (
    Column("code", "DIM_SCODE", required_text),
    Column("name", "SECURITYSHORTNAME", required_text),
    Column("acting_in_concert", "SHAREHDNAME"),
    Column("holder_ranks", "RANK"),
    Column("shares", "SL", number),
    Column("holding_pct", "BL", number),
    Column("shares_change_pct", "BD", number),
    Column("industry", "PUBLISHNAME"),
    Column("notice_date", "NOTICEDATE", day),
)


@dataclass(frozen=True)
class ActionInConcertRequest:
    """旧版 ``/api/data/get`` 一致行动人报表，沿用常规报表分页接口。"""

    request: DatacenterRequest[DataRecord]
    report_date: str
    page: int = 1
    page_size: int = 500
    max_items: int = 0
    latest_of: str = ""
    distinct: bool = False
    rt: str = "53575609"

    @property
    def report(self) -> str:
        return self.request.report

    @property
    def mapper(self) -> Callable[[dict[str, Any]], DataRecord]:
        return self.request.mapper

    @property
    def identity_columns(self) -> tuple[str, ...]:
        return self.request.identity_columns

    @property
    def result_fields(self) -> tuple[str, ...]:
        return self.request.result_fields

    @property
    def strict_pagination(self) -> bool:
        return self.request.strict_pagination

    def url(self) -> str:
        return f"{config.DATACENTER_LEGACY_HOST}{config.DATACENTER_LEGACY_PATH}"

    def params(self) -> dict[str, str]:
        return {
            "type": "RPTA_WEB_YZXDRINDEX",
            "sty": "ALL",
            "source": "WEB",
            "p": str(self.page),
            "ps": str(self.page_size),
            "st": "noticedate,dim_scode,sharehdname,rank",
            "sr": "-1,1,1,1",
            "var": "mwUyirVm",
            "filter": f"(enddate='{self.report_date}')",
            "rt": self.rt,
        }

    def with_page(self, page: int) -> "ActionInConcertRequest":
        return replace(self, page=page)


def parse_action_in_concert_json(text_value: str) -> dict[str, Any] | None:
    """解析旧版 ``var mwUyirVm={...}`` 包络，不改写原始载荷。"""
    body = text_value.strip()
    if "=" in body and not body.startswith(("{", "[")):
        body = body.split("=", 1)[1].strip()
    if body.endswith(";"):
        body = body[:-1].rstrip()
    try:
        payload = json.loads(body)
    except (TypeError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def is_action_in_concert_response(text_value: str) -> bool:
    payload = parse_action_in_concert_json(text_value)
    if not isinstance(payload, dict):
        return False
    result = payload.get("result")
    return (
        isinstance(result, dict)
        and isinstance(result.get("pages"), int)
        and isinstance(result.get("count"), int)
        and isinstance(result.get("data"), list)
        and payload.get("success") is True
        and payload.get("code") == 0
    )


def parse_action_in_concert_page(
    payload: dict[str, Any], request: ActionInConcertRequest
) -> ReportChunk[DataRecord]:
    result = payload.get("result")
    if not isinstance(result, dict):
        raise InvalidContentError("一致行动人响应缺少 result 对象")
    count, pages = result.get("count"), result.get("pages")
    rows = result.get("data")
    if (
        not isinstance(count, int)
        or isinstance(count, bool)
        or count < 0
        or not isinstance(pages, int)
        or isinstance(pages, bool)
        or pages < 0
        or not isinstance(rows, list)
        or any(not isinstance(row, dict) for row in rows)
    ):
        raise InvalidContentError("一致行动人响应的 count / pages / data 格式无效")
    if (pages == 0 and (count or rows)) or (pages > 0 and request.page > pages):
        raise InvalidContentError("一致行动人响应的总数和页数不一致")
    if pages > 0 and not rows:
        raise InvalidContentError(f"一致行动人第 {request.page} 页为空，pages={pages}")
    if len(rows) > request.page_size:
        raise InvalidContentError(
            f"一致行动人第 {request.page} 页返回 {len(rows)} 条，超过 page_size={request.page_size}"
        )
    required = tuple(
        dict.fromkeys(
            [
                *(source for column in _ACTION_IN_CONCERT_FIELDS for source in column.sources()),
                *request.identity_columns,
            ]
        )
    )
    missing = sorted({column for row in rows for column in required if column not in row})
    if missing:
        raise InvalidContentError("一致行动人响应缺少上游字段：" + ", ".join(missing))
    items = tuple(request.mapper(row) for row in rows)
    identity_rows = [tuple(row[column] for column in request.identity_columns) for row in rows]
    if any(any(value is None for value in identity) for identity in identity_rows):
        raise InvalidContentError("一致行动人响应的记录身份字段为空")
    return ReportChunk(
        total=count,
        pages=pages,
        items=items,
        keys=tuple(
            json.dumps(row, sort_keys=True, ensure_ascii=False, default=str) for row in rows
        ),
        identities=tuple(
            json.dumps(identity, ensure_ascii=False, default=str) for identity in identity_rows
        ),
    )


def shareholder_behavior_request(
    query: ShareholderBehaviorQuery,
) -> DatacenterRequest[DataRecord] | ActionInConcertRequest:
    """构造股东行为数据中心查询；一致行动人使用旧版 data 接口，单独提供请求构造器。"""
    for field_name in ("dataset", "holder_type", "direction"):
        value = getattr(query, field_name)
        if not isinstance(value, str):
            raise ValueError(f"{field_name} 必须是字符串，收到 {value!r}")
    for field_name in ("report_date", "code", "person_name"):
        value = getattr(query, field_name)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field_name} 必须是字符串或 None，收到 {value!r}")
    if query.limit is not None and (
        not isinstance(query.limit, int) or isinstance(query.limit, bool) or query.limit < 0
    ):
        raise ValueError(f"limit 必须是非负整数，收到 {query.limit!r}")
    page_size = config.DATACENTER_PAGE_SIZE
    max_items = query.limit or 0
    if query.dataset == "meeting":
        return record_request(
            "RPT_GENERALMEETING_DETAIL",
            _MEETING_FIELDS,
            required_columns=("RN",),
            filter='(IS_LASTDATE="1")',
            sort=(("NOTICE_DATE", -1), ("SERIAL_NUM", -1), ("RN", 1)),
            page_size=page_size,
            max_items=max_items,
            identity_columns=("SECURITY_CODE", "SERIAL_NUM", "RN"),
        )

    if query.dataset == "action_in_concert":
        report_date = report_period(query.report_date)
        request = record_request(
            "RPTA_WEB_YZXDRINDEX",
            _ACTION_IN_CONCERT_FIELDS,
            filter=f"(enddate='{report_date}')",
            sort=(("noticedate", -1),),
            page_size=500,
            max_items=max_items,
            identity_columns=("DIM_SCODE", "SHAREHDNAME", "RANK", "ENDDATE", "NOTICEDATE"),
        )
        return ActionInConcertRequest(
            request=request,
            report_date=report_date,
            page_size=500,
            max_items=max_items,
        )

    if query.dataset in {
        "free_analysis",
        "free_change",
        "free_statistics",
    }:
        report_date = report_period(query.report_date)
        filter_text = f"(END_DATE='{report_date}')"
        if query.dataset == "free_analysis":
            return record_request(
                "RPT_CUSTOM_F10_EH_FREEHOLDERS_JOIN_FREEHOLDER_SHAREANALYSIS",
                _FREE_ANALYSIS_FIELDS[:-3],
                computed_columns=_FREE_ANALYSIS_FIELDS[-3:],
                filter=filter_text,
                sort=(("UPDATE_DATE", -1), ("SECURITY_CODE", 1), ("HOLDER_RANK", 1)),
                page_size=page_size,
                max_items=max_items,
                identity_columns=("SECURITY_CODE", "END_DATE", "HOLDER_NAME", "HOLDER_RANK"),
            )
        if query.dataset == "free_change":
            holder_type = query.holder_type.strip()
            holder_type = "其他" if holder_type == "其它" else holder_type
            safe_value(holder_type, "holder_type")
            if holder_type != "全部":
                filter_text += f'(HOLDER_TYPE="{holder_type}")'
            return record_request(
                "RPT_FREEHOLDERS_BASIC_INFO",
                _FREE_CHANGE_FIELDS,
                required_columns=("HOLDER_NEW",),
                filter=filter_text,
                sort=(
                    ("HOLDER_NUM", -1),
                    ("HOLDER_NEW", -1),
                    ("HOLDER_CODE", 1),
                    ("HOLDER_NAME", 1),
                    ("SEAB_JOIN", 1),
                ),
                page_size=page_size,
                max_items=max_items,
                identity_columns=("HOLDER_CODE", "HOLDER_NAME", "END_DATE", "SEAB_JOIN"),
            )
        holder_type = query.holder_type.strip()
        holder_type = "其他" if holder_type == "其它" else holder_type
        safe_value(holder_type, "holder_type")
        if holder_type != "全部":
            filter_text += f'(HOLDER_TYPE="{holder_type}")'
        return record_request(
            "RPT_COOPFREEHOLDERS_ANALYSIS",
            _FREE_STATISTICS_FIELDS,
            filter=f'(HOLDNUM_CHANGE_TYPE="001"){filter_text}',
            sort=(
                ("STATISTICS_TIMES", -1),
                ("COOPERATION_HOLDER_MARK", -1),
                ("HOLDER_TYPE", 1),
                ("HOLDER_NAME", 1),
            ),
            page_size=page_size,
            max_items=max_items,
            identity_columns=(
                "COOPERATION_HOLDER_MARK",
                "HOLDER_TYPE",
                "HOLDER_NAME",
                "END_DATE",
                "HOLDNUM_CHANGE_TYPE",
                "SEAB_JOIN",
            ),
        )

    if query.dataset == "free_teamwork":
        holder_type = query.holder_type.strip()
        holder_type = "其他" if holder_type == "其它" else holder_type
        safe_value(holder_type, "holder_type")
        filter_text = f'(HOLDER_TYPE="{holder_type}")' if holder_type != "全部" else ""
        return record_request(
            "RPT_COOPFREEHOLDER",
            _FREE_TEAMWORK_FIELDS,
            filter=filter_text,
            sort=(("COOPERAT_NUM", -1), ("HOLDER_NEW", -1), ("COOPERAT_HOLDER_NEW", -1)),
            page_size=page_size,
            max_items=max_items,
            identity_columns=("HOLDER_NEW", "COOPERAT_HOLDER_NEW"),
        )

    if query.dataset == "executive_change":
        direction = query.direction.strip()
        if direction not in {"全部", "股东增持", "股东减持"}:
            raise ValueError("direction 必须是 全部 / 股东增持 / 股东减持")
        filter_text = {
            "全部": "",
            "股东增持": '(CHANGE_TYPE="增持")',
            "股东减持": '(CHANGE_TYPE="减持")',
        }[direction]
        request = record_request(
            "RPT_SHARE_HOLDER_INCREASE",
            _EXECUTIVE_CHANGE_FIELDS[:2] + _EXECUTIVE_CHANGE_FIELDS[4:],
            derived_columns=_EXECUTIVE_CHANGE_FIELDS[2:4],
            filter=filter_text,
            sort=(
                ("END_DATE", -1),
                ("SECURITY_CODE", -1),
                ("EITIME", -1),
                ("HOLDER_NAME", 1),
            ),
            page_size=page_size,
            quote_columns=(
                "f2~01~SECURITY_CODE~NEWEST_PRICE,f3~01~SECURITY_CODE~CHANGE_RATE_QUOTES"
            ),
            max_items=max_items,
            identity_columns=("SECURITY_CODE", "HOLDER_NAME", "END_DATE", "EITIME"),
        )
        field_order = tuple(column.field for column in _EXECUTIVE_CHANGE_FIELDS)
        mapper = request.mapper

        def map_executive_change(row: dict[str, object]) -> DataRecord:
            record = mapper(row)
            values = record.as_dict()
            return DataRecord(field_order, tuple(values[name] for name in field_order))

        return replace(request, mapper=map_executive_change, result_fields=field_order)

    if query.dataset in {"management_detail", "management_person"}:
        filter_parts: list[str] = []
        if query.dataset == "management_person":
            code = safe_value(query.code or "", "code")
            person = safe_value(query.person_name or "", "person_name")
            filter_parts.extend((f'(SECURITY_CODE="{code}")', f'(PERSON_NAME="{person}")'))
        return record_request(
            "RPT_EXECUTIVE_HOLD_DETAILS",
            _MANAGEMENT_FIELDS,
            filter="".join(filter_parts),
            sort=(
                ("CHANGE_DATE", -1),
                ("SECURITY_CODE", 1),
                ("PERSON_NAME", 1),
                ("GGEID", 1),
            ),
            page_size=page_size,
            max_items=max_items,
            identity_columns=("CHANGE_DATE", "SECURITY_CODE", "PERSON_NAME", "GGEID"),
        )

    raise ValueError(f"未知股东行为数据类型：{query.dataset}")


__all__ = [
    "ActionInConcertRequest",
    "is_action_in_concert_response",
    "parse_action_in_concert_json",
    "parse_action_in_concert_page",
    "shareholder_behavior_request",
]
