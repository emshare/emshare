"""A 股股东、持股与股东户数（东方财富数据中心）。

目标地址：https://data.eastmoney.com/gdhs/ https://data.eastmoney.com/gdfx/
字段样本：tests/fixtures/eastmoney/unified_reports_comprehensive.json（shareholder_* 案例）
限量：holdings 每页 50 条，其余报表每页 500 条，自动翻页；limit 可截断；有报告期的报表留空时取最近季末（指定 code 的个股报表取该股最新报告期）；count_history 必须给 6 位代码，返回该股全部历史 23 列
最近人工校验：2026-12-12
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    date_span,
    day,
    number,
    record_request,
    report_period,
    required_text,
    safe_value,
    text,
    validate_optional_text,
    validate_required_text,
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

# 个股全历史股东户数：RPT_HOLDERNUM_DET 的全部上游列，比 count 多 9 列辅助信息。
_COUNT_HISTORY_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("secucode", "SECUCODE", text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("holder_count", "HOLDER_NUM", number),
    Column("previous_holder_count", "PRE_HOLDER_NUM", number),
    Column("holder_count_change", "HOLDER_NUM_CHANGE", number),
    Column("holder_count_change_pct", "HOLDER_NUM_RATIO", number),
    Column("interval_change_pct", "INTERVAL_CHRATE", number),
    Column("report_date", "END_DATE", day),
    Column("previous_report_date", "PRE_END_DATE", day),
    Column("previous_report_date_short", "PRE_E_DATE", text),
    Column("average_market_value", "AVG_MARKET_CAP", number),
    Column("average_shares", "AVG_HOLD_NUM", number),
    Column("total_market_value", "TOTAL_MARKET_CAP", number),
    Column("total_shares", "TOTAL_A_SHARES", number),
    Column("notice_date", "HOLD_NOTICE_DATE", day),
    Column("notice_date_short", "HOLD_N_DATE", text),
    Column("change_shares", "CHANGE_SHARES", number),
    Column("change_reason", "CHANGE_REASON", text),
    Column("close_price", "CLOSE_PRICE", number),
    Column("trade_market_code", "TRADE_MARKET_CODE", text),
    Column("org_code", "ORG_CODE", text),
    Column("report", "REPORT", text),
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

# 上游 holdings / holder_teamwork 的股东类型只认“其他”；用户常按日常写法传“其它”，
# 本地归一，避免静默返回空结果。
_HOLDER_TYPE_ALIASES = {"其它": "其他"}

# 股东分析报表要求 filter 必须包含 END_DATE；用足够早的下界配合倒序排序取最新报告期。
_EARLIEST_REPORT_DAY = "1990-01-01"
# 这些报表的 END_DATE 是报告期。全市场查询留空报告期时取最近季末，而不是全表 MAX(END_DATE)：
# 上游存在稀疏的特别披露日甚至未来日期，按 MAX 取会把它们误当成最新报告期（可能只返回几条）。
_MARKET_QUARTER_DATASETS = frozenset(
    {"holdings", "free_holdings", "holder_change", "holder_analysis", "holder_statistics"}
)


def shareholder_request(query: ShareholderQuery) -> DatacenterRequest[DataRecord]:
    """按股东数据族选择报表；未给日期时取最近季末（指定 code 的个股报表取该股最新报告期）。"""
    dataset = validate_required_text(query.dataset, "dataset")
    validate_required_text(query.holder_type, "holder_type")
    validate_required_text(query.change_type, "change_type")
    validate_optional_text(query.report_date, "report_date")
    validate_optional_text(query.code, "code")
    if query.limit is not None and (
        not isinstance(query.limit, int) or isinstance(query.limit, bool) or query.limit < 0
    ):
        raise ValueError(f"limit 必须是非负整数，收到 {query.limit!r}")
    code = safe_value(query.code, "code") if query.code else ""
    holder_type = query.holder_type.strip()
    holder_type = _HOLDER_TYPE_ALIASES.get(holder_type, holder_type)
    report_date = query.report_date
    if report_date:
        span = date_span(report_date, report_date)
        assert span is not None
        dashed = span[0]
    elif not code and dataset in _MARKET_QUARTER_DATASETS:
        dashed = report_period(None)
    else:
        dashed = ""
    filters: list[str] = []
    fields: tuple[Column, ...]
    computed_fields: tuple[Column, ...] = ()
    report: str
    sort: tuple[tuple[str, int], ...] = ()
    latest_of = ""
    latest_filter: str | None = None
    identity_columns: tuple[str, ...] = ()
    page_size = config.DATACENTER_PAGE_SIZE

    if dataset == "count":
        report = "RPT_HOLDERNUMLATEST" if not dashed else "RPT_HOLDERNUM_DET"
        fields = _COUNT_FIELDS
        sort = (("HOLD_NOTICE_DATE", -1), ("SECURITY_CODE", -1))
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
    elif dataset == "count_history":
        if not code:
            raise ValueError("count_history 需要提供 6 位股票代码")
        if not code.isdigit() or len(code) != 6:
            raise ValueError(f"count_history 的 code 必须是 6 位股票代码：{query.code!r}")
        report, fields = "RPT_HOLDERNUM_DET", _COUNT_HISTORY_FIELDS
        filters.append(f'(SECURITY_CODE="{safe_value(code, "code")}")')
        sort = (("END_DATE", -1),)
        identity_columns = ("SECURITY_CODE", "END_DATE")
    elif dataset == "holdings":
        report, fields = "RPT_DMSK_HOLDERS", _HOLDING_FIELDS
        filters.extend(
            (
                f'(HOLDER_NEWTYPE="{safe_value(holder_type, "holder_type")}")',
                f'(HOLDNUM_CHANGE_NAME="{safe_value(query.change_type, "change_type")}")',
            )
        )
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        sort = (("NOTICE_DATE", -1), ("SECURITY_CODE", 1), ("RANK", 1))
        latest_of = "END_DATE" if not dashed else ""
        # 取最新报告期时不能带股东类型/变动类型过滤：否则 600519 默认“个人/新进”
        # 会取到 2001 年的记录，而不是该股最新的报告期。
        if not dashed:
            latest_filter = f'(SECURITY_CODE="{code}")' if code else ""
        page_size = config.SHAREHOLDER_HOLDINGS_PAGE_SIZE
    elif dataset == "free_holdings":
        report, fields = "RPT_F10_EH_FREEHOLDERS", _FREE_HOLDING_FIELDS
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        sort = (("UPDATE_DATE", -1), ("SECURITY_CODE", 1), ("HOLDER_RANK", 1))
        latest_of = "END_DATE" if not dashed else ""
    elif dataset == "holder_change":
        report, fields = "RPT_HOLDERS_BASIC_INFO", _CHANGE_FIELDS
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        sort = (("HOLDER_NUM", -1), ("HOLDER_NAME", 1))
        latest_of = "END_DATE" if not dashed else ""
    elif dataset == "holder_analysis":
        report, fields = (
            "RPT_CUSTOM_DMSK_HOLDERS_JOIN_HOLDER_SHAREANALYSIS",
            _ANALYSIS_FIELDS[:-3],
        )
        computed_fields = _ANALYSIS_FIELDS[-3:]
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        sort = (("NOTICE_DATE", -1), ("SECURITY_CODE", 1), ("RANK", 1))
        latest_of = "END_DATE" if not dashed else ""
        # 该报表要求 filter 必须包含 END_DATE；只按 END_DATE 排序会返回 9501。
        if not dashed:
            latest_filter = f"{''.join(filters)}(END_DATE>='{_EARLIEST_REPORT_DAY}')"
    elif dataset == "holder_statistics":
        report, fields = "RPT_COOPHOLDERS_ANALYSIS", _STAT_FIELDS
        filters.append('(HOLDNUM_CHANGE_TYPE="001")')
        if dashed:
            filters.append(f"(END_DATE='{dashed}')")
        sort = (("STATISTICS_TIMES", -1), ("COOPERATION_HOLDER_MARK", -1))
        latest_of = "END_DATE" if not dashed else ""
    elif dataset == "holder_teamwork":
        report, fields = "RPT_TENHOLDERS_COOPHOLDERS", _TEAM_FIELDS
        if holder_type and holder_type != "全部":
            filters.append(f'(HOLDER_TYPE="{safe_value(holder_type, "holder_type")}")')
        sort = (("COOPERAT_NUM", -1), ("HOLDER_NAME", 1), ("COOPERAT_HOLDER_NAME", 1))
    else:
        raise ValueError(f"未知股东数据类型：{dataset}")

    if query.limit is None:
        max_items = config.SHAREHOLDER_DEFAULT_LIMITS.get(dataset, 0)
    else:
        max_items = query.limit

    return record_request(
        report,
        fields,
        computed_columns=computed_fields,
        filter="".join(filters),
        sort=sort,
        latest_of=latest_of,
        latest_filter=latest_filter,
        page_size=page_size,
        max_items=max_items,
        identity_columns=identity_columns,
        strict_pagination=True,
    )


__all__ = ["shareholder_request"]
