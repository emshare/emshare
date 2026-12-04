# 个股上榜统计接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_stock_stats/billboard_stock_stats_em.py`

## 接口名称

`billboard_stock_stats_em` / `df_billboard_stock_stats_em`：个股上榜统计（统计周期内各股的上榜次数与龙虎榜、机构买卖合计）

## 目标地址

- <https://data.eastmoney.com/stock/tradedetail.html>

## 描述

按统计周期取全部上过榜的股票，一只股票一行：上榜次数、龙虎榜买卖合计、机构席位买卖合计、近 1 / 3 / 6 个月与近 1 年涨跌幅。对应 akshare `stock_lhb_stock_statistic_em`（`RPT_BILLBOARD_TRADEALL`）。走数据中心报表，单页最多 500 条，本接口自动翻完全部页，返回 `ReportPage`。只请求用得到的列、查无数据返回空结果、查询写错抛 `QueryRejectedError`、翻页条数校验等公共处理见 [billboard_detail_em.md](./billboard_detail_em.md)。

## 统计周期

- `period` 取 `1mo` / `3mo` / `6mo` / `1y`，对应东财页面的“近一月 / 近三月 / 近六月 / 近一年”（上游 `STATISTICS_CYCLE` 为 `01` ~ `04`）。未知值回退 `1mo`。
- 只有这四个周期可选，不能指定起止日期。
- 周期列一并请求：上游对拼错的过滤字段静默忽略、返回整张表，而拼错的返回列会报 9501，借此把上游改名暴露出来。

## 字段处理

- 金额单位为元，涨跌幅单位为 %。
- `market` 由上游 `SECUCODE` 后缀得出（`000530.SZ` → `sz`），可连同 `code` 直接传给 `stock_kline_em`。
- `close` / `change_pct` 是最近上榜日（`latest_date`）当天的收盘价与涨跌幅，不是最新交易日的（实测 2026-11-13 抽 3 只最近上榜日较早的股票，与当日龙虎榜详情一致）。
- `institution_buy_times` / `institution_sell_times` 是机构席位出现的次数，不是机构家数。
- 排序同 akshare：上榜次数、最近上榜日倒序，代码升序。
- 实测 2026-11-13：近一月 653 只。

## 输入参数 `BillboardStockStatsQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `period` | `str` | 否 | `"1mo"` | 统计周期：1mo 近一月 / 3mo 近三月 / 6mo 近六月 / 1y 近一年，未知回退 1mo |

## 输出参数 `ReportPage[BillboardStockStats]`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `total` | `int` | 上游报告的条数，通常等于 len(items) |
| `items` | `tuple[BillboardStockStats, ...]` | 全部记录，保持上游排序 |

`BillboardStockStats` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 股票代码（`SECURITY_CODE`） |
| `name` | `str` | — | 股票简称（`SECURITY_NAME_ABBR`） |
| `market` | `str \| None` | — | 市场：sh / sz / bj，可连同 code 传给 stock_kline_em（`SECUCODE`） |
| `latest_date` | `str \| None` | — | 最近上榜日 YYYY-MM-DD（`LATEST_TDATE`） |
| `close` | `float \| None` | 元 | 收盘价（`CLOSE_PRICE`） |
| `change_pct` | `float \| None` | % | 涨跌幅（`CHANGE_RATE`） |
| `billboard_times` | `int \| None` | 次 | 上榜次数（`BILLBOARD_TIMES`） |
| `net_buy` | `float \| None` | 元 | 龙虎榜净买额（`BILLBOARD_NET_BUY`） |
| `buy` | `float \| None` | 元 | 龙虎榜买入额（`BILLBOARD_BUY_AMT`） |
| `sell` | `float \| None` | 元 | 龙虎榜卖出额（`BILLBOARD_SELL_AMT`） |
| `billboard_turnover` | `float \| None` | 元 | 龙虎榜总成交额（`BILLBOARD_DEAL_AMT`） |
| `institution_buy_times` | `int \| None` | 次 | 买方机构次数（`ORG_BUY_TIMES`） |
| `institution_sell_times` | `int \| None` | 次 | 卖方机构次数（`ORG_SELL_TIMES`） |
| `institution_net_buy` | `float \| None` | 元 | 机构买入净额（`ORG_NET_BUY`） |
| `institution_buy` | `float \| None` | 元 | 机构买入总额（`ORG_BUY_AMT`） |
| `institution_sell` | `float \| None` | 元 | 机构卖出总额（`ORG_SELL_AMT`） |
| `change_1mo` | `float \| None` | % | 近 1 个月涨跌幅（`IPCT1M`） |
| `change_3mo` | `float \| None` | % | 近 3 个月涨跌幅（`IPCT3M`） |
| `change_6mo` | `float \| None` | % | 近 6 个月涨跌幅（`IPCT6M`） |
| `change_1y` | `float \| None` | % | 近 1 年涨跌幅（`IPCT1Y`） |

