# A 股限售股解禁数据

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_restricted_release/stock_restricted_release_em.py`

## 接口名称

`stock_restricted_release_em` / `df_stock_restricted_release_em`：限售股解禁市场日历、解禁明细、个股解禁批次和股东详情；由 dataset 选择报表

## 目标地址

- <https://data.eastmoney.com/dxf/marketStatistics.html>

## 描述

通过 `dataset` 查询解禁市场日历、指定日期区间的解禁明细、单只股票未来及历史解禁批次，或指定解禁日的股东名单。接口返回 `DataRecordPage` 并自动翻完全部页。

## dataset 与条件

| dataset | 数据集 | 条件 |
| --- | --- | --- |
| `summary` | 解禁市场日历 | `market` 可选；日期留空取不晚于北京时间今天的最近解禁日 |
| `detail` | 市场解禁明细 | 日期留空取不晚于北京时间今天的最近解禁日 |
| `queue` | 指定股票解禁批次 | `code` 必填 |
| `stockholders` | 指定解禁批次股东 | `code` 和 `free_date` 必填 |

## 参数与日期规则

默认 `dataset="summary"`、`market="全部股票"`。市场范围支持 `全部股票`、`沪市A股`、`科创板`、`深市A股`、`创业板`、`京市A股`。

日期使用有效日历日期 `YYYYMMDD`，范围包含两端；只给起始日时取到北京时间今天，只给结束日时只查该日。

summary 和 detail 留空日期时，先从各自报表查询不晚于北京时间今天的最近解禁日；summary 的日期查找也按 market 过滤。休市日或当天无解禁时取此前最近一天，没有符合条件的日期则返回空结果。显式传入日期范围仍可查询未来计划，不受默认日期上限影响。

2026-12-06 实测默认日期均为 2026-12-04，另以 2026-12-07 的未来计划验证显式筛选有效，见 [日期行为验收记录](../../../corporate-action-dates-validation-2026-12-06.md)。2026-12-07 再次直连采集，summary / detail 默认均解析到上游当天 2026-12-07，完整复核见 [新增接口全量复核记录](../../../corporate-actions-revalidation-2026-12-07.md)。

queue 需要 6 位股票代码并保留未来及历史批次；stockholders 还需提供对应批次的 `free_date`。汇总的指数列来自所选市场的当前行情派生列，不是解禁日的历史指数；全部股票对应沪深 300、沪市对应上证指数、深市对应深证成指、科创板对应科创 50、创业板对应创业板指数，京市指数列为空。

未来记录中的数量和市值按上游原值返回，不表示已经实施。

各 dataset 按其上游记录身份检查分页完整性，股东明细包含股东代码与限售股类型；重复页、缺页或总数漂移整轮重取一次后仍不完整时抛 `IncompleteReportError`，异常 `partial` 保留最后一轮领域记录。

字段缺失防护、完整分页真网复核和质量检查见 [新增接口全量复核记录](../../../corporate-actions-revalidation-2026-12-07.md)。

## 输入参数 `StockRestrictedReleaseQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"summary"` | summary / detail / queue / stockholders |
| `market` | `str` | 否 | `"全部股票"` | summary 市场范围：全部股票 / 沪市A股 / 科创板 / 深市A股 / 创业板 / 京市A股 |
| `start_date` | `str \| None` | 否 | `None` | summary / detail 起始日 YYYYMMDD；起止均留空取不晚于今天的最近解禁日 |
| `end_date` | `str \| None` | 否 | `None` | summary / detail 结束日 YYYYMMDD |
| `code` | `str \| None` | 否 | `None` | 6 位 A 股代码，queue / stockholders 必填 |
| `free_date` | `str \| None` | 否 | `None` | 解禁日期 YYYYMMDD，stockholders 必填 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

不同 dataset 的字段由 `page.fields` 给出。空结果仍保留字段列表。

## DataFrame 列

DataFrame 默认使用完整中文列，顺序与领域字段一致，可通过 `columns={"code": "证券代码"}` 改名；空结果保留列。解禁数量和市值统一换算为股、元；涨跌幅按上游百分数返回，市值比例保持上游比例口径；日期输出 `YYYY-MM-DD`。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

### summary

报表：`RPT_LIFTDAY_STA`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `free_date` | `FREE_DATE` | — | 解禁日期 |
| `company_count` | `LIFT_ORG_NUM` | 家 | 当日解禁公司数 |
| `planned_shares` | `PLAN_LIFT_NUM` | 股 | 解禁数量 |
| `actual_shares` | `LIFT_NUM` | 股 | 实际解禁数量 |
| `actual_market_value` | `MARKET_CAP` | 元 | 实际解禁市值 |
| `index_price` | `f2` | 点 | 所选市场对应指数的当前点位 |
| `index_change_pct` | `f3` | % | 所选市场对应指数的当前涨跌幅 |

### detail

报表：`RPT_LIFT_STAGE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `free_date` | `FREE_DATE` | — | 解禁日期 |
| `category` | `FREE_SHARES_TYPE` | — | 限售股类型 |
| `planned_shares` | `ABLE_FREE_SHARES` | 股 | 解禁数量 |
| `actual_shares` | `CURRENT_FREE_SHARES` | 股 | 实际解禁数量 |
| `actual_market_value` | `LIFT_MARKET_CAP` | 元 | 实际解禁市值 |
| `float_market_cap_pct` | `FREE_RATIO` | 比例 | 占解禁前流通市值比例 |
| `pre_free_close` | `NEW` | 元 | 解禁前一交易日收盘价 |
| `change_before_20d` | `B20_ADJCHRATE` | % | 解禁前 20 日涨跌幅 |
| `change_after_20d` | `A20_ADJCHRATE` | % | 解禁后 20 日涨跌幅 |

