"""板块资金流排行业务字段与来源。

目标地址：https://data.eastmoney.com/bkzj/hy.html
字段样本：tests/fixtures/eastmoney/fund_flow_rankings_matrix_2026-12-10.json
限量：应用页长限制 100；2026-12-10 以每页 100 条完整回放行业今日 5 页、496 条；默认自动翻页，也可指定 page 取单页
最近人工校验：2026-12-10
"""

from em.channels.eastmoney.fund_flow_rankings import (
    board_fund_flow_rank_request,
)

__all__ = ["board_fund_flow_rank_request"]
