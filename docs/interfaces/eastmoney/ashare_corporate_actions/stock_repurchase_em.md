# A 股回购计划与实施情况

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_repurchase/stock_repurchase_em.py`

## 接口名称

`stock_repurchase_em` / `df_stock_repurchase_em`：A 股回购计划、回购价格与实施进度

## 目标地址

- <https://data.eastmoney.com/gphg/hglist.html>

## 描述

查询 A 股回购计划、公告前总股本比例、回购实施进度和已回购数量金额。返回 `DataRecordPage`，自动翻完全部页；价格、金额、股数均保留上游单位。

计划金额来自 `REPURAMOUNTLOWER` / `REPURAMOUNTLIMIT`，与已回购金额分别返回；不能把阶段性成交金额当成计划上下限。起始日来自 `REPURSTARTDATE`，未开始的董事会预案通常为空；它不是行情日期 `DIM_TRADEDATE`。最新公告日期按官网 `UPD` 返回。

可选 `code`、`progress` 和日期范围，条件可以组合；不传筛选参数保持全表查询。日期按最新公告日筛选，不按回购起始日；两端留空不限制日期，只给起始日取到北京时间今天，只给结束日只查该日。进度接受 001～006 或对应中文说明。

按上游回购编号检查记录身份，排序增加该编号以稳定并列记录。重复页、缺页或总数漂移会整轮重取一次，仍不完整抛 `IncompleteReportError`，最后一轮领域记录在异常 `partial` 中。

完整分页真网复核、字段缺失防护和质量检查见 [新增接口全量复核记录](../../../corporate-actions-revalidation-2026-12-07.md)。

## 输入参数 `StockRepurchaseQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str \| None` | 否 | `None` | 6 位 A 股代码；留空不限制股票 |
| `start_date` | `str \| None` | 否 | `None` | 最新公告起始日 YYYYMMDD；只给起始取到北京时间今天；两端留空不限制日期 |
| `end_date` | `str \| None` | 否 | `None` | 最新公告结束日 YYYYMMDD；只给结束只查该日 |
| `progress` | `str \| None` | 否 | `None` | 001 董事会预案 / 002 股东大会通过 / 003 股东大会否决 / 004 实施中 / 005 停止实施 / 006 完成实施，也接受对应中文进度；留空不限 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前 dataset 的领域字段顺序 |
| `total` | `int` | — | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | — | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 股票代码（`DIM_SCODE`） |
| `name` | `str` | — | 股票简称（`SECURITYSHORTNAME`） |
| `latest_price` | `float \| None` | 元 | 最新价（`NEWPRICE`） |
| `planned_price_cap` | `float \| None` | 元 | 计划回购价格上限（`REPURPRICECAP`） |
| `planned_shares_min` | `float \| None` | 股 | 计划回购数量下限（`REPURNUMLOWER`） |
| `planned_shares_max` | `float \| None` | 股 | 计划回购数量上限（`REPURNUMCAP`） |
| `share_ratio_min` | `float \| None` | % | 占公告前一日总股本比例下限（`ZSZXX`） |
| `share_ratio_max` | `float \| None` | % | 占公告前一日总股本比例上限（`ZSZSX`） |
| `planned_amount_min` | `float \| None` | 元 | 计划回购金额下限（`REPURAMOUNTLOWER`） |
| `planned_amount_max` | `float \| None` | 元 | 计划回购金额上限（`REPURAMOUNTLIMIT`） |
| `start_date` | `str \| None` | — | 回购起始时间（`REPURSTARTDATE`） |
| `progress` | `str \| None` | — | 实施进度（`REPURPROGRESS`） |
| `repurchased_price_min` | `float \| None` | 元 | 已回购股份价格下限（`REPURPRICELOWER1`） |
| `repurchased_price_max` | `float \| None` | 元 | 已回购股份价格上限（`REPURPRICECAP1`） |
| `repurchased_shares` | `float \| None` | 股 | 已回购股份数量（`REPURNUM`） |
| `repurchased_amount` | `float \| None` | 元 | 已回购金额（`REPURAMOUNT`） |
| `latest_notice_date` | `str \| None` | — | 最新公告日期（`UPD`） |

## DataFrame 列

DataFrame 默认使用完整中文列，顺序与领域字段一致，可通过 `columns={"code": "证券代码"}` 改名；空结果保留列。比例按上游百分数原值返回，日期输出 `YYYY-MM-DD`，缺失值不转换为零。

查询日期、代码等文本参数传入数字、布尔值、列表等错误类型会在创建 HTTP 客户端前抛 `ValueError`；可选文本参数只把 `None` 或空字符串视为留空。自定义列名不得彼此重名，也不得与保留的默认列名冲突，冲突时抛 `ValueError`，空结果同样校验。

## 接口示例（领域模型）

```python
from em import stock_repurchase_em
from em.domain.queries import StockRepurchaseQuery

