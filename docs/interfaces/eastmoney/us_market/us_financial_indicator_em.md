# 美股历史主要指标接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_financial_indicator/us_financial_indicator_em.py`

## 接口名称

`us_financial_indicator_em` / `df_us_financial_indicator_em`：美股历史主要指标：年报/单季报/累计季报；由 dataset 和 code 选择，普通与下划线 ticker 双分支

## 目标地址

- <https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx>

## 描述

东方财富美股 F10 历史主要指标。输入美股 ticker 后先经公司资料表把代码解析为正式 `SECUCODE`（TSLA→TSLA.O、BRK_A→BRK_A.N），再按 `DATE_TYPE_CODE` 选择口径：`annual` 年报 `001`，`single` 单季报 `003/006/007/008`，`cumulative` 累计季报 `002/004`；返回 `DataRecordPage`，保留报告类型、报告期标签、币种、准则、公告日与报告起止等身份字段。普通企业分支（`RPT_USF10_FN_GMAININDICATOR`）与含下划线 ticker 的保险分支（`RPT_USF10_FN_IMAININDICATOR`）上游字段集不同：本接口输出两分支字段并集（60 列），当前分支不适用的字段为 `None`，不丢任何已返回指标。价格金额类指标按报表币种（如美元），比率为百分数，周转率为次/天，流动性与速动比率为倍；未单独核实的保险口径 `PAYOUT_RATIO` / `CAPITIAL_RATIO` 按上游原值保留并明确标注。

## 限量 / 参数规则

上游每页 500 条，应用层自动翻完所有页，校验总条数、页长与记录身份（`SECUCODE` + 报告期 + 类型代码）唯一，不返回残缺快照。`code` 仅接受字母/数字/下划线 ticker，包含点号的代码（如 `BRK.A`）在发请求前直接报错，提示改用下划线形式 `BRK_A`；下划线 ticker 自动走保险指标分支。`dataset` 仅接受 `annual` / `single` / `cumulative`，非法值显式报错；无数据时返回空页并保留完整 60 列字段定义。公司资料查无结果时抛 `SecurityNotFoundError`。

## 输入参数 `UsFinancialIndicatorQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"annual"` | annual 年报 / single 单季报 / cumulative 累计季报 |
| `code` | `str` | 否 | `"TSLA"` | 美股 ticker（如 TSLA、BRK_A，不接受点号形式） |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

60 列完整中文列，普通与下划线分支并集统一输出；金额类标注美元，比率类标注 %，周转率标注次，天数标注天，比率为倍；空结果保留全部列头。传 `columns={"roe_avg": "ROE"}` 可按领域字段覆盖列名。

## dataset 与条件

| dataset | 条件 |
| --- | --- |
| `annual` | `dataset="annual"`：DATE_TYPE_CODE="001" 年报 |
| `single` | `dataset="single"`：DATE_TYPE_CODE in ("003","006","007","008") 单季报 |
| `cumulative` | `dataset="cumulative"`：DATE_TYPE_CODE in ("002","004") 累计季报 |

## 字段映射

