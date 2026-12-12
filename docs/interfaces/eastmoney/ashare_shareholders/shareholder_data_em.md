# 股东数据统一查询接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py`

## 接口名称

`shareholder_data_em` / `df_shareholder_data_em`：股东户数、十大股东/流通股东及股东变动、分析、统计、协同数据；由 dataset 选择报表，报告期留空取最新

接口通过 `ShareholderQuery.dataset` 选择股东报表，复用数据中心的请求、分页和重试逻辑。返回 `DataRecordPage`；`fields` 给出本次查询的稳定领域字段顺序，`items` 中每条 `DataRecord` 可用 `as_dict()` 转为字典。

## 目标地址

- <https://data.eastmoney.com/gdhs/>
- <https://data.eastmoney.com/gdfx/>

## 描述

查询股东户数、十大股东、十大流通股东、股东变动、持股分析、持股统计和股东协同。数据来自东方财富数据中心，对应上游同类接口；按 dataset 选择报表，宽字段结果以 `DataRecordPage.fields` 和 `DataRecord.values` 返回，应用层自动翻完全部页。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `count` | 股东户数 | `report_date` 可选，留空取各股最新；可传 `code` |
| `count_history` | 个股股东户数全历史（23 列） | 必须传 6 位 `code`；忽略 `report_date`，返回该股全部统计期 |
| `holdings` | 十大股东持股明细 | `report_date`（留空：给了 `code` 取该股最新报告期，否则取最近季末）、`code`、`holder_type`、`change_type` |
| `free_holdings` | 十大流通股东明细 | `report_date`（留空：给了 `code` 取该股最新报告期，否则取最近季末）、`code` |
| `holder_change` | 股东持股变动统计 | `report_date`（留空取最近季末） |
| `holder_analysis` | 股东持股分析 | `report_date`（留空：给了 `code` 取该股最新报告期，否则取最近季末）、`code` |
| `holder_statistics` | 股东持股统计 | `report_date`（留空取最近季末） |
| `holder_teamwork` | 股东协同 | `holder_type`（传“全部”可取消过滤） |

## 参数与日期规则

`dataset` 默认 `holdings`；`report_date`、`code`、`limit` 默认 `None`；`holder_type` 默认“个人”，`change_type` 默认“新进”。后两项仅过滤 `holdings`，其中 `holder_type` 还用于 `holder_teamwork`。

日期为 `YYYYMMDD`，校验实际日历日期。持股报表一般传季末，`count` 可传其他统计日。`count` 留空报告期时使用 `RPT_HOLDERNUMLATEST` 取各股最新记录，指定日期时使用 `RPT_HOLDERNUM_DET`；`count_history` 固定使用 `RPT_HOLDERNUM_DET`，必须传 6 位 `code`，忽略 `report_date`，按 `END_DATE` 降序返回该股全部历史 23 列（含 `SECUCODE`、股本变动、统计日收盘价与市场代码）；其他有报告期的 dataset 留空时，未给 `code` 取最近季末，给了 `code` 的个股报表（holdings / free_holdings / holder_analysis）取该股最新 `END_DATE`。`holdings` 取最新报告期时不带 `holder_type` / `change_type` 过滤，若该期没有匹配的股东则返回空结果，不会回退到更早的报告期。全市场股东报表数据量可能很大：`holdings` / `free_holdings` / `holder_change` / `holder_analysis` / `holder_statistics` 不传 `limit` 时默认只取前 10000 条，`holder_teamwork` 默认前 5000 条；传 `limit=0` 才取全部。`code` 仅作用于上表列明的数据集。`count_history` 的 `change_reason` 在抽样中上游为空；字段保留以兼容上游后续回填。

