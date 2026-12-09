# A 股完整资产负债表接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_balance_sheet/stock_balance_sheet_em.py`

## 接口名称

`stock_balance_sheet_em` / `df_stock_balance_sheet_em`：单只 A 股 F10 完整资产负债表；report 全部报告期、yearly 仅年报；按 ORG_TYPE 选择 GBALANCE / BBALANCE / SBALANCE / IBALANCE，保留上游全部科目

## 目标地址

- <https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600519#/cwfx/zcfzb>

## 描述

数据来自东方财富 F10 财务分析的完整资产负债表。接口先按 `ORG_TYPE` 判断公司类型，再选择数据中心报表：通用企业 `RPT_F10_FINANCE_GBALANCE`、银行 `RPT_F10_FINANCE_BBALANCE`、证券 `RPT_F10_FINANCE_SBALANCE`、保险 `RPT_F10_FINANCE_IBALANCE`。返回 `DataRecordPage`，按 `REPORT_DATE` 倒序，自动翻完全部页。

字段为四类公司真实响应的并集，共 428 列，字段名沿用上游列名。单只股票只返回其公司类型包含的字段，其余字段为 `None`，因此跨公司类型比较时列结构一致。退市股票使用 `report`，由通用企业报表返回历史报告期。

## dataset 与条件

| dataset | 含义 | 字段与时间 |
| --- | --- | --- |
| `report` | 按报告期 | 返回全部季末报告期；资产、负债与权益为期末余额 |
| `yearly` | 按年度 | 仅年报报告期，即 `12-31` 报告期 |

`start_date` / `end_date` 按 `REPORT_DATE` 筛选，使用 `YYYYMMDD`，包含两端。两端留空取该股票上游现存的全部历史；只给起始日取到北京时间今天；只给结束日只查该日。`company_type` 为 `auto` 时先查 `RPT_F10_FINANCE_MAINFINADATA` 的 `ORG_TYPE`；探测无数据时按通用企业处理。未知 dataset、市场、非法代码、日期和错误文本参数类型在创建客户端前抛 `ValueError`。

数据中心单页 500 条，自动分页。记录身份为 `SECUCODE` 与 `REPORT_DATE`；缺页、重复页或总数漂移会整轮重取，仍不完整抛 `IncompleteReportError`。返回空结果时保留 428 列字段和中文列。

## 字段语义与单位

字段为 F10 报表原始科目，金额字段单位为元，`*_YOY`、`*_RATIO` 等同比或比例字段为上游百分数。字段表逐列列出中文标签；东方财富页面未展示的少数新准则字段保留上游列名并标注“未核实”，不得据此推断会计口径。客户端不做科目合并、单位换算或历史重述。字段语义验收状态与未核实字段清单见 [交付记录](../../../f10-statements-acceptance-2026-12-09.md)。

## 输入参数 `StockBalanceSheetQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"600519"` | 6 位 A 股代码；退市股票使用 report |
| `market` | `str` | 否 | `"sh"` | 市场：sh 沪市 / sz 深市 / bj 北交所 |
| `dataset` | `str` | 否 | `"report"` | report 全部报告期 / yearly 仅年报 |
| `company_type` | `str` | 否 | `"auto"` | auto 按 ORG_TYPE 自动判断；也可指定 general / bank / securities / insurance |
| `start_date` | `str \| None` | 否 | `None` | 报告期起始日 YYYYMMDD；两端留空取全部历史 |
| `end_date` | `str \| None` | 否 | `None` | 报告期结束日 YYYYMMDD；范围包含两端 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

默认提供当前 dataset 的全部中文列，顺序与领域字段一致，宽表自动分栏展示全部字段。`columns={"SECURITY_CODE": "证券代码"}` 可覆盖部分列名，完整英文列名也可自行指定；空结果保留列并检查列名冲突。

## 字段映射

### report