### annual

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O / BRK_A.N） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `inner_code` | `SECURITY_INNER_CODE` | — | 证券内部代码 |
| `accounting_standard` | `ACCOUNTING_STANDARDS / ACCOUNT_STANDARD_NAME` | — | 会计准则名称（普通/下划线分支合并） |
| `accounting_standard_code` | `ACCOUNT_STANDARD` | — | 会计准则代码（下划线 ticker 分支提供） |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |
| `start_date` | `START_DATE` | — | 报告起始日 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `std_report_date` | `STD_REPORT_DATE` | — | 标准报告期 |
| `fiscal_year` | `FINANCIAL_DATE / FISCAL_YEAR` | — | 财年截止日（月-日，普通/下划线分支合并） |
| `currency` | `CURRENCY / CURRENCY_NAME` | — | 报表币种中文名（普通/下划线分支合并） |
| `currency_code` | `CURRENCY_ABBR / CURRENCY` | — | 币种代码（普通/下划线分支合并） |
| `date_type` | `DATE_TYPE` | — | 报告类型名称（年报/单季报/累计季报） |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告类型代码 |
| `report_type` | `REPORT_TYPE` | — | 报告期标签（如 2025/FY） |
| `report_data_type` | `REPORT_DATA_TYPE` | — | 报告期说明 |
| `orgtype` | `ORGTYPE` | — | 公司类型 |
| `operate_income` | `OPERATE_INCOME` | 美元 | 营业总收入（普通企业分支） |
| `operate_income_yoy` | `OPERATE_INCOME_YOY` | % | 营业总收入同比 |
| `gross_profit` | `GROSS_PROFIT` | 美元 | 毛利润（普通企业分支） |
| `gross_profit_yoy` | `GROSS_PROFIT_YOY` | % | 毛利润同比 |
| `gross_profit_ratio` | `GROSS_PROFIT_RATIO` | % | 毛利率（普通企业分支） |
| `net_profit_ratio` | `NET_PROFIT_RATIO` | % | 净利率（普通企业分支） |
| `accounts_rece_tr` | `ACCOUNTS_RECE_TR` | 次 | 应收账款周转率 |
| `inventory_tr` | `INVENTORY_TR` | 次 | 存货周转率 |
| `total_assets_tr` | `TOTAL_ASSETS_TR` | 次 | 总资产周转率 |
| `accounts_rece_tdays` | `ACCOUNTS_RECE_TDAYS` | 天 | 应收账款周转天数 |
| `inventory_tdays` | `INVENTORY_TDAYS` | 天 | 存货周转天数 |
| `total_assets_tdays` | `TOTAL_ASSETS_TDAYS` | 天 | 总资产周转天数 |
| `roe_avg` | `ROE_AVG` | % | 平均净资产收益率（普通企业分支） |
| `roe_avg_yoy` | `ROE_AVG_YOY` | % | 平均净资产收益率同比 |
| `current_ratio` | `CURRENT_RATIO` | 倍 | 流动比率（普通企业分支） |
| `speed_ratio` | `SPEED_RATIO` | 倍 | 速动比率（普通企业分支） |
| `ocf_liqdebt` | `OCF_LIQDEBT` | 倍 | 经营现金流/流动负债 |
| `debt_asset_ratio` | `DEBT_ASSET_RATIO` | % | 资产负债率（普通企业分支） |
| `debt_asset_ratio_yoy` | `DEBT_ASSET_RATIO_YOY` | % | 资产负债率同比 |
| `current_ratio_yoy` | `CURRENT_RATIO_YOY` | % | 流动比率同比 |
| `speed_ratio_yoy` | `SPEED_RATIO_YOY` | % | 速动比率同比 |
| `gross_profit_ratio_yoy` | `GROSS_PROFIT_RATIO_YOY` | % | 毛利率同比 |
| `net_profit_ratio_yoy` | `NET_PROFIT_RATIO_YOY` | % | 净利率同比 |
| `total_income` | `TOTAL_INCOME` | 美元 | 总收入（保险分支） |
| `total_income_yoy` | `TOTAL_INCOME_YOY` | % | 总收入同比 |
| `premium_income` | `PREMIUM_INCOME` | 美元 | 保费收入（保险分支） |
| `premium_income_yoy` | `PREMIUM_INCOME_YOY` | % | 保费收入同比 |
| `payout_ratio` | `PAYOUT_RATIO` | 上游原值 | PAYOUT_RATIO（保险口径，按上游原值保留，未单独页面核验） |
| `capital_ratio` | `CAPITIAL_RATIO` | 上游原值 | CAPITIAL_RATIO（保险口径，按上游原值保留，未单独页面核验） |
| `roe` | `ROE` | % | 净资产收益率（保险分支） |
| `roe_yoy` | `ROE_YOY` | % | 净资产收益率同比（保险分支） |
| `debt_ratio` | `DEBT_RATIO` | % | 负债率（保险分支） |
| `debt_ratio_yoy` | `DEBT_RATIO_YOY` | % | 负债率同比（保险分支） |
| `parent_holder_netprofit` | `PARENT_HOLDER_NETPROFIT` | 美元 | 归属于母公司股东净利润 |
| `parent_holder_netprofit_yoy` | `PARENT_HOLDER_NETPROFIT_YOY` | % | 归母净利润同比 |
| `basic_eps` | `BASIC_EPS / BASIC_EPS_CS` | 美元/股 | 基本每股收益 |
| `basic_eps_yoy` | `BASIC_EPS_YOY / BASIC_EPS_CS_YOY` | % | 基本每股收益同比 |
| `diluted_eps` | `DILUTED_EPS / DILUTED_EPS_CS` | 美元/股 | 稀释每股收益 |
| `roa` | `ROA` | % | 总资产收益率 |
| `roa_yoy` | `ROA_YOY` | % | 总资产收益率同比 |
| `equity_ratio` | `EQUITY_RATIO` | % | 股东权益比率 |