## 输入参数 `ShareholderQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"holdings"` | count / count_history / holdings / free_holdings / holder_change / holder_analysis / holder_statistics / holder_teamwork |
| `report_date` | `str \| None` | 否 | `None` | 报告期 YYYYMMDD，持股报表一般使用季末；留空时 count 取各股最新，未给 code 的其他报表取最近季末，给了 code 的个股报表取该股最新报告期；count_history 与 holder_teamwork 不使用 |
| `code` | `str \| None` | 否 | `None` | 股票代码；支持 count_history（必填 6 位）、holdings、free_holdings、holder_analysis、count |
| `holder_type` | `str` | 否 | `"个人"` | 股东类型过滤，仅 holdings / holder_teamwork 使用；“其它”会按上游写法“其他”归一（忽略首尾空白） |
| `change_type` | `str` | 否 | `"新进"` | 持股变动过滤，仅 holdings 使用：新进 / 增加 / 不变 / 减少 |
| `limit` | `int \| None` | 否 | `None` | 最多返回条数；None 时 holdings / free_holdings / holder_change / holder_analysis / holder_statistics 默认 10000 条、holder_teamwork 默认 5000 条，其他数据集不限制；0 表示不限制 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

`holdings` 每页 50 条，其余报表每页 500 条；查无数据时 `total=0`、`items=()`，仍保留 `fields`。`limit` 截断时 `total` 仍是上游总数，`items` 只含前 N 条。

## DataFrame 列

DataFrame 默认使用上表英文领域字段，顺序与 `fields` 一致；`columns={"code": "代码"}` 可改名，未指定的字段保留英文，空结果也保留列。代码和名称为字符串（缺失时空串），其他文本、日期缺失为 `None`，数值统一为 `float | None`。日期输出 `YYYY-MM-DD`。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

股数、金额保持上游原值；下表明确标出已知单位。`holder_statistics` 的涨幅列保留上游统计值，未声明百分比缩放，不能直接与 `holder_analysis` 的涨跌幅混用。原始股票列表不拆分。

### count

报表：`RPT_HOLDERNUMLATEST` / `RPT_HOLDERNUM_DET`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `END_DATE` | — | 本次统计日 |
| `previous_report_date` | `PRE_END_DATE` | — | 上次统计日 |
| `notice_date` | `HOLD_NOTICE_DATE` | — | 公告日 |
| `holder_count` | `HOLDER_NUM` | 户 | 股东户数 |
| `previous_holder_count` | `PRE_HOLDER_NUM` | 户 | 上期股东户数 |
| `holder_count_change` | `HOLDER_NUM_CHANGE` | 户 | 股东户数变化 |
| `holder_count_change_pct` | `HOLDER_NUM_RATIO` | % | 股东户数变化比例 |
| `interval_change_pct` | `INTERVAL_CHRATE` | % | 区间涨跌幅 |
| `average_market_value` | `AVG_MARKET_CAP` | 元 / 户 | 户均市值 |
| `average_shares` | `AVG_HOLD_NUM` | 股 / 户 | 户均持股数 |
| `total_market_value` | `TOTAL_MARKET_CAP` | 元 | 总市值 |
| `total_shares` | `TOTAL_A_SHARES` | 股 | 总股本 |

### count_history

报表：`RPT_HOLDERNUM_DET`。必须传 6 位 `code`，返回该股全部统计期（实测 002631 共 136 期），按 `END_DATE` 降序；`PRE_E_DATE`、`HOLD_N_DATE` 保留上游 `MM/DD` 文本。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `secucode` | `SECUCODE` | — | 带市场后缀的证券代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `holder_count` | `HOLDER_NUM` | 户 | 股东户数（历史） |
| `previous_holder_count` | `PRE_HOLDER_NUM` | 户 | 上期股东户数 |
| `holder_count_change` | `HOLDER_NUM_CHANGE` | 户 | 股东户数变化 |
| `holder_count_change_pct` | `HOLDER_NUM_RATIO` | % | 股东户数变化比例 |
| `interval_change_pct` | `INTERVAL_CHRATE` | % | 区间涨跌幅 |
| `report_date` | `END_DATE` | — | 本次统计日 |
| `previous_report_date` | `PRE_END_DATE` | — | 上次统计日 |
| `previous_report_date_short` | `PRE_E_DATE` | — | 上游上次统计日短文本 |
| `average_market_value` | `AVG_MARKET_CAP` | 元 / 户 | 户均市值 |
| `average_shares` | `AVG_HOLD_NUM` | 股 / 户 | 户均持股数 |
| `total_market_value` | `TOTAL_MARKET_CAP` | 元 | 总市值 |
| `total_shares` | `TOTAL_A_SHARES` | 股 | 总股本 |
| `notice_date` | `HOLD_NOTICE_DATE` | — | 公告日 |
| `notice_date_short` | `HOLD_N_DATE` | — | 上游公告日短文本 |
| `change_shares` | `CHANGE_SHARES` | 股 | 股本变动数量 |
| `change_reason` | `CHANGE_REASON` | — | 股本变动原因 |
| `close_price` | `CLOSE_PRICE` | 元 | 统计日收盘价 |
| `trade_market_code` | `TRADE_MARKET_CODE` | — | 上游交易市场代码 |
| `org_code` | `ORG_CODE` | — | 上游机构代码 |
| `report` | `REPORT` | — | 上游报告标识 |

