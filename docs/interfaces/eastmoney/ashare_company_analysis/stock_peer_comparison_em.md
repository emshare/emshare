# A 股同行比较

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_company_analysis/stock_peer_comparison/stock_peer_comparison_em.py`

## 接口名称

`stock_peer_comparison_em` / `df_stock_peer_comparison_em`：A 股同行比较：杜邦分析、成长性、规模与估值四类比较，包含行业平均/中值行

`StockPeerComparisonQuery.dataset` 选择报表，返回 `DataRecordPage`。

## 目标地址

- <https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/Index?type=web&code=SZ000895>

## 描述

按 6 位 A 股代码查询同行比较数据，分别对应 `RPT_PCF10_INDUSTRY_DBFX`（杜邦）、`RPT_PCF10_INDUSTRY_GROWTH`（成长性）、`RPT_PCF10_INDUSTRY_MARKET`（规模）、`RPT_PCF10_INDUSTRY_CVALUE`（估值）。上游同行比较包含“行业平均”“行业中值”行，保留为真实记录；`peer_code` 即对比对象代码。规模比较修正了上游同时用 `SECUCODE` 与 `CORRE_SECUCODE` 双重过滤只返回目标行的问题。估值比较的 `QYBS` 经东财 F10 估值比较页核对为 EV/EBITDA（企业价值倍数），映射为 `ev_ebitda`；权益乘数在杜邦 dataset 的 `equity_multiplier_l1` 等字段。

## dataset 与条件

| dataset | 数据集 | 可用条件 |
| --- | --- | --- |
| `dupont` | 杜邦分析 | code、market |
| `growth` | 成长性比较 | code、market |
| `scale` | 规模比较 | code、market |
| `valuation` | 估值比较 | code、market |

## 限量 / 参数规则

一次返回该股全部同行记录，无分页。`code` 必须是 6 位 A 股代码；`market` 支持 sh / sz / bj，未知值回退 sz。杜邦、净利率、周转率、成长性增速为百分数；估值为倍数；规模比较的流通市值上游为亿元，接口换算为元。杜邦的 `_l1` / `_l2` / `_l3` 依次是最近一年、上一年、两年前，`_avg` 为三年平均（东财页面按 25A / 24A / 23A 展示）；估值的 `pe_1y` / `ps_1y` 等是预测未来第 1/2/3 年，不是历史年度。杜邦与估值的 `ranking` 对目标与同行行有值；行业平均/中值行上游不返回 `PAIMING`，映射为 `None`。

## 输入参数 `StockPeerComparisonQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"dupont"` | dupont 杜邦 / growth 成长性 / scale 规模 / valuation 估值 |
| `code` | `str` | 否 | `"000895"` | 6 位 A 股代码 |
| `market` | `str` | 否 | `"sz"` | sh / sz / bj；未知回退 sz |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

默认中文列名，可通过 `columns={"peer_code": "对比代码"}` 覆盖；空结果保留列。

## 字段映射

### dupont

报表：`RPT_PCF10_INDUSTRY_DBFX`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `target_secucode` | `SECUCODE` | — | 目标证券代码 |
| `target_code` | `SECUCODE` | — | 目标代码 |
| `peer_code` | `CORRE_SECURITY_CODE` | — | 对比代码，含行业平均/中值 |
| `peer_name` | `CORRE_SECURITY_NAME` | — | 对比名称 |
| `roe_l3` | `ROEPJ_L3` | % | 两年前 ROE |
| `roe_l2` | `ROEPJ_L2` | % | 上一年 ROE |
| `roe_l1` | `ROEPJ_L1` | % | 最近一年 ROE |
| `roe_avg` | `ROE_AVG` | % | 三年平均 ROE |
| `net_margin_l3` | `XSJLL_L3` | % | 两年前净利率 |
| `net_margin_l2` | `XSJLL_L2` | % | 上一年净利率 |
| `net_margin_l1` | `XSJLL_L1` | % | 最近一年净利率 |
| `net_margin_avg` | `XSJLL_AVG` | % | 三年平均净利率 |
| `asset_turnover_l3` | `TOAZZL_L3` | % | 两年前总资产周转率 |
| `asset_turnover_l2` | `TOAZZL_L2` | % | 上一年总资产周转率 |
| `asset_turnover_l1` | `TOAZZL_L1` | % | 最近一年总资产周转率 |
| `asset_turnover_avg` | `TOAZZL_AVG` | % | 三年平均总资产周转率 |
| `equity_multiplier_l3` | `QYCS_L3` | % | 两年前权益乘数 |
| `equity_multiplier_l2` | `QYCS_L2` | % | 上一年权益乘数 |
| `equity_multiplier_l1` | `QYCS_L1` | % | 最近一年权益乘数 |
| `equity_multiplier_avg` | `QYCS_AVG` | % | 三年平均权益乘数 |
| `ranking` | `PAIMING` | 名 | 同行排名；行业平均/中值为空 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `peer_count` | `TOTAL_COUNT` | 家 | 同行数量 |

### growth

报表：`RPT_PCF10_INDUSTRY_GROWTH`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `target_secucode` | `SECUCODE` | — | 目标证券代码 |
| `target_code` | `SECUCODE` | — | 目标代码 |
| `peer_code` | `CORRE_SECURITY_CODE` | — | 对比代码，含行业平均/中值 |
| `peer_name` | `CORRE_SECURITY_NAME` | — | 对比名称 |
| `revenue_yoy` | `YYSRTB` | % | 营收同比 |
| `eps_yoy` | `MGSYTB` | % | 每股收益同比 |
| `net_profit_yoy` | `JLRTB` | % | 净利润同比 |
| `net_profit_3y` | `JLR_3Y` | % | 净利润三年复合增速 |
| `revenue_3y` | `YYSR_3Y` | % | 营收三年复合增速 |
| `eps_3y` | `MGSY_3Y` | % | 每股收益三年复合增速 |
| `revenue_ttm` | `YYSRTTM` | % | 营收 TTM 增速 |
| `eps_ttm` | `MGSYTTM` | % | 每股收益 TTM 增速 |
| `net_profit_ttm` | `JLRTTM` | % | 净利润 TTM 增速 |
| `eps_forecast_1y` | `MGSY_1E` | % | 每股收益预测 1 年 |
| `eps_forecast_2y` | `MGSY_2E` | % | 每股收益预测 2 年 |
| `eps_forecast_3y` | `MGSY_3E` | % | 每股收益预测 3 年 |
| `net_profit_forecast_1y` | `JLR_1E` | % | 净利润预测 1 年 |
| `net_profit_forecast_2y` | `JLR_2E` | % | 净利润预测 2 年 |
| `net_profit_forecast_3y` | `JLR_3E` | % | 净利润预测 3 年 |
| `revenue_forecast_1y` | `YYSR_1E` | % | 营收预测 1 年 |
| `revenue_forecast_2y` | `YYSR_2E` | % | 营收预测 2 年 |
| `revenue_forecast_3y` | `YYSR_3E` | % | 营收预测 3 年 |
| `ranking` | `PAIMING` | 名 | 排名 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `peer_count` | `TOTAL_COUNT` | 家 | 同行数量 |

### scale

报表：`RPT_PCF10_INDUSTRY_MARKET`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `target_secucode` | `SECUCODE` | — | 目标证券代码 |
| `target_code` | `SECURITY_CODE` | — | 目标代码 |
| `target_name` | `SECURITY_NAME_ABBR` | — | 目标名称 |
| `peer_secucode` | `CORRE_SECUCODE` | — | 对比证券代码 |
| `peer_code` | `CORRE_SECURITY_CODE` | — | 对比代码，含行业平均 |
| `peer_name` | `CORRE_SECURITY_NAME` | — | 对比名称 |
| `total_market_cap` | `TOTAL_CAP` | 元 | 总市值 |
| `free_market_cap` | `FREECAP` | 元 | 流通市值，上游亿元换算为元 |
| `operating_income` | `TOTAL_OPERATEINCOME` | 元 | 营业收入 |
| `net_profit` | `NETPROFIT` | 元 | 净利润 |
| `report_type` | `REPORT_TYPE` | — | 报告期名称，如 2026年三季报 |
| `total_market_cap_rank` | `TOTAL_CAP_RANK` | 名 | 总市值排名 |
| `free_market_cap_rank` | `FREECAP_RANK` | 名 | 流通市值排名 |
| `operating_income_rank` | `TOTAL_OPERATEINCOME_RANK` | 名 | 营收排名 |
| `net_profit_rank` | `NETPROFIT_RANK` | 名 | 净利润排名 |

### valuation

报表：`RPT_PCF10_INDUSTRY_CVALUE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `target_secucode` | `SECUCODE` | — | 目标证券代码 |
| `target_code` | `SECUCODE` | — | 目标代码 |
| `peer_code` | `CORRE_SECURITY_CODE` | — | 对比代码，含行业平均/中值 |
| `peer_name` | `CORRE_SECURITY_NAME` | — | 对比名称 |
| `pe` | `PE` | 倍 | PE（最近一个完整年度） |
| `pe_ttm` | `PE_TTM` | 倍 | PE TTM |
| `pe_1y` | `PE_1Y` | 倍 | 预测第 1 年 PE |
| `pe_2y` | `PE_2Y` | 倍 | 预测第 2 年 PE |
| `pe_3y` | `PE_3Y` | 倍 | 预测第 3 年 PE |
| `ps` | `PS` | 倍 | PS（最近一个完整年度） |
| `ps_ttm` | `PS_TTM` | 倍 | PS TTM |
| `ps_1y` | `PS_1Y` | 倍 | 预测第 1 年 PS |
| `ps_2y` | `PS_2Y` | 倍 | 预测第 2 年 PS |
| `ps_3y` | `PS_3Y` | 倍 | 预测第 3 年 PS |
| `pb` | `PB` | 倍 | PB（最近一个完整年度） |
| `pb_mrq` | `PB_MRQ` | 倍 | PB 最新报告期 |
| `pce_ttm` | `PCE_TTM` | 倍 | 市现率① TTM（PCE） |
| `pce` | `PCE` | 倍 | 市现率①（PCE） |
| `pcf_ttm` | `PCF_TTM` | 倍 | 市现率② TTM（PCF） |
| `pcf` | `PCF` | 倍 | 市现率②（PCF） |
| `ev_ebitda` | `QYBS` | 倍 | EV/EBITDA（企业价值倍数） |
| `peg` | `PEG` | — | PEG |
| `ranking` | `PAIMING` | 名 | 同行排名；行业平均/中值为空 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `peer_count` | `TOTAL_COUNT` | 家 | 同行数量 |

