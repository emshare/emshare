# 港股全字段实时列表接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/hk_market/hk_stock_list_full/hk_stock_list_full_em.py`

## 接口名称

`hk_stock_list_full_em` / `df_hk_stock_list_full_em`：港股实时列表完整上游列（序号、代码、名称、最新价、涨跌、开高低收、成交量与成交额）

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#hk_stocks>

## 描述

查询港股实时列表的完整上游输出列，覆盖全部港股与港股主板/创业板范围。走 `push2` 的 `clist` 端点，`fltt=2`（价格为港元原值，成交量单位为股），显式请求 `f2,f3,f4,f5,f6,f12,f14,f15,f16,f17,f18`；返回 `HkStockListFullPage`，每条含序号、代码、名称、最新价、涨跌额、涨跌幅、今开、最高、最低、昨收、成交量、成交额。序号按请求页码与页内位置连续编号（从 1 起）。上游数据有 15 分钟延时。

## 限量 / 参数规则

默认 20 条/页，上游单页硬上限 100；单页取数，不自动翻页，调用方通过 `page` / `size` 自行翻页。`scope` 支持 `all`（主板 + 创业板 + ETF/基金 + 债券，对齐上游全量）/ `main`（主板）/ `gem`（创业板），未知回退 `all`；`sort` 必须是上游 `f*` 排序字段（默认 `f12`）；`size` 必须在 1–100 之间。与既有 `hk_stock_list_em` 相比，本入口 `all` 包含 ETF/基金与债券，且保留上游序号列；`main` 对应上游港股主板实时列表。上游对境外 IP 封禁 / 限流，本接口已内置代理池 + 自动换 IP 重试。

当页码超出总页数或板块无匹配时，上游返回 `rc=102` 且 `data=null`，本接口视为空页（`total=0`、`items=()`，DataFrame 保留列头）并直接返回，不换 IP 重试。

## 输入参数 `HkStockListFullQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `scope` | `str` | 否 | `"all"` | 范围：all 全部（主板 + 创业板 + ETF/基金 + 债券）/ main 主板 / gem 创业板，未知回退 all |
| `sort` | `str` | 否 | `"f12"` | 排序字段（上游 f* 字段名） |
| `page` | `int` | 否 | `1` | 页码，从 1 起 |
| `size` | `int` | 否 | `20` | 每页条数，1–100 |

## 输出参数 `HkStockListFullPage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `total` | `int` | — | 港股快照总数 |
| `items` | `tuple[HkStockListFullItem, ...]` | — | 本页港股全字段实时列表 |

`HkStockListFullItem` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `sequence` | `int` | — | 序号（按 page/size 从 1 起连续编号） |
| `code` | `str` | — | 代码（f12） |
| `name` | `str` | — | 名称（f14） |
| `price` | `float \| None` | 港元 | 最新价（f2） |
| `change` | `float \| None` | 港元 | 涨跌额（f4） |
| `change_pct` | `float \| None` | % | 涨跌幅（f3） |
| `open` | `float \| None` | 港元 | 今开（f17） |
| `high` | `float \| None` | 港元 | 最高（f15） |
| `low` | `float \| None` | 港元 | 最低（f16） |
| `pre_close` | `float \| None` | 港元 | 昨收（f18） |
| `volume` | `float \| None` | 股 | 成交量（f5，单位股） |
| `turnover` | `float \| None` | 港元 | 成交额（f6） |

## 接口示例（领域模型）

```python
from em import hk_stock_list_full_em
from em.domain.queries import HkStockListFullQuery

page = hk_stock_list_full_em(HkStockListFullQuery(scope="all", size=3))
print(page.total)
for item in page.items:
    print(item.sequence, item.code, item.name, item.price, item.turnover)
```

## 数据示例（领域模型）

```text
港股全字段实时列表（all）
total: 4762
HkStockListFullItem(sequence=1, code='89988', name='阿里巴巴-WR', price=69.3, change=-0.95, change_pct=-1.35, open=70.95, high=71.2, low=69.1, pre_close=70.25, volume=23100.0, turnover=1614250.0)
HkStockListFullItem(sequence=2, code='89888', name='百度集团-WR', price=51.5, change=-0.55, change_pct=-1.06, open=52.0, high=52.0, low=51.5, pre_close=52.05, volume=10050.0, turnover=521765.0)
```

## 接口示例（DataFrame）

```python
from em import df_hk_stock_list_full_em
from em.domain.queries import HkStockListFullQuery

df = df_hk_stock_list_full_em(HkStockListFullQuery(scope="all", size=3))
```

`df_hk_stock_list_full_em` 默认输出完整中文列，支持 `columns` 覆盖列名，空结果保留列头。

## 数据示例（DataFrame）

```text
港股全字段实时列表（all）
   序号     代码       名称   最新价   涨跌额   涨跌幅     今开    最高    最低     昨收      成交量        成交额
0   1  89988  阿里巴巴-WR  69.3 -0.95 -1.35  70.95  71.2  69.1  70.25  23100.0  1614250.0
1   2  89888  百度集团-WR  51.5 -0.55 -1.06  52.00  52.0  51.5  52.05  10050.0   521765.0
```
