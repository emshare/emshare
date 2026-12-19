# 个股人气榜接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_hot_rank/stock_hot_rank_em.py`

## 接口名称

`stock_hot_rank_em` / `df_stock_hot_rank_em`：个股人气榜：榜单、飙升、历史趋势、粉丝特征、实时、最新、相关股票与热词；由 dataset 和 code 选择口径

## 目标地址

- <https://guba.eastmoney.com/rank/>

## 描述

查询东方财富个股人气榜：`rank` 人气榜、`up` 飙升榜、`history` 历史趋势、`profile` 粉丝特征、`realtime` 实时变动、`latest` 最新排名、`relate` 相关股票、`keyword` 热门关键词。榜单/飙升先 POST 取前 100 名，再补一次 `push2` 行情；其余 dataset 按 `SZ`/`SH`/`BJ` 前缀代码取上游当前窗口。返回 `DataRecordPage`，字段随 dataset 变化。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `rank` | 人气榜前 100 名 | 不使用 code；补一次行情请求 |
| `up` | 飙升榜前 100 名 | 不使用 code；`hrcrk` 才是飙升榜名次 |
| `history` | 历史趋势 | 必须提供带市场前缀的 6 位代码 |
| `profile` | 粉丝特征 | 必须提供带市场前缀的 6 位代码 |
| `realtime` | 实时变动 | 必须提供带市场前缀的 6 位代码 |
| `latest` | 最新排名 item/value | 必须提供带市场前缀的 6 位代码 |
| `relate` | 相关股票 | 必须提供带市场前缀的 6 位代码；`rate` 为相关度 |
| `keyword` | 热门关键词 | 必须提供带市场前缀的 6 位代码 |

## 限量 / 参数规则

榜单/飙升每次返回前 100 名；其余接口按单只证券返回上游当前窗口。`dataset` 只接受上述八个值；除 `rank`/`up` 外 `code` 必须匹配 `SZ`/`SH`/`BJ` 加 6 位数字。榜单行情只用于补充价格/名称，按代码关联，不依赖返回顺序。

## 输入参数 `StockHotRankQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"rank"` | rank 人气榜 / up 飙升榜 / history 历史趋势 / profile 粉丝特征 / realtime 实时变动 / latest 最新排名 / relate 相关股票 / keyword 热门关键词 |
| `code` | `str` | 否 | `"SZ000665"` | SZ/SH/BJ 加 6 位代码；rank/up 不使用 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：rank 6 列、up 8 列、history 3 列、profile 7 列、realtime 2 列、latest 10 列、relate 4 列、keyword 5 列，顺序与 `fields` 一致。榜单价格单位为元，涨跌幅/相关度/粉丝占比为百分数；空结果仍保留全部列头。传 `columns={"rank": "排名"}` 可按领域字段覆盖列名。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成；榜单/飙升为 POST 榜单加 `push2` 行情补充。

### rank

上游：人气榜 POST 榜单 + 行情补充。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `rank` | `rk` | 名 | 当前人气排名 |
| `code` | `sc` | — | 带市场前缀的证券代码 |
| `name` | `f14` | — | 股票名称（榜单补充行情） |
| `price` | `f2` | 元 | 最新价（榜单补充行情） |
| `change_pct` | `f3` | % | 涨跌幅 |
| `change_amount` | `f2 × f3` | 元 | 按最新价与涨跌幅换算 |

### up

上游：人气榜 POST 榜单 + 行情补充。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `up_rank` | `hrcrk` | 名 | 飙升榜排名 |
| `rank` | `rk` | 名 | 当前人气榜排名 |
| `rank_change` | `hrc` | 名 | 排名较昨日变动 |
| `code` | `sc` | — | 带市场前缀的证券代码 |
| `name` | `f14` | — | 股票名称（榜单补充行情） |
| `price` | `f2` | 元 | 最新价（榜单补充行情） |
| `change_pct` | `f3` | % | 涨跌幅 |
| `change_amount` | `f2 × f3` | 元 | 按最新价与涨跌幅换算 |

### history

