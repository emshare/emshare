# 单板块实时指标接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_boards/board_spot/board_spot_em.py`

## 接口名称

`board_spot_em` / `df_board_spot_em`：单板块完整实时指标（开高低、成交量额、涨跌幅、振幅、换手率与涨跌额）

## 目标地址

- <https://quote.eastmoney.com/bk/90.BK0438.html>

## 描述

查询单个板块（行业 / 概念 / 地域）的完整实时行情指标，对应东方财富板块页面的单板块实时行情。走 `push2` 的 `stock/get` 端点，显式请求字段集 `f43,f44,f45,f46,f47,f48,f168,f169,f170,f171,f57,f58`：`f57` / `f58` 提供板块代码与名称，其余 10 项提供最新、最高、最低、开盘、成交量、成交额、涨跌幅、振幅、换手率与涨跌额。点位、涨跌幅、振幅、换手率与涨跌额在 `fltt=1` 下放大 100 倍，映射层按 100 还原；成交量（手）与成交额（元）为上游原值。板块代码必须是 `BK` 开头的键，例如 `BK0438`。

## 限量 / 参数规则

单次只查一个板块，每次调用只发一个请求，无分页。`code` 必须是 `BK` 开头的板块代码（如 `BK0438`）；不存在的板块上游返回 `rc=100`，接口抛出 `SecurityNotFoundError` 且不换 IP 重试。上游对境外 IP 封禁 / 限流，本接口已内置代理池 + 自动换 IP 重试。

## 输入参数 `BoardSpotQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"BK0438"` | BK 开头的板块代码，如 BK0438 |

## 输出参数 `BoardSpot`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 板块代码（f57） |
| `name` | `str` | — | 板块名称（f58） |
| `price` | `float \| None` | 点 | 最新点位（f43） |
| `high` | `float \| None` | 点 | 最高点位（f44） |
| `low` | `float \| None` | 点 | 最低点位（f45） |
| `open` | `float \| None` | 点 | 开盘点位（f46） |
| `volume` | `float \| None` | 手 | 成交量（f47，上游原值） |
| `turnover` | `float \| None` | 元 | 成交额（f48，上游原值） |
| `change_pct` | `float \| None` | % | 涨跌幅（f170） |
| `amplitude` | `float \| None` | % | 振幅（f171） |
| `turnover_rate` | `float \| None` | % | 换手率（f168） |
| `change` | `float \| None` | 点 | 涨跌额（f169） |

## 接口示例（领域模型）

```python
from em import board_spot_em
from em.domain.queries import BoardSpotQuery

spot = board_spot_em(BoardSpotQuery(code="BK0438"))
print(spot.name, spot.price, spot.change_pct, spot.turnover)
```

## 数据示例（领域模型）

> 来源：东方财富 `push2` `stock/get`，采集于 2026-12-19。[原始请求与响应](../../../../tests/fixtures/eastmoney/board_spot_live.json)。

```text
单板块实时指标（BK0438）
BoardSpot(code='BK0438', name='食品饮料', price=25547.4, high=25885.81, low=25406.35, open=25556.24, volume=14804174.0, turnover=26969235742.0, change_pct=0.13, amplitude=1.88, turnover_rate=1.54, change=31.9)
```

## 接口示例（DataFrame）

```python
from em import df_board_spot_em
from em.domain.queries import BoardSpotQuery

df = df_board_spot_em(BoardSpotQuery(code="BK0438"))
```

`df_board_spot_em` 输出 item / value 纵表。

## 数据示例（DataFrame）

```text
单板块实时指标（BK0438）
    item          value
0   板块代码         BK0438
1   板块名称           食品饮料
2     最新        25547.4
3     最高       25885.81
4     最低       25406.35
5     开盘       25556.24
6    成交量     14804174.0
7    成交额  26969235742.0
8    涨跌幅           0.13
9     振幅           1.88
10   换手率           1.54
11   涨跌额           31.9
```
