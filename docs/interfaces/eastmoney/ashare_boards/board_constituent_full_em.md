# 板块成分股完整行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_boards/board_constituent_full/board_constituent_full_em.py`

## 接口名称

`board_constituent_full_em` / `df_board_constituent_full_em`：板块成分股完整行情（含成交量、振幅、开高低收、市盈率、市净率与主力净流入）

## 目标地址

- <https://quote.eastmoney.com/center/boardlist.html#boards-BK0438>

## 描述

查询单个板块（行业 / 概念 / 地域）的成分股完整行情，对应东方财富板块成分股页面。走 `push2` 的 `clist` 端点，`fs=b:{board} f:!50`、`fltt=2`（价格与估值均为原值），显式请求字段集 `f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f15,f16,f17,f18,f23,f62`。返回 `BoardConstituentPage`，每条记录含代码、名称、最新价、涨跌幅、涨跌额、成交量、成交额、振幅、最高、最低、今开、昨收、换手率、市盈率-动态、市净率、主力净流入与页内连续序号；成交量单位为手、成交额为元，价格为元，估算字段为倍。

## 限量 / 参数规则

默认 20 条/页，上游单页硬上限 100；单页取数，不自动翻页，调用方通过 `page` / `size` 自行翻页。`board` 必须是 `BK` 开头的板块代码，`sort` 必须是上游 `f*` 排序字段（默认 `f3`）；`size` 必须在 1–100 之间。序号按请求页码与页内位置连续编号（从 1 起）。上游对境外 IP 封禁 / 限流，本接口已内置代理池 + 自动换 IP 重试。

当页码超出总页数或板块无匹配时，上游返回 `rc=102` 且 `data=null`，本接口视为空页（`total=0`、`items=()`，DataFrame 保留列头）并直接返回，不换 IP 重试。

## 输入参数 `BoardConstituentFullQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `board` | `str` | 否 | `"BK0438"` | BK 开头的板块代码，如 BK0438 |
| `sort` | `str` | 否 | `"f3"` | 排序字段（上游 f* 字段名） |
| `page` | `int` | 否 | `1` | 页码，从 1 起 |
| `size` | `int` | 否 | `20` | 每页条数，1–100 |

## 输出参数 `BoardConstituentPage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `total` | `int` | — | 板块成分股总数 |
| `items` | `tuple[BoardConstituent, ...]` | — | 本页成分股完整行情 |

`BoardConstituent` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `sequence` | `int` | — | 页内连续序号（按 page/size 从 1 起） |
| `code` | `str` | — | 股票代码（f12） |
| `name` | `str` | — | 股票简称（f14） |
| `price` | `float \| None` | 元 | 最新价（f2） |
| `change_pct` | `float \| None` | % | 涨跌幅（f3） |
| `change` | `float \| None` | 元 | 涨跌额（f4） |
| `volume` | `float \| None` | 手 | 成交量（f5） |
| `turnover` | `float \| None` | 元 | 成交额（f6） |
| `amplitude` | `float \| None` | % | 振幅（f7） |
| `high` | `float \| None` | 元 | 最高（f15） |
| `low` | `float \| None` | 元 | 最低（f16） |
| `open` | `float \| None` | 元 | 今开（f17） |
| `pre_close` | `float \| None` | 元 | 昨收（f18） |
| `turnover_rate` | `float \| None` | % | 换手率（f8） |
| `pe_dynamic` | `float \| None` | 倍 | 市盈率-动态（f9） |
| `pb` | `float \| None` | 倍 | 市净率（f23） |
| `main_net_inflow` | `float \| None` | 元 | 主力净流入（f62） |

## 接口示例（领域模型）

```python
from em import board_constituent_full_em
from em.domain.queries import BoardConstituentFullQuery

page = board_constituent_full_em(BoardConstituentFullQuery(board="BK0438", size=3))
print(page.total)
for item in page.items:
    print(item.sequence, item.code, item.name, item.price, item.pb)
```

## 数据示例（领域模型）

```text
板块成分股完整行情（BK0438）
total: 134
BoardConstituent(sequence=1, code='605179', name='一鸣食品', price=24.65, change_pct=8.4, change=1.91, volume=374340.0, turnover=896486356.0, amplitude=11.43, high=25.0, low=22.4, open=22.5, pre_close=22.74, turnover_rate=9.34, pe_dynamic=219.34, pb=8.56, main_net_inflow=56245541.0)
BoardConstituent(sequence=2, code='600365', name='ST通葡', price=2.88, change_pct=7.46, change=0.2, volume=84755.0, turnover=24236373.0, amplitude=8.58, high=2.93, low=2.7, open=2.73, pre_close=2.68, turnover_rate=1.93, pe_dynamic=-16.03, pb=6.26, main_net_inflow=3798260.0)
```

## 接口示例（DataFrame）

```python
from em import df_board_constituent_full_em
from em.domain.queries import BoardConstituentFullQuery

df = df_board_constituent_full_em(BoardConstituentFullQuery(board="BK0438", size=3))
```

`df_board_constituent_full_em` 默认输出完整中文列，支持 `columns` 覆盖列名，空结果保留列头。

## 数据示例（DataFrame）

```text
板块成分股完整行情（BK0438）
   序号      代码    名称    最新价   涨跌幅   涨跌额       成交量          成交额     振幅     最高    最低     今开     昨收   换手率  市盈率-动态   市净率       主力净流入
0   1  605179  一鸣食品  24.65  8.40  1.91  374340.0  896486356.0  11.43  25.00  22.4  22.50  22.74  9.34  219.34  8.56  56245541.0
1   2  600365  ST通葡   2.88  7.46  0.20   84755.0   24236373.0   8.58   2.93   2.7   2.73   2.68  1.93  -16.03  6.26   3798260.0
```