### holdings

报表：`RPT_DMSK_HOLDERS`。默认仅查询“个人”“新进”记录。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `holder_type` | `HOLDER_NEWTYPE` | — | 股东类型 |
| `rank` | `RANK` | — | 排名 |
| `report_date` | `END_DATE` | — | 报告期 |
| `shares` | `HOLD_NUM` | 股 | 持股数量 |
| `shares_change` | `HOLD_NUM_CHANGE` | 股 | 持股数量变化 |
| `shares_change_pct` | `HOLD_RATIO_CHANGE` | % | 持股比例变化 |
| `change_type` | `HOLDNUM_CHANGE_NAME` | — | 持股变动类型 |
| `market_value` | `HOLDER_MARKET_CAP` | 元 | 持股市值 |
| `notice_date` | `NOTICE_DATE` | — | 公告日 |

### free_holdings

报表：`RPT_F10_EH_FREEHOLDERS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `holder_type` | `HOLDER_TYPE` | — | 股东类型 |
| `share_type` | `SHARES_TYPE` | — | 股份类型 |
| `rank` | `HOLDER_RANK` | — | 排名 |
| `report_date` | `END_DATE` | — | 报告期 |
| `shares` | `HOLD_NUM` | 股 | 持股数量 |
| `shares_change` | `XZCHANGE` | 股 | 持股数量变化 |
| `shares_change_pct` | `CHANGE_RATIO` | % | 持股比例变化 |
| `change_type` | `HOLDNUM_CHANGE_NAME` | — | 持股变动类型 |
| `market_value` | `HOLDER_MARKET_CAP` | 元 | 持股市值 |
| `notice_date` | `UPDATE_DATE` | — | 公告日 |

### holder_change

报表：`RPT_HOLDERS_BASIC_INFO`。统计按股东聚合，不支持按股票代码过滤。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `holder_type` | `HOLDER_TYPE` | — | 股东类型 |
| `total_holdings` | `HOLDER_NUM` | — | 持股只数 |
| `new_holdings` | `HOLDADD_NUM` | — | 新进只数 |
| `increased_holdings` | `HOLDUP_NUM` | — | 增持只数 |
| `unchanged_holdings` | `HOLDUNCHANGED_NUM` | — | 不变只数 |
| `reduced_holdings` | `HOLDDOWN_NUM` | — | 减持只数 |
| `market_value` | `HOLDER_MARKET_CAP` | 元 | 持股市值 |
| `stocks` | `SEAB_JOIN` | — | 上游股票列表文本 |

### holder_analysis

报表：`RPT_CUSTOM_DMSK_HOLDERS_JOIN_HOLDER_SHAREANALYSIS`。

最后三列为计算字段，使用 `columns=基础列;D10_ADJCHRATE,D30_ADJCHRATE,D60_ADJCHRATE` 请求；不能直接混入分号前的基础列，否则上游返回 `9501`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `holder_type` | `HOLDER_TYPE_ORG` | — | 股东类型 |
| `rank` | `RANK` | — | 排名 |
| `report_date` | `END_DATE` | — | 报告期 |
| `shares` | `HOLD_NUM` | 股 | 持股数量 |
| `shares_change` | `HOLD_NUM_CHANGE` | 股 | 持股数量变化 |
| `shares_change_pct` | `HOLD_RATIO_CHANGE` | % | 持股比例变化 |
| `change_type` | `HOLDNUM_CHANGE_NAME` | — | 持股变动类型 |
| `market_value` | `HOLDER_MARKET_CAP` | 元 | 持股市值 |
| `notice_date` | `NOTICE_DATE` | — | 公告日 |
| `change_after_10d` | `D10_ADJCHRATE` | % | 公告后 10 交易日涨跌幅 |
| `change_after_30d` | `D30_ADJCHRATE` | % | 公告后 30 交易日涨跌幅 |
| `change_after_60d` | `D60_ADJCHRATE` | % | 公告后 60 交易日涨跌幅 |

### holder_statistics

报表：`RPT_COOPHOLDERS_ANALYSIS`；固定过滤 `HOLDNUM_CHANGE_TYPE="001"`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `holder_type` | `HOLDER_TYPE` | — | 股东类型 |
| `statistics_count` | `STATISTICS_TIMES` | 次 | 统计次数 |
| `avg_change_10d` | `AVG_CHANGE_10TD` | — | 上游 10 日平均涨幅统计值，未缩放 |
| `max_change_10d` | `MAX_CHANGE_10TD` | — | 上游 10 日最大涨幅统计值，未缩放 |
| `min_change_10d` | `MIN_CHANGE_10TD` | — | 上游 10 日最小涨幅统计值，未缩放 |
| `avg_change_30d` | `AVG_CHANGE_30TD` | — | 上游 30 日平均涨幅统计值，未缩放 |
| `max_change_30d` | `MAX_CHANGE_30TD` | — | 上游 30 日最大涨幅统计值，未缩放 |
| `min_change_30d` | `MIN_CHANGE_30TD` | — | 上游 30 日最小涨幅统计值，未缩放 |
| `avg_change_60d` | `AVG_CHANGE_60TD` | — | 上游 60 日平均涨幅统计值，未缩放 |
| `max_change_60d` | `MAX_CHANGE_60TD` | — | 上游 60 日最大涨幅统计值，未缩放 |
| `min_change_60d` | `MIN_CHANGE_60TD` | — | 上游 60 日最小涨幅统计值，未缩放 |
| `stocks` | `SEAB_JOIN` | — | 上游股票列表文本 |

### holder_teamwork

报表：`RPT_TENHOLDERS_COOPHOLDERS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `holder_type` | `HOLDER_TYPE` | — | 股东类型 |
| `co_holder_name` | `COOPERAT_HOLDER_NAME` | — | 协同股东名称 |
| `co_holder_type` | `COOPERAT_HOLDER_TYPE` | — | 协同股东类型 |
| `cooperation_count` | `COOPERAT_NUM` | 次 | 协同次数 |
| `stocks` | `PINGJIE` | — | 上游个股详情文本 |

