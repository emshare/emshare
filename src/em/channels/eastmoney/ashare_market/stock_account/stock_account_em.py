"""全市场股票账户与两融账户统计（东方财富数据中心）。

目标地址：https://data.eastmoney.com/cjsj/gpkhsj.html https://data.eastmoney.com/rzrq/zhtjday.html
字段样本：tests/fixtures/eastmoney/stock_account_margin.json（stock_account / margin_account 案例）
限量：每页 500 条，自动翻页；股票账户统计为月度序列（上游止于 2023-08），两融账户统计为日度序列
最近人工校验：2026-12-12
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    day,
    from_wan,
    from_yi,
    integer,
    month,
    number,
    pct_of_ratio,
    record_request,
    text,
    validate_required_text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockAccountQuery

# 股票账户统计：新增/期末投资者数量上游为万户，环比/同比为比例，市值为亿元、户均市值为万元。
_STOCK_ACCOUNT_FIELDS = (
    Column("statistics_month", "STATISTICS_DATE", month),
    Column("new_investors", "ADD_INVESTOR", from_wan),
    Column("new_investors_qoq_pct", "ADD_INVESTOR_QOQ", pct_of_ratio),
    Column("new_investors_yoy_pct", "ADD_INVESTOR_YOY", pct_of_ratio),
    Column("end_investors", "END_INVESTOR", from_wan),
    Column("end_investors_a", "END_INVESTOR_A", from_wan),
    Column("end_investors_b", "END_INVESTOR_B", from_wan),
    Column("close_price", "CLOSE_PRICE", number),
    Column("change_pct", "CHANGE_RATE", number),
    Column("total_market_cap", "TOTAL_MARKET_CAP", from_yi),
    Column("average_market_cap", "AVERAGE_MARKET_CAP", from_wan),
    Column("statistics_month_text", "STATISTICS_DATE_NY", text),
)

# 两融账户统计：金额为亿元、比例为百分数；个人投资者数量为万户，机构/参与交易/有负债投资者为户。
_MARGIN_ACCOUNT_FIELDS = (
    Column("statistics_date", "STATISTICS_DATE", day),
    Column("date_mark", "DATE_MARK", text),
    Column("financing_balance", "FIN_BALANCE", from_yi),
    Column("securities_balance", "LOAN_BALANCE", from_yi),
    Column("margin_balance", "MARGIN_BALANCE", from_yi),
    Column("balance_ratio", "BALANCE_RATIO", number),
    Column("financing_buy_amount", "FIN_BUY_AMT", from_yi),
    Column("securities_sell_amount", "LOAN_SELL_AMT", from_yi),
    Column("margin_trade_amount", "MARGIN_TRADE_AMT", from_yi),
    Column("trade_amount_ratio", "TRADE_AMT_RATIO", number),
    Column("security_company_count", "SECURITY_ORG_NUM", integer),
    Column("business_department_count", "OPERATEDEPT_NUM", integer),
    Column("individual_investor_count", "PERSONAL_INVESTOR_NUM", from_wan),
    Column("institution_investor_count", "ORG_INVESTOR_NUM", integer),
    Column("trading_investor_count", "INVESTOR_NUM", integer),
    Column("margin_liability_investor_count", "MARGINLIAB_INVESTOR_NUM", integer),
    Column("fund_market_cap", "FUND_MARKET_CAP", from_yi),
    Column("total_guarantee", "TOTAL_GUARANTEE", from_yi),
    Column("average_guarantee_ratio", "AVG_GUARANTEE_RATIO", number),
    Column("sci_close_price", "SCI_CLOSE_PRICE", number),
    Column("sci_change_pct", "SCI_CHANGE_RATE", number),
    Column("substitution_cap", "SUBSITUTION__CAP", from_yi),
)


def stock_account_request(query: StockAccountQuery) -> DatacenterRequest[DataRecord]:
    """按 dataset 选择股票账户或两融账户报表；均为全市场历史序列，按统计日期降序。"""
    validate_text_query(query)
    dataset = validate_required_text(query.dataset, "dataset")
    fields: tuple[Column, ...]
    if dataset == "stock_account":
        report, fields = "RPT_STOCK_OPEN_DATA", _STOCK_ACCOUNT_FIELDS
        identity_columns = ("STATISTICS_DATE",)
    elif dataset == "margin_account":
        report, fields = "RPTA_WEB_MARGIN_DAILYTRADE", _MARGIN_ACCOUNT_FIELDS
        identity_columns = ("STATISTICS_DATE",)
    else:
        raise ValueError(f"未知账户数据类型：{dataset}")

    return record_request(
        report,
        fields,
        sort=(("STATISTICS_DATE", -1),),
        page_size=config.DATACENTER_PAGE_SIZE,
        identity_columns=identity_columns,
        strict_pagination=True,
    )


__all__ = ["stock_account_request"]
