# 个股资金流排行接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py`

## 接口名称

`stock_fund_flow_individual_rank_em` / `df_stock_fund_flow_individual_rank_em`：个股资金流排行；含沪深 A/B 股，支持今日、3日、5日、10日

## 目标地址

- <https://data.eastmoney.com/zjlx/detail.html>

## 描述

东方财富数据中心个股资金流排行接口，按今日、3日、5日或10日周期返回沪深 A/B 股股票的最新价、涨跌幅、主力和分单净流入净额、净占比。自动模式先按代码稳定翻页，收齐后按对应周期主力净额降序重排并重编序号，避免盘中资金流值变化导致跨页重复或漏行；指定 `page` 时只取该页并保留上游周期排序。`total` 是采集时上游的记录总数。

价格依证券市场解释：A 股为元，沪 B 股为美元，深 B 股为港元；涨跌幅与各单净占比保留上游百分数原值，不再缩放。资金金额单位为元，直接保留上游原值；官网字段脚本把 `f62` 映射为主力净额，页面图表标明“单位:元”，并在图表刻度展示为亿（除以 10⁸）。当前样本可核对主力净额等于大单与超大单净额之和；2026-12-10 已复核今日、3日、5日、10日四种周期，各周期使用对应的上游涨跌幅与资金流字段。周期切换时，上游排序字段与字段代码随之变化；本接口将对应周期映射到统一领域字段。

## 限量 / 参数规则

应用页长限制 100；2026-12-11 以每页 100 条完整回放 54 页、5303 条；默认自动翻页，也可指定 page 取单页

## 输入参数 `StockFundFlowRankQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `indicator` | `str` | 否 | `"今日"` | 今日 / 3日 / 5日 / 10日 |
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
| `price` | `float \| None` | 依市场 | 最新价（f2）；A 股元、沪 B 股美元、深 B 股港元 |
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

## DataFrame 列

DataFrame 按领域字段顺序提供完整中文列：序号、代码、名称、最新价、涨跌幅、主力净流入净额、主力净流入净占比、超大单净流入净额、超大单净流入净占比、大单净流入净额、大单净流入净占比、中单净流入净额、中单净流入净占比、小单净流入净额、小单净流入净占比。空结果保留全部列；可通过 `columns` 自定义列名。

## 接口示例（领域模型）

```python
from em import stock_fund_flow_individual_rank_em
from em.domain.queries import StockFundFlowRankQuery

page = stock_fund_flow_individual_rank_em(StockFundFlowRankQuery(indicator="今日", page=1, size=2))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：EastMoney official data endpoint，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/fund_flow_rankings_probe.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 5304
{'sequence': 1, 'code': '301661', 'name': 'N猎奇', 'price': 466.8, 'change_pct': 378.62, 'main_net_inflow': 922855722.0, 'main_net_pct': 28.05, 'xlarge_net_inflow': 985928442.0, 'xlarge_net_pct': 29.96, 'large_net_inflow': -63072720.0, 'large_net_pct': -1.92, 'medium_net_inflow': -754265232.0, 'medium_net_pct': -22.92, 'small_net_inflow': -168590488.0, 'small_net_pct': -5.12}
{'sequence': 2, 'code': '002131', 'name': '利欧股份', 'price': 4.64, 'change_pct': 9.95, 'main_net_inflow': 908072270.0, 'main_net_pct': 44.18, 'xlarge_net_inflow': 945292510.0, 'xlarge_net_pct': 45.99, 'large_net_inflow': -37220240.0, 'large_net_pct': -1.81, 'medium_net_inflow': -362655200.0, 'medium_net_pct': -17.64, 'small_net_inflow': -545417072.0, 'small_net_pct': -26.53}
```

## 接口示例（DataFrame）

```python
from em import df_stock_fund_flow_individual_rank_em
from em.domain.queries import StockFundFlowRankQuery

df = df_stock_fund_flow_individual_rank_em(StockFundFlowRankQuery(indicator="今日", page=1, size=2))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
   序号      代码    名称     最新价     涨跌幅      主力净流入净额  主力净流入净占比     超大单净流入净额  超大单净流入净占比     大单净流入净额  大单净流入净占比      中单净流入净额  中单净流入净占比      小单净流入净额  小单净流入净占比
0   1  301661   N猎奇  466.80  378.62  922855722.0     28.05  985928442.0      29.96 -63072720.0     -1.92 -754265232.0    -22.92 -168590488.0     -5.12
1   2  002131  利欧股份    4.64    9.95  908072270.0     44.18  945292510.0      45.99 -37220240.0     -1.81 -362655200.0    -17.64 -545417072.0    -26.53
```

> 黄金样本：`tests/fixtures/eastmoney/fund_flow_rankings_probe.json` ｜ 最近人工校验：2026-12-11

## 使用限制

2026-12-10 的参数矩阵已覆盖今日、3日、5日、10日四个周期。2026-12-11 09:06（开盘前）经正式公开入口完整回放 54 页、5303 条，验证自动翻页、代码唯一性、总数和序号，证据见 [全量分页样本](../../../../tests/fixtures/eastmoney/fund_flow_rankings_full_validation_2026-12-11.json.gz)；该时段今日资金流值为空，数值映射由 2026-12-10 矩阵样本验证。每页 100 条是应用限制，超过 100 会在请求前报错，上游硬上限未单独测定；盘中排行跨页变化可能触发完整性错误，异常的 `partial` 保留已取部分。
