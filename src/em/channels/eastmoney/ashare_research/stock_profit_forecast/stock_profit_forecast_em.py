"""东方财富分析师盈利预测（RPT_WEB_RESPREDICT）。

目标地址：https://data.eastmoney.com/report/profitforecast.jshtml
字段样本：tests/fixtures/eastmoney/research_reports_live.json（profit_forecast）
限量：数据中心单页最多 500 条，自动翻完全部结果；年度列随上游滚动
最近人工校验：2026-12-07
"""

from em.channels.eastmoney.datacenter import (
    Column,
    integer,
    number,
    record_request,
    required_text,
    safe_value,
    text,
)
from em.channels.eastmoney.request import DatacenterRequest, positive_int
from em.channels.eastmoney.source import EastMoneySource
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import StockProfitForecastQuery

_PROFIT_FORECAST_FIELDS = (
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR"),
    Column("research_count", "RATING_ORG_NUM", integer),
    Column("buy_rating_count", "RATING_BUY_NUM", integer),
    Column("add_rating_count", "RATING_ADD_NUM", integer),
    Column("neutral_rating_count", "RATING_NEUTRAL_NUM", integer),
    Column("reduce_rating_count", "RATING_REDUCE_NUM", integer),
    Column("sell_rating_count", "RATING_SALE_NUM", integer),
    Column("year_1", "YEAR1", integer),
    Column("year_mark_1", "YEAR_MARK1", text),
    Column("eps_1", "EPS1", number),
    Column("year_2", "YEAR2", integer),
    Column("year_mark_2", "YEAR_MARK2", text),
    Column("eps_2", "EPS2", number),
    Column("year_3", "YEAR3", integer),
    Column("year_mark_3", "YEAR_MARK3", text),
    Column("eps_3", "EPS3", number),
    Column("year_4", "YEAR4", integer),
    Column("year_mark_4", "YEAR_MARK4", text),
    Column("eps_4", "EPS4", number),
    Column("industry", "INDUSTRY_BOARD"),
)


def stock_profit_forecast_request(
    query: StockProfitForecastQuery,
) -> DatacenterRequest[DataRecord]:
    """按上游报告分页取分析师预测；YEAR_MARKn 保留 A/E 等实际/预测标记。"""
    if query.page is not None:
        positive_int(query.page, "page")
    positive_int(query.size, "size")
    if query.size > 500:
        raise ValueError("size 不能超过数据中心 pageSize 上限 500")
    if query.industry is not None and not isinstance(query.industry, str):
        raise ValueError("industry 必须是字符串或 None")
    filters = (
        f'(INDUSTRY_BOARD="{safe_value(query.industry, "industry")}")'
        if query.industry is not None
        else ""
    )
    return record_request(
        "RPT_WEB_RESPREDICT",
        _PROFIT_FORECAST_FIELDS,
        filter=filters,
        sort=(("RATING_ORG_NUM", -1), ("SECURITY_CODE", 1)),
        page_size=query.size,
        identity_columns=("SECURITY_CODE",),
    ).with_page(query.page or 1)


def fetch_profit_forecast_page(
    client: HttpClient, request: DatacenterRequest[DataRecord]
) -> DataRecordPage:
    """取一个盈利预测数据中心页，保留上游空值与 A/E 年份标记。"""
    chunk = EastMoneySource(client).fetch_report_page(request)
    return DataRecordPage(fields=request.result_fields, total=chunk.total, items=chunk.items)


__all__ = ["fetch_profit_forecast_page", "stock_profit_forecast_request"]
