# 美股粉单市场行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_pink_spot/us_pink_spot_em.py`

## 接口名称

`us_pink_spot_em` / `df_us_pink_spot_em`：美股粉单市场行情：10 页自动翻完，fltt=1 下价格÷1000、涨跌幅÷100 还原，代码 f13.f12

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#us_pink>

## 描述

东方财富美股粉单市场行情。应用层按上游每页 100 条自动翻完全部 10 页（实测 981 只），校验每页总数、页长与代码唯一，返回 `DataRecordPage`；代码为 `f13.f12`（实测 `f13=153`，如 `153.PITWF`）。该接口固定使用 `fltt=1`：最新价 `f2`、涨跌额 `f4`、开盘/最高/最低/昨收 `f17/f15/f16/f18` 均按上游放大值 ÷1000 还原为美元，涨跌幅 `f3` 按 ÷100 还原为百分数；总市值 `f20` 与市盈率 `f9` 直接读取原值，粉单大量 0/空值保留原样、不臆造填充。特殊特征券（Warrants/Rights）等名称和代码原样保留。

## 限量 / 参数规则

上游每页 100 条，共 10 页；应用层自动翻完全部页，页数/总数/代码身份不一致时抛 `IncompleteSnapshotError`，不返回残缺快照。`dataset` 仅支持 `all`，非法值显式报错；空数据返回空页并保留 12 列字段定义。粉单 `fltt=1` 缩放与 A 股/港股的 `10**f1` 口径不同，本实现按预检样本核实为固定 ÷1000（价格类）与 ÷100（涨跌幅），不输出成交量/成交额等未核实列。

## 输入参数 `UsPinkSpotQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"all"` | all 全部粉单市场行情 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

12 列完整中文列：序号、名称、最新价（美元）、涨跌额（美元）、涨跌幅（%）、开盘价（美元）、最高价（美元）、最低价（美元）、昨收价（美元）、总市值（美元）、市盈率（倍）、代码（secid）；空结果保留全部列头，传 `columns={"code": "代码"}` 可按领域字段覆盖列名。

## dataset 与条件

| dataset | 条件 |
| --- | --- |
| `all` | 无筛选，粉单市场 `m:153`，fltt=1 固定缩放 |

## 字段映射

### all

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `sequence` | `index` | — | 按上游逐页返回顺序编号（1 起） |
| `name` | `f14` | — | 证券名称 |
| `price` | `f2÷1000` | 美元 | 最新价（fltt=1 原值 ÷1000 还原） |
| `change` | `f4÷1000` | 美元 | 涨跌额（fltt=1 原值 ÷1000 还原） |
| `change_pct` | `f3÷100` | % | 涨跌幅（fltt=1 原值 ÷100 还原） |
| `open` | `f17÷1000` | 美元 | 开盘价（fltt=1 原值 ÷1000 还原） |
| `high` | `f15÷1000` | 美元 | 最高价（fltt=1 原值 ÷1000 还原） |
| `low` | `f16÷1000` | 美元 | 最低价（fltt=1 原值 ÷1000 还原） |
| `pre_close` | `f18÷1000` | 美元 | 昨收价（fltt=1 原值 ÷1000 还原） |
| `total_market_cap` | `f20` | 美元 | 总市值（原值；大量 0/空值保留） |
| `pe` | `f9` | 倍 | 市盈率（大量 0/空值保留） |
| `code` | `f13.f12` | — | 代码（市场号.证券代码，如 153.PITWF） |

## 接口示例（领域模型）

```python
from em import us_pink_spot_em
from em.domain.queries import UsPinkSpotQuery

query = UsPinkSpotQuery(dataset="all")
page = us_pink_spot_em(query)
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist（23.push2），采集于 2026-12-13；完整 10 页快照的首页 100 条与末页 81 条真实响应证据（fixture 保留首末页与哈希，分页总数 981）。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_pink_spot_live.json)。

以下取真实首页前两条，不足两条按实际展示；`total` 是采集时的总数。公开接口按每页 100 条自动翻完全部 10 页（981 只）并校验代码唯一；fixture 保留首页 100 条与末页 81 条真实响应及哈希。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 981
{'sequence': 1, 'name': 'Heramba Electric plc Wt', 'price': 0.1, 'change': 0.099, 'change_pct': 9900.0, 'open': 0.1, 'high': 0.1, 'low': 0.1, 'pre_close': 0.001, 'total_market_cap': 0.0, 'pe': 0.0, 'code': '153.PITWF'}
{'sequence': 2, 'name': 'A SPAC III Acquisition Corp Rt', 'price': 0.6, 'change': 0.58, 'change_pct': 2900.0, 'open': 0.6, 'high': 0.6, 'low': 0.6, 'pre_close': 0.02, 'total_market_cap': 0.0, 'pe': 0.0, 'code': '153.APCRF'}
```

## 接口示例（DataFrame）

```python
from em import df_us_pink_spot_em

df = df_us_pink_spot_em(query)
```

## 数据示例（DataFrame）

```text
   序号                              名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）  总市值（美元）  市盈率（倍）  代码（secid）
0   1         Heramba Electric plc Wt      0.1    0.099  9900.0      0.1      0.1      0.1    0.001      0.0     0.0  153.PITWF
1   2  A SPAC III Acquisition Corp Rt      0.6    0.580  2900.0      0.6      0.6      0.6    0.020      0.0     0.0  153.APCRF
```

> 黄金样本：`tests/fixtures/eastmoney/us_pink_spot_live.json` ｜ 最近人工校验：2026-12-18