print("回购计划")
page = stock_repurchase_em(StockRepurchaseQuery())
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("按代码、公告日和进度筛选回购")
page = stock_repurchase_em(
    StockRepurchaseQuery(code="605060", start_date="20261205", end_date="20261205", progress="004")
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-07。[原始请求与响应](../../../../tests/fixtures/eastmoney/corporate_actions.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
回购计划
total: 6013
{'code': '688797', 'name': '臻宝科技', 'latest_price': 179.76, 'planned_price_cap': 270.0, 'planned_shares_min': 296296.0, 'planned_shares_max': 444444.0, 'share_ratio_min': 0.190801362115, 'share_ratio_max': 0.286202043172, 'planned_amount_min': 80000000.0, 'planned_amount_max': 120000000.0, 'start_date': None, 'progress': '董事会预案', 'repurchased_price_min': None, 'repurchased_price_max': None, 'repurchased_shares': None, 'repurchased_amount': None, 'latest_notice_date': '2026-12-05'}
{'code': '688646', 'name': '逸飞激光', 'latest_price': 56.68, 'planned_price_cap': 83.45, 'planned_shares_min': 1198300.0, 'planned_shares_max': 2396600.0, 'share_ratio_min': 1.272585823026, 'share_ratio_max': 2.545171646053, 'planned_amount_min': 100000000.0, 'planned_amount_max': 200000000.0, 'start_date': '2026-12-04', 'progress': '董事会预案', 'repurchased_price_min': None, 'repurchased_price_max': None, 'repurchased_shares': None, 'repurchased_amount': None, 'latest_notice_date': '2026-12-05'}

按代码、公告日和进度筛选回购
total: 1
{'code': '605060', 'name': '联德股份', 'latest_price': 28.48, 'planned_price_cap': 40.0, 'planned_shares_min': 625000.0, 'planned_shares_max': 1250000.0, 'share_ratio_min': 0.259786683958, 'share_ratio_max': 0.519573367916, 'planned_amount_min': 25000000.0, 'planned_amount_max': 50000000.0, 'start_date': '2026-12-01', 'progress': '实施中', 'repurchased_price_min': 28.3, 'repurchased_price_max': 30.26, 'repurchased_shares': 170000.0, 'repurchased_amount': 5014100.0, 'latest_notice_date': '2026-12-05'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_repurchase_em
from em.domain.queries import StockRepurchaseQuery

print("回购计划")
df = df_stock_repurchase_em(StockRepurchaseQuery())
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("按代码、公告日和进度筛选回购")
df = df_stock_repurchase_em(
    StockRepurchaseQuery(code="605060", start_date="20261205", end_date="20261205", progress="004")
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
回购计划
       代码    名称     最新价  回购价格上限     计划股数下限     计划股数上限    股数占比下限    股数占比上限       计划金额下限       计划金额上限         起始日     进度 已回购最低价 已回购最高价 已回购股数 已回购金额       最新公告日
0  688797  臻宝科技  179.76  270.00   296296.0   444444.0  0.190801  0.286202   80000000.0  120000000.0        None  董事会预案   None   None  None  None  2026-12-05
1  688646  逸飞激光   56.68   83.45  1198300.0  2396600.0  1.272586  2.545172  100000000.0  200000000.0  2026-12-04  董事会预案   None   None  None  None  2026-12-05

按代码、公告日和进度筛选回购
       代码    名称    最新价  回购价格上限    计划股数下限     计划股数上限    股数占比下限    股数占比上限      计划金额下限      计划金额上限         起始日   进度  已回购最低价  已回购最高价     已回购股数      已回购金额  \
0  605060  联德股份  28.48    40.0  625000.0  1250000.0  0.259787  0.519573  25000000.0  50000000.0  2026-12-01  实施中    28.3   30.26  170000.0  5014100.0

        最新公告日
0  2026-12-05
```