### single

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O / BRK_A.N） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `inner_code` | `SECURITY_INNER_CODE` | — | 证券内部代码 |
| `accounting_standard` | `ACCOUNTING_STANDARDS / ACCOUNT_STANDARD_NAME` | — | 会计准则名称（普通/下划线分支合并） |
| `accounting_standard_code` | `ACCOUNT_STANDARD` | — | 会计准则代码（下划线 ticker 分支提供） |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |
| `start_date` | `START_DATE` | — | 报告起始日 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `std_report_date` | `STD_REPORT_DATE` | — | 标准报告期 |
| `fiscal_year` | `FINANCIAL_DATE / FISCAL_YEAR` | — | 财年截止日（月-日，普通/下划线分支合并） |
| `currency` | `CURRENCY / CURRENCY_NAME` | — | 报表币种中文名（普通/下划线分支合并） |
| `currency_code` | `CURRENCY_ABBR / CURRENCY` | — | 币种代码（普通/下划线分支合并） |
| `date_type` | `DATE_TYPE` | — | 报告类型名称（年报/单季报/累计季报） |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告类型代码 |
| `report_type` | `REPORT_TYPE` | — | 报告期标签（如 2025/FY） |
| `report_data_type` | `REPORT_DATA_TYPE` | — | 报告期说明 |
| `orgtype` | `ORGTYPE` | — | 公司类型 |
| `operate_income` | `OPERATE_INCOME` | 美元 | 营业总收入（普通企业分支） |
| `operate_income_yoy` | `OPERATE_INCOME_YOY` | % | 营业总收入同比 |
| `gross_profit` | `GROSS_PROFIT` | 美元 | 毛利润（普通企业分支） |
| `gross_profit_yoy` | `GROSS_PROFIT_YOY` | % | 毛利润同比 |
| `gross_profit_ratio` | `GROSS_PROFIT_RATIO` | % | 毛利率（普通企业分支） |
| `net_profit_ratio` | `NET_PROFIT_RATIO` | % | 净利率（普通企业分支） |
| `accounts_rece_tr` | `ACCOUNTS_RECE_TR` | 次 | 应收账款周转率 |
| `inventory_tr` | `INVENTORY_TR` | 次 | 存货周转率 |
| `total_assets_tr` | `TOTAL_ASSETS_TR` | 次 | 总资产周转率 |
| `accounts_rece_tdays` | `ACCOUNTS_RECE_TDAYS` | 天 | 应收账款周转天数 |
| `inventory_tdays` | `INVENTORY_TDAYS` | 天 | 存货周转天数 |
| `total_assets_tdays` | `TOTAL_ASSETS_TDAYS` | 天 | 总资产周转天数 |
| `roe_avg` | `ROE_AVG` | % | 平均净资产收益率（普通企业分支） |
| `roe_avg_yoy` | `ROE_AVG_YOY` | % | 平均净资产收益率同比 |
| `current_ratio` | `CURRENT_RATIO` | 倍 | 流动比率（普通企业分支） |
| `speed_ratio` | `SPEED_RATIO` | 倍 | 速动比率（普通企业分支） |
| `ocf_liqdebt` | `OCF_LIQDEBT` | 倍 | 经营现金流/流动负债 |
| `debt_asset_ratio` | `DEBT_ASSET_RATIO` | % | 资产负债率（普通企业分支） |
| `debt_asset_ratio_yoy` | `DEBT_ASSET_RATIO_YOY` | % | 资产负债率同比 |
| `current_ratio_yoy` | `CURRENT_RATIO_YOY` | % | 流动比率同比 |
| `speed_ratio_yoy` | `SPEED_RATIO_YOY` | % | 速动比率同比 |
| `gross_profit_ratio_yoy` | `GROSS_PROFIT_RATIO_YOY` | % | 毛利率同比 |
| `net_profit_ratio_yoy` | `NET_PROFIT_RATIO_YOY` | % | 净利率同比 |
| `total_income` | `TOTAL_INCOME` | 美元 | 总收入（保险分支） |
| `total_income_yoy` | `TOTAL_INCOME_YOY` | % | 总收入同比 |
| `premium_income` | `PREMIUM_INCOME` | 美元 | 保费收入（保险分支） |
| `premium_income_yoy` | `PREMIUM_INCOME_YOY` | % | 保费收入同比 |
| `payout_ratio` | `PAYOUT_RATIO` | 上游原值 | PAYOUT_RATIO（保险口径，按上游原值保留，未单独页面核验） |
| `capital_ratio` | `CAPITIAL_RATIO` | 上游原值 | CAPITIAL_RATIO（保险口径，按上游原值保留，未单独页面核验） |
| `roe` | `ROE` | % | 净资产收益率（保险分支） |
| `roe_yoy` | `ROE_YOY` | % | 净资产收益率同比（保险分支） |
| `debt_ratio` | `DEBT_RATIO` | % | 负债率（保险分支） |
| `debt_ratio_yoy` | `DEBT_RATIO_YOY` | % | 负债率同比（保险分支） |
| `parent_holder_netprofit` | `PARENT_HOLDER_NETPROFIT` | 美元 | 归属于母公司股东净利润 |
| `parent_holder_netprofit_yoy` | `PARENT_HOLDER_NETPROFIT_YOY` | % | 归母净利润同比 |
| `basic_eps` | `BASIC_EPS / BASIC_EPS_CS` | 美元/股 | 基本每股收益 |
| `basic_eps_yoy` | `BASIC_EPS_YOY / BASIC_EPS_CS_YOY` | % | 基本每股收益同比 |
| `diluted_eps` | `DILUTED_EPS / DILUTED_EPS_CS` | 美元/股 | 稀释每股收益 |
| `roa` | `ROA` | % | 总资产收益率 |
| `roa_yoy` | `ROA_YOY` | % | 总资产收益率同比 |
| `equity_ratio` | `EQUITY_RATIO` | % | 股东权益比率 |