### queue

报表：`RPT_LIFT_STAGE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `free_date` | `FREE_DATE` | — | 解禁日期 |
| `shareholder_count` | `BATCH_HOLDER_NUM` | 户 | 解禁股东数 |
| `planned_shares` | `ABLE_FREE_SHARES` | 股 | 解禁数量 |
| `actual_shares` | `CURRENT_FREE_SHARES` | 股 | 实际解禁数量 |
| `remaining_shares` | `NON_FREE_SHARES` | 股 | 未解禁数量 |
| `actual_market_value` | `LIFT_MARKET_CAP` | 元 | 实际解禁市值 |
| `total_market_cap_pct` | `TOTAL_RATIO` | 比例 | 占总市值比例 |
| `float_market_cap_pct` | `FREE_RATIO` | 比例 | 占流通市值比例 |
| `pre_free_close` | `NEW` | 元 | 解禁前一交易日收盘价 |
| `category` | `FREE_SHARES_TYPE` | — | 限售股类型 |
| `change_before_20d` | `B20_ADJCHRATE` | % | 解禁前 20 日涨跌幅 |
| `change_after_20d` | `A20_ADJCHRATE` | % | 解禁后 20 日涨跌幅 |

### stockholders

报表：`RPT_LIFT_GD`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `holder_name` | `LIMITED_HOLDER_NAME` | — | 股东名称 |
| `planned_shares` | `ADD_LISTING_SHARES` | 股 | 解禁数量 |
| `actual_shares` | `ACTUAL_LISTED_SHARES` | 股 | 实际解禁数量 |
| `market_value` | `ADD_LISTING_CAP` | 元 | 解禁市值 |
| `lock_months` | `LOCK_MONTH` | 月 | 锁定期 |
| `remaining_shares` | `RESIDUAL_LIMITED_SHARES` | 股 | 剩余未解禁数量 |
| `category` | `FREE_SHARES_TYPE` | — | 限售股类型 |
| `progress` | `PLAN_FEATURE` | — | 实施进度 |

查询日期、代码等文本参数传入数字、布尔值、列表等错误类型会在创建 HTTP 客户端前抛 `ValueError`；可选文本参数只把 `None` 或空字符串视为留空。自定义列名不得彼此重名，也不得与保留的默认列名冲突，冲突时抛 `ValueError`，空结果同样校验。

## 接口示例（领域模型）

```python
from em import stock_restricted_release_em
from em.domain.queries import StockRestrictedReleaseQuery

