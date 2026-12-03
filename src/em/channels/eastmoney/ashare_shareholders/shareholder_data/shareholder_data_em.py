"""A 股股东、持股与股东户数（东方财富数据中心）。"""

from em.channels.eastmoney.datacenter import (
    Column,
    date_span,
    day,
    number,
    record_request,
    required_text,
    safe_value,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import ShareholderQuery

_HOLDING_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_NEWTYPE"),
    Column("rank", "RANK", number),
    Column("report_date", "END_DATE", day),
    Column("shares", "HOLD_NUM", number),
    Column("shares_change", "HOLD_NUM_CHANGE", number),
    Column("shares_change_pct", "HOLD_RATIO_CHANGE", number),
    Column("change_type", "HOLDNUM_CHANGE_NAME"),
    Column("market_value", "HOLDER_MARKET_CAP", number),
    Column("notice_date", "NOTICE_DATE", day),
)

_FREE_HOLDING_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_TYPE"),
    Column("share_type", "SHARES_TYPE"),
    Column("rank", "HOLDER_RANK", number),
    Column("report_date", "END_DATE", day),
    Column("shares", "HOLD_NUM", number),
    Column("shares_change", "XZCHANGE", number),
    Column("shares_change_pct", "CHANGE_RATIO", number),
    Column("change_type", "HOLDNUM_CHANGE_NAME"),
    Column("market_value", "HOLDER_MARKET_CAP", number),
    Column("notice_date", "UPDATE_DATE", day),
)

_COUNT_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("report_date", "END_DATE", day),
    Column("previous_report_date", "PRE_END_DATE", day),
    Column("notice_date", "HOLD_NOTICE_DATE", day),
    Column("holder_count", "HOLDER_NUM", number),
    Column("previous_holder_count", "PRE_HOLDER_NUM", number),
    Column("holder_count_change", "HOLDER_NUM_CHANGE", number),
    Column("holder_count_change_pct", "HOLDER_NUM_RATIO", number),
    Column("interval_change_pct", "INTERVAL_CHRATE", number),
    Column("average_market_value", "AVG_MARKET_CAP", number),
    Column("average_shares", "AVG_HOLD_NUM", number),
    Column("total_market_value", "TOTAL_MARKET_CAP", number),
    Column("total_shares", "TOTAL_A_SHARES", number),
)

_CHANGE_FIELDS = (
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

_STAT_FIELDS = (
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

_ANALYSIS_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_TYPE_ORG"),
    Column("rank", "RANK", number),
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

_TEAM_FIELDS = (
    Column("holder_name", "HOLDER_NAME"),
    Column("holder_type", "HOLDER_TYPE"),
    Column("co_holder_name", "COOPERAT_HOLDER_NAME"),
    Column("co_holder_type", "COOPERAT_HOLDER_TYPE"),
    Column("cooperation_count", "COOPERAT_NUM", number),
    Column("stocks", "PINGJIE"),
)


def shareholder_request(query: ShareholderQuery) -> DatacenterRequest[DataRecord]:
    """按股东数据族选择报表；只请求本查询所需字段，完整翻页由应用层处理。"""
    report_date = query.report_date
    if report_date:
        span = date_span(report_date, report_date)
        assert span is not None
        dashed = span[0]
    else:
        dashed = ""
    code = safe_value(query.code, "code") if query.code else ""
    filters: list[str] = []
    fields: tuple[Column, ...]
    report: str
    key_columns: tuple[str, ...] = ()
    sort: tuple[tuple[str, int], ...] = ()
    dataset = query.dataset

    if dataset == "count":
        report = "RPT_HOLDERNUMLATEST" if not dashed else "RPT_HOLDERNUM_DET"
        fields = _COUNT_FIELDS
        sort = (("HOLD_NOTICE_DATE", -1), ("SECURITY_CODE", -1))
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        quote_columns = "f2,f3" if not dashed else ""
    elif dataset == "holdings":
        report, fields = "RPT_DMSK_HOLDERS", _HOLDING_FIELDS
        filters.extend(
            (
                f'(HOLDER_NEWTYPE="{safe_value(query.holder_type, "holder_type")}")',
                f'(HOLDNUM_CHANGE_NAME="{safe_value(query.change_type, "change_type")}")',
            )
        )
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        sort = (("NOTICE_DATE", -1), ("SECURITY_CODE", 1), ("RANK", 1))
        key_columns = ("SECURITY_CODE", "HOLDER_NAME", "END_DATE")
        quote_columns = ""
    elif dataset == "free_holdings":
        report, fields = "RPT_F10_EH_FREEHOLDERS", _FREE_HOLDING_FIELDS
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        sort = (("UPDATE_DATE", -1), ("SECURITY_CODE", 1), ("HOLDER_RANK", 1))
        key_columns = ("SECURITY_CODE", "HOLDER_NAME", "END_DATE")
        quote_columns = ""
    elif dataset == "holder_change":
        report, fields = "RPT_HOLDERS_BASIC_INFO", _CHANGE_FIELDS
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        sort = (("HOLDER_NUM", -1), ("HOLDER_NAME", 1))
        key_columns = ("HOLDER_NAME", "END_DATE")
        quote_columns = ""
    elif dataset == "holder_analysis":
        report, fields = (
            "RPT_CUSTOM_DMSK_HOLDERS_JOIN_HOLDER_SHAREANALYSIS",
            _ANALYSIS_FIELDS,
        )
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        sort = (("NOTICE_DATE", -1), ("SECURITY_CODE", 1), ("RANK", 1))
        key_columns = ("SECURITY_CODE", "HOLDER_NAME", "END_DATE")
        quote_columns = ""
    elif dataset == "holder_statistics":
        report, fields = "RPT_COOPHOLDERS_ANALYSIS", _STAT_FIELDS
        filters.append('(HOLDNUM_CHANGE_TYPE="001")')
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        sort = (("STATISTICS_TIMES", -1), ("COOPERATION_HOLDER_MARK", -1))
        key_columns = ("HOLDER_NAME", "HOLDER_TYPE", "END_DATE")
        quote_columns = ""
    elif dataset == "holder_teamwork":
        report, fields = "RPT_TENHOLDERS_COOPHOLDERS", _TEAM_FIELDS
        if query.holder_type and query.holder_type != "全部":
            filters.append(f'(HOLDER_TYPE="{safe_value(query.holder_type, "holder_type")}")')
        sort = (("COOPERAT_NUM", -1), ("HOLDER_NAME", 1), ("COOPERAT_HOLDER_NAME", 1))
        key_columns = ("HOLDER_NAME", "COOPERAT_HOLDER_NAME")
        quote_columns = ""
    else:
        raise ValueError(f"未知股东数据类型：{dataset}")

    return record_request(
        report,
        fields,
        filter="".join(filters),
        sort=sort,
        quote_columns=quote_columns,
        key_columns=key_columns,
    )


__all__ = ["shareholder_request"]
