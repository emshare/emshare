"""A 股发行与 IPO 审核数据（东方财富数据中心），按 dataset 覆盖申购、申报、上会、辅导、注册审核、配股与增发。

目标地址：https://data.eastmoney.com/xg/xg/default_2.html https://data.eastmoney.com/xg/ipo/ https://data.eastmoney.com/xg/pg/ https://data.eastmoney.com/other/gkzf.html
字段样本：tests/fixtures/eastmoney/stock_issuance_events.json（各 dataset 前两条）
限量：数据中心单页最多 500 条，自动翻完全部页；apply / register 按 market 过滤，seasoned_issue 按整行去重，其余 dataset 取全量
最近人工校验：2026-12-12
"""

from __future__ import annotations

from em.channels.eastmoney.datacenter import (
    Column,
    day,
    from_wan,
    integer,
    number,
    pct_of_ratio,
    record_request,
    required_text,
    text,
    validate_required_text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockIssuanceQuery


def _market_from_code(value: object) -> str | None:
    """由 A 股代码前缀推断市场；北交所使用 4/8/92 开头。"""
    code = text(value)
    if not code:
        return None
    if code.startswith(("4", "8", "92")):
        return "bj"
    return "sh" if code.startswith(("6", "9")) else "sz"


def _none(_: object) -> None:
    return None


# 沪深与北交所均可提供的公共申购字段；不同报表的股数/金额单位在映射中统一为股与元。
# 沪深：发行总数 / 网上与网下有效申购为万股，顶格需配市值为万元；北交所对应列已是股。
APPLY_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("market", "SECURITY_CODE", _market_from_code),
    Column("apply_code", "APPLY_CODE", text),
    Column("apply_date", "APPLY_DATE", day),
    Column("result_date", "RESULT_NOTICE_DATE", day),
    Column("ballot_num_date", "BALLOT_NUM_DATE", day),
    Column("ballot_pay_date", "BALLOT_PAY_DATE", day),
    Column("listing_date", "LISTING_DATE", day),
    Column("issue_price", "ISSUE_PRICE", number),
    Column("issue_shares", "ISSUE_NUM", from_wan),
    Column("online_issue_shares", "ONLINE_ISSUE_NUM", number),
    Column("online_apply_upper", "ONLINE_APPLY_UPPER", number),
    Column("top_apply_market_cap", "TOP_APPLY_MARKETCAP", from_wan),
    Column("latest_price", "LATELY_PRICE", number),
    Column("close_price", "CLOSE_PRICE", number),
    Column("issue_pe", "AFTER_ISSUE_PE", number),
    Column("industry_pe", "INDUSTRY_PE_RATIO", number),
    Column("online_lottery_rate", "ONLINE_ISSUE_LWR", number),
    Column("online_valid_shares", "ONLINE_VA_SHARES", from_wan),
    Column("online_valid_accounts", "ONLINE_VA_NUM", integer),
    Column("online_oversubscribe", "ONLINE_ES_MULTIPLE", number),
    Column("offline_lottery_rate", "OFFLINE_VAP_RATIO", number),
    Column("offline_valid_shares", "OFFLINE_VATS", from_wan),
    Column("offline_valid_accounts", "OFFLINE_VAP_OBJECT", integer),
    Column("offline_oversubscribe", "OFFLINE_VAS_MULTIPLE", number),
    Column("inquiry_multiple", "INITIAL_MULTIPLE", number),
    Column("offline_quote_count", "OFFLINE_EP_OBJECT", integer),
    Column("first_day_open_premium_pct", "LD_OPEN_PREMIUM", number),
    Column("first_day_close_change_pct", "LD_CLOSE_CHANGE", number),
    Column("first_day_high_change_pct", "LD_HIGH_CHANG", number),
    Column("first_day_average_price", "LD_AVERAGE_PRICE", number),
    Column("profit_per_lot", "PROFIT", number),
    Column("apply_fund_upper", "SECURITY_CODE", _none),
    Column("apply_fund_100", "SECURITY_CODE", _none),
    Column("profit_per_100_shares", "SECURITY_CODE", _none),
    Column("annualized_return_pct", "SECURITY_CODE", _none),
    Column("apply_fund", "SECURITY_CODE", _none),
    Column("apply_account_count", "SECURITY_CODE", _none),
    Column("fund_lock_days", "SECURITY_CODE", _none),
    Column("turnover_rate", "TURNOVERRATE", number),
    Column("ipo_yield", "IPO_YIELD", number),
    Column("info_code", "INFO_CODE", text),
    Column("org_code", "ORG_CODE", text),
)