上游：`POST /stockrank/getHisList`（单请求）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `calc_date` | `calcTime` | — | 计算日期 |
| `rank` | `rank` | 名 | 当日排名 |
| `code` | `srcSecurityCode` | — | 带市场前缀的证券代码 |

### profile

上游：`POST /stockrank/getHisProfileList`（单请求）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `calc_time` | `calcTime` | — | 计算时间 |
| `code` | `srcSecurityCode` | — | 带市场前缀的证券代码 |
| `fan_count` | `uidCount` | 户 | 粉丝数 |
| `new_fan_ratio_pct` | `newUidRate` | % | 新晋粉丝占比 |
| `new_fan_change_pct` | `newUidChangeRank` | 百分点 | 新晋粉丝占比变化 |
| `loyal_fan_ratio_pct` | `oldUidRate` | % | 铁杆粉丝占比 |
| `loyal_fan_change_pct` | `oldUidChangeRank` | 百分点 | 铁杆粉丝占比变化 |

### realtime

上游：`POST /stockrank/getCurrentList`（单请求）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `calc_time` | `calcTime` | — | 计算时间 |
| `rank` | `rank` | 名 | 实时排名 |

### latest

上游：`POST /stockrank/getCurrentLatest`（单请求）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `market_type` | `marketType` | — | 市场类型 |
| `market_all_count` | `marketAllCount` | 只 | 全市场股票数 |
| `calc_time` | `calcTime` | — | 计算时间 |
| `inner_code` | `innerCode` | — | 内部代码 |
| `code` | `srcSecurityCode` | — | 带市场前缀的证券代码 |
| `rank` | `rank` | 名 | 当前排名 |
| `rank_change` | `rankChange` | 名 | 排名变化 |
| `history_rank_change` | `hisRankChange` | 名 | 历史排名变化 |
| `history_rank_change_rank` | `hisRankChange_rank` | 名 | 历史排名变化名次 |
| `flag` | `flag` | — | 上游标记 |

### relate

上游：`POST /stockrank/getFollowStockRankList`（单请求）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `calc_time` | `calcTime` | — | 计算时间 |
| `code` | `srcSecurityCode` | — | 带市场前缀的证券代码 |
| `related_code` | `followSrcSecurityCode` | — | 相关股票代码 |
| `related_rate_pct` | `rate` | % | 相关度（不是涨跌幅） |

### keyword

上游：`POST /stockrank/getHotStockRankList`（单请求）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `calc_time` | `calcTime` | — | 计算时间 |
| `code` | `srcSecurityCode` | — | 带市场前缀的证券代码 |
| `concept_name` | `conceptName` | — | 概念名称 |
| `concept_id` | `conceptId` | — | 概念代码 |
| `hit_count` | `hitCount` | 次 | 热度/命中次数 |

## 接口示例（领域模型）

```python
from em import stock_hot_rank_em
from em.domain.queries import StockHotRankQuery

page = stock_hot_rank_em(StockHotRankQuery(dataset="rank"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）


```text
人气榜（rank）
total: 100
{'rank': 1, 'code': 'SH600797', 'name': '浙大网新', 'price': 8.13, 'change_pct': 10.01, 'change_amount': 0.813813}
{'rank': 2, 'code': 'SZ002432', 'name': '九安医疗', 'price': 55.01, 'change_pct': 10.0, 'change_amount': 5.501}

飙升榜（up）
total: 100
{'up_rank': 1, 'rank': 486, 'rank_change': 3265, 'code': 'SZ301678', 'name': '新恒汇', 'price': 42.0, 'change_pct': -0.97, 'change_amount': -0.4074}
{'up_rank': 2, 'rank': 2544, 'rank_change': 2514, 'code': 'SZ300257', 'name': '开山股份', 'price': 11.89, 'change_pct': -1.33, 'change_amount': -0.158137}

历史趋势（history）
total: 120
{'calc_date': '2026-08-16', 'rank': 784, 'code': 'SZ000665'}
{'calc_date': '2026-08-17', 'rank': 807, 'code': 'SZ000665'}

