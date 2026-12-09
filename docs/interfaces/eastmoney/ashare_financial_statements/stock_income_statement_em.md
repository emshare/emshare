# A 股完整利润表接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_income_statement/stock_income_statement_em.py`

## 接口名称

`stock_income_statement_em` / `df_stock_income_statement_em`：单只 A 股 F10 完整利润表；report 全部报告期、yearly 仅年报、quarterly 单季度；对应 GINCOME / BINCOME / SINCOME / IINCOME 及其 QC 单季报表

## 目标地址

- <https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600519#/cwfx/lrb>

## 描述

数据来自东方财富 F10 财务分析的完整利润表。接口按 `ORG_TYPE` 选择数据中心报表：通用企业 `RPT_F10_FINANCE_GINCOME`、银行 `RPT_F10_FINANCE_BINCOME`、证券 `RPT_F10_FINANCE_SINCOME`、保险 `RPT_F10_FINANCE_IINCOME`；`quarterly` 使用对应的 `GINCOMEQC` / `BINCOMEQC` / `SINCOMEQC` / `IINCOMEQC` 单季报表。返回 `DataRecordPage`，按 `REPORT_DATE` 倒序，自动翻完全部页。

`report` / `yearly` 共用 278 列跨行业并集，`quarterly` 使用 401 列单季字段集；字段名沿用上游列名。单只股票只返回其公司类型包含的字段，其余字段为 `None`。退市股票使用 `report`，由通用企业报表返回历史报告期。

## dataset 与条件

| dataset | 含义 | 字段与时间 |
| --- | --- | --- |
| `report` | 按报告期 | 返回全部季末报告期；收入、利润为年初至报告期末累计值 |
| `yearly` | 按年度 | 仅年报报告期，即 `12-31` 报告期 |
| `quarterly` | 按单季度 | 使用上游 QC 报表，收入、利润为单季值；与报告期累计口径不可混用 |

`start_date` / `end_date` 按 `REPORT_DATE` 筛选，使用 `YYYYMMDD`，包含两端。两端留空取该股票上游现存的全部历史；只给起始日取到北京时间今天；只给结束日只查该日。`company_type` 为 `auto` 时先查 `RPT_F10_FINANCE_MAINFINADATA` 的 `ORG_TYPE`；探测无数据时按通用企业处理。未知 dataset、市场、非法代码、日期和错误文本参数类型在创建客户端前抛 `ValueError`。

数据中心单页 500 条，自动分页。记录身份为 `SECUCODE` 与 `REPORT_DATE`；缺页、重复页或总数漂移会整轮重取，仍不完整抛 `IncompleteReportError`。返回空结果时保留当前 dataset 的字段和中文列。

## 字段语义与单位

字段为 F10 报表原始科目，金额字段单位为元，`*_YOY`、`*_RATIO`、`*_QOQ` 等同比或比例字段为上游百分数。字段表逐列列出中文标签；东方财富页面未展示的少数新准则字段保留上游列名并标注“未核实”。客户端不把报告期累计值拆成单季，也不把单季值累加为报告期。字段语义验收状态与未核实字段清单见 [交付记录](../../../f10-statements-acceptance-2026-12-09.md)。

## 输入参数 `StockIncomeStatementQuery`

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

报表：`RPT_F10_FINANCE_{G/B/S/I}INCOME`。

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
| `TOTAL_OPERATE_INCOME` | `TOTAL_OPERATE_INCOME` | 元 | 营业总收入 |
| `TOTAL_OPERATE_INCOME_YOY` | `TOTAL_OPERATE_INCOME_YOY` | % | 营业总收入 |
| `OPERATE_INCOME` | `OPERATE_INCOME` | 元 | 营业收入 |
| `OPERATE_INCOME_YOY` | `OPERATE_INCOME_YOY` | % | 营业收入 |
| `INTEREST_INCOME` | `INTEREST_INCOME` | 元 | 利息收入 |
| `INTEREST_INCOME_YOY` | `INTEREST_INCOME_YOY` | % | 利息收入 |
| `EARNED_PREMIUM` | `EARNED_PREMIUM` | 元 | 已赚保费(元) |
| `EARNED_PREMIUM_YOY` | `EARNED_PREMIUM_YOY` | % | 已赚保费 |
| `FEE_COMMISSION_INCOME` | `FEE_COMMISSION_INCOME` | 元 | 手续费及佣金收入 |
| `FEE_COMMISSION_INCOME_YOY` | `FEE_COMMISSION_INCOME_YOY` | % | 手续费及佣金收入 |
| `OTHER_BUSINESS_INCOME` | `OTHER_BUSINESS_INCOME` | 元 | 其他业务收入 |
| `OTHER_BUSINESS_INCOME_YOY` | `OTHER_BUSINESS_INCOME_YOY` | % | 其他业务收入 |
| `TOI_OTHER` | `TOI_OTHER` | 元 | 营业总收入其他项目 |
| `TOI_OTHER_YOY` | `TOI_OTHER_YOY` | % | 营业总收入其他项目 |
| `TOTAL_OPERATE_COST` | `TOTAL_OPERATE_COST` | 元 | 营业总成本 |
| `TOTAL_OPERATE_COST_YOY` | `TOTAL_OPERATE_COST_YOY` | % | 营业总成本 |
| `OPERATE_COST` | `OPERATE_COST` | 元 | 营业成本 |
| `OPERATE_COST_YOY` | `OPERATE_COST_YOY` | % | 营业成本 |
| `INTEREST_EXPENSE` | `INTEREST_EXPENSE` | 元 | 利息支出 |
| `INTEREST_EXPENSE_YOY` | `INTEREST_EXPENSE_YOY` | % | 利息支出 |
| `FEE_COMMISSION_EXPENSE` | `FEE_COMMISSION_EXPENSE` | 元 | 手续费及佣金支出 |
| `FEE_COMMISSION_EXPENSE_YOY` | `FEE_COMMISSION_EXPENSE_YOY` | % | 手续费及佣金支出 |
| `RESEARCH_EXPENSE` | `RESEARCH_EXPENSE` | 元 | 研发费用 |
| `RESEARCH_EXPENSE_YOY` | `RESEARCH_EXPENSE_YOY` | % | 研发费用 |
| `SURRENDER_VALUE` | `SURRENDER_VALUE` | 元 | 退保金 |
| `SURRENDER_VALUE_YOY` | `SURRENDER_VALUE_YOY` | % | 退保金 |
| `NET_COMPENSATE_EXPENSE` | `NET_COMPENSATE_EXPENSE` | 元 | 赔付支出净额 |
| `NET_COMPENSATE_EXPENSE_YOY` | `NET_COMPENSATE_EXPENSE_YOY` | % | 赔付支出净额 |
| `NET_CONTRACT_RESERVE` | `NET_CONTRACT_RESERVE` | 元 | 提取保险合同准备金净额 |
| `NET_CONTRACT_RESERVE_YOY` | `NET_CONTRACT_RESERVE_YOY` | % | 提取保险合同准备金净额 |
| `POLICY_BONUS_EXPENSE` | `POLICY_BONUS_EXPENSE` | 元 | 保单红利支出 |
| `POLICY_BONUS_EXPENSE_YOY` | `POLICY_BONUS_EXPENSE_YOY` | % | 保单红利支出 |
| `REINSURE_EXPENSE` | `REINSURE_EXPENSE` | 元 | 分保费用 |
| `REINSURE_EXPENSE_YOY` | `REINSURE_EXPENSE_YOY` | % | 分保费用 |
| `OTHER_BUSINESS_COST` | `OTHER_BUSINESS_COST` | 元 | 其他业务成本 |
| `OTHER_BUSINESS_COST_YOY` | `OTHER_BUSINESS_COST_YOY` | % | 其他业务成本 |
| `OPERATE_TAX_ADD` | `OPERATE_TAX_ADD` | 元 | 税金及附加 |
| `OPERATE_TAX_ADD_YOY` | `OPERATE_TAX_ADD_YOY` | % | 税金及附加 |
| `SALE_EXPENSE` | `SALE_EXPENSE` | 元 | 销售费用 |
| `SALE_EXPENSE_YOY` | `SALE_EXPENSE_YOY` | % | 销售费用 |
| `MANAGE_EXPENSE` | `MANAGE_EXPENSE` | 元 | 管理费用 |
| `MANAGE_EXPENSE_YOY` | `MANAGE_EXPENSE_YOY` | % | 管理费用 |
| `ME_RESEARCH_EXPENSE` | `ME_RESEARCH_EXPENSE` | 元 | 上游列名 ME_RESEARCH_EXPENSE（未核实） |
| `ME_RESEARCH_EXPENSE_YOY` | `ME_RESEARCH_EXPENSE_YOY` | % | 上游列名 ME_RESEARCH_EXPENSE_YOY（未核实） |
| `FINANCE_EXPENSE` | `FINANCE_EXPENSE` | 元 | 财务费用 |
| `FINANCE_EXPENSE_YOY` | `FINANCE_EXPENSE_YOY` | % | 财务费用 |
| `FE_INTEREST_EXPENSE` | `FE_INTEREST_EXPENSE` | 元 | 其中:利息费用 |
| `FE_INTEREST_EXPENSE_YOY` | `FE_INTEREST_EXPENSE_YOY` | % | 其中:利息费用 |
| `FE_INTEREST_INCOME` | `FE_INTEREST_INCOME` | 元 | 其中:利息收入 |
| `FE_INTEREST_INCOME_YOY` | `FE_INTEREST_INCOME_YOY` | % | 其中:利息收入 |
| `ASSET_IMPAIRMENT_LOSS` | `ASSET_IMPAIRMENT_LOSS` | 元 | 资产减值损失 |
| `ASSET_IMPAIRMENT_LOSS_YOY` | `ASSET_IMPAIRMENT_LOSS_YOY` | % | 资产减值损失 |
| `CREDIT_IMPAIRMENT_LOSS` | `CREDIT_IMPAIRMENT_LOSS` | 元 | 信用减值损失 |
| `CREDIT_IMPAIRMENT_LOSS_YOY` | `CREDIT_IMPAIRMENT_LOSS_YOY` | % | 信用减值损失 |
| `TOC_OTHER` | `TOC_OTHER` | 元 | 营业总成本其他项目 |
| `TOC_OTHER_YOY` | `TOC_OTHER_YOY` | % | 营业总成本其他项目 |
| `FAIRVALUE_CHANGE_INCOME` | `FAIRVALUE_CHANGE_INCOME` | 元 | 加:公允价值变动收益 |
| `FAIRVALUE_CHANGE_INCOME_YOY` | `FAIRVALUE_CHANGE_INCOME_YOY` | % | 加:公允价值变动收益 |
| `INVEST_INCOME` | `INVEST_INCOME` | 元 | 加:投资收益 |
| `INVEST_INCOME_YOY` | `INVEST_INCOME_YOY` | % | 加:投资收益 |
| `INVEST_JOINT_INCOME` | `INVEST_JOINT_INCOME` | 元 | 其中:对联营企业和合营企业的投资收益 |
| `INVEST_JOINT_INCOME_YOY` | `INVEST_JOINT_INCOME_YOY` | % | 其中:对联营企业和合营企业的投资收益 |
| `NET_EXPOSURE_INCOME` | `NET_EXPOSURE_INCOME` | 元 | 净敞口套期收益 |
| `NET_EXPOSURE_INCOME_YOY` | `NET_EXPOSURE_INCOME_YOY` | % | 净敞口套期收益 |
| `EXCHANGE_INCOME` | `EXCHANGE_INCOME` | 元 | 汇兑收益 |
| `EXCHANGE_INCOME_YOY` | `EXCHANGE_INCOME_YOY` | % | 汇兑收益 |
| `ASSET_DISPOSAL_INCOME` | `ASSET_DISPOSAL_INCOME` | 元 | 资产处置收益 |
| `ASSET_DISPOSAL_INCOME_YOY` | `ASSET_DISPOSAL_INCOME_YOY` | % | 资产处置收益 |
| `ASSET_IMPAIRMENT_INCOME` | `ASSET_IMPAIRMENT_INCOME` | 元 | 资产减值损失(新) |
| `ASSET_IMPAIRMENT_INCOME_YOY` | `ASSET_IMPAIRMENT_INCOME_YOY` | % | 资产减值损失(新) |
| `CREDIT_IMPAIRMENT_INCOME` | `CREDIT_IMPAIRMENT_INCOME` | 元 | 信用减值损失(新) |
| `CREDIT_IMPAIRMENT_INCOME_YOY` | `CREDIT_IMPAIRMENT_INCOME_YOY` | % | 信用减值损失(新) |
| `OTHER_INCOME` | `OTHER_INCOME` | 元 | 其他收益 |
| `OTHER_INCOME_YOY` | `OTHER_INCOME_YOY` | % | 其他收益 |
| `OPERATE_PROFIT_OTHER` | `OPERATE_PROFIT_OTHER` | 元 | 营业利润其他项目 |
| `OPERATE_PROFIT_OTHER_YOY` | `OPERATE_PROFIT_OTHER_YOY` | % | 营业利润其他项目 |
| `OPERATE_PROFIT_BALANCE` | `OPERATE_PROFIT_BALANCE` | 元 | 营业利润平衡项目 |
| `OPERATE_PROFIT_BALANCE_YOY` | `OPERATE_PROFIT_BALANCE_YOY` | % | 营业利润平衡项目 |
| `OPERATE_PROFIT` | `OPERATE_PROFIT` | 元 | 营业利润 |
| `OPERATE_PROFIT_YOY` | `OPERATE_PROFIT_YOY` | % | 营业利润 |
| `NONBUSINESS_INCOME` | `NONBUSINESS_INCOME` | 元 | 加:营业外收入 |
| `NONBUSINESS_INCOME_YOY` | `NONBUSINESS_INCOME_YOY` | % | 加:营业外收入 |
| `NONCURRENT_DISPOSAL_INCOME` | `NONCURRENT_DISPOSAL_INCOME` | 元 | 其中:非流动资产处置利得 |
| `NONCURRENT_DISPOSAL_INCOME_YOY` | `NONCURRENT_DISPOSAL_INCOME_YOY` | % | 其中:非流动资产处置利得 |
| `NONBUSINESS_EXPENSE` | `NONBUSINESS_EXPENSE` | 元 | 减:营业外支出 |
| `NONBUSINESS_EXPENSE_YOY` | `NONBUSINESS_EXPENSE_YOY` | % | 减:营业外支出 |
| `NONCURRENT_DISPOSAL_LOSS` | `NONCURRENT_DISPOSAL_LOSS` | 元 | 其中:非流动资产处置净损失 |
| `NONCURRENT_DISPOSAL_LOSS_YOY` | `NONCURRENT_DISPOSAL_LOSS_YOY` | % | 其中:非流动资产处置净损失 |
| `EFFECT_TP_OTHER` | `EFFECT_TP_OTHER` | 元 | 加:影响利润总额的其他项目 |
| `EFFECT_TP_OTHER_YOY` | `EFFECT_TP_OTHER_YOY` | % | 加:影响利润总额的其他项目 |
| `TOTAL_PROFIT_BALANCE` | `TOTAL_PROFIT_BALANCE` | 元 | 利润总额平衡项目 |
| `TOTAL_PROFIT_BALANCE_YOY` | `TOTAL_PROFIT_BALANCE_YOY` | % | 利润总额平衡项目 |
| `TOTAL_PROFIT` | `TOTAL_PROFIT` | 元 | 利润总额 |
| `TOTAL_PROFIT_YOY` | `TOTAL_PROFIT_YOY` | % | 利润总额 |
| `INCOME_TAX` | `INCOME_TAX` | 元 | 减:所得税 |
| `INCOME_TAX_YOY` | `INCOME_TAX_YOY` | % | 减:所得税 |
| `EFFECT_NETPROFIT_OTHER` | `EFFECT_NETPROFIT_OTHER` | 元 | 加:影响净利润的其他项目 |
| `EFFECT_NETPROFIT_OTHER_YOY` | `EFFECT_NETPROFIT_OTHER_YOY` | % | 加:影响净利润的其他项目 |
| `EFFECT_NETPROFIT_BALANCE` | `EFFECT_NETPROFIT_BALANCE` | 元 | 影响净利润的平衡项目 |
| `EFFECT_NETPROFIT_BALANCE_YOY` | `EFFECT_NETPROFIT_BALANCE_YOY` | % | 影响净利润的平衡项目 |
| `UNCONFIRM_INVEST_LOSS` | `UNCONFIRM_INVEST_LOSS` | 元 | 未确定的投资损失 |
| `UNCONFIRM_INVEST_LOSS_YOY` | `UNCONFIRM_INVEST_LOSS_YOY` | % | 未确定的投资损失 |
| `NETPROFIT` | `NETPROFIT` | 元 | 净利润 |
| `NETPROFIT_YOY` | `NETPROFIT_YOY` | % | 净利润 |
| `PRECOMBINE_PROFIT` | `PRECOMBINE_PROFIT` | 元 | 其中:被合并方在合并前实现利润 |
| `PRECOMBINE_PROFIT_YOY` | `PRECOMBINE_PROFIT_YOY` | % | 其中:被合并方在合并前实现利润 |
| `CONTINUED_NETPROFIT` | `CONTINUED_NETPROFIT` | 元 | 持续经营净利润 |
| `CONTINUED_NETPROFIT_YOY` | `CONTINUED_NETPROFIT_YOY` | % | 持续经营净利润 |
| `DISCONTINUED_NETPROFIT` | `DISCONTINUED_NETPROFIT` | 元 | 终止经营净利润 |
| `DISCONTINUED_NETPROFIT_YOY` | `DISCONTINUED_NETPROFIT_YOY` | % | 终止经营净利润 |
| `PARENT_NETPROFIT` | `PARENT_NETPROFIT` | 元 | 归属于母公司股东的净利润 |
| `PARENT_NETPROFIT_YOY` | `PARENT_NETPROFIT_YOY` | % | 归属于母公司股东的净利润 |
| `MINORITY_INTEREST` | `MINORITY_INTEREST` | 元 | 少数股东损益 |
| `MINORITY_INTEREST_YOY` | `MINORITY_INTEREST_YOY` | % | 少数股东损益 |
| `DEDUCT_PARENT_NETPROFIT` | `DEDUCT_PARENT_NETPROFIT` | 元 | 扣除非经常性损益后的净利润 |
| `DEDUCT_PARENT_NETPROFIT_YOY` | `DEDUCT_PARENT_NETPROFIT_YOY` | % | 扣除非经常性损益后的净利润 |
| `NETPROFIT_OTHER` | `NETPROFIT_OTHER` | 元 | 净利润其他项目 |
| `NETPROFIT_OTHER_YOY` | `NETPROFIT_OTHER_YOY` | % | 净利润其他项目 |
| `NETPROFIT_BALANCE` | `NETPROFIT_BALANCE` | 元 | 净利润差额(合计平衡项目) |
| `NETPROFIT_BALANCE_YOY` | `NETPROFIT_BALANCE_YOY` | % | 净利润差额(合计平衡项目) |
| `BASIC_EPS` | `BASIC_EPS` | 元 | 基本每股收益 |
| `BASIC_EPS_YOY` | `BASIC_EPS_YOY` | % | 基本每股收益 |
| `DILUTED_EPS` | `DILUTED_EPS` | 元 | 稀释每股收益 |
| `DILUTED_EPS_YOY` | `DILUTED_EPS_YOY` | % | 稀释每股收益 |
| `OTHER_COMPRE_INCOME` | `OTHER_COMPRE_INCOME` | 元 | 其他综合收益 |
| `OTHER_COMPRE_INCOME_YOY` | `OTHER_COMPRE_INCOME_YOY` | % | 其他综合收益 |
| `PARENT_OCI` | `PARENT_OCI` | 元 | 归属于母公司股东的其他综合收益 |
| `PARENT_OCI_YOY` | `PARENT_OCI_YOY` | % | 归属于母公司股东的其他综合收益 |
| `MINORITY_OCI` | `MINORITY_OCI` | 元 | 归属于少数股东的其他综合收益 |
| `MINORITY_OCI_YOY` | `MINORITY_OCI_YOY` | % | 归属于少数股东的其他综合收益 |
| `PARENT_OCI_OTHER` | `PARENT_OCI_OTHER` | 元 | 上游列名 PARENT_OCI_OTHER（未核实） |
| `PARENT_OCI_OTHER_YOY` | `PARENT_OCI_OTHER_YOY` | % | 上游列名 PARENT_OCI_OTHER_YOY（未核实） |
| `PARENT_OCI_BALANCE` | `PARENT_OCI_BALANCE` | 元 | 上游列名 PARENT_OCI_BALANCE（未核实） |
| `PARENT_OCI_BALANCE_YOY` | `PARENT_OCI_BALANCE_YOY` | % | 上游列名 PARENT_OCI_BALANCE_YOY（未核实） |
| `UNABLE_OCI` | `UNABLE_OCI` | 元 | 归属于母公司的不能重分类进损益的其他综合收益 |
| `UNABLE_OCI_YOY` | `UNABLE_OCI_YOY` | % | 归属于母公司的不能重分类进损益的其他综合收益同比增长 |
| `CREDITRISK_FAIRVALUE_CHANGE` | `CREDITRISK_FAIRVALUE_CHANGE` | 元 | 上游列名 CREDITRISK_FAIRVALUE_CHANGE（未核实） |
| `CREDITRISK_FAIRVALUE_CHANGE_YOY` | `CREDITRISK_FAIRVALUE_CHANGE_YOY` | % | 上游列名 CREDITRISK_FAIRVALUE_CHANGE_YOY（未核实） |
| `OTHERRIGHT_FAIRVALUE_CHANGE` | `OTHERRIGHT_FAIRVALUE_CHANGE` | 元 | 其他权益工具投资公允价值变动 |
| `OTHERRIGHT_FAIRVALUE_CHANGE_YOY` | `OTHERRIGHT_FAIRVALUE_CHANGE_YOY` | % | 其他权益工具投资公允价值变动同比增长 |
| `SETUP_PROFIT_CHANGE` | `SETUP_PROFIT_CHANGE` | 元 | 设定受益计划变动额 |
| `SETUP_PROFIT_CHANGE_YOY` | `SETUP_PROFIT_CHANGE_YOY` | % | 设定受益计划变动额同比增长 |
| `RIGHTLAW_UNABLE_OCI` | `RIGHTLAW_UNABLE_OCI` | 元 | 权益法下不能转损益的其他综合收益 |
| `RIGHTLAW_UNABLE_OCI_YOY` | `RIGHTLAW_UNABLE_OCI_YOY` | % | 权益法下不能转损益的其他综合收益同比增长 |
| `UNABLE_OCI_OTHER` | `UNABLE_OCI_OTHER` | 元 | 上游列名 UNABLE_OCI_OTHER（未核实） |
| `UNABLE_OCI_OTHER_YOY` | `UNABLE_OCI_OTHER_YOY` | % | 上游列名 UNABLE_OCI_OTHER_YOY（未核实） |
| `UNABLE_OCI_BALANCE` | `UNABLE_OCI_BALANCE` | 元 | 上游列名 UNABLE_OCI_BALANCE（未核实） |
| `UNABLE_OCI_BALANCE_YOY` | `UNABLE_OCI_BALANCE_YOY` | % | 上游列名 UNABLE_OCI_BALANCE_YOY（未核实） |
| `ABLE_OCI` | `ABLE_OCI` | 元 | 归属于母公司的将重分类进损益的其他综合收益 |
| `ABLE_OCI_YOY` | `ABLE_OCI_YOY` | % | 归属于母公司的将重分类进损益的其他综合收益同比增长 |
| `RIGHTLAW_ABLE_OCI` | `RIGHTLAW_ABLE_OCI` | 元 | 权益法下可转损益的其他综合收益 |
| `RIGHTLAW_ABLE_OCI_YOY` | `RIGHTLAW_ABLE_OCI_YOY` | % | 权益法下可转损益的其他综合收益同比增长 |
| `AFA_FAIRVALUE_CHANGE` | `AFA_FAIRVALUE_CHANGE` | 元 | 其中:可供出售金融资产公允价值变动损益 |
| `AFA_FAIRVALUE_CHANGE_YOY` | `AFA_FAIRVALUE_CHANGE_YOY` | % | 其中:可供出售金融资产公允价值变动损益 |
| `HMI_AFA` | `HMI_AFA` | 元 | 上游列名 HMI_AFA（未核实） |
| `HMI_AFA_YOY` | `HMI_AFA_YOY` | % | 上游列名 HMI_AFA_YOY（未核实） |
| `CASHFLOW_HEDGE_VALID` | `CASHFLOW_HEDGE_VALID` | 元 | 现金流量套期储备 |
| `CASHFLOW_HEDGE_VALID_YOY` | `CASHFLOW_HEDGE_VALID_YOY` | % | 现金流量套期储备同比增长 |
| `CREDITOR_FAIRVALUE_CHANGE` | `CREDITOR_FAIRVALUE_CHANGE` | 元 | 债权投资公允价值变动 |
| `CREDITOR_FAIRVALUE_CHANGE_YOY` | `CREDITOR_FAIRVALUE_CHANGE_YOY` | % | 债权投资公允价值变动同比增长 |
| `CREDITOR_IMPAIRMENT_RESERVE` | `CREDITOR_IMPAIRMENT_RESERVE` | 元 | 债权投资信用减值准备 |
| `CREDITOR_IMPAIRMENT_RESERVE_YOY` | `CREDITOR_IMPAIRMENT_RESERVE_YOY` | % | 债权投资信用减值准备同比增长 |
| `FINANCE_OCI_AMT` | `FINANCE_OCI_AMT` | 元 | 金融资产重分类计入其他综合收益的金额 |
| `FINANCE_OCI_AMT_YOY` | `FINANCE_OCI_AMT_YOY` | % | 金融资产重分类计入其他综合收益的金额同比增长 |
| `CONVERT_DIFF` | `CONVERT_DIFF` | 元 | 外币报表折算差额 |
| `CONVERT_DIFF_YOY` | `CONVERT_DIFF_YOY` | % | 外币报表折算差额 |
| `ABLE_OCI_OTHER` | `ABLE_OCI_OTHER` | 元 | 上游列名 ABLE_OCI_OTHER（未核实） |
| `ABLE_OCI_OTHER_YOY` | `ABLE_OCI_OTHER_YOY` | % | 上游列名 ABLE_OCI_OTHER_YOY（未核实） |
| `ABLE_OCI_BALANCE` | `ABLE_OCI_BALANCE` | 元 | 上游列名 ABLE_OCI_BALANCE（未核实） |
| `ABLE_OCI_BALANCE_YOY` | `ABLE_OCI_BALANCE_YOY` | % | 上游列名 ABLE_OCI_BALANCE_YOY（未核实） |
| `OCI_OTHER` | `OCI_OTHER` | 元 | 上游列名 OCI_OTHER（未核实） |
| `OCI_OTHER_YOY` | `OCI_OTHER_YOY` | % | 上游列名 OCI_OTHER_YOY（未核实） |
| `OCI_BALANCE` | `OCI_BALANCE` | 元 | 上游列名 OCI_BALANCE（未核实） |
| `OCI_BALANCE_YOY` | `OCI_BALANCE_YOY` | % | 上游列名 OCI_BALANCE_YOY（未核实） |
| `TOTAL_COMPRE_INCOME` | `TOTAL_COMPRE_INCOME` | 元 | 综合收益总额 |
| `TOTAL_COMPRE_INCOME_YOY` | `TOTAL_COMPRE_INCOME_YOY` | % | 综合收益总额 |
| `PARENT_TCI` | `PARENT_TCI` | 元 | 归属于母公司股东的综合收益总额 |
| `PARENT_TCI_YOY` | `PARENT_TCI_YOY` | % | 归属于母公司股东的综合收益总额 |
| `MINORITY_TCI` | `MINORITY_TCI` | 元 | 归属于少数股东的综合收益总额 |
| `MINORITY_TCI_YOY` | `MINORITY_TCI_YOY` | % | 归属于少数股东的综合收益总额 |
| `PRECOMBINE_TCI` | `PRECOMBINE_TCI` | 元 | 上游列名 PRECOMBINE_TCI（未核实） |
| `PRECOMBINE_TCI_YOY` | `PRECOMBINE_TCI_YOY` | % | 上游列名 PRECOMBINE_TCI_YOY（未核实） |
| `EFFECT_TCI_BALANCE` | `EFFECT_TCI_BALANCE` | 元 | 上游列名 EFFECT_TCI_BALANCE（未核实） |
| `EFFECT_TCI_BALANCE_YOY` | `EFFECT_TCI_BALANCE_YOY` | % | 上游列名 EFFECT_TCI_BALANCE_YOY（未核实） |
| `TCI_OTHER` | `TCI_OTHER` | 元 | 上游列名 TCI_OTHER（未核实） |
| `TCI_OTHER_YOY` | `TCI_OTHER_YOY` | % | 上游列名 TCI_OTHER_YOY（未核实） |
| `TCI_BALANCE` | `TCI_BALANCE` | 元 | 上游列名 TCI_BALANCE（未核实） |
| `TCI_BALANCE_YOY` | `TCI_BALANCE_YOY` | % | 上游列名 TCI_BALANCE_YOY（未核实） |
| `ACF_END_INCOME` | `ACF_END_INCOME` | 元 | 上游列名 ACF_END_INCOME（未核实） |
| `ACF_END_INCOME_YOY` | `ACF_END_INCOME_YOY` | % | 上游列名 ACF_END_INCOME_YOY（未核实） |
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `INTEREST_NI` | `INTEREST_NI` | 元 | 利息净收入 |
| `INTEREST_NI_YOY` | `INTEREST_NI_YOY` | % | 利息净收入 |
| `FEE_COMMISSION_NI` | `FEE_COMMISSION_NI` | 元 | 手续费及佣金净收入 |
| `FEE_COMMISSION_NI_YOY` | `FEE_COMMISSION_NI_YOY` | % | 手续费及佣金净收入 |
| `OPERATE_INCOME_OTHER` | `OPERATE_INCOME_OTHER` | 元 | 营业收入其他项目 |
| `OPERATE_INCOME_OTHER_YOY` | `OPERATE_INCOME_OTHER_YOY` | % | 营业收入其他项目 |
| `OPERATE_INCOME_BALANCE` | `OPERATE_INCOME_BALANCE` | 元 | 营业收入平衡项目 |
| `OPERATE_INCOME_BALANCE_YOY` | `OPERATE_INCOME_BALANCE_YOY` | % | 营业收入平衡项目 |
| `OPERATE_EXPENSE` | `OPERATE_EXPENSE` | 元 | 营业支出 |
| `OPERATE_EXPENSE_YOY` | `OPERATE_EXPENSE_YOY` | % | 营业支出 |
| `BUSINESS_MANAGE_EXPENSE` | `BUSINESS_MANAGE_EXPENSE` | 元 | 业务及管理费 |
| `BUSINESS_MANAGE_EXPENSE_YOY` | `BUSINESS_MANAGE_EXPENSE_YOY` | % | 业务及管理费 |
| `OPERATE_EXPENSE_OTHER` | `OPERATE_EXPENSE_OTHER` | 元 | 营业支出其他项目 |
| `OPERATE_EXPENSE_OTHER_YOY` | `OPERATE_EXPENSE_OTHER_YOY` | % | 营业支出其他项目 |
| `OPERATE_EXPENSE_BALANCE` | `OPERATE_EXPENSE_BALANCE` | 元 | 营业支出平衡项目 |
| `OPERATE_EXPENSE_BALANCE_YOY` | `OPERATE_EXPENSE_BALANCE_YOY` | % | 营业支出平衡项目 |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `AGENT_SECURITY_NI` | `AGENT_SECURITY_NI` | 元 | 其中:代理买卖证券业务净收入 |
| `SECURITY_UNDERWRITE_NI` | `SECURITY_UNDERWRITE_NI` | 元 | 其中:证券承销业务净收入 |
| `ASSET_MANAGE_NI` | `ASSET_MANAGE_NI` | 元 | 其中:受托客户资产管理业务净收入 |
| `FINANCE_ADVISER_NI` | `FINANCE_ADVISER_NI` | 元 | 其中:财务顾问净收入 |
| `RECOMMEND_NI` | `RECOMMEND_NI` | 元 | 其中:保荐业务净收入 |
| `FUND_MANAGE_NI` | `FUND_MANAGE_NI` | 元 | 其中:基金管理业务净收入 |
| `FUND_SALE_NI` | `FUND_SALE_NI` | 元 | 其中:基金销售业务净收入 |
| `BROKER_NI` | `BROKER_NI` | 元 | 其中:证券经纪业务净收入 |
| `COMMISSION_NI_OTHER` | `COMMISSION_NI_OTHER` | 元 | 其中:手续费及佣金净收入其他项目 |
| `ASSETMANAGE_FEE_NI` | `ASSETMANAGE_FEE_NI` | 元 | 上游列名 ASSETMANAGE_FEE_NI（未核实） |
| `BROKER_FEE_NI` | `BROKER_FEE_NI` | 元 | 上游列名 BROKER_FEE_NI（未核实） |
| `INVESTBANK_FEE_NI` | `INVESTBANK_FEE_NI` | 元 | 上游列名 INVESTBANK_FEE_NI（未核实） |
| `AGENT_SECURITY_NI_YOY` | `AGENT_SECURITY_NI_YOY` | % | 其中:代理买卖证券业务净收入 |
| `SECURITY_UNDERWRITE_NI_YOY` | `SECURITY_UNDERWRITE_NI_YOY` | % | 其中:证券承销业务净收入 |
| `ASSET_MANAGE_NI_YOY` | `ASSET_MANAGE_NI_YOY` | % | 其中:受托客户资产管理业务净收入 |
| `FINANCE_ADVISER_NI_YOY` | `FINANCE_ADVISER_NI_YOY` | % | 其中:财务顾问净收入 |
| `RECOMMEND_NI_YOY` | `RECOMMEND_NI_YOY` | % | 其中:保荐业务净收入 |
| `FUND_MANAGE_NI_YOY` | `FUND_MANAGE_NI_YOY` | % | 其中:基金管理业务净收入 |
| `FUND_SALE_NI_YOY` | `FUND_SALE_NI_YOY` | % | 其中:基金销售业务净收入 |
| `BROKER_NI_YOY` | `BROKER_NI_YOY` | % | 其中:证券经纪业务净收入 |
| `COMMISSION_NI_OTHER_YOY` | `COMMISSION_NI_OTHER_YOY` | % | 其中:手续费及佣金净收入其他项目 |
| `ASSETMANAGE_FEE_NI_YOY` | `ASSETMANAGE_FEE_NI_YOY` | % | 上游列名 ASSETMANAGE_FEE_NI_YOY（未核实） |
| `BROKER_FEE_NI_YOY` | `BROKER_FEE_NI_YOY` | % | 上游列名 BROKER_FEE_NI_YOY（未核实） |
| `INVESTBANK_FEE_NI_YOY` | `INVESTBANK_FEE_NI_YOY` | % | 上游列名 INVESTBANK_FEE_NI_YOY（未核实） |
| `INSURANCE_INCOME` | `INSURANCE_INCOME` | 元 | 其中:保险业务收入 |
| `REINSURE_INCOME` | `REINSURE_INCOME` | 元 | 分保费收入 |
| `REINSURE_PREMIUM` | `REINSURE_PREMIUM` | 元 | 分出保费 |
| `EXTRACT_UNEXPIRE_RESERVE` | `EXTRACT_UNEXPIRE_RESERVE` | 元 | 减:提取未到期责任准备金 |
| `EARNED_PREMIUM_BALANCE` | `EARNED_PREMIUM_BALANCE` | 元 | 其中:已赚保费平衡项目 |
| `BANK_INTEREST_NI` | `BANK_INTEREST_NI` | 元 | 银行业务利息净收入 |
| `BANK_INTEREST_INCOME` | `BANK_INTEREST_INCOME` | 元 | 其中:银行业务利息收入 |
| `BANK_INTEREST_EXPENSE` | `BANK_INTEREST_EXPENSE` | 元 | 其中:银行业务利息支出 |
| `UNINSURANCE_CNI` | `UNINSURANCE_CNI` | 元 | 非保险业务手续费及佣金净收入 |
| `UNINSURANCE_CI` | `UNINSURANCE_CI` | 元 | 其中:非保险业务手续费及佣金收入 |
| `UNINSURANCE_CE` | `UNINSURANCE_CE` | 元 | 其中:非保险业务手续费及佣金支出 |
| `FAIRVALUE_CHANGE` | `FAIRVALUE_CHANGE` | 元 | 公允价值变动损益 |
| `COMPENSATE_EXPENSE` | `COMPENSATE_EXPENSE` | 元 | 赔付支出(元) |
| `AMORTIZE_COMPENSATE_EXPENSE` | `AMORTIZE_COMPENSATE_EXPENSE` | 元 | 减:摊回赔付支出 |
| `EXTRACT_INSURANCE_RESERVE` | `EXTRACT_INSURANCE_RESERVE` | 元 | 提取保险责任准备金 |
| `AMORTIZE_INSURANCE_RESERVE` | `AMORTIZE_INSURANCE_RESERVE` | 元 | 减:摊回保险责任准备金 |
| `AMORTIZE_REINSURE_EXPENSE` | `AMORTIZE_REINSURE_EXPENSE` | 元 | 减:摊回分保费用 |
| `INSURANCE_INCOME_YOY` | `INSURANCE_INCOME_YOY` | % | 其中:保险业务收入 |
| `REINSURE_INCOME_YOY` | `REINSURE_INCOME_YOY` | % | 分保费收入 |
| `REINSURE_PREMIUM_YOY` | `REINSURE_PREMIUM_YOY` | % | 分出保费 |
| `EXTRACT_UNEXPIRE_RESERVE_YOY` | `EXTRACT_UNEXPIRE_RESERVE_YOY` | % | 减:提取未到期责任准备金 |
| `EARNED_PREMIUM_BALANCE_YOY` | `EARNED_PREMIUM_BALANCE_YOY` | % | 其中:已赚保费平衡项目 |
| `BANK_INTEREST_NI_YOY` | `BANK_INTEREST_NI_YOY` | % | 银行业务利息净收入 |
| `BANK_INTEREST_INCOME_YOY` | `BANK_INTEREST_INCOME_YOY` | % | 其中:银行业务利息收入 |
| `BANK_INTEREST_EXPENSE_YOY` | `BANK_INTEREST_EXPENSE_YOY` | % | 其中:银行业务利息支出 |
| `UNINSURANCE_CNI_YOY` | `UNINSURANCE_CNI_YOY` | % | 非保险业务手续费及佣金净收入 |
| `UNINSURANCE_CI_YOY` | `UNINSURANCE_CI_YOY` | % | 其中:非保险业务手续费及佣金收入 |
| `UNINSURANCE_CE_YOY` | `UNINSURANCE_CE_YOY` | % | 其中:非保险业务手续费及佣金支出 |
| `FAIRVALUE_CHANGE_YOY` | `FAIRVALUE_CHANGE_YOY` | % | 公允价值变动损益 |
| `COMPENSATE_EXPENSE_YOY` | `COMPENSATE_EXPENSE_YOY` | % | 赔付支出 |
| `AMORTIZE_COMPENSATE_EXPENSE_YOY` | `AMORTIZE_COMPENSATE_EXPENSE_YOY` | % | 减:摊回赔付支出 |
| `EXTRACT_INSURANCE_RESERVE_YOY` | `EXTRACT_INSURANCE_RESERVE_YOY` | % | 提取保险责任准备金 |
| `AMORTIZE_INSURANCE_RESERVE_YOY` | `AMORTIZE_INSURANCE_RESERVE_YOY` | % | 减:摊回保险责任准备金 |
| `AMORTIZE_REINSURE_EXPENSE_YOY` | `AMORTIZE_REINSURE_EXPENSE_YOY` | % | 减:摊回分保费用 |