# 北交所报表同名字段直接复用；名称或单位不同的列在此替换，报表没有的列补 None，
# 保证 apply 两种分支输出同一套字段与顺序。`first_day_average_price` 两分支分别取
# 首日均价（沪深 LD_AVERAGE_PRICE / 北交所 AVERAGE_PRICE）。
_APPLY_BJ_REPLACEMENTS = {
    "issue_shares": Column("issue_shares", "EXPECT_ISSUE_NUM", number),
    "online_apply_upper": Column("online_apply_upper", "APPLY_NUM_UPPER", number),
    "listing_date": Column("listing_date", "SELECT_LISTING_DATE", day),
    "issue_pe": Column("issue_pe", "ISSUE_PE_RATIO", number),
    "latest_price": Column("latest_price", "NEWEST_PRICE", number),
    "inquiry_multiple": Column("inquiry_multiple", "INITIAL_MULTIPLE", number),
    "first_day_average_price": Column("first_day_average_price", "AVERAGE_PRICE", number),
    "apply_fund_upper": Column("apply_fund_upper", "APPLY_AMT_UPPER", number),
    "apply_fund_100": Column("apply_fund_100", "APPLY_AMT_100", number),
    "profit_per_100_shares": Column("profit_per_100_shares", "PER_SHARES_INCOME", number),
    "annualized_return_pct": Column("annualized_return_pct", "CAPTURE_PROFIT", number),
    "apply_fund": Column("apply_fund", "VA_AMT", number),
    "apply_account_count": Column("apply_account_count", "ORG_VAN", integer),
    "fund_lock_days": Column("fund_lock_days", "TAKE_UP_TIME", integer),
}
_APPLY_BJ_EMPTY = frozenset(
    {
        "ipo_yield",
        "top_apply_market_cap",
        "ballot_num_date",
        "ballot_pay_date",
        "online_valid_shares",
        "online_valid_accounts",
        "online_oversubscribe",
        "offline_lottery_rate",
        "offline_valid_shares",
        "offline_valid_accounts",
        "offline_oversubscribe",
        "offline_quote_count",
        "first_day_open_premium_pct",
        "profit_per_lot",
        "first_day_high_change_pct",
    }
)


def _apply_bj_column(column: Column) -> Column:
    if column.field in _APPLY_BJ_REPLACEMENTS:
        return _APPLY_BJ_REPLACEMENTS[column.field]
    if column.field in _APPLY_BJ_EMPTY:
        return Column(column.field, "SECURITY_CODE", _none)
    return column


APPLY_BJ_FIELDS = tuple(_apply_bj_column(column) for column in APPLY_FIELDS)


# 字段表用的上游列：北交所专有字段在沪深请求里以 None 占位，但文档必须标出真实来源列。
APPLY_DOC_FIELDS = tuple(
    Column(column.field, _APPLY_BJ_REPLACEMENTS[column.field].source, column.convert)
    if column.field in _APPLY_BJ_REPLACEMENTS and column.source == "SECURITY_CODE"
    else column
    for column in APPLY_FIELDS
)

DECLARE_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("declare_org", "DECLARE_ORG", required_text),
    Column("state", "STATE", text),
    Column("market", "PREDICT_LISTING_MARKET", text),
    Column("reg_address", "REG_ADDRESS", text),
    Column("recommend_org", "RECOMMEND_ORG", text),
    Column("law_firm", "LAW_FIRM", text),
    Column("account_firm", "ACCOUNT_FIRM", text),
    Column("end_date", "END_DATE", day),
    Column("org_code", "ORG_CODE", text),
    Column("is_register", "IS_REGISTER", text),
)

