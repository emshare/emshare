# 港股个股人气榜接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/hk_market/hk_hot_rank/hk_hot_rank_em.py`

## 接口名称

`hk_hot_rank_em` / `df_hk_hot_rank_em`：港股个股人气榜：榜单、历史趋势、实时变动与最新排名；由 dataset 和 code 选择口径

## 目标地址

- <https://guba.eastmoney.com/rank/>

## 描述

查询东方财富股吧港股个股人气榜：`rank` 人气榜前 100 名、`history` 历史趋势、`realtime` 实时变动、`latest` 最新排名。榜单先 POST 取当前排名，再补一次行情请求补价格与名称；其余 dataset 按单只 5 位港股代码取上游当前窗口。返回 `DataRecordPage`，字段随 dataset 变化；热度历史实测约 120 个日期点，实时序列从当日 00:00 起算。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `rank` | 人气榜前 100 名 | 不使用 code；补一次行情请求 |
| `history` | 历史趋势 | 必须提供 5 位港股代码 |
| `realtime` | 实时变动 | 必须提供 5 位港股代码 |
| `latest` | 最新排名 | 必须提供 5 位港股代码 |

## 限量 / 参数规则

榜单每次返回前 100 名；其余接口按单只证券返回上游当前窗口。`dataset` 只接受上述四个值；除 `rank` 外 `code` 必须为 5 位数字并保留前导零。上游 `sc` 形如 `HK|00700`，领域字段统一为 5 位代码，行情补充使用 `HK` 市场前缀；价格单位为港元、涨跌幅为百分数。

## 输入参数 `HkHotRankQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"rank"` | rank 人气榜前 100 名 / history 历史趋势 / realtime 实时变动 / latest 最新排名 |
| `code` | `str` | 否 | `"00700"` | 5 位港股代码（保留前导零）；rank 不使用 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：rank 6 列、history 3 列、realtime 2 列、latest 10 列，顺序与 `fields` 一致；价格与涨跌额单位为港元、涨跌幅为百分数。空结果仍保留全部列头。传 `columns={"rank": "排名"}` 可按领域字段覆盖列名。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成；榜单行情补充按代码关联。

### rank

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `rank` | `rk` | 名 | 当前港股人气排名 |
| `code` | `sc` | — | 5 位港股代码（上游带 HK 前缀，已去除） |
| `name` | `f14` | — | 股票名称（榜单补充行情） |
| `price` | `f2` | 港元 | 最新价（榜单补充行情） |
| `change_pct` | `f3` | % | 涨跌幅 |
| `change_amount` | `f2 × f3` | 港元 | 按最新价与涨跌幅换算 |

### history

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `calc_date` | `calcTime` | — | 计算日期 |
| `rank` | `rank` | 名 | 当日排名 |
| `code` | `srcSecurityCode` | — | 5 位港股代码（请求参数） |

### realtime

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `calc_time` | `calcTime` | — | 计算时间 |
| `rank` | `rank` | 名 | 实时排名 |

### latest

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `market_type` | `marketType` | — | 市场类型 |
| `market_all_count` | `marketAllCount` | 只 | 全市场股票数 |
| `calc_time` | `calcTime` | — | 计算时间 |
| `inner_code` | `innerCode` | — | 内部代码 |
| `code` | `srcSecurityCode` | — | 5 位港股代码 |
| `rank` | `rank` | 名 | 当前排名 |
| `rank_change` | `rankChange` | 名 | 排名变化 |
| `history_rank_change` | `hisRankChange` | 名 | 历史排名变化 |
| `history_rank_change_rank` | `hisRankChange_rank` | 名 | 历史排名变化名次 |
| `flag` | `flag` | — | 上游标记 |

## 接口示例（领域模型）

```python
from em import hk_hot_rank_em
from em.domain.queries import HkHotRankQuery

page = hk_hot_rank_em(HkHotRankQuery(dataset="rank"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

```text
人气榜（rank）
total: 100
{'rank': 1, 'code': '00700', 'name': '腾讯控股', 'price': 343.6, 'change_pct': 0.47, 'change_amount': 1.61492}
{'rank': 2, 'code': '00100', 'name': 'MINIMAX-W', 'price': 225.0, 'change_pct': 4.55, 'change_amount': 10.2375}

历史趋势（history）
total: 120
{'calc_date': '2026-08-21', 'rank': 1, 'code': '00700'}
{'calc_date': '2026-08-22', 'rank': 1, 'code': '00700'}

实时变动（realtime）
total: 62
{'calc_time': '2026-12-18 00:00:00', 'rank': 1}
{'calc_time': '2026-12-18 00:10:00', 'rank': 1}

最新排名（latest）
total: 1
{'market_type': '000003', 'market_all_count': 2814, 'calc_time': '2026-12-18 10:10:00', 'inner_code': '00700_2', 'code': '00700', 'rank': 1, 'rank_change': 0, 'history_rank_change': 0, 'history_rank_change_rank': 1285, 'flag': 0}
```

## 接口示例（DataFrame）

```python
from em import df_hk_hot_rank_em
from em.domain.queries import HkHotRankQuery

df = df_hk_hot_rank_em(HkHotRankQuery(dataset="rank"))
```

## 数据示例（DataFrame）

```text
人气榜（rank）
   当前排名     代码         名称  最新价（港元）  涨跌幅（%）   涨跌额（港元）
0     1  00700       腾讯控股    343.6    0.47   1.61492
1     2  00100  MINIMAX-W    225.0    4.55  10.23750

历史趋势（history）
           日期  排名     代码
0  2026-08-21   1  00700
1  2026-08-22   1  00700

实时变动（realtime）
                    时间  排名
0  2026-12-18 00:00:00   1
1  2026-12-18 00:10:00   1

最新排名（latest）
     市场类型  全市场股票数                 计算时间     内部代码   证券代码  当前排名  排名变化  历史排名变化  历史排名变化名次  标记
0  000003    2814  2026-12-18 10:10:00  00700_2  00700     1     0       0      1285   0
```

> 黄金样本：`tests/fixtures/eastmoney/hk_hot_rank_live.json` ｜ 最近人工校验：2026-12-18