print("市场解禁汇总（summary）")
page = stock_restricted_release_em(
    StockRestrictedReleaseQuery(dataset="summary", market="全部股票")
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("市场解禁明细（detail）")
page = stock_restricted_release_em(StockRestrictedReleaseQuery(dataset="detail", market="全部股票"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("个股解禁批次（queue）")
page = stock_restricted_release_em(
    StockRestrictedReleaseQuery(dataset="queue", market="全部股票", code="600000")
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("解禁股东（stockholders）")
page = stock_restricted_release_em(
    StockRestrictedReleaseQuery(
        dataset="stockholders", market="全部股票", code="600000", free_date="20200904"
    )
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-07。[原始请求与响应](../../../../tests/fixtures/eastmoney/corporate_actions.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
市场解禁汇总（summary）
total: 1
{'free_date': '2026-12-07', 'company_count': 10.0, 'planned_shares': 563962671.0, 'actual_shares': 563872671.0, 'actual_market_value': 59534321096.04, 'index_price': 4002.19, 'index_change_pct': -0.09}

市场解禁明细（detail）
total: 10
{'code': '603900', 'name': '莱绅通灵', 'free_date': '2026-12-07', 'category': '股权激励限售股份', 'planned_shares': 180000.0, 'actual_shares': 180000.0, 'actual_market_value': 869400.0, 'float_market_cap_pct': 0.000525204199, 'pre_free_close': 4.83, 'change_before_20d': -9.38086304, 'change_after_20d': 0.0}
{'code': '002824', 'name': '和胜股份', 'free_date': '2026-12-07', 'category': '股权激励限售股份', 'planned_shares': 351192.0, 'actual_shares': 351192.0, 'actual_market_value': 5425916.4, 'float_market_cap_pct': 0.001552745037, 'pre_free_close': 15.45, 'change_before_20d': -12.95774648, 'change_after_20d': 0.0}

个股解禁批次（queue）
total: 4
{'free_date': '2020-09-04', 'shareholder_count': 2.0, 'planned_shares': 1248316498.0, 'actual_shares': 1248316498.0, 'remaining_shares': 0.0, 'actual_market_value': 12570547134.86, 'total_market_cap_pct': 0.042528989385, 'float_market_cap_pct': 0.042528989385, 'pre_free_close': 10.07, 'category': '定向增发机构配售股份', 'change_before_20d': -3.89363723, 'change_after_20d': -6.91699605}
{'free_date': '2017-03-20', 'shareholder_count': 11.0, 'planned_shares': 1099461365.0, 'actual_shares': 1099461365.0, 'remaining_shares': 0.0, 'actual_market_value': 17745306431.1, 'total_market_cap_pct': 0.050857948411, 'float_market_cap_pct': 0.050857948411, 'pre_free_close': 16.14, 'category': '定向增发机构配售股份', 'change_before_20d': -2.64423077, 'change_after_20d': -5.55555556}

解禁股东（stockholders）
total: 2
{'holder_name': '上海国际集团有限公司', 'planned_shares': 842003367.0, 'actual_shares': 842003367.0, 'market_value': 8478973905.69, 'lock_months': 36.0, 'remaining_shares': 0.0, 'category': '定向增发机构配售股份', 'progress': '实施'}
{'holder_name': '上海国鑫投资发展有限公司', 'planned_shares': 406313131.0, 'actual_shares': 406313131.0, 'market_value': 4091573229.17, 'lock_months': 36.0, 'remaining_shares': 0.0, 'category': '定向增发机构配售股份', 'progress': '实施'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_restricted_release_em
from em.domain.queries import StockRestrictedReleaseQuery

print("市场解禁汇总（summary）")
df = df_stock_restricted_release_em(
    StockRestrictedReleaseQuery(dataset="summary", market="全部股票")
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("市场解禁明细（detail）")
df = df_stock_restricted_release_em(
    StockRestrictedReleaseQuery(dataset="detail", market="全部股票")
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("个股解禁批次（queue）")
df = df_stock_restricted_release_em(
    StockRestrictedReleaseQuery(dataset="queue", market="全部股票", code="600000")
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("解禁股东（stockholders）")
df = df_stock_restricted_release_em(
    StockRestrictedReleaseQuery(
        dataset="stockholders", market="全部股票", code="600000", free_date="20200904"
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
市场解禁汇总（summary）
         解禁日期  解禁家数       计划解禁股数       实际解禁股数        实际解禁市值   对应指数点位  对应指数涨跌幅
0  2026-12-07  10.0  563962671.0  563872671.0  5.953432e+10  4002.19    -0.09

市场解禁明细（detail）
       代码    名称        解禁日期     限售股类型    计划解禁股数    实际解禁股数     实际解禁市值    流通市值占比  解禁前收盘价    前20日涨跌幅  后20日涨跌幅
0  603900  莱绅通灵  2026-12-07  股权激励限售股份  180000.0  180000.0   869400.0  0.000525    4.83  -9.380863      0.0
1  002824  和胜股份  2026-12-07  股权激励限售股份  351192.0  351192.0  5425916.4  0.001553   15.45 -12.957746      0.0

个股解禁批次（queue）
         解禁日期   股东数        计划解禁股数        实际解禁股数  未解禁股数        实际解禁市值     总市值占比    流通市值占比  解禁前收盘价       限售股类型   前20日涨跌幅   后20日涨跌幅
0  2020-09-04   2.0  1.248316e+09  1.248316e+09    0.0  1.257055e+10  0.042529  0.042529   10.07  定向增发机构配售股份 -3.893637 -6.916996
1  2017-03-20  11.0  1.099461e+09  1.099461e+09    0.0  1.774531e+10  0.050858  0.050858   16.14  定向增发机构配售股份 -2.644231 -5.555556

解禁股东（stockholders）
           股东名称       计划解禁股数       实际解禁股数          解禁市值  锁定期(月)  未解禁股数       限售股类型  进度
0    上海国际集团有限公司  842003367.0  842003367.0  8.478974e+09    36.0    0.0  定向增发机构配售股份  实施
1  上海国鑫投资发展有限公司  406313131.0  406313131.0  4.091573e+09    36.0    0.0  定向增发机构配售股份  实施
```
