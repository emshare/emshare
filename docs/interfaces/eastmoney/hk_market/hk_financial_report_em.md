# 港股三表接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/hk_market/hk_financial_report/hk_financial_report_em.py`

## 接口名称

`hk_financial_report_em` / `df_hk_financial_report_em`：港股三表：资产负债表、利润表与现金流量表；按报表类型与年度/报告期选择

## 目标地址

- <https://emweb.securities.eastmoney.com/PC_HKF10/FinancialAnalysis/index?type=web&code=00700>

## 描述

查询东方财富港股 F10 三表科目明细：`balance` 资产负债表、`income` 利润表、`cashflow` 现金流量表，各自提供 `_annual` 年度与 `_period` 全部报告期六个 dataset。数据来自东财证券数据中心 F10 报表，每页 500 条自动翻完全部页并校验总数、页长与项目身份；按报表类型使用各自列集（资产负债表含标准报告期，利润与现金流量表含报告开始日期），不套用 A 股科目字段，也不裁剪或透视科目行。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `balance_annual` | 资产负债表年度 | 必须提供 5 位港股代码；只取年度报告期 |
| `balance_period` | 资产负债表报告期 | 必须提供 5 位港股代码；不按报告期类型过滤 |
| `income_annual` | 利润表年度 | 必须提供 5 位港股代码；只取年度报告期 |
| `income_period` | 利润表报告期 | 必须提供 5 位港股代码；不按报告期类型过滤 |
| `cashflow_annual` | 现金流量表年度 | 必须提供 5 位港股代码；只取年度报告期 |
| `cashflow_period` | 现金流量表报告期 | 必须提供 5 位港股代码；不按报告期类型过滤 |

## 限量 / 参数规则

每页 500 条自动翻完全部页；年度按报告期类型过滤，报告期不按类型过滤。`dataset` 只接受上述六个值，`code` 必须是 5 位数字并保留前导零。项目按报告期倒序、项目代码升序保留上游顺序；金额单位为报告期财报币种（见同报告期摘要，示例为人民币），不自动换汇，空结果返回完整列头。

## 输入参数 `HkFinancialReportQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"balance_annual"` | balance_annual / balance_period / income_annual / income_period / cashflow_annual / cashflow_period |
| `code` | `str` | 否 | `"00700"` | 5 位港股代码（保留前导零） |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：资产负债表 11 列，利润表与现金流量表各 11 列，顺序与 `fields` 一致。金额单位为报告期财报币种、其余为代码或日期文本；空结果仍保留全部列头。传 `columns={"amount": "金额（元）"}` 可按领域字段覆盖列名。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成。

### balance_annual

报表：`RPT_HKF10_FN_BALANCE_PC`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `std_item_code` | `STD_ITEM_CODE` | — | 项目代码 |
| `std_item_name` | `STD_ITEM_NAME` | — | 项目名称 |
| `amount` | `AMOUNT` | 报告期币种 | 金额（按报告期财报币种） |
| `std_report_date` | `STD_REPORT_DATE` | — | 标准报告期 |

### balance_period

报表：`RPT_HKF10_FN_BALANCE_PC`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `std_item_code` | `STD_ITEM_CODE` | — | 项目代码 |
| `std_item_name` | `STD_ITEM_NAME` | — | 项目名称 |
| `amount` | `AMOUNT` | 报告期币种 | 金额（按报告期财报币种） |
| `std_report_date` | `STD_REPORT_DATE` | — | 标准报告期 |

### income_annual

报表：`RPT_HKF10_FN_INCOME_PC`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `start_date` | `START_DATE` | — | 报告开始日期 |
| `std_item_code` | `STD_ITEM_CODE` | — | 项目代码 |
| `std_item_name` | `STD_ITEM_NAME` | — | 项目名称 |
| `amount` | `AMOUNT` | 报告期币种 | 金额（按报告期财报币种） |

### income_period

报表：`RPT_HKF10_FN_INCOME_PC`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `start_date` | `START_DATE` | — | 报告开始日期 |
| `std_item_code` | `STD_ITEM_CODE` | — | 项目代码 |
| `std_item_name` | `STD_ITEM_NAME` | — | 项目名称 |
| `amount` | `AMOUNT` | 报告期币种 | 金额（按报告期财报币种） |

### cashflow_annual

