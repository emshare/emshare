# 两网及退市行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_a_stop/stock_a_stop_em.py`

## 接口名称

`stock_a_stop_em` / `df_stock_a_stop_em`：两网及退市当前板块行情：非全部历史退市名录，价格与成交额人民币、成交量手

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#staq_net_board>

## 描述

东方财富两网及退市行情接口（上游函数 stock_zh_a_stop_em，板块范围 `m:0 s:3`）：返回当前两网及退市股票集合的行情快照，不是全部历史退市公司名录，也不代表该接口支持历史行情或历史 K 线。上游使用 `fltt=2` 直接返回原值：最新价 `f2`、涨跌额 `f4`、成交额 `f6` 为人民币元，成交量 `f5` 单位为手（1 手 = 100 股），涨跌幅 `f3`、振幅 `f7`、换手率 `f8`、涨速 `f22`、60 日涨跌幅 `f24`、年初至今涨跌幅 `f25` 为百分数；停牌或无成交时上游返回 `"-"`，映射为 `None`。应用层按每页 100 条翻完全部页并校验 `f12` 代码唯一，返回 `DataRecordPage`。

## 限量 / 参数规则

上游每页 100 条，应用层自动翻页并在总数、页长或代码身份不一致时抛 `IncompleteSnapshotError`，不返回残缺快照。`dataset` 仅支持 `all`。该板块代码主要为 400/404/420 等两网及退市证券；停牌或无成交的 `"-"` 不得填 0，映射为 `None`。完整集合按上游 f3 数值降序重新编号（空值排后），与源站参考实现排序一致。

## 输入参数 `StockAStopQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"all"` | all 两网及退市当前板块 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页并按 f3 降序重编号的记录（空值排后）；每项可用 as_dict() 读取 |

## DataFrame 列

17 列完整中文列，顺序与 `fields` 一致：序号、代码、名称、最新价、涨跌幅（%）、涨跌额、成交量（手）、成交额、振幅（%）、最高、最低、今开、昨收、量比、换手率（%）、市盈率-动态、市净率。价格与金额为人民币元、成交量为手；空结果保留全部列头。传 `columns={"turnover": "成交额（元）"}` 可按领域字段覆盖列名。

## 字段映射

### all

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `sequence` | `index` | — | 按 f3 降序排序后的序号（1 起） |
| `code` | `f12` | — | 证券代码（两网及退市当前板块） |
| `name` | `f14` | — | 证券简称 |
| `price` | `f2` | 元 | 最新价（人民币） |
| `change_pct` | `f3` | % | 涨跌幅 |
| `change` | `f4` | 元 | 涨跌额（人民币） |
| `volume` | `f5` | 手 | 成交量（1 手 = 100 股） |
| `turnover` | `f6` | 元 | 成交额（人民币） |
| `amplitude` | `f7` | % | 振幅 |
| `high` | `f15` | 元 | 最高价（人民币） |
| `low` | `f16` | 元 | 最低价（人民币） |
| `open` | `f17` | 元 | 今开（人民币） |
| `pre_close` | `f18` | 元 | 昨收（人民币） |
| `volume_ratio` | `f10` | 倍 | 量比 |
| `turnover_rate` | `f8` | % | 换手率 |
| `pe_dynamic` | `f9` | 倍 | 市盈率-动态 |
| `pb` | `f23` | 倍 | 市净率 |

## 接口示例（领域模型）

```python
from em import stock_a_stop_em
from em.domain.queries import StockAStopQuery

page = stock_a_stop_em(StockAStopQuery(dataset="all"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist（40.push2 行情主机），采集于 2026-12-13（真实预检响应，4 页 309 只）。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_a_stop_live.json)。

```text
两网及退市当前板块行情（a_stop）
total: 309
{'sequence': 1, 'code': '400134', 'name': '金刚5', 'price': 4.2, 'change_pct': 153.01, 'change': 2.54, 'volume': 20601.0, 'turnover': 8652420.0, 'amplitude': 0.0, 'high': 4.2, 'low': 4.2, 'open': 4.2, 'pre_close': 1.66, 'volume_ratio': 2.4, 'turnover_rate': 0.33, 'pe_dynamic': 68.03, 'pb': 3.83}
{'sequence': 2, 'code': '400195', 'name': '泰禾3', 'price': 0.05, 'change_pct': 25.0, 'change': 0.01, 'volume': 30737.0, 'turnover': 153685.0, 'amplitude': 0.0, 'high': 0.05, 'low': 0.05, 'open': 0.05, 'pre_close': 0.04, 'volume_ratio': 0.68, 'turnover_rate': 0.12, 'pe_dynamic': -0.04, 'pb': 0.0}
```

## 接口示例（DataFrame）

```python
from em import df_stock_a_stop_em
from em.domain.queries import StockAStopQuery

df = df_stock_a_stop_em(StockAStopQuery(dataset="all"))
```

## 数据示例（DataFrame）

```text
两网及退市当前板块行情（a_stop）
   序号      代码   名称   最新价  涨跌幅（%）   涨跌额   成交量（手）        成交额  振幅（%）    最高    最低    今开    昨收    量比  换手率（%）  市盈率-动态   市净率
0   1  400134  金刚5  4.20  153.01  2.54  20601.0  8652420.0    0.0  4.20  4.20  4.20  1.66  2.40    0.33   68.03  3.83
1   2  400195  泰禾3  0.05   25.00  0.01  30737.0   153685.0    0.0  0.05  0.05  0.05  0.04  0.68    0.12   -0.04  0.00
```

> 黄金样本：`tests/fixtures/eastmoney/stock_a_stop_live.json` ｜ 最近人工校验：2026-12-18
