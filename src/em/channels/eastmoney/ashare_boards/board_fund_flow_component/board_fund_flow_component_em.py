"""板块成分股资金流业务字段与来源。

目标地址：https://data.eastmoney.com/bkzj/BK1034.html
字段样本：tests/fixtures/eastmoney/fund_flow_rankings_probe.json
限量：应用页长限制 100；2026-12-11 完整回放今日 4 页，并以每页 100 条取全 5日/10日；默认自动翻页，也可指定 page 取单页
最近人工校验：2026-12-11
"""

from em.channels.eastmoney.fund_flow_rankings import (
    board_fund_flow_component_request,
)

__all__ = ["board_fund_flow_component_request"]
