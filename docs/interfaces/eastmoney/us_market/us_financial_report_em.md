# 美股三表接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_financial_report/us_financial_report_em.py`

## 接口名称

`us_financial_report_em` / `df_us_financial_report_em`：美股三表：资产负债表/综合损益表/现金流量表 × 年报/单季报/累计季报；由 dataset 和 code 选择

## 目标地址

- <https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx>

## 描述

东方财富美股 F10 三大报表接口。输入 ticker 先经公司资料表解析正式 `SECUCODE`（TSLA→TSLA.O、BRK_A→BRK_A.N），再按 `dataset` 组合报表与报告口径：`balance/income/cashflow` 分别对应资产负债表（`RPT_USF10_FN_BALANCE`）、综合损益表（`RPT_USF10_FN_INCOME`）、现金流量表（`RPT_USSK_FN_CASHFLOW`），`annual/single/cumulative` 分别按 `DATE_TYPE_CODE` 过滤年报 `001`、单季报 `003/006/007/008`、累计季报 `002/004`。返回 `DataRecordPage`，每行保留证券代码、报告期、报告类型、报告期标签 `REPORT`、项目代码、项目名称与金额，按 `STD_ITEM_CODE` 升序、`REPORT_DATE` 降序，翻完全部历史期间而非固定最近两期。金额按报表币种（该表上游不返回币种列，TSLA 为美元），不在本地做单位换算。

## 限量 / 参数规则

上游每页 500 条，应用层自动翻完全部页，校验总条数、页长与记录身份（证券代码 + 类型代码 + 报告日 + 标准项目代码）唯一，不返回残缺快照。9 个 dataset 为 `balance/income/cashflow` 与 `annual/single/cumulative` 的笛卡尔积；非法 dataset 显式报错。`code` 仅接受字母/数字/下划线 ticker，点号形式（如 `BRK.A`）在本地直接报错，提示使用 `BRK_A`。公司资料查无结果时抛 `SecurityNotFoundError`；无数据时返回空页并保留完整 9 列字段定义。

## 输入参数 `UsFinancialReportQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"balance_annual"` | balance/income/cashflow 与 annual/single/cumulative 组合（9 个数据集） |
| `code` | `str` | 否 | `"TSLA"` | 美股 ticker（如 TSLA、BRK_A，不接受点号形式） |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

9 列完整中文列：证券代码（SECUCODE）、股票代码、股票简称、报告期、报告类型、报告期标签、项目代码、金额（报表币种）、项目名称；空结果保留全部列头，传 `columns={"amount": "金额"}` 可按领域字段覆盖列名。

## dataset 与条件

| dataset | 条件 |
| --- | --- |
| `balance_annual` | `dataset="balance_annual"`：RPT_USF10_FN_BALANCE + DATE_TYPE_CODE="001" 年报 |
| `balance_single` | `dataset="balance_single"`：RPT_USF10_FN_BALANCE + DATE_TYPE_CODE in ("003","006","007","008") 单季报 |
| `balance_cumulative` | `dataset="balance_cumulative"`：RPT_USF10_FN_BALANCE + DATE_TYPE_CODE in ("002","004") 累计季报 |
| `income_annual` | `dataset="income_annual"`：RPT_USF10_FN_INCOME + DATE_TYPE_CODE="001" 年报 |
| `income_single` | `dataset="income_single"`：RPT_USF10_FN_INCOME + DATE_TYPE_CODE in ("003","006","007","008") 单季报 |
| `income_cumulative` | `dataset="income_cumulative"`：RPT_USF10_FN_INCOME + DATE_TYPE_CODE in ("002","004") 累计季报 |
| `cashflow_annual` | `dataset="cashflow_annual"`：RPT_USSK_FN_CASHFLOW + DATE_TYPE_CODE="001" 年报 |
| `cashflow_single` | `dataset="cashflow_single"`：RPT_USSK_FN_CASHFLOW + DATE_TYPE_CODE in ("003","006","007","008") 单季报 |
| `cashflow_cumulative` | `dataset="cashflow_cumulative"`：RPT_USSK_FN_CASHFLOW + DATE_TYPE_CODE in ("002","004") 累计季报 |

## 字段映射

### balance_annual

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### balance_single

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### balance_cumulative

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### income_annual

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### income_single

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### income_cumulative

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### cashflow_annual

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### cashflow_single

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