### cumulative

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O / BRK_A.N） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `inner_code` | `SECURITY_INNER_CODE` | — | 证券内部代码 |
| `accounting_standard` | `ACCOUNTING_STANDARDS / ACCOUNT_STANDARD_NAME` | — | 会计准则名称（普通/下划线分支合并） |
| `accounting_standard_code` | `ACCOUNT_STANDARD` | — | 会计准则代码（下划线 ticker 分支提供） |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |
| `start_date` | `START_DATE` | — | 报告起始日 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `std_report_date` | `STD_REPORT_DATE` | — | 标准报告期 |
| `fiscal_year` | `FINANCIAL_DATE / FISCAL_YEAR` | — | 财年截止日（月-日，普通/下划线分支合并） |
| `currency` | `CURRENCY / CURRENCY_NAME` | — | 报表币种中文名（普通/下划线分支合并） |
| `currency_code` | `CURRENCY_ABBR / CURRENCY` | — | 币种代码（普通/下划线分支合并） |
| `date_type` | `DATE_TYPE` | — | 报告类型名称（年报/单季报/累计季报） |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告类型代码 |
| `report_type` | `REPORT_TYPE` | — | 报告期标签（如 2025/FY） |
| `report_data_type` | `REPORT_DATA_TYPE` | — | 报告期说明 |
| `orgtype` | `ORGTYPE` | — | 公司类型 |
| `operate_income` | `OPERATE_INCOME` | 美元 | 营业总收入（普通企业分支） |
| `operate_income_yoy` | `OPERATE_INCOME_YOY` | % | 营业总收入同比 |
| `gross_profit` | `GROSS_PROFIT` | 美元 | 毛利润（普通企业分支） |
| `gross_profit_yoy` | `GROSS_PROFIT_YOY` | % | 毛利润同比 |
| `gross_profit_ratio` | `GROSS_PROFIT_RATIO` | % | 毛利率（普通企业分支） |
| `net_profit_ratio` | `NET_PROFIT_RATIO` | % | 净利率（普通企业分支） |
| `accounts_rece_tr` | `ACCOUNTS_RECE_TR` | 次 | 应收账款周转率 |
| `inventory_tr` | `INVENTORY_TR` | 次 | 存货周转率 |
| `total_assets_tr` | `TOTAL_ASSETS_TR` | 次 | 总资产周转率 |
| `accounts_rece_tdays` | `ACCOUNTS_RECE_TDAYS` | 天 | 应收账款周转天数 |
| `inventory_tdays` | `INVENTORY_TDAYS` | 天 | 存货周转天数 |
| `total_assets_tdays` | `TOTAL_ASSETS_TDAYS` | 天 | 总资产周转天数 |
| `roe_avg` | `ROE_AVG` | % | 平均净资产收益率（普通企业分支） |
| `roe_avg_yoy` | `ROE_AVG_YOY` | % | 平均净资产收益率同比 |
| `current_ratio` | `CURRENT_RATIO` | 倍 | 流动比率（普通企业分支） |
| `speed_ratio` | `SPEED_RATIO` | 倍 | 速动比率（普通企业分支） |
| `ocf_liqdebt` | `OCF_LIQDEBT` | 倍 | 经营现金流/流动负债 |
| `debt_asset_ratio` | `DEBT_ASSET_RATIO` | % | 资产负债率（普通企业分支） |
| `debt_asset_ratio_yoy` | `DEBT_ASSET_RATIO_YOY` | % | 资产负债率同比 |
| `current_ratio_yoy` | `CURRENT_RATIO_YOY` | % | 流动比率同比 |
| `speed_ratio_yoy` | `SPEED_RATIO_YOY` | % | 速动比率同比 |
| `gross_profit_ratio_yoy` | `GROSS_PROFIT_RATIO_YOY` | % | 毛利率同比 |
| `net_profit_ratio_yoy` | `NET_PROFIT_RATIO_YOY` | % | 净利率同比 |
| `total_income` | `TOTAL_INCOME` | 美元 | 总收入（保险分支） |
| `total_income_yoy` | `TOTAL_INCOME_YOY` | % | 总收入同比 |
| `premium_income` | `PREMIUM_INCOME` | 美元 | 保费收入（保险分支） |
| `premium_income_yoy` | `PREMIUM_INCOME_YOY` | % | 保费收入同比 |
| `payout_ratio` | `PAYOUT_RATIO` | 上游原值 | PAYOUT_RATIO（保险口径，按上游原值保留，未单独页面核验） |
| `capital_ratio` | `CAPITIAL_RATIO` | 上游原值 | CAPITIAL_RATIO（保险口径，按上游原值保留，未单独页面核验） |
| `roe` | `ROE` | % | 净资产收益率（保险分支） |
| `roe_yoy` | `ROE_YOY` | % | 净资产收益率同比（保险分支） |
| `debt_ratio` | `DEBT_RATIO` | % | 负债率（保险分支） |
| `debt_ratio_yoy` | `DEBT_RATIO_YOY` | % | 负债率同比（保险分支） |
| `parent_holder_netprofit` | `PARENT_HOLDER_NETPROFIT` | 美元 | 归属于母公司股东净利润 |
| `parent_holder_netprofit_yoy` | `PARENT_HOLDER_NETPROFIT_YOY` | % | 归母净利润同比 |
| `basic_eps` | `BASIC_EPS / BASIC_EPS_CS` | 美元/股 | 基本每股收益 |
| `basic_eps_yoy` | `BASIC_EPS_YOY / BASIC_EPS_CS_YOY` | % | 基本每股收益同比 |
| `diluted_eps` | `DILUTED_EPS / DILUTED_EPS_CS` | 美元/股 | 稀释每股收益 |
| `roa` | `ROA` | % | 总资产收益率 |
| `roa_yoy` | `ROA_YOY` | % | 总资产收益率同比 |
| `equity_ratio` | `EQUITY_RATIO` | % | 股东权益比率 |

## 接口示例（领域模型）

