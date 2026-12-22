# 东方财富分析师接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_analyst/stock_analyst_em.py`

## 接口名称

`stock_analyst_em` / `df_stock_analyst_em`：东方财富分析师：年度排行、最新/历史跟踪成分股与历史指数；由 dataset、year 和 analyst_id 选择口径

## 目标地址

- <https://data.eastmoney.com/invest/invest/list.html>

## 描述

数据来自东方财富分析师与 F10 详情接口：年度排行按 `year` 查询每年前 100 人（上游实际每页 50 条），最新/历史跟踪成分股与历史指数按 `analyst_id` 翻完全部页。历史指数是东财自定义指数，不是基金净值；详情三分支字段不同，不能共用列映射。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `rank` | 分析师年度排行 | 按 `year` 查询，2013–2025 每年 100 人 |
| `latest` | 最新跟踪成分股 | 必须提供 `analyst_id` |
| `history` | 历史跟踪成分股 | 必须提供 `analyst_id`，按变更日期倒序 |
| `index` | 历史指数 | 必须提供 `analyst_id`，东财自定义指数 |

## 限量 / 参数规则

年度排行按年度取前 100 人（上游实际每页 50 条）；详情按分析师代码翻完全部页。历史指数是东财自定义指数，不是真实基金净值；`close_forward_adjprice` 为前复权价格，`current_change_pct` 为阶段涨跌幅。

## 输入参数

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"rank"` | rank 年度排行 / latest 最新跟踪成分股 / history 历史跟踪成分股 / index 历史指数 |
| `year` | `str` | 否 | `"2024"` | rank 的年度 |
| `analyst_id` | `str` | 否 | `"11000200926"` | 详情 dataset 的分析师 ID |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：rank 18 列、latest 13 列、history 11 列、index 11 列，顺序与 `fields` 一致。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成；详情三分支字段不同，不能共用列映射。

### rank

上游：公开资讯接口。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `analyst_id` | `ANALYST_CODE` | — | 分析师 ID |
| `analyst_name` | `ANALYST_NAME` | — | 分析师名称 |
| `update_date` | `TRADE_DATE` | — | 更新日期 |
| `year` | `YEAR` | — | 年度 |
| `org_name` | `ORG_NAME` | — | 机构名称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `index_value` | `INDEX_VALUE` | — | 指数值 |
| `year_yield` | `YEAR_YIELD` | % | 年度收益率 |
| `yield_3m` | `YIELD_3` | % | 3 月收益率 |
| `yield_6m` | `YIELD_6` | % | 6 月收益率 |
| `yield_12m` | `YIELD_12` | % | 12 月收益率 |
| `stock_count` | `SECURITY_COUNT` | 只 | 跟踪证券数量 |
| `latest_stock_name` | `SECURITY_NAME_ABBR` | — | 最新跟踪证券 |
| `secucode` | `SECUCODE` | — | 证券代码 |
| `latest_stock_code` | `SECURITY_CODE` | — | 最新证券代码 |
| `newest_stock_rating` | `NEWEST_STOCK_RATING` | — | 最新评级 |
| `industry_code` | `INDUSTRY_CODE` | — | 行业代码 |
| `industry_name` | `INDUSTRY_NAME` | — | 行业名称 |

### latest

报表：`RPT_RESEARCHER_NTCSTOCK`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `rating_date` | `RATING_DATE` | — | 评级日期 |
| `trade_market_code` | `TRADE_MARKET_CODE` | — | 交易市场代码 |
| `analyst_id` | `ANALYST_CODE` | — | 分析师 ID |
| `analyst_name` | `ANALYST_NAME` | — | 分析师名称 |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `stock_code` | `SECURITY_CODE` | — | 股票代码 |
| `secucode` | `SECUCODE` | — | 证券代码 |
| `stock_name` | `SECURITY_NAME_ABBR` | — | 股票名称 |
| `change_date` | `CHANGE_DATE` | — | 变更日期 |
| `rating_name` | `RATING_NAME` | — | 评级名称 |
| `close_forward_adjprice` | `CLOSE_FORWARD_ADJPRICE` | 元 | 成交价格（前复权） |
| `new_price` | `NEW_PRICE` | 元 | 最新价格 |
| `current_change_pct` | `CURRENT_CHANGE` | % | 阶段涨跌幅 |

### history

报表：`RPT_RESEARCHER_HISTORYSTOCK`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_market_code` | `TRADE_MARKET_CODE` | — | 交易市场代码 |
| `analyst_id` | `ANALYST_CODE` | — | 分析师 ID |
| `analyst_name` | `ANALYST_NAME` | — | 分析师名称 |
| `stock_code` | `SECURITY_CODE` | — | 股票代码 |
| `secucode` | `SECUCODE` | — | 证券代码 |
| `stock_name` | `SECURITY_NAME_ABBR` | — | 股票名称 |
| `change_date` | `CHANGE_DATE` | — | 变更日期 |
| `bfchange_date` | `BFCHANGE_DATE` | — | 变更前日期 |
| `rating_name` | `RATING_NAME` | — | 评级名称 |
| `reason` | `REASON` | — | 变更原因 |
| `change_rate` | `CHANGE_RATE` | % | 变更涨跌幅 |

