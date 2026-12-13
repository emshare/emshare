"""A 股发行与 IPO 审核数据（东方财富数据中心），按 dataset 覆盖申购、申报、上会、辅导、注册审核、配股与增发。

目标地址：https://data.eastmoney.com/xg/xg/default_2.html https://data.eastmoney.com/xg/ipo/ https://data.eastmoney.com/xg/pg/ https://data.eastmoney.com/other/gkzf.html
字段样本：tests/fixtures/eastmoney/stock_issuance_events.json（各 dataset 前两条）
限量：数据中心单页最多 500 条，自动翻完全部页；apply 的 all 合并沪深报表与北交所报表，register 按 market 过滤，seasoned_issue 按整行去重，其余 dataset 取全量
最近人工校验：2026-12-12
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    from_wan,
    from_yi,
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
from em.domain.models import DataRecord, DataRecordPage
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


def _online_valid_shares(pair: tuple[object, object]) -> float | None:
    """网上有效申购股数：沪深报表内沪深行为万股、北交所行已是股，统一换算为股。

    实测 920097 / 920656 / 833994 的 ``ONLINE_VA_SHARES`` 与冻结资金 ÷ 发行价一致，
    而沪深行（如 301639）该列是万股；同一个 ``ONLINE_VA_SHARES`` 列在报表内单位混用。
    """
    code, raw = pair
    return number(raw) if _market_from_code(code) == "bj" else from_wan(raw)


def _finance_amount(pair: tuple[object, object]) -> float | None:
    """拟融资额：沪深行为元、北交所行为万元（实测 920113、A25156），统一换算为元。"""
    market, raw = pair
    return from_wan(raw) if text(market) == "北交所" else number(raw)


def _first_day_close_change(value: object) -> float | None:
    """首日收盘涨跌幅：北交所报表的 ``LD_CLOSE_CHANGE`` 是均价涨幅，收盘涨跌幅在
    ``FRIST_CLOSE_CHANGE``；未上市时上游以 -100 占位，映射为 None。"""
    f = number(value)
    return None if f == -100 else f


# 沪深与北交所均可提供的公共申购字段；不同报表的股数/金额单位在映射中统一为股与元。
# 沪深：发行总数 / 网上与网下有效申购为万股，顶格需配市值为万元；北交所对应列已是股。
# 沪深报表的 "all" 范围也含北交所行：其网上有效申购股数为股、顶格市值为顶格资金；
# apply 的 all 最终用北交所报表的同代码行覆盖，输出字段以 bj 分支为准。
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
    Column("online_valid_shares", ("SECURITY_CODE", "ONLINE_VA_SHARES"), _online_valid_shares),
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
    # 沪深报表的扩展列；北交所报表没有的列在 _APPLY_BJ_EMPTY 中补 None，
    # 由 bj/all 的字段并集从沪深报表补齐。
    Column("raise_funds", "TOTAL_RAISE_FUNDS", from_yi),
    Column("ballot_num", "BALLOT_NUM", text),
    Column("online_apply_lower", "ONLINE_APPLY_LOWER", number),
    Column("recommend_org", "RECOMMEND_ORG", text),
    Column("industry_name", "INDUSTRY_NAME", text),
    Column("industry_code", "INDUSTRY_CODE", text),
    Column("open_price", "OPEN_PRICE", number),
    Column("amplitude", "AMPLITUDE", number),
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
    "first_day_close_change_pct": Column(
        "first_day_close_change_pct", "FRIST_CLOSE_CHANGE", _first_day_close_change
    ),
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
        "raise_funds",
        "ballot_num",
        "recommend_org",
        "industry_name",
        "industry_code",
        "open_price",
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
    Column("info_code", "INFO_CODE", text),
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
    Column("finance_amount", ("TRADE_MARKET", "FINANCE_AMT_UPPER"), _finance_amount),
    Column("par_value", "PAR_VALUE", number),
    Column("shares_before", "TOTAL_SHARES", number),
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
    Column("area", "AREA", text),
    Column("listing_state", "LISTING_STATE", text),
    Column("is_margin_target", "IS_MARGININFO", text),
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
    Column("org_code", "ORG_CODE", text),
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
    Column("lockin_period", "LOCKIN_PERIOD", text),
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
    "ApplyMergeRequest",
    "merge_apply_pages",
    "stock_issuance_request",
]


def _market(value: str, allowed: dict[str, str]) -> str:
    """市场代码归一；未知值回退 all，与项目其他范围参数一致。"""
    validate_required_text(value, "market")
    return value if value in allowed else "all"


def _apply_bj_request() -> DatacenterRequest[DataRecord]:
    """北交所新股申购报表请求；``apply`` 的 ``bj`` 分支与 ``all`` 合并都用它。"""
    return record_request(
        "RPT_NEEQ_ISSUEINFO_LIST",
        APPLY_BJ_FIELDS,
        sort=(("APPLY_DATE", -1),),
        strict_pagination=True,
        identity_columns=("SECURITY_CODE",),
    )


_APPLY_SH_BJ_FILTER = "(APPLY_DATE>'2010-01-01')(TRADE_MARKET_CODE=\"069001017\")"


def _apply_sh_bj_request() -> DatacenterRequest[DataRecord]:
    """沪深报表中的北交所子集：提供首日开盘溢价、网上有效申购等北交所报表没有的列。"""
    return record_request(
        "RPTA_APP_IPOAPPLY",
        APPLY_FIELDS,
        filter=_APPLY_SH_BJ_FILTER,
        sort=(("APPLY_DATE", -1), ("SECURITY_CODE", -1)),
        strict_pagination=True,
        identity_columns=("SECURITY_CODE",),
    )


@dataclass(frozen=True)
class ApplyMergeRequest:
    """``apply`` 的复合请求：沪深报表与北交所报表按代码合并。

    ``all`` 以沪深报表为骨架（primary），北交所报表（secondary）补齐资金指标；
    ``bj`` 以北交所报表为骨架，沪深报表的北交所子集（secondary）补齐首日开盘溢价、
    网上有效申购等。``primary_is_bj`` 决定哪张表是北交所报表。``page_size`` 只用于
    样例回放替换主请求分页大小，实际抓取沿用两张子请求各自的分页设置。
    """

    primary: DatacenterRequest[DataRecord]
    secondary: DatacenterRequest[DataRecord]
    primary_is_bj: bool = False
    page_size: int = config.DATACENTER_PAGE_SIZE

    def url(self) -> str:
        return self.primary.url()

    def params(self) -> dict[str, Any]:
        params = dict(self.primary.params())
        params["pageSize"] = str(self.page_size)
        return params

    @property
    def report(self) -> str:
        return self.primary.report

    @property
    def filter(self) -> str:
        return self.primary.filter

    @property
    def columns(self) -> tuple[str, ...]:
        return self.primary.columns

    @property
    def quote_columns(self) -> str:
        return self.primary.quote_columns

    @property
    def mapper(self) -> Callable[[dict[str, Any]], DataRecord]:
        return self.primary.mapper

    @property
    def result_fields(self) -> tuple[str, ...]:
        return self.primary.result_fields

    @property
    def identity_columns(self) -> tuple[str, ...]:
        return self.primary.identity_columns

    @property
    def optional_columns(self) -> tuple[str, ...]:
        return self.primary.optional_columns

    @property
    def latest_of(self) -> str:
        return self.primary.latest_of


# 这些字段只对沪深行有意义：北交所行的同名列是顶格资金等另一种口径，不能从沪深行补。
_APPLY_BJ_UNION_SKIP = frozenset({"top_apply_market_cap"})


def merge_apply_pages(
    primary: DataRecordPage, secondary: DataRecordPage, *, primary_is_bj: bool
) -> DataRecordPage:
    """按代码合并沪深与北交所申购记录：北交所字段优先，缺失字段由沪深报表补。

    ``primary`` 决定结果顺序与 total；``secondary`` 提供另一张报表的同代码行。
    北交所报表独有的申购资金/稳获百股等取北交所值；沪深报表独有的首日开盘溢价、
    网上有效申购等在北交所值为空时用沪深值补齐。``top_apply_market_cap`` 在沪深报表
    的北交所行是顶格资金，与“需配市值”口径不同，不从沪深行补。
    """
    if not secondary.items:
        return primary
    if primary.fields != secondary.fields:
        raise ValueError("沪深与北交所申购报表的字段顺序不一致")
    fields = primary.fields
    code_index = fields.index("code")
    market_index = fields.index("market")
    top_apply_market_cap_index = fields.index("top_apply_market_cap")
    bj_page, sh_page = (primary, secondary) if primary_is_bj else (secondary, primary)
    bj_by_code = {item.values[code_index]: item for item in bj_page.items}
    sh_by_code = {item.values[code_index]: item for item in sh_page.items}
    skip = {fields.index(name) for name in _APPLY_BJ_UNION_SKIP}
    items: list[DataRecord] = []
    used: set[Any] = set()
    for item in primary.items:
        code = item.values[code_index]
        used.add(code)
        bj = bj_by_code.get(code)
        sh = sh_by_code.get(code)
        if bj is None or sh is None:
            if not primary_is_bj and item.values[market_index] == "bj":
                # 沪深报表的 TOP_APPLY_MARKETCAP 对北交所行是“顶格资金”，不能作为
                # “顶格申购需配市值”输出；缺少北交所报表行时也要保持该字段为空。
                modified_values = list(item.values)
                modified_values[top_apply_market_cap_index] = None
                item = DataRecord(fields, tuple(modified_values))
            items.append(item)
            continue
        values = tuple(
            bj.values[index] if bj.values[index] is not None or index in skip else sh.values[index]
            for index in range(len(fields))
        )
        items.append(DataRecord(fields, values))
    other = sh_page if primary_is_bj else bj_page
    extra = [item for item in other.items if item.values[code_index] not in used]
    apply_date_index = fields.index("apply_date")
    ordered_items = sorted(
        (*items, *extra),
        key=lambda item: (
            item.values[apply_date_index] or "",
            item.values[code_index] or "",
        ),
        reverse=True,
    )
    return DataRecordPage(fields, primary.total + len(extra), tuple(ordered_items))


def stock_issuance_request(
    query: StockIssuanceQuery,
) -> DatacenterRequest[DataRecord] | ApplyMergeRequest:
    """按 dataset 构造发行数据请求；apply / register 先归一市场，日期与排序对齐上游。"""
    validate_text_query(query)
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset not in _DATASETS:
        raise ValueError(f"未知发行数据类型：{dataset}")
    if dataset == "apply":
        market = validate_required_text(query.market, "market")
        if market == "bj":
            return ApplyMergeRequest(
                _apply_bj_request(), _apply_sh_bj_request(), primary_is_bj=True
            )
        market = market if market in _APPLY_FILTERS else "all"
        primary = record_request(
            "RPTA_APP_IPOAPPLY",
            APPLY_FIELDS,
            filter=_APPLY_FILTERS[market],
            sort=(("APPLY_DATE", -1), ("SECURITY_CODE", -1)),
            strict_pagination=True,
            identity_columns=("SECURITY_CODE",),
        )
        if market != "all":
            return primary
        return ApplyMergeRequest(primary, _apply_bj_request())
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
            identity_columns=("SECURITY_CODE", "ORG_CODE", "REVIEW_DATE"),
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