### yearly

报表：`RPT_F10_FINANCE_{G/B/S/I}INCOME`，附加 `REPORT_TYPE="年报"`。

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
| `TOTAL_OPERATE_INCOME` | `TOTAL_OPERATE_INCOME` | 元 | 营业总收入 |
| `TOTAL_OPERATE_INCOME_YOY` | `TOTAL_OPERATE_INCOME_YOY` | % | 营业总收入 |
| `OPERATE_INCOME` | `OPERATE_INCOME` | 元 | 营业收入 |
| `OPERATE_INCOME_YOY` | `OPERATE_INCOME_YOY` | % | 营业收入 |
| `INTEREST_INCOME` | `INTEREST_INCOME` | 元 | 利息收入 |
| `INTEREST_INCOME_YOY` | `INTEREST_INCOME_YOY` | % | 利息收入 |
| `EARNED_PREMIUM` | `EARNED_PREMIUM` | 元 | 已赚保费(元) |
| `EARNED_PREMIUM_YOY` | `EARNED_PREMIUM_YOY` | % | 已赚保费 |
| `FEE_COMMISSION_INCOME` | `FEE_COMMISSION_INCOME` | 元 | 手续费及佣金收入 |
| `FEE_COMMISSION_INCOME_YOY` | `FEE_COMMISSION_INCOME_YOY` | % | 手续费及佣金收入 |
| `OTHER_BUSINESS_INCOME` | `OTHER_BUSINESS_INCOME` | 元 | 其他业务收入 |
| `OTHER_BUSINESS_INCOME_YOY` | `OTHER_BUSINESS_INCOME_YOY` | % | 其他业务收入 |
| `TOI_OTHER` | `TOI_OTHER` | 元 | 营业总收入其他项目 |
| `TOI_OTHER_YOY` | `TOI_OTHER_YOY` | % | 营业总收入其他项目 |
| `TOTAL_OPERATE_COST` | `TOTAL_OPERATE_COST` | 元 | 营业总成本 |
| `TOTAL_OPERATE_COST_YOY` | `TOTAL_OPERATE_COST_YOY` | % | 营业总成本 |
| `OPERATE_COST` | `OPERATE_COST` | 元 | 营业成本 |
| `OPERATE_COST_YOY` | `OPERATE_COST_YOY` | % | 营业成本 |
| `INTEREST_EXPENSE` | `INTEREST_EXPENSE` | 元 | 利息支出 |
| `INTEREST_EXPENSE_YOY` | `INTEREST_EXPENSE_YOY` | % | 利息支出 |
| `FEE_COMMISSION_EXPENSE` | `FEE_COMMISSION_EXPENSE` | 元 | 手续费及佣金支出 |
| `FEE_COMMISSION_EXPENSE_YOY` | `FEE_COMMISSION_EXPENSE_YOY` | % | 手续费及佣金支出 |
| `RESEARCH_EXPENSE` | `RESEARCH_EXPENSE` | 元 | 研发费用 |
| `RESEARCH_EXPENSE_YOY` | `RESEARCH_EXPENSE_YOY` | % | 研发费用 |
| `SURRENDER_VALUE` | `SURRENDER_VALUE` | 元 | 退保金 |
| `SURRENDER_VALUE_YOY` | `SURRENDER_VALUE_YOY` | % | 退保金 |
| `NET_COMPENSATE_EXPENSE` | `NET_COMPENSATE_EXPENSE` | 元 | 赔付支出净额 |
| `NET_COMPENSATE_EXPENSE_YOY` | `NET_COMPENSATE_EXPENSE_YOY` | % | 赔付支出净额 |
| `NET_CONTRACT_RESERVE` | `NET_CONTRACT_RESERVE` | 元 | 提取保险合同准备金净额 |
| `NET_CONTRACT_RESERVE_YOY` | `NET_CONTRACT_RESERVE_YOY` | % | 提取保险合同准备金净额 |
| `POLICY_BONUS_EXPENSE` | `POLICY_BONUS_EXPENSE` | 元 | 保单红利支出 |
| `POLICY_BONUS_EXPENSE_YOY` | `POLICY_BONUS_EXPENSE_YOY` | % | 保单红利支出 |
| `REINSURE_EXPENSE` | `REINSURE_EXPENSE` | 元 | 分保费用 |
| `REINSURE_EXPENSE_YOY` | `REINSURE_EXPENSE_YOY` | % | 分保费用 |
| `OTHER_BUSINESS_COST` | `OTHER_BUSINESS_COST` | 元 | 其他业务成本 |
| `OTHER_BUSINESS_COST_YOY` | `OTHER_BUSINESS_COST_YOY` | % | 其他业务成本 |
| `OPERATE_TAX_ADD` | `OPERATE_TAX_ADD` | 元 | 税金及附加 |
| `OPERATE_TAX_ADD_YOY` | `OPERATE_TAX_ADD_YOY` | % | 税金及附加 |
| `SALE_EXPENSE` | `SALE_EXPENSE` | 元 | 销售费用 |
| `SALE_EXPENSE_YOY` | `SALE_EXPENSE_YOY` | % | 销售费用 |
| `MANAGE_EXPENSE` | `MANAGE_EXPENSE` | 元 | 管理费用 |
| `MANAGE_EXPENSE_YOY` | `MANAGE_EXPENSE_YOY` | % | 管理费用 |
| `ME_RESEARCH_EXPENSE` | `ME_RESEARCH_EXPENSE` | 元 | 上游列名 ME_RESEARCH_EXPENSE（未核实） |
| `ME_RESEARCH_EXPENSE_YOY` | `ME_RESEARCH_EXPENSE_YOY` | % | 上游列名 ME_RESEARCH_EXPENSE_YOY（未核实） |
| `FINANCE_EXPENSE` | `FINANCE_EXPENSE` | 元 | 财务费用 |
| `FINANCE_EXPENSE_YOY` | `FINANCE_EXPENSE_YOY` | % | 财务费用 |
| `FE_INTEREST_EXPENSE` | `FE_INTEREST_EXPENSE` | 元 | 其中:利息费用 |
| `FE_INTEREST_EXPENSE_YOY` | `FE_INTEREST_EXPENSE_YOY` | % | 其中:利息费用 |
| `FE_INTEREST_INCOME` | `FE_INTEREST_INCOME` | 元 | 其中:利息收入 |
| `FE_INTEREST_INCOME_YOY` | `FE_INTEREST_INCOME_YOY` | % | 其中:利息收入 |
| `ASSET_IMPAIRMENT_LOSS` | `ASSET_IMPAIRMENT_LOSS` | 元 | 资产减值损失 |
| `ASSET_IMPAIRMENT_LOSS_YOY` | `ASSET_IMPAIRMENT_LOSS_YOY` | % | 资产减值损失 |
| `CREDIT_IMPAIRMENT_LOSS` | `CREDIT_IMPAIRMENT_LOSS` | 元 | 信用减值损失 |
| `CREDIT_IMPAIRMENT_LOSS_YOY` | `CREDIT_IMPAIRMENT_LOSS_YOY` | % | 信用减值损失 |
| `TOC_OTHER` | `TOC_OTHER` | 元 | 营业总成本其他项目 |
| `TOC_OTHER_YOY` | `TOC_OTHER_YOY` | % | 营业总成本其他项目 |
| `FAIRVALUE_CHANGE_INCOME` | `FAIRVALUE_CHANGE_INCOME` | 元 | 加:公允价值变动收益 |
| `FAIRVALUE_CHANGE_INCOME_YOY` | `FAIRVALUE_CHANGE_INCOME_YOY` | % | 加:公允价值变动收益 |
| `INVEST_INCOME` | `INVEST_INCOME` | 元 | 加:投资收益 |
| `INVEST_INCOME_YOY` | `INVEST_INCOME_YOY` | % | 加:投资收益 |
| `INVEST_JOINT_INCOME` | `INVEST_JOINT_INCOME` | 元 | 其中:对联营企业和合营企业的投资收益 |
| `INVEST_JOINT_INCOME_YOY` | `INVEST_JOINT_INCOME_YOY` | % | 其中:对联营企业和合营企业的投资收益 |
| `NET_EXPOSURE_INCOME` | `NET_EXPOSURE_INCOME` | 元 | 净敞口套期收益 |
| `NET_EXPOSURE_INCOME_YOY` | `NET_EXPOSURE_INCOME_YOY` | % | 净敞口套期收益 |
| `EXCHANGE_INCOME` | `EXCHANGE_INCOME` | 元 | 汇兑收益 |
| `EXCHANGE_INCOME_YOY` | `EXCHANGE_INCOME_YOY` | % | 汇兑收益 |
| `ASSET_DISPOSAL_INCOME` | `ASSET_DISPOSAL_INCOME` | 元 | 资产处置收益 |
| `ASSET_DISPOSAL_INCOME_YOY` | `ASSET_DISPOSAL_INCOME_YOY` | % | 资产处置收益 |
| `ASSET_IMPAIRMENT_INCOME` | `ASSET_IMPAIRMENT_INCOME` | 元 | 资产减值损失(新) |
| `ASSET_IMPAIRMENT_INCOME_YOY` | `ASSET_IMPAIRMENT_INCOME_YOY` | % | 资产减值损失(新) |
| `CREDIT_IMPAIRMENT_INCOME` | `CREDIT_IMPAIRMENT_INCOME` | 元 | 信用减值损失(新) |
| `CREDIT_IMPAIRMENT_INCOME_YOY` | `CREDIT_IMPAIRMENT_INCOME_YOY` | % | 信用减值损失(新) |
| `OTHER_INCOME` | `OTHER_INCOME` | 元 | 其他收益 |
| `OTHER_INCOME_YOY` | `OTHER_INCOME_YOY` | % | 其他收益 |
| `OPERATE_PROFIT_OTHER` | `OPERATE_PROFIT_OTHER` | 元 | 营业利润其他项目 |
| `OPERATE_PROFIT_OTHER_YOY` | `OPERATE_PROFIT_OTHER_YOY` | % | 营业利润其他项目 |
| `OPERATE_PROFIT_BALANCE` | `OPERATE_PROFIT_BALANCE` | 元 | 营业利润平衡项目 |
| `OPERATE_PROFIT_BALANCE_YOY` | `OPERATE_PROFIT_BALANCE_YOY` | % | 营业利润平衡项目 |
| `OPERATE_PROFIT` | `OPERATE_PROFIT` | 元 | 营业利润 |
| `OPERATE_PROFIT_YOY` | `OPERATE_PROFIT_YOY` | % | 营业利润 |
| `NONBUSINESS_INCOME` | `NONBUSINESS_INCOME` | 元 | 加:营业外收入 |
| `NONBUSINESS_INCOME_YOY` | `NONBUSINESS_INCOME_YOY` | % | 加:营业外收入 |
| `NONCURRENT_DISPOSAL_INCOME` | `NONCURRENT_DISPOSAL_INCOME` | 元 | 其中:非流动资产处置利得 |
| `NONCURRENT_DISPOSAL_INCOME_YOY` | `NONCURRENT_DISPOSAL_INCOME_YOY` | % | 其中:非流动资产处置利得 |
| `NONBUSINESS_EXPENSE` | `NONBUSINESS_EXPENSE` | 元 | 减:营业外支出 |
| `NONBUSINESS_EXPENSE_YOY` | `NONBUSINESS_EXPENSE_YOY` | % | 减:营业外支出 |
| `NONCURRENT_DISPOSAL_LOSS` | `NONCURRENT_DISPOSAL_LOSS` | 元 | 其中:非流动资产处置净损失 |
| `NONCURRENT_DISPOSAL_LOSS_YOY` | `NONCURRENT_DISPOSAL_LOSS_YOY` | % | 其中:非流动资产处置净损失 |
| `EFFECT_TP_OTHER` | `EFFECT_TP_OTHER` | 元 | 加:影响利润总额的其他项目 |
| `EFFECT_TP_OTHER_YOY` | `EFFECT_TP_OTHER_YOY` | % | 加:影响利润总额的其他项目 |
| `TOTAL_PROFIT_BALANCE` | `TOTAL_PROFIT_BALANCE` | 元 | 利润总额平衡项目 |
| `TOTAL_PROFIT_BALANCE_YOY` | `TOTAL_PROFIT_BALANCE_YOY` | % | 利润总额平衡项目 |
| `TOTAL_PROFIT` | `TOTAL_PROFIT` | 元 | 利润总额 |
| `TOTAL_PROFIT_YOY` | `TOTAL_PROFIT_YOY` | % | 利润总额 |
| `INCOME_TAX` | `INCOME_TAX` | 元 | 减:所得税 |
| `INCOME_TAX_YOY` | `INCOME_TAX_YOY` | % | 减:所得税 |
| `EFFECT_NETPROFIT_OTHER` | `EFFECT_NETPROFIT_OTHER` | 元 | 加:影响净利润的其他项目 |
| `EFFECT_NETPROFIT_OTHER_YOY` | `EFFECT_NETPROFIT_OTHER_YOY` | % | 加:影响净利润的其他项目 |
| `EFFECT_NETPROFIT_BALANCE` | `EFFECT_NETPROFIT_BALANCE` | 元 | 影响净利润的平衡项目 |
| `EFFECT_NETPROFIT_BALANCE_YOY` | `EFFECT_NETPROFIT_BALANCE_YOY` | % | 影响净利润的平衡项目 |
| `UNCONFIRM_INVEST_LOSS` | `UNCONFIRM_INVEST_LOSS` | 元 | 未确定的投资损失 |
| `UNCONFIRM_INVEST_LOSS_YOY` | `UNCONFIRM_INVEST_LOSS_YOY` | % | 未确定的投资损失 |
| `NETPROFIT` | `NETPROFIT` | 元 | 净利润 |
| `NETPROFIT_YOY` | `NETPROFIT_YOY` | % | 净利润 |
| `PRECOMBINE_PROFIT` | `PRECOMBINE_PROFIT` | 元 | 其中:被合并方在合并前实现利润 |
| `PRECOMBINE_PROFIT_YOY` | `PRECOMBINE_PROFIT_YOY` | % | 其中:被合并方在合并前实现利润 |
| `CONTINUED_NETPROFIT` | `CONTINUED_NETPROFIT` | 元 | 持续经营净利润 |
| `CONTINUED_NETPROFIT_YOY` | `CONTINUED_NETPROFIT_YOY` | % | 持续经营净利润 |
| `DISCONTINUED_NETPROFIT` | `DISCONTINUED_NETPROFIT` | 元 | 终止经营净利润 |
| `DISCONTINUED_NETPROFIT_YOY` | `DISCONTINUED_NETPROFIT_YOY` | % | 终止经营净利润 |
| `PARENT_NETPROFIT` | `PARENT_NETPROFIT` | 元 | 归属于母公司股东的净利润 |
| `PARENT_NETPROFIT_YOY` | `PARENT_NETPROFIT_YOY` | % | 归属于母公司股东的净利润 |
| `MINORITY_INTEREST` | `MINORITY_INTEREST` | 元 | 少数股东损益 |
| `MINORITY_INTEREST_YOY` | `MINORITY_INTEREST_YOY` | % | 少数股东损益 |
| `DEDUCT_PARENT_NETPROFIT` | `DEDUCT_PARENT_NETPROFIT` | 元 | 扣除非经常性损益后的净利润 |
| `DEDUCT_PARENT_NETPROFIT_YOY` | `DEDUCT_PARENT_NETPROFIT_YOY` | % | 扣除非经常性损益后的净利润 |
| `NETPROFIT_OTHER` | `NETPROFIT_OTHER` | 元 | 净利润其他项目 |
| `NETPROFIT_OTHER_YOY` | `NETPROFIT_OTHER_YOY` | % | 净利润其他项目 |
| `NETPROFIT_BALANCE` | `NETPROFIT_BALANCE` | 元 | 净利润差额(合计平衡项目) |
| `NETPROFIT_BALANCE_YOY` | `NETPROFIT_BALANCE_YOY` | % | 净利润差额(合计平衡项目) |
| `BASIC_EPS` | `BASIC_EPS` | 元 | 基本每股收益 |
| `BASIC_EPS_YOY` | `BASIC_EPS_YOY` | % | 基本每股收益 |
| `DILUTED_EPS` | `DILUTED_EPS` | 元 | 稀释每股收益 |
| `DILUTED_EPS_YOY` | `DILUTED_EPS_YOY` | % | 稀释每股收益 |
| `OTHER_COMPRE_INCOME` | `OTHER_COMPRE_INCOME` | 元 | 其他综合收益 |
| `OTHER_COMPRE_INCOME_YOY` | `OTHER_COMPRE_INCOME_YOY` | % | 其他综合收益 |
| `PARENT_OCI` | `PARENT_OCI` | 元 | 归属于母公司股东的其他综合收益 |
| `PARENT_OCI_YOY` | `PARENT_OCI_YOY` | % | 归属于母公司股东的其他综合收益 |
| `MINORITY_OCI` | `MINORITY_OCI` | 元 | 归属于少数股东的其他综合收益 |
| `MINORITY_OCI_YOY` | `MINORITY_OCI_YOY` | % | 归属于少数股东的其他综合收益 |
| `PARENT_OCI_OTHER` | `PARENT_OCI_OTHER` | 元 | 上游列名 PARENT_OCI_OTHER（未核实） |
| `PARENT_OCI_OTHER_YOY` | `PARENT_OCI_OTHER_YOY` | % | 上游列名 PARENT_OCI_OTHER_YOY（未核实） |
| `PARENT_OCI_BALANCE` | `PARENT_OCI_BALANCE` | 元 | 上游列名 PARENT_OCI_BALANCE（未核实） |
| `PARENT_OCI_BALANCE_YOY` | `PARENT_OCI_BALANCE_YOY` | % | 上游列名 PARENT_OCI_BALANCE_YOY（未核实） |
| `UNABLE_OCI` | `UNABLE_OCI` | 元 | 归属于母公司的不能重分类进损益的其他综合收益 |
| `UNABLE_OCI_YOY` | `UNABLE_OCI_YOY` | % | 归属于母公司的不能重分类进损益的其他综合收益同比增长 |
| `CREDITRISK_FAIRVALUE_CHANGE` | `CREDITRISK_FAIRVALUE_CHANGE` | 元 | 上游列名 CREDITRISK_FAIRVALUE_CHANGE（未核实） |
| `CREDITRISK_FAIRVALUE_CHANGE_YOY` | `CREDITRISK_FAIRVALUE_CHANGE_YOY` | % | 上游列名 CREDITRISK_FAIRVALUE_CHANGE_YOY（未核实） |
| `OTHERRIGHT_FAIRVALUE_CHANGE` | `OTHERRIGHT_FAIRVALUE_CHANGE` | 元 | 其他权益工具投资公允价值变动 |
| `OTHERRIGHT_FAIRVALUE_CHANGE_YOY` | `OTHERRIGHT_FAIRVALUE_CHANGE_YOY` | % | 其他权益工具投资公允价值变动同比增长 |
| `SETUP_PROFIT_CHANGE` | `SETUP_PROFIT_CHANGE` | 元 | 设定受益计划变动额 |
| `SETUP_PROFIT_CHANGE_YOY` | `SETUP_PROFIT_CHANGE_YOY` | % | 设定受益计划变动额同比增长 |
| `RIGHTLAW_UNABLE_OCI` | `RIGHTLAW_UNABLE_OCI` | 元 | 权益法下不能转损益的其他综合收益 |
| `RIGHTLAW_UNABLE_OCI_YOY` | `RIGHTLAW_UNABLE_OCI_YOY` | % | 权益法下不能转损益的其他综合收益同比增长 |
| `UNABLE_OCI_OTHER` | `UNABLE_OCI_OTHER` | 元 | 上游列名 UNABLE_OCI_OTHER（未核实） |
| `UNABLE_OCI_OTHER_YOY` | `UNABLE_OCI_OTHER_YOY` | % | 上游列名 UNABLE_OCI_OTHER_YOY（未核实） |
| `UNABLE_OCI_BALANCE` | `UNABLE_OCI_BALANCE` | 元 | 上游列名 UNABLE_OCI_BALANCE（未核实） |
| `UNABLE_OCI_BALANCE_YOY` | `UNABLE_OCI_BALANCE_YOY` | % | 上游列名 UNABLE_OCI_BALANCE_YOY（未核实） |
| `ABLE_OCI` | `ABLE_OCI` | 元 | 归属于母公司的将重分类进损益的其他综合收益 |
| `ABLE_OCI_YOY` | `ABLE_OCI_YOY` | % | 归属于母公司的将重分类进损益的其他综合收益同比增长 |
| `RIGHTLAW_ABLE_OCI` | `RIGHTLAW_ABLE_OCI` | 元 | 权益法下可转损益的其他综合收益 |
| `RIGHTLAW_ABLE_OCI_YOY` | `RIGHTLAW_ABLE_OCI_YOY` | % | 权益法下可转损益的其他综合收益同比增长 |
| `AFA_FAIRVALUE_CHANGE` | `AFA_FAIRVALUE_CHANGE` | 元 | 其中:可供出售金融资产公允价值变动损益 |
| `AFA_FAIRVALUE_CHANGE_YOY` | `AFA_FAIRVALUE_CHANGE_YOY` | % | 其中:可供出售金融资产公允价值变动损益 |
| `HMI_AFA` | `HMI_AFA` | 元 | 上游列名 HMI_AFA（未核实） |
| `HMI_AFA_YOY` | `HMI_AFA_YOY` | % | 上游列名 HMI_AFA_YOY（未核实） |
| `CASHFLOW_HEDGE_VALID` | `CASHFLOW_HEDGE_VALID` | 元 | 现金流量套期储备 |
| `CASHFLOW_HEDGE_VALID_YOY` | `CASHFLOW_HEDGE_VALID_YOY` | % | 现金流量套期储备同比增长 |
| `CREDITOR_FAIRVALUE_CHANGE` | `CREDITOR_FAIRVALUE_CHANGE` | 元 | 债权投资公允价值变动 |
| `CREDITOR_FAIRVALUE_CHANGE_YOY` | `CREDITOR_FAIRVALUE_CHANGE_YOY` | % | 债权投资公允价值变动同比增长 |
| `CREDITOR_IMPAIRMENT_RESERVE` | `CREDITOR_IMPAIRMENT_RESERVE` | 元 | 债权投资信用减值准备 |
| `CREDITOR_IMPAIRMENT_RESERVE_YOY` | `CREDITOR_IMPAIRMENT_RESERVE_YOY` | % | 债权投资信用减值准备同比增长 |
| `FINANCE_OCI_AMT` | `FINANCE_OCI_AMT` | 元 | 金融资产重分类计入其他综合收益的金额 |
| `FINANCE_OCI_AMT_YOY` | `FINANCE_OCI_AMT_YOY` | % | 金融资产重分类计入其他综合收益的金额同比增长 |
| `CONVERT_DIFF` | `CONVERT_DIFF` | 元 | 外币报表折算差额 |
| `CONVERT_DIFF_YOY` | `CONVERT_DIFF_YOY` | % | 外币报表折算差额 |
| `ABLE_OCI_OTHER` | `ABLE_OCI_OTHER` | 元 | 上游列名 ABLE_OCI_OTHER（未核实） |
| `ABLE_OCI_OTHER_YOY` | `ABLE_OCI_OTHER_YOY` | % | 上游列名 ABLE_OCI_OTHER_YOY（未核实） |
| `ABLE_OCI_BALANCE` | `ABLE_OCI_BALANCE` | 元 | 上游列名 ABLE_OCI_BALANCE（未核实） |
| `ABLE_OCI_BALANCE_YOY` | `ABLE_OCI_BALANCE_YOY` | % | 上游列名 ABLE_OCI_BALANCE_YOY（未核实） |
| `OCI_OTHER` | `OCI_OTHER` | 元 | 上游列名 OCI_OTHER（未核实） |
| `OCI_OTHER_YOY` | `OCI_OTHER_YOY` | % | 上游列名 OCI_OTHER_YOY（未核实） |
| `OCI_BALANCE` | `OCI_BALANCE` | 元 | 上游列名 OCI_BALANCE（未核实） |
| `OCI_BALANCE_YOY` | `OCI_BALANCE_YOY` | % | 上游列名 OCI_BALANCE_YOY（未核实） |
| `TOTAL_COMPRE_INCOME` | `TOTAL_COMPRE_INCOME` | 元 | 综合收益总额 |
| `TOTAL_COMPRE_INCOME_YOY` | `TOTAL_COMPRE_INCOME_YOY` | % | 综合收益总额 |
| `PARENT_TCI` | `PARENT_TCI` | 元 | 归属于母公司股东的综合收益总额 |
| `PARENT_TCI_YOY` | `PARENT_TCI_YOY` | % | 归属于母公司股东的综合收益总额 |
| `MINORITY_TCI` | `MINORITY_TCI` | 元 | 归属于少数股东的综合收益总额 |
| `MINORITY_TCI_YOY` | `MINORITY_TCI_YOY` | % | 归属于少数股东的综合收益总额 |
| `PRECOMBINE_TCI` | `PRECOMBINE_TCI` | 元 | 上游列名 PRECOMBINE_TCI（未核实） |
| `PRECOMBINE_TCI_YOY` | `PRECOMBINE_TCI_YOY` | % | 上游列名 PRECOMBINE_TCI_YOY（未核实） |
| `EFFECT_TCI_BALANCE` | `EFFECT_TCI_BALANCE` | 元 | 上游列名 EFFECT_TCI_BALANCE（未核实） |
| `EFFECT_TCI_BALANCE_YOY` | `EFFECT_TCI_BALANCE_YOY` | % | 上游列名 EFFECT_TCI_BALANCE_YOY（未核实） |
| `TCI_OTHER` | `TCI_OTHER` | 元 | 上游列名 TCI_OTHER（未核实） |
| `TCI_OTHER_YOY` | `TCI_OTHER_YOY` | % | 上游列名 TCI_OTHER_YOY（未核实） |
| `TCI_BALANCE` | `TCI_BALANCE` | 元 | 上游列名 TCI_BALANCE（未核实） |
| `TCI_BALANCE_YOY` | `TCI_BALANCE_YOY` | % | 上游列名 TCI_BALANCE_YOY（未核实） |
| `ACF_END_INCOME` | `ACF_END_INCOME` | 元 | 上游列名 ACF_END_INCOME（未核实） |
| `ACF_END_INCOME_YOY` | `ACF_END_INCOME_YOY` | % | 上游列名 ACF_END_INCOME_YOY（未核实） |
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `INTEREST_NI` | `INTEREST_NI` | 元 | 利息净收入 |
| `INTEREST_NI_YOY` | `INTEREST_NI_YOY` | % | 利息净收入 |
| `FEE_COMMISSION_NI` | `FEE_COMMISSION_NI` | 元 | 手续费及佣金净收入 |
| `FEE_COMMISSION_NI_YOY` | `FEE_COMMISSION_NI_YOY` | % | 手续费及佣金净收入 |
| `OPERATE_INCOME_OTHER` | `OPERATE_INCOME_OTHER` | 元 | 营业收入其他项目 |
| `OPERATE_INCOME_OTHER_YOY` | `OPERATE_INCOME_OTHER_YOY` | % | 营业收入其他项目 |
| `OPERATE_INCOME_BALANCE` | `OPERATE_INCOME_BALANCE` | 元 | 营业收入平衡项目 |
| `OPERATE_INCOME_BALANCE_YOY` | `OPERATE_INCOME_BALANCE_YOY` | % | 营业收入平衡项目 |
| `OPERATE_EXPENSE` | `OPERATE_EXPENSE` | 元 | 营业支出 |
| `OPERATE_EXPENSE_YOY` | `OPERATE_EXPENSE_YOY` | % | 营业支出 |
| `BUSINESS_MANAGE_EXPENSE` | `BUSINESS_MANAGE_EXPENSE` | 元 | 业务及管理费 |
| `BUSINESS_MANAGE_EXPENSE_YOY` | `BUSINESS_MANAGE_EXPENSE_YOY` | % | 业务及管理费 |
| `OPERATE_EXPENSE_OTHER` | `OPERATE_EXPENSE_OTHER` | 元 | 营业支出其他项目 |
| `OPERATE_EXPENSE_OTHER_YOY` | `OPERATE_EXPENSE_OTHER_YOY` | % | 营业支出其他项目 |
| `OPERATE_EXPENSE_BALANCE` | `OPERATE_EXPENSE_BALANCE` | 元 | 营业支出平衡项目 |
| `OPERATE_EXPENSE_BALANCE_YOY` | `OPERATE_EXPENSE_BALANCE_YOY` | % | 营业支出平衡项目 |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `AGENT_SECURITY_NI` | `AGENT_SECURITY_NI` | 元 | 其中:代理买卖证券业务净收入 |
| `SECURITY_UNDERWRITE_NI` | `SECURITY_UNDERWRITE_NI` | 元 | 其中:证券承销业务净收入 |
| `ASSET_MANAGE_NI` | `ASSET_MANAGE_NI` | 元 | 其中:受托客户资产管理业务净收入 |
| `FINANCE_ADVISER_NI` | `FINANCE_ADVISER_NI` | 元 | 其中:财务顾问净收入 |
| `RECOMMEND_NI` | `RECOMMEND_NI` | 元 | 其中:保荐业务净收入 |
| `FUND_MANAGE_NI` | `FUND_MANAGE_NI` | 元 | 其中:基金管理业务净收入 |
| `FUND_SALE_NI` | `FUND_SALE_NI` | 元 | 其中:基金销售业务净收入 |
| `BROKER_NI` | `BROKER_NI` | 元 | 其中:证券经纪业务净收入 |
| `COMMISSION_NI_OTHER` | `COMMISSION_NI_OTHER` | 元 | 其中:手续费及佣金净收入其他项目 |
| `ASSETMANAGE_FEE_NI` | `ASSETMANAGE_FEE_NI` | 元 | 上游列名 ASSETMANAGE_FEE_NI（未核实） |
| `BROKER_FEE_NI` | `BROKER_FEE_NI` | 元 | 上游列名 BROKER_FEE_NI（未核实） |
| `INVESTBANK_FEE_NI` | `INVESTBANK_FEE_NI` | 元 | 上游列名 INVESTBANK_FEE_NI（未核实） |
| `AGENT_SECURITY_NI_YOY` | `AGENT_SECURITY_NI_YOY` | % | 其中:代理买卖证券业务净收入 |
| `SECURITY_UNDERWRITE_NI_YOY` | `SECURITY_UNDERWRITE_NI_YOY` | % | 其中:证券承销业务净收入 |
| `ASSET_MANAGE_NI_YOY` | `ASSET_MANAGE_NI_YOY` | % | 其中:受托客户资产管理业务净收入 |
| `FINANCE_ADVISER_NI_YOY` | `FINANCE_ADVISER_NI_YOY` | % | 其中:财务顾问净收入 |
| `RECOMMEND_NI_YOY` | `RECOMMEND_NI_YOY` | % | 其中:保荐业务净收入 |
| `FUND_MANAGE_NI_YOY` | `FUND_MANAGE_NI_YOY` | % | 其中:基金管理业务净收入 |
| `FUND_SALE_NI_YOY` | `FUND_SALE_NI_YOY` | % | 其中:基金销售业务净收入 |
| `BROKER_NI_YOY` | `BROKER_NI_YOY` | % | 其中:证券经纪业务净收入 |
| `COMMISSION_NI_OTHER_YOY` | `COMMISSION_NI_OTHER_YOY` | % | 其中:手续费及佣金净收入其他项目 |
| `ASSETMANAGE_FEE_NI_YOY` | `ASSETMANAGE_FEE_NI_YOY` | % | 上游列名 ASSETMANAGE_FEE_NI_YOY（未核实） |
| `BROKER_FEE_NI_YOY` | `BROKER_FEE_NI_YOY` | % | 上游列名 BROKER_FEE_NI_YOY（未核实） |
| `INVESTBANK_FEE_NI_YOY` | `INVESTBANK_FEE_NI_YOY` | % | 上游列名 INVESTBANK_FEE_NI_YOY（未核实） |
| `INSURANCE_INCOME` | `INSURANCE_INCOME` | 元 | 其中:保险业务收入 |
| `REINSURE_INCOME` | `REINSURE_INCOME` | 元 | 分保费收入 |
| `REINSURE_PREMIUM` | `REINSURE_PREMIUM` | 元 | 分出保费 |
| `EXTRACT_UNEXPIRE_RESERVE` | `EXTRACT_UNEXPIRE_RESERVE` | 元 | 减:提取未到期责任准备金 |
| `EARNED_PREMIUM_BALANCE` | `EARNED_PREMIUM_BALANCE` | 元 | 其中:已赚保费平衡项目 |
| `BANK_INTEREST_NI` | `BANK_INTEREST_NI` | 元 | 银行业务利息净收入 |
| `BANK_INTEREST_INCOME` | `BANK_INTEREST_INCOME` | 元 | 其中:银行业务利息收入 |
| `BANK_INTEREST_EXPENSE` | `BANK_INTEREST_EXPENSE` | 元 | 其中:银行业务利息支出 |
| `UNINSURANCE_CNI` | `UNINSURANCE_CNI` | 元 | 非保险业务手续费及佣金净收入 |
| `UNINSURANCE_CI` | `UNINSURANCE_CI` | 元 | 其中:非保险业务手续费及佣金收入 |
| `UNINSURANCE_CE` | `UNINSURANCE_CE` | 元 | 其中:非保险业务手续费及佣金支出 |
| `FAIRVALUE_CHANGE` | `FAIRVALUE_CHANGE` | 元 | 公允价值变动损益 |
| `COMPENSATE_EXPENSE` | `COMPENSATE_EXPENSE` | 元 | 赔付支出(元) |
| `AMORTIZE_COMPENSATE_EXPENSE` | `AMORTIZE_COMPENSATE_EXPENSE` | 元 | 减:摊回赔付支出 |
| `EXTRACT_INSURANCE_RESERVE` | `EXTRACT_INSURANCE_RESERVE` | 元 | 提取保险责任准备金 |
| `AMORTIZE_INSURANCE_RESERVE` | `AMORTIZE_INSURANCE_RESERVE` | 元 | 减:摊回保险责任准备金 |
| `AMORTIZE_REINSURE_EXPENSE` | `AMORTIZE_REINSURE_EXPENSE` | 元 | 减:摊回分保费用 |
| `INSURANCE_INCOME_YOY` | `INSURANCE_INCOME_YOY` | % | 其中:保险业务收入 |
| `REINSURE_INCOME_YOY` | `REINSURE_INCOME_YOY` | % | 分保费收入 |
| `REINSURE_PREMIUM_YOY` | `REINSURE_PREMIUM_YOY` | % | 分出保费 |
| `EXTRACT_UNEXPIRE_RESERVE_YOY` | `EXTRACT_UNEXPIRE_RESERVE_YOY` | % | 减:提取未到期责任准备金 |
| `EARNED_PREMIUM_BALANCE_YOY` | `EARNED_PREMIUM_BALANCE_YOY` | % | 其中:已赚保费平衡项目 |
| `BANK_INTEREST_NI_YOY` | `BANK_INTEREST_NI_YOY` | % | 银行业务利息净收入 |
| `BANK_INTEREST_INCOME_YOY` | `BANK_INTEREST_INCOME_YOY` | % | 其中:银行业务利息收入 |
| `BANK_INTEREST_EXPENSE_YOY` | `BANK_INTEREST_EXPENSE_YOY` | % | 其中:银行业务利息支出 |
| `UNINSURANCE_CNI_YOY` | `UNINSURANCE_CNI_YOY` | % | 非保险业务手续费及佣金净收入 |
| `UNINSURANCE_CI_YOY` | `UNINSURANCE_CI_YOY` | % | 其中:非保险业务手续费及佣金收入 |
| `UNINSURANCE_CE_YOY` | `UNINSURANCE_CE_YOY` | % | 其中:非保险业务手续费及佣金支出 |
| `FAIRVALUE_CHANGE_YOY` | `FAIRVALUE_CHANGE_YOY` | % | 公允价值变动损益 |
| `COMPENSATE_EXPENSE_YOY` | `COMPENSATE_EXPENSE_YOY` | % | 赔付支出 |
| `AMORTIZE_COMPENSATE_EXPENSE_YOY` | `AMORTIZE_COMPENSATE_EXPENSE_YOY` | % | 减:摊回赔付支出 |
| `EXTRACT_INSURANCE_RESERVE_YOY` | `EXTRACT_INSURANCE_RESERVE_YOY` | % | 提取保险责任准备金 |
| `AMORTIZE_INSURANCE_RESERVE_YOY` | `AMORTIZE_INSURANCE_RESERVE_YOY` | % | 减:摊回保险责任准备金 |
| `AMORTIZE_REINSURE_EXPENSE_YOY` | `AMORTIZE_REINSURE_EXPENSE_YOY` | % | 减:摊回分保费用 |

### quarterly