## 接口示例（领域模型）

```python
from em import shareholder_data_em
from em.domain.queries import ShareholderQuery

print("全市场股东户数（count）")
page = shareholder_data_em(ShareholderQuery(dataset="count", report_date="20260930"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("个股股东户数全历史（count_history）")
page = shareholder_data_em(ShareholderQuery(dataset="count_history", code="002631"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

```text
全市场股东户数（count）
total: 5414
{'code': '688981', 'name': '中芯国际', 'report_date': '2026-09-30', 'previous_report_date': '2026-06-30', 'notice_date': '2026-11-13', 'holder_count': 267691.0, 'previous_holder_count': 287089.0, 'holder_count_change': -19398.0, 'holder_count_change_pct': -6.756789706328, 'interval_change_pct': -29.4862108, 'average_market_value': 1065876.07437, 'average_shares': 9517.60044977231, 'total_market_value': 285325432224.18, 'total_shares': 2547775982.0}
{'code': '688235', 'name': '百济神州', 'report_date': '2026-09-30', 'previous_report_date': '2026-06-30', 'notice_date': '2026-11-10', 'holder_count': 37552.0, 'previous_holder_count': 39521.0, 'holder_count_change': -1969.0, 'holder_count_change_pct': -4.982161382556, 'interval_change_pct': 3.849024, 'average_market_value': 810123.596522156, 'average_shares': 3063.8916702173, 'total_market_value': 30421761296.6, 'total_shares': 115055260.0}

