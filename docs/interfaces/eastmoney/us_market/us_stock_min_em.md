# 美股历史分钟接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_stock_min/us_stock_min_em.py`

## 接口名称

`us_stock_min_em` / `df_us_stock_min_em`：美股最近窗口分钟行情（北京时间，仅最近 5 个交易日；美元价格、成交量股）

## 目标地址

- <https://quote.eastmoney.com/us/ATER.html>

## 描述

按显式美股 `secid`（`f13.f12` 形式，如 `105.TSLA`）抓取上游最近窗口分钟行情。返回 `UsMinuteSeries`：每行依次为时间、开盘、收盘、最高、最低、成交量、成交额、最新价；价格与成交额为美元，成交量为股（不是手），不沿用 A 股分时的均价/手数语义。时间戳为**北京时间**文本（如 `2026-12-07 22:30`），对应美东交易时段并可能跨自然日；`start_date` / `end_date` 只对返回的最近窗口做本地筛选，不会扩大历史范围。

## 限量

上游固定返回最近 5 个交易日分钟数据，无分页；不能承诺任意历史分钟，也不代表包含盘前盘后。`start_date` / `end_date` 必须是 `YYYY-MM-DD HH:MM[:SS]`，起止可只给一端，晚于结束时间或格式非法时在本地报错。非法 `secid` 在本地报错；证券不存在抛 `SecurityNotFoundError`，响应不是有效 JSON 或业务失败时抛 `InvalidContentError`。

## 输入参数 `UsMinuteQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `secid` | `str` | 否 | `"105.TSLA"` | 美股代码 f13.f12，如 105.TSLA |
| `start_date` | `str \| None` | 否 | `None` | 本地筛选开始时间 YYYY-MM-DD HH:MM[:SS] |
| `end_date` | `str \| None` | 否 | `None` | 本地筛选结束时间 YYYY-MM-DD HH:MM[:SS] |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 股票代码（ticker，如 TSLA） |
| `name` | `str` | — | 证券简称 |
| `market` | `int \| None` | — | 行情市场号 f13（如 105） |
| `pre_close` | `float \| None` | 美元 | 昨收 |
| `items` | `tuple[UsMinutePoint, ...]` | — | 最近窗口分钟点，按时间升序 |

`UsMinutePoint` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `time` | `str` | — | 时间（北京时间，YYYY-MM-DD HH:MM） |
| `open` | `float \| None` | 美元 | 该分钟开盘 |
| `close` | `float \| None` | 美元 | 该分钟收盘 |
| `high` | `float \| None` | 美元 | 该分钟最高 |
| `low` | `float \| None` | 美元 | 该分钟最低 |
| `volume` | `float \| None` | 股 | 成交量（股，不是手） |
| `amount` | `float \| None` | 美元 | 成交额 |
| `price` | `float \| None` | 美元 | 最新价 |

## DataFrame 列

8 列完整中文列：时间（北京时间）、开盘（美元）、收盘（美元）、最高（美元）、最低（美元）、成交量（股）、成交额（美元）、最新价（美元）；空序列保留全部列头，传 `columns={"price": "最新价"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import us_stock_min_em
from em.domain.queries import UsMinuteQuery

series = us_stock_min_em(UsMinuteQuery(secid="105.TSLA"))
print(series.code, series.name, len(series.items))
for t in series.items[:2]:
    print(t.time, t.open, t.close, t.price)
```

## 数据示例（领域模型）

> 来源：东方财富美股分时（push2his），采集于 2026-12-13；TSLA 最近 5 个交易日窗口（北京时间显示）。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_stock_min_live.json)。

```text
TSLA 最近 5 个交易日分钟（tsla_5d）
共 1955 条
UsMinutePoint(time='2026-12-07 22:30', open=0.0, close=371.03, high=371.35, low=370.49, volume=8324205.0, amount=3137975088.0, price=376.9699)
UsMinutePoint(time='2026-12-07 22:31', open=0.0, close=362.67, high=371.6, low=362.66, volume=2259217.0, amount=825214864.0, price=374.4714)
```

## 接口示例（DataFrame）

```python
from em import df_us_stock_min_em
from em.domain.queries import UsMinuteQuery

df = df_us_stock_min_em(UsMinuteQuery(secid="105.TSLA"))
```

## 数据示例（DataFrame）

```text
TSLA 最近 5 个交易日分钟（tsla_5d）
           时间（北京时间）  开盘（美元）  收盘（美元）  最高（美元）  最低（美元）     成交量（股）       成交额（美元）   最新价（美元）
0  2026-12-07 22:30     0.0  371.03  371.35  370.49  8324205.0  3.137975e+09  376.9699
1  2026-12-07 22:31     0.0  362.67  371.60  362.66  2259217.0  8.252149e+08  374.4714
```

> 黄金样本：`tests/fixtures/eastmoney/us_stock_min_live.json` ｜ 最近人工校验：2026-12-18
