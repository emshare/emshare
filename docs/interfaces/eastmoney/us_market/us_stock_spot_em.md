# 美股全市场行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_stock_spot/us_stock_spot_em.py`

## 接口名称

`us_stock_spot_em` / `df_us_stock_spot_em`：美股全市场实时行情：全部 140 页自动翻完，代码 f13.f12，价格美元、成交量股

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#us_stocks>

## 描述

东方财富美股全市场实时行情。代码由市场号 `f13` 与 ticker `f12` 组成 `f13.f12`（如 `105.NVDA`），可直接作为 `us_stock_kline_em` 的 secid；应用层按上游每页 100 条自动翻完全部 140 页，并校验每页总数、页长与代码唯一，返回 `DataRecordPage`。`fltt=2` 直接返回价格原值：最新价 `f2`、涨跌额 `f4`、开盘/最高/最低/昨收 `f17/f15/f16/f18`、总市值 `f20` 与成交额 `f6` 为美元；成交量 `f5` 为股（不是手），涨跌幅 `f3`、振幅 `f7`、换手率 `f8` 为百分数，市盈率 `f9` 为倍；上游停牌或缺失的 `"-"` 映射为 `None`。

## 限量 / 参数规则

上游每页 100 条，共 140 页（13909 只）；应用层自动翻完全部页，页总数/页长/总数不一致或跨页代码重复时抛 `IncompleteSnapshotError` 且不返回残缺快照。`dataset` 仅支持 `all`，非法值显式报错；无数据时返回空页并保留完整 16 列字段定义。列表中价格/成交额按美元、成交量按股；不输出未核实的扩展列。

## 输入参数 `UsStockSpotQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"all"` | all 全部美股行情 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

16 列完整中文列：序号、名称、最新价（美元）、涨跌额（美元）、涨跌幅（%）、开盘价（美元）、最高价（美元）、最低价（美元）、昨收价（美元）、总市值（美元）、市盈率（倍）、成交量（股）、成交额（美元）、振幅（%）、换手率（%）、代码（secid）；空结果保留全部列头，传 `columns={"code": "代码"}` 可按领域字段覆盖列名。

## dataset 与条件

| dataset | 条件 |
| --- | --- |
| `all` | 无筛选，全部美股市场 `m:105,m:106,m:107` |

## 字段映射

### all

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `sequence` | `index` | — | 按上游逐页返回顺序编号（1 起） |
| `name` | `f14` | — | 证券名称 |
| `price` | `f2` | 美元 | 最新价 |
| `change` | `f4` | 美元 | 涨跌额 |
| `change_pct` | `f3` | % | 涨跌幅 |
| `open` | `f17` | 美元 | 开盘价 |
| `high` | `f15` | 美元 | 最高价 |
| `low` | `f16` | 美元 | 最低价 |
| `pre_close` | `f18` | 美元 | 昨收价 |
| `total_market_cap` | `f20` | 美元 | 总市值 |
| `pe` | `f9` | 倍 | 市盈率 |
| `volume` | `f5` | 股 | 成交量（股） |
| `turnover` | `f6` | 美元 | 成交额（美元） |
| `amplitude` | `f7` | % | 振幅 |
| `turnover_rate` | `f8` | % | 换手率 |
| `code` | `f13.f12` | — | 代码（市场号.证券代码，如 105.NVDA） |

## 接口示例（领域模型）

```python
from em import us_stock_spot_em
from em.domain.queries import UsStockSpotQuery

query = UsStockSpotQuery(dataset="all")
page = us_stock_spot_em(query)
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist（72.push2），采集于 2026-12-13；完整 140 页快照的首页 100 条与末页 9 条真实响应证据（fixture 保留首末页与哈希，分页总数 13909）。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_stock_spot_live.json)。

以下取真实首页前两条，不足两条按实际展示；`total` 是采集时的总数。公开接口按每页 100 条自动翻完全部 140 页（13909 只）并校验代码唯一；fixture 保留首页 100 条与末页 9 条真实响应及哈希。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 13909
{'sequence': 1, 'name': '长安能源', 'price': 0.28, 'change': -0.024, 'change_pct': -7.89, 'open': 0.3, 'high': 0.3, 'low': 0.269, 'pre_close': 0.304, 'total_market_cap': 1758714.0, 'pe': -0.55, 'volume': 640942.0, 'turnover': 179828.0, 'amplitude': 10.36, 'turnover_rate': 10.44, 'code': '105.ZYN'}
{'sequence': 2, 'name': 'JBDI Holdings Ltd-A', 'price': 2.41, 'change': -0.08, 'change_pct': -3.21, 'open': 2.6, 'high': 2.6, 'low': 2.4, 'pre_close': 2.49, 'total_market_cap': 22930051.0, 'pe': 191.08, 'volume': 15597.0, 'turnover': 38835.0, 'amplitude': 8.03, 'turnover_rate': 0.16, 'code': '105.ZYMX'}
```

## 接口示例（DataFrame）

```python
from em import df_us_stock_spot_em

df = df_us_stock_spot_em(query)
```

## 数据示例（DataFrame）

```text
   序号                   名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）     总市值（美元）  市盈率（倍）    成交量（股）   成交额（美元）  振幅（%）  换手率（%） 代码（secid）
0   1                 长安能源     0.28   -0.024   -7.89      0.3      0.3    0.269    0.304   1758714.0   -0.55  640942.0  179828.0  10.36   10.44   105.ZYN
1   2  JBDI Holdings Ltd-A     2.41   -0.080   -3.21      2.6      2.6    2.400    2.490  22930051.0  191.08   15597.0   38835.0   8.03    0.16  105.ZYMX
```

> 黄金样本：`tests/fixtures/eastmoney/us_stock_spot_live.json` ｜ 最近人工校验：2026-12-18
