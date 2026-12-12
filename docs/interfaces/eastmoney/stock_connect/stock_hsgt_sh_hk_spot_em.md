# 港股通（沪>港）标的行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/stock_connect/stock_hsgt_sh_hk_spot/stock_hsgt_sh_hk_spot_em.py`

## 接口名称

`stock_hsgt_sh_hk_spot_em` / `df_stock_hsgt_sh_hk_spot_em`：港股通（沪>港）全部标的行情快照（价格港元、成交量股、成交额港元）

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#hk_sh_stocks>

## 描述

使用 clist 游客接口的港股通（沪>港）板块 `b:DLMK0144`，应用层按上游 100 条/页翻完全部页，并校验总页长、总数与代码唯一；实测共 668 只标的。返回 `HkStockListPage`，items 为 `HkQuote`。

价格按上游 `f1` 小数位还原（港股为 3 位），成交量单位为股、成交额单位为港元；停牌或无成交时上游返回 `"-"`，映射为 `None`。结果保持上游代码降序，不额外排序。

## 限量 / 参数规则

上游每页 100 条，共约 7 页；应用层自动翻页并在条数或身份不一致时抛 `IncompleteSnapshotError`，不返回残缺快照。接口没有业务筛选参数，仅保留 `settings`。

## 输入参数

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `query` | `HsgtHkSpotQuery \| None` | 否 | `None` | 无业务筛选参数，仅用于统一查询签名 |
| `settings` | `Settings \| None` | 否 | `None` | 留空从环境变量读取 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `total` | `int` | — | 该范围港股总数 |
| `items` | `tuple[HkQuote, ...]` | — | 本页港股 |

`HkQuote` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 港股代码（5 位） |
| `name` | `str` | — | 证券简称 |
| `price` | `float \| None` | 港元 | 最新价 |
| `change_pct` | `float \| None` | % | 涨跌幅 |
| `change` | `float \| None` | 港元 | 涨跌额 |
| `open` | `float \| None` | 港元 | 今开 |
| `high` | `float \| None` | 港元 | 最高 |
| `low` | `float \| None` | 港元 | 最低 |
| `pre_close` | `float \| None` | 港元 | 昨收 |
| `volume` | `float \| None` | 股 | 成交量（单位股，不是手） |
| `turnover` | `float \| None` | 港元 | 成交额 |

## DataFrame 列

复用港股列表的 11 列中文名：代码、名称、最新价、涨跌额、涨跌幅、今开、最高、最低、昨收、成交量、成交额；价格与成交额为港元，成交量为股，空结果保留列头。`columns={"price": "最新价（港元）"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import stock_hsgt_sh_hk_spot_em
from em.domain.queries import HsgtHkSpotQuery

page = stock_hsgt_sh_hk_spot_em(HsgtHkSpotQuery())
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item)
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-12。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_hsgt_hk_spot.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 668
HkQuote(code='09999', name='网易', price=169.1, change_pct=0.18, change=0.3, open=164.5, high=171.6, low=164.5, pre_close=168.8, volume=14648697.0, turnover=2482854768.0)
HkQuote(code='09995', name='荣昌生物', price=62.45, change_pct=-1.42, change=-0.9, open=61.85, high=62.65, low=61.0, pre_close=63.35, volume=1377074.0, turnover=85289520.0)
```

## 接口示例（DataFrame）

```python
from em import df_stock_hsgt_sh_hk_spot_em
from em.domain.queries import HsgtHkSpotQuery

df = df_stock_hsgt_sh_hk_spot_em(HsgtHkSpotQuery())
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
      代码    名称     最新价  涨跌额   涨跌幅      今开      最高     最低      昨收         成交量           成交额
0  09999    网易  169.10  0.3  0.18  164.50  171.60  164.5  168.80  14648697.0  2.482855e+09
1  09995  荣昌生物   62.45 -0.9 -1.42   61.85   62.65   61.0   63.35   1377074.0  8.528952e+07
```

> 黄金样本：`tests/fixtures/eastmoney/stock_hsgt_min_spot.json` ｜ 最近人工校验：2026-12-12
