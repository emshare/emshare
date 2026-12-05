# 股权质押统一查询接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_pledge/pledge_data/pledge_data_em.py`

## 接口名称

`pledge_data_em` / `df_pledge_data_em`：股权质押市场概况、上市公司质押比例、明细、行业和机构分布；由 dataset 选择报表，日期留空取最近交易日

`PledgeQuery.dataset` 选择质押报表，返回 `DataRecordPage`。`fields` 是稳定领域字段顺序，DataFrame 版按该顺序输出列。

## 目标地址

- <https://data.eastmoney.com/gpzy/>

## 描述

查询股权质押市场概况、上市公司质押比例、重要股东质押明细、行业统计和质押机构分布。数据来自东方财富数据中心，对应上游同类接口；按 dataset 选择报表；返回动态字段 `DataRecordPage`，自动翻完全部页。

## dataset 与条件

| dataset | 数据集 | 可用条件 |
| --- | --- | --- |
| `profile` | 质押市场概况 | 无额外条件，取全部可用历史 |
| `ratio` | 上市公司质押比例 | `date`（留空取最近交易日）、`code` |
| `details` | 重要股东质押明细 | `code` 可选；未给时取最近公告日 |
| `industry` | 行业质押统计 | 无额外条件 |
| `institutions` | 质押机构分布 | `institution_type=bank` 或 `securities` |

## 参数、日期与结果

`dataset` 默认 `ratio`，`date`、`code` 默认 `None`，`institution_type` 默认 `securities`。`date` 仅过滤 `ratio`，必须为有效日历日期 `YYYYMMDD`，留空取最近交易日；`code` 仅用于 `ratio` / `details`，`details` 未给 `code` 时取最近公告日，给定 `code` 时取该股全部历史。机构类型映射为上游 `PFORG_TYPE="银行Ⅱ"` / `"证券Ⅱ"`。

`industry` 返回各行业的最新统计快照，不同行业的 `trade_date` 可能不同；不宜直接当作同一交易日的横截面比较。

## 输入参数 `PledgeQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"ratio"` | profile / ratio / details / industry / institutions |
| `date` | `str \| None` | 否 | `None` | ratio 的交易日 YYYYMMDD；留空取最近交易日 |
| `code` | `str \| None` | 否 | `None` | 股票代码，details / ratio 可用；details 未给 code 时取最近公告日 |
| `institution_type` | `str` | 否 | `"securities"` | institutions 的机构类型：bank / securities |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

默认每页 500 条，查无数据时返回空 `items` 并保留 `fields`。

## DataFrame 列

DataFrame 默认使用同序英文领域字段，可通过 `columns={"code": "代码"}` 改名；空结果也保留列。数值为 `float | None`，文本和日期为 `str | None`，`code` 缺失时为空串。日期输出 `YYYY-MM-DD`。比例统一为 %：`profile.PM_RATIO` 除以 100；机构三个风险比例乘以 100，如 `0.65 → 65.0`；其他比例直接使用上游百分数。缺失值、`-` 不转换为零。

股数、市值和价格保持上游原值。2026-12-03 已核对官网页面和格式化脚本：市场与行业汇总的原始股数、金额分别为万股、万元，机构质押数量为万股；官网用 `zoom: 4`（乘 10000）显示为股、元。本接口保留表中原始单位，未应用页面的展示放大。核对来源与真实样本见 [在线验收记录](../unified_reports_livecheck.md)。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

### profile