### cashflow_cumulative

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（含市场后缀，如 TSLA.O） |
| `code` | `SECURITY_CODE` | — | 股票代码（ticker） |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `report_date` | `REPORT_DATE` | — | 报告期截止日 |
| `report_type` | `REPORT_TYPE` | — | 报告类型（年报/单季报/累计季报） |
| `report` | `REPORT` | — | 报告期标签（如 2025/FY、2026/Q3） |
| `std_item_code` | `STD_ITEM_CODE` | — | 标准项目代码 |
| `amount` | `AMOUNT` | 报表币种 | 金额（按报表币种，如 TSLA 为美元；该表上游不返币种列） |
| `item_name` | `ITEM_NAME` | — | 项目名称 |

## 接口示例（领域模型）

```python
from em import us_financial_report_em
from em.domain.queries import UsFinancialReportQuery

page = us_financial_report_em(UsFinancialReportQuery(code="TSLA", dataset="balance_annual"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富美股 F10（datacenter /securities profile 与三表），采集于 2026-12-18；TSLA 9 个 dataset 完整分页真实响应。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_financial_report_live.json)。

```text
资产负债表-年度（balance_annual）
total: 639
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2025-12-31', 'report_type': '年报', 'report': '2025/FY', 'std_item_code': '004001001', 'amount': 16513000000.0, 'item_name': '现金及现金等价物'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2024-12-31', 'report_type': '年报', 'report': '2024/FY', 'std_item_code': '004001001', 'amount': 16139000000.0, 'item_name': '现金及现金等价物'}

资产负债表-单季报（balance_single）
total: 537
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-03-31', 'report_type': '一季报', 'report': '2026/Q1', 'std_item_code': '004001001', 'amount': 44743000000.0, 'item_name': '现金及现金等价物'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2025-03-31', 'report_type': '一季报', 'report': '2025/Q1', 'std_item_code': '004001001', 'amount': 36996000000.0, 'item_name': '现金及现金等价物'}

资产负债表-累计季报（balance_cumulative）
total: 1125
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-09-30', 'report_type': '三季报', 'report': '2026/Q9', 'std_item_code': '004001001', 'amount': 17853000000.0, 'item_name': '现金及现金等价物'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-06-30', 'report_type': '中报', 'report': '2026/Q6', 'std_item_code': '004001001', 'amount': 43524000000.0, 'item_name': '现金及现金等价物'}

利润表-年度（income_annual）
total: 525
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2025-12-31', 'report_type': '年报', 'report': '2025/FY', 'std_item_code': '004001001', 'amount': 94827000000.0, 'item_name': '主营收入'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2024-12-31', 'report_type': '年报', 'report': '2024/FY', 'std_item_code': '004001001', 'amount': 97690000000.0, 'item_name': '主营收入'}

利润表-单季报（income_single）
total: 1846
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-09-30', 'report_type': '单季报', 'report': '2026/Q3', 'std_item_code': '004001001', 'amount': 28046000000.0, 'item_name': '主营收入'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-06-30', 'report_type': '单季报', 'report': '2026/Q2', 'std_item_code': '004001001', 'amount': 28236000000.0, 'item_name': '主营收入'}

利润表-累计季报（income_cumulative）
total: 982
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-09-30', 'report_type': '累计季报', 'report': '2026/Q9', 'std_item_code': '004001001', 'amount': 78669000000.0, 'item_name': '主营收入'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-06-30', 'report_type': '累计季报', 'report': '2026/Q6', 'std_item_code': '004001001', 'amount': 50623000000.0, 'item_name': '主营收入'}

现金流量表-年度（cashflow_annual）
total: 623
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2025-12-31', 'report_type': '年报', 'report': '2025/FY', 'std_item_code': '001001', 'amount': 3855000000.0, 'item_name': '净利润'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2024-12-31', 'report_type': '年报', 'report': '2024/FY', 'std_item_code': '001001', 'amount': 7153000000.0, 'item_name': '净利润'}

现金流量表-单季报（cashflow_single）
total: 1702
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-09-30', 'report_type': '单季报', 'report': '2026/Q3', 'std_item_code': '001001', 'amount': 804000000.0, 'item_name': '净利润'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-06-30', 'report_type': '单季报', 'report': '2026/Q2', 'std_item_code': '001001', 'amount': 1128000000.0, 'item_name': '净利润'}

现金流量表-累计季报（cashflow_cumulative）
total: 1049
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-09-30', 'report_type': '累计季报', 'report': '2026/Q9', 'std_item_code': '001001', 'amount': 2423000000.0, 'item_name': '净利润'}
{'secucode': 'TSLA.O', 'code': 'TSLA', 'name': '特斯拉', 'report_date': '2026-06-30', 'report_type': '累计季报', 'report': '2026/Q6', 'std_item_code': '001001', 'amount': 1619000000.0, 'item_name': '净利润'}
```

## 接口示例（DataFrame）

```python
from em import df_us_financial_report_em
from em.domain.queries import UsFinancialReportQuery