报表：`RPT_F10_FINANCE_{G/B/S/I}BALANCE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `SECUCODE` | `SECUCODE` | — | 证券代码及市场 |
| `SECURITY_CODE` | `SECURITY_CODE` | — | 股票代码 |
| `SECURITY_NAME_ABBR` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `ORG_CODE` | `ORG_CODE` | — | 机构代码 |
| `ORG_TYPE` | `ORG_TYPE` | — | 机构类型 |
| `REPORT_DATE` | `REPORT_DATE` | — | 报告期 |
| `REPORT_TYPE` | `REPORT_TYPE` | — | 报告类型 |
| `REPORT_DATE_NAME` | `REPORT_DATE_NAME` | — | 报告期名称 |
| `SECURITY_TYPE_CODE` | `SECURITY_TYPE_CODE` | — | 证券类型代码 |
| `NOTICE_DATE` | `NOTICE_DATE` | — | 公告日期 |
| `UPDATE_DATE` | `UPDATE_DATE` | — | 更新日期 |
| `CURRENCY` | `CURRENCY` | — | 币种 |
| `ACCEPT_DEPOSIT_INTERBANK` | `ACCEPT_DEPOSIT_INTERBANK` | 元 | 上游列名 ACCEPT_DEPOSIT_INTERBANK（未核实） |
| `ACCOUNTS_PAYABLE` | `ACCOUNTS_PAYABLE` | 元 | 其中:应付账款 |
| `ACCOUNTS_RECE` | `ACCOUNTS_RECE` | 元 | 其中:应收账款 |
| `ACCRUED_EXPENSE` | `ACCRUED_EXPENSE` | 元 | 上游列名 ACCRUED_EXPENSE（未核实） |
| `ADVANCE_RECEIVABLES` | `ADVANCE_RECEIVABLES` | 元 | 预收款项 |
| `AGENT_TRADE_SECURITY` | `AGENT_TRADE_SECURITY` | 元 | 代理买卖证券款 |
| `AGENT_UNDERWRITE_SECURITY` | `AGENT_UNDERWRITE_SECURITY` | 元 | 代理承销证券款 |
| `AMORTIZE_COST_FINASSET` | `AMORTIZE_COST_FINASSET` | 元 | 以摊余成本计量的金融资产 |
| `AMORTIZE_COST_FINLIAB` | `AMORTIZE_COST_FINLIAB` | 元 | 以摊余成本计量的金融负债 |
| `AMORTIZE_COST_NCFINASSET` | `AMORTIZE_COST_NCFINASSET` | 元 | 以摊余成本计量的金融资产（非流动） |
| `AMORTIZE_COST_NCFINLIAB` | `AMORTIZE_COST_NCFINLIAB` | 元 | 以摊余成本计量的金融负债（非流动） |
| `APPOINT_FVTPL_FINASSET` | `APPOINT_FVTPL_FINASSET` | 元 | 其中:指定以公允价值计量且其变动计入当期损益的金融资产 |
| `APPOINT_FVTPL_FINLIAB` | `APPOINT_FVTPL_FINLIAB` | 元 | 其中:指定以公允价值计量且其变动计入当期损益的金融负债 |
| `ASSET_BALANCE` | `ASSET_BALANCE` | 元 | 资产平衡项目 |
| `ASSET_OTHER` | `ASSET_OTHER` | 元 | 资产其他项目 |
| `ASSIGN_CASH_DIVIDEND` | `ASSIGN_CASH_DIVIDEND` | 元 | 拟分配现金股利 |
| `AVAILABLE_SALE_FINASSET` | `AVAILABLE_SALE_FINASSET` | 元 | 可供出售金融资产 |
| `BOND_PAYABLE` | `BOND_PAYABLE` | 元 | 应付债券 |
| `BORROW_FUND` | `BORROW_FUND` | 元 | 拆入资金 |
| `BUY_RESALE_FINASSET` | `BUY_RESALE_FINASSET` | 元 | 买入返售金融资产 |
| `CAPITAL_RESERVE` | `CAPITAL_RESERVE` | 元 | 资本公积 |
| `CIP` | `CIP` | 元 | 在建工程 |
| `CONSUMPTIVE_BIOLOGICAL_ASSET` | `CONSUMPTIVE_BIOLOGICAL_ASSET` | 元 | 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET（未核实） |
| `CONTRACT_ASSET` | `CONTRACT_ASSET` | 元 | 合同资产 |
| `CONTRACT_LIAB` | `CONTRACT_LIAB` | 元 | 合同负债 |
| `CONVERT_DIFF` | `CONVERT_DIFF` | 元 | 外币报表折算差额 |
| `CREDITOR_INVEST` | `CREDITOR_INVEST` | 元 | 债权投资 |
| `CURRENT_ASSET_BALANCE` | `CURRENT_ASSET_BALANCE` | 元 | 流动资产平衡项目 |
| `CURRENT_ASSET_OTHER` | `CURRENT_ASSET_OTHER` | 元 | 流动资产其他项目 |
| `CURRENT_LIAB_BALANCE` | `CURRENT_LIAB_BALANCE` | 元 | 流动负债平衡项目 |
| `CURRENT_LIAB_OTHER` | `CURRENT_LIAB_OTHER` | 元 | 流动负债其他项目 |
| `DEFER_INCOME` | `DEFER_INCOME` | 元 | 递延收益 |
| `DEFER_INCOME_1YEAR` | `DEFER_INCOME_1YEAR` | 元 | 上游列名 DEFER_INCOME_1YEAR（未核实） |
| `DEFER_TAX_ASSET` | `DEFER_TAX_ASSET` | 元 | 递延所得税资产 |
| `DEFER_TAX_LIAB` | `DEFER_TAX_LIAB` | 元 | 递延所得税负债 |
| `DERIVE_FINASSET` | `DERIVE_FINASSET` | 元 | 衍生金融资产 |
| `DERIVE_FINLIAB` | `DERIVE_FINLIAB` | 元 | 衍生金融负债 |
| `DEVELOP_EXPENSE` | `DEVELOP_EXPENSE` | 元 | 开发支出 |
| `DIV_HOLDSALE_ASSET` | `DIV_HOLDSALE_ASSET` | 元 | 上游列名 DIV_HOLDSALE_ASSET（未核实） |
| `DIV_HOLDSALE_LIAB` | `DIV_HOLDSALE_LIAB` | 元 | 上游列名 DIV_HOLDSALE_LIAB（未核实） |
| `DIVIDEND_PAYABLE` | `DIVIDEND_PAYABLE` | 元 | 其中:应付股利 |
| `DIVIDEND_RECE` | `DIVIDEND_RECE` | 元 | 其中:应收股利 |
| `EQUITY_BALANCE` | `EQUITY_BALANCE` | 元 | 股东权益平衡项目 |
| `EQUITY_OTHER` | `EQUITY_OTHER` | 元 | 股东权益其他项目 |
| `EXPORT_REFUND_RECE` | `EXPORT_REFUND_RECE` | 元 | 应收出口退税 |
| `FEE_COMMISSION_PAYABLE` | `FEE_COMMISSION_PAYABLE` | 元 | 应付手续费及佣金 |
| `FIN_FUND` | `FIN_FUND` | 元 | 融出资金 |
| `FINANCE_RECE` | `FINANCE_RECE` | 元 | 应收款项融资 |
| `FIXED_ASSET` | `FIXED_ASSET` | 元 | 固定资产 |
| `FIXED_ASSET_DISPOSAL` | `FIXED_ASSET_DISPOSAL` | 元 | 固定资产清理 |
| `FVTOCI_FINASSET` | `FVTOCI_FINASSET` | 元 | 以公允价值计量且其变动计入其他综合收益的金融资产 |
| `FVTOCI_NCFINASSET` | `FVTOCI_NCFINASSET` | 元 | 以公允价值计量且其变动计入其他综合收益的金融资产（非流动） |
| `FVTPL_FINASSET` | `FVTPL_FINASSET` | 元 | 以公允价值计量且其变动计入当期损益的金融资产 |
| `FVTPL_FINLIAB` | `FVTPL_FINLIAB` | 元 | 以公允价值计量且其变动计入当期损益的金融负债 |
| `GENERAL_RISK_RESERVE` | `GENERAL_RISK_RESERVE` | 元 | 一般风险准备 |
| `GOODWILL` | `GOODWILL` | 元 | 商誉 |
| `HOLD_MATURITY_INVEST` | `HOLD_MATURITY_INVEST` | 元 | 持有至到期投资 |
| `HOLDSALE_ASSET` | `HOLDSALE_ASSET` | 元 | 持有待售资产 |
| `HOLDSALE_LIAB` | `HOLDSALE_LIAB` | 元 | 持有待售负债 |
| `INSURANCE_CONTRACT_RESERVE` | `INSURANCE_CONTRACT_RESERVE` | 元 | 保险合同准备金 |
| `INTANGIBLE_ASSET` | `INTANGIBLE_ASSET` | 元 | 无形资产 |
| `INTEREST_PAYABLE` | `INTEREST_PAYABLE` | 元 | 其中:应付利息 |
| `INTEREST_RECE` | `INTEREST_RECE` | 元 | 其中:应收利息 |
| `INTERNAL_PAYABLE` | `INTERNAL_PAYABLE` | 元 | 内部应付款 |
| `INTERNAL_RECE` | `INTERNAL_RECE` | 元 | 内部应收款 |
| `INVENTORY` | `INVENTORY` | 元 | 存货 |
| `INVEST_REALESTATE` | `INVEST_REALESTATE` | 元 | 投资性房地产 |
| `LEASE_LIAB` | `LEASE_LIAB` | 元 | 租赁负债 |
| `LEND_FUND` | `LEND_FUND` | 元 | 拆出资金 |
| `LIAB_BALANCE` | `LIAB_BALANCE` | 元 | 负债平衡项目 |
| `LIAB_EQUITY_BALANCE` | `LIAB_EQUITY_BALANCE` | 元 | 负债及股东权益平衡项目 |
| `LIAB_EQUITY_OTHER` | `LIAB_EQUITY_OTHER` | 元 | 负债和股东权益其他项目 |
| `LIAB_OTHER` | `LIAB_OTHER` | 元 | 负债其他项目 |
| `LOAN_ADVANCE` | `LOAN_ADVANCE` | 元 | 发放贷款及垫款 |
| `LOAN_PBC` | `LOAN_PBC` | 元 | 向中央银行借款 |
| `LONG_EQUITY_INVEST` | `LONG_EQUITY_INVEST` | 元 | 长期股权投资 |
| `LONG_LOAN` | `LONG_LOAN` | 元 | 长期借款 |
| `LONG_PAYABLE` | `LONG_PAYABLE` | 元 | 长期应付款 |
| `LONG_PREPAID_EXPENSE` | `LONG_PREPAID_EXPENSE` | 元 | 长期待摊费用 |
| `LONG_RECE` | `LONG_RECE` | 元 | 长期应收款 |
| `LONG_STAFFSALARY_PAYABLE` | `LONG_STAFFSALARY_PAYABLE` | 元 | 长期应付职工薪酬 |
| `MINORITY_EQUITY` | `MINORITY_EQUITY` | 元 | 少数股东权益 |
| `MONETARYFUNDS` | `MONETARYFUNDS` | 元 | 货币资金 |
| `NONCURRENT_ASSET_1YEAR` | `NONCURRENT_ASSET_1YEAR` | 元 | 一年内到期的非流动资产 |
| `NONCURRENT_ASSET_BALANCE` | `NONCURRENT_ASSET_BALANCE` | 元 | 非流动资产平衡项目 |
| `NONCURRENT_ASSET_OTHER` | `NONCURRENT_ASSET_OTHER` | 元 | 非流动资产其他项目 |
| `NONCURRENT_LIAB_1YEAR` | `NONCURRENT_LIAB_1YEAR` | 元 | 一年内到期的非流动负债 |
| `NONCURRENT_LIAB_BALANCE` | `NONCURRENT_LIAB_BALANCE` | 元 | 非流动负债平衡项目 |
| `NONCURRENT_LIAB_OTHER` | `NONCURRENT_LIAB_OTHER` | 元 | 非流动负债其他项目 |
| `NOTE_ACCOUNTS_PAYABLE` | `NOTE_ACCOUNTS_PAYABLE` | 元 | 应付票据及应付账款 |
| `NOTE_ACCOUNTS_RECE` | `NOTE_ACCOUNTS_RECE` | 元 | 应收票据及应收账款 |
| `NOTE_PAYABLE` | `NOTE_PAYABLE` | 元 | 其中:应付票据 |
| `NOTE_RECE` | `NOTE_RECE` | 元 | 其中:应收票据 |
| `OIL_GAS_ASSET` | `OIL_GAS_ASSET` | 元 | 油气资产 |
| `OTHER_COMPRE_INCOME` | `OTHER_COMPRE_INCOME` | 元 | 其他综合收益 |
| `OTHER_CREDITOR_INVEST` | `OTHER_CREDITOR_INVEST` | 元 | 其他债权投资 |
| `OTHER_CURRENT_ASSET` | `OTHER_CURRENT_ASSET` | 元 | 其他流动资产 |
| `OTHER_CURRENT_LIAB` | `OTHER_CURRENT_LIAB` | 元 | 其他流动负债 |
| `OTHER_EQUITY_INVEST` | `OTHER_EQUITY_INVEST` | 元 | 其他权益工具投资 |
| `OTHER_EQUITY_OTHER` | `OTHER_EQUITY_OTHER` | 元 | 其中:其他权益工具 |
| `OTHER_EQUITY_TOOL` | `OTHER_EQUITY_TOOL` | 元 | 其他权益工具 |
| `OTHER_NONCURRENT_ASSET` | `OTHER_NONCURRENT_ASSET` | 元 | 其他非流动资产 |
| `OTHER_NONCURRENT_FINASSET` | `OTHER_NONCURRENT_FINASSET` | 元 | 其他非流动金融资产 |
| `OTHER_NONCURRENT_LIAB` | `OTHER_NONCURRENT_LIAB` | 元 | 其他非流动负债 |
| `OTHER_PAYABLE` | `OTHER_PAYABLE` | 元 | 其中:其他应付款 |
| `OTHER_RECE` | `OTHER_RECE` | 元 | 其中:其他应收款 |
| `PARENT_EQUITY_BALANCE` | `PARENT_EQUITY_BALANCE` | 元 | 归属于母公司股东权益平衡项目 |
| `PARENT_EQUITY_OTHER` | `PARENT_EQUITY_OTHER` | 元 | 归属于母公司股东权益其他项目 |
| `PERPETUAL_BOND` | `PERPETUAL_BOND` | 元 | 其中:永续债 |
| `PERPETUAL_BOND_PAYBALE` | `PERPETUAL_BOND_PAYBALE` | 元 | 其中:永续债 |
| `PREDICT_CURRENT_LIAB` | `PREDICT_CURRENT_LIAB` | 元 | 预计流动负债 |
| `PREDICT_LIAB` | `PREDICT_LIAB` | 元 | 预计负债 |
| `PREFERRED_SHARES` | `PREFERRED_SHARES` | 元 | 其中:优先股 |
| `PREFERRED_SHARES_PAYBALE` | `PREFERRED_SHARES_PAYBALE` | 元 | 其中:优先股(应付债券) |
| `PREMIUM_RECE` | `PREMIUM_RECE` | 元 | 应收保费 |
| `PREPAYMENT` | `PREPAYMENT` | 元 | 预付款项 |
| `PRODUCTIVE_BIOLOGY_ASSET` | `PRODUCTIVE_BIOLOGY_ASSET` | 元 | 生产性生物资产 |
| `PROJECT_MATERIAL` | `PROJECT_MATERIAL` | 元 | 工程物资 |
| `RC_RESERVE_RECE` | `RC_RESERVE_RECE` | 元 | 应收分保合同准备金 |
| `REINSURE_PAYABLE` | `REINSURE_PAYABLE` | 元 | 应付分保账款 |
| `REINSURE_RECE` | `REINSURE_RECE` | 元 | 应收分保账款 |
| `SELL_REPO_FINASSET` | `SELL_REPO_FINASSET` | 元 | 卖出回购金融资产款 |
| `SETTLE_EXCESS_RESERVE` | `SETTLE_EXCESS_RESERVE` | 元 | 结算备付金 |
| `SHARE_CAPITAL` | `SHARE_CAPITAL` | 元 | 实收资本（或股本） |
| `SHORT_BOND_PAYABLE` | `SHORT_BOND_PAYABLE` | 元 | 应付短期债券 |
| `SHORT_FIN_PAYABLE` | `SHORT_FIN_PAYABLE` | 元 | 应付短期融资款 |
| `SHORT_LOAN` | `SHORT_LOAN` | 元 | 短期借款 |
| `SPECIAL_PAYABLE` | `SPECIAL_PAYABLE` | 元 | 专项应付款 |
| `SPECIAL_RESERVE` | `SPECIAL_RESERVE` | 元 | 专项储备 |
| `STAFF_SALARY_PAYABLE` | `STAFF_SALARY_PAYABLE` | 元 | 应付职工薪酬 |
| `SUBSIDY_RECE` | `SUBSIDY_RECE` | 元 | 应收补贴款 |
| `SURPLUS_RESERVE` | `SURPLUS_RESERVE` | 元 | 盈余公积 |
| `TAX_PAYABLE` | `TAX_PAYABLE` | 元 | 应交税费 |
| `TOTAL_ASSETS` | `TOTAL_ASSETS` | 元 | 资产总计 |
| `TOTAL_CURRENT_ASSETS` | `TOTAL_CURRENT_ASSETS` | 元 | 流动资产合计 |
| `TOTAL_CURRENT_LIAB` | `TOTAL_CURRENT_LIAB` | 元 | 流动负债合计 |
| `TOTAL_EQUITY` | `TOTAL_EQUITY` | 元 | 股东权益合计 |
| `TOTAL_LIAB_EQUITY` | `TOTAL_LIAB_EQUITY` | 元 | 负债和股东权益总计 |
| `TOTAL_LIABILITIES` | `TOTAL_LIABILITIES` | 元 | 负债合计 |
| `TOTAL_NONCURRENT_ASSETS` | `TOTAL_NONCURRENT_ASSETS` | 元 | 非流动资产合计 |
| `TOTAL_NONCURRENT_LIAB` | `TOTAL_NONCURRENT_LIAB` | 元 | 非流动负债合计 |
| `TOTAL_OTHER_PAYABLE` | `TOTAL_OTHER_PAYABLE` | 元 | 其他应付款合计 |
| `TOTAL_OTHER_RECE` | `TOTAL_OTHER_RECE` | 元 | 其他应收款合计 |
| `TOTAL_PARENT_EQUITY` | `TOTAL_PARENT_EQUITY` | 元 | 归属于母公司股东权益总计 |
| `TRADE_FINASSET` | `TRADE_FINASSET` | 元 | 其中:交易性金融资产 |
| `TRADE_FINASSET_NOTFVTPL` | `TRADE_FINASSET_NOTFVTPL` | 元 | 交易性金融资产 |
| `TRADE_FINLIAB` | `TRADE_FINLIAB` | 元 | 其中:交易性金融负债 |
| `TRADE_FINLIAB_NOTFVTPL` | `TRADE_FINLIAB_NOTFVTPL` | 元 | 交易性金融负债 |
| `TREASURY_SHARES` | `TREASURY_SHARES` | 元 | 减:库存股 |
| `UNASSIGN_RPOFIT` | `UNASSIGN_RPOFIT` | 元 | 未分配利润 |
| `UNCONFIRM_INVEST_LOSS` | `UNCONFIRM_INVEST_LOSS` | 元 | 未确定的投资损失 |
| `USERIGHT_ASSET` | `USERIGHT_ASSET` | 元 | 使用权资产 |
| `ACCEPT_DEPOSIT_INTERBANK_YOY` | `ACCEPT_DEPOSIT_INTERBANK_YOY` | % | 上游列名 ACCEPT_DEPOSIT_INTERBANK_YOY（未核实） |
| `ACCOUNTS_PAYABLE_YOY` | `ACCOUNTS_PAYABLE_YOY` | % | 其中:应付账款 |
| `ACCOUNTS_RECE_YOY` | `ACCOUNTS_RECE_YOY` | % | 其中:应收账款 |
| `ACCRUED_EXPENSE_YOY` | `ACCRUED_EXPENSE_YOY` | % | 上游列名 ACCRUED_EXPENSE_YOY（未核实） |
| `ADVANCE_RECEIVABLES_YOY` | `ADVANCE_RECEIVABLES_YOY` | % | 预收款项 |
| `AGENT_TRADE_SECURITY_YOY` | `AGENT_TRADE_SECURITY_YOY` | % | 代理买卖证券款 |
| `AGENT_UNDERWRITE_SECURITY_YOY` | `AGENT_UNDERWRITE_SECURITY_YOY` | % | 代理承销证券款 |
| `AMORTIZE_COST_FINASSET_YOY` | `AMORTIZE_COST_FINASSET_YOY` | % | 以摊余成本计量的金融资产 |
| `AMORTIZE_COST_FINLIAB_YOY` | `AMORTIZE_COST_FINLIAB_YOY` | % | 以摊余成本计量的金融负债 |
| `AMORTIZE_COST_NCFINASSET_YOY` | `AMORTIZE_COST_NCFINASSET_YOY` | % | 以摊余成本计量的金融资产（非流动） |
| `AMORTIZE_COST_NCFINLIAB_YOY` | `AMORTIZE_COST_NCFINLIAB_YOY` | % | 以摊余成本计量的金融负债（非流动） |
| `APPOINT_FVTPL_FINASSET_YOY` | `APPOINT_FVTPL_FINASSET_YOY` | % | 其中:指定以公允价值计量且其变动计入当期损益的金融资产 |
| `APPOINT_FVTPL_FINLIAB_YOY` | `APPOINT_FVTPL_FINLIAB_YOY` | % | 其中:指定以公允价值计量且其变动计入当期损益的金融负债 |
| `ASSET_BALANCE_YOY` | `ASSET_BALANCE_YOY` | % | 资产平衡项目 |
| `ASSET_OTHER_YOY` | `ASSET_OTHER_YOY` | % | 资产其他项目 |
| `ASSIGN_CASH_DIVIDEND_YOY` | `ASSIGN_CASH_DIVIDEND_YOY` | % | 拟分配现金股利 |
| `AVAILABLE_SALE_FINASSET_YOY` | `AVAILABLE_SALE_FINASSET_YOY` | % | 可供出售金融资产 |
| `BOND_PAYABLE_YOY` | `BOND_PAYABLE_YOY` | % | 应付债券 |
| `BORROW_FUND_YOY` | `BORROW_FUND_YOY` | % | 拆入资金 |
| `BUY_RESALE_FINASSET_YOY` | `BUY_RESALE_FINASSET_YOY` | % | 买入返售金融资产 |
| `CAPITAL_RESERVE_YOY` | `CAPITAL_RESERVE_YOY` | % | 资本公积 |
| `CIP_YOY` | `CIP_YOY` | % | 在建工程 |
| `CONSUMPTIVE_BIOLOGICAL_ASSET_YOY` | `CONSUMPTIVE_BIOLOGICAL_ASSET_YOY` | % | 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET_YOY（未核实） |
| `CONTRACT_ASSET_YOY` | `CONTRACT_ASSET_YOY` | % | 合同资产 |
| `CONTRACT_LIAB_YOY` | `CONTRACT_LIAB_YOY` | % | 合同负债 |
| `CONVERT_DIFF_YOY` | `CONVERT_DIFF_YOY` | % | 外币报表折算差额 |
| `CREDITOR_INVEST_YOY` | `CREDITOR_INVEST_YOY` | % | 债权投资 |
| `CURRENT_ASSET_BALANCE_YOY` | `CURRENT_ASSET_BALANCE_YOY` | % | 流动资产平衡项目 |
| `CURRENT_ASSET_OTHER_YOY` | `CURRENT_ASSET_OTHER_YOY` | % | 流动资产其他项目 |
| `CURRENT_LIAB_BALANCE_YOY` | `CURRENT_LIAB_BALANCE_YOY` | % | 流动负债平衡项目 |
| `CURRENT_LIAB_OTHER_YOY` | `CURRENT_LIAB_OTHER_YOY` | % | 流动负债其他项目 |
| `DEFER_INCOME_1YEAR_YOY` | `DEFER_INCOME_1YEAR_YOY` | % | 上游列名 DEFER_INCOME_1YEAR_YOY（未核实） |
| `DEFER_INCOME_YOY` | `DEFER_INCOME_YOY` | % | 递延收益 |
| `DEFER_TAX_ASSET_YOY` | `DEFER_TAX_ASSET_YOY` | % | 递延所得税资产 |
| `DEFER_TAX_LIAB_YOY` | `DEFER_TAX_LIAB_YOY` | % | 递延所得税负债 |
| `DERIVE_FINASSET_YOY` | `DERIVE_FINASSET_YOY` | % | 衍生金融资产 |
| `DERIVE_FINLIAB_YOY` | `DERIVE_FINLIAB_YOY` | % | 衍生金融负债 |
| `DEVELOP_EXPENSE_YOY` | `DEVELOP_EXPENSE_YOY` | % | 开发支出 |
| `DIV_HOLDSALE_ASSET_YOY` | `DIV_HOLDSALE_ASSET_YOY` | % | 上游列名 DIV_HOLDSALE_ASSET_YOY（未核实） |
| `DIV_HOLDSALE_LIAB_YOY` | `DIV_HOLDSALE_LIAB_YOY` | % | 上游列名 DIV_HOLDSALE_LIAB_YOY（未核实） |
| `DIVIDEND_PAYABLE_YOY` | `DIVIDEND_PAYABLE_YOY` | % | 其中:应付股利 |
| `DIVIDEND_RECE_YOY` | `DIVIDEND_RECE_YOY` | % | 其中:应收股利 |
| `EQUITY_BALANCE_YOY` | `EQUITY_BALANCE_YOY` | % | 股东权益平衡项目 |
| `EQUITY_OTHER_YOY` | `EQUITY_OTHER_YOY` | % | 股东权益其他项目 |
| `EXPORT_REFUND_RECE_YOY` | `EXPORT_REFUND_RECE_YOY` | % | 应收出口退税 |
| `FEE_COMMISSION_PAYABLE_YOY` | `FEE_COMMISSION_PAYABLE_YOY` | % | 应付手续费及佣金 |
| `FIN_FUND_YOY` | `FIN_FUND_YOY` | % | 融出资金 |
| `FINANCE_RECE_YOY` | `FINANCE_RECE_YOY` | % | 应收款项融资 |
| `FIXED_ASSET_DISPOSAL_YOY` | `FIXED_ASSET_DISPOSAL_YOY` | % | 固定资产清理 |
| `FIXED_ASSET_YOY` | `FIXED_ASSET_YOY` | % | 固定资产 |
| `FVTOCI_FINASSET_YOY` | `FVTOCI_FINASSET_YOY` | % | 以公允价值计量且其变动计入其他综合收益的金融资产 |
| `FVTOCI_NCFINASSET_YOY` | `FVTOCI_NCFINASSET_YOY` | % | 以公允价值计量且其变动计入其他综合收益的金融资产（非流动） |
| `FVTPL_FINASSET_YOY` | `FVTPL_FINASSET_YOY` | % | 以公允价值计量且其变动计入当期损益的金融资产 |
| `FVTPL_FINLIAB_YOY` | `FVTPL_FINLIAB_YOY` | % | 以公允价值计量且其变动计入当期损益的金融负债 |
| `GENERAL_RISK_RESERVE_YOY` | `GENERAL_RISK_RESERVE_YOY` | % | 一般风险准备 |
| `GOODWILL_YOY` | `GOODWILL_YOY` | % | 商誉 |
| `HOLD_MATURITY_INVEST_YOY` | `HOLD_MATURITY_INVEST_YOY` | % | 持有至到期投资 |
| `HOLDSALE_ASSET_YOY` | `HOLDSALE_ASSET_YOY` | % | 持有待售资产 |
| `HOLDSALE_LIAB_YOY` | `HOLDSALE_LIAB_YOY` | % | 持有待售负债 |
| `INSURANCE_CONTRACT_RESERVE_YOY` | `INSURANCE_CONTRACT_RESERVE_YOY` | % | 保险合同准备金 |
| `INTANGIBLE_ASSET_YOY` | `INTANGIBLE_ASSET_YOY` | % | 无形资产 |
| `INTEREST_PAYABLE_YOY` | `INTEREST_PAYABLE_YOY` | % | 其中:应付利息 |
| `INTEREST_RECE_YOY` | `INTEREST_RECE_YOY` | % | 其中:应收利息 |
| `INTERNAL_PAYABLE_YOY` | `INTERNAL_PAYABLE_YOY` | % | 内部应付款 |
| `INTERNAL_RECE_YOY` | `INTERNAL_RECE_YOY` | % | 内部应收款 |
| `INVENTORY_YOY` | `INVENTORY_YOY` | % | 存货 |
| `INVEST_REALESTATE_YOY` | `INVEST_REALESTATE_YOY` | % | 投资性房地产 |
| `LEASE_LIAB_YOY` | `LEASE_LIAB_YOY` | % | 租赁负债 |
| `LEND_FUND_YOY` | `LEND_FUND_YOY` | % | 拆出资金 |
| `LIAB_BALANCE_YOY` | `LIAB_BALANCE_YOY` | % | 负债平衡项目 |
| `LIAB_EQUITY_BALANCE_YOY` | `LIAB_EQUITY_BALANCE_YOY` | % | 负债及股东权益平衡项目 |
| `LIAB_EQUITY_OTHER_YOY` | `LIAB_EQUITY_OTHER_YOY` | % | 负债和股东权益其他项目 |
| `LIAB_OTHER_YOY` | `LIAB_OTHER_YOY` | % | 负债其他项目 |
| `LOAN_ADVANCE_YOY` | `LOAN_ADVANCE_YOY` | % | 发放贷款及垫款 |
| `LOAN_PBC_YOY` | `LOAN_PBC_YOY` | % | 向中央银行借款 |
| `LONG_EQUITY_INVEST_YOY` | `LONG_EQUITY_INVEST_YOY` | % | 长期股权投资 |
| `LONG_LOAN_YOY` | `LONG_LOAN_YOY` | % | 长期借款 |
| `LONG_PAYABLE_YOY` | `LONG_PAYABLE_YOY` | % | 长期应付款 |
| `LONG_PREPAID_EXPENSE_YOY` | `LONG_PREPAID_EXPENSE_YOY` | % | 长期待摊费用 |
| `LONG_RECE_YOY` | `LONG_RECE_YOY` | % | 长期应收款 |
| `LONG_STAFFSALARY_PAYABLE_YOY` | `LONG_STAFFSALARY_PAYABLE_YOY` | % | 长期应付职工薪酬 |
| `MINORITY_EQUITY_YOY` | `MINORITY_EQUITY_YOY` | % | 少数股东权益 |
| `MONETARYFUNDS_YOY` | `MONETARYFUNDS_YOY` | % | 货币资金 |
| `NONCURRENT_ASSET_1YEAR_YOY` | `NONCURRENT_ASSET_1YEAR_YOY` | % | 一年内到期的非流动资产 |
| `NONCURRENT_ASSET_BALANCE_YOY` | `NONCURRENT_ASSET_BALANCE_YOY` | % | 非流动资产平衡项目 |
| `NONCURRENT_ASSET_OTHER_YOY` | `NONCURRENT_ASSET_OTHER_YOY` | % | 非流动资产其他项目 |
| `NONCURRENT_LIAB_1YEAR_YOY` | `NONCURRENT_LIAB_1YEAR_YOY` | % | 一年内到期的非流动负债 |
| `NONCURRENT_LIAB_BALANCE_YOY` | `NONCURRENT_LIAB_BALANCE_YOY` | % | 非流动负债平衡项目 |
| `NONCURRENT_LIAB_OTHER_YOY` | `NONCURRENT_LIAB_OTHER_YOY` | % | 非流动负债其他项目 |
| `NOTE_ACCOUNTS_PAYABLE_YOY` | `NOTE_ACCOUNTS_PAYABLE_YOY` | % | 应付票据及应付账款 |
| `NOTE_ACCOUNTS_RECE_YOY` | `NOTE_ACCOUNTS_RECE_YOY` | % | 应收票据及应收账款 |
| `NOTE_PAYABLE_YOY` | `NOTE_PAYABLE_YOY` | % | 其中:应付票据 |
| `NOTE_RECE_YOY` | `NOTE_RECE_YOY` | % | 其中:应收票据 |
| `OIL_GAS_ASSET_YOY` | `OIL_GAS_ASSET_YOY` | % | 油气资产 |
| `OTHER_COMPRE_INCOME_YOY` | `OTHER_COMPRE_INCOME_YOY` | % | 其他综合收益 |
| `OTHER_CREDITOR_INVEST_YOY` | `OTHER_CREDITOR_INVEST_YOY` | % | 其他债权投资 |
| `OTHER_CURRENT_ASSET_YOY` | `OTHER_CURRENT_ASSET_YOY` | % | 其他流动资产 |
| `OTHER_CURRENT_LIAB_YOY` | `OTHER_CURRENT_LIAB_YOY` | % | 其他流动负债 |
| `OTHER_EQUITY_INVEST_YOY` | `OTHER_EQUITY_INVEST_YOY` | % | 其他权益工具投资 |
| `OTHER_EQUITY_OTHER_YOY` | `OTHER_EQUITY_OTHER_YOY` | % | 其中:其他权益工具 |
| `OTHER_EQUITY_TOOL_YOY` | `OTHER_EQUITY_TOOL_YOY` | % | 其他权益工具 |
| `OTHER_NONCURRENT_ASSET_YOY` | `OTHER_NONCURRENT_ASSET_YOY` | % | 其他非流动资产 |
| `OTHER_NONCURRENT_FINASSET_YOY` | `OTHER_NONCURRENT_FINASSET_YOY` | % | 其他非流动金融资产 |
| `OTHER_NONCURRENT_LIAB_YOY` | `OTHER_NONCURRENT_LIAB_YOY` | % | 其他非流动负债 |
| `OTHER_PAYABLE_YOY` | `OTHER_PAYABLE_YOY` | % | 其中:其他应付款 |
| `OTHER_RECE_YOY` | `OTHER_RECE_YOY` | % | 其中:其他应收款 |
| `PARENT_EQUITY_BALANCE_YOY` | `PARENT_EQUITY_BALANCE_YOY` | % | 归属于母公司股东权益平衡项目 |
| `PARENT_EQUITY_OTHER_YOY` | `PARENT_EQUITY_OTHER_YOY` | % | 归属于母公司股东权益其他项目 |
| `PERPETUAL_BOND_PAYBALE_YOY` | `PERPETUAL_BOND_PAYBALE_YOY` | % | 其中:永续债 |
| `PERPETUAL_BOND_YOY` | `PERPETUAL_BOND_YOY` | % | 其中:永续债 |
| `PREDICT_CURRENT_LIAB_YOY` | `PREDICT_CURRENT_LIAB_YOY` | % | 预计流动负债 |
| `PREDICT_LIAB_YOY` | `PREDICT_LIAB_YOY` | % | 预计负债 |
| `PREFERRED_SHARES_PAYBALE_YOY` | `PREFERRED_SHARES_PAYBALE_YOY` | % | 其中:优先股(应付债券) |
| `PREFERRED_SHARES_YOY` | `PREFERRED_SHARES_YOY` | % | 其中:优先股 |
| `PREMIUM_RECE_YOY` | `PREMIUM_RECE_YOY` | % | 应收保费 |
| `PREPAYMENT_YOY` | `PREPAYMENT_YOY` | % | 预付款项 |
| `PRODUCTIVE_BIOLOGY_ASSET_YOY` | `PRODUCTIVE_BIOLOGY_ASSET_YOY` | % | 生产性生物资产 |
| `PROJECT_MATERIAL_YOY` | `PROJECT_MATERIAL_YOY` | % | 工程物资 |
| `RC_RESERVE_RECE_YOY` | `RC_RESERVE_RECE_YOY` | % | 应收分保合同准备金 |
| `REINSURE_PAYABLE_YOY` | `REINSURE_PAYABLE_YOY` | % | 应付分保账款 |
| `REINSURE_RECE_YOY` | `REINSURE_RECE_YOY` | % | 应收分保账款 |
| `SELL_REPO_FINASSET_YOY` | `SELL_REPO_FINASSET_YOY` | % | 卖出回购金融资产款 |
| `SETTLE_EXCESS_RESERVE_YOY` | `SETTLE_EXCESS_RESERVE_YOY` | % | 结算备付金 |
| `SHARE_CAPITAL_YOY` | `SHARE_CAPITAL_YOY` | % | 实收资本（或股本） |
| `SHORT_BOND_PAYABLE_YOY` | `SHORT_BOND_PAYABLE_YOY` | % | 应付短期债券 |
| `SHORT_FIN_PAYABLE_YOY` | `SHORT_FIN_PAYABLE_YOY` | % | 应付短期融资款 |
| `SHORT_LOAN_YOY` | `SHORT_LOAN_YOY` | % | 短期借款 |
| `SPECIAL_PAYABLE_YOY` | `SPECIAL_PAYABLE_YOY` | % | 专项应付款 |
| `SPECIAL_RESERVE_YOY` | `SPECIAL_RESERVE_YOY` | % | 专项储备 |
| `STAFF_SALARY_PAYABLE_YOY` | `STAFF_SALARY_PAYABLE_YOY` | % | 应付职工薪酬 |
| `SUBSIDY_RECE_YOY` | `SUBSIDY_RECE_YOY` | % | 应收补贴款 |
| `SURPLUS_RESERVE_YOY` | `SURPLUS_RESERVE_YOY` | % | 盈余公积 |
| `TAX_PAYABLE_YOY` | `TAX_PAYABLE_YOY` | % | 应交税费 |
| `TOTAL_ASSETS_YOY` | `TOTAL_ASSETS_YOY` | % | 资产总计 |
| `TOTAL_CURRENT_ASSETS_YOY` | `TOTAL_CURRENT_ASSETS_YOY` | % | 流动资产合计 |
| `TOTAL_CURRENT_LIAB_YOY` | `TOTAL_CURRENT_LIAB_YOY` | % | 流动负债合计 |
| `TOTAL_EQUITY_YOY` | `TOTAL_EQUITY_YOY` | % | 股东权益合计 |
| `TOTAL_LIAB_EQUITY_YOY` | `TOTAL_LIAB_EQUITY_YOY` | % | 负债和股东权益总计 |
| `TOTAL_LIABILITIES_YOY` | `TOTAL_LIABILITIES_YOY` | % | 负债合计 |
| `TOTAL_NONCURRENT_ASSETS_YOY` | `TOTAL_NONCURRENT_ASSETS_YOY` | % | 非流动资产合计 |
| `TOTAL_NONCURRENT_LIAB_YOY` | `TOTAL_NONCURRENT_LIAB_YOY` | % | 非流动负债合计 |
| `TOTAL_OTHER_PAYABLE_YOY` | `TOTAL_OTHER_PAYABLE_YOY` | % | 其他应付款合计 |
| `TOTAL_OTHER_RECE_YOY` | `TOTAL_OTHER_RECE_YOY` | % | 其他应收款合计 |
| `TOTAL_PARENT_EQUITY_YOY` | `TOTAL_PARENT_EQUITY_YOY` | % | 归属于母公司股东权益总计 |
| `TRADE_FINASSET_NOTFVTPL_YOY` | `TRADE_FINASSET_NOTFVTPL_YOY` | % | 交易性金融资产 |
| `TRADE_FINASSET_YOY` | `TRADE_FINASSET_YOY` | % | 其中:交易性金融资产 |
| `TRADE_FINLIAB_NOTFVTPL_YOY` | `TRADE_FINLIAB_NOTFVTPL_YOY` | % | 交易性金融负债 |
| `TRADE_FINLIAB_YOY` | `TRADE_FINLIAB_YOY` | % | 其中:交易性金融负债 |
| `TREASURY_SHARES_YOY` | `TREASURY_SHARES_YOY` | % | 减:库存股 |
| `UNASSIGN_RPOFIT_YOY` | `UNASSIGN_RPOFIT_YOY` | % | 未分配利润 |
| `UNCONFIRM_INVEST_LOSS_YOY` | `UNCONFIRM_INVEST_LOSS_YOY` | % | 未确定的投资损失 |
| `USERIGHT_ASSET_YOY` | `USERIGHT_ASSET_YOY` | % | 使用权资产 |
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `LISTING_STATE` | `LISTING_STATE` | 元 | 上游列名 LISTING_STATE（未核实） |
| `CASH_DEPOSIT_PBC` | `CASH_DEPOSIT_PBC` | 元 | 现金及存放中央银行款项 |
| `DEPOSIT_INTERBANK` | `DEPOSIT_INTERBANK` | 元 | 存放同业款项 |
| `PRECIOUS_METAL` | `PRECIOUS_METAL` | 元 | 贵金属 |
| `INVEST_RECE` | `INVEST_RECE` | 元 | 应收款项类投资 |
| `INVEST_SUBSIDIARY` | `INVEST_SUBSIDIARY` | 元 | 对子公司的投资 |
| `INVEST_JOINT` | `INVEST_JOINT` | 元 | 对联营和合营企业的投资 |
| `PEND_MORTGAGE_ASSET` | `PEND_MORTGAGE_ASSET` | 元 | 待处理抵债资产 |
| `MORTGAGE_ASSET_IMPAIRMENT` | `MORTGAGE_ASSET_IMPAIRMENT` | 元 | 减:抵债资产减值准备 |
| `NET_PENDMORTGAGE_ASSET` | `NET_PENDMORTGAGE_ASSET` | 元 | 待处理抵债资产净额 |
| `OTHER_ASSET` | `OTHER_ASSET` | 元 | 其他资产 |
| `IOFI_DEPOSIT` | `IOFI_DEPOSIT` | 元 | 同业及其他金融机构存放款项 |
| `ACCEPT_DEPOSIT` | `ACCEPT_DEPOSIT` | 元 | 吸收存款 |
| `OUTWARD_REMIT` | `OUTWARD_REMIT` | 元 | 汇出汇款 |
| `CD_NOTE_PAYABLE` | `CD_NOTE_PAYABLE` | 元 | 存款证及应付票据 |
| `DEPOSIT_CERTIFICATE` | `DEPOSIT_CERTIFICATE` | 元 | 其中:存款证 |
| `SUBBOND_PAYABLE` | `SUBBOND_PAYABLE` | 元 | 其中:应付次级债券 |
| `OTHER_LIAB` | `OTHER_LIAB` | 元 | 其他负债 |
| `INVEST_REVALUE_RESERVE` | `INVEST_REVALUE_RESERVE` | 元 | 投资重估储备 |
| `HEDGE_RESERVE` | `HEDGE_RESERVE` | 元 | 套期储备 |
| `ADVICE_ASSIGN_DIVIDEND` | `ADVICE_ASSIGN_DIVIDEND` | 元 | 其中:建议分派股利 |
| `AGENT_BUSINESS_ASSET` | `AGENT_BUSINESS_ASSET` | 元 | 上游列名 AGENT_BUSINESS_ASSET（未核实） |
| `AGENT_BUSINESS_LIAB` | `AGENT_BUSINESS_LIAB` | 元 | 上游列名 AGENT_BUSINESS_LIAB（未核实） |
| `CASH_DEPOSIT_PBC_YOY` | `CASH_DEPOSIT_PBC_YOY` | % | 现金及存放中央银行款项 |
| `DEPOSIT_INTERBANK_YOY` | `DEPOSIT_INTERBANK_YOY` | % | 存放同业款项 |
| `PRECIOUS_METAL_YOY` | `PRECIOUS_METAL_YOY` | % | 贵金属 |
| `INVEST_RECE_YOY` | `INVEST_RECE_YOY` | % | 应收款项类投资 |
| `INVEST_SUBSIDIARY_YOY` | `INVEST_SUBSIDIARY_YOY` | % | 对子公司的投资 |
| `INVEST_JOINT_YOY` | `INVEST_JOINT_YOY` | % | 对联营和合营企业的投资 |
| `PEND_MORTGAGE_ASSET_YOY` | `PEND_MORTGAGE_ASSET_YOY` | % | 待处理抵债资产 |
| `MORTGAGE_ASSET_IMPAIRMENT_YOY` | `MORTGAGE_ASSET_IMPAIRMENT_YOY` | % | 减:抵债资产减值准备 |
| `NET_PENDMORTGAGE_ASSET_YOY` | `NET_PENDMORTGAGE_ASSET_YOY` | % | 待处理抵债资产净额 |
| `OTHER_ASSET_YOY` | `OTHER_ASSET_YOY` | % | 其他资产 |
| `IOFI_DEPOSIT_YOY` | `IOFI_DEPOSIT_YOY` | % | 同业及其他金融机构存放款项 |
| `ACCEPT_DEPOSIT_YOY` | `ACCEPT_DEPOSIT_YOY` | % | 吸收存款 |
| `OUTWARD_REMIT_YOY` | `OUTWARD_REMIT_YOY` | % | 汇出汇款 |
| `CD_NOTE_PAYABLE_YOY` | `CD_NOTE_PAYABLE_YOY` | % | 存款证及应付票据 |
| `DEPOSIT_CERTIFICATE_YOY` | `DEPOSIT_CERTIFICATE_YOY` | % | 其中:存款证 |
| `SUBBOND_PAYABLE_YOY` | `SUBBOND_PAYABLE_YOY` | % | 其中:应付次级债券 |
| `OTHER_LIAB_YOY` | `OTHER_LIAB_YOY` | % | 其他负债 |
| `INVEST_REVALUE_RESERVE_YOY` | `INVEST_REVALUE_RESERVE_YOY` | % | 投资重估储备 |
| `HEDGE_RESERVE_YOY` | `HEDGE_RESERVE_YOY` | % | 套期储备 |
| `ADVICE_ASSIGN_DIVIDEND_YOY` | `ADVICE_ASSIGN_DIVIDEND_YOY` | % | 其中:建议分派股利 |
| `AGENT_BUSINESS_ASSET_YOY` | `AGENT_BUSINESS_ASSET_YOY` | % | 上游列名 AGENT_BUSINESS_ASSET_YOY（未核实） |
| `AGENT_BUSINESS_LIAB_YOY` | `AGENT_BUSINESS_LIAB_YOY` | % | 上游列名 AGENT_BUSINESS_LIAB_YOY（未核实） |
| `CUSTOMER_DEPOSIT` | `CUSTOMER_DEPOSIT` | 元 | 其中:客户资金存款 |
| `CUSTOMER_CREDIT_DEPOSIT` | `CUSTOMER_CREDIT_DEPOSIT` | 元 | 其中:客户信用资金存款 |
| `CUSTOMER_EXCESS_RESERVE` | `CUSTOMER_EXCESS_RESERVE` | 元 | 其中:客户备付金 |
| `CREDIT_EXCESS_RESERVE` | `CREDIT_EXCESS_RESERVE` | 元 | 其中:信用备付金 |
| `FIN_SECURITY` | `FIN_SECURITY` | 元 | 融出证券 |
| `RECEIVABLES` | `RECEIVABLES` | 元 | 应收款项 |
| `REFUND_DEPOSIT_PAY` | `REFUND_DEPOSIT_PAY` | 元 | 存出保证金 |
| `TRADE_SEAT_FEE` | `TRADE_SEAT_FEE` | 元 | 其中:交易席位费 |
| `PLEDGE_LOAN` | `PLEDGE_LOAN` | 元 | 其中:质押借款 |
| `CREDIT_AGENT_SECURITY` | `CREDIT_AGENT_SECURITY` | 元 | 信用交易代理买卖证券款 |
| `TRADE_RISK_RESERVE` | `TRADE_RISK_RESERVE` | 元 | 交易风险准备 |
| `CUSTOMER_DEPOSIT_YOY` | `CUSTOMER_DEPOSIT_YOY` | % | 其中:客户资金存款 |
| `CUSTOMER_CREDIT_DEPOSIT_YOY` | `CUSTOMER_CREDIT_DEPOSIT_YOY` | % | 其中:客户信用资金存款 |
| `CUSTOMER_EXCESS_RESERVE_YOY` | `CUSTOMER_EXCESS_RESERVE_YOY` | % | 其中:客户备付金 |
| `CREDIT_EXCESS_RESERVE_YOY` | `CREDIT_EXCESS_RESERVE_YOY` | % | 其中:信用备付金 |
| `FIN_SECURITY_YOY` | `FIN_SECURITY_YOY` | % | 融出证券 |
| `RECEIVABLES_YOY` | `RECEIVABLES_YOY` | % | 应收款项 |
| `REFUND_DEPOSIT_PAY_YOY` | `REFUND_DEPOSIT_PAY_YOY` | % | 存出保证金 |
| `TRADE_SEAT_FEE_YOY` | `TRADE_SEAT_FEE_YOY` | % | 其中:交易席位费 |
| `PLEDGE_LOAN_YOY` | `PLEDGE_LOAN_YOY` | % | 其中:质押借款 |
| `CREDIT_AGENT_SECURITY_YOY` | `CREDIT_AGENT_SECURITY_YOY` | % | 信用交易代理买卖证券款 |
| `TRADE_RISK_RESERVE_YOY` | `TRADE_RISK_RESERVE_YOY` | % | 交易风险准备 |
| `ADVANCE_PREMIUM` | `ADVANCE_PREMIUM` | 元 | 预收保费 |
| `ADVANCE_RECE` | `ADVANCE_RECE` | 元 | 预收账款 |
| `COMPENSATE_PAYABLE` | `COMPENSATE_PAYABLE` | 元 | 应付赔付款 |
| `CREDITOR_PLAN_INVEST` | `CREDITOR_PLAN_INVEST` | 元 | 债权计划投资 |
| `HD_RESERVE` | `HD_RESERVE` | 元 | 其中:长期健康险责任准备金 |
| `IND_ACC_ASSET` | `IND_ACC_ASSET` | 元 | 独立账户资产 |
| `IND_ACC_LIAB` | `IND_ACC_LIAB` | 元 | 独立账户负债 |
| `INSURED_DEPOSIT_INVEST` | `INSURED_DEPOSIT_INVEST` | 元 | 保户储金及投资款 |
| `INSURED_PLEDGE_LOAN` | `INSURED_PLEDGE_LOAN` | 元 | 保户质押贷款 |
| `LD_RESERVE` | `LD_RESERVE` | 元 | 其中:寿险责任准备金 |
| `POLICY_BONUS_PAYABLE` | `POLICY_BONUS_PAYABLE` | 元 | 应付保单红利 |
| `REFUND_CAPITAL_DEPOSIT` | `REFUND_CAPITAL_DEPOSIT` | 元 | 存出资本保证金 |
| `REFUND_DEPOSIT_RECE` | `REFUND_DEPOSIT_RECE` | 元 | 存入保证金 |
| `RHD_RESERVE_RECE` | `RHD_RESERVE_RECE` | 元 | 其中:应收分保长期健康险责任准备金 |
| `RLD_RESERVE_RECE` | `RLD_RESERVE_RECE` | 元 | 其中:应收分保寿险责任准备金 |
| `RUC_RESERVE_RECE` | `RUC_RESERVE_RECE` | 元 | 其中:应收分保未决赔偿准备金 |
| `RUD_RESERVE_RECE` | `RUD_RESERVE_RECE` | 元 | 其中:应收分保未到期责任准备金 |
| `TIME_DEPOSIT` | `TIME_DEPOSIT` | 元 | 定期存款 |
| `UC_RESERVE` | `UC_RESERVE` | 元 | 其中:未决赔款准备金 |
| `UD_RESERVE` | `UD_RESERVE` | 元 | 其中:未到期责任准备金 |
| `ADVANCE_PREMIUM_YOY` | `ADVANCE_PREMIUM_YOY` | % | 预收保费 |
| `ADVANCE_RECE_YOY` | `ADVANCE_RECE_YOY` | % | 预收账款 |
| `COMPENSATE_PAYABLE_YOY` | `COMPENSATE_PAYABLE_YOY` | % | 应付赔付款 |
| `CREDITOR_PLAN_INVEST_YOY` | `CREDITOR_PLAN_INVEST_YOY` | % | 债权计划投资 |
| `HD_RESERVE_YOY` | `HD_RESERVE_YOY` | % | 其中:长期健康险责任准备金 |
| `IND_ACC_ASSET_YOY` | `IND_ACC_ASSET_YOY` | % | 独立账户资产 |
| `IND_ACC_LIAB_YOY` | `IND_ACC_LIAB_YOY` | % | 独立账户负债 |
| `INSURED_DEPOSIT_INVEST_YOY` | `INSURED_DEPOSIT_INVEST_YOY` | % | 保户储金及投资款 |
| `INSURED_PLEDGE_LOAN_YOY` | `INSURED_PLEDGE_LOAN_YOY` | % | 保户质押贷款 |
| `LD_RESERVE_YOY` | `LD_RESERVE_YOY` | % | 其中:寿险责任准备金 |
| `POLICY_BONUS_PAYABLE_YOY` | `POLICY_BONUS_PAYABLE_YOY` | % | 应付保单红利 |
| `REFUND_CAPITAL_DEPOSIT_YOY` | `REFUND_CAPITAL_DEPOSIT_YOY` | % | 存出资本保证金 |
| `REFUND_DEPOSIT_RECE_YOY` | `REFUND_DEPOSIT_RECE_YOY` | % | 存入保证金 |
| `RHD_RESERVE_RECE_YOY` | `RHD_RESERVE_RECE_YOY` | % | 其中:应收分保长期健康险责任准备金 |
| `RLD_RESERVE_RECE_YOY` | `RLD_RESERVE_RECE_YOY` | % | 其中:应收分保寿险责任准备金 |
| `RUC_RESERVE_RECE_YOY` | `RUC_RESERVE_RECE_YOY` | % | 其中:应收分保未决赔偿准备金 |
| `RUD_RESERVE_RECE_YOY` | `RUD_RESERVE_RECE_YOY` | % | 其中:应收分保未到期责任准备金 |
| `SUBROGATION_RECE` | `SUBROGATION_RECE` | 元 | 上游列名 SUBROGATION_RECE（未核实） |
| `SUBROGATION_RECE_YOY` | `SUBROGATION_RECE_YOY` | % | 上游列名 SUBROGATION_RECE_YOY（未核实） |
| `TIME_DEPOSIT_YOY` | `TIME_DEPOSIT_YOY` | % | 定期存款 |
| `UC_RESERVE_YOY` | `UC_RESERVE_YOY` | % | 其中:未决赔款准备金 |
| `UD_RESERVE_YOY` | `UD_RESERVE_YOY` | % | 其中:未到期责任准备金 |
| `OSOOPINION_TYPE` | `OSOOPINION_TYPE` | 元 | 上游列名 OSOOPINION_TYPE（未核实） |

### yearly

报表：`RPT_F10_FINANCE_{G/B/S/I}BALANCE`，附加 `REPORT_TYPE="年报"`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `SECUCODE` | `SECUCODE` | — | 证券代码及市场 |
| `SECURITY_CODE` | `SECURITY_CODE` | — | 股票代码 |
| `SECURITY_NAME_ABBR` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `ORG_CODE` | `ORG_CODE` | — | 机构代码 |
| `ORG_TYPE` | `ORG_TYPE` | — | 机构类型 |
| `REPORT_DATE` | `REPORT_DATE` | — | 报告期 |
| `REPORT_TYPE` | `REPORT_TYPE` | — | 报告类型 |
| `REPORT_DATE_NAME` | `REPORT_DATE_NAME` | — | 报告期名称 |
| `SECURITY_TYPE_CODE` | `SECURITY_TYPE_CODE` | — | 证券类型代码 |
| `NOTICE_DATE` | `NOTICE_DATE` | — | 公告日期 |
| `UPDATE_DATE` | `UPDATE_DATE` | — | 更新日期 |
| `CURRENCY` | `CURRENCY` | — | 币种 |
| `ACCEPT_DEPOSIT_INTERBANK` | `ACCEPT_DEPOSIT_INTERBANK` | 元 | 上游列名 ACCEPT_DEPOSIT_INTERBANK（未核实） |
| `ACCOUNTS_PAYABLE` | `ACCOUNTS_PAYABLE` | 元 | 其中:应付账款 |
| `ACCOUNTS_RECE` | `ACCOUNTS_RECE` | 元 | 其中:应收账款 |
| `ACCRUED_EXPENSE` | `ACCRUED_EXPENSE` | 元 | 上游列名 ACCRUED_EXPENSE（未核实） |
| `ADVANCE_RECEIVABLES` | `ADVANCE_RECEIVABLES` | 元 | 预收款项 |
| `AGENT_TRADE_SECURITY` | `AGENT_TRADE_SECURITY` | 元 | 代理买卖证券款 |
| `AGENT_UNDERWRITE_SECURITY` | `AGENT_UNDERWRITE_SECURITY` | 元 | 代理承销证券款 |
| `AMORTIZE_COST_FINASSET` | `AMORTIZE_COST_FINASSET` | 元 | 以摊余成本计量的金融资产 |
| `AMORTIZE_COST_FINLIAB` | `AMORTIZE_COST_FINLIAB` | 元 | 以摊余成本计量的金融负债 |
| `AMORTIZE_COST_NCFINASSET` | `AMORTIZE_COST_NCFINASSET` | 元 | 以摊余成本计量的金融资产（非流动） |
| `AMORTIZE_COST_NCFINLIAB` | `AMORTIZE_COST_NCFINLIAB` | 元 | 以摊余成本计量的金融负债（非流动） |
| `APPOINT_FVTPL_FINASSET` | `APPOINT_FVTPL_FINASSET` | 元 | 其中:指定以公允价值计量且其变动计入当期损益的金融资产 |
| `APPOINT_FVTPL_FINLIAB` | `APPOINT_FVTPL_FINLIAB` | 元 | 其中:指定以公允价值计量且其变动计入当期损益的金融负债 |
| `ASSET_BALANCE` | `ASSET_BALANCE` | 元 | 资产平衡项目 |
| `ASSET_OTHER` | `ASSET_OTHER` | 元 | 资产其他项目 |
| `ASSIGN_CASH_DIVIDEND` | `ASSIGN_CASH_DIVIDEND` | 元 | 拟分配现金股利 |
| `AVAILABLE_SALE_FINASSET` | `AVAILABLE_SALE_FINASSET` | 元 | 可供出售金融资产 |
| `BOND_PAYABLE` | `BOND_PAYABLE` | 元 | 应付债券 |
| `BORROW_FUND` | `BORROW_FUND` | 元 | 拆入资金 |
| `BUY_RESALE_FINASSET` | `BUY_RESALE_FINASSET` | 元 | 买入返售金融资产 |
| `CAPITAL_RESERVE` | `CAPITAL_RESERVE` | 元 | 资本公积 |
| `CIP` | `CIP` | 元 | 在建工程 |
| `CONSUMPTIVE_BIOLOGICAL_ASSET` | `CONSUMPTIVE_BIOLOGICAL_ASSET` | 元 | 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET（未核实） |
| `CONTRACT_ASSET` | `CONTRACT_ASSET` | 元 | 合同资产 |
| `CONTRACT_LIAB` | `CONTRACT_LIAB` | 元 | 合同负债 |
| `CONVERT_DIFF` | `CONVERT_DIFF` | 元 | 外币报表折算差额 |
| `CREDITOR_INVEST` | `CREDITOR_INVEST` | 元 | 债权投资 |
| `CURRENT_ASSET_BALANCE` | `CURRENT_ASSET_BALANCE` | 元 | 流动资产平衡项目 |
| `CURRENT_ASSET_OTHER` | `CURRENT_ASSET_OTHER` | 元 | 流动资产其他项目 |
| `CURRENT_LIAB_BALANCE` | `CURRENT_LIAB_BALANCE` | 元 | 流动负债平衡项目 |
| `CURRENT_LIAB_OTHER` | `CURRENT_LIAB_OTHER` | 元 | 流动负债其他项目 |
| `DEFER_INCOME` | `DEFER_INCOME` | 元 | 递延收益 |
| `DEFER_INCOME_1YEAR` | `DEFER_INCOME_1YEAR` | 元 | 上游列名 DEFER_INCOME_1YEAR（未核实） |
| `DEFER_TAX_ASSET` | `DEFER_TAX_ASSET` | 元 | 递延所得税资产 |
| `DEFER_TAX_LIAB` | `DEFER_TAX_LIAB` | 元 | 递延所得税负债 |
| `DERIVE_FINASSET` | `DERIVE_FINASSET` | 元 | 衍生金融资产 |
| `DERIVE_FINLIAB` | `DERIVE_FINLIAB` | 元 | 衍生金融负债 |
| `DEVELOP_EXPENSE` | `DEVELOP_EXPENSE` | 元 | 开发支出 |
| `DIV_HOLDSALE_ASSET` | `DIV_HOLDSALE_ASSET` | 元 | 上游列名 DIV_HOLDSALE_ASSET（未核实） |
| `DIV_HOLDSALE_LIAB` | `DIV_HOLDSALE_LIAB` | 元 | 上游列名 DIV_HOLDSALE_LIAB（未核实） |
| `DIVIDEND_PAYABLE` | `DIVIDEND_PAYABLE` | 元 | 其中:应付股利 |
| `DIVIDEND_RECE` | `DIVIDEND_RECE` | 元 | 其中:应收股利 |
| `EQUITY_BALANCE` | `EQUITY_BALANCE` | 元 | 股东权益平衡项目 |
| `EQUITY_OTHER` | `EQUITY_OTHER` | 元 | 股东权益其他项目 |
| `EXPORT_REFUND_RECE` | `EXPORT_REFUND_RECE` | 元 | 应收出口退税 |
| `FEE_COMMISSION_PAYABLE` | `FEE_COMMISSION_PAYABLE` | 元 | 应付手续费及佣金 |
| `FIN_FUND` | `FIN_FUND` | 元 | 融出资金 |
| `FINANCE_RECE` | `FINANCE_RECE` | 元 | 应收款项融资 |
| `FIXED_ASSET` | `FIXED_ASSET` | 元 | 固定资产 |
| `FIXED_ASSET_DISPOSAL` | `FIXED_ASSET_DISPOSAL` | 元 | 固定资产清理 |
| `FVTOCI_FINASSET` | `FVTOCI_FINASSET` | 元 | 以公允价值计量且其变动计入其他综合收益的金融资产 |
| `FVTOCI_NCFINASSET` | `FVTOCI_NCFINASSET` | 元 | 以公允价值计量且其变动计入其他综合收益的金融资产（非流动） |
| `FVTPL_FINASSET` | `FVTPL_FINASSET` | 元 | 以公允价值计量且其变动计入当期损益的金融资产 |
| `FVTPL_FINLIAB` | `FVTPL_FINLIAB` | 元 | 以公允价值计量且其变动计入当期损益的金融负债 |
| `GENERAL_RISK_RESERVE` | `GENERAL_RISK_RESERVE` | 元 | 一般风险准备 |
| `GOODWILL` | `GOODWILL` | 元 | 商誉 |
| `HOLD_MATURITY_INVEST` | `HOLD_MATURITY_INVEST` | 元 | 持有至到期投资 |
| `HOLDSALE_ASSET` | `HOLDSALE_ASSET` | 元 | 持有待售资产 |
| `HOLDSALE_LIAB` | `HOLDSALE_LIAB` | 元 | 持有待售负债 |
| `INSURANCE_CONTRACT_RESERVE` | `INSURANCE_CONTRACT_RESERVE` | 元 | 保险合同准备金 |
| `INTANGIBLE_ASSET` | `INTANGIBLE_ASSET` | 元 | 无形资产 |
| `INTEREST_PAYABLE` | `INTEREST_PAYABLE` | 元 | 其中:应付利息 |
| `INTEREST_RECE` | `INTEREST_RECE` | 元 | 其中:应收利息 |
| `INTERNAL_PAYABLE` | `INTERNAL_PAYABLE` | 元 | 内部应付款 |
| `INTERNAL_RECE` | `INTERNAL_RECE` | 元 | 内部应收款 |
| `INVENTORY` | `INVENTORY` | 元 | 存货 |
| `INVEST_REALESTATE` | `INVEST_REALESTATE` | 元 | 投资性房地产 |
| `LEASE_LIAB` | `LEASE_LIAB` | 元 | 租赁负债 |
| `LEND_FUND` | `LEND_FUND` | 元 | 拆出资金 |
| `LIAB_BALANCE` | `LIAB_BALANCE` | 元 | 负债平衡项目 |
| `LIAB_EQUITY_BALANCE` | `LIAB_EQUITY_BALANCE` | 元 | 负债及股东权益平衡项目 |
| `LIAB_EQUITY_OTHER` | `LIAB_EQUITY_OTHER` | 元 | 负债和股东权益其他项目 |
| `LIAB_OTHER` | `LIAB_OTHER` | 元 | 负债其他项目 |
| `LOAN_ADVANCE` | `LOAN_ADVANCE` | 元 | 发放贷款及垫款 |
| `LOAN_PBC` | `LOAN_PBC` | 元 | 向中央银行借款 |
| `LONG_EQUITY_INVEST` | `LONG_EQUITY_INVEST` | 元 | 长期股权投资 |
| `LONG_LOAN` | `LONG_LOAN` | 元 | 长期借款 |
| `LONG_PAYABLE` | `LONG_PAYABLE` | 元 | 长期应付款 |
| `LONG_PREPAID_EXPENSE` | `LONG_PREPAID_EXPENSE` | 元 | 长期待摊费用 |
| `LONG_RECE` | `LONG_RECE` | 元 | 长期应收款 |
| `LONG_STAFFSALARY_PAYABLE` | `LONG_STAFFSALARY_PAYABLE` | 元 | 长期应付职工薪酬 |
| `MINORITY_EQUITY` | `MINORITY_EQUITY` | 元 | 少数股东权益 |
| `MONETARYFUNDS` | `MONETARYFUNDS` | 元 | 货币资金 |
| `NONCURRENT_ASSET_1YEAR` | `NONCURRENT_ASSET_1YEAR` | 元 | 一年内到期的非流动资产 |
| `NONCURRENT_ASSET_BALANCE` | `NONCURRENT_ASSET_BALANCE` | 元 | 非流动资产平衡项目 |
| `NONCURRENT_ASSET_OTHER` | `NONCURRENT_ASSET_OTHER` | 元 | 非流动资产其他项目 |
| `NONCURRENT_LIAB_1YEAR` | `NONCURRENT_LIAB_1YEAR` | 元 | 一年内到期的非流动负债 |
| `NONCURRENT_LIAB_BALANCE` | `NONCURRENT_LIAB_BALANCE` | 元 | 非流动负债平衡项目 |
| `NONCURRENT_LIAB_OTHER` | `NONCURRENT_LIAB_OTHER` | 元 | 非流动负债其他项目 |
| `NOTE_ACCOUNTS_PAYABLE` | `NOTE_ACCOUNTS_PAYABLE` | 元 | 应付票据及应付账款 |
| `NOTE_ACCOUNTS_RECE` | `NOTE_ACCOUNTS_RECE` | 元 | 应收票据及应收账款 |
| `NOTE_PAYABLE` | `NOTE_PAYABLE` | 元 | 其中:应付票据 |
| `NOTE_RECE` | `NOTE_RECE` | 元 | 其中:应收票据 |
| `OIL_GAS_ASSET` | `OIL_GAS_ASSET` | 元 | 油气资产 |
| `OTHER_COMPRE_INCOME` | `OTHER_COMPRE_INCOME` | 元 | 其他综合收益 |
| `OTHER_CREDITOR_INVEST` | `OTHER_CREDITOR_INVEST` | 元 | 其他债权投资 |
| `OTHER_CURRENT_ASSET` | `OTHER_CURRENT_ASSET` | 元 | 其他流动资产 |
| `OTHER_CURRENT_LIAB` | `OTHER_CURRENT_LIAB` | 元 | 其他流动负债 |
| `OTHER_EQUITY_INVEST` | `OTHER_EQUITY_INVEST` | 元 | 其他权益工具投资 |
| `OTHER_EQUITY_OTHER` | `OTHER_EQUITY_OTHER` | 元 | 其中:其他权益工具 |
| `OTHER_EQUITY_TOOL` | `OTHER_EQUITY_TOOL` | 元 | 其他权益工具 |
| `OTHER_NONCURRENT_ASSET` | `OTHER_NONCURRENT_ASSET` | 元 | 其他非流动资产 |
| `OTHER_NONCURRENT_FINASSET` | `OTHER_NONCURRENT_FINASSET` | 元 | 其他非流动金融资产 |
| `OTHER_NONCURRENT_LIAB` | `OTHER_NONCURRENT_LIAB` | 元 | 其他非流动负债 |
| `OTHER_PAYABLE` | `OTHER_PAYABLE` | 元 | 其中:其他应付款 |
| `OTHER_RECE` | `OTHER_RECE` | 元 | 其中:其他应收款 |
| `PARENT_EQUITY_BALANCE` | `PARENT_EQUITY_BALANCE` | 元 | 归属于母公司股东权益平衡项目 |
| `PARENT_EQUITY_OTHER` | `PARENT_EQUITY_OTHER` | 元 | 归属于母公司股东权益其他项目 |
| `PERPETUAL_BOND` | `PERPETUAL_BOND` | 元 | 其中:永续债 |
| `PERPETUAL_BOND_PAYBALE` | `PERPETUAL_BOND_PAYBALE` | 元 | 其中:永续债 |
| `PREDICT_CURRENT_LIAB` | `PREDICT_CURRENT_LIAB` | 元 | 预计流动负债 |
| `PREDICT_LIAB` | `PREDICT_LIAB` | 元 | 预计负债 |
| `PREFERRED_SHARES` | `PREFERRED_SHARES` | 元 | 其中:优先股 |
| `PREFERRED_SHARES_PAYBALE` | `PREFERRED_SHARES_PAYBALE` | 元 | 其中:优先股(应付债券) |
| `PREMIUM_RECE` | `PREMIUM_RECE` | 元 | 应收保费 |
| `PREPAYMENT` | `PREPAYMENT` | 元 | 预付款项 |
| `PRODUCTIVE_BIOLOGY_ASSET` | `PRODUCTIVE_BIOLOGY_ASSET` | 元 | 生产性生物资产 |
| `PROJECT_MATERIAL` | `PROJECT_MATERIAL` | 元 | 工程物资 |
| `RC_RESERVE_RECE` | `RC_RESERVE_RECE` | 元 | 应收分保合同准备金 |
| `REINSURE_PAYABLE` | `REINSURE_PAYABLE` | 元 | 应付分保账款 |
| `REINSURE_RECE` | `REINSURE_RECE` | 元 | 应收分保账款 |
| `SELL_REPO_FINASSET` | `SELL_REPO_FINASSET` | 元 | 卖出回购金融资产款 |
| `SETTLE_EXCESS_RESERVE` | `SETTLE_EXCESS_RESERVE` | 元 | 结算备付金 |
| `SHARE_CAPITAL` | `SHARE_CAPITAL` | 元 | 实收资本（或股本） |
| `SHORT_BOND_PAYABLE` | `SHORT_BOND_PAYABLE` | 元 | 应付短期债券 |
| `SHORT_FIN_PAYABLE` | `SHORT_FIN_PAYABLE` | 元 | 应付短期融资款 |
| `SHORT_LOAN` | `SHORT_LOAN` | 元 | 短期借款 |
| `SPECIAL_PAYABLE` | `SPECIAL_PAYABLE` | 元 | 专项应付款 |
| `SPECIAL_RESERVE` | `SPECIAL_RESERVE` | 元 | 专项储备 |
| `STAFF_SALARY_PAYABLE` | `STAFF_SALARY_PAYABLE` | 元 | 应付职工薪酬 |
| `SUBSIDY_RECE` | `SUBSIDY_RECE` | 元 | 应收补贴款 |
| `SURPLUS_RESERVE` | `SURPLUS_RESERVE` | 元 | 盈余公积 |
| `TAX_PAYABLE` | `TAX_PAYABLE` | 元 | 应交税费 |
| `TOTAL_ASSETS` | `TOTAL_ASSETS` | 元 | 资产总计 |
| `TOTAL_CURRENT_ASSETS` | `TOTAL_CURRENT_ASSETS` | 元 | 流动资产合计 |
| `TOTAL_CURRENT_LIAB` | `TOTAL_CURRENT_LIAB` | 元 | 流动负债合计 |
| `TOTAL_EQUITY` | `TOTAL_EQUITY` | 元 | 股东权益合计 |
| `TOTAL_LIAB_EQUITY` | `TOTAL_LIAB_EQUITY` | 元 | 负债和股东权益总计 |
| `TOTAL_LIABILITIES` | `TOTAL_LIABILITIES` | 元 | 负债合计 |
| `TOTAL_NONCURRENT_ASSETS` | `TOTAL_NONCURRENT_ASSETS` | 元 | 非流动资产合计 |
| `TOTAL_NONCURRENT_LIAB` | `TOTAL_NONCURRENT_LIAB` | 元 | 非流动负债合计 |
| `TOTAL_OTHER_PAYABLE` | `TOTAL_OTHER_PAYABLE` | 元 | 其他应付款合计 |
| `TOTAL_OTHER_RECE` | `TOTAL_OTHER_RECE` | 元 | 其他应收款合计 |
| `TOTAL_PARENT_EQUITY` | `TOTAL_PARENT_EQUITY` | 元 | 归属于母公司股东权益总计 |
| `TRADE_FINASSET` | `TRADE_FINASSET` | 元 | 其中:交易性金融资产 |
| `TRADE_FINASSET_NOTFVTPL` | `TRADE_FINASSET_NOTFVTPL` | 元 | 交易性金融资产 |
| `TRADE_FINLIAB` | `TRADE_FINLIAB` | 元 | 其中:交易性金融负债 |
| `TRADE_FINLIAB_NOTFVTPL` | `TRADE_FINLIAB_NOTFVTPL` | 元 | 交易性金融负债 |
| `TREASURY_SHARES` | `TREASURY_SHARES` | 元 | 减:库存股 |
| `UNASSIGN_RPOFIT` | `UNASSIGN_RPOFIT` | 元 | 未分配利润 |
| `UNCONFIRM_INVEST_LOSS` | `UNCONFIRM_INVEST_LOSS` | 元 | 未确定的投资损失 |
| `USERIGHT_ASSET` | `USERIGHT_ASSET` | 元 | 使用权资产 |
| `ACCEPT_DEPOSIT_INTERBANK_YOY` | `ACCEPT_DEPOSIT_INTERBANK_YOY` | % | 上游列名 ACCEPT_DEPOSIT_INTERBANK_YOY（未核实） |
| `ACCOUNTS_PAYABLE_YOY` | `ACCOUNTS_PAYABLE_YOY` | % | 其中:应付账款 |
| `ACCOUNTS_RECE_YOY` | `ACCOUNTS_RECE_YOY` | % | 其中:应收账款 |
| `ACCRUED_EXPENSE_YOY` | `ACCRUED_EXPENSE_YOY` | % | 上游列名 ACCRUED_EXPENSE_YOY（未核实） |
| `ADVANCE_RECEIVABLES_YOY` | `ADVANCE_RECEIVABLES_YOY` | % | 预收款项 |
| `AGENT_TRADE_SECURITY_YOY` | `AGENT_TRADE_SECURITY_YOY` | % | 代理买卖证券款 |
| `AGENT_UNDERWRITE_SECURITY_YOY` | `AGENT_UNDERWRITE_SECURITY_YOY` | % | 代理承销证券款 |
| `AMORTIZE_COST_FINASSET_YOY` | `AMORTIZE_COST_FINASSET_YOY` | % | 以摊余成本计量的金融资产 |
| `AMORTIZE_COST_FINLIAB_YOY` | `AMORTIZE_COST_FINLIAB_YOY` | % | 以摊余成本计量的金融负债 |
| `AMORTIZE_COST_NCFINASSET_YOY` | `AMORTIZE_COST_NCFINASSET_YOY` | % | 以摊余成本计量的金融资产（非流动） |
| `AMORTIZE_COST_NCFINLIAB_YOY` | `AMORTIZE_COST_NCFINLIAB_YOY` | % | 以摊余成本计量的金融负债（非流动） |
| `APPOINT_FVTPL_FINASSET_YOY` | `APPOINT_FVTPL_FINASSET_YOY` | % | 其中:指定以公允价值计量且其变动计入当期损益的金融资产 |
| `APPOINT_FVTPL_FINLIAB_YOY` | `APPOINT_FVTPL_FINLIAB_YOY` | % | 其中:指定以公允价值计量且其变动计入当期损益的金融负债 |
| `ASSET_BALANCE_YOY` | `ASSET_BALANCE_YOY` | % | 资产平衡项目 |
| `ASSET_OTHER_YOY` | `ASSET_OTHER_YOY` | % | 资产其他项目 |
| `ASSIGN_CASH_DIVIDEND_YOY` | `ASSIGN_CASH_DIVIDEND_YOY` | % | 拟分配现金股利 |
| `AVAILABLE_SALE_FINASSET_YOY` | `AVAILABLE_SALE_FINASSET_YOY` | % | 可供出售金融资产 |
| `BOND_PAYABLE_YOY` | `BOND_PAYABLE_YOY` | % | 应付债券 |
| `BORROW_FUND_YOY` | `BORROW_FUND_YOY` | % | 拆入资金 |
| `BUY_RESALE_FINASSET_YOY` | `BUY_RESALE_FINASSET_YOY` | % | 买入返售金融资产 |
| `CAPITAL_RESERVE_YOY` | `CAPITAL_RESERVE_YOY` | % | 资本公积 |
| `CIP_YOY` | `CIP_YOY` | % | 在建工程 |
| `CONSUMPTIVE_BIOLOGICAL_ASSET_YOY` | `CONSUMPTIVE_BIOLOGICAL_ASSET_YOY` | % | 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET_YOY（未核实） |
| `CONTRACT_ASSET_YOY` | `CONTRACT_ASSET_YOY` | % | 合同资产 |
| `CONTRACT_LIAB_YOY` | `CONTRACT_LIAB_YOY` | % | 合同负债 |
| `CONVERT_DIFF_YOY` | `CONVERT_DIFF_YOY` | % | 外币报表折算差额 |
| `CREDITOR_INVEST_YOY` | `CREDITOR_INVEST_YOY` | % | 债权投资 |
| `CURRENT_ASSET_BALANCE_YOY` | `CURRENT_ASSET_BALANCE_YOY` | % | 流动资产平衡项目 |
| `CURRENT_ASSET_OTHER_YOY` | `CURRENT_ASSET_OTHER_YOY` | % | 流动资产其他项目 |
| `CURRENT_LIAB_BALANCE_YOY` | `CURRENT_LIAB_BALANCE_YOY` | % | 流动负债平衡项目 |
| `CURRENT_LIAB_OTHER_YOY` | `CURRENT_LIAB_OTHER_YOY` | % | 流动负债其他项目 |
| `DEFER_INCOME_1YEAR_YOY` | `DEFER_INCOME_1YEAR_YOY` | % | 上游列名 DEFER_INCOME_1YEAR_YOY（未核实） |
| `DEFER_INCOME_YOY` | `DEFER_INCOME_YOY` | % | 递延收益 |
| `DEFER_TAX_ASSET_YOY` | `DEFER_TAX_ASSET_YOY` | % | 递延所得税资产 |
| `DEFER_TAX_LIAB_YOY` | `DEFER_TAX_LIAB_YOY` | % | 递延所得税负债 |
| `DERIVE_FINASSET_YOY` | `DERIVE_FINASSET_YOY` | % | 衍生金融资产 |
| `DERIVE_FINLIAB_YOY` | `DERIVE_FINLIAB_YOY` | % | 衍生金融负债 |
| `DEVELOP_EXPENSE_YOY` | `DEVELOP_EXPENSE_YOY` | % | 开发支出 |
| `DIV_HOLDSALE_ASSET_YOY` | `DIV_HOLDSALE_ASSET_YOY` | % | 上游列名 DIV_HOLDSALE_ASSET_YOY（未核实） |
| `DIV_HOLDSALE_LIAB_YOY` | `DIV_HOLDSALE_LIAB_YOY` | % | 上游列名 DIV_HOLDSALE_LIAB_YOY（未核实） |
| `DIVIDEND_PAYABLE_YOY` | `DIVIDEND_PAYABLE_YOY` | % | 其中:应付股利 |
| `DIVIDEND_RECE_YOY` | `DIVIDEND_RECE_YOY` | % | 其中:应收股利 |
| `EQUITY_BALANCE_YOY` | `EQUITY_BALANCE_YOY` | % | 股东权益平衡项目 |
| `EQUITY_OTHER_YOY` | `EQUITY_OTHER_YOY` | % | 股东权益其他项目 |
| `EXPORT_REFUND_RECE_YOY` | `EXPORT_REFUND_RECE_YOY` | % | 应收出口退税 |
| `FEE_COMMISSION_PAYABLE_YOY` | `FEE_COMMISSION_PAYABLE_YOY` | % | 应付手续费及佣金 |
| `FIN_FUND_YOY` | `FIN_FUND_YOY` | % | 融出资金 |
| `FINANCE_RECE_YOY` | `FINANCE_RECE_YOY` | % | 应收款项融资 |
| `FIXED_ASSET_DISPOSAL_YOY` | `FIXED_ASSET_DISPOSAL_YOY` | % | 固定资产清理 |
| `FIXED_ASSET_YOY` | `FIXED_ASSET_YOY` | % | 固定资产 |
| `FVTOCI_FINASSET_YOY` | `FVTOCI_FINASSET_YOY` | % | 以公允价值计量且其变动计入其他综合收益的金融资产 |
| `FVTOCI_NCFINASSET_YOY` | `FVTOCI_NCFINASSET_YOY` | % | 以公允价值计量且其变动计入其他综合收益的金融资产（非流动） |
| `FVTPL_FINASSET_YOY` | `FVTPL_FINASSET_YOY` | % | 以公允价值计量且其变动计入当期损益的金融资产 |
| `FVTPL_FINLIAB_YOY` | `FVTPL_FINLIAB_YOY` | % | 以公允价值计量且其变动计入当期损益的金融负债 |
| `GENERAL_RISK_RESERVE_YOY` | `GENERAL_RISK_RESERVE_YOY` | % | 一般风险准备 |
| `GOODWILL_YOY` | `GOODWILL_YOY` | % | 商誉 |
| `HOLD_MATURITY_INVEST_YOY` | `HOLD_MATURITY_INVEST_YOY` | % | 持有至到期投资 |
| `HOLDSALE_ASSET_YOY` | `HOLDSALE_ASSET_YOY` | % | 持有待售资产 |
| `HOLDSALE_LIAB_YOY` | `HOLDSALE_LIAB_YOY` | % | 持有待售负债 |
| `INSURANCE_CONTRACT_RESERVE_YOY` | `INSURANCE_CONTRACT_RESERVE_YOY` | % | 保险合同准备金 |
| `INTANGIBLE_ASSET_YOY` | `INTANGIBLE_ASSET_YOY` | % | 无形资产 |
| `INTEREST_PAYABLE_YOY` | `INTEREST_PAYABLE_YOY` | % | 其中:应付利息 |
| `INTEREST_RECE_YOY` | `INTEREST_RECE_YOY` | % | 其中:应收利息 |
| `INTERNAL_PAYABLE_YOY` | `INTERNAL_PAYABLE_YOY` | % | 内部应付款 |
| `INTERNAL_RECE_YOY` | `INTERNAL_RECE_YOY` | % | 内部应收款 |
| `INVENTORY_YOY` | `INVENTORY_YOY` | % | 存货 |
| `INVEST_REALESTATE_YOY` | `INVEST_REALESTATE_YOY` | % | 投资性房地产 |
| `LEASE_LIAB_YOY` | `LEASE_LIAB_YOY` | % | 租赁负债 |
| `LEND_FUND_YOY` | `LEND_FUND_YOY` | % | 拆出资金 |
| `LIAB_BALANCE_YOY` | `LIAB_BALANCE_YOY` | % | 负债平衡项目 |
| `LIAB_EQUITY_BALANCE_YOY` | `LIAB_EQUITY_BALANCE_YOY` | % | 负债及股东权益平衡项目 |
| `LIAB_EQUITY_OTHER_YOY` | `LIAB_EQUITY_OTHER_YOY` | % | 负债和股东权益其他项目 |
| `LIAB_OTHER_YOY` | `LIAB_OTHER_YOY` | % | 负债其他项目 |
| `LOAN_ADVANCE_YOY` | `LOAN_ADVANCE_YOY` | % | 发放贷款及垫款 |
| `LOAN_PBC_YOY` | `LOAN_PBC_YOY` | % | 向中央银行借款 |
| `LONG_EQUITY_INVEST_YOY` | `LONG_EQUITY_INVEST_YOY` | % | 长期股权投资 |
| `LONG_LOAN_YOY` | `LONG_LOAN_YOY` | % | 长期借款 |
| `LONG_PAYABLE_YOY` | `LONG_PAYABLE_YOY` | % | 长期应付款 |
| `LONG_PREPAID_EXPENSE_YOY` | `LONG_PREPAID_EXPENSE_YOY` | % | 长期待摊费用 |
| `LONG_RECE_YOY` | `LONG_RECE_YOY` | % | 长期应收款 |
| `LONG_STAFFSALARY_PAYABLE_YOY` | `LONG_STAFFSALARY_PAYABLE_YOY` | % | 长期应付职工薪酬 |
| `MINORITY_EQUITY_YOY` | `MINORITY_EQUITY_YOY` | % | 少数股东权益 |
| `MONETARYFUNDS_YOY` | `MONETARYFUNDS_YOY` | % | 货币资金 |
| `NONCURRENT_ASSET_1YEAR_YOY` | `NONCURRENT_ASSET_1YEAR_YOY` | % | 一年内到期的非流动资产 |
| `NONCURRENT_ASSET_BALANCE_YOY` | `NONCURRENT_ASSET_BALANCE_YOY` | % | 非流动资产平衡项目 |
| `NONCURRENT_ASSET_OTHER_YOY` | `NONCURRENT_ASSET_OTHER_YOY` | % | 非流动资产其他项目 |
| `NONCURRENT_LIAB_1YEAR_YOY` | `NONCURRENT_LIAB_1YEAR_YOY` | % | 一年内到期的非流动负债 |
| `NONCURRENT_LIAB_BALANCE_YOY` | `NONCURRENT_LIAB_BALANCE_YOY` | % | 非流动负债平衡项目 |
| `NONCURRENT_LIAB_OTHER_YOY` | `NONCURRENT_LIAB_OTHER_YOY` | % | 非流动负债其他项目 |
| `NOTE_ACCOUNTS_PAYABLE_YOY` | `NOTE_ACCOUNTS_PAYABLE_YOY` | % | 应付票据及应付账款 |
| `NOTE_ACCOUNTS_RECE_YOY` | `NOTE_ACCOUNTS_RECE_YOY` | % | 应收票据及应收账款 |
| `NOTE_PAYABLE_YOY` | `NOTE_PAYABLE_YOY` | % | 其中:应付票据 |
| `NOTE_RECE_YOY` | `NOTE_RECE_YOY` | % | 其中:应收票据 |
| `OIL_GAS_ASSET_YOY` | `OIL_GAS_ASSET_YOY` | % | 油气资产 |
| `OTHER_COMPRE_INCOME_YOY` | `OTHER_COMPRE_INCOME_YOY` | % | 其他综合收益 |
| `OTHER_CREDITOR_INVEST_YOY` | `OTHER_CREDITOR_INVEST_YOY` | % | 其他债权投资 |
| `OTHER_CURRENT_ASSET_YOY` | `OTHER_CURRENT_ASSET_YOY` | % | 其他流动资产 |
| `OTHER_CURRENT_LIAB_YOY` | `OTHER_CURRENT_LIAB_YOY` | % | 其他流动负债 |
| `OTHER_EQUITY_INVEST_YOY` | `OTHER_EQUITY_INVEST_YOY` | % | 其他权益工具投资 |
| `OTHER_EQUITY_OTHER_YOY` | `OTHER_EQUITY_OTHER_YOY` | % | 其中:其他权益工具 |
| `OTHER_EQUITY_TOOL_YOY` | `OTHER_EQUITY_TOOL_YOY` | % | 其他权益工具 |
| `OTHER_NONCURRENT_ASSET_YOY` | `OTHER_NONCURRENT_ASSET_YOY` | % | 其他非流动资产 |
| `OTHER_NONCURRENT_FINASSET_YOY` | `OTHER_NONCURRENT_FINASSET_YOY` | % | 其他非流动金融资产 |
| `OTHER_NONCURRENT_LIAB_YOY` | `OTHER_NONCURRENT_LIAB_YOY` | % | 其他非流动负债 |
| `OTHER_PAYABLE_YOY` | `OTHER_PAYABLE_YOY` | % | 其中:其他应付款 |
| `OTHER_RECE_YOY` | `OTHER_RECE_YOY` | % | 其中:其他应收款 |
| `PARENT_EQUITY_BALANCE_YOY` | `PARENT_EQUITY_BALANCE_YOY` | % | 归属于母公司股东权益平衡项目 |
| `PARENT_EQUITY_OTHER_YOY` | `PARENT_EQUITY_OTHER_YOY` | % | 归属于母公司股东权益其他项目 |
| `PERPETUAL_BOND_PAYBALE_YOY` | `PERPETUAL_BOND_PAYBALE_YOY` | % | 其中:永续债 |
| `PERPETUAL_BOND_YOY` | `PERPETUAL_BOND_YOY` | % | 其中:永续债 |
| `PREDICT_CURRENT_LIAB_YOY` | `PREDICT_CURRENT_LIAB_YOY` | % | 预计流动负债 |
| `PREDICT_LIAB_YOY` | `PREDICT_LIAB_YOY` | % | 预计负债 |
| `PREFERRED_SHARES_PAYBALE_YOY` | `PREFERRED_SHARES_PAYBALE_YOY` | % | 其中:优先股(应付债券) |
| `PREFERRED_SHARES_YOY` | `PREFERRED_SHARES_YOY` | % | 其中:优先股 |
| `PREMIUM_RECE_YOY` | `PREMIUM_RECE_YOY` | % | 应收保费 |
| `PREPAYMENT_YOY` | `PREPAYMENT_YOY` | % | 预付款项 |
| `PRODUCTIVE_BIOLOGY_ASSET_YOY` | `PRODUCTIVE_BIOLOGY_ASSET_YOY` | % | 生产性生物资产 |
| `PROJECT_MATERIAL_YOY` | `PROJECT_MATERIAL_YOY` | % | 工程物资 |
| `RC_RESERVE_RECE_YOY` | `RC_RESERVE_RECE_YOY` | % | 应收分保合同准备金 |
| `REINSURE_PAYABLE_YOY` | `REINSURE_PAYABLE_YOY` | % | 应付分保账款 |
| `REINSURE_RECE_YOY` | `REINSURE_RECE_YOY` | % | 应收分保账款 |
| `SELL_REPO_FINASSET_YOY` | `SELL_REPO_FINASSET_YOY` | % | 卖出回购金融资产款 |
| `SETTLE_EXCESS_RESERVE_YOY` | `SETTLE_EXCESS_RESERVE_YOY` | % | 结算备付金 |
| `SHARE_CAPITAL_YOY` | `SHARE_CAPITAL_YOY` | % | 实收资本（或股本） |
| `SHORT_BOND_PAYABLE_YOY` | `SHORT_BOND_PAYABLE_YOY` | % | 应付短期债券 |
| `SHORT_FIN_PAYABLE_YOY` | `SHORT_FIN_PAYABLE_YOY` | % | 应付短期融资款 |
| `SHORT_LOAN_YOY` | `SHORT_LOAN_YOY` | % | 短期借款 |
| `SPECIAL_PAYABLE_YOY` | `SPECIAL_PAYABLE_YOY` | % | 专项应付款 |
| `SPECIAL_RESERVE_YOY` | `SPECIAL_RESERVE_YOY` | % | 专项储备 |
| `STAFF_SALARY_PAYABLE_YOY` | `STAFF_SALARY_PAYABLE_YOY` | % | 应付职工薪酬 |
| `SUBSIDY_RECE_YOY` | `SUBSIDY_RECE_YOY` | % | 应收补贴款 |
| `SURPLUS_RESERVE_YOY` | `SURPLUS_RESERVE_YOY` | % | 盈余公积 |
| `TAX_PAYABLE_YOY` | `TAX_PAYABLE_YOY` | % | 应交税费 |
| `TOTAL_ASSETS_YOY` | `TOTAL_ASSETS_YOY` | % | 资产总计 |
| `TOTAL_CURRENT_ASSETS_YOY` | `TOTAL_CURRENT_ASSETS_YOY` | % | 流动资产合计 |
| `TOTAL_CURRENT_LIAB_YOY` | `TOTAL_CURRENT_LIAB_YOY` | % | 流动负债合计 |
| `TOTAL_EQUITY_YOY` | `TOTAL_EQUITY_YOY` | % | 股东权益合计 |
| `TOTAL_LIAB_EQUITY_YOY` | `TOTAL_LIAB_EQUITY_YOY` | % | 负债和股东权益总计 |
| `TOTAL_LIABILITIES_YOY` | `TOTAL_LIABILITIES_YOY` | % | 负债合计 |
| `TOTAL_NONCURRENT_ASSETS_YOY` | `TOTAL_NONCURRENT_ASSETS_YOY` | % | 非流动资产合计 |
| `TOTAL_NONCURRENT_LIAB_YOY` | `TOTAL_NONCURRENT_LIAB_YOY` | % | 非流动负债合计 |
| `TOTAL_OTHER_PAYABLE_YOY` | `TOTAL_OTHER_PAYABLE_YOY` | % | 其他应付款合计 |
| `TOTAL_OTHER_RECE_YOY` | `TOTAL_OTHER_RECE_YOY` | % | 其他应收款合计 |
| `TOTAL_PARENT_EQUITY_YOY` | `TOTAL_PARENT_EQUITY_YOY` | % | 归属于母公司股东权益总计 |
| `TRADE_FINASSET_NOTFVTPL_YOY` | `TRADE_FINASSET_NOTFVTPL_YOY` | % | 交易性金融资产 |
| `TRADE_FINASSET_YOY` | `TRADE_FINASSET_YOY` | % | 其中:交易性金融资产 |
| `TRADE_FINLIAB_NOTFVTPL_YOY` | `TRADE_FINLIAB_NOTFVTPL_YOY` | % | 交易性金融负债 |
| `TRADE_FINLIAB_YOY` | `TRADE_FINLIAB_YOY` | % | 其中:交易性金融负债 |
| `TREASURY_SHARES_YOY` | `TREASURY_SHARES_YOY` | % | 减:库存股 |
| `UNASSIGN_RPOFIT_YOY` | `UNASSIGN_RPOFIT_YOY` | % | 未分配利润 |
| `UNCONFIRM_INVEST_LOSS_YOY` | `UNCONFIRM_INVEST_LOSS_YOY` | % | 未确定的投资损失 |
| `USERIGHT_ASSET_YOY` | `USERIGHT_ASSET_YOY` | % | 使用权资产 |
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `LISTING_STATE` | `LISTING_STATE` | 元 | 上游列名 LISTING_STATE（未核实） |
| `CASH_DEPOSIT_PBC` | `CASH_DEPOSIT_PBC` | 元 | 现金及存放中央银行款项 |
| `DEPOSIT_INTERBANK` | `DEPOSIT_INTERBANK` | 元 | 存放同业款项 |
| `PRECIOUS_METAL` | `PRECIOUS_METAL` | 元 | 贵金属 |
| `INVEST_RECE` | `INVEST_RECE` | 元 | 应收款项类投资 |
| `INVEST_SUBSIDIARY` | `INVEST_SUBSIDIARY` | 元 | 对子公司的投资 |
| `INVEST_JOINT` | `INVEST_JOINT` | 元 | 对联营和合营企业的投资 |
| `PEND_MORTGAGE_ASSET` | `PEND_MORTGAGE_ASSET` | 元 | 待处理抵债资产 |
| `MORTGAGE_ASSET_IMPAIRMENT` | `MORTGAGE_ASSET_IMPAIRMENT` | 元 | 减:抵债资产减值准备 |
| `NET_PENDMORTGAGE_ASSET` | `NET_PENDMORTGAGE_ASSET` | 元 | 待处理抵债资产净额 |
| `OTHER_ASSET` | `OTHER_ASSET` | 元 | 其他资产 |
| `IOFI_DEPOSIT` | `IOFI_DEPOSIT` | 元 | 同业及其他金融机构存放款项 |
| `ACCEPT_DEPOSIT` | `ACCEPT_DEPOSIT` | 元 | 吸收存款 |
| `OUTWARD_REMIT` | `OUTWARD_REMIT` | 元 | 汇出汇款 |
| `CD_NOTE_PAYABLE` | `CD_NOTE_PAYABLE` | 元 | 存款证及应付票据 |
| `DEPOSIT_CERTIFICATE` | `DEPOSIT_CERTIFICATE` | 元 | 其中:存款证 |
| `SUBBOND_PAYABLE` | `SUBBOND_PAYABLE` | 元 | 其中:应付次级债券 |
| `OTHER_LIAB` | `OTHER_LIAB` | 元 | 其他负债 |
| `INVEST_REVALUE_RESERVE` | `INVEST_REVALUE_RESERVE` | 元 | 投资重估储备 |
| `HEDGE_RESERVE` | `HEDGE_RESERVE` | 元 | 套期储备 |
| `ADVICE_ASSIGN_DIVIDEND` | `ADVICE_ASSIGN_DIVIDEND` | 元 | 其中:建议分派股利 |
| `AGENT_BUSINESS_ASSET` | `AGENT_BUSINESS_ASSET` | 元 | 上游列名 AGENT_BUSINESS_ASSET（未核实） |
| `AGENT_BUSINESS_LIAB` | `AGENT_BUSINESS_LIAB` | 元 | 上游列名 AGENT_BUSINESS_LIAB（未核实） |
| `CASH_DEPOSIT_PBC_YOY` | `CASH_DEPOSIT_PBC_YOY` | % | 现金及存放中央银行款项 |
| `DEPOSIT_INTERBANK_YOY` | `DEPOSIT_INTERBANK_YOY` | % | 存放同业款项 |
| `PRECIOUS_METAL_YOY` | `PRECIOUS_METAL_YOY` | % | 贵金属 |
| `INVEST_RECE_YOY` | `INVEST_RECE_YOY` | % | 应收款项类投资 |
| `INVEST_SUBSIDIARY_YOY` | `INVEST_SUBSIDIARY_YOY` | % | 对子公司的投资 |
| `INVEST_JOINT_YOY` | `INVEST_JOINT_YOY` | % | 对联营和合营企业的投资 |
| `PEND_MORTGAGE_ASSET_YOY` | `PEND_MORTGAGE_ASSET_YOY` | % | 待处理抵债资产 |
| `MORTGAGE_ASSET_IMPAIRMENT_YOY` | `MORTGAGE_ASSET_IMPAIRMENT_YOY` | % | 减:抵债资产减值准备 |
| `NET_PENDMORTGAGE_ASSET_YOY` | `NET_PENDMORTGAGE_ASSET_YOY` | % | 待处理抵债资产净额 |
| `OTHER_ASSET_YOY` | `OTHER_ASSET_YOY` | % | 其他资产 |
| `IOFI_DEPOSIT_YOY` | `IOFI_DEPOSIT_YOY` | % | 同业及其他金融机构存放款项 |
| `ACCEPT_DEPOSIT_YOY` | `ACCEPT_DEPOSIT_YOY` | % | 吸收存款 |
| `OUTWARD_REMIT_YOY` | `OUTWARD_REMIT_YOY` | % | 汇出汇款 |
| `CD_NOTE_PAYABLE_YOY` | `CD_NOTE_PAYABLE_YOY` | % | 存款证及应付票据 |
| `DEPOSIT_CERTIFICATE_YOY` | `DEPOSIT_CERTIFICATE_YOY` | % | 其中:存款证 |
| `SUBBOND_PAYABLE_YOY` | `SUBBOND_PAYABLE_YOY` | % | 其中:应付次级债券 |
| `OTHER_LIAB_YOY` | `OTHER_LIAB_YOY` | % | 其他负债 |
| `INVEST_REVALUE_RESERVE_YOY` | `INVEST_REVALUE_RESERVE_YOY` | % | 投资重估储备 |
| `HEDGE_RESERVE_YOY` | `HEDGE_RESERVE_YOY` | % | 套期储备 |
| `ADVICE_ASSIGN_DIVIDEND_YOY` | `ADVICE_ASSIGN_DIVIDEND_YOY` | % | 其中:建议分派股利 |
| `AGENT_BUSINESS_ASSET_YOY` | `AGENT_BUSINESS_ASSET_YOY` | % | 上游列名 AGENT_BUSINESS_ASSET_YOY（未核实） |
| `AGENT_BUSINESS_LIAB_YOY` | `AGENT_BUSINESS_LIAB_YOY` | % | 上游列名 AGENT_BUSINESS_LIAB_YOY（未核实） |
| `CUSTOMER_DEPOSIT` | `CUSTOMER_DEPOSIT` | 元 | 其中:客户资金存款 |
| `CUSTOMER_CREDIT_DEPOSIT` | `CUSTOMER_CREDIT_DEPOSIT` | 元 | 其中:客户信用资金存款 |
| `CUSTOMER_EXCESS_RESERVE` | `CUSTOMER_EXCESS_RESERVE` | 元 | 其中:客户备付金 |
| `CREDIT_EXCESS_RESERVE` | `CREDIT_EXCESS_RESERVE` | 元 | 其中:信用备付金 |
| `FIN_SECURITY` | `FIN_SECURITY` | 元 | 融出证券 |
| `RECEIVABLES` | `RECEIVABLES` | 元 | 应收款项 |
| `REFUND_DEPOSIT_PAY` | `REFUND_DEPOSIT_PAY` | 元 | 存出保证金 |
| `TRADE_SEAT_FEE` | `TRADE_SEAT_FEE` | 元 | 其中:交易席位费 |
| `PLEDGE_LOAN` | `PLEDGE_LOAN` | 元 | 其中:质押借款 |
| `CREDIT_AGENT_SECURITY` | `CREDIT_AGENT_SECURITY` | 元 | 信用交易代理买卖证券款 |
| `TRADE_RISK_RESERVE` | `TRADE_RISK_RESERVE` | 元 | 交易风险准备 |
| `CUSTOMER_DEPOSIT_YOY` | `CUSTOMER_DEPOSIT_YOY` | % | 其中:客户资金存款 |
| `CUSTOMER_CREDIT_DEPOSIT_YOY` | `CUSTOMER_CREDIT_DEPOSIT_YOY` | % | 其中:客户信用资金存款 |
| `CUSTOMER_EXCESS_RESERVE_YOY` | `CUSTOMER_EXCESS_RESERVE_YOY` | % | 其中:客户备付金 |
| `CREDIT_EXCESS_RESERVE_YOY` | `CREDIT_EXCESS_RESERVE_YOY` | % | 其中:信用备付金 |
| `FIN_SECURITY_YOY` | `FIN_SECURITY_YOY` | % | 融出证券 |
| `RECEIVABLES_YOY` | `RECEIVABLES_YOY` | % | 应收款项 |
| `REFUND_DEPOSIT_PAY_YOY` | `REFUND_DEPOSIT_PAY_YOY` | % | 存出保证金 |
| `TRADE_SEAT_FEE_YOY` | `TRADE_SEAT_FEE_YOY` | % | 其中:交易席位费 |
| `PLEDGE_LOAN_YOY` | `PLEDGE_LOAN_YOY` | % | 其中:质押借款 |
| `CREDIT_AGENT_SECURITY_YOY` | `CREDIT_AGENT_SECURITY_YOY` | % | 信用交易代理买卖证券款 |
| `TRADE_RISK_RESERVE_YOY` | `TRADE_RISK_RESERVE_YOY` | % | 交易风险准备 |
| `ADVANCE_PREMIUM` | `ADVANCE_PREMIUM` | 元 | 预收保费 |
| `ADVANCE_RECE` | `ADVANCE_RECE` | 元 | 预收账款 |
| `COMPENSATE_PAYABLE` | `COMPENSATE_PAYABLE` | 元 | 应付赔付款 |
| `CREDITOR_PLAN_INVEST` | `CREDITOR_PLAN_INVEST` | 元 | 债权计划投资 |
| `HD_RESERVE` | `HD_RESERVE` | 元 | 其中:长期健康险责任准备金 |
| `IND_ACC_ASSET` | `IND_ACC_ASSET` | 元 | 独立账户资产 |
| `IND_ACC_LIAB` | `IND_ACC_LIAB` | 元 | 独立账户负债 |
| `INSURED_DEPOSIT_INVEST` | `INSURED_DEPOSIT_INVEST` | 元 | 保户储金及投资款 |
| `INSURED_PLEDGE_LOAN` | `INSURED_PLEDGE_LOAN` | 元 | 保户质押贷款 |
| `LD_RESERVE` | `LD_RESERVE` | 元 | 其中:寿险责任准备金 |
| `POLICY_BONUS_PAYABLE` | `POLICY_BONUS_PAYABLE` | 元 | 应付保单红利 |
| `REFUND_CAPITAL_DEPOSIT` | `REFUND_CAPITAL_DEPOSIT` | 元 | 存出资本保证金 |
| `REFUND_DEPOSIT_RECE` | `REFUND_DEPOSIT_RECE` | 元 | 存入保证金 |
| `RHD_RESERVE_RECE` | `RHD_RESERVE_RECE` | 元 | 其中:应收分保长期健康险责任准备金 |
| `RLD_RESERVE_RECE` | `RLD_RESERVE_RECE` | 元 | 其中:应收分保寿险责任准备金 |
| `RUC_RESERVE_RECE` | `RUC_RESERVE_RECE` | 元 | 其中:应收分保未决赔偿准备金 |
| `RUD_RESERVE_RECE` | `RUD_RESERVE_RECE` | 元 | 其中:应收分保未到期责任准备金 |
| `TIME_DEPOSIT` | `TIME_DEPOSIT` | 元 | 定期存款 |
| `UC_RESERVE` | `UC_RESERVE` | 元 | 其中:未决赔款准备金 |
| `UD_RESERVE` | `UD_RESERVE` | 元 | 其中:未到期责任准备金 |
| `ADVANCE_PREMIUM_YOY` | `ADVANCE_PREMIUM_YOY` | % | 预收保费 |
| `ADVANCE_RECE_YOY` | `ADVANCE_RECE_YOY` | % | 预收账款 |
| `COMPENSATE_PAYABLE_YOY` | `COMPENSATE_PAYABLE_YOY` | % | 应付赔付款 |
| `CREDITOR_PLAN_INVEST_YOY` | `CREDITOR_PLAN_INVEST_YOY` | % | 债权计划投资 |
| `HD_RESERVE_YOY` | `HD_RESERVE_YOY` | % | 其中:长期健康险责任准备金 |
| `IND_ACC_ASSET_YOY` | `IND_ACC_ASSET_YOY` | % | 独立账户资产 |
| `IND_ACC_LIAB_YOY` | `IND_ACC_LIAB_YOY` | % | 独立账户负债 |
| `INSURED_DEPOSIT_INVEST_YOY` | `INSURED_DEPOSIT_INVEST_YOY` | % | 保户储金及投资款 |
| `INSURED_PLEDGE_LOAN_YOY` | `INSURED_PLEDGE_LOAN_YOY` | % | 保户质押贷款 |
| `LD_RESERVE_YOY` | `LD_RESERVE_YOY` | % | 其中:寿险责任准备金 |
| `POLICY_BONUS_PAYABLE_YOY` | `POLICY_BONUS_PAYABLE_YOY` | % | 应付保单红利 |
| `REFUND_CAPITAL_DEPOSIT_YOY` | `REFUND_CAPITAL_DEPOSIT_YOY` | % | 存出资本保证金 |
| `REFUND_DEPOSIT_RECE_YOY` | `REFUND_DEPOSIT_RECE_YOY` | % | 存入保证金 |
| `RHD_RESERVE_RECE_YOY` | `RHD_RESERVE_RECE_YOY` | % | 其中:应收分保长期健康险责任准备金 |
| `RLD_RESERVE_RECE_YOY` | `RLD_RESERVE_RECE_YOY` | % | 其中:应收分保寿险责任准备金 |
| `RUC_RESERVE_RECE_YOY` | `RUC_RESERVE_RECE_YOY` | % | 其中:应收分保未决赔偿准备金 |
| `RUD_RESERVE_RECE_YOY` | `RUD_RESERVE_RECE_YOY` | % | 其中:应收分保未到期责任准备金 |
| `SUBROGATION_RECE` | `SUBROGATION_RECE` | 元 | 上游列名 SUBROGATION_RECE（未核实） |
| `SUBROGATION_RECE_YOY` | `SUBROGATION_RECE_YOY` | % | 上游列名 SUBROGATION_RECE_YOY（未核实） |
| `TIME_DEPOSIT_YOY` | `TIME_DEPOSIT_YOY` | % | 定期存款 |
| `UC_RESERVE_YOY` | `UC_RESERVE_YOY` | % | 其中:未决赔款准备金 |
| `UD_RESERVE_YOY` | `UD_RESERVE_YOY` | % | 其中:未到期责任准备金 |
| `OSOOPINION_TYPE` | `OSOOPINION_TYPE` | 元 | 上游列名 OSOOPINION_TYPE（未核实） |

## 接口示例（领域模型）

```python
from em import stock_balance_sheet_em
from em.domain.queries import StockBalanceSheetQuery

