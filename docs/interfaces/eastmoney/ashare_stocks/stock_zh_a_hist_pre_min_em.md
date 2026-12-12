# 含盘前分钟的当日分时接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_zh_a_hist_pre_min/stock_zh_a_hist_pre_min_em.py`

## 接口名称

`stock_zh_a_hist_pre_min_em` / `df_stock_zh_a_hist_pre_min_em`：含 09:15 起盘前集合竞价分钟的当日分时行情（trends2，iscr=1）

## 目标地址

- <https://quote.eastmoney.com/concept/sh603777.html?from=classic>

## 描述

调用 `trends2` 并固定 `iscr=1`，返回当日 09:15–15:00 的全部分时点，其中包含 09:15–09:25 的盘前集合竞价分钟；它不是只截取盘前段。实测平安银行返回 256 个时间点，首点为 `09:15`。

与 `stock_trends_em` 使用同一端点与映射，差别是该接口固定包含盘前点、只取当日（`ndays=1`），并且不暴露 `iscr` / `iscca` 参数。价格单位为元，成交量单位为手。

## 限量 / 参数规则

单次调用返回全部结果，无分页；非交易日或停牌时上游可能返回空序列。`code` 必须是 6 位数字，`market` 未知时按深市处理。

## 输入参数 `PreMinTrendQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"000001"` | 证券代码，如 000001 |
| `market` | `str` | 否 | `"sz"` | 市场：sz 深市 / sh 沪市 / bj 北交所 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 证券代码 |
| `name` | `str` | — | 证券简称 |
| `pre_close` | `float \| None` | 元 | 昨收 |
| `pre_price` | `float \| None` | 元 | 昨结算 / 盘前价 |
| `ndays` | `int` | — | 分时天数 |
| `items` | `tuple[Trend, ...]` | — | 分时点序列，按时间升序 |

`Trend` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `time` | `str` | — | 时间 YYYY-MM-DD HH:MM |
| `price` | `float \| None` | 元 | 最新价 |
| `avg_price` | `float \| None` | 元 | 均价 |
| `high` | `float \| None` | 元 | 该分钟最高 |
| `low` | `float \| None` | 元 | 该分钟最低 |
| `volume` | `float \| None` | 手 | 成交量 |
| `amount` | `float \| None` | 元 | 成交额 |
| `avg_price2` | `float \| None` | 元 | 均价（3 位精度，f58） |

## DataFrame 列

复用 `stock_trends_em` 的 8 列中文名：时间、最新价、均价、该分钟最高、该分钟最低、成交量、成交额、均价（3 位精度）；空结果保留列头。`columns={"price": "最新价"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import stock_zh_a_hist_pre_min_em
from em.domain.queries import PreMinTrendQuery

page = stock_zh_a_hist_pre_min_em(PreMinTrendQuery(code="000001", market="sz"))
print(f"total: {len(page.items)}")
for item in page.items[:2]:
    print(item)
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-12。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_pre_min_trends.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 256
Trend(time='2026-12-11 09:15', price=12.09, avg_price=12.09, high=12.09, low=12.09, volume=0.0, amount=0.0, avg_price2=12.09)
Trend(time='2026-12-11 09:16', price=12.09, avg_price=12.18, high=12.18, low=12.08, volume=0.0, amount=0.0, avg_price2=12.09)
```

## 接口示例（DataFrame）

```python
from em import df_stock_zh_a_hist_pre_min_em
from em.domain.queries import PreMinTrendQuery

df = df_stock_zh_a_hist_pre_min_em(PreMinTrendQuery(code="000001", market="sz"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
                 时间    最新价     均价     最高     最低  成交量  成交额    均价2
0  2026-12-11 09:15  12.09  12.09  12.09  12.09  0.0  0.0  12.09
1  2026-12-11 09:16  12.09  12.18  12.18  12.08  0.0  0.0  12.09
```

> 黄金样本：`tests/fixtures/eastmoney/stock_pre_min_trends.json` ｜ 最近人工校验：2026-12-12
