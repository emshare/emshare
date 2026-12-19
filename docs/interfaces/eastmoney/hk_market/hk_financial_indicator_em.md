# 港股历史主要指标接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/hk_market/hk_financial_indicator/hk_financial_indicator_em.py`

## 接口名称

`hk_financial_indicator_em` / `df_hk_financial_indicator_em`：港股历史主要指标：年度或全部报告期；由 dataset 和 code 选择口径，币种取同报告期摘要

## 目标地址

- <https://emweb.securities.eastmoney.com/PC_HKF10/NewFinancialAnalysis/index?type=web&code=00700>

## 描述

查询东方财富港股 F10 历史主要指标：`annual` 年度（`DATE_TYPE_CODE` 为年度）与 `period` 全部报告期。数据来自东财证券数据中心 F10 报表，每页 500 条自动翻完并校验总数、页长与报告期身份；返回 `DataRecordPage`。上游主表自带的币种与同报告期财报摘要冲突，领域字段 `currency` 以摘要币种为准覆盖；包含盈利、成长、回报、偿债与营运等完整指标，百分数字段按上游原值保留，不再乘 100。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `annual` | 年度指标 | 必须提供 5 位港股代码；只取年度报告期 |
| `period` | 全部报告期 | 必须提供 5 位港股代码；不按报告期类型过滤 |

## 限量 / 参数规则

每页 500 条自动翻完全部页；年度按类型过滤，报告期返回上游全部报告期。`dataset` 只接受上述两个值，`code` 必须是 5 位数字并保留前导零。非 12 月年结公司保留原始 `FISCAL_YEAR` 与 `START_DATE`，不套用 A 股财年口径；`CURRENCY` 主表冲突时不直接采用，改为同报告期摘要币种；`IS_CNY_CODE` 仅保留原值，不能作为币种。

## 输入参数 `HkFinancialIndicatorQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"annual"` | annual 年度（DATE_TYPE_CODE=001）/ period 全部报告期 |
| `code` | `str` | 否 | `"00700"` | 5 位港股代码（保留前导零） |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：annual 与 period 均为 36 列，顺序与 `fields` 一致。金额按报告期财报币种、每股指标为报告期币种/股、增长与回报指标为百分数、流动比率为倍；空结果仍保留全部列头。传 `columns={"name": "证券简称"}` 可按领域字段覆盖列名。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成。

### annual

报表：`RPT_HKF10_FN_MAININDICATOR`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `per_netcash_operate` | `PER_NETCASH_OPERATE` | 报告期币种/股 | 每股经营现金流 |
| `per_oi` | `PER_OI` | 报告期币种/股 | 每股营业收入 |
| `bps` | `BPS` | 报告期币种/股 | 每股净资产 |
| `basic_eps` | `BASIC_EPS` | 报告期币种/股 | 基本每股收益 |
| `diluted_eps` | `DILUTED_EPS` | 报告期币种/股 | 稀释每股收益 |
| `operate_income` | `OPERATE_INCOME` | 报告期币种 | 营业总收入（财报币种） |
| `operate_income_yoy` | `OPERATE_INCOME_YOY` | % | 营业总收入同比增长 |
| `gross_profit` | `GROSS_PROFIT` | 报告期币种 | 毛利润（财报币种） |
| `gross_profit_yoy` | `GROSS_PROFIT_YOY` | % | 毛利润同比增长 |
| `holder_profit` | `HOLDER_PROFIT` | 报告期币种 | 归母净利润（财报币种） |
| `holder_profit_yoy` | `HOLDER_PROFIT_YOY` | % | 归母净利润同比增长 |
| `gross_profit_ratio` | `GROSS_PROFIT_RATIO` | % | 毛利率 |
| `eps_ttm` | `EPS_TTM` | 报告期币种/股 | TTM 每股收益 |
| `operate_income_qoq` | `OPERATE_INCOME_QOQ` | % | 营业总收入滚动环比增长 |
| `net_profit_ratio` | `NET_PROFIT_RATIO` | % | 销售净利率 |
| `roe_avg` | `ROE_AVG` | % | 平均净资产收益率 |
| `gross_profit_qoq` | `GROSS_PROFIT_QOQ` | % | 毛利润滚动环比增长 |
| `roa` | `ROA` | % | 总资产净利率 |
| `holder_profit_qoq` | `HOLDER_PROFIT_QOQ` | % | 归母净利润滚动环比增长 |
| `roe_yearly` | `ROE_YEARLY` | % | 年化净资产收益率 |
| `roic_yearly` | `ROIC_YEARLY` | % | 年化投资回报率 |
| `tax_ebt` | `TAX_EBT` | % | 所得税/利润总额 |
| `ocf_sales` | `OCF_SALES` | % | 经营现金流/营业收入 |
| `debt_asset_ratio` | `DEBT_ASSET_RATIO` | % | 资产负债率 |
| `current_ratio` | `CURRENT_RATIO` | 倍 | 流动比率 |
| `currentdebt_debt` | `CURRENTDEBT_DEBT` | % | 流动负债/总负债 |
| `start_date` | `START_DATE` | — | 报告开始日期 |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `currency` | `CURRENCY` | — | 同报告期财报摘要币种（覆盖主表 CURRENCY 冲突） |
| `is_cny_code` | `IS_CNY_CODE` | — | 上游币种标记原值（不能作为币种） |