报表：`RPT_F10_FINANCE_{G/B/S/I}INCOMEQC`。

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
| `OPINION_TYPE` | `OPINION_TYPE` | 元 | 审计意见(境内) |
| `OSOPINION_TYPE` | `OSOPINION_TYPE` | 元 | 审计意见(境外) |
| `TOTAL_OPERATE_INCOME` | `TOTAL_OPERATE_INCOME` | 元 | 营业总收入 |
| `TOTAL_OPERATE_INCOME_QOQ` | `TOTAL_OPERATE_INCOME_QOQ` | % | 营业总收入 |
| `OPERATE_INCOME` | `OPERATE_INCOME` | 元 | 营业收入 |
| `OPERATE_INCOME_QOQ` | `OPERATE_INCOME_QOQ` | % | 营业收入 |
| `INTEREST_INCOME` | `INTEREST_INCOME` | 元 | 利息收入 |
| `INTEREST_INCOME_QOQ` | `INTEREST_INCOME_QOQ` | % | 利息收入 |
| `EARNED_PREMIUM` | `EARNED_PREMIUM` | 元 | 已赚保费(元) |
| `EARNED_PREMIUM_QOQ` | `EARNED_PREMIUM_QOQ` | % | 已赚保费 |
| `FEE_COMMISSION_INCOME` | `FEE_COMMISSION_INCOME` | 元 | 手续费及佣金收入 |
| `FEE_COMMISSION_INCOME_QOQ` | `FEE_COMMISSION_INCOME_QOQ` | % | 手续费及佣金收入 |
| `OTHER_BUSINESS_INCOME` | `OTHER_BUSINESS_INCOME` | 元 | 其他业务收入 |
| `OTHER_BUSINESS_INCOME_QOQ` | `OTHER_BUSINESS_INCOME_QOQ` | % | 其他业务收入 |
| `TOI_OTHER` | `TOI_OTHER` | 元 | 营业总收入其他项目 |
| `TOI_OTHER_QOQ` | `TOI_OTHER_QOQ` | % | 营业总收入其他项目 |
| `TOTAL_OPERATE_COST` | `TOTAL_OPERATE_COST` | 元 | 营业总成本 |
| `TOTAL_OPERATE_COST_QOQ` | `TOTAL_OPERATE_COST_QOQ` | % | 营业总成本 |
| `OPERATE_COST` | `OPERATE_COST` | 元 | 营业成本 |
| `OPERATE_COST_QOQ` | `OPERATE_COST_QOQ` | % | 营业成本 |
| `INTEREST_EXPENSE` | `INTEREST_EXPENSE` | 元 | 利息支出 |
| `INTEREST_EXPENSE_QOQ` | `INTEREST_EXPENSE_QOQ` | % | 利息支出 |
| `FEE_COMMISSION_EXPENSE` | `FEE_COMMISSION_EXPENSE` | 元 | 手续费及佣金支出 |
| `FEE_COMMISSION_EXPENSE_QOQ` | `FEE_COMMISSION_EXPENSE_QOQ` | % | 手续费及佣金支出 |
| `RESEARCH_EXPENSE` | `RESEARCH_EXPENSE` | 元 | 研发费用 |
| `RESEARCH_EXPENSE_QOQ` | `RESEARCH_EXPENSE_QOQ` | % | 研发费用 |
| `SURRENDER_VALUE` | `SURRENDER_VALUE` | 元 | 退保金 |
| `SURRENDER_VALUE_QOQ` | `SURRENDER_VALUE_QOQ` | % | 退保金 |
| `NET_COMPENSATE_EXPENSE` | `NET_COMPENSATE_EXPENSE` | 元 | 赔付支出净额 |
| `NET_COMPENSATE_EXPENSE_QOQ` | `NET_COMPENSATE_EXPENSE_QOQ` | % | 赔付支出净额 |
| `NET_CONTRACT_RESERVE` | `NET_CONTRACT_RESERVE` | 元 | 提取保险合同准备金净额 |
| `NET_CONTRACT_RESERVE_QOQ` | `NET_CONTRACT_RESERVE_QOQ` | % | 提取保险合同准备金净额 |
| `POLICY_BONUS_EXPENSE` | `POLICY_BONUS_EXPENSE` | 元 | 保单红利支出 |
| `POLICY_BONUS_EXPENSE_QOQ` | `POLICY_BONUS_EXPENSE_QOQ` | % | 保单红利支出 |
| `REINSURE_EXPENSE` | `REINSURE_EXPENSE` | 元 | 分保费用 |
| `REINSURE_EXPENSE_QOQ` | `REINSURE_EXPENSE_QOQ` | % | 分保费用 |
| `OTHER_BUSINESS_COST` | `OTHER_BUSINESS_COST` | 元 | 其他业务成本 |
| `OTHER_BUSINESS_COST_QOQ` | `OTHER_BUSINESS_COST_QOQ` | % | 其他业务成本 |
| `OPERATE_TAX_ADD` | `OPERATE_TAX_ADD` | 元 | 税金及附加 |
| `OPERATE_TAX_ADD_QOQ` | `OPERATE_TAX_ADD_QOQ` | % | 税金及附加 |
| `SALE_EXPENSE` | `SALE_EXPENSE` | 元 | 销售费用 |
| `SALE_EXPENSE_QOQ` | `SALE_EXPENSE_QOQ` | % | 销售费用 |
| `MANAGE_EXPENSE` | `MANAGE_EXPENSE` | 元 | 管理费用 |
| `MANAGE_EXPENSE_QOQ` | `MANAGE_EXPENSE_QOQ` | % | 管理费用 |
| `ME_RESEARCH_EXPENSE` | `ME_RESEARCH_EXPENSE` | 元 | 上游列名 ME_RESEARCH_EXPENSE（未核实） |
| `ME_RESEARCH_EXPENSE_QOQ` | `ME_RESEARCH_EXPENSE_QOQ` | % | 上游列名 ME_RESEARCH_EXPENSE_QOQ（未核实） |
| `FINANCE_EXPENSE` | `FINANCE_EXPENSE` | 元 | 财务费用 |
| `FINANCE_EXPENSE_QOQ` | `FINANCE_EXPENSE_QOQ` | % | 财务费用 |
| `FE_INTEREST_EXPENSE` | `FE_INTEREST_EXPENSE` | 元 | 其中:利息费用 |
| `FE_INTEREST_EXPENSE_QOQ` | `FE_INTEREST_EXPENSE_QOQ` | % | 其中:利息费用 |
| `FE_INTEREST_INCOME` | `FE_INTEREST_INCOME` | 元 | 其中:利息收入 |
| `FE_INTEREST_INCOME_QOQ` | `FE_INTEREST_INCOME_QOQ` | % | 其中:利息收入 |
| `ASSET_IMPAIRMENT_LOSS` | `ASSET_IMPAIRMENT_LOSS` | 元 | 资产减值损失 |
| `ASSET_IMPAIRMENT_LOSS_QOQ` | `ASSET_IMPAIRMENT_LOSS_QOQ` | % | 资产减值损失 |
| `CREDIT_IMPAIRMENT_LOSS` | `CREDIT_IMPAIRMENT_LOSS` | 元 | 信用减值损失 |
| `CREDIT_IMPAIRMENT_LOSS_QOQ` | `CREDIT_IMPAIRMENT_LOSS_QOQ` | % | 信用减值损失 |
| `OTHER_INCOME` | `OTHER_INCOME` | 元 | 其他收益 |
| `OTHER_INCOME_QOQ` | `OTHER_INCOME_QOQ` | % | 其他收益 |
| `TOC_OTHER` | `TOC_OTHER` | 元 | 营业总成本其他项目 |
| `TOC_OTHER_QOQ` | `TOC_OTHER_QOQ` | % | 营业总成本其他项目 |
| `INVEST_INCOME` | `INVEST_INCOME` | 元 | 加:投资收益 |
| `INVEST_INCOME_QOQ` | `INVEST_INCOME_QOQ` | % | 加:投资收益 |
| `INVEST_JOINT_INCOME` | `INVEST_JOINT_INCOME` | 元 | 其中:对联营企业和合营企业的投资收益 |
| `INVEST_JOINT_INCOME_QOQ` | `INVEST_JOINT_INCOME_QOQ` | % | 其中:对联营企业和合营企业的投资收益 |
| `ACF_END_INCOME` | `ACF_END_INCOME` | 元 | 上游列名 ACF_END_INCOME（未核实） |
| `ACF_END_INCOME_QOQ` | `ACF_END_INCOME_QOQ` | % | 上游列名 ACF_END_INCOME_QOQ（未核实） |
| `EXCHANGE_INCOME` | `EXCHANGE_INCOME` | 元 | 汇兑收益 |
| `EXCHANGE_INCOME_QOQ` | `EXCHANGE_INCOME_QOQ` | % | 汇兑收益 |
| `NET_EXPOSURE_INCOME` | `NET_EXPOSURE_INCOME` | 元 | 净敞口套期收益 |
| `NET_EXPOSURE_INCOME_QOQ` | `NET_EXPOSURE_INCOME_QOQ` | % | 净敞口套期收益 |
| `FAIRVALUE_CHANGE_INCOME` | `FAIRVALUE_CHANGE_INCOME` | 元 | 加:公允价值变动收益 |
| `FAIRVALUE_CHANGE_INCOME_QOQ` | `FAIRVALUE_CHANGE_INCOME_QOQ` | % | 加:公允价值变动收益 |
| `ASSET_DISPOSAL_INCOME` | `ASSET_DISPOSAL_INCOME` | 元 | 资产处置收益 |
| `ASSET_DISPOSAL_INCOME_QOQ` | `ASSET_DISPOSAL_INCOME_QOQ` | % | 资产处置收益 |
| `CREDIT_IMPAIRMENT_INCOME` | `CREDIT_IMPAIRMENT_INCOME` | 元 | 信用减值损失(新) |
| `CREDIT_IMPAIRMENT_INCOME_QOQ` | `CREDIT_IMPAIRMENT_INCOME_QOQ` | % | 信用减值损失(新) |
| `ASSET_IMPAIRMENT_INCOME` | `ASSET_IMPAIRMENT_INCOME` | 元 | 资产减值损失(新) |
| `ASSET_IMPAIRMENT_INCOME_QOQ` | `ASSET_IMPAIRMENT_INCOME_QOQ` | % | 资产减值损失(新) |
| `OPERATE_PROFIT` | `OPERATE_PROFIT` | 元 | 营业利润 |
| `OPERATE_PROFIT_QOQ` | `OPERATE_PROFIT_QOQ` | % | 营业利润 |
| `NONBUSINESS_INCOME` | `NONBUSINESS_INCOME` | 元 | 加:营业外收入 |
| `NONBUSINESS_INCOME_QOQ` | `NONBUSINESS_INCOME_QOQ` | % | 加:营业外收入 |
| `NONCURRENT_DISPOSAL_INCOME` | `NONCURRENT_DISPOSAL_INCOME` | 元 | 其中:非流动资产处置利得 |
| `NONCURRENT_DISPOSAL_INCOME_QOQ` | `NONCURRENT_DISPOSAL_INCOME_QOQ` | % | 其中:非流动资产处置利得 |
| `NONBUSINESS_EXPENSE` | `NONBUSINESS_EXPENSE` | 元 | 减:营业外支出 |
| `NONBUSINESS_EXPENSE_QOQ` | `NONBUSINESS_EXPENSE_QOQ` | % | 减:营业外支出 |
| `NONCURRENT_DISPOSAL_LOSS` | `NONCURRENT_DISPOSAL_LOSS` | 元 | 其中:非流动资产处置净损失 |
| `NONCURRENT_DISPOSAL_LOSS_QOQ` | `NONCURRENT_DISPOSAL_LOSS_QOQ` | % | 其中:非流动资产处置净损失 |
| `OPERATE_PROFIT_OTHER` | `OPERATE_PROFIT_OTHER` | 元 | 营业利润其他项目 |
| `OPERATE_PROFIT_OTHER_QOQ` | `OPERATE_PROFIT_OTHER_QOQ` | % | 营业利润其他项目 |
| `OPERATE_PROFIT_BALANCE` | `OPERATE_PROFIT_BALANCE` | 元 | 营业利润平衡项目 |
| `OPERATE_PROFIT_BALANCE_QOQ` | `OPERATE_PROFIT_BALANCE_QOQ` | % | 营业利润平衡项目 |
| `TOTAL_PROFIT` | `TOTAL_PROFIT` | 元 | 利润总额 |
| `TOTAL_PROFIT_QOQ` | `TOTAL_PROFIT_QOQ` | % | 利润总额 |
| `EFFECT_TP_OTHER` | `EFFECT_TP_OTHER` | 元 | 加:影响利润总额的其他项目 |
| `EFFECT_TP_OTHER_QOQ` | `EFFECT_TP_OTHER_QOQ` | % | 加:影响利润总额的其他项目 |
| `TOTAL_PROFIT_BALANCE` | `TOTAL_PROFIT_BALANCE` | 元 | 利润总额平衡项目 |
| `TOTAL_PROFIT_BALANCE_QOQ` | `TOTAL_PROFIT_BALANCE_QOQ` | % | 利润总额平衡项目 |
| `INCOME_TAX` | `INCOME_TAX` | 元 | 减:所得税 |
| `INCOME_TAX_QOQ` | `INCOME_TAX_QOQ` | % | 减:所得税 |
| `NETPROFIT` | `NETPROFIT` | 元 | 净利润 |
| `NETPROFIT_QOQ` | `NETPROFIT_QOQ` | % | 净利润 |
| `CONTINUED_NETPROFIT` | `CONTINUED_NETPROFIT` | 元 | 持续经营净利润 |
| `CONTINUED_NETPROFIT_QOQ` | `CONTINUED_NETPROFIT_QOQ` | % | 持续经营净利润 |
| `DISCONTINUED_NETPROFIT` | `DISCONTINUED_NETPROFIT` | 元 | 终止经营净利润 |
| `DISCONTINUED_NETPROFIT_QOQ` | `DISCONTINUED_NETPROFIT_QOQ` | % | 终止经营净利润 |
| `NETPROFIT_OTHER` | `NETPROFIT_OTHER` | 元 | 净利润其他项目 |
| `NETPROFIT_OTHER_QOQ` | `NETPROFIT_OTHER_QOQ` | % | 净利润其他项目 |
| `NETPROFIT_BALANCE` | `NETPROFIT_BALANCE` | 元 | 净利润差额(合计平衡项目) |
| `NETPROFIT_BALANCE_QOQ` | `NETPROFIT_BALANCE_QOQ` | % | 净利润差额(合计平衡项目) |
| `EFFECT_NETPROFIT_OTHER` | `EFFECT_NETPROFIT_OTHER` | 元 | 加:影响净利润的其他项目 |
| `EFFECT_NETPROFIT_OTHER_QOQ` | `EFFECT_NETPROFIT_OTHER_QOQ` | % | 加:影响净利润的其他项目 |
| `EFFECT_NETPROFIT_BALANCE` | `EFFECT_NETPROFIT_BALANCE` | 元 | 影响净利润的平衡项目 |
| `EFFECT_NETPROFIT_BALANCE_QOQ` | `EFFECT_NETPROFIT_BALANCE_QOQ` | % | 影响净利润的平衡项目 |
| `UNCONFIRM_INVEST_LOSS` | `UNCONFIRM_INVEST_LOSS` | 元 | 未确定的投资损失 |
| `UNCONFIRM_INVEST_LOSS_QOQ` | `UNCONFIRM_INVEST_LOSS_QOQ` | % | 未确认投资损失 |
| `MINORITY_INTEREST` | `MINORITY_INTEREST` | 元 | 少数股东损益 |
| `MINORITY_INTEREST_QOQ` | `MINORITY_INTEREST_QOQ` | % | 少数股东损益 |
| `PARENT_NETPROFIT` | `PARENT_NETPROFIT` | 元 | 归属于母公司股东的净利润 |
| `PARENT_NETPROFIT_QOQ` | `PARENT_NETPROFIT_QOQ` | % | 归属于母公司股东的净利润 |
| `BASIC_EPS` | `BASIC_EPS` | 元 | 基本每股收益 |
| `BASIC_EPS_QOQ` | `BASIC_EPS_QOQ` | % | 基本每股收益 |
| `DILUTED_EPS` | `DILUTED_EPS` | 元 | 稀释每股收益 |
| `DILUTED_EPS_QOQ` | `DILUTED_EPS_QOQ` | % | 稀释每股收益 |
| `UNABLE_OCI` | `UNABLE_OCI` | 元 | 归属于母公司的不能重分类进损益的其他综合收益 |
| `UNABLE_OCI_QOQ` | `UNABLE_OCI_QOQ` | % | 归属于母公司的不能重分类进损益的其他综合收益单季环比增长 |
| `CREDITRISK_FAIRVALUE_CHANGE` | `CREDITRISK_FAIRVALUE_CHANGE` | 元 | 上游列名 CREDITRISK_FAIRVALUE_CHANGE（未核实） |
| `CREDITRISK_FAIRVALUE_CHANGE_QOQ` | `CREDITRISK_FAIRVALUE_CHANGE_QOQ` | % | 上游列名 CREDITRISK_FAIRVALUE_CHANGE_QOQ（未核实） |
| `OTHERRIGHT_FAIRVALUE_CHANGE` | `OTHERRIGHT_FAIRVALUE_CHANGE` | 元 | 其他权益工具投资公允价值变动 |
| `OTHERRIGHT_FAIRVALUE_CHANGE_QOQ` | `OTHERRIGHT_FAIRVALUE_CHANGE_QOQ` | % | 其他权益工具投资公允价值变动单季环比增长 |
| `SETUP_PROFIT_CHANGE` | `SETUP_PROFIT_CHANGE` | 元 | 设定受益计划变动额 |
| `SETUP_PROFIT_CHANGE_QOQ` | `SETUP_PROFIT_CHANGE_QOQ` | % | 设定受益计划变动额单季环比增长 |
| `RIGHTLAW_UNABLE_OCI` | `RIGHTLAW_UNABLE_OCI` | 元 | 权益法下不能转损益的其他综合收益 |
| `RIGHTLAW_UNABLE_OCI_QOQ` | `RIGHTLAW_UNABLE_OCI_QOQ` | % | 权益法下不能转损益的其他综合收益单季环比增长 |
| `UNABLE_OCI_OTHER` | `UNABLE_OCI_OTHER` | 元 | 上游列名 UNABLE_OCI_OTHER（未核实） |
| `UNABLE_OCI_OTHER_QOQ` | `UNABLE_OCI_OTHER_QOQ` | % | 上游列名 UNABLE_OCI_OTHER_QOQ（未核实） |
| `UNABLE_OCI_BALANCE` | `UNABLE_OCI_BALANCE` | 元 | 上游列名 UNABLE_OCI_BALANCE（未核实） |
| `UNABLE_OCI_BALANCE_QOQ` | `UNABLE_OCI_BALANCE_QOQ` | % | 上游列名 UNABLE_OCI_BALANCE_QOQ（未核实） |
| `ABLE_OCI` | `ABLE_OCI` | 元 | 归属于母公司的将重分类进损益的其他综合收益 |
| `ABLE_OCI_QOQ` | `ABLE_OCI_QOQ` | % | 归属于母公司的将重分类进损益的其他综合收益单季环比增长 |
| `RIGHTLAW_ABLE_OCI` | `RIGHTLAW_ABLE_OCI` | 元 | 权益法下可转损益的其他综合收益 |
| `RIGHTLAW_ABLE_OCI_QOQ` | `RIGHTLAW_ABLE_OCI_QOQ` | % | 权益法下可转损益的其他综合收益单季环比增长 |
| `AFA_FAIRVALUE_CHANGE` | `AFA_FAIRVALUE_CHANGE` | 元 | 其中:可供出售金融资产公允价值变动损益 |
| `AFA_FAIRVALUE_CHANGE_QOQ` | `AFA_FAIRVALUE_CHANGE_QOQ` | % | 其中:可供出售金融资产公允价值变动损益 |
| `HMI_AFA` | `HMI_AFA` | 元 | 上游列名 HMI_AFA（未核实） |
| `HMI_AFA_QOQ` | `HMI_AFA_QOQ` | % | 上游列名 HMI_AFA_QOQ（未核实） |
| `CASHFLOW_HEDGE_VALID` | `CASHFLOW_HEDGE_VALID` | 元 | 现金流量套期储备 |
| `CASHFLOW_HEDGE_VALID_QOQ` | `CASHFLOW_HEDGE_VALID_QOQ` | % | 现金流量套期储备单季环比增长 |
| `CREDITOR_FAIRVALUE_CHANGE` | `CREDITOR_FAIRVALUE_CHANGE` | 元 | 债权投资公允价值变动 |
| `CREDITOR_FAIRVALUE_CHANGE_QOQ` | `CREDITOR_FAIRVALUE_CHANGE_QOQ` | % | 债权投资公允价值变动单季环比增长 |
| `CREDITOR_IMPAIRMENT_RESERVE` | `CREDITOR_IMPAIRMENT_RESERVE` | 元 | 债权投资信用减值准备 |
| `CREDITOR_IMPAIRMENT_RESERVE_QOQ` | `CREDITOR_IMPAIRMENT_RESERVE_QOQ` | % | 债权投资信用减值准备单季环比增长 |
| `FINANCE_OCI_AMT` | `FINANCE_OCI_AMT` | 元 | 金融资产重分类计入其他综合收益的金额 |
| `FINANCE_OCI_AMT_QOQ` | `FINANCE_OCI_AMT_QOQ` | % | 金融资产重分类计入其他综合收益的金额单季环比增长 |
| `CONVERT_DIFF` | `CONVERT_DIFF` | 元 | 外币报表折算差额 |
| `CONVERT_DIFF_QOQ` | `CONVERT_DIFF_QOQ` | % | 外币报表折算差额单季环比增长 |
| `ABLE_OCI_OTHER` | `ABLE_OCI_OTHER` | 元 | 上游列名 ABLE_OCI_OTHER（未核实） |
| `ABLE_OCI_OTHER_QOQ` | `ABLE_OCI_OTHER_QOQ` | % | 上游列名 ABLE_OCI_OTHER_QOQ（未核实） |
| `ABLE_OCI_BALANCE` | `ABLE_OCI_BALANCE` | 元 | 上游列名 ABLE_OCI_BALANCE（未核实） |
| `ABLE_OCI_BALANCE_QOQ` | `ABLE_OCI_BALANCE_QOQ` | % | 上游列名 ABLE_OCI_BALANCE_QOQ（未核实） |
| `OCI_OTHER` | `OCI_OTHER` | 元 | 上游列名 OCI_OTHER（未核实） |
| `OCI_OTHER_QOQ` | `OCI_OTHER_QOQ` | % | 上游列名 OCI_OTHER_QOQ（未核实） |
| `OCI_BALANCE` | `OCI_BALANCE` | 元 | 上游列名 OCI_BALANCE（未核实） |
| `OCI_BALANCE_QOQ` | `OCI_BALANCE_QOQ` | % | 上游列名 OCI_BALANCE_QOQ（未核实） |
| `OTHER_COMPRE_INCOME` | `OTHER_COMPRE_INCOME` | 元 | 其他综合收益 |
| `OTHER_COMPRE_INCOME_QOQ` | `OTHER_COMPRE_INCOME_QOQ` | % | 其他综合收益 |
| `PARENT_OCI` | `PARENT_OCI` | 元 | 归属于母公司股东的其他综合收益 |
| `PARENT_OCI_QOQ` | `PARENT_OCI_QOQ` | % | 归属于母公司股东的其他综合收益 |
| `MINORITY_OCI` | `MINORITY_OCI` | 元 | 归属于少数股东的其他综合收益 |
| `MINORITY_OCI_QOQ` | `MINORITY_OCI_QOQ` | % | 归属于少数股东的其他综合收益 |
| `PARENT_OCI_OTHER` | `PARENT_OCI_OTHER` | 元 | 上游列名 PARENT_OCI_OTHER（未核实） |
| `PARENT_OCI_OTHER_QOQ` | `PARENT_OCI_OTHER_QOQ` | % | 上游列名 PARENT_OCI_OTHER_QOQ（未核实） |
| `PARENT_OCI_BALANCE` | `PARENT_OCI_BALANCE` | 元 | 上游列名 PARENT_OCI_BALANCE（未核实） |
| `PARENT_OCI_BALANCE_QOQ` | `PARENT_OCI_BALANCE_QOQ` | % | 上游列名 PARENT_OCI_BALANCE_QOQ（未核实） |
| `TOTAL_COMPRE_INCOME` | `TOTAL_COMPRE_INCOME` | 元 | 综合收益总额 |
| `TOTAL_COMPRE_INCOME_QOQ` | `TOTAL_COMPRE_INCOME_QOQ` | % | 综合收益总额 |
| `PARENT_TCI` | `PARENT_TCI` | 元 | 归属于母公司股东的综合收益总额 |
| `PARENT_TCI_QOQ` | `PARENT_TCI_QOQ` | % | 归属于母公司股东的综合收益总额 |
| `MINORITY_TCI` | `MINORITY_TCI` | 元 | 归属于少数股东的综合收益总额 |
| `MINORITY_TCI_QOQ` | `MINORITY_TCI_QOQ` | % | 归属于少数股东的综合收益总额 |
| `EFFECT_TCI_BALANCE` | `EFFECT_TCI_BALANCE` | 元 | 上游列名 EFFECT_TCI_BALANCE（未核实） |
| `EFFECT_TCI_BALANCE_QOQ` | `EFFECT_TCI_BALANCE_QOQ` | % | 上游列名 EFFECT_TCI_BALANCE_QOQ（未核实） |
| `TCI_OTHER` | `TCI_OTHER` | 元 | 上游列名 TCI_OTHER（未核实） |
| `TCI_OTHER_QOQ` | `TCI_OTHER_QOQ` | % | 上游列名 TCI_OTHER_QOQ（未核实） |
| `TCI_BALANCE` | `TCI_BALANCE` | 元 | 上游列名 TCI_BALANCE（未核实） |
| `TCI_BALANCE_QOQ` | `TCI_BALANCE_QOQ` | % | 上游列名 TCI_BALANCE_QOQ（未核实） |
| `PRECOMBINE_PROFIT` | `PRECOMBINE_PROFIT` | 元 | 其中:被合并方在合并前实现利润 |
| `PRECOMBINE_PROFIT_QOQ` | `PRECOMBINE_PROFIT_QOQ` | % | 其中:被合并方在合并前实现利润 |
| `PRECOMBINE_TCI` | `PRECOMBINE_TCI` | 元 | 上游列名 PRECOMBINE_TCI（未核实） |
| `PRECOMBINE_TCI_QOQ` | `PRECOMBINE_TCI_QOQ` | % | 上游列名 PRECOMBINE_TCI_QOQ（未核实） |
| `DEDUCT_PARENT_NETPROFIT` | `DEDUCT_PARENT_NETPROFIT` | 元 | 扣除非经常性损益后的净利润 |
| `DEDUCT_PARENT_NETPROFIT_QOQ` | `DEDUCT_PARENT_NETPROFIT_QOQ` | % | 扣除非经常性损益后的净利润 |
| `TOTAL_OPERATE_INCOME_YOY` | `TOTAL_OPERATE_INCOME_YOY` | % | 营业总收入 |
| `OPERATE_INCOME_YOY` | `OPERATE_INCOME_YOY` | % | 营业收入 |
| `INTEREST_INCOME_YOY` | `INTEREST_INCOME_YOY` | % | 利息收入 |
| `EARNED_PREMIUM_YOY` | `EARNED_PREMIUM_YOY` | % | 已赚保费 |
| `FEE_COMMISSION_INCOME_YOY` | `FEE_COMMISSION_INCOME_YOY` | % | 手续费及佣金收入 |
| `OTHER_BUSINESS_INCOME_YOY` | `OTHER_BUSINESS_INCOME_YOY` | % | 其他业务收入 |
| `TOI_OTHER_YOY` | `TOI_OTHER_YOY` | % | 营业总收入其他项目 |
| `TOTAL_OPERATE_COST_YOY` | `TOTAL_OPERATE_COST_YOY` | % | 营业总成本 |
| `OPERATE_COST_YOY` | `OPERATE_COST_YOY` | % | 营业成本 |
| `INTEREST_EXPENSE_YOY` | `INTEREST_EXPENSE_YOY` | % | 利息支出 |
| `FEE_COMMISSION_EXPENSE_YOY` | `FEE_COMMISSION_EXPENSE_YOY` | % | 手续费及佣金支出 |
| `RESEARCH_EXPENSE_YOY` | `RESEARCH_EXPENSE_YOY` | % | 研发费用 |
| `SURRENDER_VALUE_YOY` | `SURRENDER_VALUE_YOY` | % | 退保金 |
| `NET_COMPENSATE_EXPENSE_YOY` | `NET_COMPENSATE_EXPENSE_YOY` | % | 赔付支出净额 |
| `NET_CONTRACT_RESERVE_YOY` | `NET_CONTRACT_RESERVE_YOY` | % | 提取保险合同准备金净额 |
| `POLICY_BONUS_EXPENSE_YOY` | `POLICY_BONUS_EXPENSE_YOY` | % | 保单红利支出 |
| `REINSURE_EXPENSE_YOY` | `REINSURE_EXPENSE_YOY` | % | 分保费用 |
| `OTHER_BUSINESS_COST_YOY` | `OTHER_BUSINESS_COST_YOY` | % | 其他业务成本 |
| `OPERATE_TAX_ADD_YOY` | `OPERATE_TAX_ADD_YOY` | % | 税金及附加 |
| `SALE_EXPENSE_YOY` | `SALE_EXPENSE_YOY` | % | 销售费用 |
| `MANAGE_EXPENSE_YOY` | `MANAGE_EXPENSE_YOY` | % | 管理费用 |
| `ME_RESEARCH_EXPENSE_YOY` | `ME_RESEARCH_EXPENSE_YOY` | % | 上游列名 ME_RESEARCH_EXPENSE_YOY（未核实） |
| `FINANCE_EXPENSE_YOY` | `FINANCE_EXPENSE_YOY` | % | 财务费用 |
| `FE_INTEREST_EXPENSE_YOY` | `FE_INTEREST_EXPENSE_YOY` | % | 其中:利息费用 |
| `FE_INTEREST_INCOME_YOY` | `FE_INTEREST_INCOME_YOY` | % | 其中:利息收入 |
| `ASSET_IMPAIRMENT_LOSS_YOY` | `ASSET_IMPAIRMENT_LOSS_YOY` | % | 资产减值损失 |
| `CREDIT_IMPAIRMENT_LOSS_YOY` | `CREDIT_IMPAIRMENT_LOSS_YOY` | % | 信用减值损失 |
| `OTHER_INCOME_YOY` | `OTHER_INCOME_YOY` | % | 其他收益 |
| `TOC_OTHER_YOY` | `TOC_OTHER_YOY` | % | 营业总成本其他项目 |
| `INVEST_INCOME_YOY` | `INVEST_INCOME_YOY` | % | 加:投资收益 |
| `INVEST_JOINT_INCOME_YOY` | `INVEST_JOINT_INCOME_YOY` | % | 其中:对联营企业和合营企业的投资收益 |
| `ACF_END_INCOME_YOY` | `ACF_END_INCOME_YOY` | % | 上游列名 ACF_END_INCOME_YOY（未核实） |
| `EXCHANGE_INCOME_YOY` | `EXCHANGE_INCOME_YOY` | % | 汇兑收益 |
| `NET_EXPOSURE_INCOME_YOY` | `NET_EXPOSURE_INCOME_YOY` | % | 净敞口套期收益 |
| `FAIRVALUE_CHANGE_INCOME_YOY` | `FAIRVALUE_CHANGE_INCOME_YOY` | % | 加:公允价值变动收益 |
| `ASSET_DISPOSAL_INCOME_YOY` | `ASSET_DISPOSAL_INCOME_YOY` | % | 资产处置收益 |
| `CREDIT_IMPAIRMENT_INCOME_YOY` | `CREDIT_IMPAIRMENT_INCOME_YOY` | % | 信用减值损失(新) |
| `ASSET_IMPAIRMENT_INCOME_YOY` | `ASSET_IMPAIRMENT_INCOME_YOY` | % | 资产减值损失(新) |
| `OPERATE_PROFIT_YOY` | `OPERATE_PROFIT_YOY` | % | 营业利润 |
| `NONBUSINESS_INCOME_YOY` | `NONBUSINESS_INCOME_YOY` | % | 加:营业外收入 |
| `NONCURRENT_DISPOSAL_INCOME_YOY` | `NONCURRENT_DISPOSAL_INCOME_YOY` | % | 其中:非流动资产处置利得 |
| `NONBUSINESS_EXPENSE_YOY` | `NONBUSINESS_EXPENSE_YOY` | % | 减:营业外支出 |
| `NONCURRENT_DISPOSAL_LOSS_YOY` | `NONCURRENT_DISPOSAL_LOSS_YOY` | % | 其中:非流动资产处置净损失 |
| `OPERATE_PROFIT_OTHER_YOY` | `OPERATE_PROFIT_OTHER_YOY` | % | 营业利润其他项目 |
| `OPERATE_PROFIT_BALANCE_YOY` | `OPERATE_PROFIT_BALANCE_YOY` | % | 营业利润平衡项目 |
| `TOTAL_PROFIT_YOY` | `TOTAL_PROFIT_YOY` | % | 利润总额 |
| `EFFECT_TP_OTHER_YOY` | `EFFECT_TP_OTHER_YOY` | % | 加:影响利润总额的其他项目 |
| `TOTAL_PROFIT_BALANCE_YOY` | `TOTAL_PROFIT_BALANCE_YOY` | % | 利润总额平衡项目 |
| `INCOME_TAX_YOY` | `INCOME_TAX_YOY` | % | 减:所得税 |
| `NETPROFIT_YOY` | `NETPROFIT_YOY` | % | 净利润 |
| `CONTINUED_NETPROFIT_YOY` | `CONTINUED_NETPROFIT_YOY` | % | 持续经营净利润 |
| `DISCONTINUED_NETPROFIT_YOY` | `DISCONTINUED_NETPROFIT_YOY` | % | 终止经营净利润 |
| `NETPROFIT_OTHER_YOY` | `NETPROFIT_OTHER_YOY` | % | 净利润其他项目 |
| `NETPROFIT_BALANCE_YOY` | `NETPROFIT_BALANCE_YOY` | % | 净利润差额(合计平衡项目) |
| `EFFECT_NETPROFIT_OTHER_YOY` | `EFFECT_NETPROFIT_OTHER_YOY` | % | 加:影响净利润的其他项目 |
| `EFFECT_NETPROFIT_BALANCE_YOY` | `EFFECT_NETPROFIT_BALANCE_YOY` | % | 影响净利润的平衡项目 |
| `UNCONFIRM_INVEST_LOSS_YOY` | `UNCONFIRM_INVEST_LOSS_YOY` | % | 未确定的投资损失 |
| `MINORITY_INTEREST_YOY` | `MINORITY_INTEREST_YOY` | % | 少数股东损益 |
| `PARENT_NETPROFIT_YOY` | `PARENT_NETPROFIT_YOY` | % | 归属于母公司股东的净利润 |
| `BASIC_EPS_YOY` | `BASIC_EPS_YOY` | % | 基本每股收益 |
| `DILUTED_EPS_YOY` | `DILUTED_EPS_YOY` | % | 稀释每股收益 |
| `UNABLE_OCI_YOY` | `UNABLE_OCI_YOY` | % | 归属于母公司的不能重分类进损益的其他综合收益同比增长 |
| `CREDITRISK_FAIRVALUE_CHANGE_YOY` | `CREDITRISK_FAIRVALUE_CHANGE_YOY` | % | 上游列名 CREDITRISK_FAIRVALUE_CHANGE_YOY（未核实） |
| `OTHERRIGHT_FAIRVALUE_CHANGE_YOY` | `OTHERRIGHT_FAIRVALUE_CHANGE_YOY` | % | 其他权益工具投资公允价值变动同比增长 |
| `SETUP_PROFIT_CHANGE_YOY` | `SETUP_PROFIT_CHANGE_YOY` | % | 设定受益计划变动额同比增长 |
| `RIGHTLAW_UNABLE_OCI_YOY` | `RIGHTLAW_UNABLE_OCI_YOY` | % | 权益法下不能转损益的其他综合收益同比增长 |
| `UNABLE_OCI_OTHER_YOY` | `UNABLE_OCI_OTHER_YOY` | % | 上游列名 UNABLE_OCI_OTHER_YOY（未核实） |
| `UNABLE_OCI_BALANCE_YOY` | `UNABLE_OCI_BALANCE_YOY` | % | 上游列名 UNABLE_OCI_BALANCE_YOY（未核实） |
| `ABLE_OCI_YOY` | `ABLE_OCI_YOY` | % | 归属于母公司的将重分类进损益的其他综合收益同比增长 |
| `RIGHTLAW_ABLE_OCI_YOY` | `RIGHTLAW_ABLE_OCI_YOY` | % | 权益法下可转损益的其他综合收益同比增长 |
| `AFA_FAIRVALUE_CHANGE_YOY` | `AFA_FAIRVALUE_CHANGE_YOY` | % | 其中:可供出售金融资产公允价值变动损益 |
| `HMI_AFA_YOY` | `HMI_AFA_YOY` | % | 上游列名 HMI_AFA_YOY（未核实） |
| `CASHFLOW_HEDGE_VALID_YOY` | `CASHFLOW_HEDGE_VALID_YOY` | % | 现金流量套期储备同比增长 |
| `CREDITOR_FAIRVALUE_CHANGE_YOY` | `CREDITOR_FAIRVALUE_CHANGE_YOY` | % | 债权投资公允价值变动同比增长 |
| `CREDITOR_IMPAIRMENT_RESERVE_YOY` | `CREDITOR_IMPAIRMENT_RESERVE_YOY` | % | 债权投资信用减值准备同比增长 |
| `FINANCE_OCI_AMT_YOY` | `FINANCE_OCI_AMT_YOY` | % | 金融资产重分类计入其他综合收益的金额同比增长 |
| `CONVERT_DIFF_YOY` | `CONVERT_DIFF_YOY` | % | 外币报表折算差额 |
| `ABLE_OCI_OTHER_YOY` | `ABLE_OCI_OTHER_YOY` | % | 上游列名 ABLE_OCI_OTHER_YOY（未核实） |
| `ABLE_OCI_BALANCE_YOY` | `ABLE_OCI_BALANCE_YOY` | % | 上游列名 ABLE_OCI_BALANCE_YOY（未核实） |
| `OCI_OTHER_YOY` | `OCI_OTHER_YOY` | % | 上游列名 OCI_OTHER_YOY（未核实） |
| `OCI_BALANCE_YOY` | `OCI_BALANCE_YOY` | % | 上游列名 OCI_BALANCE_YOY（未核实） |
| `OTHER_COMPRE_INCOME_YOY` | `OTHER_COMPRE_INCOME_YOY` | % | 其他综合收益 |
| `PARENT_OCI_YOY` | `PARENT_OCI_YOY` | % | 归属于母公司股东的其他综合收益 |
| `MINORITY_OCI_YOY` | `MINORITY_OCI_YOY` | % | 归属于少数股东的其他综合收益 |
| `PARENT_OCI_OTHER_YOY` | `PARENT_OCI_OTHER_YOY` | % | 上游列名 PARENT_OCI_OTHER_YOY（未核实） |
| `PARENT_OCI_BALANCE_YOY` | `PARENT_OCI_BALANCE_YOY` | % | 上游列名 PARENT_OCI_BALANCE_YOY（未核实） |
| `TOTAL_COMPRE_INCOME_YOY` | `TOTAL_COMPRE_INCOME_YOY` | % | 综合收益总额 |
| `PARENT_TCI_YOY` | `PARENT_TCI_YOY` | % | 归属于母公司股东的综合收益总额 |
| `MINORITY_TCI_YOY` | `MINORITY_TCI_YOY` | % | 归属于少数股东的综合收益总额 |
| `EFFECT_TCI_BALANCE_YOY` | `EFFECT_TCI_BALANCE_YOY` | % | 上游列名 EFFECT_TCI_BALANCE_YOY（未核实） |
| `TCI_OTHER_YOY` | `TCI_OTHER_YOY` | % | 上游列名 TCI_OTHER_YOY（未核实） |
| `TCI_BALANCE_YOY` | `TCI_BALANCE_YOY` | % | 上游列名 TCI_BALANCE_YOY（未核实） |
| `PRECOMBINE_PROFIT_YOY` | `PRECOMBINE_PROFIT_YOY` | % | 其中:被合并方在合并前实现利润 |
| `PRECOMBINE_TCI_YOY` | `PRECOMBINE_TCI_YOY` | % | 上游列名 PRECOMBINE_TCI_YOY（未核实） |
| `DEDUCT_PARENT_NETPROFIT_YOY` | `DEDUCT_PARENT_NETPROFIT_YOY` | % | 扣除非经常性损益后的净利润 |
| `INTEREST_NI` | `INTEREST_NI` | 元 | 利息净收入 |
| `FEE_COMMISSION_NI` | `FEE_COMMISSION_NI` | 元 | 手续费及佣金净收入 |
| `OPERATE_INCOME_OTHER` | `OPERATE_INCOME_OTHER` | 元 | 营业收入其他项目 |
| `OPERATE_INCOME_BALANCE` | `OPERATE_INCOME_BALANCE` | 元 | 营业收入平衡项目 |
| `OPERATE_EXPENSE` | `OPERATE_EXPENSE` | 元 | 营业支出 |
| `BUSINESS_MANAGE_EXPENSE` | `BUSINESS_MANAGE_EXPENSE` | 元 | 业务及管理费 |
| `OPERATE_EXPENSE_OTHER` | `OPERATE_EXPENSE_OTHER` | 元 | 营业支出其他项目 |
| `OPERATE_EXPENSE_BALANCE` | `OPERATE_EXPENSE_BALANCE` | 元 | 营业支出平衡项目 |
| `INTEREST_NI_QOQ` | `INTEREST_NI_QOQ` | % | 利息净收入 |
| `FEE_COMMISSION_NI_QOQ` | `FEE_COMMISSION_NI_QOQ` | % | 手续费及佣金净收入 |
| `OPERATE_INCOME_OTHER_QOQ` | `OPERATE_INCOME_OTHER_QOQ` | % | 营业收入其他项目 |
| `OPERATE_INCOME_BALANCE_QOQ` | `OPERATE_INCOME_BALANCE_QOQ` | % | 营业收入平衡项目 |
| `OPERATE_EXPENSE_QOQ` | `OPERATE_EXPENSE_QOQ` | % | 营业支出 |
| `BUSINESS_MANAGE_EXPENSE_QOQ` | `BUSINESS_MANAGE_EXPENSE_QOQ` | % | 业务及管理费 |
| `OPERATE_EXPENSE_OTHER_QOQ` | `OPERATE_EXPENSE_OTHER_QOQ` | % | 营业支出其他项目 |
| `OPERATE_EXPENSE_BALANCE_QOQ` | `OPERATE_EXPENSE_BALANCE_QOQ` | % | 营业支出平衡项目 |
| `INTEREST_NI_YOY` | `INTEREST_NI_YOY` | % | 利息净收入 |
| `FEE_COMMISSION_NI_YOY` | `FEE_COMMISSION_NI_YOY` | % | 手续费及佣金净收入 |
| `OPERATE_INCOME_OTHER_YOY` | `OPERATE_INCOME_OTHER_YOY` | % | 营业收入其他项目 |
| `OPERATE_INCOME_BALANCE_YOY` | `OPERATE_INCOME_BALANCE_YOY` | % | 营业收入平衡项目 |
| `OPERATE_EXPENSE_YOY` | `OPERATE_EXPENSE_YOY` | % | 营业支出 |
| `BUSINESS_MANAGE_EXPENSE_YOY` | `BUSINESS_MANAGE_EXPENSE_YOY` | % | 业务及管理费 |
| `OPERATE_EXPENSE_OTHER_YOY` | `OPERATE_EXPENSE_OTHER_YOY` | % | 营业支出其他项目 |
| `OPERATE_EXPENSE_BALANCE_YOY` | `OPERATE_EXPENSE_BALANCE_YOY` | % | 营业支出平衡项目 |
| `AGENT_SECURITY_NI` | `AGENT_SECURITY_NI` | 元 | 其中:代理买卖证券业务净收入 |
| `SECURITY_UNDERWRITE_NI` | `SECURITY_UNDERWRITE_NI` | 元 | 其中:证券承销业务净收入 |
| `ASSET_MANAGE_NI` | `ASSET_MANAGE_NI` | 元 | 其中:受托客户资产管理业务净收入 |
| `FINANCE_ADVISER_NI` | `FINANCE_ADVISER_NI` | 元 | 其中:财务顾问净收入 |
| `RECOMMEND_NI` | `RECOMMEND_NI` | 元 | 其中:保荐业务净收入 |
| `FUND_MANAGE_NI` | `FUND_MANAGE_NI` | 元 | 其中:基金管理业务净收入 |
| `FUND_SALE_NI` | `FUND_SALE_NI` | 元 | 其中:基金销售业务净收入 |
| `BROKER_NI` | `BROKER_NI` | 元 | 其中:证券经纪业务净收入 |
| `COMMISSION_NI_OTHER` | `COMMISSION_NI_OTHER` | 元 | 其中:手续费及佣金净收入其他项目 |
| `AGENT_SECURITY_NI_QOQ` | `AGENT_SECURITY_NI_QOQ` | % | 其中:代理买卖证券业务净收入 |
| `SECURITY_UNDERWRITE_NI_QOQ` | `SECURITY_UNDERWRITE_NI_QOQ` | % | 其中:证券承销业务净收入 |
| `ASSET_MANAGE_NI_QOQ` | `ASSET_MANAGE_NI_QOQ` | % | 其中:受托客户资产管理业务净收入 |
| `FINANCE_ADVISER_NI_QOQ` | `FINANCE_ADVISER_NI_QOQ` | % | 其中:财务顾问净收入 |
| `RECOMMEND_NI_QOQ` | `RECOMMEND_NI_QOQ` | % | 其中:保荐业务净收入 |
| `FUND_MANAGE_NI_QOQ` | `FUND_MANAGE_NI_QOQ` | % | 其中:基金管理业务净收入 |
| `FUND_SALE_NI_QOQ` | `FUND_SALE_NI_QOQ` | % | 其中:基金销售业务净收入 |
| `BROKER_NI_QOQ` | `BROKER_NI_QOQ` | % | 其中:证券经纪业务净收入 |
| `COMMISSION_NI_OTHER_QOQ` | `COMMISSION_NI_OTHER_QOQ` | % | 其中:手续费及佣金净收入其他项目 |
| `AGENT_SECURITY_NI_YOY` | `AGENT_SECURITY_NI_YOY` | % | 其中:代理买卖证券业务净收入 |
| `SECURITY_UNDERWRITE_NI_YOY` | `SECURITY_UNDERWRITE_NI_YOY` | % | 其中:证券承销业务净收入 |
| `ASSET_MANAGE_NI_YOY` | `ASSET_MANAGE_NI_YOY` | % | 其中:受托客户资产管理业务净收入 |
| `FINANCE_ADVISER_NI_YOY` | `FINANCE_ADVISER_NI_YOY` | % | 其中:财务顾问净收入 |
| `RECOMMEND_NI_YOY` | `RECOMMEND_NI_YOY` | % | 其中:保荐业务净收入 |
| `FUND_MANAGE_NI_YOY` | `FUND_MANAGE_NI_YOY` | % | 其中:基金管理业务净收入 |
| `FUND_SALE_NI_YOY` | `FUND_SALE_NI_YOY` | % | 其中:基金销售业务净收入 |
| `BROKER_NI_YOY` | `BROKER_NI_YOY` | % | 其中:证券经纪业务净收入 |
| `COMMISSION_NI_OTHER_YOY` | `COMMISSION_NI_OTHER_YOY` | % | 其中:手续费及佣金净收入其他项目 |
| `INSURANCE_INCOME` | `INSURANCE_INCOME` | 元 | 其中:保险业务收入 |
| `INSURANCE_INCOME_QOQ` | `INSURANCE_INCOME_QOQ` | % | 其中:保险业务收入 |
| `REINSURE_INCOME` | `REINSURE_INCOME` | 元 | 分保费收入 |
| `REINSURE_INCOME_QOQ` | `REINSURE_INCOME_QOQ` | % | 分保费收入 |
| `REINSURE_PREMIUM` | `REINSURE_PREMIUM` | 元 | 分出保费 |
| `REINSURE_PREMIUM_QOQ` | `REINSURE_PREMIUM_QOQ` | % | 分出保费 |
| `EXTRACT_UNEXPIRE_RESERVE` | `EXTRACT_UNEXPIRE_RESERVE` | 元 | 减:提取未到期责任准备金 |
| `EXTRACT_UNEXPIRE_RESERVE_QOQ` | `EXTRACT_UNEXPIRE_RESERVE_QOQ` | % | 减:提取未到期责任准备金 |
| `EARNED_PREMIUM_BALANCE` | `EARNED_PREMIUM_BALANCE` | 元 | 其中:已赚保费平衡项目 |
| `EARNED_PREMIUM_BALANCE_QOQ` | `EARNED_PREMIUM_BALANCE_QOQ` | % | 其中:已赚保费平衡项目 |
| `BANK_INTEREST_NI` | `BANK_INTEREST_NI` | 元 | 银行业务利息净收入 |
| `BANK_INTEREST_NI_QOQ` | `BANK_INTEREST_NI_QOQ` | % | 银行业务利息净收入 |
| `BANK_INTEREST_INCOME` | `BANK_INTEREST_INCOME` | 元 | 其中:银行业务利息收入 |
| `BANK_INTEREST_INCOME_QOQ` | `BANK_INTEREST_INCOME_QOQ` | % | 其中:银行业务利息收入 |
| `BANK_INTEREST_EXPENSE` | `BANK_INTEREST_EXPENSE` | 元 | 其中:银行业务利息支出 |
| `BANK_INTEREST_EXPENSE_QOQ` | `BANK_INTEREST_EXPENSE_QOQ` | % | 其中:银行业务利息支出 |
| `UNINSURANCE_CNI` | `UNINSURANCE_CNI` | 元 | 非保险业务手续费及佣金净收入 |
| `UNINSURANCE_CNI_QOQ` | `UNINSURANCE_CNI_QOQ` | % | 非保险业务手续费及佣金净收入 |
| `UNINSURANCE_CI` | `UNINSURANCE_CI` | 元 | 其中:非保险业务手续费及佣金收入 |
| `UNINSURANCE_CI_QOQ` | `UNINSURANCE_CI_QOQ` | % | 其中:非保险业务手续费及佣金收入 |
| `UNINSURANCE_CE` | `UNINSURANCE_CE` | 元 | 其中:非保险业务手续费及佣金支出 |
| `UNINSURANCE_CE_QOQ` | `UNINSURANCE_CE_QOQ` | % | 其中:非保险业务手续费及佣金支出 |
| `FAIRVALUE_CHANGE` | `FAIRVALUE_CHANGE` | 元 | 公允价值变动损益 |
| `FAIRVALUE_CHANGE_QOQ` | `FAIRVALUE_CHANGE_QOQ` | % | 公允价值变动损益 |
| `COMPENSATE_EXPENSE` | `COMPENSATE_EXPENSE` | 元 | 赔付支出(元) |
| `COMPENSATE_EXPENSE_QOQ` | `COMPENSATE_EXPENSE_QOQ` | % | 赔付支出 |
| `AMORTIZE_COMPENSATE_EXPENSE` | `AMORTIZE_COMPENSATE_EXPENSE` | 元 | 减:摊回赔付支出 |
| `AMORTIZE_COMPENSATE_EXPENSE_QOQ` | `AMORTIZE_COMPENSATE_EXPENSE_QOQ` | % | 减:摊回赔付支出 |
| `EXTRACT_INSURANCE_RESERVE` | `EXTRACT_INSURANCE_RESERVE` | 元 | 提取保险责任准备金 |
| `EXTRACT_INSURANCE_RESERVE_QOQ` | `EXTRACT_INSURANCE_RESERVE_QOQ` | % | 提取保险责任准备金 |
| `AMORTIZE_INSURANCE_RESERVE` | `AMORTIZE_INSURANCE_RESERVE` | 元 | 减:摊回保险责任准备金 |
| `AMORTIZE_INSURANCE_RESERVE_QOQ` | `AMORTIZE_INSURANCE_RESERVE_QOQ` | % | 减:摊回保险责任准备金 |
| `AMORTIZE_REINSURE_EXPENSE` | `AMORTIZE_REINSURE_EXPENSE` | 元 | 减:摊回分保费用 |
| `AMORTIZE_REINSURE_EXPENSE_QOQ` | `AMORTIZE_REINSURE_EXPENSE_QOQ` | % | 减:摊回分保费用 |
| `INSURANCE_INCOME_YOY` | `INSURANCE_INCOME_YOY` | % | 其中:保险业务收入 |
| `REINSURE_INCOME_YOY` | `REINSURE_INCOME_YOY` | % | 分保费收入 |
| `REINSURE_PREMIUM_YOY` | `REINSURE_PREMIUM_YOY` | % | 分出保费 |
| `EXTRACT_UNEXPIRE_RESERVE_YOY` | `EXTRACT_UNEXPIRE_RESERVE_YOY` | % | 减:提取未到期责任准备金 |
| `EARNED_PREMIUM_BALANCE_YOY` | `EARNED_PREMIUM_BALANCE_YOY` | % | 其中:已赚保费平衡项目 |
| `BANK_INTEREST_NI_YOY` | `BANK_INTEREST_NI_YOY` | % | 银行业务利息净收入 |
| `BANK_INTEREST_INCOME_YOY` | `BANK_INTEREST_INCOME_YOY` | % | 其中:银行业务利息收入 |
| `BANK_INTEREST_EXPENSE_YOY` | `BANK_INTEREST_EXPENSE_YOY` | % | 其中:银行业务利息支出 |
| `UNINSURANCE_CNI_YOY` | `UNINSURANCE_CNI_YOY` | % | 非保险业务手续费及佣金净收入 |
| `UNINSURANCE_CI_YOY` | `UNINSURANCE_CI_YOY` | % | 其中:非保险业务手续费及佣金收入 |
| `UNINSURANCE_CE_YOY` | `UNINSURANCE_CE_YOY` | % | 其中:非保险业务手续费及佣金支出 |
| `FAIRVALUE_CHANGE_YOY` | `FAIRVALUE_CHANGE_YOY` | % | 公允价值变动损益 |
| `COMPENSATE_EXPENSE_YOY` | `COMPENSATE_EXPENSE_YOY` | % | 赔付支出 |
| `AMORTIZE_COMPENSATE_EXPENSE_YOY` | `AMORTIZE_COMPENSATE_EXPENSE_YOY` | % | 减:摊回赔付支出 |
| `EXTRACT_INSURANCE_RESERVE_YOY` | `EXTRACT_INSURANCE_RESERVE_YOY` | % | 提取保险责任准备金 |
| `AMORTIZE_INSURANCE_RESERVE_YOY` | `AMORTIZE_INSURANCE_RESERVE_YOY` | % | 减:摊回保险责任准备金 |
| `AMORTIZE_REINSURE_EXPENSE_YOY` | `AMORTIZE_REINSURE_EXPENSE_YOY` | % | 减:摊回分保费用 |