粉丝特征（profile）
total: 120
{'calc_time': '2026-08-16 23:00:00', 'code': 'SZ000665', 'fan_count': 0, 'new_fan_ratio_pct': 83.07, 'new_fan_change_pct': 0.13, 'loyal_fan_ratio_pct': 16.93, 'loyal_fan_change_pct': -0.13}
{'calc_time': '2026-08-17 23:00:00', 'code': 'SZ000665', 'fan_count': 0, 'new_fan_ratio_pct': 62.63, 'new_fan_change_pct': -20.44, 'loyal_fan_ratio_pct': 37.37, 'loyal_fan_change_pct': 20.44}

实时变动（realtime）
total: 99
{'calc_time': '2026-12-13 00:00:00', 'rank': 2530}
{'calc_time': '2026-12-13 00:10:00', 'rank': 2545}

最新排名（latest）
total: 1
{'market_type': '000001', 'market_all_count': 5583, 'calc_time': '2026-12-13 16:20:00', 'inner_code': '000665', 'code': 'SZ000665', 'rank': 2801, 'rank_change': 2, 'history_rank_change': -279, 'history_rank_change_rank': 5186, 'flag': 0}

相关股票（relate）
total: 10
{'calc_time': '2026-12-13 15:00:00', 'code': 'SZ000665', 'related_code': 'SZ002131', 'related_rate_pct': 3.71}
{'calc_time': '2026-12-13 15:00:00', 'code': 'SZ000665', 'related_code': 'SH600839', 'related_rate_pct': 3.3}

热门关键词（keyword）
total: 7
{'calc_time': '2026-12-13 16:00:00', 'code': 'SZ000665', 'concept_name': '算力概念', 'concept_id': 'BK1134', 'hit_count': 129}
{'calc_time': '2026-12-13 16:00:00', 'code': 'SZ000665', 'concept_name': '5G概念', 'concept_id': 'BK0714', 'hit_count': 30}
```

## 接口示例（DataFrame）

```python
from em import df_stock_hot_rank_em
from em.domain.queries import StockHotRankQuery

df = df_stock_hot_rank_em(StockHotRankQuery(dataset="rank"))
```

## 数据示例（DataFrame）

```text
人气榜（rank）
   当前排名        代码    名称  最新价（元）  涨跌幅（%）    涨跌额（元）
0     1  SH600797  浙大网新    8.13   10.01  0.813813
1     2  SZ002432  九安医疗   55.01   10.00  5.501000

飙升榜（up）
   飙升排名  当前排名  排名较昨日变动        代码    名称  最新价（元）  涨跌幅（%）    涨跌额（元）
0     1   486     3265  SZ301678   新恒汇   42.00   -0.97 -0.407400
1     2  2544     2514  SZ300257  开山股份   11.89   -1.33 -0.158137

历史趋势（history）
           日期   排名        代码
0  2026-08-16  784  SZ000665
1  2026-08-17  807  SZ000665

粉丝特征（profile）
                    时间        代码  粉丝数  新晋粉丝占比（%）  新晋粉丝变化（百分点）  铁杆粉丝占比（%）  铁杆粉丝变化（百分点）
0  2026-08-16 23:00:00  SZ000665    0      83.07         0.13      16.93        -0.13
1  2026-08-17 23:00:00  SZ000665    0      62.63       -20.44      37.37        20.44

实时变动（realtime）
                    时间    排名
0  2026-12-13 00:00:00  2530
1  2026-12-13 00:10:00  2545

最新排名（latest）
     市场类型  全市场股票数                 计算时间    内部代码      证券代码  当前排名  排名变化  历史排名变化  历史排名变化名次  标记
0  000001    5583  2026-12-13 16:20:00  000665  SZ000665  2801     2    -279      5186   0

相关股票（relate）
                  计算时间      股票代码    相关股票代码  相关度（%）
0  2026-12-13 15:00:00  SZ000665  SZ002131    3.71
1  2026-12-13 15:00:00  SZ000665  SH600839    3.30

热门关键词（keyword）
                  计算时间      股票代码  概念名称    概念代码   热度
0  2026-12-13 16:00:00  SZ000665  算力概念  BK1134  129
1  2026-12-13 16:00:00  SZ000665  5G概念  BK0714   30
```

> 黄金样本：`tests/fixtures/eastmoney/stock_hot_rank_live.json` ｜ 最近人工校验：2026-12-13