## DataFrame 列

`df_billboard_stock_stats_em` 的列对齐 akshare `stock_lhb_stock_statistic_em`，并在“名称”后加“市场”。akshare 的“序号”列不输出。列顺序：代码 / 名称 / 市场 / 最近上榜日 / 收盘价 / 涨跌幅 / 上榜次数 / 龙虎榜净买额 / 龙虎榜买入额 / 龙虎榜卖出额 / 龙虎榜总成交额 / 买方机构次数 / 卖方机构次数 / 机构买入净额 / 机构买入总额 / 机构卖出总额 / 近1个月涨跌幅 / 近3个月涨跌幅 / 近6个月涨跌幅 / 近1年涨跌幅。

## 接口示例（领域模型）

```python
from em import billboard_stock_stats_em
from em.domain.queries import BillboardStockStatsQuery

page = billboard_stock_stats_em(BillboardStockStatsQuery(period="1mo"))
print(page.total)
for s in page.items[:5]:
    print(s.code, s.name, s.billboard_times, s.net_buy, s.institution_net_buy)
```

## 数据示例（领域模型）

```
total: 660
BillboardStockStats(code='000530', name='冰山冷热', market='sz', latest_date='2026-11-11', close=11.28, change_pct=7.1225, billboard_times=23, net_buy=331420685.06, buy=5509563110.57, sell=5178142425.51, billboard_turnover=10687705536.08, institution_buy_times=81, institution_sell_times=81, institution_net_buy=159776200.24, institution_buy=2793846487.92, institution_sell=2634070287.68, change_1mo=111.63227017, change_3mo=123.80952381, change_6mo=87.40793121, change_1y=59.80928777)
BillboardStockStats(code='002343', name='慈文传媒', market='sz', latest_date='2026-11-11', close=9.7, change_pct=3.9657, billboard_times=21, net_buy=-85747416.19, buy=4193107871.61, sell=4278855287.8, billboard_turnover=8471963159.41, institution_buy_times=67, institution_sell_times=63, institution_net_buy=105522595.57, institution_buy=1845692205.0, institution_sell=1740169609.43, change_1mo=59.53947368, change_3mo=85.46845124, change_6mo=53.48101266, change_1y=19.75308642)
```

## 接口示例（`DataFrame`，akshare 风格中文列名）

```python
from em import df_billboard_stock_stats_em
from em.domain.queries import BillboardStockStatsQuery

df = df_billboard_stock_stats_em(BillboardStockStatsQuery(period="1mo"))
```

## 数据示例（`DataFrame`）

```
       代码    名称  市场       最近上榜日    收盘价     涨跌幅  上榜次数        龙虎榜净买额        龙虎榜买入额        龙虎榜卖出额       龙虎榜总成交额  买方机构次数  卖方机构次数        机构买入净额        机构买入总额        机构卖出总额     近1个月涨跌幅     近3个月涨跌幅    近6个月涨跌幅     近1年涨跌幅
0  000530  冰山冷热  sz  2026-11-11  11.28  7.1225    23  3.314207e+08  5.509563e+09  5.178142e+09  1.068771e+10      81      81  1.597762e+08  2.793846e+09  2.634070e+09  111.632270  123.809524  87.407931  59.809288
1  002343  慈文传媒  sz  2026-11-11   9.70  3.9657    21 -8.574742e+07  4.193108e+09  4.278855e+09  8.471963e+09      67      63  1.055226e+08  1.845692e+09  1.740170e+09   59.539474   85.468451  53.481013  19.753086
```