```python
from em import us_financial_indicator_em
from em.domain.queries import UsFinancialIndicatorQuery

page = us_financial_indicator_em(UsFinancialIndicatorQuery(code="TSLA", dataset="annual"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富美股 F10（datacenter /securities profile 与主要指标），采集于 2026-12-18；TSLA 年报/单季报/累计季报真实响应。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_financial_indicator_live.json)。

```text
年度指标（annual）
total: 20
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'org_code': '10266819', 'inner_code': '1000195568', 'accounting_standard': '美国会计准则', 'accounting_standard_code': None, 'notice_date': '2026-01-29', 'start_date': '2025-01-01', 'report_date': '2025-12-31', 'std_report_date': '2025-12-31', 'fiscal_year': '12-31', 'currency': '美元', 'currency_code': 'USD', 'date_type': '年报', 'date_type_code': '001', 'report_type': '2025/FY', 'report_data_type': '2025年 年报', 'orgtype': '一般企业', 'operate_income': 94827000000.0, 'operate_income_yoy': -2.9306991504, 'gross_profit': 17094000000.0, 'gross_profit_yoy': -2.0401146132, 'gross_profit_ratio': 18.0265114366, 'net_profit_ratio': 4.0652978582, 'accounts_rece_tr': 21.086724482989, 'inventory_tr': 6.369208078987, 'total_assets_tr': 0.729786513568, 'accounts_rece_tdays': 17.072352810908, 'inventory_tdays': 56.521940488598, 'total_assets_tdays': 493.294947641501, 'roe_avg': 4.8939051919, 'roe_avg_yoy': -53.2256263543, 'current_ratio': 2.164406886549, 'speed_ratio': 1.773664627609, 'ocf_liqdebt': 0.464999684682, 'debt_asset_ratio': 39.8683656735, 'debt_asset_ratio_yoy': 0.573081169, 'current_ratio_yoy': 6.8889151426, 'speed_ratio_yoy': 10.3053065885, 'gross_profit_ratio_yoy': 0.9174729079, 'net_profit_ratio_yoy': -44.4793865835, 'total_income': None, 'total_income_yoy': None, 'premium_income': None, 'premium_income_yoy': None, 'payout_ratio': None, 'capital_ratio': None, 'roe': None, 'roe_yoy': None, 'debt_ratio': None, 'debt_ratio_yoy': None, 'parent_holder_netprofit': 3794000000.0, 'parent_holder_netprofit_yoy': -46.4955577493, 'basic_eps': 1.18, 'basic_eps_yoy': -47.0852017937, 'diluted_eps': 1.08, 'roa': 2.9198540843, 'roa_yoy': -52.9166837664, 'equity_ratio': 66.3018162071}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'org_code': '10266819', 'inner_code': '1000195568', 'accounting_standard': '美国会计准则', 'accounting_standard_code': None, 'notice_date': '2026-01-29', 'start_date': '2024-01-01', 'report_date': '2024-12-31', 'std_report_date': '2024-12-31', 'fiscal_year': '12-31', 'currency': '美元', 'currency_code': 'USD', 'date_type': '年报', 'date_type_code': '001', 'report_type': '2024/FY', 'report_data_type': '2024年 年报', 'orgtype': '一般企业', 'operate_income': 97690000000.0, 'operate_income_yoy': 0.9475783535, 'gross_profit': 17450000000.0, 'gross_profit_yoy': -1.1891279728, 'gross_profit_ratio': 17.8626266762, 'net_profit_ratio': 7.3221414679, 'accounts_rece_tr': 24.650517284885, 'inventory_tr': 6.258238115665, 'total_assets_tr': 0.854351780592, 'accounts_rece_tdays': 14.604156003685, 'inventory_tdays': 57.524177467598, 'total_assets_tdays': 421.372095403778, 'roe_avg': 10.4627915041, 'roe_avg_yoy': -62.557340986, 'current_ratio': 2.024912390271, 'speed_ratio': 1.607959473995, 'ocf_liqdebt': 0.517782172721, 'debt_asset_ratio': 39.6411894814, 'debt_asset_ratio_yoy': -1.7306996179, 'current_ratio_yoy': 17.3254220322, 'speed_ratio_yoy': 28.440174933, 'gross_profit_ratio_yoy': -2.1166494146, 'net_profit_ratio_yoy': -52.6789370727, 'total_income': None, 'total_income_yoy': None, 'premium_income': None, 'premium_income_yoy': None, 'payout_ratio': None, 'capital_ratio': None, 'roe': None, 'roe_yoy': None, 'debt_ratio': None, 'debt_ratio_yoy': None, 'parent_holder_netprofit': 7091000000.0, 'parent_holder_netprofit_yoy': -52.7172101087, 'basic_eps': 2.23, 'basic_eps_yoy': -52.8541226216, 'diluted_eps': 2.04, 'roa': 6.2014622543, 'roa_yoy': -60.9320696899, 'equity_ratio': 65.6758957655}

