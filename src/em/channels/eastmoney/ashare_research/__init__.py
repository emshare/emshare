"""个股研报与分析师盈利预测接口。"""

from em.channels.eastmoney.ashare_research.stock_profit_forecast.stock_profit_forecast_em import (
    stock_profit_forecast_request,
)
from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
    StockResearchReportRequest,
    stock_research_report_request,
)

__all__ = [
    "StockResearchReportRequest",
    "stock_profit_forecast_request",
    "stock_research_report_request",
]
