# 盘口异动接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_changes/stock_changes_em.py`

## 接口名称

`stock_changes_em` / `df_stock_changes_em`：盘口异动（大笔买入 / 大笔卖出、火箭发射、封涨停板等 22 种）

## 目标地址

- <https://quote.eastmoney.com/changes/>

## 描述

按异动类型一次取回最近一个交易日的全部记录，按时间倒序。走 `push2ex` 主机的 `getAllStockChanges`（与涨跌停股池同主机、同 `ut`），响应同为 `rc=0` 的 JSON，传输层协议校验无需特判。一个接口用 `change_type` 覆盖 akshare `stock_changes_em` 的 22 个 `symbol`，类型与顺序同东财页面：

| `change_type` | 异动类型 | 上游 `type` | 实测条数（2026-11-06） | 相关信息 `info` 格式 |
| --- | --- | --- | --- | --- |
| `rocket_launch` | 火箭发射 | 8201 | 665 | `x,价格,涨跌幅` |
| `quick_rebound` | 快速反弹 | 8202 | 2576 | `x,价格,涨跌幅` |
| `big_buy`（默认） | 大笔买入 | 8193 | 1374 | `股数,价格,涨跌幅,金额` |
| `limit_up_sealed` | 封涨停板 | 4 | 103 | `封板价,?,价格,涨跌幅` |
| `limit_down_opened` | 打开跌停板 | 32 | 114 | `价格,涨跌幅` |
| `big_bid` | 有大买盘 | 64 | 767 | `股数,价格,涨跌幅,金额` |
| `auction_up` | 竞价上涨 | 8207 | 4 | `x,价格,涨跌幅` |
| `open_above_ma5` | 高开5日线 | 8209 | 1 | `x,价格,涨跌幅` |
| `gap_up` | 向上缺口 | 8211 | 16 | `x,价格,涨跌幅` |
| `new_high_60d` | 60日新高 | 8213 | 124 | `新高价,价格,涨跌幅` |
| `big_rise_60d` | 60日大幅上涨 | 8215 | 137 | `x,价格,涨跌幅` |
| `accelerated_drop` | 加速下跌 | 8204 | 452 | `x,价格,涨跌幅` |
| `high_dive` | 高台跳水 | 8203 | 715 | `x,价格,涨跌幅` |
| `big_sell` | 大笔卖出 | 8194 | 1248 | `股数,价格,涨跌幅,金额` |
| `limit_down_sealed` | 封跌停板 | 8 | 129 | `封板价,?,价格,涨跌幅` |
| `limit_up_opened` | 打开涨停板 | 16 | 70 | `价格,涨跌幅` |
| `big_ask` | 有大卖盘 | 128 | 326 | `股数,价格,涨跌幅,金额` |
| `auction_down` | 竞价下跌 | 8208 | 582 | `x,价格,涨跌幅` |
| `open_below_ma5` | 低开5日线 | 8210 | 2366 | `x,价格,涨跌幅` |
| `gap_down` | 向下缺口 | 8212 | 167 | `x,价格,涨跌幅` |
| `new_low_60d` | 60日新低 | 8214 | 79 | `新低价,价格,涨跌幅` |
| `big_drop_60d` | 60日大幅下跌 | 8216 | 179 | `x,价格,涨跌幅` |

上游另有 8217–8222 六种类型（板块异动的统计里也有），东财页面与 akshare 都没有给名字，本接口不纳入。

## 数据范围（实测）

- **只有最近一个交易日。** 上游不认日期参数（传 `date=20261105` / `20261030` 返回的都是同一份数据），响应里也没有日期字段，`time` 只有 `HH:MM:SS`。2026-11-08（周日）实测返回的是 11-06 的数据；要知道数据属于哪天，可看 `board_changes_em` 返回的 `date`。
- **当天没有记录的类型**：上游 `rc=0`、`data` 为 `null`，映射为 `total=0` 的空页。
- **一次取全量**：上游不限 `pagesize`（50000 也一次返回全部），本接口取 50000，一次请求拿到 `total` 条。akshare 用 5000，单类型超过 5000 条时只拿到前 5000 条。
- 响应体与全量 K 线同量级（快速反弹 2576 条约 243KB），读预算与 K 线相同。