单季报指标（single）
total: 72
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'org_code': '10266819', 'inner_code': '1000195568', 'accounting_standard': '美国会计准则', 'accounting_standard_code': None, 'notice_date': '2026-10-22', 'start_date': '2026-07-01', 'report_date': '2026-09-30', 'std_report_date': '2026-09-30', 'fiscal_year': '12-31', 'currency': '美元', 'currency_code': 'USD', 'date_type': '单季报', 'date_type_code': '006', 'report_type': '2026/Q3', 'report_data_type': '2026年 第三季报', 'orgtype': '一般企业', 'operate_income': 28046000000.0, 'operate_income_yoy': -0.1744082577, 'gross_profit': 5494000000.0, 'gross_profit_yoy': 8.705975465, 'gross_profit_ratio': 19.5892462383, 'net_profit_ratio': 2.8667189617, 'accounts_rece_tr': 6.430356528717, 'inventory_tr': 1.619882200833, 'total_assets_tr': 0.183282632066, 'accounts_rece_tdays': 13.996113527776, 'inventory_tdays': 55.559595601284, 'total_assets_tdays': 491.044890536006, 'roe_avg': 0.8935718462, 'roe_avg_yoy': -48.81844346, 'current_ratio': 1.738664427541, 'speed_ratio': 1.390645065692, 'ocf_liqdebt': 0.154672527907, 'debt_asset_ratio': 42.9337785763, 'debt_asset_ratio_yoy': 8.2960613724, 'current_ratio_yoy': -15.854159996, 'speed_ratio_yoy': -16.9229163459, 'gross_profit_ratio_yoy': 8.8958989048, 'net_profit_ratio_yoy': -42.0155009153, 'total_income': None, 'total_income_yoy': None, 'premium_income': None, 'premium_income_yoy': None, 'payout_ratio': None, 'capital_ratio': None, 'roe': None, 'roe_yoy': None, 'debt_ratio': None, 'debt_ratio_yoy': None, 'parent_holder_netprofit': 787000000.0, 'parent_holder_netprofit_yoy': -42.6802621996, 'basic_eps': 0.24, 'basic_eps_yoy': -44.1860465116, 'diluted_eps': 0.22, 'roa': 0.5143101741, 'roa_yoy': -50.8723280087, 'equity_ratio': 75.2350120704}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'org_code': '10266819', 'inner_code': '1000195568', 'accounting_standard': '美国会计准则', 'accounting_standard_code': None, 'notice_date': '2026-10-21', 'start_date': '2026-04-01', 'report_date': '2026-06-30', 'std_report_date': '2026-06-30', 'fiscal_year': '12-31', 'currency': '美元', 'currency_code': 'USD', 'date_type': '单季报', 'date_type_code': '008', 'report_type': '2026/Q2', 'report_data_type': '2026年 第二季报', 'orgtype': '一般企业', 'operate_income': 28236000000.0, 'operate_income_yoy': 25.5156472262, 'gross_profit': 4751000000.0, 'gross_profit_yoy': 22.5116039195, 'gross_profit_ratio': 16.8260376824, 'net_profit_ratio': 3.9949001275, 'accounts_rece_tr': 7.018642803878, 'inventory_tr': 1.666430142624, 'total_assets_tr': 0.193233144453, 'accounts_rece_tdays': 12.822991925201, 'inventory_tdays': 54.007664466681, 'total_assets_tdays': 465.758606034022, 'roe_avg': 1.3031221121, 'roe_avg_yoy': -15.5155469227, 'current_ratio': 1.940945659845, 'speed_ratio': 1.552745236415, 'ocf_liqdebt': 0.132589978829, 'debt_asset_ratio': 41.0741698311, 'debt_asset_ratio_yoy': 4.5803107767, 'current_ratio_yoy': -4.7259297587, 'speed_ratio_yoy': 0.0682495852, 'gross_profit_ratio_yoy': -2.3933616028, 'net_profit_ratio_yoy': -24.4796022958, 'total_income': None, 'total_income_yoy': None, 'premium_income': None, 'premium_income_yoy': None, 'payout_ratio': None, 'capital_ratio': None, 'roe': None, 'roe_yoy': None, 'debt_ratio': None, 'debt_ratio_yoy': None, 'parent_holder_netprofit': 1114000000.0, 'parent_holder_netprofit_yoy': -4.9488054608, 'basic_eps': 0.34, 'basic_eps_yoy': -5.5555555556, 'diluted_eps': 0.32, 'roa': 0.7623662095, 'roa_yoy': -17.4933723165, 'equity_ratio': 69.7048640867}

累计季报指标（cumulative）
total: 37
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'org_code': '10266819', 'inner_code': '1000195568', 'accounting_standard': '美国会计准则', 'accounting_standard_code': None, 'notice_date': '2026-10-22', 'start_date': '2026-01-01', 'report_date': '2026-09-30', 'std_report_date': '2026-09-30', 'fiscal_year': '12-31', 'currency': '美元', 'currency_code': 'USD', 'date_type': '累计季报', 'date_type_code': '004', 'report_type': '2026/Q9', 'report_data_type': '2026年 三季报', 'orgtype': '一般企业', 'operate_income': 78669000000.0, 'operate_income_yoy': 12.5032176873, 'gross_profit': 14965000000.0, 'gross_profit_yoy': 23.8311956971, 'gross_profit_ratio': 19.0227408509, 'net_profit_ratio': 3.07999339, 'accounts_rece_tr': 17.079678679983, 'inventory_tr': 4.810753662589, 'total_assets_tr': 0.53276581912, 'accounts_rece_tdays': 15.808259924493, 'inventory_tdays': 56.124262212731, 'total_assets_tdays': 506.789268962439, 'roe_avg': 2.774374949, 'roe_avg_yoy': -28.2067086449, 'current_ratio': 1.738664427541, 'speed_ratio': 1.390645065692, 'ocf_liqdebt': 0.367899832066, 'debt_asset_ratio': 42.9337785763, 'debt_asset_ratio_yoy': 8.2960613724, 'current_ratio_yoy': -15.854159996, 'speed_ratio_yoy': -16.9229163459, 'gross_profit_ratio_yoy': 10.0690257953, 'net_profit_ratio_yoy': -28.1855225778, 'total_income': None, 'total_income_yoy': None, 'premium_income': None, 'premium_income_yoy': None, 'payout_ratio': None, 'capital_ratio': None, 'roe': None, 'roe_yoy': None, 'debt_ratio': None, 'debt_ratio_yoy': None, 'parent_holder_netprofit': 2378000000.0, 'parent_holder_netprofit_yoy': -19.4989844279, 'basic_eps': 0.74, 'basic_eps_yoy': -19.5652173913, 'diluted_eps': 0.67, 'roa': 1.6104400944, 'roa_yoy': -30.2710513967, 'equity_ratio': 75.2350120704}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'org_code': '10266819', 'inner_code': '1000195568', 'accounting_standard': '美国会计准则', 'accounting_standard_code': None, 'notice_date': '2026-07-23', 'start_date': '2026-01-01', 'report_date': '2026-06-30', 'std_report_date': '2026-06-30', 'fiscal_year': '12-31', 'currency': '美元', 'currency_code': 'USD', 'date_type': '累计季报', 'date_type_code': '002', 'report_type': '2026/Q6', 'report_data_type': '2026年 中报', 'orgtype': '一般企业', 'operate_income': 50623000000.0, 'operate_income_yoy': 21.0179053812, 'gross_profit': 9471000000.0, 'gross_profit_yoy': 34.7034561229, 'gross_profit_ratio': 18.7088872647, 'net_profit_ratio': 3.1981510381, 'accounts_rece_tr': 11.687175343415, 'inventory_tr': 3.148102815177, 'total_assets_tr': 0.353598994168, 'accounts_rece_tdays': 15.401497343104, 'inventory_tdays': 57.17729393469, 'total_assets_tdays': 509.051221776042, 'roe_avg': 1.8828959437, 'roe_avg_yoy': -10.5433874324, 'current_ratio': 1.940945659845, 'speed_ratio': 1.552745236415, 'ocf_liqdebt': 0.243726182075, 'debt_asset_ratio': 41.0741698311, 'debt_asset_ratio_yoy': 4.5803107767, 'current_ratio_yoy': -4.7259297587, 'speed_ratio_yoy': 0.0682495852, 'gross_profit_ratio_yoy': 11.3086990713, 'net_profit_ratio_yoy': -16.9056794562, 'total_income': None, 'total_income_yoy': None, 'premium_income': None, 'premium_income_yoy': None, 'payout_ratio': None, 'capital_ratio': None, 'roe': None, 'roe_yoy': None, 'debt_ratio': None, 'debt_ratio_yoy': None, 'parent_holder_netprofit': 1591000000.0, 'parent_holder_netprofit_yoy': 0.6325110689, 'basic_eps': 0.49, 'basic_eps_yoy': 0.0, 'diluted_eps': 0.45, 'roa': 1.1113051374, 'roa_yoy': -11.9120222259, 'equity_ratio': 69.7048640867}
```

## 接口示例（DataFrame）

```python
from em import df_us_financial_indicator_em
from em.domain.queries import UsFinancialIndicatorQuery

