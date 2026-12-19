# 千股千评接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_comment/stock_comment_em.py`

## 接口名称

`stock_comment_em` / `df_stock_comment_em`：千股千评：市场横截面、参与意愿、关注指数、历史评分与机构参与度；由 dataset 和 code 选择口径

## 目标地址

- <https://data.eastmoney.com/stockcomment/>

## 描述

查询东方财富千股千评：`market` 市场横截面、`desire` 市场参与意愿、`focus` 用户关注指数、`score` 历史评分、`institution` 机构参与度。数据来自东方财富数据中心，返回 `DataRecordPage`；市场横截面按 500 条/页自动翻页，其余按代码查询并取完上游返回的全部记录。机构参与度统一为百分数；参与意愿只覆盖最近 5 个交易日。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `market` | 市场横截面 | 无筛选，全市场 5212 只、11 页（pageSize=500） |
| `desire` | 市场参与意愿 | 必须提供 6 位 A 股代码；上游只返回最近 5 个交易日 |
| `focus` | 用户关注指数 | 必须提供 6 位 A 股代码；返回 30 个交易日 |
| `score` | 历史评分 | 必须提供 6 位 A 股代码；返回 30 个交易日 |
| `institution` | 机构参与度 | 必须提供 6 位 A 股代码；返回 44 个交易日 |

## 限量 / 参数规则

市场横截面每页 500 条自动翻页；参与意愿/关注指数/评分/机构参与度按上游返回条数取全。`dataset` 只接受上述五个值，除 `market` 外必须提供 6 位 A 股代码。机构参与度是东财专题指标，不是已披露机构持股比例。

## 输入参数 `StockCommentQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"market"` | market 市场横截面（无需 code）/ desire 参与意愿 / focus 关注指数 / score 历史评分 / institution 机构参与度 |
| `code` | `str \| None` | 否 | `None` | 6 位 A 股代码；除 market 外必填 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：market 31 列、desire 7 列、focus 9 列、score 6 列、institution 31 列，顺序与 `fields` 一致。金额为元、涨跌幅/换手率/机构参与度为百分数；空结果仍保留全部列头。传 `columns={"code": "股票代码"}` 可按领域字段覆盖列名，未指定列保持默认中文名。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成；机构参与度已统一为百分数。

### market

报表：`RPT_DMSK_TS_STOCKNEW`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `security_inner_code` | `SECURITY_INNER_CODE` | — | 内部代码 |
| `code` | `SECURITY_CODE` | — | 代码 |
| `secucode` | `SECUCODE` | — | 证券代码 |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `name` | `SECURITY_NAME_ABBR` | — | 名称 |
| `superdeal_inflow` | `SUPERDEAL_INFLOW` | 元 | 超大单流入额 |
| `superdeal_outflow` | `SUPERDEAL_OUTFLOW` | 元 | 超大单流出额 |
| `prime_inflow` | `PRIME_INFLOW` | 元 | 主力净流入额 |
| `close` | `CLOSE_PRICE` | 元 | 最新价 |
| `change_pct` | `CHANGE_RATE` | % | 涨跌幅 |
| `trade_market_code` | `TRADE_MARKET_CODE` | — | 交易市场代码 |
| `turnover_rate` | `TURNOVERRATE` | % | 换手率 |
| `prime_cost` | `PRIME_COST` | 元 | 主力成本 |
| `pe_dynamic` | `PE_DYNAMIC` | 倍 | 动态市盈率 |
| `prime_cost_20d` | `PRIME_COST_20DAYS` | 元 | 20 日主力成本 |
| `prime_cost_60d` | `PRIME_COST_60DAYS` | 元 | 60 日主力成本 |
| `institution_participation_pct` | `ORG_PARTICIPATE` | % | 东财专题机构参与度 |
| `participation_type` | `PARTICIPATE_TYPE` | — | 参与类型 |
| `bigdeal_inflow` | `BIGDEAL_INFLOW` | 元 | 大单流入额 |
| `bigdeal_outflow` | `BIGDEAL_OUTFLOW` | 元 | 大单流出额 |
| `buy_superdeal_ratio` | `BUY_SUPERDEAL_RATIO` | — | 买入超大单占比 |
| `buy_bigdeal_ratio` | `BUY_BIGDEAL_RATIO` | — | 买入大单占比 |
| `ratio` | `RATIO` | — | 主买占比 |
| `ratio_3d` | `RATIO_3DAYS` | — | 3 日主买占比 |
| `ratio_50d` | `RATIO_50DAYS` | — | 50 日主买占比 |
| `total_score` | `TOTALSCORE` | 分 | 综合得分 |
| `rank_change` | `RANK_UP` | 名 | 排名较昨日变动 |
| `rank` | `RANK` | 名 | 目前排名 |
| `focus` | `FOCUS` | 分 | 关注指数 |
| `security_type_code` | `SECURITY_TYPE_CODE` | — | 证券类型代码 |
| `listing_state` | `LISTING_STATE` | — | 上市状态 |