报表：`RPT_CSDC_STATISTICS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `pledge_ratio` | `PM_RATIO` | % | 上游值 ÷ 100 |
| `company_count` | `PLEDGE_CO_NUM` | 家 | 公司家数 |
| `deal_count` | `DAILY_STATISTICS` | 笔 | 交易笔数 |
| `pledged_shares` | `TOTAL_PLEDGED_SHARES` | 万股 | 质押股数 |
| `pledged_market_value` | `PLEDGE_MARKET_VALUE` | 万元 | 质押市值 |
| `csi_300` | `CSI_300_INDEX` | 点 | 沪深 300 点位 |
| `csi_300_change_pct` | `CSI_300_CHG` | % | 沪深 300 涨跌幅 |

### ratio

报表：`RPT_CSDC_LIST`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `industry` | `INDUSTRY` | — | 所属行业 |
| `pledge_ratio` | `PLEDGE_RATIO` | % | 质押比例 |
| `pledged_shares` | `REPURCHASE_BALANCE` | 万股 | 质押股数 |
| `pledged_market_value` | `PLEDGE_MARKET_CAP` | 万元 | 质押市值 |
| `deal_count` | `PLEDGE_DEAL_NUM` | 笔 | 交易笔数 |
| `unrestricted_pledged_shares` | `REPURCHASE_UNLIMITED_BALANCE` | 万股 | 无限售质押股数 |
| `restricted_pledged_shares` | `REPURCHASE_LIMITED_BALANCE` | 万股 | 有限售质押股数 |
| `one_year_change_pct` | `Y1_CLOSE_ADJCHRATE` | % | 近一年涨跌幅 |
| `industry_code` | `INDUSTRY_CODE` | — | 行业代码 |

### details

报表：`RPTA_APP_ACCUMDETAILS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `pledged_shares` | `PF_NUM` | 股 | 质押股数 |
| `holder_pledge_ratio` | `PF_HOLD_RATIO` | % | 股东质押比例 |
| `total_shares_pledge_ratio` | `PF_TSR` | % | 质押股份占总股本比例 |
| `institution` | `PF_ORG` | — | 质押机构 |
| `latest_price` | `CLOSE_PRICE` | 元 | 最新价 |
| `pledge_close_price` | `CLOSE_FORWARD_ADJPRICE` | 元 | 质押收盘价 |
| `estimated_closeout_price` | `OPENLINE` | 元 | 预估平仓价 |
| `start_date` | `PF_START_DATE` | — | 质押开始日 |
| `end_date` | `ACTUAL_UNFREEZE_DATE` | — | 实际解除日，可空 |
| `status` | `UNFREEZE_STATE` | — | 状态 |
| `notice_date` | `NOTICE_DATE` | — | 公告日 |

### industry

报表：`RPT_CSDC_INDUSTRY_STATISTICS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `industry_code` | `INDUSTRY_CODE` | — | 行业代码 |
| `industry` | `INDUSTRY` | — | 行业名称 |
| `trade_date` | `TRADE_DATE` | — | 统计日 |
| `average_pledge_ratio` | `AVERAGE_PLEDGE_RATIO` | % | 平均质押比例 |
| `company_count` | `ORG_NUM` | 家 | 公司家数 |
| `deal_count` | `PLEDGE_TOTAL_NUM` | 笔 | 交易笔数 |
| `pledged_shares` | `TOTAL_PLEDGE_SHARES` | 万股 | 质押股数 |
| `pledged_market_value` | `PLEDGE_TOTAL_MARKETCAP` | 万元 | 质押市值 |

### institutions

报表：`RPT_GDZY_ZYJG_SUM`；三个风险比例由 0～1 比例转换为百分比。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `institution` | `SECURITY_NAME_ABBR` | — | 质押机构 |
| `company_count` | `ORG_NUM` | 家 | 公司家数 |
| `deal_count` | `PLEDGE_DEAL_NUM` | 笔 | 交易笔数 |
| `pledged_shares` | `PLEDGE_NUM` | 万股 | 质押股数 |
| `below_warning_ratio` | `WARNING_STATE_1_RATE` | % | 上游值 × 100 |
| `warning_ratio` | `WARNING_STATE_2_RATE` | % | 上游值 × 100 |
| `closeout_ratio` | `WARNING_STATE_3_RATE` | % | 上游值 × 100 |

## 接口示例（领域模型）

```python
from em import pledge_data_em
from em.domain.queries import PledgeQuery

page = pledge_data_em(PledgeQuery(dataset="ratio", date="20261127", code="600370"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

```text
('code', 'name', 'trade_date', 'industry', 'pledge_ratio', 'pledged_shares', 'pledged_market_value', 'deal_count', 'unrestricted_pledged_shares', 'restricted_pledged_shares', 'one_year_change_pct', 'industry_code') 1
{'code': '600370', 'name': '*ST三房', 'trade_date': '2026-11-27', 'industry': '化学纤维', 'pledge_ratio': 78.74, 'pledged_shares': 316745.56, 'pledged_market_value': 427606.506, 'deal_count': 34.0, 'unrestricted_pledged_shares': 316745.56, 'restricted_pledged_shares': 0.0, 'one_year_change_pct': -42.79661017, 'industry_code': '471'}
```

## 接口示例（DataFrame）

```python
from em import df_pledge_data_em
from em.domain.queries import PledgeQuery

df = df_pledge_data_em(PledgeQuery(dataset="ratio", date="20261127", code="600370"))
```

## 数据示例（DataFrame）

```text
     code   name  trade_date industry  ...  unrestricted_pledged_shares  restricted_pledged_shares  one_year_change_pct  industry_code
0  600370  *ST三房  2026-11-27     化学纤维  ...                    316745.56                        0.0            -42.79661            471
```
