# AB 股比价接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_ab_comparison/stock_ab_comparison_em.py`

## 接口名称

`stock_ab_comparison_em` / `df_stock_ab_comparison_em`：AB 股比价：全部 AB 股成对行情；A 股人民币、B 股沪市美元/深市港元，比价取源站值

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#ab_comparison>

## 描述

东方财富行情中心 AB 股比价接口（上游函数 stock_zh_ab_comparison_em）：以 A 股为主证券 `f12` 返回全部 AB 股成对行情。A 股价格 `f2`、涨跌幅 `f3`、涨跌额 `f4` 均按 100 倍还原，A 股价格与涨跌额单位为人民币元；B 股代码 `f201`、名称 `f203`，B 股价格 `f196` 按市场缩放（深 B 200/201 开头按 100 倍还原为港元，沪 B 900 开头按 1000 倍还原为美元），B 股涨跌幅 `f197` 为百分数；比价 `f199` 取源站值（÷100），已含汇率换算，不能直接用两边原价相除。上游参考实现把 `f2` 与 `f196` 的 A/B 标签互换且对沪 B 未按 1000 倍处理；本接口按主证券归属与真实样本核对后修正。应用层按每页 100 条翻完全部页并校验 `f12` 主代码唯一，返回 `DataRecordPage`。

## 限量 / 参数规则

上游每页 100 条；应用层自动翻页并在总数、页长或代码身份不一致时抛 `IncompleteSnapshotError`，不返回残缺快照。`dataset` 仅支持 `all`（全部 AB 股比价）。B 股币种随代码前缀区分：200/201 开头为港元，900 开头为美元；停牌或无成交时上游返回 `"-"`，映射为 `None`。完整集合按上游 f3 数值降序重新编号（空值排后），与源站参考实现排序一致。

## 输入参数 `StockAbComparisonQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"all"` | all 全部 AB 股比价 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页并按 f3 降序重编号的记录（空值排后）；每项可用 as_dict() 读取 |

## DataFrame 列

11 列完整中文列，顺序与 `fields` 一致：序号、B股代码、B股名称、最新价B、涨跌幅B（%）、A股代码、A股名称、最新价A（元）、涨跌幅A（%）、涨跌额A（元）、比价。B 股最新价列未加单一币种后缀，因同一张表内沪 B 为美元、深 B 为港元；空结果保留全部列头。传 `columns={"ratio": "AB比价"}` 可按领域字段覆盖列名。

## 字段映射

### all

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `sequence` | `index` | — | 按 f3 降序排序后的序号（1 起） |
| `b_code` | `f201` | — | B 股代码（沪 B 900xxx / 深 B 200xxx、201xxx） |
| `b_name` | `f203` | — | B 股名称 |
| `b_price` | `f196` | 依市场 | B 股最新价（深 B 200/201xxx 港元，沪 B 900xxx 美元） |
| `b_change_pct` | `f197` | % | B 股涨跌幅 |
| `a_code` | `f12` | — | A 股代码 |
| `a_name` | `f14` | — | A 股名称 |
| `a_price` | `f2` | 元 | A 股最新价（人民币） |
| `a_change_pct` | `f3` | % | A 股涨跌幅 |
| `a_change` | `f4` | 元 | A 股涨跌额（人民币） |
| `ratio` | `f199` | — | 源站比价（已含汇率换算；不能用两边原价直接相除） |

## 接口示例（领域模型）

```python
from em import stock_ab_comparison_em
from em.domain.queries import StockAbComparisonQuery

page = stock_ab_comparison_em(StockAbComparisonQuery(dataset="all"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist，采集于 2026-12-13（真实预检响应，1 页 71 对）。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_ab_comparison_live.json)。

```text
全部 AB 股比价（ab_comparison）
total: 71
{'sequence': 1, 'b_code': '900915', 'b_name': 'ST中路B', 'b_price': 0.195, 'b_change_pct': 6.56, 'a_code': '600818', 'a_name': 'ST中路', 'a_price': 6.89, 'a_change_pct': 10.06, 'a_change': 0.63, 'ratio': 5.29}
{'sequence': 2, 'b_code': '200521', 'b_name': '虹美菱B', 'b_price': 2.79, 'b_change_pct': 1.09, 'a_code': '000521', 'a_name': '长虹美菱', 'a_price': 7.0, 'a_change_pct': 10.06, 'a_change': 0.64, 'ratio': 2.94}
```

## 接口示例（DataFrame）

```python
from em import df_stock_ab_comparison_em
from em.domain.queries import StockAbComparisonQuery

df = df_stock_ab_comparison_em(StockAbComparisonQuery(dataset="all"))
```

## 数据示例（DataFrame）

```text
全部 AB 股比价（ab_comparison）
   序号    B股代码   B股名称   最新价B  涨跌幅B（%）    A股代码  A股名称  最新价A（元）  涨跌幅A（%）  涨跌额A（元）    比价
0   1  900915  ST中路B  0.195     6.56  600818  ST中路     6.89    10.06     0.63  5.29
1   2  200521   虹美菱B  2.790     1.09  000521  长虹美菱     7.00    10.06     0.64  2.94
```

> 黄金样本：`tests/fixtures/eastmoney/stock_ab_comparison_live.json` ｜ 最近人工校验：2026-12-18