### desire

报表：`RPT_STOCK_PARTICIPATION`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `security_inner_code` | `SECURITY_INNER_CODE` | — | 内部代码 |
| `code` | `SECURITY_CODE` | — | 代码 |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `participation_wish` | `PARTICIPATION_WISH` | % | 参与意愿 |
| `participation_wish_5d` | `PARTICIPATION_WISH_5DAYS` | % | 5 日平均参与意愿 |
| `participation_wish_change` | `PARTICIPATION_WISH_CHANGE` | 百分点 | 参与意愿变化 |
| `participation_wish_5d_change` | `PARTICIPATION_WISH_5DAYSCHANGE` | 百分点 | 5 日平均变化 |

### focus

报表：`RPT_STOCK_MARKETFOCUS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码 |
| `code` | `SECURITY_CODE` | — | 代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 名称 |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `market_focus` | `MARKET_FOCUS` | 分 | 关注指数 |
| `market_focus_rank` | `MARKET_FOCUS_RANK` | 名 | 关注指数排名 |
| `total_market` | `TOTAL_MARKET` | 只 | 全市场股票数 |
| `market_focus_change` | `MARKET_FOCUS_CHANGE` | 名 | 排名变化 |
| `close` | `CLOSE_PRICE` | 元 | 最新价 |

### score

报表：`RPT_STOCK_HISTORYMARK`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码 |
| `code` | `SECURITY_CODE` | — | 代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 名称 |
| `diagnose_date` | `DIAGNOSE_DATE` | — | 诊断日期 |
| `close` | `CLOSE` | 元 | 收盘价 |
| `total_score` | `TOTAL_SCORE` | 分 | 评分 |

### institution

报表：`RPT_DMSK_TS_STOCKEVALUATE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `security_inner_code` | `SECURITY_INNER_CODE` | — | 内部代码 |
| `code` | `SECURITY_CODE` | — | 代码 |
| `secucode` | `SECUCODE` | — | 证券代码 |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `name` | `SECURITY_NAME_ABBR` | — | 名称 |
| `superdeal_inflow` | `SUPERDEAL_INFLOW` | 元 | 超大单流入额 |
| `superdeal_outflow` | `SUPERDEAL_OUTFLOW` | 元 | 超大单流出额 |
| `prime_inflow` | `PRIME_INFLOW` | 元 | 主力净流入额 |
| `close` | `CLOSE_PRICE` | 元 | 最新价 |
| `change_pct` | `CHANGE_RATE` | % | 涨跌幅 |
| `trade_market_code` | `TRADE_MARKET_CODE` | — | 交易市场代码 |
| `turnover_rate` | `TURNOVERRATE` | % | 换手率 |
| `prime_cost` | `PRIME_COST` | 元 | 主力成本 |
| `pe_dynamic` | `PE_DYNAMIC` | 倍 | 动态市盈率 |
| `prime_cost_20d` | `PRIME_COST_20DAYS` | 元 | 20 日主力成本 |
| `prime_cost_60d` | `PRIME_COST_60DAYS` | 元 | 60 日主力成本 |
| `institution_participation_pct` | `ORG_PARTICIPATE` | % | 东财专题机构参与度 |
| `participation_type` | `PARTICIPATE_TYPE` | — | 参与类型 |
| `bigdeal_inflow` | `BIGDEAL_INFLOW` | 元 | 大单流入额 |
| `bigdeal_outflow` | `BIGDEAL_OUTFLOW` | 元 | 大单流出额 |
| `buy_superdeal_ratio` | `BUY_SUPERDEAL_RATIO` | — | 买入超大单占比 |
| `buy_bigdeal_ratio` | `BUY_BIGDEAL_RATIO` | — | 买入大单占比 |
| `ratio` | `RATIO` | — | 主买占比 |
| `ratio_3d` | `RATIO_3DAYS` | — | 3 日主买占比 |
| `ratio_50d` | `RATIO_50DAYS` | — | 50 日主买占比 |
| `total_score` | `TOTALSCORE` | 分 | 综合得分 |
| `rank_change` | `RANK_UP` | 名 | 排名较昨日变动 |
| `rank` | `RANK` | 名 | 目前排名 |
| `focus` | `FOCUS` | 分 | 关注指数 |
| `security_type_code` | `SECURITY_TYPE_CODE` | — | 证券类型代码 |
| `participation_type_cn` | `PARTICIPATE_TYPE_CN` | — | 参与类型中文 |