## 接口示例（领域模型）

```python
from em import stock_income_statement_em
from em.domain.queries import StockIncomeStatementQuery

print("完整利润表（report）")
page = stock_income_statement_em(
    StockIncomeStatementQuery(
        code="600519", market="sh", dataset="report", company_type="general", start_date="20250101"
    )
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("完整利润表（yearly）")
page = stock_income_statement_em(
    StockIncomeStatementQuery(
        code="600519", market="sh", dataset="yearly", company_type="general", start_date="20200101"
    )
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("完整利润表（quarterly）")
page = stock_income_statement_em(
    StockIncomeStatementQuery(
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
完整利润表（report）
total: 7
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-09-30', 'REPORT_TYPE': '三季报', 'REPORT_DATE_NAME': '2026三季报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-10-31', 'UPDATE_DATE': '2026-10-31', 'CURRENCY': 'CNY', 'TOTAL_OPERATE_INCOME': 133283652508.95, 'TOTAL_OPERATE_INCOME_YOY': 1.8179466483, 'OPERATE_INCOME': 130970743649.04, 'OPERATE_INCOME_YOY': 1.9594887832, 'INTEREST_INCOME': 2312908859.91, 'INTEREST_INCOME_YOY': -5.6025683107, 'EARNED_PREMIUM': None, 'EARNED_PREMIUM_YOY': None, 'FEE_COMMISSION_INCOME': None, 'FEE_COMMISSION_INCOME_YOY': None, 'OTHER_BUSINESS_INCOME': None, 'OTHER_BUSINESS_INCOME_YOY': None, 'TOI_OTHER': None, 'TOI_OTHER_YOY': None, 'TOTAL_OPERATE_COST': 44486918820.21, 'TOTAL_OPERATE_COST_YOY': 7.3884840081, 'OPERATE_COST': 13645718932.9, 'OPERATE_COST_YOY': 22.0113823863, 'INTEREST_EXPENSE': 131040110.66, 'INTEREST_EXPENSE_YOY': -3.6513520104, 'FEE_COMMISSION_EXPENSE': 216201.81, 'FEE_COMMISSION_EXPENSE_YOY': 287.7825659297, 'RESEARCH_EXPENSE': 147652442.32, 'RESEARCH_EXPENSE_YOY': 30.5657689011, 'SURRENDER_VALUE': None, 'SURRENDER_VALUE_YOY': None, 'NET_COMPENSATE_EXPENSE': None, 'NET_COMPENSATE_EXPENSE_YOY': None, 'NET_CONTRACT_RESERVE': None, 'NET_CONTRACT_RESERVE_YOY': None, 'POLICY_BONUS_EXPENSE': None, 'POLICY_BONUS_EXPENSE_YOY': None, 'REINSURE_EXPENSE': None, 'REINSURE_EXPENSE_YOY': None, 'OTHER_BUSINESS_COST': None, 'OTHER_BUSINESS_COST_YOY': None, 'OPERATE_TAX_ADD': 20776015728.76, 'OPERATE_TAX_ADD_YOY': 0.6311617052, 'SALE_EXPENSE': 4830628836.78, 'SALE_EXPENSE_YOY': 7.8585027986, 'MANAGE_EXPENSE': 5322622377.82, 'MANAGE_EXPENSE_YOY': -3.2845482286, 'ME_RESEARCH_EXPENSE': None, 'ME_RESEARCH_EXPENSE_YOY': None, 'FINANCE_EXPENSE': -366975810.84, 'FINANCE_EXPENSE_YOY': 42.1839903992, 'FE_INTEREST_EXPENSE': 31912633.12, 'FE_INTEREST_EXPENSE_YOY': 390.5418329325, 'FE_INTEREST_INCOME': 402102001.51, 'FE_INTEREST_INCOME_YOY': -37.6356955028, 'ASSET_IMPAIRMENT_LOSS': None, 'ASSET_IMPAIRMENT_LOSS_YOY': None, 'CREDIT_IMPAIRMENT_LOSS': None, 'CREDIT_IMPAIRMENT_LOSS_YOY': None, 'TOC_OTHER': None, 'TOC_OTHER_YOY': None, 'FAIRVALUE_CHANGE_INCOME': 120853411.36, 'FAIRVALUE_CHANGE_INCOME_YOY': 1637.3951234002, 'INVEST_INCOME': 230947.61, 'INVEST_INCOME_YOY': 290.3432030311, 'INVEST_JOINT_INCOME': -766010.1, 'INVEST_JOINT_INCOME_YOY': None, 'NET_EXPOSURE_INCOME': None, 'NET_EXPOSURE_INCOME_YOY': None, 'EXCHANGE_INCOME': None, 'EXCHANGE_INCOME_YOY': None, 'ASSET_DISPOSAL_INCOME': 405560.63, 'ASSET_DISPOSAL_INCOME_YOY': -20.7774042099, 'ASSET_IMPAIRMENT_INCOME': None, 'ASSET_IMPAIRMENT_INCOME_YOY': None, 'CREDIT_IMPAIRMENT_INCOME': 30137787.46, 'CREDIT_IMPAIRMENT_INCOME_YOY': 250.5274139337, 'OTHER_INCOME': 31484861.99, 'OTHER_INCOME_YOY': 28.7548381785, 'OPERATE_PROFIT_OTHER': None, 'OPERATE_PROFIT_OTHER_YOY': None, 'OPERATE_PROFIT_BALANCE': 0.0, 'OPERATE_PROFIT_BALANCE_YOY': None, 'OPERATE_PROFIT': 88979846257.79, 'OPERATE_PROFIT_YOY': -0.5697285158, 'NONBUSINESS_INCOME': 47105398.34, 'NONBUSINESS_INCOME_YOY': 17.8517484247, 'NONCURRENT_DISPOSAL_INCOME': None, 'NONCURRENT_DISPOSAL_INCOME_YOY': None, 'NONBUSINESS_EXPENSE': 9289684.5, 'NONBUSINESS_EXPENSE_YOY': -92.6400943841, 'NONCURRENT_DISPOSAL_LOSS': None, 'NONCURRENT_DISPOSAL_LOSS_YOY': None, 'EFFECT_TP_OTHER': None, 'EFFECT_TP_OTHER_YOY': None, 'TOTAL_PROFIT_BALANCE': 0.0, 'TOTAL_PROFIT_BALANCE_YOY': None, 'TOTAL_PROFIT': 89017661971.63, 'TOTAL_PROFIT_YOY': -0.4315074049, 'INCOME_TAX': 22300518753.59, 'INCOME_TAX_YOY': -0.9070172087, 'EFFECT_NETPROFIT_OTHER': None, 'EFFECT_NETPROFIT_OTHER_YOY': None, 'EFFECT_NETPROFIT_BALANCE': None, 'EFFECT_NETPROFIT_BALANCE_YOY': None, 'UNCONFIRM_INVEST_LOSS': None, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'NETPROFIT': 66717143218.04, 'NETPROFIT_YOY': -0.2715467471, 'PRECOMBINE_PROFIT': None, 'PRECOMBINE_PROFIT_YOY': None, 'CONTINUED_NETPROFIT': 66717143218.04, 'CONTINUED_NETPROFIT_YOY': -0.2715467471, 'DISCONTINUED_NETPROFIT': None, 'DISCONTINUED_NETPROFIT_YOY': None, 'PARENT_NETPROFIT': 64467425981.95, 'PARENT_NETPROFIT_YOY': -0.2465244474, 'MINORITY_INTEREST': 2249717236.09, 'MINORITY_INTEREST_YOY': -0.9832846506, 'DEDUCT_PARENT_NETPROFIT': 64324824599.18, 'DEDUCT_PARENT_NETPROFIT_YOY': -0.5500748936, 'NETPROFIT_OTHER': None, 'NETPROFIT_OTHER_YOY': None, 'NETPROFIT_BALANCE': None, 'NETPROFIT_BALANCE_YOY': None, 'BASIC_EPS': 51.53, 'BASIC_EPS_YOY': 0.0, 'DILUTED_EPS': 51.53, 'DILUTED_EPS_YOY': 0.0, 'OTHER_COMPRE_INCOME': 30755526.13, 'OTHER_COMPRE_INCOME_YOY': 286.047072915, 'PARENT_OCI': 12138980.07, 'PARENT_OCI_YOY': 36.9936155826, 'MINORITY_OCI': 18616546.06, 'MINORITY_OCI_YOY': 2181.9196198618, 'PARENT_OCI_OTHER': None, 'PARENT_OCI_OTHER_YOY': None, 'PARENT_OCI_BALANCE': None, 'PARENT_OCI_BALANCE_YOY': None, 'UNABLE_OCI': None, 'UNABLE_OCI_YOY': None, 'CREDITRISK_FAIRVALUE_CHANGE': None, 'CREDITRISK_FAIRVALUE_CHANGE_YOY': None, 'OTHERRIGHT_FAIRVALUE_CHANGE': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_YOY': None, 'SETUP_PROFIT_CHANGE': None, 'SETUP_PROFIT_CHANGE_YOY': None, 'RIGHTLAW_UNABLE_OCI': None, 'RIGHTLAW_UNABLE_OCI_YOY': None, 'UNABLE_OCI_OTHER': None, 'UNABLE_OCI_OTHER_YOY': None, 'UNABLE_OCI_BALANCE': None, 'UNABLE_OCI_BALANCE_YOY': None, 'ABLE_OCI': 12138980.07, 'ABLE_OCI_YOY': 36.9936155826, 'RIGHTLAW_ABLE_OCI': None, 'RIGHTLAW_ABLE_OCI_YOY': None, 'AFA_FAIRVALUE_CHANGE': None, 'AFA_FAIRVALUE_CHANGE_YOY': None, 'HMI_AFA': None, 'HMI_AFA_YOY': None, 'CASHFLOW_HEDGE_VALID': None, 'CASHFLOW_HEDGE_VALID_YOY': None, 'CREDITOR_FAIRVALUE_CHANGE': 19376405.09, 'CREDITOR_FAIRVALUE_CHANGE_YOY': 2181.9196206292, 'CREDITOR_IMPAIRMENT_RESERVE': None, 'CREDITOR_IMPAIRMENT_RESERVE_YOY': None, 'FINANCE_OCI_AMT': None, 'FINANCE_OCI_AMT_YOY': None, 'CONVERT_DIFF': -7237425.02, 'CONVERT_DIFF_YOY': -173.9140171752, 'ABLE_OCI_OTHER': None, 'ABLE_OCI_OTHER_YOY': None, 'ABLE_OCI_BALANCE': None, 'ABLE_OCI_BALANCE_YOY': None, 'OCI_OTHER': None, 'OCI_OTHER_YOY': None, 'OCI_BALANCE': None, 'OCI_BALANCE_YOY': None, 'TOTAL_COMPRE_INCOME': 66747898744.17, 'TOTAL_COMPRE_INCOME_YOY': -0.2374539672, 'PARENT_TCI': 64479564962.02, 'PARENT_TCI_YOY': -0.2414191466, 'MINORITY_TCI': 2268333782.15, 'MINORITY_TCI_YOY': -0.1246079565, 'PRECOMBINE_TCI': None, 'PRECOMBINE_TCI_YOY': None, 'EFFECT_TCI_BALANCE': None, 'EFFECT_TCI_BALANCE_YOY': None, 'TCI_OTHER': None, 'TCI_OTHER_YOY': None, 'TCI_BALANCE': None, 'TCI_BALANCE_YOY': None, 'ACF_END_INCOME': None, 'ACF_END_INCOME_YOY': None, 'OPINION_TYPE': None, 'INTEREST_NI': None, 'INTEREST_NI_YOY': None, 'FEE_COMMISSION_NI': None, 'FEE_COMMISSION_NI_YOY': None, 'OPERATE_INCOME_OTHER': None, 'OPERATE_INCOME_OTHER_YOY': None, 'OPERATE_INCOME_BALANCE': None, 'OPERATE_INCOME_BALANCE_YOY': None, 'OPERATE_EXPENSE': None, 'OPERATE_EXPENSE_YOY': None, 'BUSINESS_MANAGE_EXPENSE': None, 'BUSINESS_MANAGE_EXPENSE_YOY': None, 'OPERATE_EXPENSE_OTHER': None, 'OPERATE_EXPENSE_OTHER_YOY': None, 'OPERATE_EXPENSE_BALANCE': None, 'OPERATE_EXPENSE_BALANCE_YOY': None, 'OSOPINION_TYPE': None, 'AGENT_SECURITY_NI': None, 'SECURITY_UNDERWRITE_NI': None, 'ASSET_MANAGE_NI': None, 'FINANCE_ADVISER_NI': None, 'RECOMMEND_NI': None, 'FUND_MANAGE_NI': None, 'FUND_SALE_NI': None, 'BROKER_NI': None, 'COMMISSION_NI_OTHER': None, 'ASSETMANAGE_FEE_NI': None, 'BROKER_FEE_NI': None, 'INVESTBANK_FEE_NI': None, 'AGENT_SECURITY_NI_YOY': None, 'SECURITY_UNDERWRITE_NI_YOY': None, 'ASSET_MANAGE_NI_YOY': None, 'FINANCE_ADVISER_NI_YOY': None, 'RECOMMEND_NI_YOY': None, 'FUND_MANAGE_NI_YOY': None, 'FUND_SALE_NI_YOY': None, 'BROKER_NI_YOY': None, 'COMMISSION_NI_OTHER_YOY': None, 'ASSETMANAGE_FEE_NI_YOY': None, 'BROKER_FEE_NI_YOY': None, 'INVESTBANK_FEE_NI_YOY': None, 'INSURANCE_INCOME': None, 'REINSURE_INCOME': None, 'REINSURE_PREMIUM': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'EARNED_PREMIUM_BALANCE': None, 'BANK_INTEREST_NI': None, 'BANK_INTEREST_INCOME': None, 'BANK_INTEREST_EXPENSE': None, 'UNINSURANCE_CNI': None, 'UNINSURANCE_CI': None, 'UNINSURANCE_CE': None, 'FAIRVALUE_CHANGE': None, 'COMPENSATE_EXPENSE': None, 'AMORTIZE_COMPENSATE_EXPENSE': None, 'EXTRACT_INSURANCE_RESERVE': None, 'AMORTIZE_INSURANCE_RESERVE': None, 'AMORTIZE_REINSURE_EXPENSE': None, 'INSURANCE_INCOME_YOY': None, 'REINSURE_INCOME_YOY': None, 'REINSURE_PREMIUM_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'EARNED_PREMIUM_BALANCE_YOY': None, 'BANK_INTEREST_NI_YOY': None, 'BANK_INTEREST_INCOME_YOY': None, 'BANK_INTEREST_EXPENSE_YOY': None, 'UNINSURANCE_CNI_YOY': None, 'UNINSURANCE_CI_YOY': None, 'UNINSURANCE_CE_YOY': None, 'FAIRVALUE_CHANGE_YOY': None, 'COMPENSATE_EXPENSE_YOY': None, 'AMORTIZE_COMPENSATE_EXPENSE_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_REINSURE_EXPENSE_YOY': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-06-30', 'REPORT_TYPE': '中报', 'REPORT_DATE_NAME': '2026中报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-08-15', 'UPDATE_DATE': '2026-08-15', 'CURRENCY': 'CNY', 'TOTAL_OPERATE_INCOME': 92278072083.21, 'TOTAL_OPERATE_INCOME_YOY': 1.3000994756, 'OPERATE_INCOME': 90703260964.48, 'OPERATE_INCOME_YOY': 1.4698691541, 'INTEREST_INCOME': 1574811118.73, 'INTEREST_INCOME_YOY': -7.6036376251, 'EARNED_PREMIUM': None, 'EARNED_PREMIUM_YOY': None, 'FEE_COMMISSION_INCOME': None, 'FEE_COMMISSION_INCOME_YOY': None, 'OTHER_BUSINESS_INCOME': None, 'OTHER_BUSINESS_INCOME_YOY': None, 'TOI_OTHER': None, 'TOI_OTHER_YOY': None, 'TOTAL_OPERATE_COST': 30946044878.08, 'TOTAL_OPERATE_COST_YOY': 9.141923291, 'OPERATE_COST': 9473762565.88, 'OPERATE_COST_YOY': 21.8100086988, 'INTEREST_EXPENSE': 76587662.57, 'INTEREST_EXPENSE_YOY': -16.3947776718, 'FEE_COMMISSION_EXPENSE': 183088.17, 'FEE_COMMISSION_EXPENSE_YOY': 329.0858123956, 'RESEARCH_EXPENSE': 114926219.6, 'RESEARCH_EXPENSE_YOY': 55.5126054632, 'SURRENDER_VALUE': None, 'SURRENDER_VALUE_YOY': None, 'NET_COMPENSATE_EXPENSE': None, 'NET_COMPENSATE_EXPENSE_YOY': None, 'NET_CONTRACT_RESERVE': None, 'NET_CONTRACT_RESERVE_YOY': None, 'POLICY_BONUS_EXPENSE': None, 'POLICY_BONUS_EXPENSE_YOY': None, 'REINSURE_EXPENSE': None, 'REINSURE_EXPENSE_YOY': None, 'OTHER_BUSINESS_COST': None, 'OTHER_BUSINESS_COST_YOY': None, 'OPERATE_TAX_ADD': 14682159453.47, 'OPERATE_TAX_ADD_YOY': 5.3059422344, 'SALE_EXPENSE': 3206308341.53, 'SALE_EXPENSE_YOY': -1.6609484226, 'MANAGE_EXPENSE': 3635355263.82, 'MANAGE_EXPENSE_YOY': -1.606323704, 'ME_RESEARCH_EXPENSE': None, 'ME_RESEARCH_EXPENSE_YOY': None, 'FINANCE_EXPENSE': -243237716.96, 'FINANCE_EXPENSE_YOY': 50.0173884519, 'FE_INTEREST_EXPENSE': 21034591.16, 'FE_INTEREST_EXPENSE_YOY': 381.3825586787, 'FE_INTEREST_INCOME': 266574096.14, 'FE_INTEREST_INCOME_YOY': -45.9909149183, 'ASSET_IMPAIRMENT_LOSS': None, 'ASSET_IMPAIRMENT_LOSS_YOY': None, 'CREDIT_IMPAIRMENT_LOSS': None, 'CREDIT_IMPAIRMENT_LOSS_YOY': None, 'TOC_OTHER': None, 'TOC_OTHER_YOY': None, 'FAIRVALUE_CHANGE_INCOME': 22082651.62, 'FAIRVALUE_CHANGE_INCOME_YOY': 1156.1211628208, 'INVEST_INCOME': 1013870.58, 'INVEST_INCOME_YOY': 1613.6245300664, 'INVEST_JOINT_INCOME': 16912.87, 'INVEST_JOINT_INCOME_YOY': None, 'NET_EXPOSURE_INCOME': None, 'NET_EXPOSURE_INCOME_YOY': None, 'EXCHANGE_INCOME': None, 'EXCHANGE_INCOME_YOY': None, 'ASSET_DISPOSAL_INCOME': 139731.04, 'ASSET_DISPOSAL_INCOME_YOY': -72.7048069206, 'ASSET_IMPAIRMENT_INCOME': None, 'ASSET_IMPAIRMENT_INCOME_YOY': None, 'CREDIT_IMPAIRMENT_INCOME': 32473761.91, 'CREDIT_IMPAIRMENT_INCOME_YOY': 653.0394633834, 'OTHER_INCOME': 23554465.99, 'OTHER_INCOME_YOY': 4.6027823785, 'OPERATE_PROFIT_OTHER': None, 'OPERATE_PROFIT_OTHER_YOY': None, 'OPERATE_PROFIT_BALANCE': 0.0, 'OPERATE_PROFIT_BALANCE_YOY': None, 'OPERATE_PROFIT': 61411291686.27, 'OPERATE_PROFIT_YOY': -2.1629821473, 'NONBUSINESS_INCOME': 35315234.56, 'NONBUSINESS_INCOME_YOY': 8.9710699804, 'NONCURRENT_DISPOSAL_INCOME': None, 'NONCURRENT_DISPOSAL_INCOME_YOY': None, 'NONBUSINESS_EXPENSE': 8187743.54, 'NONBUSINESS_EXPENSE_YOY': -64.9804702116, 'NONCURRENT_DISPOSAL_LOSS': None, 'NONCURRENT_DISPOSAL_LOSS_YOY': None, 'EFFECT_TP_OTHER': None, 'EFFECT_TP_OTHER_YOY': None, 'TOTAL_PROFIT_BALANCE': 0.0, 'TOTAL_PROFIT_BALANCE_YOY': None, 'TOTAL_PROFIT': 61438419177.29, 'TOTAL_PROFIT_YOY': -2.1338392003, 'INCOME_TAX': 15405088610.51, 'INCOME_TAX_YOY': -2.4458419167, 'EFFECT_NETPROFIT_OTHER': None, 'EFFECT_NETPROFIT_OTHER_YOY': None, 'EFFECT_NETPROFIT_BALANCE': None, 'EFFECT_NETPROFIT_BALANCE_YOY': None, 'UNCONFIRM_INVEST_LOSS': None, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'NETPROFIT': 46033330566.78, 'NETPROFIT_YOY': -2.0289810922, 'PRECOMBINE_PROFIT': None, 'PRECOMBINE_PROFIT_YOY': None, 'CONTINUED_NETPROFIT': 46033330566.78, 'CONTINUED_NETPROFIT_YOY': -2.0289810922, 'DISCONTINUED_NETPROFIT': None, 'DISCONTINUED_NETPROFIT_YOY': None, 'PARENT_NETPROFIT': 44516880421.86, 'PARENT_NETPROFIT_YOY': -1.951594855, 'MINORITY_INTEREST': 1516450144.92, 'MINORITY_INTEREST_YOY': -4.2475337986, 'DEDUCT_PARENT_NETPROFIT': 44464207646.01, 'DEDUCT_PARENT_NETPROFIT_YOY': -2.0401738838, 'NETPROFIT_OTHER': None, 'NETPROFIT_OTHER_YOY': None, 'NETPROFIT_BALANCE': None, 'NETPROFIT_BALANCE_YOY': None, 'BASIC_EPS': 35.57, 'BASIC_EPS_YOY': -1.6860143726, 'DILUTED_EPS': 35.57, 'DILUTED_EPS_YOY': -1.6860143726, 'OTHER_COMPRE_INCOME': 27974688.63, 'OTHER_COMPRE_INCOME_YOY': 161.5704119926, 'PARENT_OCI': 11538418.03, 'PARENT_OCI_YOY': 7.8871260291, 'MINORITY_OCI': 16436270.6, 'MINORITY_OCI_YOY': None, 'PARENT_OCI_OTHER': None, 'PARENT_OCI_OTHER_YOY': None, 'PARENT_OCI_BALANCE': None, 'PARENT_OCI_BALANCE_YOY': None, 'UNABLE_OCI': None, 'UNABLE_OCI_YOY': None, 'CREDITRISK_FAIRVALUE_CHANGE': None, 'CREDITRISK_FAIRVALUE_CHANGE_YOY': None, 'OTHERRIGHT_FAIRVALUE_CHANGE': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_YOY': None, 'SETUP_PROFIT_CHANGE': None, 'SETUP_PROFIT_CHANGE_YOY': None, 'RIGHTLAW_UNABLE_OCI': None, 'RIGHTLAW_UNABLE_OCI_YOY': None, 'UNABLE_OCI_OTHER': None, 'UNABLE_OCI_OTHER_YOY': None, 'UNABLE_OCI_BALANCE': None, 'UNABLE_OCI_BALANCE_YOY': None, 'ABLE_OCI': 11538418.03, 'ABLE_OCI_YOY': 7.8871260291, 'RIGHTLAW_ABLE_OCI': None, 'RIGHTLAW_ABLE_OCI_YOY': None, 'AFA_FAIRVALUE_CHANGE': None, 'AFA_FAIRVALUE_CHANGE_YOY': None, 'HMI_AFA': None, 'HMI_AFA_YOY': None, 'CASHFLOW_HEDGE_VALID': None, 'CASHFLOW_HEDGE_VALID_YOY': None, 'CREDITOR_FAIRVALUE_CHANGE': 17107138.79, 'CREDITOR_FAIRVALUE_CHANGE_YOY': None, 'CREDITOR_IMPAIRMENT_RESERVE': None, 'CREDITOR_IMPAIRMENT_RESERVE_YOY': None, 'FINANCE_OCI_AMT': None, 'FINANCE_OCI_AMT_YOY': None, 'CONVERT_DIFF': -5568720.76, 'CONVERT_DIFF_YOY': -152.0689471375, 'ABLE_OCI_OTHER': None, 'ABLE_OCI_OTHER_YOY': None, 'ABLE_OCI_BALANCE': None, 'ABLE_OCI_BALANCE_YOY': None, 'OCI_OTHER': None, 'OCI_OTHER_YOY': None, 'OCI_BALANCE': None, 'OCI_BALANCE_YOY': None, 'TOTAL_COMPRE_INCOME': 46061305255.41, 'TOTAL_COMPRE_INCOME_YOY': -1.9917518052, 'PARENT_TCI': 44528418839.89, 'PARENT_TCI_YOY': -1.9492778402, 'MINORITY_TCI': 1532886415.52, 'MINORITY_TCI_YOY': -3.2097064422, 'PRECOMBINE_TCI': None, 'PRECOMBINE_TCI_YOY': None, 'EFFECT_TCI_BALANCE': None, 'EFFECT_TCI_BALANCE_YOY': None, 'TCI_OTHER': None, 'TCI_OTHER_YOY': None, 'TCI_BALANCE': None, 'TCI_BALANCE_YOY': None, 'ACF_END_INCOME': None, 'ACF_END_INCOME_YOY': None, 'OPINION_TYPE': None, 'INTEREST_NI': None, 'INTEREST_NI_YOY': None, 'FEE_COMMISSION_NI': None, 'FEE_COMMISSION_NI_YOY': None, 'OPERATE_INCOME_OTHER': None, 'OPERATE_INCOME_OTHER_YOY': None, 'OPERATE_INCOME_BALANCE': None, 'OPERATE_INCOME_BALANCE_YOY': None, 'OPERATE_EXPENSE': None, 'OPERATE_EXPENSE_YOY': None, 'BUSINESS_MANAGE_EXPENSE': None, 'BUSINESS_MANAGE_EXPENSE_YOY': None, 'OPERATE_EXPENSE_OTHER': None, 'OPERATE_EXPENSE_OTHER_YOY': None, 'OPERATE_EXPENSE_BALANCE': None, 'OPERATE_EXPENSE_BALANCE_YOY': None, 'OSOPINION_TYPE': None, 'AGENT_SECURITY_NI': None, 'SECURITY_UNDERWRITE_NI': None, 'ASSET_MANAGE_NI': None, 'FINANCE_ADVISER_NI': None, 'RECOMMEND_NI': None, 'FUND_MANAGE_NI': None, 'FUND_SALE_NI': None, 'BROKER_NI': None, 'COMMISSION_NI_OTHER': None, 'ASSETMANAGE_FEE_NI': None, 'BROKER_FEE_NI': None, 'INVESTBANK_FEE_NI': None, 'AGENT_SECURITY_NI_YOY': None, 'SECURITY_UNDERWRITE_NI_YOY': None, 'ASSET_MANAGE_NI_YOY': None, 'FINANCE_ADVISER_NI_YOY': None, 'RECOMMEND_NI_YOY': None, 'FUND_MANAGE_NI_YOY': None, 'FUND_SALE_NI_YOY': None, 'BROKER_NI_YOY': None, 'COMMISSION_NI_OTHER_YOY': None, 'ASSETMANAGE_FEE_NI_YOY': None, 'BROKER_FEE_NI_YOY': None, 'INVESTBANK_FEE_NI_YOY': None, 'INSURANCE_INCOME': None, 'REINSURE_INCOME': None, 'REINSURE_PREMIUM': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'EARNED_PREMIUM_BALANCE': None, 'BANK_INTEREST_NI': None, 'BANK_INTEREST_INCOME': None, 'BANK_INTEREST_EXPENSE': None, 'UNINSURANCE_CNI': None, 'UNINSURANCE_CI': None, 'UNINSURANCE_CE': None, 'FAIRVALUE_CHANGE': None, 'COMPENSATE_EXPENSE': None, 'AMORTIZE_COMPENSATE_EXPENSE': None, 'EXTRACT_INSURANCE_RESERVE': None, 'AMORTIZE_INSURANCE_RESERVE': None, 'AMORTIZE_REINSURE_EXPENSE': None, 'INSURANCE_INCOME_YOY': None, 'REINSURE_INCOME_YOY': None, 'REINSURE_PREMIUM_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'EARNED_PREMIUM_BALANCE_YOY': None, 'BANK_INTEREST_NI_YOY': None, 'BANK_INTEREST_INCOME_YOY': None, 'BANK_INTEREST_EXPENSE_YOY': None, 'UNINSURANCE_CNI_YOY': None, 'UNINSURANCE_CI_YOY': None, 'UNINSURANCE_CE_YOY': None, 'FAIRVALUE_CHANGE_YOY': None, 'COMPENSATE_EXPENSE_YOY': None, 'AMORTIZE_COMPENSATE_EXPENSE_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_REINSURE_EXPENSE_YOY': None}

完整利润表（yearly）
total: 6
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2025-12-31', 'REPORT_TYPE': '年报', 'REPORT_DATE_NAME': '2025年报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-04-17', 'UPDATE_DATE': '2026-04-17', 'CURRENCY': 'CNY', 'TOTAL_OPERATE_INCOME': 172054171890.91, 'TOTAL_OPERATE_INCOME_YOY': -1.2000971769, 'OPERATE_INCOME': 168838102514.79, 'OPERATE_INCOME_YOY': -1.2060035021, 'INTEREST_INCOME': 3216069376.12, 'INTEREST_INCOME_YOY': -0.8890304352, 'EARNED_PREMIUM': None, 'EARNED_PREMIUM_YOY': None, 'FEE_COMMISSION_INCOME': None, 'FEE_COMMISSION_INCOME_YOY': None, 'OTHER_BUSINESS_INCOME': None, 'OTHER_BUSINESS_INCOME_YOY': None, 'TOI_OTHER': None, 'TOI_OTHER_YOY': None, 'TOTAL_OPERATE_COST': 57370818034.33, 'TOTAL_OPERATE_COST_YOY': 5.2212751674, 'OPERATE_COST': 14892277570.91, 'OPERATE_COST_YOY': 7.997364756, 'INTEREST_EXPENSE': 175775959.12, 'INTEREST_EXPENSE_YOY': 67.2021632012, 'FEE_COMMISSION_EXPENSE': 103597.22, 'FEE_COMMISSION_EXPENSE_YOY': 10.1182346553, 'RESEARCH_EXPENSE': 190112246.58, 'RESEARCH_EXPENSE_YOY': -12.9424911683, 'SURRENDER_VALUE': None, 'SURRENDER_VALUE_YOY': None, 'NET_COMPENSATE_EXPENSE': None, 'NET_COMPENSATE_EXPENSE_YOY': None, 'NET_CONTRACT_RESERVE': None, 'NET_CONTRACT_RESERVE_YOY': None, 'POLICY_BONUS_EXPENSE': None, 'POLICY_BONUS_EXPENSE_YOY': None, 'REINSURE_EXPENSE': None, 'REINSURE_EXPENSE_YOY': None, 'OTHER_BUSINESS_COST': None, 'OTHER_BUSINESS_COST_YOY': None, 'OPERATE_TAX_ADD': 27354227684.88, 'OPERATE_TAX_ADD_YOY': 1.5897780688, 'SALE_EXPENSE': 7253499600.68, 'SALE_EXPENSE_YOY': 28.624111577, 'MANAGE_EXPENSE': 8320061659.66, 'MANAGE_EXPENSE_YOY': -10.6872670642, 'ME_RESEARCH_EXPENSE': None, 'ME_RESEARCH_EXPENSE_YOY': None, 'FINANCE_EXPENSE': -815240284.72, 'FINANCE_EXPENSE_YOY': 44.5497707487, 'FE_INTEREST_EXPENSE': 28734948.29, 'FE_INTEREST_EXPENSE_YOY': 98.5200273205, 'FE_INTEREST_INCOME': 842988240.6, 'FE_INTEREST_INCOME_YOY': -42.9253046755, 'ASSET_IMPAIRMENT_LOSS': None, 'ASSET_IMPAIRMENT_LOSS_YOY': None, 'CREDIT_IMPAIRMENT_LOSS': None, 'CREDIT_IMPAIRMENT_LOSS_YOY': None, 'TOC_OTHER': None, 'TOC_OTHER_YOY': None, 'FAIRVALUE_CHANGE_INCOME': 76162597.66, 'FAIRVALUE_CHANGE_INCOME_YOY': 24.8961839529, 'INVEST_INCOME': 561176.14, 'INVEST_INCOME_YOY': -93.8537215782, 'INVEST_JOINT_INCOME': 181873.67, 'INVEST_JOINT_INCOME_YOY': None, 'NET_EXPOSURE_INCOME': None, 'NET_EXPOSURE_INCOME_YOY': None, 'EXCHANGE_INCOME': None, 'EXCHANGE_INCOME_YOY': None, 'ASSET_DISPOSAL_INCOME': 3106625.19, 'ASSET_DISPOSAL_INCOME_YOY': 698.9221581833, 'ASSET_IMPAIRMENT_INCOME': None, 'ASSET_IMPAIRMENT_INCOME_YOY': None, 'CREDIT_IMPAIRMENT_INCOME': 17234379.37, 'CREDIT_IMPAIRMENT_INCOME_YOY': 174.1313495143, 'OTHER_INCOME': 28531529.3, 'OTHER_INCOME_YOY': 34.3958826444, 'OPERATE_PROFIT_OTHER': None, 'OPERATE_PROFIT_OTHER_YOY': None, 'OPERATE_PROFIT_BALANCE': 0.0, 'OPERATE_PROFIT_BALANCE_YOY': None, 'OPERATE_PROFIT': 114808950164.24, 'OPERATE_PROFIT_YOY': -4.0769380932, 'NONBUSINESS_INCOME': 74947039.7, 'NONBUSINESS_INCOME_YOY': 5.6535907959, 'NONCURRENT_DISPOSAL_INCOME': None, 'NONCURRENT_DISPOSAL_INCOME_YOY': None, 'NONBUSINESS_EXPENSE': 128635598.86, 'NONBUSINESS_EXPENSE_YOY': 6.3650586572, 'NONCURRENT_DISPOSAL_LOSS': None, 'NONCURRENT_DISPOSAL_LOSS_YOY': None, 'EFFECT_TP_OTHER': None, 'EFFECT_TP_OTHER_YOY': None, 'TOTAL_PROFIT_BALANCE': 0.0, 'TOTAL_PROFIT_BALANCE_YOY': None, 'TOTAL_PROFIT': 114755261605.08, 'TOTAL_PROFIT_YOY': -4.081724025, 'INCOME_TAX': 29444936771.41, 'INCOME_TAX_YOY': -2.834337526, 'EFFECT_NETPROFIT_OTHER': None, 'EFFECT_NETPROFIT_OTHER_YOY': None, 'EFFECT_NETPROFIT_BALANCE': None, 'EFFECT_NETPROFIT_BALANCE_YOY': None, 'UNCONFIRM_INVEST_LOSS': None, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'NETPROFIT': 85310324833.67, 'NETPROFIT_YOY': -4.5048586156, 'PRECOMBINE_PROFIT': None, 'PRECOMBINE_PROFIT_YOY': None, 'CONTINUED_NETPROFIT': 85310324833.67, 'CONTINUED_NETPROFIT_YOY': -4.5048586156, 'DISCONTINUED_NETPROFIT': None, 'DISCONTINUED_NETPROFIT_YOY': None, 'PARENT_NETPROFIT': 82320067101.68, 'PARENT_NETPROFIT_YOY': -4.5322548172, 'MINORITY_INTEREST': 2990257731.99, 'MINORITY_INTEREST_YOY': -3.7444331779, 'DEDUCT_PARENT_NETPROFIT': 82293107655.25, 'DEDUCT_PARENT_NETPROFIT_YOY': -4.5776401319, 'NETPROFIT_OTHER': None, 'NETPROFIT_OTHER_YOY': None, 'NETPROFIT_BALANCE': None, 'NETPROFIT_BALANCE_YOY': None, 'BASIC_EPS': 65.66, 'BASIC_EPS_YOY': -4.3414918415, 'DILUTED_EPS': 65.66, 'DILUTED_EPS_YOY': -4.3414918415, 'OTHER_COMPRE_INCOME': -74127.66, 'OTHER_COMPRE_INCOME_YOY': 98.0768526597, 'PARENT_OCI': 4137381.07, 'PARENT_OCI_YOY': 207.3390607592, 'MINORITY_OCI': -4211508.73, 'MINORITY_OCI_YOY': None, 'PARENT_OCI_OTHER': None, 'PARENT_OCI_OTHER_YOY': None, 'PARENT_OCI_BALANCE': None, 'PARENT_OCI_BALANCE_YOY': None, 'UNABLE_OCI': None, 'UNABLE_OCI_YOY': None, 'CREDITRISK_FAIRVALUE_CHANGE': None, 'CREDITRISK_FAIRVALUE_CHANGE_YOY': None, 'OTHERRIGHT_FAIRVALUE_CHANGE': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_YOY': None, 'SETUP_PROFIT_CHANGE': None, 'SETUP_PROFIT_CHANGE_YOY': None, 'RIGHTLAW_UNABLE_OCI': None, 'RIGHTLAW_UNABLE_OCI_YOY': None, 'UNABLE_OCI_OTHER': None, 'UNABLE_OCI_OTHER_YOY': None, 'UNABLE_OCI_BALANCE': None, 'UNABLE_OCI_BALANCE_YOY': None, 'ABLE_OCI': 4137381.07, 'ABLE_OCI_YOY': 207.3390607592, 'RIGHTLAW_ABLE_OCI': None, 'RIGHTLAW_ABLE_OCI_YOY': None, 'AFA_FAIRVALUE_CHANGE': None, 'AFA_FAIRVALUE_CHANGE_YOY': None, 'HMI_AFA': None, 'HMI_AFA_YOY': None, 'CASHFLOW_HEDGE_VALID': None, 'CASHFLOW_HEDGE_VALID_YOY': None, 'CREDITOR_FAIRVALUE_CHANGE': -4383407.05, 'CREDITOR_FAIRVALUE_CHANGE_YOY': None, 'CREDITOR_IMPAIRMENT_RESERVE': None, 'CREDITOR_IMPAIRMENT_RESERVE_YOY': None, 'FINANCE_OCI_AMT': None, 'FINANCE_OCI_AMT_YOY': None, 'CONVERT_DIFF': 8520788.12, 'CONVERT_DIFF_YOY': 321.0609509384, 'ABLE_OCI_OTHER': None, 'ABLE_OCI_OTHER_YOY': None, 'ABLE_OCI_BALANCE': None, 'ABLE_OCI_BALANCE_YOY': None, 'OCI_OTHER': None, 'OCI_OTHER_YOY': None, 'OCI_BALANCE': None, 'OCI_BALANCE_YOY': None, 'TOTAL_COMPRE_INCOME': 85310250706.01, 'TOTAL_COMPRE_INCOME_YOY': -4.5008211203, 'PARENT_TCI': 82324204482.75, 'PARENT_TCI_YOY': -4.5231887147, 'MINORITY_TCI': 2986046223.26, 'MINORITY_TCI_YOY': -3.8800004756, 'PRECOMBINE_TCI': None, 'PRECOMBINE_TCI_YOY': None, 'EFFECT_TCI_BALANCE': None, 'EFFECT_TCI_BALANCE_YOY': None, 'TCI_OTHER': None, 'TCI_OTHER_YOY': None, 'TCI_BALANCE': None, 'TCI_BALANCE_YOY': None, 'ACF_END_INCOME': None, 'ACF_END_INCOME_YOY': None, 'OPINION_TYPE': None, 'INTEREST_NI': None, 'INTEREST_NI_YOY': None, 'FEE_COMMISSION_NI': None, 'FEE_COMMISSION_NI_YOY': None, 'OPERATE_INCOME_OTHER': None, 'OPERATE_INCOME_OTHER_YOY': None, 'OPERATE_INCOME_BALANCE': None, 'OPERATE_INCOME_BALANCE_YOY': None, 'OPERATE_EXPENSE': None, 'OPERATE_EXPENSE_YOY': None, 'BUSINESS_MANAGE_EXPENSE': None, 'BUSINESS_MANAGE_EXPENSE_YOY': None, 'OPERATE_EXPENSE_OTHER': None, 'OPERATE_EXPENSE_OTHER_YOY': None, 'OPERATE_EXPENSE_BALANCE': None, 'OPERATE_EXPENSE_BALANCE_YOY': None, 'OSOPINION_TYPE': None, 'AGENT_SECURITY_NI': None, 'SECURITY_UNDERWRITE_NI': None, 'ASSET_MANAGE_NI': None, 'FINANCE_ADVISER_NI': None, 'RECOMMEND_NI': None, 'FUND_MANAGE_NI': None, 'FUND_SALE_NI': None, 'BROKER_NI': None, 'COMMISSION_NI_OTHER': None, 'ASSETMANAGE_FEE_NI': None, 'BROKER_FEE_NI': None, 'INVESTBANK_FEE_NI': None, 'AGENT_SECURITY_NI_YOY': None, 'SECURITY_UNDERWRITE_NI_YOY': None, 'ASSET_MANAGE_NI_YOY': None, 'FINANCE_ADVISER_NI_YOY': None, 'RECOMMEND_NI_YOY': None, 'FUND_MANAGE_NI_YOY': None, 'FUND_SALE_NI_YOY': None, 'BROKER_NI_YOY': None, 'COMMISSION_NI_OTHER_YOY': None, 'ASSETMANAGE_FEE_NI_YOY': None, 'BROKER_FEE_NI_YOY': None, 'INVESTBANK_FEE_NI_YOY': None, 'INSURANCE_INCOME': None, 'REINSURE_INCOME': None, 'REINSURE_PREMIUM': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'EARNED_PREMIUM_BALANCE': None, 'BANK_INTEREST_NI': None, 'BANK_INTEREST_INCOME': None, 'BANK_INTEREST_EXPENSE': None, 'UNINSURANCE_CNI': None, 'UNINSURANCE_CI': None, 'UNINSURANCE_CE': None, 'FAIRVALUE_CHANGE': None, 'COMPENSATE_EXPENSE': None, 'AMORTIZE_COMPENSATE_EXPENSE': None, 'EXTRACT_INSURANCE_RESERVE': None, 'AMORTIZE_INSURANCE_RESERVE': None, 'AMORTIZE_REINSURE_EXPENSE': None, 'INSURANCE_INCOME_YOY': None, 'REINSURE_INCOME_YOY': None, 'REINSURE_PREMIUM_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'EARNED_PREMIUM_BALANCE_YOY': None, 'BANK_INTEREST_NI_YOY': None, 'BANK_INTEREST_INCOME_YOY': None, 'BANK_INTEREST_EXPENSE_YOY': None, 'UNINSURANCE_CNI_YOY': None, 'UNINSURANCE_CI_YOY': None, 'UNINSURANCE_CE_YOY': None, 'FAIRVALUE_CHANGE_YOY': None, 'COMPENSATE_EXPENSE_YOY': None, 'AMORTIZE_COMPENSATE_EXPENSE_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_REINSURE_EXPENSE_YOY': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2024-12-31', 'REPORT_TYPE': '年报', 'REPORT_DATE_NAME': '2024年报', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2025-04-03', 'UPDATE_DATE': '2026-04-17', 'CURRENCY': 'CNY', 'TOTAL_OPERATE_INCOME': 174144069958.25, 'TOTAL_OPERATE_INCOME_YOY': 15.663979743, 'OPERATE_INCOME': 170899152276.34, 'OPERATE_INCOME_YOY': 15.7119512948, 'INTEREST_INCOME': 3244917681.91, 'INTEREST_INCOME_YOY': 13.1924867952, 'EARNED_PREMIUM': None, 'EARNED_PREMIUM_YOY': None, 'FEE_COMMISSION_INCOME': None, 'FEE_COMMISSION_INCOME_YOY': None, 'OTHER_BUSINESS_INCOME': None, 'OTHER_BUSINESS_INCOME_YOY': None, 'TOI_OTHER': None, 'TOI_OTHER_YOY': None, 'TOTAL_OPERATE_COST': 54523971452.57, 'TOTAL_OPERATE_COST_YOY': 16.1050654483, 'OPERATE_COST': 13789482367.98, 'OPERATE_COST_YOY': 16.1975575874, 'INTEREST_EXPENSE': 105127802.03, 'INTEREST_EXPENSE_YOY': -7.3764919081, 'FEE_COMMISSION_EXPENSE': 94078.17, 'FEE_COMMISSION_EXPENSE_YOY': 37.1830442075, 'RESEARCH_EXPENSE': 218375472.87, 'RESEARCH_EXPENSE_YOY': 38.7639790346, 'SURRENDER_VALUE': None, 'SURRENDER_VALUE_YOY': None, 'NET_COMPENSATE_EXPENSE': None, 'NET_COMPENSATE_EXPENSE_YOY': None, 'NET_CONTRACT_RESERVE': None, 'NET_CONTRACT_RESERVE_YOY': None, 'POLICY_BONUS_EXPENSE': None, 'POLICY_BONUS_EXPENSE_YOY': None, 'REINSURE_EXPENSE': None, 'REINSURE_EXPENSE_YOY': None, 'OTHER_BUSINESS_COST': None, 'OTHER_BUSINESS_COST_YOY': None, 'OPERATE_TAX_ADD': 26926161474.99, 'OPERATE_TAX_ADD_YOY': 21.1025836882, 'SALE_EXPENSE': 5639300059.49, 'SALE_EXPENSE_YOY': 21.3114395374, 'MANAGE_EXPENSE': 9315650060.38, 'MANAGE_EXPENSE_YOY': -4.2524682814, 'ME_RESEARCH_EXPENSE': None, 'ME_RESEARCH_EXPENSE_YOY': None, 'FINANCE_EXPENSE': -1470219863.34, 'FINANCE_EXPENSE_YOY': 17.8420328427, 'FE_INTEREST_EXPENSE': 14474584.09, 'FE_INTEREST_EXPENSE_YOY': 14.6535461379, 'FE_INTEREST_INCOME': 1476991223.18, 'FE_INTEREST_INCOME_YOY': -23.956661566, 'ASSET_IMPAIRMENT_LOSS': None, 'ASSET_IMPAIRMENT_LOSS_YOY': None, 'CREDIT_IMPAIRMENT_LOSS': None, 'CREDIT_IMPAIRMENT_LOSS_YOY': None, 'TOC_OTHER': None, 'TOC_OTHER_YOY': None, 'FAIRVALUE_CHANGE_INCOME': 60980724.35, 'FAIRVALUE_CHANGE_INCOME_YOY': 1834.6906681155, 'INVEST_INCOME': 9130340.37, 'INVEST_INCOME_YOY': -73.1665520337, 'INVEST_JOINT_INCOME': None, 'INVEST_JOINT_INCOME_YOY': None, 'NET_EXPOSURE_INCOME': None, 'NET_EXPOSURE_INCOME_YOY': None, 'EXCHANGE_INCOME': None, 'EXCHANGE_INCOME_YOY': None, 'ASSET_DISPOSAL_INCOME': 388852.05, 'ASSET_DISPOSAL_INCOME_YOY': 181.055260344, 'ASSET_IMPAIRMENT_INCOME': None, 'ASSET_IMPAIRMENT_INCOME_YOY': None, 'CREDIT_IMPAIRMENT_INCOME': -23248436.03, 'CREDIT_IMPAIRMENT_INCOME_YOY': -161.3880172256, 'OTHER_INCOME': 21229466.81, 'OTHER_INCOME_YOY': -38.7226321106, 'OPERATE_PROFIT_OTHER': None, 'OPERATE_PROFIT_OTHER_YOY': None, 'OPERATE_PROFIT_BALANCE': 0.0, 'OPERATE_PROFIT_BALANCE_YOY': None, 'OPERATE_PROFIT': 119688579453.23, 'OPERATE_PROFIT_YOY': 15.4084769615, 'NONBUSINESS_INCOME': 70936575.97, 'NONBUSINESS_INCOME_YOY': -18.2566752617, 'NONCURRENT_DISPOSAL_INCOME': None, 'NONCURRENT_DISPOSAL_INCOME_YOY': None, 'NONBUSINESS_EXPENSE': 120937834.74, 'NONBUSINESS_EXPENSE_YOY': -8.9879848091, 'NONCURRENT_DISPOSAL_LOSS': None, 'NONCURRENT_DISPOSAL_LOSS_YOY': None, 'EFFECT_TP_OTHER': None, 'EFFECT_TP_OTHER_YOY': None, 'TOTAL_PROFIT_BALANCE': 0.0, 'TOTAL_PROFIT_BALANCE_YOY': None, 'TOTAL_PROFIT': 119638578194.46, 'TOTAL_PROFIT_YOY': 15.411567568, 'INCOME_TAX': 30303850168.56, 'INCOME_TAX_YOY': 15.9242585565, 'EFFECT_NETPROFIT_OTHER': None, 'EFFECT_NETPROFIT_OTHER_YOY': None, 'EFFECT_NETPROFIT_BALANCE': None, 'EFFECT_NETPROFIT_BALANCE_YOY': None, 'UNCONFIRM_INVEST_LOSS': None, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'NETPROFIT': 89334728025.9, 'NETPROFIT_YOY': 15.2386826404, 'PRECOMBINE_PROFIT': None, 'PRECOMBINE_PROFIT_YOY': None, 'CONTINUED_NETPROFIT': 89334728025.9, 'CONTINUED_NETPROFIT_YOY': 15.2386826404, 'DISCONTINUED_NETPROFIT': None, 'DISCONTINUED_NETPROFIT_YOY': None, 'PARENT_NETPROFIT': 86228146421.62, 'PARENT_NETPROFIT_YOY': 15.3799661016, 'MINORITY_INTEREST': 3106581604.28, 'MINORITY_INTEREST_YOY': 11.4506829286, 'DEDUCT_PARENT_NETPROFIT': 86240905977.42, 'DEDUCT_PARENT_NETPROFIT_YOY': 15.3684915564, 'NETPROFIT_OTHER': None, 'NETPROFIT_OTHER_YOY': None, 'NETPROFIT_BALANCE': None, 'NETPROFIT_BALANCE_YOY': None, 'BASIC_EPS': 68.64, 'BASIC_EPS_YOY': 15.3807362582, 'DILUTED_EPS': 68.64, 'DILUTED_EPS_YOY': 15.3807362582, 'OTHER_COMPRE_INCOME': -3854497.18, 'OTHER_COMPRE_INCOME_YOY': -181.7465574409, 'PARENT_OCI': -3854497.18, 'PARENT_OCI_YOY': -181.7465574409, 'MINORITY_OCI': None, 'MINORITY_OCI_YOY': None, 'PARENT_OCI_OTHER': None, 'PARENT_OCI_OTHER_YOY': None, 'PARENT_OCI_BALANCE': None, 'PARENT_OCI_BALANCE_YOY': None, 'UNABLE_OCI': None, 'UNABLE_OCI_YOY': None, 'CREDITRISK_FAIRVALUE_CHANGE': None, 'CREDITRISK_FAIRVALUE_CHANGE_YOY': None, 'OTHERRIGHT_FAIRVALUE_CHANGE': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_YOY': None, 'SETUP_PROFIT_CHANGE': None, 'SETUP_PROFIT_CHANGE_YOY': None, 'RIGHTLAW_UNABLE_OCI': None, 'RIGHTLAW_UNABLE_OCI_YOY': None, 'UNABLE_OCI_OTHER': None, 'UNABLE_OCI_OTHER_YOY': None, 'UNABLE_OCI_BALANCE': None, 'UNABLE_OCI_BALANCE_YOY': None, 'ABLE_OCI': -3854497.18, 'ABLE_OCI_YOY': -181.7465574409, 'RIGHTLAW_ABLE_OCI': None, 'RIGHTLAW_ABLE_OCI_YOY': None, 'AFA_FAIRVALUE_CHANGE': None, 'AFA_FAIRVALUE_CHANGE_YOY': None, 'HMI_AFA': None, 'HMI_AFA_YOY': None, 'CASHFLOW_HEDGE_VALID': None, 'CASHFLOW_HEDGE_VALID_YOY': None, 'CREDITOR_FAIRVALUE_CHANGE': None, 'CREDITOR_FAIRVALUE_CHANGE_YOY': None, 'CREDITOR_IMPAIRMENT_RESERVE': None, 'CREDITOR_IMPAIRMENT_RESERVE_YOY': None, 'FINANCE_OCI_AMT': None, 'FINANCE_OCI_AMT_YOY': None, 'CONVERT_DIFF': -3854497.18, 'CONVERT_DIFF_YOY': -181.7465574409, 'ABLE_OCI_OTHER': None, 'ABLE_OCI_OTHER_YOY': None, 'ABLE_OCI_BALANCE': None, 'ABLE_OCI_BALANCE_YOY': None, 'OCI_OTHER': None, 'OCI_OTHER_YOY': None, 'OCI_BALANCE': None, 'OCI_BALANCE_YOY': None, 'TOTAL_COMPRE_INCOME': 89330873528.72, 'TOTAL_COMPRE_INCOME_YOY': 15.2267019044, 'PARENT_TCI': 86224291924.44, 'PARENT_TCI_YOY': 15.3675296273, 'MINORITY_TCI': 3106581604.28, 'MINORITY_TCI_YOY': 11.4506829286, 'PRECOMBINE_TCI': None, 'PRECOMBINE_TCI_YOY': None, 'EFFECT_TCI_BALANCE': None, 'EFFECT_TCI_BALANCE_YOY': None, 'TCI_OTHER': None, 'TCI_OTHER_YOY': None, 'TCI_BALANCE': None, 'TCI_BALANCE_YOY': None, 'ACF_END_INCOME': None, 'ACF_END_INCOME_YOY': None, 'OPINION_TYPE': None, 'INTEREST_NI': None, 'INTEREST_NI_YOY': None, 'FEE_COMMISSION_NI': None, 'FEE_COMMISSION_NI_YOY': None, 'OPERATE_INCOME_OTHER': None, 'OPERATE_INCOME_OTHER_YOY': None, 'OPERATE_INCOME_BALANCE': None, 'OPERATE_INCOME_BALANCE_YOY': None, 'OPERATE_EXPENSE': None, 'OPERATE_EXPENSE_YOY': None, 'BUSINESS_MANAGE_EXPENSE': None, 'BUSINESS_MANAGE_EXPENSE_YOY': None, 'OPERATE_EXPENSE_OTHER': None, 'OPERATE_EXPENSE_OTHER_YOY': None, 'OPERATE_EXPENSE_BALANCE': None, 'OPERATE_EXPENSE_BALANCE_YOY': None, 'OSOPINION_TYPE': None, 'AGENT_SECURITY_NI': None, 'SECURITY_UNDERWRITE_NI': None, 'ASSET_MANAGE_NI': None, 'FINANCE_ADVISER_NI': None, 'RECOMMEND_NI': None, 'FUND_MANAGE_NI': None, 'FUND_SALE_NI': None, 'BROKER_NI': None, 'COMMISSION_NI_OTHER': None, 'ASSETMANAGE_FEE_NI': None, 'BROKER_FEE_NI': None, 'INVESTBANK_FEE_NI': None, 'AGENT_SECURITY_NI_YOY': None, 'SECURITY_UNDERWRITE_NI_YOY': None, 'ASSET_MANAGE_NI_YOY': None, 'FINANCE_ADVISER_NI_YOY': None, 'RECOMMEND_NI_YOY': None, 'FUND_MANAGE_NI_YOY': None, 'FUND_SALE_NI_YOY': None, 'BROKER_NI_YOY': None, 'COMMISSION_NI_OTHER_YOY': None, 'ASSETMANAGE_FEE_NI_YOY': None, 'BROKER_FEE_NI_YOY': None, 'INVESTBANK_FEE_NI_YOY': None, 'INSURANCE_INCOME': None, 'REINSURE_INCOME': None, 'REINSURE_PREMIUM': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'EARNED_PREMIUM_BALANCE': None, 'BANK_INTEREST_NI': None, 'BANK_INTEREST_INCOME': None, 'BANK_INTEREST_EXPENSE': None, 'UNINSURANCE_CNI': None, 'UNINSURANCE_CI': None, 'UNINSURANCE_CE': None, 'FAIRVALUE_CHANGE': None, 'COMPENSATE_EXPENSE': None, 'AMORTIZE_COMPENSATE_EXPENSE': None, 'EXTRACT_INSURANCE_RESERVE': None, 'AMORTIZE_INSURANCE_RESERVE': None, 'AMORTIZE_REINSURE_EXPENSE': None, 'INSURANCE_INCOME_YOY': None, 'REINSURE_INCOME_YOY': None, 'REINSURE_PREMIUM_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'EARNED_PREMIUM_BALANCE_YOY': None, 'BANK_INTEREST_NI_YOY': None, 'BANK_INTEREST_INCOME_YOY': None, 'BANK_INTEREST_EXPENSE_YOY': None, 'UNINSURANCE_CNI_YOY': None, 'UNINSURANCE_CI_YOY': None, 'UNINSURANCE_CE_YOY': None, 'FAIRVALUE_CHANGE_YOY': None, 'COMPENSATE_EXPENSE_YOY': None, 'AMORTIZE_COMPENSATE_EXPENSE_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_REINSURE_EXPENSE_YOY': None}

完整利润表（quarterly）
total: 7
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-09-30', 'REPORT_TYPE': '三季度', 'REPORT_DATE_NAME': '2026三季度', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-10-31', 'UPDATE_DATE': '2026-10-31', 'CURRENCY': 'CNY', 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'TOTAL_OPERATE_INCOME': 41005580425.74, 'TOTAL_OPERATE_INCOME_QOQ': 9.1294907469, 'OPERATE_INCOME': 40267482684.56, 'OPERATE_INCOME_QOQ': 9.440324822337, 'INTEREST_INCOME': 738097741.18, 'INTEREST_INCOME_QOQ': -5.511509985232, 'EARNED_PREMIUM': None, 'EARNED_PREMIUM_QOQ': None, 'FEE_COMMISSION_INCOME': None, 'FEE_COMMISSION_INCOME_QOQ': None, 'OTHER_BUSINESS_INCOME': None, 'OTHER_BUSINESS_INCOME_QOQ': None, 'TOI_OTHER': None, 'TOI_OTHER_QOQ': None, 'TOTAL_OPERATE_COST': 13540873942.13, 'TOTAL_OPERATE_COST_QOQ': -1.548278153168, 'OPERATE_COST': 4171956367.02, 'OPERATE_COST_QOQ': 5.53810153406, 'INTEREST_EXPENSE': 54452448.09, 'INTEREST_EXPENSE_QOQ': 52.72126357904, 'FEE_COMMISSION_EXPENSE': 33113.64, 'FEE_COMMISSION_EXPENSE_QOQ': -48.911310310928, 'RESEARCH_EXPENSE': 32726222.72, 'RESEARCH_EXPENSE_QOQ': -41.156286323409, 'SURRENDER_VALUE': None, 'SURRENDER_VALUE_QOQ': None, 'NET_COMPENSATE_EXPENSE': None, 'NET_COMPENSATE_EXPENSE_QOQ': None, 'NET_CONTRACT_RESERVE': None, 'NET_CONTRACT_RESERVE_QOQ': None, 'POLICY_BONUS_EXPENSE': None, 'POLICY_BONUS_EXPENSE_QOQ': None, 'REINSURE_EXPENSE': None, 'REINSURE_EXPENSE_QOQ': None, 'OTHER_BUSINESS_COST': None, 'OTHER_BUSINESS_COST_QOQ': None, 'OPERATE_TAX_ADD': 6093856275.29, 'OPERATE_TAX_ADD_QOQ': -5.591167574917, 'SALE_EXPENSE': 1624320495.25, 'SALE_EXPENSE_QOQ': 1.485552717644, 'MANAGE_EXPENSE': 1687267114.0, 'MANAGE_EXPENSE_QOQ': -5.294383668183, 'ME_RESEARCH_EXPENSE': None, 'ME_RESEARCH_EXPENSE_QOQ': None, 'FINANCE_EXPENSE': -123738093.88, 'FINANCE_EXPENSE_QOQ': 2.900542257568, 'FE_INTEREST_EXPENSE': 10878041.96, 'FE_INTEREST_EXPENSE_QOQ': 91.924875466413, 'FE_INTEREST_INCOME': 135527905.37, 'FE_INTEREST_INCOME_QOQ': 2.125380769965, 'ASSET_IMPAIRMENT_LOSS': None, 'ASSET_IMPAIRMENT_LOSS_QOQ': None, 'CREDIT_IMPAIRMENT_LOSS': None, 'CREDIT_IMPAIRMENT_LOSS_QOQ': None, 'OTHER_INCOME': 7930396.0, 'OTHER_INCOME_QOQ': -61.472015819016, 'TOC_OTHER': None, 'TOC_OTHER_QOQ': None, 'INVEST_INCOME': -782922.97, 'INVEST_INCOME_QOQ': -235.163575843696, 'INVEST_JOINT_INCOME': -782922.97, 'INVEST_JOINT_INCOME_QOQ': -1012.813222715733, 'ACF_END_INCOME': None, 'ACF_END_INCOME_QOQ': None, 'EXCHANGE_INCOME': None, 'EXCHANGE_INCOME_QOQ': None, 'NET_EXPOSURE_INCOME': None, 'NET_EXPOSURE_INCOME_QOQ': None, 'FAIRVALUE_CHANGE_INCOME': 98770759.74, 'FAIRVALUE_CHANGE_INCOME_QOQ': 292.57591069353, 'ASSET_DISPOSAL_INCOME': 265829.59, 'ASSET_DISPOSAL_INCOME_QOQ': 2751.774543933144, 'CREDIT_IMPAIRMENT_INCOME': -2335974.45, 'CREDIT_IMPAIRMENT_INCOME_QOQ': -135.324167312299, 'ASSET_IMPAIRMENT_INCOME': None, 'ASSET_IMPAIRMENT_INCOME_QOQ': None, 'OPERATE_PROFIT': 27568554571.52, 'OPERATE_PROFIT_QOQ': 15.473853483655, 'NONBUSINESS_INCOME': 11790163.78, 'NONBUSINESS_INCOME_QOQ': -58.711408322336, 'NONCURRENT_DISPOSAL_INCOME': None, 'NONCURRENT_DISPOSAL_INCOME_QOQ': None, 'NONBUSINESS_EXPENSE': 1101940.96, 'NONBUSINESS_EXPENSE_QOQ': -85.631167455843, 'NONCURRENT_DISPOSAL_LOSS': None, 'NONCURRENT_DISPOSAL_LOSS_QOQ': None, 'OPERATE_PROFIT_OTHER': None, 'OPERATE_PROFIT_OTHER_QOQ': None, 'OPERATE_PROFIT_BALANCE': None, 'OPERATE_PROFIT_BALANCE_QOQ': None, 'TOTAL_PROFIT': 27579242794.34, 'TOTAL_PROFIT_QOQ': 15.417648558386, 'EFFECT_TP_OTHER': None, 'EFFECT_TP_OTHER_QOQ': None, 'TOTAL_PROFIT_BALANCE': None, 'TOTAL_PROFIT_BALANCE_QOQ': None, 'INCOME_TAX': 6895430143.08, 'INCOME_TAX_QOQ': 14.624466101978, 'NETPROFIT': 20683812651.26, 'NETPROFIT_QOQ': 15.68451980847, 'CONTINUED_NETPROFIT': 20683812651.26, 'CONTINUED_NETPROFIT_QOQ': 15.68451980847, 'DISCONTINUED_NETPROFIT': None, 'DISCONTINUED_NETPROFIT_QOQ': None, 'NETPROFIT_OTHER': None, 'NETPROFIT_OTHER_QOQ': None, 'NETPROFIT_BALANCE': None, 'NETPROFIT_BALANCE_QOQ': None, 'EFFECT_NETPROFIT_OTHER': None, 'EFFECT_NETPROFIT_OTHER_QOQ': None, 'EFFECT_NETPROFIT_BALANCE': None, 'EFFECT_NETPROFIT_BALANCE_QOQ': None, 'UNCONFIRM_INVEST_LOSS': None, 'UNCONFIRM_INVEST_LOSS_QOQ': None, 'MINORITY_INTEREST': 733267091.17, 'MINORITY_INTEREST_QOQ': 21.174825786905, 'PARENT_NETPROFIT': 19950545560.09, 'PARENT_NETPROFIT_QOQ': 15.49219106977, 'BASIC_EPS': 15.96, 'BASIC_EPS_QOQ': 15.568428674873, 'DILUTED_EPS': 15.96, 'DILUTED_EPS_QOQ': 15.568428674873, 'UNABLE_OCI': None, 'UNABLE_OCI_QOQ': None, 'CREDITRISK_FAIRVALUE_CHANGE': None, 'CREDITRISK_FAIRVALUE_CHANGE_QOQ': None, 'OTHERRIGHT_FAIRVALUE_CHANGE': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_QOQ': None, 'SETUP_PROFIT_CHANGE': None, 'SETUP_PROFIT_CHANGE_QOQ': None, 'RIGHTLAW_UNABLE_OCI': None, 'RIGHTLAW_UNABLE_OCI_QOQ': None, 'UNABLE_OCI_OTHER': None, 'UNABLE_OCI_OTHER_QOQ': None, 'UNABLE_OCI_BALANCE': None, 'UNABLE_OCI_BALANCE_QOQ': None, 'ABLE_OCI': 600562.04, 'ABLE_OCI_QOQ': -89.555941845116, 'RIGHTLAW_ABLE_OCI': None, 'RIGHTLAW_ABLE_OCI_QOQ': None, 'AFA_FAIRVALUE_CHANGE': None, 'AFA_FAIRVALUE_CHANGE_QOQ': None, 'HMI_AFA': None, 'HMI_AFA_QOQ': None, 'CASHFLOW_HEDGE_VALID': None, 'CASHFLOW_HEDGE_VALID_QOQ': None, 'CREDITOR_FAIRVALUE_CHANGE': 2269266.3, 'CREDITOR_FAIRVALUE_CHANGE_QOQ': -70.324241384811, 'CREDITOR_IMPAIRMENT_RESERVE': None, 'CREDITOR_IMPAIRMENT_RESERVE_QOQ': None, 'FINANCE_OCI_AMT': None, 'FINANCE_OCI_AMT_QOQ': None, 'CONVERT_DIFF': -1668704.26, 'CONVERT_DIFF_QOQ': 12.015734311501, 'ABLE_OCI_OTHER': None, 'ABLE_OCI_OTHER_QOQ': None, 'ABLE_OCI_BALANCE': None, 'ABLE_OCI_BALANCE_QOQ': None, 'OCI_OTHER': None, 'OCI_OTHER_QOQ': None, 'OCI_BALANCE': None, 'OCI_BALANCE_QOQ': None, 'OTHER_COMPRE_INCOME': 2780837.5, 'OTHER_COMPRE_INCOME_QOQ': -78.767802053703, 'PARENT_OCI': 600562.04, 'PARENT_OCI_QOQ': -89.555941845116, 'MINORITY_OCI': 2180275.46, 'MINORITY_OCI_QOQ': -70.324241466287, 'PARENT_OCI_OTHER': None, 'PARENT_OCI_OTHER_QOQ': None, 'PARENT_OCI_BALANCE': None, 'PARENT_OCI_BALANCE_QOQ': None, 'TOTAL_COMPRE_INCOME': 20686593488.76, 'TOTAL_COMPRE_INCOME_QOQ': 15.615381311992, 'PARENT_TCI': 19951146122.13, 'PARENT_TCI_QOQ': 15.457234385219, 'MINORITY_TCI': 735447366.63, 'MINORITY_TCI_QOQ': 20.077247938747, 'EFFECT_TCI_BALANCE': None, 'EFFECT_TCI_BALANCE_QOQ': None, 'TCI_OTHER': None, 'TCI_OTHER_QOQ': None, 'TCI_BALANCE': None, 'TCI_BALANCE_QOQ': None, 'PRECOMBINE_PROFIT': None, 'PRECOMBINE_PROFIT_QOQ': None, 'PRECOMBINE_TCI': None, 'PRECOMBINE_TCI_QOQ': None, 'DEDUCT_PARENT_NETPROFIT': 19860616953.17, 'DEDUCT_PARENT_NETPROFIT_QOQ': 15.306319393971, 'TOTAL_OPERATE_INCOME_YOY': 3.002887537637, 'OPERATE_INCOME_YOY': 3.079865262784, 'INTEREST_INCOME_YOY': -1.02927996114, 'EARNED_PREMIUM_YOY': None, 'FEE_COMMISSION_INCOME_YOY': None, 'OTHER_BUSINESS_INCOME_YOY': None, 'TOI_OTHER_YOY': None, 'TOTAL_OPERATE_COST_YOY': 3.585229253609, 'OPERATE_COST_YOY': 22.471147775757, 'INTEREST_EXPENSE_YOY': 22.641033458052, 'FEE_COMMISSION_EXPENSE_YOY': 153.084989299908, 'RESEARCH_EXPENSE_YOY': -16.482982360266, 'SURRENDER_VALUE_YOY': None, 'NET_COMPENSATE_EXPENSE_YOY': None, 'NET_CONTRACT_RESERVE_YOY': None, 'POLICY_BONUS_EXPENSE_YOY': None, 'REINSURE_EXPENSE_YOY': None, 'OTHER_BUSINESS_COST_YOY': None, 'OPERATE_TAX_ADD_YOY': -9.092013593947, 'SALE_EXPENSE_YOY': 33.33673377992, 'MANAGE_EXPENSE_YOY': -6.712763768073, 'ME_RESEARCH_EXPENSE_YOY': None, 'FINANCE_EXPENSE_YOY': 16.441600717569, 'FE_INTEREST_EXPENSE_YOY': 409.27926414552, 'FE_INTEREST_INCOME_YOY': -10.359433756001, 'ASSET_IMPAIRMENT_LOSS_YOY': None, 'CREDIT_IMPAIRMENT_LOSS_YOY': None, 'OTHER_INCOME_YOY': 309.769305303853, 'TOC_OTHER_YOY': None, 'INVEST_INCOME_YOY': None, 'INVEST_JOINT_INCOME_YOY': None, 'ACF_END_INCOME_YOY': None, 'EXCHANGE_INCOME_YOY': None, 'NET_EXPOSURE_INCOME_YOY': None, 'FAIRVALUE_CHANGE_INCOME_YOY': 1800.16538487514, 'ASSET_DISPOSAL_INCOME_YOY': None, 'CREDIT_IMPAIRMENT_INCOME_YOY': 90.400296824425, 'ASSET_IMPAIRMENT_INCOME_YOY': None, 'OPERATE_PROFIT_YOY': 3.172943474521, 'NONBUSINESS_INCOME_YOY': 55.910269662835, 'NONCURRENT_DISPOSAL_INCOME_YOY': None, 'NONBUSINESS_EXPENSE_YOY': -98.928486292392, 'NONCURRENT_DISPOSAL_LOSS_YOY': None, 'OPERATE_PROFIT_OTHER_YOY': None, 'OPERATE_PROFIT_BALANCE_YOY': None, 'TOTAL_PROFIT_YOY': 3.582284365518, 'EFFECT_TP_OTHER_YOY': None, 'TOTAL_PROFIT_BALANCE_YOY': None, 'INCOME_TAX_YOY': 2.71266290815, 'NETPROFIT_YOY': 3.875474969809, 'CONTINUED_NETPROFIT_YOY': 3.875474969809, 'DISCONTINUED_NETPROFIT_YOY': None, 'NETPROFIT_OTHER_YOY': None, 'NETPROFIT_BALANCE_YOY': None, 'EFFECT_NETPROFIT_OTHER_YOY': None, 'EFFECT_NETPROFIT_BALANCE_YOY': None, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'MINORITY_INTEREST_YOY': 6.527047859621, 'PARENT_NETPROFIT_YOY': 3.780531087717, 'BASIC_EPS_YOY': 3.973941368078, 'DILUTED_EPS_YOY': 3.973941368078, 'UNABLE_OCI_YOY': None, 'CREDITRISK_FAIRVALUE_CHANGE_YOY': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_YOY': None, 'SETUP_PROFIT_CHANGE_YOY': None, 'RIGHTLAW_UNABLE_OCI_YOY': None, 'UNABLE_OCI_OTHER_YOY': None, 'UNABLE_OCI_BALANCE_YOY': None, 'ABLE_OCI_YOY': 132.747528482254, 'RIGHTLAW_ABLE_OCI_YOY': None, 'AFA_FAIRVALUE_CHANGE_YOY': None, 'HMI_AFA_YOY': None, 'CASHFLOW_HEDGE_VALID_YOY': None, 'CREDITOR_FAIRVALUE_CHANGE_YOY': None, 'CREDITOR_IMPAIRMENT_RESERVE_YOY': None, 'FINANCE_OCI_AMT_YOY': None, 'CONVERT_DIFF_YOY': -84.751279266761, 'ABLE_OCI_OTHER_YOY': None, 'ABLE_OCI_BALANCE_YOY': None, 'OCI_OTHER_YOY': None, 'OCI_BALANCE_YOY': None, 'OTHER_COMPRE_INCOME_YOY': 201.932500964713, 'PARENT_OCI_YOY': 132.747528482254, 'MINORITY_OCI_YOY': None, 'PARENT_OCI_OTHER_YOY': None, 'PARENT_OCI_BALANCE_YOY': None, 'TOTAL_COMPRE_INCOME_YOY': 3.903676135871, 'PARENT_TCI_YOY': 3.793556869936, 'MINORITY_TCI_YOY': 6.982770548289, 'EFFECT_TCI_BALANCE_YOY': None, 'TCI_OTHER_YOY': None, 'TCI_BALANCE_YOY': None, 'PRECOMBINE_PROFIT_YOY': None, 'PRECOMBINE_TCI_YOY': None, 'DEDUCT_PARENT_NETPROFIT_YOY': 2.956128788848, 'INTEREST_NI': None, 'FEE_COMMISSION_NI': None, 'OPERATE_INCOME_OTHER': None, 'OPERATE_INCOME_BALANCE': None, 'OPERATE_EXPENSE': None, 'BUSINESS_MANAGE_EXPENSE': None, 'OPERATE_EXPENSE_OTHER': None, 'OPERATE_EXPENSE_BALANCE': None, 'INTEREST_NI_QOQ': None, 'FEE_COMMISSION_NI_QOQ': None, 'OPERATE_INCOME_OTHER_QOQ': None, 'OPERATE_INCOME_BALANCE_QOQ': None, 'OPERATE_EXPENSE_QOQ': None, 'BUSINESS_MANAGE_EXPENSE_QOQ': None, 'OPERATE_EXPENSE_OTHER_QOQ': None, 'OPERATE_EXPENSE_BALANCE_QOQ': None, 'INTEREST_NI_YOY': None, 'FEE_COMMISSION_NI_YOY': None, 'OPERATE_INCOME_OTHER_YOY': None, 'OPERATE_INCOME_BALANCE_YOY': None, 'OPERATE_EXPENSE_YOY': None, 'BUSINESS_MANAGE_EXPENSE_YOY': None, 'OPERATE_EXPENSE_OTHER_YOY': None, 'OPERATE_EXPENSE_BALANCE_YOY': None, 'AGENT_SECURITY_NI': None, 'SECURITY_UNDERWRITE_NI': None, 'ASSET_MANAGE_NI': None, 'FINANCE_ADVISER_NI': None, 'RECOMMEND_NI': None, 'FUND_MANAGE_NI': None, 'FUND_SALE_NI': None, 'BROKER_NI': None, 'COMMISSION_NI_OTHER': None, 'AGENT_SECURITY_NI_QOQ': None, 'SECURITY_UNDERWRITE_NI_QOQ': None, 'ASSET_MANAGE_NI_QOQ': None, 'FINANCE_ADVISER_NI_QOQ': None, 'RECOMMEND_NI_QOQ': None, 'FUND_MANAGE_NI_QOQ': None, 'FUND_SALE_NI_QOQ': None, 'BROKER_NI_QOQ': None, 'COMMISSION_NI_OTHER_QOQ': None, 'AGENT_SECURITY_NI_YOY': None, 'SECURITY_UNDERWRITE_NI_YOY': None, 'ASSET_MANAGE_NI_YOY': None, 'FINANCE_ADVISER_NI_YOY': None, 'RECOMMEND_NI_YOY': None, 'FUND_MANAGE_NI_YOY': None, 'FUND_SALE_NI_YOY': None, 'BROKER_NI_YOY': None, 'COMMISSION_NI_OTHER_YOY': None, 'INSURANCE_INCOME': None, 'INSURANCE_INCOME_QOQ': None, 'REINSURE_INCOME': None, 'REINSURE_INCOME_QOQ': None, 'REINSURE_PREMIUM': None, 'REINSURE_PREMIUM_QOQ': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE_QOQ': None, 'EARNED_PREMIUM_BALANCE': None, 'EARNED_PREMIUM_BALANCE_QOQ': None, 'BANK_INTEREST_NI': None, 'BANK_INTEREST_NI_QOQ': None, 'BANK_INTEREST_INCOME': None, 'BANK_INTEREST_INCOME_QOQ': None, 'BANK_INTEREST_EXPENSE': None, 'BANK_INTEREST_EXPENSE_QOQ': None, 'UNINSURANCE_CNI': None, 'UNINSURANCE_CNI_QOQ': None, 'UNINSURANCE_CI': None, 'UNINSURANCE_CI_QOQ': None, 'UNINSURANCE_CE': None, 'UNINSURANCE_CE_QOQ': None, 'FAIRVALUE_CHANGE': None, 'FAIRVALUE_CHANGE_QOQ': None, 'COMPENSATE_EXPENSE': None, 'COMPENSATE_EXPENSE_QOQ': None, 'AMORTIZE_COMPENSATE_EXPENSE': None, 'AMORTIZE_COMPENSATE_EXPENSE_QOQ': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_INSURANCE_RESERVE_QOQ': None, 'AMORTIZE_INSURANCE_RESERVE': None, 'AMORTIZE_INSURANCE_RESERVE_QOQ': None, 'AMORTIZE_REINSURE_EXPENSE': None, 'AMORTIZE_REINSURE_EXPENSE_QOQ': None, 'INSURANCE_INCOME_YOY': None, 'REINSURE_INCOME_YOY': None, 'REINSURE_PREMIUM_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'EARNED_PREMIUM_BALANCE_YOY': None, 'BANK_INTEREST_NI_YOY': None, 'BANK_INTEREST_INCOME_YOY': None, 'BANK_INTEREST_EXPENSE_YOY': None, 'UNINSURANCE_CNI_YOY': None, 'UNINSURANCE_CI_YOY': None, 'UNINSURANCE_CE_YOY': None, 'FAIRVALUE_CHANGE_YOY': None, 'COMPENSATE_EXPENSE_YOY': None, 'AMORTIZE_COMPENSATE_EXPENSE_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_REINSURE_EXPENSE_YOY': None}
{'SECUCODE': '600519.SH', 'SECURITY_CODE': '600519', 'SECURITY_NAME_ABBR': '贵州茅台', 'ORG_CODE': '10002602', 'ORG_TYPE': '通用', 'REPORT_DATE': '2026-06-30', 'REPORT_TYPE': '二季度', 'REPORT_DATE_NAME': '2026二季度', 'SECURITY_TYPE_CODE': '058001001', 'NOTICE_DATE': '2026-08-15', 'UPDATE_DATE': '2026-08-15', 'CURRENCY': 'CNY', 'OPINION_TYPE': None, 'OSOPINION_TYPE': None, 'TOTAL_OPERATE_INCOME': 37575159697.98, 'TOTAL_OPERATE_INCOME_QOQ': -31.310495073155, 'OPERATE_INCOME': 36794008743.97, 'OPERATE_INCOME_QOQ': -31.748248717181, 'INTEREST_INCOME': 781150954.01, 'INTEREST_INCOME_QOQ': -1.57614193909, 'EARNED_PREMIUM': None, 'EARNED_PREMIUM_QOQ': None, 'FEE_COMMISSION_INCOME': None, 'FEE_COMMISSION_INCOME_QOQ': None, 'OTHER_BUSINESS_INCOME': None, 'OTHER_BUSINESS_INCOME_QOQ': None, 'TOI_OTHER': None, 'TOI_OTHER_QOQ': None, 'TOTAL_OPERATE_COST': 13753821353.37, 'TOTAL_OPERATE_COST_QOQ': -19.999752599762, 'OPERATE_COST': 3953033365.56, 'OPERATE_COST_QOQ': -28.396535636436, 'INTEREST_EXPENSE': 35654791.49, 'INTEREST_EXPENSE_QOQ': -12.894476861113, 'FEE_COMMISSION_EXPENSE': 64815.99, 'FEE_COMMISSION_EXPENSE_QOQ': -45.19760268222, 'RESEARCH_EXPENSE': 55615495.14, 'RESEARCH_EXPENSE_QOQ': -6.23028862595, 'SURRENDER_VALUE': None, 'SURRENDER_VALUE_QOQ': None, 'NET_COMPENSATE_EXPENSE': None, 'NET_COMPENSATE_EXPENSE_QOQ': None, 'NET_CONTRACT_RESERVE': None, 'NET_CONTRACT_RESERVE_QOQ': None, 'POLICY_BONUS_EXPENSE': None, 'POLICY_BONUS_EXPENSE_QOQ': None, 'REINSURE_EXPENSE': None, 'REINSURE_EXPENSE_QOQ': None, 'OTHER_BUSINESS_COST': None, 'OTHER_BUSINESS_COST_QOQ': None, 'OPERATE_TAX_ADD': 6454752292.51, 'OPERATE_TAX_ADD_QOQ': -21.545729216629, 'SALE_EXPENSE': 1600543576.65, 'SALE_EXPENSE_QOQ': -0.325152746168, 'MANAGE_EXPENSE': 1781591398.01, 'MANAGE_EXPENSE_QOQ': -3.893293484198, 'ME_RESEARCH_EXPENSE': None, 'ME_RESEARCH_EXPENSE_QOQ': None, 'FINANCE_EXPENSE': -127434381.98, 'FINANCE_EXPENSE_QOQ': -10.043792781968, 'FE_INTEREST_EXPENSE': 5667864.54, 'FE_INTEREST_EXPENSE_QOQ': -63.115992884111, 'FE_INTEREST_INCOME': 132707368.48, 'FE_INTEREST_INCOME_QOQ': -0.866054769744, 'ASSET_IMPAIRMENT_LOSS': None, 'ASSET_IMPAIRMENT_LOSS_QOQ': None, 'CREDIT_IMPAIRMENT_LOSS': None, 'CREDIT_IMPAIRMENT_LOSS_QOQ': None, 'OTHER_INCOME': 20583469.83, 'OTHER_INCOME_QOQ': 592.813747359404, 'TOC_OTHER': None, 'TOC_OTHER_QOQ': None, 'INVEST_INCOME': 579241.09, 'INVEST_INCOME_QOQ': 33.272385635867, 'INVEST_JOINT_INCOME': -70355.29, 'INVEST_JOINT_INCOME_QOQ': -180.619655553641, 'ACF_END_INCOME': None, 'ACF_END_INCOME_QOQ': None, 'EXCHANGE_INCOME': None, 'EXCHANGE_INCOME_QOQ': None, 'NET_EXPOSURE_INCOME': None, 'NET_EXPOSURE_INCOME_QOQ': None, 'FAIRVALUE_CHANGE_INCOME': 25159658.82, 'FAIRVALUE_CHANGE_INCOME_QOQ': 917.666556646341, 'ASSET_DISPOSAL_INCOME': 9321.55, 'ASSET_DISPOSAL_INCOME_QOQ': -92.852092282548, 'CREDIT_IMPAIRMENT_INCOME': 6612963.95, 'CREDIT_IMPAIRMENT_INCOME_QOQ': -74.428616007021, 'ASSET_IMPAIRMENT_INCOME': None, 'ASSET_IMPAIRMENT_INCOME_QOQ': None, 'OPERATE_PROFIT': 23874282999.85, 'OPERATE_PROFIT_QOQ': -36.398014025856, 'NONBUSINESS_INCOME': 28555499.96, 'NONBUSINESS_INCOME_QOQ': 322.435223418387, 'NONCURRENT_DISPOSAL_INCOME': None, 'NONCURRENT_DISPOSAL_INCOME_QOQ': None, 'NONBUSINESS_EXPENSE': 7668966.54, 'NONBUSINESS_EXPENSE_QOQ': 1378.278053961529, 'NONCURRENT_DISPOSAL_LOSS': None, 'NONCURRENT_DISPOSAL_LOSS_QOQ': None, 'OPERATE_PROFIT_OTHER': None, 'OPERATE_PROFIT_OTHER_QOQ': None, 'OPERATE_PROFIT_BALANCE': None, 'OPERATE_PROFIT_BALANCE_QOQ': None, 'TOTAL_PROFIT': 23895169533.27, 'TOTAL_PROFIT_QOQ': -36.35295356731, 'EFFECT_TP_OTHER': None, 'EFFECT_TP_OTHER_QOQ': None, 'TOTAL_PROFIT_BALANCE': None, 'TOTAL_PROFIT_BALANCE_QOQ': None, 'INCOME_TAX': 6015670456.38, 'INCOME_TAX_QOQ': -35.931381927708, 'NETPROFIT': 17879499076.89, 'NETPROFIT_QOQ': -36.493549436387, 'CONTINUED_NETPROFIT': 17879499076.89, 'CONTINUED_NETPROFIT_QOQ': -36.493549436387, 'DISCONTINUED_NETPROFIT': None, 'DISCONTINUED_NETPROFIT_QOQ': None, 'NETPROFIT_OTHER': None, 'NETPROFIT_OTHER_QOQ': None, 'NETPROFIT_BALANCE': None, 'NETPROFIT_BALANCE_QOQ': None, 'EFFECT_NETPROFIT_OTHER': None, 'EFFECT_NETPROFIT_OTHER_QOQ': None, 'EFFECT_NETPROFIT_BALANCE': None, 'EFFECT_NETPROFIT_BALANCE_QOQ': None, 'UNCONFIRM_INVEST_LOSS': None, 'UNCONFIRM_INVEST_LOSS_QOQ': None, 'MINORITY_INTEREST': 605131541.48, 'MINORITY_INTEREST_QOQ': -33.598245531719, 'PARENT_NETPROFIT': 17274367535.41, 'PARENT_NETPROFIT_QOQ': -36.590403361791, 'BASIC_EPS': 13.81, 'BASIC_EPS_QOQ': -36.534926470588, 'DILUTED_EPS': 13.81, 'DILUTED_EPS_QOQ': -36.534926470588, 'UNABLE_OCI': None, 'UNABLE_OCI_QOQ': None, 'CREDITRISK_FAIRVALUE_CHANGE': None, 'CREDITRISK_FAIRVALUE_CHANGE_QOQ': None, 'OTHERRIGHT_FAIRVALUE_CHANGE': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_QOQ': None, 'SETUP_PROFIT_CHANGE': None, 'SETUP_PROFIT_CHANGE_QOQ': None, 'RIGHTLAW_UNABLE_OCI': None, 'RIGHTLAW_UNABLE_OCI_QOQ': None, 'UNABLE_OCI_OTHER': None, 'UNABLE_OCI_OTHER_QOQ': None, 'UNABLE_OCI_BALANCE': None, 'UNABLE_OCI_BALANCE_QOQ': None, 'ABLE_OCI': 5750274.76, 'ABLE_OCI_QOQ': -0.654242789674, 'RIGHTLAW_ABLE_OCI': None, 'RIGHTLAW_ABLE_OCI_QOQ': None, 'AFA_FAIRVALUE_CHANGE': None, 'AFA_FAIRVALUE_CHANGE_QOQ': None, 'HMI_AFA': None, 'HMI_AFA_QOQ': None, 'CASHFLOW_HEDGE_VALID': None, 'CASHFLOW_HEDGE_VALID_QOQ': None, 'CREDITOR_FAIRVALUE_CHANGE': 7646868.71, 'CREDITOR_FAIRVALUE_CHANGE_QOQ': -19.168600416956, 'CREDITOR_IMPAIRMENT_RESERVE': None, 'CREDITOR_IMPAIRMENT_RESERVE_QOQ': None, 'FINANCE_OCI_AMT': None, 'FINANCE_OCI_AMT_QOQ': None, 'CONVERT_DIFF': -1896593.95, 'CONVERT_DIFF_QOQ': 48.351621604266, 'ABLE_OCI_OTHER': None, 'ABLE_OCI_OTHER_QOQ': None, 'ABLE_OCI_BALANCE': None, 'ABLE_OCI_BALANCE_QOQ': None, 'OCI_OTHER': None, 'OCI_OTHER_QOQ': None, 'OCI_BALANCE': None, 'OCI_BALANCE_QOQ': None, 'OTHER_COMPRE_INCOME': 13097266.27, 'OTHER_COMPRE_INCOME_QOQ': -11.965487346694, 'PARENT_OCI': 5750274.76, 'PARENT_OCI_QOQ': -0.654242789674, 'MINORITY_OCI': 7346991.51, 'MINORITY_OCI_QOQ': -19.168600311953, 'PARENT_OCI_OTHER': None, 'PARENT_OCI_OTHER_QOQ': None, 'PARENT_OCI_BALANCE': None, 'PARENT_OCI_BALANCE_QOQ': None, 'TOTAL_COMPRE_INCOME': 17892596343.16, 'TOTAL_COMPRE_INCOME_QOQ': -36.480594836993, 'PARENT_TCI': 17280117810.17, 'PARENT_TCI_QOQ': -36.582769724533, 'MINORITY_TCI': 612478532.99, 'MINORITY_TCI_QOQ': -33.455748846215, 'EFFECT_TCI_BALANCE': None, 'EFFECT_TCI_BALANCE_QOQ': None, 'TCI_OTHER': None, 'TCI_OTHER_QOQ': None, 'TCI_BALANCE': None, 'TCI_BALANCE_QOQ': None, 'PRECOMBINE_PROFIT': None, 'PRECOMBINE_PROFIT_QOQ': None, 'PRECOMBINE_TCI': None, 'PRECOMBINE_TCI_QOQ': None, 'DEDUCT_PARENT_NETPROFIT': 17224222451.6, 'DEDUCT_PARENT_NETPROFIT_QOQ': -36.76860567775, 'TOTAL_OPERATE_INCOME_YOY': -5.233634161011, 'OPERATE_INCOME_YOY': -5.141712381673, 'INTEREST_INCOME_YOY': -9.370349046141, 'EARNED_PREMIUM_YOY': None, 'FEE_COMMISSION_INCOME_YOY': None, 'OTHER_BUSINESS_INCOME_YOY': None, 'TOI_OTHER_YOY': None, 'TOTAL_OPERATE_COST_YOY': -1.198433840358, 'OPERATE_COST_YOY': 6.376990630904, 'INTEREST_EXPENSE_YOY': -18.335733575176, 'FEE_COMMISSION_EXPENSE_YOY': 175.584984663737, 'RESEARCH_EXPENSE_YOY': 16.959148680243, 'SURRENDER_VALUE_YOY': None, 'NET_COMPENSATE_EXPENSE_YOY': None, 'NET_CONTRACT_RESERVE_YOY': None, 'POLICY_BONUS_EXPENSE_YOY': None, 'REINSURE_EXPENSE_YOY': None, 'OTHER_BUSINESS_COST_YOY': None, 'OPERATE_TAX_ADD_YOY': -4.762964292044, 'SALE_EXPENSE_YOY': -9.32486081656, 'MANAGE_EXPENSE_YOY': 0.385766326257, 'ME_RESEARCH_EXPENSE_YOY': None, 'FINANCE_EXPENSE_YOY': 37.561284444065, 'FE_INTEREST_EXPENSE_YOY': 192.300245383875, 'FE_INTEREST_INCOME_YOY': -35.868765004881, 'ASSET_IMPAIRMENT_LOSS_YOY': None, 'CREDIT_IMPAIRMENT_LOSS_YOY': None, 'OTHER_INCOME_YOY': 334.978280174571, 'TOC_OTHER_YOY': None, 'INVEST_INCOME_YOY': 380.93035768744, 'INVEST_JOINT_INCOME_YOY': None, 'ACF_END_INCOME_YOY': None, 'EXCHANGE_INCOME_YOY': None, 'NET_EXPOSURE_INCOME_YOY': None, 'FAIRVALUE_CHANGE_INCOME_YOY': 2176.83100463273, 'ASSET_DISPOSAL_INCOME_YOY': -53.697660233102, 'CREDIT_IMPAIRMENT_INCOME_YOY': 325.181998391859, 'ASSET_IMPAIRMENT_INCOME_YOY': None, 'OPERATE_PROFIT_YOY': -7.220834205746, 'NONBUSINESS_INCOME_YOY': 78.626092033122, 'NONCURRENT_DISPOSAL_INCOME_YOY': None, 'NONBUSINESS_EXPENSE_YOY': 322.715255964327, 'NONCURRENT_DISPOSAL_LOSS_YOY': None, 'OPERATE_PROFIT_OTHER_YOY': None, 'OPERATE_PROFIT_BALANCE_YOY': None, 'TOTAL_PROFIT_YOY': -7.190780089247, 'EFFECT_TP_OTHER_YOY': None, 'TOTAL_PROFIT_BALANCE_YOY': None, 'INCOME_TAX_YOY': -7.939874354239, 'NETPROFIT_YOY': -6.935994218138, 'CONTINUED_NETPROFIT_YOY': -6.935994218138, 'DISCONTINUED_NETPROFIT_YOY': None, 'NETPROFIT_OTHER_YOY': None, 'NETPROFIT_BALANCE_YOY': None, 'EFFECT_NETPROFIT_OTHER_YOY': None, 'EFFECT_NETPROFIT_BALANCE_YOY': None, 'UNCONFIRM_INVEST_LOSS_YOY': None, 'MINORITY_INTEREST_YOY': -7.832649287095, 'PARENT_NETPROFIT_YOY': -6.904267458948, 'BASIC_EPS_YOY': -6.689189189189, 'DILUTED_EPS_YOY': -6.689189189189, 'UNABLE_OCI_YOY': None, 'CREDITRISK_FAIRVALUE_CHANGE_YOY': None, 'OTHERRIGHT_FAIRVALUE_CHANGE_YOY': None, 'SETUP_PROFIT_CHANGE_YOY': None, 'RIGHTLAW_UNABLE_OCI_YOY': None, 'UNABLE_OCI_OTHER_YOY': None, 'UNABLE_OCI_BALANCE_YOY': None, 'ABLE_OCI_YOY': -22.444673314788, 'RIGHTLAW_ABLE_OCI_YOY': None, 'AFA_FAIRVALUE_CHANGE_YOY': None, 'HMI_AFA_YOY': None, 'CASHFLOW_HEDGE_VALID_YOY': None, 'CREDITOR_FAIRVALUE_CHANGE_YOY': None, 'CREDITOR_IMPAIRMENT_RESERVE_YOY': None, 'FINANCE_OCI_AMT_YOY': None, 'CONVERT_DIFF_YOY': -125.579814795049, 'ABLE_OCI_OTHER_YOY': None, 'ABLE_OCI_BALANCE_YOY': None, 'OCI_OTHER_YOY': None, 'OCI_BALANCE_YOY': None, 'OTHER_COMPRE_INCOME_YOY': 76.645952871486, 'PARENT_OCI_YOY': -22.444673314788, 'MINORITY_OCI_YOY': None, 'PARENT_OCI_OTHER_YOY': None, 'PARENT_OCI_BALANCE_YOY': None, 'TOTAL_COMPRE_INCOME_YOY': -6.903750265753, 'PARENT_TCI_YOY': -6.910474626075, 'MINORITY_TCI_YOY': -6.713631855726, 'EFFECT_TCI_BALANCE_YOY': None, 'TCI_OTHER_YOY': None, 'TCI_BALANCE_YOY': None, 'PRECOMBINE_PROFIT_YOY': None, 'PRECOMBINE_TCI_YOY': None, 'DEDUCT_PARENT_NETPROFIT_YOY': -7.098789834621, 'INTEREST_NI': None, 'FEE_COMMISSION_NI': None, 'OPERATE_INCOME_OTHER': None, 'OPERATE_INCOME_BALANCE': None, 'OPERATE_EXPENSE': None, 'BUSINESS_MANAGE_EXPENSE': None, 'OPERATE_EXPENSE_OTHER': None, 'OPERATE_EXPENSE_BALANCE': None, 'INTEREST_NI_QOQ': None, 'FEE_COMMISSION_NI_QOQ': None, 'OPERATE_INCOME_OTHER_QOQ': None, 'OPERATE_INCOME_BALANCE_QOQ': None, 'OPERATE_EXPENSE_QOQ': None, 'BUSINESS_MANAGE_EXPENSE_QOQ': None, 'OPERATE_EXPENSE_OTHER_QOQ': None, 'OPERATE_EXPENSE_BALANCE_QOQ': None, 'INTEREST_NI_YOY': None, 'FEE_COMMISSION_NI_YOY': None, 'OPERATE_INCOME_OTHER_YOY': None, 'OPERATE_INCOME_BALANCE_YOY': None, 'OPERATE_EXPENSE_YOY': None, 'BUSINESS_MANAGE_EXPENSE_YOY': None, 'OPERATE_EXPENSE_OTHER_YOY': None, 'OPERATE_EXPENSE_BALANCE_YOY': None, 'AGENT_SECURITY_NI': None, 'SECURITY_UNDERWRITE_NI': None, 'ASSET_MANAGE_NI': None, 'FINANCE_ADVISER_NI': None, 'RECOMMEND_NI': None, 'FUND_MANAGE_NI': None, 'FUND_SALE_NI': None, 'BROKER_NI': None, 'COMMISSION_NI_OTHER': None, 'AGENT_SECURITY_NI_QOQ': None, 'SECURITY_UNDERWRITE_NI_QOQ': None, 'ASSET_MANAGE_NI_QOQ': None, 'FINANCE_ADVISER_NI_QOQ': None, 'RECOMMEND_NI_QOQ': None, 'FUND_MANAGE_NI_QOQ': None, 'FUND_SALE_NI_QOQ': None, 'BROKER_NI_QOQ': None, 'COMMISSION_NI_OTHER_QOQ': None, 'AGENT_SECURITY_NI_YOY': None, 'SECURITY_UNDERWRITE_NI_YOY': None, 'ASSET_MANAGE_NI_YOY': None, 'FINANCE_ADVISER_NI_YOY': None, 'RECOMMEND_NI_YOY': None, 'FUND_MANAGE_NI_YOY': None, 'FUND_SALE_NI_YOY': None, 'BROKER_NI_YOY': None, 'COMMISSION_NI_OTHER_YOY': None, 'INSURANCE_INCOME': None, 'INSURANCE_INCOME_QOQ': None, 'REINSURE_INCOME': None, 'REINSURE_INCOME_QOQ': None, 'REINSURE_PREMIUM': None, 'REINSURE_PREMIUM_QOQ': None, 'EXTRACT_UNEXPIRE_RESERVE': None, 'EXTRACT_UNEXPIRE_RESERVE_QOQ': None, 'EARNED_PREMIUM_BALANCE': None, 'EARNED_PREMIUM_BALANCE_QOQ': None, 'BANK_INTEREST_NI': None, 'BANK_INTEREST_NI_QOQ': None, 'BANK_INTEREST_INCOME': None, 'BANK_INTEREST_INCOME_QOQ': None, 'BANK_INTEREST_EXPENSE': None, 'BANK_INTEREST_EXPENSE_QOQ': None, 'UNINSURANCE_CNI': None, 'UNINSURANCE_CNI_QOQ': None, 'UNINSURANCE_CI': None, 'UNINSURANCE_CI_QOQ': None, 'UNINSURANCE_CE': None, 'UNINSURANCE_CE_QOQ': None, 'FAIRVALUE_CHANGE': None, 'FAIRVALUE_CHANGE_QOQ': None, 'COMPENSATE_EXPENSE': None, 'COMPENSATE_EXPENSE_QOQ': None, 'AMORTIZE_COMPENSATE_EXPENSE': None, 'AMORTIZE_COMPENSATE_EXPENSE_QOQ': None, 'EXTRACT_INSURANCE_RESERVE': None, 'EXTRACT_INSURANCE_RESERVE_QOQ': None, 'AMORTIZE_INSURANCE_RESERVE': None, 'AMORTIZE_INSURANCE_RESERVE_QOQ': None, 'AMORTIZE_REINSURE_EXPENSE': None, 'AMORTIZE_REINSURE_EXPENSE_QOQ': None, 'INSURANCE_INCOME_YOY': None, 'REINSURE_INCOME_YOY': None, 'REINSURE_PREMIUM_YOY': None, 'EXTRACT_UNEXPIRE_RESERVE_YOY': None, 'EARNED_PREMIUM_BALANCE_YOY': None, 'BANK_INTEREST_NI_YOY': None, 'BANK_INTEREST_INCOME_YOY': None, 'BANK_INTEREST_EXPENSE_YOY': None, 'UNINSURANCE_CNI_YOY': None, 'UNINSURANCE_CI_YOY': None, 'UNINSURANCE_CE_YOY': None, 'FAIRVALUE_CHANGE_YOY': None, 'COMPENSATE_EXPENSE_YOY': None, 'AMORTIZE_COMPENSATE_EXPENSE_YOY': None, 'EXTRACT_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_INSURANCE_RESERVE_YOY': None, 'AMORTIZE_REINSURE_EXPENSE_YOY': None}
```

