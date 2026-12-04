# 机构买卖每日统计接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_institution/billboard_institution_em.py`

## 接口名称

`billboard_institution_em` / `df_billboard_institution_em`：机构买卖每日统计（按上榜日期区间取有机构席位参与的上榜记录）

## 目标地址

- <https://data.eastmoney.com/stock/jgmmtj.html>

## 描述

按上榜日期区间取有机构席位参与的上榜记录：买卖机构数、机构买入 / 卖出 / 净买额、上榜后涨跌幅。对应 akshare `stock_lhb_jgmmtj_em`（`RPT_ORGANIZATION_TRADE_DETAILS`）。走数据中心报表，单页最多 500 条，本接口自动翻完全部页，返回 `ReportPage`。只请求用得到的列、查无数据返回空结果、查询写错抛 `QueryRejectedError`、翻页条数校验等公共处理见 [billboard_detail_em.md](./billboard_detail_em.md)。

## 日期规则

- 日期为 `YYYYMMDD`。格式或日期不对在本地直接抛 `ValueError`。
- **都留空**：取最近一个有机构席位上榜的交易日（先查一次最新上榜日，多 1 个请求）。
- **只给 `start_date`**：取到北京时间今天。**只给 `end_date`**：只取那一天。
- 周末、节假日没有龙虎榜，单取这类日期返回 `total=0` 的空结果。

## 字段处理

- **同一只股票同一天可能有多条记录**：因多个原因上榜时，每个原因一条，各按自己的上榜原因统计机构数、金额与统计区间的成交额（`turnover`）。实测 2026-11-11 共 52 条，其中 6 只股票各有多条。**按条直接相加会重复计算。**
- 金额单位为元。`float_market_cap` 上游给亿元，已换算成元。
- `net_buy_ratio` 单位为 %：机构净买额 / 市场总成交额。
- `market` 由上游 `SECUCODE` 后缀得出，可连同 `code` 直接传给 `stock_kline_em`。
- 上榜后 N 日涨跌幅（`change_after_*`）未到期时为 `None`。
- 排序同 akshare：机构净买额、上榜日倒序，代码升序。本报表没有 `TRADE_ID`，末尾补上榜原因（`EXPLANATION`），同股同日多条时翻页顺序也稳定。

## 输入参数 `BillboardInstitutionQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `start_date` | `str \| None` | 否 | `None` | 起始日期 YYYYMMDD；起止都留空取最近一个有数据的交易日，只给起始取到今天 |
| `end_date` | `str \| None` | 否 | `None` | 结束日期 YYYYMMDD；只给结束日期时只取那一天 |

## 输出参数 `ReportPage[BillboardInstitutionTrade]`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `total` | `int` | 上游报告的条数，通常等于 len(items) |
| `items` | `tuple[BillboardInstitutionTrade, ...]` | 全部记录，保持上游排序 |

`BillboardInstitutionTrade` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 股票代码（`SECURITY_CODE`） |
| `name` | `str` | — | 股票简称（`SECURITY_NAME_ABBR`） |
| `market` | `str \| None` | — | 市场：sh / sz / bj，可连同 code 传给 stock_kline_em（`SECUCODE`） |
| `trade_date` | `str \| None` | — | 上榜日 YYYY-MM-DD（`TRADE_DATE`） |
| `reason` | `str \| None` | — | 上榜原因（同股同日多个原因时为多条记录，各自统计，不能相加）（`EXPLANATION`） |
| `close` | `float \| None` | 元 | 收盘价（`CLOSE_PRICE`） |
| `change_pct` | `float \| None` | % | 涨跌幅（`CHANGE_RATE`） |
| `buy_institutions` | `int \| None` | 家 | 买方机构数（`BUY_TIMES`） |
| `sell_institutions` | `int \| None` | 家 | 卖方机构数（`SELL_TIMES`） |
| `institution_buy` | `float \| None` | 元 | 机构买入总额（`BUY_AMT`） |
| `institution_sell` | `float \| None` | 元 | 机构卖出总额（`SELL_AMT`） |
| `institution_net_buy` | `float \| None` | 元 | 机构买入净额（`NET_BUY_AMT`） |
| `turnover` | `float \| None` | 元 | 市场总成交额（`ACCUM_AMOUNT`） |
| `net_buy_ratio` | `float \| None` | % | 机构净买额占总成交额比（`RATIO`） |
| `turnover_rate` | `float \| None` | % | 换手率（`TURNOVERRATE`） |
| `float_market_cap` | `float \| None` | 元 | 流通市值（上游亿元，已换算）（`FREECAP`） |
| `change_after_1d` | `float \| None` | % | 上榜后 1 日涨跌幅（未到期为 None）（`D1_CLOSE_ADJCHRATE`） |
| `change_after_2d` | `float \| None` | % | 上榜后 2 日涨跌幅（`D2_CLOSE_ADJCHRATE`） |
| `change_after_3d` | `float \| None` | % | 上榜后 3 日涨跌幅（`D3_CLOSE_ADJCHRATE`） |
| `change_after_5d` | `float \| None` | % | 上榜后 5 日涨跌幅（`D5_CLOSE_ADJCHRATE`） |
| `change_after_10d` | `float \| None` | % | 上榜后 10 日涨跌幅（`D10_CLOSE_ADJCHRATE`） |