## 接口示例（领域模型）

```python
from em import stock_comment_em
from em.domain.queries import StockCommentQuery

print("千股千评市场横截面（market）")
page = stock_comment_em(StockCommentQuery(dataset="market"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("市场参与意愿（desire）")
page = stock_comment_em(StockCommentQuery(dataset="desire", code="600000"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("用户关注指数（focus）")
page = stock_comment_em(StockCommentQuery(dataset="focus", code="600000"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("历史评分（score）")
page = stock_comment_em(StockCommentQuery(dataset="score", code="600000"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("机构参与度（institution）")
page = stock_comment_em(StockCommentQuery(dataset="institution", code="600000"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-13。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_comment_live.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
千股千评市场横截面（market）
total: 5212
{'security_inner_code': '1000001536', 'code': '000001', 'secucode': '000001.SZ', 'trade_date': '2026-12-11', 'name': '平安银行', 'superdeal_inflow': 321226544.0, 'superdeal_outflow': 528315392.0, 'prime_inflow': -207382912.0, 'close': 12.1, 'change_pct': 0.08, 'trade_market_code': '069001002001', 'turnover_rate': 0.9, 'prime_cost': 12.068966623621, 'pe_dynamic': 4.49, 'prime_cost_20d': 12.194244619603, 'prime_cost_60d': 11.833581787456, 'institution_participation_pct': 49.33468, 'participation_type': '3', 'bigdeal_inflow': 728632880.0, 'bigdeal_outflow': 728926944.0, 'buy_superdeal_ratio': 0.1521, 'buy_bigdeal_ratio': 0.345, 'ratio': 0.4971, 'ratio_3d': 0.5021, 'ratio_50d': 0.470834, 'total_score': 70.39198488, 'rank_change': -141, 'rank': 509, 'focus': 90.0, 'security_type_code': '058001001', 'listing_state': '0'}
{'security_inner_code': '1000001543', 'code': '000002', 'secucode': '000002.SZ', 'trade_date': '2026-12-11', 'name': '万  科Ａ', 'superdeal_inflow': 154762519.0, 'superdeal_outflow': 421025888.0, 'prime_inflow': -362648889.0, 'close': 3.03, 'change_pct': -4.72, 'trade_market_code': '069001002001', 'turnover_rate': 5.37, 'prime_cost': 3.071538464877, 'pe_dynamic': -1.13, 'prime_cost_20d': 3.006399164228, 'prime_cost_60d': 3.476310910089, 'institution_participation_pct': 35.55648, 'participation_type': '2', 'bigdeal_inflow': 342750064.0, 'bigdeal_outflow': 439135584.0, 'buy_superdeal_ratio': 0.0965, 'buy_bigdeal_ratio': 0.2137, 'ratio': 0.3102, 'ratio_3d': 0.4039, 'ratio_50d': 0.396474, 'total_score': 55.68563814, 'rank_change': -3298, 'rank': 4323, 'focus': 87.6, 'security_type_code': '058001001', 'listing_state': '0'}

市场参与意愿（desire）
total: 5
{'security_inner_code': '1000002165', 'code': '600000', 'trade_date': '2026-12-11', 'participation_wish': 50.15, 'participation_wish_5d': 51.21, 'participation_wish_change': 1.0, 'participation_wish_5d_change': 1.0}
{'security_inner_code': '1000002165', 'code': '600000', 'trade_date': '2026-12-10', 'participation_wish': 50.15, 'participation_wish_5d': 51.47, 'participation_wish_change': -2.76, 'participation_wish_5d_change': 1.0}

用户关注指数（focus）
total: 30
{'secucode': '600000.SH', 'code': '600000', 'name': '浦发银行', 'trade_date': '2026-12-11', 'market_focus': 90.8, 'market_focus_rank': 139, 'total_market': 5224, 'market_focus_change': -39, 'close': 10.38}
{'secucode': '600000.SH', 'code': '600000', 'name': '浦发银行', 'trade_date': '2026-12-10', 'market_focus': 91.6, 'market_focus_rank': 100, 'total_market': 5225, 'market_focus_change': 30, 'close': 10.27}

历史评分（score）
total: 30
{'secucode': '600000.SH', 'code': '600000', 'name': '浦发银行', 'diagnose_date': '2026-11-02', 'close': 10.06, 'total_score': 69.17993256}
{'secucode': '600000.SH', 'code': '600000', 'name': '浦发银行', 'diagnose_date': '2026-11-03', 'close': 10.09, 'total_score': 69.04954255}

机构参与度（institution）
total: 44
{'security_inner_code': '1000002165', 'code': '600000', 'secucode': '600000.SH', 'trade_date': '2026-12-11', 'name': '浦发银行', 'superdeal_inflow': 92048838.0, 'superdeal_outflow': 56655725.0, 'prime_inflow': 42003831.0, 'close': 10.38, 'change_pct': 1.0711, 'trade_market_code': '069001001001', 'turnover_rate': 0.2, 'prime_cost': 10.356409818347, 'pe_dynamic': 6.3907609, 'prime_cost_20d': 10.496859580821, 'prime_cost_60d': 9.91653424726, 'institution_participation_pct': 37.6114, 'participation_type': '2', 'bigdeal_inflow': 172429372.0, 'bigdeal_outflow': 165818654.0, 'buy_superdeal_ratio': 0.1335, 'buy_bigdeal_ratio': 0.25, 'ratio': 0.3835, 'ratio_3d': 0.382266666667, 'ratio_50d': 0.34842, 'total_score': None, 'rank_change': None, 'rank': None, 'focus': None, 'security_type_code': '058001001', 'participation_type_cn': '中度控盘'}
{'security_inner_code': '1000002165', 'code': '600000', 'secucode': '600000.SH', 'trade_date': '2026-12-10', 'name': '浦发银行', 'superdeal_inflow': 84141269.0, 'superdeal_outflow': 74618947.0, 'prime_inflow': 27135542.0, 'close': 10.27, 'change_pct': -0.4845, 'trade_market_code': '069001001001', 'turnover_rate': 0.1686, 'prime_cost': 10.281860877014, 'pe_dynamic': 6.32303607, 'prime_cost_20d': 10.494472187297, 'prime_cost_60d': 9.901390398117, 'institution_participation_pct': 38.92712, 'participation_type': '2', 'bigdeal_inflow': 151711722.0, 'bigdeal_outflow': 134098502.0, 'buy_superdeal_ratio': 0.1457, 'buy_bigdeal_ratio': 0.2628, 'ratio': 0.4085, 'ratio_3d': 0.383866666667, 'ratio_50d': 0.349306, 'total_score': None, 'rank_change': None, 'rank': None, 'focus': None, 'security_type_code': '058001001', 'participation_type_cn': '中度控盘'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_comment_em
from em.domain.queries import StockCommentQuery

print("千股千评市场横截面（market）")
df = df_stock_comment_em(StockCommentQuery(dataset="market"))
print(df.to_string(na_rep="None"))

print()
print("市场参与意愿（desire）")
df = df_stock_comment_em(StockCommentQuery(dataset="desire", code="600000"))
print(df.to_string(na_rep="None"))

print()
print("用户关注指数（focus）")
df = df_stock_comment_em(StockCommentQuery(dataset="focus", code="600000"))
print(df.to_string(na_rep="None"))

print()
print("历史评分（score）")
df = df_stock_comment_em(StockCommentQuery(dataset="score", code="600000"))
print(df.to_string(na_rep="None"))

print()
print("机构参与度（institution）")
df = df_stock_comment_em(StockCommentQuery(dataset="institution", code="600000"))
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
千股千评市场横截面（market）
         内部代码      代码       证券代码         交易日     名称     超大单流入（元）     超大单流出（元）     主力净流入（元）  最新价（元）  涨跌幅（%）        交易市场代码  换手率（%）    主力成本（元）  市盈率（动态）  20日主力成本（元）  60日主力成本（元）  机构参与度（%） 参与类型      大单流入（元）      大单流出（元）  买入超大单占比  买入大单占比    主买占比  3日主买占比   50日主买占比       综合得分  排名较昨日变动  目前排名  关注指数     证券类型代码 上市状态
0  1000001536  000001  000001.SZ  2026-12-11   平安银行  321226544.0  528315392.0 -207382912.0   12.10    0.08  069001002001    0.90  12.068967     4.49   12.194245   11.833582  49.33468    3  728632880.0  728926944.0   0.1521  0.3450  0.4971  0.5021  0.470834  70.391985     -141   509  90.0  058001001    0
1  1000001543  000002  000002.SZ  2026-12-11  万  科Ａ  154762519.0  421025888.0 -362648889.0    3.03   -4.72  069001002001    5.37   3.071538    -1.13    3.006399    3.476311  35.55648    2  342750064.0  439135584.0   0.0965  0.2137  0.3102  0.4039  0.396474  55.685638    -3298  4323  87.6  058001001    0

市场参与意愿（desire）
         内部代码      代码         交易日  参与意愿（%）  5日平均参与意愿（%）  参与意愿变化（百分点）  5日平均变化（百分点）
0  1000002165  600000  2026-12-11    50.15        51.21         1.00          1.0
1  1000002165  600000  2026-12-10    50.15        51.47        -2.76          1.0

用户关注指数（focus）
        证券代码      代码    名称         交易日  关注指数  关注指数排名  全市场股票数  排名变化  最新价（元）
0  600000.SH  600000  浦发银行  2026-12-11  90.8     139    5224   -39   10.38
1  600000.SH  600000  浦发银行  2026-12-10  91.6     100    5225    30   10.27

历史评分（score）
        证券代码      代码    名称        诊断日期  收盘价（元）         评分
0  600000.SH  600000  浦发银行  2026-11-02   10.06  69.179933
1  600000.SH  600000  浦发银行  2026-11-03   10.09  69.049543

机构参与度（institution）
         内部代码      代码       证券代码         交易日    名称    超大单流入（元）    超大单流出（元）    主力净流入（元）  最新价（元）  涨跌幅（%）        交易市场代码  换手率（%）    主力成本（元）   市盈率（动态）  20日主力成本（元）  60日主力成本（元）  机构参与度（%） 参与类型      大单流入（元）      大单流出（元）  买入超大单占比  买入大单占比    主买占比    3日主买占比   50日主买占比  综合得分 排名较昨日变动  目前排名  关注指数     证券类型代码 参与类型中文
0  1000002165  600000  600000.SH  2026-12-11  浦发银行  92048838.0  56655725.0  42003831.0   10.38  1.0711  069001001001  0.2000  10.356410  6.390761   10.496860    9.916534  37.61140    2  172429372.0  165818654.0   0.1335  0.2500  0.3835  0.382267  0.348420  None    None  None  None  058001001   中度控盘
1  1000002165  600000  600000.SH  2026-12-10  浦发银行  84141269.0  74618947.0  27135542.0   10.27 -0.4845  069001001001  0.1686  10.281861  6.323036   10.494472    9.901390  38.92712    2  151711722.0  134098502.0   0.1457  0.2628  0.4085  0.383867  0.349306  None    None  None  None  058001001   中度控盘
```

> 黄金样本：`tests/fixtures/eastmoney/stock_comment_live.json` ｜ 最近人工校验：2026-12-13