df = df_us_financial_indicator_em(UsFinancialIndicatorQuery(code="TSLA", dataset="annual"))
```

## 数据示例（DataFrame）

```text
年度指标（annual）
  证券代码（SECUCODE）  股票代码 股票简称      机构代码      证券内部代码    会计准则 会计准则代码        公告日期       报告起始日         报告期       标准报告期  财年截止日 报表币种 币种代码 报告类型 报告类型代码    报告期标签     报告期说明  公司类型     营业总收入（美元）  营业总收入同比（%）       毛利润（美元）  毛利润同比（%）     毛利率（%）    净利率（%）  应收账款周转率（次）  存货周转率（次）  总资产周转率（次）  应收账款周转天数（天）  存货周转天数（天）  总资产周转天数（天）  平均净资产收益率（%）  平均净资产收益率同比（%）   流动比率（倍）   速动比率（倍）  经营现金流/流动负债（倍）   资产负债率（%）  资产负债率同比（%）  流动比率同比（%）  速动比率同比（%）  毛利率同比（%）   净利率同比（%） 总收入（美元） 总收入同比（%） 保费收入（美元） 保费收入同比（%） PAYOUT_RATIO（上游原值） CAPITIAL_RATIO（上游原值） 净资产收益率（%） 净资产收益率同比（%） 负债率（%） 负债率同比（%）     归母净利润（美元）  归母净利润同比（%）  基本每股收益（美元）  基本每股收益同比（%）  稀释每股收益（美元）  总资产收益率（%）  总资产收益率同比（%）  股东权益比率（%）
0         TSLA.O  TSLA  特斯拉  10266819  1000195568  美国会计准则   None  2026-01-29  2025-01-01  2025-12-31  2025-12-31  12-31   美元  USD   年报    001  2025/FY  2025年 年报  一般企业  9.482700e+10   -2.930699  1.709400e+10 -2.040115  18.026511  4.065298   21.086724  6.369208   0.729787    17.072353  56.521940  493.294948     4.893905     -53.225626  2.164407  1.773665       0.465000  39.868366    0.573081   6.888915  10.305307  0.917473 -44.479387    None     None     None      None               None                 None      None        None   None     None  3.794000e+09  -46.495558        1.18   -47.085202        1.08   2.919854   -52.916684  66.301816
1         TSLA.O  TSLA  特斯拉  10266819  1000195568  美国会计准则   None  2026-01-29  2024-01-01  2024-12-31  2024-12-31  12-31   美元  USD   年报    001  2024/FY  2024年 年报  一般企业  9.769000e+10    0.947578  1.745000e+10 -1.189128  17.862627  7.322141   24.650517  6.258238   0.854352    14.604156  57.524177  421.372095    10.462792     -62.557341  2.024912  1.607959       0.517782  39.641189   -1.730700  17.325422  28.440175 -2.116649 -52.678937    None     None     None      None               None                 None      None        None   None     None  7.091000e+09  -52.717210        2.23   -52.854123        2.04   6.201462   -60.932070  65.675896

