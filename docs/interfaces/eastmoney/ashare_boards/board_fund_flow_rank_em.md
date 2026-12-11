# 板块资金流排行接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_boards/board_fund_flow_rank/board_fund_flow_rank_em.py`

## 接口名称

`board_fund_flow_rank_em` / `df_board_fund_flow_rank_em`：行业、概念、地域板块资金流排行；支持今日、5日和10日

## 目标地址

- <https://data.eastmoney.com/bkzj/hy.html>

## 描述

东方财富数据中心板块资金流排行，支持行业、概念和地域板块，以及今日、5日、10日周期。自动模式先按代码稳定翻页，收齐后按所选周期主力净额降序重排并重编序号；指定 `page` 时只取该页并保留上游排序。`total` 是上游记录总数。

资金金额单位为元并保留上游原值，百分比保留上游百分数原值，不做缩放。官网板块资金流脚本标明“单位:元”，图表刻度展示为亿时除以 10⁸。今日、5日、10日响应均提供对应周期的领涨个股名称和代码。2026-12-10 已用真实响应复核行业、概念、地域三类板块与三个周期的全部 9 种组合：行业 496 条、概念 567 条、地域 31 条；领涨个股字段均有值，主力净额等于大单与超大单净额之和。

## 限量 / 参数规则

应用页长限制 100；2026-12-10 以每页 100 条完整回放行业今日 5 页、496 条；默认自动翻页，也可指定 page 取单页

## 输入参数 `BoardFundFlowRankQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `indicator` | `str` | 否 | `"今日"` | 今日 / 5日 / 10日 |
| `sector_type` | `str` | 否 | `"行业资金流"` | 行业资金流 / 概念资金流 / 地域资金流 |
| `page` | `int \| None` | 否 | `None` | 留空自动翻完；指定正整数时只取一页 |
| `size` | `int` | 否 | `100` | 每页条数，应用上限 100 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前结果的领域字段顺序 |
| `total` | `int` | — | 上游查询的总记录数 |
| `items` | `tuple[DataRecord, ...]` | — | page 留空时自动翻页取得完整结果；指定 page 时仅取该页。记录保留上游顺序，可用 as_dict() 读取 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `sequence` | `int` | — | 按上游排序的查询结果全局序号 |
| `code` | `str \| None` | — | 证券或板块代码（f12） |
| `name` | `str \| None` | — | 证券或板块名称（f14） |
| `price` | `float \| None` | 点 | 板块指数最新点位（f2） |
| `change_pct` | `float \| None` | % | 所选周期涨跌幅；上游原值为百分数 |
| `main_net_inflow` | `float \| None` | 元 | 所选周期主力净流入金额（今日 f62 / 5日 f164 / 10日 f174） |
| `main_net_pct` | `float \| None` | % | 主力净流入净占比；不缩放 |
| `xlarge_net_inflow` | `float \| None` | 元 | 超大单净流入金额 |
| `xlarge_net_pct` | `float \| None` | % | 超大单净流入净占比；不缩放 |
| `large_net_inflow` | `float \| None` | 元 | 大单净流入金额 |
| `large_net_pct` | `float \| None` | % | 大单净流入净占比；不缩放 |
| `medium_net_inflow` | `float \| None` | 元 | 中单净流入金额 |
| `medium_net_pct` | `float \| None` | % | 中单净流入净占比；不缩放 |
| `small_net_inflow` | `float \| None` | 元 | 小单净流入金额 |
| `small_net_pct` | `float \| None` | % | 小单净流入净占比；不缩放 |
| `leader_name` | `str \| None` | — | 所选周期主力净流入最大个股（今日 f204 / 5日 f257 / 10日 f260） |
| `leader_code` | `str \| None` | — | 所选周期主力净流入最大个股代码（今日 f205 / 5日 f258 / 10日 f261） |

## DataFrame 列