print("完整资产负债表（report）")
page = stock_balance_sheet_em(
    StockBalanceSheetQuery(
        code="600519", market="sh", dataset="report", company_type="general", start_date="20250101"
    )
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("完整资产负债表（yearly）")
page = stock_balance_sheet_em(
    StockBalanceSheetQuery(
        code="600519", market="sh", dataset="yearly", company_type="general", start_date="20200101"
    )
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-09。[原始请求与响应](../../../../tests/fixtures/eastmoney/f10_statements.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
完整资产负债表（report）
total: 7
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-09-30', 'REPORT_TYPE': '三季报', 'REPORT_DATE_NAME': '2026三季报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-10-31', 'UPDATE_DATE': '2026-10-31', 'CURRENCY': 'CNY', 'ACCEPT_DEPOSIT_INTERBANK': 17272307944.65, 'ACCOUNTS_PAYABLE': 3027434194.1, 'ACCOUNTS_RECE': 364538360.24, 'ACCRUED_EXPENSE': None, 'ADVANCE_RECEIVABLES': None, 'AGENT_TRADE_SECURITY': None, 'AGENT_UNDERWRITE_SECURITY': None, 'AMORTIZE_COST_FINASSET': None, 'AMORTIZE_COST_FINLIAB': None, 'AMORTIZE_COST_NCFINASSET': None, 'AMORTIZE_COST_NCFINLIAB': None, 'APPOINT_FVTPL_FINASSET': None, 'APPOINT_FVTPL_FINLIAB': None, 'ASSET_BALANCE': 0.0, 'ASSET_OTHER': None, 'ASSIGN_CASH_DIVIDEND': None, 'AVAILABLE_SALE_FINASSET': None, 'BOND_PAYABLE': None, 'BORROW_FUND': None, 'BUY_RESALE_FINASSET': None, 'CAPITAL_RESERVE': 1577095.18, 'CIP': 2826319454.49, 'CONSUMPTIVE_BIOLOGICAL_ASSET': None, 'CONTRACT_ASSET': None, 'CONTRACT_LIAB': 2084485744.75, 'CONVERT_DIFF': None, 'CREDITOR_INVEST': 1113435377.01, 'CURRENT_ASSET_BALANCE': 0.0, 'CURRENT_ASSET_OTHER': None, 'CURRENT_LIAB_BALANCE': 0.0, 'CURRENT_LIAB_OTHER': None, 'DEFER_INCOME': 92010172.34, 'DEFER_INCOME_1YEAR': None, 'DEFER_TAX_ASSET': 6751236624.1, 'DEFER_TAX_LIAB': 74467107.49, 'DERIVE_FINASSET': None, 'DERIVE_FINLIAB': None, 'DEVELOP_EXPENSE': 134947120.12, 'DIV_HOLDSALE_ASSET': None, 'DIV_HOLDSALE_LIAB': None, 'DIVIDEND_PAYABLE': None, 'DIVIDEND_RECE': None, 'EQUITY_BALANCE': 0.0, 'EQUITY_OTHER': None, 'EXPORT_REFUND_RECE': None, 'FEE_COMMISSION_PAYABLE': None, 'FIN_FUND': None, 'FINANCE_RECE': 670785311.04, 'FIXED_ASSET': 21819359530.45, 'FIXED_ASSET_DISPOSAL': None, 'FVTOCI_FINASSET': None, 'FVTOCI_NCFINASSET': None, 'FVTPL_FINASSET': None, 'FVTPL_FINLIAB': None, 'GENERAL_RISK_RESERVE': 1061529724.0, 'GOODWILL': None, 'HOLD_MATURITY_INVEST': None, 'HOLDSALE_ASSET': None, 'HOLDSALE_LIAB': None, 'INSURANCE_CONTRACT_RESERVE': None, 'INTANGIBLE_ASSET': 8522163065.22, 'INTEREST_PAYABLE': None, 'INTEREST_RECE': None, 'INTERNAL_PAYABLE': None, 'INTERNAL_RECE': None, 'INVENTORY': 61390820964.46, 'INVEST_REALESTATE': 2612950.43, 'LEASE_LIAB': 196289702.23, 'LEND_FUND': 156056455750.74, 'LIAB_BALANCE': 0.0, 'LIAB_EQUITY_BALANCE': None, 'LIAB_EQUITY_OTHER': None, 'LIAB_OTHER': None, 'LOAN_ADVANCE': 409266456.87, 'LOAN_PBC': None, 'LONG_EQUITY_INVEST': 146415863.57, 'LONG_LOAN': None, 'LONG_PAYABLE': None, 'LONG_PREPAID_EXPENSE': 120263139.36, 'LONG_RECE': None, 'LONG_STAFFSALARY_PAYABLE': None, 'MINORITY_EQUITY': 9216876481.22, 'MONETARYFUNDS': 49926813769.81, 'NONCURRENT_ASSET_1YEAR': 1000000000.0, 'NONCURRENT_ASSET_BALANCE': 0.0, 'NONCURRENT_ASSET_OTHER': None, 'NONCURRENT_LIAB_1YEAR': 65827981.78, 'NONCURRENT_LIAB_BALANCE': 0.0, 'NONCURRENT_LIAB_OTHER': None, 'NOTE_ACCOUNTS_PAYABLE': 3027434194.1, 'NOTE_ACCOUNTS_RECE': 364538360.24, 'NOTE_PAYABLE': None, 'NOTE_RECE': None, 'OIL_GAS_ASSET': None, 'OTHER_COMPRE_INCOME': 6360136.45, 'OTHER_CREDITOR_INVEST': 2398881357.35, 'OTHER_CURRENT_ASSET': 165012078.17, 'OTHER_CURRENT_LIAB': 254322520.9, 'OTHER_EQUITY_INVEST': None, 'OTHER_EQUITY_OTHER': None, 'OTHER_EQUITY_TOOL': None, 'OTHER_NONCURRENT_ASSET': 161303696.37, 'OTHER_NONCURRENT_FINASSET': 4016281336.11, 'OTHER_NONCURRENT_LIAB': None, 'OTHER_PAYABLE': None, 'OTHER_RECE': None, 'PARENT_EQUITY_BALANCE': 0.0, 'PARENT_EQUITY_OTHER': None, 'PERPETUAL_BOND': None, 'PERPETUAL_BOND_PAYBALE': None, 'PREDICT_CURRENT_LIAB': None, 'PREDICT_LIAB': None, 'PREFERRED_SHARES': None, 'PREFERRED_SHARES_PAYBALE': None, 'PREMIUM_RECE': None, 'PREPAYMENT': 19304585.11, 'PRODUCTIVE_BIOLOGY_ASSET': None, 'PROJECT_MATERIAL': None, 'RC_RESERVE_RECE': None, 'REINSURE_PAYABLE': None, 'REINSURE_RECE': None, 'SELL_REPO_FINASSET': None, 'SETTLE_EXCESS_RESERVE': None, 'SHARE_CAPITAL': 1250081601.0, 'SHORT_BOND_PAYABLE': None, 'SHORT_FIN_PAYABLE': None, 'SHORT_LOAN': None, 'SPECIAL_PAYABLE': None, 'SPECIAL_RESERVE': None, 'STAFF_SALARY_PAYABLE': 399710663.34, 'SUBSIDY_RECE': None, 'SURPLUS_RESERVE': 49251429608.71, 'TAX_PAYABLE': 7528578502.94, 'TOTAL_ASSETS': 318304891882.72, 'TOTAL_CURRENT_ASSETS': 269646861755.67, 'TOTAL_CURRENT_LIAB': 37520507877.81, 'TOTAL_EQUITY': 280421617022.85, 'TOTAL_LIAB_EQUITY': 318304891882.72, 'TOTAL_LIABILITIES': 37883274859.87, 'TOTAL_NONCURRENT_ASSETS': 48658030127.05, 'TOTAL_NONCURRENT_LIAB': 362766982.06, 'TOTAL_OTHER_PAYABLE': 6887840325.35, 'TOTAL_OTHER_RECE': 53130936.1, 'TOTAL_PARENT_EQUITY': 271204740541.63, 'TRADE_FINASSET': None, 'TRADE_FINASSET_NOTFVTPL': None, 'TRADE_FINLIAB': None, 'TRADE_FINLIAB_NOTFVTPL': None, 'TREASURY_SHARES': None, 'UNASSIGN_RPOFIT': 219633762376.29, 'UNCONFIRM_INVEST_LOSS': None, 'USERIGHT_ASSET': 235544155.6, 'ACCEPT_DEPOSIT_INTERBANK_YOY': 19.3379448169, 'ACCOUNTS_PAYABLE_YOY': 7.269402804, 'ACCOUNTS_RECE_YOY': 1327.785157695, 'ACCRUED_EXPENSE_YOY': None, 'ADVANCE_RECEIVABLES_YOY': None, 'AGENT_TRADE_SECURITY_YOY': None, 'AGENT_UNDERWRITE_SECURITY_YOY': None, 'AMORTIZE_COST_FINASSET_YOY': None, 'AMORTIZE_COST_FINLIAB_YOY': None, 'AMORTIZE_COST_NCFINASSET_YOY': None, 'AMORTIZE_COST_NCFINLIAB_YOY': None, 'APPOINT_FVTPL_FINASSET_YOY': None, 'APPOINT_FVTPL_FINLIAB_YOY': None, 'ASSET_BALANCE_YOY': None, 'ASSET_OTHER_YOY': None, 'ASSIGN_CASH_DIVIDEND_YOY': None, 'AVAILABLE_SALE_FINASSET_YOY': None, 'BOND_PAYABLE_YOY': None, 'BORROW_FUND_YOY': None, 'BUY_RESALE_FINASSET_YOY': None, 'CAPITAL_RESERVE_YOY': -99.8852992003, 'CIP_YOY': -20.0400637872, 'CONSUMPTIVE_BIOLOGICAL_ASSET_YOY': None, 'CONTRACT_ASSET_YOY': None, 'CONTRACT_LIAB_YOY': -73.1000326484, 'CONVERT_DIFF_YOY': None, 'CREDITOR_INVEST_YOY': 10.2402261811, 'CURRENT_ASSET_BALANCE_YOY': None, 'CURRENT_ASSET_OTHER_YOY': None, 'CURRENT_LIAB_BALANCE_YOY': None, 'CURRENT_LIAB_OTHER_YOY': None, 'DEFER_INCOME_1YEAR_YOY': None, 'DEFER_INCOME_YOY': None, 'DEFER_TAX_ASSET_YOY': 16.1613128204, 'DEFER_TAX_LIAB_YOY': 15.1591532506, 'DERIVE_FINASSET_YOY': None, 'DERIVE_FINLIAB_YOY': None, 'DEVELOP_EXPENSE_YOY': -18.7059559331, 'DIV_HOLDSALE_ASSET_YOY': None, 'DIV_HOLDSALE_LIAB_YOY': None, 'DIVIDEND_PAYABLE_YOY': None, 'DIVIDEND_RECE_YOY': None, 'EQUITY_BALANCE_YOY': None, 'EQUITY_OTHER_YOY': None, 'EXPORT_REFUND_RECE_YOY': None, 'FEE_COMMISSION_PAYABLE_YOY': None, 'FIN_FUND_YOY': None, 'FINANCE_RECE_YOY': None, 'FIXED_ASSET_DISPOSAL_YOY': None, 'FIXED_ASSET_YOY': 3.0636664695, 'FVTOCI_FINASSET_YOY': None, 'FVTOCI_NCFINASSET_YOY': None, 'FVTPL_FINASSET_YOY': None, 'FVTPL_FINLIAB_YOY': None, 'GENERAL_RISK_RESERVE_YOY': 0.0, 'GOODWILL_YOY': None, 'HOLD_MATURITY_INVEST_YOY': None, 'HOLDSALE_ASSET_YOY': None, 'HOLDSALE_LIAB_YOY': None, 'INSURANCE_CONTRACT_RESERVE_YOY': None, 'INTANGIBLE_ASSET_YOY': -1.4690600011, 'INTEREST_PAYABLE_YOY': None, 'INTEREST_RECE_YOY': None, 'INTERNAL_PAYABLE_YOY': None, 'INTERNAL_RECE_YOY': None, 'INVENTORY_YOY': 9.9034566387, 'INVEST_REALESTATE_YOY': -31.5708365662, 'LEASE_LIAB_YOY': -4.3032039652, 'LEND_FUND_YOY': 15.2537153485, 'LIAB_BALANCE_YOY': None, 'LIAB_EQUITY_BALANCE_YOY': None, 'LIAB_EQUITY_OTHER_YOY': None, 'LIAB_OTHER_YOY': None, 'LOAN_ADVANCE_YOY': -84.980461845, 'LOAN_PBC_YOY': None, 'LONG_EQUITY_INVEST_YOY': None, 'LONG_LOAN_YOY': None, 'LONG_PAYABLE_YOY': None, 'LONG_PREPAID_EXPENSE_YOY': -12.4002467661, 'LONG_RECE_YOY': None, 'LONG_STAFFSALARY_PAYABLE_YOY': None, 'MINORITY_EQUITY_YOY': 6.7378334582, 'MONETARYFUNDS_YOY': -3.5287655505, 'NONCURRENT_ASSET_1YEAR_YOY': -78.6617610217, 'NONCURRENT_ASSET_BALANCE_YOY': None, 'NONCURRENT_ASSET_OTHER_YOY': None, 'NONCURRENT_LIAB_1YEAR_YOY': 14.5875228538, 'NONCURRENT_LIAB_BALANCE_YOY': None, 'NONCURRENT_LIAB_OTHER_YOY': None, 'NOTE_ACCOUNTS_PAYABLE_YOY': 7.269402804, 'NOTE_ACCOUNTS_RECE_YOY': -93.0365985599, 'NOTE_PAYABLE_YOY': None, 'NOTE_RECE_YOY': None, 'OIL_GAS_ASSET_YOY': None, 'OTHER_COMPRE_INCOME_YOY': 702.7180760636, 'OTHER_CREDITOR_INVEST_YOY': 382.8679447001, 'OTHER_CURRENT_ASSET_YOY': 209.872335002, 'OTHER_CURRENT_LIAB_YOY': -73.9047701163, 'OTHER_EQUITY_INVEST_YOY': None, 'OTHER_EQUITY_OTHER_YOY': None, 'OTHER_EQUITY_TOOL_YOY': None, 'OTHER_NONCURRENT_ASSET_YOY': -10.8927912544, 'OTHER_NONCURRENT_FINASSET_YOY': -0.4869669929, 'OTHER_NONCURRENT_LIAB_YOY': None, 'OTHER_PAYABLE_YOY': None, 'OTHER_RECE_YOY': None, 'PARENT_EQUITY_BALANCE_YOY': None, 'PARENT_EQUITY_OTHER_YOY': None, 'PERPETUAL_BOND_PAYBALE_YOY': None, 'PERPETUAL_BOND_YOY': None, 'PREDICT_CURRENT_LIAB_YOY': None, 'PREDICT_LIAB_YOY': None, 'PREFERRED_SHARES_PAYBALE_YOY': None, 'PREFERRED_SHARES_YOY': None, 'PREMIUM_RECE_YOY': None, 'PREPAYMENT_YOY': -9.0682748629, 'PRODUCTIVE_BIOLOGY_ASSET_YOY': None, 'PROJECT_MATERIAL_YOY': None, 'RC_RESERVE_RECE_YOY': None, 'REINSURE_PAYABLE_YOY': None, 'REINSURE_RECE_YOY': None, 'SELL_REPO_FINASSET_YOY': None, 'SETTLE_EXCESS_RESERVE_YOY': None, 'SHARE_CAPITAL_YOY': -0.486881843, 'SHORT_BOND_PAYABLE_YOY': None, 'SHORT_FIN_PAYABLE_YOY': None, 'SHORT_LOAN_YOY': None, 'SPECIAL_PAYABLE_YOY': None, 'SPECIAL_RESERVE_YOY': None, 'STAFF_SALARY_PAYABLE_YOY': -15.3064536414, 'SUBSIDY_RECE_YOY': None, 'SURPLUS_RESERVE_YOY': 1.5414158065, 'TAX_PAYABLE_YOY': 10.0669252714, 'TOTAL_ASSETS_YOY': 4.4519222151, 'TOTAL_CURRENT_ASSETS_YOY': 5.0897714321, 'TOTAL_CURRENT_LIAB_YOY': -3.2063029957, 'TOTAL_EQUITY_YOY': 5.5386954601, 'TOTAL_LIAB_EQUITY_YOY': 4.4519222151, 'TOTAL_LIABILITIES_YOY': -2.9459187918, 'TOTAL_NONCURRENT_ASSETS_YOY': 1.0529514516, 'TOTAL_NONCURRENT_LIAB_YOY': 34.4673147795, 'TOTAL_OTHER_PAYABLE_YOY': 28.1542882176, 'TOTAL_OTHER_RECE_YOY': -25.2454621268, 'TOTAL_PARENT_EQUITY_YOY': 5.4984160398, 'TRADE_FINASSET_NOTFVTPL_YOY': None, 'TRADE_FINASSET_YOY': None, 'TRADE_FINLIAB_NOTFVTPL_YOY': None, 'TRADE_FINLIAB_YOY': None, 'TREASURY_SHARES_YOY': None, 'UNASSIGN_RPOFIT_YOY': 4.1535283684, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'USERIGHT_ASSET_YOY': 3.0111322743, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'LISTING_STATE': '0', 'CASH_DEPOSIT_PBC': None, 'DEPOSIT_INTERBANK': None, 'PRECIOUS_METAL': None, 'INVEST_RECE': None, 'INVEST_SUBSIDIARY': None, 'INVEST_JOINT': None, 'PEND_MORTGAGE_ASSET': None, 'MORTGAGE_ASSET_IMPAIRMENT': None, 'NET_PENDMORTGAGE_ASSET': None, 'OTHER_ASSET': None, 'IOFI_DEPOSIT': None, 'ACCEPT_DEPOSIT': None, 'OUTWARD_REMIT': None, 'CD_NOTE_PAYABLE': None, 'DEPOSIT_CERTIFICATE': None, 'SUBBOND_PAYABLE': None, 'OTHER_LIAB': None, 'INVEST_REVALUE_RESERVE': None, 'HEDGE_RESERVE': None, 'ADVICE_ASSIGN_DIVIDEND': None, 'AGENT_BUSINESS_ASSET': None, 'AGENT_BUSINESS_LIAB': None, 'CASH_DEPOSIT_PBC_YOY': None, 'DEPOSIT_INTERBANK_YOY': None, 'PRECIOUS_METAL_YOY': None, 'INVEST_RECE_YOY': None, 'INVEST_SUBSIDIARY_YOY': None, 'INVEST_JOINT_YOY': None, 'PEND_MORTGAGE_ASSET_YOY': None, 'MORTGAGE_ASSET_IMPAIRMENT_YOY': None, 'NET_PENDMORTGAGE_ASSET_YOY': None, 'OTHER_ASSET_YOY': None, 'IOFI_DEPOSIT_YOY': None, 'ACCEPT_DEPOSIT_YOY': None, 'OUTWARD_REMIT_YOY': None, 'CD_NOTE_PAYABLE_YOY': None, 'DEPOSIT_CERTIFICATE_YOY': None, 'SUBBOND_PAYABLE_YOY': None, 'OTHER_LIAB_YOY': None, 'INVEST_REVALUE_RESERVE_YOY': None, 'HEDGE_RESERVE_YOY': None, 'ADVICE_ASSIGN_DIVIDEND_YOY': None, 'AGENT_BUSINESS_ASSET_YOY': None, 'AGENT_BUSINESS_LIAB_YOY': None, 'CUSTOMER_DEPOSIT': None, 'CUSTOMER_CREDIT_DEPOSIT': None, 'CUSTOMER_EXCESS_RESERVE': None, 'CREDIT_EXCESS_RESERVE': None, 'FIN_SECURITY': None, 'RECEIVABLES': None, 'REFUND_DEPOSIT_PAY': None, 'TRADE_SEAT_FEE': None, 'PLEDGE_LOAN': None, 'CREDIT_AGENT_SECURITY': None, 'TRADE_RISK_RESERVE': None, 'CUSTOMER_DEPOSIT_YOY': None, 'CUSTOMER_CREDIT_DEPOSIT_YOY': None, 'CUSTOMER_EXCESS_RESERVE_YOY': None, 'CREDIT_EXCESS_RESERVE_YOY': None, 'FIN_SECURITY_YOY': None, 'RECEIVABLES_YOY': None, 'REFUND_DEPOSIT_PAY_YOY': None, 'TRADE_SEAT_FEE_YOY': None, 'PLEDGE_LOAN_YOY': None, 'CREDIT_AGENT_SECURITY_YOY': None, 'TRADE_RISK_RESERVE_YOY': None, 'ADVANCE_PREMIUM': None, 'ADVANCE_RECE': None, 'COMPENSATE_PAYABLE': None, 'CREDITOR_PLAN_INVEST': None, 'HD_RESERVE': None, 'IND_ACC_ASSET': None, 'IND_ACC_LIAB': None, 'INSURED_DEPOSIT_INVEST': None, 'INSURED_PLEDGE_LOAN': None, 'LD_RESERVE': None, 'POLICY_BONUS_PAYABLE': None, 'REFUND_CAPITAL_DEPOSIT': None, 'REFUND_DEPOSIT_RECE': None, 'RHD_RESERVE_RECE': None, 'RLD_RESERVE_RECE': None, 'RUC_RESERVE_RECE': None, 'RUD_RESERVE_RECE': None, 'TIME_DEPOSIT': None, 'UC_RESERVE': None, 'UD_RESERVE': None, 'ADVANCE_PREMIUM_YOY': None, 'ADVANCE_RECE_YOY': None, 'COMPENSATE_PAYABLE_YOY': None, 'CREDITOR_PLAN_INVEST_YOY': None, 'HD_RESERVE_YOY': None, 'IND_ACC_ASSET_YOY': None, 'IND_ACC_LIAB_YOY': None, 'INSURED_DEPOSIT_INVEST_YOY': None, 'INSURED_PLEDGE_LOAN_YOY': None, 'LD_RESERVE_YOY': None, 'POLICY_BONUS_PAYABLE_YOY': None, 'REFUND_CAPITAL_DEPOSIT_YOY': None, 'REFUND_DEPOSIT_RECE_YOY': None, 'RHD_RESERVE_RECE_YOY': None, 'RLD_RESERVE_RECE_YOY': None, 'RUC_RESERVE_RECE_YOY': None, 'RUD_RESERVE_RECE_YOY': None, 'SUBROGATION_RECE': None, 'SUBROGATION_RECE_YOY': None, 'TIME_DEPOSIT_YOY': None, 'UC_RESERVE_YOY': None, 'UD_RESERVE_YOY': None, 'OSOOPINION_TYPE': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-06-30', 'REPORT_TYPE': '中报', 'REPORT_DATE_NAME': '2026中报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-08-15', 'UPDATE_DATE': '2026-08-15', 'CURRENCY': 'CNY', 'ACCEPT_DEPOSIT_INTERBANK': 25426316668.17, 'ACCOUNTS_PAYABLE': 3509015535.31, 'ACCOUNTS_RECE': 570895.04, 'ACCRUED_EXPENSE': None, 'ADVANCE_RECEIVABLES': None, 'AGENT_TRADE_SECURITY': None, 'AGENT_UNDERWRITE_SECURITY': None, 'AMORTIZE_COST_FINASSET': None, 'AMORTIZE_COST_FINLIAB': None, 'AMORTIZE_COST_NCFINASSET': None, 'AMORTIZE_COST_NCFINLIAB': None, 'APPOINT_FVTPL_FINASSET': None, 'APPOINT_FVTPL_FINLIAB': None, 'ASSET_BALANCE': 0.0, 'ASSET_OTHER': None, 'ASSIGN_CASH_DIVIDEND': None, 'AVAILABLE_SALE_FINASSET': None, 'BOND_PAYABLE': None, 'BORROW_FUND': None, 'BUY_RESALE_FINASSET': 406491272.08, 'CAPITAL_RESERVE': 1577095.18, 'CIP': 2481191369.98, 'CONSUMPTIVE_BIOLOGICAL_ASSET': None, 'CONTRACT_ASSET': None, 'CONTRACT_LIAB': 3177561597.07, 'CONVERT_DIFF': None, 'CREDITOR_INVEST': 1106707304.24, 'CURRENT_ASSET_BALANCE': 0.0, 'CURRENT_ASSET_OTHER': None, 'CURRENT_LIAB_BALANCE': 0.0, 'CURRENT_LIAB_OTHER': None, 'DEFER_INCOME': 51479378.82, 'DEFER_INCOME_1YEAR': None, 'DEFER_TAX_ASSET': 6436890174.31, 'DEFER_TAX_LIAB': 71049838.47, 'DERIVE_FINASSET': None, 'DERIVE_FINLIAB': None, 'DEVELOP_EXPENSE': 137537251.51, 'DIV_HOLDSALE_ASSET': None, 'DIV_HOLDSALE_LIAB': None, 'DIVIDEND_PAYABLE': None, 'DIVIDEND_RECE': None, 'EQUITY_BALANCE': 0.0, 'EQUITY_OTHER': None, 'EXPORT_REFUND_RECE': None, 'FEE_COMMISSION_PAYABLE': None, 'FIN_FUND': None, 'FINANCE_RECE': 2475749125.89, 'FIXED_ASSET': 22220890242.73, 'FIXED_ASSET_DISPOSAL': None, 'FVTOCI_FINASSET': None, 'FVTOCI_NCFINASSET': None, 'FVTPL_FINASSET': None, 'FVTPL_FINLIAB': None, 'GENERAL_RISK_RESERVE': 1061529724.0, 'GOODWILL': None, 'HOLD_MATURITY_INVEST': None, 'HOLDSALE_ASSET': None, 'HOLDSALE_LIAB': None, 'INSURANCE_CONTRACT_RESERVE': None, 'INTANGIBLE_ASSET': 8578743700.95, 'INTEREST_PAYABLE': None, 'INTEREST_RECE': None, 'INTERNAL_PAYABLE': None, 'INTERNAL_RECE': None, 'INVENTORY': 61317208371.3, 'INVEST_REALESTATE': 2716218.3, 'LEASE_LIAB': 186829502.34, 'LEND_FUND': 141084158124.01, 'LIAB_BALANCE': 0.0, 'LIAB_EQUITY_BALANCE': None, 'LIAB_EQUITY_OTHER': None, 'LIAB_OTHER': None, 'LOAN_ADVANCE': 416287173.92, 'LOAN_PBC': None, 'LONG_EQUITY_INVEST': 147198786.54, 'LONG_LOAN': None, 'LONG_PAYABLE': None, 'LONG_PREPAID_EXPENSE': 127852143.45, 'LONG_RECE': None, 'LONG_STAFFSALARY_PAYABLE': None, 'MINORITY_EQUITY': 10842757754.86, 'MONETARYFUNDS': 53518798979.08, 'NONCURRENT_ASSET_1YEAR': 1798106445.56, 'NONCURRENT_ASSET_BALANCE': 0.0, 'NONCURRENT_ASSET_OTHER': None, 'NONCURRENT_LIAB_1YEAR': 56855365.72, 'NONCURRENT_LIAB_BALANCE': 0.0, 'NONCURRENT_LIAB_OTHER': None, 'NOTE_ACCOUNTS_PAYABLE': 3509015535.31, 'NOTE_ACCOUNTS_RECE': 570895.04, 'NOTE_PAYABLE': None, 'NOTE_RECE': None, 'OIL_GAS_ASSET': None, 'OTHER_COMPRE_INCOME': 5759574.41, 'OTHER_CREDITOR_INVEST': 2414885261.51, 'OTHER_CURRENT_ASSET': 60066044.49, 'OTHER_CURRENT_LIAB': 384394900.26, 'OTHER_EQUITY_INVEST': None, 'OTHER_EQUITY_OTHER': None, 'OTHER_EQUITY_TOOL': None, 'OTHER_NONCURRENT_ASSET': 115827807.77, 'OTHER_NONCURRENT_FINASSET': 3917510576.37, 'OTHER_NONCURRENT_LIAB': None, 'OTHER_PAYABLE': None, 'OTHER_RECE': None, 'PARENT_EQUITY_BALANCE': 0.0, 'PARENT_EQUITY_OTHER': None, 'PERPETUAL_BOND': None, 'PERPETUAL_BOND_PAYBALE': None, 'PREDICT_CURRENT_LIAB': None, 'PREDICT_LIAB': None, 'PREFERRED_SHARES': None, 'PREFERRED_SHARES_PAYBALE': None, 'PREMIUM_RECE': None, 'PREPAYMENT': 16190168.54, 'PRODUCTIVE_BIOLOGY_ASSET': None, 'PROJECT_MATERIAL': None, 'RC_RESERVE_RECE': None, 'REINSURE_PAYABLE': None, 'REINSURE_RECE': None, 'SELL_REPO_FINASSET': None, 'SETTLE_EXCESS_RESERVE': None, 'SHARE_CAPITAL': 1250081601.0, 'SHORT_BOND_PAYABLE': None, 'SHORT_FIN_PAYABLE': None, 'SHORT_LOAN': None, 'SPECIAL_PAYABLE': None, 'SPECIAL_RESERVE': None, 'STAFF_SALARY_PAYABLE': 375947883.69, 'SUBSIDY_RECE': None, 'SURPLUS_RESERVE': 49251429608.71, 'TAX_PAYABLE': 6923321600.48, 'TOTAL_ASSETS': 309050784569.31, 'TOTAL_CURRENT_ASSETS': 260724668103.4, 'TOTAL_CURRENT_LIAB': 46645073675.32, 'TOTAL_EQUITY': 262096352174.36, 'TOTAL_LIAB_EQUITY': 309050784569.31, 'TOTAL_LIABILITIES': 46954432394.95, 'TOTAL_NONCURRENT_ASSETS': 48326116465.91, 'TOTAL_NONCURRENT_LIAB': 309358719.63, 'TOTAL_OTHER_PAYABLE': 6791660124.62, 'TOTAL_OTHER_RECE': 47328677.41, 'TOTAL_PARENT_EQUITY': 251253594419.5, 'TRADE_FINASSET': None, 'TRADE_FINASSET_NOTFVTPL': None, 'TRADE_FINLIAB': None, 'TRADE_FINLIAB_NOTFVTPL': None, 'TREASURY_SHARES': None, 'UNASSIGN_RPOFIT': 199683216816.2, 'UNCONFIRM_INVEST_LOSS': None, 'USERIGHT_ASSET': 221878454.33, 'ACCEPT_DEPOSIT_INTERBANK_YOY': 23.2253171851, 'ACCOUNTS_PAYABLE_YOY': 18.8637962875, 'ACCOUNTS_RECE_YOY': -98.4961107591, 'ACCRUED_EXPENSE_YOY': None, 'ADVANCE_RECEIVABLES_YOY': None, 'AGENT_TRADE_SECURITY_YOY': None, 'AGENT_UNDERWRITE_SECURITY_YOY': None, 'AMORTIZE_COST_FINASSET_YOY': None, 'AMORTIZE_COST_FINLIAB_YOY': None, 'AMORTIZE_COST_NCFINASSET_YOY': None, 'AMORTIZE_COST_NCFINLIAB_YOY': None, 'APPOINT_FVTPL_FINASSET_YOY': None, 'APPOINT_FVTPL_FINLIAB_YOY': None, 'ASSET_BALANCE_YOY': None, 'ASSET_OTHER_YOY': None, 'ASSIGN_CASH_DIVIDEND_YOY': None, 'AVAILABLE_SALE_FINASSET_YOY': None, 'BOND_PAYABLE_YOY': None, 'BORROW_FUND_YOY': None, 'BUY_RESALE_FINASSET_YOY': -95.3775947891, 'CAPITAL_RESERVE_YOY': -99.8852992003, 'CIP_YOY': -10.1738496186, 'CONSUMPTIVE_BIOLOGICAL_ASSET_YOY': None, 'CONTRACT_ASSET_YOY': None, 'CONTRACT_LIAB_YOY': -42.2984951041, 'CONVERT_DIFF_YOY': None, 'CREDITOR_INVEST_YOY': 10.2424731971, 'CURRENT_ASSET_BALANCE_YOY': None, 'CURRENT_ASSET_OTHER_YOY': None, 'CURRENT_LIAB_BALANCE_YOY': None, 'CURRENT_LIAB_OTHER_YOY': None, 'DEFER_INCOME_1YEAR_YOY': None, 'DEFER_INCOME_YOY': None, 'DEFER_TAX_ASSET_YOY': 13.8536238793, 'DEFER_TAX_LIAB_YOY': 7.3994832721, 'DERIVE_FINASSET_YOY': None, 'DERIVE_FINLIAB_YOY': None, 'DEVELOP_EXPENSE_YOY': -3.9418525769, 'DIV_HOLDSALE_ASSET_YOY': None, 'DIV_HOLDSALE_LIAB_YOY': None, 'DIVIDEND_PAYABLE_YOY': None, 'DIVIDEND_RECE_YOY': None, 'EQUITY_BALANCE_YOY': None, 'EQUITY_OTHER_YOY': None, 'EXPORT_REFUND_RECE_YOY': None, 'FEE_COMMISSION_PAYABLE_YOY': None, 'FIN_FUND_YOY': None, 'FINANCE_RECE_YOY': None, 'FIXED_ASSET_DISPOSAL_YOY': None, 'FIXED_ASSET_YOY': 2.1258732597, 'FVTOCI_FINASSET_YOY': None, 'FVTOCI_NCFINASSET_YOY': None, 'FVTPL_FINASSET_YOY': None, 'FVTPL_FINLIAB_YOY': None, 'GENERAL_RISK_RESERVE_YOY': 0.0, 'GOODWILL_YOY': None, 'HOLD_MATURITY_INVEST_YOY': None, 'HOLDSALE_ASSET_YOY': None, 'HOLDSALE_LIAB_YOY': None, 'INSURANCE_CONTRACT_RESERVE_YOY': None, 'INTANGIBLE_ASSET_YOY': -1.5820801741, 'INTEREST_PAYABLE_YOY': None, 'INTEREST_RECE_YOY': None, 'INTERNAL_PAYABLE_YOY': None, 'INTERNAL_RECE_YOY': None, 'INVENTORY_YOY': 11.5431626138, 'INVEST_REALESTATE_YOY': -62.3881113047, 'LEASE_LIAB_YOY': -12.3667030446, 'LEND_FUND_YOY': 11.6606520906, 'LIAB_BALANCE_YOY': None, 'LIAB_EQUITY_BALANCE_YOY': None, 'LIAB_EQUITY_OTHER_YOY': None, 'LIAB_OTHER_YOY': None, 'LOAN_ADVANCE_YOY': -80.4913218193, 'LOAN_PBC_YOY': None, 'LONG_EQUITY_INVEST_YOY': None, 'LONG_LOAN_YOY': None, 'LONG_PAYABLE_YOY': None, 'LONG_PREPAID_EXPENSE_YOY': -9.6950969233, 'LONG_RECE_YOY': None, 'LONG_STAFFSALARY_PAYABLE_YOY': None, 'MINORITY_EQUITY_YOY': 3.3721632264, 'MONETARYFUNDS_YOY': 3.6284685648, 'NONCURRENT_ASSET_1YEAR_YOY': 150.4015197804, 'NONCURRENT_ASSET_BALANCE_YOY': None, 'NONCURRENT_ASSET_OTHER_YOY': None, 'NONCURRENT_LIAB_1YEAR_YOY': 2.5607406099, 'NONCURRENT_LIAB_BALANCE_YOY': None, 'NONCURRENT_LIAB_OTHER_YOY': None, 'NOTE_ACCOUNTS_PAYABLE_YOY': 18.8637962875, 'NOTE_ACCOUNTS_RECE_YOY': -99.9799948643, 'NOTE_PAYABLE_YOY': None, 'NOTE_RECE_YOY': None, 'OIL_GAS_ASSET_YOY': None, 'OTHER_COMPRE_INCOME_YOY': 639.6651080583, 'OTHER_CREDITOR_INVEST_YOY': None, 'OTHER_CURRENT_ASSET_YOY': -18.5569318398, 'OTHER_CURRENT_LIAB_YOY': -45.5333172899, 'OTHER_EQUITY_INVEST_YOY': None, 'OTHER_EQUITY_OTHER_YOY': None, 'OTHER_EQUITY_TOOL_YOY': None, 'OTHER_NONCURRENT_ASSET_YOY': -38.191916536, 'OTHER_NONCURRENT_FINASSET_YOY': -2.8090749293, 'OTHER_NONCURRENT_LIAB_YOY': None, 'OTHER_PAYABLE_YOY': None, 'OTHER_RECE_YOY': None, 'PARENT_EQUITY_BALANCE_YOY': None, 'PARENT_EQUITY_OTHER_YOY': None, 'PERPETUAL_BOND_PAYBALE_YOY': None, 'PERPETUAL_BOND_YOY': None, 'PREDICT_CURRENT_LIAB_YOY': None, 'PREDICT_LIAB_YOY': None, 'PREFERRED_SHARES_PAYBALE_YOY': None, 'PREFERRED_SHARES_YOY': None, 'PREMIUM_RECE_YOY': None, 'PREPAYMENT_YOY': -24.7132304369, 'PRODUCTIVE_BIOLOGY_ASSET_YOY': None, 'PROJECT_MATERIAL_YOY': None, 'RC_RESERVE_RECE_YOY': None, 'REINSURE_PAYABLE_YOY': None, 'REINSURE_RECE_YOY': None, 'SELL_REPO_FINASSET_YOY': None, 'SETTLE_EXCESS_RESERVE_YOY': None, 'SHARE_CAPITAL_YOY': -0.486881843, 'SHORT_BOND_PAYABLE_YOY': None, 'SHORT_FIN_PAYABLE_YOY': None, 'SHORT_LOAN_YOY': None, 'SPECIAL_PAYABLE_YOY': None, 'SPECIAL_RESERVE_YOY': None, 'STAFF_SALARY_PAYABLE_YOY': -11.8904206947, 'SUBSIDY_RECE_YOY': None, 'SURPLUS_RESERVE_YOY': 1.5414158065, 'TAX_PAYABLE_YOY': 11.0641629328, 'TOTAL_ASSETS_YOY': 5.7459530936, 'TOTAL_CURRENT_ASSETS_YOY': 6.2108403742, 'TOTAL_CURRENT_LIAB_YOY': 8.8748062242, 'TOTAL_EQUITY_YOY': 5.2022941026, 'TOTAL_LIAB_EQUITY_YOY': 5.7459530936, 'TOTAL_LIABILITIES_YOY': 8.8869058407, 'TOTAL_NONCURRENT_ASSETS_YOY': 3.3064219556, 'TOTAL_NONCURRENT_LIAB_YOY': 10.7425823867, 'TOTAL_OTHER_PAYABLE_YOY': 7.3213856687, 'TOTAL_OTHER_RECE_YOY': -5.2168548853, 'TOTAL_PARENT_EQUITY_YOY': 5.2827324543, 'TRADE_FINASSET_NOTFVTPL_YOY': None, 'TRADE_FINASSET_YOY': None, 'TRADE_FINLIAB_NOTFVTPL_YOY': None, 'TRADE_FINLIAB_YOY': None, 'TREASURY_SHARES_YOY': None, 'UNASSIGN_RPOFIT_YOY': 4.1909422661, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'USERIGHT_ASSET_YOY': -7.8122705353, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'LISTING_STATE': '0', 'CASH_DEPOSIT_PBC': None, 'DEPOSIT_INTERBANK': None, 'PRECIOUS_METAL': None, 'INVEST_RECE': None, 'INVEST_SUBSIDIARY': None, 'INVEST_JOINT': None, 'PEND_MORTGAGE_ASSET': None, 'MORTGAGE_ASSET_IMPAIRMENT': None, 'NET_PENDMORTGAGE_ASSET': None, 'OTHER_ASSET': None, 'IOFI_DEPOSIT': None, 'ACCEPT_DEPOSIT': None, 'OUTWARD_REMIT': None, 'CD_NOTE_PAYABLE': None, 'DEPOSIT_CERTIFICATE': None, 'SUBBOND_PAYABLE': None, 'OTHER_LIAB': None, 'INVEST_REVALUE_RESERVE': None, 'HEDGE_RESERVE': None, 'ADVICE_ASSIGN_DIVIDEND': None, 'AGENT_BUSINESS_ASSET': None, 'AGENT_BUSINESS_LIAB': None, 'CASH_DEPOSIT_PBC_YOY': None, 'DEPOSIT_INTERBANK_YOY': None, 'PRECIOUS_METAL_YOY': None, 'INVEST_RECE_YOY': None, 'INVEST_SUBSIDIARY_YOY': None, 'INVEST_JOINT_YOY': None, 'PEND_MORTGAGE_ASSET_YOY': None, 'MORTGAGE_ASSET_IMPAIRMENT_YOY': None, 'NET_PENDMORTGAGE_ASSET_YOY': None, 'OTHER_ASSET_YOY': None, 'IOFI_DEPOSIT_YOY': None, 'ACCEPT_DEPOSIT_YOY': None, 'OUTWARD_REMIT_YOY': None, 'CD_NOTE_PAYABLE_YOY': None, 'DEPOSIT_CERTIFICATE_YOY': None, 'SUBBOND_PAYABLE_YOY': None, 'OTHER_LIAB_YOY': None, 'INVEST_REVALUE_RESERVE_YOY': None, 'HEDGE_RESERVE_YOY': None, 'ADVICE_ASSIGN_DIVIDEND_YOY': None, 'AGENT_BUSINESS_ASSET_YOY': None, 'AGENT_BUSINESS_LIAB_YOY': None, 'CUSTOMER_DEPOSIT': None, 'CUSTOMER_CREDIT_DEPOSIT': None, 'CUSTOMER_EXCESS_RESERVE': None, 'CREDIT_EXCESS_RESERVE': None, 'FIN_SECURITY': None, 'RECEIVABLES': None, 'REFUND_DEPOSIT_PAY': None, 'TRADE_SEAT_FEE': None, 'PLEDGE_LOAN': None, 'CREDIT_AGENT_SECURITY': None, 'TRADE_RISK_RESERVE': None, 'CUSTOMER_DEPOSIT_YOY': None, 'CUSTOMER_CREDIT_DEPOSIT_YOY': None, 'CUSTOMER_EXCESS_RESERVE_YOY': None, 'CREDIT_EXCESS_RESERVE_YOY': None, 'FIN_SECURITY_YOY': None, 'RECEIVABLES_YOY': None, 'REFUND_DEPOSIT_PAY_YOY': None, 'TRADE_SEAT_FEE_YOY': None, 'PLEDGE_LOAN_YOY': None, 'CREDIT_AGENT_SECURITY_YOY': None, 'TRADE_RISK_RESERVE_YOY': None, 'ADVANCE_PREMIUM': None, 'ADVANCE_RECE': None, 'COMPENSATE_PAYABLE': None, 'CREDITOR_PLAN_INVEST': None, 'HD_RESERVE': None, 'IND_ACC_ASSET': None, 'IND_ACC_LIAB': None, 'INSURED_DEPOSIT_INVEST': None, 'INSURED_PLEDGE_LOAN': None, 'LD_RESERVE': None, 'POLICY_BONUS_PAYABLE': None, 'REFUND_CAPITAL_DEPOSIT': None, 'REFUND_DEPOSIT_RECE': None, 'RHD_RESERVE_RECE': None, 'RLD_RESERVE_RECE': None, 'RUC_RESERVE_RECE': None, 'RUD_RESERVE_RECE': None, 'TIME_DEPOSIT': None, 'UC_RESERVE': None, 'UD_RESERVE': None, 'ADVANCE_PREMIUM_YOY': None, 'ADVANCE_RECE_YOY': None, 'COMPENSATE_PAYABLE_YOY': None, 'CREDITOR_PLAN_INVEST_YOY': None, 'HD_RESERVE_YOY': None, 'IND_ACC_ASSET_YOY': None, 'IND_ACC_LIAB_YOY': None, 'INSURED_DEPOSIT_INVEST_YOY': None, 'INSURED_PLEDGE_LOAN_YOY': None, 'LD_RESERVE_YOY': None, 'POLICY_BONUS_PAYABLE_YOY': None, 'REFUND_CAPITAL_DEPOSIT_YOY': None, 'REFUND_DEPOSIT_RECE_YOY': None, 'RHD_RESERVE_RECE_YOY': None, 'RLD_RESERVE_RECE_YOY': None, 'RUC_RESERVE_RECE_YOY': None, 'RUD_RESERVE_RECE_YOY': None, 'SUBROGATION_RECE': None, 'SUBROGATION_RECE_YOY': None, 'TIME_DEPOSIT_YOY': None, 'UC_RESERVE_YOY': None, 'UD_RESERVE_YOY': None, 'OSOOPINION_TYPE': None}

完整资产负债表（yearly）
total: 6
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2025-12-31', 'REPORT_TYPE': '年报', 'REPORT_DATE_NAME': '2025年报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-04-17', 'UPDATE_DATE': '2026-10-31', 'CURRENCY': 'CNY', 'ACCEPT_DEPOSIT_INTERBANK': 18038383776.3, 'ACCOUNTS_PAYABLE': 4007309049.87, 'ACCOUNTS_RECE': 2609048.49, 'ACCRUED_EXPENSE': None, 'ADVANCE_RECEIVABLES': None, 'AGENT_TRADE_SECURITY': None, 'AGENT_UNDERWRITE_SECURITY': None, 'AMORTIZE_COST_FINASSET': None, 'AMORTIZE_COST_FINLIAB': None, 'AMORTIZE_COST_NCFINASSET': None, 'AMORTIZE_COST_NCFINLIAB': None, 'APPOINT_FVTPL_FINASSET': None, 'APPOINT_FVTPL_FINLIAB': None, 'ASSET_BALANCE': 0.0, 'ASSET_OTHER': None, 'ASSIGN_CASH_DIVIDEND': None, 'AVAILABLE_SALE_FINASSET': None, 'BOND_PAYABLE': None, 'BORROW_FUND': None, 'BUY_RESALE_FINASSET': 8879708146.97, 'CAPITAL_RESERVE': 1577095.18, 'CIP': 2471886030.58, 'CONSUMPTIVE_BIOLOGICAL_ASSET': None, 'CONTRACT_ASSET': None, 'CONTRACT_LIAB': 8006739780.94, 'CONVERT_DIFF': None, 'CREDITOR_INVEST': 1113032405.66, 'CURRENT_ASSET_BALANCE': 0.0, 'CURRENT_ASSET_OTHER': None, 'CURRENT_LIAB_BALANCE': 0.0, 'CURRENT_LIAB_OTHER': None, 'DEFER_INCOME': None, 'DEFER_INCOME_1YEAR': None, 'DEFER_TAX_ASSET': 6602469151.22, 'DEFER_TAX_LIAB': 75608351.79, 'DERIVE_FINASSET': None, 'DERIVE_FINLIAB': None, 'DEVELOP_EXPENSE': 117009982.85, 'DIV_HOLDSALE_ASSET': None, 'DIV_HOLDSALE_LIAB': None, 'DIVIDEND_PAYABLE': None, 'DIVIDEND_RECE': None, 'EQUITY_BALANCE': 0.0, 'EQUITY_OTHER': None, 'EXPORT_REFUND_RECE': None, 'FEE_COMMISSION_PAYABLE': None, 'FIN_FUND': None, 'FINANCE_RECE': 4457064160.16, 'FIXED_ASSET': 22488122304.35, 'FIXED_ASSET_DISPOSAL': None, 'FVTOCI_FINASSET': None, 'FVTOCI_NCFINASSET': None, 'FVTPL_FINASSET': None, 'FVTPL_FINLIAB': None, 'GENERAL_RISK_RESERVE': 1061529724.0, 'GOODWILL': None, 'HOLD_MATURITY_INVEST': None, 'HOLDSALE_ASSET': None, 'HOLDSALE_LIAB': None, 'INSURANCE_CONTRACT_RESERVE': None, 'INTANGIBLE_ASSET': 8685618688.56, 'INTEREST_PAYABLE': None, 'INTEREST_RECE': None, 'INTERNAL_PAYABLE': None, 'INTERNAL_RECE': None, 'INVENTORY': 61427421796.18, 'INVEST_REALESTATE': 3108042.56, 'LEASE_LIAB': 189504942.77, 'LEND_FUND': 99096188059.75, 'LIAB_BALANCE': 0.0, 'LIAB_EQUITY_BALANCE': None, 'LIAB_EQUITY_OTHER': None, 'LIAB_OTHER': None, 'LOAN_ADVANCE': 1553536744.78, 'LOAN_PBC': None, 'LONG_EQUITY_INVEST': 147181873.67, 'LONG_LOAN': None, 'LONG_PAYABLE': None, 'LONG_PREPAID_EXPENSE': 135324580.08, 'LONG_RECE': None, 'LONG_STAFFSALARY_PAYABLE': None, 'MINORITY_EQUITY': 9321442876.89, 'MONETARYFUNDS': 51690610946.5, 'NONCURRENT_ASSET_1YEAR': 26871114612.71, 'NONCURRENT_ASSET_BALANCE': 0.0, 'NONCURRENT_ASSET_OTHER': None, 'NONCURRENT_LIAB_1YEAR': 44206237.05, 'NONCURRENT_LIAB_BALANCE': 0.0, 'NONCURRENT_LIAB_OTHER': None, 'NOTE_ACCOUNTS_PAYABLE': 4007309049.87, 'NOTE_ACCOUNTS_RECE': 2609048.49, 'NOTE_PAYABLE': None, 'NOTE_RECE': None, 'OIL_GAS_ASSET': None, 'OTHER_COMPRE_INCOME': -5778843.62, 'OTHER_CREDITOR_INVEST': 3496539016.41, 'OTHER_CURRENT_ASSET': 51027010.56, 'OTHER_CURRENT_LIAB': 994959710.24, 'OTHER_EQUITY_INVEST': None, 'OTHER_EQUITY_OTHER': None, 'OTHER_EQUITY_TOOL': None, 'OTHER_NONCURRENT_ASSET': 175472981.42, 'OTHER_NONCURRENT_FINASSET': 4105141593.22, 'OTHER_NONCURRENT_LIAB': None, 'OTHER_PAYABLE': None, 'OTHER_RECE': None, 'PARENT_EQUITY_BALANCE': 0.0, 'PARENT_EQUITY_OTHER': None, 'PERPETUAL_BOND': None, 'PERPETUAL_BOND_PAYBALE': None, 'PREDICT_CURRENT_LIAB': None, 'PREDICT_LIAB': None, 'PREFERRED_SHARES': None, 'PREFERRED_SHARES_PAYBALE': None, 'PREMIUM_RECE': None, 'PREPAYMENT': 6637314.31, 'PRODUCTIVE_BIOLOGY_ASSET': None, 'PROJECT_MATERIAL': None, 'RC_RESERVE_RECE': None, 'REINSURE_PAYABLE': None, 'REINSURE_RECE': None, 'SELL_REPO_FINASSET': None, 'SETTLE_EXCESS_RESERVE': None, 'SHARE_CAPITAL': 1252270215.0, 'SHORT_BOND_PAYABLE': None, 'SHORT_FIN_PAYABLE': None, 'SHORT_LOAN': None, 'SPECIAL_PAYABLE': None, 'SPECIAL_RESERVE': None, 'STAFF_SALARY_PAYABLE': 5523447166.5, 'SUBSIDY_RECE': None, 'SURPLUS_RESERVE': 50543176610.94, 'TAX_PAYABLE': 7697169830.69, 'TOTAL_ASSETS': 303834844021.44, 'TOTAL_CURRENT_ASSETS': 252518662398.57, 'TOTAL_CURRENT_LIAB': 49610476817.81, 'TOTAL_EQUITY': 253959253909.07, 'TOTAL_LIAB_EQUITY': 303834844021.44, 'TOTAL_LIABILITIES': 49875590112.37, 'TOTAL_NONCURRENT_ASSETS': 51316181622.87, 'TOTAL_NONCURRENT_LIAB': 265113294.56, 'TOTAL_OTHER_PAYABLE': 5298261266.22, 'TOTAL_OTHER_RECE': 36281302.94, 'TOTAL_PARENT_EQUITY': 244637811032.18, 'TRADE_FINASSET': None, 'TRADE_FINASSET_NOTFVTPL': None, 'TRADE_FINLIAB': None, 'TRADE_FINLIAB_NOTFVTPL': None, 'TREASURY_SHARES': 120112601.53, 'UNASSIGN_RPOFIT': 191905148832.21, 'UNCONFIRM_INVEST_LOSS': None, 'USERIGHT_ASSET': 221738227.51, 'ACCEPT_DEPOSIT_INTERBANK_YOY': -21.9214214306, 'ACCOUNTS_PAYABLE_YOY': 14.0069453614, 'ACCOUNTS_RECE_YOY': -86.2494888485, 'ACCRUED_EXPENSE_YOY': None, 'ADVANCE_RECEIVABLES_YOY': None, 'AGENT_TRADE_SECURITY_YOY': None, 'AGENT_UNDERWRITE_SECURITY_YOY': None, 'AMORTIZE_COST_FINASSET_YOY': None, 'AMORTIZE_COST_FINLIAB_YOY': None, 'AMORTIZE_COST_NCFINASSET_YOY': None, 'AMORTIZE_COST_NCFINLIAB_YOY': None, 'APPOINT_FVTPL_FINASSET_YOY': None, 'APPOINT_FVTPL_FINLIAB_YOY': None, 'ASSET_BALANCE_YOY': None, 'ASSET_OTHER_YOY': None, 'ASSIGN_CASH_DIVIDEND_YOY': None, 'AVAILABLE_SALE_FINASSET_YOY': None, 'BOND_PAYABLE_YOY': None, 'BORROW_FUND_YOY': None, 'BUY_RESALE_FINASSET_YOY': 22.9823552872, 'CAPITAL_RESERVE_YOY': -99.8852992003, 'CIP_YOY': 14.9917707766, 'CONSUMPTIVE_BIOLOGICAL_ASSET_YOY': None, 'CONTRACT_ASSET_YOY': None, 'CONTRACT_LIAB_YOY': -16.5308418118, 'CONVERT_DIFF_YOY': None, 'CREDITOR_INVEST_YOY': -26.540972687, 'CURRENT_ASSET_BALANCE_YOY': None, 'CURRENT_ASSET_OTHER_YOY': None, 'CURRENT_LIAB_BALANCE_YOY': None, 'CURRENT_LIAB_OTHER_YOY': None, 'DEFER_INCOME_1YEAR_YOY': None, 'DEFER_INCOME_YOY': None, 'DEFER_TAX_ASSET_YOY': 19.6097995548, 'DEFER_TAX_LIAB_YOY': -26.8549987755, 'DERIVE_FINASSET_YOY': None, 'DERIVE_FINLIAB_YOY': None, 'DEVELOP_EXPENSE_YOY': 18.7642755941, 'DIV_HOLDSALE_ASSET_YOY': None, 'DIV_HOLDSALE_LIAB_YOY': None, 'DIVIDEND_PAYABLE_YOY': None, 'DIVIDEND_RECE_YOY': None, 'EQUITY_BALANCE_YOY': None, 'EQUITY_OTHER_YOY': None, 'EXPORT_REFUND_RECE_YOY': None, 'FEE_COMMISSION_PAYABLE_YOY': None, 'FIN_FUND_YOY': None, 'FINANCE_RECE_YOY': None, 'FIXED_ASSET_DISPOSAL_YOY': None, 'FIXED_ASSET_YOY': 2.8195462529, 'FVTOCI_FINASSET_YOY': None, 'FVTOCI_NCFINASSET_YOY': None, 'FVTPL_FINASSET_YOY': None, 'FVTPL_FINLIAB_YOY': None, 'GENERAL_RISK_RESERVE_YOY': 0.0, 'GOODWILL_YOY': None, 'HOLD_MATURITY_INVEST_YOY': None, 'HOLDSALE_ASSET_YOY': None, 'HOLDSALE_LIAB_YOY': None, 'INSURANCE_CONTRACT_RESERVE_YOY': None, 'INTANGIBLE_ASSET_YOY': -1.8596984701, 'INTEREST_PAYABLE_YOY': None, 'INTEREST_RECE_YOY': None, 'INTERNAL_PAYABLE_YOY': None, 'INTERNAL_RECE_YOY': None, 'INVENTORY_YOY': 13.0359006052, 'INVEST_REALESTATE_YOY': -59.239683253, 'LEASE_LIAB_YOY': -39.630114819, 'LEND_FUND_YOY': -22.0864085633, 'LIAB_BALANCE_YOY': None, 'LIAB_EQUITY_BALANCE_YOY': None, 'LIAB_EQUITY_OTHER_YOY': None, 'LIAB_OTHER_YOY': None, 'LOAN_ADVANCE_YOY': -34.7590220428, 'LOAN_PBC_YOY': None, 'LONG_EQUITY_INVEST_YOY': None, 'LONG_LOAN_YOY': None, 'LONG_PAYABLE_YOY': None, 'LONG_PREPAID_EXPENSE_YOY': -11.0326846429, 'LONG_RECE_YOY': None, 'LONG_STAFFSALARY_PAYABLE_YOY': None, 'MINORITY_EQUITY_YOY': 4.6726187807, 'MONETARYFUNDS_YOY': -12.8258815396, 'NONCURRENT_ASSET_1YEAR_YOY': 2118.9931108217, 'NONCURRENT_ASSET_BALANCE_YOY': None, 'NONCURRENT_ASSET_OTHER_YOY': None, 'NONCURRENT_LIAB_1YEAR_YOY': -60.5129094466, 'NONCURRENT_LIAB_BALANCE_YOY': None, 'NONCURRENT_LIAB_OTHER_YOY': None, 'NOTE_ACCOUNTS_PAYABLE_YOY': 14.0069453614, 'NOTE_ACCOUNTS_RECE_YOY': -99.8697678086, 'NOTE_PAYABLE_YOY': None, 'NOTE_RECE_YOY': None, 'OIL_GAS_ASSET_YOY': None, 'OTHER_COMPRE_INCOME_YOY': 41.7233493526, 'OTHER_CREDITOR_INVEST_YOY': None, 'OTHER_CURRENT_ASSET_YOY': -68.1432768117, 'OTHER_CURRENT_LIAB_YOY': -18.6256026947, 'OTHER_EQUITY_INVEST_YOY': None, 'OTHER_EQUITY_OTHER_YOY': None, 'OTHER_EQUITY_TOOL_YOY': None, 'OTHER_NONCURRENT_ASSET_YOY': -24.4939158812, 'OTHER_NONCURRENT_FINASSET_YOY': 1.8903696878, 'OTHER_NONCURRENT_LIAB_YOY': None, 'OTHER_PAYABLE_YOY': None, 'OTHER_RECE_YOY': None, 'PARENT_EQUITY_BALANCE_YOY': None, 'PARENT_EQUITY_OTHER_YOY': None, 'PERPETUAL_BOND_PAYBALE_YOY': None, 'PERPETUAL_BOND_YOY': None, 'PREDICT_CURRENT_LIAB_YOY': None, 'PREDICT_LIAB_YOY': None, 'PREFERRED_SHARES_PAYBALE_YOY': None, 'PREFERRED_SHARES_YOY': None, 'PREMIUM_RECE_YOY': None, 'PREPAYMENT_YOY': -75.3946018869, 'PRODUCTIVE_BIOLOGY_ASSET_YOY': None, 'PROJECT_MATERIAL_YOY': None, 'RC_RESERVE_RECE_YOY': None, 'REINSURE_PAYABLE_YOY': None, 'REINSURE_RECE_YOY': None, 'SELL_REPO_FINASSET_YOY': None, 'SETTLE_EXCESS_RESERVE_YOY': None, 'SHARE_CAPITAL_YOY': -0.3126565737, 'SHORT_BOND_PAYABLE_YOY': None, 'SHORT_FIN_PAYABLE_YOY': None, 'SHORT_LOAN_YOY': None, 'SPECIAL_PAYABLE_YOY': None, 'SPECIAL_RESERVE_YOY': None, 'STAFF_SALARY_PAYABLE_YOY': -5.1666388002, 'SUBSIDY_RECE_YOY': None, 'SURPLUS_RESERVE_YOY': 8.3785068078, 'TAX_PAYABLE_YOY': -0.2658401657, 'TOTAL_ASSETS_YOY': 1.6358430396, 'TOTAL_CURRENT_ASSETS_YOY': 0.3146221047, 'TOTAL_CURRENT_LIAB_YOY': -12.2186901893, 'TOTAL_EQUITY_YOY': 4.9369339539, 'TOTAL_LIAB_EQUITY_YOY': 1.6358430396, 'TOTAL_LIABILITIES_YOY': -12.396399031, 'TOTAL_NONCURRENT_ASSETS_YOY': 8.6794962978, 'TOTAL_NONCURRENT_LIAB_YOY': -36.4654445894, 'TOTAL_OTHER_PAYABLE_YOY': -2.4082754331, 'TOTAL_OTHER_RECE_YOY': 21.1166324681, 'TOTAL_PARENT_EQUITY_YOY': 4.947031567, 'TRADE_FINASSET_NOTFVTPL_YOY': None, 'TRADE_FINASSET_YOY': None, 'TRADE_FINLIAB_NOTFVTPL_YOY': None, 'TRADE_FINLIAB_YOY': None, 'TREASURY_SHARES_YOY': None, 'UNASSIGN_RPOFIT_YOY': 4.988162679, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'USERIGHT_ASSET_YOY': -45.995768619, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'LISTING_STATE': '0', 'CASH_DEPOSIT_PBC': None, 'DEPOSIT_INTERBANK': None, 'PRECIOUS_METAL': None, 'INVEST_RECE': None, 'INVEST_SUBSIDIARY': None, 'INVEST_JOINT': None, 'PEND_MORTGAGE_ASSET': None, 'MORTGAGE_ASSET_IMPAIRMENT': None, 'NET_PENDMORTGAGE_ASSET': None, 'OTHER_ASSET': None, 'IOFI_DEPOSIT': None, 'ACCEPT_DEPOSIT': None, 'OUTWARD_REMIT': None, 'CD_NOTE_PAYABLE': None, 'DEPOSIT_CERTIFICATE': None, 'SUBBOND_PAYABLE': None, 'OTHER_LIAB': None, 'INVEST_REVALUE_RESERVE': None, 'HEDGE_RESERVE': None, 'ADVICE_ASSIGN_DIVIDEND': None, 'AGENT_BUSINESS_ASSET': None, 'AGENT_BUSINESS_LIAB': None, 'CASH_DEPOSIT_PBC_YOY': None, 'DEPOSIT_INTERBANK_YOY': None, 'PRECIOUS_METAL_YOY': None, 'INVEST_RECE_YOY': None, 'INVEST_SUBSIDIARY_YOY': None, 'INVEST_JOINT_YOY': None, 'PEND_MORTGAGE_ASSET_YOY': None, 'MORTGAGE_ASSET_IMPAIRMENT_YOY': None, 'NET_PENDMORTGAGE_ASSET_YOY': None, 'OTHER_ASSET_YOY': None, 'IOFI_DEPOSIT_YOY': None, 'ACCEPT_DEPOSIT_YOY': None, 'OUTWARD_REMIT_YOY': None, 'CD_NOTE_PAYABLE_YOY': None, 'DEPOSIT_CERTIFICATE_YOY': None, 'SUBBOND_PAYABLE_YOY': None, 'OTHER_LIAB_YOY': None, 'INVEST_REVALUE_RESERVE_YOY': None, 'HEDGE_RESERVE_YOY': None, 'ADVICE_ASSIGN_DIVIDEND_YOY': None, 'AGENT_BUSINESS_ASSET_YOY': None, 'AGENT_BUSINESS_LIAB_YOY': None, 'CUSTOMER_DEPOSIT': None, 'CUSTOMER_CREDIT_DEPOSIT': None, 'CUSTOMER_EXCESS_RESERVE': None, 'CREDIT_EXCESS_RESERVE': None, 'FIN_SECURITY': None, 'RECEIVABLES': None, 'REFUND_DEPOSIT_PAY': None, 'TRADE_SEAT_FEE': None, 'PLEDGE_LOAN': None, 'CREDIT_AGENT_SECURITY': None, 'TRADE_RISK_RESERVE': None, 'CUSTOMER_DEPOSIT_YOY': None, 'CUSTOMER_CREDIT_DEPOSIT_YOY': None, 'CUSTOMER_EXCESS_RESERVE_YOY': None, 'CREDIT_EXCESS_RESERVE_YOY': None, 'FIN_SECURITY_YOY': None, 'RECEIVABLES_YOY': None, 'REFUND_DEPOSIT_PAY_YOY': None, 'TRADE_SEAT_FEE_YOY': None, 'PLEDGE_LOAN_YOY': None, 'CREDIT_AGENT_SECURITY_YOY': None, 'TRADE_RISK_RESERVE_YOY': None, 'ADVANCE_PREMIUM': None, 'ADVANCE_RECE': None, 'COMPENSATE_PAYABLE': None, 'CREDITOR_PLAN_INVEST': None, 'HD_RESERVE': None, 'IND_ACC_ASSET': None, 'IND_ACC_LIAB': None, 'INSURED_DEPOSIT_INVEST': None, 'INSURED_PLEDGE_LOAN': None, 'LD_RESERVE': None, 'POLICY_BONUS_PAYABLE': None, 'REFUND_CAPITAL_DEPOSIT': None, 'REFUND_DEPOSIT_RECE': None, 'RHD_RESERVE_RECE': None, 'RLD_RESERVE_RECE': None, 'RUC_RESERVE_RECE': None, 'RUD_RESERVE_RECE': None, 'TIME_DEPOSIT': None, 'UC_RESERVE': None, 'UD_RESERVE': None, 'ADVANCE_PREMIUM_YOY': None, 'ADVANCE_RECE_YOY': None, 'COMPENSATE_PAYABLE_YOY': None, 'CREDITOR_PLAN_INVEST_YOY': None, 'HD_RESERVE_YOY': None, 'IND_ACC_ASSET_YOY': None, 'IND_ACC_LIAB_YOY': None, 'INSURED_DEPOSIT_INVEST_YOY': None, 'INSURED_PLEDGE_LOAN_YOY': None, 'LD_RESERVE_YOY': None, 'POLICY_BONUS_PAYABLE_YOY': None, 'REFUND_CAPITAL_DEPOSIT_YOY': None, 'REFUND_DEPOSIT_RECE_YOY': None, 'RHD_RESERVE_RECE_YOY': None, 'RLD_RESERVE_RECE_YOY': None, 'RUC_RESERVE_RECE_YOY': None, 'RUD_RESERVE_RECE_YOY': None, 'SUBROGATION_RECE': None, 'SUBROGATION_RECE_YOY': None, 'TIME_DEPOSIT_YOY': None, 'UC_RESERVE_YOY': None, 'UD_RESERVE_YOY': None, 'OSOOPINION_TYPE': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2024-12-31', 'REPORT_TYPE': '年报', 'REPORT_DATE_NAME': '2024年报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2025-04-03', 'UPDATE_DATE': '2026-04-17', 'CURRENCY': 'CNY', 'ACCEPT_DEPOSIT_INTERBANK': 23102858820.97, 'ACCOUNTS_PAYABLE': 3514969230.31, 'ACCOUNTS_RECE': 18974192.75, 'ACCRUED_EXPENSE': None, 'ADVANCE_RECEIVABLES': None, 'AGENT_TRADE_SECURITY': None, 'AGENT_UNDERWRITE_SECURITY': None, 'AMORTIZE_COST_FINASSET': None, 'AMORTIZE_COST_FINLIAB': None, 'AMORTIZE_COST_NCFINASSET': None, 'AMORTIZE_COST_NCFINLIAB': None, 'APPOINT_FVTPL_FINASSET': None, 'APPOINT_FVTPL_FINLIAB': None, 'ASSET_BALANCE': 0.0, 'ASSET_OTHER': None, 'ASSIGN_CASH_DIVIDEND': None, 'AVAILABLE_SALE_FINASSET': None, 'BOND_PAYABLE': None, 'BORROW_FUND': None, 'BUY_RESALE_FINASSET': 7220310691.1, 'CAPITAL_RESERVE': 1374964415.72, 'CIP': 2149619937.05, 'CONSUMPTIVE_BIOLOGICAL_ASSET': None, 'CONTRACT_ASSET': None, 'CONTRACT_LIAB': 9592453014.66, 'CONVERT_DIFF': None, 'CREDITOR_INVEST': 1515174439.92, 'CURRENT_ASSET_BALANCE': 0.0, 'CURRENT_ASSET_OTHER': None, 'CURRENT_LIAB_BALANCE': 0.0, 'CURRENT_LIAB_OTHER': None, 'DEFER_INCOME': None, 'DEFER_INCOME_1YEAR': None, 'DEFER_TAX_ASSET': 5520006868.83, 'DEFER_TAX_LIAB': 103367763.38, 'DERIVE_FINASSET': None, 'DERIVE_FINLIAB': None, 'DEVELOP_EXPENSE': 98522878.42, 'DIV_HOLDSALE_ASSET': None, 'DIV_HOLDSALE_LIAB': None, 'DIVIDEND_PAYABLE': None, 'DIVIDEND_RECE': None, 'EQUITY_BALANCE': 0.0, 'EQUITY_OTHER': None, 'EXPORT_REFUND_RECE': None, 'FEE_COMMISSION_PAYABLE': None, 'FIN_FUND': None, 'FINANCE_RECE': None, 'FIXED_ASSET': 21871446747.14, 'FIXED_ASSET_DISPOSAL': None, 'FVTOCI_FINASSET': None, 'FVTOCI_NCFINASSET': None, 'FVTPL_FINASSET': None, 'FVTPL_FINLIAB': None, 'GENERAL_RISK_RESERVE': 1061529724.0, 'GOODWILL': None, 'HOLD_MATURITY_INVEST': None, 'HOLDSALE_ASSET': None, 'HOLDSALE_LIAB': None, 'INSURANCE_CONTRACT_RESERVE': None, 'INTANGIBLE_ASSET': 8850205831.0, 'INTEREST_PAYABLE': None, 'INTEREST_RECE': None, 'INTERNAL_PAYABLE': None, 'INTERNAL_RECE': None, 'INVENTORY': 54343285157.47, 'INVEST_REALESTATE': 7625167.83, 'LEASE_LIAB': 313906415.76, 'LEND_FUND': 127187293298.17, 'LIAB_BALANCE': 0.0, 'LIAB_EQUITY_BALANCE': None, 'LIAB_EQUITY_OTHER': None, 'LIAB_OTHER': None, 'LOAN_ADVANCE': 2381228475.45, 'LOAN_PBC': None, 'LONG_EQUITY_INVEST': None, 'LONG_LOAN': None, 'LONG_PAYABLE': None, 'LONG_PREPAID_EXPENSE': 152105949.85, 'LONG_RECE': None, 'LONG_STAFFSALARY_PAYABLE': None, 'MINORITY_EQUITY': 8905330721.13, 'MONETARYFUNDS': 59295822956.89, 'NONCURRENT_ASSET_1YEAR': 1210959803.42, 'NONCURRENT_ASSET_BALANCE': 0.0, 'NONCURRENT_ASSET_OTHER': None, 'NONCURRENT_LIAB_1YEAR': 111951112.2, 'NONCURRENT_LIAB_BALANCE': 0.0, 'NONCURRENT_LIAB_OTHER': None, 'NOTE_ACCOUNTS_PAYABLE': 3514969230.31, 'NOTE_ACCOUNTS_RECE': 2003382160.25, 'NOTE_PAYABLE': None, 'NOTE_RECE': 1984407967.5, 'OIL_GAS_ASSET': None, 'OTHER_COMPRE_INCOME': -9916224.69, 'OTHER_CREDITOR_INVEST': None, 'OTHER_CURRENT_ASSET': 160176582.69, 'OTHER_CURRENT_LIAB': 1222693799.51, 'OTHER_EQUITY_INVEST': None, 'OTHER_EQUITY_OTHER': None, 'OTHER_EQUITY_TOOL': None, 'OTHER_NONCURRENT_ASSET': 232395817.46, 'OTHER_NONCURRENT_FINASSET': 4028978995.56, 'OTHER_NONCURRENT_LIAB': None, 'OTHER_PAYABLE': None, 'OTHER_RECE': None, 'PARENT_EQUITY_BALANCE': 0.0, 'PARENT_EQUITY_OTHER': None, 'PERPETUAL_BOND': None, 'PERPETUAL_BOND_PAYBALE': None, 'PREDICT_CURRENT_LIAB': None, 'PREDICT_LIAB': None, 'PREFERRED_SHARES': None, 'PREFERRED_SHARES_PAYBALE': None, 'PREMIUM_RECE': None, 'PREPAYMENT': 26975033.2, 'PRODUCTIVE_BIOLOGY_ASSET': None, 'PROJECT_MATERIAL': None, 'RC_RESERVE_RECE': None, 'REINSURE_PAYABLE': None, 'REINSURE_RECE': None, 'SELL_REPO_FINASSET': None, 'SETTLE_EXCESS_RESERVE': None, 'SHARE_CAPITAL': 1256197800.0, 'SHORT_BOND_PAYABLE': None, 'SHORT_FIN_PAYABLE': None, 'SHORT_LOAN': None, 'SPECIAL_PAYABLE': None, 'SPECIAL_RESERVE': None, 'STAFF_SALARY_PAYABLE': 5824371399.07, 'SUBSIDY_RECE': None, 'SURPLUS_RESERVE': 46635793479.39, 'TAX_PAYABLE': 7717686541.38, 'TOTAL_ASSETS': 298944579918.7, 'TOTAL_CURRENT_ASSETS': 251726674636.66, 'TOTAL_CURRENT_LIAB': 56515990618.96, 'TOTAL_EQUITY': 242011315120.6, 'TOTAL_LIAB_EQUITY': 298944579918.7, 'TOTAL_LIABILITIES': 56933264798.1, 'TOTAL_NONCURRENT_ASSETS': 47217905282.04, 'TOTAL_NONCURRENT_LIAB': 417274179.14, 'TOTAL_OTHER_PAYABLE': 5429006700.86, 'TOTAL_OTHER_RECE': 29955673.47, 'TOTAL_PARENT_EQUITY': 233105984399.47, 'TRADE_FINASSET': None, 'TRADE_FINASSET_NOTFVTPL': 248513280.0, 'TRADE_FINLIAB': None, 'TRADE_FINLIAB_NOTFVTPL': None, 'TREASURY_SHARES': None, 'UNASSIGN_RPOFIT': 182787415205.05, 'UNCONFIRM_INVEST_LOSS': None, 'USERIGHT_ASSET': 410594173.53, 'ACCEPT_DEPOSIT_INTERBANK_YOY': 91.9720173824, 'ACCOUNTS_PAYABLE_YOY': 13.6393695659, 'ACCOUNTS_RECE_YOY': -68.5719381742, 'ACCRUED_EXPENSE_YOY': None, 'ADVANCE_RECEIVABLES_YOY': None, 'AGENT_TRADE_SECURITY_YOY': None, 'AGENT_UNDERWRITE_SECURITY_YOY': None, 'AMORTIZE_COST_FINASSET_YOY': None, 'AMORTIZE_COST_FINLIAB_YOY': None, 'AMORTIZE_COST_NCFINASSET_YOY': None, 'AMORTIZE_COST_NCFINLIAB_YOY': None, 'APPOINT_FVTPL_FINASSET_YOY': None, 'APPOINT_FVTPL_FINLIAB_YOY': None, 'ASSET_BALANCE_YOY': None, 'ASSET_OTHER_YOY': None, 'ASSIGN_CASH_DIVIDEND_YOY': None, 'AVAILABLE_SALE_FINASSET_YOY': None, 'BOND_PAYABLE_YOY': None, 'BORROW_FUND_YOY': None, 'BUY_RESALE_FINASSET_YOY': 106.0091281484, 'CAPITAL_RESERVE_YOY': 0.0, 'CIP_YOY': 0.5686754311, 'CONSUMPTIVE_BIOLOGICAL_ASSET_YOY': None, 'CONTRACT_ASSET_YOY': None, 'CONTRACT_LIAB_YOY': -32.09246182, 'CONVERT_DIFF_YOY': None, 'CREDITOR_INVEST_YOY': -71.5353400261, 'CURRENT_ASSET_BALANCE_YOY': None, 'CURRENT_ASSET_OTHER_YOY': None, 'CURRENT_LIAB_BALANCE_YOY': None, 'CURRENT_LIAB_OTHER_YOY': None, 'DEFER_INCOME_1YEAR_YOY': None, 'DEFER_INCOME_YOY': None, 'DEFER_TAX_ASSET_YOY': 18.8149079766, 'DEFER_TAX_LIAB_YOY': 30.9396424618, 'DERIVE_FINASSET_YOY': None, 'DERIVE_FINLIAB_YOY': None, 'DEVELOP_EXPENSE_YOY': -54.8092436805, 'DIV_HOLDSALE_ASSET_YOY': None, 'DIV_HOLDSALE_LIAB_YOY': None, 'DIVIDEND_PAYABLE_YOY': None, 'DIVIDEND_RECE_YOY': None, 'EQUITY_BALANCE_YOY': None, 'EQUITY_OTHER_YOY': None, 'EXPORT_REFUND_RECE_YOY': None, 'FEE_COMMISSION_PAYABLE_YOY': None, 'FIN_FUND_YOY': None, 'FINANCE_RECE_YOY': None, 'FIXED_ASSET_DISPOSAL_YOY': None, 'FIXED_ASSET_YOY': 9.8555348386, 'FVTOCI_FINASSET_YOY': None, 'FVTOCI_NCFINASSET_YOY': None, 'FVTPL_FINASSET_YOY': None, 'FVTPL_FINLIAB_YOY': None, 'GENERAL_RISK_RESERVE_YOY': 0.0, 'GOODWILL_YOY': None, 'HOLD_MATURITY_INVEST_YOY': None, 'HOLDSALE_ASSET_YOY': None, 'HOLDSALE_LIAB_YOY': None, 'INSURANCE_CONTRACT_RESERVE_YOY': None, 'INTANGIBLE_ASSET_YOY': 3.242298764, 'INTEREST_PAYABLE_YOY': None, 'INTEREST_RECE_YOY': None, 'INTERNAL_PAYABLE_YOY': None, 'INTERNAL_RECE_YOY': None, 'INVENTORY_YOY': 17.0304050376, 'INVEST_REALESTATE_YOY': 84.247536803, 'LEASE_LIAB_YOY': 17.728341345, 'LEND_FUND_YOY': 20.4951876318, 'LIAB_BALANCE_YOY': None, 'LIAB_EQUITY_BALANCE_YOY': None, 'LIAB_EQUITY_OTHER_YOY': None, 'LIAB_OTHER_YOY': None, 'LOAN_ADVANCE_YOY': 11.7518372727, 'LOAN_PBC_YOY': None, 'LONG_EQUITY_INVEST_YOY': None, 'LONG_LOAN_YOY': None, 'LONG_PAYABLE_YOY': None, 'LONG_PREPAID_EXPENSE_YOY': -4.9687826122, 'LONG_RECE_YOY': None, 'LONG_STAFFSALARY_PAYABLE_YOY': None, 'MINORITY_EQUITY_YOY': 11.4852877396, 'MONETARYFUNDS_YOY': -14.1512872741, 'NONCURRENT_ASSET_1YEAR_YOY': None, 'NONCURRENT_ASSET_BALANCE_YOY': None, 'NONCURRENT_ASSET_OTHER_YOY': None, 'NONCURRENT_LIAB_1YEAR_YOY': 96.2165431254, 'NONCURRENT_LIAB_BALANCE_YOY': None, 'NONCURRENT_LIAB_OTHER_YOY': None, 'NOTE_ACCOUNTS_PAYABLE_YOY': 13.6393695659, 'NOTE_ACCOUNTS_RECE_YOY': 2596.0934950089, 'NOTE_PAYABLE_YOY': None, 'NOTE_RECE_YOY': 14142.0534160983, 'OIL_GAS_ASSET_YOY': None, 'OTHER_COMPRE_INCOME_YOY': -63.5874373047, 'OTHER_CREDITOR_INVEST_YOY': None, 'OTHER_CURRENT_ASSET_YOY': 124.324676876, 'OTHER_CURRENT_LIAB_YOY': -32.9111038115, 'OTHER_EQUITY_INVEST_YOY': None, 'OTHER_EQUITY_OTHER_YOY': None, 'OTHER_EQUITY_TOOL_YOY': None, 'OTHER_NONCURRENT_ASSET_YOY': 112.1106238259, 'OTHER_NONCURRENT_FINASSET_YOY': 0.6630728665, 'OTHER_NONCURRENT_LIAB_YOY': None, 'OTHER_PAYABLE_YOY': None, 'OTHER_RECE_YOY': None, 'PARENT_EQUITY_BALANCE_YOY': None, 'PARENT_EQUITY_OTHER_YOY': None, 'PERPETUAL_BOND_PAYBALE_YOY': None, 'PERPETUAL_BOND_YOY': None, 'PREDICT_CURRENT_LIAB_YOY': None, 'PREDICT_LIAB_YOY': None, 'PREFERRED_SHARES_PAYBALE_YOY': None, 'PREFERRED_SHARES_YOY': None, 'PREMIUM_RECE_YOY': None, 'PREPAYMENT_YOY': -22.0039149684, 'PRODUCTIVE_BIOLOGY_ASSET_YOY': None, 'PROJECT_MATERIAL_YOY': None, 'RC_RESERVE_RECE_YOY': None, 'REINSURE_PAYABLE_YOY': None, 'REINSURE_RECE_YOY': None, 'SELL_REPO_FINASSET_YOY': None, 'SETTLE_EXCESS_RESERVE_YOY': None, 'SHARE_CAPITAL_YOY': 0.0, 'SHORT_BOND_PAYABLE_YOY': None, 'SHORT_FIN_PAYABLE_YOY': None, 'SHORT_LOAN_YOY': None, 'SPECIAL_PAYABLE_YOY': None, 'SPECIAL_RESERVE_YOY': None, 'STAFF_SALARY_PAYABLE_YOY': 7.8203692461, 'SUBSIDY_RECE_YOY': None, 'SURPLUS_RESERVE_YOY': 19.5827502673, 'TAX_PAYABLE_YOY': 11.0512200193, 'TOTAL_ASSETS_YOY': 9.6241116757, 'TOTAL_CURRENT_ASSETS_YOY': 11.7928053886, 'TOTAL_CURRENT_LIAB_YOY': 16.0549539839, 'TOTAL_EQUITY_YOY': 8.2067135745, 'TOTAL_LIAB_EQUITY_YOY': 9.6241116757, 'TOTAL_LIABILITIES_YOY': 16.0880111436, 'TOTAL_NONCURRENT_ASSETS_YOY': -0.6506534459, 'TOTAL_NONCURRENT_LIAB_YOY': 20.7462899809, 'TOTAL_OTHER_PAYABLE_YOY': 4.1409453123, 'TOTAL_OTHER_RECE_YOY': 8.9213751631, 'TOTAL_PARENT_EQUITY_YOY': 8.0852822746, 'TRADE_FINASSET_NOTFVTPL_YOY': -37.9820811873, 'TRADE_FINASSET_YOY': None, 'TRADE_FINLIAB_NOTFVTPL_YOY': None, 'TRADE_FINLIAB_YOY': None, 'TREASURY_SHARES_YOY': None, 'UNASSIGN_RPOFIT_YOY': 5.6677400666, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'USERIGHT_ASSET_YOY': 30.6769594124, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'LISTING_STATE': '0', 'CASH_DEPOSIT_PBC': None, 'DEPOSIT_INTERBANK': None, 'PRECIOUS_METAL': None, 'INVEST_RECE': None, 'INVEST_SUBSIDIARY': None, 'INVEST_JOINT': None, 'PEND_MORTGAGE_ASSET': None, 'MORTGAGE_ASSET_IMPAIRMENT': None, 'NET_PENDMORTGAGE_ASSET': None, 'OTHER_ASSET': None, 'IOFI_DEPOSIT': None, 'ACCEPT_DEPOSIT': None, 'OUTWARD_REMIT': None, 'CD_NOTE_PAYABLE': None, 'DEPOSIT_CERTIFICATE': None, 'SUBBOND_PAYABLE': None, 'OTHER_LIAB': None, 'INVEST_REVALUE_RESERVE': None, 'HEDGE_RESERVE': None, 'ADVICE_ASSIGN_DIVIDEND': None, 'AGENT_BUSINESS_ASSET': None, 'AGENT_BUSINESS_LIAB': None, 'CASH_DEPOSIT_PBC_YOY': None, 'DEPOSIT_INTERBANK_YOY': None, 'PRECIOUS_METAL_YOY': None, 'INVEST_RECE_YOY': None, 'INVEST_SUBSIDIARY_YOY': None, 'INVEST_JOINT_YOY': None, 'PEND_MORTGAGE_ASSET_YOY': None, 'MORTGAGE_ASSET_IMPAIRMENT_YOY': None, 'NET_PENDMORTGAGE_ASSET_YOY': None, 'OTHER_ASSET_YOY': None, 'IOFI_DEPOSIT_YOY': None, 'ACCEPT_DEPOSIT_YOY': None, 'OUTWARD_REMIT_YOY': None, 'CD_NOTE_PAYABLE_YOY': None, 'DEPOSIT_CERTIFICATE_YOY': None, 'SUBBOND_PAYABLE_YOY': None, 'OTHER_LIAB_YOY': None, 'INVEST_REVALUE_RESERVE_YOY': None, 'HEDGE_RESERVE_YOY': None, 'ADVICE_ASSIGN_DIVIDEND_YOY': None, 'AGENT_BUSINESS_ASSET_YOY': None, 'AGENT_BUSINESS_LIAB_YOY': None, 'CUSTOMER_DEPOSIT': None, 'CUSTOMER_CREDIT_DEPOSIT': None, 'CUSTOMER_EXCESS_RESERVE': None, 'CREDIT_EXCESS_RESERVE': None, 'FIN_SECURITY': None, 'RECEIVABLES': None, 'REFUND_DEPOSIT_PAY': None, 'TRADE_SEAT_FEE': None, 'PLEDGE_LOAN': None, 'CREDIT_AGENT_SECURITY': None, 'TRADE_RISK_RESERVE': None, 'CUSTOMER_DEPOSIT_YOY': None, 'CUSTOMER_CREDIT_DEPOSIT_YOY': None, 'CUSTOMER_EXCESS_RESERVE_YOY': None, 'CREDIT_EXCESS_RESERVE_YOY': None, 'FIN_SECURITY_YOY': None, 'RECEIVABLES_YOY': None, 'REFUND_DEPOSIT_PAY_YOY': None, 'TRADE_SEAT_FEE_YOY': None, 'PLEDGE_LOAN_YOY': None, 'CREDIT_AGENT_SECURITY_YOY': None, 'TRADE_RISK_RESERVE_YOY': None, 'ADVANCE_PREMIUM': None, 'ADVANCE_RECE': None, 'COMPENSATE_PAYABLE': None, 'CREDITOR_PLAN_INVEST': None, 'HD_RESERVE': None, 'IND_ACC_ASSET': None, 'IND_ACC_LIAB': None, 'INSURED_DEPOSIT_INVEST': None, 'INSURED_PLEDGE_LOAN': None, 'LD_RESERVE': None, 'POLICY_BONUS_PAYABLE': None, 'REFUND_CAPITAL_DEPOSIT': None, 'REFUND_DEPOSIT_RECE': None, 'RHD_RESERVE_RECE': None, 'RLD_RESERVE_RECE': None, 'RUC_RESERVE_RECE': None, 'RUD_RESERVE_RECE': None, 'TIME_DEPOSIT': None, 'UC_RESERVE': None, 'UD_RESERVE': None, 'ADVANCE_PREMIUM_YOY': None, 'ADVANCE_RECE_YOY': None, 'COMPENSATE_PAYABLE_YOY': None, 'CREDITOR_PLAN_INVEST_YOY': None, 'HD_RESERVE_YOY': None, 'IND_ACC_ASSET_YOY': None, 'IND_ACC_LIAB_YOY': None, 'INSURED_DEPOSIT_INVEST_YOY': None, 'INSURED_PLEDGE_LOAN_YOY': None, 'LD_RESERVE_YOY': None, 'POLICY_BONUS_PAYABLE_YOY': None, 'REFUND_CAPITAL_DEPOSIT_YOY': None, 'REFUND_DEPOSIT_RECE_YOY': None, 'RHD_RESERVE_RECE_YOY': None, 'RLD_RESERVE_RECE_YOY': None, 'RUC_RESERVE_RECE_YOY': None, 'RUD_RESERVE_RECE_YOY': None, 'SUBROGATION_RECE': None, 'SUBROGATION_RECE_YOY': None, 'TIME_DEPOSIT_YOY': None, 'UC_RESERVE_YOY': None, 'UD_RESERVE_YOY': None, 'OSOOPINION_TYPE': None}
```

## 接口示例（DataFrame）

```python
from em import df_stock_balance_sheet_em
from em.domain.queries import StockBalanceSheetQuery

print("完整资产负债表（report）")
df = df_stock_balance_sheet_em(
    StockBalanceSheetQuery(
        code="600519", market="sh", dataset="report", company_type="general", start_date="20250101"
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("完整资产负债表（yearly）")
df = df_stock_balance_sheet_em(
    StockBalanceSheetQuery(
        code="600519", market="sh", dataset="yearly", company_type="general", start_date="20200101"
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
完整资产负债表（report）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型    报告期名称     证券类型代码        公告日期        更新日期   币种  上游列名 ACCEPT_DEPOSIT_INTERBANK（未核实）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2026-09-30  三季报  2026三季报  058001001  2026-10-31  2026-10-31  CNY                        1.727231e+10
1  600519.SH  600519  贵州茅台  10002602   通用  2026-06-30   中报   2026中报  058001001  2026-08-15  2026-08-15  CNY                        2.542632e+10

   其中:应付账款（ACCOUNTS_PAYABLE）  其中:应收账款（ACCOUNTS_RECE） 上游列名 ACCRUED_EXPENSE（未核实） 预收款项（ADVANCE_RECEIVABLES） 代理买卖证券款（AGENT_TRADE_SECURITY）  \
0               3.027434e+09            3.645384e+08                      None                      None                          None
1               3.509016e+09            5.708950e+05                      None                      None                          None

  代理承销证券款（AGENT_UNDERWRITE_SECURITY） 以摊余成本计量的金融资产（AMORTIZE_COST_FINASSET） 以摊余成本计量的金融负债（AMORTIZE_COST_FINLIAB） 以摊余成本计量的金融资产（非流动）（AMORTIZE_COST_NCFINASSET）  \
0                               None                                 None                                None                                        None
1                               None                                 None                                None                                        None

  以摊余成本计量的金融负债（非流动）（AMORTIZE_COST_NCFINLIAB） 其中:指定以公允价值计量且其变动计入当期损益的金融资产（APPOINT_FVTPL_FINASSET） 其中:指定以公允价值计量且其变动计入当期损益的金融负债（APPOINT_FVTPL_FINLIAB）  \
0                                       None                                                None                                               None
1                                       None                                                None                                               None

   资产平衡项目（ASSET_BALANCE） 资产其他项目（ASSET_OTHER） 拟分配现金股利（ASSIGN_CASH_DIVIDEND） 可供出售金融资产（AVAILABLE_SALE_FINASSET） 应付债券（BOND_PAYABLE） 拆入资金（BORROW_FUND）  \
0                    0.0                None                          None                              None               None              None
1                    0.0                None                          None                              None               None              None

   买入返售金融资产（BUY_RESALE_FINASSET）  资本公积（CAPITAL_RESERVE）     在建工程（CIP） 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET（未核实） 合同资产（CONTRACT_ASSET）  合同负债（CONTRACT_LIAB）  \
0                           None             1577095.18  2.826319e+09                                   None                 None         2.084486e+09
1                   4.064913e+08             1577095.18  2.481191e+09                                   None                 None         3.177562e+09

  外币报表折算差额（CONVERT_DIFF）  债权投资（CREDITOR_INVEST）  流动资产平衡项目（CURRENT_ASSET_BALANCE） 流动资产其他项目（CURRENT_ASSET_OTHER）  流动负债平衡项目（CURRENT_LIAB_BALANCE）  \
0                   None           1.113435e+09                              0.0                          None                             0.0
1                   None           1.106707e+09                              0.0                          None                             0.0

  流动负债其他项目（CURRENT_LIAB_OTHER）  递延收益（DEFER_INCOME） 上游列名 DEFER_INCOME_1YEAR（未核实）  递延所得税资产（DEFER_TAX_ASSET）  递延所得税负债（DEFER_TAX_LIAB） 衍生金融资产（DERIVE_FINASSET）  \
0                         None         92010172.34                         None              6.751237e+09              74467107.49                    None
1                         None         51479378.82                         None              6.436890e+09              71049838.47                    None

  衍生金融负债（DERIVE_FINLIAB）  开发支出（DEVELOP_EXPENSE） 上游列名 DIV_HOLDSALE_ASSET（未核实） 上游列名 DIV_HOLDSALE_LIAB（未核实） 其中:应付股利（DIVIDEND_PAYABLE） 其中:应收股利（DIVIDEND_RECE）  \
0                   None           1.349471e+08                         None                        None                      None                   None
1                   None           1.375373e+08                         None                        None                      None                   None

   股东权益平衡项目（EQUITY_BALANCE） 股东权益其他项目（EQUITY_OTHER） 应收出口退税（EXPORT_REFUND_RECE） 应付手续费及佣金（FEE_COMMISSION_PAYABLE） 融出资金（FIN_FUND）  应收款项融资（FINANCE_RECE）  \
0                       0.0                   None                       None                             None           None          6.707853e+08
1                       0.0                   None                       None                             None           None          2.475749e+09

   固定资产（FIXED_ASSET） 固定资产清理（FIXED_ASSET_DISPOSAL） 以公允价值计量且其变动计入其他综合收益的金融资产（FVTOCI_FINASSET） 以公允价值计量且其变动计入其他综合收益的金融资产（非流动）（FVTOCI_NCFINASSET）  \
0       2.181936e+10                         None                                      None                                             None
1       2.222089e+10                         None                                      None                                             None

  以公允价值计量且其变动计入当期损益的金融资产（FVTPL_FINASSET） 以公允价值计量且其变动计入当期损益的金融负债（FVTPL_FINLIAB）  一般风险准备（GENERAL_RISK_RESERVE） 商誉（GOODWILL） 持有至到期投资（HOLD_MATURITY_INVEST）  \
0                                   None                                  None                  1.061530e+09         None                          None
1                                   None                                  None                  1.061530e+09         None                          None

  持有待售资产（HOLDSALE_ASSET） 持有待售负债（HOLDSALE_LIAB） 保险合同准备金（INSURANCE_CONTRACT_RESERVE）  无形资产（INTANGIBLE_ASSET） 其中:应付利息（INTEREST_PAYABLE） 其中:应收利息（INTEREST_RECE）  \
0                   None                  None                                None            8.522163e+09                      None                   None
1                   None                  None                                None            8.578744e+09                      None                   None

  内部应付款（INTERNAL_PAYABLE） 内部应收款（INTERNAL_RECE）  存货（INVENTORY）  投资性房地产（INVEST_REALESTATE）  租赁负债（LEASE_LIAB）  拆出资金（LEND_FUND）  负债平衡项目（LIAB_BALANCE）  \
0                    None                 None   6.139082e+10                 2612950.43      1.962897e+08     1.560565e+11                   0.0
1                    None                 None   6.131721e+10                 2716218.30      1.868295e+08     1.410842e+11                   0.0

  负债及股东权益平衡项目（LIAB_EQUITY_BALANCE） 负债和股东权益其他项目（LIAB_EQUITY_OTHER） 负债其他项目（LIAB_OTHER）  发放贷款及垫款（LOAN_ADVANCE） 向中央银行借款（LOAN_PBC）  长期股权投资（LONG_EQUITY_INVEST）  \
0                             None                           None               None           4.092665e+08              None                1.464159e+08
1                             None                           None               None           4.162872e+08              None                1.471988e+08

  长期借款（LONG_LOAN） 长期应付款（LONG_PAYABLE）  长期待摊费用（LONG_PREPAID_EXPENSE） 长期应收款（LONG_RECE） 长期应付职工薪酬（LONG_STAFFSALARY_PAYABLE）  少数股东权益（MINORITY_EQUITY）  \
0            None                None                  1.202631e+08             None                               None             9.216876e+09
1            None                None                  1.278521e+08             None                               None             1.084276e+10

   货币资金（MONETARYFUNDS）  一年内到期的非流动资产（NONCURRENT_ASSET_1YEAR）  非流动资产平衡项目（NONCURRENT_ASSET_BALANCE） 非流动资产其他项目（NONCURRENT_ASSET_OTHER）  \
0         4.992681e+10                         1.000000e+09                                  0.0                              None
1         5.351880e+10                         1.798106e+09                                  0.0                              None

   一年内到期的非流动负债（NONCURRENT_LIAB_1YEAR）  非流动负债平衡项目（NONCURRENT_LIAB_BALANCE） 非流动负债其他项目（NONCURRENT_LIAB_OTHER）  应付票据及应付账款（NOTE_ACCOUNTS_PAYABLE）  \
0                         65827981.78                                 0.0                             None                      3.027434e+09
1                         56855365.72                                 0.0                             None                      3.509016e+09

   应收票据及应收账款（NOTE_ACCOUNTS_RECE） 其中:应付票据（NOTE_PAYABLE） 其中:应收票据（NOTE_RECE） 油气资产（OIL_GAS_ASSET）  其他综合收益（OTHER_COMPRE_INCOME）  其他债权投资（OTHER_CREDITOR_INVEST）  \
0                   3.645384e+08                  None               None                None                   6360136.45                   2.398881e+09
1                   5.708950e+05                  None               None                None                   5759574.41                   2.414885e+09

   其他流动资产（OTHER_CURRENT_ASSET）  其他流动负债（OTHER_CURRENT_LIAB） 其他权益工具投资（OTHER_EQUITY_INVEST） 其中:其他权益工具（OTHER_EQUITY_OTHER） 其他权益工具（OTHER_EQUITY_TOOL）  \
0                 1.650121e+08                2.543225e+08                          None                          None                      None
1                 6.006604e+07                3.843949e+08                          None                          None                      None

   其他非流动资产（OTHER_NONCURRENT_ASSET）  其他非流动金融资产（OTHER_NONCURRENT_FINASSET） 其他非流动负债（OTHER_NONCURRENT_LIAB） 其中:其他应付款（OTHER_PAYABLE） 其中:其他应收款（OTHER_RECE）  \
0                     1.613037e+08                          4.016281e+09                           None                    None                 None
1                     1.158278e+08                          3.917511e+09                           None                    None                 None

   归属于母公司股东权益平衡项目（PARENT_EQUITY_BALANCE） 归属于母公司股东权益其他项目（PARENT_EQUITY_OTHER） 其中:永续债（PERPETUAL_BOND） 其中:永续债（PERPETUAL_BOND_PAYBALE）  \
0                                    0.0                                None                   None                           None
1                                    0.0                                None                   None                           None

  预计流动负债（PREDICT_CURRENT_LIAB） 预计负债（PREDICT_LIAB） 其中:优先股（PREFERRED_SHARES） 其中:优先股(应付债券)（PREFERRED_SHARES_PAYBALE） 应收保费（PREMIUM_RECE）  预付款项（PREPAYMENT）  \
0                         None               None                     None                                   None               None       19304585.11
1                         None               None                     None                                   None               None       16190168.54

  生产性生物资产（PRODUCTIVE_BIOLOGY_ASSET） 工程物资（PROJECT_MATERIAL） 应收分保合同准备金（RC_RESERVE_RECE） 应付分保账款（REINSURE_PAYABLE） 应收分保账款（REINSURE_RECE）  \
0                              None                   None                       None                     None                  None
1                              None                   None                       None                     None                  None

  卖出回购金融资产款（SELL_REPO_FINASSET） 结算备付金（SETTLE_EXCESS_RESERVE）  实收资本（或股本）（SHARE_CAPITAL） 应付短期债券（SHORT_BOND_PAYABLE） 应付短期融资款（SHORT_FIN_PAYABLE） 短期借款（SHORT_LOAN）  \
0                          None                         None              1.250082e+09                       None                       None             None
1                          None                         None              1.250082e+09                       None                       None             None

  专项应付款（SPECIAL_PAYABLE） 专项储备（SPECIAL_RESERVE）  应付职工薪酬（STAFF_SALARY_PAYABLE） 应收补贴款（SUBSIDY_RECE）  盈余公积（SURPLUS_RESERVE）  应交税费（TAX_PAYABLE）  \
0                   None                  None                  3.997107e+08                None           4.925143e+10       7.528579e+09
1                   None                  None                  3.759479e+08                None           4.925143e+10       6.923322e+09

   资产总计（TOTAL_ASSETS）  流动资产合计（TOTAL_CURRENT_ASSETS）  流动负债合计（TOTAL_CURRENT_LIAB）  股东权益合计（TOTAL_EQUITY）  负债和股东权益总计（TOTAL_LIAB_EQUITY）  负债合计（TOTAL_LIABILITIES）  \
0        3.183049e+11                  2.696469e+11                3.752051e+10          2.804216e+11                  3.183049e+11             3.788327e+10
1        3.090508e+11                  2.607247e+11                4.664507e+10          2.620964e+11                  3.090508e+11             4.695443e+10

   非流动资产合计（TOTAL_NONCURRENT_ASSETS）  非流动负债合计（TOTAL_NONCURRENT_LIAB）  其他应付款合计（TOTAL_OTHER_PAYABLE）  其他应收款合计（TOTAL_OTHER_RECE）  \
0                      4.865803e+10                    3.627670e+08                  6.887840e+09                53130936.10
1                      4.832612e+10                    3.093587e+08                  6.791660e+09                47328677.41

   归属于母公司股东权益总计（TOTAL_PARENT_EQUITY） 其中:交易性金融资产（TRADE_FINASSET） 交易性金融资产（TRADE_FINASSET_NOTFVTPL） 其中:交易性金融负债（TRADE_FINLIAB） 交易性金融负债（TRADE_FINLIAB_NOTFVTPL）  \
0                       2.712047e+11                       None                             None                      None                            None
1                       2.512536e+11                       None                             None                      None                            None

  减:库存股（TREASURY_SHARES）  未分配利润（UNASSIGN_RPOFIT） 未确定的投资损失（UNCONFIRM_INVEST_LOSS）  使用权资产（USERIGHT_ASSET）  上游列名 ACCEPT_DEPOSIT_INTERBANK_YOY（未核实）  \
0                   None            2.196338e+11                            None           2.355442e+08                               19.337945
1                   None            1.996832e+11                            None           2.218785e+08                               23.225317

   其中:应付账款（ACCOUNTS_PAYABLE_YOY）  其中:应收账款（ACCOUNTS_RECE_YOY） 上游列名 ACCRUED_EXPENSE_YOY（未核实） 预收款项（ADVANCE_RECEIVABLES_YOY） 代理买卖证券款（AGENT_TRADE_SECURITY_YOY）  \
0                       7.269403                 1327.785158                          None                          None                              None
1                      18.863796                  -98.496111                          None                          None                              None

  代理承销证券款（AGENT_UNDERWRITE_SECURITY_YOY） 以摊余成本计量的金融资产（AMORTIZE_COST_FINASSET_YOY） 以摊余成本计量的金融负债（AMORTIZE_COST_FINLIAB_YOY）  \
0                                   None                                     None                                    None
1                                   None                                     None                                    None

  以摊余成本计量的金融资产（非流动）（AMORTIZE_COST_NCFINASSET_YOY） 以摊余成本计量的金融负债（非流动）（AMORTIZE_COST_NCFINLIAB_YOY） 其中:指定以公允价值计量且其变动计入当期损益的金融资产（APPOINT_FVTPL_FINASSET_YOY）  \
0                                            None                                           None                                                    None
1                                            None                                           None                                                    None

  其中:指定以公允价值计量且其变动计入当期损益的金融负债（APPOINT_FVTPL_FINLIAB_YOY） 资产平衡项目（ASSET_BALANCE_YOY） 资产其他项目（ASSET_OTHER_YOY） 拟分配现金股利（ASSIGN_CASH_DIVIDEND_YOY）  \
0                                                   None                      None                    None                              None
1                                                   None                      None                    None                              None

  可供出售金融资产（AVAILABLE_SALE_FINASSET_YOY） 应付债券（BOND_PAYABLE_YOY） 拆入资金（BORROW_FUND_YOY）  买入返售金融资产（BUY_RESALE_FINASSET_YOY）  资本公积（CAPITAL_RESERVE_YOY）  \
0                                  None                   None                  None                               None                 -99.885299
1                                  None                   None                  None                         -95.377595                 -99.885299

   在建工程（CIP_YOY） 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET_YOY（未核实） 合同资产（CONTRACT_ASSET_YOY）  合同负债（CONTRACT_LIAB_YOY） 外币报表折算差额（CONVERT_DIFF_YOY）  \
0     -20.040064                                       None                     None               -73.100033                       None
1     -10.173850                                       None                     None               -42.298495                       None

   债权投资（CREDITOR_INVEST_YOY） 流动资产平衡项目（CURRENT_ASSET_BALANCE_YOY） 流动资产其他项目（CURRENT_ASSET_OTHER_YOY） 流动负债平衡项目（CURRENT_LIAB_BALANCE_YOY）  \
0                  10.240226                                None                              None                               None
1                  10.242473                                None                              None                               None

  流动负债其他项目（CURRENT_LIAB_OTHER_YOY） 上游列名 DEFER_INCOME_1YEAR_YOY（未核实） 递延收益（DEFER_INCOME_YOY）  递延所得税资产（DEFER_TAX_ASSET_YOY）  递延所得税负债（DEFER_TAX_LIAB_YOY）  \
0                             None                             None                   None                     16.161313                    15.159153
1                             None                             None                   None                     13.853624                     7.399483

  衍生金融资产（DERIVE_FINASSET_YOY） 衍生金融负债（DERIVE_FINLIAB_YOY）  开发支出（DEVELOP_EXPENSE_YOY） 上游列名 DIV_HOLDSALE_ASSET_YOY（未核实） 上游列名 DIV_HOLDSALE_LIAB_YOY（未核实）  \
0                        None                       None                 -18.705956                             None                            None
1                        None                       None                  -3.941853                             None                            None

  其中:应付股利（DIVIDEND_PAYABLE_YOY） 其中:应收股利（DIVIDEND_RECE_YOY） 股东权益平衡项目（EQUITY_BALANCE_YOY） 股东权益其他项目（EQUITY_OTHER_YOY） 应收出口退税（EXPORT_REFUND_RECE_YOY）  \
0                          None                       None                         None                       None                           None
1                          None                       None                         None                       None                           None

  应付手续费及佣金（FEE_COMMISSION_PAYABLE_YOY） 融出资金（FIN_FUND_YOY） 应收款项融资（FINANCE_RECE_YOY） 固定资产清理（FIXED_ASSET_DISPOSAL_YOY）  固定资产（FIXED_ASSET_YOY）  \
0                                 None               None                     None                             None               3.063666
1                                 None               None                     None                             None               2.125873

  以公允价值计量且其变动计入其他综合收益的金融资产（FVTOCI_FINASSET_YOY） 以公允价值计量且其变动计入其他综合收益的金融资产（非流动）（FVTOCI_NCFINASSET_YOY） 以公允价值计量且其变动计入当期损益的金融资产（FVTPL_FINASSET_YOY）  \
0                                          None                                                 None                                       None
1                                          None                                                 None                                       None

  以公允价值计量且其变动计入当期损益的金融负债（FVTPL_FINLIAB_YOY）  一般风险准备（GENERAL_RISK_RESERVE_YOY） 商誉（GOODWILL_YOY） 持有至到期投资（HOLD_MATURITY_INVEST_YOY） 持有待售资产（HOLDSALE_ASSET_YOY）  \
0                                      None                               0.0             None                              None                       None
1                                      None                               0.0             None                              None                       None

  持有待售负债（HOLDSALE_LIAB_YOY） 保险合同准备金（INSURANCE_CONTRACT_RESERVE_YOY）  无形资产（INTANGIBLE_ASSET_YOY） 其中:应付利息（INTEREST_PAYABLE_YOY） 其中:应收利息（INTEREST_RECE_YOY）  \
0                      None                                    None                    -1.46906                          None                       None
1                      None                                    None                    -1.58208                          None                       None

  内部应付款（INTERNAL_PAYABLE_YOY） 内部应收款（INTERNAL_RECE_YOY）  存货（INVENTORY_YOY）  投资性房地产（INVEST_REALESTATE_YOY）  租赁负债（LEASE_LIAB_YOY）  拆出资金（LEND_FUND_YOY）  \
0                        None                     None           9.903457                     -31.570837             -4.303204            15.253715
1                        None                     None          11.543163                     -62.388111            -12.366703            11.660652

  负债平衡项目（LIAB_BALANCE_YOY） 负债及股东权益平衡项目（LIAB_EQUITY_BALANCE_YOY） 负债和股东权益其他项目（LIAB_EQUITY_OTHER_YOY） 负债其他项目（LIAB_OTHER_YOY）  发放贷款及垫款（LOAN_ADVANCE_YOY）  \
0                     None                                 None                               None                   None                 -84.980462
1                     None                                 None                               None                   None                 -80.491322

  向中央银行借款（LOAN_PBC_YOY） 长期股权投资（LONG_EQUITY_INVEST_YOY） 长期借款（LONG_LOAN_YOY） 长期应付款（LONG_PAYABLE_YOY）  长期待摊费用（LONG_PREPAID_EXPENSE_YOY） 长期应收款（LONG_RECE_YOY）  \
0                  None                           None                None                    None                        -12.400247                 None
1                  None                           None                None                    None                         -9.695097                 None

  长期应付职工薪酬（LONG_STAFFSALARY_PAYABLE_YOY）  少数股东权益（MINORITY_EQUITY_YOY）  货币资金（MONETARYFUNDS_YOY）  一年内到期的非流动资产（NONCURRENT_ASSET_1YEAR_YOY）  \
0                                   None                     6.737833                -3.528766                               -78.661761
1                                   None                     3.372163                 3.628469                               150.401520

  非流动资产平衡项目（NONCURRENT_ASSET_BALANCE_YOY） 非流动资产其他项目（NONCURRENT_ASSET_OTHER_YOY）  一年内到期的非流动负债（NONCURRENT_LIAB_1YEAR_YOY）  \
0                                    None                                  None                               14.587523
1                                    None                                  None                                2.560741

  非流动负债平衡项目（NONCURRENT_LIAB_BALANCE_YOY） 非流动负债其他项目（NONCURRENT_LIAB_OTHER_YOY）  应付票据及应付账款（NOTE_ACCOUNTS_PAYABLE_YOY）  应收票据及应收账款（NOTE_ACCOUNTS_RECE_YOY）  \
0                                   None                                 None                              7.269403                         -93.036599
1                                   None                                 None                             18.863796                         -99.979995

  其中:应付票据（NOTE_PAYABLE_YOY） 其中:应收票据（NOTE_RECE_YOY） 油气资产（OIL_GAS_ASSET_YOY）  其他综合收益（OTHER_COMPRE_INCOME_YOY）  其他债权投资（OTHER_CREDITOR_INVEST_YOY）  \
0                      None                   None                    None                       702.718076                         382.867945
1                      None                   None                    None                       639.665108                               None

   其他流动资产（OTHER_CURRENT_ASSET_YOY）  其他流动负债（OTHER_CURRENT_LIAB_YOY） 其他权益工具投资（OTHER_EQUITY_INVEST_YOY） 其中:其他权益工具（OTHER_EQUITY_OTHER_YOY）  \
0                       209.872335                      -73.904770                              None                              None
1                       -18.556932                      -45.533317                              None                              None

  其他权益工具（OTHER_EQUITY_TOOL_YOY）  其他非流动资产（OTHER_NONCURRENT_ASSET_YOY）  其他非流动金融资产（OTHER_NONCURRENT_FINASSET_YOY） 其他非流动负债（OTHER_NONCURRENT_LIAB_YOY）  \
0                          None                           -10.892791                                 -0.486967                               None
1                          None                           -38.191917                                 -2.809075                               None

  其中:其他应付款（OTHER_PAYABLE_YOY） 其中:其他应收款（OTHER_RECE_YOY） 归属于母公司股东权益平衡项目（PARENT_EQUITY_BALANCE_YOY） 归属于母公司股东权益其他项目（PARENT_EQUITY_OTHER_YOY）  \
0                        None                     None                                      None                                    None
1                        None                     None                                      None                                    None

  其中:永续债（PERPETUAL_BOND_PAYBALE_YOY） 其中:永续债（PERPETUAL_BOND_YOY） 预计流动负债（PREDICT_CURRENT_LIAB_YOY） 预计负债（PREDICT_LIAB_YOY）  \
0                               None                       None                             None                   None
1                               None                       None                             None                   None

  其中:优先股(应付债券)（PREFERRED_SHARES_PAYBALE_YOY） 其中:优先股（PREFERRED_SHARES_YOY） 应收保费（PREMIUM_RECE_YOY）  预付款项（PREPAYMENT_YOY） 生产性生物资产（PRODUCTIVE_BIOLOGY_ASSET_YOY）  \
0                                       None                         None                   None             -9.068275                                  None
1                                       None                         None                   None            -24.713230                                  None

  工程物资（PROJECT_MATERIAL_YOY） 应收分保合同准备金（RC_RESERVE_RECE_YOY） 应付分保账款（REINSURE_PAYABLE_YOY） 应收分保账款（REINSURE_RECE_YOY） 卖出回购金融资产款（SELL_REPO_FINASSET_YOY）  \
0                       None                           None                         None                      None                              None
1                       None                           None                         None                      None                              None

  结算备付金（SETTLE_EXCESS_RESERVE_YOY）  实收资本（或股本）（SHARE_CAPITAL_YOY） 应付短期债券（SHORT_BOND_PAYABLE_YOY） 应付短期融资款（SHORT_FIN_PAYABLE_YOY） 短期借款（SHORT_LOAN_YOY）  \
0                             None                     -0.486882                           None                           None                 None
1                             None                     -0.486882                           None                           None                 None

  专项应付款（SPECIAL_PAYABLE_YOY） 专项储备（SPECIAL_RESERVE_YOY）  应付职工薪酬（STAFF_SALARY_PAYABLE_YOY） 应收补贴款（SUBSIDY_RECE_YOY）  盈余公积（SURPLUS_RESERVE_YOY）  \
0                       None                      None                        -15.306454                    None                   1.541416
1                       None                      None                        -11.890421                    None                   1.541416

   应交税费（TAX_PAYABLE_YOY）  资产总计（TOTAL_ASSETS_YOY）  流动资产合计（TOTAL_CURRENT_ASSETS_YOY）  流动负债合计（TOTAL_CURRENT_LIAB_YOY）  股东权益合计（TOTAL_EQUITY_YOY）  \
0              10.066925                4.451922                          5.089771                       -3.206303                  5.538695
1              11.064163                5.745953                          6.210840                        8.874806                  5.202294

   负债和股东权益总计（TOTAL_LIAB_EQUITY_YOY）  负债合计（TOTAL_LIABILITIES_YOY）  非流动资产合计（TOTAL_NONCURRENT_ASSETS_YOY）  非流动负债合计（TOTAL_NONCURRENT_LIAB_YOY）  \
0                          4.451922                    -2.945919                              1.052951                           34.467315
1                          5.745953                     8.886906                              3.306422                           10.742582

   其他应付款合计（TOTAL_OTHER_PAYABLE_YOY）  其他应收款合计（TOTAL_OTHER_RECE_YOY）  归属于母公司股东权益总计（TOTAL_PARENT_EQUITY_YOY） 交易性金融资产（TRADE_FINASSET_NOTFVTPL_YOY）  \
0                         28.154288                     -25.245462                               5.498416                                 None
1                          7.321386                      -5.216855                               5.282732                                 None

  其中:交易性金融资产（TRADE_FINASSET_YOY） 交易性金融负债（TRADE_FINLIAB_NOTFVTPL_YOY） 其中:交易性金融负债（TRADE_FINLIAB_YOY） 减:库存股（TREASURY_SHARES_YOY）  未分配利润（UNASSIGN_RPOFIT_YOY）  \
0                           None                                None                          None                       None                    4.153528
1                           None                                None                          None                       None                    4.190942

  未确定的投资损失（UNCONFIRM_INVEST_LOSS_YOY）  使用权资产（USERIGHT_ASSET_YOY） 审计意见(境内) 审计意见(境外) 上游列名 LISTING_STATE（未核实） 现金及存放中央银行款项（CASH_DEPOSIT_PBC）  \
0                                None                   3.011132     None     None                       0                          None
1                                None                  -7.812271     None     None                       0                          None

  存放同业款项（DEPOSIT_INTERBANK） 贵金属（PRECIOUS_METAL） 应收款项类投资（INVEST_RECE） 对子公司的投资（INVEST_SUBSIDIARY） 对联营和合营企业的投资（INVEST_JOINT） 待处理抵债资产（PEND_MORTGAGE_ASSET）  \
0                      None                None                 None                       None                      None                         None
1                      None                None                 None                       None                      None                         None

  减:抵债资产减值准备（MORTGAGE_ASSET_IMPAIRMENT） 待处理抵债资产净额（NET_PENDMORTGAGE_ASSET） 其他资产（OTHER_ASSET） 同业及其他金融机构存放款项（IOFI_DEPOSIT） 吸收存款（ACCEPT_DEPOSIT）  \
0                                  None                              None              None                        None                 None
1                                  None                              None              None                        None                 None

  汇出汇款（OUTWARD_REMIT） 存款证及应付票据（CD_NOTE_PAYABLE） 其中:存款证（DEPOSIT_CERTIFICATE） 其中:应付次级债券（SUBBOND_PAYABLE） 其他负债（OTHER_LIAB） 投资重估储备（INVEST_REVALUE_RESERVE）  \
0                None                      None                        None                       None             None                           None
1                None                      None                        None                       None             None                           None

  套期储备（HEDGE_RESERVE） 其中:建议分派股利（ADVICE_ASSIGN_DIVIDEND） 上游列名 AGENT_BUSINESS_ASSET（未核实） 上游列名 AGENT_BUSINESS_LIAB（未核实） 现金及存放中央银行款项（CASH_DEPOSIT_PBC_YOY）  \
0                None                              None                           None                          None                              None
1                None                              None                           None                          None                              None

  存放同业款项（DEPOSIT_INTERBANK_YOY） 贵金属（PRECIOUS_METAL_YOY） 应收款项类投资（INVEST_RECE_YOY） 对子公司的投资（INVEST_SUBSIDIARY_YOY） 对联营和合营企业的投资（INVEST_JOINT_YOY）  \
0                          None                    None                     None                           None                          None
1                          None                    None                     None                           None                          None

  待处理抵债资产（PEND_MORTGAGE_ASSET_YOY） 减:抵债资产减值准备（MORTGAGE_ASSET_IMPAIRMENT_YOY） 待处理抵债资产净额（NET_PENDMORTGAGE_ASSET_YOY） 其他资产（OTHER_ASSET_YOY）  \
0                             None                                      None                                  None                  None
1                             None                                      None                                  None                  None

  同业及其他金融机构存放款项（IOFI_DEPOSIT_YOY） 吸收存款（ACCEPT_DEPOSIT_YOY） 汇出汇款（OUTWARD_REMIT_YOY） 存款证及应付票据（CD_NOTE_PAYABLE_YOY） 其中:存款证（DEPOSIT_CERTIFICATE_YOY）  \
0                            None                     None                    None                          None                            None
1                            None                     None                    None                          None                            None

  其中:应付次级债券（SUBBOND_PAYABLE_YOY） 其他负债（OTHER_LIAB_YOY） 投资重估储备（INVEST_REVALUE_RESERVE_YOY） 套期储备（HEDGE_RESERVE_YOY） 其中:建议分派股利（ADVICE_ASSIGN_DIVIDEND_YOY）  \
0                           None                 None                               None                    None                                  None
1                           None                 None                               None                    None                                  None

  上游列名 AGENT_BUSINESS_ASSET_YOY（未核实） 上游列名 AGENT_BUSINESS_LIAB_YOY（未核实） 其中:客户资金存款（CUSTOMER_DEPOSIT） 其中:客户信用资金存款（CUSTOMER_CREDIT_DEPOSIT）  \
0                               None                              None                        None                                 None
1                               None                              None                        None                                 None

  其中:客户备付金（CUSTOMER_EXCESS_RESERVE） 其中:信用备付金（CREDIT_EXCESS_RESERVE） 融出证券（FIN_SECURITY） 应收款项（RECEIVABLES） 存出保证金（REFUND_DEPOSIT_PAY） 其中:交易席位费（TRADE_SEAT_FEE）  \
0                              None                            None               None              None                      None                     None
1                              None                            None               None              None                      None                     None

  其中:质押借款（PLEDGE_LOAN） 信用交易代理买卖证券款（CREDIT_AGENT_SECURITY） 交易风险准备（TRADE_RISK_RESERVE） 其中:客户资金存款（CUSTOMER_DEPOSIT_YOY） 其中:客户信用资金存款（CUSTOMER_CREDIT_DEPOSIT_YOY）  \
0                 None                               None                       None                            None                                     None
1                 None                               None                       None                            None                                     None

  其中:客户备付金（CUSTOMER_EXCESS_RESERVE_YOY） 其中:信用备付金（CREDIT_EXCESS_RESERVE_YOY） 融出证券（FIN_SECURITY_YOY） 应收款项（RECEIVABLES_YOY） 存出保证金（REFUND_DEPOSIT_PAY_YOY）  \
0                                  None                                None                   None                  None                          None
1                                  None                                None                   None                  None                          None

  其中:交易席位费（TRADE_SEAT_FEE_YOY） 其中:质押借款（PLEDGE_LOAN_YOY） 信用交易代理买卖证券款（CREDIT_AGENT_SECURITY_YOY） 交易风险准备（TRADE_RISK_RESERVE_YOY） 预收保费（ADVANCE_PREMIUM）  \
0                         None                     None                                   None                           None                  None
1                         None                     None                                   None                           None                  None

  预收账款（ADVANCE_RECE） 应付赔付款（COMPENSATE_PAYABLE） 债权计划投资（CREDITOR_PLAN_INVEST） 其中:长期健康险责任准备金（HD_RESERVE） 独立账户资产（IND_ACC_ASSET） 独立账户负债（IND_ACC_LIAB）  \
0               None                      None                         None                      None                  None                 None
1               None                      None                         None                      None                  None                 None

  保户储金及投资款（INSURED_DEPOSIT_INVEST） 保户质押贷款（INSURED_PLEDGE_LOAN） 其中:寿险责任准备金（LD_RESERVE） 应付保单红利（POLICY_BONUS_PAYABLE） 存出资本保证金（REFUND_CAPITAL_DEPOSIT）  \
0                             None                        None                   None                         None                            None
1                             None                        None                   None                         None                            None

  存入保证金（REFUND_DEPOSIT_RECE） 其中:应收分保长期健康险责任准备金（RHD_RESERVE_RECE） 其中:应收分保寿险责任准备金（RLD_RESERVE_RECE） 其中:应收分保未决赔偿准备金（RUC_RESERVE_RECE）  \
0                       None                                None                             None                             None
1                       None                                None                             None                             None

  其中:应收分保未到期责任准备金（RUD_RESERVE_RECE） 定期存款（TIME_DEPOSIT） 其中:未决赔款准备金（UC_RESERVE） 其中:未到期责任准备金（UD_RESERVE） 预收保费（ADVANCE_PREMIUM_YOY） 预收账款（ADVANCE_RECE_YOY）  \
0                              None               None                   None                    None                      None                   None
1                              None               None                   None                    None                      None                   None

  应付赔付款（COMPENSATE_PAYABLE_YOY） 债权计划投资（CREDITOR_PLAN_INVEST_YOY） 其中:长期健康险责任准备金（HD_RESERVE_YOY） 独立账户资产（IND_ACC_ASSET_YOY） 独立账户负债（IND_ACC_LIAB_YOY）  \
0                          None                             None                          None                      None                     None
1                          None                             None                          None                      None                     None

  保户储金及投资款（INSURED_DEPOSIT_INVEST_YOY） 保户质押贷款（INSURED_PLEDGE_LOAN_YOY） 其中:寿险责任准备金（LD_RESERVE_YOY） 应付保单红利（POLICY_BONUS_PAYABLE_YOY）  \
0                                 None                            None                       None                             None
1                                 None                            None                       None                             None

  存出资本保证金（REFUND_CAPITAL_DEPOSIT_YOY） 存入保证金（REFUND_DEPOSIT_RECE_YOY） 其中:应收分保长期健康险责任准备金（RHD_RESERVE_RECE_YOY） 其中:应收分保寿险责任准备金（RLD_RESERVE_RECE_YOY）  \
0                                None                           None                                    None                                 None
1                                None                           None                                    None                                 None

  其中:应收分保未决赔偿准备金（RUC_RESERVE_RECE_YOY） 其中:应收分保未到期责任准备金（RUD_RESERVE_RECE_YOY） 上游列名 SUBROGATION_RECE（未核实） 上游列名 SUBROGATION_RECE_YOY（未核实） 定期存款（TIME_DEPOSIT_YOY）  \
0                                 None                                  None                       None                           None                   None
1                                 None                                  None                       None                           None                   None

  其中:未决赔款准备金（UC_RESERVE_YOY） 其中:未到期责任准备金（UD_RESERVE_YOY） 上游列名 OSOOPINION_TYPE（未核实）
0                       None                        None                      None
1                       None                        None                      None

完整资产负债表（yearly）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型   报告期名称     证券类型代码        公告日期        更新日期   币种  上游列名 ACCEPT_DEPOSIT_INTERBANK（未核实）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2025-12-31   年报  2025年报  058001001  2026-04-17  2026-10-31  CNY                        1.803838e+10
1  600519.SH  600519  贵州茅台  10002602   通用  2024-12-31   年报  2024年报  058001001  2025-04-03  2026-04-17  CNY                        2.310286e+10

   其中:应付账款（ACCOUNTS_PAYABLE）  其中:应收账款（ACCOUNTS_RECE） 上游列名 ACCRUED_EXPENSE（未核实） 预收款项（ADVANCE_RECEIVABLES） 代理买卖证券款（AGENT_TRADE_SECURITY）  \
0               4.007309e+09              2609048.49                      None                      None                          None
1               3.514969e+09             18974192.75                      None                      None                          None

  代理承销证券款（AGENT_UNDERWRITE_SECURITY） 以摊余成本计量的金融资产（AMORTIZE_COST_FINASSET） 以摊余成本计量的金融负债（AMORTIZE_COST_FINLIAB） 以摊余成本计量的金融资产（非流动）（AMORTIZE_COST_NCFINASSET）  \
0                               None                                 None                                None                                        None
1                               None                                 None                                None                                        None

  以摊余成本计量的金融负债（非流动）（AMORTIZE_COST_NCFINLIAB） 其中:指定以公允价值计量且其变动计入当期损益的金融资产（APPOINT_FVTPL_FINASSET） 其中:指定以公允价值计量且其变动计入当期损益的金融负债（APPOINT_FVTPL_FINLIAB）  \
0                                       None                                                None                                               None
1                                       None                                                None                                               None

   资产平衡项目（ASSET_BALANCE） 资产其他项目（ASSET_OTHER） 拟分配现金股利（ASSIGN_CASH_DIVIDEND） 可供出售金融资产（AVAILABLE_SALE_FINASSET） 应付债券（BOND_PAYABLE） 拆入资金（BORROW_FUND）  \
0                    0.0                None                          None                              None               None              None
1                    0.0                None                          None                              None               None              None

   买入返售金融资产（BUY_RESALE_FINASSET）  资本公积（CAPITAL_RESERVE）     在建工程（CIP） 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET（未核实） 合同资产（CONTRACT_ASSET）  合同负债（CONTRACT_LIAB）  \
0                   8.879708e+09           1.577095e+06  2.471886e+09                                   None                 None         8.006740e+09
1                   7.220311e+09           1.374964e+09  2.149620e+09                                   None                 None         9.592453e+09

  外币报表折算差额（CONVERT_DIFF）  债权投资（CREDITOR_INVEST）  流动资产平衡项目（CURRENT_ASSET_BALANCE） 流动资产其他项目（CURRENT_ASSET_OTHER）  流动负债平衡项目（CURRENT_LIAB_BALANCE）  \
0                   None           1.113032e+09                              0.0                          None                             0.0
1                   None           1.515174e+09                              0.0                          None                             0.0

  流动负债其他项目（CURRENT_LIAB_OTHER） 递延收益（DEFER_INCOME） 上游列名 DEFER_INCOME_1YEAR（未核实）  递延所得税资产（DEFER_TAX_ASSET）  递延所得税负债（DEFER_TAX_LIAB） 衍生金融资产（DERIVE_FINASSET）  \
0                         None               None                         None              6.602469e+09             7.560835e+07                    None
1                         None               None                         None              5.520007e+09             1.033678e+08                    None

  衍生金融负债（DERIVE_FINLIAB）  开发支出（DEVELOP_EXPENSE） 上游列名 DIV_HOLDSALE_ASSET（未核实） 上游列名 DIV_HOLDSALE_LIAB（未核实） 其中:应付股利（DIVIDEND_PAYABLE） 其中:应收股利（DIVIDEND_RECE）  \
0                   None           1.170100e+08                         None                        None                      None                   None
1                   None           9.852288e+07                         None                        None                      None                   None

   股东权益平衡项目（EQUITY_BALANCE） 股东权益其他项目（EQUITY_OTHER） 应收出口退税（EXPORT_REFUND_RECE） 应付手续费及佣金（FEE_COMMISSION_PAYABLE） 融出资金（FIN_FUND）  应收款项融资（FINANCE_RECE）  \
0                       0.0                   None                       None                             None           None          4.457064e+09
1                       0.0                   None                       None                             None           None                  None

   固定资产（FIXED_ASSET） 固定资产清理（FIXED_ASSET_DISPOSAL） 以公允价值计量且其变动计入其他综合收益的金融资产（FVTOCI_FINASSET） 以公允价值计量且其变动计入其他综合收益的金融资产（非流动）（FVTOCI_NCFINASSET）  \
0       2.248812e+10                         None                                      None                                             None
1       2.187145e+10                         None                                      None                                             None

  以公允价值计量且其变动计入当期损益的金融资产（FVTPL_FINASSET） 以公允价值计量且其变动计入当期损益的金融负债（FVTPL_FINLIAB）  一般风险准备（GENERAL_RISK_RESERVE） 商誉（GOODWILL） 持有至到期投资（HOLD_MATURITY_INVEST）  \
0                                   None                                  None                  1.061530e+09         None                          None
1                                   None                                  None                  1.061530e+09         None                          None

  持有待售资产（HOLDSALE_ASSET） 持有待售负债（HOLDSALE_LIAB） 保险合同准备金（INSURANCE_CONTRACT_RESERVE）  无形资产（INTANGIBLE_ASSET） 其中:应付利息（INTEREST_PAYABLE） 其中:应收利息（INTEREST_RECE）  \
0                   None                  None                                None            8.685619e+09                      None                   None
1                   None                  None                                None            8.850206e+09                      None                   None

  内部应付款（INTERNAL_PAYABLE） 内部应收款（INTERNAL_RECE）  存货（INVENTORY）  投资性房地产（INVEST_REALESTATE）  租赁负债（LEASE_LIAB）  拆出资金（LEND_FUND）  负债平衡项目（LIAB_BALANCE）  \
0                    None                 None   6.142742e+10                 3108042.56      1.895049e+08     9.909619e+10                   0.0
1                    None                 None   5.434329e+10                 7625167.83      3.139064e+08     1.271873e+11                   0.0

  负债及股东权益平衡项目（LIAB_EQUITY_BALANCE） 负债和股东权益其他项目（LIAB_EQUITY_OTHER） 负债其他项目（LIAB_OTHER）  发放贷款及垫款（LOAN_ADVANCE） 向中央银行借款（LOAN_PBC）  长期股权投资（LONG_EQUITY_INVEST）  \
0                             None                           None               None           1.553537e+09              None                1.471819e+08
1                             None                           None               None           2.381228e+09              None                        None

  长期借款（LONG_LOAN） 长期应付款（LONG_PAYABLE）  长期待摊费用（LONG_PREPAID_EXPENSE） 长期应收款（LONG_RECE） 长期应付职工薪酬（LONG_STAFFSALARY_PAYABLE）  少数股东权益（MINORITY_EQUITY）  \
0            None                None                  1.353246e+08             None                               None             9.321443e+09
1            None                None                  1.521059e+08             None                               None             8.905331e+09

   货币资金（MONETARYFUNDS）  一年内到期的非流动资产（NONCURRENT_ASSET_1YEAR）  非流动资产平衡项目（NONCURRENT_ASSET_BALANCE） 非流动资产其他项目（NONCURRENT_ASSET_OTHER）  \
0         5.169061e+10                         2.687111e+10                                  0.0                              None
1         5.929582e+10                         1.210960e+09                                  0.0                              None

   一年内到期的非流动负债（NONCURRENT_LIAB_1YEAR）  非流动负债平衡项目（NONCURRENT_LIAB_BALANCE） 非流动负债其他项目（NONCURRENT_LIAB_OTHER）  应付票据及应付账款（NOTE_ACCOUNTS_PAYABLE）  \
0                        4.420624e+07                                 0.0                             None                      4.007309e+09
1                        1.119511e+08                                 0.0                             None                      3.514969e+09

   应收票据及应收账款（NOTE_ACCOUNTS_RECE） 其中:应付票据（NOTE_PAYABLE）  其中:应收票据（NOTE_RECE） 油气资产（OIL_GAS_ASSET）  其他综合收益（OTHER_COMPRE_INCOME）  其他债权投资（OTHER_CREDITOR_INVEST）  \
0                   2.609048e+06                  None                None                None                  -5778843.62                   3.496539e+09
1                   2.003382e+09                  None        1.984408e+09                None                  -9916224.69                           None

   其他流动资产（OTHER_CURRENT_ASSET）  其他流动负债（OTHER_CURRENT_LIAB） 其他权益工具投资（OTHER_EQUITY_INVEST） 其中:其他权益工具（OTHER_EQUITY_OTHER） 其他权益工具（OTHER_EQUITY_TOOL）  \
0                 5.102701e+07                9.949597e+08                          None                          None                      None
1                 1.601766e+08                1.222694e+09                          None                          None                      None

   其他非流动资产（OTHER_NONCURRENT_ASSET）  其他非流动金融资产（OTHER_NONCURRENT_FINASSET） 其他非流动负债（OTHER_NONCURRENT_LIAB） 其中:其他应付款（OTHER_PAYABLE） 其中:其他应收款（OTHER_RECE）  \
0                     1.754730e+08                          4.105142e+09                           None                    None                 None
1                     2.323958e+08                          4.028979e+09                           None                    None                 None

   归属于母公司股东权益平衡项目（PARENT_EQUITY_BALANCE） 归属于母公司股东权益其他项目（PARENT_EQUITY_OTHER） 其中:永续债（PERPETUAL_BOND） 其中:永续债（PERPETUAL_BOND_PAYBALE）  \
0                                    0.0                                None                   None                           None
1                                    0.0                                None                   None                           None

  预计流动负债（PREDICT_CURRENT_LIAB） 预计负债（PREDICT_LIAB） 其中:优先股（PREFERRED_SHARES） 其中:优先股(应付债券)（PREFERRED_SHARES_PAYBALE） 应收保费（PREMIUM_RECE）  预付款项（PREPAYMENT）  \
0                         None               None                     None                                   None               None        6637314.31
1                         None               None                     None                                   None               None       26975033.20

  生产性生物资产（PRODUCTIVE_BIOLOGY_ASSET） 工程物资（PROJECT_MATERIAL） 应收分保合同准备金（RC_RESERVE_RECE） 应付分保账款（REINSURE_PAYABLE） 应收分保账款（REINSURE_RECE）  \
0                              None                   None                       None                     None                  None
1                              None                   None                       None                     None                  None

  卖出回购金融资产款（SELL_REPO_FINASSET） 结算备付金（SETTLE_EXCESS_RESERVE）  实收资本（或股本）（SHARE_CAPITAL） 应付短期债券（SHORT_BOND_PAYABLE） 应付短期融资款（SHORT_FIN_PAYABLE） 短期借款（SHORT_LOAN）  \
0                          None                         None              1.252270e+09                       None                       None             None
1                          None                         None              1.256198e+09                       None                       None             None

  专项应付款（SPECIAL_PAYABLE） 专项储备（SPECIAL_RESERVE）  应付职工薪酬（STAFF_SALARY_PAYABLE） 应收补贴款（SUBSIDY_RECE）  盈余公积（SURPLUS_RESERVE）  应交税费（TAX_PAYABLE）  \
0                   None                  None                  5.523447e+09                None           5.054318e+10       7.697170e+09
1                   None                  None                  5.824371e+09                None           4.663579e+10       7.717687e+09

   资产总计（TOTAL_ASSETS）  流动资产合计（TOTAL_CURRENT_ASSETS）  流动负债合计（TOTAL_CURRENT_LIAB）  股东权益合计（TOTAL_EQUITY）  负债和股东权益总计（TOTAL_LIAB_EQUITY）  负债合计（TOTAL_LIABILITIES）  \
0        3.038348e+11                  2.525187e+11                4.961048e+10          2.539593e+11                  3.038348e+11             4.987559e+10
1        2.989446e+11                  2.517267e+11                5.651599e+10          2.420113e+11                  2.989446e+11             5.693326e+10

   非流动资产合计（TOTAL_NONCURRENT_ASSETS）  非流动负债合计（TOTAL_NONCURRENT_LIAB）  其他应付款合计（TOTAL_OTHER_PAYABLE）  其他应收款合计（TOTAL_OTHER_RECE）  \
0                      5.131618e+10                    2.651133e+08                  5.298261e+09                36281302.94
1                      4.721791e+10                    4.172742e+08                  5.429007e+09                29955673.47

   归属于母公司股东权益总计（TOTAL_PARENT_EQUITY） 其中:交易性金融资产（TRADE_FINASSET）  交易性金融资产（TRADE_FINASSET_NOTFVTPL） 其中:交易性金融负债（TRADE_FINLIAB） 交易性金融负债（TRADE_FINLIAB_NOTFVTPL）  \
0                       2.446378e+11                       None                              None                      None                            None
1                       2.331060e+11                       None                       248513280.0                      None                            None

   减:库存股（TREASURY_SHARES）  未分配利润（UNASSIGN_RPOFIT） 未确定的投资损失（UNCONFIRM_INVEST_LOSS）  使用权资产（USERIGHT_ASSET）  上游列名 ACCEPT_DEPOSIT_INTERBANK_YOY（未核实）  \
0            1.201126e+08            1.919051e+11                            None           2.217382e+08                              -21.921421
1                    None            1.827874e+11                            None           4.105942e+08                               91.972017

   其中:应付账款（ACCOUNTS_PAYABLE_YOY）  其中:应收账款（ACCOUNTS_RECE_YOY） 上游列名 ACCRUED_EXPENSE_YOY（未核实） 预收款项（ADVANCE_RECEIVABLES_YOY） 代理买卖证券款（AGENT_TRADE_SECURITY_YOY）  \
0                      14.006945                  -86.249489                          None                          None                              None
1                      13.639370                  -68.571938                          None                          None                              None

  代理承销证券款（AGENT_UNDERWRITE_SECURITY_YOY） 以摊余成本计量的金融资产（AMORTIZE_COST_FINASSET_YOY） 以摊余成本计量的金融负债（AMORTIZE_COST_FINLIAB_YOY）  \
0                                   None                                     None                                    None
1                                   None                                     None                                    None

  以摊余成本计量的金融资产（非流动）（AMORTIZE_COST_NCFINASSET_YOY） 以摊余成本计量的金融负债（非流动）（AMORTIZE_COST_NCFINLIAB_YOY） 其中:指定以公允价值计量且其变动计入当期损益的金融资产（APPOINT_FVTPL_FINASSET_YOY）  \
0                                            None                                           None                                                    None
1                                            None                                           None                                                    None

  其中:指定以公允价值计量且其变动计入当期损益的金融负债（APPOINT_FVTPL_FINLIAB_YOY） 资产平衡项目（ASSET_BALANCE_YOY） 资产其他项目（ASSET_OTHER_YOY） 拟分配现金股利（ASSIGN_CASH_DIVIDEND_YOY）  \
0                                                   None                      None                    None                              None
1                                                   None                      None                    None                              None

  可供出售金融资产（AVAILABLE_SALE_FINASSET_YOY） 应付债券（BOND_PAYABLE_YOY） 拆入资金（BORROW_FUND_YOY）  买入返售金融资产（BUY_RESALE_FINASSET_YOY）  资本公积（CAPITAL_RESERVE_YOY）  \
0                                  None                   None                  None                          22.982355                 -99.885299
1                                  None                   None                  None                         106.009128                   0.000000

   在建工程（CIP_YOY） 上游列名 CONSUMPTIVE_BIOLOGICAL_ASSET_YOY（未核实） 合同资产（CONTRACT_ASSET_YOY）  合同负债（CONTRACT_LIAB_YOY） 外币报表折算差额（CONVERT_DIFF_YOY）  \
0      14.991771                                       None                     None               -16.530842                       None
1       0.568675                                       None                     None               -32.092462                       None

   债权投资（CREDITOR_INVEST_YOY） 流动资产平衡项目（CURRENT_ASSET_BALANCE_YOY） 流动资产其他项目（CURRENT_ASSET_OTHER_YOY） 流动负债平衡项目（CURRENT_LIAB_BALANCE_YOY）  \
0                 -26.540973                                None                              None                               None
1                 -71.535340                                None                              None                               None

  流动负债其他项目（CURRENT_LIAB_OTHER_YOY） 上游列名 DEFER_INCOME_1YEAR_YOY（未核实） 递延收益（DEFER_INCOME_YOY）  递延所得税资产（DEFER_TAX_ASSET_YOY）  递延所得税负债（DEFER_TAX_LIAB_YOY）  \
0                             None                             None                   None                     19.609800                   -26.854999
1                             None                             None                   None                     18.814908                    30.939642

  衍生金融资产（DERIVE_FINASSET_YOY） 衍生金融负债（DERIVE_FINLIAB_YOY）  开发支出（DEVELOP_EXPENSE_YOY） 上游列名 DIV_HOLDSALE_ASSET_YOY（未核实） 上游列名 DIV_HOLDSALE_LIAB_YOY（未核实）  \
0                        None                       None                  18.764276                             None                            None
1                        None                       None                 -54.809244                             None                            None

  其中:应付股利（DIVIDEND_PAYABLE_YOY） 其中:应收股利（DIVIDEND_RECE_YOY） 股东权益平衡项目（EQUITY_BALANCE_YOY） 股东权益其他项目（EQUITY_OTHER_YOY） 应收出口退税（EXPORT_REFUND_RECE_YOY）  \
0                          None                       None                         None                       None                           None
1                          None                       None                         None                       None                           None

  应付手续费及佣金（FEE_COMMISSION_PAYABLE_YOY） 融出资金（FIN_FUND_YOY） 应收款项融资（FINANCE_RECE_YOY） 固定资产清理（FIXED_ASSET_DISPOSAL_YOY）  固定资产（FIXED_ASSET_YOY）  \
0                                 None               None                     None                             None               2.819546
1                                 None               None                     None                             None               9.855535

  以公允价值计量且其变动计入其他综合收益的金融资产（FVTOCI_FINASSET_YOY） 以公允价值计量且其变动计入其他综合收益的金融资产（非流动）（FVTOCI_NCFINASSET_YOY） 以公允价值计量且其变动计入当期损益的金融资产（FVTPL_FINASSET_YOY）  \
0                                          None                                                 None                                       None
1                                          None                                                 None                                       None

  以公允价值计量且其变动计入当期损益的金融负债（FVTPL_FINLIAB_YOY）  一般风险准备（GENERAL_RISK_RESERVE_YOY） 商誉（GOODWILL_YOY） 持有至到期投资（HOLD_MATURITY_INVEST_YOY） 持有待售资产（HOLDSALE_ASSET_YOY）  \
0                                      None                               0.0             None                              None                       None
1                                      None                               0.0             None                              None                       None

  持有待售负债（HOLDSALE_LIAB_YOY） 保险合同准备金（INSURANCE_CONTRACT_RESERVE_YOY）  无形资产（INTANGIBLE_ASSET_YOY） 其中:应付利息（INTEREST_PAYABLE_YOY） 其中:应收利息（INTEREST_RECE_YOY）  \
0                      None                                    None                   -1.859698                          None                       None
1                      None                                    None                    3.242299                          None                       None

  内部应付款（INTERNAL_PAYABLE_YOY） 内部应收款（INTERNAL_RECE_YOY）  存货（INVENTORY_YOY）  投资性房地产（INVEST_REALESTATE_YOY）  租赁负债（LEASE_LIAB_YOY）  拆出资金（LEND_FUND_YOY）  \
0                        None                     None          13.035901                     -59.239683            -39.630115           -22.086409
1                        None                     None          17.030405                      84.247537             17.728341            20.495188

  负债平衡项目（LIAB_BALANCE_YOY） 负债及股东权益平衡项目（LIAB_EQUITY_BALANCE_YOY） 负债和股东权益其他项目（LIAB_EQUITY_OTHER_YOY） 负债其他项目（LIAB_OTHER_YOY）  发放贷款及垫款（LOAN_ADVANCE_YOY）  \
0                     None                                 None                               None                   None                 -34.759022
1                     None                                 None                               None                   None                  11.751837

  向中央银行借款（LOAN_PBC_YOY） 长期股权投资（LONG_EQUITY_INVEST_YOY） 长期借款（LONG_LOAN_YOY） 长期应付款（LONG_PAYABLE_YOY）  长期待摊费用（LONG_PREPAID_EXPENSE_YOY） 长期应收款（LONG_RECE_YOY）  \
0                  None                           None                None                    None                        -11.032685                 None
1                  None                           None                None                    None                         -4.968783                 None

  长期应付职工薪酬（LONG_STAFFSALARY_PAYABLE_YOY）  少数股东权益（MINORITY_EQUITY_YOY）  货币资金（MONETARYFUNDS_YOY）  一年内到期的非流动资产（NONCURRENT_ASSET_1YEAR_YOY）  \
0                                   None                     4.672619               -12.825882                              2118.993111
1                                   None                    11.485288               -14.151287                                     None

  非流动资产平衡项目（NONCURRENT_ASSET_BALANCE_YOY） 非流动资产其他项目（NONCURRENT_ASSET_OTHER_YOY）  一年内到期的非流动负债（NONCURRENT_LIAB_1YEAR_YOY）  \
0                                    None                                  None                              -60.512909
1                                    None                                  None                               96.216543

  非流动负债平衡项目（NONCURRENT_LIAB_BALANCE_YOY） 非流动负债其他项目（NONCURRENT_LIAB_OTHER_YOY）  应付票据及应付账款（NOTE_ACCOUNTS_PAYABLE_YOY）  应收票据及应收账款（NOTE_ACCOUNTS_RECE_YOY）  \
0                                   None                                 None                             14.006945                         -99.869768
1                                   None                                 None                             13.639370                        2596.093495

  其中:应付票据（NOTE_PAYABLE_YOY）  其中:应收票据（NOTE_RECE_YOY） 油气资产（OIL_GAS_ASSET_YOY）  其他综合收益（OTHER_COMPRE_INCOME_YOY） 其他债权投资（OTHER_CREDITOR_INVEST_YOY）  \
0                      None                    None                    None                        41.723349                              None
1                      None            14142.053416                    None                       -63.587437                              None

   其他流动资产（OTHER_CURRENT_ASSET_YOY）  其他流动负债（OTHER_CURRENT_LIAB_YOY） 其他权益工具投资（OTHER_EQUITY_INVEST_YOY） 其中:其他权益工具（OTHER_EQUITY_OTHER_YOY）  \
0                       -68.143277                      -18.625603                              None                              None
1                       124.324677                      -32.911104                              None                              None

  其他权益工具（OTHER_EQUITY_TOOL_YOY）  其他非流动资产（OTHER_NONCURRENT_ASSET_YOY）  其他非流动金融资产（OTHER_NONCURRENT_FINASSET_YOY） 其他非流动负债（OTHER_NONCURRENT_LIAB_YOY）  \
0                          None                           -24.493916                                  1.890370                               None
1                          None                           112.110624                                  0.663073                               None

  其中:其他应付款（OTHER_PAYABLE_YOY） 其中:其他应收款（OTHER_RECE_YOY） 归属于母公司股东权益平衡项目（PARENT_EQUITY_BALANCE_YOY） 归属于母公司股东权益其他项目（PARENT_EQUITY_OTHER_YOY）  \
0                        None                     None                                      None                                    None
1                        None                     None                                      None                                    None

  其中:永续债（PERPETUAL_BOND_PAYBALE_YOY） 其中:永续债（PERPETUAL_BOND_YOY） 预计流动负债（PREDICT_CURRENT_LIAB_YOY） 预计负债（PREDICT_LIAB_YOY）  \
0                               None                       None                             None                   None
1                               None                       None                             None                   None

  其中:优先股(应付债券)（PREFERRED_SHARES_PAYBALE_YOY） 其中:优先股（PREFERRED_SHARES_YOY） 应收保费（PREMIUM_RECE_YOY）  预付款项（PREPAYMENT_YOY） 生产性生物资产（PRODUCTIVE_BIOLOGY_ASSET_YOY）  \
0                                       None                         None                   None            -75.394602                                  None
1                                       None                         None                   None            -22.003915                                  None

  工程物资（PROJECT_MATERIAL_YOY） 应收分保合同准备金（RC_RESERVE_RECE_YOY） 应付分保账款（REINSURE_PAYABLE_YOY） 应收分保账款（REINSURE_RECE_YOY） 卖出回购金融资产款（SELL_REPO_FINASSET_YOY）  \
0                       None                           None                         None                      None                              None
1                       None                           None                         None                      None                              None

  结算备付金（SETTLE_EXCESS_RESERVE_YOY）  实收资本（或股本）（SHARE_CAPITAL_YOY） 应付短期债券（SHORT_BOND_PAYABLE_YOY） 应付短期融资款（SHORT_FIN_PAYABLE_YOY） 短期借款（SHORT_LOAN_YOY）  \
0                             None                     -0.312657                           None                           None                 None
1                             None                      0.000000                           None                           None                 None

  专项应付款（SPECIAL_PAYABLE_YOY） 专项储备（SPECIAL_RESERVE_YOY）  应付职工薪酬（STAFF_SALARY_PAYABLE_YOY） 应收补贴款（SUBSIDY_RECE_YOY）  盈余公积（SURPLUS_RESERVE_YOY）  \
0                       None                      None                         -5.166639                    None                   8.378507
1                       None                      None                          7.820369                    None                  19.582750

   应交税费（TAX_PAYABLE_YOY）  资产总计（TOTAL_ASSETS_YOY）  流动资产合计（TOTAL_CURRENT_ASSETS_YOY）  流动负债合计（TOTAL_CURRENT_LIAB_YOY）  股东权益合计（TOTAL_EQUITY_YOY）  \
0               -0.26584                1.635843                          0.314622                      -12.218690                  4.936934
1               11.05122                9.624112                         11.792805                       16.054954                  8.206714

   负债和股东权益总计（TOTAL_LIAB_EQUITY_YOY）  负债合计（TOTAL_LIABILITIES_YOY）  非流动资产合计（TOTAL_NONCURRENT_ASSETS_YOY）  非流动负债合计（TOTAL_NONCURRENT_LIAB_YOY）  \
0                          1.635843                   -12.396399                              8.679496                          -36.465445
1                          9.624112                    16.088011                             -0.650653                           20.746290

   其他应付款合计（TOTAL_OTHER_PAYABLE_YOY）  其他应收款合计（TOTAL_OTHER_RECE_YOY）  归属于母公司股东权益总计（TOTAL_PARENT_EQUITY_YOY）  交易性金融资产（TRADE_FINASSET_NOTFVTPL_YOY）  \
0                         -2.408275                      21.116632                               4.947032                                  None
1                          4.140945                       8.921375                               8.085282                            -37.982081

  其中:交易性金融资产（TRADE_FINASSET_YOY） 交易性金融负债（TRADE_FINLIAB_NOTFVTPL_YOY） 其中:交易性金融负债（TRADE_FINLIAB_YOY） 减:库存股（TREASURY_SHARES_YOY）  未分配利润（UNASSIGN_RPOFIT_YOY）  \
0                           None                                None                          None                       None                    4.988163
1                           None                                None                          None                       None                    5.667740

  未确定的投资损失（UNCONFIRM_INVEST_LOSS_YOY）  使用权资产（USERIGHT_ASSET_YOY） 审计意见(境内) 审计意见(境外) 上游列名 LISTING_STATE（未核实） 现金及存放中央银行款项（CASH_DEPOSIT_PBC）  \
0                                None                 -45.995769     None     None                       0                          None
1                                None                  30.676959     None     None                       0                          None

  存放同业款项（DEPOSIT_INTERBANK） 贵金属（PRECIOUS_METAL） 应收款项类投资（INVEST_RECE） 对子公司的投资（INVEST_SUBSIDIARY） 对联营和合营企业的投资（INVEST_JOINT） 待处理抵债资产（PEND_MORTGAGE_ASSET）  \
0                      None                None                 None                       None                      None                         None
1                      None                None                 None                       None                      None                         None

  减:抵债资产减值准备（MORTGAGE_ASSET_IMPAIRMENT） 待处理抵债资产净额（NET_PENDMORTGAGE_ASSET） 其他资产（OTHER_ASSET） 同业及其他金融机构存放款项（IOFI_DEPOSIT） 吸收存款（ACCEPT_DEPOSIT）  \
0                                  None                              None              None                        None                 None
1                                  None                              None              None                        None                 None

  汇出汇款（OUTWARD_REMIT） 存款证及应付票据（CD_NOTE_PAYABLE） 其中:存款证（DEPOSIT_CERTIFICATE） 其中:应付次级债券（SUBBOND_PAYABLE） 其他负债（OTHER_LIAB） 投资重估储备（INVEST_REVALUE_RESERVE）  \
0                None                      None                        None                       None             None                           None
1                None                      None                        None                       None             None                           None

  套期储备（HEDGE_RESERVE） 其中:建议分派股利（ADVICE_ASSIGN_DIVIDEND） 上游列名 AGENT_BUSINESS_ASSET（未核实） 上游列名 AGENT_BUSINESS_LIAB（未核实） 现金及存放中央银行款项（CASH_DEPOSIT_PBC_YOY）  \
0                None                              None                           None                          None                              None
1                None                              None                           None                          None                              None

  存放同业款项（DEPOSIT_INTERBANK_YOY） 贵金属（PRECIOUS_METAL_YOY） 应收款项类投资（INVEST_RECE_YOY） 对子公司的投资（INVEST_SUBSIDIARY_YOY） 对联营和合营企业的投资（INVEST_JOINT_YOY）  \
0                          None                    None                     None                           None                          None
1                          None                    None                     None                           None                          None

  待处理抵债资产（PEND_MORTGAGE_ASSET_YOY） 减:抵债资产减值准备（MORTGAGE_ASSET_IMPAIRMENT_YOY） 待处理抵债资产净额（NET_PENDMORTGAGE_ASSET_YOY） 其他资产（OTHER_ASSET_YOY）  \
0                             None                                      None                                  None                  None
1                             None                                      None                                  None                  None

  同业及其他金融机构存放款项（IOFI_DEPOSIT_YOY） 吸收存款（ACCEPT_DEPOSIT_YOY） 汇出汇款（OUTWARD_REMIT_YOY） 存款证及应付票据（CD_NOTE_PAYABLE_YOY） 其中:存款证（DEPOSIT_CERTIFICATE_YOY）  \
0                            None                     None                    None                          None                            None
1                            None                     None                    None                          None                            None

  其中:应付次级债券（SUBBOND_PAYABLE_YOY） 其他负债（OTHER_LIAB_YOY） 投资重估储备（INVEST_REVALUE_RESERVE_YOY） 套期储备（HEDGE_RESERVE_YOY） 其中:建议分派股利（ADVICE_ASSIGN_DIVIDEND_YOY）  \
0                           None                 None                               None                    None                                  None
1                           None                 None                               None                    None                                  None

  上游列名 AGENT_BUSINESS_ASSET_YOY（未核实） 上游列名 AGENT_BUSINESS_LIAB_YOY（未核实） 其中:客户资金存款（CUSTOMER_DEPOSIT） 其中:客户信用资金存款（CUSTOMER_CREDIT_DEPOSIT）  \
0                               None                              None                        None                                 None
1                               None                              None                        None                                 None

  其中:客户备付金（CUSTOMER_EXCESS_RESERVE） 其中:信用备付金（CREDIT_EXCESS_RESERVE） 融出证券（FIN_SECURITY） 应收款项（RECEIVABLES） 存出保证金（REFUND_DEPOSIT_PAY） 其中:交易席位费（TRADE_SEAT_FEE）  \
0                              None                            None               None              None                      None                     None
1                              None                            None               None              None                      None                     None

  其中:质押借款（PLEDGE_LOAN） 信用交易代理买卖证券款（CREDIT_AGENT_SECURITY） 交易风险准备（TRADE_RISK_RESERVE） 其中:客户资金存款（CUSTOMER_DEPOSIT_YOY） 其中:客户信用资金存款（CUSTOMER_CREDIT_DEPOSIT_YOY）  \
0                 None                               None                       None                            None                                     None
1                 None                               None                       None                            None                                     None

  其中:客户备付金（CUSTOMER_EXCESS_RESERVE_YOY） 其中:信用备付金（CREDIT_EXCESS_RESERVE_YOY） 融出证券（FIN_SECURITY_YOY） 应收款项（RECEIVABLES_YOY） 存出保证金（REFUND_DEPOSIT_PAY_YOY）  \
0                                  None                                None                   None                  None                          None
1                                  None                                None                   None                  None                          None

  其中:交易席位费（TRADE_SEAT_FEE_YOY） 其中:质押借款（PLEDGE_LOAN_YOY） 信用交易代理买卖证券款（CREDIT_AGENT_SECURITY_YOY） 交易风险准备（TRADE_RISK_RESERVE_YOY） 预收保费（ADVANCE_PREMIUM）  \
0                         None                     None                                   None                           None                  None
1                         None                     None                                   None                           None                  None

  预收账款（ADVANCE_RECE） 应付赔付款（COMPENSATE_PAYABLE） 债权计划投资（CREDITOR_PLAN_INVEST） 其中:长期健康险责任准备金（HD_RESERVE） 独立账户资产（IND_ACC_ASSET） 独立账户负债（IND_ACC_LIAB）  \
0               None                      None                         None                      None                  None                 None
1               None                      None                         None                      None                  None                 None

  保户储金及投资款（INSURED_DEPOSIT_INVEST） 保户质押贷款（INSURED_PLEDGE_LOAN） 其中:寿险责任准备金（LD_RESERVE） 应付保单红利（POLICY_BONUS_PAYABLE） 存出资本保证金（REFUND_CAPITAL_DEPOSIT）  \
0                             None                        None                   None                         None                            None
1                             None                        None                   None                         None                            None

  存入保证金（REFUND_DEPOSIT_RECE） 其中:应收分保长期健康险责任准备金（RHD_RESERVE_RECE） 其中:应收分保寿险责任准备金（RLD_RESERVE_RECE） 其中:应收分保未决赔偿准备金（RUC_RESERVE_RECE）  \
0                       None                                None                             None                             None
1                       None                                None                             None                             None

  其中:应收分保未到期责任准备金（RUD_RESERVE_RECE） 定期存款（TIME_DEPOSIT） 其中:未决赔款准备金（UC_RESERVE） 其中:未到期责任准备金（UD_RESERVE） 预收保费（ADVANCE_PREMIUM_YOY） 预收账款（ADVANCE_RECE_YOY）  \
0                              None               None                   None                    None                      None                   None
1                              None               None                   None                    None                      None                   None

  应付赔付款（COMPENSATE_PAYABLE_YOY） 债权计划投资（CREDITOR_PLAN_INVEST_YOY） 其中:长期健康险责任准备金（HD_RESERVE_YOY） 独立账户资产（IND_ACC_ASSET_YOY） 独立账户负债（IND_ACC_LIAB_YOY）  \
0                          None                             None                          None                      None                     None
1                          None                             None                          None                      None                     None

  保户储金及投资款（INSURED_DEPOSIT_INVEST_YOY） 保户质押贷款（INSURED_PLEDGE_LOAN_YOY） 其中:寿险责任准备金（LD_RESERVE_YOY） 应付保单红利（POLICY_BONUS_PAYABLE_YOY）  \
0                                 None                            None                       None                             None
1                                 None                            None                       None                             None

  存出资本保证金（REFUND_CAPITAL_DEPOSIT_YOY） 存入保证金（REFUND_DEPOSIT_RECE_YOY） 其中:应收分保长期健康险责任准备金（RHD_RESERVE_RECE_YOY） 其中:应收分保寿险责任准备金（RLD_RESERVE_RECE_YOY）  \
0                                None                           None                                    None                                 None
1                                None                           None                                    None                                 None

  其中:应收分保未决赔偿准备金（RUC_RESERVE_RECE_YOY） 其中:应收分保未到期责任准备金（RUD_RESERVE_RECE_YOY） 上游列名 SUBROGATION_RECE（未核实） 上游列名 SUBROGATION_RECE_YOY（未核实） 定期存款（TIME_DEPOSIT_YOY）  \
0                                 None                                  None                       None                           None                   None
1                                 None                                  None                       None                           None                   None

  其中:未决赔款准备金（UC_RESERVE_YOY） 其中:未到期责任准备金（UD_RESERVE_YOY） 上游列名 OSOOPINION_TYPE（未核实）
0                       None                        None                      None
1                       None                        None                      None
```
