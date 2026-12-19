# AH 股比价接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_ah_spot/stock_ah_spot_em.py`

## 接口名称

`stock_ah_spot_em` / `df_stock_ah_spot_em`：AH 股比价实时行情：A 股人民币、H 股港元，延迟约 15 分钟；含比价与溢价

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#ah_comparison>

## 描述

东方财富沪深港通 AH 股比价行情接口（上游函数 stock_zh_ah_spot_em，行情约延迟 15 分钟）：以 H 股 `f12` 为主证券，H 股名称 `f14`、最新价 `f2` 按 1000 倍还原为港元、涨跌幅 `f3` 为百分数、涨跌额 `f4` 按 1000 倍还原为港元；A 股代码 `f191`、名称 `f193`、最新价 `f186` 按 100 倍还原为人民币、涨跌幅 `f187` 为百分数；比价 `f189` 与溢价 `f188` 均取源站值并 ÷100。比价与溢价已含源站汇率换算，不能直接用 A/H 原价相除或自行重算；应用层按每页 100 条翻完全部页并校验 H 股代码唯一，返回 `DataRecordPage`。

## 限量 / 参数规则

上游每页 100 条，应用层自动翻页并在总数、页长或代码身份不一致时抛 `IncompleteSnapshotError`，不返回残缺快照。`dataset` 仅支持 `all`。源站说明该清单延迟约 15 分钟，不能当作逐笔实时行情；H 股价格/涨跌额为港元、A 股价格与涨跌额口径为人民币元，A 股上游只提供涨跌幅不提供涨跌额。停牌或无成交的 `"-"` 映射为 `None`。完整集合按上游 f3 数值降序重新编号（空值排后），与源站参考实现排序一致。

## 输入参数 `StockAhSpotQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"all"` | all 全部 AH 股比价 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页并按 f3 降序重编号的记录（空值排后）；每项可用 as_dict() 读取 |

## DataFrame 列

12 列完整中文列，顺序与 `fields` 一致：序号、H股名称、H股代码、最新价-HKD、H股-涨跌幅（%）、H股-涨跌额（HKD）、A股代码、A股名称、最新价-RMB、A股-涨跌幅（%）、比价、溢价（%）。H 股与 A 股名称、代码成对保留；空结果保留全部列头。传 `columns={"premium_pct": "A股溢价率"}` 可按领域字段覆盖列名。

## 字段映射

### all

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `sequence` | `index` | — | 按 f3 降序排序后的序号（1 起） |
| `h_name` | `f14` | — | H 股名称 |
| `h_code` | `f12` | — | H 股代码（5 位） |
| `h_price_hkd` | `f2` | 港元 | H 股最新价（港元） |
| `h_change_pct` | `f3` | % | H 股涨跌幅 |
| `h_change_hkd` | `f4` | 港元 | H 股涨跌额（港元） |
| `a_code` | `f191` | — | A 股代码（6 位） |
| `a_name` | `f193` | — | A 股名称 |
| `a_price_rmb` | `f186` | 元 | A 股最新价（人民币） |
| `a_change_pct` | `f187` | % | A 股涨跌幅 |
| `ratio` | `f189` | — | 源站比价（A/H 换算口径，不用原价直接相除） |
| `premium_pct` | `f188` | % | 源站 A 股溢价率（约 15 分钟延迟） |

## 接口示例（领域模型）

```python
from em import stock_ah_spot_em
from em.domain.queries import StockAhSpotQuery

page = stock_ah_spot_em(StockAhSpotQuery(dataset="all"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist（push2delay 行情主机），采集于 2026-12-13（真实预检响应，3 页 211 对）。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_ah_spot_live.json)。

```text
全部 AH 股比价（ah_spot）
total: 211
{'sequence': 1, 'h_name': '中国东方航空股份', 'h_code': '00670', 'h_price_hkd': 2.515, 'h_change_pct': 6.12, 'h_change_hkd': 0.145, 'a_code': '600115', 'a_name': '中国东航', 'a_price_rmb': 3.58, 'a_change_pct': 4.37, 'ratio': 1.67, 'premium_pct': 66.88}
{'sequence': 2, 'h_name': '中创智领', 'h_code': '00564', 'h_price_hkd': 13.08, 'h_change_pct': 5.65, 'h_change_hkd': 0.7, 'a_code': '601717', 'a_name': '中创智领', 'a_price_rmb': 16.48, 'a_change_pct': 0.0, 'ratio': 1.48, 'premium_pct': 47.71}
```

## 接口示例（DataFrame）

```python
from em import df_stock_ah_spot_em
from em.domain.queries import StockAhSpotQuery

df = df_stock_ah_spot_em(StockAhSpotQuery(dataset="all"))
```

## 数据示例（DataFrame）

```text
全部 AH 股比价（ah_spot）
   序号      H股名称   H股代码  最新价-HKD  H股-涨跌幅（%）  H股-涨跌额（HKD）    A股代码  A股名称  最新价-RMB  A股-涨跌幅（%）    比价  溢价（%）
0   1  中国东方航空股份  00670    2.515       6.12        0.145  600115  中国东航     3.58       4.37  1.67  66.88
1   2      中创智领  00564   13.080       5.65        0.700  601717  中创智领    16.48       0.00  1.48  47.71
```

> 黄金样本：`tests/fixtures/eastmoney/stock_ah_spot_live.json` ｜ 最近人工校验：2026-12-18
