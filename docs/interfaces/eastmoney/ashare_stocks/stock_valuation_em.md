# 个股历史估值

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_valuation/stock_valuation_em.py`

## 接口名称

`stock_valuation_em` / `df_stock_valuation_em`：单只 A 股历史市值、股本与估值指标（收盘价、PE/PB/PEG/PCF/PS）

## 目标地址

- <https://data.eastmoney.com/gzfx/detail/300766.html>

## 描述

查询指定 A 股的历史市值、股本和估值指标，按交易日期倒序返回全部可用记录。接口返回 `DataRecordPage`，自动翻完全部页。`start_date` / `end_date` 按交易日筛选，包含两端；两端留空取全部历史，只给起始日取到北京时间今天，只给结束日则只查该日。

记录身份按证券代码和交易日校验；遇到重复页、缺页或总数漂移时整轮重取一次，仍不完整抛 `IncompleteReportError`，最后一轮的领域记录保存在异常的 `partial` 中。

完整分页真网复核、字段缺失防护和质量检查见 [新增接口全量复核记录](../../../corporate-actions-revalidation-2026-12-07.md)。

## 输入参数 `StockValuationQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"300766"` | 6 位 A 股代码 |
| `start_date` | `str \| None` | 否 | `None` | 交易起始日 YYYYMMDD；只给起始取到北京时间今天；两端留空取全部历史 |
| `end_date` | `str \| None` | 否 | `None` | 交易结束日 YYYYMMDD；只给结束只查该日 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前 dataset 的领域字段顺序 |
| `total` | `int` | — | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | — | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `date` | `str \| None` | — | 数据日期 YYYY-MM-DD（`TRADE_DATE`） |
| `close` | `float \| None` | 元 | 当日收盘价（`CLOSE_PRICE`） |
| `change_pct` | `float \| None` | % | 当日涨跌幅（`CHANGE_RATE`） |
| `market_cap` | `float \| None` | 元 | 总市值（`TOTAL_MARKET_CAP`） |
| `float_market_cap` | `float \| None` | 元 | 流通市值（`NOTLIMITED_MARKETCAP_A`） |
| `total_shares` | `float \| None` | 股 | 总股本（`TOTAL_SHARES`） |
| `float_shares` | `float \| None` | 股 | 流通股本（`FREE_SHARES_A`） |
| `pe_ttm` | `float \| None` | — | 市盈率 TTM（`PE_TTM`） |
| `pe_static` | `float \| None` | — | 静态市盈率（`PE_LAR`） |
| `pb` | `float \| None` | — | 市净率（`PB_MRQ`） |
| `peg` | `float \| None` | — | PEG（`PEG_CAR`） |
| `pcf` | `float \| None` | — | 市现率（`PCF_OCF_TTM`） |
| `ps` | `float \| None` | — | 市销率（`PS_TTM`） |

## DataFrame 列

DataFrame 默认使用完整中文列，顺序与领域字段一致，可通过 `columns={"date": "交易日期"}` 改名；空结果保留列。数值为 `float | None`，日期为 `str | None`，格式 `YYYY-MM-DD`。

查询日期、代码等文本参数传入数字、布尔值、列表等错误类型会在创建 HTTP 客户端前抛 `ValueError`；可选文本参数只把 `None` 或空字符串视为留空。自定义列名不得彼此重名，也不得与保留的默认列名冲突，冲突时抛 `ValueError`，空结果同样校验。

## 接口示例（领域模型）

```python
from em import stock_valuation_em
from em.domain.queries import StockValuationQuery

print("历史估值")
page = stock_valuation_em(StockValuationQuery(code="300766"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("指定交易日区间估值")
page = stock_valuation_em(
    StockValuationQuery(code="300766", start_date="20261130", end_date="20261204")
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-07。[原始请求与响应](../../../../tests/fixtures/eastmoney/corporate_actions.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
历史估值
total: 1869
{'date': '2026-12-04', 'close': 19.37, 'change_pct': -5.419921875, 'market_cap': 8544000329.41, 'float_market_cap': 6932678696.06, 'total_shares': 441094493.0, 'float_shares': 357908038.0, 'pe_ttm': 796.19690612, 'pe_static': -244.18050739, 'pb': 5.42455579, 'peg': 62.025483780412, 'pcf': 110.05887326, 'ps': 13.97410099}
{'date': '2026-12-03', 'close': 20.48, 'change_pct': 1.99203187251, 'market_cap': 9033615216.64, 'float_market_cap': 7329956618.24, 'total_shares': 441094493.0, 'float_shares': 357908038.0, 'pe_ttm': 841.8230582, 'pe_static': -258.17329847, 'pb': 5.73541056, 'peg': 65.579861013039, 'pcf': 116.36580921, 'ps': 14.7748884}

指定交易日区间估值
total: 5
{'date': '2026-12-04', 'close': 19.37, 'change_pct': -5.419921875, 'market_cap': 8544000329.41, 'float_market_cap': 6932678696.06, 'total_shares': 441094493.0, 'float_shares': 357908038.0, 'pe_ttm': 796.19690612, 'pe_static': -244.18050739, 'pb': 5.42455579, 'peg': 62.025483780412, 'pcf': 110.05887326, 'ps': 13.97410099}
{'date': '2026-12-03', 'close': 20.48, 'change_pct': 1.99203187251, 'market_cap': 9033615216.64, 'float_market_cap': 7329956618.24, 'total_shares': 441094493.0, 'float_shares': 357908038.0, 'pe_ttm': 841.8230582, 'pe_static': -258.17329847, 'pb': 5.73541056, 'peg': 65.579861013039, 'pcf': 116.36580921, 'ps': 14.7748884}
```

## 接口示例（DataFrame）

```python
from em import df_stock_valuation_em
from em.domain.queries import StockValuationQuery

print("历史估值")
df = df_stock_valuation_em(StockValuationQuery(code="300766"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("指定交易日区间估值")
df = df_stock_valuation_em(
    StockValuationQuery(code="300766", start_date="20261130", end_date="20261204")
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
历史估值
           日期    收盘价       涨跌幅           总市值          流通市值          总股本         流通股本      市盈率TTM       静态市盈率       市净率        PEG         市现率        市销率
0  2026-12-04  19.37 -5.419922  8.544000e+09  6.932679e+09  441094493.0  357908038.0  796.196906 -244.180507  5.424556  62.025484  110.058873  13.974101
1  2026-12-03  20.48  1.992032  9.033615e+09  7.329957e+09  441094493.0  357908038.0  841.823058 -258.173298  5.735411  65.579861  116.365809  14.774888

指定交易日区间估值
           日期    收盘价       涨跌幅           总市值          流通市值          总股本         流通股本      市盈率TTM       静态市盈率       市净率        PEG         市现率        市销率
0  2026-12-04  19.37 -5.419922  8.544000e+09  6.932679e+09  441094493.0  357908038.0  796.196906 -244.180507  5.424556  62.025484  110.058873  13.974101
1  2026-12-03  20.48  1.992032  9.033615e+09  7.329957e+09  441094493.0  357908038.0  841.823058 -258.173298  5.735411  65.579861  116.365809  14.774888
```
