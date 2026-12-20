# A 股全字段实时列表接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_list_full/stock_list_full_em.py`

## 接口名称

`stock_list_full_em` / `df_stock_list_full_em`：A 股实时列表完整上游列（序号、估值、市值、涨速与多周期涨跌幅，支持市场范围筛选）

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#hs_a_board>

## 描述

查询沪深京 A 股实时列表的完整上游输出列，覆盖全市场与沪/深/北/科创/创业/新股/ST 范围。走 `push2` 的 `clist` 端点，`fltt=2`（价格、涨跌幅、估值与市值均为原值），显式请求 `f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f14,f15,f16,f17,f18,f20,f21,f22,f23,f24,f25`；返回 `StockListFullPage`，每条含序号、代码、名称、最新价、涨跌幅、涨跌额、成交量、成交额、振幅、最高、最低、今开、昨收、量比、换手率、市盈率-动态、市净率、总市值、流通市值、涨速、5分钟涨跌、60日涨跌幅、年初至今涨跌幅。序号按请求页码与页内位置连续编号（从 1 起）；成交量单位为手、成交额与市值为元。

## 限量 / 参数规则

默认 20 条/页，上游单页硬上限 100；单页取数，不自动翻页，调用方通过 `page` / `size` 自行翻页。`scope` 支持 `all` / `sh` / `sz` / `bj` / `kc` / `cy` / `new` / `st`，未知回退 `all`；`sort` 必须是上游 `f*` 排序字段（默认 `f12`，新股上游默认 `f26`）；`size` 必须在 1–100 之间。`new` / `st` 使用上游标记过滤，范围口径与既有 `stock_list_em` 的 scope 一致。上游对境外 IP 封禁 / 限流，本接口已内置代理池 + 自动换 IP 重试。

当页码超出总页数或板块无匹配时，上游返回 `rc=102` 且 `data=null`，本接口视为空页（`total=0`、`items=()`，DataFrame 保留列头）并直接返回，不换 IP 重试。

## 输入参数 `StockListFullQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `scope` | `str` | 否 | `"all"` | 范围：all 全部 / sh 沪市 / sz 深市 / bj 北交所 / kc 科创板 / cy 创业板 / new 新股 / st 风险警示，未知回退 all |
| `sort` | `str` | 否 | `"f12"` | 排序字段（上游 f* 字段名；新股上游默认 f26） |
| `page` | `int` | 否 | `1` | 页码，从 1 起 |
| `size` | `int` | 否 | `20` | 每页条数，1–100 |

## 输出参数 `StockListFullPage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `total` | `int` | — | A 股快照总数 |
| `items` | `tuple[StockListFullItem, ...]` | — | 本页 A 股全字段实时列表 |

`StockListFullItem` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `sequence` | `int` | — | 序号（按 page/size 从 1 起连续编号） |
| `code` | `str` | — | 代码（f12） |
| `name` | `str` | — | 名称（f14） |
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
| `volume_ratio` | `float \| None` | — | 量比（f10） |
| `turnover_rate` | `float \| None` | % | 换手率（f8） |
| `pe_dynamic` | `float \| None` | 倍 | 市盈率-动态（f9） |
| `pb` | `float \| None` | 倍 | 市净率（f23） |
| `total_market_cap` | `float \| None` | 元 | 总市值（f20） |
| `float_market_cap` | `float \| None` | 元 | 流通市值（f21） |
| `speed` | `float \| None` | % | 涨速（f22） |
| `change_5min` | `float \| None` | % | 5分钟涨跌（f11） |
| `change_60d` | `float \| None` | % | 60日涨跌幅（f24） |
| `change_ytd` | `float \| None` | % | 年初至今涨跌幅（f25） |

## 接口示例（领域模型）

```python
from em import stock_list_full_em
from em.domain.queries import StockListFullQuery

page = stock_list_full_em(StockListFullQuery(scope="all", sort="f12", size=3))
print(page.total)
for item in page.items:
    print(item.sequence, item.code, item.name, item.price, item.pe_dynamic)
```

## 数据示例（领域模型）

```text
A 股全字段实时列表（all）
total: 5937
StockListFullItem(sequence=1, code='920992', name='中科美菱', price=9.47, change_pct=-0.94, change=-0.09, volume=5723.0, turnover=5490310.14, amplitude=2.72, high=9.7, low=9.44, open=9.57, pre_close=9.56, volume_ratio=1.18, turnover_rate=1.17, pe_dynamic=66.84, pb=1.46, total_market_cap=916041945.0, float_market_cap=464193670.0, speed=0.0, change_5min=0.0, change_60d=-14.45, change_ytd=-45.26)
StockListFullItem(sequence=2, code='920985', name='海泰新能', price=3.92, change_pct=-1.51, change=-0.06, volume=13907.0, turnover=5517821.44, amplitude=4.02, high=4.06, low=3.9, open=4.03, pre_close=3.98, volume_ratio=1.16, turnover_rate=0.63, pe_dynamic=-3.84, pb=2.86, total_market_cap=1213146704.0, float_market_cap=859726007.0, speed=-0.51, change_5min=-0.51, change_60d=-12.69, change_ytd=-45.48)
```

## 接口示例（DataFrame）

```python
from em import df_stock_list_full_em
from em.domain.queries import StockListFullQuery

df = df_stock_list_full_em(StockListFullQuery(scope="all", sort="f12", size=3))
```

`df_stock_list_full_em` 默认输出完整中文列，支持 `columns` 覆盖列名，空结果保留列头。

## 数据示例（DataFrame）

```text
A 股全字段实时列表（all）
   序号      代码    名称   最新价   涨跌幅   涨跌额      成交量         成交额    振幅    最高    最低    今开    昨收    量比   换手率  市盈率-动态   市净率           总市值         流通市值    涨速  5分钟涨跌  60日涨跌幅  年初至今涨跌幅
0   1  920992  中科美菱  9.47 -0.94 -0.09   5723.0  5490310.14  2.72  9.70  9.44  9.57  9.56  1.18  1.17   66.84  1.46  9.160419e+08  464193670.0  0.00   0.00  -14.45   -45.26
1   2  920985  海泰新能  3.92 -1.51 -0.06  13907.0  5517821.44  4.02  4.06  3.90  4.03  3.98  1.16  0.63   -3.84  2.86  1.213147e+09  859726007.0 -0.51  -0.51  -12.69   -45.48
```
