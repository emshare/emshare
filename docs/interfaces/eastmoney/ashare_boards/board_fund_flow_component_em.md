# 板块成分股资金流接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_boards/board_fund_flow_component/board_fund_flow_component_em.py`

## 接口名称

`board_fund_flow_component_em` / `df_board_fund_flow_component_em`：指定板块的成分股资金流排行；symbol 可传板块代码或精确名称

## 目标地址

- <https://data.eastmoney.com/bkzj/BK1034.html>

## 描述

东方财富板块成分股资金流排行，按板块代码和今日、5日或10日周期返回成分股行情及资金流。`symbol` 可使用板块代码，例如 `BK1034`，或精确名称，例如“其他电源设备Ⅱ”（对应 `BK1034`）；名称先解析为板块代码后查询。自动模式先按代码稳定翻页，收齐后按所选周期主力净额降序重排并重编序号；指定 `page` 时只取该页并保留上游排序。上游 `diff` 实测为按序号键组织的对象，解析器按原响应顺序读取。

价格依证券市场解释：A 股为元，沪 B 股为美元，深 B 股为港元；涨跌幅和净占比保留上游百分数原值，不缩放。资金金额单位为元并保留上游原值；官网板块资金流脚本标明“单位:元”，图表刻度展示为亿时除以 10⁸。样本中主力净额等于大单和超大单净额之和；2026-12-10 已复核今日、5日、10日三个周期，BK1034 均返回 36 条成分股。

## 限量 / 参数规则

应用页长限制 100；2026-12-11 完整回放今日 4 页，并以每页 100 条取全 5日/10日；默认自动翻页，也可指定 page 取单页

## 输入参数 `BoardFundFlowComponentQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `symbol` | `str` | 否 | `"BK1034"` | 板块代码（如 BK1034）或精确名称（如 其他电源设备Ⅱ） |
| `indicator` | `str` | 否 | `"今日"` | 今日 / 5日 / 10日 |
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
from em import board_fund_flow_component_em
from em.domain.queries import BoardFundFlowComponentQuery

page = board_fund_flow_component_em(
    BoardFundFlowComponentQuery(symbol="BK1034", indicator="今日", page=1, size=2)
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：EastMoney official data endpoint，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/fund_flow_rankings_probe.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 36
{'sequence': 1, 'code': '601727', 'name': '上海电气', 'price': 6.36, 'change_pct': 5.47, 'main_net_inflow': 179703863.0, 'main_net_pct': 28.67, 'xlarge_net_inflow': 191497470.0, 'xlarge_net_pct': 30.55, 'large_net_inflow': -11793607.0, 'large_net_pct': -1.88, 'medium_net_inflow': -72587865.0, 'medium_net_pct': -11.58, 'small_net_inflow': -107177691.0, 'small_net_pct': -17.1}
{'sequence': 2, 'code': '002851', 'name': '麦格米特', 'price': 65.59, 'change_pct': 1.61, 'main_net_inflow': 27616360.0, 'main_net_pct': 2.74, 'xlarge_net_inflow': 6855716.0, 'xlarge_net_pct': 0.68, 'large_net_inflow': 20760644.0, 'large_net_pct': 2.06, 'medium_net_inflow': 522384.0, 'medium_net_pct': 0.05, 'small_net_inflow': -28138736.0, 'small_net_pct': -2.79}
```

## 接口示例（DataFrame）

```python
from em import df_board_fund_flow_component_em
from em.domain.queries import BoardFundFlowComponentQuery

df = df_board_fund_flow_component_em(
    BoardFundFlowComponentQuery(symbol="BK1034", indicator="今日", page=1, size=2)
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
   序号      代码    名称    最新价   涨跌幅      主力净流入净额  主力净流入净占比     超大单净流入净额  超大单净流入净占比     大单净流入净额  大单净流入净占比     中单净流入净额  中单净流入净占比      小单净流入净额  小单净流入净占比
0   1  601727  上海电气   6.36  5.47  179703863.0     28.67  191497470.0      30.55 -11793607.0     -1.88 -72587865.0    -11.58 -107177691.0    -17.10
1   2  002851  麦格米特  65.59  1.61   27616360.0      2.74    6855716.0       0.68  20760644.0      2.06    522384.0      0.05  -28138736.0     -2.79
```

> 黄金样本：`tests/fixtures/eastmoney/fund_flow_rankings_probe.json` ｜ 最近人工校验：2026-12-11

## 使用限制

三个周期已由 2026-12-10 参数矩阵覆盖。2026-12-11 09:07（开盘前）以每页 10 条完整回放今日 4 页、36 条，并以每页 100 条取全 5日、10日各 36 条，证据见 [全量分页样本](../../../../tests/fixtures/eastmoney/fund_flow_rankings_full_validation_2026-12-11.json.gz)；分页、代码唯一性和序号均已校验。今日资金流在该时段为空，数值映射由矩阵样本验证；5日、10日样本中主力净额等于大单与超大单净额之和。每页 100 条是应用限制，超过 100 会在请求前报错，上游硬上限未单独测定；盘中跨页变化可能触发完整性错误，异常的 `partial` 保留已取部分。