DataFrame 按领域字段顺序提供完整中文列：序号、代码、名称、最新价、涨跌幅、主力净流入净额、主力净流入净占比、超大单净流入净额、超大单净流入净占比、大单净流入净额、大单净流入净占比、中单净流入净额、中单净流入净占比、小单净流入净额、小单净流入净占比、主力净流入最大个股、主力净流入最大个股代码。空结果保留全部列；可通过 `columns` 自定义列名。

## 接口示例（领域模型）

```python
from em import board_fund_flow_rank_em
from em.domain.queries import BoardFundFlowRankQuery

page = board_fund_flow_rank_em(
    BoardFundFlowRankQuery(indicator="今日", sector_type="行业资金流", page=1, size=2)
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：EastMoney push2 / push2his，采集于 2026-12-10。[原始请求与响应](../../../../tests/fixtures/eastmoney/fund_flow_rankings_matrix_2026-12-10.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 496
{'sequence': 1, 'code': 'BK1453', 'name': '彩电', 'price': 4516.02, 'change_pct': 1.35, 'main_net_inflow': 1944499392.0, 'main_net_pct': 27.97, 'xlarge_net_inflow': 2252402000.0, 'xlarge_net_pct': 32.4, 'large_net_inflow': -307902608.0, 'large_net_pct': -4.43, 'medium_net_inflow': -1036154976.0, 'medium_net_pct': -14.9, 'small_net_inflow': -908347760.0, 'small_net_pct': -13.06, 'leader_name': '四川长虹', 'leader_code': '600839'}
{'sequence': 2, 'code': 'BK1241', 'name': '黑色家电', 'price': 4416.13, 'change_pct': 1.22, 'main_net_inflow': 1943755504.0, 'main_net_pct': 26.66, 'xlarge_net_inflow': 2248813776.0, 'xlarge_net_pct': 30.84, 'large_net_inflow': -305058272.0, 'large_net_pct': -4.18, 'medium_net_inflow': -1033312192.0, 'medium_net_pct': -14.17, 'small_net_inflow': -910446656.0, 'small_net_pct': -12.49, 'leader_name': '四川长虹', 'leader_code': '600839'}
```

## 接口示例（DataFrame）

```python
from em import df_board_fund_flow_rank_em
from em.domain.queries import BoardFundFlowRankQuery

df = df_board_fund_flow_rank_em(
    BoardFundFlowRankQuery(indicator="今日", sector_type="行业资金流", page=1, size=2)
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
   序号      代码    名称      最新价   涨跌幅       主力净流入净额  主力净流入净占比      超大单净流入净额  超大单净流入净占比      大单净流入净额  大单净流入净占比       中单净流入净额  中单净流入净占比      小单净流入净额  小单净流入净占比  \
0   1  BK1453    彩电  4516.02  1.35  1.944499e+09     27.97  2.252402e+09      32.40 -307902608.0     -4.43 -1.036155e+09    -14.90 -908347760.0    -13.06
1   2  BK1241  黑色家电  4416.13  1.22  1.943756e+09     26.66  2.248814e+09      30.84 -305058272.0     -4.18 -1.033312e+09    -14.17 -910446656.0    -12.49

  主力净流入最大个股 主力净流入最大个股代码
0      四川长虹      600839
1      四川长虹      600839
```

> 黄金样本：`tests/fixtures/eastmoney/fund_flow_rankings_matrix_2026-12-10.json` ｜ 最近人工校验：2026-12-10

## 使用限制

自动翻页模式收齐全部板块后按所选周期主力净额降序排序并重新编号；显式指定 `page` 时保留该页上游顺序，序号表示分页位置。2026-12-10 已用上游 `fid` 排序响应复核行业、概念、地域三类板块与今日、5日、10日三个周期的全部 9 种组合，并完整回放行业今日 5 页、496 条记录；自动模式序号为全量名次，单页模式序号不能作为全市场名次。
