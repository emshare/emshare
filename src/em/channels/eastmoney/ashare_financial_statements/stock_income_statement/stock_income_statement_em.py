"""A 股完整利润表（F10 完整科目）：按报告期、年度与单季度取单只股票的全部科目。

目标地址：https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600519#/cwfx/lrb
字段样本：tests/fixtures/eastmoney/f10_statements.json
限量：数据中心单页最多 500 条，自动翻完全部页；单季度对应上游 QC 报表
最近人工校验：2026-12-09
"""

from em.channels.eastmoney.ashare_financial_statements.f10_statement import (
    statement_request,
    validate_statement_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockIncomeStatementQuery

# 溯源锚点：文档引用的完整报表名，实际选择由 f10_statement 按 ORG_TYPE 完成
_REPORTS = (
    "RPT_F10_FINANCE_GINCOME",
    "RPT_F10_FINANCE_BINCOME",
    "RPT_F10_FINANCE_SINCOME",
    "RPT_F10_FINANCE_IINCOME",
    "RPT_F10_FINANCE_GINCOMEQC",
    "RPT_F10_FINANCE_BINCOMEQC",
    "RPT_F10_FINANCE_SINCOMEQC",
    "RPT_F10_FINANCE_IINCOMEQC",
    "RPT_F10_FINANCE_MAINFINADATA",
)


def stock_income_statement_request(
    query: StockIncomeStatementQuery, company_type: str = "general"
) -> DatacenterRequest[DataRecord]:
    """构造单只 A 股的完整利润表请求；``dataset`` 为 report、yearly 或 quarterly。"""
    validate_statement_query(query)
    resolved = query.company_type if query.company_type != "auto" else company_type
    return statement_request(
        "income",
        query.dataset,
        query.code,
        query.market,
        resolved,
        query.start_date,
        query.end_date,
    )


__all__ = ["stock_income_statement_request"]