REVIEW_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("market", "TRADE_MARKET", text),
    Column("review_date", "REVIEW_DATE", day),
    Column("review_state", "REVIEW_STATE", text),
    Column("review_member", "REVIEW_MEMBER", text),
    Column("notice_date", "NOTICE_DATE", day),
    Column("listing_date", "LISTING_DATE", day),
    Column("issue_shares", "ISSUE_NUM", number),
    Column("finance_amount", "FINANCE_AMT_UPPER", number),
    Column("par_value", "PAR_VALUE", number),
    Column("total_shares_after", "TOTAL_SHARES_AFTER", number),
    Column("issue_ratio_after", "ISSUE_RATIO_AFTER", pct_of_ratio),
    Column("lead_underwriter", "LEAD_UNDERWRITER", text),
    Column("underwrite_way", "UNDERWRITE_WAY", text),
    Column("info_code", "INFO_CODE", text),
    Column("org_code", "ORG_CODE", text),
)

TUTOR_FIELDS = (
    Column("tutor_object", "TUTOR_OBJECT", required_text),
    Column("org_code", "ORG_CODE", text),
    Column("tutor_org_code", "TUTOR_ORG_CODE", text),
    Column("tutor_org", "TUTOR_ORG", text),
    Column("process_state", "TUTOR_PROCESS_STATE", text),
    Column("dispatch_org", "DISPATCH_ORG", text),
    Column("report_type", "REPORT_TYPE", text),
    Column("report_title", "REPORT_TITLE", text),
    Column("record_date", "RECORD_DATE", day),
)

REGISTER_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("declare_org", "DECLARE_ORG", required_text),
    Column("state", "STATE", text),
    Column("market", "PREDICT_LISTING_MARKET", text),
    Column("reg_address", "REG_ADDRESS", text),
    Column("industry", "CSRC_INDUSTRY", text),
    Column("accept_date", "ACCEPT_DATE", day),
    Column("update_date", "UPDATE_DATE", day),
    Column("recommend_org", "RECOMMEND_ORG", text),
    Column("law_firm", "LAW_FIRM", text),
    Column("account_firm", "ACCOUNT_FIRM", text),
    Column("is_registration", "IS_REGISTRATION", text),
    Column("info_code", "INFO_CODE", text),
    Column("org_code", "ORG_CODE", text),
)

QUALIFIED_FIELDS = (
    Column("org_name", "ORG_NAME", required_text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("org_type", "ORG_TYPE", text),
    Column("business_scope", "BUSINESS_SCOPE", text),
    Column("year_1y", "YEAR_1Y", text),
    Column("operate_income_1y", "OPERATE_INCOME_1Y", number),
    Column("net_profit_1y", "NETPROFIT_1Y", number),
    Column("accum_net_profit_2y", "ACCUM_NETPROFIT_2Y", number),
    Column("accum_operate_income_3y", "ACCUM_OPERATEINCOME_3Y", number),
    Column("accum_research_3y", "ACCUM_RESEARCH_3Y", number),
    Column("research_ratio_3y", "RESEARCH_RATIO_3Y", number),
    Column("accum_cashflow_3y", "ACCUM_CASHFLOW_3Y", number),
    Column("total_market_cap", "ZSZ", number),
    Column("listing_date", "LISTING_DATE", day),
    Column("review_date", "REVIEW_DATE", day),
    Column("review_result", "REVIEW_RESLUT", text),
    Column("found_date", "FOUND_DATE", text),
    Column("legal_person", "LEGAL_PERSON", text),
    Column("chairman", "CHAIRMAN", text),
)

ALLOTMENT_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("allotment_code", "CORRECODE", text),
    Column("allotment_name", "CORRECODE_NAME_ABBR", text),
    Column("allotment_ratio", "PLACING_RATIO", number),
    Column("issue_price", "ISSUE_PRICE", number),
    Column("total_shares_before", "TOTAL_SHARES_BEFORE", number),
    Column("issue_shares", "ISSUE_NUM", number),
    Column("total_shares_after", "TOTAL_SHARES_AFTER", number),
    Column("equity_record_date", "EQUITY_RECORD_DATE", day),
    Column("pay_start_date", "PAY_START_DATE", day),
    Column("pay_end_date", "PAY_END_DATE", day),
    Column("listing_date", "LISTING_DATE", day),
    Column("ex_dividend_date", "EX_DIVIDEND_DATE", day),
    Column("raise_funds", "TOTAL_RAISE_FUNDS", number),
    Column("net_raise_funds", "NET_RAISE_FUNDS", number),
    Column("underwrite_way", "UNDERWRITE_WAY", text),
    Column("first_notice_date", "FIRST_NOTICE_DATE", day),
    Column("change_pct", "CHANGE_RATE", number),
)

