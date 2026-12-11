"""股权质押数据（东方财富数据中心）。

目标地址：https://data.eastmoney.com/gpzy/
字段样本：tests/fixtures/eastmoney/unified_reports_comprehensive.json（pledge_* 案例）
限量：每页 500 条，自动翻完全部页；ratio 留空日期取最近交易日，details 未给 code 时取最近公告日
最近人工校验：2026-12-04
"""

from em.channels.eastmoney.datacenter import (
    Column,
    dash_date,
    day,
    number,
    pct_from_hundred,
    pct_of_ratio,
    record_request,
    required_text,
    safe_value,
    text,
    validate_optional_text,
    validate_required_text,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import PledgeQuery

_PROFILE_FIELDS = (
    Column("trade_date", "TRADE_DATE", day),
    Column("pledge_ratio", "PM_RATIO", pct_from_hundred),
    Column("company_count", "PLEDGE_CO_NUM", number),
    Column("deal_count", "DAILY_STATISTICS", number),
    Column("pledged_shares", "TOTAL_PLEDGED_SHARES", number),
    Column("pledged_market_value", "PLEDGE_MARKET_VALUE", number),
    Column("csi_300", "CSI_300_INDEX", number),
    Column("csi_300_change_pct", "CSI_300_CHG", number),
)

_RATIO_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", text),
    Column("trade_date", "TRADE_DATE", day),
    Column("industry", "INDUSTRY"),
    Column("pledge_ratio", "PLEDGE_RATIO", number),
    Column("pledged_shares", "REPURCHASE_BALANCE", number),
    Column("pledged_market_value", "PLEDGE_MARKET_CAP", number),
    Column("deal_count", "PLEDGE_DEAL_NUM", number),
    Column("unrestricted_pledged_shares", "REPURCHASE_UNLIMITED_BALANCE", number),
    Column("restricted_pledged_shares", "REPURCHASE_LIMITED_BALANCE", number),
    Column("one_year_change_pct", "Y1_CLOSE_ADJCHRATE", number),
    Column("industry_code", "INDUSTRY_CODE"),
)

_DETAIL_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", text),
    Column("holder_name", "HOLDER_NAME"),
    Column("pledged_shares", "PF_NUM", number),
    Column("holder_pledge_ratio", "PF_HOLD_RATIO", number),
    Column("total_shares_pledge_ratio", "PF_TSR", number),
    Column("institution", "PF_ORG"),
    Column("latest_price", "CLOSE_PRICE", number),
    Column("pledge_close_price", "CLOSE_FORWARD_ADJPRICE", number),
    Column("estimated_closeout_price", "OPENLINE", number),
    Column("start_date", "PF_START_DATE", day),
    Column("end_date", "ACTUAL_UNFREEZE_DATE", day),
    Column("status", "UNFREEZE_STATE"),
    Column("notice_date", "NOTICE_DATE", day),
)

_INDUSTRY_FIELDS = (
    Column("industry_code", "INDUSTRY_CODE"),
    Column("industry", "INDUSTRY"),
    Column("trade_date", "TRADE_DATE", day),
    Column("average_pledge_ratio", "AVERAGE_PLEDGE_RATIO", number),
    Column("company_count", "ORG_NUM", number),
    Column("deal_count", "PLEDGE_TOTAL_NUM", number),
    Column("pledged_shares", "TOTAL_PLEDGE_SHARES", number),
    Column("pledged_market_value", "PLEDGE_TOTAL_MARKETCAP", number),
)

_INSTITUTION_FIELDS = (
    Column("institution", "SECURITY_NAME_ABBR"),
    Column("company_count", "ORG_NUM", number),
    Column("deal_count", "PLEDGE_DEAL_NUM", number),
    Column("pledged_shares", "PLEDGE_NUM", number),
    Column("below_warning_ratio", "WARNING_STATE_1_RATE", pct_of_ratio),
    Column("warning_ratio", "WARNING_STATE_2_RATE", pct_of_ratio),
    Column("closeout_ratio", "WARNING_STATE_3_RATE", pct_of_ratio),
)


def pledge_request(query: PledgeQuery) -> DatacenterRequest[DataRecord]:
    """构造股权质押查询；未给日期时取最近交易日/公告日，各数据集使用稳定字段映射与数据中心自动分页。"""
    dataset = validate_required_text(query.dataset, "dataset")
    validate_required_text(query.institution_type, "institution_type")
    validate_optional_text(query.date, "date")
    validate_optional_text(query.code, "code")
    code = safe_value(query.code, "code") if query.code else ""
    if dataset == "profile":
        return record_request(
            "RPT_CSDC_STATISTICS",
            _PROFILE_FIELDS,
            sort=(("TRADE_DATE", -1),),
            strict_pagination=True,
        )
    if dataset == "ratio":
        filters = []
        if query.date:
            date = dash_date(query.date)
            filters.append(f"(TRADE_DATE='{date}')")
        if code:
            filters.append(f'(SECURITY_CODE="{code}")')
        return record_request(
            "RPT_CSDC_LIST",
            _RATIO_FIELDS,
            filter="".join(filters),
            sort=(("PLEDGE_RATIO", -1),),
            latest_of="" if query.date else "TRADE_DATE",
            strict_pagination=True,
        )
    if dataset == "details":
        filters = [f'(SECURITY_CODE="{code}")'] if code else []
        return record_request(
            "RPTA_APP_ACCUMDETAILS",
            _DETAIL_FIELDS,
            filter="".join(filters),
            sort=(("NOTICE_DATE", -1),),
            # 未指定代码时只取最近公告日，避免默认拉取十余万条明细。
            latest_of="" if code else "NOTICE_DATE",
            strict_pagination=True,
        )
    if dataset == "industry":
        return record_request(
            "RPT_CSDC_INDUSTRY_STATISTICS",
            _INDUSTRY_FIELDS,
            sort=(("AVERAGE_PLEDGE_RATIO", -1),),
            strict_pagination=True,
        )
    if dataset == "institutions":
        institution_types = {"bank": "银行Ⅱ", "securities": "证券Ⅱ"}
        if query.institution_type not in institution_types:
            raise ValueError("institution_type 必须是 bank 或 securities")
        institution = institution_types[query.institution_type]
        return record_request(
            "RPT_GDZY_ZYJG_SUM",
            _INSTITUTION_FIELDS,
            filter=f'(PFORG_TYPE="{institution}")',
            sort=(("ORG_NUM", -1),),
            strict_pagination=True,
        )
    raise ValueError(f"未知质押数据类型：{dataset}")


__all__ = ["pledge_request"]