## DataFrame 列

`df_billboard_institution_em` 的列对齐 akshare `stock_lhb_jgmmtj_em`，并在“名称”后加“市场”，末尾加上榜后 1 / 2 / 3 / 5 / 10 日涨跌幅。akshare 的“序号”列不输出。列顺序：代码 / 名称 / 市场 / 收盘价 / 涨跌幅 / 买方机构数 / 卖方机构数 / 机构买入总额 / 机构卖出总额 / 机构买入净额 / 市场总成交额 / 机构净买额占总成交额比 / 换手率 / 流通市值 / 上榜原因 / 上榜日期 / 上榜后1日 / 上榜后2日 / 上榜后3日 / 上榜后5日 / 上榜后10日。

## 接口示例（领域模型）

```python
from em import billboard_institution_em
from em.domain.queries import BillboardInstitutionQuery

page = billboard_institution_em(BillboardInstitutionQuery("20261111", "20261111"))
print(page.total)
for t in page.items[:5]:
    print(t.trade_date, t.code, t.name, t.buy_institutions, t.institution_net_buy)
```

## 数据示例（领域模型）

```
total: 2
BillboardInstitutionTrade(code='688836', name='宇树科技', market='sh', trade_date='2026-10-26', reason='有价格涨跌幅限制的连续3个交易日内收盘价格涨幅偏离值累计达到30%的证券', close=672.0, change_pct=7.6923, buy_institutions=1, sell_institutions=0, institution_buy=553323921.87, institution_sell=0.0, institution_net_buy=553323921.87, turnover=15127914600.0, net_buy_ratio=3.65763514999, turnover_rate=37.7152, float_market_cap=20219000000.0, change_after_1d=-4.76785714, change_after_2d=3.55654762, change_after_3d=-1.43005952, change_after_5d=-1.46279762, change_after_10d=6.54761905)
BillboardInstitutionTrade(code='688836', name='宇树科技', market='sh', trade_date='2026-10-26', reason='有价格涨跌幅限制的日换手率达到30%的前五只证券', close=672.0, change_pct=7.6923, buy_institutions=2, sell_institutions=0, institution_buy=249064990.53, institution_sell=0.0, institution_net_buy=249064990.53, turnover=7464759700.0, net_buy_ratio=3.336543981851, turnover_rate=37.7152, float_market_cap=20219000000.0, change_after_1d=-4.76785714, change_after_2d=3.55654762, change_after_3d=-1.43005952, change_after_5d=-1.46279762, change_after_10d=6.54761905)
```

## 接口示例（`DataFrame`，akshare 风格中文列名）

```python
from em import df_billboard_institution_em
from em.domain.queries import BillboardInstitutionQuery

df = df_billboard_institution_em(BillboardInstitutionQuery("20261111", "20261111"))
```

## 数据示例（`DataFrame`）

```
       代码    名称  市场    收盘价     涨跌幅  买方机构数  卖方机构数        机构买入总额  机构卖出总额        机构买入净额        市场总成交额  机构净买额占总成交额比      换手率          流通市值                                  上榜原因        上榜日期     上榜后1日     上榜后2日    上榜后3日     上榜后5日    上榜后10日
0  688836  宇树科技  sh  672.0  7.6923      1      0  5.533239e+08     0.0  5.533239e+08  1.512791e+10     3.657635  37.7152  2.021900e+10  有价格涨跌幅限制的连续3个交易日内收盘价格涨幅偏离值累计达到30%的证券  2026-10-26 -4.767857  3.556548 -1.43006 -1.462798  6.547619
1  688836  宇树科技  sh  672.0  7.6923      2      0  2.490650e+08     0.0  2.490650e+08  7.464760e+09     3.336544  37.7152  2.021900e+10              有价格涨跌幅限制的日换手率达到30%的前五只证券  2026-10-26 -4.767857  3.556548 -1.43006 -1.462798  6.547619
```