df = df_us_financial_report_em(UsFinancialReportQuery(code="TSLA", dataset="balance_annual"))
```

## 数据示例（DataFrame）

```text
资产负债表-年度（balance_annual）
  证券代码（SECUCODE）  股票代码 股票简称         报告期 报告类型    报告期标签       项目代码      金额（报表币种）      项目名称
0         TSLA.O  TSLA  特斯拉  2025-12-31   年报  2025/FY  004001001  1.651300e+10  现金及现金等价物
1         TSLA.O  TSLA  特斯拉  2024-12-31   年报  2024/FY  004001001  1.613900e+10  现金及现金等价物

资产负债表-单季报（balance_single）
  证券代码（SECUCODE）  股票代码 股票简称         报告期 报告类型    报告期标签       项目代码      金额（报表币种）      项目名称
0         TSLA.O  TSLA  特斯拉  2026-03-31  一季报  2026/Q1  004001001  4.474300e+10  现金及现金等价物
1         TSLA.O  TSLA  特斯拉  2025-03-31  一季报  2025/Q1  004001001  3.699600e+10  现金及现金等价物

资产负债表-累计季报（balance_cumulative）
  证券代码（SECUCODE）  股票代码 股票简称         报告期 报告类型    报告期标签       项目代码      金额（报表币种）      项目名称
0         TSLA.O  TSLA  特斯拉  2026-09-30  三季报  2026/Q9  004001001  1.785300e+10  现金及现金等价物
1         TSLA.O  TSLA  特斯拉  2026-06-30   中报  2026/Q6  004001001  4.352400e+10  现金及现金等价物

利润表-年度（income_annual）
  证券代码（SECUCODE）  股票代码 股票简称         报告期 报告类型    报告期标签       项目代码      金额（报表币种）  项目名称
0         TSLA.O  TSLA  特斯拉  2025-12-31   年报  2025/FY  004001001  9.482700e+10  主营收入
1         TSLA.O  TSLA  特斯拉  2024-12-31   年报  2024/FY  004001001  9.769000e+10  主营收入

利润表-单季报（income_single）
  证券代码（SECUCODE）  股票代码 股票简称         报告期 报告类型    报告期标签       项目代码      金额（报表币种）  项目名称
0         TSLA.O  TSLA  特斯拉  2026-09-30  单季报  2026/Q3  004001001  2.804600e+10  主营收入
1         TSLA.O  TSLA  特斯拉  2026-06-30  单季报  2026/Q2  004001001  2.823600e+10  主营收入

利润表-累计季报（income_cumulative）
  证券代码（SECUCODE）  股票代码 股票简称         报告期  报告类型    报告期标签       项目代码      金额（报表币种）  项目名称
0         TSLA.O  TSLA  特斯拉  2026-09-30  累计季报  2026/Q9  004001001  7.866900e+10  主营收入
1         TSLA.O  TSLA  特斯拉  2026-06-30  累计季报  2026/Q6  004001001  5.062300e+10  主营收入

现金流量表-年度（cashflow_annual）
  证券代码（SECUCODE）  股票代码 股票简称         报告期 报告类型    报告期标签    项目代码      金额（报表币种） 项目名称
0         TSLA.O  TSLA  特斯拉  2025-12-31   年报  2025/FY  001001  3.855000e+09  净利润
1         TSLA.O  TSLA  特斯拉  2024-12-31   年报  2024/FY  001001  7.153000e+09  净利润

现金流量表-单季报（cashflow_single）
  证券代码（SECUCODE）  股票代码 股票简称         报告期 报告类型    报告期标签    项目代码      金额（报表币种） 项目名称
0         TSLA.O  TSLA  特斯拉  2026-09-30  单季报  2026/Q3  001001  8.040000e+08  净利润
1         TSLA.O  TSLA  特斯拉  2026-06-30  单季报  2026/Q2  001001  1.128000e+09  净利润

现金流量表-累计季报（cashflow_cumulative）
  证券代码（SECUCODE）  股票代码 股票简称         报告期  报告类型    报告期标签    项目代码      金额（报表币种） 项目名称
0         TSLA.O  TSLA  特斯拉  2026-09-30  累计季报  2026/Q9  001001  2.423000e+09  净利润
1         TSLA.O  TSLA  特斯拉  2026-06-30  累计季报  2026/Q6  001001  1.619000e+09  净利润
```

> 黄金样本：`tests/fixtures/eastmoney/us_financial_report_live.json` ｜ 最近人工校验：2026-12-18