## 接口示例（领域模型）

```python
from em import stock_peer_comparison_em
from em.domain.queries import StockPeerComparisonQuery

print("杜邦分析比较（dupont）")
page = stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="dupont", code="000895", market="sz")
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("成长性比较（growth）")
page = stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="growth", code="000895", market="sz")
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("规模比较（scale）")
page = stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="scale", code="000895", market="sz")
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("估值比较（valuation）")
page = stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="valuation", code="000895", market="sz")
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-12。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_goodwill_peer.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
杜邦分析比较（dupont）
total: 8
{'target_secucode': '000895.SZ', 'target_code': '000895', 'peer_code': '行业平均', 'peer_name': '行业平均', 'roe_l3': 2.31, 'roe_l2': 5.6, 'roe_l1': -1.18, 'roe_avg': 2.24, 'net_margin_l3': 0.74, 'net_margin_l2': 3.15, 'net_margin_l1': 2.64, 'net_margin_avg': 2.18, 'asset_turnover_l3': 100.69, 'asset_turnover_l2': 96.3, 'asset_turnover_l1': 93.19, 'asset_turnover_avg': 96.73, 'equity_multiplier_l3': 182.35, 'equity_multiplier_l2': 180.28, 'equity_multiplier_l1': 193.89, 'equity_multiplier_avg': 185.51, 'ranking': None, 'report_date': '2025-12-31', 'peer_count': 28.0}
{'target_secucode': '000895.SZ', 'target_code': '000895', 'peer_code': '行业中值', 'peer_name': '行业中值', 'roe_l3': 7.11, 'roe_l2': 5.865, 'roe_l1': 3.885, 'roe_avg': 5.9, 'net_margin_l3': 6.84, 'net_margin_l2': 5.775, 'net_margin_l1': 3.345, 'net_margin_avg': 5.435, 'asset_turnover_l3': 86.285, 'asset_turnover_l2': 85.97, 'asset_turnover_l1': 80.2, 'asset_turnover_avg': 85.215, 'equity_multiplier_l3': 161.035, 'equity_multiplier_l2': 161.435, 'equity_multiplier_l1': 173.255, 'equity_multiplier_avg': 164.465, 'ranking': None, 'report_date': '2025-12-31', 'peer_count': 28.0}

成长性比较（growth）
total: 8
{'target_secucode': '000895.SZ', 'target_code': '000895', 'peer_code': '行业平均', 'peer_name': '行业平均', 'revenue_yoy': 0.209642857143, 'eps_yoy': -1557.88857142857, 'net_profit_yoy': -417.469642857143, 'net_profit_3y': -59.649285714286, 'revenue_3y': 1.192142857143, 'eps_3y': -58.650357142857, 'revenue_ttm': -0.877142857143, 'eps_ttm': -440.539642857143, 'net_profit_ttm': -71.938214285714, 'eps_forecast_1y': 21.642352941177, 'eps_forecast_2y': 13.480588235294, 'eps_forecast_3y': 25.087647058824, 'net_profit_forecast_1y': 91.884117647059, 'net_profit_forecast_2y': 12.551176470588, 'net_profit_forecast_3y': 25.306470588235, 'revenue_forecast_1y': 5.764117647059, 'revenue_forecast_2y': 12.157058823529, 'revenue_forecast_3y': 10.021176470588, 'ranking': None, 'report_date': '2025-12-31', 'peer_count': 28.0}
{'target_secucode': '000895.SZ', 'target_code': '000895', 'peer_code': '行业中值', 'peer_name': '行业中值', 'revenue_yoy': 0.125, 'eps_yoy': -22.675, 'net_profit_yoy': -22.28, 'net_profit_3y': -15.74, 'revenue_3y': -1.935, 'eps_3y': -17.5, 'revenue_ttm': 0.845, 'eps_ttm': -13.14, 'net_profit_ttm': -9.13, 'eps_forecast_1y': 6.21, 'eps_forecast_2y': 21.55, 'eps_forecast_3y': 18.61, 'net_profit_forecast_1y': 6.87, 'net_profit_forecast_2y': 21.55, 'net_profit_forecast_3y': 18.49, 'revenue_forecast_1y': 4.04, 'revenue_forecast_2y': 9.84, 'revenue_forecast_3y': 9.79, 'ranking': None, 'report_date': '2025-12-31', 'peer_count': 28.0}

规模比较（scale）
total: 30
{'target_secucode': '000895.SZ', 'target_code': '000895', 'target_name': '双汇发展', 'peer_secucode': '000895.SZ', 'peer_code': '000895', 'peer_name': '双汇发展', 'total_market_cap': 92887567120.53, 'free_market_cap': 92876000000.0, 'operating_income': 42954937045.78, 'net_profit': 3670837922.83, 'report_type': '2026年三季报', 'total_market_cap_rank': 1.0, 'free_market_cap_rank': 1.0, 'operating_income_rank': 1.0, 'net_profit_rank': 1.0}
{'target_secucode': '000895.SZ', 'target_code': '000895', 'target_name': '双汇发展', 'peer_secucode': '603345.SH', 'peer_code': '603345', 'peer_name': '安井食品', 'total_market_cap': 32252369949.64, 'free_market_cap': 28382000000.0, 'operating_income': 13461096413.37, 'net_profit': 1152017640.69, 'report_type': '2026年三季报', 'total_market_cap_rank': 2.0, 'free_market_cap_rank': 2.0, 'operating_income_rank': 4.0, 'net_profit_rank': 2.0}

估值比较（valuation）
total: 8
{'target_secucode': '000895.SZ', 'target_code': '000895', 'peer_code': '行业中值', 'peer_name': '行业中值', 'pe': 21.738655145, 'pe_ttm': 19.7607763, 'pe_1y': 21.262959024151, 'pe_2y': 17.866429528858, 'pe_3y': 15.57914475466, 'ps': 1.560921237114, 'ps_ttm': 1.58101747, 'ps_1y': 1.641346721796, 'ps_2y': 1.545494994438, 'ps_3y': 1.455151060597, 'pb': 2.056342807286, 'pb_mrq': 1.88890413, 'pce_ttm': 15.09603775, 'pce': 13.526770175, 'pcf_ttm': 22.404164265, 'pcf': -13.235419925, 'ev_ebitda': 23.021866485952, 'peg': 0.625592499081, 'ranking': None, 'report_date': '2025-12-31', 'peer_count': 28.0}
{'target_secucode': '000895.SZ', 'target_code': '000895', 'peer_code': '行业平均', 'peer_name': '行业平均', 'pe': 50.394334083929, 'pe_ttm': -13.069483504643, 'pe_1y': 67.860996025853, 'pe_2y': 51.865207028707, 'pe_3y': 36.493549026644, 'ps': 2.914235067034, 'ps_ttm': 3.060317753929, 'ps_1y': 2.996805012157, 'ps_2y': 2.754676962287, 'ps_3y': 2.559280391843, 'pb': 2.581974601662, 'pb_mrq': 2.5623565775, 'pce_ttm': 3033.56773244357, 'pce': 11.024359476071, 'pcf_ttm': 100.773094295357, 'pcf': -815.578639688214, 'ev_ebitda': 28.64541496364, 'peg': 0.258420605519, 'ranking': None, 'report_date': '2025-12-31', 'peer_count': 28.0}
```