个股股东户数全历史（count_history）
total: 136
{'code': '002631', 'secucode': '002631.SZ', 'name': '德尔未来', 'holder_count': 31264.0, 'previous_holder_count': 31486.0, 'holder_count_change': -222.0, 'holder_count_change_pct': -0.705075271549, 'interval_change_pct': 17.91044776, 'report_date': '2026-11-30', 'previous_report_date': '2026-11-20', 'previous_report_date_short': '11/20', 'average_market_value': 221609.142652572, 'average_shares': 25501.6274628966, 'total_market_value': 6928388235.89, 'total_shares': 797282881.0, 'notice_date': '2026-12-02', 'notice_date_short': '12/02', 'change_shares': 0.0, 'change_reason': None, 'close_price': 8.69, 'trade_market_code': '069001002001', 'org_code': '10190953', 'report': None}
{'code': '002631', 'secucode': '002631.SZ', 'name': '德尔未来', 'holder_count': 31486.0, 'previous_holder_count': 30606.0, 'holder_count_change': 880.0, 'holder_count_change_pct': 2.875253218323, 'interval_change_pct': -24.33264887, 'report_date': '2026-11-20', 'previous_report_date': '2026-11-10', 'previous_report_date_short': '11/10', 'average_market_value': 186621.826620403, 'average_shares': 25321.8217938131, 'total_market_value': 5875974832.97, 'total_shares': 797282881.0, 'notice_date': '2026-11-30', 'notice_date_short': '11/30', 'change_shares': 0.0, 'change_reason': None, 'close_price': 7.37, 'trade_market_code': '069001002001', 'org_code': '10190953', 'report': None}
```

## 接口示例（DataFrame）

```python
from em import df_shareholder_data_em
from em.domain.queries import ShareholderQuery

print("全市场股东户数（count）")
df = df_shareholder_data_em(ShareholderQuery(dataset="count", report_date="20260930"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("个股股东户数全历史（count_history）")
df = df_shareholder_data_em(ShareholderQuery(dataset="count_history", code="002631"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
全市场股东户数（count）
     code  name report_date previous_report_date notice_date  holder_count  previous_holder_count  holder_count_change  holder_count_change_pct  \
0  688981  中芯国际  2026-09-30           2026-06-30  2026-11-13      267691.0               287089.0             -19398.0                -6.756790
1  688235  百济神州  2026-09-30           2026-06-30  2026-11-10       37552.0                39521.0              -1969.0                -4.982161

   interval_change_pct  average_market_value  average_shares  total_market_value  total_shares
0           -29.486211          1.065876e+06      9517.60045        2.853254e+11  2.547776e+09
1             3.849024          8.101236e+05      3063.89167        3.042176e+10  1.150553e+08

个股股东户数全历史（count_history）
     code   secucode  name  holder_count  previous_holder_count  holder_count_change  holder_count_change_pct  interval_change_pct report_date  \
0  002631  002631.SZ  德尔未来       31264.0                31486.0               -222.0                -0.705075            17.910448  2026-11-30
1  002631  002631.SZ  德尔未来       31486.0                30606.0                880.0                 2.875253           -24.332649  2026-11-20

  previous_report_date previous_report_date_short  average_market_value  average_shares  total_market_value  total_shares notice_date notice_date_short  \
0           2026-11-20                      11/20         221609.142653    25501.627463        6.928388e+09   797282881.0  2026-12-02             12/02
1           2026-11-10                      11/10         186621.826620    25321.821794        5.875975e+09   797282881.0  2026-11-30             11/30

   change_shares change_reason  close_price trade_market_code  org_code report
0            0.0          None         8.69      069001002001  10190953   None
1            0.0          None         7.37      069001002001  10190953   None
```