## 字段处理

- **相关信息各位的含义按类型不同**（见上表）。东财页面只显示第 1 位：成交类显示成“手”（股数除以 100），涨跌类显示成百分比，价格类显示成“元”。本接口按类型取出价格与涨跌幅，含义靠算术与东财个股详情页的独立字段 `p` / `u` 对照核实：
  - `price`：异动时的价格。大笔买入 / 卖出是成交价，`股数 × 价格 = 金额` 精确成立（如 29500 × 55.59 = 1639905）。
  - `change_pct`：上游是比例（`0.100198`），转成 %（`10.0198`），保留 4 位即原值精度。涨跌类的第 1 位多数与第 3 位相同，60 日大幅上涨 / 下跌偶有不同（如 `0.037618,6.60000,0.034483`），本接口取与价格配对的第 3 位。
  - `volume` / `amount`：只有成交类 4 种有，其余为 `None`。大笔买入 / 卖出是成交量 / 成交额；有大买盘 / 有大卖盘是多档挂单合计，金额不等于股数 × 价格（如有大买盘均价落在价格下方）。单位是**股**，不是手（大笔卖出常有 108058 这类非整手数）。
- **实测偏差**：大笔买入 / 卖出的 `change_pct` 个别记录对应成交前一笔的价格，与 `price` 差一两个价位（如 002088 成交价 11.09，涨跌幅 9.13% 对应 11.00）。上游原值，未做修正。
- 未核实含义的位置不映射：封涨停 / 封跌停板的第 2 位（疑似封单量）、60 日新高 / 新低的第 1 位（新高 / 新低价，与价格差一个价位内）、涨跌类的第 1 位。需要时从 `info` 取，`info` 是上游原始字符串。
- 时间 `92403` → `09:24:03`。
- `market`：上游 `m` 为 1 是 `sh`，为 0 是 `sz`；北交所也挂在 0 下，按代码段（`4` / `8` / `92` 开头）识别为 `bj`。可连同 `code` 直接传给 `stock_kline_em`。
- 名称为上游原样，如 `英 力 特` 中间带空格。

## 与 akshare 的差异

- akshare 输出的“板块”列其实是异动类型名，本接口叫“异动类型”。
- akshare 丢弃了市场前缀 `m`，本接口保留为 `market`。
- akshare 只给原始“相关信息”字符串，本接口另外拆出价格、涨跌幅、数量、金额，原始字符串仍保留。

## 输入参数 `StockChangesQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `change_type` | `str` | 否 | `"big_buy"` | 异动类型，22 种：rocket_launch 火箭发射 / quick_rebound 快速反弹 / big_buy 大笔买入 / limit_up_sealed 封涨停板 / limit_down_opened 打开跌停板 / big_bid 有大买盘 / auction_up 竞价上涨 / open_above_ma5 高开5日线 / gap_up 向上缺口 / new_high_60d 60日新高 / big_rise_60d 60日大幅上涨 / accelerated_drop 加速下跌 / high_dive 高台跳水 / big_sell 大笔卖出 / limit_down_sealed 封跌停板 / limit_up_opened 打开涨停板 / big_ask 有大卖盘 / auction_down 竞价下跌 / open_below_ma5 低开5日线 / gap_down 向下缺口 / new_low_60d 60日新低 / big_drop_60d 60日大幅下跌，未知回退 big_buy |

## 输出参数 `StockChangesPage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `change_type` | `str` | — | 规范化后的异动类型 |
| `total` | `int` | — | 该类异动的记录数（上游 tc） |
| `items` | `tuple[StockChange, ...]` | — | 全部记录，按时间倒序 |

