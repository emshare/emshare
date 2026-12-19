# 美股全市场行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_stock_spot/us_stock_spot_em.py`

## 接口名称

`us_stock_spot_em` / `df_us_stock_spot_em`：美股全市场实时行情：全部 140 页自动翻完，代码 f13.f12，价格美元、成交量股

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#us_stocks>

## 描述

东方财富美股全市场实时行情。代码由市场号 `f13` 与 ticker `f12` 组成 `f13.f12`（如 `105.NVDA`），可直接作为 `us_stock_kline_em` 的 secid；应用层按上游每页 100 条自动翻完全部 140 页，并校验每页总数、页长与代码唯一，返回 `DataRecordPage`。`fltt=2` 直接返回价格原值：最新价 `f2`、涨跌额 `f4`、开盘/最高/最低/昨收 `f17/f15/f16/f18`、总市值 `f20` 与成交额 `f6` 为美元；成交量 `f5` 为股（不是手），涨跌幅 `f3`、振幅 `f7`、换手率 `f8` 为百分数，市盈率 `f9` 为倍；上游停牌或缺失的 `"-"` 映射为 `None`。

## 限量 / 参数规则

上游每页 100 条，共 140 页（13924 只）；应用层自动翻完全部页，页总数/页长/总数不一致或跨页 `f13.f12` 代码重复时抛 `IncompleteSnapshotError` 且不返回残缺快照。多市场合并下同一 ticker 可能出现在不同 `f13`，身份键取 `f13.f12` 而非单独 `f12`。`dataset` 仅支持 `all`，非法值显式报错；无数据时返回空页并保留完整 16 列字段定义。列表中价格/成交额按美元、成交量按股；不输出未核实的扩展列。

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

page = us_stock_spot_em(UsStockSpotQuery(dataset="all"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist（72.push2），采集于 2026-12-19；完整 140 页快照全部真实响应（共 13924 只，末页 24 条），fixture 保留逐页请求参数、响应与哈希。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_stock_spot_live.json)。

以下取真实首页前两条，不足两条按实际展示；`total` 是采集时的总数。公开接口按每页 100 条自动翻完全部 140 页并校验 `f13.f12` 代码唯一。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
全部记录（all）
total: 13924
{'sequence': 1, 'name': '长安能源', 'price': 2.54, 'change': -0.04, 'change_pct': -1.55, 'open': 2.755, 'high': 3.09, 'low': 2.5, 'pre_close': 2.58, 'total_market_cap': 1329507.0, 'pe': -0.41, 'volume': 81195.0, 'turnover': 224954.0, 'amplitude': 22.87, 'turnover_rate': 15.87, 'code': '105.ZYN'}
{'sequence': 2, 'name': 'JBDI Holdings Ltd-A', 'price': 2.36, 'change': -0.06, 'change_pct': -2.48, 'open': 2.36, 'high': 2.42, 'low': 2.243, 'pre_close': 2.42, 'total_market_cap': 22454324.0, 'pe': 187.12, 'volume': 21709.0, 'turnover': 50915.0, 'amplitude': 7.33, 'turnover_rate': 0.23, 'code': '105.ZYMX'}
```

## 接口示例（DataFrame）

```python
from em import df_us_stock_spot_em
from em.domain.queries import UsStockSpotQuery

df = df_us_stock_spot_em(UsStockSpotQuery(dataset="all"))
```

## 数据示例（DataFrame）

```text
全部记录（all）
   序号                   名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）     总市值（美元）  市盈率（倍）   成交量（股）   成交额（美元）  振幅（%）  换手率（%） 代码（secid）
0   1                 长安能源     2.54    -0.04   -1.55    2.755     3.09    2.500     2.58   1329507.0   -0.41  81195.0  224954.0  22.87   15.87   105.ZYN
1   2  JBDI Holdings Ltd-A     2.36    -0.06   -2.48    2.360     2.42    2.243     2.42  22454324.0  187.12  21709.0   50915.0   7.33    0.23  105.ZYMX
```

> 黄金样本：`tests/fixtures/eastmoney/us_stock_spot_live.json` ｜ 最近人工校验：2026-12-18
