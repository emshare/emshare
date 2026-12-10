"""A 股完整现金流量表（F10 完整科目）：按报告期、年度与单季度取单只股票的全部科目。

目标地址：https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600519#/cwfx/xjllb
字段样本：tests/fixtures/eastmoney/f10_statements.json
限量：报告期与年度走数据中心报表，单季度走旧版 F10 接口；单页最多 500 条
最近人工校验：2026-12-09
"""

from em.channels.eastmoney.ashare_financial_statements.f10_statement import (
    statement_request,
    validate_statement_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockCashFlowStatementQuery

# 溯源锚点：文档引用的完整报表名，实际选择由 f10_statement 按 ORG_TYPE 完成
_REPORTS = (
    "RPT_F10_FINANCE_GCASHFLOW",
    "RPT_F10_FINANCE_BCASHFLOW",
    "RPT_F10_FINANCE_SCASHFLOW",
    "RPT_F10_FINANCE_ICASHFLOW",
    "RPT_F10_FINANCE_GCASHFLOWQC",
    "RPT_F10_FINANCE_MAINFINADATA",
)


def stock_cash_flow_statement_request(
    query: StockCashFlowStatementQuery, company_type: str = "general"
) -> DatacenterRequest[DataRecord]:
    """构造单只 A 股的完整现金流量表请求；``dataset`` 为 report、yearly 或 quarterly。"""
    validate_statement_query(query)
    resolved = query.company_type if query.company_type != "auto" else company_type
    return statement_request(
        "cashflow",
        query.dataset,
        query.code,
        query.market,
        resolved,
        query.start_date,
        query.end_date,
    )


__all__ = ["stock_cash_flow_statement_request"]
