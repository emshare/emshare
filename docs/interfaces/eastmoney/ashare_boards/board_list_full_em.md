# 板块列表完整上游列接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_boards/board_list_full/board_list_full_em.py`

## 接口名称

`board_list_full_em` / `df_board_list_full_em`：板块列表完整上游列（排名、总市值、换手率、涨跌家数与领涨股）

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#industry_board>

## 描述

查询东方财富板块列表的完整上游输出列，覆盖概念板块（#04）与行业板块（#09）。走 `push2` 的 `clist` 端点，`fltt=2`（价格、涨跌幅为原值），显式请求 `f12,f14,f2,f3,f4,f8,f20,f104,f105,f128,f136,f140`；返回 `BoardListFullPage`，每条含排名、板块名称、板块代码、最新价、涨跌额、涨跌幅、总市值、换手率、上涨家数、下跌家数、领涨股票、领涨股票-涨跌幅、领涨股票-代码。其中 `f20` 为总市值（元），不是成交额；排名按请求页码与页内位置连续编号（从 1 起）。

## 限量 / 参数规则

默认 20 条/页，上游单页硬上限 100；单页取数，不自动翻页，调用方通过 `page` / `size` 自行翻页。`board_type` 支持 `industry` / `concept` / `region`，未知回退 `industry`；行业 `level` 支持 `1` / `2` / `3` / `all`，未知回退 `1`，概念与地域忽略 `level`。`sort` 必须是上游 `f*` 排序字段，`size` 必须在 1–100 之间。上游对境外 IP 封禁 / 限流，本接口已内置代理池 + 自动换 IP 重试。

当页码超出总页数或板块无匹配时，上游返回 `rc=102` 且 `data=null`，本接口视为空页（`total=0`、`items=()`，DataFrame 保留列头）并直接返回，不换 IP 重试。

## 输入参数 `BoardListQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `board_type` | `str` | 否 | `"industry"` | 板块类型：industry 行业 / concept 概念 / region 地域，未知回退 industry |
| `level` | `str` | 否 | `"1"` | 行业分级：1 一级 / 2 二级 / 3 三级 / all 全级别，仅 industry 有效，未知回退 1 |
| `sort` | `str` | 否 | `"f3"` | 排序字段（上游 f* 字段名） |
| `page` | `int` | 否 | `1` | 页码，从 1 起 |
| `size` | `int` | 否 | `20` | 每页条数，1–100 |

## 输出参数 `BoardListFullPage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `total` | `int` | — | 板块总数 |
| `items` | `tuple[BoardListFullItem, ...]` | — | 本页板块列表完整结果 |

`BoardListFullItem` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `sequence` | `int` | — | 排名（按 page/size 从 1 起连续编号） |
| `name` | `str` | — | 板块名称（f14） |
| `code` | `str` | — | 板块代码（f12） |
| `price` | `float \| None` | 点 | 最新价（f2） |
| `change` | `float \| None` | 点 | 涨跌额（f4） |
| `change_pct` | `float \| None` | % | 涨跌幅（f3） |
| `total_market_cap` | `float \| None` | 元 | 总市值（f20） |
| `turnover_rate` | `float \| None` | % | 换手率（f8） |
| `up_count` | `int \| None` | 家 | 上涨家数（f104） |
| `down_count` | `int \| None` | 家 | 下跌家数（f105） |
| `leader_name` | `str \| None` | — | 领涨股票（f128） |
| `leader_change_pct` | `float \| None` | % | 领涨股票-涨跌幅（f136） |
| `leader_code` | `str \| None` | — | 领涨股票-代码（f140） |

## 接口示例（领域模型）

```python
from em import board_list_full_em
from em.domain.queries import BoardListQuery

page = board_list_full_em(BoardListQuery(board_type="concept", sort="f3", size=3))
print(page.total)
for item in page.items:
    print(item.sequence, item.code, item.name, item.total_market_cap)
```

## 数据示例（领域模型）

```text
概念板块列表完整列（concept）
total: 576
BoardListFullItem(sequence=1, name='昨日打二板以上表现', code='BK1645', price=71164.43, change=3371.97, change_pct=4.97, total_market_cap=26362265000.0, turnover_rate=17.59, up_count=2, down_count=0, leader_name='首开股份', leader_change_pct=6.59, leader_code='600376')
BoardListFullItem(sequence=2, name='自由贸易港', code='BK1765', price=825.83, change=24.73, change_pct=3.09, total_market_cap=599242928000.0, turnover_rate=1.21, up_count=22, down_count=4, leader_name='海汽集团', leader_change_pct=9.99, leader_code='603069')

行业板块列表完整列（industry）
total: 31
BoardListFullItem(sequence=1, name='公用事业', code='BK0427', price=8482.18, change=91.58, change_pct=1.09, total_market_cap=4119780176000.0, turnover_rate=1.11, up_count=104, down_count=29, leader_name='露笑科技', leader_change_pct=10.04, leader_code='002617')
BoardListFullItem(sequence=2, name='交通运输', code='BK1210', price=2319.98, change=18.52, change_pct=0.8, total_market_cap=3267601952000.0, turnover_rate=0.69, up_count=88, down_count=33, leader_name='海汽集团', leader_change_pct=9.99, leader_code='603069')
```

## 接口示例（DataFrame）

```python
from em import df_board_list_full_em
from em.domain.queries import BoardListQuery

df = df_board_list_full_em(BoardListQuery(board_type="concept", sort="f3", size=3))
```

`df_board_list_full_em` 默认输出完整中文列，支持 `columns` 覆盖列名，空结果保留列头。

## 数据示例（DataFrame）

```text
概念板块列表完整列（concept）
   排名       板块名称    板块代码       最新价      涨跌额   涨跌幅           总市值    换手率  上涨家数  下跌家数  领涨股票  领涨股票-涨跌幅 领涨股票-代码
0   1  昨日打二板以上表现  BK1645  71164.43  3371.97  4.97  2.636226e+10  17.59     2     0  首开股份      6.59  600376
1   2      自由贸易港  BK1765    825.83    24.73  3.09  5.992429e+11   1.21    22     4  海汽集团      9.99  603069

行业板块列表完整列（industry）
   排名  板块名称    板块代码      最新价    涨跌额   涨跌幅           总市值   换手率  上涨家数  下跌家数  领涨股票  领涨股票-涨跌幅 领涨股票-代码
0   1  公用事业  BK0427  8482.18  91.58  1.09  4.119780e+12  1.11   104    29  露笑科技     10.04  002617
1   2  交通运输  BK1210  2319.98  18.52  0.80  3.267602e+12  0.69    88    33  海汽集团      9.99  603069
```