报表：`RPT_HKF10_FN_CASHFLOW_PC`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `start_date` | `START_DATE` | — | 报告开始日期 |
| `std_item_code` | `STD_ITEM_CODE` | — | 项目代码 |
| `std_item_name` | `STD_ITEM_NAME` | — | 项目名称 |
| `amount` | `AMOUNT` | 报告期币种 | 金额（按报告期财报币种） |

### cashflow_period

报表：`RPT_HKF10_FN_CASHFLOW_PC`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `date_type_code` | `DATE_TYPE_CODE` | — | 报告期类型代码（001 年度） |
| `fiscal_year` | `FISCAL_YEAR` | — | 财年截止日（MM-DD） |
| `start_date` | `START_DATE` | — | 报告开始日期 |
| `std_item_code` | `STD_ITEM_CODE` | — | 项目代码 |
| `std_item_name` | `STD_ITEM_NAME` | — | 项目名称 |
| `amount` | `AMOUNT` | 报告期币种 | 金额（按报告期财报币种） |

## 接口示例（领域模型）

```python
from em import hk_financial_report_em
from em.domain.queries import HkFinancialReportQuery

print("资产负债表-年度（balance_annual）")
page = hk_financial_report_em(HkFinancialReportQuery(dataset="balance_annual", code="00700"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("资产负债表-报告期（balance_period）")
page = hk_financial_report_em(HkFinancialReportQuery(dataset="balance_period", code="00700"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("利润表-年度（income_annual）")
page = hk_financial_report_em(HkFinancialReportQuery(dataset="income_annual", code="00700"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("利润表-报告期（income_period）")
page = hk_financial_report_em(HkFinancialReportQuery(dataset="income_period", code="00700"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("现金流量表-年度（cashflow_annual）")
page = hk_financial_report_em(HkFinancialReportQuery(dataset="cashflow_annual", code="00700"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("现金流量表-报告期（cashflow_period）")
page = hk_financial_report_em(HkFinancialReportQuery(dataset="cashflow_period", code="00700"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-18。[原始请求与响应](../../../../tests/fixtures/eastmoney/hk_financial_report_live.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
资产负债表-年度（balance_annual）
total: 1124
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2025-12-31', 'date_type_code': '001', 'fiscal_year': '12-31', 'std_item_code': '004001002', 'std_item_name': '物业厂房及设备', 'amount': 149905000000.0, 'std_report_date': '2025-12-31'}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2025-12-31', 'date_type_code': '001', 'fiscal_year': '12-31', 'std_item_code': '004001003', 'std_item_name': '投资物业', 'amount': 950000000.0, 'std_report_date': '2025-12-31'}

资产负债表-报告期（balance_period）
total: 4343
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-09-30', 'date_type_code': '004', 'fiscal_year': '12-31', 'std_item_code': '004001002', 'std_item_name': '物业厂房及设备', 'amount': 242500000000.0, 'std_report_date': '2026-09-30'}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-09-30', 'date_type_code': '004', 'fiscal_year': '12-31', 'std_item_code': '004001003', 'std_item_name': '投资物业', 'amount': 958000000.0, 'std_report_date': '2026-09-30'}

利润表-年度（income_annual）
total: 585
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2025-12-31', 'date_type_code': '001', 'fiscal_year': '12-31', 'start_date': '2025-01-01', 'std_item_code': '004001001', 'std_item_name': '营业额', 'amount': 743689000000.0}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2025-12-31', 'date_type_code': '001', 'fiscal_year': '12-31', 'start_date': '2025-01-01', 'std_item_code': '004001002', 'std_item_name': '其他营业收入', 'amount': 8077000000.0}

利润表-报告期（income_period）
total: 2268
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-09-30', 'date_type_code': '004', 'fiscal_year': '12-31', 'start_date': '2026-01-01', 'std_item_code': '004001001', 'std_item_name': '营业额', 'amount': 601461000000.0}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-09-30', 'date_type_code': '004', 'fiscal_year': '12-31', 'start_date': '2026-01-01', 'std_item_code': '004001002', 'std_item_name': '其他营业收入', 'amount': 7118000000.0}

现金流量表-年度（cashflow_annual）
total: 963
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2025-12-31', 'date_type_code': '001', 'fiscal_year': '12-31', 'start_date': '2025-01-01', 'std_item_code': '001001', 'std_item_name': '除税前溢利(业务利润)', 'amount': 277249000000.0}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2025-12-31', 'date_type_code': '001', 'fiscal_year': '12-31', 'start_date': '2025-01-01', 'std_item_code': '001002', 'std_item_name': '减:利息收入', 'amount': -16909000000.0}

现金流量表-报告期（cashflow_period）
total: 1816
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-09-30', 'date_type_code': '004', 'fiscal_year': '12-31', 'start_date': '2026-01-01', 'std_item_code': '003999', 'std_item_name': '经营业务现金净额', 'amount': 156713000000.0}
{'secucode': '00700.HK', 'code': '00700', 'name': '腾讯控股', 'org_code': '10009066', 'report_date': '2026-09-30', 'date_type_code': '004', 'fiscal_year': '12-31', 'start_date': '2026-01-01', 'std_item_code': '005999', 'std_item_name': '投资业务现金净额', 'amount': -122357000000.0}
```

