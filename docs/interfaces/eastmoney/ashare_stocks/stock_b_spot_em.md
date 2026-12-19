# B 股实时行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_b_spot/stock_b_spot_em.py`

## 接口名称

`stock_b_spot_em` / `df_stock_b_spot_em`：B 股实时行情：沪 B 美元/深 B 港元，成交量手、成交额本地币种；停牌无成交为空

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#hs_b_board>

## 描述

东方财富沪深 B 股实时行情接口（上游函数 stock_zh_b_spot_em，板块范围 `m:0 t:7,m:1 t:3`）：上游使用 `fltt=2` 直接返回价格原值，不需要再做 `fltt=1` 缩放。沪 B 900xxx 以美元计价，深 B 200/201xxx 以港元计价；最新价 `f2`、涨跌额 `f4`、成交额 `f6`、总市值 `f20`、流通市值 `f21` 与各自市场使用同一币种（不是人民币），成交量 `f5` 单位为手（1 手 = 100 股）。停牌或无成交时上游返回 `"-"`，映射为 `None`。应用层按每页 100 条翻完全部页并校验 `f12` 代码唯一，返回 `DataRecordPage`。

## 限量 / 参数规则

上游每页 100 条，应用层自动翻页并在总数、页长或代码身份不一致时抛 `IncompleteSnapshotError`，不返回残缺快照。`dataset` 仅支持 `all`（全部沪深 B 股）。币种由代码前缀决定：900 开头为沪 B（美元），200/201 开头为深 B（港元）；成交额与市值列字段说明不写人民币。停牌或无成交字段的 `"-"` 不得填 0，映射为 `None`；完整集合按上游 f3 数值降序重新编号（空值排后），与源站参考实现排序一致。

## 输入参数 `StockBSpotQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"all"` | all 全部沪深 B 股 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页并按 f3 降序重编号的记录（空值排后）；每项可用 as_dict() 读取 |

## DataFrame 列

23 列完整中文列，顺序与 `fields` 一致：序号、代码、名称、最新价、涨跌幅（%）、涨跌额、成交量（手）、成交额、振幅（%）、最高、最低、今开、昨收、量比、换手率（%）、市盈率-动态、市净率、总市值、流通市值、涨速（%）、5分钟涨跌（%）、60日涨跌幅（%）、年初至今涨跌幅（%）。价格类列按代码前缀区分沪 B 美元或深 B 港元；空结果保留全部列头。传 `columns={"price": "最新价（B股币种）"}` 可按领域字段覆盖列名。

## 字段映射

### all

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `sequence` | `index` | — | 按 f3 降序排序后的序号（1 起） |
| `code` | `f12` | — | B 股代码（900/200/201 开头） |
| `name` | `f14` | — | 证券简称 |
| `price` | `f2` | 依市场 | 最新价（沪 B 900xxx 美元 / 深 B 200、201xxx 港元） |
| `change_pct` | `f3` | % | 涨跌幅 |
| `change` | `f4` | 依市场 | 涨跌额（与最新价同币种） |
| `volume` | `f5` | 手 | 成交量（1 手 = 100 股） |
| `turnover` | `f6` | 依市场 | 成交额（沪 B 美元 / 深 B 港元） |
| `amplitude` | `f7` | % | 振幅 |
| `high` | `f15` | 依市场 | 最高价（与最新价同币种） |
| `low` | `f16` | 依市场 | 最低价（与最新价同币种） |
| `open` | `f17` | 依市场 | 今开（与最新价同币种） |
| `pre_close` | `f18` | 依市场 | 昨收（与最新价同币种） |
| `volume_ratio` | `f10` | 倍 | 量比 |
| `turnover_rate` | `f8` | % | 换手率 |
| `pe_dynamic` | `f9` | 倍 | 市盈率-动态 |
| `pb` | `f23` | 倍 | 市净率 |
| `total_market_cap` | `f20` | 依市场 | 总市值（沪 B 美元 / 深 B 港元） |
| `float_market_cap` | `f21` | 依市场 | 流通市值（沪 B 美元 / 深 B 港元） |
| `change_speed` | `f22` | % | 涨速 |
| `change_5m` | `f11` | % | 5 分钟涨跌幅 |
| `change_60d` | `f24` | % | 60 日涨跌幅 |
| `change_ytd` | `f25` | % | 年初至今涨跌幅 |

## 接口示例（领域模型）

```python
from em import stock_b_spot_em
from em.domain.queries import StockBSpotQuery

page = stock_b_spot_em(StockBSpotQuery(dataset="all"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist（28.push2 行情主机），采集于 2026-12-13（真实预检响应，2 页 114 只）。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_b_spot_live.json)。

```text
全部沪深 B 股行情（b_spot）
total: 114
{'sequence': 1, 'code': '900915', 'name': 'ST中路B', 'price': 0.195, 'change_pct': 6.56, 'change': 0.012, 'volume': 2999.0, 'turnover': 55834.0, 'amplitude': 10.38, 'high': 0.195, 'low': 0.176, 'open': 0.176, 'pre_close': 0.183, 'volume_ratio': 2.39, 'turnover_rate': 0.36, 'pe_dynamic': -17.88, 'pb': 0.85, 'total_market_cap': 62682342.0, 'float_market_cap': 16280550.0, 'change_speed': 0.0, 'change_5m': 3.17, 'change_60d': -25.29, 'change_ytd': -52.55}
{'sequence': 2, 'code': '200625', 'name': '长  安Ｂ', 'price': 3.01, 'change_pct': 4.51, 'change': 0.13, 'volume': 62527.0, 'turnover': 18624514.71, 'amplitude': 7.29, 'high': 3.05, 'low': 2.84, 'open': 2.87, 'pre_close': 2.88, 'volume_ratio': 3.7, 'turnover_rate': 0.38, 'pe_dynamic': 324.08, 'pb': 0.34, 'total_market_cap': 29837845699.0, 'float_market_cap': 4941260479.0, 'change_speed': 0.0, 'change_5m': 0.0, 'change_60d': -8.51, 'change_ytd': -27.12}
```

## 接口示例（DataFrame）

```python
from em import df_stock_b_spot_em
from em.domain.queries import StockBSpotQuery

df = df_stock_b_spot_em(StockBSpotQuery(dataset="all"))
```

## 数据示例（DataFrame）

```text
全部沪深 B 股行情（b_spot）
   序号      代码     名称    最新价  涨跌幅（%）    涨跌额   成交量（手）          成交额  振幅（%）     最高     最低     今开     昨收    量比  换手率（%）  市盈率-动态   市净率           总市值          流通市值  涨速（%）  5分钟涨跌（%）  60日涨跌幅（%）  年初至今涨跌幅（%）
0   1  900915  ST中路B  0.195    6.56  0.012   2999.0     55834.00  10.38  0.195  0.176  0.176  0.183  2.39    0.36  -17.88  0.85  6.268234e+07  1.628055e+07    0.0      3.17     -25.29      -52.55
1   2  200625  长  安Ｂ  3.010    4.51  0.130  62527.0  18624514.71   7.29  3.050  2.840  2.870  2.880  3.70    0.38  324.08  0.34  2.983785e+10  4.941260e+09    0.0      0.00      -8.51      -27.12
```

> 黄金样本：`tests/fixtures/eastmoney/stock_b_spot_live.json` ｜ 最近人工校验：2026-12-18