SEASONED_ISSUE_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", required_text),
    Column("market", "TRADE_MARKET", text),
    Column("issue_shares", "ISSUE_NUM", number),
    Column("issue_way", "ISSUE_WAY", text),
    Column("issue_price", "ISSUE_PRICE", number),
    Column("placing_ratio", "PLACING_RATIO", number),
    Column("shares_before", "ISSUE_SHARE_BEFORE", number),
    Column("shares_after", "ISSUE_SHARE_AFTER", number),
    Column("seo_type", "SEO_TYPE", text),
    Column("raise_funds", "TOTAL_RAISE_FUNDS", number),
    Column("net_raise_funds", "NET_RAISE_FUNDS", number),
    Column("issue_object", "ISSUE_OBJECT", text),
    Column("issue_listing_date", "ISSUE_LISTING_DATE", day),
    Column("equity_record_date", "EQUITY_RECORD_DATE", day),
    Column("online_issue_shares", "ONLINE_ISSUE_NUM", number),
    Column("offline_placing_shares", "OFFLINE_PLACING_NUM", number),
    Column("frozen_capital", "FROZEN_CAPITAL", number),
    Column("online_lottery_rate", "ONLINE_ISSUE_LWR", number),
    Column("bvps_before", "BVPS_BEFORE", number),
    Column("bvps_after", "BVPS_AFTER", number),
    Column("price_principle", "PRICE_PRINCIPLE", text),
    Column("ballot_num", "BALLOT_NUM", text),
    Column("lead_underwriter", "LEAD_UNDER_WRITER", text),
    Column("issue_date", "ISSUE_DATE", day),
)

_APPLY_FILTERS = {
    "all": "(APPLY_DATE>'2010-01-01')",
    "sh": (
        "(APPLY_DATE>'2010-01-01')"
        '(SECURITY_TYPE_CODE in ("058001001","058001008"))'
        '(TRADE_MARKET_CODE in ("069001001001","069001001003","069001001006"))'
    ),
    "sz": (
        "(APPLY_DATE>'2010-01-01')"
        '(SECURITY_TYPE_CODE="058001001")'
        '(TRADE_MARKET_CODE in ("069001002001","069001002002","069001002003","069001002005"))'
    ),
    "kcb": (
        "(APPLY_DATE>'2010-01-01')"
        '(SECURITY_TYPE_CODE in ("058001001","058001008"))'
        '(TRADE_MARKET_CODE="069001001006")'
    ),
    "cy": (
        "(APPLY_DATE>'2010-01-01')"
        '(SECURITY_TYPE_CODE="058001001")'
        '(TRADE_MARKET_CODE="069001002002")'
    ),
}
_REGISTER_FILTERS = {
    "all": "",
    "sh": '(PREDICT_LISTING_MARKET="沪主板")',
    "sz": '(PREDICT_LISTING_MARKET="深主板")',
    "bj": '(PREDICT_LISTING_MARKET="北交所")',
    "kcb": '(PREDICT_LISTING_MARKET="科创板")',
    "cy": '(PREDICT_LISTING_MARKET="创业板")',
}
_DATASETS = {
    "apply",
    "declare",
    "review",
    "tutor",
    "register",
    "qualified",
    "allotment",
    "seasoned_issue",
}