## 接口示例（DataFrame）

```python
from em import df_hk_financial_report_em
from em.domain.queries import HkFinancialReportQuery

print("资产负债表-年度（balance_annual）")
df = df_hk_financial_report_em(HkFinancialReportQuery(dataset="balance_annual", code="00700"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("资产负债表-报告期（balance_period）")
df = df_hk_financial_report_em(HkFinancialReportQuery(dataset="balance_period", code="00700"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("利润表-年度（income_annual）")
df = df_hk_financial_report_em(HkFinancialReportQuery(dataset="income_annual", code="00700"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("利润表-报告期（income_period）")
df = df_hk_financial_report_em(HkFinancialReportQuery(dataset="income_period", code="00700"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("现金流量表-年度（cashflow_annual）")
df = df_hk_financial_report_em(HkFinancialReportQuery(dataset="cashflow_annual", code="00700"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("现金流量表-报告期（cashflow_period）")
df = df_hk_financial_report_em(HkFinancialReportQuery(dataset="cashflow_period", code="00700"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
资产负债表-年度（balance_annual）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  财年截止日       项目代码     项目名称     金额（报告期币种）       标准报告期
0  00700.HK  00700  腾讯控股  10009066  2025-12-31     001  12-31  004001002  物业厂房及设备  1.499050e+11  2025-12-31
1  00700.HK  00700  腾讯控股  10009066  2025-12-31     001  12-31  004001003     投资物业  9.500000e+08  2025-12-31

资产负债表-报告期（balance_period）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  财年截止日       项目代码     项目名称     金额（报告期币种）       标准报告期
0  00700.HK  00700  腾讯控股  10009066  2026-09-30     004  12-31  004001002  物业厂房及设备  2.425000e+11  2026-09-30
1  00700.HK  00700  腾讯控股  10009066  2026-09-30     004  12-31  004001003     投资物业  9.580000e+08  2026-09-30

利润表-年度（income_annual）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  财年截止日      报告开始日期       项目代码    项目名称     金额（报告期币种）
0  00700.HK  00700  腾讯控股  10009066  2025-12-31     001  12-31  2025-01-01  004001001     营业额  7.436890e+11
1  00700.HK  00700  腾讯控股  10009066  2025-12-31     001  12-31  2025-01-01  004001002  其他营业收入  8.077000e+09

利润表-报告期（income_period）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  财年截止日      报告开始日期       项目代码    项目名称     金额（报告期币种）
0  00700.HK  00700  腾讯控股  10009066  2026-09-30     004  12-31  2026-01-01  004001001     营业额  6.014610e+11
1  00700.HK  00700  腾讯控股  10009066  2026-09-30     004  12-31  2026-01-01  004001002  其他营业收入  7.118000e+09

现金流量表-年度（cashflow_annual）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  财年截止日      报告开始日期    项目代码         项目名称     金额（报告期币种）
0  00700.HK  00700  腾讯控股  10009066  2025-12-31     001  12-31  2025-01-01  001001  除税前溢利(业务利润)  2.772490e+11
1  00700.HK  00700  腾讯控股  10009066  2025-12-31     001  12-31  2025-01-01  001002       减:利息收入 -1.690900e+10

现金流量表-报告期（cashflow_period）
       证券代码   股票代码  股票简称      机构代码         报告期 报告期类型代码  财年截止日      报告开始日期    项目代码      项目名称     金额（报告期币种）
0  00700.HK  00700  腾讯控股  10009066  2026-09-30     004  12-31  2026-01-01  003999  经营业务现金净额  1.567130e+11
1  00700.HK  00700  腾讯控股  10009066  2026-09-30     004  12-31  2026-01-01  005999  投资业务现金净额 -1.223570e+11
```

> 黄金样本：`tests/fixtures/eastmoney/hk_financial_report_live.json` ｜ 最近人工校验：2026-12-18
