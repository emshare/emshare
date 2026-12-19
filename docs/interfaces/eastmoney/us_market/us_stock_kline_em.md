# 美股历史 K 线接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_stock_kline/us_stock_kline_em.py`

## 接口名称

`us_stock_kline_em` / `df_us_stock_kline_em`：美股历史 K 线（显式 secid，日/周/月，前/后/不复权；美元价格、成交量股）

## 目标地址

- <https://quote.eastmoney.com/us/ENTX.html#fullScreenChart>

## 描述

按显式美股 `secid`（`f13.f12` 形式，如 `105.NVDA`、含下划线 ticker `105.BRK_A`）抓取历史 K 线；支持 `day` / `week` / `month` 与 `none` / `qfq` / `hfq`，复权参数经拆股窗口验证实际生效。价格、涨跌额与成交额为美元，成交量为股（不是手）；返回 `UsKlineSeries`，不沿用 A 股/港股的元或港元口径。上游 `secid` 必须带市场号，不能只传 `market="us"` 或裸 ticker；非法周期、复权、日期区间与 secid 在本地直接报错，不静默回退。

## 限量

单次请求返回所给 `beg`–`end` 区间内的全部 K 线，无分页。`beg` / `end` 必须是有效 `YYYYMMDD`（`beg="0"` 表示不限），`beg` 晚于 `end` 时报错。仅支持日/周/月，不支持分钟级；分钟行情见 `us_stock_min_em`。上游 K 线主机近期可能对部分出口限流，需经项目网络策略访问；证券不存在时抛 `SecurityNotFoundError`，响应不是有效 JSON 或业务失败时抛 `InvalidContentError`。

## 输入参数 `UsKlineQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `secid` | `str` | 否 | `"105.NVDA"` | 美股代码 f13.f12，如 105.NVDA / 105.BRK_A |
| `period` | `str` | 否 | `"day"` | 周期：day 日 / week 周 / month 月，非法值报错 |
| `adjust` | `str` | 否 | `"none"` | 复权：none 不复权 / qfq 前复权 / hfq 后复权，非法值报错 |
| `beg` | `str` | 否 | `"19700101"` | 起始日期 YYYYMMDD，0 表示不限 |
| `end` | `str` | 否 | `"22220101"` | 结束日期 YYYYMMDD |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 股票代码（ticker，如 NVDA） |
| `name` | `str` | — | 证券简称 |
| `market` | `int \| None` | — | 行情市场号 f13（如 105） |
| `period` | `str` | — | 实际生效周期 day / week / month |
| `adjust` | `str` | — | 实际生效复权 none / qfq / hfq |
| `items` | `tuple[UsKline, ...]` | — | K 线序列，按日期升序 |

`UsKline` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `date` | `str` | — | 交易日期 YYYY-MM-DD |
| `open` | `float \| None` | 美元 | 开盘价 |
| `close` | `float \| None` | 美元 | 收盘价 |
| `high` | `float \| None` | 美元 | 最高价 |
| `low` | `float \| None` | 美元 | 最低价 |
| `volume` | `float \| None` | 股 | 成交量（股，不是手） |
| `amount` | `float \| None` | 美元 | 成交额 |
| `amplitude` | `float \| None` | % | 振幅 |
| `change_pct` | `float \| None` | % | 涨跌幅 |
| `change` | `float \| None` | 美元 | 涨跌额 |
| `turnover_rate` | `float \| None` | % | 换手率 |

## DataFrame 列

11 列完整中文列：日期、开盘（美元）、收盘（美元）、最高（美元）、最低（美元）、成交量（股）、成交额（美元）、振幅（%）、涨跌幅（%）、涨跌额（美元）、换手率（%）；空序列保留全部列头，传 `columns={"close": "收盘"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import us_stock_kline_em
from em.domain.queries import UsKlineQuery

series = us_stock_kline_em(
    UsKlineQuery(secid="105.NVDA", period="day", adjust="qfq", beg="20240601", end="20240620")
)
print(series.code, series.name, len(series.items))
for k in series.items[:2]:
    print(k.date, k.open, k.close, k.change_pct)
```

## 数据示例（领域模型）

> 来源：东方财富美股 K 线（63.push2his），采集于 2026-12-13；NVDA 2024-06 拆股窗口前复权样本。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_stock_kline_live.json)。

```text
NVDA 日线前复权窗口（nvda_daily_qfq）
共 13 条
UsKline(date='2024-06-03', open=112.791, close=114.17, high=114.17, low=111.173, volume=43839176.0, amount=49838364160.0, amplitude=2.75, change_pct=4.93, change=5.367, turnover_rate=1.78)
UsKline(date='2024-06-04', open=114.886, close=115.607, high=115.77, low=113.215, volume=40332401.0, amount=46509201152.0, amplitude=2.24, change_pct=1.26, change=1.437, turnover_rate=1.64)
```

## 接口示例（DataFrame）

```python
from em import df_us_stock_kline_em
from em.domain.queries import UsKlineQuery

df = df_us_stock_kline_em(
    UsKlineQuery(secid="105.NVDA", period="day", adjust="qfq", beg="20240601", end="20240620")
)
```

## 数据示例（DataFrame）

```text
NVDA 日线前复权窗口（nvda_daily_qfq）
           日期   开盘（美元）   收盘（美元）  最高（美元）   最低（美元）      成交量（股）       成交额（美元）  振幅（%）  涨跌幅（%）  涨跌额（美元）  换手率（%）
0  2024-06-03  112.791  114.170  114.17  111.173  43839176.0  4.983836e+10   2.75    4.93    5.367    1.78
1  2024-06-04  114.886  115.607  115.77  113.215  40332401.0  4.650920e+10   2.24    1.26    1.437    1.64
```

> 黄金样本：`tests/fixtures/eastmoney/us_stock_kline_live.json` ｜ 最近人工校验：2026-12-18