## 接口示例（DataFrame）

```python
from em import df_stock_income_statement_em
from em.domain.queries import StockIncomeStatementQuery

print("完整利润表（report）")
df = df_stock_income_statement_em(
    StockIncomeStatementQuery(
        code="600519", market="sh", dataset="report", company_type="general", start_date="20250101"
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("完整利润表（yearly）")
df = df_stock_income_statement_em(
    StockIncomeStatementQuery(
        code="600519", market="sh", dataset="yearly", company_type="general", start_date="20200101"
    )
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("完整利润表（quarterly）")
df = df_stock_income_statement_em(
    StockIncomeStatementQuery(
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
完整利润表（report）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型    报告期名称     证券类型代码        公告日期        更新日期   币种  营业总收入（TOTAL_OPERATE_INCOME）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2026-09-30  三季报  2026三季报  058001001  2026-10-31  2026-10-31  CNY                 1.332837e+11
1  600519.SH  600519  贵州茅台  10002602   通用  2026-06-30   中报   2026中报  058001001  2026-08-15  2026-08-15  CNY                 9.227807e+10

   营业总收入（TOTAL_OPERATE_INCOME_YOY）  营业收入（OPERATE_INCOME）  营业收入（OPERATE_INCOME_YOY）  利息收入（INTEREST_INCOME）  利息收入（INTEREST_INCOME_YOY） 已赚保费(元)  \
0                         1.817947          1.309707e+11                  1.959489           2.312909e+09                  -5.602568    None
1                         1.300099          9.070326e+10                  1.469869           1.574811e+09                  -7.603638    None

  已赚保费（EARNED_PREMIUM_YOY） 手续费及佣金收入（FEE_COMMISSION_INCOME） 手续费及佣金收入（FEE_COMMISSION_INCOME_YOY） 其他业务收入（OTHER_BUSINESS_INCOME）  \
0                     None                            None                                None                          None
1                     None                            None                                None                          None

  其他业务收入（OTHER_BUSINESS_INCOME_YOY） 营业总收入其他项目（TOI_OTHER） 营业总收入其他项目（TOI_OTHER_YOY）  营业总成本（TOTAL_OPERATE_COST）  营业总成本（TOTAL_OPERATE_COST_YOY）  \
0                              None                 None                     None               4.448692e+10                       7.388484
1                              None                 None                     None               3.094604e+10                       9.141923

   营业成本（OPERATE_COST）  营业成本（OPERATE_COST_YOY）  利息支出（INTEREST_EXPENSE）  利息支出（INTEREST_EXPENSE_YOY）  手续费及佣金支出（FEE_COMMISSION_EXPENSE）  \
0        1.364572e+10               22.011382            1.310401e+08                   -3.651352                         216201.81
1        9.473763e+09               21.810009            7.658766e+07                  -16.394778                         183088.17

   手续费及佣金支出（FEE_COMMISSION_EXPENSE_YOY）  研发费用（RESEARCH_EXPENSE）  研发费用（RESEARCH_EXPENSE_YOY） 退保金（SURRENDER_VALUE） 退保金（SURRENDER_VALUE_YOY）  \
0                            287.782566            1.476524e+08                   30.565769                 None                     None
1                            329.085812            1.149262e+08                   55.512605                 None                     None

  赔付支出净额（NET_COMPENSATE_EXPENSE） 赔付支出净额（NET_COMPENSATE_EXPENSE_YOY） 提取保险合同准备金净额（NET_CONTRACT_RESERVE） 提取保险合同准备金净额（NET_CONTRACT_RESERVE_YOY）  \
0                           None                               None                              None                                  None
1                           None                               None                              None                                  None

  保单红利支出（POLICY_BONUS_EXPENSE） 保单红利支出（POLICY_BONUS_EXPENSE_YOY） 分保费用（REINSURE_EXPENSE） 分保费用（REINSURE_EXPENSE_YOY） 其他业务成本（OTHER_BUSINESS_COST）  \
0                         None                             None                   None                       None                        None
1                         None                             None                   None                       None                        None

  其他业务成本（OTHER_BUSINESS_COST_YOY）  税金及附加（OPERATE_TAX_ADD）  税金及附加（OPERATE_TAX_ADD_YOY）  销售费用（SALE_EXPENSE）  销售费用（SALE_EXPENSE_YOY）  管理费用（MANAGE_EXPENSE）  \
0                            None            2.077602e+10                    0.631162        4.830629e+09                7.858503          5.322622e+09
1                            None            1.468216e+10                    5.305942        3.206308e+09               -1.660948          3.635355e+09

   管理费用（MANAGE_EXPENSE_YOY） 上游列名 ME_RESEARCH_EXPENSE（未核实） 上游列名 ME_RESEARCH_EXPENSE_YOY（未核实）  财务费用（FINANCE_EXPENSE）  财务费用（FINANCE_EXPENSE_YOY）  \
0                 -3.284548                          None                              None          -3.669758e+08                  42.183990
1                 -1.606324                          None                              None          -2.432377e+08                  50.017388

   其中:利息费用（FE_INTEREST_EXPENSE）  其中:利息费用（FE_INTEREST_EXPENSE_YOY）  其中:利息收入（FE_INTEREST_INCOME）  其中:利息收入（FE_INTEREST_INCOME_YOY） 资产减值损失（ASSET_IMPAIRMENT_LOSS）  \
0                   31912633.12                        390.541833                 4.021020e+08                       -37.635696                          None
1                   21034591.16                        381.382559                 2.665741e+08                       -45.990915                          None

  资产减值损失（ASSET_IMPAIRMENT_LOSS_YOY） 信用减值损失（CREDIT_IMPAIRMENT_LOSS） 信用减值损失（CREDIT_IMPAIRMENT_LOSS_YOY） 营业总成本其他项目（TOC_OTHER） 营业总成本其他项目（TOC_OTHER_YOY）  \
0                              None                           None                               None                 None                     None
1                              None                           None                               None                 None                     None

   加:公允价值变动收益（FAIRVALUE_CHANGE_INCOME）  加:公允价值变动收益（FAIRVALUE_CHANGE_INCOME_YOY）  加:投资收益（INVEST_INCOME）  加:投资收益（INVEST_INCOME_YOY）  \
0                         1.208534e+08                              1637.395123              230947.61                 290.343203
1                         2.208265e+07                              1156.121163             1013870.58                1613.624530

   其中:对联营企业和合营企业的投资收益（INVEST_JOINT_INCOME） 其中:对联营企业和合营企业的投资收益（INVEST_JOINT_INCOME_YOY） 净敞口套期收益（NET_EXPOSURE_INCOME） 净敞口套期收益（NET_EXPOSURE_INCOME_YOY）  \
0                               -766010.10                                        None                         None                             None
1                                 16912.87                                        None                         None                             None

  汇兑收益（EXCHANGE_INCOME） 汇兑收益（EXCHANGE_INCOME_YOY）  资产处置收益（ASSET_DISPOSAL_INCOME）  资产处置收益（ASSET_DISPOSAL_INCOME_YOY） 资产减值损失(新)（ASSET_IMPAIRMENT_INCOME）  \
0                  None                      None                      405560.63                         -20.777404                               None
1                  None                      None                      139731.04                         -72.704807                               None

  资产减值损失(新)（ASSET_IMPAIRMENT_INCOME_YOY）  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME）  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_YOY）  其他收益（OTHER_INCOME）  \
0                                   None                          30137787.46                               250.527414         31484861.99
1                                   None                          32473761.91                               653.039463         23554465.99

   其他收益（OTHER_INCOME_YOY） 营业利润其他项目（OPERATE_PROFIT_OTHER） 营业利润其他项目（OPERATE_PROFIT_OTHER_YOY）  营业利润平衡项目（OPERATE_PROFIT_BALANCE）  \
0               28.754838                           None                               None                               0.0
1                4.602782                           None                               None                               0.0

  营业利润平衡项目（OPERATE_PROFIT_BALANCE_YOY）  营业利润（OPERATE_PROFIT）  营业利润（OPERATE_PROFIT_YOY）  加:营业外收入（NONBUSINESS_INCOME）  加:营业外收入（NONBUSINESS_INCOME_YOY）  \
0                                 None          8.897985e+10                 -0.569729                  47105398.34                        17.851748
1                                 None          6.141129e+10                 -2.162982                  35315234.56                         8.971070

  其中:非流动资产处置利得（NONCURRENT_DISPOSAL_INCOME） 其中:非流动资产处置利得（NONCURRENT_DISPOSAL_INCOME_YOY）  减:营业外支出（NONBUSINESS_EXPENSE）  减:营业外支出（NONBUSINESS_EXPENSE_YOY）  \
0                                     None                                         None                    9289684.50                        -92.640094
1                                     None                                         None                    8187743.54                        -64.980470

  其中:非流动资产处置净损失（NONCURRENT_DISPOSAL_LOSS） 其中:非流动资产处置净损失（NONCURRENT_DISPOSAL_LOSS_YOY） 加:影响利润总额的其他项目（EFFECT_TP_OTHER） 加:影响利润总额的其他项目（EFFECT_TP_OTHER_YOY）  \
0                                    None                                        None                           None                               None
1                                    None                                        None                           None                               None

   利润总额平衡项目（TOTAL_PROFIT_BALANCE） 利润总额平衡项目（TOTAL_PROFIT_BALANCE_YOY）  利润总额（TOTAL_PROFIT）  利润总额（TOTAL_PROFIT_YOY）  减:所得税（INCOME_TAX）  减:所得税（INCOME_TAX_YOY）  \
0                             0.0                               None        8.901766e+10               -0.431507       2.230052e+10              -0.907017
1                             0.0                               None        6.143842e+10               -2.133839       1.540509e+10              -2.445842

  加:影响净利润的其他项目（EFFECT_NETPROFIT_OTHER） 加:影响净利润的其他项目（EFFECT_NETPROFIT_OTHER_YOY） 影响净利润的平衡项目（EFFECT_NETPROFIT_BALANCE） 影响净利润的平衡项目（EFFECT_NETPROFIT_BALANCE_YOY）  \
0                                 None                                     None                                 None                                     None
1                                 None                                     None                                 None                                     None

  未确定的投资损失（UNCONFIRM_INVEST_LOSS） 未确定的投资损失（UNCONFIRM_INVEST_LOSS_YOY）  净利润（NETPROFIT）  净利润（NETPROFIT_YOY） 其中:被合并方在合并前实现利润（PRECOMBINE_PROFIT）  \
0                            None                                None    6.671714e+10           -0.271547                               None
1                            None                                None    4.603333e+10           -2.028981                               None

  其中:被合并方在合并前实现利润（PRECOMBINE_PROFIT_YOY）  持续经营净利润（CONTINUED_NETPROFIT）  持续经营净利润（CONTINUED_NETPROFIT_YOY） 终止经营净利润（DISCONTINUED_NETPROFIT）  \
0                                   None                  6.671714e+10                         -0.271547                            None
1                                   None                  4.603333e+10                         -2.028981                            None

  终止经营净利润（DISCONTINUED_NETPROFIT_YOY）  归属于母公司股东的净利润（PARENT_NETPROFIT）  归属于母公司股东的净利润（PARENT_NETPROFIT_YOY）  少数股东损益（MINORITY_INTEREST）  \
0                                None                    6.446743e+10                           -0.246524               2.249717e+09
1                                None                    4.451688e+10                           -1.951595               1.516450e+09

   少数股东损益（MINORITY_INTEREST_YOY）  扣除非经常性损益后的净利润（DEDUCT_PARENT_NETPROFIT）  扣除非经常性损益后的净利润（DEDUCT_PARENT_NETPROFIT_YOY） 净利润其他项目（NETPROFIT_OTHER）  \
0                      -0.983285                            6.432482e+10                                   -0.550075                     None
1                      -4.247534                            4.446421e+10                                   -2.040174                     None

  净利润其他项目（NETPROFIT_OTHER_YOY） 净利润差额(合计平衡项目)（NETPROFIT_BALANCE） 净利润差额(合计平衡项目)（NETPROFIT_BALANCE_YOY）  基本每股收益（BASIC_EPS）  基本每股收益（BASIC_EPS_YOY）  \
0                         None                             None                                 None              51.53               0.000000
1                         None                             None                                 None              35.57              -1.686014

   稀释每股收益（DILUTED_EPS）  稀释每股收益（DILUTED_EPS_YOY）  其他综合收益（OTHER_COMPRE_INCOME）  其他综合收益（OTHER_COMPRE_INCOME_YOY）  归属于母公司股东的其他综合收益（PARENT_OCI）  \
0                51.53                 0.000000                  30755526.13                       286.047073                  12138980.07
1                35.57                -1.686014                  27974688.63                       161.570412                  11538418.03

   归属于母公司股东的其他综合收益（PARENT_OCI_YOY）  归属于少数股东的其他综合收益（MINORITY_OCI）  归属于少数股东的其他综合收益（MINORITY_OCI_YOY） 上游列名 PARENT_OCI_OTHER（未核实） 上游列名 PARENT_OCI_OTHER_YOY（未核实）  \
0                        36.993616                   18616546.06                        2181.91962                       None                           None
1                         7.887126                   16436270.60                              None                       None                           None

  上游列名 PARENT_OCI_BALANCE（未核实） 上游列名 PARENT_OCI_BALANCE_YOY（未核实） 归属于母公司的不能重分类进损益的其他综合收益 归属于母公司的不能重分类进损益的其他综合收益同比增长 上游列名 CREDITRISK_FAIRVALUE_CHANGE（未核实）  \
0                         None                             None                   None                       None                                  None
1                         None                             None                   None                       None                                  None

  上游列名 CREDITRISK_FAIRVALUE_CHANGE_YOY（未核实） 其他权益工具投资公允价值变动 其他权益工具投资公允价值变动同比增长 设定受益计划变动额 设定受益计划变动额同比增长 权益法下不能转损益的其他综合收益 权益法下不能转损益的其他综合收益同比增长  \
0                                      None           None               None      None          None             None                 None
1                                      None           None               None      None          None             None                 None

  上游列名 UNABLE_OCI_OTHER（未核实） 上游列名 UNABLE_OCI_OTHER_YOY（未核实） 上游列名 UNABLE_OCI_BALANCE（未核实） 上游列名 UNABLE_OCI_BALANCE_YOY（未核实）  归属于母公司的将重分类进损益的其他综合收益  \
0                       None                           None                         None                             None            12138980.07
1                       None                           None                         None                             None            11538418.03

   归属于母公司的将重分类进损益的其他综合收益同比增长 权益法下可转损益的其他综合收益 权益法下可转损益的其他综合收益同比增长 其中:可供出售金融资产公允价值变动损益（AFA_FAIRVALUE_CHANGE） 其中:可供出售金融资产公允价值变动损益（AFA_FAIRVALUE_CHANGE_YOY）  \
0                  36.993616            None                None                                      None                                          None
1                   7.887126            None                None                                      None                                          None

  上游列名 HMI_AFA（未核实） 上游列名 HMI_AFA_YOY（未核实） 现金流量套期储备 现金流量套期储备同比增长   债权投资公允价值变动  债权投资公允价值变动同比增长 债权投资信用减值准备 债权投资信用减值准备同比增长 金融资产重分类计入其他综合收益的金额  \
0              None                  None     None         None  19376405.09     2181.919621       None           None               None
1              None                  None     None         None  17107138.79            None       None           None               None

  金融资产重分类计入其他综合收益的金额同比增长  外币报表折算差额（CONVERT_DIFF）  外币报表折算差额（CONVERT_DIFF_YOY） 上游列名 ABLE_OCI_OTHER（未核实） 上游列名 ABLE_OCI_OTHER_YOY（未核实） 上游列名 ABLE_OCI_BALANCE（未核实）  \
0                   None             -7237425.02                 -173.914017                     None                         None                       None
1                   None             -5568720.76                 -152.068947                     None                         None                       None

  上游列名 ABLE_OCI_BALANCE_YOY（未核实） 上游列名 OCI_OTHER（未核实） 上游列名 OCI_OTHER_YOY（未核实） 上游列名 OCI_BALANCE（未核实） 上游列名 OCI_BALANCE_YOY（未核实）  综合收益总额（TOTAL_COMPRE_INCOME）  \
0                           None                None                    None                  None                      None                 6.674790e+10
1                           None                None                    None                  None                      None                 4.606131e+10

   综合收益总额（TOTAL_COMPRE_INCOME_YOY）  归属于母公司股东的综合收益总额（PARENT_TCI）  归属于母公司股东的综合收益总额（PARENT_TCI_YOY）  归属于少数股东的综合收益总额（MINORITY_TCI）  \
0                        -0.237454                 6.447956e+10                        -0.241419                  2.268334e+09
1                        -1.991752                 4.452842e+10                        -1.949278                  1.532886e+09

   归属于少数股东的综合收益总额（MINORITY_TCI_YOY） 上游列名 PRECOMBINE_TCI（未核实） 上游列名 PRECOMBINE_TCI_YOY（未核实） 上游列名 EFFECT_TCI_BALANCE（未核实） 上游列名 EFFECT_TCI_BALANCE_YOY（未核实）  \
0                         -0.124608                     None                         None                         None                             None
1                         -3.209706                     None                         None                         None                             None

  上游列名 TCI_OTHER（未核实） 上游列名 TCI_OTHER_YOY（未核实） 上游列名 TCI_BALANCE（未核实） 上游列名 TCI_BALANCE_YOY（未核实） 上游列名 ACF_END_INCOME（未核实） 上游列名 ACF_END_INCOME_YOY（未核实） 审计意见(境内)  \
0                None                    None                  None                      None                     None                         None     None
1                None                    None                  None                      None                     None                         None     None

  利息净收入（INTEREST_NI） 利息净收入（INTEREST_NI_YOY） 手续费及佣金净收入（FEE_COMMISSION_NI） 手续费及佣金净收入（FEE_COMMISSION_NI_YOY） 营业收入其他项目（OPERATE_INCOME_OTHER）  \
0               None                   None                         None                             None                           None
1               None                   None                         None                             None                           None

  营业收入其他项目（OPERATE_INCOME_OTHER_YOY） 营业收入平衡项目（OPERATE_INCOME_BALANCE） 营业收入平衡项目（OPERATE_INCOME_BALANCE_YOY） 营业支出（OPERATE_EXPENSE） 营业支出（OPERATE_EXPENSE_YOY）  \
0                               None                             None                                 None                  None                      None
1                               None                             None                                 None                  None                      None

  业务及管理费（BUSINESS_MANAGE_EXPENSE） 业务及管理费（BUSINESS_MANAGE_EXPENSE_YOY） 营业支出其他项目（OPERATE_EXPENSE_OTHER） 营业支出其他项目（OPERATE_EXPENSE_OTHER_YOY）  \
0                            None                                None                            None                                None
1                            None                                None                            None                                None

  营业支出平衡项目（OPERATE_EXPENSE_BALANCE） 营业支出平衡项目（OPERATE_EXPENSE_BALANCE_YOY） 审计意见(境外) 其中:代理买卖证券业务净收入（AGENT_SECURITY_NI） 其中:证券承销业务净收入（SECURITY_UNDERWRITE_NI）  \
0                              None                                  None     None                              None                                 None
1                              None                                  None     None                              None                                 None

  其中:受托客户资产管理业务净收入（ASSET_MANAGE_NI） 其中:财务顾问净收入（FINANCE_ADVISER_NI） 其中:保荐业务净收入（RECOMMEND_NI） 其中:基金管理业务净收入（FUND_MANAGE_NI） 其中:基金销售业务净收入（FUND_SALE_NI）  \
0                              None                           None                     None                         None                       None
1                              None                           None                     None                         None                       None

  其中:证券经纪业务净收入（BROKER_NI） 其中:手续费及佣金净收入其他项目（COMMISSION_NI_OTHER） 上游列名 ASSETMANAGE_FEE_NI（未核实） 上游列名 BROKER_FEE_NI（未核实） 上游列名 INVESTBANK_FEE_NI（未核实）  \
0                    None                                  None                         None                    None                        None
1                    None                                  None                         None                    None                        None

  其中:代理买卖证券业务净收入（AGENT_SECURITY_NI_YOY） 其中:证券承销业务净收入（SECURITY_UNDERWRITE_NI_YOY） 其中:受托客户资产管理业务净收入（ASSET_MANAGE_NI_YOY） 其中:财务顾问净收入（FINANCE_ADVISER_NI_YOY）  \
0                                  None                                     None                                  None                               None
1                                  None                                     None                                  None                               None

  其中:保荐业务净收入（RECOMMEND_NI_YOY） 其中:基金管理业务净收入（FUND_MANAGE_NI_YOY） 其中:基金销售业务净收入（FUND_SALE_NI_YOY） 其中:证券经纪业务净收入（BROKER_NI_YOY）  \
0                         None                             None                           None                        None
1                         None                             None                           None                        None

  其中:手续费及佣金净收入其他项目（COMMISSION_NI_OTHER_YOY） 上游列名 ASSETMANAGE_FEE_NI_YOY（未核实） 上游列名 BROKER_FEE_NI_YOY（未核实） 上游列名 INVESTBANK_FEE_NI_YOY（未核实）  \
0                                      None                             None                        None                            None
1                                      None                             None                        None                            None

  其中:保险业务收入（INSURANCE_INCOME） 分保费收入（REINSURE_INCOME） 分出保费（REINSURE_PREMIUM） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE） 其中:已赚保费平衡项目（EARNED_PREMIUM_BALANCE）  \
0                        None                   None                   None                                   None                                None
1                        None                   None                   None                                   None                                None

  银行业务利息净收入（BANK_INTEREST_NI） 其中:银行业务利息收入（BANK_INTEREST_INCOME） 其中:银行业务利息支出（BANK_INTEREST_EXPENSE） 非保险业务手续费及佣金净收入（UNINSURANCE_CNI）  \
0                        None                              None                               None                            None
1                        None                              None                               None                            None

  其中:非保险业务手续费及佣金收入（UNINSURANCE_CI） 其中:非保险业务手续费及佣金支出（UNINSURANCE_CE） 公允价值变动损益（FAIRVALUE_CHANGE） 赔付支出(元) 减:摊回赔付支出（AMORTIZE_COMPENSATE_EXPENSE）  \
0                             None                             None                       None    None                                  None
1                             None                             None                       None    None                                  None

  提取保险责任准备金（EXTRACT_INSURANCE_RESERVE） 减:摊回保险责任准备金（AMORTIZE_INSURANCE_RESERVE） 减:摊回分保费用（AMORTIZE_REINSURE_EXPENSE） 其中:保险业务收入（INSURANCE_INCOME_YOY）  \
0                                 None                                    None                                None                            None
1                                 None                                    None                                None                            None

  分保费收入（REINSURE_INCOME_YOY） 分出保费（REINSURE_PREMIUM_YOY） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_YOY） 其中:已赚保费平衡项目（EARNED_PREMIUM_BALANCE_YOY）  \
0                       None                       None                                       None                                    None
1                       None                       None                                       None                                    None

  银行业务利息净收入（BANK_INTEREST_NI_YOY） 其中:银行业务利息收入（BANK_INTEREST_INCOME_YOY） 其中:银行业务利息支出（BANK_INTEREST_EXPENSE_YOY） 非保险业务手续费及佣金净收入（UNINSURANCE_CNI_YOY）  \
0                            None                                  None                                   None                                None
1                            None                                  None                                   None                                None

  其中:非保险业务手续费及佣金收入（UNINSURANCE_CI_YOY） 其中:非保险业务手续费及佣金支出（UNINSURANCE_CE_YOY） 公允价值变动损益（FAIRVALUE_CHANGE_YOY） 赔付支出（COMPENSATE_EXPENSE_YOY）  \
0                                 None                                 None                           None                         None
1                                 None                                 None                           None                         None

  减:摊回赔付支出（AMORTIZE_COMPENSATE_EXPENSE_YOY） 提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_YOY） 减:摊回保险责任准备金（AMORTIZE_INSURANCE_RESERVE_YOY）  \
0                                      None                                     None                                        None
1                                      None                                     None                                        None

  减:摊回分保费用（AMORTIZE_REINSURE_EXPENSE_YOY）
0                                    None
1                                    None

完整利润表（yearly）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型   报告期名称     证券类型代码        公告日期        更新日期   币种  营业总收入（TOTAL_OPERATE_INCOME）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2025-12-31   年报  2025年报  058001001  2026-04-17  2026-04-17  CNY                 1.720542e+11
1  600519.SH  600519  贵州茅台  10002602   通用  2024-12-31   年报  2024年报  058001001  2025-04-03  2026-04-17  CNY                 1.741441e+11

   营业总收入（TOTAL_OPERATE_INCOME_YOY）  营业收入（OPERATE_INCOME）  营业收入（OPERATE_INCOME_YOY）  利息收入（INTEREST_INCOME）  利息收入（INTEREST_INCOME_YOY） 已赚保费(元)  \
0                        -1.200097          1.688381e+11                 -1.206004           3.216069e+09                  -0.889030    None
1                        15.663980          1.708992e+11                 15.711951           3.244918e+09                  13.192487    None

  已赚保费（EARNED_PREMIUM_YOY） 手续费及佣金收入（FEE_COMMISSION_INCOME） 手续费及佣金收入（FEE_COMMISSION_INCOME_YOY） 其他业务收入（OTHER_BUSINESS_INCOME）  \
0                     None                            None                                None                          None
1                     None                            None                                None                          None

  其他业务收入（OTHER_BUSINESS_INCOME_YOY） 营业总收入其他项目（TOI_OTHER） 营业总收入其他项目（TOI_OTHER_YOY）  营业总成本（TOTAL_OPERATE_COST）  营业总成本（TOTAL_OPERATE_COST_YOY）  \
0                              None                 None                     None               5.737082e+10                       5.221275
1                              None                 None                     None               5.452397e+10                      16.105065

   营业成本（OPERATE_COST）  营业成本（OPERATE_COST_YOY）  利息支出（INTEREST_EXPENSE）  利息支出（INTEREST_EXPENSE_YOY）  手续费及佣金支出（FEE_COMMISSION_EXPENSE）  \
0        1.489228e+10                7.997365            1.757760e+08                   67.202163                         103597.22
1        1.378948e+10               16.197558            1.051278e+08                   -7.376492                          94078.17

   手续费及佣金支出（FEE_COMMISSION_EXPENSE_YOY）  研发费用（RESEARCH_EXPENSE）  研发费用（RESEARCH_EXPENSE_YOY） 退保金（SURRENDER_VALUE） 退保金（SURRENDER_VALUE_YOY）  \
0                             10.118235            1.901122e+08                  -12.942491                 None                     None
1                             37.183044            2.183755e+08                   38.763979                 None                     None

  赔付支出净额（NET_COMPENSATE_EXPENSE） 赔付支出净额（NET_COMPENSATE_EXPENSE_YOY） 提取保险合同准备金净额（NET_CONTRACT_RESERVE） 提取保险合同准备金净额（NET_CONTRACT_RESERVE_YOY）  \
0                           None                               None                              None                                  None
1                           None                               None                              None                                  None

  保单红利支出（POLICY_BONUS_EXPENSE） 保单红利支出（POLICY_BONUS_EXPENSE_YOY） 分保费用（REINSURE_EXPENSE） 分保费用（REINSURE_EXPENSE_YOY） 其他业务成本（OTHER_BUSINESS_COST）  \
0                         None                             None                   None                       None                        None
1                         None                             None                   None                       None                        None

  其他业务成本（OTHER_BUSINESS_COST_YOY）  税金及附加（OPERATE_TAX_ADD）  税金及附加（OPERATE_TAX_ADD_YOY）  销售费用（SALE_EXPENSE）  销售费用（SALE_EXPENSE_YOY）  管理费用（MANAGE_EXPENSE）  \
0                            None            2.735423e+10                    1.589778        7.253500e+09               28.624112          8.320062e+09
1                            None            2.692616e+10                   21.102584        5.639300e+09               21.311440          9.315650e+09

   管理费用（MANAGE_EXPENSE_YOY） 上游列名 ME_RESEARCH_EXPENSE（未核实） 上游列名 ME_RESEARCH_EXPENSE_YOY（未核实）  财务费用（FINANCE_EXPENSE）  财务费用（FINANCE_EXPENSE_YOY）  \
0                -10.687267                          None                              None          -8.152403e+08                  44.549771
1                 -4.252468                          None                              None          -1.470220e+09                  17.842033

   其中:利息费用（FE_INTEREST_EXPENSE）  其中:利息费用（FE_INTEREST_EXPENSE_YOY）  其中:利息收入（FE_INTEREST_INCOME）  其中:利息收入（FE_INTEREST_INCOME_YOY） 资产减值损失（ASSET_IMPAIRMENT_LOSS）  \
0                   28734948.29                         98.520027                 8.429882e+08                       -42.925305                          None
1                   14474584.09                         14.653546                 1.476991e+09                       -23.956662                          None

  资产减值损失（ASSET_IMPAIRMENT_LOSS_YOY） 信用减值损失（CREDIT_IMPAIRMENT_LOSS） 信用减值损失（CREDIT_IMPAIRMENT_LOSS_YOY） 营业总成本其他项目（TOC_OTHER） 营业总成本其他项目（TOC_OTHER_YOY）  \
0                              None                           None                               None                 None                     None
1                              None                           None                               None                 None                     None

   加:公允价值变动收益（FAIRVALUE_CHANGE_INCOME）  加:公允价值变动收益（FAIRVALUE_CHANGE_INCOME_YOY）  加:投资收益（INVEST_INCOME）  加:投资收益（INVEST_INCOME_YOY）  \
0                          76162597.66                                24.896184              561176.14                 -93.853722
1                          60980724.35                              1834.690668             9130340.37                 -73.166552

   其中:对联营企业和合营企业的投资收益（INVEST_JOINT_INCOME） 其中:对联营企业和合营企业的投资收益（INVEST_JOINT_INCOME_YOY） 净敞口套期收益（NET_EXPOSURE_INCOME） 净敞口套期收益（NET_EXPOSURE_INCOME_YOY）  \
0                                181873.67                                        None                         None                             None
1                                     None                                        None                         None                             None

  汇兑收益（EXCHANGE_INCOME） 汇兑收益（EXCHANGE_INCOME_YOY）  资产处置收益（ASSET_DISPOSAL_INCOME）  资产处置收益（ASSET_DISPOSAL_INCOME_YOY） 资产减值损失(新)（ASSET_IMPAIRMENT_INCOME）  \
0                  None                      None                     3106625.19                         698.922158                               None
1                  None                      None                      388852.05                         181.055260                               None

  资产减值损失(新)（ASSET_IMPAIRMENT_INCOME_YOY）  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME）  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_YOY）  其他收益（OTHER_INCOME）  \
0                                   None                          17234379.37                               174.131350         28531529.30
1                                   None                         -23248436.03                              -161.388017         21229466.81

   其他收益（OTHER_INCOME_YOY） 营业利润其他项目（OPERATE_PROFIT_OTHER） 营业利润其他项目（OPERATE_PROFIT_OTHER_YOY）  营业利润平衡项目（OPERATE_PROFIT_BALANCE）  \
0               34.395883                           None                               None                               0.0
1              -38.722632                           None                               None                               0.0

  营业利润平衡项目（OPERATE_PROFIT_BALANCE_YOY）  营业利润（OPERATE_PROFIT）  营业利润（OPERATE_PROFIT_YOY）  加:营业外收入（NONBUSINESS_INCOME）  加:营业外收入（NONBUSINESS_INCOME_YOY）  \
0                                 None          1.148090e+11                 -4.076938                  74947039.70                         5.653591
1                                 None          1.196886e+11                 15.408477                  70936575.97                       -18.256675

  其中:非流动资产处置利得（NONCURRENT_DISPOSAL_INCOME） 其中:非流动资产处置利得（NONCURRENT_DISPOSAL_INCOME_YOY）  减:营业外支出（NONBUSINESS_EXPENSE）  减:营业外支出（NONBUSINESS_EXPENSE_YOY）  \
0                                     None                                         None                  1.286356e+08                          6.365059
1                                     None                                         None                  1.209378e+08                         -8.987985

  其中:非流动资产处置净损失（NONCURRENT_DISPOSAL_LOSS） 其中:非流动资产处置净损失（NONCURRENT_DISPOSAL_LOSS_YOY） 加:影响利润总额的其他项目（EFFECT_TP_OTHER） 加:影响利润总额的其他项目（EFFECT_TP_OTHER_YOY）  \
0                                    None                                        None                           None                               None
1                                    None                                        None                           None                               None

   利润总额平衡项目（TOTAL_PROFIT_BALANCE） 利润总额平衡项目（TOTAL_PROFIT_BALANCE_YOY）  利润总额（TOTAL_PROFIT）  利润总额（TOTAL_PROFIT_YOY）  减:所得税（INCOME_TAX）  减:所得税（INCOME_TAX_YOY）  \
0                             0.0                               None        1.147553e+11               -4.081724       2.944494e+10              -2.834338
1                             0.0                               None        1.196386e+11               15.411568       3.030385e+10              15.924259

  加:影响净利润的其他项目（EFFECT_NETPROFIT_OTHER） 加:影响净利润的其他项目（EFFECT_NETPROFIT_OTHER_YOY） 影响净利润的平衡项目（EFFECT_NETPROFIT_BALANCE） 影响净利润的平衡项目（EFFECT_NETPROFIT_BALANCE_YOY）  \
0                                 None                                     None                                 None                                     None
1                                 None                                     None                                 None                                     None

  未确定的投资损失（UNCONFIRM_INVEST_LOSS） 未确定的投资损失（UNCONFIRM_INVEST_LOSS_YOY）  净利润（NETPROFIT）  净利润（NETPROFIT_YOY） 其中:被合并方在合并前实现利润（PRECOMBINE_PROFIT）  \
0                            None                                None    8.531032e+10           -4.504859                               None
1                            None                                None    8.933473e+10           15.238683                               None

  其中:被合并方在合并前实现利润（PRECOMBINE_PROFIT_YOY）  持续经营净利润（CONTINUED_NETPROFIT）  持续经营净利润（CONTINUED_NETPROFIT_YOY） 终止经营净利润（DISCONTINUED_NETPROFIT）  \
0                                   None                  8.531032e+10                         -4.504859                            None
1                                   None                  8.933473e+10                         15.238683                            None

  终止经营净利润（DISCONTINUED_NETPROFIT_YOY）  归属于母公司股东的净利润（PARENT_NETPROFIT）  归属于母公司股东的净利润（PARENT_NETPROFIT_YOY）  少数股东损益（MINORITY_INTEREST）  \
0                                None                    8.232007e+10                           -4.532255               2.990258e+09
1                                None                    8.622815e+10                           15.379966               3.106582e+09

   少数股东损益（MINORITY_INTEREST_YOY）  扣除非经常性损益后的净利润（DEDUCT_PARENT_NETPROFIT）  扣除非经常性损益后的净利润（DEDUCT_PARENT_NETPROFIT_YOY） 净利润其他项目（NETPROFIT_OTHER）  \
0                      -3.744433                            8.229311e+10                                   -4.577640                     None
1                      11.450683                            8.624091e+10                                   15.368492                     None

  净利润其他项目（NETPROFIT_OTHER_YOY） 净利润差额(合计平衡项目)（NETPROFIT_BALANCE） 净利润差额(合计平衡项目)（NETPROFIT_BALANCE_YOY）  基本每股收益（BASIC_EPS）  基本每股收益（BASIC_EPS_YOY）  \
0                         None                             None                                 None              65.66              -4.341492
1                         None                             None                                 None              68.64              15.380736

   稀释每股收益（DILUTED_EPS）  稀释每股收益（DILUTED_EPS_YOY）  其他综合收益（OTHER_COMPRE_INCOME）  其他综合收益（OTHER_COMPRE_INCOME_YOY）  归属于母公司股东的其他综合收益（PARENT_OCI）  \
0                65.66                -4.341492                    -74127.66                        98.076853                   4137381.07
1                68.64                15.380736                  -3854497.18                      -181.746557                  -3854497.18

   归属于母公司股东的其他综合收益（PARENT_OCI_YOY）  归属于少数股东的其他综合收益（MINORITY_OCI） 归属于少数股东的其他综合收益（MINORITY_OCI_YOY） 上游列名 PARENT_OCI_OTHER（未核实） 上游列名 PARENT_OCI_OTHER_YOY（未核实）  \
0                       207.339061                   -4211508.73                             None                       None                           None
1                      -181.746557                          None                             None                       None                           None

  上游列名 PARENT_OCI_BALANCE（未核实） 上游列名 PARENT_OCI_BALANCE_YOY（未核实） 归属于母公司的不能重分类进损益的其他综合收益 归属于母公司的不能重分类进损益的其他综合收益同比增长 上游列名 CREDITRISK_FAIRVALUE_CHANGE（未核实）  \
0                         None                             None                   None                       None                                  None
1                         None                             None                   None                       None                                  None

  上游列名 CREDITRISK_FAIRVALUE_CHANGE_YOY（未核实） 其他权益工具投资公允价值变动 其他权益工具投资公允价值变动同比增长 设定受益计划变动额 设定受益计划变动额同比增长 权益法下不能转损益的其他综合收益 权益法下不能转损益的其他综合收益同比增长  \
0                                      None           None               None      None          None             None                 None
1                                      None           None               None      None          None             None                 None

  上游列名 UNABLE_OCI_OTHER（未核实） 上游列名 UNABLE_OCI_OTHER_YOY（未核实） 上游列名 UNABLE_OCI_BALANCE（未核实） 上游列名 UNABLE_OCI_BALANCE_YOY（未核实）  归属于母公司的将重分类进损益的其他综合收益  \
0                       None                           None                         None                             None             4137381.07
1                       None                           None                         None                             None            -3854497.18

   归属于母公司的将重分类进损益的其他综合收益同比增长 权益法下可转损益的其他综合收益 权益法下可转损益的其他综合收益同比增长 其中:可供出售金融资产公允价值变动损益（AFA_FAIRVALUE_CHANGE） 其中:可供出售金融资产公允价值变动损益（AFA_FAIRVALUE_CHANGE_YOY）  \
0                 207.339061            None                None                                      None                                          None
1                -181.746557            None                None                                      None                                          None

  上游列名 HMI_AFA（未核实） 上游列名 HMI_AFA_YOY（未核实） 现金流量套期储备 现金流量套期储备同比增长  债权投资公允价值变动 债权投资公允价值变动同比增长 债权投资信用减值准备 债权投资信用减值准备同比增长 金融资产重分类计入其他综合收益的金额  \
0              None                  None     None         None -4383407.05           None       None           None               None
1              None                  None     None         None        None           None       None           None               None

  金融资产重分类计入其他综合收益的金额同比增长  外币报表折算差额（CONVERT_DIFF）  外币报表折算差额（CONVERT_DIFF_YOY） 上游列名 ABLE_OCI_OTHER（未核实） 上游列名 ABLE_OCI_OTHER_YOY（未核实） 上游列名 ABLE_OCI_BALANCE（未核实）  \
0                   None              8520788.12                  321.060951                     None                         None                       None
1                   None             -3854497.18                 -181.746557                     None                         None                       None

  上游列名 ABLE_OCI_BALANCE_YOY（未核实） 上游列名 OCI_OTHER（未核实） 上游列名 OCI_OTHER_YOY（未核实） 上游列名 OCI_BALANCE（未核实） 上游列名 OCI_BALANCE_YOY（未核实）  综合收益总额（TOTAL_COMPRE_INCOME）  \
0                           None                None                    None                  None                      None                 8.531025e+10
1                           None                None                    None                  None                      None                 8.933087e+10

   综合收益总额（TOTAL_COMPRE_INCOME_YOY）  归属于母公司股东的综合收益总额（PARENT_TCI）  归属于母公司股东的综合收益总额（PARENT_TCI_YOY）  归属于少数股东的综合收益总额（MINORITY_TCI）  \
0                        -4.500821                 8.232420e+10                        -4.523189                  2.986046e+09
1                        15.226702                 8.622429e+10                        15.367530                  3.106582e+09

   归属于少数股东的综合收益总额（MINORITY_TCI_YOY） 上游列名 PRECOMBINE_TCI（未核实） 上游列名 PRECOMBINE_TCI_YOY（未核实） 上游列名 EFFECT_TCI_BALANCE（未核实） 上游列名 EFFECT_TCI_BALANCE_YOY（未核实）  \
0                         -3.880000                     None                         None                         None                             None
1                         11.450683                     None                         None                         None                             None

  上游列名 TCI_OTHER（未核实） 上游列名 TCI_OTHER_YOY（未核实） 上游列名 TCI_BALANCE（未核实） 上游列名 TCI_BALANCE_YOY（未核实） 上游列名 ACF_END_INCOME（未核实） 上游列名 ACF_END_INCOME_YOY（未核实） 审计意见(境内)  \
0                None                    None                  None                      None                     None                         None     None
1                None                    None                  None                      None                     None                         None     None

  利息净收入（INTEREST_NI） 利息净收入（INTEREST_NI_YOY） 手续费及佣金净收入（FEE_COMMISSION_NI） 手续费及佣金净收入（FEE_COMMISSION_NI_YOY） 营业收入其他项目（OPERATE_INCOME_OTHER）  \
0               None                   None                         None                             None                           None
1               None                   None                         None                             None                           None

  营业收入其他项目（OPERATE_INCOME_OTHER_YOY） 营业收入平衡项目（OPERATE_INCOME_BALANCE） 营业收入平衡项目（OPERATE_INCOME_BALANCE_YOY） 营业支出（OPERATE_EXPENSE） 营业支出（OPERATE_EXPENSE_YOY）  \
0                               None                             None                                 None                  None                      None
1                               None                             None                                 None                  None                      None

  业务及管理费（BUSINESS_MANAGE_EXPENSE） 业务及管理费（BUSINESS_MANAGE_EXPENSE_YOY） 营业支出其他项目（OPERATE_EXPENSE_OTHER） 营业支出其他项目（OPERATE_EXPENSE_OTHER_YOY）  \
0                            None                                None                            None                                None
1                            None                                None                            None                                None

  营业支出平衡项目（OPERATE_EXPENSE_BALANCE） 营业支出平衡项目（OPERATE_EXPENSE_BALANCE_YOY） 审计意见(境外) 其中:代理买卖证券业务净收入（AGENT_SECURITY_NI） 其中:证券承销业务净收入（SECURITY_UNDERWRITE_NI）  \
0                              None                                  None     None                              None                                 None
1                              None                                  None     None                              None                                 None

  其中:受托客户资产管理业务净收入（ASSET_MANAGE_NI） 其中:财务顾问净收入（FINANCE_ADVISER_NI） 其中:保荐业务净收入（RECOMMEND_NI） 其中:基金管理业务净收入（FUND_MANAGE_NI） 其中:基金销售业务净收入（FUND_SALE_NI）  \
0                              None                           None                     None                         None                       None
1                              None                           None                     None                         None                       None

  其中:证券经纪业务净收入（BROKER_NI） 其中:手续费及佣金净收入其他项目（COMMISSION_NI_OTHER） 上游列名 ASSETMANAGE_FEE_NI（未核实） 上游列名 BROKER_FEE_NI（未核实） 上游列名 INVESTBANK_FEE_NI（未核实）  \
0                    None                                  None                         None                    None                        None
1                    None                                  None                         None                    None                        None

  其中:代理买卖证券业务净收入（AGENT_SECURITY_NI_YOY） 其中:证券承销业务净收入（SECURITY_UNDERWRITE_NI_YOY） 其中:受托客户资产管理业务净收入（ASSET_MANAGE_NI_YOY） 其中:财务顾问净收入（FINANCE_ADVISER_NI_YOY）  \
0                                  None                                     None                                  None                               None
1                                  None                                     None                                  None                               None

  其中:保荐业务净收入（RECOMMEND_NI_YOY） 其中:基金管理业务净收入（FUND_MANAGE_NI_YOY） 其中:基金销售业务净收入（FUND_SALE_NI_YOY） 其中:证券经纪业务净收入（BROKER_NI_YOY）  \
0                         None                             None                           None                        None
1                         None                             None                           None                        None

  其中:手续费及佣金净收入其他项目（COMMISSION_NI_OTHER_YOY） 上游列名 ASSETMANAGE_FEE_NI_YOY（未核实） 上游列名 BROKER_FEE_NI_YOY（未核实） 上游列名 INVESTBANK_FEE_NI_YOY（未核实）  \
0                                      None                             None                        None                            None
1                                      None                             None                        None                            None

  其中:保险业务收入（INSURANCE_INCOME） 分保费收入（REINSURE_INCOME） 分出保费（REINSURE_PREMIUM） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE） 其中:已赚保费平衡项目（EARNED_PREMIUM_BALANCE）  \
0                        None                   None                   None                                   None                                None
1                        None                   None                   None                                   None                                None

  银行业务利息净收入（BANK_INTEREST_NI） 其中:银行业务利息收入（BANK_INTEREST_INCOME） 其中:银行业务利息支出（BANK_INTEREST_EXPENSE） 非保险业务手续费及佣金净收入（UNINSURANCE_CNI）  \
0                        None                              None                               None                            None
1                        None                              None                               None                            None

  其中:非保险业务手续费及佣金收入（UNINSURANCE_CI） 其中:非保险业务手续费及佣金支出（UNINSURANCE_CE） 公允价值变动损益（FAIRVALUE_CHANGE） 赔付支出(元) 减:摊回赔付支出（AMORTIZE_COMPENSATE_EXPENSE）  \
0                             None                             None                       None    None                                  None
1                             None                             None                       None    None                                  None

  提取保险责任准备金（EXTRACT_INSURANCE_RESERVE） 减:摊回保险责任准备金（AMORTIZE_INSURANCE_RESERVE） 减:摊回分保费用（AMORTIZE_REINSURE_EXPENSE） 其中:保险业务收入（INSURANCE_INCOME_YOY）  \
0                                 None                                    None                                None                            None
1                                 None                                    None                                None                            None

  分保费收入（REINSURE_INCOME_YOY） 分出保费（REINSURE_PREMIUM_YOY） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_YOY） 其中:已赚保费平衡项目（EARNED_PREMIUM_BALANCE_YOY）  \
0                       None                       None                                       None                                    None
1                       None                       None                                       None                                    None

  银行业务利息净收入（BANK_INTEREST_NI_YOY） 其中:银行业务利息收入（BANK_INTEREST_INCOME_YOY） 其中:银行业务利息支出（BANK_INTEREST_EXPENSE_YOY） 非保险业务手续费及佣金净收入（UNINSURANCE_CNI_YOY）  \
0                            None                                  None                                   None                                None
1                            None                                  None                                   None                                None

  其中:非保险业务手续费及佣金收入（UNINSURANCE_CI_YOY） 其中:非保险业务手续费及佣金支出（UNINSURANCE_CE_YOY） 公允价值变动损益（FAIRVALUE_CHANGE_YOY） 赔付支出（COMPENSATE_EXPENSE_YOY）  \
0                                 None                                 None                           None                         None
1                                 None                                 None                           None                         None

  减:摊回赔付支出（AMORTIZE_COMPENSATE_EXPENSE_YOY） 提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_YOY） 减:摊回保险责任准备金（AMORTIZE_INSURANCE_RESERVE_YOY）  \
0                                      None                                     None                                        None
1                                      None                                     None                                        None

  减:摊回分保费用（AMORTIZE_REINSURE_EXPENSE_YOY）
0                                    None
1                                    None

完整利润表（quarterly）
     证券代码及市场    股票代码  股票简称      机构代码 机构类型         报告期 报告类型    报告期名称     证券类型代码        公告日期        更新日期   币种 审计意见(境内) 审计意见(境外)  营业总收入（TOTAL_OPERATE_INCOME）  \
0  600519.SH  600519  贵州茅台  10002602   通用  2026-09-30  三季度  2026三季度  058001001  2026-10-31  2026-10-31  CNY     None     None                 4.100558e+10
1  600519.SH  600519  贵州茅台  10002602   通用  2026-06-30  二季度  2026二季度  058001001  2026-08-15  2026-08-15  CNY     None     None                 3.757516e+10

   营业总收入（TOTAL_OPERATE_INCOME_QOQ）  营业收入（OPERATE_INCOME）  营业收入（OPERATE_INCOME_QOQ）  利息收入（INTEREST_INCOME）  利息收入（INTEREST_INCOME_QOQ） 已赚保费(元)  \
0                         9.129491          4.026748e+10                  9.440325           7.380977e+08                  -5.511510    None
1                       -31.310495          3.679401e+10                -31.748249           7.811510e+08                  -1.576142    None

  已赚保费（EARNED_PREMIUM_QOQ） 手续费及佣金收入（FEE_COMMISSION_INCOME） 手续费及佣金收入（FEE_COMMISSION_INCOME_QOQ） 其他业务收入（OTHER_BUSINESS_INCOME）  \
0                     None                            None                                None                          None
1                     None                            None                                None                          None

  其他业务收入（OTHER_BUSINESS_INCOME_QOQ） 营业总收入其他项目（TOI_OTHER） 营业总收入其他项目（TOI_OTHER_QOQ）  营业总成本（TOTAL_OPERATE_COST）  营业总成本（TOTAL_OPERATE_COST_QOQ）  \
0                              None                 None                     None               1.354087e+10                      -1.548278
1                              None                 None                     None               1.375382e+10                     -19.999753

   营业成本（OPERATE_COST）  营业成本（OPERATE_COST_QOQ）  利息支出（INTEREST_EXPENSE）  利息支出（INTEREST_EXPENSE_QOQ）  手续费及佣金支出（FEE_COMMISSION_EXPENSE）  \
0        4.171956e+09                5.538102             54452448.09                   52.721264                          33113.64
1        3.953033e+09              -28.396536             35654791.49                  -12.894477                          64815.99

   手续费及佣金支出（FEE_COMMISSION_EXPENSE_QOQ）  研发费用（RESEARCH_EXPENSE）  研发费用（RESEARCH_EXPENSE_QOQ） 退保金（SURRENDER_VALUE） 退保金（SURRENDER_VALUE_QOQ）  \
0                            -48.911310             32726222.72                  -41.156286                 None                     None
1                            -45.197603             55615495.14                   -6.230289                 None                     None

  赔付支出净额（NET_COMPENSATE_EXPENSE） 赔付支出净额（NET_COMPENSATE_EXPENSE_QOQ） 提取保险合同准备金净额（NET_CONTRACT_RESERVE） 提取保险合同准备金净额（NET_CONTRACT_RESERVE_QOQ）  \
0                           None                               None                              None                                  None
1                           None                               None                              None                                  None

  保单红利支出（POLICY_BONUS_EXPENSE） 保单红利支出（POLICY_BONUS_EXPENSE_QOQ） 分保费用（REINSURE_EXPENSE） 分保费用（REINSURE_EXPENSE_QOQ） 其他业务成本（OTHER_BUSINESS_COST）  \
0                         None                             None                   None                       None                        None
1                         None                             None                   None                       None                        None

  其他业务成本（OTHER_BUSINESS_COST_QOQ）  税金及附加（OPERATE_TAX_ADD）  税金及附加（OPERATE_TAX_ADD_QOQ）  销售费用（SALE_EXPENSE）  销售费用（SALE_EXPENSE_QOQ）  管理费用（MANAGE_EXPENSE）  \
0                            None            6.093856e+09                   -5.591168        1.624320e+09                1.485553          1.687267e+09
1                            None            6.454752e+09                  -21.545729        1.600544e+09               -0.325153          1.781591e+09

   管理费用（MANAGE_EXPENSE_QOQ） 上游列名 ME_RESEARCH_EXPENSE（未核实） 上游列名 ME_RESEARCH_EXPENSE_QOQ（未核实）  财务费用（FINANCE_EXPENSE）  财务费用（FINANCE_EXPENSE_QOQ）  \
0                 -5.294384                          None                              None          -1.237381e+08                   2.900542
1                 -3.893293                          None                              None          -1.274344e+08                 -10.043793

   其中:利息费用（FE_INTEREST_EXPENSE）  其中:利息费用（FE_INTEREST_EXPENSE_QOQ）  其中:利息收入（FE_INTEREST_INCOME）  其中:利息收入（FE_INTEREST_INCOME_QOQ） 资产减值损失（ASSET_IMPAIRMENT_LOSS）  \
0                   10878041.96                         91.924875                 1.355279e+08                         2.125381                          None
1                    5667864.54                        -63.115993                 1.327074e+08                        -0.866055                          None

  资产减值损失（ASSET_IMPAIRMENT_LOSS_QOQ） 信用减值损失（CREDIT_IMPAIRMENT_LOSS） 信用减值损失（CREDIT_IMPAIRMENT_LOSS_QOQ）  其他收益（OTHER_INCOME）  其他收益（OTHER_INCOME_QOQ）  \
0                              None                           None                               None          7930396.00              -61.472016
1                              None                           None                               None         20583469.83              592.813747

  营业总成本其他项目（TOC_OTHER） 营业总成本其他项目（TOC_OTHER_QOQ）  加:投资收益（INVEST_INCOME）  加:投资收益（INVEST_INCOME_QOQ）  其中:对联营企业和合营企业的投资收益（INVEST_JOINT_INCOME）  \
0                 None                     None             -782922.97                -235.163576                               -782922.97
1                 None                     None              579241.09                  33.272386                                -70355.29

   其中:对联营企业和合营企业的投资收益（INVEST_JOINT_INCOME_QOQ） 上游列名 ACF_END_INCOME（未核实） 上游列名 ACF_END_INCOME_QOQ（未核实） 汇兑收益（EXCHANGE_INCOME） 汇兑收益（EXCHANGE_INCOME_QOQ）  \
0                                 -1012.813223                     None                         None                  None                      None
1                                  -180.619656                     None                         None                  None                      None

  净敞口套期收益（NET_EXPOSURE_INCOME） 净敞口套期收益（NET_EXPOSURE_INCOME_QOQ）  加:公允价值变动收益（FAIRVALUE_CHANGE_INCOME）  加:公允价值变动收益（FAIRVALUE_CHANGE_INCOME_QOQ）  \
0                         None                             None                          98770759.74                               292.575911
1                         None                             None                          25159658.82                               917.666557

   资产处置收益（ASSET_DISPOSAL_INCOME）  资产处置收益（ASSET_DISPOSAL_INCOME_QOQ）  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME）  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_QOQ）  \
0                      265829.59                        2751.774544                          -2335974.45                              -135.324167
1                        9321.55                         -92.852092                           6612963.95                               -74.428616

  资产减值损失(新)（ASSET_IMPAIRMENT_INCOME） 资产减值损失(新)（ASSET_IMPAIRMENT_INCOME_QOQ）  营业利润（OPERATE_PROFIT）  营业利润（OPERATE_PROFIT_QOQ）  加:营业外收入（NONBUSINESS_INCOME）  \
0                               None                                   None          2.756855e+10                 15.473853                  11790163.78
1                               None                                   None          2.387428e+10                -36.398014                  28555499.96

   加:营业外收入（NONBUSINESS_INCOME_QOQ） 其中:非流动资产处置利得（NONCURRENT_DISPOSAL_INCOME） 其中:非流动资产处置利得（NONCURRENT_DISPOSAL_INCOME_QOQ）  减:营业外支出（NONBUSINESS_EXPENSE）  \
0                       -58.711408                                     None                                         None                    1101940.96
1                       322.435223                                     None                                         None                    7668966.54

   减:营业外支出（NONBUSINESS_EXPENSE_QOQ） 其中:非流动资产处置净损失（NONCURRENT_DISPOSAL_LOSS） 其中:非流动资产处置净损失（NONCURRENT_DISPOSAL_LOSS_QOQ） 营业利润其他项目（OPERATE_PROFIT_OTHER）  \
0                        -85.631167                                    None                                        None                           None
1                       1378.278054                                    None                                        None                           None

  营业利润其他项目（OPERATE_PROFIT_OTHER_QOQ） 营业利润平衡项目（OPERATE_PROFIT_BALANCE） 营业利润平衡项目（OPERATE_PROFIT_BALANCE_QOQ）  利润总额（TOTAL_PROFIT）  利润总额（TOTAL_PROFIT_QOQ）  \
0                               None                             None                                 None        2.757924e+10               15.417649
1                               None                             None                                 None        2.389517e+10              -36.352954

  加:影响利润总额的其他项目（EFFECT_TP_OTHER） 加:影响利润总额的其他项目（EFFECT_TP_OTHER_QOQ） 利润总额平衡项目（TOTAL_PROFIT_BALANCE） 利润总额平衡项目（TOTAL_PROFIT_BALANCE_QOQ）  减:所得税（INCOME_TAX）  \
0                           None                               None                           None                               None       6.895430e+09
1                           None                               None                           None                               None       6.015670e+09

   减:所得税（INCOME_TAX_QOQ）  净利润（NETPROFIT）  净利润（NETPROFIT_QOQ）  持续经营净利润（CONTINUED_NETPROFIT）  持续经营净利润（CONTINUED_NETPROFIT_QOQ） 终止经营净利润（DISCONTINUED_NETPROFIT）  \
0              14.624466    2.068381e+10           15.684520                  2.068381e+10                         15.684520                            None
1             -35.931382    1.787950e+10          -36.493549                  1.787950e+10                        -36.493549                            None

  终止经营净利润（DISCONTINUED_NETPROFIT_QOQ） 净利润其他项目（NETPROFIT_OTHER） 净利润其他项目（NETPROFIT_OTHER_QOQ） 净利润差额(合计平衡项目)（NETPROFIT_BALANCE）  \
0                                None                     None                         None                             None
1                                None                     None                         None                             None

  净利润差额(合计平衡项目)（NETPROFIT_BALANCE_QOQ） 加:影响净利润的其他项目（EFFECT_NETPROFIT_OTHER） 加:影响净利润的其他项目（EFFECT_NETPROFIT_OTHER_QOQ） 影响净利润的平衡项目（EFFECT_NETPROFIT_BALANCE）  \
0                                 None                                 None                                     None                                 None
1                                 None                                 None                                     None                                 None

  影响净利润的平衡项目（EFFECT_NETPROFIT_BALANCE_QOQ） 未确定的投资损失（UNCONFIRM_INVEST_LOSS） 未确认投资损失  少数股东损益（MINORITY_INTEREST）  少数股东损益（MINORITY_INTEREST_QOQ）  \
0                                     None                            None    None               7.332671e+08                      21.174826
1                                     None                            None    None               6.051315e+08                     -33.598246

   归属于母公司股东的净利润（PARENT_NETPROFIT）  归属于母公司股东的净利润（PARENT_NETPROFIT_QOQ）  基本每股收益（BASIC_EPS）  基本每股收益（BASIC_EPS_QOQ）  稀释每股收益（DILUTED_EPS）  稀释每股收益（DILUTED_EPS_QOQ）  \
0                    1.995055e+10                           15.492191              15.96              15.568429                15.96                15.568429
1                    1.727437e+10                          -36.590403              13.81             -36.534926                13.81               -36.534926

  归属于母公司的不能重分类进损益的其他综合收益 归属于母公司的不能重分类进损益的其他综合收益单季环比增长 上游列名 CREDITRISK_FAIRVALUE_CHANGE（未核实） 上游列名 CREDITRISK_FAIRVALUE_CHANGE_QOQ（未核实） 其他权益工具投资公允价值变动  \
0                   None                         None                                  None                                      None           None
1                   None                         None                                  None                                      None           None

  其他权益工具投资公允价值变动单季环比增长 设定受益计划变动额 设定受益计划变动额单季环比增长 权益法下不能转损益的其他综合收益 权益法下不能转损益的其他综合收益单季环比增长 上游列名 UNABLE_OCI_OTHER（未核实） 上游列名 UNABLE_OCI_OTHER_QOQ（未核实）  \
0                 None      None            None             None                   None                       None                           None
1                 None      None            None             None                   None                       None                           None

  上游列名 UNABLE_OCI_BALANCE（未核实） 上游列名 UNABLE_OCI_BALANCE_QOQ（未核实）  归属于母公司的将重分类进损益的其他综合收益  归属于母公司的将重分类进损益的其他综合收益单季环比增长 权益法下可转损益的其他综合收益 权益法下可转损益的其他综合收益单季环比增长  \
0                         None                             None              600562.04                   -89.555942            None                  None
1                         None                             None             5750274.76                    -0.654243            None                  None

  其中:可供出售金融资产公允价值变动损益（AFA_FAIRVALUE_CHANGE） 其中:可供出售金融资产公允价值变动损益（AFA_FAIRVALUE_CHANGE_QOQ） 上游列名 HMI_AFA（未核实） 上游列名 HMI_AFA_QOQ（未核实） 现金流量套期储备 现金流量套期储备单季环比增长  \
0                                      None                                          None              None                  None     None           None
1                                      None                                          None              None                  None     None           None

   债权投资公允价值变动  债权投资公允价值变动单季环比增长 债权投资信用减值准备 债权投资信用减值准备单季环比增长 金融资产重分类计入其他综合收益的金额 金融资产重分类计入其他综合收益的金额单季环比增长  外币报表折算差额（CONVERT_DIFF）  外币报表折算差额单季环比增长  \
0  2269266.30        -70.324241       None             None               None                     None             -1668704.26       12.015734
1  7646868.71        -19.168600       None             None               None                     None             -1896593.95       48.351622

  上游列名 ABLE_OCI_OTHER（未核实） 上游列名 ABLE_OCI_OTHER_QOQ（未核实） 上游列名 ABLE_OCI_BALANCE（未核实） 上游列名 ABLE_OCI_BALANCE_QOQ（未核实） 上游列名 OCI_OTHER（未核实） 上游列名 OCI_OTHER_QOQ（未核实）  \
0                     None                         None                       None                           None                None                    None
1                     None                         None                       None                           None                None                    None

  上游列名 OCI_BALANCE（未核实） 上游列名 OCI_BALANCE_QOQ（未核实）  其他综合收益（OTHER_COMPRE_INCOME）  其他综合收益（OTHER_COMPRE_INCOME_QOQ）  归属于母公司股东的其他综合收益（PARENT_OCI）  \
0                  None                      None                   2780837.50                       -78.767802                    600562.04
1                  None                      None                  13097266.27                       -11.965487                   5750274.76

   归属于母公司股东的其他综合收益（PARENT_OCI_QOQ）  归属于少数股东的其他综合收益（MINORITY_OCI）  归属于少数股东的其他综合收益（MINORITY_OCI_QOQ） 上游列名 PARENT_OCI_OTHER（未核实） 上游列名 PARENT_OCI_OTHER_QOQ（未核实）  \
0                       -89.555942                    2180275.46                        -70.324241                       None                           None
1                        -0.654243                    7346991.51                        -19.168600                       None                           None

  上游列名 PARENT_OCI_BALANCE（未核实） 上游列名 PARENT_OCI_BALANCE_QOQ（未核实）  综合收益总额（TOTAL_COMPRE_INCOME）  综合收益总额（TOTAL_COMPRE_INCOME_QOQ）  归属于母公司股东的综合收益总额（PARENT_TCI）  \
0                         None                             None                 2.068659e+10                        15.615381                 1.995115e+10
1                         None                             None                 1.789260e+10                       -36.480595                 1.728012e+10

   归属于母公司股东的综合收益总额（PARENT_TCI_QOQ）  归属于少数股东的综合收益总额（MINORITY_TCI）  归属于少数股东的综合收益总额（MINORITY_TCI_QOQ） 上游列名 EFFECT_TCI_BALANCE（未核实）  \
0                        15.457234                  7.354474e+08                         20.077248                         None
1                       -36.582770                  6.124785e+08                        -33.455749                         None

  上游列名 EFFECT_TCI_BALANCE_QOQ（未核实） 上游列名 TCI_OTHER（未核实） 上游列名 TCI_OTHER_QOQ（未核实） 上游列名 TCI_BALANCE（未核实） 上游列名 TCI_BALANCE_QOQ（未核实）  \
0                             None                None                    None                  None                      None
1                             None                None                    None                  None                      None

  其中:被合并方在合并前实现利润（PRECOMBINE_PROFIT） 其中:被合并方在合并前实现利润（PRECOMBINE_PROFIT_QOQ） 上游列名 PRECOMBINE_TCI（未核实） 上游列名 PRECOMBINE_TCI_QOQ（未核实）  \
0                               None                                   None                     None                         None
1                               None                                   None                     None                         None

   扣除非经常性损益后的净利润（DEDUCT_PARENT_NETPROFIT）  扣除非经常性损益后的净利润（DEDUCT_PARENT_NETPROFIT_QOQ）  营业总收入（TOTAL_OPERATE_INCOME_YOY）  营业收入（OPERATE_INCOME_YOY）  \
0                            1.986062e+10                                   15.306319                         3.002888                  3.079865
1                            1.722422e+10                                  -36.768606                        -5.233634                 -5.141712

   利息收入（INTEREST_INCOME_YOY） 已赚保费（EARNED_PREMIUM_YOY） 手续费及佣金收入（FEE_COMMISSION_INCOME_YOY） 其他业务收入（OTHER_BUSINESS_INCOME_YOY） 营业总收入其他项目（TOI_OTHER_YOY）  \
0                  -1.029280                     None                                None                              None                     None
1                  -9.370349                     None                                None                              None                     None

   营业总成本（TOTAL_OPERATE_COST_YOY）  营业成本（OPERATE_COST_YOY）  利息支出（INTEREST_EXPENSE_YOY）  手续费及佣金支出（FEE_COMMISSION_EXPENSE_YOY）  研发费用（RESEARCH_EXPENSE_YOY）  \
0                       3.585229               22.471148                   22.641033                            153.084989                  -16.482982
1                      -1.198434                6.376991                  -18.335734                            175.584985                   16.959149

  退保金（SURRENDER_VALUE_YOY） 赔付支出净额（NET_COMPENSATE_EXPENSE_YOY） 提取保险合同准备金净额（NET_CONTRACT_RESERVE_YOY） 保单红利支出（POLICY_BONUS_EXPENSE_YOY）  \
0                     None                               None                                  None                             None
1                     None                               None                                  None                             None

  分保费用（REINSURE_EXPENSE_YOY） 其他业务成本（OTHER_BUSINESS_COST_YOY）  税金及附加（OPERATE_TAX_ADD_YOY）  销售费用（SALE_EXPENSE_YOY）  管理费用（MANAGE_EXPENSE_YOY）  \
0                       None                            None                   -9.092014               33.336734                 -6.712764
1                       None                            None                   -4.762964               -9.324861                  0.385766

  上游列名 ME_RESEARCH_EXPENSE_YOY（未核实）  财务费用（FINANCE_EXPENSE_YOY）  其中:利息费用（FE_INTEREST_EXPENSE_YOY）  其中:利息收入（FE_INTEREST_INCOME_YOY）  \
0                              None                  16.441601                        409.279264                       -10.359434
1                              None                  37.561284                        192.300245                       -35.868765

  资产减值损失（ASSET_IMPAIRMENT_LOSS_YOY） 信用减值损失（CREDIT_IMPAIRMENT_LOSS_YOY）  其他收益（OTHER_INCOME_YOY） 营业总成本其他项目（TOC_OTHER_YOY）  加:投资收益（INVEST_INCOME_YOY）  \
0                              None                               None              309.769305                     None                       None
1                              None                               None              334.978280                     None                 380.930358

  其中:对联营企业和合营企业的投资收益（INVEST_JOINT_INCOME_YOY） 上游列名 ACF_END_INCOME_YOY（未核实） 汇兑收益（EXCHANGE_INCOME_YOY） 净敞口套期收益（NET_EXPOSURE_INCOME_YOY）  \
0                                        None                         None                      None                             None
1                                        None                         None                      None                             None

   加:公允价值变动收益（FAIRVALUE_CHANGE_INCOME_YOY）  资产处置收益（ASSET_DISPOSAL_INCOME_YOY）  信用减值损失(新)（CREDIT_IMPAIRMENT_INCOME_YOY） 资产减值损失(新)（ASSET_IMPAIRMENT_INCOME_YOY）  \
0                              1800.165385                               None                                90.400297                                   None
1                              2176.831005                          -53.69766                               325.181998                                   None

   营业利润（OPERATE_PROFIT_YOY）  加:营业外收入（NONBUSINESS_INCOME_YOY） 其中:非流动资产处置利得（NONCURRENT_DISPOSAL_INCOME_YOY）  减:营业外支出（NONBUSINESS_EXPENSE_YOY）  \
0                  3.172943                        55.910270                                         None                        -98.928486
1                 -7.220834                        78.626092                                         None                        322.715256

  其中:非流动资产处置净损失（NONCURRENT_DISPOSAL_LOSS_YOY） 营业利润其他项目（OPERATE_PROFIT_OTHER_YOY） 营业利润平衡项目（OPERATE_PROFIT_BALANCE_YOY）  利润总额（TOTAL_PROFIT_YOY）  \
0                                        None                               None                                 None                3.582284
1                                        None                               None                                 None               -7.190780

  加:影响利润总额的其他项目（EFFECT_TP_OTHER_YOY） 利润总额平衡项目（TOTAL_PROFIT_BALANCE_YOY）  减:所得税（INCOME_TAX_YOY）  净利润（NETPROFIT_YOY）  持续经营净利润（CONTINUED_NETPROFIT_YOY）  \
0                               None                               None               2.712663            3.875475                          3.875475
1                               None                               None              -7.939874           -6.935994                         -6.935994

  终止经营净利润（DISCONTINUED_NETPROFIT_YOY） 净利润其他项目（NETPROFIT_OTHER_YOY） 净利润差额(合计平衡项目)（NETPROFIT_BALANCE_YOY） 加:影响净利润的其他项目（EFFECT_NETPROFIT_OTHER_YOY）  \
0                                None                         None                                 None                                     None
1                                None                         None                                 None                                     None

  影响净利润的平衡项目（EFFECT_NETPROFIT_BALANCE_YOY） 未确定的投资损失（UNCONFIRM_INVEST_LOSS_YOY）  少数股东损益（MINORITY_INTEREST_YOY）  归属于母公司股东的净利润（PARENT_NETPROFIT_YOY）  \
0                                     None                                None                       6.527048                            3.780531
1                                     None                                None                      -7.832649                           -6.904267

   基本每股收益（BASIC_EPS_YOY）  稀释每股收益（DILUTED_EPS_YOY） 归属于母公司的不能重分类进损益的其他综合收益同比增长 上游列名 CREDITRISK_FAIRVALUE_CHANGE_YOY（未核实） 其他权益工具投资公允价值变动同比增长 设定受益计划变动额同比增长  \
0               3.973941                 3.973941                       None                                      None               None          None
1              -6.689189                -6.689189                       None                                      None               None          None

  权益法下不能转损益的其他综合收益同比增长 上游列名 UNABLE_OCI_OTHER_YOY（未核实） 上游列名 UNABLE_OCI_BALANCE_YOY（未核实）  归属于母公司的将重分类进损益的其他综合收益同比增长 权益法下可转损益的其他综合收益同比增长  \
0                 None                           None                             None                 132.747528                None
1                 None                           None                             None                 -22.444673                None

  其中:可供出售金融资产公允价值变动损益（AFA_FAIRVALUE_CHANGE_YOY） 上游列名 HMI_AFA_YOY（未核实） 现金流量套期储备同比增长 债权投资公允价值变动同比增长 债权投资信用减值准备同比增长 金融资产重分类计入其他综合收益的金额同比增长  \
0                                          None                  None         None           None           None                   None
1                                          None                  None         None           None           None                   None

   外币报表折算差额（CONVERT_DIFF_YOY） 上游列名 ABLE_OCI_OTHER_YOY（未核实） 上游列名 ABLE_OCI_BALANCE_YOY（未核实） 上游列名 OCI_OTHER_YOY（未核实） 上游列名 OCI_BALANCE_YOY（未核实）  \
0                  -84.751279                         None                           None                    None                      None
1                 -125.579815                         None                           None                    None                      None

   其他综合收益（OTHER_COMPRE_INCOME_YOY）  归属于母公司股东的其他综合收益（PARENT_OCI_YOY） 归属于少数股东的其他综合收益（MINORITY_OCI_YOY） 上游列名 PARENT_OCI_OTHER_YOY（未核实）  \
0                       201.932501                       132.747528                             None                           None
1                        76.645953                       -22.444673                             None                           None

  上游列名 PARENT_OCI_BALANCE_YOY（未核实）  综合收益总额（TOTAL_COMPRE_INCOME_YOY）  归属于母公司股东的综合收益总额（PARENT_TCI_YOY）  归属于少数股东的综合收益总额（MINORITY_TCI_YOY）  \
0                             None                         3.903676                         3.793557                          6.982771
1                             None                        -6.903750                        -6.910475                         -6.713632

  上游列名 EFFECT_TCI_BALANCE_YOY（未核实） 上游列名 TCI_OTHER_YOY（未核实） 上游列名 TCI_BALANCE_YOY（未核实） 其中:被合并方在合并前实现利润（PRECOMBINE_PROFIT_YOY） 上游列名 PRECOMBINE_TCI_YOY（未核实）  \
0                             None                    None                      None                                   None                         None
1                             None                    None                      None                                   None                         None

   扣除非经常性损益后的净利润（DEDUCT_PARENT_NETPROFIT_YOY） 利息净收入（INTEREST_NI） 手续费及佣金净收入（FEE_COMMISSION_NI） 营业收入其他项目（OPERATE_INCOME_OTHER） 营业收入平衡项目（OPERATE_INCOME_BALANCE）  \
0                                    2.956129               None                         None                           None                             None
1                                   -7.098790               None                         None                           None                             None

  营业支出（OPERATE_EXPENSE） 业务及管理费（BUSINESS_MANAGE_EXPENSE） 营业支出其他项目（OPERATE_EXPENSE_OTHER） 营业支出平衡项目（OPERATE_EXPENSE_BALANCE） 利息净收入（INTEREST_NI_QOQ）  \
0                  None                            None                            None                              None                   None
1                  None                            None                            None                              None                   None

  手续费及佣金净收入（FEE_COMMISSION_NI_QOQ） 营业收入其他项目（OPERATE_INCOME_OTHER_QOQ） 营业收入平衡项目（OPERATE_INCOME_BALANCE_QOQ） 营业支出（OPERATE_EXPENSE_QOQ）  \
0                             None                               None                                 None                      None
1                             None                               None                                 None                      None

  业务及管理费（BUSINESS_MANAGE_EXPENSE_QOQ） 营业支出其他项目（OPERATE_EXPENSE_OTHER_QOQ） 营业支出平衡项目（OPERATE_EXPENSE_BALANCE_QOQ） 利息净收入（INTEREST_NI_YOY）  \
0                                None                                None                                  None                   None
1                                None                                None                                  None                   None

  手续费及佣金净收入（FEE_COMMISSION_NI_YOY） 营业收入其他项目（OPERATE_INCOME_OTHER_YOY） 营业收入平衡项目（OPERATE_INCOME_BALANCE_YOY） 营业支出（OPERATE_EXPENSE_YOY）  \
0                             None                               None                                 None                      None
1                             None                               None                                 None                      None

  业务及管理费（BUSINESS_MANAGE_EXPENSE_YOY） 营业支出其他项目（OPERATE_EXPENSE_OTHER_YOY） 营业支出平衡项目（OPERATE_EXPENSE_BALANCE_YOY） 其中:代理买卖证券业务净收入（AGENT_SECURITY_NI）  \
0                                None                                None                                  None                              None
1                                None                                None                                  None                              None

  其中:证券承销业务净收入（SECURITY_UNDERWRITE_NI） 其中:受托客户资产管理业务净收入（ASSET_MANAGE_NI） 其中:财务顾问净收入（FINANCE_ADVISER_NI） 其中:保荐业务净收入（RECOMMEND_NI） 其中:基金管理业务净收入（FUND_MANAGE_NI）  \
0                                 None                              None                           None                     None                         None
1                                 None                              None                           None                     None                         None

  其中:基金销售业务净收入（FUND_SALE_NI） 其中:证券经纪业务净收入（BROKER_NI） 其中:手续费及佣金净收入其他项目（COMMISSION_NI_OTHER） 其中:代理买卖证券业务净收入（AGENT_SECURITY_NI_QOQ）  \
0                       None                    None                                  None                                  None
1                       None                    None                                  None                                  None

  其中:证券承销业务净收入（SECURITY_UNDERWRITE_NI_QOQ） 其中:受托客户资产管理业务净收入（ASSET_MANAGE_NI_QOQ） 其中:财务顾问净收入（FINANCE_ADVISER_NI_QOQ） 其中:保荐业务净收入（RECOMMEND_NI_QOQ）  \
0                                     None                                  None                               None                         None
1                                     None                                  None                               None                         None

  其中:基金管理业务净收入（FUND_MANAGE_NI_QOQ） 其中:基金销售业务净收入（FUND_SALE_NI_QOQ） 其中:证券经纪业务净收入（BROKER_NI_QOQ） 其中:手续费及佣金净收入其他项目（COMMISSION_NI_OTHER_QOQ）  \
0                             None                           None                        None                                      None
1                             None                           None                        None                                      None

  其中:代理买卖证券业务净收入（AGENT_SECURITY_NI_YOY） 其中:证券承销业务净收入（SECURITY_UNDERWRITE_NI_YOY） 其中:受托客户资产管理业务净收入（ASSET_MANAGE_NI_YOY） 其中:财务顾问净收入（FINANCE_ADVISER_NI_YOY）  \
0                                  None                                     None                                  None                               None
1                                  None                                     None                                  None                               None

  其中:保荐业务净收入（RECOMMEND_NI_YOY） 其中:基金管理业务净收入（FUND_MANAGE_NI_YOY） 其中:基金销售业务净收入（FUND_SALE_NI_YOY） 其中:证券经纪业务净收入（BROKER_NI_YOY）  \
0                         None                             None                           None                        None
1                         None                             None                           None                        None

  其中:手续费及佣金净收入其他项目（COMMISSION_NI_OTHER_YOY） 其中:保险业务收入（INSURANCE_INCOME） 其中:保险业务收入（INSURANCE_INCOME_QOQ） 分保费收入（REINSURE_INCOME） 分保费收入（REINSURE_INCOME_QOQ）  \
0                                      None                        None                            None                   None                       None
1                                      None                        None                            None                   None                       None

  分出保费（REINSURE_PREMIUM） 分出保费（REINSURE_PREMIUM_QOQ） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_QOQ）  \
0                   None                       None                                   None                                       None
1                   None                       None                                   None                                       None

  其中:已赚保费平衡项目（EARNED_PREMIUM_BALANCE） 其中:已赚保费平衡项目（EARNED_PREMIUM_BALANCE_QOQ） 银行业务利息净收入（BANK_INTEREST_NI） 银行业务利息净收入（BANK_INTEREST_NI_QOQ）  \
0                                None                                    None                        None                            None
1                                None                                    None                        None                            None

  其中:银行业务利息收入（BANK_INTEREST_INCOME） 其中:银行业务利息收入（BANK_INTEREST_INCOME_QOQ） 其中:银行业务利息支出（BANK_INTEREST_EXPENSE） 其中:银行业务利息支出（BANK_INTEREST_EXPENSE_QOQ）  \
0                              None                                  None                               None                                   None
1                              None                                  None                               None                                   None

  非保险业务手续费及佣金净收入（UNINSURANCE_CNI） 非保险业务手续费及佣金净收入（UNINSURANCE_CNI_QOQ） 其中:非保险业务手续费及佣金收入（UNINSURANCE_CI） 其中:非保险业务手续费及佣金收入（UNINSURANCE_CI_QOQ）  \
0                            None                                None                             None                                 None
1                            None                                None                             None                                 None

  其中:非保险业务手续费及佣金支出（UNINSURANCE_CE） 其中:非保险业务手续费及佣金支出（UNINSURANCE_CE_QOQ） 公允价值变动损益（FAIRVALUE_CHANGE） 公允价值变动损益（FAIRVALUE_CHANGE_QOQ） 赔付支出(元)  \
0                             None                                 None                       None                           None    None
1                             None                                 None                       None                           None    None

  赔付支出（COMPENSATE_EXPENSE_QOQ） 减:摊回赔付支出（AMORTIZE_COMPENSATE_EXPENSE） 减:摊回赔付支出（AMORTIZE_COMPENSATE_EXPENSE_QOQ） 提取保险责任准备金（EXTRACT_INSURANCE_RESERVE）  \
0                         None                                  None                                      None                                 None
1                         None                                  None                                      None                                 None

  提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_QOQ） 减:摊回保险责任准备金（AMORTIZE_INSURANCE_RESERVE） 减:摊回保险责任准备金（AMORTIZE_INSURANCE_RESERVE_QOQ）  \
0                                     None                                    None                                        None
1                                     None                                    None                                        None

  减:摊回分保费用（AMORTIZE_REINSURE_EXPENSE） 减:摊回分保费用（AMORTIZE_REINSURE_EXPENSE_QOQ） 其中:保险业务收入（INSURANCE_INCOME_YOY） 分保费收入（REINSURE_INCOME_YOY）  \
0                                None                                    None                            None                       None
1                                None                                    None                            None                       None

  分出保费（REINSURE_PREMIUM_YOY） 减:提取未到期责任准备金（EXTRACT_UNEXPIRE_RESERVE_YOY） 其中:已赚保费平衡项目（EARNED_PREMIUM_BALANCE_YOY） 银行业务利息净收入（BANK_INTEREST_NI_YOY）  \
0                       None                                       None                                    None                            None
1                       None                                       None                                    None                            None

  其中:银行业务利息收入（BANK_INTEREST_INCOME_YOY） 其中:银行业务利息支出（BANK_INTEREST_EXPENSE_YOY） 非保险业务手续费及佣金净收入（UNINSURANCE_CNI_YOY） 其中:非保险业务手续费及佣金收入（UNINSURANCE_CI_YOY）  \
0                                  None                                   None                                None                                 None
1                                  None                                   None                                None                                 None

  其中:非保险业务手续费及佣金支出（UNINSURANCE_CE_YOY） 公允价值变动损益（FAIRVALUE_CHANGE_YOY） 赔付支出（COMPENSATE_EXPENSE_YOY） 减:摊回赔付支出（AMORTIZE_COMPENSATE_EXPENSE_YOY）  \
0                                 None                           None                         None                                      None
1                                 None                           None                         None                                      None

  提取保险责任准备金（EXTRACT_INSURANCE_RESERVE_YOY） 减:摊回保险责任准备金（AMORTIZE_INSURANCE_RESERVE_YOY） 减:摊回分保费用（AMORTIZE_REINSURE_EXPENSE_YOY）
0                                     None                                        None                                    None
1                                     None                                        None                                    None
```
