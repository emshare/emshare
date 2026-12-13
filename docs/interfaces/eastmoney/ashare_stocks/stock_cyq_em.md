# 个股筹码分布接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_cyq/stock_cyq_em.py`

## 接口名称

`stock_cyq_em` / `df_stock_cyq_em`：个股筹码分布（由最近 210 根日 K 在本地按上游算法计算，返回最后 90 个交易日）

## 目标地址

- <https://quote.eastmoney.com/concept/sz000001.html>

## 描述

东方财富没有独立的筹码分布端点：本接口先取 `push2his` 最近 210 根日 K（含换手率），再在本地按东财页面算法逐日计算 150 个价格档的筹码分布。算法为“三角分布叠加 + 按换手率衰减”，返回最后 90 个交易日的获利比例、平均成本与 70%/90% 成本区间和集中度。

该实现已与本机保留的上游 JavaScript 原算法在同一 210 根 K 线上逐项比对：90 个交易日的成本区间、集中度完全一致，获利比例差异小于 `1e-15`。`average_cost`、`cost_*` 由上游 `toFixed(2)` 口径保留两位小数。

## 限量 / 参数规则

单次调用返回全部结果，无分页。先取最近 210 根日 K，只输出最后 90 个交易日；K 线不足 90 根时按实际数量返回。`code` 必须是 6 位数字，`market` 未知时按深市处理，`adjust` 只接受 `qfq` / `hfq` / `none`。换手率缺失时按 0 处理，与上游 `hsl || 0` 一致。

## 输入参数 `ChipDistributionQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"000001"` | 证券代码，如 000001 |
| `market` | `str` | 否 | `"sz"` | 市场：sz 深市 / sh 沪市 / bj 北交所 |
| `adjust` | `str` | 否 | `"none"` | 复权：qfq 前复权 / hfq 后复权 / none 不复权 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 证券代码 |
| `name` | `str` | — | 证券简称 |
| `adjust` | `str` | — | 复权方式 qfq / hfq / none |
| `items` | `tuple[ChipDistributionPoint, ...]` | — | 筹码指标，按日期升序，最多 90 条 |

`ChipDistributionPoint` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `date` | `str` | — | 交易日 YYYY-MM-DD |
| `benefit_part` | `float \| None` | — | 获利比例（0–1 小数） |
| `average_cost` | `float \| None` | 元 | 平均成本（50% 筹码成本） |
| `cost_90_low` | `float \| None` | 元 | 90% 筹码成本下界 |
| `cost_90_high` | `float \| None` | 元 | 90% 筹码成本上界 |
| `concentration_90` | `float \| None` | — | 90% 集中度（0–1 小数） |
| `cost_70_low` | `float \| None` | 元 | 70% 筹码成本下界 |
| `cost_70_high` | `float \| None` | 元 | 70% 筹码成本上界 |
| `concentration_70` | `float \| None` | — | 70% 集中度（0–1 小数） |

## DataFrame 列

默认 9 列中文名，顺序为日期、获利比例、平均成本、90% 成本下界/上界、90% 集中度、70% 成本下界/上界、70% 集中度。`获利比例` 与集中度为 0–1 小数（不是百分数），成本为元；空结果保留全部列头。`columns={"average_cost": "平均成本价"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import stock_cyq_em
from em.domain.queries import ChipDistributionQuery

page = stock_cyq_em(ChipDistributionQuery(code="000001", market="sz", adjust="none"))
print(f"total: {len(page.items)}")
for item in page.items[:2]:
    print(item)
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-13。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_cyq_kline.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 90
ChipDistributionPoint(date='2026-07-31', benefit_part=1.0, average_cost=10.95, cost_90_low=10.31, cost_90_high=11.45, concentration_90=0.052598143522373346, cost_70_low=10.58, cost_70_high=11.29, concentration_70=0.032205210027308126)
ChipDistributionPoint(date='2026-08-03', benefit_part=0.9982666299107804, average_cost=10.95, cost_90_low=10.32, cost_90_high=11.47, concentration_90=0.05299316982399274, cost_70_low=10.58, cost_70_high=11.31, concentration_70=0.03327111282753887)
```

## 接口示例（DataFrame）

```python
from em import df_stock_cyq_em
from em.domain.queries import ChipDistributionQuery

df = df_stock_cyq_em(ChipDistributionQuery(code="000001", market="sz", adjust="none"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
           日期      获利比例   平均成本  90%成本下界  90%成本上界    90%集中度  70%成本下界  70%成本上界    70%集中度
0  2026-07-31  1.000000  10.95    10.31    11.45  0.052598    10.58    11.29  0.032205
1  2026-08-03  0.998267  10.95    10.32    11.47  0.052993    10.58    11.31  0.033271
```

> 黄金样本：`tests/fixtures/eastmoney/stock_cyq_kline.json` ｜ 最近人工校验：2026-12-12