`StockChange` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `time` | `str` | — | 异动时间 HH:MM:SS（上游不给日期，属于最近一个交易日）（`tm`） |
| `code` | `str` | — | 股票代码（`c`） |
| `name` | `str` | — | 股票简称（`n`） |
| `market` | `str \| None` | — | 市场：sh / sz / bj，可连同 code 传给 stock_kline_em |
| `change_type` | `str \| None` | — | 异动类型（英文，如 big_buy）（`t`） |
| `price` | `float \| None` | 元 | 异动时的价格（大笔买卖为成交价） |
| `change_pct` | `float \| None` | % | 异动时的涨跌幅 |
| `volume` | `float \| None` | 股 | 成交量 / 挂单量（仅大笔买入卖出、有大买盘卖盘） |
| `amount` | `float \| None` | 元 | 成交额 / 挂单金额（仅大笔买入卖出、有大买盘卖盘） |
| `info` | `str \| None` | — | 上游原始相关信息（逗号分隔，各类型格式不同）（`i`） |

## DataFrame 列

`df_stock_changes_em` 的列为 时间 / 代码 / 名称 / 市场 / 异动类型 / 价格 / 涨跌幅 / 数量 / 金额 / 相关信息，异动类型显示中文名。数量、金额两列只在大笔买入、大笔卖出、有大买盘、有大卖盘 4 种类型里输出，其余类型没有这两列。

## 接口示例（领域模型 `StockChangesPage`）

```python
from em import stock_changes_em
from em.domain.queries import StockChangesQuery

page = stock_changes_em(StockChangesQuery(change_type="big_buy"))
print(page.total)
for c in page.items[:5]:
    print(c.time, c.code, c.name, c.price, c.volume, c.amount)
```

## 数据示例（领域模型）

```
big_buy 1374
StockChange(time='14:55:04', code='301513', name='尚水智能', market='sz', change_type='big_buy', price=55.59, change_pct=-6.2342, volume=29500.0, amount=1639905.0, info='29500,55.59000,-0.062342,1639905.00')
StockChange(time='14:55:03', code='001381', name='C皇冠', market='sz', change_type='big_buy', price=47.68, change_pct=-16.4974, volume=64700.0, amount=3084896.0, info='64700,47.68000,-0.164974,3084896.00')
```

封涨停板（无数量 / 金额）：

```
StockChange(time='14:55:45', code='002088', name='鲁阳节能', market='sz', change_type='limit_up_sealed', price=11.09, change_pct=10.0198, volume=None, amount=None, info='11.090000,329088,11.09000,0.100198')
```

## 接口示例（`DataFrame`，akshare 风格中文列名）

```python
from em import df_stock_changes_em
from em.domain.queries import StockChangesQuery

df = df_stock_changes_em(StockChangesQuery(change_type="big_buy"))
```

## 数据示例（`DataFrame`）

```
         时间      代码    名称  市场  异动类型     价格      涨跌幅        数量         金额                                 相关信息
0  14:55:04  301513  尚水智能  sz  大笔买入  55.59  -6.2342   29500.0  1639905.0  29500,55.59000,-0.062342,1639905.00
1  14:55:03  001381   C皇冠  sz  大笔买入  47.68 -16.4974   64700.0  3084896.0  64700,47.68000,-0.164974,3084896.00
2  14:54:13  300501  海顺新材  sz  大笔买入  10.72   1.0427  302700.0  3244944.0  302700,10.72000,0.010427,3244944.00
```

火箭发射（没有数量 / 金额两列）：

```
         时间      代码    名称  市场  异动类型     价格      涨跌幅                        相关信息
0  14:51:19  688135  利扬芯片  sh  火箭发射  28.68   4.4048  0.044048,28.68000,0.044048
1  14:45:51  002088  鲁阳节能  sz  火箭发射  11.09  10.0198  0.100198,11.09000,0.100198
2  14:43:01  688135  利扬芯片  sh  火箭发射  28.17   2.5482  0.025482,28.17000,0.025482
```