### period

报表：`RPT_HKF10_FN_MAININDICATOR`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `per_netcash_operate` | `PER_NETCASH_OPERATE` | 报告期币种/股 | 每股经营现金流 |
| `per_oi` | `PER_OI` | 报告期币种/股 | 每股营业收入 |
| `bps` | `BPS` | 报告期币种/股 | 每股净资产 |
| `basic_eps` | `BASIC_EPS` | 报告期币种/股 | 基本每股收益 |
| `diluted_eps` | `DILUTED_EPS` | 报告期币种/股 | 稀释每股收益 |
| `operate_income` | `OPERATE_INCOME` | 报告期币种 | 营业总收入（财报币种） |
| `operate_income_yoy` | `OPERATE_INCOME_YOY` | % | 营业总收入同比增长 |
| `gross_profit` | `GROSS_PROFIT` | 报告期币种 | 毛利润（财报币种） |
| `gross_profit_yoy` | `GROSS_PROFIT_YOY` | % | 毛利润同比增长 |
| `holder_profit` | `HOLDER_PROFIT` | 报告期币种 | 归母净利润（财报币种） |
| `holder_profit_yoy` | `HOLDER_PROFIT_YOY` | % | 归母净利润同比增长 |
| `gross_profit_ratio` | `GROSS_PROFIT_RATIO` | % | 毛利率 |
| `eps_ttm` | `EPS_TTM` | 报告期币种/股 | TTM 每股收益 |
| `operate_income_qoq` | `OPERATE_INCOME_QOQ` | % | 营业总收入滚动环比增长 |
| `net_profit_ratio` | `NET_PROFIT_RATIO` | % | 销售净利率 |
| `roe_avg` | `ROE_AVG` | % | 平均净资产收益率 |
| `gross_profit_qoq` | `GROSS_PROFIT_QOQ` | % | 毛利润滚动环比增长 |
| `roa` | `ROA` | % | 总资产净利率 |
| `holder_profit_qoq` | `HOLDER_PROFIT_QOQ` | % | 归母净利润滚动环比增长 |
| `roe_yearly` | `ROE_YEARLY` | % | 年化净资产收益率 |
| `roic_yearly` | `ROIC_YEARLY` | % | 年化投资回报率 |
| `tax_ebt` | `TAX_EBT` | % | 所得税/利润总额 |
| `ocf_sales` | `OCF_SALES` | % | 经营现金流/营业收入 |
| `debt_asset_ratio` | `DEBT_ASSET_RATIO` | % | 资产负债率 |
| `current_ratio` | `CURRENT_RATIO` | 倍 | 流动比率 |
| `currentdebt_debt` | `CURRENTDEBT_DEBT` | % | 流动负债/总负债 |
| `start_date` | `START_DATE` | — | 报告开始日期 |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `currency` | `CURRENCY` | — | 同报告期财报摘要币种（覆盖主表 CURRENCY 冲突） |
| `is_cny_code` | `IS_CNY_CODE` | — | 上游币种标记原值（不能作为币种） |

## 接口示例（领域模型）