单季报指标（single）
  证券代码（SECUCODE）  股票代码 股票简称      机构代码      证券内部代码    会计准则 会计准则代码        公告日期       报告起始日         报告期       标准报告期  财年截止日 报表币种 币种代码 报告类型 报告类型代码    报告期标签       报告期说明  公司类型     营业总收入（美元）  营业总收入同比（%）       毛利润（美元）   毛利润同比（%）     毛利率（%）    净利率（%）  应收账款周转率（次）  存货周转率（次）  总资产周转率（次）  应收账款周转天数（天）  存货周转天数（天）  总资产周转天数（天）  平均净资产收益率（%）  平均净资产收益率同比（%）   流动比率（倍）   速动比率（倍）  经营现金流/流动负债（倍）   资产负债率（%）  资产负债率同比（%）  流动比率同比（%）  速动比率同比（%）  毛利率同比（%）   净利率同比（%） 总收入（美元） 总收入同比（%） 保费收入（美元） 保费收入同比（%） PAYOUT_RATIO（上游原值） CAPITIAL_RATIO（上游原值） 净资产收益率（%） 净资产收益率同比（%） 负债率（%） 负债率同比（%）     归母净利润（美元）  归母净利润同比（%）  基本每股收益（美元）  基本每股收益同比（%）  稀释每股收益（美元）  总资产收益率（%）  总资产收益率同比（%）  股东权益比率（%）
0         TSLA.O  TSLA  特斯拉  10266819  1000195568  美国会计准则   None  2026-10-22  2026-07-01  2026-09-30  2026-09-30  12-31   美元  USD  单季报    006  2026/Q3  2026年 第三季报  一般企业  2.804600e+10   -0.174408  5.494000e+09   8.705975  19.589246  2.866719    6.430357  1.619882   0.183283    13.996114  55.559596  491.044891     0.893572     -48.818443  1.738664  1.390645       0.154673  42.933779    8.296061  -15.85416 -16.922916  8.895899 -42.015501    None     None     None      None               None                 None      None        None   None     None  7.870000e+08  -42.680262        0.24   -44.186047        0.22   0.514310   -50.872328  75.235012
1         TSLA.O  TSLA  特斯拉  10266819  1000195568  美国会计准则   None  2026-10-21  2026-04-01  2026-06-30  2026-06-30  12-31   美元  USD  单季报    008  2026/Q2  2026年 第二季报  一般企业  2.823600e+10   25.515647  4.751000e+09  22.511604  16.826038  3.994900    7.018643  1.666430   0.193233    12.822992  54.007664  465.758606     1.303122     -15.515547  1.940946  1.552745       0.132590  41.074170    4.580311   -4.72593   0.068250 -2.393362 -24.479602    None     None     None      None               None                 None      None        None   None     None  1.114000e+09   -4.948805        0.34    -5.555556        0.32   0.762366   -17.493372  69.704864

累计季报指标（cumulative）
  证券代码（SECUCODE）  股票代码 股票简称      机构代码      证券内部代码    会计准则 会计准则代码        公告日期       报告起始日         报告期       标准报告期  财年截止日 报表币种 币种代码  报告类型 报告类型代码    报告期标签      报告期说明  公司类型     营业总收入（美元）  营业总收入同比（%）       毛利润（美元）   毛利润同比（%）     毛利率（%）    净利率（%）  应收账款周转率（次）  存货周转率（次）  总资产周转率（次）  应收账款周转天数（天）  存货周转天数（天）  总资产周转天数（天）  平均净资产收益率（%）  平均净资产收益率同比（%）   流动比率（倍）   速动比率（倍）  经营现金流/流动负债（倍）   资产负债率（%）  资产负债率同比（%）  流动比率同比（%）  速动比率同比（%）   毛利率同比（%）   净利率同比（%） 总收入（美元） 总收入同比（%） 保费收入（美元） 保费收入同比（%） PAYOUT_RATIO（上游原值） CAPITIAL_RATIO（上游原值） 净资产收益率（%） 净资产收益率同比（%） 负债率（%） 负债率同比（%）     归母净利润（美元）  归母净利润同比（%）  基本每股收益（美元）  基本每股收益同比（%）  稀释每股收益（美元）  总资产收益率（%）  总资产收益率同比（%）  股东权益比率（%）
0         TSLA.O  TSLA  特斯拉  10266819  1000195568  美国会计准则   None  2026-10-22  2026-01-01  2026-09-30  2026-09-30  12-31   美元  USD  累计季报    004  2026/Q9  2026年 三季报  一般企业  7.866900e+10   12.503218  1.496500e+10  23.831196  19.022741  3.079993   17.079679  4.810754   0.532766    15.808260  56.124262  506.789269     2.774375     -28.206709  1.738664  1.390645       0.367900  42.933779    8.296061  -15.85416 -16.922916  10.069026 -28.185523    None     None     None      None               None                 None      None        None   None     None  2.378000e+09  -19.498984        0.74   -19.565217        0.67   1.610440   -30.271051  75.235012
1         TSLA.O  TSLA  特斯拉  10266819  1000195568  美国会计准则   None  2026-07-23  2026-01-01  2026-06-30  2026-06-30  12-31   美元  USD  累计季报    002  2026/Q6   2026年 中报  一般企业  5.062300e+10   21.017905  9.471000e+09  34.703456  18.708887  3.198151   11.687175  3.148103   0.353599    15.401497  57.177294  509.051222     1.882896     -10.543387  1.940946  1.552745       0.243726  41.074170    4.580311   -4.72593   0.068250  11.308699 -16.905679    None     None     None      None               None                 None      None        None   None     None  1.591000e+09    0.632511        0.49     0.000000        0.45   1.111305   -11.912022  69.704864
```

> 黄金样本：`tests/fixtures/eastmoney/us_financial_indicator_live.json` ｜ 最近人工校验：2026-12-18
