# 板块资金流排行接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_boards/board_fund_flow_rank/board_fund_flow_rank_em.py`

## 接口名称

`board_fund_flow_rank_em` / `df_board_fund_flow_rank_em`：行业、概念、地域板块资金流排行；支持今日、5日和10日

## 目标地址

- <https://data.eastmoney.com/bkzj/hy.html>

## 描述

东方财富数据中心板块资金流排行，支持行业、概念和地域板块，以及今日、5日、10日周期。默认自动翻完上游 clist 结果并按上游排序合并；指定 `page` 时只取该页。`total` 是上游记录总数。

资金金额单位为元并保留上游原值，百分比保留上游百分数原值，不做缩放。官网板块资金流脚本标明“单位:元”，图表刻度展示为亿时除以 10⁸。今日响应提供主力净流入最大个股名称和代码；5日、10日未请求这两列时对应领域值为空。真实样例验证了“行业资金流 + 今日”组合，其他类别和周期虽有请求映射，仍需按真实响应分别复核。

## 限量 / 参数规则

应用页长限制 100，真实样本页长 2；默认自动翻页，也可指定 page 取单页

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

> 来源：EastMoney official data endpoint，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/fund_flow_rankings_probe.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 496
{'sequence': 1, 'code': 'BK0420', 'name': '航空机场', 'price': 3938.83, 'change_pct': 1.32, 'main_net_inflow': 30196128.0, 'main_net_pct': 1.14, 'xlarge_net_inflow': 4760128.0, 'xlarge_net_pct': 0.18, 'large_net_inflow': 25436000.0, 'large_net_pct': 0.96, 'medium_net_inflow': 16482496.0, 'medium_net_pct': 0.62, 'small_net_inflow': -46689344.0, 'small_net_pct': -1.76, 'leader_name': '中国东航', 'leader_code': '600115'}
{'sequence': 2, 'code': 'BK0421', 'name': '铁路公路', 'price': 8311.34, 'change_pct': 1.59, 'main_net_inflow': -86316976.0, 'main_net_pct': -2.07, 'xlarge_net_inflow': -50544112.0, 'xlarge_net_pct': -1.21, 'large_net_inflow': -35772864.0, 'large_net_pct': -0.86, 'medium_net_inflow': 3516048.0, 'medium_net_pct': 0.08, 'small_net_inflow': 82788464.0, 'small_net_pct': 1.98, 'leader_name': '京沪高铁', 'leader_code': '601816'}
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
   序号      代码    名称      最新价   涨跌幅     主力净流入净额  主力净流入净占比    超大单净流入净额  超大单净流入净占比     大单净流入净额  大单净流入净占比     中单净流入净额  中单净流入净占比     小单净流入净额  小单净流入净占比 主力净流入最大个股  \
0   1  BK0420  航空机场  3938.83  1.32  30196128.0      1.14   4760128.0       0.18  25436000.0      0.96  16482496.0      0.62 -46689344.0     -1.76      中国东航
1   2  BK0421  铁路公路  8311.34  1.59 -86316976.0     -2.07 -50544112.0      -1.21 -35772864.0     -0.86   3516048.0      0.08  82788464.0      1.98      京沪高铁

  主力净流入最大个股代码
0      600115
1      601816
```

> 黄金样本：`tests/fixtures/eastmoney/fund_flow_rankings_probe.json` ｜ 最近人工校验：2026-12-08

## 使用限制

自动翻页模式收齐全部板块后按所选周期主力净额降序排序并重新编号；显式指定 `page` 时保留该页上游顺序，序号表示分页位置，不能作为全市场名次。当前仅两条的样本不能证明全市场排序；官网脚本将排序字段传为 `fid`，本接口不将 `fid0` 视为排序保证，单页样例只演示该页记录。行业今日首页已有真实响应；其他板块类别和周期及完整分页仍未完成真网验证。
