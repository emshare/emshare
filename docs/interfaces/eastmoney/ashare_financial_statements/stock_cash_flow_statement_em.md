# A 股完整现金流量表接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_cash_flow_statement/stock_cash_flow_statement_em.py`

## 接口名称

`stock_cash_flow_statement_em` / `df_stock_cash_flow_statement_em`：单只 A 股 F10 完整现金流量表；report / yearly 使用 GCASHFLOW 等数据中心报表，quarterly 使用旧版 xjllbAjaxNew 单季接口

## 目标地址

- <https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600519#/cwfx/xjllb>

## 描述

数据来自东方财富 F10 财务分析的完整现金流量表。`report` / `yearly` 按 `ORG_TYPE` 选择数据中心报表：通用企业 `RPT_F10_FINANCE_GCASHFLOW`、银行 `RPT_F10_FINANCE_BCASHFLOW`、证券 `RPT_F10_FINANCE_SCASHFLOW`、保险 `RPT_F10_FINANCE_ICASHFLOW`。`quarterly` 使用旧版 F10 接口 `xjllbDateAjaxNew` 取报告期列表，再按 5 个日期一批请求 `xjllbAjaxNew`；这是因为数据中心 `RPT_F10_FINANCE_GCASHFLOWQC` 对通用企业持续返回 `9701`，无法作为可用数据源。

返回 `DataRecordPage`。`report` / `yearly` 共用 470 列跨行业并集；`quarterly` 使用 675 列单季字段集。字段名沿用上游列名。退市股票使用 `report`，由通用企业报表返回历史报告期。

## dataset 与条件

| dataset | 含义 | 字段与时间 |
| --- | --- | --- |
| `report` | 按报告期 | 返回全部季末报告期；经营、投资、筹资现金流为年初至报告期末累计值 |
| `yearly` | 按年度 | 仅年报报告期，即 `12-31` 报告期 |
| `quarterly` | 按单季度 | 旧版 F10 单季接口，现金流为单季值；与报告期累计口径不可混用 |

`start_date` / `end_date` 按 `REPORT_DATE` 筛选，使用 `YYYYMMDD`，包含两端。两端留空取该股票上游现存的全部历史；只给起始日取到北京时间今天；只给结束日只查该日。`company_type` 为 `auto` 时先查 `RPT_F10_FINANCE_MAINFINADATA` 的 `ORG_TYPE`；探测无数据时按通用企业处理。未知 dataset、市场、非法代码、日期和错误文本参数类型在创建客户端前抛 `ValueError`。

数据中心单页 500 条，自动分页。记录身份为 `SECUCODE` 与 `REPORT_DATE`；缺页、重复页或总数漂移会整轮重取，仍不完整抛 `IncompleteReportError`。单季接口没有上游总数字段，`total` 为实际映射条数；同一报告期重复出现时抛 `IncompleteReportError`。返回空结果时保留当前 dataset 的字段和中文列。

## 字段语义与单位

字段为 F10 报表原始科目，金额字段单位为元，`*_YOY`、`*_RATIO`、`*_QOQ` 等同比或比例字段为上游百分数。字段表逐列列出中文标签；东方财富页面未展示的少数新准则字段保留上游列名并标注“未核实”。客户端不把报告期累计值拆成单季，也不把单季值累加为报告期。字段语义验收状态与未核实字段清单见 [交付记录](../../../f10-statements-acceptance-2026-12-09.md)。

## 输入参数 `StockCashFlowStatementQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"600519"` | 6 位 A 股代码 |
| `market` | `str` | 否 | `"sh"` | 市场：sh / sz / bj |
| `dataset` | `str` | 否 | `"report"` | report 全部报告期 / yearly 仅年报 / quarterly 单季度 |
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

报表：`RPT_F10_FINANCE_{G/B/S/I}CASHFLOW`。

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
| `SALES_SERVICES` | `SALES_SERVICES` | 元 | 销售商品、提供劳务收到的现金 |
| `DEPOSIT_INTERBANK_ADD` | `DEPOSIT_INTERBANK_ADD` | 元 | 客户存款和同业存放款项净增加额 |
| `LOAN_PBC_ADD` | `LOAN_PBC_ADD` | 元 | 向中央银行借款净增加额 |
| `OFI_BF_ADD` | `OFI_BF_ADD` | 元 | 向其他金融机构拆入资金净增加额 |
| `RECEIVE_ORIGIC_PREMIUM` | `RECEIVE_ORIGIC_PREMIUM` | 元 | 收到原保险合同保费取得的现金 |
| `RECEIVE_REINSURE_NET` | `RECEIVE_REINSURE_NET` | 元 | 收到再保险业务现金净额 |
| `INSURED_INVEST_ADD` | `INSURED_INVEST_ADD` | 元 | 保户储金及投资款净增加额 |
| `DISPOSAL_TFA_ADD` | `DISPOSAL_TFA_ADD` | 元 | 处置交易性金融资产净增加额 |
| `RECEIVE_INTEREST_COMMISSION` | `RECEIVE_INTEREST_COMMISSION` | 元 | 收取利息、手续费及佣金的现金 |
| `BORROW_FUND_ADD` | `BORROW_FUND_ADD` | 元 | 拆入资金净增加额 |
| `LOAN_ADVANCE_REDUCE` | `LOAN_ADVANCE_REDUCE` | 元 | 发放贷款及垫款的净减少额 |
| `REPO_BUSINESS_ADD` | `REPO_BUSINESS_ADD` | 元 | 回购业务资金净增加额 |
| `RECEIVE_TAX_REFUND` | `RECEIVE_TAX_REFUND` | 元 | 收到的税收返还 |
| `RECEIVE_OTHER_OPERATE` | `RECEIVE_OTHER_OPERATE` | 元 | 收到其他与经营活动有关的现金 |
| `OPERATE_INFLOW_OTHER` | `OPERATE_INFLOW_OTHER` | 元 | 经营活动现金流入的其他项目 |
| `OPERATE_INFLOW_BALANCE` | `OPERATE_INFLOW_BALANCE` | 元 | 经营活动现金流入的平衡项目 |
| `TOTAL_OPERATE_INFLOW` | `TOTAL_OPERATE_INFLOW` | 元 | 经营活动现金流入小计 |
| `BUY_SERVICES` | `BUY_SERVICES` | 元 | 购买商品、接受劳务支付的现金 |
| `LOAN_ADVANCE_ADD` | `LOAN_ADVANCE_ADD` | 元 | 客户贷款及垫款净增加额 |
| `PBC_INTERBANK_ADD` | `PBC_INTERBANK_ADD` | 元 | 存放中央银行和同业款项净增加额 |
| `PAY_ORIGIC_COMPENSATE` | `PAY_ORIGIC_COMPENSATE` | 元 | 支付原保险合同赔付等款项的现金 |
| `PAY_INTEREST_COMMISSION` | `PAY_INTEREST_COMMISSION` | 元 | 支付利息、手续费及佣金的现金 |
| `PAY_POLICY_BONUS` | `PAY_POLICY_BONUS` | 元 | 支付保单红利的现金 |
| `PAY_STAFF_CASH` | `PAY_STAFF_CASH` | 元 | 支付给职工以及为职工支付的现金 |
| `PAY_ALL_TAX` | `PAY_ALL_TAX` | 元 | 支付的各项税费 |
| `PAY_OTHER_OPERATE` | `PAY_OTHER_OPERATE` | 元 | 支付其他与经营活动有关的现金 |
| `OPERATE_OUTFLOW_OTHER` | `OPERATE_OUTFLOW_OTHER` | 元 | 经营活动现金流出的其他项目 |
| `OPERATE_OUTFLOW_BALANCE` | `OPERATE_OUTFLOW_BALANCE` | 元 | 经营活动现金流出的平衡项目 |
| `TOTAL_OPERATE_OUTFLOW` | `TOTAL_OPERATE_OUTFLOW` | 元 | 经营活动现金流出小计 |
| `OPERATE_NETCASH_OTHER` | `OPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCE` | `OPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATE` | `NETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `WITHDRAW_INVEST` | `WITHDRAW_INVEST` | 元 | 收回投资收到的现金 |
| `RECEIVE_INVEST_INCOME` | `RECEIVE_INVEST_INCOME` | 元 | 取得投资收益收到的现金 |
| `DISPOSAL_LONG_ASSET` | `DISPOSAL_LONG_ASSET` | 元 | 处置固定资产、无形资产和其他长期资产收回的现金净额 |
| `DISPOSAL_SUBSIDIARY_OTHER` | `DISPOSAL_SUBSIDIARY_OTHER` | 元 | 处置子公司及其他营业单位收到的现金 |
| `REDUCE_PLEDGE_TIMEDEPOSITS` | `REDUCE_PLEDGE_TIMEDEPOSITS` | 元 | 减少质押和定期存款所收到的现金 |
| `RECEIVE_OTHER_INVEST` | `RECEIVE_OTHER_INVEST` | 元 | 收到的其他与投资活动有关的现金 |
| `INVEST_INFLOW_OTHER` | `INVEST_INFLOW_OTHER` | 元 | 投资活动现金流入的其他项目 |
| `INVEST_INFLOW_BALANCE` | `INVEST_INFLOW_BALANCE` | 元 | 投资活动现金流入的平衡项目 |
| `TOTAL_INVEST_INFLOW` | `TOTAL_INVEST_INFLOW` | 元 | 投资活动现金流入小计 |
| `CONSTRUCT_LONG_ASSET` | `CONSTRUCT_LONG_ASSET` | 元 | 购建固定资产、无形资产和其他长期资产支付的现金 |
| `INVEST_PAY_CASH` | `INVEST_PAY_CASH` | 元 | 投资支付的现金 |
| `PLEDGE_LOAN_ADD` | `PLEDGE_LOAN_ADD` | 元 | 质押贷款净增加额 |
| `OBTAIN_SUBSIDIARY_OTHER` | `OBTAIN_SUBSIDIARY_OTHER` | 元 | 取得子公司及其他营业单位支付的现金净额 |
| `ADD_PLEDGE_TIMEDEPOSITS` | `ADD_PLEDGE_TIMEDEPOSITS` | 元 | 增加质押和定期存款所支付的现金 |
| `PAY_OTHER_INVEST` | `PAY_OTHER_INVEST` | 元 | 支付其他与投资活动有关的现金 |
| `INVEST_OUTFLOW_OTHER` | `INVEST_OUTFLOW_OTHER` | 元 | 投资活动现金流出的其他项目 |
| `INVEST_OUTFLOW_BALANCE` | `INVEST_OUTFLOW_BALANCE` | 元 | 投资活动现金流出的平衡项目 |
| `TOTAL_INVEST_OUTFLOW` | `TOTAL_INVEST_OUTFLOW` | 元 | 投资活动现金流出小计 |
| `INVEST_NETCASH_OTHER` | `INVEST_NETCASH_OTHER` | 元 | 投资活动产生的现金流量净额其他项目 |
| `INVEST_NETCASH_BALANCE` | `INVEST_NETCASH_BALANCE` | 元 | 投资活动产生的现金流量净额平衡项目 |
| `NETCASH_INVEST` | `NETCASH_INVEST` | 元 | 投资活动产生的现金流量净额 |
| `ACCEPT_INVEST_CASH` | `ACCEPT_INVEST_CASH` | 元 | 吸收投资收到的现金 |
| `SUBSIDIARY_ACCEPT_INVEST` | `SUBSIDIARY_ACCEPT_INVEST` | 元 | 其中:子公司吸收少数股东投资收到的现金 |
| `RECEIVE_LOAN_CASH` | `RECEIVE_LOAN_CASH` | 元 | 取得借款收到的现金 |
| `ISSUE_BOND` | `ISSUE_BOND` | 元 | 发行债券收到的现金 |
| `RECEIVE_OTHER_FINANCE` | `RECEIVE_OTHER_FINANCE` | 元 | 收到的其他与筹资活动有关的现金 |
| `FINANCE_INFLOW_OTHER` | `FINANCE_INFLOW_OTHER` | 元 | 筹资活动现金流入的其他项目 |
| `FINANCE_INFLOW_BALANCE` | `FINANCE_INFLOW_BALANCE` | 元 | 筹资活动现金流入的平衡项目 |
| `TOTAL_FINANCE_INFLOW` | `TOTAL_FINANCE_INFLOW` | 元 | 筹资活动现金流入小计 |
| `PAY_DEBT_CASH` | `PAY_DEBT_CASH` | 元 | 偿还债务所支付的现金 |
| `ASSIGN_DIVIDEND_PORFIT` | `ASSIGN_DIVIDEND_PORFIT` | 元 | 分配股利、利润或偿付利息支付的现金 |
| `SUBSIDIARY_PAY_DIVIDEND` | `SUBSIDIARY_PAY_DIVIDEND` | 元 | 其中:子公司支付给少数股东的股利、利润 |
| `BUY_SUBSIDIARY_EQUITY` | `BUY_SUBSIDIARY_EQUITY` | 元 | 购买子公司少数股权而支付的现金 |
| `PAY_OTHER_FINANCE` | `PAY_OTHER_FINANCE` | 元 | 支付的其他与筹资活动有关的现金 |
| `SUBSIDIARY_REDUCE_CASH` | `SUBSIDIARY_REDUCE_CASH` | 元 | 其中:子公司减资支付给少数股东的现金 |
| `FINANCE_OUTFLOW_OTHER` | `FINANCE_OUTFLOW_OTHER` | 元 | 筹资活动现金流出的其他项目 |
| `FINANCE_OUTFLOW_BALANCE` | `FINANCE_OUTFLOW_BALANCE` | 元 | 筹资活动现金流出的平衡项目 |
| `TOTAL_FINANCE_OUTFLOW` | `TOTAL_FINANCE_OUTFLOW` | 元 | 筹资活动现金流出小计 |
| `FINANCE_NETCASH_OTHER` | `FINANCE_NETCASH_OTHER` | 元 | 筹资活动产生的现金流量净额其他项目 |
| `FINANCE_NETCASH_BALANCE` | `FINANCE_NETCASH_BALANCE` | 元 | 筹资活动产生的现金流量净额平衡项目 |
| `NETCASH_FINANCE` | `NETCASH_FINANCE` | 元 | 筹资活动产生的现金流量净额 |
| `RATE_CHANGE_EFFECT` | `RATE_CHANGE_EFFECT` | 元 | 汇率变动对现金及现金等价物的影响 |
| `CCE_ADD_OTHER` | `CCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCE` | `CCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADD` | `CCE_ADD` | 元 | 现金及现金等价物净增加额 |
| `BEGIN_CCE` | `BEGIN_CCE` | 元 | 加:期初现金及现金等价物余额 |
| `END_CCE_OTHER` | `END_CCE_OTHER` | 元 | 期末现金及现金等价物余额其他项目 |
| `END_CCE_BALANCE` | `END_CCE_BALANCE` | 元 | 期末现金及现金等价物余额平衡项目 |
| `END_CCE` | `END_CCE` | 元 | 期末现金及现金等价物余额 |
| `NETPROFIT` | `NETPROFIT` | 元 | 净利润 |
| `ASSET_IMPAIRMENT` | `ASSET_IMPAIRMENT` | 元 | 资产减值准备 |
| `FA_IR_DEPR` | `FA_IR_DEPR` | 元 | 固定资产和投资性房地产折旧 |
| `OILGAS_BIOLOGY_DEPR` | `OILGAS_BIOLOGY_DEPR` | 元 | 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧 |
| `IR_DEPR` | `IR_DEPR` | 元 | 投资性房地产折旧 |
| `IA_AMORTIZE` | `IA_AMORTIZE` | 元 | 无形资产摊销 |
| `LPE_AMORTIZE` | `LPE_AMORTIZE` | 元 | 长期待摊费用摊销 |
| `DEFER_INCOME_AMORTIZE` | `DEFER_INCOME_AMORTIZE` | 元 | 递延收益摊销 |
| `PREPAID_EXPENSE_REDUCE` | `PREPAID_EXPENSE_REDUCE` | 元 | 待摊费用的减少 |
| `ACCRUED_EXPENSE_ADD` | `ACCRUED_EXPENSE_ADD` | 元 | 预提费用的增加 |
| `DISPOSAL_LONGASSET_LOSS` | `DISPOSAL_LONGASSET_LOSS` | 元 | 处置固定资产、无形资产和其他长期资产的损失 |
| `FA_SCRAP_LOSS` | `FA_SCRAP_LOSS` | 元 | 固定资产报废损失 |
| `FAIRVALUE_CHANGE_LOSS` | `FAIRVALUE_CHANGE_LOSS` | 元 | 公允价值变动损失 |
| `FINANCE_EXPENSE` | `FINANCE_EXPENSE` | 元 | 财务费用 |
| `INVEST_LOSS` | `INVEST_LOSS` | 元 | 投资损失 |
| `DEFER_TAX` | `DEFER_TAX` | 元 | 递延所得税 |
| `DT_ASSET_REDUCE` | `DT_ASSET_REDUCE` | 元 | 其中:递延所得税资产减少 |
| `DT_LIAB_ADD` | `DT_LIAB_ADD` | 元 | 递延所得税负债增加 |
| `PREDICT_LIAB_ADD` | `PREDICT_LIAB_ADD` | 元 | 预计负债的增加 |
| `INVENTORY_REDUCE` | `INVENTORY_REDUCE` | 元 | 存货的减少 |
| `OPERATE_RECE_REDUCE` | `OPERATE_RECE_REDUCE` | 元 | 经营性应收项目的减少 |
| `OPERATE_PAYABLE_ADD` | `OPERATE_PAYABLE_ADD` | 元 | 经营性应付项目的增加 |
| `OTHER` | `OTHER` | 元 | 其他 |
| `OPERATE_NETCASH_OTHERNOTE` | `OPERATE_NETCASH_OTHERNOTE` | 元 | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCENOTE` | `OPERATE_NETCASH_BALANCENOTE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATENOTE` | `NETCASH_OPERATENOTE` | 元 | 经营活动产生的现金流量净额 |
| `DEBT_TRANSFER_CAPITAL` | `DEBT_TRANSFER_CAPITAL` | 元 | 债务转为资本 |
| `CONVERT_BOND_1YEAR` | `CONVERT_BOND_1YEAR` | 元 | 一年内到期的可转换公司债券 |
| `FINLEASE_OBTAIN_FA` | `FINLEASE_OBTAIN_FA` | 元 | 融资租入固定资产 |
| `UNINVOLVE_INVESTFIN_OTHER` | `UNINVOLVE_INVESTFIN_OTHER` | 元 | 不涉及现金收支的投资和筹资活动金额其他项目 |
| `END_CASH` | `END_CASH` | 元 | 现金的期末余额 |
| `BEGIN_CASH` | `BEGIN_CASH` | 元 | 减:现金的期初余额 |
| `END_CASH_EQUIVALENTS` | `END_CASH_EQUIVALENTS` | 元 | 加:现金等价物的期末余额 |
| `BEGIN_CASH_EQUIVALENTS` | `BEGIN_CASH_EQUIVALENTS` | 元 | 减:现金等价物的期初余额 |
| `CCE_ADD_OTHERNOTE` | `CCE_ADD_OTHERNOTE` | 元 | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCENOTE` | `CCE_ADD_BALANCENOTE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADDNOTE` | `CCE_ADDNOTE` | 元 | 现金及现金等价物的净增加额 |
| `SALES_SERVICES_YOY` | `SALES_SERVICES_YOY` | % | 销售商品、提供劳务收到的现金 |
| `DEPOSIT_INTERBANK_ADD_YOY` | `DEPOSIT_INTERBANK_ADD_YOY` | % | 客户存款和同业存放款项净增加额 |
| `LOAN_PBC_ADD_YOY` | `LOAN_PBC_ADD_YOY` | % | 向中央银行借款净增加额 |
| `OFI_BF_ADD_YOY` | `OFI_BF_ADD_YOY` | % | 向其他金融机构拆入资金净增加额 |
| `RECEIVE_ORIGIC_PREMIUM_YOY` | `RECEIVE_ORIGIC_PREMIUM_YOY` | % | 收到原保险合同保费取得的现金 |
| `RECEIVE_REINSURE_NET_YOY` | `RECEIVE_REINSURE_NET_YOY` | % | 收到再保险业务现金净额 |
| `INSURED_INVEST_ADD_YOY` | `INSURED_INVEST_ADD_YOY` | % | 保户储金及投资款净增加额 |
| `DISPOSAL_TFA_ADD_YOY` | `DISPOSAL_TFA_ADD_YOY` | % | 处置交易性金融资产净增加额 |
| `RECEIVE_INTEREST_COMMISSION_YOY` | `RECEIVE_INTEREST_COMMISSION_YOY` | % | 收取利息、手续费及佣金的现金 |
| `BORROW_FUND_ADD_YOY` | `BORROW_FUND_ADD_YOY` | % | 拆入资金净增加额 |
| `LOAN_ADVANCE_REDUCE_YOY` | `LOAN_ADVANCE_REDUCE_YOY` | % | 发放贷款及垫款的净减少额 |
| `REPO_BUSINESS_ADD_YOY` | `REPO_BUSINESS_ADD_YOY` | % | 回购业务资金净增加额 |
| `RECEIVE_TAX_REFUND_YOY` | `RECEIVE_TAX_REFUND_YOY` | % | 收到的税收返还 |
| `RECEIVE_OTHER_OPERATE_YOY` | `RECEIVE_OTHER_OPERATE_YOY` | % | 收到其他与经营活动有关的现金 |
| `OPERATE_INFLOW_OTHER_YOY` | `OPERATE_INFLOW_OTHER_YOY` | % | 经营活动现金流入的其他项目 |
| `OPERATE_INFLOW_BALANCE_YOY` | `OPERATE_INFLOW_BALANCE_YOY` | % | 经营活动现金流入的平衡项目 |
| `TOTAL_OPERATE_INFLOW_YOY` | `TOTAL_OPERATE_INFLOW_YOY` | % | 经营活动现金流入小计 |
| `BUY_SERVICES_YOY` | `BUY_SERVICES_YOY` | % | 购买商品、接受劳务支付的现金 |
| `LOAN_ADVANCE_ADD_YOY` | `LOAN_ADVANCE_ADD_YOY` | % | 客户贷款及垫款净增加额 |
| `PBC_INTERBANK_ADD_YOY` | `PBC_INTERBANK_ADD_YOY` | % | 存放中央银行和同业款项净增加额 |
| `PAY_ORIGIC_COMPENSATE_YOY` | `PAY_ORIGIC_COMPENSATE_YOY` | % | 支付原保险合同赔付等款项的现金 |
| `PAY_INTEREST_COMMISSION_YOY` | `PAY_INTEREST_COMMISSION_YOY` | % | 支付利息、手续费及佣金的现金 |
| `PAY_POLICY_BONUS_YOY` | `PAY_POLICY_BONUS_YOY` | % | 支付保单红利的现金 |
| `PAY_STAFF_CASH_YOY` | `PAY_STAFF_CASH_YOY` | % | 支付给职工以及为职工支付的现金 |
| `PAY_ALL_TAX_YOY` | `PAY_ALL_TAX_YOY` | % | 支付的各项税费 |
| `PAY_OTHER_OPERATE_YOY` | `PAY_OTHER_OPERATE_YOY` | % | 支付其他与经营活动有关的现金 |
| `OPERATE_OUTFLOW_OTHER_YOY` | `OPERATE_OUTFLOW_OTHER_YOY` | % | 经营活动现金流出的其他项目 |
| `OPERATE_OUTFLOW_BALANCE_YOY` | `OPERATE_OUTFLOW_BALANCE_YOY` | % | 经营活动现金流出的平衡项目 |
| `TOTAL_OPERATE_OUTFLOW_YOY` | `TOTAL_OPERATE_OUTFLOW_YOY` | % | 经营活动现金流出小计 |
| `OPERATE_NETCASH_OTHER_YOY` | `OPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCE_YOY` | `OPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATE_YOY` | `NETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `WITHDRAW_INVEST_YOY` | `WITHDRAW_INVEST_YOY` | % | 收回投资收到的现金 |
| `RECEIVE_INVEST_INCOME_YOY` | `RECEIVE_INVEST_INCOME_YOY` | % | 取得投资收益收到的现金 |
| `DISPOSAL_LONG_ASSET_YOY` | `DISPOSAL_LONG_ASSET_YOY` | % | 处置固定资产、无形资产和其他长期资产收回的现金净额 |
| `DISPOSAL_SUBSIDIARY_OTHER_YOY` | `DISPOSAL_SUBSIDIARY_OTHER_YOY` | % | 处置子公司及其他营业单位收到的现金 |
| `REDUCE_PLEDGE_TIMEDEPOSITS_YOY` | `REDUCE_PLEDGE_TIMEDEPOSITS_YOY` | % | 减少质押和定期存款所收到的现金 |
| `RECEIVE_OTHER_INVEST_YOY` | `RECEIVE_OTHER_INVEST_YOY` | % | 收到的其他与投资活动有关的现金 |
| `INVEST_INFLOW_OTHER_YOY` | `INVEST_INFLOW_OTHER_YOY` | % | 投资活动现金流入的其他项目 |
| `INVEST_INFLOW_BALANCE_YOY` | `INVEST_INFLOW_BALANCE_YOY` | % | 投资活动现金流入的平衡项目 |
| `TOTAL_INVEST_INFLOW_YOY` | `TOTAL_INVEST_INFLOW_YOY` | % | 投资活动现金流入小计 |
| `CONSTRUCT_LONG_ASSET_YOY` | `CONSTRUCT_LONG_ASSET_YOY` | % | 购建固定资产、无形资产和其他长期资产支付的现金 |
| `INVEST_PAY_CASH_YOY` | `INVEST_PAY_CASH_YOY` | % | 投资支付的现金 |
| `PLEDGE_LOAN_ADD_YOY` | `PLEDGE_LOAN_ADD_YOY` | % | 质押贷款净增加额 |
| `OBTAIN_SUBSIDIARY_OTHER_YOY` | `OBTAIN_SUBSIDIARY_OTHER_YOY` | % | 取得子公司及其他营业单位支付的现金净额 |
| `ADD_PLEDGE_TIMEDEPOSITS_YOY` | `ADD_PLEDGE_TIMEDEPOSITS_YOY` | % | 增加质押和定期存款所支付的现金 |
| `PAY_OTHER_INVEST_YOY` | `PAY_OTHER_INVEST_YOY` | % | 支付其他与投资活动有关的现金 |
| `INVEST_OUTFLOW_OTHER_YOY` | `INVEST_OUTFLOW_OTHER_YOY` | % | 投资活动现金流出的其他项目 |
| `INVEST_OUTFLOW_BALANCE_YOY` | `INVEST_OUTFLOW_BALANCE_YOY` | % | 投资活动现金流出的平衡项目 |
| `TOTAL_INVEST_OUTFLOW_YOY` | `TOTAL_INVEST_OUTFLOW_YOY` | % | 投资活动现金流出小计 |
| `INVEST_NETCASH_OTHER_YOY` | `INVEST_NETCASH_OTHER_YOY` | % | 投资活动产生的现金流量净额其他项目 |
| `INVEST_NETCASH_BALANCE_YOY` | `INVEST_NETCASH_BALANCE_YOY` | % | 投资活动产生的现金流量净额平衡项目 |
| `NETCASH_INVEST_YOY` | `NETCASH_INVEST_YOY` | % | 投资活动产生的现金流量净额 |
| `ACCEPT_INVEST_CASH_YOY` | `ACCEPT_INVEST_CASH_YOY` | % | 吸收投资收到的现金 |
| `SUBSIDIARY_ACCEPT_INVEST_YOY` | `SUBSIDIARY_ACCEPT_INVEST_YOY` | % | 其中:子公司吸收少数股东投资收到的现金 |
| `RECEIVE_LOAN_CASH_YOY` | `RECEIVE_LOAN_CASH_YOY` | % | 取得借款收到的现金 |
| `ISSUE_BOND_YOY` | `ISSUE_BOND_YOY` | % | 发行债券收到的现金 |
| `RECEIVE_OTHER_FINANCE_YOY` | `RECEIVE_OTHER_FINANCE_YOY` | % | 收到的其他与筹资活动有关的现金 |
| `FINANCE_INFLOW_OTHER_YOY` | `FINANCE_INFLOW_OTHER_YOY` | % | 筹资活动现金流入的其他项目 |
| `FINANCE_INFLOW_BALANCE_YOY` | `FINANCE_INFLOW_BALANCE_YOY` | % | 筹资活动现金流入的平衡项目 |
| `TOTAL_FINANCE_INFLOW_YOY` | `TOTAL_FINANCE_INFLOW_YOY` | % | 筹资活动现金流入小计 |
| `PAY_DEBT_CASH_YOY` | `PAY_DEBT_CASH_YOY` | % | 偿还债务所支付的现金 |
| `ASSIGN_DIVIDEND_PORFIT_YOY` | `ASSIGN_DIVIDEND_PORFIT_YOY` | % | 分配股利、利润或偿付利息支付的现金 |
| `SUBSIDIARY_PAY_DIVIDEND_YOY` | `SUBSIDIARY_PAY_DIVIDEND_YOY` | % | 其中:子公司支付给少数股东的股利、利润 |
| `BUY_SUBSIDIARY_EQUITY_YOY` | `BUY_SUBSIDIARY_EQUITY_YOY` | % | 购买子公司少数股权而支付的现金 |
| `PAY_OTHER_FINANCE_YOY` | `PAY_OTHER_FINANCE_YOY` | % | 支付的其他与筹资活动有关的现金 |
| `SUBSIDIARY_REDUCE_CASH_YOY` | `SUBSIDIARY_REDUCE_CASH_YOY` | % | 其中:子公司减资支付给少数股东的现金 |
| `FINANCE_OUTFLOW_OTHER_YOY` | `FINANCE_OUTFLOW_OTHER_YOY` | % | 筹资活动现金流出的其他项目 |
| `FINANCE_OUTFLOW_BALANCE_YOY` | `FINANCE_OUTFLOW_BALANCE_YOY` | % | 筹资活动现金流出的平衡项目 |
| `TOTAL_FINANCE_OUTFLOW_YOY` | `TOTAL_FINANCE_OUTFLOW_YOY` | % | 筹资活动现金流出小计 |
| `FINANCE_NETCASH_OTHER_YOY` | `FINANCE_NETCASH_OTHER_YOY` | % | 筹资活动产生的现金流量净额其他项目 |
| `FINANCE_NETCASH_BALANCE_YOY` | `FINANCE_NETCASH_BALANCE_YOY` | % | 筹资活动产生的现金流量净额平衡项目 |
| `NETCASH_FINANCE_YOY` | `NETCASH_FINANCE_YOY` | % | 筹资活动产生的现金流量净额 |
| `RATE_CHANGE_EFFECT_YOY` | `RATE_CHANGE_EFFECT_YOY` | % | 汇率变动对现金及现金等价物的影响 |
| `CCE_ADD_OTHER_YOY` | `CCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCE_YOY` | `CCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADD_YOY` | `CCE_ADD_YOY` | % | 现金及现金等价物净增加额 |
| `BEGIN_CCE_YOY` | `BEGIN_CCE_YOY` | % | 加:期初现金及现金等价物余额 |
| `END_CCE_OTHER_YOY` | `END_CCE_OTHER_YOY` | % | 期末现金及现金等价物余额其他项目 |
| `END_CCE_BALANCE_YOY` | `END_CCE_BALANCE_YOY` | % | 期末现金及现金等价物余额平衡项目 |
| `END_CCE_YOY` | `END_CCE_YOY` | % | 期末现金及现金等价物余额 |
| `NETPROFIT_YOY` | `NETPROFIT_YOY` | % | 净利润 |
| `ASSET_IMPAIRMENT_YOY` | `ASSET_IMPAIRMENT_YOY` | % | 资产减值准备 |
| `FA_IR_DEPR_YOY` | `FA_IR_DEPR_YOY` | % | 固定资产和投资性房地产折旧 |
| `OILGAS_BIOLOGY_DEPR_YOY` | `OILGAS_BIOLOGY_DEPR_YOY` | % | 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧 |
| `IR_DEPR_YOY` | `IR_DEPR_YOY` | % | 投资性房地产折旧 |
| `IA_AMORTIZE_YOY` | `IA_AMORTIZE_YOY` | % | 无形资产摊销 |
| `LPE_AMORTIZE_YOY` | `LPE_AMORTIZE_YOY` | % | 长期待摊费用摊销 |
| `DEFER_INCOME_AMORTIZE_YOY` | `DEFER_INCOME_AMORTIZE_YOY` | % | 递延收益摊销 |
| `PREPAID_EXPENSE_REDUCE_YOY` | `PREPAID_EXPENSE_REDUCE_YOY` | % | 待摊费用的减少 |
| `ACCRUED_EXPENSE_ADD_YOY` | `ACCRUED_EXPENSE_ADD_YOY` | % | 预提费用的增加 |
| `DISPOSAL_LONGASSET_LOSS_YOY` | `DISPOSAL_LONGASSET_LOSS_YOY` | % | 处置固定资产、无形资产和其他长期资产的损失 |
| `FA_SCRAP_LOSS_YOY` | `FA_SCRAP_LOSS_YOY` | % | 固定资产报废损失 |
| `FAIRVALUE_CHANGE_LOSS_YOY` | `FAIRVALUE_CHANGE_LOSS_YOY` | % | 公允价值变动损失 |
| `FINANCE_EXPENSE_YOY` | `FINANCE_EXPENSE_YOY` | % | 财务费用 |
| `INVEST_LOSS_YOY` | `INVEST_LOSS_YOY` | % | 投资损失 |
| `DEFER_TAX_YOY` | `DEFER_TAX_YOY` | % | 递延所得税 |
| `DT_ASSET_REDUCE_YOY` | `DT_ASSET_REDUCE_YOY` | % | 其中:递延所得税资产减少 |
| `DT_LIAB_ADD_YOY` | `DT_LIAB_ADD_YOY` | % | 递延所得税负债增加 |
| `PREDICT_LIAB_ADD_YOY` | `PREDICT_LIAB_ADD_YOY` | % | 预计负债的增加 |
| `INVENTORY_REDUCE_YOY` | `INVENTORY_REDUCE_YOY` | % | 存货的减少 |
| `OPERATE_RECE_REDUCE_YOY` | `OPERATE_RECE_REDUCE_YOY` | % | 经营性应收项目的减少 |
| `OPERATE_PAYABLE_ADD_YOY` | `OPERATE_PAYABLE_ADD_YOY` | % | 经营性应付项目的增加 |
| `OTHER_YOY` | `OTHER_YOY` | % | 其他 |
| `OPERATE_NETCASH_OTHERNOTE_YOY` | `OPERATE_NETCASH_OTHERNOTE_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCENOTE_YOY` | `OPERATE_NETCASH_BALANCENOTE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATENOTE_YOY` | `NETCASH_OPERATENOTE_YOY` | % | 经营活动产生的现金流量净额 |
| `DEBT_TRANSFER_CAPITAL_YOY` | `DEBT_TRANSFER_CAPITAL_YOY` | % | 债务转为资本 |
| `CONVERT_BOND_1YEAR_YOY` | `CONVERT_BOND_1YEAR_YOY` | % | 一年内到期的可转换公司债券 |
| `FINLEASE_OBTAIN_FA_YOY` | `FINLEASE_OBTAIN_FA_YOY` | % | 融资租入固定资产 |
| `UNINVOLVE_INVESTFIN_OTHER_YOY` | `UNINVOLVE_INVESTFIN_OTHER_YOY` | % | 不涉及现金收支的投资和筹资活动金额其他项目 |
| `END_CASH_YOY` | `END_CASH_YOY` | % | 现金的期末余额 |
| `BEGIN_CASH_YOY` | `BEGIN_CASH_YOY` | % | 减:现金的期初余额 |
| `END_CASH_EQUIVALENTS_YOY` | `END_CASH_EQUIVALENTS_YOY` | % | 加:现金等价物的期末余额 |
| `BEGIN_CASH_EQUIVALENTS_YOY` | `BEGIN_CASH_EQUIVALENTS_YOY` | % | 减:现金等价物的期初余额 |
| `CCE_ADD_OTHERNOTE_YOY` | `CCE_ADD_OTHERNOTE_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCENOTE_YOY` | `CCE_ADD_BALANCENOTE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADDNOTE_YOY` | `CCE_ADDNOTE_YOY` | % | 现金及现金等价物的净增加额 |
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `MINORITY_INTEREST` | `MINORITY_INTEREST` | 元 | 少数股东损益 |
| `MINORITY_INTEREST_YOY` | `MINORITY_INTEREST_YOY` | % | 少数股东损益 |
| `USERIGHT_ASSET_AMORTIZE` | `USERIGHT_ASSET_AMORTIZE` | 元 | 上游列名 USERIGHT_ASSET_AMORTIZE（未核实） |
| `USERIGHT_ASSET_AMORTIZE_YOY` | `USERIGHT_ASSET_AMORTIZE_YOY` | % | 上游列名 USERIGHT_ASSET_AMORTIZE_YOY（未核实） |
| `DEPOSIT_IOFI_OTHER` | `DEPOSIT_IOFI_OTHER` | 元 | 客户存款和同业及其他金融机构存放款项净增加额 |
| `CUSTOMER_DEPOSIT_ADD` | `CUSTOMER_DEPOSIT_ADD` | 元 | 其中:客户存款净增加额 |
| `IOFI_ADD` | `IOFI_ADD` | 元 | 其中:同业及其他金融机构存放款项净增加额 |
| `PBC_IOFI_REDUCE` | `PBC_IOFI_REDUCE` | 元 | 存放中央银行和同业款项及其他金融机构净减少额 |
| `DEPOSIT_PBC_REDUCE` | `DEPOSIT_PBC_REDUCE` | 元 | 其中:存放中央银行款项净减少额 |
| `DEPOSIT_IOFI_REDUCE` | `DEPOSIT_IOFI_REDUCE` | 元 | 其中:存放同业及其他金融机构款项净减少额 |
| `BORROW_REPO_ADD` | `BORROW_REPO_ADD` | 元 | 拆入资金及卖出回购金融资产款净增加额 |
| `SELL_REPO_ADD` | `SELL_REPO_ADD` | 元 | 其中:卖出回购金融资产款净增加额 |
| `LEND_RESALE_REDUCE` | `LEND_RESALE_REDUCE` | 元 | 拆出资金及买入返售金融资产净减少额 |
| `LEND_FUND_REDUCE` | `LEND_FUND_REDUCE` | 元 | 其中:拆出资金净减少额 |
| `BUY_RESALE_REDUCE` | `BUY_RESALE_REDUCE` | 元 | 其中:买入返售金融资产净减少额 |
| `NET_CD` | `NET_CD` | 元 | 存款证净额 |
| `TRADE_FINLIAB_ADD` | `TRADE_FINLIAB_ADD` | 元 | 交易性金融负债净增加额 |
| `TRADE_FINASSET_REDUCE` | `TRADE_FINASSET_REDUCE` | 元 | 交易性金融资产净减少额 |
| `RECEIVE_INTEREST` | `RECEIVE_INTEREST` | 元 | 其中:收取利息的现金 |
| `RECEIVE_COMMISSION` | `RECEIVE_COMMISSION` | 元 | 其中:收取手续费及佣金的现金 |
| `DISPOSAL_MORTGAGE_ASSET` | `DISPOSAL_MORTGAGE_ASSET` | 元 | 处置抵债资产收到的现金 |
| `WITHDRAW_WRITEOFF_LOAN` | `WITHDRAW_WRITEOFF_LOAN` | 元 | 收回的已于以前年度核销的贷款 |
| `LOAN_PBC_REDUCE` | `LOAN_PBC_REDUCE` | 元 | 向中央银行借款净减少额 |
| `PBC_IOFI_ADD` | `PBC_IOFI_ADD` | 元 | 存放中央银行和同业及其他金融机构款项净增加额 |
| `DEPOSIT_PBC_ADD` | `DEPOSIT_PBC_ADD` | 元 | 其中:存放中央银行款项净增加额 |
| `DEPOSIT_IOFI_ADD` | `DEPOSIT_IOFI_ADD` | 元 | 其中:存放同业及其他金融机构款项净增加额 |
| `INTERBANK_OTHER_REDUCE` | `INTERBANK_OTHER_REDUCE` | 元 | 同业及其他机构存放款减少净额 |
| `ISSUED_CD_REDUCE` | `ISSUED_CD_REDUCE` | 元 | 已发行存款证净减少额 |
| `LEND_RESALE_ADD` | `LEND_RESALE_ADD` | 元 | 拆出资金及买入返售金融资产净增加额 |
| `LEND_FUND_ADD` | `LEND_FUND_ADD` | 元 | 其中:拆出资金净增加额 |
| `BUY_RESALE_ADD` | `BUY_RESALE_ADD` | 元 | 其中:买入返售金融资产净增加额 |
| `BORROW_REPO_REDUCE` | `BORROW_REPO_REDUCE` | 元 | 拆入资金及卖出回购金融资产款净减少额 |
| `BORROW_FUND_REDUCE` | `BORROW_FUND_REDUCE` | 元 | 其中:拆入资金净减少额 |
| `SELL_REPO_REDUCE` | `SELL_REPO_REDUCE` | 元 | 其中:卖出回购金融资产净减少额 |
| `TRADE_FINASSET_ADD` | `TRADE_FINASSET_ADD` | 元 | 交易性金融资产净增加额 |
| `TRADE_FINLIAB_REDUCE` | `TRADE_FINLIAB_REDUCE` | 元 | 交易性金融负债净减少额 |
| `PAY_INTEREST` | `PAY_INTEREST` | 元 | 其中:支付利息的现金 |
| `PAY_COMMISSION` | `PAY_COMMISSION` | 元 | 其中:支付手续费及佣金的现金 |
| `BUY_FIN_LEASE` | `BUY_FIN_LEASE` | 元 | 购买融资租赁资产支付的现金 |
| `ACCOUNTS_RECE_ADD` | `ACCOUNTS_RECE_ADD` | 元 | 应收账款净增加额 |
| `RECEIVE_DIVIDEND_PROFIT` | `RECEIVE_DIVIDEND_PROFIT` | 元 | 其中:分得股利或利润所收到的现金 |
| `DISPOSAL_SUBSIDIARY_JOINT` | `DISPOSAL_SUBSIDIARY_JOINT` | 元 | 处置子公司、联营企业及合营企业投资及其他企业收到的现金 |
| `ISSUE_SUBBOND` | `ISSUE_SUBBOND` | 元 | 其中:发行次级债券所收到的现金 |
| `ISSUE_OTHER_BOND` | `ISSUE_OTHER_BOND` | 元 | 其中:发行其他债券所收到的现金 |
| `ISSUE_CD` | `ISSUE_CD` | 元 | 发行存款证 |
| `RECEIVE_ADD_EQUITY` | `RECEIVE_ADD_EQUITY` | 元 | 增加股本所收到的现金 |
| `PAY_BOND_INTEREST` | `PAY_BOND_INTEREST` | 元 | 偿付债券利息支付的现金 |
| `ISSUE_SHARES_EXPENSE` | `ISSUE_SHARES_EXPENSE` | 元 | 股份发行支付的费用 |
| `PROVISION_INVEST_IMPAIRMENT` | `PROVISION_INVEST_IMPAIRMENT` | 元 | 计提投资减值准备 |
| `TRANSFER_INVEST_IMPAIRMENT` | `TRANSFER_INVEST_IMPAIRMENT` | 元 | 转回投资减值准备 |
| `PROVISION_LOAN_IMPAIRMENT` | `PROVISION_LOAN_IMPAIRMENT` | 元 | 计提贷款减值准备 |
| `OTHER_ASSET_IMPAIRMENT` | `OTHER_ASSET_IMPAIRMENT` | 元 | 计提其他资产减值准备 |
| `PROVISION_PREDICT_LIAB` | `PROVISION_PREDICT_LIAB` | 元 | 计提预计负债 |
| `FIXED_ASSET_DEPR` | `FIXED_ASSET_DEPR` | 元 | 固定资产折旧 |
| `IA_LPE_AMORTIZE` | `IA_LPE_AMORTIZE` | 元 | 无形资产及长期待摊费用等摊销 |
| `LONGASSET_AMORTIZE` | `LONGASSET_AMORTIZE` | 元 | 长期资产摊销 |
| `RECEIVE_WRITEOFF` | `RECEIVE_WRITEOFF` | 元 | 收到已核销款项 |
| `EXCHANGE_LOSS` | `EXCHANGE_LOSS` | 元 | 汇兑损失 |
| `BOND_INTEREST_EXPENSE` | `BOND_INTEREST_EXPENSE` | 元 | 发行债券利息支出 |
| `LOAN_REDUCE` | `LOAN_REDUCE` | 元 | 贷款的减少 |
| `DEPOSIT_ADD` | `DEPOSIT_ADD` | 元 | 存款的增加 |
| `LEND_ADD` | `LEND_ADD` | 元 | 拆借款项的净增加 |
| `FINASSET_REDUCE` | `FINASSET_REDUCE` | 元 | 金融性资产的减少 |
| `FINLIAB_ADD` | `FINLIAB_ADD` | 元 | 金融性负债的增加 |
| `FBOPERATE_NETCASH_OTHER` | `FBOPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `FBOPERATE_NETCASH_BALANCE` | `FBOPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `FBNETCASH_OPERATE` | `FBNETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `FBCCE_ADD_OTHER` | `FBCCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `FBCCE_ADD_BALANCE` | `FBCCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `FBCCE_ADD` | `FBCCE_ADD` | 元 | 现金及现金等价物的净增加额 |
| `CREDIT_IMPAIRMENT_INCOME` | `CREDIT_IMPAIRMENT_INCOME` | 元 | 信用减值损失(新) |
| `DEPOSIT_IOFI_OTHER_YOY` | `DEPOSIT_IOFI_OTHER_YOY` | % | 客户存款和同业及其他金融机构存放款项净增加额 |
| `CUSTOMER_DEPOSIT_ADD_YOY` | `CUSTOMER_DEPOSIT_ADD_YOY` | % | 其中:客户存款净增加额 |
| `IOFI_ADD_YOY` | `IOFI_ADD_YOY` | % | 其中:同业及其他金融机构存放款项净增加额 |
| `PBC_IOFI_REDUCE_YOY` | `PBC_IOFI_REDUCE_YOY` | % | 存放中央银行和同业款项及其他金融机构净减少额 |
| `DEPOSIT_PBC_REDUCE_YOY` | `DEPOSIT_PBC_REDUCE_YOY` | % | 其中:存放中央银行款项净减少额 |
| `DEPOSIT_IOFI_REDUCE_YOY` | `DEPOSIT_IOFI_REDUCE_YOY` | % | 其中:存放同业及其他金融机构款项净减少额 |
| `BORROW_REPO_ADD_YOY` | `BORROW_REPO_ADD_YOY` | % | 拆入资金及卖出回购金融资产款净增加额 |
| `SELL_REPO_ADD_YOY` | `SELL_REPO_ADD_YOY` | % | 其中:卖出回购金融资产款净增加额 |
| `LEND_RESALE_REDUCE_YOY` | `LEND_RESALE_REDUCE_YOY` | % | 拆出资金及买入返售金融资产净减少额 |
| `LEND_FUND_REDUCE_YOY` | `LEND_FUND_REDUCE_YOY` | % | 其中:拆出资金净减少额 |
| `BUY_RESALE_REDUCE_YOY` | `BUY_RESALE_REDUCE_YOY` | % | 其中:买入返售金融资产净减少额 |
| `NET_CD_YOY` | `NET_CD_YOY` | % | 存款证净额 |
| `TRADE_FINLIAB_ADD_YOY` | `TRADE_FINLIAB_ADD_YOY` | % | 交易性金融负债净增加额 |
| `TRADE_FINASSET_REDUCE_YOY` | `TRADE_FINASSET_REDUCE_YOY` | % | 交易性金融资产净减少额 |
| `RECEIVE_INTEREST_YOY` | `RECEIVE_INTEREST_YOY` | % | 其中:收取利息的现金 |
| `RECEIVE_COMMISSION_YOY` | `RECEIVE_COMMISSION_YOY` | % | 其中:收取手续费及佣金的现金 |
| `DISPOSAL_MORTGAGE_ASSET_YOY` | `DISPOSAL_MORTGAGE_ASSET_YOY` | % | 处置抵债资产收到的现金 |
| `WITHDRAW_WRITEOFF_LOAN_YOY` | `WITHDRAW_WRITEOFF_LOAN_YOY` | % | 收回的已于以前年度核销的贷款 |
| `LOAN_PBC_REDUCE_YOY` | `LOAN_PBC_REDUCE_YOY` | % | 向中央银行借款净减少额 |
| `PBC_IOFI_ADD_YOY` | `PBC_IOFI_ADD_YOY` | % | 存放中央银行和同业及其他金融机构款项净增加额 |
| `DEPOSIT_PBC_ADD_YOY` | `DEPOSIT_PBC_ADD_YOY` | % | 其中:存放中央银行款项净增加额 |
| `DEPOSIT_IOFI_ADD_YOY` | `DEPOSIT_IOFI_ADD_YOY` | % | 其中:存放同业及其他金融机构款项净增加额 |
| `INTERBANK_OTHER_REDUCE_YOY` | `INTERBANK_OTHER_REDUCE_YOY` | % | 同业及其他机构存放款减少净额 |
| `ISSUED_CD_REDUCE_YOY` | `ISSUED_CD_REDUCE_YOY` | % | 已发行存款证净减少额 |
| `LEND_RESALE_ADD_YOY` | `LEND_RESALE_ADD_YOY` | % | 拆出资金及买入返售金融资产净增加额 |
| `LEND_FUND_ADD_YOY` | `LEND_FUND_ADD_YOY` | % | 其中:拆出资金净增加额 |
| `BUY_RESALE_ADD_YOY` | `BUY_RESALE_ADD_YOY` | % | 其中:买入返售金融资产净增加额 |
| `BORROW_REPO_REDUCE_YOY` | `BORROW_REPO_REDUCE_YOY` | % | 拆入资金及卖出回购金融资产款净减少额 |
| `BORROW_FUND_REDUCE_YOY` | `BORROW_FUND_REDUCE_YOY` | % | 其中:拆入资金净减少额 |
| `SELL_REPO_REDUCE_YOY` | `SELL_REPO_REDUCE_YOY` | % | 其中:卖出回购金融资产净减少额 |
| `TRADE_FINASSET_ADD_YOY` | `TRADE_FINASSET_ADD_YOY` | % | 交易性金融资产净增加额 |
| `TRADE_FINLIAB_REDUCE_YOY` | `TRADE_FINLIAB_REDUCE_YOY` | % | 交易性金融负债净减少额 |
| `PAY_INTEREST_YOY` | `PAY_INTEREST_YOY` | % | 其中:支付利息的现金 |
| `PAY_COMMISSION_YOY` | `PAY_COMMISSION_YOY` | % | 其中:支付手续费及佣金的现金 |
| `BUY_FIN_LEASE_YOY` | `BUY_FIN_LEASE_YOY` | % | 购买融资租赁资产支付的现金 |
| `ACCOUNTS_RECE_ADD_YOY` | `ACCOUNTS_RECE_ADD_YOY` | % | 应收账款净增加额 |
| `RECEIVE_DIVIDEND_PROFIT_YOY` | `RECEIVE_DIVIDEND_PROFIT_YOY` | % | 其中:分得股利或利润所收到的现金 |
| `DISPOSAL_SUBSIDIARY_JOINT_YOY` | `DISPOSAL_SUBSIDIARY_JOINT_YOY` | % | 处置子公司、联营企业及合营企业投资及其他企业收到的现金 |
| `ISSUE_SUBBOND_YOY` | `ISSUE_SUBBOND_YOY` | % | 其中:发行次级债券所收到的现金 |
| `ISSUE_OTHER_BOND_YOY` | `ISSUE_OTHER_BOND_YOY` | % | 其中:发行其他债券所收到的现金 |
| `ISSUE_CD_YOY` | `ISSUE_CD_YOY` | % | 发行存款证 |
| `RECEIVE_ADD_EQUITY_YOY` | `RECEIVE_ADD_EQUITY_YOY` | % | 增加股本所收到的现金 |
| `PAY_BOND_INTEREST_YOY` | `PAY_BOND_INTEREST_YOY` | % | 偿付债券利息支付的现金 |
| `ISSUE_SHARES_EXPENSE_YOY` | `ISSUE_SHARES_EXPENSE_YOY` | % | 股份发行支付的费用 |
| `PROVISION_INVEST_IMPAIRMENT_YOY` | `PROVISION_INVEST_IMPAIRMENT_YOY` | % | 计提投资减值准备 |
| `TRANSFER_INVEST_IMPAIRMENT_YOY` | `TRANSFER_INVEST_IMPAIRMENT_YOY` | % | 转回投资减值准备 |
| `PROVISION_LOAN_IMPAIRMENT_YOY` | `PROVISION_LOAN_IMPAIRMENT_YOY` | % | 计提贷款减值准备 |
| `OTHER_ASSET_IMPAIRMENT_YOY` | `OTHER_ASSET_IMPAIRMENT_YOY` | % | 计提其他资产减值准备 |
| `PROVISION_PREDICT_LIAB_YOY` | `PROVISION_PREDICT_LIAB_YOY` | % | 计提预计负债 |
| `FIXED_ASSET_DEPR_YOY` | `FIXED_ASSET_DEPR_YOY` | % | 固定资产折旧 |
| `IA_LPE_AMORTIZE_YOY` | `IA_LPE_AMORTIZE_YOY` | % | 无形资产及长期待摊费用等摊销 |
| `LONGASSET_AMORTIZE_YOY` | `LONGASSET_AMORTIZE_YOY` | % | 长期资产摊销 |
| `RECEIVE_WRITEOFF_YOY` | `RECEIVE_WRITEOFF_YOY` | % | 收到已核销款项 |
| `EXCHANGE_LOSS_YOY` | `EXCHANGE_LOSS_YOY` | % | 汇兑损失 |
| `BOND_INTEREST_EXPENSE_YOY` | `BOND_INTEREST_EXPENSE_YOY` | % | 发行债券利息支出 |
| `LOAN_REDUCE_YOY` | `LOAN_REDUCE_YOY` | % | 贷款的减少 |
| `DEPOSIT_ADD_YOY` | `DEPOSIT_ADD_YOY` | % | 存款的增加 |
| `LEND_ADD_YOY` | `LEND_ADD_YOY` | % | 拆借款项的净增加 |
| `FINASSET_REDUCE_YOY` | `FINASSET_REDUCE_YOY` | % | 金融性资产的减少 |
| `FINLIAB_ADD_YOY` | `FINLIAB_ADD_YOY` | % | 金融性负债的增加 |
| `FBOPERATE_NETCASH_OTHER_YOY` | `FBOPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `FBOPERATE_NETCASH_BALANCE_YOY` | `FBOPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `FBNETCASH_OPERATE_YOY` | `FBNETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `FBCCE_ADD_OTHER_YOY` | `FBCCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `FBCCE_ADD_BALANCE_YOY` | `FBCCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `FBCCE_ADD_YOY` | `FBCCE_ADD_YOY` | % | 现金及现金等价物的净增加额 |
| `CREDIT_IMPAIRMENT_INCOME_YOY` | `CREDIT_IMPAIRMENT_INCOME_YOY` | % | 信用减值损失(新) |
| `OTHERFINTOOL_ADD` | `OTHERFINTOOL_ADD` | 元 | 购买、处置或发行其他金融工具净增加额 |
| `UNDERWRITE_SECURITY` | `UNDERWRITE_SECURITY` | 元 | 承销证券收到的现金净额 |
| `RECEIVE_AGENT_TRADE` | `RECEIVE_AGENT_TRADE` | 元 | 代理买卖证券收到的现金净额 |
| `RECEIVE_BUY_RESALE` | `RECEIVE_BUY_RESALE` | 元 | 买入返售金融资产收到的现金 |
| `RECEIVE_AGENT_UNDERWRITE` | `RECEIVE_AGENT_UNDERWRITE` | 元 | 代理承销证券收到的现金净额 |
| `TRADE_SETTLE_ADD` | `TRADE_SETTLE_ADD` | 元 | 客户交易结算资金增加 |
| `DIRECT_INVEST_ADD` | `DIRECT_INVEST_ADD` | 元 | 直接投资经营资金增加 |
| `PAY_BUY_RESALE` | `PAY_BUY_RESALE` | 元 | 买入返售金融资产支付的现金净额 |
| `DISPOSAL_TFA_REDUCE` | `DISPOSAL_TFA_REDUCE` | 元 | 处置交易性金融资产的净减少额 |
| `OTHERFINTOOL_REDUCE` | `OTHERFINTOOL_REDUCE` | 元 | 购买、处置或发行其他金融工具净减少额 |
| `TRADE_SETTLE_REDUCE` | `TRADE_SETTLE_REDUCE` | 元 | 客户交易结算资金减少 |
| `DIRECT_INVEST_REDUCE` | `DIRECT_INVEST_REDUCE` | 元 | 直接投资经营资金减少 |
| `REPO_BUSINESS_REDUCE` | `REPO_BUSINESS_REDUCE` | 元 | 回购业务资金净减少额 |
| `PAY_AGENT_TRADE` | `PAY_AGENT_TRADE` | 元 | 代理买卖证券支付的现金净额（净减少额） |
| `DISPOSAL_AFA_ADD` | `DISPOSAL_AFA_ADD` | 元 | 处置可供出售金融资产净增加额 |
| `DISPOSAL_AFA_REDUCE` | `DISPOSAL_AFA_REDUCE` | 元 | 处置可供出售金融资产净减少额 |
| `AFA_REDUCE` | `AFA_REDUCE` | 元 | 可供出售金融资产的减少 |
| `OTHERFINTOOL_ADD_YOY` | `OTHERFINTOOL_ADD_YOY` | % | 购买、处置或发行其他金融工具净增加额 |
| `UNDERWRITE_SECURITY_YOY` | `UNDERWRITE_SECURITY_YOY` | % | 承销证券收到的现金净额 |
| `RECEIVE_AGENT_TRADE_YOY` | `RECEIVE_AGENT_TRADE_YOY` | % | 代理买卖证券收到的现金净额 |
| `RECEIVE_BUY_RESALE_YOY` | `RECEIVE_BUY_RESALE_YOY` | % | 买入返售金融资产收到的现金 |
| `RECEIVE_AGENT_UNDERWRITE_YOY` | `RECEIVE_AGENT_UNDERWRITE_YOY` | % | 代理承销证券收到的现金净额 |
| `TRADE_SETTLE_ADD_YOY` | `TRADE_SETTLE_ADD_YOY` | % | 客户交易结算资金增加 |
| `DIRECT_INVEST_ADD_YOY` | `DIRECT_INVEST_ADD_YOY` | % | 直接投资经营资金增加 |
| `PAY_BUY_RESALE_YOY` | `PAY_BUY_RESALE_YOY` | % | 买入返售金融资产支付的现金净额 |
| `DISPOSAL_TFA_REDUCE_YOY` | `DISPOSAL_TFA_REDUCE_YOY` | % | 处置交易性金融资产的净减少额 |
| `OTHERFINTOOL_REDUCE_YOY` | `OTHERFINTOOL_REDUCE_YOY` | % | 购买、处置或发行其他金融工具净减少额 |
| `TRADE_SETTLE_REDUCE_YOY` | `TRADE_SETTLE_REDUCE_YOY` | % | 客户交易结算资金减少 |
| `DIRECT_INVEST_REDUCE_YOY` | `DIRECT_INVEST_REDUCE_YOY` | % | 直接投资经营资金减少 |
| `REPO_BUSINESS_REDUCE_YOY` | `REPO_BUSINESS_REDUCE_YOY` | % | 回购业务资金净减少额 |
| `PAY_AGENT_TRADE_YOY` | `PAY_AGENT_TRADE_YOY` | % | 代理买卖证券支付的现金净额（净减少额） |
| `DISPOSAL_AFA_ADD_YOY` | `DISPOSAL_AFA_ADD_YOY` | % | 处置可供出售金融资产净增加额 |
| `DISPOSAL_AFA_REDUCE_YOY` | `DISPOSAL_AFA_REDUCE_YOY` | % | 处置可供出售金融资产净减少额 |
| `AFA_REDUCE_YOY` | `AFA_REDUCE_YOY` | % | 可供出售金融资产的减少 |
| `RECEIVE_TRADE_FINASSET` | `RECEIVE_TRADE_FINASSET` | 元 | 收到交易性金融资产现金净额 |
| `BANKSECURITY_LEND_ADD` | `BANKSECURITY_LEND_ADD` | 元 | 银行业务及证券业务拆借资金净增加额 |
| `PBC_INTERBANK_REDUCE` | `PBC_INTERBANK_REDUCE` | 元 | 存放中央银行和同业款项净减少额 |
| `BANKSECURITY_REPO_ADD` | `BANKSECURITY_REPO_ADD` | 元 | 银行及证券业务卖出回购资金净增加额 |
| `BANKSECURITY_RESALE_REDUCE` | `BANKSECURITY_RESALE_REDUCE` | 元 | 银行及证券业务买入返售资金净减少额 |
| `PAY_REINSURE` | `PAY_REINSURE` | 元 | 支付再保险业务现金净额 |
| `BANKSECURITY_LEND_REDUCE` | `BANKSECURITY_LEND_REDUCE` | 元 | 银行业务及证券业务拆借资金净减少额 |
| `BANKSECURITY_RESALE_ADD` | `BANKSECURITY_RESALE_ADD` | 元 | 银行业务及证券业务买入返售资金净增加额 |
| `BANKSECURITY_REPO_REDUCE` | `BANKSECURITY_REPO_REDUCE` | 元 | 银行业务及证券业务卖出回购资金净减少额 |
| `INSURED_INVEST_REDUCE` | `INSURED_INVEST_REDUCE` | 元 | 保户储金及投资款净减少额 |
| `PAY_TRADE_FINASSET` | `PAY_TRADE_FINASSET` | 元 | 支付交易性金融资产现金净额 |
| `INSURED_PLA` | `INSURED_PLA` | 元 | 保户质押贷款净增加额 |
| `PURCHASE_SUBSIDIARY_OTHER` | `PURCHASE_SUBSIDIARY_OTHER` | 元 | 收购子公司及其他营业单位支付的现金净额 |
| `DISPOSAL_SUBSIDIARY_OUTFLOW` | `DISPOSAL_SUBSIDIARY_OUTFLOW` | 元 | 处置子公司及其他营业单位流出的现金净额 |
| `RECEIVE_SELL_REPO` | `RECEIVE_SELL_REPO` | 元 | 收到卖出回购金融资产款现金净额 |
| `PAY_SELL_REPO` | `PAY_SELL_REPO` | 元 | 支付卖出回购金融资产款现金净额 |
| `EXTRACT_INSURANCE_RESERVE` | `EXTRACT_INSURANCE_RESERVE` | 元 | 提取保险责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE` | `EXTRACT_UNEXPIRE_RESERVE` | 元 | 减:提取未到期责任准备金 |
| `FB_OPERATE_NETCASH_OTHER` | `FB_OPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `FB_OPERATE_NETCASH_BALANCE` | `FB_OPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `FB_NETCASH_OPERATE` | `FB_NETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `FB_CCE_ADD_OTHER` | `FB_CCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `FB_CCE_ADD_BALANCE` | `FB_CCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `FB_CCE_ADD` | `FB_CCE_ADD` | 元 | 现金及现金等价物的净增加额 |
| `RECEIVE_TRADE_FINASSET_YOY` | `RECEIVE_TRADE_FINASSET_YOY` | % | 收到交易性金融资产现金净额 |
| `BANKSECURITY_LEND_ADD_YOY` | `BANKSECURITY_LEND_ADD_YOY` | % | 银行业务及证券业务拆借资金净增加额 |
| `PBC_INTERBANK_REDUCE_YOY` | `PBC_INTERBANK_REDUCE_YOY` | % | 存放中央银行和同业款项净减少额 |
| `BANKSECURITY_REPO_ADD_YOY` | `BANKSECURITY_REPO_ADD_YOY` | % | 银行及证券业务卖出回购资金净增加额 |
| `BANKSECURITY_RESALE_REDUCE_YOY` | `BANKSECURITY_RESALE_REDUCE_YOY` | % | 银行及证券业务买入返售资金净减少额 |
| `PAY_REINSURE_YOY` | `PAY_REINSURE_YOY` | % | 支付再保险业务现金净额 |
| `BANKSECURITY_LEND_REDUCE_YOY` | `BANKSECURITY_LEND_REDUCE_YOY` | % | 银行业务及证券业务拆借资金净减少额 |
| `BANKSECURITY_RESALE_ADD_YOY` | `BANKSECURITY_RESALE_ADD_YOY` | % | 银行业务及证券业务买入返售资金净增加额 |
| `BANKSECURITY_REPO_REDUCE_YOY` | `BANKSECURITY_REPO_REDUCE_YOY` | % | 银行业务及证券业务卖出回购资金净减少额 |
| `INSURED_INVEST_REDUCE_YOY` | `INSURED_INVEST_REDUCE_YOY` | % | 保户储金及投资款净减少额 |
| `PAY_TRADE_FINASSET_YOY` | `PAY_TRADE_FINASSET_YOY` | % | 支付交易性金融资产现金净额 |
| `INSURED_PLA_YOY` | `INSURED_PLA_YOY` | % | 保户质押贷款净增加额 |
| `PURCHASE_SUBSIDIARY_OTHER_YOY` | `PURCHASE_SUBSIDIARY_OTHER_YOY` | % | 收购子公司及其他营业单位支付的现金净额 |
| `DISPOSAL_SUBSIDIARY_OUTFLOW_YOY` | `DISPOSAL_SUBSIDIARY_OUTFLOW_YOY` | % | 处置子公司及其他营业单位流出的现金净额 |
| `RECEIVE_SELL_REPO_YOY` | `RECEIVE_SELL_REPO_YOY` | % | 收到卖出回购金融资产款现金净额 |
| `PAY_SELL_REPO_YOY` | `PAY_SELL_REPO_YOY` | % | 支付卖出回购金融资产款现金净额 |
| `EXTRACT_INSURANCE_RESERVE_YOY` | `EXTRACT_INSURANCE_RESERVE_YOY` | % | 提取保险责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE_YOY` | `EXTRACT_UNEXPIRE_RESERVE_YOY` | % | 减:提取未到期责任准备金 |
| `FB_OPERATE_NETCASH_OTHER_YOY` | `FB_OPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `FB_OPERATE_NETCASH_BALANCE_YOY` | `FB_OPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `FB_NETCASH_OPERATE_YOY` | `FB_NETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `FB_CCE_ADD_OTHER_YOY` | `FB_CCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `FB_CCE_ADD_BALANCE_YOY` | `FB_CCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `FB_CCE_ADD_YOY` | `FB_CCE_ADD_YOY` | % | 现金及现金等价物的净增加额 |

### yearly

报表：`RPT_F10_FINANCE_{G/B/S/I}CASHFLOW`，附加 `REPORT_TYPE="年报"`。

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
| `SALES_SERVICES` | `SALES_SERVICES` | 元 | 销售商品、提供劳务收到的现金 |
| `DEPOSIT_INTERBANK_ADD` | `DEPOSIT_INTERBANK_ADD` | 元 | 客户存款和同业存放款项净增加额 |
| `LOAN_PBC_ADD` | `LOAN_PBC_ADD` | 元 | 向中央银行借款净增加额 |
| `OFI_BF_ADD` | `OFI_BF_ADD` | 元 | 向其他金融机构拆入资金净增加额 |
| `RECEIVE_ORIGIC_PREMIUM` | `RECEIVE_ORIGIC_PREMIUM` | 元 | 收到原保险合同保费取得的现金 |
| `RECEIVE_REINSURE_NET` | `RECEIVE_REINSURE_NET` | 元 | 收到再保险业务现金净额 |
| `INSURED_INVEST_ADD` | `INSURED_INVEST_ADD` | 元 | 保户储金及投资款净增加额 |
| `DISPOSAL_TFA_ADD` | `DISPOSAL_TFA_ADD` | 元 | 处置交易性金融资产净增加额 |
| `RECEIVE_INTEREST_COMMISSION` | `RECEIVE_INTEREST_COMMISSION` | 元 | 收取利息、手续费及佣金的现金 |
| `BORROW_FUND_ADD` | `BORROW_FUND_ADD` | 元 | 拆入资金净增加额 |
| `LOAN_ADVANCE_REDUCE` | `LOAN_ADVANCE_REDUCE` | 元 | 发放贷款及垫款的净减少额 |
| `REPO_BUSINESS_ADD` | `REPO_BUSINESS_ADD` | 元 | 回购业务资金净增加额 |
| `RECEIVE_TAX_REFUND` | `RECEIVE_TAX_REFUND` | 元 | 收到的税收返还 |
| `RECEIVE_OTHER_OPERATE` | `RECEIVE_OTHER_OPERATE` | 元 | 收到其他与经营活动有关的现金 |
| `OPERATE_INFLOW_OTHER` | `OPERATE_INFLOW_OTHER` | 元 | 经营活动现金流入的其他项目 |
| `OPERATE_INFLOW_BALANCE` | `OPERATE_INFLOW_BALANCE` | 元 | 经营活动现金流入的平衡项目 |
| `TOTAL_OPERATE_INFLOW` | `TOTAL_OPERATE_INFLOW` | 元 | 经营活动现金流入小计 |
| `BUY_SERVICES` | `BUY_SERVICES` | 元 | 购买商品、接受劳务支付的现金 |
| `LOAN_ADVANCE_ADD` | `LOAN_ADVANCE_ADD` | 元 | 客户贷款及垫款净增加额 |
| `PBC_INTERBANK_ADD` | `PBC_INTERBANK_ADD` | 元 | 存放中央银行和同业款项净增加额 |
| `PAY_ORIGIC_COMPENSATE` | `PAY_ORIGIC_COMPENSATE` | 元 | 支付原保险合同赔付等款项的现金 |
| `PAY_INTEREST_COMMISSION` | `PAY_INTEREST_COMMISSION` | 元 | 支付利息、手续费及佣金的现金 |
| `PAY_POLICY_BONUS` | `PAY_POLICY_BONUS` | 元 | 支付保单红利的现金 |
| `PAY_STAFF_CASH` | `PAY_STAFF_CASH` | 元 | 支付给职工以及为职工支付的现金 |
| `PAY_ALL_TAX` | `PAY_ALL_TAX` | 元 | 支付的各项税费 |
| `PAY_OTHER_OPERATE` | `PAY_OTHER_OPERATE` | 元 | 支付其他与经营活动有关的现金 |
| `OPERATE_OUTFLOW_OTHER` | `OPERATE_OUTFLOW_OTHER` | 元 | 经营活动现金流出的其他项目 |
| `OPERATE_OUTFLOW_BALANCE` | `OPERATE_OUTFLOW_BALANCE` | 元 | 经营活动现金流出的平衡项目 |
| `TOTAL_OPERATE_OUTFLOW` | `TOTAL_OPERATE_OUTFLOW` | 元 | 经营活动现金流出小计 |
| `OPERATE_NETCASH_OTHER` | `OPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCE` | `OPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATE` | `NETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `WITHDRAW_INVEST` | `WITHDRAW_INVEST` | 元 | 收回投资收到的现金 |
| `RECEIVE_INVEST_INCOME` | `RECEIVE_INVEST_INCOME` | 元 | 取得投资收益收到的现金 |
| `DISPOSAL_LONG_ASSET` | `DISPOSAL_LONG_ASSET` | 元 | 处置固定资产、无形资产和其他长期资产收回的现金净额 |
| `DISPOSAL_SUBSIDIARY_OTHER` | `DISPOSAL_SUBSIDIARY_OTHER` | 元 | 处置子公司及其他营业单位收到的现金 |
| `REDUCE_PLEDGE_TIMEDEPOSITS` | `REDUCE_PLEDGE_TIMEDEPOSITS` | 元 | 减少质押和定期存款所收到的现金 |
| `RECEIVE_OTHER_INVEST` | `RECEIVE_OTHER_INVEST` | 元 | 收到的其他与投资活动有关的现金 |
| `INVEST_INFLOW_OTHER` | `INVEST_INFLOW_OTHER` | 元 | 投资活动现金流入的其他项目 |
| `INVEST_INFLOW_BALANCE` | `INVEST_INFLOW_BALANCE` | 元 | 投资活动现金流入的平衡项目 |
| `TOTAL_INVEST_INFLOW` | `TOTAL_INVEST_INFLOW` | 元 | 投资活动现金流入小计 |
| `CONSTRUCT_LONG_ASSET` | `CONSTRUCT_LONG_ASSET` | 元 | 购建固定资产、无形资产和其他长期资产支付的现金 |
| `INVEST_PAY_CASH` | `INVEST_PAY_CASH` | 元 | 投资支付的现金 |
| `PLEDGE_LOAN_ADD` | `PLEDGE_LOAN_ADD` | 元 | 质押贷款净增加额 |
| `OBTAIN_SUBSIDIARY_OTHER` | `OBTAIN_SUBSIDIARY_OTHER` | 元 | 取得子公司及其他营业单位支付的现金净额 |
| `ADD_PLEDGE_TIMEDEPOSITS` | `ADD_PLEDGE_TIMEDEPOSITS` | 元 | 增加质押和定期存款所支付的现金 |
| `PAY_OTHER_INVEST` | `PAY_OTHER_INVEST` | 元 | 支付其他与投资活动有关的现金 |
| `INVEST_OUTFLOW_OTHER` | `INVEST_OUTFLOW_OTHER` | 元 | 投资活动现金流出的其他项目 |
| `INVEST_OUTFLOW_BALANCE` | `INVEST_OUTFLOW_BALANCE` | 元 | 投资活动现金流出的平衡项目 |
| `TOTAL_INVEST_OUTFLOW` | `TOTAL_INVEST_OUTFLOW` | 元 | 投资活动现金流出小计 |
| `INVEST_NETCASH_OTHER` | `INVEST_NETCASH_OTHER` | 元 | 投资活动产生的现金流量净额其他项目 |
| `INVEST_NETCASH_BALANCE` | `INVEST_NETCASH_BALANCE` | 元 | 投资活动产生的现金流量净额平衡项目 |
| `NETCASH_INVEST` | `NETCASH_INVEST` | 元 | 投资活动产生的现金流量净额 |
| `ACCEPT_INVEST_CASH` | `ACCEPT_INVEST_CASH` | 元 | 吸收投资收到的现金 |
| `SUBSIDIARY_ACCEPT_INVEST` | `SUBSIDIARY_ACCEPT_INVEST` | 元 | 其中:子公司吸收少数股东投资收到的现金 |
| `RECEIVE_LOAN_CASH` | `RECEIVE_LOAN_CASH` | 元 | 取得借款收到的现金 |
| `ISSUE_BOND` | `ISSUE_BOND` | 元 | 发行债券收到的现金 |
| `RECEIVE_OTHER_FINANCE` | `RECEIVE_OTHER_FINANCE` | 元 | 收到的其他与筹资活动有关的现金 |
| `FINANCE_INFLOW_OTHER` | `FINANCE_INFLOW_OTHER` | 元 | 筹资活动现金流入的其他项目 |
| `FINANCE_INFLOW_BALANCE` | `FINANCE_INFLOW_BALANCE` | 元 | 筹资活动现金流入的平衡项目 |
| `TOTAL_FINANCE_INFLOW` | `TOTAL_FINANCE_INFLOW` | 元 | 筹资活动现金流入小计 |
| `PAY_DEBT_CASH` | `PAY_DEBT_CASH` | 元 | 偿还债务所支付的现金 |
| `ASSIGN_DIVIDEND_PORFIT` | `ASSIGN_DIVIDEND_PORFIT` | 元 | 分配股利、利润或偿付利息支付的现金 |
| `SUBSIDIARY_PAY_DIVIDEND` | `SUBSIDIARY_PAY_DIVIDEND` | 元 | 其中:子公司支付给少数股东的股利、利润 |
| `BUY_SUBSIDIARY_EQUITY` | `BUY_SUBSIDIARY_EQUITY` | 元 | 购买子公司少数股权而支付的现金 |
| `PAY_OTHER_FINANCE` | `PAY_OTHER_FINANCE` | 元 | 支付的其他与筹资活动有关的现金 |
| `SUBSIDIARY_REDUCE_CASH` | `SUBSIDIARY_REDUCE_CASH` | 元 | 其中:子公司减资支付给少数股东的现金 |
| `FINANCE_OUTFLOW_OTHER` | `FINANCE_OUTFLOW_OTHER` | 元 | 筹资活动现金流出的其他项目 |
| `FINANCE_OUTFLOW_BALANCE` | `FINANCE_OUTFLOW_BALANCE` | 元 | 筹资活动现金流出的平衡项目 |
| `TOTAL_FINANCE_OUTFLOW` | `TOTAL_FINANCE_OUTFLOW` | 元 | 筹资活动现金流出小计 |
| `FINANCE_NETCASH_OTHER` | `FINANCE_NETCASH_OTHER` | 元 | 筹资活动产生的现金流量净额其他项目 |
| `FINANCE_NETCASH_BALANCE` | `FINANCE_NETCASH_BALANCE` | 元 | 筹资活动产生的现金流量净额平衡项目 |
| `NETCASH_FINANCE` | `NETCASH_FINANCE` | 元 | 筹资活动产生的现金流量净额 |
| `RATE_CHANGE_EFFECT` | `RATE_CHANGE_EFFECT` | 元 | 汇率变动对现金及现金等价物的影响 |
| `CCE_ADD_OTHER` | `CCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCE` | `CCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADD` | `CCE_ADD` | 元 | 现金及现金等价物净增加额 |
| `BEGIN_CCE` | `BEGIN_CCE` | 元 | 加:期初现金及现金等价物余额 |
| `END_CCE_OTHER` | `END_CCE_OTHER` | 元 | 期末现金及现金等价物余额其他项目 |
| `END_CCE_BALANCE` | `END_CCE_BALANCE` | 元 | 期末现金及现金等价物余额平衡项目 |
| `END_CCE` | `END_CCE` | 元 | 期末现金及现金等价物余额 |
| `NETPROFIT` | `NETPROFIT` | 元 | 净利润 |
| `ASSET_IMPAIRMENT` | `ASSET_IMPAIRMENT` | 元 | 资产减值准备 |
| `FA_IR_DEPR` | `FA_IR_DEPR` | 元 | 固定资产和投资性房地产折旧 |
| `OILGAS_BIOLOGY_DEPR` | `OILGAS_BIOLOGY_DEPR` | 元 | 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧 |
| `IR_DEPR` | `IR_DEPR` | 元 | 投资性房地产折旧 |
| `IA_AMORTIZE` | `IA_AMORTIZE` | 元 | 无形资产摊销 |
| `LPE_AMORTIZE` | `LPE_AMORTIZE` | 元 | 长期待摊费用摊销 |
| `DEFER_INCOME_AMORTIZE` | `DEFER_INCOME_AMORTIZE` | 元 | 递延收益摊销 |
| `PREPAID_EXPENSE_REDUCE` | `PREPAID_EXPENSE_REDUCE` | 元 | 待摊费用的减少 |
| `ACCRUED_EXPENSE_ADD` | `ACCRUED_EXPENSE_ADD` | 元 | 预提费用的增加 |
| `DISPOSAL_LONGASSET_LOSS` | `DISPOSAL_LONGASSET_LOSS` | 元 | 处置固定资产、无形资产和其他长期资产的损失 |
| `FA_SCRAP_LOSS` | `FA_SCRAP_LOSS` | 元 | 固定资产报废损失 |
| `FAIRVALUE_CHANGE_LOSS` | `FAIRVALUE_CHANGE_LOSS` | 元 | 公允价值变动损失 |
| `FINANCE_EXPENSE` | `FINANCE_EXPENSE` | 元 | 财务费用 |
| `INVEST_LOSS` | `INVEST_LOSS` | 元 | 投资损失 |
| `DEFER_TAX` | `DEFER_TAX` | 元 | 递延所得税 |
| `DT_ASSET_REDUCE` | `DT_ASSET_REDUCE` | 元 | 其中:递延所得税资产减少 |
| `DT_LIAB_ADD` | `DT_LIAB_ADD` | 元 | 递延所得税负债增加 |
| `PREDICT_LIAB_ADD` | `PREDICT_LIAB_ADD` | 元 | 预计负债的增加 |
| `INVENTORY_REDUCE` | `INVENTORY_REDUCE` | 元 | 存货的减少 |
| `OPERATE_RECE_REDUCE` | `OPERATE_RECE_REDUCE` | 元 | 经营性应收项目的减少 |
| `OPERATE_PAYABLE_ADD` | `OPERATE_PAYABLE_ADD` | 元 | 经营性应付项目的增加 |
| `OTHER` | `OTHER` | 元 | 其他 |
| `OPERATE_NETCASH_OTHERNOTE` | `OPERATE_NETCASH_OTHERNOTE` | 元 | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCENOTE` | `OPERATE_NETCASH_BALANCENOTE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATENOTE` | `NETCASH_OPERATENOTE` | 元 | 经营活动产生的现金流量净额 |
| `DEBT_TRANSFER_CAPITAL` | `DEBT_TRANSFER_CAPITAL` | 元 | 债务转为资本 |
| `CONVERT_BOND_1YEAR` | `CONVERT_BOND_1YEAR` | 元 | 一年内到期的可转换公司债券 |
| `FINLEASE_OBTAIN_FA` | `FINLEASE_OBTAIN_FA` | 元 | 融资租入固定资产 |
| `UNINVOLVE_INVESTFIN_OTHER` | `UNINVOLVE_INVESTFIN_OTHER` | 元 | 不涉及现金收支的投资和筹资活动金额其他项目 |
| `END_CASH` | `END_CASH` | 元 | 现金的期末余额 |
| `BEGIN_CASH` | `BEGIN_CASH` | 元 | 减:现金的期初余额 |
| `END_CASH_EQUIVALENTS` | `END_CASH_EQUIVALENTS` | 元 | 加:现金等价物的期末余额 |
| `BEGIN_CASH_EQUIVALENTS` | `BEGIN_CASH_EQUIVALENTS` | 元 | 减:现金等价物的期初余额 |
| `CCE_ADD_OTHERNOTE` | `CCE_ADD_OTHERNOTE` | 元 | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCENOTE` | `CCE_ADD_BALANCENOTE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADDNOTE` | `CCE_ADDNOTE` | 元 | 现金及现金等价物的净增加额 |
| `SALES_SERVICES_YOY` | `SALES_SERVICES_YOY` | % | 销售商品、提供劳务收到的现金 |
| `DEPOSIT_INTERBANK_ADD_YOY` | `DEPOSIT_INTERBANK_ADD_YOY` | % | 客户存款和同业存放款项净增加额 |
| `LOAN_PBC_ADD_YOY` | `LOAN_PBC_ADD_YOY` | % | 向中央银行借款净增加额 |
| `OFI_BF_ADD_YOY` | `OFI_BF_ADD_YOY` | % | 向其他金融机构拆入资金净增加额 |
| `RECEIVE_ORIGIC_PREMIUM_YOY` | `RECEIVE_ORIGIC_PREMIUM_YOY` | % | 收到原保险合同保费取得的现金 |
| `RECEIVE_REINSURE_NET_YOY` | `RECEIVE_REINSURE_NET_YOY` | % | 收到再保险业务现金净额 |
| `INSURED_INVEST_ADD_YOY` | `INSURED_INVEST_ADD_YOY` | % | 保户储金及投资款净增加额 |
| `DISPOSAL_TFA_ADD_YOY` | `DISPOSAL_TFA_ADD_YOY` | % | 处置交易性金融资产净增加额 |
| `RECEIVE_INTEREST_COMMISSION_YOY` | `RECEIVE_INTEREST_COMMISSION_YOY` | % | 收取利息、手续费及佣金的现金 |
| `BORROW_FUND_ADD_YOY` | `BORROW_FUND_ADD_YOY` | % | 拆入资金净增加额 |
| `LOAN_ADVANCE_REDUCE_YOY` | `LOAN_ADVANCE_REDUCE_YOY` | % | 发放贷款及垫款的净减少额 |
| `REPO_BUSINESS_ADD_YOY` | `REPO_BUSINESS_ADD_YOY` | % | 回购业务资金净增加额 |
| `RECEIVE_TAX_REFUND_YOY` | `RECEIVE_TAX_REFUND_YOY` | % | 收到的税收返还 |
| `RECEIVE_OTHER_OPERATE_YOY` | `RECEIVE_OTHER_OPERATE_YOY` | % | 收到其他与经营活动有关的现金 |
| `OPERATE_INFLOW_OTHER_YOY` | `OPERATE_INFLOW_OTHER_YOY` | % | 经营活动现金流入的其他项目 |
| `OPERATE_INFLOW_BALANCE_YOY` | `OPERATE_INFLOW_BALANCE_YOY` | % | 经营活动现金流入的平衡项目 |
| `TOTAL_OPERATE_INFLOW_YOY` | `TOTAL_OPERATE_INFLOW_YOY` | % | 经营活动现金流入小计 |
| `BUY_SERVICES_YOY` | `BUY_SERVICES_YOY` | % | 购买商品、接受劳务支付的现金 |
| `LOAN_ADVANCE_ADD_YOY` | `LOAN_ADVANCE_ADD_YOY` | % | 客户贷款及垫款净增加额 |
| `PBC_INTERBANK_ADD_YOY` | `PBC_INTERBANK_ADD_YOY` | % | 存放中央银行和同业款项净增加额 |
| `PAY_ORIGIC_COMPENSATE_YOY` | `PAY_ORIGIC_COMPENSATE_YOY` | % | 支付原保险合同赔付等款项的现金 |
| `PAY_INTEREST_COMMISSION_YOY` | `PAY_INTEREST_COMMISSION_YOY` | % | 支付利息、手续费及佣金的现金 |
| `PAY_POLICY_BONUS_YOY` | `PAY_POLICY_BONUS_YOY` | % | 支付保单红利的现金 |
| `PAY_STAFF_CASH_YOY` | `PAY_STAFF_CASH_YOY` | % | 支付给职工以及为职工支付的现金 |
| `PAY_ALL_TAX_YOY` | `PAY_ALL_TAX_YOY` | % | 支付的各项税费 |
| `PAY_OTHER_OPERATE_YOY` | `PAY_OTHER_OPERATE_YOY` | % | 支付其他与经营活动有关的现金 |
| `OPERATE_OUTFLOW_OTHER_YOY` | `OPERATE_OUTFLOW_OTHER_YOY` | % | 经营活动现金流出的其他项目 |
| `OPERATE_OUTFLOW_BALANCE_YOY` | `OPERATE_OUTFLOW_BALANCE_YOY` | % | 经营活动现金流出的平衡项目 |
| `TOTAL_OPERATE_OUTFLOW_YOY` | `TOTAL_OPERATE_OUTFLOW_YOY` | % | 经营活动现金流出小计 |
| `OPERATE_NETCASH_OTHER_YOY` | `OPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCE_YOY` | `OPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATE_YOY` | `NETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `WITHDRAW_INVEST_YOY` | `WITHDRAW_INVEST_YOY` | % | 收回投资收到的现金 |
| `RECEIVE_INVEST_INCOME_YOY` | `RECEIVE_INVEST_INCOME_YOY` | % | 取得投资收益收到的现金 |
| `DISPOSAL_LONG_ASSET_YOY` | `DISPOSAL_LONG_ASSET_YOY` | % | 处置固定资产、无形资产和其他长期资产收回的现金净额 |
| `DISPOSAL_SUBSIDIARY_OTHER_YOY` | `DISPOSAL_SUBSIDIARY_OTHER_YOY` | % | 处置子公司及其他营业单位收到的现金 |
| `REDUCE_PLEDGE_TIMEDEPOSITS_YOY` | `REDUCE_PLEDGE_TIMEDEPOSITS_YOY` | % | 减少质押和定期存款所收到的现金 |
| `RECEIVE_OTHER_INVEST_YOY` | `RECEIVE_OTHER_INVEST_YOY` | % | 收到的其他与投资活动有关的现金 |
| `INVEST_INFLOW_OTHER_YOY` | `INVEST_INFLOW_OTHER_YOY` | % | 投资活动现金流入的其他项目 |
| `INVEST_INFLOW_BALANCE_YOY` | `INVEST_INFLOW_BALANCE_YOY` | % | 投资活动现金流入的平衡项目 |
| `TOTAL_INVEST_INFLOW_YOY` | `TOTAL_INVEST_INFLOW_YOY` | % | 投资活动现金流入小计 |
| `CONSTRUCT_LONG_ASSET_YOY` | `CONSTRUCT_LONG_ASSET_YOY` | % | 购建固定资产、无形资产和其他长期资产支付的现金 |
| `INVEST_PAY_CASH_YOY` | `INVEST_PAY_CASH_YOY` | % | 投资支付的现金 |
| `PLEDGE_LOAN_ADD_YOY` | `PLEDGE_LOAN_ADD_YOY` | % | 质押贷款净增加额 |
| `OBTAIN_SUBSIDIARY_OTHER_YOY` | `OBTAIN_SUBSIDIARY_OTHER_YOY` | % | 取得子公司及其他营业单位支付的现金净额 |
| `ADD_PLEDGE_TIMEDEPOSITS_YOY` | `ADD_PLEDGE_TIMEDEPOSITS_YOY` | % | 增加质押和定期存款所支付的现金 |
| `PAY_OTHER_INVEST_YOY` | `PAY_OTHER_INVEST_YOY` | % | 支付其他与投资活动有关的现金 |
| `INVEST_OUTFLOW_OTHER_YOY` | `INVEST_OUTFLOW_OTHER_YOY` | % | 投资活动现金流出的其他项目 |
| `INVEST_OUTFLOW_BALANCE_YOY` | `INVEST_OUTFLOW_BALANCE_YOY` | % | 投资活动现金流出的平衡项目 |
| `TOTAL_INVEST_OUTFLOW_YOY` | `TOTAL_INVEST_OUTFLOW_YOY` | % | 投资活动现金流出小计 |
| `INVEST_NETCASH_OTHER_YOY` | `INVEST_NETCASH_OTHER_YOY` | % | 投资活动产生的现金流量净额其他项目 |
| `INVEST_NETCASH_BALANCE_YOY` | `INVEST_NETCASH_BALANCE_YOY` | % | 投资活动产生的现金流量净额平衡项目 |
| `NETCASH_INVEST_YOY` | `NETCASH_INVEST_YOY` | % | 投资活动产生的现金流量净额 |
| `ACCEPT_INVEST_CASH_YOY` | `ACCEPT_INVEST_CASH_YOY` | % | 吸收投资收到的现金 |
| `SUBSIDIARY_ACCEPT_INVEST_YOY` | `SUBSIDIARY_ACCEPT_INVEST_YOY` | % | 其中:子公司吸收少数股东投资收到的现金 |
| `RECEIVE_LOAN_CASH_YOY` | `RECEIVE_LOAN_CASH_YOY` | % | 取得借款收到的现金 |
| `ISSUE_BOND_YOY` | `ISSUE_BOND_YOY` | % | 发行债券收到的现金 |
| `RECEIVE_OTHER_FINANCE_YOY` | `RECEIVE_OTHER_FINANCE_YOY` | % | 收到的其他与筹资活动有关的现金 |
| `FINANCE_INFLOW_OTHER_YOY` | `FINANCE_INFLOW_OTHER_YOY` | % | 筹资活动现金流入的其他项目 |
| `FINANCE_INFLOW_BALANCE_YOY` | `FINANCE_INFLOW_BALANCE_YOY` | % | 筹资活动现金流入的平衡项目 |
| `TOTAL_FINANCE_INFLOW_YOY` | `TOTAL_FINANCE_INFLOW_YOY` | % | 筹资活动现金流入小计 |
| `PAY_DEBT_CASH_YOY` | `PAY_DEBT_CASH_YOY` | % | 偿还债务所支付的现金 |
| `ASSIGN_DIVIDEND_PORFIT_YOY` | `ASSIGN_DIVIDEND_PORFIT_YOY` | % | 分配股利、利润或偿付利息支付的现金 |
| `SUBSIDIARY_PAY_DIVIDEND_YOY` | `SUBSIDIARY_PAY_DIVIDEND_YOY` | % | 其中:子公司支付给少数股东的股利、利润 |
| `BUY_SUBSIDIARY_EQUITY_YOY` | `BUY_SUBSIDIARY_EQUITY_YOY` | % | 购买子公司少数股权而支付的现金 |
| `PAY_OTHER_FINANCE_YOY` | `PAY_OTHER_FINANCE_YOY` | % | 支付的其他与筹资活动有关的现金 |
| `SUBSIDIARY_REDUCE_CASH_YOY` | `SUBSIDIARY_REDUCE_CASH_YOY` | % | 其中:子公司减资支付给少数股东的现金 |
| `FINANCE_OUTFLOW_OTHER_YOY` | `FINANCE_OUTFLOW_OTHER_YOY` | % | 筹资活动现金流出的其他项目 |
| `FINANCE_OUTFLOW_BALANCE_YOY` | `FINANCE_OUTFLOW_BALANCE_YOY` | % | 筹资活动现金流出的平衡项目 |
| `TOTAL_FINANCE_OUTFLOW_YOY` | `TOTAL_FINANCE_OUTFLOW_YOY` | % | 筹资活动现金流出小计 |
| `FINANCE_NETCASH_OTHER_YOY` | `FINANCE_NETCASH_OTHER_YOY` | % | 筹资活动产生的现金流量净额其他项目 |
| `FINANCE_NETCASH_BALANCE_YOY` | `FINANCE_NETCASH_BALANCE_YOY` | % | 筹资活动产生的现金流量净额平衡项目 |
| `NETCASH_FINANCE_YOY` | `NETCASH_FINANCE_YOY` | % | 筹资活动产生的现金流量净额 |
| `RATE_CHANGE_EFFECT_YOY` | `RATE_CHANGE_EFFECT_YOY` | % | 汇率变动对现金及现金等价物的影响 |
| `CCE_ADD_OTHER_YOY` | `CCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCE_YOY` | `CCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADD_YOY` | `CCE_ADD_YOY` | % | 现金及现金等价物净增加额 |
| `BEGIN_CCE_YOY` | `BEGIN_CCE_YOY` | % | 加:期初现金及现金等价物余额 |
| `END_CCE_OTHER_YOY` | `END_CCE_OTHER_YOY` | % | 期末现金及现金等价物余额其他项目 |
| `END_CCE_BALANCE_YOY` | `END_CCE_BALANCE_YOY` | % | 期末现金及现金等价物余额平衡项目 |
| `END_CCE_YOY` | `END_CCE_YOY` | % | 期末现金及现金等价物余额 |
| `NETPROFIT_YOY` | `NETPROFIT_YOY` | % | 净利润 |
| `ASSET_IMPAIRMENT_YOY` | `ASSET_IMPAIRMENT_YOY` | % | 资产减值准备 |
| `FA_IR_DEPR_YOY` | `FA_IR_DEPR_YOY` | % | 固定资产和投资性房地产折旧 |
| `OILGAS_BIOLOGY_DEPR_YOY` | `OILGAS_BIOLOGY_DEPR_YOY` | % | 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧 |
| `IR_DEPR_YOY` | `IR_DEPR_YOY` | % | 投资性房地产折旧 |
| `IA_AMORTIZE_YOY` | `IA_AMORTIZE_YOY` | % | 无形资产摊销 |
| `LPE_AMORTIZE_YOY` | `LPE_AMORTIZE_YOY` | % | 长期待摊费用摊销 |
| `DEFER_INCOME_AMORTIZE_YOY` | `DEFER_INCOME_AMORTIZE_YOY` | % | 递延收益摊销 |
| `PREPAID_EXPENSE_REDUCE_YOY` | `PREPAID_EXPENSE_REDUCE_YOY` | % | 待摊费用的减少 |
| `ACCRUED_EXPENSE_ADD_YOY` | `ACCRUED_EXPENSE_ADD_YOY` | % | 预提费用的增加 |
| `DISPOSAL_LONGASSET_LOSS_YOY` | `DISPOSAL_LONGASSET_LOSS_YOY` | % | 处置固定资产、无形资产和其他长期资产的损失 |
| `FA_SCRAP_LOSS_YOY` | `FA_SCRAP_LOSS_YOY` | % | 固定资产报废损失 |
| `FAIRVALUE_CHANGE_LOSS_YOY` | `FAIRVALUE_CHANGE_LOSS_YOY` | % | 公允价值变动损失 |
| `FINANCE_EXPENSE_YOY` | `FINANCE_EXPENSE_YOY` | % | 财务费用 |
| `INVEST_LOSS_YOY` | `INVEST_LOSS_YOY` | % | 投资损失 |
| `DEFER_TAX_YOY` | `DEFER_TAX_YOY` | % | 递延所得税 |
| `DT_ASSET_REDUCE_YOY` | `DT_ASSET_REDUCE_YOY` | % | 其中:递延所得税资产减少 |
| `DT_LIAB_ADD_YOY` | `DT_LIAB_ADD_YOY` | % | 递延所得税负债增加 |
| `PREDICT_LIAB_ADD_YOY` | `PREDICT_LIAB_ADD_YOY` | % | 预计负债的增加 |
| `INVENTORY_REDUCE_YOY` | `INVENTORY_REDUCE_YOY` | % | 存货的减少 |
| `OPERATE_RECE_REDUCE_YOY` | `OPERATE_RECE_REDUCE_YOY` | % | 经营性应收项目的减少 |
| `OPERATE_PAYABLE_ADD_YOY` | `OPERATE_PAYABLE_ADD_YOY` | % | 经营性应付项目的增加 |
| `OTHER_YOY` | `OTHER_YOY` | % | 其他 |
| `OPERATE_NETCASH_OTHERNOTE_YOY` | `OPERATE_NETCASH_OTHERNOTE_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCENOTE_YOY` | `OPERATE_NETCASH_BALANCENOTE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATENOTE_YOY` | `NETCASH_OPERATENOTE_YOY` | % | 经营活动产生的现金流量净额 |
| `DEBT_TRANSFER_CAPITAL_YOY` | `DEBT_TRANSFER_CAPITAL_YOY` | % | 债务转为资本 |
| `CONVERT_BOND_1YEAR_YOY` | `CONVERT_BOND_1YEAR_YOY` | % | 一年内到期的可转换公司债券 |
| `FINLEASE_OBTAIN_FA_YOY` | `FINLEASE_OBTAIN_FA_YOY` | % | 融资租入固定资产 |
| `UNINVOLVE_INVESTFIN_OTHER_YOY` | `UNINVOLVE_INVESTFIN_OTHER_YOY` | % | 不涉及现金收支的投资和筹资活动金额其他项目 |
| `END_CASH_YOY` | `END_CASH_YOY` | % | 现金的期末余额 |
| `BEGIN_CASH_YOY` | `BEGIN_CASH_YOY` | % | 减:现金的期初余额 |
| `END_CASH_EQUIVALENTS_YOY` | `END_CASH_EQUIVALENTS_YOY` | % | 加:现金等价物的期末余额 |
| `BEGIN_CASH_EQUIVALENTS_YOY` | `BEGIN_CASH_EQUIVALENTS_YOY` | % | 减:现金等价物的期初余额 |
| `CCE_ADD_OTHERNOTE_YOY` | `CCE_ADD_OTHERNOTE_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCENOTE_YOY` | `CCE_ADD_BALANCENOTE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADDNOTE_YOY` | `CCE_ADDNOTE_YOY` | % | 现金及现金等价物的净增加额 |
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `MINORITY_INTEREST` | `MINORITY_INTEREST` | 元 | 少数股东损益 |
| `MINORITY_INTEREST_YOY` | `MINORITY_INTEREST_YOY` | % | 少数股东损益 |
| `USERIGHT_ASSET_AMORTIZE` | `USERIGHT_ASSET_AMORTIZE` | 元 | 上游列名 USERIGHT_ASSET_AMORTIZE（未核实） |
| `USERIGHT_ASSET_AMORTIZE_YOY` | `USERIGHT_ASSET_AMORTIZE_YOY` | % | 上游列名 USERIGHT_ASSET_AMORTIZE_YOY（未核实） |
| `DEPOSIT_IOFI_OTHER` | `DEPOSIT_IOFI_OTHER` | 元 | 客户存款和同业及其他金融机构存放款项净增加额 |
| `CUSTOMER_DEPOSIT_ADD` | `CUSTOMER_DEPOSIT_ADD` | 元 | 其中:客户存款净增加额 |
| `IOFI_ADD` | `IOFI_ADD` | 元 | 其中:同业及其他金融机构存放款项净增加额 |
| `PBC_IOFI_REDUCE` | `PBC_IOFI_REDUCE` | 元 | 存放中央银行和同业款项及其他金融机构净减少额 |
| `DEPOSIT_PBC_REDUCE` | `DEPOSIT_PBC_REDUCE` | 元 | 其中:存放中央银行款项净减少额 |
| `DEPOSIT_IOFI_REDUCE` | `DEPOSIT_IOFI_REDUCE` | 元 | 其中:存放同业及其他金融机构款项净减少额 |
| `BORROW_REPO_ADD` | `BORROW_REPO_ADD` | 元 | 拆入资金及卖出回购金融资产款净增加额 |
| `SELL_REPO_ADD` | `SELL_REPO_ADD` | 元 | 其中:卖出回购金融资产款净增加额 |
| `LEND_RESALE_REDUCE` | `LEND_RESALE_REDUCE` | 元 | 拆出资金及买入返售金融资产净减少额 |
| `LEND_FUND_REDUCE` | `LEND_FUND_REDUCE` | 元 | 其中:拆出资金净减少额 |
| `BUY_RESALE_REDUCE` | `BUY_RESALE_REDUCE` | 元 | 其中:买入返售金融资产净减少额 |
| `NET_CD` | `NET_CD` | 元 | 存款证净额 |
| `TRADE_FINLIAB_ADD` | `TRADE_FINLIAB_ADD` | 元 | 交易性金融负债净增加额 |
| `TRADE_FINASSET_REDUCE` | `TRADE_FINASSET_REDUCE` | 元 | 交易性金融资产净减少额 |
| `RECEIVE_INTEREST` | `RECEIVE_INTEREST` | 元 | 其中:收取利息的现金 |
| `RECEIVE_COMMISSION` | `RECEIVE_COMMISSION` | 元 | 其中:收取手续费及佣金的现金 |
| `DISPOSAL_MORTGAGE_ASSET` | `DISPOSAL_MORTGAGE_ASSET` | 元 | 处置抵债资产收到的现金 |
| `WITHDRAW_WRITEOFF_LOAN` | `WITHDRAW_WRITEOFF_LOAN` | 元 | 收回的已于以前年度核销的贷款 |
| `LOAN_PBC_REDUCE` | `LOAN_PBC_REDUCE` | 元 | 向中央银行借款净减少额 |
| `PBC_IOFI_ADD` | `PBC_IOFI_ADD` | 元 | 存放中央银行和同业及其他金融机构款项净增加额 |
| `DEPOSIT_PBC_ADD` | `DEPOSIT_PBC_ADD` | 元 | 其中:存放中央银行款项净增加额 |
| `DEPOSIT_IOFI_ADD` | `DEPOSIT_IOFI_ADD` | 元 | 其中:存放同业及其他金融机构款项净增加额 |
| `INTERBANK_OTHER_REDUCE` | `INTERBANK_OTHER_REDUCE` | 元 | 同业及其他机构存放款减少净额 |
| `ISSUED_CD_REDUCE` | `ISSUED_CD_REDUCE` | 元 | 已发行存款证净减少额 |
| `LEND_RESALE_ADD` | `LEND_RESALE_ADD` | 元 | 拆出资金及买入返售金融资产净增加额 |
| `LEND_FUND_ADD` | `LEND_FUND_ADD` | 元 | 其中:拆出资金净增加额 |
| `BUY_RESALE_ADD` | `BUY_RESALE_ADD` | 元 | 其中:买入返售金融资产净增加额 |
| `BORROW_REPO_REDUCE` | `BORROW_REPO_REDUCE` | 元 | 拆入资金及卖出回购金融资产款净减少额 |
| `BORROW_FUND_REDUCE` | `BORROW_FUND_REDUCE` | 元 | 其中:拆入资金净减少额 |
| `SELL_REPO_REDUCE` | `SELL_REPO_REDUCE` | 元 | 其中:卖出回购金融资产净减少额 |
| `TRADE_FINASSET_ADD` | `TRADE_FINASSET_ADD` | 元 | 交易性金融资产净增加额 |
| `TRADE_FINLIAB_REDUCE` | `TRADE_FINLIAB_REDUCE` | 元 | 交易性金融负债净减少额 |
| `PAY_INTEREST` | `PAY_INTEREST` | 元 | 其中:支付利息的现金 |
| `PAY_COMMISSION` | `PAY_COMMISSION` | 元 | 其中:支付手续费及佣金的现金 |
| `BUY_FIN_LEASE` | `BUY_FIN_LEASE` | 元 | 购买融资租赁资产支付的现金 |
| `ACCOUNTS_RECE_ADD` | `ACCOUNTS_RECE_ADD` | 元 | 应收账款净增加额 |
| `RECEIVE_DIVIDEND_PROFIT` | `RECEIVE_DIVIDEND_PROFIT` | 元 | 其中:分得股利或利润所收到的现金 |
| `DISPOSAL_SUBSIDIARY_JOINT` | `DISPOSAL_SUBSIDIARY_JOINT` | 元 | 处置子公司、联营企业及合营企业投资及其他企业收到的现金 |
| `ISSUE_SUBBOND` | `ISSUE_SUBBOND` | 元 | 其中:发行次级债券所收到的现金 |
| `ISSUE_OTHER_BOND` | `ISSUE_OTHER_BOND` | 元 | 其中:发行其他债券所收到的现金 |
| `ISSUE_CD` | `ISSUE_CD` | 元 | 发行存款证 |
| `RECEIVE_ADD_EQUITY` | `RECEIVE_ADD_EQUITY` | 元 | 增加股本所收到的现金 |
| `PAY_BOND_INTEREST` | `PAY_BOND_INTEREST` | 元 | 偿付债券利息支付的现金 |
| `ISSUE_SHARES_EXPENSE` | `ISSUE_SHARES_EXPENSE` | 元 | 股份发行支付的费用 |
| `PROVISION_INVEST_IMPAIRMENT` | `PROVISION_INVEST_IMPAIRMENT` | 元 | 计提投资减值准备 |
| `TRANSFER_INVEST_IMPAIRMENT` | `TRANSFER_INVEST_IMPAIRMENT` | 元 | 转回投资减值准备 |
| `PROVISION_LOAN_IMPAIRMENT` | `PROVISION_LOAN_IMPAIRMENT` | 元 | 计提贷款减值准备 |
| `OTHER_ASSET_IMPAIRMENT` | `OTHER_ASSET_IMPAIRMENT` | 元 | 计提其他资产减值准备 |
| `PROVISION_PREDICT_LIAB` | `PROVISION_PREDICT_LIAB` | 元 | 计提预计负债 |
| `FIXED_ASSET_DEPR` | `FIXED_ASSET_DEPR` | 元 | 固定资产折旧 |
| `IA_LPE_AMORTIZE` | `IA_LPE_AMORTIZE` | 元 | 无形资产及长期待摊费用等摊销 |
| `LONGASSET_AMORTIZE` | `LONGASSET_AMORTIZE` | 元 | 长期资产摊销 |
| `RECEIVE_WRITEOFF` | `RECEIVE_WRITEOFF` | 元 | 收到已核销款项 |
| `EXCHANGE_LOSS` | `EXCHANGE_LOSS` | 元 | 汇兑损失 |
| `BOND_INTEREST_EXPENSE` | `BOND_INTEREST_EXPENSE` | 元 | 发行债券利息支出 |
| `LOAN_REDUCE` | `LOAN_REDUCE` | 元 | 贷款的减少 |
| `DEPOSIT_ADD` | `DEPOSIT_ADD` | 元 | 存款的增加 |
| `LEND_ADD` | `LEND_ADD` | 元 | 拆借款项的净增加 |
| `FINASSET_REDUCE` | `FINASSET_REDUCE` | 元 | 金融性资产的减少 |
| `FINLIAB_ADD` | `FINLIAB_ADD` | 元 | 金融性负债的增加 |
| `FBOPERATE_NETCASH_OTHER` | `FBOPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `FBOPERATE_NETCASH_BALANCE` | `FBOPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `FBNETCASH_OPERATE` | `FBNETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `FBCCE_ADD_OTHER` | `FBCCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `FBCCE_ADD_BALANCE` | `FBCCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `FBCCE_ADD` | `FBCCE_ADD` | 元 | 现金及现金等价物的净增加额 |
| `CREDIT_IMPAIRMENT_INCOME` | `CREDIT_IMPAIRMENT_INCOME` | 元 | 信用减值损失(新) |
| `DEPOSIT_IOFI_OTHER_YOY` | `DEPOSIT_IOFI_OTHER_YOY` | % | 客户存款和同业及其他金融机构存放款项净增加额 |
| `CUSTOMER_DEPOSIT_ADD_YOY` | `CUSTOMER_DEPOSIT_ADD_YOY` | % | 其中:客户存款净增加额 |
| `IOFI_ADD_YOY` | `IOFI_ADD_YOY` | % | 其中:同业及其他金融机构存放款项净增加额 |
| `PBC_IOFI_REDUCE_YOY` | `PBC_IOFI_REDUCE_YOY` | % | 存放中央银行和同业款项及其他金融机构净减少额 |
| `DEPOSIT_PBC_REDUCE_YOY` | `DEPOSIT_PBC_REDUCE_YOY` | % | 其中:存放中央银行款项净减少额 |
| `DEPOSIT_IOFI_REDUCE_YOY` | `DEPOSIT_IOFI_REDUCE_YOY` | % | 其中:存放同业及其他金融机构款项净减少额 |
| `BORROW_REPO_ADD_YOY` | `BORROW_REPO_ADD_YOY` | % | 拆入资金及卖出回购金融资产款净增加额 |
| `SELL_REPO_ADD_YOY` | `SELL_REPO_ADD_YOY` | % | 其中:卖出回购金融资产款净增加额 |
| `LEND_RESALE_REDUCE_YOY` | `LEND_RESALE_REDUCE_YOY` | % | 拆出资金及买入返售金融资产净减少额 |
| `LEND_FUND_REDUCE_YOY` | `LEND_FUND_REDUCE_YOY` | % | 其中:拆出资金净减少额 |
| `BUY_RESALE_REDUCE_YOY` | `BUY_RESALE_REDUCE_YOY` | % | 其中:买入返售金融资产净减少额 |
| `NET_CD_YOY` | `NET_CD_YOY` | % | 存款证净额 |
| `TRADE_FINLIAB_ADD_YOY` | `TRADE_FINLIAB_ADD_YOY` | % | 交易性金融负债净增加额 |
| `TRADE_FINASSET_REDUCE_YOY` | `TRADE_FINASSET_REDUCE_YOY` | % | 交易性金融资产净减少额 |
| `RECEIVE_INTEREST_YOY` | `RECEIVE_INTEREST_YOY` | % | 其中:收取利息的现金 |
| `RECEIVE_COMMISSION_YOY` | `RECEIVE_COMMISSION_YOY` | % | 其中:收取手续费及佣金的现金 |
| `DISPOSAL_MORTGAGE_ASSET_YOY` | `DISPOSAL_MORTGAGE_ASSET_YOY` | % | 处置抵债资产收到的现金 |
| `WITHDRAW_WRITEOFF_LOAN_YOY` | `WITHDRAW_WRITEOFF_LOAN_YOY` | % | 收回的已于以前年度核销的贷款 |
| `LOAN_PBC_REDUCE_YOY` | `LOAN_PBC_REDUCE_YOY` | % | 向中央银行借款净减少额 |
| `PBC_IOFI_ADD_YOY` | `PBC_IOFI_ADD_YOY` | % | 存放中央银行和同业及其他金融机构款项净增加额 |
| `DEPOSIT_PBC_ADD_YOY` | `DEPOSIT_PBC_ADD_YOY` | % | 其中:存放中央银行款项净增加额 |
| `DEPOSIT_IOFI_ADD_YOY` | `DEPOSIT_IOFI_ADD_YOY` | % | 其中:存放同业及其他金融机构款项净增加额 |
| `INTERBANK_OTHER_REDUCE_YOY` | `INTERBANK_OTHER_REDUCE_YOY` | % | 同业及其他机构存放款减少净额 |
| `ISSUED_CD_REDUCE_YOY` | `ISSUED_CD_REDUCE_YOY` | % | 已发行存款证净减少额 |
| `LEND_RESALE_ADD_YOY` | `LEND_RESALE_ADD_YOY` | % | 拆出资金及买入返售金融资产净增加额 |
| `LEND_FUND_ADD_YOY` | `LEND_FUND_ADD_YOY` | % | 其中:拆出资金净增加额 |
| `BUY_RESALE_ADD_YOY` | `BUY_RESALE_ADD_YOY` | % | 其中:买入返售金融资产净增加额 |
| `BORROW_REPO_REDUCE_YOY` | `BORROW_REPO_REDUCE_YOY` | % | 拆入资金及卖出回购金融资产款净减少额 |
| `BORROW_FUND_REDUCE_YOY` | `BORROW_FUND_REDUCE_YOY` | % | 其中:拆入资金净减少额 |
| `SELL_REPO_REDUCE_YOY` | `SELL_REPO_REDUCE_YOY` | % | 其中:卖出回购金融资产净减少额 |
| `TRADE_FINASSET_ADD_YOY` | `TRADE_FINASSET_ADD_YOY` | % | 交易性金融资产净增加额 |
| `TRADE_FINLIAB_REDUCE_YOY` | `TRADE_FINLIAB_REDUCE_YOY` | % | 交易性金融负债净减少额 |
| `PAY_INTEREST_YOY` | `PAY_INTEREST_YOY` | % | 其中:支付利息的现金 |
| `PAY_COMMISSION_YOY` | `PAY_COMMISSION_YOY` | % | 其中:支付手续费及佣金的现金 |
| `BUY_FIN_LEASE_YOY` | `BUY_FIN_LEASE_YOY` | % | 购买融资租赁资产支付的现金 |
| `ACCOUNTS_RECE_ADD_YOY` | `ACCOUNTS_RECE_ADD_YOY` | % | 应收账款净增加额 |
| `RECEIVE_DIVIDEND_PROFIT_YOY` | `RECEIVE_DIVIDEND_PROFIT_YOY` | % | 其中:分得股利或利润所收到的现金 |
| `DISPOSAL_SUBSIDIARY_JOINT_YOY` | `DISPOSAL_SUBSIDIARY_JOINT_YOY` | % | 处置子公司、联营企业及合营企业投资及其他企业收到的现金 |
| `ISSUE_SUBBOND_YOY` | `ISSUE_SUBBOND_YOY` | % | 其中:发行次级债券所收到的现金 |
| `ISSUE_OTHER_BOND_YOY` | `ISSUE_OTHER_BOND_YOY` | % | 其中:发行其他债券所收到的现金 |
| `ISSUE_CD_YOY` | `ISSUE_CD_YOY` | % | 发行存款证 |
| `RECEIVE_ADD_EQUITY_YOY` | `RECEIVE_ADD_EQUITY_YOY` | % | 增加股本所收到的现金 |
| `PAY_BOND_INTEREST_YOY` | `PAY_BOND_INTEREST_YOY` | % | 偿付债券利息支付的现金 |
| `ISSUE_SHARES_EXPENSE_YOY` | `ISSUE_SHARES_EXPENSE_YOY` | % | 股份发行支付的费用 |
| `PROVISION_INVEST_IMPAIRMENT_YOY` | `PROVISION_INVEST_IMPAIRMENT_YOY` | % | 计提投资减值准备 |
| `TRANSFER_INVEST_IMPAIRMENT_YOY` | `TRANSFER_INVEST_IMPAIRMENT_YOY` | % | 转回投资减值准备 |
| `PROVISION_LOAN_IMPAIRMENT_YOY` | `PROVISION_LOAN_IMPAIRMENT_YOY` | % | 计提贷款减值准备 |
| `OTHER_ASSET_IMPAIRMENT_YOY` | `OTHER_ASSET_IMPAIRMENT_YOY` | % | 计提其他资产减值准备 |
| `PROVISION_PREDICT_LIAB_YOY` | `PROVISION_PREDICT_LIAB_YOY` | % | 计提预计负债 |
| `FIXED_ASSET_DEPR_YOY` | `FIXED_ASSET_DEPR_YOY` | % | 固定资产折旧 |
| `IA_LPE_AMORTIZE_YOY` | `IA_LPE_AMORTIZE_YOY` | % | 无形资产及长期待摊费用等摊销 |
| `LONGASSET_AMORTIZE_YOY` | `LONGASSET_AMORTIZE_YOY` | % | 长期资产摊销 |
| `RECEIVE_WRITEOFF_YOY` | `RECEIVE_WRITEOFF_YOY` | % | 收到已核销款项 |
| `EXCHANGE_LOSS_YOY` | `EXCHANGE_LOSS_YOY` | % | 汇兑损失 |
| `BOND_INTEREST_EXPENSE_YOY` | `BOND_INTEREST_EXPENSE_YOY` | % | 发行债券利息支出 |
| `LOAN_REDUCE_YOY` | `LOAN_REDUCE_YOY` | % | 贷款的减少 |
| `DEPOSIT_ADD_YOY` | `DEPOSIT_ADD_YOY` | % | 存款的增加 |
| `LEND_ADD_YOY` | `LEND_ADD_YOY` | % | 拆借款项的净增加 |
| `FINASSET_REDUCE_YOY` | `FINASSET_REDUCE_YOY` | % | 金融性资产的减少 |
| `FINLIAB_ADD_YOY` | `FINLIAB_ADD_YOY` | % | 金融性负债的增加 |
| `FBOPERATE_NETCASH_OTHER_YOY` | `FBOPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `FBOPERATE_NETCASH_BALANCE_YOY` | `FBOPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `FBNETCASH_OPERATE_YOY` | `FBNETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `FBCCE_ADD_OTHER_YOY` | `FBCCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `FBCCE_ADD_BALANCE_YOY` | `FBCCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `FBCCE_ADD_YOY` | `FBCCE_ADD_YOY` | % | 现金及现金等价物的净增加额 |
| `CREDIT_IMPAIRMENT_INCOME_YOY` | `CREDIT_IMPAIRMENT_INCOME_YOY` | % | 信用减值损失(新) |
| `OTHERFINTOOL_ADD` | `OTHERFINTOOL_ADD` | 元 | 购买、处置或发行其他金融工具净增加额 |
| `UNDERWRITE_SECURITY` | `UNDERWRITE_SECURITY` | 元 | 承销证券收到的现金净额 |
| `RECEIVE_AGENT_TRADE` | `RECEIVE_AGENT_TRADE` | 元 | 代理买卖证券收到的现金净额 |
| `RECEIVE_BUY_RESALE` | `RECEIVE_BUY_RESALE` | 元 | 买入返售金融资产收到的现金 |
| `RECEIVE_AGENT_UNDERWRITE` | `RECEIVE_AGENT_UNDERWRITE` | 元 | 代理承销证券收到的现金净额 |
| `TRADE_SETTLE_ADD` | `TRADE_SETTLE_ADD` | 元 | 客户交易结算资金增加 |
| `DIRECT_INVEST_ADD` | `DIRECT_INVEST_ADD` | 元 | 直接投资经营资金增加 |
| `PAY_BUY_RESALE` | `PAY_BUY_RESALE` | 元 | 买入返售金融资产支付的现金净额 |
| `DISPOSAL_TFA_REDUCE` | `DISPOSAL_TFA_REDUCE` | 元 | 处置交易性金融资产的净减少额 |
| `OTHERFINTOOL_REDUCE` | `OTHERFINTOOL_REDUCE` | 元 | 购买、处置或发行其他金融工具净减少额 |
| `TRADE_SETTLE_REDUCE` | `TRADE_SETTLE_REDUCE` | 元 | 客户交易结算资金减少 |
| `DIRECT_INVEST_REDUCE` | `DIRECT_INVEST_REDUCE` | 元 | 直接投资经营资金减少 |
| `REPO_BUSINESS_REDUCE` | `REPO_BUSINESS_REDUCE` | 元 | 回购业务资金净减少额 |
| `PAY_AGENT_TRADE` | `PAY_AGENT_TRADE` | 元 | 代理买卖证券支付的现金净额（净减少额） |
| `DISPOSAL_AFA_ADD` | `DISPOSAL_AFA_ADD` | 元 | 处置可供出售金融资产净增加额 |
| `DISPOSAL_AFA_REDUCE` | `DISPOSAL_AFA_REDUCE` | 元 | 处置可供出售金融资产净减少额 |
| `AFA_REDUCE` | `AFA_REDUCE` | 元 | 可供出售金融资产的减少 |
| `OTHERFINTOOL_ADD_YOY` | `OTHERFINTOOL_ADD_YOY` | % | 购买、处置或发行其他金融工具净增加额 |
| `UNDERWRITE_SECURITY_YOY` | `UNDERWRITE_SECURITY_YOY` | % | 承销证券收到的现金净额 |
| `RECEIVE_AGENT_TRADE_YOY` | `RECEIVE_AGENT_TRADE_YOY` | % | 代理买卖证券收到的现金净额 |
| `RECEIVE_BUY_RESALE_YOY` | `RECEIVE_BUY_RESALE_YOY` | % | 买入返售金融资产收到的现金 |
| `RECEIVE_AGENT_UNDERWRITE_YOY` | `RECEIVE_AGENT_UNDERWRITE_YOY` | % | 代理承销证券收到的现金净额 |
| `TRADE_SETTLE_ADD_YOY` | `TRADE_SETTLE_ADD_YOY` | % | 客户交易结算资金增加 |
| `DIRECT_INVEST_ADD_YOY` | `DIRECT_INVEST_ADD_YOY` | % | 直接投资经营资金增加 |
| `PAY_BUY_RESALE_YOY` | `PAY_BUY_RESALE_YOY` | % | 买入返售金融资产支付的现金净额 |
| `DISPOSAL_TFA_REDUCE_YOY` | `DISPOSAL_TFA_REDUCE_YOY` | % | 处置交易性金融资产的净减少额 |
| `OTHERFINTOOL_REDUCE_YOY` | `OTHERFINTOOL_REDUCE_YOY` | % | 购买、处置或发行其他金融工具净减少额 |
| `TRADE_SETTLE_REDUCE_YOY` | `TRADE_SETTLE_REDUCE_YOY` | % | 客户交易结算资金减少 |
| `DIRECT_INVEST_REDUCE_YOY` | `DIRECT_INVEST_REDUCE_YOY` | % | 直接投资经营资金减少 |
| `REPO_BUSINESS_REDUCE_YOY` | `REPO_BUSINESS_REDUCE_YOY` | % | 回购业务资金净减少额 |
| `PAY_AGENT_TRADE_YOY` | `PAY_AGENT_TRADE_YOY` | % | 代理买卖证券支付的现金净额（净减少额） |
| `DISPOSAL_AFA_ADD_YOY` | `DISPOSAL_AFA_ADD_YOY` | % | 处置可供出售金融资产净增加额 |
| `DISPOSAL_AFA_REDUCE_YOY` | `DISPOSAL_AFA_REDUCE_YOY` | % | 处置可供出售金融资产净减少额 |
| `AFA_REDUCE_YOY` | `AFA_REDUCE_YOY` | % | 可供出售金融资产的减少 |
| `RECEIVE_TRADE_FINASSET` | `RECEIVE_TRADE_FINASSET` | 元 | 收到交易性金融资产现金净额 |
| `BANKSECURITY_LEND_ADD` | `BANKSECURITY_LEND_ADD` | 元 | 银行业务及证券业务拆借资金净增加额 |
| `PBC_INTERBANK_REDUCE` | `PBC_INTERBANK_REDUCE` | 元 | 存放中央银行和同业款项净减少额 |
| `BANKSECURITY_REPO_ADD` | `BANKSECURITY_REPO_ADD` | 元 | 银行及证券业务卖出回购资金净增加额 |
| `BANKSECURITY_RESALE_REDUCE` | `BANKSECURITY_RESALE_REDUCE` | 元 | 银行及证券业务买入返售资金净减少额 |
| `PAY_REINSURE` | `PAY_REINSURE` | 元 | 支付再保险业务现金净额 |
| `BANKSECURITY_LEND_REDUCE` | `BANKSECURITY_LEND_REDUCE` | 元 | 银行业务及证券业务拆借资金净减少额 |
| `BANKSECURITY_RESALE_ADD` | `BANKSECURITY_RESALE_ADD` | 元 | 银行业务及证券业务买入返售资金净增加额 |
| `BANKSECURITY_REPO_REDUCE` | `BANKSECURITY_REPO_REDUCE` | 元 | 银行业务及证券业务卖出回购资金净减少额 |
| `INSURED_INVEST_REDUCE` | `INSURED_INVEST_REDUCE` | 元 | 保户储金及投资款净减少额 |
| `PAY_TRADE_FINASSET` | `PAY_TRADE_FINASSET` | 元 | 支付交易性金融资产现金净额 |
| `INSURED_PLA` | `INSURED_PLA` | 元 | 保户质押贷款净增加额 |
| `PURCHASE_SUBSIDIARY_OTHER` | `PURCHASE_SUBSIDIARY_OTHER` | 元 | 收购子公司及其他营业单位支付的现金净额 |
| `DISPOSAL_SUBSIDIARY_OUTFLOW` | `DISPOSAL_SUBSIDIARY_OUTFLOW` | 元 | 处置子公司及其他营业单位流出的现金净额 |
| `RECEIVE_SELL_REPO` | `RECEIVE_SELL_REPO` | 元 | 收到卖出回购金融资产款现金净额 |
| `PAY_SELL_REPO` | `PAY_SELL_REPO` | 元 | 支付卖出回购金融资产款现金净额 |
| `EXTRACT_INSURANCE_RESERVE` | `EXTRACT_INSURANCE_RESERVE` | 元 | 提取保险责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE` | `EXTRACT_UNEXPIRE_RESERVE` | 元 | 减:提取未到期责任准备金 |
| `FB_OPERATE_NETCASH_OTHER` | `FB_OPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `FB_OPERATE_NETCASH_BALANCE` | `FB_OPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `FB_NETCASH_OPERATE` | `FB_NETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `FB_CCE_ADD_OTHER` | `FB_CCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `FB_CCE_ADD_BALANCE` | `FB_CCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `FB_CCE_ADD` | `FB_CCE_ADD` | 元 | 现金及现金等价物的净增加额 |
| `RECEIVE_TRADE_FINASSET_YOY` | `RECEIVE_TRADE_FINASSET_YOY` | % | 收到交易性金融资产现金净额 |
| `BANKSECURITY_LEND_ADD_YOY` | `BANKSECURITY_LEND_ADD_YOY` | % | 银行业务及证券业务拆借资金净增加额 |
| `PBC_INTERBANK_REDUCE_YOY` | `PBC_INTERBANK_REDUCE_YOY` | % | 存放中央银行和同业款项净减少额 |
| `BANKSECURITY_REPO_ADD_YOY` | `BANKSECURITY_REPO_ADD_YOY` | % | 银行及证券业务卖出回购资金净增加额 |
| `BANKSECURITY_RESALE_REDUCE_YOY` | `BANKSECURITY_RESALE_REDUCE_YOY` | % | 银行及证券业务买入返售资金净减少额 |
| `PAY_REINSURE_YOY` | `PAY_REINSURE_YOY` | % | 支付再保险业务现金净额 |
| `BANKSECURITY_LEND_REDUCE_YOY` | `BANKSECURITY_LEND_REDUCE_YOY` | % | 银行业务及证券业务拆借资金净减少额 |
| `BANKSECURITY_RESALE_ADD_YOY` | `BANKSECURITY_RESALE_ADD_YOY` | % | 银行业务及证券业务买入返售资金净增加额 |
| `BANKSECURITY_REPO_REDUCE_YOY` | `BANKSECURITY_REPO_REDUCE_YOY` | % | 银行业务及证券业务卖出回购资金净减少额 |
| `INSURED_INVEST_REDUCE_YOY` | `INSURED_INVEST_REDUCE_YOY` | % | 保户储金及投资款净减少额 |
| `PAY_TRADE_FINASSET_YOY` | `PAY_TRADE_FINASSET_YOY` | % | 支付交易性金融资产现金净额 |
| `INSURED_PLA_YOY` | `INSURED_PLA_YOY` | % | 保户质押贷款净增加额 |
| `PURCHASE_SUBSIDIARY_OTHER_YOY` | `PURCHASE_SUBSIDIARY_OTHER_YOY` | % | 收购子公司及其他营业单位支付的现金净额 |
| `DISPOSAL_SUBSIDIARY_OUTFLOW_YOY` | `DISPOSAL_SUBSIDIARY_OUTFLOW_YOY` | % | 处置子公司及其他营业单位流出的现金净额 |
| `RECEIVE_SELL_REPO_YOY` | `RECEIVE_SELL_REPO_YOY` | % | 收到卖出回购金融资产款现金净额 |
| `PAY_SELL_REPO_YOY` | `PAY_SELL_REPO_YOY` | % | 支付卖出回购金融资产款现金净额 |
| `EXTRACT_INSURANCE_RESERVE_YOY` | `EXTRACT_INSURANCE_RESERVE_YOY` | % | 提取保险责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE_YOY` | `EXTRACT_UNEXPIRE_RESERVE_YOY` | % | 减:提取未到期责任准备金 |
| `FB_OPERATE_NETCASH_OTHER_YOY` | `FB_OPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `FB_OPERATE_NETCASH_BALANCE_YOY` | `FB_OPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `FB_NETCASH_OPERATE_YOY` | `FB_NETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `FB_CCE_ADD_OTHER_YOY` | `FB_CCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `FB_CCE_ADD_BALANCE_YOY` | `FB_CCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `FB_CCE_ADD_YOY` | `FB_CCE_ADD_YOY` | % | 现金及现金等价物的净增加额 |

### quarterly

报表：`xjllbAjaxNew`（旧版 F10 单季接口）。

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
| `DEPOSIT_IOFI_OTHER` | `DEPOSIT_IOFI_OTHER` | 元 | 客户存款和同业及其他金融机构存放款项净增加额 |
| `CUSTOMER_DEPOSIT_ADD` | `CUSTOMER_DEPOSIT_ADD` | 元 | 其中:客户存款净增加额 |
| `IOFI_ADD` | `IOFI_ADD` | 元 | 其中:同业及其他金融机构存放款项净增加额 |
| `LOAN_PBC_ADD` | `LOAN_PBC_ADD` | 元 | 向中央银行借款净增加额 |
| `PBC_IOFI_REDUCE` | `PBC_IOFI_REDUCE` | 元 | 存放中央银行和同业款项及其他金融机构净减少额 |
| `DEPOSIT_PBC_REDUCE` | `DEPOSIT_PBC_REDUCE` | 元 | 其中:存放中央银行款项净减少额 |
| `DEPOSIT_IOFI_REDUCE` | `DEPOSIT_IOFI_REDUCE` | 元 | 其中:存放同业及其他金融机构款项净减少额 |
| `BORROW_REPO_ADD` | `BORROW_REPO_ADD` | 元 | 拆入资金及卖出回购金融资产款净增加额 |
| `BORROW_FUND_ADD` | `BORROW_FUND_ADD` | 元 | 拆入资金净增加额 |
| `SELL_REPO_ADD` | `SELL_REPO_ADD` | 元 | 其中:卖出回购金融资产款净增加额 |
| `LEND_RESALE_REDUCE` | `LEND_RESALE_REDUCE` | 元 | 拆出资金及买入返售金融资产净减少额 |
| `LEND_FUND_REDUCE` | `LEND_FUND_REDUCE` | 元 | 其中:拆出资金净减少额 |
| `BUY_RESALE_REDUCE` | `BUY_RESALE_REDUCE` | 元 | 其中:买入返售金融资产净减少额 |
| `NET_CD` | `NET_CD` | 元 | 存款证净额 |
| `TRADE_FINLIAB_ADD` | `TRADE_FINLIAB_ADD` | 元 | 交易性金融负债净增加额 |
| `TRADE_FINASSET_REDUCE` | `TRADE_FINASSET_REDUCE` | 元 | 交易性金融资产净减少额 |
| `RECEIVE_INTEREST_COMMISSION` | `RECEIVE_INTEREST_COMMISSION` | 元 | 收取利息、手续费及佣金的现金 |
| `RECEIVE_INTEREST` | `RECEIVE_INTEREST` | 元 | 其中:收取利息的现金 |
| `RECEIVE_COMMISSION` | `RECEIVE_COMMISSION` | 元 | 其中:收取手续费及佣金的现金 |
| `DISPOSAL_MORTGAGE_ASSET` | `DISPOSAL_MORTGAGE_ASSET` | 元 | 处置抵债资产收到的现金 |
| `WITHDRAW_WRITEOFF_LOAN` | `WITHDRAW_WRITEOFF_LOAN` | 元 | 收回的已于以前年度核销的贷款 |
| `RECEIVE_OTHER_OPERATE` | `RECEIVE_OTHER_OPERATE` | 元 | 收到其他与经营活动有关的现金 |
| `OPERATE_INFLOW_OTHER` | `OPERATE_INFLOW_OTHER` | 元 | 经营活动现金流入的其他项目 |
| `OPERATE_INFLOW_BALANCE` | `OPERATE_INFLOW_BALANCE` | 元 | 经营活动现金流入的平衡项目 |
| `TOTAL_OPERATE_INFLOW` | `TOTAL_OPERATE_INFLOW` | 元 | 经营活动现金流入小计 |
| `LOAN_ADVANCE_ADD` | `LOAN_ADVANCE_ADD` | 元 | 客户贷款及垫款净增加额 |
| `LOAN_PBC_REDUCE` | `LOAN_PBC_REDUCE` | 元 | 向中央银行借款净减少额 |
| `PBC_IOFI_ADD` | `PBC_IOFI_ADD` | 元 | 存放中央银行和同业及其他金融机构款项净增加额 |
| `DEPOSIT_PBC_ADD` | `DEPOSIT_PBC_ADD` | 元 | 其中:存放中央银行款项净增加额 |
| `DEPOSIT_IOFI_ADD` | `DEPOSIT_IOFI_ADD` | 元 | 其中:存放同业及其他金融机构款项净增加额 |
| `INTERBANK_OTHER_REDUCE` | `INTERBANK_OTHER_REDUCE` | 元 | 同业及其他机构存放款减少净额 |
| `ISSUED_CD_REDUCE` | `ISSUED_CD_REDUCE` | 元 | 已发行存款证净减少额 |
| `LEND_RESALE_ADD` | `LEND_RESALE_ADD` | 元 | 拆出资金及买入返售金融资产净增加额 |
| `LEND_FUND_ADD` | `LEND_FUND_ADD` | 元 | 其中:拆出资金净增加额 |
| `BUY_RESALE_ADD` | `BUY_RESALE_ADD` | 元 | 其中:买入返售金融资产净增加额 |
| `BORROW_REPO_REDUCE` | `BORROW_REPO_REDUCE` | 元 | 拆入资金及卖出回购金融资产款净减少额 |
| `BORROW_FUND_REDUCE` | `BORROW_FUND_REDUCE` | 元 | 其中:拆入资金净减少额 |
| `SELL_REPO_REDUCE` | `SELL_REPO_REDUCE` | 元 | 其中:卖出回购金融资产净减少额 |
| `TRADE_FINASSET_ADD` | `TRADE_FINASSET_ADD` | 元 | 交易性金融资产净增加额 |
| `TRADE_FINLIAB_REDUCE` | `TRADE_FINLIAB_REDUCE` | 元 | 交易性金融负债净减少额 |
| `PAY_INTEREST_COMMISSION` | `PAY_INTEREST_COMMISSION` | 元 | 支付利息、手续费及佣金的现金 |
| `PAY_INTEREST` | `PAY_INTEREST` | 元 | 其中:支付利息的现金 |
| `PAY_COMMISSION` | `PAY_COMMISSION` | 元 | 其中:支付手续费及佣金的现金 |
| `PAY_STAFF_CASH` | `PAY_STAFF_CASH` | 元 | 支付给职工以及为职工支付的现金 |
| `PAY_ALL_TAX` | `PAY_ALL_TAX` | 元 | 支付的各项税费 |
| `BUY_FIN_LEASE` | `BUY_FIN_LEASE` | 元 | 购买融资租赁资产支付的现金 |
| `ACCOUNTS_RECE_ADD` | `ACCOUNTS_RECE_ADD` | 元 | 应收账款净增加额 |
| `PAY_OTHER_OPERATE` | `PAY_OTHER_OPERATE` | 元 | 支付其他与经营活动有关的现金 |
| `OPERATE_OUTFLOW_OTHER` | `OPERATE_OUTFLOW_OTHER` | 元 | 经营活动现金流出的其他项目 |
| `OPERATE_OUTFLOW_BALANCE` | `OPERATE_OUTFLOW_BALANCE` | 元 | 经营活动现金流出的平衡项目 |
| `TOTAL_OPERATE_OUTFLOW` | `TOTAL_OPERATE_OUTFLOW` | 元 | 经营活动现金流出小计 |
| `OPERATE_NETCASH_OTHER` | `OPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCE` | `OPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATE` | `NETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `WITHDRAW_INVEST` | `WITHDRAW_INVEST` | 元 | 收回投资收到的现金 |
| `RECEIVE_INVEST_INCOME` | `RECEIVE_INVEST_INCOME` | 元 | 取得投资收益收到的现金 |
| `RECEIVE_DIVIDEND_PROFIT` | `RECEIVE_DIVIDEND_PROFIT` | 元 | 其中:分得股利或利润所收到的现金 |
| `DISPOSAL_LONG_ASSET` | `DISPOSAL_LONG_ASSET` | 元 | 处置固定资产、无形资产和其他长期资产收回的现金净额 |
| `DISPOSAL_SUBSIDIARY_JOINT` | `DISPOSAL_SUBSIDIARY_JOINT` | 元 | 处置子公司、联营企业及合营企业投资及其他企业收到的现金 |
| `RECEIVE_OTHER_INVEST` | `RECEIVE_OTHER_INVEST` | 元 | 收到的其他与投资活动有关的现金 |
| `INVEST_INFLOW_OTHER` | `INVEST_INFLOW_OTHER` | 元 | 投资活动现金流入的其他项目 |
| `INVEST_INFLOW_BALANCE` | `INVEST_INFLOW_BALANCE` | 元 | 投资活动现金流入的平衡项目 |
| `TOTAL_INVEST_INFLOW` | `TOTAL_INVEST_INFLOW` | 元 | 投资活动现金流入小计 |
| `INVEST_PAY_CASH` | `INVEST_PAY_CASH` | 元 | 投资支付的现金 |
| `CONSTRUCT_LONG_ASSET` | `CONSTRUCT_LONG_ASSET` | 元 | 购建固定资产、无形资产和其他长期资产支付的现金 |
| `OBTAIN_SUBSIDIARY_OTHER` | `OBTAIN_SUBSIDIARY_OTHER` | 元 | 取得子公司及其他营业单位支付的现金净额 |
| `PAY_OTHER_INVEST` | `PAY_OTHER_INVEST` | 元 | 支付其他与投资活动有关的现金 |
| `INVEST_OUTFLOW_OTHER` | `INVEST_OUTFLOW_OTHER` | 元 | 投资活动现金流出的其他项目 |
| `INVEST_OUTFLOW_BALANCE` | `INVEST_OUTFLOW_BALANCE` | 元 | 投资活动现金流出的平衡项目 |
| `TOTAL_INVEST_OUTFLOW` | `TOTAL_INVEST_OUTFLOW` | 元 | 投资活动现金流出小计 |
| `INVEST_NETCASH_OTHER` | `INVEST_NETCASH_OTHER` | 元 | 投资活动产生的现金流量净额其他项目 |
| `INVEST_NETCASH_BALANCE` | `INVEST_NETCASH_BALANCE` | 元 | 投资活动产生的现金流量净额平衡项目 |
| `NETCASH_INVEST` | `NETCASH_INVEST` | 元 | 投资活动产生的现金流量净额 |
| `ISSUE_BOND` | `ISSUE_BOND` | 元 | 发行债券收到的现金 |
| `ISSUE_SUBBOND` | `ISSUE_SUBBOND` | 元 | 其中:发行次级债券所收到的现金 |
| `ISSUE_OTHER_BOND` | `ISSUE_OTHER_BOND` | 元 | 其中:发行其他债券所收到的现金 |
| `RECEIVE_OTHER_FINANCE` | `RECEIVE_OTHER_FINANCE` | 元 | 收到的其他与筹资活动有关的现金 |
| `ACCEPT_INVEST_CASH` | `ACCEPT_INVEST_CASH` | 元 | 吸收投资收到的现金 |
| `SUBSIDIARY_ACCEPT_INVEST` | `SUBSIDIARY_ACCEPT_INVEST` | 元 | 其中:子公司吸收少数股东投资收到的现金 |
| `ISSUE_CD` | `ISSUE_CD` | 元 | 发行存款证 |
| `RECEIVE_ADD_EQUITY` | `RECEIVE_ADD_EQUITY` | 元 | 增加股本所收到的现金 |
| `FINANCE_INFLOW_OTHER` | `FINANCE_INFLOW_OTHER` | 元 | 筹资活动现金流入的其他项目 |
| `FINANCE_INFLOW_BALANCE` | `FINANCE_INFLOW_BALANCE` | 元 | 筹资活动现金流入的平衡项目 |
| `TOTAL_FINANCE_INFLOW` | `TOTAL_FINANCE_INFLOW` | 元 | 筹资活动现金流入小计 |
| `PAY_DEBT_CASH` | `PAY_DEBT_CASH` | 元 | 偿还债务所支付的现金 |
| `PAY_BOND_INTEREST` | `PAY_BOND_INTEREST` | 元 | 偿付债券利息支付的现金 |
| `ISSUE_SHARES_EXPENSE` | `ISSUE_SHARES_EXPENSE` | 元 | 股份发行支付的费用 |
| `PAY_OTHER_FINANCE` | `PAY_OTHER_FINANCE` | 元 | 支付的其他与筹资活动有关的现金 |
| `ASSIGN_DIVIDEND_PORFIT` | `ASSIGN_DIVIDEND_PORFIT` | 元 | 分配股利、利润或偿付利息支付的现金 |
| `FINANCE_OUTFLOW_OTHER` | `FINANCE_OUTFLOW_OTHER` | 元 | 筹资活动现金流出的其他项目 |
| `FINANCE_OUTFLOW_BALANCE` | `FINANCE_OUTFLOW_BALANCE` | 元 | 筹资活动现金流出的平衡项目 |
| `TOTAL_FINANCE_OUTFLOW` | `TOTAL_FINANCE_OUTFLOW` | 元 | 筹资活动现金流出小计 |
| `FINANCE_NETCASH_OTHER` | `FINANCE_NETCASH_OTHER` | 元 | 筹资活动产生的现金流量净额其他项目 |
| `FINANCE_NETCASH_BALANCE` | `FINANCE_NETCASH_BALANCE` | 元 | 筹资活动产生的现金流量净额平衡项目 |
| `NETCASH_FINANCE` | `NETCASH_FINANCE` | 元 | 筹资活动产生的现金流量净额 |
| `RATE_CHANGE_EFFECT` | `RATE_CHANGE_EFFECT` | 元 | 汇率变动对现金及现金等价物的影响 |
| `CCE_ADD_OTHER` | `CCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCE` | `CCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADD` | `CCE_ADD` | 元 | 现金及现金等价物净增加额 |
| `BEGIN_CCE` | `BEGIN_CCE` | 元 | 加:期初现金及现金等价物余额 |
| `END_CCE_OTHER` | `END_CCE_OTHER` | 元 | 期末现金及现金等价物余额其他项目 |
| `END_CCE_BALANCE` | `END_CCE_BALANCE` | 元 | 期末现金及现金等价物余额平衡项目 |
| `END_CCE` | `END_CCE` | 元 | 期末现金及现金等价物余额 |
| `NETPROFIT` | `NETPROFIT` | 元 | 净利润 |
| `ASSET_IMPAIRMENT` | `ASSET_IMPAIRMENT` | 元 | 资产减值准备 |
| `PROVISION_INVEST_IMPAIRMENT` | `PROVISION_INVEST_IMPAIRMENT` | 元 | 计提投资减值准备 |
| `TRANSFER_INVEST_IMPAIRMENT` | `TRANSFER_INVEST_IMPAIRMENT` | 元 | 转回投资减值准备 |
| `PROVISION_LOAN_IMPAIRMENT` | `PROVISION_LOAN_IMPAIRMENT` | 元 | 计提贷款减值准备 |
| `OTHER_ASSET_IMPAIRMENT` | `OTHER_ASSET_IMPAIRMENT` | 元 | 计提其他资产减值准备 |
| `PROVISION_PREDICT_LIAB` | `PROVISION_PREDICT_LIAB` | 元 | 计提预计负债 |
| `FA_IR_DEPR` | `FA_IR_DEPR` | 元 | 固定资产和投资性房地产折旧 |
| `FIXED_ASSET_DEPR` | `FIXED_ASSET_DEPR` | 元 | 固定资产折旧 |
| `IA_LPE_AMORTIZE` | `IA_LPE_AMORTIZE` | 元 | 无形资产及长期待摊费用等摊销 |
| `IA_AMORTIZE` | `IA_AMORTIZE` | 元 | 无形资产摊销 |
| `LPE_AMORTIZE` | `LPE_AMORTIZE` | 元 | 长期待摊费用摊销 |
| `LONGASSET_AMORTIZE` | `LONGASSET_AMORTIZE` | 元 | 长期资产摊销 |
| `DISPOSAL_LONGASSET_LOSS` | `DISPOSAL_LONGASSET_LOSS` | 元 | 处置固定资产、无形资产和其他长期资产的损失 |
| `FA_SCRAP_LOSS` | `FA_SCRAP_LOSS` | 元 | 固定资产报废损失 |
| `FAIRVALUE_CHANGE_LOSS` | `FAIRVALUE_CHANGE_LOSS` | 元 | 公允价值变动损失 |
| `RECEIVE_WRITEOFF` | `RECEIVE_WRITEOFF` | 元 | 收到已核销款项 |
| `INVEST_LOSS` | `INVEST_LOSS` | 元 | 投资损失 |
| `EXCHANGE_LOSS` | `EXCHANGE_LOSS` | 元 | 汇兑损失 |
| `BOND_INTEREST_EXPENSE` | `BOND_INTEREST_EXPENSE` | 元 | 发行债券利息支出 |
| `DEFER_TAX` | `DEFER_TAX` | 元 | 递延所得税 |
| `DT_ASSET_REDUCE` | `DT_ASSET_REDUCE` | 元 | 其中:递延所得税资产减少 |
| `DT_LIAB_ADD` | `DT_LIAB_ADD` | 元 | 递延所得税负债增加 |
| `INVENTORY_REDUCE` | `INVENTORY_REDUCE` | 元 | 存货的减少 |
| `LOAN_REDUCE` | `LOAN_REDUCE` | 元 | 贷款的减少 |
| `DEPOSIT_ADD` | `DEPOSIT_ADD` | 元 | 存款的增加 |
| `LEND_ADD` | `LEND_ADD` | 元 | 拆借款项的净增加 |
| `FINASSET_REDUCE` | `FINASSET_REDUCE` | 元 | 金融性资产的减少 |
| `FINLIAB_ADD` | `FINLIAB_ADD` | 元 | 金融性负债的增加 |
| `OPERATE_RECE_REDUCE` | `OPERATE_RECE_REDUCE` | 元 | 经营性应收项目的减少 |
| `OPERATE_PAYABLE_ADD` | `OPERATE_PAYABLE_ADD` | 元 | 经营性应付项目的增加 |
| `OTHER` | `OTHER` | 元 | 其他 |
| `FBOPERATE_NETCASH_OTHER` | `FBOPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `FBOPERATE_NETCASH_BALANCE` | `FBOPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `FBNETCASH_OPERATE` | `FBNETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `DEBT_TRANSFER_CAPITAL` | `DEBT_TRANSFER_CAPITAL` | 元 | 债务转为资本 |
| `CONVERT_BOND_1YEAR` | `CONVERT_BOND_1YEAR` | 元 | 一年内到期的可转换公司债券 |
| `FINLEASE_OBTAIN_FA` | `FINLEASE_OBTAIN_FA` | 元 | 融资租入固定资产 |
| `UNINVOLVE_INVESTFIN_OTHER` | `UNINVOLVE_INVESTFIN_OTHER` | 元 | 不涉及现金收支的投资和筹资活动金额其他项目 |
| `END_CASH` | `END_CASH` | 元 | 现金的期末余额 |
| `BEGIN_CASH` | `BEGIN_CASH` | 元 | 减:现金的期初余额 |
| `END_CASH_EQUIVALENTS` | `END_CASH_EQUIVALENTS` | 元 | 加:现金等价物的期末余额 |
| `BEGIN_CASH_EQUIVALENTS` | `BEGIN_CASH_EQUIVALENTS` | 元 | 减:现金等价物的期初余额 |
| `FBCCE_ADD_OTHER` | `FBCCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `FBCCE_ADD_BALANCE` | `FBCCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `FBCCE_ADD` | `FBCCE_ADD` | 元 | 现金及现金等价物的净增加额 |
| `CREDIT_IMPAIRMENT_INCOME` | `CREDIT_IMPAIRMENT_INCOME` | 元 | 信用减值损失(新) |
| `DEPOSIT_IOFI_OTHER_QOQ` | `DEPOSIT_IOFI_OTHER_QOQ` | % | 客户存款和同业及其他金融机构存放款项净增加额 |
| `CUSTOMER_DEPOSIT_ADD_QOQ` | `CUSTOMER_DEPOSIT_ADD_QOQ` | % | 其中:客户存款净增加额 |
| `IOFI_ADD_QOQ` | `IOFI_ADD_QOQ` | % | 其中:同业及其他金融机构存放款项净增加额 |
| `LOAN_PBC_ADD_QOQ` | `LOAN_PBC_ADD_QOQ` | % | 向中央银行借款净增加额 |
| `PBC_IOFI_REDUCE_QOQ` | `PBC_IOFI_REDUCE_QOQ` | % | 存放中央银行和同业款项及其他金融机构净减少额 |
| `DEPOSIT_PBC_REDUCE_QOQ` | `DEPOSIT_PBC_REDUCE_QOQ` | % | 其中:存放中央银行款项净减少额 |
| `DEPOSIT_IOFI_REDUCE_QOQ` | `DEPOSIT_IOFI_REDUCE_QOQ` | % | 其中:存放同业及其他金融机构款项净减少额 |
| `BORROW_REPO_ADD_QOQ` | `BORROW_REPO_ADD_QOQ` | % | 拆入资金及卖出回购金融资产款净增加额 |
| `BORROW_FUND_ADD_QOQ` | `BORROW_FUND_ADD_QOQ` | % | 拆入资金净增加额 |
| `SELL_REPO_ADD_QOQ` | `SELL_REPO_ADD_QOQ` | % | 其中:卖出回购金融资产款净增加额 |
| `LEND_RESALE_REDUCE_QOQ` | `LEND_RESALE_REDUCE_QOQ` | % | 拆出资金及买入返售金融资产净减少额 |
| `LEND_FUND_REDUCE_QOQ` | `LEND_FUND_REDUCE_QOQ` | % | 其中:拆出资金净减少额 |
| `BUY_RESALE_REDUCE_QOQ` | `BUY_RESALE_REDUCE_QOQ` | % | 其中:买入返售金融资产净减少额 |
| `NET_CD_QOQ` | `NET_CD_QOQ` | % | 存款证净额 |
| `TRADE_FINLIAB_ADD_QOQ` | `TRADE_FINLIAB_ADD_QOQ` | % | 交易性金融负债净增加额 |
| `TRADE_FINASSET_REDUCE_QOQ` | `TRADE_FINASSET_REDUCE_QOQ` | % | 交易性金融资产净减少额 |
| `RECEIVE_INTEREST_COMMISSION_QOQ` | `RECEIVE_INTEREST_COMMISSION_QOQ` | % | 收取利息、手续费及佣金的现金 |
| `RECEIVE_INTEREST_QOQ` | `RECEIVE_INTEREST_QOQ` | % | 其中:收取利息的现金 |
| `RECEIVE_COMMISSION_QOQ` | `RECEIVE_COMMISSION_QOQ` | % | 其中:收取手续费及佣金的现金 |
| `DISPOSAL_MORTGAGE_ASSET_QOQ` | `DISPOSAL_MORTGAGE_ASSET_QOQ` | % | 处置抵债资产收到的现金 |
| `WITHDRAW_WRITEOFF_LOAN_QOQ` | `WITHDRAW_WRITEOFF_LOAN_QOQ` | % | 收回的已于以前年度核销的贷款 |
| `RECEIVE_OTHER_OPERATE_QOQ` | `RECEIVE_OTHER_OPERATE_QOQ` | % | 收到其他与经营活动有关的现金 |
| `OPERATE_INFLOW_OTHER_QOQ` | `OPERATE_INFLOW_OTHER_QOQ` | % | 经营活动现金流入的其他项目 |
| `OPERATE_INFLOW_BALANCE_QOQ` | `OPERATE_INFLOW_BALANCE_QOQ` | % | 经营活动现金流入的平衡项目 |
| `TOTAL_OPERATE_INFLOW_QOQ` | `TOTAL_OPERATE_INFLOW_QOQ` | % | 经营活动现金流入小计 |
| `LOAN_ADVANCE_ADD_QOQ` | `LOAN_ADVANCE_ADD_QOQ` | % | 客户贷款及垫款净增加额 |
| `LOAN_PBC_REDUCE_QOQ` | `LOAN_PBC_REDUCE_QOQ` | % | 向中央银行借款净减少额 |
| `PBC_IOFI_ADD_QOQ` | `PBC_IOFI_ADD_QOQ` | % | 存放中央银行和同业及其他金融机构款项净增加额 |
| `DEPOSIT_PBC_ADD_QOQ` | `DEPOSIT_PBC_ADD_QOQ` | % | 其中:存放中央银行款项净增加额 |
| `DEPOSIT_IOFI_ADD_QOQ` | `DEPOSIT_IOFI_ADD_QOQ` | % | 其中:存放同业及其他金融机构款项净增加额 |
| `INTERBANK_OTHER_REDUCE_QOQ` | `INTERBANK_OTHER_REDUCE_QOQ` | % | 同业及其他机构存放款减少净额 |
| `ISSUED_CD_REDUCE_QOQ` | `ISSUED_CD_REDUCE_QOQ` | % | 已发行存款证净减少额 |
| `LEND_RESALE_ADD_QOQ` | `LEND_RESALE_ADD_QOQ` | % | 拆出资金及买入返售金融资产净增加额 |
| `LEND_FUND_ADD_QOQ` | `LEND_FUND_ADD_QOQ` | % | 其中:拆出资金净增加额 |
| `BUY_RESALE_ADD_QOQ` | `BUY_RESALE_ADD_QOQ` | % | 其中:买入返售金融资产净增加额 |
| `BORROW_REPO_REDUCE_QOQ` | `BORROW_REPO_REDUCE_QOQ` | % | 拆入资金及卖出回购金融资产款净减少额 |
| `BORROW_FUND_REDUCE_QOQ` | `BORROW_FUND_REDUCE_QOQ` | % | 其中:拆入资金净减少额 |
| `SELL_REPO_REDUCE_QOQ` | `SELL_REPO_REDUCE_QOQ` | % | 其中:卖出回购金融资产净减少额 |
| `TRADE_FINASSET_ADD_QOQ` | `TRADE_FINASSET_ADD_QOQ` | % | 交易性金融资产净增加额 |
| `TRADE_FINLIAB_REDUCE_QOQ` | `TRADE_FINLIAB_REDUCE_QOQ` | % | 交易性金融负债净减少额 |
| `PAY_INTEREST_COMMISSION_QOQ` | `PAY_INTEREST_COMMISSION_QOQ` | % | 支付利息、手续费及佣金的现金 |
| `PAY_INTEREST_QOQ` | `PAY_INTEREST_QOQ` | % | 其中:支付利息的现金 |
| `PAY_COMMISSION_QOQ` | `PAY_COMMISSION_QOQ` | % | 其中:支付手续费及佣金的现金 |
| `PAY_STAFF_CASH_QOQ` | `PAY_STAFF_CASH_QOQ` | % | 支付给职工以及为职工支付的现金 |
| `PAY_ALL_TAX_QOQ` | `PAY_ALL_TAX_QOQ` | % | 支付的各项税费 |
| `BUY_FIN_LEASE_QOQ` | `BUY_FIN_LEASE_QOQ` | % | 购买融资租赁资产支付的现金 |
| `ACCOUNTS_RECE_ADD_QOQ` | `ACCOUNTS_RECE_ADD_QOQ` | % | 应收账款净增加额 |
| `PAY_OTHER_OPERATE_QOQ` | `PAY_OTHER_OPERATE_QOQ` | % | 支付其他与经营活动有关的现金 |
| `OPERATE_OUTFLOW_OTHER_QOQ` | `OPERATE_OUTFLOW_OTHER_QOQ` | % | 经营活动现金流出的其他项目 |
| `OPERATE_OUTFLOW_BALANCE_QOQ` | `OPERATE_OUTFLOW_BALANCE_QOQ` | % | 经营活动现金流出的平衡项目 |
| `TOTAL_OPERATE_OUTFLOW_QOQ` | `TOTAL_OPERATE_OUTFLOW_QOQ` | % | 经营活动现金流出小计 |
| `OPERATE_NETCASH_OTHER_QOQ` | `OPERATE_NETCASH_OTHER_QOQ` | % | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCE_QOQ` | `OPERATE_NETCASH_BALANCE_QOQ` | % | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATE_QOQ` | `NETCASH_OPERATE_QOQ` | % | 经营活动产生的现金流量净额 |
| `WITHDRAW_INVEST_QOQ` | `WITHDRAW_INVEST_QOQ` | % | 收回投资收到的现金 |
| `RECEIVE_INVEST_INCOME_QOQ` | `RECEIVE_INVEST_INCOME_QOQ` | % | 取得投资收益收到的现金 |
| `RECEIVE_DIVIDEND_PROFIT_QOQ` | `RECEIVE_DIVIDEND_PROFIT_QOQ` | % | 其中:分得股利或利润所收到的现金 |
| `DISPOSAL_LONG_ASSET_QOQ` | `DISPOSAL_LONG_ASSET_QOQ` | % | 处置固定资产、无形资产和其他长期资产收回的现金净额 |
| `DISPOSAL_SUBSIDIARY_JOINT_QOQ` | `DISPOSAL_SUBSIDIARY_JOINT_QOQ` | % | 处置子公司、联营企业及合营企业投资及其他企业收到的现金 |
| `RECEIVE_OTHER_INVEST_QOQ` | `RECEIVE_OTHER_INVEST_QOQ` | % | 收到的其他与投资活动有关的现金 |
| `INVEST_INFLOW_OTHER_QOQ` | `INVEST_INFLOW_OTHER_QOQ` | % | 投资活动现金流入的其他项目 |
| `INVEST_INFLOW_BALANCE_QOQ` | `INVEST_INFLOW_BALANCE_QOQ` | % | 投资活动现金流入的平衡项目 |
| `TOTAL_INVEST_INFLOW_QOQ` | `TOTAL_INVEST_INFLOW_QOQ` | % | 投资活动现金流入小计 |
| `INVEST_PAY_CASH_QOQ` | `INVEST_PAY_CASH_QOQ` | % | 投资支付的现金 |
| `CONSTRUCT_LONG_ASSET_QOQ` | `CONSTRUCT_LONG_ASSET_QOQ` | % | 购建固定资产、无形资产和其他长期资产支付的现金 |
| `OBTAIN_SUBSIDIARY_OTHER_QOQ` | `OBTAIN_SUBSIDIARY_OTHER_QOQ` | % | 取得子公司及其他营业单位支付的现金净额 |
| `PAY_OTHER_INVEST_QOQ` | `PAY_OTHER_INVEST_QOQ` | % | 支付其他与投资活动有关的现金 |
| `INVEST_OUTFLOW_OTHER_QOQ` | `INVEST_OUTFLOW_OTHER_QOQ` | % | 投资活动现金流出的其他项目 |
| `INVEST_OUTFLOW_BALANCE_QOQ` | `INVEST_OUTFLOW_BALANCE_QOQ` | % | 投资活动现金流出的平衡项目 |
| `TOTAL_INVEST_OUTFLOW_QOQ` | `TOTAL_INVEST_OUTFLOW_QOQ` | % | 投资活动现金流出小计 |
| `INVEST_NETCASH_OTHER_QOQ` | `INVEST_NETCASH_OTHER_QOQ` | % | 投资活动产生的现金流量净额其他项目 |
| `INVEST_NETCASH_BALANCE_QOQ` | `INVEST_NETCASH_BALANCE_QOQ` | % | 投资活动产生的现金流量净额平衡项目 |
| `NETCASH_INVEST_QOQ` | `NETCASH_INVEST_QOQ` | % | 投资活动产生的现金流量净额 |
| `ISSUE_BOND_QOQ` | `ISSUE_BOND_QOQ` | % | 发行债券收到的现金 |
| `ISSUE_SUBBOND_QOQ` | `ISSUE_SUBBOND_QOQ` | % | 其中:发行次级债券所收到的现金 |
| `ISSUE_OTHER_BOND_QOQ` | `ISSUE_OTHER_BOND_QOQ` | % | 其中:发行其他债券所收到的现金 |
| `RECEIVE_OTHER_FINANCE_QOQ` | `RECEIVE_OTHER_FINANCE_QOQ` | % | 收到的其他与筹资活动有关的现金 |
| `ACCEPT_INVEST_CASH_QOQ` | `ACCEPT_INVEST_CASH_QOQ` | % | 吸收投资收到的现金 |
| `SUBSIDIARY_ACCEPT_INVEST_QOQ` | `SUBSIDIARY_ACCEPT_INVEST_QOQ` | % | 其中:子公司吸收少数股东投资收到的现金 |
| `ISSUE_CD_QOQ` | `ISSUE_CD_QOQ` | % | 发行存款证 |
| `RECEIVE_ADD_EQUITY_QOQ` | `RECEIVE_ADD_EQUITY_QOQ` | % | 增加股本所收到的现金 |
| `FINANCE_INFLOW_OTHER_QOQ` | `FINANCE_INFLOW_OTHER_QOQ` | % | 筹资活动现金流入的其他项目 |
| `FINANCE_INFLOW_BALANCE_QOQ` | `FINANCE_INFLOW_BALANCE_QOQ` | % | 筹资活动现金流入的平衡项目 |
| `TOTAL_FINANCE_INFLOW_QOQ` | `TOTAL_FINANCE_INFLOW_QOQ` | % | 筹资活动现金流入小计 |
| `PAY_DEBT_CASH_QOQ` | `PAY_DEBT_CASH_QOQ` | % | 偿还债务所支付的现金 |
| `PAY_BOND_INTEREST_QOQ` | `PAY_BOND_INTEREST_QOQ` | % | 偿付债券利息支付的现金 |
| `ISSUE_SHARES_EXPENSE_QOQ` | `ISSUE_SHARES_EXPENSE_QOQ` | % | 股份发行支付的费用 |
| `PAY_OTHER_FINANCE_QOQ` | `PAY_OTHER_FINANCE_QOQ` | % | 支付的其他与筹资活动有关的现金 |
| `ASSIGN_DIVIDEND_PORFIT_QOQ` | `ASSIGN_DIVIDEND_PORFIT_QOQ` | % | 分配股利、利润或偿付利息支付的现金 |
| `FINANCE_OUTFLOW_OTHER_QOQ` | `FINANCE_OUTFLOW_OTHER_QOQ` | % | 筹资活动现金流出的其他项目 |
| `FINANCE_OUTFLOW_BALANCE_QOQ` | `FINANCE_OUTFLOW_BALANCE_QOQ` | % | 筹资活动现金流出的平衡项目 |
| `TOTAL_FINANCE_OUTFLOW_QOQ` | `TOTAL_FINANCE_OUTFLOW_QOQ` | % | 筹资活动现金流出小计 |
| `FINANCE_NETCASH_OTHER_QOQ` | `FINANCE_NETCASH_OTHER_QOQ` | % | 筹资活动产生的现金流量净额其他项目 |
| `FINANCE_NETCASH_BALANCE_QOQ` | `FINANCE_NETCASH_BALANCE_QOQ` | % | 筹资活动产生的现金流量净额平衡项目 |
| `NETCASH_FINANCE_QOQ` | `NETCASH_FINANCE_QOQ` | % | 筹资活动产生的现金流量净额 |
| `RATE_CHANGE_EFFECT_QOQ` | `RATE_CHANGE_EFFECT_QOQ` | % | 汇率变动对现金及现金等价物的影响 |
| `CCE_ADD_OTHER_QOQ` | `CCE_ADD_OTHER_QOQ` | % | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCE_QOQ` | `CCE_ADD_BALANCE_QOQ` | % | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADD_QOQ` | `CCE_ADD_QOQ` | % | 现金及现金等价物净增加额 |
| `BEGIN_CCE_QOQ` | `BEGIN_CCE_QOQ` | % | 加:期初现金及现金等价物余额 |
| `END_CCE_OTHER_QOQ` | `END_CCE_OTHER_QOQ` | % | 期末现金及现金等价物余额其他项目 |
| `END_CCE_BALANCE_QOQ` | `END_CCE_BALANCE_QOQ` | % | 期末现金及现金等价物余额平衡项目 |
| `END_CCE_QOQ` | `END_CCE_QOQ` | % | 期末现金及现金等价物余额 |
| `NETPROFIT_QOQ` | `NETPROFIT_QOQ` | % | 净利润 |
| `ASSET_IMPAIRMENT_QOQ` | `ASSET_IMPAIRMENT_QOQ` | % | 资产减值准备 |
| `PROVISION_INVEST_IMPAIRMENT_QOQ` | `PROVISION_INVEST_IMPAIRMENT_QOQ` | % | 计提投资减值准备 |
| `TRANSFER_INVEST_IMPAIRMENT_QOQ` | `TRANSFER_INVEST_IMPAIRMENT_QOQ` | % | 转回投资减值准备 |
| `PROVISION_LOAN_IMPAIRMENT_QOQ` | `PROVISION_LOAN_IMPAIRMENT_QOQ` | % | 计提贷款减值准备 |
| `OTHER_ASSET_IMPAIRMENT_QOQ` | `OTHER_ASSET_IMPAIRMENT_QOQ` | % | 计提其他资产减值准备 |
| `PROVISION_PREDICT_LIAB_QOQ` | `PROVISION_PREDICT_LIAB_QOQ` | % | 计提预计负债 |
| `FA_IR_DEPR_QOQ` | `FA_IR_DEPR_QOQ` | % | 固定资产和投资性房地产折旧 |
| `FIXED_ASSET_DEPR_QOQ` | `FIXED_ASSET_DEPR_QOQ` | % | 固定资产折旧 |
| `IA_LPE_AMORTIZE_QOQ` | `IA_LPE_AMORTIZE_QOQ` | % | 无形资产及长期待摊费用等摊销 |
| `IA_AMORTIZE_QOQ` | `IA_AMORTIZE_QOQ` | % | 无形资产摊销 |
| `LPE_AMORTIZE_QOQ` | `LPE_AMORTIZE_QOQ` | % | 长期待摊费用摊销 |
| `LONGASSET_AMORTIZE_QOQ` | `LONGASSET_AMORTIZE_QOQ` | % | 长期资产摊销 |
| `DISPOSAL_LONGASSET_LOSS_QOQ` | `DISPOSAL_LONGASSET_LOSS_QOQ` | % | 处置固定资产、无形资产和其他长期资产的损失 |
| `FA_SCRAP_LOSS_QOQ` | `FA_SCRAP_LOSS_QOQ` | % | 固定资产报废损失 |
| `FAIRVALUE_CHANGE_LOSS_QOQ` | `FAIRVALUE_CHANGE_LOSS_QOQ` | % | 公允价值变动损失 |
| `RECEIVE_WRITEOFF_QOQ` | `RECEIVE_WRITEOFF_QOQ` | % | 收到已核销款项 |
| `INVEST_LOSS_QOQ` | `INVEST_LOSS_QOQ` | % | 投资损失 |
| `EXCHANGE_LOSS_QOQ` | `EXCHANGE_LOSS_QOQ` | % | 汇兑损失 |
| `BOND_INTEREST_EXPENSE_QOQ` | `BOND_INTEREST_EXPENSE_QOQ` | % | 发行债券利息支出 |
| `DEFER_TAX_QOQ` | `DEFER_TAX_QOQ` | % | 递延所得税 |
| `DT_ASSET_REDUCE_QOQ` | `DT_ASSET_REDUCE_QOQ` | % | 其中:递延所得税资产减少 |
| `DT_LIAB_ADD_QOQ` | `DT_LIAB_ADD_QOQ` | % | 递延所得税负债增加 |
| `INVENTORY_REDUCE_QOQ` | `INVENTORY_REDUCE_QOQ` | % | 存货的减少 |
| `LOAN_REDUCE_QOQ` | `LOAN_REDUCE_QOQ` | % | 贷款的减少 |
| `DEPOSIT_ADD_QOQ` | `DEPOSIT_ADD_QOQ` | % | 存款的增加 |
| `LEND_ADD_QOQ` | `LEND_ADD_QOQ` | % | 拆借款项的净增加 |
| `FINASSET_REDUCE_QOQ` | `FINASSET_REDUCE_QOQ` | % | 金融性资产的减少 |
| `FINLIAB_ADD_QOQ` | `FINLIAB_ADD_QOQ` | % | 金融性负债的增加 |
| `OPERATE_RECE_REDUCE_QOQ` | `OPERATE_RECE_REDUCE_QOQ` | % | 经营性应收项目的减少 |
| `OPERATE_PAYABLE_ADD_QOQ` | `OPERATE_PAYABLE_ADD_QOQ` | % | 经营性应付项目的增加 |
| `OTHER_QOQ` | `OTHER_QOQ` | % | 其他 |
| `FBOPERATE_NETCASH_OTHER_QOQ` | `FBOPERATE_NETCASH_OTHER_QOQ` | % | 经营活动产生的现金流量净额其他项目 |
| `FBOPERATE_NETCASH_BALANCE_QOQ` | `FBOPERATE_NETCASH_BALANCE_QOQ` | % | 经营活动产生的现金流量净额平衡项目 |
| `FBNETCASH_OPERATE_QOQ` | `FBNETCASH_OPERATE_QOQ` | % | 经营活动产生的现金流量净额 |
| `DEBT_TRANSFER_CAPITAL_QOQ` | `DEBT_TRANSFER_CAPITAL_QOQ` | % | 债务转为资本 |
| `CONVERT_BOND_1YEAR_QOQ` | `CONVERT_BOND_1YEAR_QOQ` | % | 一年内到期的可转换公司债券 |
| `FINLEASE_OBTAIN_FA_QOQ` | `FINLEASE_OBTAIN_FA_QOQ` | % | 融资租入固定资产 |
| `UNINVOLVE_INVESTFIN_OTHER_QOQ` | `UNINVOLVE_INVESTFIN_OTHER_QOQ` | % | 不涉及现金收支的投资和筹资活动金额其他项目 |
| `END_CASH_QOQ` | `END_CASH_QOQ` | % | 现金的期末余额 |
| `BEGIN_CASH_QOQ` | `BEGIN_CASH_QOQ` | % | 减:现金的期初余额 |
| `END_CASH_EQUIVALENTS_QOQ` | `END_CASH_EQUIVALENTS_QOQ` | % | 加:现金等价物的期末余额 |
| `BEGIN_CASH_EQUIVALENTS_QOQ` | `BEGIN_CASH_EQUIVALENTS_QOQ` | % | 减:现金等价物的期初余额 |
| `FBCCE_ADD_OTHER_QOQ` | `FBCCE_ADD_OTHER_QOQ` | % | 现金及现金等价物净增加额其他项目 |
| `FBCCE_ADD_BALANCE_QOQ` | `FBCCE_ADD_BALANCE_QOQ` | % | 现金及现金等价物净增加额平衡项目 |
| `FBCCE_ADD_QOQ` | `FBCCE_ADD_QOQ` | % | 现金及现金等价物的净增加额 |
| `CREDIT_IMPAIRMENT_INCOME_QOQ` | `CREDIT_IMPAIRMENT_INCOME_QOQ` | % | 信用减值损失(新) |
| `LISTING_STATE` | `LISTING_STATE` | 元 | 上游列名 LISTING_STATE（未核实） |
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `DEPOSIT_IOFI_OTHER_YOY` | `DEPOSIT_IOFI_OTHER_YOY` | % | 客户存款和同业及其他金融机构存放款项净增加额 |
| `CUSTOMER_DEPOSIT_ADD_YOY` | `CUSTOMER_DEPOSIT_ADD_YOY` | % | 其中:客户存款净增加额 |
| `IOFI_ADD_YOY` | `IOFI_ADD_YOY` | % | 其中:同业及其他金融机构存放款项净增加额 |
| `LOAN_PBC_ADD_YOY` | `LOAN_PBC_ADD_YOY` | % | 向中央银行借款净增加额 |
| `PBC_IOFI_REDUCE_YOY` | `PBC_IOFI_REDUCE_YOY` | % | 存放中央银行和同业款项及其他金融机构净减少额 |
| `DEPOSIT_PBC_REDUCE_YOY` | `DEPOSIT_PBC_REDUCE_YOY` | % | 其中:存放中央银行款项净减少额 |
| `DEPOSIT_IOFI_REDUCE_YOY` | `DEPOSIT_IOFI_REDUCE_YOY` | % | 其中:存放同业及其他金融机构款项净减少额 |
| `BORROW_REPO_ADD_YOY` | `BORROW_REPO_ADD_YOY` | % | 拆入资金及卖出回购金融资产款净增加额 |
| `BORROW_FUND_ADD_YOY` | `BORROW_FUND_ADD_YOY` | % | 拆入资金净增加额 |
| `SELL_REPO_ADD_YOY` | `SELL_REPO_ADD_YOY` | % | 其中:卖出回购金融资产款净增加额 |
| `LEND_RESALE_REDUCE_YOY` | `LEND_RESALE_REDUCE_YOY` | % | 拆出资金及买入返售金融资产净减少额 |
| `LEND_FUND_REDUCE_YOY` | `LEND_FUND_REDUCE_YOY` | % | 其中:拆出资金净减少额 |
| `BUY_RESALE_REDUCE_YOY` | `BUY_RESALE_REDUCE_YOY` | % | 其中:买入返售金融资产净减少额 |
| `NET_CD_YOY` | `NET_CD_YOY` | % | 存款证净额 |
| `TRADE_FINLIAB_ADD_YOY` | `TRADE_FINLIAB_ADD_YOY` | % | 交易性金融负债净增加额 |
| `TRADE_FINASSET_REDUCE_YOY` | `TRADE_FINASSET_REDUCE_YOY` | % | 交易性金融资产净减少额 |
| `RECEIVE_INTEREST_COMMISSION_YOY` | `RECEIVE_INTEREST_COMMISSION_YOY` | % | 收取利息、手续费及佣金的现金 |
| `RECEIVE_INTEREST_YOY` | `RECEIVE_INTEREST_YOY` | % | 其中:收取利息的现金 |
| `RECEIVE_COMMISSION_YOY` | `RECEIVE_COMMISSION_YOY` | % | 其中:收取手续费及佣金的现金 |
| `DISPOSAL_MORTGAGE_ASSET_YOY` | `DISPOSAL_MORTGAGE_ASSET_YOY` | % | 处置抵债资产收到的现金 |
| `WITHDRAW_WRITEOFF_LOAN_YOY` | `WITHDRAW_WRITEOFF_LOAN_YOY` | % | 收回的已于以前年度核销的贷款 |
| `RECEIVE_OTHER_OPERATE_YOY` | `RECEIVE_OTHER_OPERATE_YOY` | % | 收到其他与经营活动有关的现金 |
| `OPERATE_INFLOW_OTHER_YOY` | `OPERATE_INFLOW_OTHER_YOY` | % | 经营活动现金流入的其他项目 |
| `OPERATE_INFLOW_BALANCE_YOY` | `OPERATE_INFLOW_BALANCE_YOY` | % | 经营活动现金流入的平衡项目 |
| `TOTAL_OPERATE_INFLOW_YOY` | `TOTAL_OPERATE_INFLOW_YOY` | % | 经营活动现金流入小计 |
| `LOAN_ADVANCE_ADD_YOY` | `LOAN_ADVANCE_ADD_YOY` | % | 客户贷款及垫款净增加额 |
| `LOAN_PBC_REDUCE_YOY` | `LOAN_PBC_REDUCE_YOY` | % | 向中央银行借款净减少额 |
| `PBC_IOFI_ADD_YOY` | `PBC_IOFI_ADD_YOY` | % | 存放中央银行和同业及其他金融机构款项净增加额 |
| `DEPOSIT_PBC_ADD_YOY` | `DEPOSIT_PBC_ADD_YOY` | % | 其中:存放中央银行款项净增加额 |
| `DEPOSIT_IOFI_ADD_YOY` | `DEPOSIT_IOFI_ADD_YOY` | % | 其中:存放同业及其他金融机构款项净增加额 |
| `INTERBANK_OTHER_REDUCE_YOY` | `INTERBANK_OTHER_REDUCE_YOY` | % | 同业及其他机构存放款减少净额 |
| `ISSUED_CD_REDUCE_YOY` | `ISSUED_CD_REDUCE_YOY` | % | 已发行存款证净减少额 |
| `LEND_RESALE_ADD_YOY` | `LEND_RESALE_ADD_YOY` | % | 拆出资金及买入返售金融资产净增加额 |
| `LEND_FUND_ADD_YOY` | `LEND_FUND_ADD_YOY` | % | 其中:拆出资金净增加额 |
| `BUY_RESALE_ADD_YOY` | `BUY_RESALE_ADD_YOY` | % | 其中:买入返售金融资产净增加额 |
| `BORROW_REPO_REDUCE_YOY` | `BORROW_REPO_REDUCE_YOY` | % | 拆入资金及卖出回购金融资产款净减少额 |
| `BORROW_FUND_REDUCE_YOY` | `BORROW_FUND_REDUCE_YOY` | % | 其中:拆入资金净减少额 |
| `SELL_REPO_REDUCE_YOY` | `SELL_REPO_REDUCE_YOY` | % | 其中:卖出回购金融资产净减少额 |
| `TRADE_FINASSET_ADD_YOY` | `TRADE_FINASSET_ADD_YOY` | % | 交易性金融资产净增加额 |
| `TRADE_FINLIAB_REDUCE_YOY` | `TRADE_FINLIAB_REDUCE_YOY` | % | 交易性金融负债净减少额 |
| `PAY_INTEREST_COMMISSION_YOY` | `PAY_INTEREST_COMMISSION_YOY` | % | 支付利息、手续费及佣金的现金 |
| `PAY_INTEREST_YOY` | `PAY_INTEREST_YOY` | % | 其中:支付利息的现金 |
| `PAY_COMMISSION_YOY` | `PAY_COMMISSION_YOY` | % | 其中:支付手续费及佣金的现金 |
| `PAY_STAFF_CASH_YOY` | `PAY_STAFF_CASH_YOY` | % | 支付给职工以及为职工支付的现金 |
| `PAY_ALL_TAX_YOY` | `PAY_ALL_TAX_YOY` | % | 支付的各项税费 |
| `BUY_FIN_LEASE_YOY` | `BUY_FIN_LEASE_YOY` | % | 购买融资租赁资产支付的现金 |
| `ACCOUNTS_RECE_ADD_YOY` | `ACCOUNTS_RECE_ADD_YOY` | % | 应收账款净增加额 |
| `PAY_OTHER_OPERATE_YOY` | `PAY_OTHER_OPERATE_YOY` | % | 支付其他与经营活动有关的现金 |
| `OPERATE_OUTFLOW_OTHER_YOY` | `OPERATE_OUTFLOW_OTHER_YOY` | % | 经营活动现金流出的其他项目 |
| `OPERATE_OUTFLOW_BALANCE_YOY` | `OPERATE_OUTFLOW_BALANCE_YOY` | % | 经营活动现金流出的平衡项目 |
| `TOTAL_OPERATE_OUTFLOW_YOY` | `TOTAL_OPERATE_OUTFLOW_YOY` | % | 经营活动现金流出小计 |
| `OPERATE_NETCASH_OTHER_YOY` | `OPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCE_YOY` | `OPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATE_YOY` | `NETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `WITHDRAW_INVEST_YOY` | `WITHDRAW_INVEST_YOY` | % | 收回投资收到的现金 |
| `RECEIVE_INVEST_INCOME_YOY` | `RECEIVE_INVEST_INCOME_YOY` | % | 取得投资收益收到的现金 |
| `RECEIVE_DIVIDEND_PROFIT_YOY` | `RECEIVE_DIVIDEND_PROFIT_YOY` | % | 其中:分得股利或利润所收到的现金 |
| `DISPOSAL_LONG_ASSET_YOY` | `DISPOSAL_LONG_ASSET_YOY` | % | 处置固定资产、无形资产和其他长期资产收回的现金净额 |
| `DISPOSAL_SUBSIDIARY_JOINT_YOY` | `DISPOSAL_SUBSIDIARY_JOINT_YOY` | % | 处置子公司、联营企业及合营企业投资及其他企业收到的现金 |
| `RECEIVE_OTHER_INVEST_YOY` | `RECEIVE_OTHER_INVEST_YOY` | % | 收到的其他与投资活动有关的现金 |
| `INVEST_INFLOW_OTHER_YOY` | `INVEST_INFLOW_OTHER_YOY` | % | 投资活动现金流入的其他项目 |
| `INVEST_INFLOW_BALANCE_YOY` | `INVEST_INFLOW_BALANCE_YOY` | % | 投资活动现金流入的平衡项目 |
| `TOTAL_INVEST_INFLOW_YOY` | `TOTAL_INVEST_INFLOW_YOY` | % | 投资活动现金流入小计 |
| `INVEST_PAY_CASH_YOY` | `INVEST_PAY_CASH_YOY` | % | 投资支付的现金 |
| `CONSTRUCT_LONG_ASSET_YOY` | `CONSTRUCT_LONG_ASSET_YOY` | % | 购建固定资产、无形资产和其他长期资产支付的现金 |
| `OBTAIN_SUBSIDIARY_OTHER_YOY` | `OBTAIN_SUBSIDIARY_OTHER_YOY` | % | 取得子公司及其他营业单位支付的现金净额 |
| `PAY_OTHER_INVEST_YOY` | `PAY_OTHER_INVEST_YOY` | % | 支付其他与投资活动有关的现金 |
| `INVEST_OUTFLOW_OTHER_YOY` | `INVEST_OUTFLOW_OTHER_YOY` | % | 投资活动现金流出的其他项目 |
| `INVEST_OUTFLOW_BALANCE_YOY` | `INVEST_OUTFLOW_BALANCE_YOY` | % | 投资活动现金流出的平衡项目 |
| `TOTAL_INVEST_OUTFLOW_YOY` | `TOTAL_INVEST_OUTFLOW_YOY` | % | 投资活动现金流出小计 |
| `INVEST_NETCASH_OTHER_YOY` | `INVEST_NETCASH_OTHER_YOY` | % | 投资活动产生的现金流量净额其他项目 |
| `INVEST_NETCASH_BALANCE_YOY` | `INVEST_NETCASH_BALANCE_YOY` | % | 投资活动产生的现金流量净额平衡项目 |
| `NETCASH_INVEST_YOY` | `NETCASH_INVEST_YOY` | % | 投资活动产生的现金流量净额 |
| `ISSUE_BOND_YOY` | `ISSUE_BOND_YOY` | % | 发行债券收到的现金 |
| `ISSUE_SUBBOND_YOY` | `ISSUE_SUBBOND_YOY` | % | 其中:发行次级债券所收到的现金 |
| `ISSUE_OTHER_BOND_YOY` | `ISSUE_OTHER_BOND_YOY` | % | 其中:发行其他债券所收到的现金 |
| `RECEIVE_OTHER_FINANCE_YOY` | `RECEIVE_OTHER_FINANCE_YOY` | % | 收到的其他与筹资活动有关的现金 |
| `ACCEPT_INVEST_CASH_YOY` | `ACCEPT_INVEST_CASH_YOY` | % | 吸收投资收到的现金 |
| `SUBSIDIARY_ACCEPT_INVEST_YOY` | `SUBSIDIARY_ACCEPT_INVEST_YOY` | % | 其中:子公司吸收少数股东投资收到的现金 |
| `ISSUE_CD_YOY` | `ISSUE_CD_YOY` | % | 发行存款证 |
| `RECEIVE_ADD_EQUITY_YOY` | `RECEIVE_ADD_EQUITY_YOY` | % | 增加股本所收到的现金 |
| `FINANCE_INFLOW_OTHER_YOY` | `FINANCE_INFLOW_OTHER_YOY` | % | 筹资活动现金流入的其他项目 |
| `FINANCE_INFLOW_BALANCE_YOY` | `FINANCE_INFLOW_BALANCE_YOY` | % | 筹资活动现金流入的平衡项目 |
| `TOTAL_FINANCE_INFLOW_YOY` | `TOTAL_FINANCE_INFLOW_YOY` | % | 筹资活动现金流入小计 |
| `PAY_DEBT_CASH_YOY` | `PAY_DEBT_CASH_YOY` | % | 偿还债务所支付的现金 |
| `PAY_BOND_INTEREST_YOY` | `PAY_BOND_INTEREST_YOY` | % | 偿付债券利息支付的现金 |
| `ISSUE_SHARES_EXPENSE_YOY` | `ISSUE_SHARES_EXPENSE_YOY` | % | 股份发行支付的费用 |
| `PAY_OTHER_FINANCE_YOY` | `PAY_OTHER_FINANCE_YOY` | % | 支付的其他与筹资活动有关的现金 |
| `ASSIGN_DIVIDEND_PORFIT_YOY` | `ASSIGN_DIVIDEND_PORFIT_YOY` | % | 分配股利、利润或偿付利息支付的现金 |
| `FINANCE_OUTFLOW_OTHER_YOY` | `FINANCE_OUTFLOW_OTHER_YOY` | % | 筹资活动现金流出的其他项目 |
| `FINANCE_OUTFLOW_BALANCE_YOY` | `FINANCE_OUTFLOW_BALANCE_YOY` | % | 筹资活动现金流出的平衡项目 |
| `TOTAL_FINANCE_OUTFLOW_YOY` | `TOTAL_FINANCE_OUTFLOW_YOY` | % | 筹资活动现金流出小计 |
| `FINANCE_NETCASH_OTHER_YOY` | `FINANCE_NETCASH_OTHER_YOY` | % | 筹资活动产生的现金流量净额其他项目 |
| `FINANCE_NETCASH_BALANCE_YOY` | `FINANCE_NETCASH_BALANCE_YOY` | % | 筹资活动产生的现金流量净额平衡项目 |
| `NETCASH_FINANCE_YOY` | `NETCASH_FINANCE_YOY` | % | 筹资活动产生的现金流量净额 |
| `RATE_CHANGE_EFFECT_YOY` | `RATE_CHANGE_EFFECT_YOY` | % | 汇率变动对现金及现金等价物的影响 |
| `CCE_ADD_OTHER_YOY` | `CCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCE_YOY` | `CCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADD_YOY` | `CCE_ADD_YOY` | % | 现金及现金等价物净增加额 |
| `BEGIN_CCE_YOY` | `BEGIN_CCE_YOY` | % | 加:期初现金及现金等价物余额 |
| `END_CCE_OTHER_YOY` | `END_CCE_OTHER_YOY` | % | 期末现金及现金等价物余额其他项目 |
| `END_CCE_BALANCE_YOY` | `END_CCE_BALANCE_YOY` | % | 期末现金及现金等价物余额平衡项目 |
| `END_CCE_YOY` | `END_CCE_YOY` | % | 期末现金及现金等价物余额 |
| `NETPROFIT_YOY` | `NETPROFIT_YOY` | % | 净利润 |
| `ASSET_IMPAIRMENT_YOY` | `ASSET_IMPAIRMENT_YOY` | % | 资产减值准备 |
| `PROVISION_INVEST_IMPAIRMENT_YOY` | `PROVISION_INVEST_IMPAIRMENT_YOY` | % | 计提投资减值准备 |
| `TRANSFER_INVEST_IMPAIRMENT_YOY` | `TRANSFER_INVEST_IMPAIRMENT_YOY` | % | 转回投资减值准备 |
| `PROVISION_LOAN_IMPAIRMENT_YOY` | `PROVISION_LOAN_IMPAIRMENT_YOY` | % | 计提贷款减值准备 |
| `OTHER_ASSET_IMPAIRMENT_YOY` | `OTHER_ASSET_IMPAIRMENT_YOY` | % | 计提其他资产减值准备 |
| `PROVISION_PREDICT_LIAB_YOY` | `PROVISION_PREDICT_LIAB_YOY` | % | 计提预计负债 |
| `FA_IR_DEPR_YOY` | `FA_IR_DEPR_YOY` | % | 固定资产和投资性房地产折旧 |
| `FIXED_ASSET_DEPR_YOY` | `FIXED_ASSET_DEPR_YOY` | % | 固定资产折旧 |
| `IA_LPE_AMORTIZE_YOY` | `IA_LPE_AMORTIZE_YOY` | % | 无形资产及长期待摊费用等摊销 |
| `IA_AMORTIZE_YOY` | `IA_AMORTIZE_YOY` | % | 无形资产摊销 |
| `LPE_AMORTIZE_YOY` | `LPE_AMORTIZE_YOY` | % | 长期待摊费用摊销 |
| `LONGASSET_AMORTIZE_YOY` | `LONGASSET_AMORTIZE_YOY` | % | 长期资产摊销 |
| `DISPOSAL_LONGASSET_LOSS_YOY` | `DISPOSAL_LONGASSET_LOSS_YOY` | % | 处置固定资产、无形资产和其他长期资产的损失 |
| `FA_SCRAP_LOSS_YOY` | `FA_SCRAP_LOSS_YOY` | % | 固定资产报废损失 |
| `FAIRVALUE_CHANGE_LOSS_YOY` | `FAIRVALUE_CHANGE_LOSS_YOY` | % | 公允价值变动损失 |
| `RECEIVE_WRITEOFF_YOY` | `RECEIVE_WRITEOFF_YOY` | % | 收到已核销款项 |
| `INVEST_LOSS_YOY` | `INVEST_LOSS_YOY` | % | 投资损失 |
| `EXCHANGE_LOSS_YOY` | `EXCHANGE_LOSS_YOY` | % | 汇兑损失 |
| `BOND_INTEREST_EXPENSE_YOY` | `BOND_INTEREST_EXPENSE_YOY` | % | 发行债券利息支出 |
| `DEFER_TAX_YOY` | `DEFER_TAX_YOY` | % | 递延所得税 |
| `DT_ASSET_REDUCE_YOY` | `DT_ASSET_REDUCE_YOY` | % | 其中:递延所得税资产减少 |
| `DT_LIAB_ADD_YOY` | `DT_LIAB_ADD_YOY` | % | 递延所得税负债增加 |
| `INVENTORY_REDUCE_YOY` | `INVENTORY_REDUCE_YOY` | % | 存货的减少 |
| `LOAN_REDUCE_YOY` | `LOAN_REDUCE_YOY` | % | 贷款的减少 |
| `DEPOSIT_ADD_YOY` | `DEPOSIT_ADD_YOY` | % | 存款的增加 |
| `LEND_ADD_YOY` | `LEND_ADD_YOY` | % | 拆借款项的净增加 |
| `FINASSET_REDUCE_YOY` | `FINASSET_REDUCE_YOY` | % | 金融性资产的减少 |
| `FINLIAB_ADD_YOY` | `FINLIAB_ADD_YOY` | % | 金融性负债的增加 |
| `OPERATE_RECE_REDUCE_YOY` | `OPERATE_RECE_REDUCE_YOY` | % | 经营性应收项目的减少 |
| `OPERATE_PAYABLE_ADD_YOY` | `OPERATE_PAYABLE_ADD_YOY` | % | 经营性应付项目的增加 |
| `OTHER_YOY` | `OTHER_YOY` | % | 其他 |
| `FBOPERATE_NETCASH_OTHER_YOY` | `FBOPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `FBOPERATE_NETCASH_BALANCE_YOY` | `FBOPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `FBNETCASH_OPERATE_YOY` | `FBNETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `DEBT_TRANSFER_CAPITAL_YOY` | `DEBT_TRANSFER_CAPITAL_YOY` | % | 债务转为资本 |
| `CONVERT_BOND_1YEAR_YOY` | `CONVERT_BOND_1YEAR_YOY` | % | 一年内到期的可转换公司债券 |
| `FINLEASE_OBTAIN_FA_YOY` | `FINLEASE_OBTAIN_FA_YOY` | % | 融资租入固定资产 |
| `UNINVOLVE_INVESTFIN_OTHER_YOY` | `UNINVOLVE_INVESTFIN_OTHER_YOY` | % | 不涉及现金收支的投资和筹资活动金额其他项目 |
| `END_CASH_YOY` | `END_CASH_YOY` | % | 现金的期末余额 |
| `BEGIN_CASH_YOY` | `BEGIN_CASH_YOY` | % | 减:现金的期初余额 |
| `END_CASH_EQUIVALENTS_YOY` | `END_CASH_EQUIVALENTS_YOY` | % | 加:现金等价物的期末余额 |
| `BEGIN_CASH_EQUIVALENTS_YOY` | `BEGIN_CASH_EQUIVALENTS_YOY` | % | 减:现金等价物的期初余额 |
| `FBCCE_ADD_OTHER_YOY` | `FBCCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `FBCCE_ADD_BALANCE_YOY` | `FBCCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `FBCCE_ADD_YOY` | `FBCCE_ADD_YOY` | % | 现金及现金等价物的净增加额 |
| `CREDIT_IMPAIRMENT_INCOME_YOY` | `CREDIT_IMPAIRMENT_INCOME_YOY` | % | 信用减值损失(新) |
| `DISPOSAL_TFA_ADD` | `DISPOSAL_TFA_ADD` | 元 | 处置交易性金融资产净增加额 |
| `OTHERFINTOOL_ADD` | `OTHERFINTOOL_ADD` | 元 | 购买、处置或发行其他金融工具净增加额 |
| `UNDERWRITE_SECURITY` | `UNDERWRITE_SECURITY` | 元 | 承销证券收到的现金净额 |
| `RECEIVE_AGENT_TRADE` | `RECEIVE_AGENT_TRADE` | 元 | 代理买卖证券收到的现金净额 |
| `RECEIVE_BUY_RESALE` | `RECEIVE_BUY_RESALE` | 元 | 买入返售金融资产收到的现金 |
| `RECEIVE_AGENT_UNDERWRITE` | `RECEIVE_AGENT_UNDERWRITE` | 元 | 代理承销证券收到的现金净额 |
| `REPO_BUSINESS_ADD` | `REPO_BUSINESS_ADD` | 元 | 回购业务资金净增加额 |
| `TRADE_SETTLE_ADD` | `TRADE_SETTLE_ADD` | 元 | 客户交易结算资金增加 |
| `DIRECT_INVEST_ADD` | `DIRECT_INVEST_ADD` | 元 | 直接投资经营资金增加 |
| `RECEIVE_TAX_REFUND` | `RECEIVE_TAX_REFUND` | 元 | 收到的税收返还 |
| `PAY_BUY_RESALE` | `PAY_BUY_RESALE` | 元 | 买入返售金融资产支付的现金净额 |
| `DISPOSAL_TFA_REDUCE` | `DISPOSAL_TFA_REDUCE` | 元 | 处置交易性金融资产的净减少额 |
| `OTHERFINTOOL_REDUCE` | `OTHERFINTOOL_REDUCE` | 元 | 购买、处置或发行其他金融工具净减少额 |
| `TRADE_SETTLE_REDUCE` | `TRADE_SETTLE_REDUCE` | 元 | 客户交易结算资金减少 |
| `DIRECT_INVEST_REDUCE` | `DIRECT_INVEST_REDUCE` | 元 | 直接投资经营资金减少 |
| `REPO_BUSINESS_REDUCE` | `REPO_BUSINESS_REDUCE` | 元 | 回购业务资金净减少额 |
| `PAY_AGENT_TRADE` | `PAY_AGENT_TRADE` | 元 | 代理买卖证券支付的现金净额（净减少额） |
| `DISPOSAL_AFA_ADD` | `DISPOSAL_AFA_ADD` | 元 | 处置可供出售金融资产净增加额 |
| `DISPOSAL_SUBSIDIARY_OTHER` | `DISPOSAL_SUBSIDIARY_OTHER` | 元 | 处置子公司及其他营业单位收到的现金 |
| `DISPOSAL_AFA_REDUCE` | `DISPOSAL_AFA_REDUCE` | 元 | 处置可供出售金融资产净减少额 |
| `RECEIVE_LOAN_CASH` | `RECEIVE_LOAN_CASH` | 元 | 取得借款收到的现金 |
| `SUBSIDIARY_PAY_DIVIDEND` | `SUBSIDIARY_PAY_DIVIDEND` | 元 | 其中:子公司支付给少数股东的股利、利润 |
| `OILGAS_BIOLOGY_DEPR` | `OILGAS_BIOLOGY_DEPR` | 元 | 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧 |
| `FINANCE_EXPENSE` | `FINANCE_EXPENSE` | 元 | 财务费用 |
| `AFA_REDUCE` | `AFA_REDUCE` | 元 | 可供出售金融资产的减少 |
| `DISPOSAL_TFA_ADD_QOQ` | `DISPOSAL_TFA_ADD_QOQ` | % | 处置交易性金融资产净增加额 |
| `OTHERFINTOOL_ADD_QOQ` | `OTHERFINTOOL_ADD_QOQ` | % | 购买、处置或发行其他金融工具净增加额 |
| `UNDERWRITE_SECURITY_QOQ` | `UNDERWRITE_SECURITY_QOQ` | % | 承销证券收到的现金净额 |
| `RECEIVE_AGENT_TRADE_QOQ` | `RECEIVE_AGENT_TRADE_QOQ` | % | 代理买卖证券收到的现金净额 |
| `RECEIVE_BUY_RESALE_QOQ` | `RECEIVE_BUY_RESALE_QOQ` | % | 买入返售金融资产收到的现金 |
| `RECEIVE_AGENT_UNDERWRITE_QOQ` | `RECEIVE_AGENT_UNDERWRITE_QOQ` | % | 代理承销证券收到的现金净额 |
| `REPO_BUSINESS_ADD_QOQ` | `REPO_BUSINESS_ADD_QOQ` | % | 回购业务资金净增加额 |
| `TRADE_SETTLE_ADD_QOQ` | `TRADE_SETTLE_ADD_QOQ` | % | 客户交易结算资金增加 |
| `DIRECT_INVEST_ADD_QOQ` | `DIRECT_INVEST_ADD_QOQ` | % | 直接投资经营资金增加 |
| `RECEIVE_TAX_REFUND_QOQ` | `RECEIVE_TAX_REFUND_QOQ` | % | 收到的税收返还 |
| `PAY_BUY_RESALE_QOQ` | `PAY_BUY_RESALE_QOQ` | % | 买入返售金融资产支付的现金净额 |
| `DISPOSAL_TFA_REDUCE_QOQ` | `DISPOSAL_TFA_REDUCE_QOQ` | % | 处置交易性金融资产的净减少额 |
| `OTHERFINTOOL_REDUCE_QOQ` | `OTHERFINTOOL_REDUCE_QOQ` | % | 购买、处置或发行其他金融工具净减少额 |
| `TRADE_SETTLE_REDUCE_QOQ` | `TRADE_SETTLE_REDUCE_QOQ` | % | 客户交易结算资金减少 |
| `DIRECT_INVEST_REDUCE_QOQ` | `DIRECT_INVEST_REDUCE_QOQ` | % | 直接投资经营资金减少 |
| `REPO_BUSINESS_REDUCE_QOQ` | `REPO_BUSINESS_REDUCE_QOQ` | % | 回购业务资金净减少额 |
| `PAY_AGENT_TRADE_QOQ` | `PAY_AGENT_TRADE_QOQ` | % | 代理买卖证券支付的现金净额（净减少额） |
| `DISPOSAL_AFA_ADD_QOQ` | `DISPOSAL_AFA_ADD_QOQ` | % | 处置可供出售金融资产净增加额 |
| `DISPOSAL_SUBSIDIARY_OTHER_QOQ` | `DISPOSAL_SUBSIDIARY_OTHER_QOQ` | % | 处置子公司及其他营业单位收到的现金 |
| `DISPOSAL_AFA_REDUCE_QOQ` | `DISPOSAL_AFA_REDUCE_QOQ` | % | 处置可供出售金融资产净减少额 |
| `RECEIVE_LOAN_CASH_QOQ` | `RECEIVE_LOAN_CASH_QOQ` | % | 取得借款收到的现金 |
| `SUBSIDIARY_PAY_DIVIDEND_QOQ` | `SUBSIDIARY_PAY_DIVIDEND_QOQ` | % | 其中:子公司支付给少数股东的股利、利润 |
| `OILGAS_BIOLOGY_DEPR_QOQ` | `OILGAS_BIOLOGY_DEPR_QOQ` | % | 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧 |
| `FINANCE_EXPENSE_QOQ` | `FINANCE_EXPENSE_QOQ` | % | 财务费用 |
| `AFA_REDUCE_QOQ` | `AFA_REDUCE_QOQ` | % | 可供出售金融资产的减少 |
| `DISPOSAL_TFA_ADD_YOY` | `DISPOSAL_TFA_ADD_YOY` | % | 处置交易性金融资产净增加额 |
| `OTHERFINTOOL_ADD_YOY` | `OTHERFINTOOL_ADD_YOY` | % | 购买、处置或发行其他金融工具净增加额 |
| `UNDERWRITE_SECURITY_YOY` | `UNDERWRITE_SECURITY_YOY` | % | 承销证券收到的现金净额 |
| `RECEIVE_AGENT_TRADE_YOY` | `RECEIVE_AGENT_TRADE_YOY` | % | 代理买卖证券收到的现金净额 |
| `RECEIVE_BUY_RESALE_YOY` | `RECEIVE_BUY_RESALE_YOY` | % | 买入返售金融资产收到的现金 |
| `RECEIVE_AGENT_UNDERWRITE_YOY` | `RECEIVE_AGENT_UNDERWRITE_YOY` | % | 代理承销证券收到的现金净额 |
| `REPO_BUSINESS_ADD_YOY` | `REPO_BUSINESS_ADD_YOY` | % | 回购业务资金净增加额 |
| `TRADE_SETTLE_ADD_YOY` | `TRADE_SETTLE_ADD_YOY` | % | 客户交易结算资金增加 |
| `DIRECT_INVEST_ADD_YOY` | `DIRECT_INVEST_ADD_YOY` | % | 直接投资经营资金增加 |
| `RECEIVE_TAX_REFUND_YOY` | `RECEIVE_TAX_REFUND_YOY` | % | 收到的税收返还 |
| `PAY_BUY_RESALE_YOY` | `PAY_BUY_RESALE_YOY` | % | 买入返售金融资产支付的现金净额 |
| `DISPOSAL_TFA_REDUCE_YOY` | `DISPOSAL_TFA_REDUCE_YOY` | % | 处置交易性金融资产的净减少额 |
| `OTHERFINTOOL_REDUCE_YOY` | `OTHERFINTOOL_REDUCE_YOY` | % | 购买、处置或发行其他金融工具净减少额 |
| `TRADE_SETTLE_REDUCE_YOY` | `TRADE_SETTLE_REDUCE_YOY` | % | 客户交易结算资金减少 |
| `DIRECT_INVEST_REDUCE_YOY` | `DIRECT_INVEST_REDUCE_YOY` | % | 直接投资经营资金减少 |
| `REPO_BUSINESS_REDUCE_YOY` | `REPO_BUSINESS_REDUCE_YOY` | % | 回购业务资金净减少额 |
| `PAY_AGENT_TRADE_YOY` | `PAY_AGENT_TRADE_YOY` | % | 代理买卖证券支付的现金净额（净减少额） |
| `DISPOSAL_AFA_ADD_YOY` | `DISPOSAL_AFA_ADD_YOY` | % | 处置可供出售金融资产净增加额 |
| `DISPOSAL_SUBSIDIARY_OTHER_YOY` | `DISPOSAL_SUBSIDIARY_OTHER_YOY` | % | 处置子公司及其他营业单位收到的现金 |
| `DISPOSAL_AFA_REDUCE_YOY` | `DISPOSAL_AFA_REDUCE_YOY` | % | 处置可供出售金融资产净减少额 |
| `RECEIVE_LOAN_CASH_YOY` | `RECEIVE_LOAN_CASH_YOY` | % | 取得借款收到的现金 |
| `SUBSIDIARY_PAY_DIVIDEND_YOY` | `SUBSIDIARY_PAY_DIVIDEND_YOY` | % | 其中:子公司支付给少数股东的股利、利润 |
| `OILGAS_BIOLOGY_DEPR_YOY` | `OILGAS_BIOLOGY_DEPR_YOY` | % | 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧 |
| `FINANCE_EXPENSE_YOY` | `FINANCE_EXPENSE_YOY` | % | 财务费用 |
| `AFA_REDUCE_YOY` | `AFA_REDUCE_YOY` | % | 可供出售金融资产的减少 |
| `DEPOSIT_INTERBANK_ADD` | `DEPOSIT_INTERBANK_ADD` | 元 | 客户存款和同业存放款项净增加额 |
| `RECEIVE_ORIGIC_PREMIUM` | `RECEIVE_ORIGIC_PREMIUM` | 元 | 收到原保险合同保费取得的现金 |
| `RECEIVE_REINSURE_NET` | `RECEIVE_REINSURE_NET` | 元 | 收到再保险业务现金净额 |
| `INSURED_INVEST_ADD` | `INSURED_INVEST_ADD` | 元 | 保户储金及投资款净增加额 |
| `RECEIVE_TRADE_FINASSET` | `RECEIVE_TRADE_FINASSET` | 元 | 收到交易性金融资产现金净额 |
| `BANKSECURITY_LEND_ADD` | `BANKSECURITY_LEND_ADD` | 元 | 银行业务及证券业务拆借资金净增加额 |
| `PBC_INTERBANK_REDUCE` | `PBC_INTERBANK_REDUCE` | 元 | 存放中央银行和同业款项净减少额 |
| `BANKSECURITY_REPO_ADD` | `BANKSECURITY_REPO_ADD` | 元 | 银行及证券业务卖出回购资金净增加额 |
| `BANKSECURITY_RESALE_REDUCE` | `BANKSECURITY_RESALE_REDUCE` | 元 | 银行及证券业务买入返售资金净减少额 |
| `PAY_ORIGIC_COMPENSATE` | `PAY_ORIGIC_COMPENSATE` | 元 | 支付原保险合同赔付等款项的现金 |
| `PAY_REINSURE` | `PAY_REINSURE` | 元 | 支付再保险业务现金净额 |
| `BANKSECURITY_LEND_REDUCE` | `BANKSECURITY_LEND_REDUCE` | 元 | 银行业务及证券业务拆借资金净减少额 |
| `BANKSECURITY_RESALE_ADD` | `BANKSECURITY_RESALE_ADD` | 元 | 银行业务及证券业务买入返售资金净增加额 |
| `BANKSECURITY_REPO_REDUCE` | `BANKSECURITY_REPO_REDUCE` | 元 | 银行业务及证券业务卖出回购资金净减少额 |
| `PAY_POLICY_BONUS` | `PAY_POLICY_BONUS` | 元 | 支付保单红利的现金 |
| `INSURED_INVEST_REDUCE` | `INSURED_INVEST_REDUCE` | 元 | 保户储金及投资款净减少额 |
| `PBC_INTERBANK_ADD` | `PBC_INTERBANK_ADD` | 元 | 存放中央银行和同业款项净增加额 |
| `PAY_TRADE_FINASSET` | `PAY_TRADE_FINASSET` | 元 | 支付交易性金融资产现金净额 |
| `INSURED_PLA` | `INSURED_PLA` | 元 | 保户质押贷款净增加额 |
| `PURCHASE_SUBSIDIARY_OTHER` | `PURCHASE_SUBSIDIARY_OTHER` | 元 | 收购子公司及其他营业单位支付的现金净额 |
| `DISPOSAL_SUBSIDIARY_OUTFLOW` | `DISPOSAL_SUBSIDIARY_OUTFLOW` | 元 | 处置子公司及其他营业单位流出的现金净额 |
| `RECEIVE_SELL_REPO` | `RECEIVE_SELL_REPO` | 元 | 收到卖出回购金融资产款现金净额 |
| `PAY_SELL_REPO` | `PAY_SELL_REPO` | 元 | 支付卖出回购金融资产款现金净额 |
| `EXTRACT_INSURANCE_RESERVE` | `EXTRACT_INSURANCE_RESERVE` | 元 | 提取保险责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE` | `EXTRACT_UNEXPIRE_RESERVE` | 元 | 减:提取未到期责任准备金 |
| `FB_OPERATE_NETCASH_OTHER` | `FB_OPERATE_NETCASH_OTHER` | 元 | 经营活动产生的现金流量净额其他项目 |
| `FB_OPERATE_NETCASH_BALANCE` | `FB_OPERATE_NETCASH_BALANCE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `FB_NETCASH_OPERATE` | `FB_NETCASH_OPERATE` | 元 | 经营活动产生的现金流量净额 |
| `FB_CCE_ADD_OTHER` | `FB_CCE_ADD_OTHER` | 元 | 现金及现金等价物净增加额其他项目 |
| `FB_CCE_ADD_BALANCE` | `FB_CCE_ADD_BALANCE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `FB_CCE_ADD` | `FB_CCE_ADD` | 元 | 现金及现金等价物的净增加额 |
| `DEPOSIT_INTERBANK_ADD_QOQ` | `DEPOSIT_INTERBANK_ADD_QOQ` | % | 客户存款和同业存放款项净增加额 |
| `RECEIVE_ORIGIC_PREMIUM_QOQ` | `RECEIVE_ORIGIC_PREMIUM_QOQ` | % | 收到原保险合同保费取得的现金 |
| `RECEIVE_REINSURE_NET_QOQ` | `RECEIVE_REINSURE_NET_QOQ` | % | 收到再保险业务现金净额 |
| `INSURED_INVEST_ADD_QOQ` | `INSURED_INVEST_ADD_QOQ` | % | 保户储金及投资款净增加额 |
| `RECEIVE_TRADE_FINASSET_QOQ` | `RECEIVE_TRADE_FINASSET_QOQ` | % | 收到交易性金融资产现金净额 |
| `BANKSECURITY_LEND_ADD_QOQ` | `BANKSECURITY_LEND_ADD_QOQ` | % | 银行业务及证券业务拆借资金净增加额 |
| `PBC_INTERBANK_REDUCE_QOQ` | `PBC_INTERBANK_REDUCE_QOQ` | % | 存放中央银行和同业款项净减少额 |
| `BANKSECURITY_REPO_ADD_QOQ` | `BANKSECURITY_REPO_ADD_QOQ` | % | 银行及证券业务卖出回购资金净增加额 |
| `BANKSECURITY_RESALE_REDUCE_QOQ` | `BANKSECURITY_RESALE_REDUCE_QOQ` | % | 银行及证券业务买入返售资金净减少额 |
| `PAY_ORIGIC_COMPENSATE_QOQ` | `PAY_ORIGIC_COMPENSATE_QOQ` | % | 支付原保险合同赔付等款项的现金 |
| `PAY_REINSURE_QOQ` | `PAY_REINSURE_QOQ` | % | 支付再保险业务现金净额 |
| `BANKSECURITY_LEND_REDUCE_QOQ` | `BANKSECURITY_LEND_REDUCE_QOQ` | % | 银行业务及证券业务拆借资金净减少额 |
| `BANKSECURITY_RESALE_ADD_QOQ` | `BANKSECURITY_RESALE_ADD_QOQ` | % | 银行业务及证券业务买入返售资金净增加额 |
| `BANKSECURITY_REPO_REDUCE_QOQ` | `BANKSECURITY_REPO_REDUCE_QOQ` | % | 银行业务及证券业务卖出回购资金净减少额 |
| `PAY_POLICY_BONUS_QOQ` | `PAY_POLICY_BONUS_QOQ` | % | 支付保单红利的现金 |
| `INSURED_INVEST_REDUCE_QOQ` | `INSURED_INVEST_REDUCE_QOQ` | % | 保户储金及投资款净减少额 |
| `PBC_INTERBANK_ADD_QOQ` | `PBC_INTERBANK_ADD_QOQ` | % | 存放中央银行和同业款项净增加额 |
| `PAY_TRADE_FINASSET_QOQ` | `PAY_TRADE_FINASSET_QOQ` | % | 支付交易性金融资产现金净额 |
| `INSURED_PLA_QOQ` | `INSURED_PLA_QOQ` | % | 保户质押贷款净增加额 |
| `PURCHASE_SUBSIDIARY_OTHER_QOQ` | `PURCHASE_SUBSIDIARY_OTHER_QOQ` | % | 收购子公司及其他营业单位支付的现金净额 |
| `DISPOSAL_SUBSIDIARY_OUTFLOW_QOQ` | `DISPOSAL_SUBSIDIARY_OUTFLOW_QOQ` | % | 处置子公司及其他营业单位流出的现金净额 |
| `RECEIVE_SELL_REPO_QOQ` | `RECEIVE_SELL_REPO_QOQ` | % | 收到卖出回购金融资产款现金净额 |
| `PAY_SELL_REPO_QOQ` | `PAY_SELL_REPO_QOQ` | % | 支付卖出回购金融资产款现金净额 |
| `EXTRACT_INSURANCE_RESERVE_QOQ` | `EXTRACT_INSURANCE_RESERVE_QOQ` | % | 提取保险责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE_QOQ` | `EXTRACT_UNEXPIRE_RESERVE_QOQ` | % | 减:提取未到期责任准备金 |
| `FB_OPERATE_NETCASH_OTHER_QOQ` | `FB_OPERATE_NETCASH_OTHER_QOQ` | % | 经营活动产生的现金流量净额其他项目 |
| `FB_OPERATE_NETCASH_BALANCE_QOQ` | `FB_OPERATE_NETCASH_BALANCE_QOQ` | % | 经营活动产生的现金流量净额平衡项目 |
| `FB_NETCASH_OPERATE_QOQ` | `FB_NETCASH_OPERATE_QOQ` | % | 经营活动产生的现金流量净额 |
| `FB_CCE_ADD_OTHER_QOQ` | `FB_CCE_ADD_OTHER_QOQ` | % | 现金及现金等价物净增加额其他项目 |
| `FB_CCE_ADD_BALANCE_QOQ` | `FB_CCE_ADD_BALANCE_QOQ` | % | 现金及现金等价物净增加额平衡项目 |
| `FB_CCE_ADD_QOQ` | `FB_CCE_ADD_QOQ` | % | 现金及现金等价物的净增加额 |
| `DEPOSIT_INTERBANK_ADD_YOY` | `DEPOSIT_INTERBANK_ADD_YOY` | % | 客户存款和同业存放款项净增加额 |
| `RECEIVE_ORIGIC_PREMIUM_YOY` | `RECEIVE_ORIGIC_PREMIUM_YOY` | % | 收到原保险合同保费取得的现金 |
| `RECEIVE_REINSURE_NET_YOY` | `RECEIVE_REINSURE_NET_YOY` | % | 收到再保险业务现金净额 |
| `INSURED_INVEST_ADD_YOY` | `INSURED_INVEST_ADD_YOY` | % | 保户储金及投资款净增加额 |
| `RECEIVE_TRADE_FINASSET_YOY` | `RECEIVE_TRADE_FINASSET_YOY` | % | 收到交易性金融资产现金净额 |
| `BANKSECURITY_LEND_ADD_YOY` | `BANKSECURITY_LEND_ADD_YOY` | % | 银行业务及证券业务拆借资金净增加额 |
| `PBC_INTERBANK_REDUCE_YOY` | `PBC_INTERBANK_REDUCE_YOY` | % | 存放中央银行和同业款项净减少额 |
| `BANKSECURITY_REPO_ADD_YOY` | `BANKSECURITY_REPO_ADD_YOY` | % | 银行及证券业务卖出回购资金净增加额 |
| `BANKSECURITY_RESALE_REDUCE_YOY` | `BANKSECURITY_RESALE_REDUCE_YOY` | % | 银行及证券业务买入返售资金净减少额 |
| `PAY_ORIGIC_COMPENSATE_YOY` | `PAY_ORIGIC_COMPENSATE_YOY` | % | 支付原保险合同赔付等款项的现金 |
| `PAY_REINSURE_YOY` | `PAY_REINSURE_YOY` | % | 支付再保险业务现金净额 |
| `BANKSECURITY_LEND_REDUCE_YOY` | `BANKSECURITY_LEND_REDUCE_YOY` | % | 银行业务及证券业务拆借资金净减少额 |
| `BANKSECURITY_RESALE_ADD_YOY` | `BANKSECURITY_RESALE_ADD_YOY` | % | 银行业务及证券业务买入返售资金净增加额 |
| `BANKSECURITY_REPO_REDUCE_YOY` | `BANKSECURITY_REPO_REDUCE_YOY` | % | 银行业务及证券业务卖出回购资金净减少额 |
| `PAY_POLICY_BONUS_YOY` | `PAY_POLICY_BONUS_YOY` | % | 支付保单红利的现金 |
| `INSURED_INVEST_REDUCE_YOY` | `INSURED_INVEST_REDUCE_YOY` | % | 保户储金及投资款净减少额 |
| `PBC_INTERBANK_ADD_YOY` | `PBC_INTERBANK_ADD_YOY` | % | 存放中央银行和同业款项净增加额 |
| `PAY_TRADE_FINASSET_YOY` | `PAY_TRADE_FINASSET_YOY` | % | 支付交易性金融资产现金净额 |
| `INSURED_PLA_YOY` | `INSURED_PLA_YOY` | % | 保户质押贷款净增加额 |
| `PURCHASE_SUBSIDIARY_OTHER_YOY` | `PURCHASE_SUBSIDIARY_OTHER_YOY` | % | 收购子公司及其他营业单位支付的现金净额 |
| `DISPOSAL_SUBSIDIARY_OUTFLOW_YOY` | `DISPOSAL_SUBSIDIARY_OUTFLOW_YOY` | % | 处置子公司及其他营业单位流出的现金净额 |
| `RECEIVE_SELL_REPO_YOY` | `RECEIVE_SELL_REPO_YOY` | % | 收到卖出回购金融资产款现金净额 |
| `PAY_SELL_REPO_YOY` | `PAY_SELL_REPO_YOY` | % | 支付卖出回购金融资产款现金净额 |
| `EXTRACT_INSURANCE_RESERVE_YOY` | `EXTRACT_INSURANCE_RESERVE_YOY` | % | 提取保险责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE_YOY` | `EXTRACT_UNEXPIRE_RESERVE_YOY` | % | 减:提取未到期责任准备金 |
| `FB_OPERATE_NETCASH_OTHER_YOY` | `FB_OPERATE_NETCASH_OTHER_YOY` | % | 经营活动产生的现金流量净额其他项目 |
| `FB_OPERATE_NETCASH_BALANCE_YOY` | `FB_OPERATE_NETCASH_BALANCE_YOY` | % | 经营活动产生的现金流量净额平衡项目 |
| `FB_NETCASH_OPERATE_YOY` | `FB_NETCASH_OPERATE_YOY` | % | 经营活动产生的现金流量净额 |
| `FB_CCE_ADD_OTHER_YOY` | `FB_CCE_ADD_OTHER_YOY` | % | 现金及现金等价物净增加额其他项目 |
| `FB_CCE_ADD_BALANCE_YOY` | `FB_CCE_ADD_BALANCE_YOY` | % | 现金及现金等价物净增加额平衡项目 |
| `FB_CCE_ADD_YOY` | `FB_CCE_ADD_YOY` | % | 现金及现金等价物的净增加额 |
| `SALES_SERVICES` | `SALES_SERVICES` | 元 | 销售商品、提供劳务收到的现金 |
| `OFI_BF_ADD` | `OFI_BF_ADD` | 元 | 向其他金融机构拆入资金净增加额 |
| `LOAN_ADVANCE_REDUCE` | `LOAN_ADVANCE_REDUCE` | 元 | 发放贷款及垫款的净减少额 |
| `BUY_SERVICES` | `BUY_SERVICES` | 元 | 购买商品、接受劳务支付的现金 |
| `REDUCE_PLEDGE_TIMEDEPOSITS` | `REDUCE_PLEDGE_TIMEDEPOSITS` | 元 | 减少质押和定期存款所收到的现金 |
| `PLEDGE_LOAN_ADD` | `PLEDGE_LOAN_ADD` | 元 | 质押贷款净增加额 |
| `ADD_PLEDGE_TIMEDEPOSITS` | `ADD_PLEDGE_TIMEDEPOSITS` | 元 | 增加质押和定期存款所支付的现金 |
| `BUY_SUBSIDIARY_EQUITY` | `BUY_SUBSIDIARY_EQUITY` | 元 | 购买子公司少数股权而支付的现金 |
| `SUBSIDIARY_REDUCE_CASH` | `SUBSIDIARY_REDUCE_CASH` | 元 | 其中:子公司减资支付给少数股东的现金 |
| `SALES_SERVICES_QOQ` | `SALES_SERVICES_QOQ` | % | 销售商品、提供劳务收到的现金 |
| `OFI_BF_ADD_QOQ` | `OFI_BF_ADD_QOQ` | % | 向其他金融机构拆入资金净增加额 |
| `LOAN_ADVANCE_REDUCE_QOQ` | `LOAN_ADVANCE_REDUCE_QOQ` | % | 发放贷款及垫款的净减少额 |
| `BUY_SERVICES_QOQ` | `BUY_SERVICES_QOQ` | % | 购买商品、接受劳务支付的现金 |
| `REDUCE_PLEDGE_TIMEDEPOSITS_QOQ` | `REDUCE_PLEDGE_TIMEDEPOSITS_QOQ` | % | 减少质押和定期存款所收到的现金 |
| `PLEDGE_LOAN_ADD_QOQ` | `PLEDGE_LOAN_ADD_QOQ` | % | 质押贷款净增加额 |
| `ADD_PLEDGE_TIMEDEPOSITS_QOQ` | `ADD_PLEDGE_TIMEDEPOSITS_QOQ` | % | 增加质押和定期存款所支付的现金 |
| `BUY_SUBSIDIARY_EQUITY_QOQ` | `BUY_SUBSIDIARY_EQUITY_QOQ` | % | 购买子公司少数股权而支付的现金 |
| `SUBSIDIARY_REDUCE_CASH_QOQ` | `SUBSIDIARY_REDUCE_CASH_QOQ` | % | 其中:子公司减资支付给少数股东的现金 |
| `IR_DEPR` | `IR_DEPR` | 元 | 投资性房地产折旧 |
| `DEFER_INCOME_AMORTIZE` | `DEFER_INCOME_AMORTIZE` | 元 | 递延收益摊销 |
| `PREPAID_EXPENSE_REDUCE` | `PREPAID_EXPENSE_REDUCE` | 元 | 待摊费用的减少 |
| `ACCRUED_EXPENSE_ADD` | `ACCRUED_EXPENSE_ADD` | 元 | 预提费用的增加 |
| `PREDICT_LIAB_ADD` | `PREDICT_LIAB_ADD` | 元 | 预计负债的增加 |
| `OPERATE_NETCASH_OTHERNOTE` | `OPERATE_NETCASH_OTHERNOTE` | 元 | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCENOTE` | `OPERATE_NETCASH_BALANCENOTE` | 元 | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATENOTE` | `NETCASH_OPERATENOTE` | 元 | 经营活动产生的现金流量净额 |
| `CCE_ADD_OTHERNOTE` | `CCE_ADD_OTHERNOTE` | 元 | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCENOTE` | `CCE_ADD_BALANCENOTE` | 元 | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADDNOTE` | `CCE_ADDNOTE` | 元 | 现金及现金等价物的净增加额 |
| `MINORITY_INTEREST` | `MINORITY_INTEREST` | 元 | 少数股东损益 |
| `IR_DEPR_QOQ` | `IR_DEPR_QOQ` | % | 投资性房地产折旧 |
| `DEFER_INCOME_AMORTIZE_QOQ` | `DEFER_INCOME_AMORTIZE_QOQ` | % | 递延收益摊销 |
| `PREPAID_EXPENSE_REDUCE_QOQ` | `PREPAID_EXPENSE_REDUCE_QOQ` | % | 待摊费用的减少 |
| `ACCRUED_EXPENSE_ADD_QOQ` | `ACCRUED_EXPENSE_ADD_QOQ` | % | 预提费用的增加 |
| `PREDICT_LIAB_ADD_QOQ` | `PREDICT_LIAB_ADD_QOQ` | % | 预计负债的增加 |
| `OPERATE_NETCASH_OTHERNOTE_QOQ` | `OPERATE_NETCASH_OTHERNOTE_QOQ` | % | 经营活动产生的现金流量净额其他项目 |
| `OPERATE_NETCASH_BALANCENOTE_QOQ` | `OPERATE_NETCASH_BALANCENOTE_QOQ` | % | 经营活动产生的现金流量净额平衡项目 |
| `NETCASH_OPERATENOTE_QOQ` | `NETCASH_OPERATENOTE_QOQ` | % | 经营活动产生的现金流量净额 |
| `CCE_ADD_OTHERNOTE_QOQ` | `CCE_ADD_OTHERNOTE_QOQ` | % | 现金及现金等价物净增加额其他项目 |
| `CCE_ADD_BALANCENOTE_QOQ` | `CCE_ADD_BALANCENOTE_QOQ` | % | 现金及现金等价物净增加额平衡项目 |
| `CCE_ADDNOTE_QOQ` | `CCE_ADDNOTE_QOQ` | % | 现金及现金等价物的净增加额 |
| `MINORITY_INTEREST_QOQ` | `MINORITY_INTEREST_QOQ` | % | 少数股东损益 |

## 接口示例（领域模型）

```python
from em import stock_cash_flow_statement_em
from em.domain.queries import StockCashFlowStatementQuery

print("完整现金流量表（report）")
page = stock_cash_flow_statement_em(
    StockCashFlowStatementQuery(
        code="600519", market="sh", dataset="report", company_type="general", start_date="20250101"
    )
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("完整现金流量表（yearly）")
page = stock_cash_flow_statement_em(
    StockCashFlowStatementQuery(
        code="600519", market="sh", dataset="yearly", company_type="general", start_date="20200101"
    )
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("完整现金流量表（quarterly，旧版单季接口）")
page = stock_cash_flow_statement_em(
    StockCashFlowStatementQuery(
        code="600519",
        market="sh",
        dataset="quarterly",
        company_type="general",
        start_date="20250101",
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
完整现金流量表（report）
total: 7
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-09-30', 'REPORT_TYPE': '三季报', 'REPORT_DATE_NAME': '2026三季报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-10-31', 'UPDATE_DATE': '2026-10-31', 'CURRENCY': 'CNY', 'SALES_SERVICES': 143522752519.23, 'DEPOSIT_INTERBANK_ADD': -774901684.37, 'LOAN_PBC_ADD': None, 'OFI_BF_ADD': None, 'RECEIVE_ORIGIC_PREMIUM': None, 'RECEIVE_REINSURE_NET': None, 'INSURED_INVEST_ADD': None, 'DISPOSAL_TFA_ADD': None, 'RECEIVE_INTEREST_COMMISSION': 2273962213.44, 'BORROW_FUND_ADD': None, 'LOAN_ADVANCE_REDUCE': None, 'REPO_BUSINESS_ADD': None, 'RECEIVE_TAX_REFUND': None, 'RECEIVE_OTHER_OPERATE': 3842589265.32, 'OPERATE_INFLOW_OTHER': None, 'OPERATE_INFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_INFLOW': 148864402313.62, 'BUY_SERVICES': 9524884395.52, 'LOAN_ADVANCE_ADD': -1177564668.21, 'PBC_INTERBANK_ADD': -22715439598.84, 'PAY_ORIGIC_COMPENSATE': None, 'PAY_INTEREST_COMMISSION': 122430459.75, 'PAY_POLICY_BONUS': None, 'PAY_STAFF_CASH': 12810808834.13, 'PAY_ALL_TAX': 59516946774.62, 'PAY_OTHER_OPERATE': 6523356284.36, 'OPERATE_OUTFLOW_OTHER': 200000000.0, 'OPERATE_OUTFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_OUTFLOW': 64805422481.33, 'OPERATE_NETCASH_OTHER': None, 'OPERATE_NETCASH_BALANCE': 0.0, 'NETCASH_OPERATE': 84058979832.29, 'WITHDRAW_INVEST': 41886116152.45, 'RECEIVE_INVEST_INCOME': 132494136.0, 'DISPOSAL_LONG_ASSET': 95768.6, 'DISPOSAL_SUBSIDIARY_OTHER': None, 'REDUCE_PLEDGE_TIMEDEPOSITS': None, 'RECEIVE_OTHER_INVEST': 12227562.1, 'INVEST_INFLOW_OTHER': None, 'INVEST_INFLOW_BALANCE': 0.0, 'TOTAL_INVEST_INFLOW': 42030933619.15, 'CONSTRUCT_LONG_ASSET': 1449998414.96, 'INVEST_PAY_CASH': 14749931000.0, 'PLEDGE_LOAN_ADD': None, 'OBTAIN_SUBSIDIARY_OTHER': None, 'ADD_PLEDGE_TIMEDEPOSITS': None, 'PAY_OTHER_INVEST': 5847362.29, 'INVEST_OUTFLOW_OTHER': None, 'INVEST_OUTFLOW_BALANCE': 0.0, 'TOTAL_INVEST_OUTFLOW': 16205776777.25, 'INVEST_NETCASH_OTHER': None, 'INVEST_NETCASH_BALANCE': 0.0, 'NETCASH_INVEST': 25825156841.9, 'ACCEPT_INVEST_CASH': None, 'SUBSIDIARY_ACCEPT_INVEST': None, 'RECEIVE_LOAN_CASH': None, 'ISSUE_BOND': None, 'RECEIVE_OTHER_FINANCE': None, 'FINANCE_INFLOW_OTHER': None, 'FINANCE_INFLOW_BALANCE': None, 'TOTAL_FINANCE_INFLOW': None, 'PAY_DEBT_CASH': None, 'ASSIGN_DIVIDEND_PORFIT': 37405474483.02, 'SUBSIDIARY_PAY_DIVIDEND': 2372900177.82, 'BUY_SUBSIDIARY_EQUITY': None, 'PAY_OTHER_FINANCE': 2910685034.76, 'SUBSIDIARY_REDUCE_CASH': None, 'FINANCE_OUTFLOW_OTHER': None, 'FINANCE_OUTFLOW_BALANCE': 0.0, 'TOTAL_FINANCE_OUTFLOW': 40316159517.78, 'FINANCE_NETCASH_OTHER': None, 'FINANCE_NETCASH_BALANCE': 0.0, 'NETCASH_FINANCE': -40316159517.78, 'RATE_CHANGE_EFFECT': -2482575.87, 'CCE_ADD_OTHER': None, 'CCE_ADD_BALANCE': 0.0, 'CCE_ADD': 69565494580.54, 'BEGIN_CCE': 126425609447.72, 'END_CCE_OTHER': None, 'END_CCE_BALANCE': 0.0, 'END_CCE': 195991104028.26, 'NETPROFIT': None, 'ASSET_IMPAIRMENT': None, 'FA_IR_DEPR': None, 'OILGAS_BIOLOGY_DEPR': None, 'IR_DEPR': None, 'IA_AMORTIZE': None, 'LPE_AMORTIZE': None, 'DEFER_INCOME_AMORTIZE': None, 'PREPAID_EXPENSE_REDUCE': None, 'ACCRUED_EXPENSE_ADD': None, 'DISPOSAL_LONGASSET_LOSS': None, 'FA_SCRAP_LOSS': None, 'FAIRVALUE_CHANGE_LOSS': None, 'FINANCE_EXPENSE': None, 'INVEST_LOSS': None, 'DEFER_TAX': None, 'DT_ASSET_REDUCE': None, 'DT_LIAB_ADD': None, 'PREDICT_LIAB_ADD': None, 'INVENTORY_REDUCE': None, 'OPERATE_RECE_REDUCE': None, 'OPERATE_PAYABLE_ADD': None, 'OTHER': None, 'OPERATE_NETCASH_OTHERNOTE': None, 'OPERATE_NETCASH_BALANCENOTE': None, 'NETCASH_OPERATENOTE': None, 'DEBT_TRANSFER_CAPITAL': None, 'CONVERT_BOND_1YEAR': None, 'FINLEASE_OBTAIN_FA': None, 'UNINVOLVE_INVESTFIN_OTHER': None, 'END_CASH': None, 'BEGIN_CASH': None, 'END_CASH_EQUIVALENTS': None, 'BEGIN_CASH_EQUIVALENTS': None, 'CCE_ADD_OTHERNOTE': None, 'CCE_ADD_BALANCENOTE': None, 'CCE_ADDNOTE': None, 'SALES_SERVICES_YOY': 3.4087282209, 'DEPOSIT_INTERBANK_ADD_YOY': 91.0516809026, 'LOAN_PBC_ADD_YOY': None, 'OFI_BF_ADD_YOY': None, 'RECEIVE_ORIGIC_PREMIUM_YOY': None, 'RECEIVE_REINSURE_NET_YOY': None, 'INSURED_INVEST_ADD_YOY': None, 'DISPOSAL_TFA_ADD_YOY': None, 'RECEIVE_INTEREST_COMMISSION_YOY': 4.7025562844, 'BORROW_FUND_ADD_YOY': None, 'LOAN_ADVANCE_REDUCE_YOY': None, 'REPO_BUSINESS_ADD_YOY': None, 'RECEIVE_TAX_REFUND_YOY': None, 'RECEIVE_OTHER_OPERATE_YOY': -13.2543118124, 'OPERATE_INFLOW_OTHER_YOY': None, 'OPERATE_INFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_INFLOW_YOY': 8.8719132691, 'BUY_SERVICES_YOY': 10.81531818, 'LOAN_ADVANCE_ADD_YOY': -428.1172246233, 'PBC_INTERBANK_ADD_YOY': -281.6178569358, 'PAY_ORIGIC_COMPENSATE_YOY': None, 'PAY_INTEREST_COMMISSION_YOY': 15.7918604395, 'PAY_POLICY_BONUS_YOY': None, 'PAY_STAFF_CASH_YOY': 3.3673162598, 'PAY_ALL_TAX_YOY': 0.6906474619, 'PAY_OTHER_OPERATE_YOY': -13.7961085296, 'OPERATE_OUTFLOW_OTHER_YOY': 109.5238095238, 'OPERATE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_OUTFLOW_YOY': -34.2322110165, 'OPERATE_NETCASH_OTHER_YOY': None, 'OPERATE_NETCASH_BALANCE_YOY': None, 'NETCASH_OPERATE_YOY': 120.0681080332, 'WITHDRAW_INVEST_YOY': 219.6160356707, 'RECEIVE_INVEST_INCOME_YOY': 65.1987766185, 'DISPOSAL_LONG_ASSET_YOY': 10.0257347028, 'DISPOSAL_SUBSIDIARY_OTHER_YOY': None, 'REDUCE_PLEDGE_TIMEDEPOSITS_YOY': None, 'RECEIVE_OTHER_INVEST_YOY': -50.5123763074, 'INVEST_INFLOW_OTHER_YOY': None, 'INVEST_INFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_INFLOW_YOY': 218.1718892218, 'CONSTRUCT_LONG_ASSET_YOY': -36.4833159633, 'INVEST_PAY_CASH_YOY': -9.7633475128, 'PLEDGE_LOAN_ADD_YOY': None, 'OBTAIN_SUBSIDIARY_OTHER_YOY': None, 'ADD_PLEDGE_TIMEDEPOSITS_YOY': None, 'PAY_OTHER_INVEST_YOY': 21.5988512912, 'INVEST_OUTFLOW_OTHER_YOY': None, 'INVEST_OUTFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_OUTFLOW_YOY': -13.028820337, 'INVEST_NETCASH_OTHER_YOY': None, 'INVEST_NETCASH_BALANCE_YOY': None, 'NETCASH_INVEST_YOY': 576.1829989409, 'ACCEPT_INVEST_CASH_YOY': None, 'SUBSIDIARY_ACCEPT_INVEST_YOY': None, 'RECEIVE_LOAN_CASH_YOY': None, 'ISSUE_BOND_YOY': None, 'RECEIVE_OTHER_FINANCE_YOY': None, 'FINANCE_INFLOW_OTHER_YOY': None, 'FINANCE_INFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_INFLOW_YOY': None, 'PAY_DEBT_CASH_YOY': None, 'ASSIGN_DIVIDEND_PORFIT_YOY': 0.5183155707, 'SUBSIDIARY_PAY_DIVIDEND_YOY': -6.6314484344, 'BUY_SUBSIDIARY_EQUITY_YOY': None, 'PAY_OTHER_FINANCE_YOY': -51.7395987873, 'SUBSIDIARY_REDUCE_CASH_YOY': None, 'FINANCE_OUTFLOW_OTHER_YOY': None, 'FINANCE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_OUTFLOW_YOY': -6.7700890096, 'FINANCE_NETCASH_OTHER_YOY': None, 'FINANCE_NETCASH_BALANCE_YOY': None, 'NETCASH_FINANCE_YOY': 6.7700890096, 'RATE_CHANGE_EFFECT_YOY': -190.5213355458, 'CCE_ADD_OTHER_YOY': None, 'CCE_ADD_BALANCE_YOY': None, 'CCE_ADD_YOY': 764.5775125707, 'BEGIN_CCE_YOY': -25.6189074209, 'END_CCE_OTHER_YOY': None, 'END_CCE_BALANCE_YOY': None, 'END_CCE_YOY': 22.8765381739, 'NETPROFIT_YOY': None, 'ASSET_IMPAIRMENT_YOY': None, 'FA_IR_DEPR_YOY': None, 'OILGAS_BIOLOGY_DEPR_YOY': None, 'IR_DEPR_YOY': None, 'IA_AMORTIZE_YOY': None, 'LPE_AMORTIZE_YOY': None, 'DEFER_INCOME_AMORTIZE_YOY': None, 'PREPAID_EXPENSE_REDUCE_YOY': None, 'ACCRUED_EXPENSE_ADD_YOY': None, 'DISPOSAL_LONGASSET_LOSS_YOY': None, 'FA_SCRAP_LOSS_YOY': None, 'FAIRVALUE_CHANGE_LOSS_YOY': None, 'FINANCE_EXPENSE_YOY': None, 'INVEST_LOSS_YOY': None, 'DEFER_TAX_YOY': None, 'DT_ASSET_REDUCE_YOY': None, 'DT_LIAB_ADD_YOY': None, 'PREDICT_LIAB_ADD_YOY': None, 'INVENTORY_REDUCE_YOY': None, 'OPERATE_RECE_REDUCE_YOY': None, 'OPERATE_PAYABLE_ADD_YOY': None, 'OTHER_YOY': None, 'OPERATE_NETCASH_OTHERNOTE_YOY': None, 'OPERATE_NETCASH_BALANCENOTE_YOY': None, 'NETCASH_OPERATENOTE_YOY': None, 'DEBT_TRANSFER_CAPITAL_YOY': None, 'CONVERT_BOND_1YEAR_YOY': None, 'FINLEASE_OBTAIN_FA_YOY': None, 'UNINVOLVE_INVESTFIN_OTHER_YOY': None, 'END_CASH_YOY': None, 'BEGIN_CASH_YOY': None, 'END_CASH_EQUIVALENTS_YOY': None, 'BEGIN_CASH_EQUIVALENTS_YOY': None, 'CCE_ADD_OTHERNOTE_YOY': None, 'CCE_ADD_BALANCENOTE_YOY': None, 'CCE_ADDNOTE_YOY': None, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'MINORITY_INTEREST': None, 'MINORITY_INTEREST_YOY': None, 'USERIGHT_ASSET_AMORTIZE': None, 'USERIGHT_ASSET_AMORTIZE_YOY': None, 'DEPOSIT_IOFI_OTHER': None, 'CUSTOMER_DEPOSIT_ADD': None, 'IOFI_ADD': None, 'PBC_IOFI_REDUCE': None, 'DEPOSIT_PBC_REDUCE': None, 'DEPOSIT_IOFI_REDUCE': None, 'BORROW_REPO_ADD': None, 'SELL_REPO_ADD': None, 'LEND_RESALE_REDUCE': None, 'LEND_FUND_REDUCE': None, 'BUY_RESALE_REDUCE': None, 'NET_CD': None, 'TRADE_FINLIAB_ADD': None, 'TRADE_FINASSET_REDUCE': None, 'RECEIVE_INTEREST': None, 'RECEIVE_COMMISSION': None, 'DISPOSAL_MORTGAGE_ASSET': None, 'WITHDRAW_WRITEOFF_LOAN': None, 'LOAN_PBC_REDUCE': None, 'PBC_IOFI_ADD': None, 'DEPOSIT_PBC_ADD': None, 'DEPOSIT_IOFI_ADD': None, 'INTERBANK_OTHER_REDUCE': None, 'ISSUED_CD_REDUCE': None, 'LEND_RESALE_ADD': None, 'LEND_FUND_ADD': None, 'BUY_RESALE_ADD': None, 'BORROW_REPO_REDUCE': None, 'BORROW_FUND_REDUCE': None, 'SELL_REPO_REDUCE': None, 'TRADE_FINASSET_ADD': None, 'TRADE_FINLIAB_REDUCE': None, 'PAY_INTEREST': None, 'PAY_COMMISSION': None, 'BUY_FIN_LEASE': None, 'ACCOUNTS_RECE_ADD': None, 'RECEIVE_DIVIDEND_PROFIT': None, 'DISPOSAL_SUBSIDIARY_JOINT': None, 'ISSUE_SUBBOND': None, 'ISSUE_OTHER_BOND': None, 'ISSUE_CD': None, 'RECEIVE_ADD_EQUITY': None, 'PAY_BOND_INTEREST': None, 'ISSUE_SHARES_EXPENSE': None, 'PROVISION_INVEST_IMPAIRMENT': None, 'TRANSFER_INVEST_IMPAIRMENT': None, 'PROVISION_LOAN_IMPAIRMENT': None, 'OTHER_ASSET_IMPAIRMENT': None, 'PROVISION_PREDICT_LIAB': None, 'FIXED_ASSET_DEPR': None, 'IA_LPE_AMORTIZE': None, 'LONGASSET_AMORTIZE': None, 'RECEIVE_WRITEOFF': None, 'EXCHANGE_LOSS': None, 'BOND_INTEREST_EXPENSE': None, 'LOAN_REDUCE': None, 'DEPOSIT_ADD': None, 'LEND_ADD': None, 'FINASSET_REDUCE': None, 'FINLIAB_ADD': None, 'FBOPERATE_NETCASH_OTHER': None, 'FBOPERATE_NETCASH_BALANCE': None, 'FBNETCASH_OPERATE': None, 'FBCCE_ADD_OTHER': None, 'FBCCE_ADD_BALANCE': None, 'FBCCE_ADD': None, 'CREDIT_IMPAIRMENT_INCOME': None, 'DEPOSIT_IOFI_OTHER_YOY': None, 'CUSTOMER_DEPOSIT_ADD_YOY': None, 'IOFI_ADD_YOY': None, 'PBC_IOFI_REDUCE_YOY': None, 'DEPOSIT_PBC_REDUCE_YOY': None, 'DEPOSIT_IOFI_REDUCE_YOY': None, 'BORROW_REPO_ADD_YOY': None, 'SELL_REPO_ADD_YOY': None, 'LEND_RESALE_REDUCE_YOY': None, 'LEND_FUND_REDUCE_YOY': None, 'BUY_RESALE_REDUCE_YOY': None, 'NET_CD_YOY': None, 'TRADE_FINLIAB_ADD_YOY': None, 'TRADE_FINASSET_REDUCE_YOY': None, 'RECEIVE_INTEREST_YOY': None, 'RECEIVE_COMMISSION_YOY': None, 'DISPOSAL_MORTGAGE_ASSET_YOY': None, 'WITHDRAW_WRITEOFF_LOAN_YOY': None, 'LOAN_PBC_REDUCE_YOY': None, 'PBC_IOFI_ADD_YOY': None, 'DEPOSIT_PBC_ADD_YOY': None, 'DEPOSIT_IOFI_ADD_YOY': None, 'INTERBANK_OTHER_REDUCE_YOY': None, 'ISSUED_CD_REDUCE_YOY': None, 'LEND_RESALE_ADD_YOY': None, 'LEND_FUND_ADD_YOY': None, 'BUY_RESALE_ADD_YOY': None, 'BORROW_REPO_REDUCE_YOY': None, 'BORROW_FUND_REDUCE_YOY': None, 'SELL_REPO_REDUCE_YOY': None, 'TRADE_FINASSET_ADD_YOY': None, 'TRADE_FINLIAB_REDUCE_YOY': None, 'PAY_INTEREST_YOY': None, 'PAY_COMMISSION_YOY': None, 'BUY_FIN_LEASE_YOY': None, 'ACCOUNTS_RECE_ADD_YOY': None, 'RECEIVE_DIVIDEND_PROFIT_YOY': None, 'DISPOSAL_SUBSIDIARY_JOINT_YOY': None, 'ISSUE_SUBBOND_YOY': None, 'ISSUE_OTHER_BOND_YOY': None, 'ISSUE_CD_YOY': None, 'RECEIVE_ADD_EQUITY_YOY': None, 'PAY_BOND_INTEREST_YOY': None, 'ISSUE_SHARES_EXPENSE_YOY': None, 'PROVISION_INVEST_IMPAIRMENT_YOY': None, 'TRANSFER_INVEST_IMPAIRMENT_YOY': None, 'PROVISION_LOAN_IMPAIRMENT_YOY': None, 'OTHER_ASSET_IMPAIRMENT_YOY': None, 'PROVISION_PREDICT_LIAB_YOY': None, 'FIXED_ASSET_DEPR_YOY': None, 'IA_LPE_AMORTIZE_YOY': None, 'LONGASSET_AMORTIZE_YOY': None, 'RECEIVE_WRITEOFF_YOY': None, 'EXCHANGE_LOSS_YOY': None, 'BOND_INTEREST_EXPENSE_YOY': None, 'LOAN_REDUCE_YOY': None, 'DEPOSIT_ADD_YOY': None, 'LEND_ADD_YOY': None, 'FINASSET_REDUCE_YOY': None, 'FINLIAB_ADD_YOY': None, 'FBOPERATE_NETCASH_OTHER_YOY': None, 'FBOPERATE_NETCASH_BALANCE_YOY': None, 'FBNETCASH_OPERATE_YOY': None, 'FBCCE_ADD_OTHER_YOY': None, 'FBCCE_ADD_BALANCE_YOY': None, 'FBCCE_ADD_YOY': None, 'CREDIT_IMPAIRMENT_INCOME_YOY': None, 'OTHERFINTOOL_ADD': None, 'UNDERWRITE_SECURITY': None, 'RECEIVE_AGENT_TRADE': None, 'RECEIVE_BUY_RESALE': None, 'RECEIVE_AGENT_UNDERWRITE': None, 'TRADE_SETTLE_ADD': None, 'DIRECT_INVEST_ADD': None, 'PAY_BUY_RESALE': None, 'DISPOSAL_TFA_REDUCE': None, 'OTHERFINTOOL_REDUCE': None, 'TRADE_SETTLE_REDUCE': None, 'DIRECT_INVEST_REDUCE': None, 'REPO_BUSINESS_REDUCE': None, 'PAY_AGENT_TRADE': None, 'DISPOSAL_AFA_ADD': None, 'DISPOSAL_AFA_REDUCE': None, 'AFA_REDUCE': None, 'OTHERFINTOOL_ADD_YOY': None, 'UNDERWRITE_SECURITY_YOY': None, 'RECEIVE_AGENT_TRADE_YOY': None, 'RECEIVE_BUY_RESALE_YOY': None, 'RECEIVE_AGENT_UNDERWRITE_YOY': None, 'TRADE_SETTLE_ADD_YOY': None, 'DIRECT_INVEST_ADD_YOY': None, 'PAY_BUY_RESALE_YOY': None, 'DISPOSAL_TFA_REDUCE_YOY': None, 'OTHERFINTOOL_REDUCE_YOY': None, 'TRADE_SETTLE_REDUCE_YOY': None, 'DIRECT_INVEST_REDUCE_YOY': None, 'REPO_BUSINESS_REDUCE_YOY': None, 'PAY_AGENT_TRADE_YOY': None, 'DISPOSAL_AFA_ADD_YOY': None, 'DISPOSAL_AFA_REDUCE_YOY': None, 'AFA_REDUCE_YOY': None, 'RECEIVE_TRADE_FINASSET': None, 'BANKSECURITY_LEND_ADD': None, 'PBC_INTERBANK_REDUCE': None, 'BANKSECURITY_REPO_ADD': None, 'BANKSECURITY_RESALE_REDUCE': None, 'PAY_REINSURE': None, 'BANKSECURITY_LEND_REDUCE': None, 'BANKSECURITY_RESALE_ADD': None, 'BANKSECURITY_REPO_REDUCE': None, 'INSURED_INVEST_REDUCE': None, 'PAY_TRADE_FINASSET': None, 'INSURED_PLA': None, 'PURCHASE_SUBSIDIARY_OTHER': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW': None, 'RECEIVE_SELL_REPO': None, 'PAY_SELL_REPO': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'FB_OPERATE_NETCASH_OTHER': None, 'FB_OPERATE_NETCASH_BALANCE': None, 'FB_NETCASH_OPERATE': None, 'FB_CCE_ADD_OTHER': None, 'FB_CCE_ADD_BALANCE': None, 'FB_CCE_ADD': None, 'RECEIVE_TRADE_FINASSET_YOY': None, 'BANKSECURITY_LEND_ADD_YOY': None, 'PBC_INTERBANK_REDUCE_YOY': None, 'BANKSECURITY_REPO_ADD_YOY': None, 'BANKSECURITY_RESALE_REDUCE_YOY': None, 'PAY_REINSURE_YOY': None, 'BANKSECURITY_LEND_REDUCE_YOY': None, 'BANKSECURITY_RESALE_ADD_YOY': None, 'BANKSECURITY_REPO_REDUCE_YOY': None, 'INSURED_INVEST_REDUCE_YOY': None, 'PAY_TRADE_FINASSET_YOY': None, 'INSURED_PLA_YOY': None, 'PURCHASE_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_YOY': None, 'RECEIVE_SELL_REPO_YOY': None, 'PAY_SELL_REPO_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'FB_OPERATE_NETCASH_OTHER_YOY': None, 'FB_OPERATE_NETCASH_BALANCE_YOY': None, 'FB_NETCASH_OPERATE_YOY': None, 'FB_CCE_ADD_OTHER_YOY': None, 'FB_CCE_ADD_BALANCE_YOY': None, 'FB_CCE_ADD_YOY': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-06-30', 'REPORT_TYPE': '中报', 'REPORT_DATE_NAME': '2026中报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-08-15', 'UPDATE_DATE': '2026-08-15', 'CURRENCY': 'CNY', 'SALES_SERVICES': 98421697395.39, 'DEPOSIT_INTERBANK_ADD': 7383004563.78, 'LOAN_PBC_ADD': None, 'OFI_BF_ADD': None, 'RECEIVE_ORIGIC_PREMIUM': None, 'RECEIVE_REINSURE_NET': None, 'INSURED_INVEST_ADD': None, 'DISPOSAL_TFA_ADD': None, 'RECEIVE_INTEREST_COMMISSION': 1443093695.48, 'BORROW_FUND_ADD': None, 'LOAN_ADVANCE_REDUCE': None, 'REPO_BUSINESS_ADD': None, 'RECEIVE_TAX_REFUND': None, 'RECEIVE_OTHER_OPERATE': 1997932646.37, 'OPERATE_INFLOW_OTHER': None, 'OPERATE_INFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_INFLOW': 109245728301.02, 'BUY_SERVICES': 6118893646.05, 'LOAN_ADVANCE_ADD': -1170424843.2, 'PBC_INTERBANK_ADD': -21895452284.18, 'PAY_ORIGIC_COMPENSATE': None, 'PAY_INTEREST_COMMISSION': 71842422.65, 'PAY_POLICY_BONUS': None, 'PAY_STAFF_CASH': 10296088177.23, 'PAY_ALL_TAX': 42263192495.42, 'PAY_OTHER_OPERATE': 3770838567.99, 'OPERATE_OUTFLOW_OTHER': -900000000.0, 'OPERATE_OUTFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_OUTFLOW': 38554978181.96, 'OPERATE_NETCASH_OTHER': None, 'OPERATE_NETCASH_BALANCE': 0.0, 'NETCASH_OPERATE': 70690750119.06, 'WITHDRAW_INVEST': 40086116152.45, 'RECEIVE_INVEST_INCOME': 129305876.11, 'DISPOSAL_LONG_ASSET': 41413.35, 'DISPOSAL_SUBSIDIARY_OTHER': None, 'REDUCE_PLEDGE_TIMEDEPOSITS': None, 'RECEIVE_OTHER_INVEST': 12112464.1, 'INVEST_INFLOW_OTHER': None, 'INVEST_INFLOW_BALANCE': 0.0, 'TOTAL_INVEST_INFLOW': 40227575906.01, 'CONSTRUCT_LONG_ASSET': 832142752.28, 'INVEST_PAY_CASH': 13750000000.0, 'PLEDGE_LOAN_ADD': None, 'OBTAIN_SUBSIDIARY_OTHER': None, 'ADD_PLEDGE_TIMEDEPOSITS': None, 'PAY_OTHER_INVEST': 4889633.13, 'INVEST_OUTFLOW_OTHER': None, 'INVEST_OUTFLOW_BALANCE': 0.0, 'TOTAL_INVEST_OUTFLOW': 14587032385.41, 'INVEST_NETCASH_OTHER': None, 'INVEST_NETCASH_BALANCE': 0.0, 'NETCASH_INVEST': 25640543520.6, 'ACCEPT_INVEST_CASH': None, 'SUBSIDIARY_ACCEPT_INVEST': None, 'RECEIVE_LOAN_CASH': None, 'ISSUE_BOND': None, 'RECEIVE_OTHER_FINANCE': None, 'FINANCE_INFLOW_OTHER': None, 'FINANCE_INFLOW_BALANCE': None, 'TOTAL_FINANCE_INFLOW': None, 'PAY_DEBT_CASH': None, 'ASSIGN_DIVIDEND_PORFIT': 35044145842.75, 'SUBSIDIARY_PAY_DIVIDEND': 11571537.55, 'BUY_SUBSIDIARY_EQUITY': None, 'PAY_OTHER_FINANCE': 2900151959.37, 'SUBSIDIARY_REDUCE_CASH': None, 'FINANCE_OUTFLOW_OTHER': None, 'FINANCE_OUTFLOW_BALANCE': 0.0, 'TOTAL_FINANCE_OUTFLOW': 37944297802.12, 'FINANCE_NETCASH_OTHER': None, 'FINANCE_NETCASH_BALANCE': 0.0, 'NETCASH_FINANCE': -37944297802.12, 'RATE_CHANGE_EFFECT': -1509802.64, 'CCE_ADD_OTHER': None, 'CCE_ADD_BALANCE': 0.0, 'CCE_ADD': 58385486034.9, 'BEGIN_CCE': 126425609447.72, 'END_CCE_OTHER': None, 'END_CCE_BALANCE': 0.0, 'END_CCE': 184811095482.62, 'NETPROFIT': 46033330566.78, 'ASSET_IMPAIRMENT': None, 'FA_IR_DEPR': 1019596188.09, 'OILGAS_BIOLOGY_DEPR': 1019596188.09, 'IR_DEPR': None, 'IA_AMORTIZE': 153074255.31, 'LPE_AMORTIZE': 8786972.11, 'DEFER_INCOME_AMORTIZE': None, 'PREPAID_EXPENSE_REDUCE': None, 'ACCRUED_EXPENSE_ADD': None, 'DISPOSAL_LONGASSET_LOSS': -139731.04, 'FA_SCRAP_LOSS': 2003901.73, 'FAIRVALUE_CHANGE_LOSS': -22082651.62, 'FINANCE_EXPENSE': 21034591.16, 'INVEST_LOSS': -1013870.58, 'DEFER_TAX': 161020463.59, 'DT_ASSET_REDUCE': 165578976.91, 'DT_LIAB_ADD': -4558513.32, 'PREDICT_LIAB_ADD': None, 'INVENTORY_REDUCE': 110213424.88, 'OPERATE_RECE_REDUCE': 26126578660.96, 'OPERATE_PAYABLE_ADD': -2915112091.11, 'OTHER': None, 'OPERATE_NETCASH_OTHERNOTE': None, 'OPERATE_NETCASH_BALANCENOTE': 0.0, 'NETCASH_OPERATENOTE': 70690750119.06, 'DEBT_TRANSFER_CAPITAL': None, 'CONVERT_BOND_1YEAR': None, 'FINLEASE_OBTAIN_FA': None, 'UNINVOLVE_INVESTFIN_OTHER': None, 'END_CASH': 184811095482.62, 'BEGIN_CASH': 117952629447.72, 'END_CASH_EQUIVALENTS': None, 'BEGIN_CASH_EQUIVALENTS': 8472980000.0, 'CCE_ADD_OTHERNOTE': None, 'CCE_ADD_BALANCENOTE': None, 'CCE_ADDNOTE': 58385486034.9, 'SALES_SERVICES_YOY': 3.5074152514, 'DEPOSIT_INTERBANK_ADD_YOY': 393.3659447312, 'LOAN_PBC_ADD_YOY': None, 'OFI_BF_ADD_YOY': None, 'RECEIVE_ORIGIC_PREMIUM_YOY': None, 'RECEIVE_REINSURE_NET_YOY': None, 'INSURED_INVEST_ADD_YOY': None, 'DISPOSAL_TFA_ADD_YOY': None, 'RECEIVE_INTEREST_COMMISSION_YOY': -2.0565675659, 'BORROW_FUND_ADD_YOY': None, 'LOAN_ADVANCE_REDUCE_YOY': None, 'REPO_BUSINESS_ADD_YOY': None, 'RECEIVE_TAX_REFUND_YOY': None, 'RECEIVE_OTHER_OPERATE_YOY': -49.536626123, 'OPERATE_INFLOW_OTHER_YOY': None, 'OPERATE_INFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_INFLOW_YOY': 11.4723549542, 'BUY_SERVICES_YOY': 0.7052338022, 'LOAN_ADVANCE_ADD_YOY': -359.4688736585, 'PBC_INTERBANK_ADD_YOY': -186.1659706828, 'PAY_ORIGIC_COMPENSATE_YOY': None, 'PAY_INTEREST_COMMISSION_YOY': 63.8353128659, 'PAY_POLICY_BONUS_YOY': None, 'PAY_STAFF_CASH_YOY': 3.3143680807, 'PAY_ALL_TAX_YOY': 1.4238171654, 'PAY_OTHER_OPERATE_YOY': -7.3924237127, 'OPERATE_OUTFLOW_OTHER_YOY': 57.1428571429, 'OPERATE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_OUTFLOW_YOY': -54.5789320691, 'OPERATE_NETCASH_OTHER_YOY': None, 'OPERATE_NETCASH_BALANCE_YOY': None, 'NETCASH_OPERATE_YOY': 438.8400126369, 'WITHDRAW_INVEST_YOY': 2880.0790516684, 'RECEIVE_INVEST_INCOME_YOY': 244.5680117817, 'DISPOSAL_LONG_ASSET_YOY': -12.5876480149, 'DISPOSAL_SUBSIDIARY_OTHER_YOY': None, 'REDUCE_PLEDGE_TIMEDEPOSITS_YOY': None, 'RECEIVE_OTHER_INVEST_YOY': 417.0471847838, 'INVEST_INFLOW_OTHER_YOY': None, 'INVEST_INFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_INFLOW_YOY': 2804.4070718562, 'CONSTRUCT_LONG_ASSET_YOY': -47.8605928996, 'INVEST_PAY_CASH_YOY': 13650.0, 'PLEDGE_LOAN_ADD_YOY': None, 'OBTAIN_SUBSIDIARY_OTHER_YOY': None, 'ADD_PLEDGE_TIMEDEPOSITS_YOY': None, 'PAY_OTHER_INVEST_YOY': 43.4706409698, 'INVEST_OUTFLOW_OTHER_YOY': None, 'INVEST_OUTFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_OUTFLOW_YOY': 758.3617023044, 'INVEST_NETCASH_OTHER_YOY': None, 'INVEST_NETCASH_BALANCE_YOY': None, 'NETCASH_INVEST_YOY': 8256.6613378942, 'ACCEPT_INVEST_CASH_YOY': None, 'SUBSIDIARY_ACCEPT_INVEST_YOY': None, 'RECEIVE_LOAN_CASH_YOY': None, 'ISSUE_BOND_YOY': None, 'RECEIVE_OTHER_FINANCE_YOY': None, 'FINANCE_INFLOW_OTHER_YOY': None, 'FINANCE_INFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_INFLOW_YOY': None, 'PAY_DEBT_CASH_YOY': None, 'ASSIGN_DIVIDEND_PORFIT_YOY': 1.0757761981, 'SUBSIDIARY_PAY_DIVIDEND_YOY': None, 'BUY_SUBSIDIARY_EQUITY_YOY': None, 'PAY_OTHER_FINANCE_YOY': -44.4591095325, 'SUBSIDIARY_REDUCE_CASH_YOY': None, 'FINANCE_OUTFLOW_OTHER_YOY': None, 'FINANCE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_OUTFLOW_YOY': -4.8843780427, 'FINANCE_NETCASH_OTHER_YOY': None, 'FINANCE_NETCASH_BALANCE_YOY': None, 'NETCASH_FINANCE_YOY': 4.8843780427, 'RATE_CHANGE_EFFECT_YOY': -146.0732284501, 'CCE_ADD_OTHER_YOY': None, 'CCE_ADD_BALANCE_YOY': None, 'CCE_ADD_YOY': 315.5652937885, 'BEGIN_CCE_YOY': -25.6189074209, 'END_CCE_OTHER_YOY': None, 'END_CCE_BALANCE_YOY': None, 'END_CCE_YOY': 29.3423072796, 'NETPROFIT_YOY': -2.0289810922, 'ASSET_IMPAIRMENT_YOY': None, 'FA_IR_DEPR_YOY': 8.3865334829, 'OILGAS_BIOLOGY_DEPR_YOY': 8.3865334829, 'IR_DEPR_YOY': None, 'IA_AMORTIZE_YOY': 9.5982316536, 'LPE_AMORTIZE_YOY': -16.7939199451, 'DEFER_INCOME_AMORTIZE_YOY': None, 'PREPAID_EXPENSE_REDUCE_YOY': None, 'ACCRUED_EXPENSE_ADD_YOY': None, 'DISPOSAL_LONGASSET_LOSS_YOY': 72.7048069206, 'FA_SCRAP_LOSS_YOY': 17.2159803212, 'FAIRVALUE_CHANGE_LOSS_YOY': -1156.1211628208, 'FINANCE_EXPENSE_YOY': 381.3825586787, 'INVEST_LOSS_YOY': -1613.6245300664, 'DEFER_TAX_YOY': 194.2409761625, 'DT_ASSET_REDUCE_YOY': 223.8924793236, 'DT_LIAB_ADD_YOY': 87.7502236743, 'PREDICT_LIAB_ADD_YOY': None, 'INVENTORY_REDUCE_YOY': 117.537431093, 'OPERATE_RECE_REDUCE_YOY': 226.3426180835, 'OPERATE_PAYABLE_ADD_YOY': 78.4155105271, 'OTHER_YOY': None, 'OPERATE_NETCASH_OTHERNOTE_YOY': None, 'OPERATE_NETCASH_BALANCENOTE_YOY': None, 'NETCASH_OPERATENOTE_YOY': 438.8400126369, 'DEBT_TRANSFER_CAPITAL_YOY': None, 'CONVERT_BOND_1YEAR_YOY': None, 'FINLEASE_OBTAIN_FA_YOY': None, 'UNINVOLVE_INVESTFIN_OTHER_YOY': None, 'END_CASH_YOY': 37.5089782501, 'BEGIN_CASH_YOY': -28.2080939047, 'END_CASH_EQUIVALENTS_YOY': None, 'BEGIN_CASH_EQUIVALENTS_YOY': 49.3788940329, 'CCE_ADD_OTHERNOTE_YOY': None, 'CCE_ADD_BALANCENOTE_YOY': None, 'CCE_ADDNOTE_YOY': 315.5652937885, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'MINORITY_INTEREST': None, 'MINORITY_INTEREST_YOY': None, 'USERIGHT_ASSET_AMORTIZE': 25933200.71, 'USERIGHT_ASSET_AMORTIZE_YOY': -0.4595596445, 'DEPOSIT_IOFI_OTHER': None, 'CUSTOMER_DEPOSIT_ADD': None, 'IOFI_ADD': None, 'PBC_IOFI_REDUCE': None, 'DEPOSIT_PBC_REDUCE': None, 'DEPOSIT_IOFI_REDUCE': None, 'BORROW_REPO_ADD': None, 'SELL_REPO_ADD': None, 'LEND_RESALE_REDUCE': None, 'LEND_FUND_REDUCE': None, 'BUY_RESALE_REDUCE': None, 'NET_CD': None, 'TRADE_FINLIAB_ADD': None, 'TRADE_FINASSET_REDUCE': None, 'RECEIVE_INTEREST': None, 'RECEIVE_COMMISSION': None, 'DISPOSAL_MORTGAGE_ASSET': None, 'WITHDRAW_WRITEOFF_LOAN': None, 'LOAN_PBC_REDUCE': None, 'PBC_IOFI_ADD': None, 'DEPOSIT_PBC_ADD': None, 'DEPOSIT_IOFI_ADD': None, 'INTERBANK_OTHER_REDUCE': None, 'ISSUED_CD_REDUCE': None, 'LEND_RESALE_ADD': None, 'LEND_FUND_ADD': None, 'BUY_RESALE_ADD': None, 'BORROW_REPO_REDUCE': None, 'BORROW_FUND_REDUCE': None, 'SELL_REPO_REDUCE': None, 'TRADE_FINASSET_ADD': None, 'TRADE_FINLIAB_REDUCE': None, 'PAY_INTEREST': None, 'PAY_COMMISSION': None, 'BUY_FIN_LEASE': None, 'ACCOUNTS_RECE_ADD': None, 'RECEIVE_DIVIDEND_PROFIT': None, 'DISPOSAL_SUBSIDIARY_JOINT': None, 'ISSUE_SUBBOND': None, 'ISSUE_OTHER_BOND': None, 'ISSUE_CD': None, 'RECEIVE_ADD_EQUITY': None, 'PAY_BOND_INTEREST': None, 'ISSUE_SHARES_EXPENSE': None, 'PROVISION_INVEST_IMPAIRMENT': None, 'TRANSFER_INVEST_IMPAIRMENT': None, 'PROVISION_LOAN_IMPAIRMENT': None, 'OTHER_ASSET_IMPAIRMENT': None, 'PROVISION_PREDICT_LIAB': None, 'FIXED_ASSET_DEPR': None, 'IA_LPE_AMORTIZE': None, 'LONGASSET_AMORTIZE': None, 'RECEIVE_WRITEOFF': None, 'EXCHANGE_LOSS': None, 'BOND_INTEREST_EXPENSE': None, 'LOAN_REDUCE': None, 'DEPOSIT_ADD': None, 'LEND_ADD': None, 'FINASSET_REDUCE': None, 'FINLIAB_ADD': None, 'FBOPERATE_NETCASH_OTHER': None, 'FBOPERATE_NETCASH_BALANCE': None, 'FBNETCASH_OPERATE': None, 'FBCCE_ADD_OTHER': None, 'FBCCE_ADD_BALANCE': None, 'FBCCE_ADD': None, 'CREDIT_IMPAIRMENT_INCOME': None, 'DEPOSIT_IOFI_OTHER_YOY': None, 'CUSTOMER_DEPOSIT_ADD_YOY': None, 'IOFI_ADD_YOY': None, 'PBC_IOFI_REDUCE_YOY': None, 'DEPOSIT_PBC_REDUCE_YOY': None, 'DEPOSIT_IOFI_REDUCE_YOY': None, 'BORROW_REPO_ADD_YOY': None, 'SELL_REPO_ADD_YOY': None, 'LEND_RESALE_REDUCE_YOY': None, 'LEND_FUND_REDUCE_YOY': None, 'BUY_RESALE_REDUCE_YOY': None, 'NET_CD_YOY': None, 'TRADE_FINLIAB_ADD_YOY': None, 'TRADE_FINASSET_REDUCE_YOY': None, 'RECEIVE_INTEREST_YOY': None, 'RECEIVE_COMMISSION_YOY': None, 'DISPOSAL_MORTGAGE_ASSET_YOY': None, 'WITHDRAW_WRITEOFF_LOAN_YOY': None, 'LOAN_PBC_REDUCE_YOY': None, 'PBC_IOFI_ADD_YOY': None, 'DEPOSIT_PBC_ADD_YOY': None, 'DEPOSIT_IOFI_ADD_YOY': None, 'INTERBANK_OTHER_REDUCE_YOY': None, 'ISSUED_CD_REDUCE_YOY': None, 'LEND_RESALE_ADD_YOY': None, 'LEND_FUND_ADD_YOY': None, 'BUY_RESALE_ADD_YOY': None, 'BORROW_REPO_REDUCE_YOY': None, 'BORROW_FUND_REDUCE_YOY': None, 'SELL_REPO_REDUCE_YOY': None, 'TRADE_FINASSET_ADD_YOY': None, 'TRADE_FINLIAB_REDUCE_YOY': None, 'PAY_INTEREST_YOY': None, 'PAY_COMMISSION_YOY': None, 'BUY_FIN_LEASE_YOY': None, 'ACCOUNTS_RECE_ADD_YOY': None, 'RECEIVE_DIVIDEND_PROFIT_YOY': None, 'DISPOSAL_SUBSIDIARY_JOINT_YOY': None, 'ISSUE_SUBBOND_YOY': None, 'ISSUE_OTHER_BOND_YOY': None, 'ISSUE_CD_YOY': None, 'RECEIVE_ADD_EQUITY_YOY': None, 'PAY_BOND_INTEREST_YOY': None, 'ISSUE_SHARES_EXPENSE_YOY': None, 'PROVISION_INVEST_IMPAIRMENT_YOY': None, 'TRANSFER_INVEST_IMPAIRMENT_YOY': None, 'PROVISION_LOAN_IMPAIRMENT_YOY': None, 'OTHER_ASSET_IMPAIRMENT_YOY': None, 'PROVISION_PREDICT_LIAB_YOY': None, 'FIXED_ASSET_DEPR_YOY': None, 'IA_LPE_AMORTIZE_YOY': None, 'LONGASSET_AMORTIZE_YOY': None, 'RECEIVE_WRITEOFF_YOY': None, 'EXCHANGE_LOSS_YOY': None, 'BOND_INTEREST_EXPENSE_YOY': None, 'LOAN_REDUCE_YOY': None, 'DEPOSIT_ADD_YOY': None, 'LEND_ADD_YOY': None, 'FINASSET_REDUCE_YOY': None, 'FINLIAB_ADD_YOY': None, 'FBOPERATE_NETCASH_OTHER_YOY': None, 'FBOPERATE_NETCASH_BALANCE_YOY': None, 'FBNETCASH_OPERATE_YOY': None, 'FBCCE_ADD_OTHER_YOY': None, 'FBCCE_ADD_BALANCE_YOY': None, 'FBCCE_ADD_YOY': None, 'CREDIT_IMPAIRMENT_INCOME_YOY': None, 'OTHERFINTOOL_ADD': None, 'UNDERWRITE_SECURITY': None, 'RECEIVE_AGENT_TRADE': None, 'RECEIVE_BUY_RESALE': None, 'RECEIVE_AGENT_UNDERWRITE': None, 'TRADE_SETTLE_ADD': None, 'DIRECT_INVEST_ADD': None, 'PAY_BUY_RESALE': None, 'DISPOSAL_TFA_REDUCE': None, 'OTHERFINTOOL_REDUCE': None, 'TRADE_SETTLE_REDUCE': None, 'DIRECT_INVEST_REDUCE': None, 'REPO_BUSINESS_REDUCE': None, 'PAY_AGENT_TRADE': None, 'DISPOSAL_AFA_ADD': None, 'DISPOSAL_AFA_REDUCE': None, 'AFA_REDUCE': None, 'OTHERFINTOOL_ADD_YOY': None, 'UNDERWRITE_SECURITY_YOY': None, 'RECEIVE_AGENT_TRADE_YOY': None, 'RECEIVE_BUY_RESALE_YOY': None, 'RECEIVE_AGENT_UNDERWRITE_YOY': None, 'TRADE_SETTLE_ADD_YOY': None, 'DIRECT_INVEST_ADD_YOY': None, 'PAY_BUY_RESALE_YOY': None, 'DISPOSAL_TFA_REDUCE_YOY': None, 'OTHERFINTOOL_REDUCE_YOY': None, 'TRADE_SETTLE_REDUCE_YOY': None, 'DIRECT_INVEST_REDUCE_YOY': None, 'REPO_BUSINESS_REDUCE_YOY': None, 'PAY_AGENT_TRADE_YOY': None, 'DISPOSAL_AFA_ADD_YOY': None, 'DISPOSAL_AFA_REDUCE_YOY': None, 'AFA_REDUCE_YOY': None, 'RECEIVE_TRADE_FINASSET': None, 'BANKSECURITY_LEND_ADD': None, 'PBC_INTERBANK_REDUCE': None, 'BANKSECURITY_REPO_ADD': None, 'BANKSECURITY_RESALE_REDUCE': None, 'PAY_REINSURE': None, 'BANKSECURITY_LEND_REDUCE': None, 'BANKSECURITY_RESALE_ADD': None, 'BANKSECURITY_REPO_REDUCE': None, 'INSURED_INVEST_REDUCE': None, 'PAY_TRADE_FINASSET': None, 'INSURED_PLA': None, 'PURCHASE_SUBSIDIARY_OTHER': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW': None, 'RECEIVE_SELL_REPO': None, 'PAY_SELL_REPO': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'FB_OPERATE_NETCASH_OTHER': None, 'FB_OPERATE_NETCASH_BALANCE': None, 'FB_NETCASH_OPERATE': None, 'FB_CCE_ADD_OTHER': None, 'FB_CCE_ADD_BALANCE': None, 'FB_CCE_ADD': None, 'RECEIVE_TRADE_FINASSET_YOY': None, 'BANKSECURITY_LEND_ADD_YOY': None, 'PBC_INTERBANK_REDUCE_YOY': None, 'BANKSECURITY_REPO_ADD_YOY': None, 'BANKSECURITY_RESALE_REDUCE_YOY': None, 'PAY_REINSURE_YOY': None, 'BANKSECURITY_LEND_REDUCE_YOY': None, 'BANKSECURITY_RESALE_ADD_YOY': None, 'BANKSECURITY_REPO_REDUCE_YOY': None, 'INSURED_INVEST_REDUCE_YOY': None, 'PAY_TRADE_FINASSET_YOY': None, 'INSURED_PLA_YOY': None, 'PURCHASE_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_YOY': None, 'RECEIVE_SELL_REPO_YOY': None, 'PAY_SELL_REPO_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'FB_OPERATE_NETCASH_OTHER_YOY': None, 'FB_OPERATE_NETCASH_BALANCE_YOY': None, 'FB_NETCASH_OPERATE_YOY': None, 'FB_CCE_ADD_OTHER_YOY': None, 'FB_CCE_ADD_BALANCE_YOY': None, 'FB_CCE_ADD_YOY': None}

完整现金流量表（yearly）
total: 6
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2025-12-31', 'REPORT_TYPE': '年报', 'REPORT_DATE_NAME': '2025年报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-04-17', 'UPDATE_DATE': '2026-04-17', 'CURRENCY': 'CNY', 'SALES_SERVICES': 183990403487.8, 'DEPOSIT_INTERBANK_ADD': -5099271966.87, 'LOAN_PBC_ADD': None, 'OFI_BF_ADD': None, 'RECEIVE_ORIGIC_PREMIUM': None, 'RECEIVE_REINSURE_NET': None, 'INSURED_INVEST_ADD': None, 'DISPOSAL_TFA_ADD': None, 'RECEIVE_INTEREST_COMMISSION': 2525372050.12, 'BORROW_FUND_ADD': None, 'LOAN_ADVANCE_REDUCE': None, 'REPO_BUSINESS_ADD': None, 'RECEIVE_TAX_REFUND': None, 'RECEIVE_OTHER_OPERATE': 4712295194.89, 'OPERATE_INFLOW_OTHER': None, 'OPERATE_INFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_INFLOW': 186128798765.94, 'BUY_SERVICES': 11450143940.22, 'LOAN_ADVANCE_ADD': -848113545.25, 'PBC_INTERBANK_ADD': 12847265866.72, 'PAY_ORIGIC_COMPENSATE': None, 'PAY_INTEREST_COMMISSION': 141082631.31, 'PAY_POLICY_BONUS': None, 'PAY_STAFF_CASH': 15473458699.7, 'PAY_ALL_TAX': 77430597986.28, 'PAY_OTHER_OPERATE': 9012158197.61, 'OPERATE_OUTFLOW_OTHER': -900000000.0, 'OPERATE_OUTFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_OUTFLOW': 124606593776.59, 'OPERATE_NETCASH_OTHER': None, 'OPERATE_NETCASH_BALANCE': 0.0, 'NETCASH_OPERATE': 61522204989.35, 'WITHDRAW_INVEST': 33455136000.0, 'RECEIVE_INVEST_INCOME': 111683655.9, 'DISPOSAL_LONG_ASSET': 155949.5, 'DISPOSAL_SUBSIDIARY_OTHER': None, 'REDUCE_PLEDGE_TIMEDEPOSITS': None, 'RECEIVE_OTHER_INVEST': 24750303.39, 'INVEST_INFLOW_OTHER': None, 'INVEST_INFLOW_BALANCE': 0.0, 'TOTAL_INVEST_INFLOW': 33591725908.79, 'CONSTRUCT_LONG_ASSET': 3127594916.41, 'INVEST_PAY_CASH': 62097000000.0, 'PLEDGE_LOAN_ADD': None, 'OBTAIN_SUBSIDIARY_OTHER': None, 'ADD_PLEDGE_TIMEDEPOSITS': None, 'PAY_OTHER_INVEST': 9029941.27, 'INVEST_OUTFLOW_OTHER': None, 'INVEST_OUTFLOW_BALANCE': 0.0, 'TOTAL_INVEST_OUTFLOW': 65233624857.68, 'INVEST_NETCASH_OTHER': None, 'INVEST_NETCASH_BALANCE': 0.0, 'NETCASH_INVEST': -31641898948.89, 'ACCEPT_INVEST_CASH': None, 'SUBSIDIARY_ACCEPT_INVEST': None, 'RECEIVE_LOAN_CASH': None, 'ISSUE_BOND': None, 'RECEIVE_OTHER_FINANCE': None, 'FINANCE_INFLOW_OTHER': None, 'FINANCE_INFLOW_BALANCE': None, 'TOTAL_FINANCE_INFLOW': None, 'PAY_DEBT_CASH': None, 'ASSIGN_DIVIDEND_PORFIT': 67241733345.45, 'SUBSIDIARY_PAY_DIVIDEND': 2569934067.5, 'BUY_SUBSIDIARY_EQUITY': None, 'PAY_OTHER_FINANCE': 6185347863.42, 'SUBSIDIARY_REDUCE_CASH': None, 'FINANCE_OUTFLOW_OTHER': None, 'FINANCE_OUTFLOW_BALANCE': 0.0, 'TOTAL_FINANCE_OUTFLOW': 73427081208.87, 'FINANCE_NETCASH_OTHER': None, 'FINANCE_NETCASH_BALANCE': 0.0, 'NETCASH_FINANCE': -73427081208.87, 'RATE_CHANGE_EFFECT': 2295358.3, 'CCE_ADD_OTHER': None, 'CCE_ADD_BALANCE': 0.0, 'CCE_ADD': -43544479810.11, 'BEGIN_CCE': 169970089257.83, 'END_CCE_OTHER': None, 'END_CCE_BALANCE': 0.0, 'END_CCE': 126425609447.72, 'NETPROFIT': 85310324833.67, 'ASSET_IMPAIRMENT': None, 'FA_IR_DEPR': 1893338311.91, 'OILGAS_BIOLOGY_DEPR': 1893338311.91, 'IR_DEPR': None, 'IA_AMORTIZE': 289613682.99, 'LPE_AMORTIZE': 20637734.49, 'DEFER_INCOME_AMORTIZE': None, 'PREPAID_EXPENSE_REDUCE': None, 'ACCRUED_EXPENSE_ADD': None, 'DISPOSAL_LONGASSET_LOSS': -3106625.19, 'FA_SCRAP_LOSS': 5491211.47, 'FAIRVALUE_CHANGE_LOSS': -76162597.66, 'FINANCE_EXPENSE': 28734948.29, 'INVEST_LOSS': -561176.14, 'DEFER_TAX': -1110221693.98, 'DT_ASSET_REDUCE': -1082462282.39, 'DT_LIAB_ADD': -27759411.59, 'PREDICT_LIAB_ADD': None, 'INVENTORY_REDUCE': -7084136638.71, 'OPERATE_RECE_REDUCE': -10983881858.27, 'OPERATE_PAYABLE_ADD': -6806428089.04, 'OTHER': None, 'OPERATE_NETCASH_OTHERNOTE': None, 'OPERATE_NETCASH_BALANCENOTE': 0.0, 'NETCASH_OPERATENOTE': 61522204989.35, 'DEBT_TRANSFER_CAPITAL': None, 'CONVERT_BOND_1YEAR': None, 'FINLEASE_OBTAIN_FA': None, 'UNINVOLVE_INVESTFIN_OTHER': None, 'END_CASH': 117952629447.72, 'BEGIN_CASH': 164297949257.83, 'END_CASH_EQUIVALENTS': 8472980000.0, 'BEGIN_CASH_EQUIVALENTS': 5672140000.0, 'CCE_ADD_OTHERNOTE': None, 'CCE_ADD_BALANCENOTE': None, 'CCE_ADDNOTE': -43544479810.11, 'SALES_SERVICES_YOY': 0.7365099785, 'DEPOSIT_INTERBANK_ADD_YOY': -146.1046753318, 'LOAN_PBC_ADD_YOY': None, 'OFI_BF_ADD_YOY': None, 'RECEIVE_ORIGIC_PREMIUM_YOY': None, 'RECEIVE_REINSURE_NET_YOY': None, 'INSURED_INVEST_ADD_YOY': None, 'DISPOSAL_TFA_ADD_YOY': None, 'RECEIVE_INTEREST_COMMISSION_YOY': -19.13188351, 'BORROW_FUND_ADD_YOY': None, 'LOAN_ADVANCE_REDUCE_YOY': None, 'REPO_BUSINESS_ADD_YOY': None, 'RECEIVE_TAX_REFUND_YOY': None, 'RECEIVE_OTHER_OPERATE_YOY': 44.6333296714, 'OPERATE_INFLOW_OTHER_YOY': None, 'OPERATE_INFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_INFLOW_YOY': -6.9757566994, 'BUY_SERVICES_YOY': 5.7762313702, 'LOAN_ADVANCE_ADD_YOY': -423.2424231739, 'PBC_INTERBANK_ADD_YOY': 380.1870795541, 'PAY_ORIGIC_COMPENSATE_YOY': None, 'PAY_INTEREST_COMMISSION_YOY': 45.3534780173, 'PAY_POLICY_BONUS_YOY': None, 'PAY_STAFF_CASH_YOY': 0.7876070777, 'PAY_ALL_TAX_YOY': 0.4866308852, 'PAY_OTHER_OPERATE_YOY': -0.0360999952, 'OPERATE_OUTFLOW_OTHER_YOY': -125.0, 'OPERATE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_OUTFLOW_YOY': 15.7810205094, 'OPERATE_NETCASH_OTHER_YOY': None, 'OPERATE_NETCASH_BALANCE_YOY': None, 'NETCASH_OPERATE_YOY': -33.4633913631, 'WITHDRAW_INVEST_YOY': 291.2881403509, 'RECEIVE_INVEST_INCOME_YOY': 20.8931096464, 'DISPOSAL_LONG_ASSET_YOY': -78.210470733, 'DISPOSAL_SUBSIDIARY_OTHER_YOY': None, 'REDUCE_PLEDGE_TIMEDEPOSITS_YOY': None, 'RECEIVE_OTHER_INVEST_YOY': 347.3590684469, 'INVEST_INFLOW_OTHER_YOY': None, 'INVEST_INFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_INFLOW_YOY': 288.4051505115, 'CONSTRUCT_LONG_ASSET_YOY': -33.1526522554, 'INVEST_PAY_CASH_YOY': 980.8621414706, 'PLEDGE_LOAN_ADD_YOY': None, 'OBTAIN_SUBSIDIARY_OTHER_YOY': None, 'ADD_PLEDGE_TIMEDEPOSITS_YOY': None, 'PAY_OTHER_INVEST_YOY': -9.5646962282, 'INVEST_OUTFLOW_OTHER_YOY': None, 'INVEST_OUTFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_OUTFLOW_YOY': 525.2124668608, 'INVEST_NETCASH_OTHER_YOY': None, 'INVEST_NETCASH_BALANCE_YOY': None, 'NETCASH_INVEST_YOY': -1672.4541967712, 'ACCEPT_INVEST_CASH_YOY': None, 'SUBSIDIARY_ACCEPT_INVEST_YOY': None, 'RECEIVE_LOAN_CASH_YOY': None, 'ISSUE_BOND_YOY': None, 'RECEIVE_OTHER_FINANCE_YOY': None, 'FINANCE_INFLOW_OTHER_YOY': None, 'FINANCE_INFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_INFLOW_YOY': None, 'PAY_DEBT_CASH_YOY': None, 'ASSIGN_DIVIDEND_PORFIT_YOY': -5.2279642418, 'SUBSIDIARY_PAY_DIVIDEND_YOY': 18.7503530249, 'BUY_SUBSIDIARY_EQUITY_YOY': None, 'PAY_OTHER_FINANCE_YOY': 5210.2786311101, 'SUBSIDIARY_REDUCE_CASH_YOY': None, 'FINANCE_OUTFLOW_OTHER_YOY': None, 'FINANCE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_OUTFLOW_YOY': 3.3201878619, 'FINANCE_NETCASH_OTHER_YOY': None, 'FINANCE_NETCASH_BALANCE_YOY': None, 'NETCASH_FINANCE_YOY': -3.3201878619, 'RATE_CHANGE_EFFECT_YOY': 311.9938576633, 'CCE_ADD_OTHER_YOY': None, 'CCE_ADD_BALANCE_YOY': None, 'CCE_ADD_YOY': -322.053550156, 'BEGIN_CCE_YOY': 13.0419497621, 'END_CCE_OTHER_YOY': None, 'END_CCE_BALANCE_YOY': None, 'END_CCE_YOY': -25.6189074209, 'NETPROFIT_YOY': -4.5048586156, 'ASSET_IMPAIRMENT_YOY': None, 'FA_IR_DEPR_YOY': 10.0032798741, 'OILGAS_BIOLOGY_DEPR_YOY': 10.0032798741, 'IR_DEPR_YOY': None, 'IA_AMORTIZE_YOY': 16.2313336303, 'LPE_AMORTIZE_YOY': 2.209756767, 'DEFER_INCOME_AMORTIZE_YOY': None, 'PREPAID_EXPENSE_REDUCE_YOY': None, 'ACCRUED_EXPENSE_ADD_YOY': None, 'DISPOSAL_LONGASSET_LOSS_YOY': -698.9221581833, 'FA_SCRAP_LOSS_YOY': -24.6471814252, 'FAIRVALUE_CHANGE_LOSS_YOY': -24.8961839529, 'FINANCE_EXPENSE_YOY': 98.5200273205, 'INVEST_LOSS_YOY': 93.8537215782, 'DEFER_TAX_YOY': -30.6612408429, 'DT_ASSET_REDUCE_YOY': -23.8345960789, 'DT_LIAB_ADD_YOY': -213.6530243464, 'PREDICT_LIAB_ADD_YOY': None, 'INVENTORY_REDUCE_YOY': 10.4192340415, 'OPERATE_RECE_REDUCE_YOY': -723.6345497494, 'OPERATE_PAYABLE_ADD_YOY': -184.3846005971, 'OTHER_YOY': None, 'OPERATE_NETCASH_OTHERNOTE_YOY': None, 'OPERATE_NETCASH_BALANCENOTE_YOY': None, 'NETCASH_OPERATENOTE_YOY': -33.4633913631, 'DEBT_TRANSFER_CAPITAL_YOY': None, 'CONVERT_BOND_1YEAR_YOY': None, 'FINLEASE_OBTAIN_FA_YOY': None, 'UNINVOLVE_INVESTFIN_OTHER_YOY': None, 'END_CASH_YOY': -28.2080939047, 'BEGIN_CASH_YOY': 11.4941222767, 'END_CASH_EQUIVALENTS_YOY': 49.3788940329, 'BEGIN_CASH_EQUIVALENTS_YOY': 89.0713333333, 'CCE_ADD_OTHERNOTE_YOY': None, 'CCE_ADD_BALANCENOTE_YOY': None, 'CCE_ADDNOTE_YOY': -322.053550156, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'MINORITY_INTEREST': None, 'MINORITY_INTEREST_YOY': None, 'USERIGHT_ASSET_AMORTIZE': 55797324.89, 'USERIGHT_ASSET_AMORTIZE_YOY': -40.9506367057, 'DEPOSIT_IOFI_OTHER': None, 'CUSTOMER_DEPOSIT_ADD': None, 'IOFI_ADD': None, 'PBC_IOFI_REDUCE': None, 'DEPOSIT_PBC_REDUCE': None, 'DEPOSIT_IOFI_REDUCE': None, 'BORROW_REPO_ADD': None, 'SELL_REPO_ADD': None, 'LEND_RESALE_REDUCE': None, 'LEND_FUND_REDUCE': None, 'BUY_RESALE_REDUCE': None, 'NET_CD': None, 'TRADE_FINLIAB_ADD': None, 'TRADE_FINASSET_REDUCE': None, 'RECEIVE_INTEREST': None, 'RECEIVE_COMMISSION': None, 'DISPOSAL_MORTGAGE_ASSET': None, 'WITHDRAW_WRITEOFF_LOAN': None, 'LOAN_PBC_REDUCE': None, 'PBC_IOFI_ADD': None, 'DEPOSIT_PBC_ADD': None, 'DEPOSIT_IOFI_ADD': None, 'INTERBANK_OTHER_REDUCE': None, 'ISSUED_CD_REDUCE': None, 'LEND_RESALE_ADD': None, 'LEND_FUND_ADD': None, 'BUY_RESALE_ADD': None, 'BORROW_REPO_REDUCE': None, 'BORROW_FUND_REDUCE': None, 'SELL_REPO_REDUCE': None, 'TRADE_FINASSET_ADD': None, 'TRADE_FINLIAB_REDUCE': None, 'PAY_INTEREST': None, 'PAY_COMMISSION': None, 'BUY_FIN_LEASE': None, 'ACCOUNTS_RECE_ADD': None, 'RECEIVE_DIVIDEND_PROFIT': None, 'DISPOSAL_SUBSIDIARY_JOINT': None, 'ISSUE_SUBBOND': None, 'ISSUE_OTHER_BOND': None, 'ISSUE_CD': None, 'RECEIVE_ADD_EQUITY': None, 'PAY_BOND_INTEREST': None, 'ISSUE_SHARES_EXPENSE': None, 'PROVISION_INVEST_IMPAIRMENT': None, 'TRANSFER_INVEST_IMPAIRMENT': None, 'PROVISION_LOAN_IMPAIRMENT': None, 'OTHER_ASSET_IMPAIRMENT': None, 'PROVISION_PREDICT_LIAB': None, 'FIXED_ASSET_DEPR': None, 'IA_LPE_AMORTIZE': None, 'LONGASSET_AMORTIZE': None, 'RECEIVE_WRITEOFF': None, 'EXCHANGE_LOSS': None, 'BOND_INTEREST_EXPENSE': None, 'LOAN_REDUCE': None, 'DEPOSIT_ADD': None, 'LEND_ADD': None, 'FINASSET_REDUCE': None, 'FINLIAB_ADD': None, 'FBOPERATE_NETCASH_OTHER': None, 'FBOPERATE_NETCASH_BALANCE': None, 'FBNETCASH_OPERATE': None, 'FBCCE_ADD_OTHER': None, 'FBCCE_ADD_BALANCE': None, 'FBCCE_ADD': None, 'CREDIT_IMPAIRMENT_INCOME': None, 'DEPOSIT_IOFI_OTHER_YOY': None, 'CUSTOMER_DEPOSIT_ADD_YOY': None, 'IOFI_ADD_YOY': None, 'PBC_IOFI_REDUCE_YOY': None, 'DEPOSIT_PBC_REDUCE_YOY': None, 'DEPOSIT_IOFI_REDUCE_YOY': None, 'BORROW_REPO_ADD_YOY': None, 'SELL_REPO_ADD_YOY': None, 'LEND_RESALE_REDUCE_YOY': None, 'LEND_FUND_REDUCE_YOY': None, 'BUY_RESALE_REDUCE_YOY': None, 'NET_CD_YOY': None, 'TRADE_FINLIAB_ADD_YOY': None, 'TRADE_FINASSET_REDUCE_YOY': None, 'RECEIVE_INTEREST_YOY': None, 'RECEIVE_COMMISSION_YOY': None, 'DISPOSAL_MORTGAGE_ASSET_YOY': None, 'WITHDRAW_WRITEOFF_LOAN_YOY': None, 'LOAN_PBC_REDUCE_YOY': None, 'PBC_IOFI_ADD_YOY': None, 'DEPOSIT_PBC_ADD_YOY': None, 'DEPOSIT_IOFI_ADD_YOY': None, 'INTERBANK_OTHER_REDUCE_YOY': None, 'ISSUED_CD_REDUCE_YOY': None, 'LEND_RESALE_ADD_YOY': None, 'LEND_FUND_ADD_YOY': None, 'BUY_RESALE_ADD_YOY': None, 'BORROW_REPO_REDUCE_YOY': None, 'BORROW_FUND_REDUCE_YOY': None, 'SELL_REPO_REDUCE_YOY': None, 'TRADE_FINASSET_ADD_YOY': None, 'TRADE_FINLIAB_REDUCE_YOY': None, 'PAY_INTEREST_YOY': None, 'PAY_COMMISSION_YOY': None, 'BUY_FIN_LEASE_YOY': None, 'ACCOUNTS_RECE_ADD_YOY': None, 'RECEIVE_DIVIDEND_PROFIT_YOY': None, 'DISPOSAL_SUBSIDIARY_JOINT_YOY': None, 'ISSUE_SUBBOND_YOY': None, 'ISSUE_OTHER_BOND_YOY': None, 'ISSUE_CD_YOY': None, 'RECEIVE_ADD_EQUITY_YOY': None, 'PAY_BOND_INTEREST_YOY': None, 'ISSUE_SHARES_EXPENSE_YOY': None, 'PROVISION_INVEST_IMPAIRMENT_YOY': None, 'TRANSFER_INVEST_IMPAIRMENT_YOY': None, 'PROVISION_LOAN_IMPAIRMENT_YOY': None, 'OTHER_ASSET_IMPAIRMENT_YOY': None, 'PROVISION_PREDICT_LIAB_YOY': None, 'FIXED_ASSET_DEPR_YOY': None, 'IA_LPE_AMORTIZE_YOY': None, 'LONGASSET_AMORTIZE_YOY': None, 'RECEIVE_WRITEOFF_YOY': None, 'EXCHANGE_LOSS_YOY': None, 'BOND_INTEREST_EXPENSE_YOY': None, 'LOAN_REDUCE_YOY': None, 'DEPOSIT_ADD_YOY': None, 'LEND_ADD_YOY': None, 'FINASSET_REDUCE_YOY': None, 'FINLIAB_ADD_YOY': None, 'FBOPERATE_NETCASH_OTHER_YOY': None, 'FBOPERATE_NETCASH_BALANCE_YOY': None, 'FBNETCASH_OPERATE_YOY': None, 'FBCCE_ADD_OTHER_YOY': None, 'FBCCE_ADD_BALANCE_YOY': None, 'FBCCE_ADD_YOY': None, 'CREDIT_IMPAIRMENT_INCOME_YOY': None, 'OTHERFINTOOL_ADD': None, 'UNDERWRITE_SECURITY': None, 'RECEIVE_AGENT_TRADE': None, 'RECEIVE_BUY_RESALE': None, 'RECEIVE_AGENT_UNDERWRITE': None, 'TRADE_SETTLE_ADD': None, 'DIRECT_INVEST_ADD': None, 'PAY_BUY_RESALE': None, 'DISPOSAL_TFA_REDUCE': None, 'OTHERFINTOOL_REDUCE': None, 'TRADE_SETTLE_REDUCE': None, 'DIRECT_INVEST_REDUCE': None, 'REPO_BUSINESS_REDUCE': None, 'PAY_AGENT_TRADE': None, 'DISPOSAL_AFA_ADD': None, 'DISPOSAL_AFA_REDUCE': None, 'AFA_REDUCE': None, 'OTHERFINTOOL_ADD_YOY': None, 'UNDERWRITE_SECURITY_YOY': None, 'RECEIVE_AGENT_TRADE_YOY': None, 'RECEIVE_BUY_RESALE_YOY': None, 'RECEIVE_AGENT_UNDERWRITE_YOY': None, 'TRADE_SETTLE_ADD_YOY': None, 'DIRECT_INVEST_ADD_YOY': None, 'PAY_BUY_RESALE_YOY': None, 'DISPOSAL_TFA_REDUCE_YOY': None, 'OTHERFINTOOL_REDUCE_YOY': None, 'TRADE_SETTLE_REDUCE_YOY': None, 'DIRECT_INVEST_REDUCE_YOY': None, 'REPO_BUSINESS_REDUCE_YOY': None, 'PAY_AGENT_TRADE_YOY': None, 'DISPOSAL_AFA_ADD_YOY': None, 'DISPOSAL_AFA_REDUCE_YOY': None, 'AFA_REDUCE_YOY': None, 'RECEIVE_TRADE_FINASSET': None, 'BANKSECURITY_LEND_ADD': None, 'PBC_INTERBANK_REDUCE': None, 'BANKSECURITY_REPO_ADD': None, 'BANKSECURITY_RESALE_REDUCE': None, 'PAY_REINSURE': None, 'BANKSECURITY_LEND_REDUCE': None, 'BANKSECURITY_RESALE_ADD': None, 'BANKSECURITY_REPO_REDUCE': None, 'INSURED_INVEST_REDUCE': None, 'PAY_TRADE_FINASSET': None, 'INSURED_PLA': None, 'PURCHASE_SUBSIDIARY_OTHER': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW': None, 'RECEIVE_SELL_REPO': None, 'PAY_SELL_REPO': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'FB_OPERATE_NETCASH_OTHER': None, 'FB_OPERATE_NETCASH_BALANCE': None, 'FB_NETCASH_OPERATE': None, 'FB_CCE_ADD_OTHER': None, 'FB_CCE_ADD_BALANCE': None, 'FB_CCE_ADD': None, 'RECEIVE_TRADE_FINASSET_YOY': None, 'BANKSECURITY_LEND_ADD_YOY': None, 'PBC_INTERBANK_REDUCE_YOY': None, 'BANKSECURITY_REPO_ADD_YOY': None, 'BANKSECURITY_RESALE_REDUCE_YOY': None, 'PAY_REINSURE_YOY': None, 'BANKSECURITY_LEND_REDUCE_YOY': None, 'BANKSECURITY_RESALE_ADD_YOY': None, 'BANKSECURITY_REPO_REDUCE_YOY': None, 'INSURED_INVEST_REDUCE_YOY': None, 'PAY_TRADE_FINASSET_YOY': None, 'INSURED_PLA_YOY': None, 'PURCHASE_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_YOY': None, 'RECEIVE_SELL_REPO_YOY': None, 'PAY_SELL_REPO_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'FB_OPERATE_NETCASH_OTHER_YOY': None, 'FB_OPERATE_NETCASH_BALANCE_YOY': None, 'FB_NETCASH_OPERATE_YOY': None, 'FB_CCE_ADD_OTHER_YOY': None, 'FB_CCE_ADD_BALANCE_YOY': None, 'FB_CCE_ADD_YOY': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2024-12-31', 'REPORT_TYPE': '年报', 'REPORT_DATE_NAME': '2024年报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2025-04-03', 'UPDATE_DATE': '2026-04-17', 'CURRENCY': 'CNY', 'SALES_SERVICES': 182645203339.89, 'DEPOSIT_INTERBANK_ADD': 11060205782.1, 'LOAN_PBC_ADD': None, 'OFI_BF_ADD': None, 'RECEIVE_ORIGIC_PREMIUM': None, 'RECEIVE_REINSURE_NET': None, 'INSURED_INVEST_ADD': None, 'DISPOSAL_TFA_ADD': None, 'RECEIVE_INTEREST_COMMISSION': 3122827833.43, 'BORROW_FUND_ADD': None, 'LOAN_ADVANCE_REDUCE': None, 'REPO_BUSINESS_ADD': None, 'RECEIVE_TAX_REFUND': None, 'RECEIVE_OTHER_OPERATE': 3258097705.14, 'OPERATE_INFLOW_OTHER': None, 'OPERATE_INFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_INFLOW': 200086334660.56, 'BUY_SERVICES': 10824874163.03, 'LOAN_ADVANCE_ADD': 262376929.65, 'PBC_INTERBANK_ADD': -4585245646.29, 'PAY_ORIGIC_COMPENSATE': None, 'PAY_INTEREST_COMMISSION': 97061751.28, 'PAY_POLICY_BONUS': None, 'PAY_STAFF_CASH': 15352541000.17, 'PAY_ALL_TAX': 77055621533.11, 'PAY_OTHER_OPERATE': 9015412761.18, 'OPERATE_OUTFLOW_OTHER': -400000000.0, 'OPERATE_OUTFLOW_BALANCE': 0.0, 'TOTAL_OPERATE_OUTFLOW': 107622642492.13, 'OPERATE_NETCASH_OTHER': None, 'OPERATE_NETCASH_BALANCE': 0.0, 'NETCASH_OPERATE': 92463692168.43, 'WITHDRAW_INVEST': 8550000000.0, 'RECEIVE_INVEST_INCOME': 92382151.66, 'DISPOSAL_LONG_ASSET': 715708.44, 'DISPOSAL_SUBSIDIARY_OTHER': None, 'REDUCE_PLEDGE_TIMEDEPOSITS': None, 'RECEIVE_OTHER_INVEST': 5532536.42, 'INVEST_INFLOW_OTHER': None, 'INVEST_INFLOW_BALANCE': 0.0, 'TOTAL_INVEST_INFLOW': 8648630396.52, 'CONSTRUCT_LONG_ASSET': 4678712053.56, 'INVEST_PAY_CASH': 5745136000.0, 'PLEDGE_LOAN_ADD': None, 'OBTAIN_SUBSIDIARY_OTHER': None, 'ADD_PLEDGE_TIMEDEPOSITS': None, 'PAY_OTHER_INVEST': 9984973.67, 'INVEST_OUTFLOW_OTHER': None, 'INVEST_OUTFLOW_BALANCE': 0.0, 'TOTAL_INVEST_OUTFLOW': 10433833027.23, 'INVEST_NETCASH_OTHER': None, 'INVEST_NETCASH_BALANCE': 0.0, 'NETCASH_INVEST': -1785202630.71, 'ACCEPT_INVEST_CASH': None, 'SUBSIDIARY_ACCEPT_INVEST': None, 'RECEIVE_LOAN_CASH': None, 'ISSUE_BOND': None, 'RECEIVE_OTHER_FINANCE': None, 'FINANCE_INFLOW_OTHER': None, 'FINANCE_INFLOW_BALANCE': None, 'TOTAL_FINANCE_INFLOW': None, 'PAY_DEBT_CASH': None, 'ASSIGN_DIVIDEND_PORFIT': 70951027702.94, 'SUBSIDIARY_PAY_DIVIDEND': 2164148570.54, 'BUY_SUBSIDIARY_EQUITY': None, 'PAY_OTHER_FINANCE': 116478781.87, 'SUBSIDIARY_REDUCE_CASH': None, 'FINANCE_OUTFLOW_OTHER': None, 'FINANCE_OUTFLOW_BALANCE': 0.0, 'TOTAL_FINANCE_OUTFLOW': 71067506484.81, 'FINANCE_NETCASH_OTHER': None, 'FINANCE_NETCASH_BALANCE': 0.0, 'NETCASH_FINANCE': -71067506484.81, 'RATE_CHANGE_EFFECT': -1082747.55, 'CCE_ADD_OTHER': None, 'CCE_ADD_BALANCE': 0.0, 'CCE_ADD': 19609900305.36, 'BEGIN_CCE': 150360188952.47, 'END_CCE_OTHER': None, 'END_CCE_BALANCE': 0.0, 'END_CCE': 169970089257.83, 'NETPROFIT': 89334728025.9, 'ASSET_IMPAIRMENT': None, 'FA_IR_DEPR': 1721165327.14, 'OILGAS_BIOLOGY_DEPR': 1721165327.14, 'IR_DEPR': None, 'IA_AMORTIZE': 249170059.35, 'LPE_AMORTIZE': 20191550.34, 'DEFER_INCOME_AMORTIZE': None, 'PREPAID_EXPENSE_REDUCE': None, 'ACCRUED_EXPENSE_ADD': None, 'DISPOSAL_LONGASSET_LOSS': -388852.05, 'FA_SCRAP_LOSS': 7287333.87, 'FAIRVALUE_CHANGE_LOSS': -60980724.35, 'FINANCE_EXPENSE': 14474584.09, 'INVEST_LOSS': -9130340.37, 'DEFER_TAX': -849694742.54, 'DT_ASSET_REDUCE': -874119443.73, 'DT_LIAB_ADD': 24424701.19, 'PREDICT_LIAB_ADD': None, 'INVENTORY_REDUCE': -7908100095.94, 'OPERATE_RECE_REDUCE': 1761268977.59, 'OPERATE_PAYABLE_ADD': 8065959951.08, 'OTHER': None, 'OPERATE_NETCASH_OTHERNOTE': None, 'OPERATE_NETCASH_BALANCENOTE': 0.0, 'NETCASH_OPERATENOTE': 92463692168.43, 'DEBT_TRANSFER_CAPITAL': None, 'CONVERT_BOND_1YEAR': None, 'FINLEASE_OBTAIN_FA': None, 'UNINVOLVE_INVESTFIN_OTHER': None, 'END_CASH': 164297949257.83, 'BEGIN_CASH': 147360188952.47, 'END_CASH_EQUIVALENTS': 5672140000.0, 'BEGIN_CASH_EQUIVALENTS': 3000000000.0, 'CCE_ADD_OTHERNOTE': None, 'CCE_ADD_BALANCENOTE': None, 'CCE_ADDNOTE': 19609900305.36, 'SALES_SERVICES_YOY': 11.5731853424, 'DEPOSIT_INTERBANK_ADD_YOY': 1465.0816805279, 'LOAN_PBC_ADD_YOY': None, 'OFI_BF_ADD_YOY': None, 'RECEIVE_ORIGIC_PREMIUM_YOY': None, 'RECEIVE_REINSURE_NET_YOY': None, 'INSURED_INVEST_ADD_YOY': None, 'DISPOSAL_TFA_ADD_YOY': None, 'RECEIVE_INTEREST_COMMISSION_YOY': 3.4464784587, 'BORROW_FUND_ADD_YOY': None, 'LOAN_ADVANCE_REDUCE_YOY': None, 'REPO_BUSINESS_ADD_YOY': None, 'RECEIVE_TAX_REFUND_YOY': None, 'RECEIVE_OTHER_OPERATE_YOY': 38.8672153388, 'OPERATE_INFLOW_OTHER_YOY': None, 'OPERATE_INFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_INFLOW_YOY': 18.917681237, 'BUY_SERVICES_YOY': -1.8550461736, 'LOAN_ADVANCE_ADD_YOY': 112.7868343082, 'PBC_INTERBANK_ADD_YOY': -392.0532249526, 'PAY_ORIGIC_COMPENSATE_YOY': None, 'PAY_INTEREST_COMMISSION_YOY': -32.0753215128, 'PAY_POLICY_BONUS_YOY': None, 'PAY_STAFF_CASH_YOY': 10.886349564, 'PAY_ALL_TAX_YOY': 15.5543024885, 'PAY_OTHER_OPERATE_YOY': 13.4912189399, 'OPERATE_OUTFLOW_OTHER_YOY': -116.0, 'OPERATE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_OUTFLOW_YOY': 5.8622368754, 'OPERATE_NETCASH_OTHER_YOY': None, 'OPERATE_NETCASH_BALANCE_YOY': None, 'NETCASH_OPERATE_YOY': 38.8484498544, 'WITHDRAW_INVEST_YOY': 13.2458235662, 'RECEIVE_INVEST_INCOME_YOY': -34.3480427389, 'DISPOSAL_LONG_ASSET_YOY': -97.1312397198, 'DISPOSAL_SUBSIDIARY_OTHER_YOY': None, 'REDUCE_PLEDGE_TIMEDEPOSITS_YOY': None, 'RECEIVE_OTHER_INVEST_YOY': 20.1188145614, 'INVEST_INFLOW_OTHER_YOY': None, 'INVEST_INFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_INFLOW_YOY': 12.0257489008, 'CONSTRUCT_LONG_ASSET_YOY': 78.5934358839, 'INVEST_PAY_CASH_YOY': -61.2282826834, 'PLEDGE_LOAN_ADD_YOY': None, 'OBTAIN_SUBSIDIARY_OTHER_YOY': None, 'ADD_PLEDGE_TIMEDEPOSITS_YOY': None, 'PAY_OTHER_INVEST_YOY': 42.1982718813, 'INVEST_OUTFLOW_OTHER_YOY': None, 'INVEST_OUTFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_OUTFLOW_YOY': -40.1888564289, 'INVEST_NETCASH_OTHER_YOY': None, 'INVEST_NETCASH_BALANCE_YOY': None, 'NETCASH_INVEST_YOY': 81.6420544423, 'ACCEPT_INVEST_CASH_YOY': None, 'SUBSIDIARY_ACCEPT_INVEST_YOY': None, 'RECEIVE_LOAN_CASH_YOY': None, 'ISSUE_BOND_YOY': None, 'RECEIVE_OTHER_FINANCE_YOY': None, 'FINANCE_INFLOW_OTHER_YOY': None, 'FINANCE_INFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_INFLOW_YOY': None, 'PAY_DEBT_CASH_YOY': None, 'ASSIGN_DIVIDEND_PORFIT_YOY': 20.7578678295, 'SUBSIDIARY_PAY_DIVIDEND_YOY': -1.8317641465, 'BUY_SUBSIDIARY_EQUITY_YOY': None, 'PAY_OTHER_FINANCE_YOY': -13.2795631738, 'SUBSIDIARY_REDUCE_CASH_YOY': None, 'FINANCE_OUTFLOW_OTHER_YOY': None, 'FINANCE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_OUTFLOW_YOY': 20.68023468, 'FINANCE_NETCASH_OTHER_YOY': None, 'FINANCE_NETCASH_BALANCE_YOY': None, 'NETCASH_FINANCE_YOY': -20.68023468, 'RATE_CHANGE_EFFECT_YOY': -163.0143453915, 'CCE_ADD_OTHER_YOY': None, 'CCE_ADD_BALANCE_YOY': None, 'CCE_ADD_YOY': 1071.4844819508, 'BEGIN_CCE_YOY': -1.3246926991, 'END_CCE_OTHER_YOY': None, 'END_CCE_BALANCE_YOY': None, 'END_CCE_YOY': 13.0419497621, 'NETPROFIT_YOY': 15.2386826404, 'ASSET_IMPAIRMENT_YOY': None, 'FA_IR_DEPR_YOY': 4.222787372, 'OILGAS_BIOLOGY_DEPR_YOY': 4.222787372, 'IR_DEPR_YOY': None, 'IA_AMORTIZE_YOY': 26.7029539793, 'LPE_AMORTIZE_YOY': 19.5713746164, 'DEFER_INCOME_AMORTIZE_YOY': None, 'PREPAID_EXPENSE_REDUCE_YOY': None, 'ACCRUED_EXPENSE_ADD_YOY': None, 'DISPOSAL_LONGASSET_LOSS_YOY': -181.055260344, 'FA_SCRAP_LOSS_YOY': 546.4585603432, 'FAIRVALUE_CHANGE_LOSS_YOY': -1834.6906681155, 'FINANCE_EXPENSE_YOY': 14.6535461379, 'INVEST_LOSS_YOY': 73.1665520337, 'DEFER_TAX_YOY': 25.1119534507, 'DT_ASSET_REDUCE_YOY': 16.8245914215, 'DT_LIAB_ADD_YOY': 129.1864644611, 'PREDICT_LIAB_ADD_YOY': None, 'INVENTORY_REDUCE_YOY': -3.9061445288, 'OPERATE_RECE_REDUCE_YOY': 150.828352248, 'OPERATE_PAYABLE_ADD_YOY': 1463.6312048685, 'OTHER_YOY': None, 'OPERATE_NETCASH_OTHERNOTE_YOY': None, 'OPERATE_NETCASH_BALANCENOTE_YOY': None, 'NETCASH_OPERATENOTE_YOY': 38.8484498544, 'DEBT_TRANSFER_CAPITAL_YOY': None, 'CONVERT_BOND_1YEAR_YOY': None, 'FINLEASE_OBTAIN_FA_YOY': None, 'UNINVOLVE_INVESTFIN_OTHER_YOY': None, 'END_CASH_YOY': 11.4941222767, 'BEGIN_CASH_YOY': -3.2934712965, 'END_CASH_EQUIVALENTS_YOY': 89.0713333333, 'BEGIN_CASH_EQUIVALENTS_YOY': None, 'CCE_ADD_OTHERNOTE_YOY': None, 'CCE_ADD_BALANCENOTE_YOY': None, 'CCE_ADDNOTE_YOY': 1071.4844819508, 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'MINORITY_INTEREST': None, 'MINORITY_INTEREST_YOY': None, 'USERIGHT_ASSET_AMORTIZE': 94492678.29, 'USERIGHT_ASSET_AMORTIZE_YOY': 30.435768342, 'DEPOSIT_IOFI_OTHER': None, 'CUSTOMER_DEPOSIT_ADD': None, 'IOFI_ADD': None, 'PBC_IOFI_REDUCE': None, 'DEPOSIT_PBC_REDUCE': None, 'DEPOSIT_IOFI_REDUCE': None, 'BORROW_REPO_ADD': None, 'SELL_REPO_ADD': None, 'LEND_RESALE_REDUCE': None, 'LEND_FUND_REDUCE': None, 'BUY_RESALE_REDUCE': None, 'NET_CD': None, 'TRADE_FINLIAB_ADD': None, 'TRADE_FINASSET_REDUCE': None, 'RECEIVE_INTEREST': None, 'RECEIVE_COMMISSION': None, 'DISPOSAL_MORTGAGE_ASSET': None, 'WITHDRAW_WRITEOFF_LOAN': None, 'LOAN_PBC_REDUCE': None, 'PBC_IOFI_ADD': None, 'DEPOSIT_PBC_ADD': None, 'DEPOSIT_IOFI_ADD': None, 'INTERBANK_OTHER_REDUCE': None, 'ISSUED_CD_REDUCE': None, 'LEND_RESALE_ADD': None, 'LEND_FUND_ADD': None, 'BUY_RESALE_ADD': None, 'BORROW_REPO_REDUCE': None, 'BORROW_FUND_REDUCE': None, 'SELL_REPO_REDUCE': None, 'TRADE_FINASSET_ADD': None, 'TRADE_FINLIAB_REDUCE': None, 'PAY_INTEREST': None, 'PAY_COMMISSION': None, 'BUY_FIN_LEASE': None, 'ACCOUNTS_RECE_ADD': None, 'RECEIVE_DIVIDEND_PROFIT': None, 'DISPOSAL_SUBSIDIARY_JOINT': None, 'ISSUE_SUBBOND': None, 'ISSUE_OTHER_BOND': None, 'ISSUE_CD': None, 'RECEIVE_ADD_EQUITY': None, 'PAY_BOND_INTEREST': None, 'ISSUE_SHARES_EXPENSE': None, 'PROVISION_INVEST_IMPAIRMENT': None, 'TRANSFER_INVEST_IMPAIRMENT': None, 'PROVISION_LOAN_IMPAIRMENT': None, 'OTHER_ASSET_IMPAIRMENT': None, 'PROVISION_PREDICT_LIAB': None, 'FIXED_ASSET_DEPR': None, 'IA_LPE_AMORTIZE': None, 'LONGASSET_AMORTIZE': None, 'RECEIVE_WRITEOFF': None, 'EXCHANGE_LOSS': None, 'BOND_INTEREST_EXPENSE': None, 'LOAN_REDUCE': None, 'DEPOSIT_ADD': None, 'LEND_ADD': None, 'FINASSET_REDUCE': None, 'FINLIAB_ADD': None, 'FBOPERATE_NETCASH_OTHER': None, 'FBOPERATE_NETCASH_BALANCE': None, 'FBNETCASH_OPERATE': None, 'FBCCE_ADD_OTHER': None, 'FBCCE_ADD_BALANCE': None, 'FBCCE_ADD': None, 'CREDIT_IMPAIRMENT_INCOME': None, 'DEPOSIT_IOFI_OTHER_YOY': None, 'CUSTOMER_DEPOSIT_ADD_YOY': None, 'IOFI_ADD_YOY': None, 'PBC_IOFI_REDUCE_YOY': None, 'DEPOSIT_PBC_REDUCE_YOY': None, 'DEPOSIT_IOFI_REDUCE_YOY': None, 'BORROW_REPO_ADD_YOY': None, 'SELL_REPO_ADD_YOY': None, 'LEND_RESALE_REDUCE_YOY': None, 'LEND_FUND_REDUCE_YOY': None, 'BUY_RESALE_REDUCE_YOY': None, 'NET_CD_YOY': None, 'TRADE_FINLIAB_ADD_YOY': None, 'TRADE_FINASSET_REDUCE_YOY': None, 'RECEIVE_INTEREST_YOY': None, 'RECEIVE_COMMISSION_YOY': None, 'DISPOSAL_MORTGAGE_ASSET_YOY': None, 'WITHDRAW_WRITEOFF_LOAN_YOY': None, 'LOAN_PBC_REDUCE_YOY': None, 'PBC_IOFI_ADD_YOY': None, 'DEPOSIT_PBC_ADD_YOY': None, 'DEPOSIT_IOFI_ADD_YOY': None, 'INTERBANK_OTHER_REDUCE_YOY': None, 'ISSUED_CD_REDUCE_YOY': None, 'LEND_RESALE_ADD_YOY': None, 'LEND_FUND_ADD_YOY': None, 'BUY_RESALE_ADD_YOY': None, 'BORROW_REPO_REDUCE_YOY': None, 'BORROW_FUND_REDUCE_YOY': None, 'SELL_REPO_REDUCE_YOY': None, 'TRADE_FINASSET_ADD_YOY': None, 'TRADE_FINLIAB_REDUCE_YOY': None, 'PAY_INTEREST_YOY': None, 'PAY_COMMISSION_YOY': None, 'BUY_FIN_LEASE_YOY': None, 'ACCOUNTS_RECE_ADD_YOY': None, 'RECEIVE_DIVIDEND_PROFIT_YOY': None, 'DISPOSAL_SUBSIDIARY_JOINT_YOY': None, 'ISSUE_SUBBOND_YOY': None, 'ISSUE_OTHER_BOND_YOY': None, 'ISSUE_CD_YOY': None, 'RECEIVE_ADD_EQUITY_YOY': None, 'PAY_BOND_INTEREST_YOY': None, 'ISSUE_SHARES_EXPENSE_YOY': None, 'PROVISION_INVEST_IMPAIRMENT_YOY': None, 'TRANSFER_INVEST_IMPAIRMENT_YOY': None, 'PROVISION_LOAN_IMPAIRMENT_YOY': None, 'OTHER_ASSET_IMPAIRMENT_YOY': None, 'PROVISION_PREDICT_LIAB_YOY': None, 'FIXED_ASSET_DEPR_YOY': None, 'IA_LPE_AMORTIZE_YOY': None, 'LONGASSET_AMORTIZE_YOY': None, 'RECEIVE_WRITEOFF_YOY': None, 'EXCHANGE_LOSS_YOY': None, 'BOND_INTEREST_EXPENSE_YOY': None, 'LOAN_REDUCE_YOY': None, 'DEPOSIT_ADD_YOY': None, 'LEND_ADD_YOY': None, 'FINASSET_REDUCE_YOY': None, 'FINLIAB_ADD_YOY': None, 'FBOPERATE_NETCASH_OTHER_YOY': None, 'FBOPERATE_NETCASH_BALANCE_YOY': None, 'FBNETCASH_OPERATE_YOY': None, 'FBCCE_ADD_OTHER_YOY': None, 'FBCCE_ADD_BALANCE_YOY': None, 'FBCCE_ADD_YOY': None, 'CREDIT_IMPAIRMENT_INCOME_YOY': None, 'OTHERFINTOOL_ADD': None, 'UNDERWRITE_SECURITY': None, 'RECEIVE_AGENT_TRADE': None, 'RECEIVE_BUY_RESALE': None, 'RECEIVE_AGENT_UNDERWRITE': None, 'TRADE_SETTLE_ADD': None, 'DIRECT_INVEST_ADD': None, 'PAY_BUY_RESALE': None, 'DISPOSAL_TFA_REDUCE': None, 'OTHERFINTOOL_REDUCE': None, 'TRADE_SETTLE_REDUCE': None, 'DIRECT_INVEST_REDUCE': None, 'REPO_BUSINESS_REDUCE': None, 'PAY_AGENT_TRADE': None, 'DISPOSAL_AFA_ADD': None, 'DISPOSAL_AFA_REDUCE': None, 'AFA_REDUCE': None, 'OTHERFINTOOL_ADD_YOY': None, 'UNDERWRITE_SECURITY_YOY': None, 'RECEIVE_AGENT_TRADE_YOY': None, 'RECEIVE_BUY_RESALE_YOY': None, 'RECEIVE_AGENT_UNDERWRITE_YOY': None, 'TRADE_SETTLE_ADD_YOY': None, 'DIRECT_INVEST_ADD_YOY': None, 'PAY_BUY_RESALE_YOY': None, 'DISPOSAL_TFA_REDUCE_YOY': None, 'OTHERFINTOOL_REDUCE_YOY': None, 'TRADE_SETTLE_REDUCE_YOY': None, 'DIRECT_INVEST_REDUCE_YOY': None, 'REPO_BUSINESS_REDUCE_YOY': None, 'PAY_AGENT_TRADE_YOY': None, 'DISPOSAL_AFA_ADD_YOY': None, 'DISPOSAL_AFA_REDUCE_YOY': None, 'AFA_REDUCE_YOY': None, 'RECEIVE_TRADE_FINASSET': None, 'BANKSECURITY_LEND_ADD': None, 'PBC_INTERBANK_REDUCE': None, 'BANKSECURITY_REPO_ADD': None, 'BANKSECURITY_RESALE_REDUCE': None, 'PAY_REINSURE': None, 'BANKSECURITY_LEND_REDUCE': None, 'BANKSECURITY_RESALE_ADD': None, 'BANKSECURITY_REPO_REDUCE': None, 'INSURED_INVEST_REDUCE': None, 'PAY_TRADE_FINASSET': None, 'INSURED_PLA': None, 'PURCHASE_SUBSIDIARY_OTHER': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW': None, 'RECEIVE_SELL_REPO': None, 'PAY_SELL_REPO': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'FB_OPERATE_NETCASH_OTHER': None, 'FB_OPERATE_NETCASH_BALANCE': None, 'FB_NETCASH_OPERATE': None, 'FB_CCE_ADD_OTHER': None, 'FB_CCE_ADD_BALANCE': None, 'FB_CCE_ADD': None, 'RECEIVE_TRADE_FINASSET_YOY': None, 'BANKSECURITY_LEND_ADD_YOY': None, 'PBC_INTERBANK_REDUCE_YOY': None, 'BANKSECURITY_REPO_ADD_YOY': None, 'BANKSECURITY_RESALE_REDUCE_YOY': None, 'PAY_REINSURE_YOY': None, 'BANKSECURITY_LEND_REDUCE_YOY': None, 'BANKSECURITY_RESALE_ADD_YOY': None, 'BANKSECURITY_REPO_REDUCE_YOY': None, 'INSURED_INVEST_REDUCE_YOY': None, 'PAY_TRADE_FINASSET_YOY': None, 'INSURED_PLA_YOY': None, 'PURCHASE_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_YOY': None, 'RECEIVE_SELL_REPO_YOY': None, 'PAY_SELL_REPO_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'FB_OPERATE_NETCASH_OTHER_YOY': None, 'FB_OPERATE_NETCASH_BALANCE_YOY': None, 'FB_NETCASH_OPERATE_YOY': None, 'FB_CCE_ADD_OTHER_YOY': None, 'FB_CCE_ADD_BALANCE_YOY': None, 'FB_CCE_ADD_YOY': None}

完整现金流量表（quarterly，旧版单季接口）
total: 2
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-09-30', 'REPORT_TYPE': '三季度', 'REPORT_DATE_NAME': '2026三季度', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-10-31', 'UPDATE_DATE': '2026-10-31', 'CURRENCY': 'CNY', 'DEPOSIT_IOFI_OTHER': None, 'CUSTOMER_DEPOSIT_ADD': None, 'IOFI_ADD': None, 'LOAN_PBC_ADD': None, 'PBC_IOFI_REDUCE': None, 'DEPOSIT_PBC_REDUCE': None, 'DEPOSIT_IOFI_REDUCE': None, 'BORROW_REPO_ADD': None, 'BORROW_FUND_ADD': None, 'SELL_REPO_ADD': None, 'LEND_RESALE_REDUCE': None, 'LEND_FUND_REDUCE': None, 'BUY_RESALE_REDUCE': None, 'NET_CD': None, 'TRADE_FINLIAB_ADD': None, 'TRADE_FINASSET_REDUCE': None, 'RECEIVE_INTEREST_COMMISSION': 830868517.96, 'RECEIVE_INTEREST': None, 'RECEIVE_COMMISSION': None, 'DISPOSAL_MORTGAGE_ASSET': None, 'WITHDRAW_WRITEOFF_LOAN': None, 'RECEIVE_OTHER_OPERATE': 1844656618.95, 'OPERATE_INFLOW_OTHER': None, 'OPERATE_INFLOW_BALANCE': None, 'TOTAL_OPERATE_INFLOW': 39618674012.6, 'LOAN_ADVANCE_ADD': -7139825.01, 'LOAN_PBC_REDUCE': None, 'PBC_IOFI_ADD': None, 'DEPOSIT_PBC_ADD': None, 'DEPOSIT_IOFI_ADD': None, 'INTERBANK_OTHER_REDUCE': None, 'ISSUED_CD_REDUCE': None, 'LEND_RESALE_ADD': None, 'LEND_FUND_ADD': None, 'BUY_RESALE_ADD': None, 'BORROW_REPO_REDUCE': None, 'BORROW_FUND_REDUCE': None, 'SELL_REPO_REDUCE': None, 'TRADE_FINASSET_ADD': None, 'TRADE_FINLIAB_REDUCE': None, 'PAY_INTEREST_COMMISSION': 50588037.1, 'PAY_INTEREST': None, 'PAY_COMMISSION': None, 'PAY_STAFF_CASH': 2514720656.9, 'PAY_ALL_TAX': 17253754279.2, 'BUY_FIN_LEASE': None, 'ACCOUNTS_RECE_ADD': None, 'PAY_OTHER_OPERATE': 2752517716.37, 'OPERATE_OUTFLOW_OTHER': 1100000000.0, 'OPERATE_OUTFLOW_BALANCE': None, 'TOTAL_OPERATE_OUTFLOW': 26250444299.37, 'OPERATE_NETCASH_OTHER': None, 'OPERATE_NETCASH_BALANCE': None, 'NETCASH_OPERATE': 13368229713.23, 'WITHDRAW_INVEST': 1800000000.0, 'RECEIVE_INVEST_INCOME': 3188259.89, 'RECEIVE_DIVIDEND_PROFIT': None, 'DISPOSAL_LONG_ASSET': 54355.25, 'DISPOSAL_SUBSIDIARY_JOINT': None, 'RECEIVE_OTHER_INVEST': 115098.0, 'INVEST_INFLOW_OTHER': None, 'INVEST_INFLOW_BALANCE': None, 'TOTAL_INVEST_INFLOW': 1803357713.14, 'INVEST_PAY_CASH': 999931000.0, 'CONSTRUCT_LONG_ASSET': 617855662.68, 'OBTAIN_SUBSIDIARY_OTHER': None, 'PAY_OTHER_INVEST': 957729.16, 'INVEST_OUTFLOW_OTHER': None, 'INVEST_OUTFLOW_BALANCE': None, 'TOTAL_INVEST_OUTFLOW': 1618744391.84, 'INVEST_NETCASH_OTHER': None, 'INVEST_NETCASH_BALANCE': None, 'NETCASH_INVEST': 184613321.3, 'ISSUE_BOND': None, 'ISSUE_SUBBOND': None, 'ISSUE_OTHER_BOND': None, 'RECEIVE_OTHER_FINANCE': None, 'ACCEPT_INVEST_CASH': None, 'SUBSIDIARY_ACCEPT_INVEST': None, 'ISSUE_CD': None, 'RECEIVE_ADD_EQUITY': None, 'FINANCE_INFLOW_OTHER': None, 'FINANCE_INFLOW_BALANCE': None, 'TOTAL_FINANCE_INFLOW': None, 'PAY_DEBT_CASH': None, 'PAY_BOND_INTEREST': None, 'ISSUE_SHARES_EXPENSE': None, 'PAY_OTHER_FINANCE': 10533075.39, 'ASSIGN_DIVIDEND_PORFIT': 2361328640.27, 'FINANCE_OUTFLOW_OTHER': None, 'FINANCE_OUTFLOW_BALANCE': None, 'TOTAL_FINANCE_OUTFLOW': 2371861715.66, 'FINANCE_NETCASH_OTHER': None, 'FINANCE_NETCASH_BALANCE': None, 'NETCASH_FINANCE': -2371861715.66, 'RATE_CHANGE_EFFECT': -972773.23, 'CCE_ADD_OTHER': None, 'CCE_ADD_BALANCE': None, 'CCE_ADD': 11180008545.64, 'BEGIN_CCE': 184811095482.62, 'END_CCE_OTHER': None, 'END_CCE_BALANCE': None, 'END_CCE': 195991104028.26, 'NETPROFIT': None, 'ASSET_IMPAIRMENT': None, 'PROVISION_INVEST_IMPAIRMENT': None, 'TRANSFER_INVEST_IMPAIRMENT': None, 'PROVISION_LOAN_IMPAIRMENT': None, 'OTHER_ASSET_IMPAIRMENT': None, 'PROVISION_PREDICT_LIAB': None, 'FA_IR_DEPR': None, 'FIXED_ASSET_DEPR': None, 'IA_LPE_AMORTIZE': None, 'IA_AMORTIZE': None, 'LPE_AMORTIZE': None, 'LONGASSET_AMORTIZE': None, 'DISPOSAL_LONGASSET_LOSS': None, 'FA_SCRAP_LOSS': None, 'FAIRVALUE_CHANGE_LOSS': None, 'RECEIVE_WRITEOFF': None, 'INVEST_LOSS': None, 'EXCHANGE_LOSS': None, 'BOND_INTEREST_EXPENSE': None, 'DEFER_TAX': None, 'DT_ASSET_REDUCE': None, 'DT_LIAB_ADD': None, 'INVENTORY_REDUCE': None, 'LOAN_REDUCE': None, 'DEPOSIT_ADD': None, 'LEND_ADD': None, 'FINASSET_REDUCE': None, 'FINLIAB_ADD': None, 'OPERATE_RECE_REDUCE': None, 'OPERATE_PAYABLE_ADD': None, 'OTHER': None, 'FBOPERATE_NETCASH_OTHER': None, 'FBOPERATE_NETCASH_BALANCE': None, 'FBNETCASH_OPERATE': None, 'DEBT_TRANSFER_CAPITAL': None, 'CONVERT_BOND_1YEAR': None, 'FINLEASE_OBTAIN_FA': None, 'UNINVOLVE_INVESTFIN_OTHER': None, 'END_CASH': None, 'BEGIN_CASH': None, 'END_CASH_EQUIVALENTS': None, 'BEGIN_CASH_EQUIVALENTS': None, 'FBCCE_ADD_OTHER': None, 'FBCCE_ADD_BALANCE': None, 'FBCCE_ADD': None, 'CREDIT_IMPAIRMENT_INCOME': None, 'DEPOSIT_IOFI_OTHER_QOQ': None, 'CUSTOMER_DEPOSIT_ADD_QOQ': None, 'IOFI_ADD_QOQ': None, 'LOAN_PBC_ADD_QOQ': None, 'PBC_IOFI_REDUCE_QOQ': None, 'DEPOSIT_PBC_REDUCE_QOQ': None, 'DEPOSIT_IOFI_REDUCE_QOQ': None, 'BORROW_REPO_ADD_QOQ': None, 'BORROW_FUND_ADD_QOQ': None, 'SELL_REPO_ADD_QOQ': None, 'LEND_RESALE_REDUCE_QOQ': None, 'LEND_FUND_REDUCE_QOQ': None, 'BUY_RESALE_REDUCE_QOQ': None, 'NET_CD_QOQ': None, 'TRADE_FINLIAB_ADD_QOQ': None, 'TRADE_FINASSET_REDUCE_QOQ': None, 'RECEIVE_INTEREST_COMMISSION_QOQ': 13.182322891735, 'RECEIVE_INTEREST_QOQ': None, 'RECEIVE_COMMISSION_QOQ': None, 'DISPOSAL_MORTGAGE_ASSET_QOQ': None, 'WITHDRAW_WRITEOFF_LOAN_QOQ': None, 'RECEIVE_OTHER_OPERATE_QOQ': 16.566069022432, 'OPERATE_INFLOW_OTHER_QOQ': None, 'OPERATE_INFLOW_BALANCE_QOQ': None, 'TOTAL_OPERATE_INFLOW_QOQ': -25.339017895347, 'LOAN_ADVANCE_ADD_QOQ': 97.781729151101, 'LOAN_PBC_REDUCE_QOQ': None, 'PBC_IOFI_ADD_QOQ': None, 'DEPOSIT_PBC_ADD_QOQ': None, 'DEPOSIT_IOFI_ADD_QOQ': None, 'INTERBANK_OTHER_REDUCE_QOQ': None, 'ISSUED_CD_REDUCE_QOQ': None, 'LEND_RESALE_ADD_QOQ': None, 'LEND_FUND_ADD_QOQ': None, 'BUY_RESALE_ADD_QOQ': None, 'BORROW_REPO_REDUCE_QOQ': None, 'BORROW_FUND_REDUCE_QOQ': None, 'SELL_REPO_REDUCE_QOQ': None, 'TRADE_FINASSET_ADD_QOQ': None, 'TRADE_FINLIAB_REDUCE_QOQ': None, 'PAY_INTEREST_COMMISSION_QOQ': 9.701158876723, 'PAY_INTEREST_QOQ': None, 'PAY_COMMISSION_QOQ': None, 'PAY_STAFF_CASH_QOQ': -14.589415491579, 'PAY_ALL_TAX_QOQ': -5.366710781548, 'BUY_FIN_LEASE_QOQ': None, 'ACCOUNTS_RECE_ADD_QOQ': None, 'PAY_OTHER_OPERATE_QOQ': 19.311430096504, 'OPERATE_OUTFLOW_OTHER_QOQ': 237.5, 'OPERATE_OUTFLOW_BALANCE_QOQ': None, 'TOTAL_OPERATE_OUTFLOW_QOQ': 182.752178666203, 'OPERATE_NETCASH_OTHER_QOQ': None, 'OPERATE_NETCASH_BALANCE_QOQ': None, 'NETCASH_OPERATE_QOQ': -69.465583671958, 'WITHDRAW_INVEST_QOQ': 1222.40000000088, 'RECEIVE_INVEST_INCOME_QOQ': -96.20294182564, 'RECEIVE_DIVIDEND_PROFIT_QOQ': None, 'DISPOSAL_LONG_ASSET_QOQ': 81.830574358511, 'DISPOSAL_SUBSIDIARY_JOINT_QOQ': None, 'RECEIVE_OTHER_INVEST_QOQ': -99.02552756598, 'INVEST_INFLOW_OTHER_QOQ': None, 'INVEST_INFLOW_BALANCE_QOQ': None, 'TOTAL_INVEST_INFLOW_QOQ': 677.564279840972, 'INVEST_PAY_CASH_QOQ': None, 'CONSTRUCT_LONG_ASSET_QOQ': 171.76269515366, 'OBTAIN_SUBSIDIARY_OTHER_QOQ': None, 'PAY_OTHER_INVEST_QOQ': -67.8155182125, 'INVEST_OUTFLOW_OTHER_QOQ': None, 'INVEST_OUTFLOW_BALANCE_QOQ': None, 'TOTAL_INVEST_OUTFLOW_QOQ': 602.802961683167, 'INVEST_NETCASH_OTHER_QOQ': None, 'INVEST_NETCASH_BALANCE_QOQ': None, 'NETCASH_INVEST_QOQ': 11459.8393010246, 'ISSUE_BOND_QOQ': None, 'ISSUE_SUBBOND_QOQ': None, 'ISSUE_OTHER_BOND_QOQ': None, 'RECEIVE_OTHER_FINANCE_QOQ': None, 'ACCEPT_INVEST_CASH_QOQ': None, 'SUBSIDIARY_ACCEPT_INVEST_QOQ': None, 'ISSUE_CD_QOQ': None, 'RECEIVE_ADD_EQUITY_QOQ': None, 'FINANCE_INFLOW_OTHER_QOQ': None, 'FINANCE_INFLOW_BALANCE_QOQ': None, 'TOTAL_FINANCE_INFLOW_QOQ': None, 'PAY_DEBT_CASH_QOQ': None, 'PAY_BOND_INTEREST_QOQ': None, 'ISSUE_SHARES_EXPENSE_QOQ': None, 'PAY_OTHER_FINANCE_QOQ': -99.444058621526, 'ASSIGN_DIVIDEND_PORFIT_QOQ': None, 'FINANCE_OUTFLOW_OTHER_QOQ': None, 'FINANCE_OUTFLOW_BALANCE_QOQ': None, 'TOTAL_FINANCE_OUTFLOW_QOQ': -93.578939306996, 'FINANCE_NETCASH_OTHER_QOQ': None, 'FINANCE_NETCASH_BALANCE_QOQ': None, 'NETCASH_FINANCE_QOQ': 93.578939306996, 'RATE_CHANGE_EFFECT_QOQ': -21.007892872427, 'CCE_ADD_OTHER_QOQ': None, 'CCE_ADD_BALANCE_QOQ': None, 'CCE_ADD_QOQ': 63.381903030888, 'BEGIN_CCE_QOQ': 3.844994395257, 'END_CCE_OTHER_QOQ': None, 'END_CCE_BALANCE_QOQ': None, 'END_CCE_QOQ': 6.049424963606, 'NETPROFIT_QOQ': None, 'ASSET_IMPAIRMENT_QOQ': None, 'PROVISION_INVEST_IMPAIRMENT_QOQ': None, 'TRANSFER_INVEST_IMPAIRMENT_QOQ': None, 'PROVISION_LOAN_IMPAIRMENT_QOQ': None, 'OTHER_ASSET_IMPAIRMENT_QOQ': None, 'PROVISION_PREDICT_LIAB_QOQ': None, 'FA_IR_DEPR_QOQ': None, 'FIXED_ASSET_DEPR_QOQ': None, 'IA_LPE_AMORTIZE_QOQ': None, 'IA_AMORTIZE_QOQ': None, 'LPE_AMORTIZE_QOQ': None, 'LONGASSET_AMORTIZE_QOQ': None, 'DISPOSAL_LONGASSET_LOSS_QOQ': None, 'FA_SCRAP_LOSS_QOQ': None, 'FAIRVALUE_CHANGE_LOSS_QOQ': None, 'RECEIVE_WRITEOFF_QOQ': None, 'INVEST_LOSS_QOQ': None, 'EXCHANGE_LOSS_QOQ': None, 'BOND_INTEREST_EXPENSE_QOQ': None, 'DEFER_TAX_QOQ': None, 'DT_ASSET_REDUCE_QOQ': None, 'DT_LIAB_ADD_QOQ': None, 'INVENTORY_REDUCE_QOQ': None, 'LOAN_REDUCE_QOQ': None, 'DEPOSIT_ADD_QOQ': None, 'LEND_ADD_QOQ': None, 'FINASSET_REDUCE_QOQ': None, 'FINLIAB_ADD_QOQ': None, 'OPERATE_RECE_REDUCE_QOQ': None, 'OPERATE_PAYABLE_ADD_QOQ': None, 'OTHER_QOQ': None, 'FBOPERATE_NETCASH_OTHER_QOQ': None, 'FBOPERATE_NETCASH_BALANCE_QOQ': None, 'FBNETCASH_OPERATE_QOQ': None, 'DEBT_TRANSFER_CAPITAL_QOQ': None, 'CONVERT_BOND_1YEAR_QOQ': None, 'FINLEASE_OBTAIN_FA_QOQ': None, 'UNINVOLVE_INVESTFIN_OTHER_QOQ': None, 'END_CASH_QOQ': None, 'BEGIN_CASH_QOQ': None, 'END_CASH_EQUIVALENTS_QOQ': None, 'BEGIN_CASH_EQUIVALENTS_QOQ': None, 'FBCCE_ADD_OTHER_QOQ': None, 'FBCCE_ADD_BALANCE_QOQ': None, 'FBCCE_ADD_QOQ': None, 'CREDIT_IMPAIRMENT_INCOME_QOQ': None, 'LISTING_STATE': '0', 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'DEPOSIT_IOFI_OTHER_YOY': None, 'CUSTOMER_DEPOSIT_ADD_YOY': None, 'IOFI_ADD_YOY': None, 'LOAN_PBC_ADD_YOY': None, 'PBC_IOFI_REDUCE_YOY': None, 'DEPOSIT_PBC_REDUCE_YOY': None, 'DEPOSIT_IOFI_REDUCE_YOY': None, 'BORROW_REPO_ADD_YOY': None, 'BORROW_FUND_ADD_YOY': None, 'SELL_REPO_ADD_YOY': None, 'LEND_RESALE_REDUCE_YOY': None, 'LEND_FUND_REDUCE_YOY': None, 'BUY_RESALE_REDUCE_YOY': None, 'NET_CD_YOY': None, 'TRADE_FINLIAB_ADD_YOY': None, 'TRADE_FINASSET_REDUCE_YOY': None, 'RECEIVE_INTEREST_COMMISSION_YOY': None, 'RECEIVE_INTEREST_YOY': None, 'RECEIVE_COMMISSION_YOY': None, 'DISPOSAL_MORTGAGE_ASSET_YOY': None, 'WITHDRAW_WRITEOFF_LOAN_YOY': None, 'RECEIVE_OTHER_OPERATE_YOY': None, 'OPERATE_INFLOW_OTHER_YOY': None, 'OPERATE_INFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_INFLOW_YOY': None, 'LOAN_ADVANCE_ADD_YOY': None, 'LOAN_PBC_REDUCE_YOY': None, 'PBC_IOFI_ADD_YOY': None, 'DEPOSIT_PBC_ADD_YOY': None, 'DEPOSIT_IOFI_ADD_YOY': None, 'INTERBANK_OTHER_REDUCE_YOY': None, 'ISSUED_CD_REDUCE_YOY': None, 'LEND_RESALE_ADD_YOY': None, 'LEND_FUND_ADD_YOY': None, 'BUY_RESALE_ADD_YOY': None, 'BORROW_REPO_REDUCE_YOY': None, 'BORROW_FUND_REDUCE_YOY': None, 'SELL_REPO_REDUCE_YOY': None, 'TRADE_FINASSET_ADD_YOY': None, 'TRADE_FINLIAB_REDUCE_YOY': None, 'PAY_INTEREST_COMMISSION_YOY': None, 'PAY_INTEREST_YOY': None, 'PAY_COMMISSION_YOY': None, 'PAY_STAFF_CASH_YOY': None, 'PAY_ALL_TAX_YOY': None, 'BUY_FIN_LEASE_YOY': None, 'ACCOUNTS_RECE_ADD_YOY': None, 'PAY_OTHER_OPERATE_YOY': None, 'OPERATE_OUTFLOW_OTHER_YOY': None, 'OPERATE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_OUTFLOW_YOY': None, 'OPERATE_NETCASH_OTHER_YOY': None, 'OPERATE_NETCASH_BALANCE_YOY': None, 'NETCASH_OPERATE_YOY': None, 'WITHDRAW_INVEST_YOY': None, 'RECEIVE_INVEST_INCOME_YOY': None, 'RECEIVE_DIVIDEND_PROFIT_YOY': None, 'DISPOSAL_LONG_ASSET_YOY': None, 'DISPOSAL_SUBSIDIARY_JOINT_YOY': None, 'RECEIVE_OTHER_INVEST_YOY': None, 'INVEST_INFLOW_OTHER_YOY': None, 'INVEST_INFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_INFLOW_YOY': None, 'INVEST_PAY_CASH_YOY': None, 'CONSTRUCT_LONG_ASSET_YOY': None, 'OBTAIN_SUBSIDIARY_OTHER_YOY': None, 'PAY_OTHER_INVEST_YOY': None, 'INVEST_OUTFLOW_OTHER_YOY': None, 'INVEST_OUTFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_OUTFLOW_YOY': None, 'INVEST_NETCASH_OTHER_YOY': None, 'INVEST_NETCASH_BALANCE_YOY': None, 'NETCASH_INVEST_YOY': None, 'ISSUE_BOND_YOY': None, 'ISSUE_SUBBOND_YOY': None, 'ISSUE_OTHER_BOND_YOY': None, 'RECEIVE_OTHER_FINANCE_YOY': None, 'ACCEPT_INVEST_CASH_YOY': None, 'SUBSIDIARY_ACCEPT_INVEST_YOY': None, 'ISSUE_CD_YOY': None, 'RECEIVE_ADD_EQUITY_YOY': None, 'FINANCE_INFLOW_OTHER_YOY': None, 'FINANCE_INFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_INFLOW_YOY': None, 'PAY_DEBT_CASH_YOY': None, 'PAY_BOND_INTEREST_YOY': None, 'ISSUE_SHARES_EXPENSE_YOY': None, 'PAY_OTHER_FINANCE_YOY': None, 'ASSIGN_DIVIDEND_PORFIT_YOY': None, 'FINANCE_OUTFLOW_OTHER_YOY': None, 'FINANCE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_OUTFLOW_YOY': None, 'FINANCE_NETCASH_OTHER_YOY': None, 'FINANCE_NETCASH_BALANCE_YOY': None, 'NETCASH_FINANCE_YOY': None, 'RATE_CHANGE_EFFECT_YOY': None, 'CCE_ADD_OTHER_YOY': None, 'CCE_ADD_BALANCE_YOY': None, 'CCE_ADD_YOY': None, 'BEGIN_CCE_YOY': None, 'END_CCE_OTHER_YOY': None, 'END_CCE_BALANCE_YOY': None, 'END_CCE_YOY': None, 'NETPROFIT_YOY': None, 'ASSET_IMPAIRMENT_YOY': None, 'PROVISION_INVEST_IMPAIRMENT_YOY': None, 'TRANSFER_INVEST_IMPAIRMENT_YOY': None, 'PROVISION_LOAN_IMPAIRMENT_YOY': None, 'OTHER_ASSET_IMPAIRMENT_YOY': None, 'PROVISION_PREDICT_LIAB_YOY': None, 'FA_IR_DEPR_YOY': None, 'FIXED_ASSET_DEPR_YOY': None, 'IA_LPE_AMORTIZE_YOY': None, 'IA_AMORTIZE_YOY': None, 'LPE_AMORTIZE_YOY': None, 'LONGASSET_AMORTIZE_YOY': None, 'DISPOSAL_LONGASSET_LOSS_YOY': None, 'FA_SCRAP_LOSS_YOY': None, 'FAIRVALUE_CHANGE_LOSS_YOY': None, 'RECEIVE_WRITEOFF_YOY': None, 'INVEST_LOSS_YOY': None, 'EXCHANGE_LOSS_YOY': None, 'BOND_INTEREST_EXPENSE_YOY': None, 'DEFER_TAX_YOY': None, 'DT_ASSET_REDUCE_YOY': None, 'DT_LIAB_ADD_YOY': None, 'INVENTORY_REDUCE_YOY': None, 'LOAN_REDUCE_YOY': None, 'DEPOSIT_ADD_YOY': None, 'LEND_ADD_YOY': None, 'FINASSET_REDUCE_YOY': None, 'FINLIAB_ADD_YOY': None, 'OPERATE_RECE_REDUCE_YOY': None, 'OPERATE_PAYABLE_ADD_YOY': None, 'OTHER_YOY': None, 'FBOPERATE_NETCASH_OTHER_YOY': None, 'FBOPERATE_NETCASH_BALANCE_YOY': None, 'FBNETCASH_OPERATE_YOY': None, 'DEBT_TRANSFER_CAPITAL_YOY': None, 'CONVERT_BOND_1YEAR_YOY': None, 'FINLEASE_OBTAIN_FA_YOY': None, 'UNINVOLVE_INVESTFIN_OTHER_YOY': None, 'END_CASH_YOY': None, 'BEGIN_CASH_YOY': None, 'END_CASH_EQUIVALENTS_YOY': None, 'BEGIN_CASH_EQUIVALENTS_YOY': None, 'FBCCE_ADD_OTHER_YOY': None, 'FBCCE_ADD_BALANCE_YOY': None, 'FBCCE_ADD_YOY': None, 'CREDIT_IMPAIRMENT_INCOME_YOY': None, 'DISPOSAL_TFA_ADD': None, 'OTHERFINTOOL_ADD': None, 'UNDERWRITE_SECURITY': None, 'RECEIVE_AGENT_TRADE': None, 'RECEIVE_BUY_RESALE': None, 'RECEIVE_AGENT_UNDERWRITE': None, 'REPO_BUSINESS_ADD': None, 'TRADE_SETTLE_ADD': None, 'DIRECT_INVEST_ADD': None, 'RECEIVE_TAX_REFUND': None, 'PAY_BUY_RESALE': None, 'DISPOSAL_TFA_REDUCE': None, 'OTHERFINTOOL_REDUCE': None, 'TRADE_SETTLE_REDUCE': None, 'DIRECT_INVEST_REDUCE': None, 'REPO_BUSINESS_REDUCE': None, 'PAY_AGENT_TRADE': None, 'DISPOSAL_AFA_ADD': None, 'DISPOSAL_SUBSIDIARY_OTHER': None, 'DISPOSAL_AFA_REDUCE': None, 'RECEIVE_LOAN_CASH': None, 'SUBSIDIARY_PAY_DIVIDEND': 2361328640.27, 'OILGAS_BIOLOGY_DEPR': None, 'FINANCE_EXPENSE': None, 'AFA_REDUCE': None, 'DISPOSAL_TFA_ADD_QOQ': None, 'OTHERFINTOOL_ADD_QOQ': None, 'UNDERWRITE_SECURITY_QOQ': None, 'RECEIVE_AGENT_TRADE_QOQ': None, 'RECEIVE_BUY_RESALE_QOQ': None, 'RECEIVE_AGENT_UNDERWRITE_QOQ': None, 'REPO_BUSINESS_ADD_QOQ': None, 'TRADE_SETTLE_ADD_QOQ': None, 'DIRECT_INVEST_ADD_QOQ': None, 'RECEIVE_TAX_REFUND_QOQ': None, 'PAY_BUY_RESALE_QOQ': None, 'DISPOSAL_TFA_REDUCE_QOQ': None, 'OTHERFINTOOL_REDUCE_QOQ': None, 'TRADE_SETTLE_REDUCE_QOQ': None, 'DIRECT_INVEST_REDUCE_QOQ': None, 'REPO_BUSINESS_REDUCE_QOQ': None, 'PAY_AGENT_TRADE_QOQ': None, 'DISPOSAL_AFA_ADD_QOQ': None, 'DISPOSAL_SUBSIDIARY_OTHER_QOQ': None, 'DISPOSAL_AFA_REDUCE_QOQ': None, 'RECEIVE_LOAN_CASH_QOQ': None, 'SUBSIDIARY_PAY_DIVIDEND_QOQ': None, 'OILGAS_BIOLOGY_DEPR_QOQ': None, 'FINANCE_EXPENSE_QOQ': None, 'AFA_REDUCE_QOQ': None, 'DISPOSAL_TFA_ADD_YOY': None, 'OTHERFINTOOL_ADD_YOY': None, 'UNDERWRITE_SECURITY_YOY': None, 'RECEIVE_AGENT_TRADE_YOY': None, 'RECEIVE_BUY_RESALE_YOY': None, 'RECEIVE_AGENT_UNDERWRITE_YOY': None, 'REPO_BUSINESS_ADD_YOY': None, 'TRADE_SETTLE_ADD_YOY': None, 'DIRECT_INVEST_ADD_YOY': None, 'RECEIVE_TAX_REFUND_YOY': None, 'PAY_BUY_RESALE_YOY': None, 'DISPOSAL_TFA_REDUCE_YOY': None, 'OTHERFINTOOL_REDUCE_YOY': None, 'TRADE_SETTLE_REDUCE_YOY': None, 'DIRECT_INVEST_REDUCE_YOY': None, 'REPO_BUSINESS_REDUCE_YOY': None, 'PAY_AGENT_TRADE_YOY': None, 'DISPOSAL_AFA_ADD_YOY': None, 'DISPOSAL_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_AFA_REDUCE_YOY': None, 'RECEIVE_LOAN_CASH_YOY': None, 'SUBSIDIARY_PAY_DIVIDEND_YOY': None, 'OILGAS_BIOLOGY_DEPR_YOY': None, 'FINANCE_EXPENSE_YOY': None, 'AFA_REDUCE_YOY': None, 'DEPOSIT_INTERBANK_ADD': -8157906248.15, 'RECEIVE_ORIGIC_PREMIUM': None, 'RECEIVE_REINSURE_NET': None, 'INSURED_INVEST_ADD': None, 'RECEIVE_TRADE_FINASSET': None, 'BANKSECURITY_LEND_ADD': None, 'PBC_INTERBANK_REDUCE': None, 'BANKSECURITY_REPO_ADD': None, 'BANKSECURITY_RESALE_REDUCE': None, 'PAY_ORIGIC_COMPENSATE': None, 'PAY_REINSURE': None, 'BANKSECURITY_LEND_REDUCE': None, 'BANKSECURITY_RESALE_ADD': None, 'BANKSECURITY_REPO_REDUCE': None, 'PAY_POLICY_BONUS': None, 'INSURED_INVEST_REDUCE': None, 'PBC_INTERBANK_ADD': -819987314.66, 'PAY_TRADE_FINASSET': None, 'INSURED_PLA': None, 'PURCHASE_SUBSIDIARY_OTHER': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW': None, 'RECEIVE_SELL_REPO': None, 'PAY_SELL_REPO': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'FB_OPERATE_NETCASH_OTHER': None, 'FB_OPERATE_NETCASH_BALANCE': None, 'FB_NETCASH_OPERATE': None, 'FB_CCE_ADD_OTHER': None, 'FB_CCE_ADD_BALANCE': None, 'FB_CCE_ADD': None, 'DEPOSIT_INTERBANK_ADD_QOQ': -193.564060759837, 'RECEIVE_ORIGIC_PREMIUM_QOQ': None, 'RECEIVE_REINSURE_NET_QOQ': None, 'INSURED_INVEST_ADD_QOQ': None, 'RECEIVE_TRADE_FINASSET_QOQ': None, 'BANKSECURITY_LEND_ADD_QOQ': None, 'PBC_INTERBANK_REDUCE_QOQ': None, 'BANKSECURITY_REPO_ADD_QOQ': None, 'BANKSECURITY_RESALE_REDUCE_QOQ': None, 'PAY_ORIGIC_COMPENSATE_QOQ': None, 'PAY_REINSURE_QOQ': None, 'BANKSECURITY_LEND_REDUCE_QOQ': None, 'BANKSECURITY_RESALE_ADD_QOQ': None, 'BANKSECURITY_REPO_REDUCE_QOQ': None, 'PAY_POLICY_BONUS_QOQ': None, 'INSURED_INVEST_REDUCE_QOQ': None, 'PBC_INTERBANK_ADD_QOQ': 94.885141866662, 'PAY_TRADE_FINASSET_QOQ': None, 'INSURED_PLA_QOQ': None, 'PURCHASE_SUBSIDIARY_OTHER_QOQ': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_QOQ': None, 'RECEIVE_SELL_REPO_QOQ': None, 'PAY_SELL_REPO_QOQ': None, 'EXTRACT_INSURANCE_RESERVE_QOQ': None, 'EXTRACT_UNEXPIRE_RESERVE_QOQ': None, 'FB_OPERATE_NETCASH_OTHER_QOQ': None, 'FB_OPERATE_NETCASH_BALANCE_QOQ': None, 'FB_NETCASH_OPERATE_QOQ': None, 'FB_CCE_ADD_OTHER_QOQ': None, 'FB_CCE_ADD_BALANCE_QOQ': None, 'FB_CCE_ADD_QOQ': None, 'DEPOSIT_INTERBANK_ADD_YOY': None, 'RECEIVE_ORIGIC_PREMIUM_YOY': None, 'RECEIVE_REINSURE_NET_YOY': None, 'INSURED_INVEST_ADD_YOY': None, 'RECEIVE_TRADE_FINASSET_YOY': None, 'BANKSECURITY_LEND_ADD_YOY': None, 'PBC_INTERBANK_REDUCE_YOY': None, 'BANKSECURITY_REPO_ADD_YOY': None, 'BANKSECURITY_RESALE_REDUCE_YOY': None, 'PAY_ORIGIC_COMPENSATE_YOY': None, 'PAY_REINSURE_YOY': None, 'BANKSECURITY_LEND_REDUCE_YOY': None, 'BANKSECURITY_RESALE_ADD_YOY': None, 'BANKSECURITY_REPO_REDUCE_YOY': None, 'PAY_POLICY_BONUS_YOY': None, 'INSURED_INVEST_REDUCE_YOY': None, 'PBC_INTERBANK_ADD_YOY': None, 'PAY_TRADE_FINASSET_YOY': None, 'INSURED_PLA_YOY': None, 'PURCHASE_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_YOY': None, 'RECEIVE_SELL_REPO_YOY': None, 'PAY_SELL_REPO_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'FB_OPERATE_NETCASH_OTHER_YOY': None, 'FB_OPERATE_NETCASH_BALANCE_YOY': None, 'FB_NETCASH_OPERATE_YOY': None, 'FB_CCE_ADD_OTHER_YOY': None, 'FB_CCE_ADD_BALANCE_YOY': None, 'FB_CCE_ADD_YOY': None, 'SALES_SERVICES': 45101055123.84, 'OFI_BF_ADD': None, 'LOAN_ADVANCE_REDUCE': None, 'BUY_SERVICES': 3405990749.47, 'REDUCE_PLEDGE_TIMEDEPOSITS': None, 'PLEDGE_LOAN_ADD': None, 'ADD_PLEDGE_TIMEDEPOSITS': None, 'BUY_SUBSIDIARY_EQUITY': None, 'SUBSIDIARY_REDUCE_CASH': None, 'SALES_SERVICES_QOQ': 7.309093638997, 'OFI_BF_ADD_QOQ': None, 'LOAN_ADVANCE_REDUCE_QOQ': None, 'BUY_SERVICES_QOQ': 17.139678099562, 'REDUCE_PLEDGE_TIMEDEPOSITS_QOQ': None, 'PLEDGE_LOAN_ADD_QOQ': None, 'ADD_PLEDGE_TIMEDEPOSITS_QOQ': None, 'BUY_SUBSIDIARY_EQUITY_QOQ': None, 'SUBSIDIARY_REDUCE_CASH_QOQ': None, 'IR_DEPR': None, 'DEFER_INCOME_AMORTIZE': None, 'PREPAID_EXPENSE_REDUCE': None, 'ACCRUED_EXPENSE_ADD': None, 'PREDICT_LIAB_ADD': None, 'OPERATE_NETCASH_OTHERNOTE': None, 'OPERATE_NETCASH_BALANCENOTE': None, 'NETCASH_OPERATENOTE': None, 'CCE_ADD_OTHERNOTE': None, 'CCE_ADD_BALANCENOTE': None, 'CCE_ADDNOTE': None, 'MINORITY_INTEREST': None, 'IR_DEPR_QOQ': None, 'DEFER_INCOME_AMORTIZE_QOQ': None, 'PREPAID_EXPENSE_REDUCE_QOQ': None, 'ACCRUED_EXPENSE_ADD_QOQ': None, 'PREDICT_LIAB_ADD_QOQ': None, 'OPERATE_NETCASH_OTHERNOTE_QOQ': None, 'OPERATE_NETCASH_BALANCENOTE_QOQ': None, 'NETCASH_OPERATENOTE_QOQ': None, 'CCE_ADD_OTHERNOTE_QOQ': None, 'CCE_ADD_BALANCENOTE_QOQ': None, 'CCE_ADDNOTE_QOQ': None, 'MINORITY_INTEREST_QOQ': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-06-30', 'REPORT_TYPE': '二季度', 'REPORT_DATE_NAME': '2026二季度', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-08-15', 'UPDATE_DATE': '2026-08-15', 'CURRENCY': 'CNY', 'DEPOSIT_IOFI_OTHER': None, 'CUSTOMER_DEPOSIT_ADD': None, 'IOFI_ADD': None, 'LOAN_PBC_ADD': None, 'PBC_IOFI_REDUCE': None, 'DEPOSIT_PBC_REDUCE': None, 'DEPOSIT_IOFI_REDUCE': None, 'BORROW_REPO_ADD': None, 'BORROW_FUND_ADD': None, 'SELL_REPO_ADD': None, 'LEND_RESALE_REDUCE': None, 'LEND_FUND_REDUCE': None, 'BUY_RESALE_REDUCE': None, 'NET_CD': None, 'TRADE_FINLIAB_ADD': None, 'TRADE_FINASSET_REDUCE': None, 'RECEIVE_INTEREST_COMMISSION': 734097425.05, 'RECEIVE_INTEREST': None, 'RECEIVE_COMMISSION': None, 'DISPOSAL_MORTGAGE_ASSET': None, 'WITHDRAW_WRITEOFF_LOAN': None, 'RECEIVE_OTHER_OPERATE': 1582498778.95, 'OPERATE_INFLOW_OTHER': None, 'OPERATE_INFLOW_BALANCE': None, 'TOTAL_OPERATE_INFLOW': 53064764078.6, 'LOAN_ADVANCE_ADD': -321864438.4, 'LOAN_PBC_REDUCE': None, 'PBC_IOFI_ADD': None, 'DEPOSIT_PBC_ADD': None, 'DEPOSIT_IOFI_ADD': None, 'INTERBANK_OTHER_REDUCE': None, 'ISSUED_CD_REDUCE': None, 'LEND_RESALE_ADD': None, 'LEND_FUND_ADD': None, 'BUY_RESALE_ADD': None, 'BORROW_REPO_REDUCE': None, 'BORROW_FUND_REDUCE': None, 'SELL_REPO_REDUCE': None, 'TRADE_FINASSET_ADD': None, 'TRADE_FINLIAB_REDUCE': None, 'PAY_INTEREST_COMMISSION': 46114405.37, 'PAY_INTEREST': None, 'PAY_COMMISSION': None, 'PAY_STAFF_CASH': 2944272857.25, 'PAY_ALL_TAX': 18232225067.62, 'BUY_FIN_LEASE': None, 'ACCOUNTS_RECE_ADD': None, 'PAY_OTHER_OPERATE': 2307002534.58, 'OPERATE_OUTFLOW_OTHER': -800000000.0, 'OPERATE_OUTFLOW_BALANCE': None, 'TOTAL_OPERATE_OUTFLOW': 9283905228.67, 'OPERATE_NETCASH_OTHER': None, 'OPERATE_NETCASH_BALANCE': None, 'NETCASH_OPERATE': 43780858849.93, 'WITHDRAW_INVEST': 136116152.45, 'RECEIVE_INVEST_INCOME': 83966580.01, 'RECEIVE_DIVIDEND_PROFIT': None, 'DISPOSAL_LONG_ASSET': 29893.35, 'DISPOSAL_SUBSIDIARY_JOINT': None, 'RECEIVE_OTHER_INVEST': 11811314.1, 'INVEST_INFLOW_OTHER': None, 'INVEST_INFLOW_BALANCE': None, 'TOTAL_INVEST_INFLOW': 231923939.91, 'INVEST_PAY_CASH': 0.0, 'CONSTRUCT_LONG_ASSET': 227351168.39, 'OBTAIN_SUBSIDIARY_OTHER': None, 'PAY_OTHER_INVEST': 2975748.27, 'INVEST_OUTFLOW_OTHER': None, 'INVEST_OUTFLOW_BALANCE': None, 'TOTAL_INVEST_OUTFLOW': 230326916.66, 'INVEST_NETCASH_OTHER': None, 'INVEST_NETCASH_BALANCE': None, 'NETCASH_INVEST': 1597023.25, 'ISSUE_BOND': None, 'ISSUE_SUBBOND': None, 'ISSUE_OTHER_BOND': None, 'RECEIVE_OTHER_FINANCE': None, 'ACCEPT_INVEST_CASH': None, 'SUBSIDIARY_ACCEPT_INVEST': None, 'ISSUE_CD': None, 'RECEIVE_ADD_EQUITY': None, 'FINANCE_INFLOW_OTHER': None, 'FINANCE_INFLOW_BALANCE': None, 'TOTAL_FINANCE_INFLOW': None, 'PAY_DEBT_CASH': None, 'PAY_BOND_INTEREST': None, 'ISSUE_SHARES_EXPENSE': None, 'PAY_OTHER_FINANCE': 1894637779.78, 'ASSIGN_DIVIDEND_PORFIT': None, 'FINANCE_OUTFLOW_OTHER': None, 'FINANCE_OUTFLOW_BALANCE': None, 'TOTAL_FINANCE_OUTFLOW': 36938783622.53, 'FINANCE_NETCASH_OTHER': None, 'FINANCE_NETCASH_BALANCE': None, 'NETCASH_FINANCE': -36938783622.53, 'RATE_CHANGE_EFFECT': -803892.38, 'CCE_ADD_OTHER': None, 'CCE_ADD_BALANCE': None, 'CCE_ADD': 6842868358.27, 'BEGIN_CCE': 177968227124.35, 'END_CCE_OTHER': None, 'END_CCE_BALANCE': None, 'END_CCE': 184811095482.62, 'NETPROFIT': None, 'ASSET_IMPAIRMENT': None, 'PROVISION_INVEST_IMPAIRMENT': None, 'TRANSFER_INVEST_IMPAIRMENT': None, 'PROVISION_LOAN_IMPAIRMENT': None, 'OTHER_ASSET_IMPAIRMENT': None, 'PROVISION_PREDICT_LIAB': None, 'FA_IR_DEPR': None, 'FIXED_ASSET_DEPR': None, 'IA_LPE_AMORTIZE': None, 'IA_AMORTIZE': None, 'LPE_AMORTIZE': None, 'LONGASSET_AMORTIZE': None, 'DISPOSAL_LONGASSET_LOSS': None, 'FA_SCRAP_LOSS': None, 'FAIRVALUE_CHANGE_LOSS': None, 'RECEIVE_WRITEOFF': None, 'INVEST_LOSS': None, 'EXCHANGE_LOSS': None, 'BOND_INTEREST_EXPENSE': None, 'DEFER_TAX': None, 'DT_ASSET_REDUCE': None, 'DT_LIAB_ADD': None, 'INVENTORY_REDUCE': None, 'LOAN_REDUCE': None, 'DEPOSIT_ADD': None, 'LEND_ADD': None, 'FINASSET_REDUCE': None, 'FINLIAB_ADD': None, 'OPERATE_RECE_REDUCE': None, 'OPERATE_PAYABLE_ADD': None, 'OTHER': None, 'FBOPERATE_NETCASH_OTHER': None, 'FBOPERATE_NETCASH_BALANCE': None, 'FBNETCASH_OPERATE': None, 'DEBT_TRANSFER_CAPITAL': None, 'CONVERT_BOND_1YEAR': None, 'FINLEASE_OBTAIN_FA': None, 'UNINVOLVE_INVESTFIN_OTHER': None, 'END_CASH': None, 'BEGIN_CASH': None, 'END_CASH_EQUIVALENTS': None, 'BEGIN_CASH_EQUIVALENTS': None, 'FBCCE_ADD_OTHER': None, 'FBCCE_ADD_BALANCE': None, 'FBCCE_ADD': None, 'CREDIT_IMPAIRMENT_INCOME': None, 'DEPOSIT_IOFI_OTHER_QOQ': None, 'CUSTOMER_DEPOSIT_ADD_QOQ': None, 'IOFI_ADD_QOQ': None, 'LOAN_PBC_ADD_QOQ': None, 'PBC_IOFI_REDUCE_QOQ': None, 'DEPOSIT_PBC_REDUCE_QOQ': None, 'DEPOSIT_IOFI_REDUCE_QOQ': None, 'BORROW_REPO_ADD_QOQ': None, 'BORROW_FUND_ADD_QOQ': None, 'SELL_REPO_ADD_QOQ': None, 'LEND_RESALE_REDUCE_QOQ': None, 'LEND_FUND_REDUCE_QOQ': None, 'BUY_RESALE_REDUCE_QOQ': None, 'NET_CD_QOQ': None, 'TRADE_FINLIAB_ADD_QOQ': None, 'TRADE_FINASSET_REDUCE_QOQ': None, 'RECEIVE_INTEREST_COMMISSION_QOQ': 3.540378936659, 'RECEIVE_INTEREST_QOQ': None, 'RECEIVE_COMMISSION_QOQ': None, 'DISPOSAL_MORTGAGE_ASSET_QOQ': None, 'WITHDRAW_WRITEOFF_LOAN_QOQ': None, 'RECEIVE_OTHER_OPERATE_QOQ': 280.926761888218, 'OPERATE_INFLOW_OTHER_QOQ': None, 'OPERATE_INFLOW_BALANCE_QOQ': None, 'TOTAL_OPERATE_INFLOW_QOQ': -5.546718869906, 'LOAN_ADVANCE_ADD_QOQ': 62.069354570479, 'LOAN_PBC_REDUCE_QOQ': None, 'PBC_IOFI_ADD_QOQ': None, 'DEPOSIT_PBC_ADD_QOQ': None, 'DEPOSIT_IOFI_ADD_QOQ': None, 'INTERBANK_OTHER_REDUCE_QOQ': None, 'ISSUED_CD_REDUCE_QOQ': None, 'LEND_RESALE_ADD_QOQ': None, 'LEND_FUND_ADD_QOQ': None, 'BUY_RESALE_ADD_QOQ': None, 'BORROW_REPO_REDUCE_QOQ': None, 'BORROW_FUND_REDUCE_QOQ': None, 'SELL_REPO_REDUCE_QOQ': None, 'TRADE_FINASSET_ADD_QOQ': None, 'TRADE_FINLIAB_REDUCE_QOQ': None, 'PAY_INTEREST_COMMISSION_QOQ': 79.238084568015, 'PAY_INTEREST_QOQ': None, 'PAY_COMMISSION_QOQ': None, 'PAY_STAFF_CASH_QOQ': -59.951757095307, 'PAY_ALL_TAX_QOQ': -24.130290957291, 'BUY_FIN_LEASE_QOQ': None, 'ACCOUNTS_RECE_ADD_QOQ': None, 'PAY_OTHER_OPERATE_QOQ': 57.59979136501, 'OPERATE_OUTFLOW_OTHER_QOQ': -700.0, 'OPERATE_OUTFLOW_BALANCE_QOQ': None, 'TOTAL_OPERATE_OUTFLOW_QOQ': -68.283003347759, 'OPERATE_NETCASH_OTHER_QOQ': None, 'OPERATE_NETCASH_BALANCE_QOQ': None, 'NETCASH_OPERATE_QOQ': 62.694298583635, 'WITHDRAW_INVEST_QOQ': -99.659283723529, 'RECEIVE_INVEST_INCOME_QOQ': 85.196037946429, 'RECEIVE_DIVIDEND_PROFIT_QOQ': None, 'DISPOSAL_LONG_ASSET_QOQ': 159.490885416667, 'DISPOSAL_SUBSIDIARY_JOINT_QOQ': None, 'RECEIVE_OTHER_INVEST_QOQ': 3822.07009795783, 'INVEST_INFLOW_OTHER_QOQ': None, 'INVEST_INFLOW_BALANCE_QOQ': None, 'TOTAL_INVEST_INFLOW_QOQ': -99.420127117551, 'INVEST_PAY_CASH_QOQ': -100.0, 'CONSTRUCT_LONG_ASSET_QOQ': -62.408344552733, 'OBTAIN_SUBSIDIARY_OTHER_QOQ': None, 'PAY_OTHER_INVEST_QOQ': 55.482094675225, 'INVEST_OUTFLOW_OTHER_QOQ': None, 'INVEST_OUTFLOW_BALANCE_QOQ': None, 'TOTAL_INVEST_OUTFLOW_QOQ': -98.39568404352, 'INVEST_NETCASH_OTHER_QOQ': None, 'INVEST_NETCASH_BALANCE_QOQ': None, 'NETCASH_INVEST_QOQ': -99.993771104245, 'ISSUE_BOND_QOQ': None, 'ISSUE_SUBBOND_QOQ': None, 'ISSUE_OTHER_BOND_QOQ': None, 'RECEIVE_OTHER_FINANCE_QOQ': None, 'ACCEPT_INVEST_CASH_QOQ': None, 'SUBSIDIARY_ACCEPT_INVEST_QOQ': None, 'ISSUE_CD_QOQ': None, 'RECEIVE_ADD_EQUITY_QOQ': None, 'FINANCE_INFLOW_OTHER_QOQ': None, 'FINANCE_INFLOW_BALANCE_QOQ': None, 'TOTAL_FINANCE_INFLOW_QOQ': None, 'PAY_DEBT_CASH_QOQ': None, 'PAY_BOND_INTEREST_QOQ': None, 'ISSUE_SHARES_EXPENSE_QOQ': None, 'PAY_OTHER_FINANCE_QOQ': 88.424769957251, 'ASSIGN_DIVIDEND_PORFIT_QOQ': None, 'FINANCE_OUTFLOW_OTHER_QOQ': None, 'FINANCE_OUTFLOW_BALANCE_QOQ': None, 'TOTAL_FINANCE_OUTFLOW_QOQ': 3573.6213543594, 'FINANCE_NETCASH_OTHER_QOQ': None, 'FINANCE_NETCASH_BALANCE_QOQ': None, 'NETCASH_FINANCE_QOQ': -3573.6213543594, 'RATE_CHANGE_EFFECT_QOQ': -13.880251577587, 'CCE_ADD_OTHER_QOQ': None, 'CCE_ADD_BALANCE_QOQ': None, 'CCE_ADD_QOQ': -86.723863345085, 'BEGIN_CCE_QOQ': 40.76912731668, 'END_CCE_OTHER_QOQ': None, 'END_CCE_BALANCE_QOQ': None, 'END_CCE_QOQ': 3.844994395257, 'NETPROFIT_QOQ': None, 'ASSET_IMPAIRMENT_QOQ': None, 'PROVISION_INVEST_IMPAIRMENT_QOQ': None, 'TRANSFER_INVEST_IMPAIRMENT_QOQ': None, 'PROVISION_LOAN_IMPAIRMENT_QOQ': None, 'OTHER_ASSET_IMPAIRMENT_QOQ': None, 'PROVISION_PREDICT_LIAB_QOQ': None, 'FA_IR_DEPR_QOQ': None, 'FIXED_ASSET_DEPR_QOQ': None, 'IA_LPE_AMORTIZE_QOQ': None, 'IA_AMORTIZE_QOQ': None, 'LPE_AMORTIZE_QOQ': None, 'LONGASSET_AMORTIZE_QOQ': None, 'DISPOSAL_LONGASSET_LOSS_QOQ': None, 'FA_SCRAP_LOSS_QOQ': None, 'FAIRVALUE_CHANGE_LOSS_QOQ': None, 'RECEIVE_WRITEOFF_QOQ': None, 'INVEST_LOSS_QOQ': None, 'EXCHANGE_LOSS_QOQ': None, 'BOND_INTEREST_EXPENSE_QOQ': None, 'DEFER_TAX_QOQ': None, 'DT_ASSET_REDUCE_QOQ': None, 'DT_LIAB_ADD_QOQ': None, 'INVENTORY_REDUCE_QOQ': None, 'LOAN_REDUCE_QOQ': None, 'DEPOSIT_ADD_QOQ': None, 'LEND_ADD_QOQ': None, 'FINASSET_REDUCE_QOQ': None, 'FINLIAB_ADD_QOQ': None, 'OPERATE_RECE_REDUCE_QOQ': None, 'OPERATE_PAYABLE_ADD_QOQ': None, 'OTHER_QOQ': None, 'FBOPERATE_NETCASH_OTHER_QOQ': None, 'FBOPERATE_NETCASH_BALANCE_QOQ': None, 'FBNETCASH_OPERATE_QOQ': None, 'DEBT_TRANSFER_CAPITAL_QOQ': None, 'CONVERT_BOND_1YEAR_QOQ': None, 'FINLEASE_OBTAIN_FA_QOQ': None, 'UNINVOLVE_INVESTFIN_OTHER_QOQ': None, 'END_CASH_QOQ': None, 'BEGIN_CASH_QOQ': None, 'END_CASH_EQUIVALENTS_QOQ': None, 'BEGIN_CASH_EQUIVALENTS_QOQ': None, 'FBCCE_ADD_OTHER_QOQ': None, 'FBCCE_ADD_BALANCE_QOQ': None, 'FBCCE_ADD_QOQ': None, 'CREDIT_IMPAIRMENT_INCOME_QOQ': None, 'LISTING_STATE': '0', 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'DEPOSIT_IOFI_OTHER_YOY': None, 'CUSTOMER_DEPOSIT_ADD_YOY': None, 'IOFI_ADD_YOY': None, 'LOAN_PBC_ADD_YOY': None, 'PBC_IOFI_REDUCE_YOY': None, 'DEPOSIT_PBC_REDUCE_YOY': None, 'DEPOSIT_IOFI_REDUCE_YOY': None, 'BORROW_REPO_ADD_YOY': None, 'BORROW_FUND_ADD_YOY': None, 'SELL_REPO_ADD_YOY': None, 'LEND_RESALE_REDUCE_YOY': None, 'LEND_FUND_REDUCE_YOY': None, 'BUY_RESALE_REDUCE_YOY': None, 'NET_CD_YOY': None, 'TRADE_FINLIAB_ADD_YOY': None, 'TRADE_FINASSET_REDUCE_YOY': None, 'RECEIVE_INTEREST_COMMISSION_YOY': None, 'RECEIVE_INTEREST_YOY': None, 'RECEIVE_COMMISSION_YOY': None, 'DISPOSAL_MORTGAGE_ASSET_YOY': None, 'WITHDRAW_WRITEOFF_LOAN_YOY': None, 'RECEIVE_OTHER_OPERATE_YOY': None, 'OPERATE_INFLOW_OTHER_YOY': None, 'OPERATE_INFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_INFLOW_YOY': None, 'LOAN_ADVANCE_ADD_YOY': None, 'LOAN_PBC_REDUCE_YOY': None, 'PBC_IOFI_ADD_YOY': None, 'DEPOSIT_PBC_ADD_YOY': None, 'DEPOSIT_IOFI_ADD_YOY': None, 'INTERBANK_OTHER_REDUCE_YOY': None, 'ISSUED_CD_REDUCE_YOY': None, 'LEND_RESALE_ADD_YOY': None, 'LEND_FUND_ADD_YOY': None, 'BUY_RESALE_ADD_YOY': None, 'BORROW_REPO_REDUCE_YOY': None, 'BORROW_FUND_REDUCE_YOY': None, 'SELL_REPO_REDUCE_YOY': None, 'TRADE_FINASSET_ADD_YOY': None, 'TRADE_FINLIAB_REDUCE_YOY': None, 'PAY_INTEREST_COMMISSION_YOY': None, 'PAY_INTEREST_YOY': None, 'PAY_COMMISSION_YOY': None, 'PAY_STAFF_CASH_YOY': None, 'PAY_ALL_TAX_YOY': None, 'BUY_FIN_LEASE_YOY': None, 'ACCOUNTS_RECE_ADD_YOY': None, 'PAY_OTHER_OPERATE_YOY': None, 'OPERATE_OUTFLOW_OTHER_YOY': None, 'OPERATE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_OPERATE_OUTFLOW_YOY': None, 'OPERATE_NETCASH_OTHER_YOY': None, 'OPERATE_NETCASH_BALANCE_YOY': None, 'NETCASH_OPERATE_YOY': None, 'WITHDRAW_INVEST_YOY': None, 'RECEIVE_INVEST_INCOME_YOY': None, 'RECEIVE_DIVIDEND_PROFIT_YOY': None, 'DISPOSAL_LONG_ASSET_YOY': None, 'DISPOSAL_SUBSIDIARY_JOINT_YOY': None, 'RECEIVE_OTHER_INVEST_YOY': None, 'INVEST_INFLOW_OTHER_YOY': None, 'INVEST_INFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_INFLOW_YOY': None, 'INVEST_PAY_CASH_YOY': None, 'CONSTRUCT_LONG_ASSET_YOY': None, 'OBTAIN_SUBSIDIARY_OTHER_YOY': None, 'PAY_OTHER_INVEST_YOY': None, 'INVEST_OUTFLOW_OTHER_YOY': None, 'INVEST_OUTFLOW_BALANCE_YOY': None, 'TOTAL_INVEST_OUTFLOW_YOY': None, 'INVEST_NETCASH_OTHER_YOY': None, 'INVEST_NETCASH_BALANCE_YOY': None, 'NETCASH_INVEST_YOY': None, 'ISSUE_BOND_YOY': None, 'ISSUE_SUBBOND_YOY': None, 'ISSUE_OTHER_BOND_YOY': None, 'RECEIVE_OTHER_FINANCE_YOY': None, 'ACCEPT_INVEST_CASH_YOY': None, 'SUBSIDIARY_ACCEPT_INVEST_YOY': None, 'ISSUE_CD_YOY': None, 'RECEIVE_ADD_EQUITY_YOY': None, 'FINANCE_INFLOW_OTHER_YOY': None, 'FINANCE_INFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_INFLOW_YOY': None, 'PAY_DEBT_CASH_YOY': None, 'PAY_BOND_INTEREST_YOY': None, 'ISSUE_SHARES_EXPENSE_YOY': None, 'PAY_OTHER_FINANCE_YOY': None, 'ASSIGN_DIVIDEND_PORFIT_YOY': None, 'FINANCE_OUTFLOW_OTHER_YOY': None, 'FINANCE_OUTFLOW_BALANCE_YOY': None, 'TOTAL_FINANCE_OUTFLOW_YOY': None, 'FINANCE_NETCASH_OTHER_YOY': None, 'FINANCE_NETCASH_BALANCE_YOY': None, 'NETCASH_FINANCE_YOY': None, 'RATE_CHANGE_EFFECT_YOY': None, 'CCE_ADD_OTHER_YOY': None, 'CCE_ADD_BALANCE_YOY': None, 'CCE_ADD_YOY': None, 'BEGIN_CCE_YOY': None, 'END_CCE_OTHER_YOY': None, 'END_CCE_BALANCE_YOY': None, 'END_CCE_YOY': None, 'NETPROFIT_YOY': None, 'ASSET_IMPAIRMENT_YOY': None, 'PROVISION_INVEST_IMPAIRMENT_YOY': None, 'TRANSFER_INVEST_IMPAIRMENT_YOY': None, 'PROVISION_LOAN_IMPAIRMENT_YOY': None, 'OTHER_ASSET_IMPAIRMENT_YOY': None, 'PROVISION_PREDICT_LIAB_YOY': None, 'FA_IR_DEPR_YOY': None, 'FIXED_ASSET_DEPR_YOY': None, 'IA_LPE_AMORTIZE_YOY': None, 'IA_AMORTIZE_YOY': None, 'LPE_AMORTIZE_YOY': None, 'LONGASSET_AMORTIZE_YOY': None, 'DISPOSAL_LONGASSET_LOSS_YOY': None, 'FA_SCRAP_LOSS_YOY': None, 'FAIRVALUE_CHANGE_LOSS_YOY': None, 'RECEIVE_WRITEOFF_YOY': None, 'INVEST_LOSS_YOY': None, 'EXCHANGE_LOSS_YOY': None, 'BOND_INTEREST_EXPENSE_YOY': None, 'DEFER_TAX_YOY': None, 'DT_ASSET_REDUCE_YOY': None, 'DT_LIAB_ADD_YOY': None, 'INVENTORY_REDUCE_YOY': None, 'LOAN_REDUCE_YOY': None, 'DEPOSIT_ADD_YOY': None, 'LEND_ADD_YOY': None, 'FINASSET_REDUCE_YOY': None, 'FINLIAB_ADD_YOY': None, 'OPERATE_RECE_REDUCE_YOY': None, 'OPERATE_PAYABLE_ADD_YOY': None, 'OTHER_YOY': None, 'FBOPERATE_NETCASH_OTHER_YOY': None, 'FBOPERATE_NETCASH_BALANCE_YOY': None, 'FBNETCASH_OPERATE_YOY': None, 'DEBT_TRANSFER_CAPITAL_YOY': None, 'CONVERT_BOND_1YEAR_YOY': None, 'FINLEASE_OBTAIN_FA_YOY': None, 'UNINVOLVE_INVESTFIN_OTHER_YOY': None, 'END_CASH_YOY': None, 'BEGIN_CASH_YOY': None, 'END_CASH_EQUIVALENTS_YOY': None, 'BEGIN_CASH_EQUIVALENTS_YOY': None, 'FBCCE_ADD_OTHER_YOY': None, 'FBCCE_ADD_BALANCE_YOY': None, 'FBCCE_ADD_YOY': None, 'CREDIT_IMPAIRMENT_INCOME_YOY': None, 'DISPOSAL_TFA_ADD': None, 'OTHERFINTOOL_ADD': None, 'UNDERWRITE_SECURITY': None, 'RECEIVE_AGENT_TRADE': None, 'RECEIVE_BUY_RESALE': None, 'RECEIVE_AGENT_UNDERWRITE': None, 'REPO_BUSINESS_ADD': None, 'TRADE_SETTLE_ADD': None, 'DIRECT_INVEST_ADD': None, 'RECEIVE_TAX_REFUND': None, 'PAY_BUY_RESALE': None, 'DISPOSAL_TFA_REDUCE': None, 'OTHERFINTOOL_REDUCE': None, 'TRADE_SETTLE_REDUCE': None, 'DIRECT_INVEST_REDUCE': None, 'REPO_BUSINESS_REDUCE': None, 'PAY_AGENT_TRADE': None, 'DISPOSAL_AFA_ADD': None, 'DISPOSAL_SUBSIDIARY_OTHER': None, 'DISPOSAL_AFA_REDUCE': None, 'RECEIVE_LOAN_CASH': None, 'SUBSIDIARY_PAY_DIVIDEND': None, 'OILGAS_BIOLOGY_DEPR': None, 'FINANCE_EXPENSE': None, 'AFA_REDUCE': None, 'DISPOSAL_TFA_ADD_QOQ': None, 'OTHERFINTOOL_ADD_QOQ': None, 'UNDERWRITE_SECURITY_QOQ': None, 'RECEIVE_AGENT_TRADE_QOQ': None, 'RECEIVE_BUY_RESALE_QOQ': None, 'RECEIVE_AGENT_UNDERWRITE_QOQ': None, 'REPO_BUSINESS_ADD_QOQ': None, 'TRADE_SETTLE_ADD_QOQ': None, 'DIRECT_INVEST_ADD_QOQ': None, 'RECEIVE_TAX_REFUND_QOQ': None, 'PAY_BUY_RESALE_QOQ': None, 'DISPOSAL_TFA_REDUCE_QOQ': None, 'OTHERFINTOOL_REDUCE_QOQ': None, 'TRADE_SETTLE_REDUCE_QOQ': None, 'DIRECT_INVEST_REDUCE_QOQ': None, 'REPO_BUSINESS_REDUCE_QOQ': None, 'PAY_AGENT_TRADE_QOQ': None, 'DISPOSAL_AFA_ADD_QOQ': None, 'DISPOSAL_SUBSIDIARY_OTHER_QOQ': None, 'DISPOSAL_AFA_REDUCE_QOQ': None, 'RECEIVE_LOAN_CASH_QOQ': None, 'SUBSIDIARY_PAY_DIVIDEND_QOQ': None, 'OILGAS_BIOLOGY_DEPR_QOQ': None, 'FINANCE_EXPENSE_QOQ': None, 'AFA_REDUCE_QOQ': None, 'DISPOSAL_TFA_ADD_YOY': None, 'OTHERFINTOOL_ADD_YOY': None, 'UNDERWRITE_SECURITY_YOY': None, 'RECEIVE_AGENT_TRADE_YOY': None, 'RECEIVE_BUY_RESALE_YOY': None, 'RECEIVE_AGENT_UNDERWRITE_YOY': None, 'REPO_BUSINESS_ADD_YOY': None, 'TRADE_SETTLE_ADD_YOY': None, 'DIRECT_INVEST_ADD_YOY': None, 'RECEIVE_TAX_REFUND_YOY': None, 'PAY_BUY_RESALE_YOY': None, 'DISPOSAL_TFA_REDUCE_YOY': None, 'OTHERFINTOOL_REDUCE_YOY': None, 'TRADE_SETTLE_REDUCE_YOY': None, 'DIRECT_INVEST_REDUCE_YOY': None, 'REPO_BUSINESS_REDUCE_YOY': None, 'PAY_AGENT_TRADE_YOY': None, 'DISPOSAL_AFA_ADD_YOY': None, 'DISPOSAL_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_AFA_REDUCE_YOY': None, 'RECEIVE_LOAN_CASH_YOY': None, 'SUBSIDIARY_PAY_DIVIDEND_YOY': None, 'OILGAS_BIOLOGY_DEPR_YOY': None, 'FINANCE_EXPENSE_YOY': None, 'AFA_REDUCE_YOY': None, 'DEPOSIT_INTERBANK_ADD': 8719059628.13, 'RECEIVE_ORIGIC_PREMIUM': None, 'RECEIVE_REINSURE_NET': None, 'INSURED_INVEST_ADD': None, 'RECEIVE_TRADE_FINASSET': None, 'BANKSECURITY_LEND_ADD': None, 'PBC_INTERBANK_REDUCE': None, 'BANKSECURITY_REPO_ADD': None, 'BANKSECURITY_RESALE_REDUCE': None, 'PAY_ORIGIC_COMPENSATE': None, 'PAY_REINSURE': None, 'BANKSECURITY_LEND_REDUCE': None, 'BANKSECURITY_RESALE_ADD': None, 'BANKSECURITY_REPO_REDUCE': None, 'PAY_POLICY_BONUS': None, 'INSURED_INVEST_REDUCE': None, 'PBC_INTERBANK_ADD': -16031477184.39, 'PAY_TRADE_FINASSET': None, 'INSURED_PLA': None, 'PURCHASE_SUBSIDIARY_OTHER': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW': None, 'RECEIVE_SELL_REPO': None, 'PAY_SELL_REPO': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'FB_OPERATE_NETCASH_OTHER': None, 'FB_OPERATE_NETCASH_BALANCE': None, 'FB_NETCASH_OPERATE': None, 'FB_CCE_ADD_OTHER': None, 'FB_CCE_ADD_BALANCE': None, 'FB_CCE_ADD': None, 'DEPOSIT_INTERBANK_ADD_QOQ': 752.597326321418, 'RECEIVE_ORIGIC_PREMIUM_QOQ': None, 'RECEIVE_REINSURE_NET_QOQ': None, 'INSURED_INVEST_ADD_QOQ': None, 'RECEIVE_TRADE_FINASSET_QOQ': None, 'BANKSECURITY_LEND_ADD_QOQ': None, 'PBC_INTERBANK_REDUCE_QOQ': None, 'BANKSECURITY_REPO_ADD_QOQ': None, 'BANKSECURITY_RESALE_REDUCE_QOQ': None, 'PAY_ORIGIC_COMPENSATE_QOQ': None, 'PAY_REINSURE_QOQ': None, 'BANKSECURITY_LEND_REDUCE_QOQ': None, 'BANKSECURITY_RESALE_ADD_QOQ': None, 'BANKSECURITY_REPO_REDUCE_QOQ': None, 'PAY_POLICY_BONUS_QOQ': None, 'INSURED_INVEST_REDUCE_QOQ': None, 'PBC_INTERBANK_ADD_QOQ': -173.389243841846, 'PAY_TRADE_FINASSET_QOQ': None, 'INSURED_PLA_QOQ': None, 'PURCHASE_SUBSIDIARY_OTHER_QOQ': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_QOQ': None, 'RECEIVE_SELL_REPO_QOQ': None, 'PAY_SELL_REPO_QOQ': None, 'EXTRACT_INSURANCE_RESERVE_QOQ': None, 'EXTRACT_UNEXPIRE_RESERVE_QOQ': None, 'FB_OPERATE_NETCASH_OTHER_QOQ': None, 'FB_OPERATE_NETCASH_BALANCE_QOQ': None, 'FB_NETCASH_OPERATE_QOQ': None, 'FB_CCE_ADD_OTHER_QOQ': None, 'FB_CCE_ADD_BALANCE_QOQ': None, 'FB_CCE_ADD_QOQ': None, 'DEPOSIT_INTERBANK_ADD_YOY': None, 'RECEIVE_ORIGIC_PREMIUM_YOY': None, 'RECEIVE_REINSURE_NET_YOY': None, 'INSURED_INVEST_ADD_YOY': None, 'RECEIVE_TRADE_FINASSET_YOY': None, 'BANKSECURITY_LEND_ADD_YOY': None, 'PBC_INTERBANK_REDUCE_YOY': None, 'BANKSECURITY_REPO_ADD_YOY': None, 'BANKSECURITY_RESALE_REDUCE_YOY': None, 'PAY_ORIGIC_COMPENSATE_YOY': None, 'PAY_REINSURE_YOY': None, 'BANKSECURITY_LEND_REDUCE_YOY': None, 'BANKSECURITY_RESALE_ADD_YOY': None, 'BANKSECURITY_REPO_REDUCE_YOY': None, 'PAY_POLICY_BONUS_YOY': None, 'INSURED_INVEST_REDUCE_YOY': None, 'PBC_INTERBANK_ADD_YOY': None, 'PAY_TRADE_FINASSET_YOY': None, 'INSURED_PLA_YOY': None, 'PURCHASE_SUBSIDIARY_OTHER_YOY': None, 'DISPOSAL_SUBSIDIARY_OUTFLOW_YOY': None, 'RECEIVE_SELL_REPO_YOY': None, 'PAY_SELL_REPO_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'FB_OPERATE_NETCASH_OTHER_YOY': None, 'FB_OPERATE_NETCASH_BALANCE_YOY': None, 'FB_NETCASH_OPERATE_YOY': None, 'FB_CCE_ADD_OTHER_YOY': None, 'FB_CCE_ADD_BALANCE_YOY': None, 'FB_CCE_ADD_YOY': None, 'SALES_SERVICES': 42029108246.47, 'OFI_BF_ADD': None, 'LOAN_ADVANCE_REDUCE': None, 'BUY_SERVICES': 2907631986.64, 'REDUCE_PLEDGE_TIMEDEPOSITS': None, 'PLEDGE_LOAN_ADD': None, 'ADD_PLEDGE_TIMEDEPOSITS': None, 'BUY_SUBSIDIARY_EQUITY': None, 'SUBSIDIARY_REDUCE_CASH': None, 'SALES_SERVICES_QOQ': -25.470511496678, 'OFI_BF_ADD_QOQ': None, 'LOAN_ADVANCE_REDUCE_QOQ': None, 'BUY_SERVICES_QOQ': -9.455152054653, 'REDUCE_PLEDGE_TIMEDEPOSITS_QOQ': None, 'PLEDGE_LOAN_ADD_QOQ': None, 'ADD_PLEDGE_TIMEDEPOSITS_QOQ': None, 'BUY_SUBSIDIARY_EQUITY_QOQ': None, 'SUBSIDIARY_REDUCE_CASH_QOQ': None, 'IR_DEPR': None, 'DEFER_INCOME_AMORTIZE': None, 'PREPAID_EXPENSE_REDUCE': None, 'ACCRUED_EXPENSE_ADD': None, 'PREDICT_LIAB_ADD': None, 'OPERATE_NETCASH_OTHERNOTE': None, 'OPERATE_NETCASH_BALANCENOTE': None, 'NETCASH_OPERATENOTE': None, 'CCE_ADD_OTHERNOTE': None, 'CCE_ADD_BALANCENOTE': None, 'CCE_ADDNOTE': None, 'MINORITY_INTEREST': None, 'IR_DEPR_QOQ': None, 'DEFER_INCOME_AMORTIZE_QOQ': None, 'PREPAID_EXPENSE_REDUCE_QOQ': None, 'ACCRUED_EXPENSE_ADD_QOQ': None, 'PREDICT_LIAB_ADD_QOQ': None, 'OPERATE_NETCASH_OTHERNOTE_QOQ': None, 'OPERATE_NETCASH_BALANCENOTE_QOQ': None, 'NETCASH_OPERATENOTE_QOQ': None, 'CCE_ADD_OTHERNOTE_QOQ': None, 'CCE_ADD_BALANCENOTE_QOQ': None, 'CCE_ADDNOTE_QOQ': None, 'MINORITY_INTEREST_QOQ': None}
```

## 接口示例（DataFrame）

```python
from em import df_stock_cash_flow_statement_em
from em.domain.queries import StockCashFlowStatementQuery

print("完整现金流量表（report）")
df = df_stock_cash_flow_statement_em(
    StockCashFlowStatementQuery(
        code="600519", market="sh", dataset="report", company_type="general", start_date="20250101"
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("完整现金流量表（yearly）")
df = df_stock_cash_flow_statement_em(
    StockCashFlowStatementQuery(
        code="600519", market="sh", dataset="yearly", company_type="general", start_date="20200101"
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("完整现金流量表（quarterly，旧版单季接口）")
df = df_stock_cash_flow_statement_em(
    StockCashFlowStatementQuery(
        code="600519",
        market="sh",
        dataset="quarterly",
        company_type="general",
        start_date="20250101",
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
完整现金流量表（report）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型    报告期名称     证券类型代码        公告日期        更新日期   币种  销售商品、提供劳务收到的现金（SALES_SERVICES）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2026-09-30  三季报  2026三季报  058001001  2026-10-31  2026-10-31  CNY                    1.435228e+11
1  600519.SH  600519  贵州茅台  10002602   通用  2026-06-30   中报   2026中报  058001001  2026-08-15  2026-08-15  CNY                    9.842170e+10

   客户存款和同业存放款项净增加额（DEPOSIT_INTERBANK_ADD） 向中央银行借款净增加额（LOAN_PBC_ADD） 向其他金融机构拆入资金净增加额（OFI_BF_ADD） 收到原保险合同保费取得的现金（RECEIVE_ORIGIC_PREMIUM）  \
0                           -7.749017e+08                      None                        None                                   None
1                            7.383005e+09                      None                        None                                   None

  收到再保险业务现金净额（RECEIVE_REINSURE_NET） 保户储金及投资款净增加额（INSURED_INVEST_ADD） 处置交易性金融资产净增加额（DISPOSAL_TFA_ADD）  收取利息、手续费及佣金的现金（RECEIVE_INTEREST_COMMISSION）  \
0                              None                             None                            None                                 2.273962e+09
1                              None                             None                            None                                 1.443094e+09

  拆入资金净增加额（BORROW_FUND_ADD） 发放贷款及垫款的净减少额（LOAN_ADVANCE_REDUCE） 回购业务资金净增加额（REPO_BUSINESS_ADD） 收到的税收返还（RECEIVE_TAX_REFUND）  \
0                      None                              None                          None                        None
1                      None                              None                          None                        None

   收到其他与经营活动有关的现金（RECEIVE_OTHER_OPERATE） 经营活动现金流入的其他项目（OPERATE_INFLOW_OTHER）  经营活动现金流入的平衡项目（OPERATE_INFLOW_BALANCE）  经营活动现金流入小计（TOTAL_OPERATE_INFLOW）  \
0                           3.842589e+09                                None                                    0.0                      1.488644e+11
1                           1.997933e+09                                None                                    0.0                      1.092457e+11

   购买商品、接受劳务支付的现金（BUY_SERVICES）  客户贷款及垫款净增加额（LOAN_ADVANCE_ADD）  存放中央银行和同业款项净增加额（PBC_INTERBANK_ADD） 支付原保险合同赔付等款项的现金（PAY_ORIGIC_COMPENSATE）  \
0                  9.524884e+09                  -1.177565e+09                       -2.271544e+10                                   None
1                  6.118894e+09                  -1.170425e+09                       -2.189545e+10                                   None

   支付利息、手续费及佣金的现金（PAY_INTEREST_COMMISSION） 支付保单红利的现金（PAY_POLICY_BONUS）  支付给职工以及为职工支付的现金（PAY_STAFF_CASH）  支付的各项税费（PAY_ALL_TAX）  \
0                             1.224305e+08                        None                     1.281081e+10          5.951695e+10
1                             7.184242e+07                        None                     1.029609e+10          4.226319e+10

   支付其他与经营活动有关的现金（PAY_OTHER_OPERATE）  经营活动现金流出的其他项目（OPERATE_OUTFLOW_OTHER）  经营活动现金流出的平衡项目（OPERATE_OUTFLOW_BALANCE）  经营活动现金流出小计（TOTAL_OPERATE_OUTFLOW）  \
0                       6.523356e+09                           200000000.0                                     0.0                       6.480542e+10
1                       3.770839e+09                          -900000000.0                                     0.0                       3.855498e+10

  经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHER）  经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCE）  经营活动产生的现金流量净额（NETCASH_OPERATE）  收回投资收到的现金（WITHDRAW_INVEST）  \
0                                     None                                         0.0                    8.405898e+10                4.188612e+10
1                                     None                                         0.0                    7.069075e+10                4.008612e+10

   取得投资收益收到的现金（RECEIVE_INVEST_INCOME）  处置固定资产、无形资产和其他长期资产收回的现金净额（DISPOSAL_LONG_ASSET） 处置子公司及其他营业单位收到的现金（DISPOSAL_SUBSIDIARY_OTHER）  \
0                        1.324941e+08                                        95768.60                                         None
1                        1.293059e+08                                        41413.35                                         None

  减少质押和定期存款所收到的现金（REDUCE_PLEDGE_TIMEDEPOSITS）  收到的其他与投资活动有关的现金（RECEIVE_OTHER_INVEST） 投资活动现金流入的其他项目（INVEST_INFLOW_OTHER）  投资活动现金流入的平衡项目（INVEST_INFLOW_BALANCE）  \
0                                        None                             12227562.1                               None                                   0.0
1                                        None                             12112464.1                               None                                   0.0

   投资活动现金流入小计（TOTAL_INVEST_INFLOW）  购建固定资产、无形资产和其他长期资产支付的现金（CONSTRUCT_LONG_ASSET）  投资支付的现金（INVEST_PAY_CASH） 质押贷款净增加额（PLEDGE_LOAN_ADD）  \
0                     4.203093e+10                                   1.449998e+09              1.474993e+10                      None
1                     4.022758e+10                                   8.321428e+08              1.375000e+10                      None

  取得子公司及其他营业单位支付的现金净额（OBTAIN_SUBSIDIARY_OTHER） 增加质押和定期存款所支付的现金（ADD_PLEDGE_TIMEDEPOSITS）  支付其他与投资活动有关的现金（PAY_OTHER_INVEST） 投资活动现金流出的其他项目（INVEST_OUTFLOW_OTHER）  \
0                                         None                                     None                        5847362.29                                None
1                                         None                                     None                        4889633.13                                None

   投资活动现金流出的平衡项目（INVEST_OUTFLOW_BALANCE）  投资活动现金流出小计（TOTAL_INVEST_OUTFLOW） 投资活动产生的现金流量净额其他项目（INVEST_NETCASH_OTHER）  投资活动产生的现金流量净额平衡项目（INVEST_NETCASH_BALANCE）  \
0                                    0.0                      1.620578e+10                                    None                                        0.0
1                                    0.0                      1.458703e+10                                    None                                        0.0

   投资活动产生的现金流量净额（NETCASH_INVEST） 吸收投资收到的现金（ACCEPT_INVEST_CASH） 其中:子公司吸收少数股东投资收到的现金（SUBSIDIARY_ACCEPT_INVEST） 取得借款收到的现金（RECEIVE_LOAN_CASH）  \
0                   2.582516e+10                          None                                          None                         None
1                   2.564054e+10                          None                                          None                         None

  发行债券收到的现金（ISSUE_BOND） 收到的其他与筹资活动有关的现金（RECEIVE_OTHER_FINANCE） 筹资活动现金流入的其他项目（FINANCE_INFLOW_OTHER） 筹资活动现金流入的平衡项目（FINANCE_INFLOW_BALANCE）  \
0                  None                                   None                                None                                  None
1                  None                                   None                                None                                  None

  筹资活动现金流入小计（TOTAL_FINANCE_INFLOW） 偿还债务所支付的现金（PAY_DEBT_CASH）  分配股利、利润或偿付利息支付的现金（ASSIGN_DIVIDEND_PORFIT）  其中:子公司支付给少数股东的股利、利润（SUBSIDIARY_PAY_DIVIDEND）  \
0                             None                      None                               3.740547e+10                                  2.372900e+09
1                             None                      None                               3.504415e+10                                  1.157154e+07

  购买子公司少数股权而支付的现金（BUY_SUBSIDIARY_EQUITY）  支付的其他与筹资活动有关的现金（PAY_OTHER_FINANCE） 其中:子公司减资支付给少数股东的现金（SUBSIDIARY_REDUCE_CASH） 筹资活动现金流出的其他项目（FINANCE_OUTFLOW_OTHER）  \
0                                   None                        2.910685e+09                                       None                                 None
1                                   None                        2.900152e+09                                       None                                 None

   筹资活动现金流出的平衡项目（FINANCE_OUTFLOW_BALANCE）  筹资活动现金流出小计（TOTAL_FINANCE_OUTFLOW） 筹资活动产生的现金流量净额其他项目（FINANCE_NETCASH_OTHER）  \
0                                     0.0                       4.031616e+10                                     None
1                                     0.0                       3.794430e+10                                     None

   筹资活动产生的现金流量净额平衡项目（FINANCE_NETCASH_BALANCE）  筹资活动产生的现金流量净额（NETCASH_FINANCE）  汇率变动对现金及现金等价物的影响（RATE_CHANGE_EFFECT） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHER）  \
0                                         0.0                   -4.031616e+10                           -2482575.87                            None
1                                         0.0                   -3.794430e+10                           -1509802.64                            None

   现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCE）  现金及现金等价物净增加额（CCE_ADD）  加:期初现金及现金等价物余额（BEGIN_CCE） 期末现金及现金等价物余额其他项目（END_CCE_OTHER）  期末现金及现金等价物余额平衡项目（END_CCE_BALANCE）  \
0                                0.0           6.956549e+10               1.264256e+11                            None                                0.0
1                                0.0           5.838549e+10               1.264256e+11                            None                                0.0

   期末现金及现金等价物余额（END_CCE）  净利润（NETPROFIT） 资产减值准备（ASSET_IMPAIRMENT）  固定资产和投资性房地产折旧（FA_IR_DEPR）  其中:固定资产折旧、油气资产折耗、生产性生物资产折旧（OILGAS_BIOLOGY_DEPR）  \
0           1.959911e+11            None                     None                       None                                             None
1           1.848111e+11    4.603333e+10                     None               1.019596e+09                                     1.019596e+09

  投资性房地产折旧（IR_DEPR）  无形资产摊销（IA_AMORTIZE）  长期待摊费用摊销（LPE_AMORTIZE） 递延收益摊销（DEFER_INCOME_AMORTIZE） 待摊费用的减少（PREPAID_EXPENSE_REDUCE） 预提费用的增加（ACCRUED_EXPENSE_ADD）  \
0              None                 None                    None                          None                            None                         None
1              None         1.530743e+08              8786972.11                          None                            None                         None

   处置固定资产、无形资产和其他长期资产的损失（DISPOSAL_LONGASSET_LOSS）  固定资产报废损失（FA_SCRAP_LOSS）  公允价值变动损失（FAIRVALUE_CHANGE_LOSS）  财务费用（FINANCE_EXPENSE）  投资损失（INVEST_LOSS）  \
0                                            None                     None                             None                   None               None
1                                      -139731.04               2003901.73                     -22082651.62            21034591.16        -1013870.58

   递延所得税（DEFER_TAX）  其中:递延所得税资产减少（DT_ASSET_REDUCE）  递延所得税负债增加（DT_LIAB_ADD） 预计负债的增加（PREDICT_LIAB_ADD）  存货的减少（INVENTORY_REDUCE）  \
0              None                           None                    None                      None                     None
1      1.610205e+08                   1.655790e+08             -4558513.32                      None             1.102134e+08

   经营性应收项目的减少（OPERATE_RECE_REDUCE）  经营性应付项目的增加（OPERATE_PAYABLE_ADD） 其他（OTHER） 经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHERNOTE）  \
0                             None                             None      None                                         None
1                     2.612658e+10                    -2.915112e+09      None                                         None

   经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCENOTE）  经营活动产生的现金流量净额（NETCASH_OPERATENOTE） 债务转为资本（DEBT_TRANSFER_CAPITAL） 一年内到期的可转换公司债券（CONVERT_BOND_1YEAR）  \
0                                            None                                None                          None                              None
1                                             0.0                        7.069075e+10                          None                              None

  融资租入固定资产（FINLEASE_OBTAIN_FA） 不涉及现金收支的投资和筹资活动金额其他项目（UNINVOLVE_INVESTFIN_OTHER）  现金的期末余额（END_CASH）  减:现金的期初余额（BEGIN_CASH） 加:现金等价物的期末余额（END_CASH_EQUIVALENTS）  \
0                         None                                             None               None                   None                               None
1                         None                                             None       1.848111e+11           1.179526e+11                               None

   减:现金等价物的期初余额（BEGIN_CASH_EQUIVALENTS） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHERNOTE） 现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCENOTE）  现金及现金等价物的净增加额（CCE_ADDNOTE）  \
0                                  None                                None                                  None                        None
1                          8.472980e+09                                None                                  None                5.838549e+10

   销售商品、提供劳务收到的现金（SALES_SERVICES_YOY）  客户存款和同业存放款项净增加额（DEPOSIT_INTERBANK_ADD_YOY） 向中央银行借款净增加额（LOAN_PBC_ADD_YOY） 向其他金融机构拆入资金净增加额（OFI_BF_ADD_YOY）  \
0                            3.408728                                   91.051681                          None                            None
1                            3.507415                                  393.365945                          None                            None

  收到原保险合同保费取得的现金（RECEIVE_ORIGIC_PREMIUM_YOY） 收到再保险业务现金净额（RECEIVE_REINSURE_NET_YOY） 保户储金及投资款净增加额（INSURED_INVEST_ADD_YOY） 处置交易性金融资产净增加额（DISPOSAL_TFA_ADD_YOY）  \
0                                       None                                  None                                 None                                None
1                                       None                                  None                                 None                                None

   收取利息、手续费及佣金的现金（RECEIVE_INTEREST_COMMISSION_YOY） 拆入资金净增加额（BORROW_FUND_ADD_YOY） 发放贷款及垫款的净减少额（LOAN_ADVANCE_REDUCE_YOY） 回购业务资金净增加额（REPO_BUSINESS_ADD_YOY）  \
0                                         4.702556                          None                                  None                              None
1                                        -2.056568                          None                                  None                              None

  收到的税收返还（RECEIVE_TAX_REFUND_YOY）  收到其他与经营活动有关的现金（RECEIVE_OTHER_OPERATE_YOY） 经营活动现金流入的其他项目（OPERATE_INFLOW_OTHER_YOY）  \
0                            None                                 -13.254312                                    None
1                            None                                 -49.536626                                    None

  经营活动现金流入的平衡项目（OPERATE_INFLOW_BALANCE_YOY）  经营活动现金流入小计（TOTAL_OPERATE_INFLOW_YOY）  购买商品、接受劳务支付的现金（BUY_SERVICES_YOY）  客户贷款及垫款净增加额（LOAN_ADVANCE_ADD_YOY）  \
0                                      None                              8.871913                         10.815318                        -428.117225
1                                      None                             11.472355                          0.705234                        -359.468874

   存放中央银行和同业款项净增加额（PBC_INTERBANK_ADD_YOY） 支付原保险合同赔付等款项的现金（PAY_ORIGIC_COMPENSATE_YOY）  支付利息、手续费及佣金的现金（PAY_INTEREST_COMMISSION_YOY）  \
0                             -281.617857                                       None                                    15.791860
1                             -186.165971                                       None                                    63.835313

  支付保单红利的现金（PAY_POLICY_BONUS_YOY）  支付给职工以及为职工支付的现金（PAY_STAFF_CASH_YOY）  支付的各项税费（PAY_ALL_TAX_YOY）  支付其他与经营活动有关的现金（PAY_OTHER_OPERATE_YOY）  \
0                            None                             3.367316                  0.690647                             -13.796109
1                            None                             3.314368                  1.423817                              -7.392424

   经营活动现金流出的其他项目（OPERATE_OUTFLOW_OTHER_YOY） 经营活动现金流出的平衡项目（OPERATE_OUTFLOW_BALANCE_YOY）  经营活动现金流出小计（TOTAL_OPERATE_OUTFLOW_YOY）  \
0                                109.523810                                       None                             -34.232211
1                                 57.142857                                       None                             -54.578932

  经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHER_YOY） 经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCE_YOY）  经营活动产生的现金流量净额（NETCASH_OPERATE_YOY）  \
0                                         None                                           None                          120.068108
1                                         None                                           None                          438.840013

   收回投资收到的现金（WITHDRAW_INVEST_YOY）  取得投资收益收到的现金（RECEIVE_INVEST_INCOME_YOY）  处置固定资产、无形资产和其他长期资产收回的现金净额（DISPOSAL_LONG_ASSET_YOY）  \
0                      219.616036                               65.198777                                           10.025735
1                     2880.079052                              244.568012                                          -12.587648

  处置子公司及其他营业单位收到的现金（DISPOSAL_SUBSIDIARY_OTHER_YOY） 减少质押和定期存款所收到的现金（REDUCE_PLEDGE_TIMEDEPOSITS_YOY）  收到的其他与投资活动有关的现金（RECEIVE_OTHER_INVEST_YOY）  \
0                                             None                                            None                                 -50.512376
1                                             None                                            None                                 417.047185

  投资活动现金流入的其他项目（INVEST_INFLOW_OTHER_YOY） 投资活动现金流入的平衡项目（INVEST_INFLOW_BALANCE_YOY）  投资活动现金流入小计（TOTAL_INVEST_INFLOW_YOY）  \
0                                   None                                     None                           218.171889
1                                   None                                     None                          2804.407072

   购建固定资产、无形资产和其他长期资产支付的现金（CONSTRUCT_LONG_ASSET_YOY）  投资支付的现金（INVEST_PAY_CASH_YOY） 质押贷款净增加额（PLEDGE_LOAN_ADD_YOY）  \
0                                         -36.483316                     -9.763348                          None
1                                         -47.860593                  13650.000000                          None

  取得子公司及其他营业单位支付的现金净额（OBTAIN_SUBSIDIARY_OTHER_YOY） 增加质押和定期存款所支付的现金（ADD_PLEDGE_TIMEDEPOSITS_YOY）  支付其他与投资活动有关的现金（PAY_OTHER_INVEST_YOY）  \
0                                             None                                         None                             21.598851
1                                             None                                         None                             43.470641

  投资活动现金流出的其他项目（INVEST_OUTFLOW_OTHER_YOY） 投资活动现金流出的平衡项目（INVEST_OUTFLOW_BALANCE_YOY）  投资活动现金流出小计（TOTAL_INVEST_OUTFLOW_YOY）  \
0                                    None                                      None                            -13.028820
1                                    None                                      None                            758.361702

  投资活动产生的现金流量净额其他项目（INVEST_NETCASH_OTHER_YOY） 投资活动产生的现金流量净额平衡项目（INVEST_NETCASH_BALANCE_YOY）  投资活动产生的现金流量净额（NETCASH_INVEST_YOY）  \
0                                        None                                          None                         576.182999
1                                        None                                          None                        8256.661338

  吸收投资收到的现金（ACCEPT_INVEST_CASH_YOY） 其中:子公司吸收少数股东投资收到的现金（SUBSIDIARY_ACCEPT_INVEST_YOY） 取得借款收到的现金（RECEIVE_LOAN_CASH_YOY） 发行债券收到的现金（ISSUE_BOND_YOY）  \
0                              None                                              None                             None                      None
1                              None                                              None                             None                      None

  收到的其他与筹资活动有关的现金（RECEIVE_OTHER_FINANCE_YOY） 筹资活动现金流入的其他项目（FINANCE_INFLOW_OTHER_YOY） 筹资活动现金流入的平衡项目（FINANCE_INFLOW_BALANCE_YOY）  \
0                                       None                                    None                                      None
1                                       None                                    None                                      None

  筹资活动现金流入小计（TOTAL_FINANCE_INFLOW_YOY） 偿还债务所支付的现金（PAY_DEBT_CASH_YOY）  分配股利、利润或偿付利息支付的现金（ASSIGN_DIVIDEND_PORFIT_YOY）  \
0                                 None                          None                                       0.518316
1                                 None                          None                                       1.075776

   其中:子公司支付给少数股东的股利、利润（SUBSIDIARY_PAY_DIVIDEND_YOY） 购买子公司少数股权而支付的现金（BUY_SUBSIDIARY_EQUITY_YOY）  支付的其他与筹资活动有关的现金（PAY_OTHER_FINANCE_YOY）  \
0                                         -6.631448                                       None                              -51.739599
1                                              None                                       None                              -44.459110

  其中:子公司减资支付给少数股东的现金（SUBSIDIARY_REDUCE_CASH_YOY） 筹资活动现金流出的其他项目（FINANCE_OUTFLOW_OTHER_YOY） 筹资活动现金流出的平衡项目（FINANCE_OUTFLOW_BALANCE_YOY）  \
0                                           None                                     None                                       None
1                                           None                                     None                                       None

   筹资活动现金流出小计（TOTAL_FINANCE_OUTFLOW_YOY） 筹资活动产生的现金流量净额其他项目（FINANCE_NETCASH_OTHER_YOY） 筹资活动产生的现金流量净额平衡项目（FINANCE_NETCASH_BALANCE_YOY）  \
0                              -6.770089                                         None                                           None
1                              -4.884378                                         None                                           None

   筹资活动产生的现金流量净额（NETCASH_FINANCE_YOY）  汇率变动对现金及现金等价物的影响（RATE_CHANGE_EFFECT_YOY） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHER_YOY） 现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCE_YOY）  \
0                            6.770089                               -190.521336                                None                                  None
1                            4.884378                               -146.073228                                None                                  None

   现金及现金等价物净增加额（CCE_ADD_YOY）  加:期初现金及现金等价物余额（BEGIN_CCE_YOY） 期末现金及现金等价物余额其他项目（END_CCE_OTHER_YOY） 期末现金及现金等价物余额平衡项目（END_CCE_BALANCE_YOY）  \
0                 764.577513                     -25.618907                                None                                  None
1                 315.565294                     -25.618907                                None                                  None

   期末现金及现金等价物余额（END_CCE_YOY）  净利润（NETPROFIT_YOY） 资产减值准备（ASSET_IMPAIRMENT_YOY）  固定资产和投资性房地产折旧（FA_IR_DEPR_YOY）  \
0                  22.876538                None                         None                           None
1                  29.342307           -2.028981                         None                       8.386533

   其中:固定资产折旧、油气资产折耗、生产性生物资产折旧（OILGAS_BIOLOGY_DEPR_YOY） 投资性房地产折旧（IR_DEPR_YOY）  无形资产摊销（IA_AMORTIZE_YOY）  长期待摊费用摊销（LPE_AMORTIZE_YOY）  \
0                                                 None                  None                     None                        None
1                                             8.386533                  None                 9.598232                   -16.79392

  递延收益摊销（DEFER_INCOME_AMORTIZE_YOY） 待摊费用的减少（PREPAID_EXPENSE_REDUCE_YOY） 预提费用的增加（ACCRUED_EXPENSE_ADD_YOY）  处置固定资产、无形资产和其他长期资产的损失（DISPOSAL_LONGASSET_LOSS_YOY）  \
0                              None                                None                             None                                                None
1                              None                                None                             None                                           72.704807

   固定资产报废损失（FA_SCRAP_LOSS_YOY）  公允价值变动损失（FAIRVALUE_CHANGE_LOSS_YOY）  财务费用（FINANCE_EXPENSE_YOY）  投资损失（INVEST_LOSS_YOY）  递延所得税（DEFER_TAX_YOY）  \
0                         None                                 None                       None                   None                  None
1                     17.21598                         -1156.121163                 381.382559            -1613.62453            194.240976

   其中:递延所得税资产减少（DT_ASSET_REDUCE_YOY）  递延所得税负债增加（DT_LIAB_ADD_YOY） 预计负债的增加（PREDICT_LIAB_ADD_YOY）  存货的减少（INVENTORY_REDUCE_YOY）  \
0                               None                        None                          None                         None
1                         223.892479                   87.750224                          None                   117.537431

   经营性应收项目的减少（OPERATE_RECE_REDUCE_YOY）  经营性应付项目的增加（OPERATE_PAYABLE_ADD_YOY） 其他（OTHER_YOY） 经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHERNOTE_YOY）  \
0                                 None                                 None          None                                             None
1                           226.342618                            78.415511          None                                             None

  经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCENOTE_YOY）  经营活动产生的现金流量净额（NETCASH_OPERATENOTE_YOY） 债务转为资本（DEBT_TRANSFER_CAPITAL_YOY）  \
0                                               None                                    None                              None
1                                               None                              438.840013                              None

  一年内到期的可转换公司债券（CONVERT_BOND_1YEAR_YOY） 融资租入固定资产（FINLEASE_OBTAIN_FA_YOY） 不涉及现金收支的投资和筹资活动金额其他项目（UNINVOLVE_INVESTFIN_OTHER_YOY）  现金的期末余额（END_CASH_YOY）  \
0                                  None                             None                                                 None                   None
1                                  None                             None                                                 None              37.508978

   减:现金的期初余额（BEGIN_CASH_YOY） 加:现金等价物的期末余额（END_CASH_EQUIVALENTS_YOY）  减:现金等价物的期初余额（BEGIN_CASH_EQUIVALENTS_YOY） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHERNOTE_YOY）  \
0                       None                                   None                                      None                                    None
1                 -28.208094                                   None                                 49.378894                                    None

  现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCENOTE_YOY）  现金及现金等价物的净增加额（CCE_ADDNOTE_YOY） 审计意见(境内) 审计意见(境外) 少数股东损益（MINORITY_INTEREST） 少数股东损益（MINORITY_INTEREST_YOY）  \
0                                      None                            None     None     None                      None                          None
1                                      None                      315.565294     None     None                      None                          None

   上游列名 USERIGHT_ASSET_AMORTIZE（未核实）  上游列名 USERIGHT_ASSET_AMORTIZE_YOY（未核实） 客户存款和同业及其他金融机构存放款项净增加额（DEPOSIT_IOFI_OTHER） 其中:客户存款净增加额（CUSTOMER_DEPOSIT_ADD）  \
0                               None                                   None                                       None                              None
1                        25933200.71                               -0.45956                                       None                              None

  其中:同业及其他金融机构存放款项净增加额（IOFI_ADD） 存放中央银行和同业款项及其他金融机构净减少额（PBC_IOFI_REDUCE） 其中:存放中央银行款项净减少额（DEPOSIT_PBC_REDUCE） 其中:存放同业及其他金融机构款项净减少额（DEPOSIT_IOFI_REDUCE）  \
0                           None                                    None                                None                                      None
1                           None                                    None                                None                                      None

  拆入资金及卖出回购金融资产款净增加额（BORROW_REPO_ADD） 其中:卖出回购金融资产款净增加额（SELL_REPO_ADD） 拆出资金及买入返售金融资产净减少额（LEND_RESALE_REDUCE） 其中:拆出资金净减少额（LEND_FUND_REDUCE）  \
0                                None                            None                                  None                          None
1                                None                            None                                  None                          None

  其中:买入返售金融资产净减少额（BUY_RESALE_REDUCE） 存款证净额（NET_CD） 交易性金融负债净增加额（TRADE_FINLIAB_ADD） 交易性金融资产净减少额（TRADE_FINASSET_REDUCE） 其中:收取利息的现金（RECEIVE_INTEREST）  \
0                               None          None                           None                               None                         None
1                               None          None                           None                               None                         None

  其中:收取手续费及佣金的现金（RECEIVE_COMMISSION） 处置抵债资产收到的现金（DISPOSAL_MORTGAGE_ASSET） 收回的已于以前年度核销的贷款（WITHDRAW_WRITEOFF_LOAN） 向中央银行借款净减少额（LOAN_PBC_REDUCE）  \
0                               None                                 None                                   None                         None
1                               None                                 None                                   None                         None

  存放中央银行和同业及其他金融机构款项净增加额（PBC_IOFI_ADD） 其中:存放中央银行款项净增加额（DEPOSIT_PBC_ADD） 其中:存放同业及其他金融机构款项净增加额（DEPOSIT_IOFI_ADD） 同业及其他机构存放款减少净额（INTERBANK_OTHER_REDUCE）  \
0                                 None                             None                                   None                                   None
1                                 None                             None                                   None                                   None

  已发行存款证净减少额（ISSUED_CD_REDUCE） 拆出资金及买入返售金融资产净增加额（LEND_RESALE_ADD） 其中:拆出资金净增加额（LEND_FUND_ADD） 其中:买入返售金融资产净增加额（BUY_RESALE_ADD）  \
0                         None                               None                       None                            None
1                         None                               None                       None                            None

  拆入资金及卖出回购金融资产款净减少额（BORROW_REPO_REDUCE） 其中:拆入资金净减少额（BORROW_FUND_REDUCE） 其中:卖出回购金融资产净减少额（SELL_REPO_REDUCE） 交易性金融资产净增加额（TRADE_FINASSET_ADD）  \
0                                   None                            None                              None                            None
1                                   None                            None                              None                            None

  交易性金融负债净减少额（TRADE_FINLIAB_REDUCE） 其中:支付利息的现金（PAY_INTEREST） 其中:支付手续费及佣金的现金（PAY_COMMISSION） 购买融资租赁资产支付的现金（BUY_FIN_LEASE） 应收账款净增加额（ACCOUNTS_RECE_ADD）  \
0                              None                     None                           None                         None                        None
1                              None                     None                           None                         None                        None

  其中:分得股利或利润所收到的现金（RECEIVE_DIVIDEND_PROFIT） 处置子公司、联营企业及合营企业投资及其他企业收到的现金（DISPOSAL_SUBSIDIARY_JOINT） 其中:发行次级债券所收到的现金（ISSUE_SUBBOND）  \
0                                      None                                                   None                           None
1                                      None                                                   None                           None

  其中:发行其他债券所收到的现金（ISSUE_OTHER_BOND） 发行存款证（ISSUE_CD） 增加股本所收到的现金（RECEIVE_ADD_EQUITY） 偿付债券利息支付的现金（PAY_BOND_INTEREST） 股份发行支付的费用（ISSUE_SHARES_EXPENSE）  \
0                              None            None                           None                           None                            None
1                              None            None                           None                           None                            None

  计提投资减值准备（PROVISION_INVEST_IMPAIRMENT） 转回投资减值准备（TRANSFER_INVEST_IMPAIRMENT） 计提贷款减值准备（PROVISION_LOAN_IMPAIRMENT） 计提其他资产减值准备（OTHER_ASSET_IMPAIRMENT）  \
0                                  None                                 None                                None                               None
1                                  None                                 None                                None                               None

  计提预计负债（PROVISION_PREDICT_LIAB） 固定资产折旧（FIXED_ASSET_DEPR） 无形资产及长期待摊费用等摊销（IA_LPE_AMORTIZE） 长期资产摊销（LONGASSET_AMORTIZE） 收到已核销款项（RECEIVE_WRITEOFF）  \
0                           None                     None                            None                       None                      None
1                           None                     None                            None                       None                      None

  汇兑损失（EXCHANGE_LOSS） 发行债券利息支出（BOND_INTEREST_EXPENSE） 贷款的减少（LOAN_REDUCE） 存款的增加（DEPOSIT_ADD） 拆借款项的净增加（LEND_ADD） 金融性资产的减少（FINASSET_REDUCE）  \
0                None                            None               None               None               None                      None
1                None                            None               None               None               None                      None

  金融性负债的增加（FINLIAB_ADD） 经营活动产生的现金流量净额其他项目（FBOPERATE_NETCASH_OTHER） 经营活动产生的现金流量净额平衡项目（FBOPERATE_NETCASH_BALANCE） 经营活动产生的现金流量净额（FBNETCASH_OPERATE）  \
0                  None                                       None                                         None                             None
1                  None                                       None                                         None                             None

  现金及现金等价物净增加额其他项目（FBCCE_ADD_OTHER） 现金及现金等价物净增加额平衡项目（FBCCE_ADD_BALANCE） 现金及现金等价物的净增加额（FBCCE_ADD） 信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME）  \
0                              None                                None                     None                                None
1                              None                                None                     None                                None

  客户存款和同业及其他金融机构存放款项净增加额（DEPOSIT_IOFI_OTHER_YOY） 其中:客户存款净增加额（CUSTOMER_DEPOSIT_ADD_YOY） 其中:同业及其他金融机构存放款项净增加额（IOFI_ADD_YOY）  \
0                                           None                                  None                               None
1                                           None                                  None                               None

  存放中央银行和同业款项及其他金融机构净减少额（PBC_IOFI_REDUCE_YOY） 其中:存放中央银行款项净减少额（DEPOSIT_PBC_REDUCE_YOY） 其中:存放同业及其他金融机构款项净减少额（DEPOSIT_IOFI_REDUCE_YOY）  \
0                                        None                                    None                                          None
1                                        None                                    None                                          None

  拆入资金及卖出回购金融资产款净增加额（BORROW_REPO_ADD_YOY） 其中:卖出回购金融资产款净增加额（SELL_REPO_ADD_YOY） 拆出资金及买入返售金融资产净减少额（LEND_RESALE_REDUCE_YOY） 其中:拆出资金净减少额（LEND_FUND_REDUCE_YOY）  \
0                                    None                                None                                      None                              None
1                                    None                                None                                      None                              None

  其中:买入返售金融资产净减少额（BUY_RESALE_REDUCE_YOY） 存款证净额（NET_CD_YOY） 交易性金融负债净增加额（TRADE_FINLIAB_ADD_YOY） 交易性金融资产净减少额（TRADE_FINASSET_REDUCE_YOY）  \
0                                   None              None                               None                                   None
1                                   None              None                               None                                   None

  其中:收取利息的现金（RECEIVE_INTEREST_YOY） 其中:收取手续费及佣金的现金（RECEIVE_COMMISSION_YOY） 处置抵债资产收到的现金（DISPOSAL_MORTGAGE_ASSET_YOY） 收回的已于以前年度核销的贷款（WITHDRAW_WRITEOFF_LOAN_YOY）  \
0                             None                                   None                                     None                                       None
1                             None                                   None                                     None                                       None

  向中央银行借款净减少额（LOAN_PBC_REDUCE_YOY） 存放中央银行和同业及其他金融机构款项净增加额（PBC_IOFI_ADD_YOY） 其中:存放中央银行款项净增加额（DEPOSIT_PBC_ADD_YOY） 其中:存放同业及其他金融机构款项净增加额（DEPOSIT_IOFI_ADD_YOY）  \
0                             None                                     None                                 None                                       None
1                             None                                     None                                 None                                       None

  同业及其他机构存放款减少净额（INTERBANK_OTHER_REDUCE_YOY） 已发行存款证净减少额（ISSUED_CD_REDUCE_YOY） 拆出资金及买入返售金融资产净增加额（LEND_RESALE_ADD_YOY） 其中:拆出资金净增加额（LEND_FUND_ADD_YOY）  \
0                                       None                             None                                   None                           None
1                                       None                             None                                   None                           None

  其中:买入返售金融资产净增加额（BUY_RESALE_ADD_YOY） 拆入资金及卖出回购金融资产款净减少额（BORROW_REPO_REDUCE_YOY） 其中:拆入资金净减少额（BORROW_FUND_REDUCE_YOY） 其中:卖出回购金融资产净减少额（SELL_REPO_REDUCE_YOY）  \
0                                None                                       None                                None                                  None
1                                None                                       None                                None                                  None

  交易性金融资产净增加额（TRADE_FINASSET_ADD_YOY） 交易性金融负债净减少额（TRADE_FINLIAB_REDUCE_YOY） 其中:支付利息的现金（PAY_INTEREST_YOY） 其中:支付手续费及佣金的现金（PAY_COMMISSION_YOY）  \
0                                None                                  None                         None                               None
1                                None                                  None                         None                               None

  购买融资租赁资产支付的现金（BUY_FIN_LEASE_YOY） 应收账款净增加额（ACCOUNTS_RECE_ADD_YOY） 其中:分得股利或利润所收到的现金（RECEIVE_DIVIDEND_PROFIT_YOY）  \
0                             None                            None                                          None
1                             None                            None                                          None

  处置子公司、联营企业及合营企业投资及其他企业收到的现金（DISPOSAL_SUBSIDIARY_JOINT_YOY） 其中:发行次级债券所收到的现金（ISSUE_SUBBOND_YOY） 其中:发行其他债券所收到的现金（ISSUE_OTHER_BOND_YOY） 发行存款证（ISSUE_CD_YOY）  \
0                                                       None                               None                                  None                None
1                                                       None                               None                                  None                None

  增加股本所收到的现金（RECEIVE_ADD_EQUITY_YOY） 偿付债券利息支付的现金（PAY_BOND_INTEREST_YOY） 股份发行支付的费用（ISSUE_SHARES_EXPENSE_YOY） 计提投资减值准备（PROVISION_INVEST_IMPAIRMENT_YOY）  \
0                               None                               None                                None                                      None
1                               None                               None                                None                                      None

  转回投资减值准备（TRANSFER_INVEST_IMPAIRMENT_YOY） 计提贷款减值准备（PROVISION_LOAN_IMPAIRMENT_YOY） 计提其他资产减值准备（OTHER_ASSET_IMPAIRMENT_YOY） 计提预计负债（PROVISION_PREDICT_LIAB_YOY）  \
0                                     None                                    None                                   None                               None
1                                     None                                    None                                   None                               None

  固定资产折旧（FIXED_ASSET_DEPR_YOY） 无形资产及长期待摊费用等摊销（IA_LPE_AMORTIZE_YOY） 长期资产摊销（LONGASSET_AMORTIZE_YOY） 收到已核销款项（RECEIVE_WRITEOFF_YOY） 汇兑损失（EXCHANGE_LOSS_YOY）  \
0                         None                                None                           None                          None                    None
1                         None                                None                           None                          None                    None

  发行债券利息支出（BOND_INTEREST_EXPENSE_YOY） 贷款的减少（LOAN_REDUCE_YOY） 存款的增加（DEPOSIT_ADD_YOY） 拆借款项的净增加（LEND_ADD_YOY） 金融性资产的减少（FINASSET_REDUCE_YOY）  \
0                                None                   None                   None                   None                          None
1                                None                   None                   None                   None                          None

  金融性负债的增加（FINLIAB_ADD_YOY） 经营活动产生的现金流量净额其他项目（FBOPERATE_NETCASH_OTHER_YOY） 经营活动产生的现金流量净额平衡项目（FBOPERATE_NETCASH_BALANCE_YOY）  \
0                      None                                           None                                             None
1                      None                                           None                                             None

  经营活动产生的现金流量净额（FBNETCASH_OPERATE_YOY） 现金及现金等价物净增加额其他项目（FBCCE_ADD_OTHER_YOY） 现金及现金等价物净增加额平衡项目（FBCCE_ADD_BALANCE_YOY） 现金及现金等价物的净增加额（FBCCE_ADD_YOY）  \
0                                 None                                  None                                    None                         None
1                                 None                                  None                                    None                         None

  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_YOY） 购买、处置或发行其他金融工具净增加额（OTHERFINTOOL_ADD） 承销证券收到的现金净额（UNDERWRITE_SECURITY） 代理买卖证券收到的现金净额（RECEIVE_AGENT_TRADE）  \
0                                    None                                 None                             None                               None
1                                    None                                 None                             None                               None

  买入返售金融资产收到的现金（RECEIVE_BUY_RESALE） 代理承销证券收到的现金净额（RECEIVE_AGENT_UNDERWRITE） 客户交易结算资金增加（TRADE_SETTLE_ADD） 直接投资经营资金增加（DIRECT_INVEST_ADD）  \
0                              None                                    None                         None                          None
1                              None                                    None                         None                          None

  买入返售金融资产支付的现金净额（PAY_BUY_RESALE） 处置交易性金融资产的净减少额（DISPOSAL_TFA_REDUCE） 购买、处置或发行其他金融工具净减少额（OTHERFINTOOL_REDUCE） 客户交易结算资金减少（TRADE_SETTLE_REDUCE）  \
0                            None                                None                                    None                            None
1                            None                                None                                    None                            None

  直接投资经营资金减少（DIRECT_INVEST_REDUCE） 回购业务资金净减少额（REPO_BUSINESS_REDUCE） 代理买卖证券支付的现金净额（净减少额）（PAY_AGENT_TRADE） 处置可供出售金融资产净增加额（DISPOSAL_AFA_ADD）  \
0                             None                             None                                 None                             None
1                             None                             None                                 None                             None

  处置可供出售金融资产净减少额（DISPOSAL_AFA_REDUCE） 可供出售金融资产的减少（AFA_REDUCE） 购买、处置或发行其他金融工具净增加额（OTHERFINTOOL_ADD_YOY） 承销证券收到的现金净额（UNDERWRITE_SECURITY_YOY）  \
0                                None                    None                                     None                                 None
1                                None                    None                                     None                                 None

  代理买卖证券收到的现金净额（RECEIVE_AGENT_TRADE_YOY） 买入返售金融资产收到的现金（RECEIVE_BUY_RESALE_YOY） 代理承销证券收到的现金净额（RECEIVE_AGENT_UNDERWRITE_YOY） 客户交易结算资金增加（TRADE_SETTLE_ADD_YOY）  \
0                                   None                                  None                                        None                             None
1                                   None                                  None                                        None                             None

  直接投资经营资金增加（DIRECT_INVEST_ADD_YOY） 买入返售金融资产支付的现金净额（PAY_BUY_RESALE_YOY） 处置交易性金融资产的净减少额（DISPOSAL_TFA_REDUCE_YOY） 购买、处置或发行其他金融工具净减少额（OTHERFINTOOL_REDUCE_YOY）  \
0                              None                                None                                    None                                        None
1                              None                                None                                    None                                        None

  客户交易结算资金减少（TRADE_SETTLE_REDUCE_YOY） 直接投资经营资金减少（DIRECT_INVEST_REDUCE_YOY） 回购业务资金净减少额（REPO_BUSINESS_REDUCE_YOY） 代理买卖证券支付的现金净额（净减少额）（PAY_AGENT_TRADE_YOY）  \
0                                None                                 None                                 None                                     None
1                                None                                 None                                 None                                     None

  处置可供出售金融资产净增加额（DISPOSAL_AFA_ADD_YOY） 处置可供出售金融资产净减少额（DISPOSAL_AFA_REDUCE_YOY） 可供出售金融资产的减少（AFA_REDUCE_YOY） 收到交易性金融资产现金净额（RECEIVE_TRADE_FINASSET）  \
0                                 None                                    None                        None                                  None
1                                 None                                    None                        None                                  None

  银行业务及证券业务拆借资金净增加额（BANKSECURITY_LEND_ADD） 存放中央银行和同业款项净减少额（PBC_INTERBANK_REDUCE） 银行及证券业务卖出回购资金净增加额（BANKSECURITY_REPO_ADD）  \
0                                     None                                  None                                     None
1                                     None                                  None                                     None

  银行及证券业务买入返售资金净减少额（BANKSECURITY_RESALE_REDUCE） 支付再保险业务现金净额（PAY_REINSURE） 银行业务及证券业务拆借资金净减少额（BANKSECURITY_LEND_REDUCE）  \
0                                          None                      None                                        None
1                                          None                      None                                        None

  银行业务及证券业务买入返售资金净增加额（BANKSECURITY_RESALE_ADD） 银行业务及证券业务卖出回购资金净减少额（BANKSECURITY_REPO_REDUCE） 保户储金及投资款净减少额（INSURED_INVEST_REDUCE）  \
0                                         None                                          None                                None
1                                         None                                          None                                None

  支付交易性金融资产现金净额（PAY_TRADE_FINASSET） 保户质押贷款净增加额（INSURED_PLA） 收购子公司及其他营业单位支付的现金净额（PURCHASE_SUBSIDIARY_OTHER） 处置子公司及其他营业单位流出的现金净额（DISPOSAL_SUBSIDIARY_OUTFLOW）  \
0                              None                    None                                           None                                             None
1                              None                    None                                           None                                             None

  收到卖出回购金融资产款现金净额（RECEIVE_SELL_REPO） 支付卖出回购金融资产款现金净额（PAY_SELL_REPO） 提取保险责任准备金（EXTRACT_INSURANCE_RESERVE） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE）  \
0                               None                           None                                 None                                   None
1                               None                           None                                 None                                   None

  经营活动产生的现金流量净额其他项目（FB_OPERATE_NETCASH_OTHER） 经营活动产生的现金流量净额平衡项目（FB_OPERATE_NETCASH_BALANCE） 经营活动产生的现金流量净额（FB_NETCASH_OPERATE）  \
0                                        None                                          None                              None
1                                        None                                          None                              None

  现金及现金等价物净增加额其他项目（FB_CCE_ADD_OTHER） 现金及现金等价物净增加额平衡项目（FB_CCE_ADD_BALANCE） 现金及现金等价物的净增加额（FB_CCE_ADD） 收到交易性金融资产现金净额（RECEIVE_TRADE_FINASSET_YOY）  \
0                               None                                 None                      None                                      None
1                               None                                 None                      None                                      None

  银行业务及证券业务拆借资金净增加额（BANKSECURITY_LEND_ADD_YOY） 存放中央银行和同业款项净减少额（PBC_INTERBANK_REDUCE_YOY） 银行及证券业务卖出回购资金净增加额（BANKSECURITY_REPO_ADD_YOY）  \
0                                         None                                      None                                         None
1                                         None                                      None                                         None

  银行及证券业务买入返售资金净减少额（BANKSECURITY_RESALE_REDUCE_YOY） 支付再保险业务现金净额（PAY_REINSURE_YOY） 银行业务及证券业务拆借资金净减少额（BANKSECURITY_LEND_REDUCE_YOY）  \
0                                              None                          None                                            None
1                                              None                          None                                            None

  银行业务及证券业务买入返售资金净增加额（BANKSECURITY_RESALE_ADD_YOY） 银行业务及证券业务卖出回购资金净减少额（BANKSECURITY_REPO_REDUCE_YOY） 保户储金及投资款净减少额（INSURED_INVEST_REDUCE_YOY）  \
0                                             None                                              None                                    None
1                                             None                                              None                                    None

  支付交易性金融资产现金净额（PAY_TRADE_FINASSET_YOY） 保户质押贷款净增加额（INSURED_PLA_YOY） 收购子公司及其他营业单位支付的现金净额（PURCHASE_SUBSIDIARY_OTHER_YOY）  \
0                                  None                        None                                               None
1                                  None                        None                                               None

  处置子公司及其他营业单位流出的现金净额（DISPOSAL_SUBSIDIARY_OUTFLOW_YOY） 收到卖出回购金融资产款现金净额（RECEIVE_SELL_REPO_YOY） 支付卖出回购金融资产款现金净额（PAY_SELL_REPO_YOY）  \
0                                                 None                                   None                               None
1                                                 None                                   None                               None

  提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_YOY） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_YOY） 经营活动产生的现金流量净额其他项目（FB_OPERATE_NETCASH_OTHER_YOY）  \
0                                     None                                       None                                            None
1                                     None                                       None                                            None

  经营活动产生的现金流量净额平衡项目（FB_OPERATE_NETCASH_BALANCE_YOY） 经营活动产生的现金流量净额（FB_NETCASH_OPERATE_YOY） 现金及现金等价物净增加额其他项目（FB_CCE_ADD_OTHER_YOY）  \
0                                              None                                  None                                   None
1                                              None                                  None                                   None

  现金及现金等价物净增加额平衡项目（FB_CCE_ADD_BALANCE_YOY） 现金及现金等价物的净增加额（FB_CCE_ADD_YOY）
0                                     None                          None
1                                     None                          None

完整现金流量表（yearly）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型   报告期名称     证券类型代码        公告日期        更新日期   币种  销售商品、提供劳务收到的现金（SALES_SERVICES）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2025-12-31   年报  2025年报  058001001  2026-04-17  2026-04-17  CNY                    1.839904e+11
1  600519.SH  600519  贵州茅台  10002602   通用  2024-12-31   年报  2024年报  058001001  2025-04-03  2026-04-17  CNY                    1.826452e+11

   客户存款和同业存放款项净增加额（DEPOSIT_INTERBANK_ADD） 向中央银行借款净增加额（LOAN_PBC_ADD） 向其他金融机构拆入资金净增加额（OFI_BF_ADD） 收到原保险合同保费取得的现金（RECEIVE_ORIGIC_PREMIUM）  \
0                           -5.099272e+09                      None                        None                                   None
1                            1.106021e+10                      None                        None                                   None

  收到再保险业务现金净额（RECEIVE_REINSURE_NET） 保户储金及投资款净增加额（INSURED_INVEST_ADD） 处置交易性金融资产净增加额（DISPOSAL_TFA_ADD）  收取利息、手续费及佣金的现金（RECEIVE_INTEREST_COMMISSION）  \
0                              None                             None                            None                                 2.525372e+09
1                              None                             None                            None                                 3.122828e+09

  拆入资金净增加额（BORROW_FUND_ADD） 发放贷款及垫款的净减少额（LOAN_ADVANCE_REDUCE） 回购业务资金净增加额（REPO_BUSINESS_ADD） 收到的税收返还（RECEIVE_TAX_REFUND）  \
0                      None                              None                          None                        None
1                      None                              None                          None                        None

   收到其他与经营活动有关的现金（RECEIVE_OTHER_OPERATE） 经营活动现金流入的其他项目（OPERATE_INFLOW_OTHER）  经营活动现金流入的平衡项目（OPERATE_INFLOW_BALANCE）  经营活动现金流入小计（TOTAL_OPERATE_INFLOW）  \
0                           4.712295e+09                                None                                    0.0                      1.861288e+11
1                           3.258098e+09                                None                                    0.0                      2.000863e+11

   购买商品、接受劳务支付的现金（BUY_SERVICES）  客户贷款及垫款净增加额（LOAN_ADVANCE_ADD）  存放中央银行和同业款项净增加额（PBC_INTERBANK_ADD） 支付原保险合同赔付等款项的现金（PAY_ORIGIC_COMPENSATE）  \
0                  1.145014e+10                  -8.481135e+08                        1.284727e+10                                   None
1                  1.082487e+10                   2.623769e+08                       -4.585246e+09                                   None

   支付利息、手续费及佣金的现金（PAY_INTEREST_COMMISSION） 支付保单红利的现金（PAY_POLICY_BONUS）  支付给职工以及为职工支付的现金（PAY_STAFF_CASH）  支付的各项税费（PAY_ALL_TAX）  \
0                             1.410826e+08                        None                     1.547346e+10          7.743060e+10
1                             9.706175e+07                        None                     1.535254e+10          7.705562e+10

   支付其他与经营活动有关的现金（PAY_OTHER_OPERATE）  经营活动现金流出的其他项目（OPERATE_OUTFLOW_OTHER）  经营活动现金流出的平衡项目（OPERATE_OUTFLOW_BALANCE）  经营活动现金流出小计（TOTAL_OPERATE_OUTFLOW）  \
0                       9.012158e+09                          -900000000.0                                     0.0                       1.246066e+11
1                       9.015413e+09                          -400000000.0                                     0.0                       1.076226e+11

  经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHER）  经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCE）  经营活动产生的现金流量净额（NETCASH_OPERATE）  收回投资收到的现金（WITHDRAW_INVEST）  \
0                                     None                                         0.0                    6.152220e+10                3.345514e+10
1                                     None                                         0.0                    9.246369e+10                8.550000e+09

   取得投资收益收到的现金（RECEIVE_INVEST_INCOME）  处置固定资产、无形资产和其他长期资产收回的现金净额（DISPOSAL_LONG_ASSET） 处置子公司及其他营业单位收到的现金（DISPOSAL_SUBSIDIARY_OTHER）  \
0                        1.116837e+08                                       155949.50                                         None
1                        9.238215e+07                                       715708.44                                         None

  减少质押和定期存款所收到的现金（REDUCE_PLEDGE_TIMEDEPOSITS）  收到的其他与投资活动有关的现金（RECEIVE_OTHER_INVEST） 投资活动现金流入的其他项目（INVEST_INFLOW_OTHER）  投资活动现金流入的平衡项目（INVEST_INFLOW_BALANCE）  \
0                                        None                            24750303.39                               None                                   0.0
1                                        None                             5532536.42                               None                                   0.0

   投资活动现金流入小计（TOTAL_INVEST_INFLOW）  购建固定资产、无形资产和其他长期资产支付的现金（CONSTRUCT_LONG_ASSET）  投资支付的现金（INVEST_PAY_CASH） 质押贷款净增加额（PLEDGE_LOAN_ADD）  \
0                     3.359173e+10                                   3.127595e+09              6.209700e+10                      None
1                     8.648630e+09                                   4.678712e+09              5.745136e+09                      None

  取得子公司及其他营业单位支付的现金净额（OBTAIN_SUBSIDIARY_OTHER） 增加质押和定期存款所支付的现金（ADD_PLEDGE_TIMEDEPOSITS）  支付其他与投资活动有关的现金（PAY_OTHER_INVEST） 投资活动现金流出的其他项目（INVEST_OUTFLOW_OTHER）  \
0                                         None                                     None                        9029941.27                                None
1                                         None                                     None                        9984973.67                                None

   投资活动现金流出的平衡项目（INVEST_OUTFLOW_BALANCE）  投资活动现金流出小计（TOTAL_INVEST_OUTFLOW） 投资活动产生的现金流量净额其他项目（INVEST_NETCASH_OTHER）  投资活动产生的现金流量净额平衡项目（INVEST_NETCASH_BALANCE）  \
0                                    0.0                      6.523362e+10                                    None                                        0.0
1                                    0.0                      1.043383e+10                                    None                                        0.0

   投资活动产生的现金流量净额（NETCASH_INVEST） 吸收投资收到的现金（ACCEPT_INVEST_CASH） 其中:子公司吸收少数股东投资收到的现金（SUBSIDIARY_ACCEPT_INVEST） 取得借款收到的现金（RECEIVE_LOAN_CASH）  \
0                  -3.164190e+10                          None                                          None                         None
1                  -1.785203e+09                          None                                          None                         None

  发行债券收到的现金（ISSUE_BOND） 收到的其他与筹资活动有关的现金（RECEIVE_OTHER_FINANCE） 筹资活动现金流入的其他项目（FINANCE_INFLOW_OTHER） 筹资活动现金流入的平衡项目（FINANCE_INFLOW_BALANCE）  \
0                  None                                   None                                None                                  None
1                  None                                   None                                None                                  None

  筹资活动现金流入小计（TOTAL_FINANCE_INFLOW） 偿还债务所支付的现金（PAY_DEBT_CASH）  分配股利、利润或偿付利息支付的现金（ASSIGN_DIVIDEND_PORFIT）  其中:子公司支付给少数股东的股利、利润（SUBSIDIARY_PAY_DIVIDEND）  \
0                             None                      None                               6.724173e+10                                  2.569934e+09
1                             None                      None                               7.095103e+10                                  2.164149e+09

  购买子公司少数股权而支付的现金（BUY_SUBSIDIARY_EQUITY）  支付的其他与筹资活动有关的现金（PAY_OTHER_FINANCE） 其中:子公司减资支付给少数股东的现金（SUBSIDIARY_REDUCE_CASH） 筹资活动现金流出的其他项目（FINANCE_OUTFLOW_OTHER）  \
0                                   None                        6.185348e+09                                       None                                 None
1                                   None                        1.164788e+08                                       None                                 None

   筹资活动现金流出的平衡项目（FINANCE_OUTFLOW_BALANCE）  筹资活动现金流出小计（TOTAL_FINANCE_OUTFLOW） 筹资活动产生的现金流量净额其他项目（FINANCE_NETCASH_OTHER）  \
0                                     0.0                       7.342708e+10                                     None
1                                     0.0                       7.106751e+10                                     None

   筹资活动产生的现金流量净额平衡项目（FINANCE_NETCASH_BALANCE）  筹资活动产生的现金流量净额（NETCASH_FINANCE）  汇率变动对现金及现金等价物的影响（RATE_CHANGE_EFFECT） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHER）  \
0                                         0.0                   -7.342708e+10                            2295358.30                            None
1                                         0.0                   -7.106751e+10                           -1082747.55                            None

   现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCE）  现金及现金等价物净增加额（CCE_ADD）  加:期初现金及现金等价物余额（BEGIN_CCE） 期末现金及现金等价物余额其他项目（END_CCE_OTHER）  期末现金及现金等价物余额平衡项目（END_CCE_BALANCE）  \
0                                0.0          -4.354448e+10               1.699701e+11                            None                                0.0
1                                0.0           1.960990e+10               1.503602e+11                            None                                0.0

   期末现金及现金等价物余额（END_CCE）  净利润（NETPROFIT） 资产减值准备（ASSET_IMPAIRMENT）  固定资产和投资性房地产折旧（FA_IR_DEPR）  其中:固定资产折旧、油气资产折耗、生产性生物资产折旧（OILGAS_BIOLOGY_DEPR）  \
0           1.264256e+11    8.531032e+10                     None               1.893338e+09                                     1.893338e+09
1           1.699701e+11    8.933473e+10                     None               1.721165e+09                                     1.721165e+09

  投资性房地产折旧（IR_DEPR）  无形资产摊销（IA_AMORTIZE）  长期待摊费用摊销（LPE_AMORTIZE） 递延收益摊销（DEFER_INCOME_AMORTIZE） 待摊费用的减少（PREPAID_EXPENSE_REDUCE） 预提费用的增加（ACCRUED_EXPENSE_ADD）  \
0              None         2.896137e+08             20637734.49                          None                            None                         None
1              None         2.491701e+08             20191550.34                          None                            None                         None

   处置固定资产、无形资产和其他长期资产的损失（DISPOSAL_LONGASSET_LOSS）  固定资产报废损失（FA_SCRAP_LOSS）  公允价值变动损失（FAIRVALUE_CHANGE_LOSS）  财务费用（FINANCE_EXPENSE）  投资损失（INVEST_LOSS）  \
0                                     -3106625.19               5491211.47                     -76162597.66            28734948.29         -561176.14
1                                      -388852.05               7287333.87                     -60980724.35            14474584.09        -9130340.37

   递延所得税（DEFER_TAX）  其中:递延所得税资产减少（DT_ASSET_REDUCE）  递延所得税负债增加（DT_LIAB_ADD） 预计负债的增加（PREDICT_LIAB_ADD）  存货的减少（INVENTORY_REDUCE）  \
0     -1.110222e+09                  -1.082462e+09            -27759411.59                      None            -7.084137e+09
1     -8.496947e+08                  -8.741194e+08             24424701.19                      None            -7.908100e+09

   经营性应收项目的减少（OPERATE_RECE_REDUCE）  经营性应付项目的增加（OPERATE_PAYABLE_ADD） 其他（OTHER） 经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHERNOTE）  \
0                    -1.098388e+10                    -6.806428e+09      None                                         None
1                     1.761269e+09                     8.065960e+09      None                                         None

   经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCENOTE）  经营活动产生的现金流量净额（NETCASH_OPERATENOTE） 债务转为资本（DEBT_TRANSFER_CAPITAL） 一年内到期的可转换公司债券（CONVERT_BOND_1YEAR）  \
0                                             0.0                        6.152220e+10                          None                              None
1                                             0.0                        9.246369e+10                          None                              None

  融资租入固定资产（FINLEASE_OBTAIN_FA） 不涉及现金收支的投资和筹资活动金额其他项目（UNINVOLVE_INVESTFIN_OTHER）  现金的期末余额（END_CASH）  减:现金的期初余额（BEGIN_CASH）  加:现金等价物的期末余额（END_CASH_EQUIVALENTS）  \
0                         None                                             None       1.179526e+11           1.642979e+11                        8.472980e+09
1                         None                                             None       1.642979e+11           1.473602e+11                        5.672140e+09

   减:现金等价物的期初余额（BEGIN_CASH_EQUIVALENTS） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHERNOTE） 现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCENOTE）  现金及现金等价物的净增加额（CCE_ADDNOTE）  \
0                          5.672140e+09                                None                                  None               -4.354448e+10
1                          3.000000e+09                                None                                  None                1.960990e+10

   销售商品、提供劳务收到的现金（SALES_SERVICES_YOY）  客户存款和同业存放款项净增加额（DEPOSIT_INTERBANK_ADD_YOY） 向中央银行借款净增加额（LOAN_PBC_ADD_YOY） 向其他金融机构拆入资金净增加额（OFI_BF_ADD_YOY）  \
0                            0.736510                                 -146.104675                          None                            None
1                           11.573185                                 1465.081681                          None                            None

  收到原保险合同保费取得的现金（RECEIVE_ORIGIC_PREMIUM_YOY） 收到再保险业务现金净额（RECEIVE_REINSURE_NET_YOY） 保户储金及投资款净增加额（INSURED_INVEST_ADD_YOY） 处置交易性金融资产净增加额（DISPOSAL_TFA_ADD_YOY）  \
0                                       None                                  None                                 None                                None
1                                       None                                  None                                 None                                None

   收取利息、手续费及佣金的现金（RECEIVE_INTEREST_COMMISSION_YOY） 拆入资金净增加额（BORROW_FUND_ADD_YOY） 发放贷款及垫款的净减少额（LOAN_ADVANCE_REDUCE_YOY） 回购业务资金净增加额（REPO_BUSINESS_ADD_YOY）  \
0                                       -19.131884                          None                                  None                              None
1                                         3.446478                          None                                  None                              None

  收到的税收返还（RECEIVE_TAX_REFUND_YOY）  收到其他与经营活动有关的现金（RECEIVE_OTHER_OPERATE_YOY） 经营活动现金流入的其他项目（OPERATE_INFLOW_OTHER_YOY）  \
0                            None                                  44.633330                                    None
1                            None                                  38.867215                                    None

  经营活动现金流入的平衡项目（OPERATE_INFLOW_BALANCE_YOY）  经营活动现金流入小计（TOTAL_OPERATE_INFLOW_YOY）  购买商品、接受劳务支付的现金（BUY_SERVICES_YOY）  客户贷款及垫款净增加额（LOAN_ADVANCE_ADD_YOY）  \
0                                      None                             -6.975757                          5.776231                        -423.242423
1                                      None                             18.917681                         -1.855046                         112.786834

   存放中央银行和同业款项净增加额（PBC_INTERBANK_ADD_YOY） 支付原保险合同赔付等款项的现金（PAY_ORIGIC_COMPENSATE_YOY）  支付利息、手续费及佣金的现金（PAY_INTEREST_COMMISSION_YOY）  \
0                              380.187080                                       None                                    45.353478
1                             -392.053225                                       None                                   -32.075322

  支付保单红利的现金（PAY_POLICY_BONUS_YOY）  支付给职工以及为职工支付的现金（PAY_STAFF_CASH_YOY）  支付的各项税费（PAY_ALL_TAX_YOY）  支付其他与经营活动有关的现金（PAY_OTHER_OPERATE_YOY）  \
0                            None                             0.787607                  0.486631                              -0.036100
1                            None                            10.886350                 15.554302                              13.491219

   经营活动现金流出的其他项目（OPERATE_OUTFLOW_OTHER_YOY） 经营活动现金流出的平衡项目（OPERATE_OUTFLOW_BALANCE_YOY）  经营活动现金流出小计（TOTAL_OPERATE_OUTFLOW_YOY）  \
0                                    -125.0                                       None                              15.781021
1                                    -116.0                                       None                               5.862237

  经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHER_YOY） 经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCE_YOY）  经营活动产生的现金流量净额（NETCASH_OPERATE_YOY）  \
0                                         None                                           None                          -33.463391
1                                         None                                           None                           38.848450

   收回投资收到的现金（WITHDRAW_INVEST_YOY）  取得投资收益收到的现金（RECEIVE_INVEST_INCOME_YOY）  处置固定资产、无形资产和其他长期资产收回的现金净额（DISPOSAL_LONG_ASSET_YOY）  \
0                      291.288140                               20.893110                                          -78.210471
1                       13.245824                              -34.348043                                          -97.131240

  处置子公司及其他营业单位收到的现金（DISPOSAL_SUBSIDIARY_OTHER_YOY） 减少质押和定期存款所收到的现金（REDUCE_PLEDGE_TIMEDEPOSITS_YOY）  收到的其他与投资活动有关的现金（RECEIVE_OTHER_INVEST_YOY）  \
0                                             None                                            None                                 347.359068
1                                             None                                            None                                  20.118815

  投资活动现金流入的其他项目（INVEST_INFLOW_OTHER_YOY） 投资活动现金流入的平衡项目（INVEST_INFLOW_BALANCE_YOY）  投资活动现金流入小计（TOTAL_INVEST_INFLOW_YOY）  \
0                                   None                                     None                           288.405151
1                                   None                                     None                            12.025749

   购建固定资产、无形资产和其他长期资产支付的现金（CONSTRUCT_LONG_ASSET_YOY）  投资支付的现金（INVEST_PAY_CASH_YOY） 质押贷款净增加额（PLEDGE_LOAN_ADD_YOY）  \
0                                         -33.152652                    980.862141                          None
1                                          78.593436                    -61.228283                          None

  取得子公司及其他营业单位支付的现金净额（OBTAIN_SUBSIDIARY_OTHER_YOY） 增加质押和定期存款所支付的现金（ADD_PLEDGE_TIMEDEPOSITS_YOY）  支付其他与投资活动有关的现金（PAY_OTHER_INVEST_YOY）  \
0                                             None                                         None                             -9.564696
1                                             None                                         None                             42.198272

  投资活动现金流出的其他项目（INVEST_OUTFLOW_OTHER_YOY） 投资活动现金流出的平衡项目（INVEST_OUTFLOW_BALANCE_YOY）  投资活动现金流出小计（TOTAL_INVEST_OUTFLOW_YOY）  \
0                                    None                                      None                            525.212467
1                                    None                                      None                            -40.188856

  投资活动产生的现金流量净额其他项目（INVEST_NETCASH_OTHER_YOY） 投资活动产生的现金流量净额平衡项目（INVEST_NETCASH_BALANCE_YOY）  投资活动产生的现金流量净额（NETCASH_INVEST_YOY）  \
0                                        None                                          None                       -1672.454197
1                                        None                                          None                          81.642054

  吸收投资收到的现金（ACCEPT_INVEST_CASH_YOY） 其中:子公司吸收少数股东投资收到的现金（SUBSIDIARY_ACCEPT_INVEST_YOY） 取得借款收到的现金（RECEIVE_LOAN_CASH_YOY） 发行债券收到的现金（ISSUE_BOND_YOY）  \
0                              None                                              None                             None                      None
1                              None                                              None                             None                      None

  收到的其他与筹资活动有关的现金（RECEIVE_OTHER_FINANCE_YOY） 筹资活动现金流入的其他项目（FINANCE_INFLOW_OTHER_YOY） 筹资活动现金流入的平衡项目（FINANCE_INFLOW_BALANCE_YOY）  \
0                                       None                                    None                                      None
1                                       None                                    None                                      None

  筹资活动现金流入小计（TOTAL_FINANCE_INFLOW_YOY） 偿还债务所支付的现金（PAY_DEBT_CASH_YOY）  分配股利、利润或偿付利息支付的现金（ASSIGN_DIVIDEND_PORFIT_YOY）  \
0                                 None                          None                                      -5.227964
1                                 None                          None                                      20.757868

   其中:子公司支付给少数股东的股利、利润（SUBSIDIARY_PAY_DIVIDEND_YOY） 购买子公司少数股权而支付的现金（BUY_SUBSIDIARY_EQUITY_YOY）  支付的其他与筹资活动有关的现金（PAY_OTHER_FINANCE_YOY）  \
0                                         18.750353                                       None                             5210.278631
1                                         -1.831764                                       None                              -13.279563

  其中:子公司减资支付给少数股东的现金（SUBSIDIARY_REDUCE_CASH_YOY） 筹资活动现金流出的其他项目（FINANCE_OUTFLOW_OTHER_YOY） 筹资活动现金流出的平衡项目（FINANCE_OUTFLOW_BALANCE_YOY）  \
0                                           None                                     None                                       None
1                                           None                                     None                                       None

   筹资活动现金流出小计（TOTAL_FINANCE_OUTFLOW_YOY） 筹资活动产生的现金流量净额其他项目（FINANCE_NETCASH_OTHER_YOY） 筹资活动产生的现金流量净额平衡项目（FINANCE_NETCASH_BALANCE_YOY）  \
0                               3.320188                                         None                                           None
1                              20.680235                                         None                                           None

   筹资活动产生的现金流量净额（NETCASH_FINANCE_YOY）  汇率变动对现金及现金等价物的影响（RATE_CHANGE_EFFECT_YOY） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHER_YOY） 现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCE_YOY）  \
0                           -3.320188                                311.993858                                None                                  None
1                          -20.680235                               -163.014345                                None                                  None

   现金及现金等价物净增加额（CCE_ADD_YOY）  加:期初现金及现金等价物余额（BEGIN_CCE_YOY） 期末现金及现金等价物余额其他项目（END_CCE_OTHER_YOY） 期末现金及现金等价物余额平衡项目（END_CCE_BALANCE_YOY）  \
0                -322.053550                      13.041950                                None                                  None
1                1071.484482                      -1.324693                                None                                  None

   期末现金及现金等价物余额（END_CCE_YOY）  净利润（NETPROFIT_YOY） 资产减值准备（ASSET_IMPAIRMENT_YOY）  固定资产和投资性房地产折旧（FA_IR_DEPR_YOY）  \
0                 -25.618907           -4.504859                         None                      10.003280
1                  13.041950           15.238683                         None                       4.222787

   其中:固定资产折旧、油气资产折耗、生产性生物资产折旧（OILGAS_BIOLOGY_DEPR_YOY） 投资性房地产折旧（IR_DEPR_YOY）  无形资产摊销（IA_AMORTIZE_YOY）  长期待摊费用摊销（LPE_AMORTIZE_YOY）  \
0                                            10.003280                  None                16.231334                    2.209757
1                                             4.222787                  None                26.702954                   19.571375

  递延收益摊销（DEFER_INCOME_AMORTIZE_YOY） 待摊费用的减少（PREPAID_EXPENSE_REDUCE_YOY） 预提费用的增加（ACCRUED_EXPENSE_ADD_YOY）  处置固定资产、无形资产和其他长期资产的损失（DISPOSAL_LONGASSET_LOSS_YOY）  \
0                              None                                None                             None                                         -698.922158
1                              None                                None                             None                                         -181.055260

   固定资产报废损失（FA_SCRAP_LOSS_YOY）  公允价值变动损失（FAIRVALUE_CHANGE_LOSS_YOY）  财务费用（FINANCE_EXPENSE_YOY）  投资损失（INVEST_LOSS_YOY）  递延所得税（DEFER_TAX_YOY）  \
0                   -24.647181                           -24.896184                  98.520027              93.853722            -30.661241
1                   546.458560                         -1834.690668                  14.653546              73.166552             25.111953

   其中:递延所得税资产减少（DT_ASSET_REDUCE_YOY）  递延所得税负债增加（DT_LIAB_ADD_YOY） 预计负债的增加（PREDICT_LIAB_ADD_YOY）  存货的减少（INVENTORY_REDUCE_YOY）  \
0                         -23.834596                 -213.653024                          None                    10.419234
1                          16.824591                  129.186464                          None                    -3.906145

   经营性应收项目的减少（OPERATE_RECE_REDUCE_YOY）  经营性应付项目的增加（OPERATE_PAYABLE_ADD_YOY） 其他（OTHER_YOY） 经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHERNOTE_YOY）  \
0                          -723.634550                          -184.384601          None                                             None
1                           150.828352                          1463.631205          None                                             None

  经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCENOTE_YOY）  经营活动产生的现金流量净额（NETCASH_OPERATENOTE_YOY） 债务转为资本（DEBT_TRANSFER_CAPITAL_YOY）  \
0                                               None                              -33.463391                              None
1                                               None                               38.848450                              None

  一年内到期的可转换公司债券（CONVERT_BOND_1YEAR_YOY） 融资租入固定资产（FINLEASE_OBTAIN_FA_YOY） 不涉及现金收支的投资和筹资活动金额其他项目（UNINVOLVE_INVESTFIN_OTHER_YOY）  现金的期末余额（END_CASH_YOY）  \
0                                  None                             None                                                 None             -28.208094
1                                  None                             None                                                 None              11.494122

   减:现金的期初余额（BEGIN_CASH_YOY）  加:现金等价物的期末余额（END_CASH_EQUIVALENTS_YOY）  减:现金等价物的期初余额（BEGIN_CASH_EQUIVALENTS_YOY） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHERNOTE_YOY）  \
0                  11.494122                               49.378894                                 89.071333                                    None
1                  -3.293471                               89.071333                                      None                                    None

  现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCENOTE_YOY）  现金及现金等价物的净增加额（CCE_ADDNOTE_YOY） 审计意见(境内) 审计意见(境外) 少数股东损益（MINORITY_INTEREST） 少数股东损益（MINORITY_INTEREST_YOY）  \
0                                      None                     -322.053550     None     None                      None                          None
1                                      None                     1071.484482     None     None                      None                          None

   上游列名 USERIGHT_ASSET_AMORTIZE（未核实）  上游列名 USERIGHT_ASSET_AMORTIZE_YOY（未核实） 客户存款和同业及其他金融机构存放款项净增加额（DEPOSIT_IOFI_OTHER） 其中:客户存款净增加额（CUSTOMER_DEPOSIT_ADD）  \
0                        55797324.89                             -40.950637                                       None                              None
1                        94492678.29                              30.435768                                       None                              None

  其中:同业及其他金融机构存放款项净增加额（IOFI_ADD） 存放中央银行和同业款项及其他金融机构净减少额（PBC_IOFI_REDUCE） 其中:存放中央银行款项净减少额（DEPOSIT_PBC_REDUCE） 其中:存放同业及其他金融机构款项净减少额（DEPOSIT_IOFI_REDUCE）  \
0                           None                                    None                                None                                      None
1                           None                                    None                                None                                      None

  拆入资金及卖出回购金融资产款净增加额（BORROW_REPO_ADD） 其中:卖出回购金融资产款净增加额（SELL_REPO_ADD） 拆出资金及买入返售金融资产净减少额（LEND_RESALE_REDUCE） 其中:拆出资金净减少额（LEND_FUND_REDUCE）  \
0                                None                            None                                  None                          None
1                                None                            None                                  None                          None

  其中:买入返售金融资产净减少额（BUY_RESALE_REDUCE） 存款证净额（NET_CD） 交易性金融负债净增加额（TRADE_FINLIAB_ADD） 交易性金融资产净减少额（TRADE_FINASSET_REDUCE） 其中:收取利息的现金（RECEIVE_INTEREST）  \
0                               None          None                           None                               None                         None
1                               None          None                           None                               None                         None

  其中:收取手续费及佣金的现金（RECEIVE_COMMISSION） 处置抵债资产收到的现金（DISPOSAL_MORTGAGE_ASSET） 收回的已于以前年度核销的贷款（WITHDRAW_WRITEOFF_LOAN） 向中央银行借款净减少额（LOAN_PBC_REDUCE）  \
0                               None                                 None                                   None                         None
1                               None                                 None                                   None                         None

  存放中央银行和同业及其他金融机构款项净增加额（PBC_IOFI_ADD） 其中:存放中央银行款项净增加额（DEPOSIT_PBC_ADD） 其中:存放同业及其他金融机构款项净增加额（DEPOSIT_IOFI_ADD） 同业及其他机构存放款减少净额（INTERBANK_OTHER_REDUCE）  \
0                                 None                             None                                   None                                   None
1                                 None                             None                                   None                                   None

  已发行存款证净减少额（ISSUED_CD_REDUCE） 拆出资金及买入返售金融资产净增加额（LEND_RESALE_ADD） 其中:拆出资金净增加额（LEND_FUND_ADD） 其中:买入返售金融资产净增加额（BUY_RESALE_ADD）  \
0                         None                               None                       None                            None
1                         None                               None                       None                            None

  拆入资金及卖出回购金融资产款净减少额（BORROW_REPO_REDUCE） 其中:拆入资金净减少额（BORROW_FUND_REDUCE） 其中:卖出回购金融资产净减少额（SELL_REPO_REDUCE） 交易性金融资产净增加额（TRADE_FINASSET_ADD）  \
0                                   None                            None                              None                            None
1                                   None                            None                              None                            None

  交易性金融负债净减少额（TRADE_FINLIAB_REDUCE） 其中:支付利息的现金（PAY_INTEREST） 其中:支付手续费及佣金的现金（PAY_COMMISSION） 购买融资租赁资产支付的现金（BUY_FIN_LEASE） 应收账款净增加额（ACCOUNTS_RECE_ADD）  \
0                              None                     None                           None                         None                        None
1                              None                     None                           None                         None                        None

  其中:分得股利或利润所收到的现金（RECEIVE_DIVIDEND_PROFIT） 处置子公司、联营企业及合营企业投资及其他企业收到的现金（DISPOSAL_SUBSIDIARY_JOINT） 其中:发行次级债券所收到的现金（ISSUE_SUBBOND）  \
0                                      None                                                   None                           None
1                                      None                                                   None                           None

  其中:发行其他债券所收到的现金（ISSUE_OTHER_BOND） 发行存款证（ISSUE_CD） 增加股本所收到的现金（RECEIVE_ADD_EQUITY） 偿付债券利息支付的现金（PAY_BOND_INTEREST） 股份发行支付的费用（ISSUE_SHARES_EXPENSE）  \
0                              None            None                           None                           None                            None
1                              None            None                           None                           None                            None

  计提投资减值准备（PROVISION_INVEST_IMPAIRMENT） 转回投资减值准备（TRANSFER_INVEST_IMPAIRMENT） 计提贷款减值准备（PROVISION_LOAN_IMPAIRMENT） 计提其他资产减值准备（OTHER_ASSET_IMPAIRMENT）  \
0                                  None                                 None                                None                               None
1                                  None                                 None                                None                               None

  计提预计负债（PROVISION_PREDICT_LIAB） 固定资产折旧（FIXED_ASSET_DEPR） 无形资产及长期待摊费用等摊销（IA_LPE_AMORTIZE） 长期资产摊销（LONGASSET_AMORTIZE） 收到已核销款项（RECEIVE_WRITEOFF）  \
0                           None                     None                            None                       None                      None
1                           None                     None                            None                       None                      None

  汇兑损失（EXCHANGE_LOSS） 发行债券利息支出（BOND_INTEREST_EXPENSE） 贷款的减少（LOAN_REDUCE） 存款的增加（DEPOSIT_ADD） 拆借款项的净增加（LEND_ADD） 金融性资产的减少（FINASSET_REDUCE）  \
0                None                            None               None               None               None                      None
1                None                            None               None               None               None                      None

  金融性负债的增加（FINLIAB_ADD） 经营活动产生的现金流量净额其他项目（FBOPERATE_NETCASH_OTHER） 经营活动产生的现金流量净额平衡项目（FBOPERATE_NETCASH_BALANCE） 经营活动产生的现金流量净额（FBNETCASH_OPERATE）  \
0                  None                                       None                                         None                             None
1                  None                                       None                                         None                             None

  现金及现金等价物净增加额其他项目（FBCCE_ADD_OTHER） 现金及现金等价物净增加额平衡项目（FBCCE_ADD_BALANCE） 现金及现金等价物的净增加额（FBCCE_ADD） 信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME）  \
0                              None                                None                     None                                None
1                              None                                None                     None                                None

  客户存款和同业及其他金融机构存放款项净增加额（DEPOSIT_IOFI_OTHER_YOY） 其中:客户存款净增加额（CUSTOMER_DEPOSIT_ADD_YOY） 其中:同业及其他金融机构存放款项净增加额（IOFI_ADD_YOY）  \
0                                           None                                  None                               None
1                                           None                                  None                               None

  存放中央银行和同业款项及其他金融机构净减少额（PBC_IOFI_REDUCE_YOY） 其中:存放中央银行款项净减少额（DEPOSIT_PBC_REDUCE_YOY） 其中:存放同业及其他金融机构款项净减少额（DEPOSIT_IOFI_REDUCE_YOY）  \
0                                        None                                    None                                          None
1                                        None                                    None                                          None

  拆入资金及卖出回购金融资产款净增加额（BORROW_REPO_ADD_YOY） 其中:卖出回购金融资产款净增加额（SELL_REPO_ADD_YOY） 拆出资金及买入返售金融资产净减少额（LEND_RESALE_REDUCE_YOY） 其中:拆出资金净减少额（LEND_FUND_REDUCE_YOY）  \
0                                    None                                None                                      None                              None
1                                    None                                None                                      None                              None

  其中:买入返售金融资产净减少额（BUY_RESALE_REDUCE_YOY） 存款证净额（NET_CD_YOY） 交易性金融负债净增加额（TRADE_FINLIAB_ADD_YOY） 交易性金融资产净减少额（TRADE_FINASSET_REDUCE_YOY）  \
0                                   None              None                               None                                   None
1                                   None              None                               None                                   None

  其中:收取利息的现金（RECEIVE_INTEREST_YOY） 其中:收取手续费及佣金的现金（RECEIVE_COMMISSION_YOY） 处置抵债资产收到的现金（DISPOSAL_MORTGAGE_ASSET_YOY） 收回的已于以前年度核销的贷款（WITHDRAW_WRITEOFF_LOAN_YOY）  \
0                             None                                   None                                     None                                       None
1                             None                                   None                                     None                                       None

  向中央银行借款净减少额（LOAN_PBC_REDUCE_YOY） 存放中央银行和同业及其他金融机构款项净增加额（PBC_IOFI_ADD_YOY） 其中:存放中央银行款项净增加额（DEPOSIT_PBC_ADD_YOY） 其中:存放同业及其他金融机构款项净增加额（DEPOSIT_IOFI_ADD_YOY）  \
0                             None                                     None                                 None                                       None
1                             None                                     None                                 None                                       None

  同业及其他机构存放款减少净额（INTERBANK_OTHER_REDUCE_YOY） 已发行存款证净减少额（ISSUED_CD_REDUCE_YOY） 拆出资金及买入返售金融资产净增加额（LEND_RESALE_ADD_YOY） 其中:拆出资金净增加额（LEND_FUND_ADD_YOY）  \
0                                       None                             None                                   None                           None
1                                       None                             None                                   None                           None

  其中:买入返售金融资产净增加额（BUY_RESALE_ADD_YOY） 拆入资金及卖出回购金融资产款净减少额（BORROW_REPO_REDUCE_YOY） 其中:拆入资金净减少额（BORROW_FUND_REDUCE_YOY） 其中:卖出回购金融资产净减少额（SELL_REPO_REDUCE_YOY）  \
0                                None                                       None                                None                                  None
1                                None                                       None                                None                                  None

  交易性金融资产净增加额（TRADE_FINASSET_ADD_YOY） 交易性金融负债净减少额（TRADE_FINLIAB_REDUCE_YOY） 其中:支付利息的现金（PAY_INTEREST_YOY） 其中:支付手续费及佣金的现金（PAY_COMMISSION_YOY）  \
0                                None                                  None                         None                               None
1                                None                                  None                         None                               None

  购买融资租赁资产支付的现金（BUY_FIN_LEASE_YOY） 应收账款净增加额（ACCOUNTS_RECE_ADD_YOY） 其中:分得股利或利润所收到的现金（RECEIVE_DIVIDEND_PROFIT_YOY）  \
0                             None                            None                                          None
1                             None                            None                                          None

  处置子公司、联营企业及合营企业投资及其他企业收到的现金（DISPOSAL_SUBSIDIARY_JOINT_YOY） 其中:发行次级债券所收到的现金（ISSUE_SUBBOND_YOY） 其中:发行其他债券所收到的现金（ISSUE_OTHER_BOND_YOY） 发行存款证（ISSUE_CD_YOY）  \
0                                                       None                               None                                  None                None
1                                                       None                               None                                  None                None

  增加股本所收到的现金（RECEIVE_ADD_EQUITY_YOY） 偿付债券利息支付的现金（PAY_BOND_INTEREST_YOY） 股份发行支付的费用（ISSUE_SHARES_EXPENSE_YOY） 计提投资减值准备（PROVISION_INVEST_IMPAIRMENT_YOY）  \
0                               None                               None                                None                                      None
1                               None                               None                                None                                      None

  转回投资减值准备（TRANSFER_INVEST_IMPAIRMENT_YOY） 计提贷款减值准备（PROVISION_LOAN_IMPAIRMENT_YOY） 计提其他资产减值准备（OTHER_ASSET_IMPAIRMENT_YOY） 计提预计负债（PROVISION_PREDICT_LIAB_YOY）  \
0                                     None                                    None                                   None                               None
1                                     None                                    None                                   None                               None

  固定资产折旧（FIXED_ASSET_DEPR_YOY） 无形资产及长期待摊费用等摊销（IA_LPE_AMORTIZE_YOY） 长期资产摊销（LONGASSET_AMORTIZE_YOY） 收到已核销款项（RECEIVE_WRITEOFF_YOY） 汇兑损失（EXCHANGE_LOSS_YOY）  \
0                         None                                None                           None                          None                    None
1                         None                                None                           None                          None                    None

  发行债券利息支出（BOND_INTEREST_EXPENSE_YOY） 贷款的减少（LOAN_REDUCE_YOY） 存款的增加（DEPOSIT_ADD_YOY） 拆借款项的净增加（LEND_ADD_YOY） 金融性资产的减少（FINASSET_REDUCE_YOY）  \
0                                None                   None                   None                   None                          None
1                                None                   None                   None                   None                          None

  金融性负债的增加（FINLIAB_ADD_YOY） 经营活动产生的现金流量净额其他项目（FBOPERATE_NETCASH_OTHER_YOY） 经营活动产生的现金流量净额平衡项目（FBOPERATE_NETCASH_BALANCE_YOY）  \
0                      None                                           None                                             None
1                      None                                           None                                             None

  经营活动产生的现金流量净额（FBNETCASH_OPERATE_YOY） 现金及现金等价物净增加额其他项目（FBCCE_ADD_OTHER_YOY） 现金及现金等价物净增加额平衡项目（FBCCE_ADD_BALANCE_YOY） 现金及现金等价物的净增加额（FBCCE_ADD_YOY）  \
0                                 None                                  None                                    None                         None
1                                 None                                  None                                    None                         None

  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_YOY） 购买、处置或发行其他金融工具净增加额（OTHERFINTOOL_ADD） 承销证券收到的现金净额（UNDERWRITE_SECURITY） 代理买卖证券收到的现金净额（RECEIVE_AGENT_TRADE）  \
0                                    None                                 None                             None                               None
1                                    None                                 None                             None                               None

  买入返售金融资产收到的现金（RECEIVE_BUY_RESALE） 代理承销证券收到的现金净额（RECEIVE_AGENT_UNDERWRITE） 客户交易结算资金增加（TRADE_SETTLE_ADD） 直接投资经营资金增加（DIRECT_INVEST_ADD）  \
0                              None                                    None                         None                          None
1                              None                                    None                         None                          None

  买入返售金融资产支付的现金净额（PAY_BUY_RESALE） 处置交易性金融资产的净减少额（DISPOSAL_TFA_REDUCE） 购买、处置或发行其他金融工具净减少额（OTHERFINTOOL_REDUCE） 客户交易结算资金减少（TRADE_SETTLE_REDUCE）  \
0                            None                                None                                    None                            None
1                            None                                None                                    None                            None

  直接投资经营资金减少（DIRECT_INVEST_REDUCE） 回购业务资金净减少额（REPO_BUSINESS_REDUCE） 代理买卖证券支付的现金净额（净减少额）（PAY_AGENT_TRADE） 处置可供出售金融资产净增加额（DISPOSAL_AFA_ADD）  \
0                             None                             None                                 None                             None
1                             None                             None                                 None                             None

  处置可供出售金融资产净减少额（DISPOSAL_AFA_REDUCE） 可供出售金融资产的减少（AFA_REDUCE） 购买、处置或发行其他金融工具净增加额（OTHERFINTOOL_ADD_YOY） 承销证券收到的现金净额（UNDERWRITE_SECURITY_YOY）  \
0                                None                    None                                     None                                 None
1                                None                    None                                     None                                 None

  代理买卖证券收到的现金净额（RECEIVE_AGENT_TRADE_YOY） 买入返售金融资产收到的现金（RECEIVE_BUY_RESALE_YOY） 代理承销证券收到的现金净额（RECEIVE_AGENT_UNDERWRITE_YOY） 客户交易结算资金增加（TRADE_SETTLE_ADD_YOY）  \
0                                   None                                  None                                        None                             None
1                                   None                                  None                                        None                             None

  直接投资经营资金增加（DIRECT_INVEST_ADD_YOY） 买入返售金融资产支付的现金净额（PAY_BUY_RESALE_YOY） 处置交易性金融资产的净减少额（DISPOSAL_TFA_REDUCE_YOY） 购买、处置或发行其他金融工具净减少额（OTHERFINTOOL_REDUCE_YOY）  \
0                              None                                None                                    None                                        None
1                              None                                None                                    None                                        None

  客户交易结算资金减少（TRADE_SETTLE_REDUCE_YOY） 直接投资经营资金减少（DIRECT_INVEST_REDUCE_YOY） 回购业务资金净减少额（REPO_BUSINESS_REDUCE_YOY） 代理买卖证券支付的现金净额（净减少额）（PAY_AGENT_TRADE_YOY）  \
0                                None                                 None                                 None                                     None
1                                None                                 None                                 None                                     None

  处置可供出售金融资产净增加额（DISPOSAL_AFA_ADD_YOY） 处置可供出售金融资产净减少额（DISPOSAL_AFA_REDUCE_YOY） 可供出售金融资产的减少（AFA_REDUCE_YOY） 收到交易性金融资产现金净额（RECEIVE_TRADE_FINASSET）  \
0                                 None                                    None                        None                                  None
1                                 None                                    None                        None                                  None

  银行业务及证券业务拆借资金净增加额（BANKSECURITY_LEND_ADD） 存放中央银行和同业款项净减少额（PBC_INTERBANK_REDUCE） 银行及证券业务卖出回购资金净增加额（BANKSECURITY_REPO_ADD）  \
0                                     None                                  None                                     None
1                                     None                                  None                                     None

  银行及证券业务买入返售资金净减少额（BANKSECURITY_RESALE_REDUCE） 支付再保险业务现金净额（PAY_REINSURE） 银行业务及证券业务拆借资金净减少额（BANKSECURITY_LEND_REDUCE）  \
0                                          None                      None                                        None
1                                          None                      None                                        None

  银行业务及证券业务买入返售资金净增加额（BANKSECURITY_RESALE_ADD） 银行业务及证券业务卖出回购资金净减少额（BANKSECURITY_REPO_REDUCE） 保户储金及投资款净减少额（INSURED_INVEST_REDUCE）  \
0                                         None                                          None                                None
1                                         None                                          None                                None

  支付交易性金融资产现金净额（PAY_TRADE_FINASSET） 保户质押贷款净增加额（INSURED_PLA） 收购子公司及其他营业单位支付的现金净额（PURCHASE_SUBSIDIARY_OTHER） 处置子公司及其他营业单位流出的现金净额（DISPOSAL_SUBSIDIARY_OUTFLOW）  \
0                              None                    None                                           None                                             None
1                              None                    None                                           None                                             None

  收到卖出回购金融资产款现金净额（RECEIVE_SELL_REPO） 支付卖出回购金融资产款现金净额（PAY_SELL_REPO） 提取保险责任准备金（EXTRACT_INSURANCE_RESERVE） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE）  \
0                               None                           None                                 None                                   None
1                               None                           None                                 None                                   None

  经营活动产生的现金流量净额其他项目（FB_OPERATE_NETCASH_OTHER） 经营活动产生的现金流量净额平衡项目（FB_OPERATE_NETCASH_BALANCE） 经营活动产生的现金流量净额（FB_NETCASH_OPERATE）  \
0                                        None                                          None                              None
1                                        None                                          None                              None

  现金及现金等价物净增加额其他项目（FB_CCE_ADD_OTHER） 现金及现金等价物净增加额平衡项目（FB_CCE_ADD_BALANCE） 现金及现金等价物的净增加额（FB_CCE_ADD） 收到交易性金融资产现金净额（RECEIVE_TRADE_FINASSET_YOY）  \
0                               None                                 None                      None                                      None
1                               None                                 None                      None                                      None

  银行业务及证券业务拆借资金净增加额（BANKSECURITY_LEND_ADD_YOY） 存放中央银行和同业款项净减少额（PBC_INTERBANK_REDUCE_YOY） 银行及证券业务卖出回购资金净增加额（BANKSECURITY_REPO_ADD_YOY）  \
0                                         None                                      None                                         None
1                                         None                                      None                                         None

  银行及证券业务买入返售资金净减少额（BANKSECURITY_RESALE_REDUCE_YOY） 支付再保险业务现金净额（PAY_REINSURE_YOY） 银行业务及证券业务拆借资金净减少额（BANKSECURITY_LEND_REDUCE_YOY）  \
0                                              None                          None                                            None
1                                              None                          None                                            None

  银行业务及证券业务买入返售资金净增加额（BANKSECURITY_RESALE_ADD_YOY） 银行业务及证券业务卖出回购资金净减少额（BANKSECURITY_REPO_REDUCE_YOY） 保户储金及投资款净减少额（INSURED_INVEST_REDUCE_YOY）  \
0                                             None                                              None                                    None
1                                             None                                              None                                    None

  支付交易性金融资产现金净额（PAY_TRADE_FINASSET_YOY） 保户质押贷款净增加额（INSURED_PLA_YOY） 收购子公司及其他营业单位支付的现金净额（PURCHASE_SUBSIDIARY_OTHER_YOY）  \
0                                  None                        None                                               None
1                                  None                        None                                               None

  处置子公司及其他营业单位流出的现金净额（DISPOSAL_SUBSIDIARY_OUTFLOW_YOY） 收到卖出回购金融资产款现金净额（RECEIVE_SELL_REPO_YOY） 支付卖出回购金融资产款现金净额（PAY_SELL_REPO_YOY）  \
0                                                 None                                   None                               None
1                                                 None                                   None                               None

  提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_YOY） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_YOY） 经营活动产生的现金流量净额其他项目（FB_OPERATE_NETCASH_OTHER_YOY）  \
0                                     None                                       None                                            None
1                                     None                                       None                                            None

  经营活动产生的现金流量净额平衡项目（FB_OPERATE_NETCASH_BALANCE_YOY） 经营活动产生的现金流量净额（FB_NETCASH_OPERATE_YOY） 现金及现金等价物净增加额其他项目（FB_CCE_ADD_OTHER_YOY）  \
0                                              None                                  None                                   None
1                                              None                                  None                                   None

  现金及现金等价物净增加额平衡项目（FB_CCE_ADD_BALANCE_YOY） 现金及现金等价物的净增加额（FB_CCE_ADD_YOY）
0                                     None                          None
1                                     None                          None

完整现金流量表（quarterly，旧版单季接口）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型    报告期名称     证券类型代码        公告日期        更新日期   币种 客户存款和同业及其他金融机构存放款项净增加额（DEPOSIT_IOFI_OTHER）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2026-09-30  三季度  2026三季度  058001001  2026-10-31  2026-10-31  CNY                                       None
1  600519.SH  600519  贵州茅台  10002602   通用  2026-06-30  二季度  2026二季度  058001001  2026-08-15  2026-08-15  CNY                                       None

  其中:客户存款净增加额（CUSTOMER_DEPOSIT_ADD） 其中:同业及其他金融机构存放款项净增加额（IOFI_ADD） 向中央银行借款净增加额（LOAN_PBC_ADD） 存放中央银行和同业款项及其他金融机构净减少额（PBC_IOFI_REDUCE）  \
0                              None                           None                      None                                    None
1                              None                           None                      None                                    None

  其中:存放中央银行款项净减少额（DEPOSIT_PBC_REDUCE） 其中:存放同业及其他金融机构款项净减少额（DEPOSIT_IOFI_REDUCE） 拆入资金及卖出回购金融资产款净增加额（BORROW_REPO_ADD） 拆入资金净增加额（BORROW_FUND_ADD）  \
0                                None                                      None                                None                      None
1                                None                                      None                                None                      None

  其中:卖出回购金融资产款净增加额（SELL_REPO_ADD） 拆出资金及买入返售金融资产净减少额（LEND_RESALE_REDUCE） 其中:拆出资金净减少额（LEND_FUND_REDUCE） 其中:买入返售金融资产净减少额（BUY_RESALE_REDUCE） 存款证净额（NET_CD）  \
0                            None                                  None                          None                               None          None
1                            None                                  None                          None                               None          None

  交易性金融负债净增加额（TRADE_FINLIAB_ADD） 交易性金融资产净减少额（TRADE_FINASSET_REDUCE）  收取利息、手续费及佣金的现金（RECEIVE_INTEREST_COMMISSION） 其中:收取利息的现金（RECEIVE_INTEREST）  \
0                           None                               None                                 8.308685e+08                         None
1                           None                               None                                 7.340974e+08                         None

  其中:收取手续费及佣金的现金（RECEIVE_COMMISSION） 处置抵债资产收到的现金（DISPOSAL_MORTGAGE_ASSET） 收回的已于以前年度核销的贷款（WITHDRAW_WRITEOFF_LOAN）  收到其他与经营活动有关的现金（RECEIVE_OTHER_OPERATE）  \
0                               None                                 None                                   None                           1.844657e+09
1                               None                                 None                                   None                           1.582499e+09

  经营活动现金流入的其他项目（OPERATE_INFLOW_OTHER） 经营活动现金流入的平衡项目（OPERATE_INFLOW_BALANCE）  经营活动现金流入小计（TOTAL_OPERATE_INFLOW）  客户贷款及垫款净增加额（LOAN_ADVANCE_ADD）  \
0                                None                                  None                      3.961867e+10                  -7.139825e+06
1                                None                                  None                      5.306476e+10                  -3.218644e+08

  向中央银行借款净减少额（LOAN_PBC_REDUCE） 存放中央银行和同业及其他金融机构款项净增加额（PBC_IOFI_ADD） 其中:存放中央银行款项净增加额（DEPOSIT_PBC_ADD） 其中:存放同业及其他金融机构款项净增加额（DEPOSIT_IOFI_ADD）  \
0                         None                                 None                             None                                   None
1                         None                                 None                             None                                   None

  同业及其他机构存放款减少净额（INTERBANK_OTHER_REDUCE） 已发行存款证净减少额（ISSUED_CD_REDUCE） 拆出资金及买入返售金融资产净增加额（LEND_RESALE_ADD） 其中:拆出资金净增加额（LEND_FUND_ADD）  \
0                                   None                         None                               None                       None
1                                   None                         None                               None                       None

  其中:买入返售金融资产净增加额（BUY_RESALE_ADD） 拆入资金及卖出回购金融资产款净减少额（BORROW_REPO_REDUCE） 其中:拆入资金净减少额（BORROW_FUND_REDUCE） 其中:卖出回购金融资产净减少额（SELL_REPO_REDUCE）  \
0                            None                                   None                            None                              None
1                            None                                   None                            None                              None

  交易性金融资产净增加额（TRADE_FINASSET_ADD） 交易性金融负债净减少额（TRADE_FINLIAB_REDUCE）  支付利息、手续费及佣金的现金（PAY_INTEREST_COMMISSION） 其中:支付利息的现金（PAY_INTEREST）  \
0                            None                              None                              50588037.10                     None
1                            None                              None                              46114405.37                     None

  其中:支付手续费及佣金的现金（PAY_COMMISSION）  支付给职工以及为职工支付的现金（PAY_STAFF_CASH）  支付的各项税费（PAY_ALL_TAX） 购买融资租赁资产支付的现金（BUY_FIN_LEASE） 应收账款净增加额（ACCOUNTS_RECE_ADD）  \
0                           None                     2.514721e+09          1.725375e+10                         None                        None
1                           None                     2.944273e+09          1.823223e+10                         None                        None

   支付其他与经营活动有关的现金（PAY_OTHER_OPERATE）  经营活动现金流出的其他项目（OPERATE_OUTFLOW_OTHER） 经营活动现金流出的平衡项目（OPERATE_OUTFLOW_BALANCE）  经营活动现金流出小计（TOTAL_OPERATE_OUTFLOW）  \
0                       2.752518e+09                          1.100000e+09                                   None                       2.625044e+10
1                       2.307003e+09                         -8.000000e+08                                   None                       9.283905e+09

  经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHER） 经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCE）  经营活动产生的现金流量净额（NETCASH_OPERATE）  收回投资收到的现金（WITHDRAW_INVEST）  \
0                                     None                                       None                    1.336823e+10                1.800000e+09
1                                     None                                       None                    4.378086e+10                1.361162e+08

   取得投资收益收到的现金（RECEIVE_INVEST_INCOME） 其中:分得股利或利润所收到的现金（RECEIVE_DIVIDEND_PROFIT）  处置固定资产、无形资产和其他长期资产收回的现金净额（DISPOSAL_LONG_ASSET）  \
0                          3188259.89                                      None                                        54355.25
1                         83966580.01                                      None                                        29893.35

  处置子公司、联营企业及合营企业投资及其他企业收到的现金（DISPOSAL_SUBSIDIARY_JOINT）  收到的其他与投资活动有关的现金（RECEIVE_OTHER_INVEST） 投资活动现金流入的其他项目（INVEST_INFLOW_OTHER）  \
0                                                   None                               115098.0                               None
1                                                   None                             11811314.1                               None

  投资活动现金流入的平衡项目（INVEST_INFLOW_BALANCE）  投资活动现金流入小计（TOTAL_INVEST_INFLOW）  投资支付的现金（INVEST_PAY_CASH）  购建固定资产、无形资产和其他长期资产支付的现金（CONSTRUCT_LONG_ASSET）  \
0                                 None                     1.803358e+09               999931000.0                                   6.178557e+08
1                                 None                     2.319239e+08                       0.0                                   2.273512e+08

  取得子公司及其他营业单位支付的现金净额（OBTAIN_SUBSIDIARY_OTHER）  支付其他与投资活动有关的现金（PAY_OTHER_INVEST） 投资活动现金流出的其他项目（INVEST_OUTFLOW_OTHER） 投资活动现金流出的平衡项目（INVEST_OUTFLOW_BALANCE）  \
0                                         None                         957729.16                                None                                  None
1                                         None                        2975748.27                                None                                  None

   投资活动现金流出小计（TOTAL_INVEST_OUTFLOW） 投资活动产生的现金流量净额其他项目（INVEST_NETCASH_OTHER） 投资活动产生的现金流量净额平衡项目（INVEST_NETCASH_BALANCE）  投资活动产生的现金流量净额（NETCASH_INVEST）  \
0                      1.618744e+09                                    None                                      None                   1.846133e+08
1                      2.303269e+08                                    None                                      None                   1.597023e+06

  发行债券收到的现金（ISSUE_BOND） 其中:发行次级债券所收到的现金（ISSUE_SUBBOND） 其中:发行其他债券所收到的现金（ISSUE_OTHER_BOND） 收到的其他与筹资活动有关的现金（RECEIVE_OTHER_FINANCE） 吸收投资收到的现金（ACCEPT_INVEST_CASH）  \
0                  None                           None                              None                                   None                          None
1                  None                           None                              None                                   None                          None

  其中:子公司吸收少数股东投资收到的现金（SUBSIDIARY_ACCEPT_INVEST） 发行存款证（ISSUE_CD） 增加股本所收到的现金（RECEIVE_ADD_EQUITY） 筹资活动现金流入的其他项目（FINANCE_INFLOW_OTHER）  \
0                                          None            None                           None                                None
1                                          None            None                           None                                None

  筹资活动现金流入的平衡项目（FINANCE_INFLOW_BALANCE） 筹资活动现金流入小计（TOTAL_FINANCE_INFLOW） 偿还债务所支付的现金（PAY_DEBT_CASH） 偿付债券利息支付的现金（PAY_BOND_INTEREST）  \
0                                  None                             None                      None                           None
1                                  None                             None                      None                           None

  股份发行支付的费用（ISSUE_SHARES_EXPENSE）  支付的其他与筹资活动有关的现金（PAY_OTHER_FINANCE）  分配股利、利润或偿付利息支付的现金（ASSIGN_DIVIDEND_PORFIT） 筹资活动现金流出的其他项目（FINANCE_OUTFLOW_OTHER）  \
0                            None                        1.053308e+07                               2.361329e+09                                 None
1                            None                        1.894638e+09                                       None                                 None

  筹资活动现金流出的平衡项目（FINANCE_OUTFLOW_BALANCE）  筹资活动现金流出小计（TOTAL_FINANCE_OUTFLOW） 筹资活动产生的现金流量净额其他项目（FINANCE_NETCASH_OTHER）  \
0                                   None                       2.371862e+09                                     None
1                                   None                       3.693878e+10                                     None

  筹资活动产生的现金流量净额平衡项目（FINANCE_NETCASH_BALANCE）  筹资活动产生的现金流量净额（NETCASH_FINANCE）  汇率变动对现金及现金等价物的影响（RATE_CHANGE_EFFECT） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHER）  \
0                                       None                   -2.371862e+09                            -972773.23                            None
1                                       None                   -3.693878e+10                            -803892.38                            None

  现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCE）  现金及现金等价物净增加额（CCE_ADD）  加:期初现金及现金等价物余额（BEGIN_CCE） 期末现金及现金等价物余额其他项目（END_CCE_OTHER） 期末现金及现金等价物余额平衡项目（END_CCE_BALANCE）  \
0                              None           1.118001e+10               1.848111e+11                            None                              None
1                              None           6.842868e+09               1.779682e+11                            None                              None

   期末现金及现金等价物余额（END_CCE） 净利润（NETPROFIT） 资产减值准备（ASSET_IMPAIRMENT） 计提投资减值准备（PROVISION_INVEST_IMPAIRMENT） 转回投资减值准备（TRANSFER_INVEST_IMPAIRMENT）  \
0           1.959911e+11           None                     None                                  None                                 None
1           1.848111e+11           None                     None                                  None                                 None

  计提贷款减值准备（PROVISION_LOAN_IMPAIRMENT） 计提其他资产减值准备（OTHER_ASSET_IMPAIRMENT） 计提预计负债（PROVISION_PREDICT_LIAB） 固定资产和投资性房地产折旧（FA_IR_DEPR） 固定资产折旧（FIXED_ASSET_DEPR）  \
0                                None                               None                           None                      None                     None
1                                None                               None                           None                      None                     None

  无形资产及长期待摊费用等摊销（IA_LPE_AMORTIZE） 无形资产摊销（IA_AMORTIZE） 长期待摊费用摊销（LPE_AMORTIZE） 长期资产摊销（LONGASSET_AMORTIZE） 处置固定资产、无形资产和其他长期资产的损失（DISPOSAL_LONGASSET_LOSS）  \
0                            None                None                   None                       None                                           None
1                            None                None                   None                       None                                           None

  固定资产报废损失（FA_SCRAP_LOSS） 公允价值变动损失（FAIRVALUE_CHANGE_LOSS） 收到已核销款项（RECEIVE_WRITEOFF） 投资损失（INVEST_LOSS） 汇兑损失（EXCHANGE_LOSS） 发行债券利息支出（BOND_INTEREST_EXPENSE）  \
0                    None                            None                      None              None                None                            None
1                    None                            None                      None              None                None                            None

  递延所得税（DEFER_TAX） 其中:递延所得税资产减少（DT_ASSET_REDUCE） 递延所得税负债增加（DT_LIAB_ADD） 存货的减少（INVENTORY_REDUCE） 贷款的减少（LOAN_REDUCE） 存款的增加（DEPOSIT_ADD） 拆借款项的净增加（LEND_ADD）  \
0             None                          None                   None                    None               None               None               None
1             None                          None                   None                    None               None               None               None

  金融性资产的减少（FINASSET_REDUCE） 金融性负债的增加（FINLIAB_ADD） 经营性应收项目的减少（OPERATE_RECE_REDUCE） 经营性应付项目的增加（OPERATE_PAYABLE_ADD） 其他（OTHER）  \
0                      None                  None                            None                            None      None
1                      None                  None                            None                            None      None

  经营活动产生的现金流量净额其他项目（FBOPERATE_NETCASH_OTHER） 经营活动产生的现金流量净额平衡项目（FBOPERATE_NETCASH_BALANCE） 经营活动产生的现金流量净额（FBNETCASH_OPERATE） 债务转为资本（DEBT_TRANSFER_CAPITAL）  \
0                                       None                                         None                             None                          None
1                                       None                                         None                             None                          None

  一年内到期的可转换公司债券（CONVERT_BOND_1YEAR） 融资租入固定资产（FINLEASE_OBTAIN_FA） 不涉及现金收支的投资和筹资活动金额其他项目（UNINVOLVE_INVESTFIN_OTHER） 现金的期末余额（END_CASH） 减:现金的期初余额（BEGIN_CASH）  \
0                              None                         None                                             None              None                  None
1                              None                         None                                             None              None                  None

  加:现金等价物的期末余额（END_CASH_EQUIVALENTS） 减:现金等价物的期初余额（BEGIN_CASH_EQUIVALENTS） 现金及现金等价物净增加额其他项目（FBCCE_ADD_OTHER） 现金及现金等价物净增加额平衡项目（FBCCE_ADD_BALANCE）  \
0                               None                                 None                              None                                None
1                               None                                 None                              None                                None

  现金及现金等价物的净增加额（FBCCE_ADD） 信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME） 客户存款和同业及其他金融机构存放款项净增加额（DEPOSIT_IOFI_OTHER_QOQ） 其中:客户存款净增加额（CUSTOMER_DEPOSIT_ADD_QOQ）  \
0                     None                                None                                           None                                  None
1                     None                                None                                           None                                  None

  其中:同业及其他金融机构存放款项净增加额（IOFI_ADD_QOQ） 向中央银行借款净增加额（LOAN_PBC_ADD_QOQ） 存放中央银行和同业款项及其他金融机构净减少额（PBC_IOFI_REDUCE_QOQ） 其中:存放中央银行款项净减少额（DEPOSIT_PBC_REDUCE_QOQ）  \
0                               None                          None                                        None                                    None
1                               None                          None                                        None                                    None

  其中:存放同业及其他金融机构款项净减少额（DEPOSIT_IOFI_REDUCE_QOQ） 拆入资金及卖出回购金融资产款净增加额（BORROW_REPO_ADD_QOQ） 拆入资金净增加额（BORROW_FUND_ADD_QOQ） 其中:卖出回购金融资产款净增加额（SELL_REPO_ADD_QOQ）  \
0                                          None                                    None                          None                                None
1                                          None                                    None                          None                                None

  拆出资金及买入返售金融资产净减少额（LEND_RESALE_REDUCE_QOQ） 其中:拆出资金净减少额（LEND_FUND_REDUCE_QOQ） 其中:买入返售金融资产净减少额（BUY_RESALE_REDUCE_QOQ） 存款证净额（NET_CD_QOQ）  \
0                                      None                              None                                   None              None
1                                      None                              None                                   None              None

  交易性金融负债净增加额（TRADE_FINLIAB_ADD_QOQ） 交易性金融资产净减少额（TRADE_FINASSET_REDUCE_QOQ）  收取利息、手续费及佣金的现金（RECEIVE_INTEREST_COMMISSION_QOQ） 其中:收取利息的现金（RECEIVE_INTEREST_QOQ）  \
0                               None                                   None                                        13.182323                             None
1                               None                                   None                                         3.540379                             None

  其中:收取手续费及佣金的现金（RECEIVE_COMMISSION_QOQ） 处置抵债资产收到的现金（DISPOSAL_MORTGAGE_ASSET_QOQ） 收回的已于以前年度核销的贷款（WITHDRAW_WRITEOFF_LOAN_QOQ）  \
0                                   None                                     None                                       None
1                                   None                                     None                                       None

   收到其他与经营活动有关的现金（RECEIVE_OTHER_OPERATE_QOQ） 经营活动现金流入的其他项目（OPERATE_INFLOW_OTHER_QOQ） 经营活动现金流入的平衡项目（OPERATE_INFLOW_BALANCE_QOQ）  \
0                                  16.566069                                    None                                      None
1                                 280.926762                                    None                                      None

   经营活动现金流入小计（TOTAL_OPERATE_INFLOW_QOQ）  客户贷款及垫款净增加额（LOAN_ADVANCE_ADD_QOQ） 向中央银行借款净减少额（LOAN_PBC_REDUCE_QOQ） 存放中央银行和同业及其他金融机构款项净增加额（PBC_IOFI_ADD_QOQ）  \
0                            -25.339018                          97.781729                             None                                     None
1                             -5.546719                          62.069355                             None                                     None

  其中:存放中央银行款项净增加额（DEPOSIT_PBC_ADD_QOQ） 其中:存放同业及其他金融机构款项净增加额（DEPOSIT_IOFI_ADD_QOQ） 同业及其他机构存放款减少净额（INTERBANK_OTHER_REDUCE_QOQ） 已发行存款证净减少额（ISSUED_CD_REDUCE_QOQ）  \
0                                 None                                       None                                       None                             None
1                                 None                                       None                                       None                             None

  拆出资金及买入返售金融资产净增加额（LEND_RESALE_ADD_QOQ） 其中:拆出资金净增加额（LEND_FUND_ADD_QOQ） 其中:买入返售金融资产净增加额（BUY_RESALE_ADD_QOQ） 拆入资金及卖出回购金融资产款净减少额（BORROW_REPO_REDUCE_QOQ）  \
0                                   None                           None                                None                                       None
1                                   None                           None                                None                                       None

  其中:拆入资金净减少额（BORROW_FUND_REDUCE_QOQ） 其中:卖出回购金融资产净减少额（SELL_REPO_REDUCE_QOQ） 交易性金融资产净增加额（TRADE_FINASSET_ADD_QOQ） 交易性金融负债净减少额（TRADE_FINLIAB_REDUCE_QOQ）  \
0                                None                                  None                                None                                  None
1                                None                                  None                                None                                  None

   支付利息、手续费及佣金的现金（PAY_INTEREST_COMMISSION_QOQ） 其中:支付利息的现金（PAY_INTEREST_QOQ） 其中:支付手续费及佣金的现金（PAY_COMMISSION_QOQ）  支付给职工以及为职工支付的现金（PAY_STAFF_CASH_QOQ）  \
0                                     9.701159                         None                               None                           -14.589415
1                                    79.238085                         None                               None                           -59.951757

   支付的各项税费（PAY_ALL_TAX_QOQ） 购买融资租赁资产支付的现金（BUY_FIN_LEASE_QOQ） 应收账款净增加额（ACCOUNTS_RECE_ADD_QOQ）  支付其他与经营活动有关的现金（PAY_OTHER_OPERATE_QOQ）  \
0                 -5.366711                             None                            None                              19.311430
1                -24.130291                             None                            None                              57.599791

   经营活动现金流出的其他项目（OPERATE_OUTFLOW_OTHER_QOQ） 经营活动现金流出的平衡项目（OPERATE_OUTFLOW_BALANCE_QOQ）  经营活动现金流出小计（TOTAL_OPERATE_OUTFLOW_QOQ）  \
0                                     237.5                                       None                             182.752179
1                                    -700.0                                       None                             -68.283003

  经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHER_QOQ） 经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCE_QOQ）  经营活动产生的现金流量净额（NETCASH_OPERATE_QOQ）  \
0                                         None                                           None                          -69.465584
1                                         None                                           None                           62.694299

   收回投资收到的现金（WITHDRAW_INVEST_QOQ）  取得投资收益收到的现金（RECEIVE_INVEST_INCOME_QOQ） 其中:分得股利或利润所收到的现金（RECEIVE_DIVIDEND_PROFIT_QOQ）  \
0                     1222.400000                              -96.202942                                          None
1                      -99.659284                               85.196038                                          None

   处置固定资产、无形资产和其他长期资产收回的现金净额（DISPOSAL_LONG_ASSET_QOQ） 处置子公司、联营企业及合营企业投资及其他企业收到的现金（DISPOSAL_SUBSIDIARY_JOINT_QOQ）  收到的其他与投资活动有关的现金（RECEIVE_OTHER_INVEST_QOQ）  \
0                                           81.830574                                                       None                                 -99.025528
1                                          159.490885                                                       None                                3822.070098

  投资活动现金流入的其他项目（INVEST_INFLOW_OTHER_QOQ） 投资活动现金流入的平衡项目（INVEST_INFLOW_BALANCE_QOQ）  投资活动现金流入小计（TOTAL_INVEST_INFLOW_QOQ）  投资支付的现金（INVEST_PAY_CASH_QOQ）  \
0                                   None                                     None                           677.564280                          None
1                                   None                                     None                           -99.420127                        -100.0

   购建固定资产、无形资产和其他长期资产支付的现金（CONSTRUCT_LONG_ASSET_QOQ） 取得子公司及其他营业单位支付的现金净额（OBTAIN_SUBSIDIARY_OTHER_QOQ）  支付其他与投资活动有关的现金（PAY_OTHER_INVEST_QOQ）  \
0                                         171.762695                                             None                            -67.815518
1                                         -62.408345                                             None                             55.482095

  投资活动现金流出的其他项目（INVEST_OUTFLOW_OTHER_QOQ） 投资活动现金流出的平衡项目（INVEST_OUTFLOW_BALANCE_QOQ）  投资活动现金流出小计（TOTAL_INVEST_OUTFLOW_QOQ）  \
0                                    None                                      None                            602.802962
1                                    None                                      None                            -98.395684

  投资活动产生的现金流量净额其他项目（INVEST_NETCASH_OTHER_QOQ） 投资活动产生的现金流量净额平衡项目（INVEST_NETCASH_BALANCE_QOQ）  投资活动产生的现金流量净额（NETCASH_INVEST_QOQ） 发行债券收到的现金（ISSUE_BOND_QOQ）  \
0                                        None                                          None                       11459.839301                      None
1                                        None                                          None                         -99.993771                      None

  其中:发行次级债券所收到的现金（ISSUE_SUBBOND_QOQ） 其中:发行其他债券所收到的现金（ISSUE_OTHER_BOND_QOQ） 收到的其他与筹资活动有关的现金（RECEIVE_OTHER_FINANCE_QOQ） 吸收投资收到的现金（ACCEPT_INVEST_CASH_QOQ）  \
0                               None                                  None                                       None                              None
1                               None                                  None                                       None                              None

  其中:子公司吸收少数股东投资收到的现金（SUBSIDIARY_ACCEPT_INVEST_QOQ） 发行存款证（ISSUE_CD_QOQ） 增加股本所收到的现金（RECEIVE_ADD_EQUITY_QOQ） 筹资活动现金流入的其他项目（FINANCE_INFLOW_OTHER_QOQ）  \
0                                              None                None                               None                                    None
1                                              None                None                               None                                    None

  筹资活动现金流入的平衡项目（FINANCE_INFLOW_BALANCE_QOQ） 筹资活动现金流入小计（TOTAL_FINANCE_INFLOW_QOQ） 偿还债务所支付的现金（PAY_DEBT_CASH_QOQ） 偿付债券利息支付的现金（PAY_BOND_INTEREST_QOQ）  \
0                                      None                                 None                          None                               None
1                                      None                                 None                          None                               None

  股份发行支付的费用（ISSUE_SHARES_EXPENSE_QOQ）  支付的其他与筹资活动有关的现金（PAY_OTHER_FINANCE_QOQ） 分配股利、利润或偿付利息支付的现金（ASSIGN_DIVIDEND_PORFIT_QOQ）  \
0                                None                              -99.444059                                          None
1                                None                               88.424770                                          None

  筹资活动现金流出的其他项目（FINANCE_OUTFLOW_OTHER_QOQ） 筹资活动现金流出的平衡项目（FINANCE_OUTFLOW_BALANCE_QOQ）  筹资活动现金流出小计（TOTAL_FINANCE_OUTFLOW_QOQ）  \
0                                     None                                       None                             -93.578939
1                                     None                                       None                            3573.621354

  筹资活动产生的现金流量净额其他项目（FINANCE_NETCASH_OTHER_QOQ） 筹资活动产生的现金流量净额平衡项目（FINANCE_NETCASH_BALANCE_QOQ）  筹资活动产生的现金流量净额（NETCASH_FINANCE_QOQ）  \
0                                         None                                           None                           93.578939
1                                         None                                           None                        -3573.621354

   汇率变动对现金及现金等价物的影响（RATE_CHANGE_EFFECT_QOQ） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHER_QOQ） 现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCE_QOQ）  现金及现金等价物净增加额（CCE_ADD_QOQ）  \
0                                -21.007893                                None                                  None                  63.381903
1                                -13.880252                                None                                  None                 -86.723863

   加:期初现金及现金等价物余额（BEGIN_CCE_QOQ） 期末现金及现金等价物余额其他项目（END_CCE_OTHER_QOQ） 期末现金及现金等价物余额平衡项目（END_CCE_BALANCE_QOQ）  期末现金及现金等价物余额（END_CCE_QOQ） 净利润（NETPROFIT_QOQ）  \
0                       3.844994                                None                                  None                   6.049425               None
1                      40.769127                                None                                  None                   3.844994               None

  资产减值准备（ASSET_IMPAIRMENT_QOQ） 计提投资减值准备（PROVISION_INVEST_IMPAIRMENT_QOQ） 转回投资减值准备（TRANSFER_INVEST_IMPAIRMENT_QOQ） 计提贷款减值准备（PROVISION_LOAN_IMPAIRMENT_QOQ）  \
0                         None                                      None                                     None                                    None
1                         None                                      None                                     None                                    None

  计提其他资产减值准备（OTHER_ASSET_IMPAIRMENT_QOQ） 计提预计负债（PROVISION_PREDICT_LIAB_QOQ） 固定资产和投资性房地产折旧（FA_IR_DEPR_QOQ） 固定资产折旧（FIXED_ASSET_DEPR_QOQ）  \
0                                   None                               None                          None                         None
1                                   None                               None                          None                         None

  无形资产及长期待摊费用等摊销（IA_LPE_AMORTIZE_QOQ） 无形资产摊销（IA_AMORTIZE_QOQ） 长期待摊费用摊销（LPE_AMORTIZE_QOQ） 长期资产摊销（LONGASSET_AMORTIZE_QOQ）  \
0                                None                    None                       None                           None
1                                None                    None                       None                           None

  处置固定资产、无形资产和其他长期资产的损失（DISPOSAL_LONGASSET_LOSS_QOQ） 固定资产报废损失（FA_SCRAP_LOSS_QOQ） 公允价值变动损失（FAIRVALUE_CHANGE_LOSS_QOQ） 收到已核销款项（RECEIVE_WRITEOFF_QOQ）  \
0                                               None                        None                                None                          None
1                                               None                        None                                None                          None

  投资损失（INVEST_LOSS_QOQ） 汇兑损失（EXCHANGE_LOSS_QOQ） 发行债券利息支出（BOND_INTEREST_EXPENSE_QOQ） 递延所得税（DEFER_TAX_QOQ） 其中:递延所得税资产减少（DT_ASSET_REDUCE_QOQ）  \
0                  None                    None                                None                 None                              None
1                  None                    None                                None                 None                              None

  递延所得税负债增加（DT_LIAB_ADD_QOQ） 存货的减少（INVENTORY_REDUCE_QOQ） 贷款的减少（LOAN_REDUCE_QOQ） 存款的增加（DEPOSIT_ADD_QOQ） 拆借款项的净增加（LEND_ADD_QOQ） 金融性资产的减少（FINASSET_REDUCE_QOQ）  \
0                       None                        None                   None                   None                   None                          None
1                       None                        None                   None                   None                   None                          None

  金融性负债的增加（FINLIAB_ADD_QOQ） 经营性应收项目的减少（OPERATE_RECE_REDUCE_QOQ） 经营性应付项目的增加（OPERATE_PAYABLE_ADD_QOQ） 其他（OTHER_QOQ）  \
0                      None                                None                                None          None
1                      None                                None                                None          None

  经营活动产生的现金流量净额其他项目（FBOPERATE_NETCASH_OTHER_QOQ） 经营活动产生的现金流量净额平衡项目（FBOPERATE_NETCASH_BALANCE_QOQ） 经营活动产生的现金流量净额（FBNETCASH_OPERATE_QOQ）  \
0                                           None                                             None                                 None
1                                           None                                             None                                 None

  债务转为资本（DEBT_TRANSFER_CAPITAL_QOQ） 一年内到期的可转换公司债券（CONVERT_BOND_1YEAR_QOQ） 融资租入固定资产（FINLEASE_OBTAIN_FA_QOQ）  \
0                              None                                  None                             None
1                              None                                  None                             None

  不涉及现金收支的投资和筹资活动金额其他项目（UNINVOLVE_INVESTFIN_OTHER_QOQ） 现金的期末余额（END_CASH_QOQ） 减:现金的期初余额（BEGIN_CASH_QOQ） 加:现金等价物的期末余额（END_CASH_EQUIVALENTS_QOQ）  \
0                                                 None                  None                      None                                   None
1                                                 None                  None                      None                                   None

  减:现金等价物的期初余额（BEGIN_CASH_EQUIVALENTS_QOQ） 现金及现金等价物净增加额其他项目（FBCCE_ADD_OTHER_QOQ） 现金及现金等价物净增加额平衡项目（FBCCE_ADD_BALANCE_QOQ） 现金及现金等价物的净增加额（FBCCE_ADD_QOQ）  \
0                                     None                                  None                                    None                         None
1                                     None                                  None                                    None                         None

  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_QOQ） 上游列名 LISTING_STATE（未核实） 审计意见(境内) 审计意见(境外) 客户存款和同业及其他金融机构存放款项净增加额（DEPOSIT_IOFI_OTHER_YOY）  \
0                                    None                       0     None     None                                           None
1                                    None                       0     None     None                                           None

  其中:客户存款净增加额（CUSTOMER_DEPOSIT_ADD_YOY） 其中:同业及其他金融机构存放款项净增加额（IOFI_ADD_YOY） 向中央银行借款净增加额（LOAN_PBC_ADD_YOY） 存放中央银行和同业款项及其他金融机构净减少额（PBC_IOFI_REDUCE_YOY）  \
0                                  None                               None                          None                                        None
1                                  None                               None                          None                                        None

  其中:存放中央银行款项净减少额（DEPOSIT_PBC_REDUCE_YOY） 其中:存放同业及其他金融机构款项净减少额（DEPOSIT_IOFI_REDUCE_YOY） 拆入资金及卖出回购金融资产款净增加额（BORROW_REPO_ADD_YOY） 拆入资金净增加额（BORROW_FUND_ADD_YOY）  \
0                                    None                                          None                                    None                          None
1                                    None                                          None                                    None                          None

  其中:卖出回购金融资产款净增加额（SELL_REPO_ADD_YOY） 拆出资金及买入返售金融资产净减少额（LEND_RESALE_REDUCE_YOY） 其中:拆出资金净减少额（LEND_FUND_REDUCE_YOY） 其中:买入返售金融资产净减少额（BUY_RESALE_REDUCE_YOY）  \
0                                None                                      None                              None                                   None
1                                None                                      None                              None                                   None

  存款证净额（NET_CD_YOY） 交易性金融负债净增加额（TRADE_FINLIAB_ADD_YOY） 交易性金融资产净减少额（TRADE_FINASSET_REDUCE_YOY） 收取利息、手续费及佣金的现金（RECEIVE_INTEREST_COMMISSION_YOY）  \
0              None                               None                                   None                                            None
1              None                               None                                   None                                            None

  其中:收取利息的现金（RECEIVE_INTEREST_YOY） 其中:收取手续费及佣金的现金（RECEIVE_COMMISSION_YOY） 处置抵债资产收到的现金（DISPOSAL_MORTGAGE_ASSET_YOY） 收回的已于以前年度核销的贷款（WITHDRAW_WRITEOFF_LOAN_YOY）  \
0                             None                                   None                                     None                                       None
1                             None                                   None                                     None                                       None

  收到其他与经营活动有关的现金（RECEIVE_OTHER_OPERATE_YOY） 经营活动现金流入的其他项目（OPERATE_INFLOW_OTHER_YOY） 经营活动现金流入的平衡项目（OPERATE_INFLOW_BALANCE_YOY）  \
0                                      None                                    None                                      None
1                                      None                                    None                                      None

  经营活动现金流入小计（TOTAL_OPERATE_INFLOW_YOY） 客户贷款及垫款净增加额（LOAN_ADVANCE_ADD_YOY） 向中央银行借款净减少额（LOAN_PBC_REDUCE_YOY） 存放中央银行和同业及其他金融机构款项净增加额（PBC_IOFI_ADD_YOY）  \
0                                 None                              None                             None                                     None
1                                 None                              None                             None                                     None

  其中:存放中央银行款项净增加额（DEPOSIT_PBC_ADD_YOY） 其中:存放同业及其他金融机构款项净增加额（DEPOSIT_IOFI_ADD_YOY） 同业及其他机构存放款减少净额（INTERBANK_OTHER_REDUCE_YOY） 已发行存款证净减少额（ISSUED_CD_REDUCE_YOY）  \
0                                 None                                       None                                       None                             None
1                                 None                                       None                                       None                             None

  拆出资金及买入返售金融资产净增加额（LEND_RESALE_ADD_YOY） 其中:拆出资金净增加额（LEND_FUND_ADD_YOY） 其中:买入返售金融资产净增加额（BUY_RESALE_ADD_YOY） 拆入资金及卖出回购金融资产款净减少额（BORROW_REPO_REDUCE_YOY）  \
0                                   None                           None                                None                                       None
1                                   None                           None                                None                                       None

  其中:拆入资金净减少额（BORROW_FUND_REDUCE_YOY） 其中:卖出回购金融资产净减少额（SELL_REPO_REDUCE_YOY） 交易性金融资产净增加额（TRADE_FINASSET_ADD_YOY） 交易性金融负债净减少额（TRADE_FINLIAB_REDUCE_YOY）  \
0                                None                                  None                                None                                  None
1                                None                                  None                                None                                  None

  支付利息、手续费及佣金的现金（PAY_INTEREST_COMMISSION_YOY） 其中:支付利息的现金（PAY_INTEREST_YOY） 其中:支付手续费及佣金的现金（PAY_COMMISSION_YOY） 支付给职工以及为职工支付的现金（PAY_STAFF_CASH_YOY）  \
0                                        None                         None                               None                                None
1                                        None                         None                               None                                None

  支付的各项税费（PAY_ALL_TAX_YOY） 购买融资租赁资产支付的现金（BUY_FIN_LEASE_YOY） 应收账款净增加额（ACCOUNTS_RECE_ADD_YOY） 支付其他与经营活动有关的现金（PAY_OTHER_OPERATE_YOY）  \
0                     None                             None                            None                                  None
1                     None                             None                            None                                  None

  经营活动现金流出的其他项目（OPERATE_OUTFLOW_OTHER_YOY） 经营活动现金流出的平衡项目（OPERATE_OUTFLOW_BALANCE_YOY） 经营活动现金流出小计（TOTAL_OPERATE_OUTFLOW_YOY）  \
0                                     None                                       None                                  None
1                                     None                                       None                                  None

  经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHER_YOY） 经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCE_YOY） 经营活动产生的现金流量净额（NETCASH_OPERATE_YOY）  \
0                                         None                                           None                               None
1                                         None                                           None                               None

  收回投资收到的现金（WITHDRAW_INVEST_YOY） 取得投资收益收到的现金（RECEIVE_INVEST_INCOME_YOY） 其中:分得股利或利润所收到的现金（RECEIVE_DIVIDEND_PROFIT_YOY）  \
0                           None                                   None                                          None
1                           None                                   None                                          None

  处置固定资产、无形资产和其他长期资产收回的现金净额（DISPOSAL_LONG_ASSET_YOY） 处置子公司、联营企业及合营企业投资及其他企业收到的现金（DISPOSAL_SUBSIDIARY_JOINT_YOY） 收到的其他与投资活动有关的现金（RECEIVE_OTHER_INVEST_YOY）  \
0                                               None                                                       None                                      None
1                                               None                                                       None                                      None

  投资活动现金流入的其他项目（INVEST_INFLOW_OTHER_YOY） 投资活动现金流入的平衡项目（INVEST_INFLOW_BALANCE_YOY） 投资活动现金流入小计（TOTAL_INVEST_INFLOW_YOY） 投资支付的现金（INVEST_PAY_CASH_YOY）  \
0                                   None                                     None                                None                         None
1                                   None                                     None                                None                         None

  购建固定资产、无形资产和其他长期资产支付的现金（CONSTRUCT_LONG_ASSET_YOY） 取得子公司及其他营业单位支付的现金净额（OBTAIN_SUBSIDIARY_OTHER_YOY） 支付其他与投资活动有关的现金（PAY_OTHER_INVEST_YOY）  \
0                                              None                                             None                                 None
1                                              None                                             None                                 None

  投资活动现金流出的其他项目（INVEST_OUTFLOW_OTHER_YOY） 投资活动现金流出的平衡项目（INVEST_OUTFLOW_BALANCE_YOY） 投资活动现金流出小计（TOTAL_INVEST_OUTFLOW_YOY）  \
0                                    None                                      None                                 None
1                                    None                                      None                                 None

  投资活动产生的现金流量净额其他项目（INVEST_NETCASH_OTHER_YOY） 投资活动产生的现金流量净额平衡项目（INVEST_NETCASH_BALANCE_YOY） 投资活动产生的现金流量净额（NETCASH_INVEST_YOY） 发行债券收到的现金（ISSUE_BOND_YOY）  \
0                                        None                                          None                              None                      None
1                                        None                                          None                              None                      None

  其中:发行次级债券所收到的现金（ISSUE_SUBBOND_YOY） 其中:发行其他债券所收到的现金（ISSUE_OTHER_BOND_YOY） 收到的其他与筹资活动有关的现金（RECEIVE_OTHER_FINANCE_YOY） 吸收投资收到的现金（ACCEPT_INVEST_CASH_YOY）  \
0                               None                                  None                                       None                              None
1                               None                                  None                                       None                              None

  其中:子公司吸收少数股东投资收到的现金（SUBSIDIARY_ACCEPT_INVEST_YOY） 发行存款证（ISSUE_CD_YOY） 增加股本所收到的现金（RECEIVE_ADD_EQUITY_YOY） 筹资活动现金流入的其他项目（FINANCE_INFLOW_OTHER_YOY）  \
0                                              None                None                               None                                    None
1                                              None                None                               None                                    None

  筹资活动现金流入的平衡项目（FINANCE_INFLOW_BALANCE_YOY） 筹资活动现金流入小计（TOTAL_FINANCE_INFLOW_YOY） 偿还债务所支付的现金（PAY_DEBT_CASH_YOY） 偿付债券利息支付的现金（PAY_BOND_INTEREST_YOY）  \
0                                      None                                 None                          None                               None
1                                      None                                 None                          None                               None

  股份发行支付的费用（ISSUE_SHARES_EXPENSE_YOY） 支付的其他与筹资活动有关的现金（PAY_OTHER_FINANCE_YOY） 分配股利、利润或偿付利息支付的现金（ASSIGN_DIVIDEND_PORFIT_YOY）  \
0                                None                                   None                                          None
1                                None                                   None                                          None

  筹资活动现金流出的其他项目（FINANCE_OUTFLOW_OTHER_YOY） 筹资活动现金流出的平衡项目（FINANCE_OUTFLOW_BALANCE_YOY） 筹资活动现金流出小计（TOTAL_FINANCE_OUTFLOW_YOY）  \
0                                     None                                       None                                  None
1                                     None                                       None                                  None

  筹资活动产生的现金流量净额其他项目（FINANCE_NETCASH_OTHER_YOY） 筹资活动产生的现金流量净额平衡项目（FINANCE_NETCASH_BALANCE_YOY） 筹资活动产生的现金流量净额（NETCASH_FINANCE_YOY）  \
0                                         None                                           None                               None
1                                         None                                           None                               None

  汇率变动对现金及现金等价物的影响（RATE_CHANGE_EFFECT_YOY） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHER_YOY） 现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCE_YOY） 现金及现金等价物净增加额（CCE_ADD_YOY）  \
0                                     None                                None                                  None                      None
1                                     None                                None                                  None                      None

  加:期初现金及现金等价物余额（BEGIN_CCE_YOY） 期末现金及现金等价物余额其他项目（END_CCE_OTHER_YOY） 期末现金及现金等价物余额平衡项目（END_CCE_BALANCE_YOY） 期末现金及现金等价物余额（END_CCE_YOY） 净利润（NETPROFIT_YOY）  \
0                          None                                None                                  None                      None               None
1                          None                                None                                  None                      None               None

  资产减值准备（ASSET_IMPAIRMENT_YOY） 计提投资减值准备（PROVISION_INVEST_IMPAIRMENT_YOY） 转回投资减值准备（TRANSFER_INVEST_IMPAIRMENT_YOY） 计提贷款减值准备（PROVISION_LOAN_IMPAIRMENT_YOY）  \
0                         None                                      None                                     None                                    None
1                         None                                      None                                     None                                    None

  计提其他资产减值准备（OTHER_ASSET_IMPAIRMENT_YOY） 计提预计负债（PROVISION_PREDICT_LIAB_YOY） 固定资产和投资性房地产折旧（FA_IR_DEPR_YOY） 固定资产折旧（FIXED_ASSET_DEPR_YOY）  \
0                                   None                               None                          None                         None
1                                   None                               None                          None                         None

  无形资产及长期待摊费用等摊销（IA_LPE_AMORTIZE_YOY） 无形资产摊销（IA_AMORTIZE_YOY） 长期待摊费用摊销（LPE_AMORTIZE_YOY） 长期资产摊销（LONGASSET_AMORTIZE_YOY）  \
0                                None                    None                       None                           None
1                                None                    None                       None                           None

  处置固定资产、无形资产和其他长期资产的损失（DISPOSAL_LONGASSET_LOSS_YOY） 固定资产报废损失（FA_SCRAP_LOSS_YOY） 公允价值变动损失（FAIRVALUE_CHANGE_LOSS_YOY） 收到已核销款项（RECEIVE_WRITEOFF_YOY）  \
0                                               None                        None                                None                          None
1                                               None                        None                                None                          None

  投资损失（INVEST_LOSS_YOY） 汇兑损失（EXCHANGE_LOSS_YOY） 发行债券利息支出（BOND_INTEREST_EXPENSE_YOY） 递延所得税（DEFER_TAX_YOY） 其中:递延所得税资产减少（DT_ASSET_REDUCE_YOY）  \
0                  None                    None                                None                 None                              None
1                  None                    None                                None                 None                              None

  递延所得税负债增加（DT_LIAB_ADD_YOY） 存货的减少（INVENTORY_REDUCE_YOY） 贷款的减少（LOAN_REDUCE_YOY） 存款的增加（DEPOSIT_ADD_YOY） 拆借款项的净增加（LEND_ADD_YOY） 金融性资产的减少（FINASSET_REDUCE_YOY）  \
0                       None                        None                   None                   None                   None                          None
1                       None                        None                   None                   None                   None                          None

  金融性负债的增加（FINLIAB_ADD_YOY） 经营性应收项目的减少（OPERATE_RECE_REDUCE_YOY） 经营性应付项目的增加（OPERATE_PAYABLE_ADD_YOY） 其他（OTHER_YOY）  \
0                      None                                None                                None          None
1                      None                                None                                None          None

  经营活动产生的现金流量净额其他项目（FBOPERATE_NETCASH_OTHER_YOY） 经营活动产生的现金流量净额平衡项目（FBOPERATE_NETCASH_BALANCE_YOY） 经营活动产生的现金流量净额（FBNETCASH_OPERATE_YOY）  \
0                                           None                                             None                                 None
1                                           None                                             None                                 None

  债务转为资本（DEBT_TRANSFER_CAPITAL_YOY） 一年内到期的可转换公司债券（CONVERT_BOND_1YEAR_YOY） 融资租入固定资产（FINLEASE_OBTAIN_FA_YOY）  \
0                              None                                  None                             None
1                              None                                  None                             None

  不涉及现金收支的投资和筹资活动金额其他项目（UNINVOLVE_INVESTFIN_OTHER_YOY） 现金的期末余额（END_CASH_YOY） 减:现金的期初余额（BEGIN_CASH_YOY） 加:现金等价物的期末余额（END_CASH_EQUIVALENTS_YOY）  \
0                                                 None                  None                      None                                   None
1                                                 None                  None                      None                                   None

  减:现金等价物的期初余额（BEGIN_CASH_EQUIVALENTS_YOY） 现金及现金等价物净增加额其他项目（FBCCE_ADD_OTHER_YOY） 现金及现金等价物净增加额平衡项目（FBCCE_ADD_BALANCE_YOY） 现金及现金等价物的净增加额（FBCCE_ADD_YOY）  \
0                                     None                                  None                                    None                         None
1                                     None                                  None                                    None                         None

  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_YOY） 处置交易性金融资产净增加额（DISPOSAL_TFA_ADD） 购买、处置或发行其他金融工具净增加额（OTHERFINTOOL_ADD） 承销证券收到的现金净额（UNDERWRITE_SECURITY）  \
0                                    None                            None                                 None                             None
1                                    None                            None                                 None                             None

  代理买卖证券收到的现金净额（RECEIVE_AGENT_TRADE） 买入返售金融资产收到的现金（RECEIVE_BUY_RESALE） 代理承销证券收到的现金净额（RECEIVE_AGENT_UNDERWRITE） 回购业务资金净增加额（REPO_BUSINESS_ADD）  \
0                               None                              None                                    None                          None
1                               None                              None                                    None                          None

  客户交易结算资金增加（TRADE_SETTLE_ADD） 直接投资经营资金增加（DIRECT_INVEST_ADD） 收到的税收返还（RECEIVE_TAX_REFUND） 买入返售金融资产支付的现金净额（PAY_BUY_RESALE） 处置交易性金融资产的净减少额（DISPOSAL_TFA_REDUCE）  \
0                         None                          None                        None                            None                                None
1                         None                          None                        None                            None                                None

  购买、处置或发行其他金融工具净减少额（OTHERFINTOOL_REDUCE） 客户交易结算资金减少（TRADE_SETTLE_REDUCE） 直接投资经营资金减少（DIRECT_INVEST_REDUCE） 回购业务资金净减少额（REPO_BUSINESS_REDUCE）  \
0                                    None                            None                             None                             None
1                                    None                            None                             None                             None

  代理买卖证券支付的现金净额（净减少额）（PAY_AGENT_TRADE） 处置可供出售金融资产净增加额（DISPOSAL_AFA_ADD） 处置子公司及其他营业单位收到的现金（DISPOSAL_SUBSIDIARY_OTHER） 处置可供出售金融资产净减少额（DISPOSAL_AFA_REDUCE）  \
0                                 None                             None                                         None                                None
1                                 None                             None                                         None                                None

  取得借款收到的现金（RECEIVE_LOAN_CASH）  其中:子公司支付给少数股东的股利、利润（SUBSIDIARY_PAY_DIVIDEND） 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧（OILGAS_BIOLOGY_DEPR） 财务费用（FINANCE_EXPENSE）  \
0                         None                                  2.361329e+09                                            None                  None
1                         None                                          None                                            None                  None

  可供出售金融资产的减少（AFA_REDUCE） 处置交易性金融资产净增加额（DISPOSAL_TFA_ADD_QOQ） 购买、处置或发行其他金融工具净增加额（OTHERFINTOOL_ADD_QOQ） 承销证券收到的现金净额（UNDERWRITE_SECURITY_QOQ）  \
0                    None                                None                                     None                                 None
1                    None                                None                                     None                                 None

  代理买卖证券收到的现金净额（RECEIVE_AGENT_TRADE_QOQ） 买入返售金融资产收到的现金（RECEIVE_BUY_RESALE_QOQ） 代理承销证券收到的现金净额（RECEIVE_AGENT_UNDERWRITE_QOQ） 回购业务资金净增加额（REPO_BUSINESS_ADD_QOQ）  \
0                                   None                                  None                                        None                              None
1                                   None                                  None                                        None                              None

  客户交易结算资金增加（TRADE_SETTLE_ADD_QOQ） 直接投资经营资金增加（DIRECT_INVEST_ADD_QOQ） 收到的税收返还（RECEIVE_TAX_REFUND_QOQ） 买入返售金融资产支付的现金净额（PAY_BUY_RESALE_QOQ）  \
0                             None                              None                            None                                None
1                             None                              None                            None                                None

  处置交易性金融资产的净减少额（DISPOSAL_TFA_REDUCE_QOQ） 购买、处置或发行其他金融工具净减少额（OTHERFINTOOL_REDUCE_QOQ） 客户交易结算资金减少（TRADE_SETTLE_REDUCE_QOQ）  \
0                                    None                                        None                                None
1                                    None                                        None                                None

  直接投资经营资金减少（DIRECT_INVEST_REDUCE_QOQ） 回购业务资金净减少额（REPO_BUSINESS_REDUCE_QOQ） 代理买卖证券支付的现金净额（净减少额）（PAY_AGENT_TRADE_QOQ） 处置可供出售金融资产净增加额（DISPOSAL_AFA_ADD_QOQ）  \
0                                 None                                 None                                     None                                 None
1                                 None                                 None                                     None                                 None

  处置子公司及其他营业单位收到的现金（DISPOSAL_SUBSIDIARY_OTHER_QOQ） 处置可供出售金融资产净减少额（DISPOSAL_AFA_REDUCE_QOQ） 取得借款收到的现金（RECEIVE_LOAN_CASH_QOQ）  \
0                                             None                                    None                             None
1                                             None                                    None                             None

  其中:子公司支付给少数股东的股利、利润（SUBSIDIARY_PAY_DIVIDEND_QOQ） 其中:固定资产折旧、油气资产折耗、生产性生物资产折旧（OILGAS_BIOLOGY_DEPR_QOQ） 财务费用（FINANCE_EXPENSE_QOQ） 可供出售金融资产的减少（AFA_REDUCE_QOQ）  \
0                                             None                                                None                      None                        None
1                                             None                                                None                      None                        None

  处置交易性金融资产净增加额（DISPOSAL_TFA_ADD_YOY） 购买、处置或发行其他金融工具净增加额（OTHERFINTOOL_ADD_YOY） 承销证券收到的现金净额（UNDERWRITE_SECURITY_YOY） 代理买卖证券收到的现金净额（RECEIVE_AGENT_TRADE_YOY）  \
0                                None                                     None                                 None                                   None
1                                None                                     None                                 None                                   None

  买入返售金融资产收到的现金（RECEIVE_BUY_RESALE_YOY） 代理承销证券收到的现金净额（RECEIVE_AGENT_UNDERWRITE_YOY） 回购业务资金净增加额（REPO_BUSINESS_ADD_YOY） 客户交易结算资金增加（TRADE_SETTLE_ADD_YOY）  \
0                                  None                                        None                              None                             None
1                                  None                                        None                              None                             None

  直接投资经营资金增加（DIRECT_INVEST_ADD_YOY） 收到的税收返还（RECEIVE_TAX_REFUND_YOY） 买入返售金融资产支付的现金净额（PAY_BUY_RESALE_YOY） 处置交易性金融资产的净减少额（DISPOSAL_TFA_REDUCE_YOY）  \
0                              None                            None                                None                                    None
1                              None                            None                                None                                    None

  购买、处置或发行其他金融工具净减少额（OTHERFINTOOL_REDUCE_YOY） 客户交易结算资金减少（TRADE_SETTLE_REDUCE_YOY） 直接投资经营资金减少（DIRECT_INVEST_REDUCE_YOY） 回购业务资金净减少额（REPO_BUSINESS_REDUCE_YOY）  \
0                                        None                                None                                 None                                 None
1                                        None                                None                                 None                                 None

  代理买卖证券支付的现金净额（净减少额）（PAY_AGENT_TRADE_YOY） 处置可供出售金融资产净增加额（DISPOSAL_AFA_ADD_YOY） 处置子公司及其他营业单位收到的现金（DISPOSAL_SUBSIDIARY_OTHER_YOY）  \
0                                     None                                 None                                             None
1                                     None                                 None                                             None

  处置可供出售金融资产净减少额（DISPOSAL_AFA_REDUCE_YOY） 取得借款收到的现金（RECEIVE_LOAN_CASH_YOY） 其中:子公司支付给少数股东的股利、利润（SUBSIDIARY_PAY_DIVIDEND_YOY）  \
0                                    None                             None                                             None
1                                    None                             None                                             None

  其中:固定资产折旧、油气资产折耗、生产性生物资产折旧（OILGAS_BIOLOGY_DEPR_YOY） 财务费用（FINANCE_EXPENSE_YOY） 可供出售金融资产的减少（AFA_REDUCE_YOY）  客户存款和同业存放款项净增加额（DEPOSIT_INTERBANK_ADD）  \
0                                                None                      None                        None                           -8.157906e+09
1                                                None                      None                        None                            8.719060e+09

  收到原保险合同保费取得的现金（RECEIVE_ORIGIC_PREMIUM） 收到再保险业务现金净额（RECEIVE_REINSURE_NET） 保户储金及投资款净增加额（INSURED_INVEST_ADD） 收到交易性金融资产现金净额（RECEIVE_TRADE_FINASSET）  \
0                                   None                              None                             None                                  None
1                                   None                              None                             None                                  None

  银行业务及证券业务拆借资金净增加额（BANKSECURITY_LEND_ADD） 存放中央银行和同业款项净减少额（PBC_INTERBANK_REDUCE） 银行及证券业务卖出回购资金净增加额（BANKSECURITY_REPO_ADD）  \
0                                     None                                  None                                     None
1                                     None                                  None                                     None

  银行及证券业务买入返售资金净减少额（BANKSECURITY_RESALE_REDUCE） 支付原保险合同赔付等款项的现金（PAY_ORIGIC_COMPENSATE） 支付再保险业务现金净额（PAY_REINSURE） 银行业务及证券业务拆借资金净减少额（BANKSECURITY_LEND_REDUCE）  \
0                                          None                                   None                      None                                        None
1                                          None                                   None                      None                                        None

  银行业务及证券业务买入返售资金净增加额（BANKSECURITY_RESALE_ADD） 银行业务及证券业务卖出回购资金净减少额（BANKSECURITY_REPO_REDUCE） 支付保单红利的现金（PAY_POLICY_BONUS） 保户储金及投资款净减少额（INSURED_INVEST_REDUCE）  \
0                                         None                                          None                        None                                None
1                                         None                                          None                        None                                None

   存放中央银行和同业款项净增加额（PBC_INTERBANK_ADD） 支付交易性金融资产现金净额（PAY_TRADE_FINASSET） 保户质押贷款净增加额（INSURED_PLA） 收购子公司及其他营业单位支付的现金净额（PURCHASE_SUBSIDIARY_OTHER）  \
0                       -8.199873e+08                              None                    None                                           None
1                       -1.603148e+10                              None                    None                                           None

  处置子公司及其他营业单位流出的现金净额（DISPOSAL_SUBSIDIARY_OUTFLOW） 收到卖出回购金融资产款现金净额（RECEIVE_SELL_REPO） 支付卖出回购金融资产款现金净额（PAY_SELL_REPO） 提取保险责任准备金（EXTRACT_INSURANCE_RESERVE）  \
0                                             None                               None                           None                                 None
1                                             None                               None                           None                                 None

  减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE） 经营活动产生的现金流量净额其他项目（FB_OPERATE_NETCASH_OTHER） 经营活动产生的现金流量净额平衡项目（FB_OPERATE_NETCASH_BALANCE）  \
0                                   None                                        None                                          None
1                                   None                                        None                                          None

  经营活动产生的现金流量净额（FB_NETCASH_OPERATE） 现金及现金等价物净增加额其他项目（FB_CCE_ADD_OTHER） 现金及现金等价物净增加额平衡项目（FB_CCE_ADD_BALANCE） 现金及现金等价物的净增加额（FB_CCE_ADD）  \
0                              None                               None                                 None                      None
1                              None                               None                                 None                      None

   客户存款和同业存放款项净增加额（DEPOSIT_INTERBANK_ADD_QOQ） 收到原保险合同保费取得的现金（RECEIVE_ORIGIC_PREMIUM_QOQ） 收到再保险业务现金净额（RECEIVE_REINSURE_NET_QOQ）  \
0                                 -193.564061                                       None                                  None
1                                  752.597326                                       None                                  None

  保户储金及投资款净增加额（INSURED_INVEST_ADD_QOQ） 收到交易性金融资产现金净额（RECEIVE_TRADE_FINASSET_QOQ） 银行业务及证券业务拆借资金净增加额（BANKSECURITY_LEND_ADD_QOQ）  \
0                                 None                                      None                                         None
1                                 None                                      None                                         None

  存放中央银行和同业款项净减少额（PBC_INTERBANK_REDUCE_QOQ） 银行及证券业务卖出回购资金净增加额（BANKSECURITY_REPO_ADD_QOQ） 银行及证券业务买入返售资金净减少额（BANKSECURITY_RESALE_REDUCE_QOQ）  \
0                                      None                                         None                                              None
1                                      None                                         None                                              None

  支付原保险合同赔付等款项的现金（PAY_ORIGIC_COMPENSATE_QOQ） 支付再保险业务现金净额（PAY_REINSURE_QOQ） 银行业务及证券业务拆借资金净减少额（BANKSECURITY_LEND_REDUCE_QOQ）  \
0                                       None                          None                                            None
1                                       None                          None                                            None

  银行业务及证券业务买入返售资金净增加额（BANKSECURITY_RESALE_ADD_QOQ） 银行业务及证券业务卖出回购资金净减少额（BANKSECURITY_REPO_REDUCE_QOQ） 支付保单红利的现金（PAY_POLICY_BONUS_QOQ）  \
0                                             None                                              None                            None
1                                             None                                              None                            None

  保户储金及投资款净减少额（INSURED_INVEST_REDUCE_QOQ）  存放中央银行和同业款项净增加额（PBC_INTERBANK_ADD_QOQ） 支付交易性金融资产现金净额（PAY_TRADE_FINASSET_QOQ） 保户质押贷款净增加额（INSURED_PLA_QOQ）  \
0                                    None                               94.885142                                  None                        None
1                                    None                             -173.389244                                  None                        None

  收购子公司及其他营业单位支付的现金净额（PURCHASE_SUBSIDIARY_OTHER_QOQ） 处置子公司及其他营业单位流出的现金净额（DISPOSAL_SUBSIDIARY_OUTFLOW_QOQ） 收到卖出回购金融资产款现金净额（RECEIVE_SELL_REPO_QOQ）  \
0                                               None                                                 None                                   None
1                                               None                                                 None                                   None

  支付卖出回购金融资产款现金净额（PAY_SELL_REPO_QOQ） 提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_QOQ） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_QOQ）  \
0                               None                                     None                                       None
1                               None                                     None                                       None

  经营活动产生的现金流量净额其他项目（FB_OPERATE_NETCASH_OTHER_QOQ） 经营活动产生的现金流量净额平衡项目（FB_OPERATE_NETCASH_BALANCE_QOQ） 经营活动产生的现金流量净额（FB_NETCASH_OPERATE_QOQ）  \
0                                            None                                              None                                  None
1                                            None                                              None                                  None

  现金及现金等价物净增加额其他项目（FB_CCE_ADD_OTHER_QOQ） 现金及现金等价物净增加额平衡项目（FB_CCE_ADD_BALANCE_QOQ） 现金及现金等价物的净增加额（FB_CCE_ADD_QOQ） 客户存款和同业存放款项净增加额（DEPOSIT_INTERBANK_ADD_YOY）  \
0                                   None                                     None                          None                                       None
1                                   None                                     None                          None                                       None

  收到原保险合同保费取得的现金（RECEIVE_ORIGIC_PREMIUM_YOY） 收到再保险业务现金净额（RECEIVE_REINSURE_NET_YOY） 保户储金及投资款净增加额（INSURED_INVEST_ADD_YOY）  \
0                                       None                                  None                                 None
1                                       None                                  None                                 None

  收到交易性金融资产现金净额（RECEIVE_TRADE_FINASSET_YOY） 银行业务及证券业务拆借资金净增加额（BANKSECURITY_LEND_ADD_YOY） 存放中央银行和同业款项净减少额（PBC_INTERBANK_REDUCE_YOY）  \
0                                      None                                         None                                      None
1                                      None                                         None                                      None

  银行及证券业务卖出回购资金净增加额（BANKSECURITY_REPO_ADD_YOY） 银行及证券业务买入返售资金净减少额（BANKSECURITY_RESALE_REDUCE_YOY） 支付原保险合同赔付等款项的现金（PAY_ORIGIC_COMPENSATE_YOY）  \
0                                         None                                              None                                       None
1                                         None                                              None                                       None

  支付再保险业务现金净额（PAY_REINSURE_YOY） 银行业务及证券业务拆借资金净减少额（BANKSECURITY_LEND_REDUCE_YOY） 银行业务及证券业务买入返售资金净增加额（BANKSECURITY_RESALE_ADD_YOY）  \
0                          None                                            None                                             None
1                          None                                            None                                             None

  银行业务及证券业务卖出回购资金净减少额（BANKSECURITY_REPO_REDUCE_YOY） 支付保单红利的现金（PAY_POLICY_BONUS_YOY） 保户储金及投资款净减少额（INSURED_INVEST_REDUCE_YOY）  \
0                                              None                            None                                    None
1                                              None                            None                                    None

  存放中央银行和同业款项净增加额（PBC_INTERBANK_ADD_YOY） 支付交易性金融资产现金净额（PAY_TRADE_FINASSET_YOY） 保户质押贷款净增加额（INSURED_PLA_YOY） 收购子公司及其他营业单位支付的现金净额（PURCHASE_SUBSIDIARY_OTHER_YOY）  \
0                                   None                                  None                        None                                               None
1                                   None                                  None                        None                                               None

  处置子公司及其他营业单位流出的现金净额（DISPOSAL_SUBSIDIARY_OUTFLOW_YOY） 收到卖出回购金融资产款现金净额（RECEIVE_SELL_REPO_YOY） 支付卖出回购金融资产款现金净额（PAY_SELL_REPO_YOY）  \
0                                                 None                                   None                               None
1                                                 None                                   None                               None

  提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_YOY） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_YOY） 经营活动产生的现金流量净额其他项目（FB_OPERATE_NETCASH_OTHER_YOY）  \
0                                     None                                       None                                            None
1                                     None                                       None                                            None

  经营活动产生的现金流量净额平衡项目（FB_OPERATE_NETCASH_BALANCE_YOY） 经营活动产生的现金流量净额（FB_NETCASH_OPERATE_YOY） 现金及现金等价物净增加额其他项目（FB_CCE_ADD_OTHER_YOY）  \
0                                              None                                  None                                   None
1                                              None                                  None                                   None

  现金及现金等价物净增加额平衡项目（FB_CCE_ADD_BALANCE_YOY） 现金及现金等价物的净增加额（FB_CCE_ADD_YOY）  销售商品、提供劳务收到的现金（SALES_SERVICES） 向其他金融机构拆入资金净增加额（OFI_BF_ADD）  \
0                                     None                          None                    4.510106e+10                        None
1                                     None                          None                    4.202911e+10                        None

  发放贷款及垫款的净减少额（LOAN_ADVANCE_REDUCE）  购买商品、接受劳务支付的现金（BUY_SERVICES） 减少质押和定期存款所收到的现金（REDUCE_PLEDGE_TIMEDEPOSITS） 质押贷款净增加额（PLEDGE_LOAN_ADD）  \
0                              None                  3.405991e+09                                        None                      None
1                              None                  2.907632e+09                                        None                      None

  增加质押和定期存款所支付的现金（ADD_PLEDGE_TIMEDEPOSITS） 购买子公司少数股权而支付的现金（BUY_SUBSIDIARY_EQUITY） 其中:子公司减资支付给少数股东的现金（SUBSIDIARY_REDUCE_CASH）  \
0                                     None                                   None                                       None
1                                     None                                   None                                       None

   销售商品、提供劳务收到的现金（SALES_SERVICES_QOQ） 向其他金融机构拆入资金净增加额（OFI_BF_ADD_QOQ） 发放贷款及垫款的净减少额（LOAN_ADVANCE_REDUCE_QOQ）  购买商品、接受劳务支付的现金（BUY_SERVICES_QOQ）  \
0                            7.309094                            None                                  None                         17.139678
1                          -25.470511                            None                                  None                         -9.455152

  减少质押和定期存款所收到的现金（REDUCE_PLEDGE_TIMEDEPOSITS_QOQ） 质押贷款净增加额（PLEDGE_LOAN_ADD_QOQ） 增加质押和定期存款所支付的现金（ADD_PLEDGE_TIMEDEPOSITS_QOQ）  \
0                                            None                          None                                         None
1                                            None                          None                                         None

  购买子公司少数股权而支付的现金（BUY_SUBSIDIARY_EQUITY_QOQ） 其中:子公司减资支付给少数股东的现金（SUBSIDIARY_REDUCE_CASH_QOQ） 投资性房地产折旧（IR_DEPR） 递延收益摊销（DEFER_INCOME_AMORTIZE）  \
0                                       None                                           None              None                          None
1                                       None                                           None              None                          None

  待摊费用的减少（PREPAID_EXPENSE_REDUCE） 预提费用的增加（ACCRUED_EXPENSE_ADD） 预计负债的增加（PREDICT_LIAB_ADD） 经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHERNOTE）  \
0                            None                         None                      None                                         None
1                            None                         None                      None                                         None

  经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCENOTE） 经营活动产生的现金流量净额（NETCASH_OPERATENOTE） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHERNOTE） 现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCENOTE）  \
0                                           None                               None                                None                                  None
1                                           None                               None                                None                                  None

  现金及现金等价物的净增加额（CCE_ADDNOTE） 少数股东损益（MINORITY_INTEREST） 投资性房地产折旧（IR_DEPR_QOQ） 递延收益摊销（DEFER_INCOME_AMORTIZE_QOQ） 待摊费用的减少（PREPAID_EXPENSE_REDUCE_QOQ）  \
0                       None                      None                  None                              None                                None
1                       None                      None                  None                              None                                None

  预提费用的增加（ACCRUED_EXPENSE_ADD_QOQ） 预计负债的增加（PREDICT_LIAB_ADD_QOQ） 经营活动产生的现金流量净额其他项目（OPERATE_NETCASH_OTHERNOTE_QOQ）  \
0                             None                          None                                             None
1                             None                          None                                             None

  经营活动产生的现金流量净额平衡项目（OPERATE_NETCASH_BALANCENOTE_QOQ） 经营活动产生的现金流量净额（NETCASH_OPERATENOTE_QOQ） 现金及现金等价物净增加额其他项目（CCE_ADD_OTHERNOTE_QOQ）  \
0                                               None                                   None                                    None
1                                               None                                   None                                    None

  现金及现金等价物净增加额平衡项目（CCE_ADD_BALANCENOTE_QOQ） 现金及现金等价物的净增加额（CCE_ADDNOTE_QOQ） 少数股东损益（MINORITY_INTEREST_QOQ）
0                                      None                           None                          None
1                                      None                           None                          None
```