```python
from em import hk_financial_indicator_em
from em.domain.queries import HkFinancialIndicatorQuery

page = hk_financial_indicator_em(HkFinancialIndicatorQuery(dataset="annual"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富港股 F10，采集于 2026-12-18。[原始请求与响应](../../../../tests/fixtures/eastmoney/hk_financial_indicator_live.json)。

```text
年度指标（annual）
total: 25
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2025-12-31', 'date_type_code': '001', 'per_netcash_operate': 33.228526107573, 'per_oi': 82.428349450873, 'bps': 126.961621316572, 'basic_eps': 24.749, 'diluted_eps': 24.153, 'operate_income': 751766000000.0, 'operate_income_yoy': 13.8596031545, 'gross_profit': 422593000000.0, 'gross_profit_yoy': 21.001529008206, 'holder_profit': 224842000000.0, 'holder_profit_yoy': 15.8543434687, 'gross_profit_ratio': 56.213369585749, 'eps_ttm': 24.653090120108, 'operate_income_qoq': 3.004078970625, 'net_profit_ratio': 30.5681555165, 'roe_avg': 21.134746439818, 'gross_profit_qoq': 4.355030287166, 'roa': 11.771891012023, 'holder_profit_qoq': 3.183023872679, 'roe_yearly': 21.134746439818, 'roic_yearly': 15.246719482251, 'tax_ebt': 17.113857939975, 'ocf_sales': 40.312011982452, 'debt_asset_ratio': 39.1332260251, 'current_ratio': 1.442661556241, 'currentdebt_debt': 51.728303929838, 'start_date': '2025-01-01', 'fiscal_year': '12-31', 'currency': '人民币', 'is_cny_code': '0'}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2024-12-31', 'date_type_code': '001', 'per_netcash_operate': 28.024215000045, 'per_oi': 71.573234372777, 'bps': 107.094414348809, 'basic_eps': 20.938, 'diluted_eps': 20.486, 'operate_income': 660257000000.0, 'operate_income_yoy': 8.4139142714, 'gross_profit': 349246000000.0, 'gross_profit_yoy': 19.152260763061, 'holder_profit': 194073000000.0, 'holder_profit_yoy': 68.4427510068, 'gross_profit_ratio': 52.895463433178, 'eps_ttm': 21.037917529731, 'operate_income_qoq': 2.682707964299, 'net_profit_ratio': 29.756140412, 'roe_avg': 21.77978260955, 'gross_profit_qoq': 3.893716328977, 'roa': 11.558015044185, 'holder_profit_qoq': 14.312556693015, 'roe_yearly': 21.77978260955, 'roic_yearly': 15.347781181841, 'tax_ebt': 18.64215168644, 'ocf_sales': 39.154601920161, 'debt_asset_ratio': 40.8254374661, 'current_ratio': 1.250110226777, 'currentdebt_debt': 54.588027215001, 'start_date': '2024-01-01', 'fiscal_year': '12-31', 'currency': '人民币', 'is_cny_code': '0'}

全部报告期指标（period）
total: 97
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-09-30', 'date_type_code': '004', 'per_netcash_operate': 17.23521364285, 'per_oi': 66.931199604067, 'bps': 133.279055199275, 'basic_eps': 19.697, 'diluted_eps': 19.354, 'operate_income': 608579000000.0, 'operate_income_yoy': 9.1827160272, 'gross_profit': 345609000000.0, 'gross_profit_yoy': 9.960102321319, 'holder_profit': 177727000000.0, 'holder_profit_yoy': 6.6903987226, 'gross_profit_ratio': 56.789504731514, 'eps_ttm': 25.953726633625, 'operate_income_qoq': 1.834789082326, 'net_profit_ratio': 29.9892043597, 'roe_avg': 15.025110610538, 'gross_profit_qoq': 1.592040914534, 'roa': 8.104835188338, 'holder_profit_qoq': 0.203390118382, 'roe_yearly': 20.033480814051, 'roic_yearly': 10.494891529896, 'tax_ebt': 16.223089281616, 'ocf_sales': 25.750642069477, 'debt_asset_ratio': 44.6910726773, 'current_ratio': 1.303134247059, 'currentdebt_debt': 51.81445365203, 'start_date': '2026-01-01', 'fiscal_year': '12-31', 'currency': '人民币', 'is_cny_code': '0'}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-06-30', 'date_type_code': '002', 'per_netcash_operate': 16.9442389791, 'per_oi': 44.130294368405, 'bps': 124.948653606537, 'basic_eps': 12.639, 'diluted_eps': 12.417, 'operate_income': 401243000000.0, 'operate_income_yoy': 10.0725325491, 'gross_profit': 229698000000.0, 'gross_profit_yoy': 11.771919068056, 'holder_profit': 114115000000.0, 'holder_profit_yoy': 10.3103944939, 'gross_profit_ratio': 57.246606171323, 'eps_ttm': 25.902102631359, 'operate_income_qoq': 2.640060817337, 'net_profit_ratio': 29.2513514254, 'roe_avg': 9.966353785254, 'gross_profit_qoq': 3.096696779851, 'roa': 5.436144417609, 'holder_profit_qoq': 0.167578281174, 'roe_yearly': 19.932707570508, 'roic_yearly': 14.150463766678, 'tax_ebt': 18.300280525411, 'ocf_sales': 38.395934633128, 'debt_asset_ratio': 43.3862926358, 'current_ratio': 1.286999908823, 'currentdebt_debt': 55.020968511476, 'start_date': '2026-01-01', 'fiscal_year': '12-31', 'currency': '人民币', 'is_cny_code': '0'}
```

## 接口示例（DataFrame）

```python
from em import df_hk_financial_indicator_em
from em.domain.queries import HkFinancialIndicatorQuery