__all__ = [
    "ALLOTMENT_FIELDS",
    "APPLY_BJ_FIELDS",
    "APPLY_DOC_FIELDS",
    "APPLY_FIELDS",
    "DECLARE_FIELDS",
    "QUALIFIED_FIELDS",
    "REGISTER_FIELDS",
    "REVIEW_FIELDS",
    "SEASONED_ISSUE_FIELDS",
    "TUTOR_FIELDS",
    "stock_issuance_request",
]


def _market(value: str, allowed: dict[str, str]) -> str:
    """市场代码归一；未知值回退 all，与项目其他范围参数一致。"""
    validate_required_text(value, "market")
    return value if value in allowed else "all"


def stock_issuance_request(query: StockIssuanceQuery) -> DatacenterRequest[DataRecord]:
    """按 dataset 构造发行数据请求；apply / register 先归一市场，日期与排序对齐上游。"""
    validate_text_query(query)
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset not in _DATASETS:
        raise ValueError(f"未知发行数据类型：{dataset}")
    if dataset == "apply":
        market = validate_required_text(query.market, "market")
        if market == "bj":
            return record_request(
                "RPT_NEEQ_ISSUEINFO_LIST",
                APPLY_BJ_FIELDS,
                sort=(("APPLY_DATE", -1),),
                strict_pagination=True,
                identity_columns=("SECURITY_CODE",),
            )
        market = market if market in _APPLY_FILTERS else "all"
        return record_request(
            "RPTA_APP_IPOAPPLY",
            APPLY_FIELDS,
            filter=_APPLY_FILTERS[market],
            sort=(("APPLY_DATE", -1), ("SECURITY_CODE", -1)),
            strict_pagination=True,
            identity_columns=("SECURITY_CODE",),
        )
    if dataset == "register":
        market = _market(query.market, _REGISTER_FILTERS)
        return record_request(
            "RPT_IPO_INFOALLNEW",
            REGISTER_FIELDS,
            filter=_REGISTER_FILTERS[market],
            sort=(("UPDATE_DATE", -1), ("ORG_CODE", -1)),
            strict_pagination=True,
            identity_columns=("SECURITY_CODE",),
        )
    if dataset == "declare":
        return record_request(
            "RPT_IPO_DECORGNEWEST",
            DECLARE_FIELDS,
            sort=(("END_DATE", -1), ("SECURITY_CODE", -1)),
            strict_pagination=True,
            identity_columns=("SECURITY_CODE", "ORG_CODE", "END_DATE"),
        )
    if dataset == "review":
        return record_request(
            "RPT_IPO_REVIEW",
            REVIEW_FIELDS,
            sort=(("REVIEW_DATE", -1), ("ORG_CODE", -1)),
            strict_pagination=True,
            identity_columns=("ORG_CODE",),
        )
    if dataset == "tutor":
        return record_request(
            "RPT_IPO_TUTRECORD",
            TUTOR_FIELDS,
            sort=(("RECORD_DATE", -1), ("TUTOR_OBJECT", -1)),
            strict_pagination=True,
            identity_columns=(
                "ORG_CODE",
                "RECORD_DATE",
                "REPORT_TITLE",
                "TUTOR_OBJECT",
                "TUTOR_PROCESS_STATE",
                "TUTOR_ORG_CODE",
                "TUTOR_ORG",
            ),
        )
    if dataset == "qualified":
        return record_request(
            "RPT_KCB_IPO",
            QUALIFIED_FIELDS,
            filter='(ORG_TYPE_CODE="03")',
            sort=(("NOTICE_DATE", -1), ("SECURITY_CODE", -1)),
            strict_pagination=True,
            identity_columns=("ORG_CODE",),
        )
    if dataset == "allotment":
        return record_request(
            "RPT_IPO_ALLOTMENT",
            ALLOTMENT_FIELDS,
            sort=(("EQUITY_RECORD_DATE", -1),),
            strict_pagination=True,
            identity_columns=("FINANCE_CODE",),
        )
    return record_request(
        "RPT_SEO_DETAIL",
        SEASONED_ISSUE_FIELDS,
        sort=(("ISSUE_DATE", -1),),
        distinct=True,
        strict_pagination=True,
        identity_columns=("FINANCE_CODE",),
    )