## 接口示例（DataFrame）

```python
from em import df_stock_peer_comparison_em
from em.domain.queries import StockPeerComparisonQuery

print("杜邦分析比较（dupont）")
df = df_stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="dupont", code="000895", market="sz")
)
print(df.to_string(na_rep="None"))

print()
print("成长性比较（growth）")
df = df_stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="growth", code="000895", market="sz")
)
print(df.to_string(na_rep="None"))

print()
print("规模比较（scale）")
df = df_stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="scale", code="000895", market="sz")
)
print(df.to_string(na_rep="None"))

print()
print("估值比较（valuation）")
df = df_stock_peer_comparison_em(
    StockPeerComparisonQuery(dataset="valuation", code="000895", market="sz")
)
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
杜邦分析比较（dupont）
      目标证券代码    目标代码  对比代码  对比名称  ROE 两年前  ROE 上一年  ROE 最近一年  ROE 三年平均  净利率两年前  净利率上一年  净利率最近一年  净利率三年平均  总资产周转率两年前  总资产周转率上一年  总资产周转率最近一年  总资产周转率三年平均  权益乘数两年前  权益乘数上一年  权益乘数最近一年  权益乘数三年平均    排名         报告期   同行数
0  000895.SZ  000895  行业平均  行业平均     2.31    5.600    -1.180      2.24    0.74   3.150    2.640    2.180    100.690      96.30       93.19      96.730  182.350  180.280   193.890   185.510  None  2025-12-31  28.0
1  000895.SZ  000895  行业中值  行业中值     7.11    5.865     3.885      5.90    6.84   5.775    3.345    5.435     86.285      85.97       80.20      85.215  161.035  161.435   173.255   164.465  None  2025-12-31  28.0

成长性比较（growth）
      目标证券代码    目标代码  对比代码  对比名称      营收同比       每股收益同比       净利润同比    净利润三年复合    营收三年复合   每股收益三年复合    营收 TTM    每股收益 TTM    净利润 TTM  每股收益预测 1 年  每股收益预测 2 年  每股收益预测 3 年  净利润预测 1 年  净利润预测 2 年  净利润预测 3 年  营收预测 1 年   营收预测 2 年   营收预测 3 年    排名         报告期   同行数
0  000895.SZ  000895  行业平均  行业平均  0.209643 -1557.888571 -417.469643 -59.649286  1.192143 -58.650357 -0.877143 -440.539643 -71.938214   21.642353   13.480588   25.087647  91.884118  12.551176  25.306471  5.764118  12.157059  10.021176  None  2025-12-31  28.0
1  000895.SZ  000895  行业中值  行业中值  0.125000   -22.675000  -22.280000 -15.740000 -1.935000 -17.500000  0.845000  -13.140000  -9.130000    6.210000   21.550000   18.610000   6.870000  21.550000  18.490000  4.040000   9.840000   9.790000  None  2025-12-31  28.0

规模比较（scale）
      目标证券代码    目标代码  目标名称     对比证券代码    对比代码  对比名称           总市值          流通市值          营业收入           净利润     报告期名称  总市值排名  流通市值排名  营收排名  净利润排名
0  000895.SZ  000895  双汇发展  000895.SZ  000895  双汇发展  9.288757e+10  9.287600e+10  4.295494e+10  3.670838e+09  2026年三季报    1.0     1.0   1.0    1.0
1  000895.SZ  000895  双汇发展  603345.SH  603345  安井食品  3.225237e+10  2.838200e+10  1.346110e+10  1.152018e+09  2026年三季报    2.0     2.0   4.0    2.0

估值比较（valuation）
      目标证券代码    目标代码  对比代码  对比名称         PE      PE 滚动  PE 预测第 1 年  PE 预测第 2 年  PE 预测第 3 年        PS     PS 滚动  PS 预测第 1 年  PS 预测第 2 年  PS 预测第 3 年        PB  PB 最新报告期     市现率① TTM       市现率①    市现率② TTM       市现率②  企业价值倍数（EV/EBITDA）       PEG    排名         报告期   同行数
0  000895.SZ  000895  行业中值  行业中值  21.738655  19.760776   21.262959   17.866430   15.579145  1.560921  1.581017    1.641347    1.545495    1.455151  2.056343  1.888904    15.096038  13.526770   22.404164  -13.23542          23.021866  0.625592  None  2025-12-31  28.0
1  000895.SZ  000895  行业平均  行业平均  50.394334 -13.069484   67.860996   51.865207   36.493549  2.914235  3.060318    2.996805    2.754677    2.559280  2.581975  2.562357  3033.567732  11.024359  100.773094 -815.57864          28.645415  0.258421  None  2025-12-31  28.0
```