### index

报表：`RPT_RESEARCHER_DETAILS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `analyst_id` | `ANALYST_CODE` | — | 分析师 ID |
| `analyst_name` | `ANALYST_NAME` | — | 分析师名称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `org_name` | `ORG_NAME` | — | 机构名称 |
| `index_pvalue` | `INDEX_PVALUE` | — | 指数基准值 |
| `index_value` | `INDEX_VALUE` | — | 指数值 |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `update_date` | `UPDATE_DATE` | — | 更新日期 |
| `index_hvalue` | `INDEX_HVALUE` | — | 指数高值 |
| `index_change` | `INDEX_CHANGE` | — | 指数变化 |
| `index_change_pct` | `INDEX_CHANGE_RATE` | % | 指数涨跌幅 |

## 接口示例（领域模型）

```python
from em import stock_analyst_em
from em.domain.queries import StockAnalystQuery

page = stock_analyst_em(StockAnalystQuery(dataset="rank", year="2024"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）


```text
分析师年度排行（rank）
total: 100
{'analyst_id': '11000213851', 'analyst_name': '任志强', 'update_date': '2024-12-31 00:00:00', 'year': '2024', 'org_name': '华福证券', 'org_code': '10004820', 'index_value': 6424.01, 'year_yield': 135.17, 'yield_3m': 57, 'yield_6m': 129.5, 'yield_12m': 135.17, 'stock_count': 0, 'latest_stock_name': '寒武纪', 'secucode': '688256.SH', 'latest_stock_code': '688256', 'newest_stock_rating': '688256 寒武纪', 'industry_code': '270000', 'industry_name': '电子'}
{'analyst_id': '11000341237', 'analyst_name': '洪烨', 'update_date': '2024-12-31 00:00:00', 'year': '2024', 'org_name': '中国银河', 'org_code': '10004876', 'index_value': 2185.79, 'year_yield': 118.58, 'yield_3m': 31.05, 'yield_6m': 118.58, 'yield_12m': 118.58, 'stock_count': 5, 'latest_stock_name': '吉冈精密', 'secucode': '920720.BJ', 'latest_stock_code': '920720', 'newest_stock_rating': '920720 吉冈精密', 'industry_code': '280000', 'industry_name': '汽车'}

最新跟踪成分股（latest）
total: 1
{'rating_date': '2026-06-26 00:00:00', 'trade_market_code': '069001001006', 'analyst_id': '11000200926', 'analyst_name': '刘强', 'trade_date': '2026-12-11 00:00:00', 'stock_code': '688411', 'secucode': '688411.SH', 'stock_name': '海博思创', 'change_date': '2026-06-26 00:00:00', 'rating_name': '买入', 'close_forward_adjprice': 258.88, 'new_price': 142, 'current_change_pct': -45.15}

历史跟踪成分股（history）
total: 137
{'trade_market_code': '069001002001', 'analyst_id': '11000200926', 'analyst_name': '刘强', 'stock_code': '002850', 'secucode': '002850.SZ', 'stock_name': '科达利', 'change_date': '2026-05-26 00:00:00', 'bfchange_date': '2026-11-26 00:00:00', 'rating_name': '买入', 'reason': '到期调出', 'change_rate': -28.56}
{'trade_market_code': '069001002002', 'analyst_id': '11000200926', 'analyst_name': '刘强', 'stock_code': '300842', 'secucode': '300842.SZ', 'stock_name': '帝科股份', 'change_date': '2026-03-30 00:00:00', 'bfchange_date': '2026-09-30 00:00:00', 'rating_name': '买入', 'reason': '到期调出', 'change_rate': -29.36}

历史指数（index）
total: 1957
{'analyst_id': '11000200926', 'analyst_name': '刘强', 'org_code': '10062057', 'org_name': '太平洋', 'index_pvalue': 1000, 'index_value': 6303.8486, 'trade_date': '2026-12-11 00:00:00', 'update_date': '2026-12-11 00:00:00', 'index_hvalue': 6303.8486, 'index_change': -153.156885, 'index_change_pct': -2.37}
{'analyst_id': '11000200926', 'analyst_name': '刘强', 'org_code': '10062057', 'org_name': '太平洋', 'index_pvalue': 1000, 'index_value': 6457.005485, 'trade_date': '2026-12-10 00:00:00', 'update_date': '2026-12-10 00:00:00', 'index_hvalue': 6457.005485, 'index_change': 21.752717, 'index_change_pct': 0.34}
```

## 接口示例（DataFrame）

```python
from em import df_stock_analyst_em
from em.domain.queries import StockAnalystQuery

df = df_stock_analyst_em(StockAnalystQuery(dataset="rank", year="2024"))
```

## 数据示例（DataFrame）

```text
分析师年度排行（rank）
         分析师ID 分析师名称                 更新日期    年度  机构名称      机构代码      指数值  年度收益率（%）  3月收益率（%）  6月收益率（%）  12月收益率（%）  证券数量 最新跟踪证券       证券代码  最新证券代码         最新评级    行业代码 行业名称
0  11000213851   任志强  2024-12-31 00:00:00  2024  华福证券  10004820  6424.01    135.17     57.00    129.50     135.17     0    寒武纪  688256.SH  688256   688256 寒武纪  270000   电子
1  11000341237    洪烨  2024-12-31 00:00:00  2024  中国银河  10004876  2185.79    118.58     31.05    118.58     118.58     5   吉冈精密  920720.BJ  920720  920720 吉冈精密  280000   汽车

最新跟踪成分股（latest）
                  评级日期        交易市场代码        分析师ID 分析师名称                  交易日    股票代码       证券代码  股票名称                 变更日期 评级名称  成交价格（前复权）  最新价格  阶段涨跌幅（%）
0  2026-06-26 00:00:00  069001001006  11000200926    刘强  2026-12-11 00:00:00  688411  688411.SH  海博思创  2026-06-26 00:00:00   买入     258.88   142    -45.15

历史跟踪成分股（history）
         交易市场代码        分析师ID 分析师名称    股票代码       证券代码  股票名称                 变更日期                变更前日期 评级名称  变更原因  变更涨跌幅（%）
0  069001002001  11000200926    刘强  002850  002850.SZ   科达利  2026-05-26 00:00:00  2026-11-26 00:00:00   买入  到期调出    -28.56
1  069001002002  11000200926    刘强  300842  300842.SZ  帝科股份  2026-03-30 00:00:00  2026-09-30 00:00:00   买入  到期调出    -29.36

历史指数（index）
         分析师ID 分析师名称      机构代码 机构名称  指数基准值          指数值                  交易日                 更新日期         指数高值        指数变化  指数涨跌幅（%）
0  11000200926    刘强  10062057  太平洋   1000  6303.848600  2026-12-11 00:00:00  2026-12-11 00:00:00  6303.848600 -153.156885     -2.37
1  11000200926    刘强  10062057  太平洋   1000  6457.005485  2026-12-10 00:00:00  2026-12-10 00:00:00  6457.005485   21.752717      0.34
```

> 黄金样本：`tests/fixtures/eastmoney/stock_analyst_live.json` ｜ 最近人工校验：2026-12-13