df = df_hk_financial_indicator_em(HkFinancialIndicatorQuery(dataset="annual"))
```

## 数据示例（DataFrame）

```text
年度指标（annual）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  每股经营现金流（报告期币种/股）  每股营业收入（报告期币种/股）  每股净资产（报告期币种/股）  基本每股收益（报告期币种/股）  稀释每股收益（报告期币种/股）  营业总收入（报告期币种）  营业总收入同比增长（%）    毛利润（报告期币种）  毛利润同比增长（%）  归母净利润（报告期币种）  归母净利润同比增长（%）     毛利率（%）  每股收益TTM（报告期币种/股）  营业总收入滚动环比（%）   销售净利率（%）  平均净资产收益率（%）  毛利润滚动环比（%）  总资产净利率（%）  归母净利润滚动环比（%）  年化净资产收益率（%）  年化投资回报率（%）  所得税/利润总额（%）  经营现金流/营业收入（%）   资产负债率（%）   流动比率（倍）  流动负债/总负债（%）      报告开始日期  财年截止日 财报币种 上游币种标记
0  00700.HK  00700  腾讯控股  10009066  2025-12-31     001         33.228526        82.428349      126.961621           24.749           24.153  7.517660e+11     13.859603  4.225930e+11   21.001529  2.248420e+11     15.854343  56.213370         24.653090      3.004079  30.568156    21.134746    4.355030  11.771891      3.183024    21.134746   15.246719    17.113858      40.312012  39.133226  1.442662    51.728304  2025-01-01  12-31  人民币      0
1  00700.HK  00700  腾讯控股  10009066  2024-12-31     001         28.024215        71.573234      107.094414           20.938           20.486  6.602570e+11      8.413914  3.492460e+11   19.152261  1.940730e+11     68.442751  52.895463         21.037918      2.682708  29.756140    21.779783    3.893716  11.558015     14.312557    21.779783   15.347781    18.642152      39.154602  40.825437  1.250110    54.588027  2024-01-01  12-31  人民币      0

全部报告期指标（period）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  每股经营现金流（报告期币种/股）  每股营业收入（报告期币种/股）  每股净资产（报告期币种/股）  基本每股收益（报告期币种/股）  稀释每股收益（报告期币种/股）  营业总收入（报告期币种）  营业总收入同比增长（%）    毛利润（报告期币种）  毛利润同比增长（%）  归母净利润（报告期币种）  归母净利润同比增长（%）     毛利率（%）  每股收益TTM（报告期币种/股）  营业总收入滚动环比（%）   销售净利率（%）  平均净资产收益率（%）  毛利润滚动环比（%）  总资产净利率（%）  归母净利润滚动环比（%）  年化净资产收益率（%）  年化投资回报率（%）  所得税/利润总额（%）  经营现金流/营业收入（%）   资产负债率（%）   流动比率（倍）  流动负债/总负债（%）      报告开始日期  财年截止日 财报币种 上游币种标记
0  00700.HK  00700  腾讯控股  10009066  2026-09-30     004         17.235214        66.931200      133.279055           19.697           19.354  6.085790e+11      9.182716  3.456090e+11    9.960102  1.777270e+11      6.690399  56.789505         25.953727      1.834789  29.989204    15.025111    1.592041   8.104835      0.203390    20.033481   10.494892    16.223089      25.750642  44.691073  1.303134    51.814454  2026-01-01  12-31  人民币      0
1  00700.HK  00700  腾讯控股  10009066  2026-06-30     002         16.944239        44.130294      124.948654           12.639           12.417  4.012430e+11     10.072533  2.296980e+11   11.771919  1.141150e+11     10.310394  57.246606         25.902103      2.640061  29.251351     9.966354    3.096697   5.436144      0.167578    19.932708   14.150464    18.300281      38.395935  43.386293  1.287000    55.020969  2026-01-01  12-31  人民币      0
```

> 黄金样本：`tests/fixtures/eastmoney/hk_financial_indicator_live.json` ｜ 最近人工校验：2026-12-18
