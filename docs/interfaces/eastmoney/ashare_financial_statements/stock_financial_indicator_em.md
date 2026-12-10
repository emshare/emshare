# A 股主要财务指标接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_financial_indicator/stock_financial_indicator_em.py`

## 接口名称

`stock_financial_indicator_em` / `df_stock_financial_indicator_em`：单只 A 股主要财务指标；report 为报告期累计口径，quarterly 为上游单季度口径，保留原值

## 目标地址

- <https://emweb.securities.eastmoney.com/PC_HSF10/FinanceAnalysis/Index?type=web&code=SZ301389>

## 描述

数据来自东方财富 F10 财务分析。`report` 查询 `RPT_F10_FINANCE_MAINFINADATA`，`quarterly` 查询 `RPT_F10_QTR_MAINFINADATA`。返回 `DataRecordPage`，按报告期倒序，自动翻完全部页。领域记录通过 `as_dict()` 读取，两个 dataset 分别保持字段顺序，不拼成含混的联合表。

本接口报告期口径请求 165 个实测字段，单季度为 26 个实测字段。上游同类函数报告期分支使用 `APP_F10_MAINFINADATA` 专用列组，本接口的字段集覆盖范围更广，不同查询端点的列集合不直接等同。

## dataset 与条件

| dataset | 含义 | 字段与时间 |
| --- | --- | --- |
| `report` | 按报告期的主要财务指标 | 收入、利润、现金流等为年初至报告期末累计值；资产、负债、每股净资产为期末值；另有上游单季增长字段 |
| `quarterly` | 上游提供的单季度主要财务指标 | 已确认的收入、利润与现金流采用单季值，每股净资产为期末值；其余扩展列保留上游口径 |

`start_date` / `end_date` 按 `REPORT_DATE` 筛选，使用 `YYYYMMDD`，包含两端。两端留空取该股票上游现存的全部历史；只给起始日取到北京时间今天；只给结束日只查该日。报告期不等于公告日或更新日，不能用报告期过滤替代披露时点回测。未知 dataset、市场、非法代码、日期和错误文本参数类型在创建客户端前抛 `ValueError`。

每页 50 条，自动分页。报告期报表在一次独立校验中请求 200 条时返回 `9701`，因此使用实测可成功的 50 条。逐股完整取数已覆盖 103 条银行记录和 101 条券商记录并检查跨页完整性。字段定义、口径与独立数值证据已逐项登记，剩余限制见下方。记录身份为证券完整代码和报告期；缺页、重复页或总数漂移会重取，仍不完整抛 `IncompleteReportError`，异常的 `partial` 保留已取得的领域记录。返回空结果时保留字段和中文列。

## 字段语义与单位

已核实的金额使用元，每股指标使用元/股，员工人数使用人，股本数量使用股，币种保留上游 `CURRENCY`。百分数保留上游值，例如 `weighted_roe=3` 表示 3%；流动、速动、现金比率、权益乘数、产权比率、现金流质量比率和银行存贷款比例为倍数。货币资金/流动负债、清算价值比率、流动资产占比及券商监管比率则按百分数保留。完整单位见字段表。

报告期 `EPSJB` 为基本每股收益 `eps`；单季度官网标为摊薄每股收益，映射为 `quarter_eps`。单季度 `ROE_DILUTED` / `JROA` 为摊薄收益率，报告期加权收益率独立保留。`PER_CAPITAL_RESERVE` / `PER_UNASSIGN_PROFIT` 是期末每股余额，不是当季新增额。客户端不自行拆单季、重算每股值或年化。

`SALE_ER_PK` 是期间费用率，分子包括销售、管理、研发及财务费用；`RE_RATIO_PK` 是利润表研发费用/营业收入。`TOTALOPER_RATIO` 是反向比例“营业总收入/研发投入 ×100”，研发投入含费用化和资本化支出。`INTSTCOVRATE` 是利润总额加利息费用后除以利息费用；`INTEREST_COVERAGE_RATIO` 是经营活动现金流量净额/利息费用，两者分别保留。每股息税前利润的分子为利润总额加利息费用、减利息收入。人均净利润使用归母净利润，员工人数不解释为期间平均人数。

同比字段使用相对增长百分数，不是百分点差；报告期中的单季同比、环比字段与 `quarterly` 分别保留，历史修订可能导致两套报表同日值不同。每股净资产同比、权益同比和每股收入也可能受历史股本、复权、精度及可比基数修订影响，不能承诺用本次下载的相邻记录逐条复算。具体限制在字段表中说明。

`TOTAL_SHARE`、`A_FREE_SHARE`、`B_FREE_SHARE` 的数量单位已核实，但历史报告期存在较新股本回填。它们不保证是报告期末快照，也不能直接作为历史每股指标的分母；流通 A 股不等于自由流通股。

银行、券商和保险专项字段保持各自报表口径。银行 `HXYJBCZL` 当前对应核心一级资本充足率，与一级资本及总资本充足率分开，历史监管制度变化见字段说明。券商 `ZYGPGMJZC` 为旧口径自营股票规模/净资本，`PROPRIETARY_CAPITAL` 为自营权益类证券及其衍生品/净资本，`ZYGDSYLZQJZB` 为自营非权益类证券及其衍生品/净资本，均使用母公司监管口径及百分数；已依据正式财报纠正旧网页的“净资产”标签。保险 `NHJZ_CURRENT_AMT` 为寿险及健康险期末内含价值；`NBV_RATE` 跨报告期可能采用 FYP 或 ANP 分母，不能直接视为统一可比口径。

## 空值与缺失字段

`None` 与“没有记录”不是一回事。验证快照的 165 列 report 中，上游 JSON `null` 单元格占比约 38%–52%；单季度 26 列约 7%–9%。report 同时放入通用企业、银行、券商、保险指标，很多空值来自该类公司不适用的专项列；两个 dataset 列数不同，这些比例不能直接比较接口完整性。

每条返回记录的请求字段都必须存在。上游字段存在且值为 JSON `null` 时保留 `None`；缺少请求列会报内容错误；查询没有匹配行时返回空 `items`，但 `fields` 与 DataFrame 列仍保留。文本空串或 `-`、无法转换成数字的值也会被规范化为 `None`。数值 `0` 保持为 `0`，不会和空值合并。

`None` 只说明该指标接口没有给出这个字段的可用值，无法区分行业不适用、该期未返回、不可计算或上游未维护，也不代表余额为零或公司未披露。招商银行 2026 年三季报中 `OVERDUE_LOANS` 上游为 `null`，但公司正式报告披露逾期贷款余额 985.34 亿元；按报告查询时需要保留上游空值，不能据此推断为零。个别关键字段应结合该公司该期正式报告或专项接口确认。

全部 191 列均已逐项登记证据。2026-12-10 收口后，报告期 165 列均有明确验收状态：`YSZKYYSR` 按新版官方模板采用“预收账款/营业收入”，中国平安 2018Q3 预收款项/营业收入与上游值精确一致；`EARNED_PREMIUM`、`COMPENSATE_EXPENSE` 与中国平安保险利润表同名科目在注明期间逐项一致，但保留 2022 年准则切换限制；五项券商风险准备的标签和元单位由新旧官方模板确认，已采样本全为空，不能独立验证分量数值。`ROIC`、`FCFF_FORWARD`、`FCFF_BACK` 已按东方财富掘金量化文档确认标签和单位，F10 精确公式仍未确认；`IS_BZ` 仅确认是上游报表级标记，官方未公开枚举，保留字符串且不转布尔值。`ROICTZ` 的同比可复算不能证明 `ROIC` 的底层定义。

单季度 26 列中，19 个业务字段有官网标签、单位及隆扬电子2026Q3独立三表复算，另 7 列按证券、机构、报告期及季度名称角色核对。这些证据不保证全部历史公式和修订规则可统一复算。单季度三项“滚动环比增长”沿用官网标签，最新样本匹配相邻单季增幅；报告期同名上游列匹配 TTM 相邻期间增幅，两种 dataset 不混用公式。原始响应、官方报告、逐字段台账及不匹配记录保存在 [字段核对证据](../../../../tests/fixtures/eastmoney/financial_indicators_field_evidence.json.gz)，详细结论见 [交付记录](../../../financial-indicators-acceptance-2026-12-07.md)。本接口字段语义已收口；`ROIC`、`FCFF` 的 F10 精确公式与 `IS_BZ` 的官方枚举限制保留在字段说明和证据包中。

## 输入参数 `StockFinancialIndicatorQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"301389"` | 6 位 A 股代码 |
| `market` | `str` | 否 | `"sz"` | 市场：sz 深市 / sh 沪市 / bj 北交所 |
| `dataset` | `str` | 否 | `"report"` | report 按报告期 / quarterly 按单季度；使用上游原始口径，不自行拆分或重算 |
| `start_date` | `str \| None` | 否 | `None` | 报告期起始日 YYYYMMDD；两端留空取全部历史，只给起始取到北京时间今天 |
| `end_date` | `str \| None` | 否 | `None` | 报告期结束日 YYYYMMDD；只给结束只查该日，范围包含两端 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

默认提供当前 dataset 的全部中文列，顺序与领域字段一致，宽表自动分栏展示全部字段。`columns={"code": "证券代码"}` 可覆盖部分列名，完整英文列名也可自行指定；空结果保留列并检查列名冲突。

## 字段映射

### report

报表：`RPT_F10_FINANCE_MAINFINADATA`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码及市场 |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `org_type` | `ORG_TYPE` | — | 机构类型 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `report_type` | `REPORT_TYPE` | — | 报告类型 |
| `report_name` | `REPORT_DATE_NAME` | — | 报告期名称 |
| `security_type` | `SECURITY_TYPE_CODE` | — | 证券类型代码 |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |
| `update_date` | `UPDATE_DATE` | — | 更新日期 |
| `currency` | `CURRENCY` | — | 币种 |
| `eps` | `EPSJB` | 元/股 | 基本每股收益 |
| `deducted_eps` | `EPSKCJB` | 元/股 | 扣非每股收益 |
| `diluted_eps` | `EPSXS` | 元/股 | 稀释每股收益 |
| `bps` | `BPS` | 元/股 | 每股净资产 |
| `capital_reserve_per_share` | `MGZBGJ` | 元/股 | 每股公积金 |
| `undistributed_profit_per_share` | `MGWFPLR` | 元/股 | 每股未分配利润 |
| `operating_cash_flow_per_share` | `MGJYXJJE` | 元/股 | 每股经营现金流 |
| `revenue` | `TOTALOPERATEREVE` | 元 | 营业总收入 |
| `gross_profit` | `MLR` | 元 | 毛利润 |
| `parent_net_profit` | `PARENTNETPROFIT` | 元 | 归属净利润 |
| `deducted_net_profit` | `KCFJCXSYJLR` | 元 | 扣非净利润 |
| `revenue_yoy` | `TOTALOPERATEREVETZ` | % | 营业总收入同比增长 |
| `parent_net_profit_yoy` | `PARENTNETPROFITTZ` | % | 归属净利润同比增长 |
| `deducted_net_profit_yoy` | `KCFJCXSYJLRTZ` | % | 扣非净利润同比增长；累计扣非归母净利润相对上年同期的增长百分数；当前下载利润表历史176组中169组可复算，其余7组不一致，保留上游值，不按当前报表覆盖历史可比基数。 |
| `revenue_rolling_qoq` | `YYZSRGDHBZC` | % | 营业总收入滚动环比增长；报告期样本按截至本季TTM与截至上季TTM的相对增长率核对，普通企业与北交所32组吻合；不套用单季度dataset的同名列公式。 |
| `parent_net_profit_rolling_qoq` | `NETPROFITRPHBZC` | % | 归属净利润滚动环比增长；报告期样本为TTM相对上季TTM增长率；当前历史167组中150组可复算，其余17组不一致，保留上游历史修订口径，不与单季度dataset混算。 |
| `deducted_net_profit_rolling_qoq` | `KFJLRGDHBZC` | % | 扣非净利润滚动环比增长；报告期样本为扣非归母净利润TTM相对上季TTM增长率；当前历史167组中136组可复算，其余31组不一致，保留上游历史修订口径，不与单季度dataset混算。 |
| `weighted_roe` | `ROEJQ` | % | 加权净资产收益率 |
| `deducted_weighted_roe` | `ROEKCJQ` | % | 扣非加权净资产收益率 |
| `weighted_roa` | `ZZCJLL` | % | 加权总资产收益率 |
| `net_margin` | `XSJLL` | % | 净利率 |
| `gross_margin` | `XSMLL` | % | 毛利率 |
| `advance_receipts_revenue_ratio` | `YSZKYYSR` | 倍 | 预收账款/营业收入；新版官方F10财务分析模板标注为预收账款/营业收入（2026-12-10核对），旧版模板写营业总收入。中国平安2018Q3样本：预收款项3,269,000,000元/营业收入752,478,000,000元=0.004344313056，与上游0.004344313056一致；保留原值，不把合同负债并入预收款项。 |
| `sales_cash_flow_revenue_ratio` | `XSJXLYYSR` | 倍 | 销售净现金流/营业总收入 |
| `operating_cash_flow_revenue_ratio` | `JYXJLYYSR` | 倍 | 经营净现金流/营业总收入 |
| `effective_tax_rate` | `TAXRATE` | % | 实际税率 |
| `current_ratio` | `LD` | 倍 | 流动比率 |
| `quick_ratio` | `SD` | 倍 | 速动比率 |
| `cash_flow_ratio` | `XJLLB` | 倍 | 现金流量比率 |
| `debt_asset_ratio` | `ZCFZL` | % | 资产负债率 |
| `equity_multiplier` | `QYCS` | 倍 | 权益乘数 |
| `debt_equity_ratio` | `CQBL` | 倍 | 产权比率 |
| `total_asset_turnover_days` | `ZZCZZTS` | 天 | 总资产周转天数 |
| `inventory_turnover_days` | `CHZZTS` | 天 | 存货周转天数 |
| `receivable_turnover_days` | `YSZKZZTS` | 天 | 应收账款周转天数 |
| `total_asset_turnover` | `TOAZZL` | 次 | 总资产周转率 |
| `inventory_turnover` | `CHZZL` | 次 | 存货周转率 |
| `receivable_turnover` | `YSZKZZL` | 次 | 应收账款周转率 |
| `total_deposits` | `TOTALDEPOSITS` | 元 | 存款总额 |
| `gross_loans` | `GROSSLOANS` | 元 | 贷款总额 |
| `loan_deposit_ratio` | `LTDRR` | 倍 | 存贷款比例 |
| `capital_adequacy_ratio` | `NEWCAPITALADER` | % | 资本充足率 |
| `core_tier1_capital_adequacy_ratio` | `HXYJBCZL` | % | 核心一级资本充足率；现行监管口径的集团核心一级资本充足率；招商银行2026Q3样本为高级法14.39%。旧监管制度的历史数据可能沿用核心资本口径，不能跨制度视为同一可比定义。 |
| `npl_ratio` | `NONPERLOAN` | % | 不良贷款率 |
| `npl_provision_coverage` | `BLDKBBL` | % | 不良贷款拨备覆盖率 |
| `net_capital_amount` | `NZBJE` | 元 | 资本净额 |
| `total_investment_yield` | `TOTAL_ROI` | % | 总投资收益率；平安2022年度样本与正式年报2.5%一致；该报告平均投资资产使用Modified Dietz方法。不能据此统一其他公司及非年度期间的分母或年化规则。 |
| `net_investment_yield` | `NET_ROI` | % | 净投资收益率；平安2026H1与前三季度样本分别匹配年化后的2.8%与3.33%；客户端保留原值，不统一年化其他历史期间。 |
| `earned_premium` | `EARNED_PREMIUM` | 元 | 已赚保费；沿用官网标签；中国平安2021年报、2024-2026各期与保险利润表EARNED_PREMIUM逐项一致，2022年会计准则切换期部分季度与年度值不同，不能视为跨准则统一口径。 |
| `claim_expense` | `COMPENSATE_EXPENSE` | 元 | 赔付支出；沿用官网标签；中国平安2018-2022年各期与保险利润表COMPENSATE_EXPENSE一致，2022年切换期部分季度为空或与旧口径不同；不等同IFRS17保险服务费用。 |
| `surrender_rate` | `SURRENDER_RATE_LIFE` | % | 退保率 |
| `solvency_adequacy_ratio` | `SOLVENCY_AR` | % | 偿付能力充足率 |
| `net_capital` | `JZB` | 元 | 净资本 |
| `net_assets` | `JZC` | 元 | 净资产 |
| `net_capital_net_assets_ratio` | `JZBJZC` | % | 净资本/净资产 |
| `proprietary_stock_net_capital_ratio` | `ZYGPGMJZC` | % | 自营股票规模/净资本；母公司期末监管口径的自营股票规模/净资本，不与现代自营权益类证券及衍生品口径合并。 |
| `proprietary_nonequity_net_capital_ratio` | `ZYGDSYLZQJZB` | % | 自营非权益类证券及其衍生品/净资本；母公司监管风险控制口径，不是合并财报口径 |
| `operating_risk_reserve` | `YYFXZB` | 元 | 营运风险准备；旧版与新版官方F10模板均确认标签和元单位；已采券商101条历史样本全部为空，尚无该分量的非空独立数值证据，保留null，不以风险准备合计代替。 |
| `brokerage_risk_reserve` | `JJYWFXZB` | 元 | 经纪业务风险准备；旧版与新版官方F10模板均确认标签和元单位；已采券商101条历史样本全部为空，尚无该分量的非空独立数值证据，保留null，不以风险准备合计代替。 |
| `proprietary_trading_risk_reserve` | `ZQZYYWFXZB` | 元 | 证券自营业务风险准备；旧版与新版官方F10模板均确认标签和元单位；已采券商101条历史样本全部为空，尚无该分量的非空独立数值证据，保留null，不以风险准备合计代替。 |
| `underwriting_risk_reserve` | `ZQCXYWFXZB` | 元 | 证券承销业务风险准备；旧版与新版官方F10模板均确认标签和元单位；已采券商101条历史样本全部为空，尚无该分量的非空独立数值证据，保留null，不以风险准备合计代替。 |
| `margin_trading_risk_reserve` | `RZRQYWFXZB` | 元 | 融资融券业务风险准备；旧版与新版官方F10模板均确认标签和元单位；已采券商101条历史样本全部为空，尚无该分量的非空独立数值证据，保留null，不以风险准备合计代替。 |
| `eps_yoy` | `EPSJBTZ` | % | 基本每股收益同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `bps_yoy` | `BPSTZ` | % | 每股净资产同比增长；保留上游每股净资产同比百分数。普通企业及北交所当前期可用未取整归母净资产/历史股本交叉核对；金融企业的其他权益扣减、配股除权与历史报表重述基数不一致，不能用返回BPS或TOTAL_SHARE自行重算全部历史。 |
| `capital_reserve_per_share_yoy` | `MGZBGJTZ` | % | 每股公积金同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `undistributed_profit_per_share_yoy` | `MGWFPLRTZ` | % | 每股未分配利润同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `operating_cash_flow_per_share_yoy` | `MGJYXJJETZ` | % | 每股经营现金流同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `weighted_roe_yoy` | `ROEJQTZ` | % | 加权净资产收益率同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `weighted_roa_yoy` | `ZZCJLLTZ` | % | 加权总资产收益率同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `debt_asset_ratio_yoy` | `ZCFZLTZ` | % | 资产负债率同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `report_year` | `REPORT_YEAR` | — | 报告年度 |
| `roic` | `ROIC` | % | 投入资本回报率；东方财富掘金量化文档将ROIC定义为归母净利润/平均归母投入资本，单位%。F10上游值保留原样；301389 2026Q3上游3.182437%介于累计口径2.59%与年化3.45%候选之间，F10具体分母、平均期间和年化规则仍未确认。 |
| `roic_yoy` | `ROICTZ` | % | ROIC同比增长；上游ROIC字段的相对同比增长；37组历史值按(本期ROIC-上年同期ROIC)/abs(上年同期ROIC)×100复算吻合。ROIC标签和百分数单位见掘金量化文档，但F10底层分母与年化规则仍未确认，不能据此断言统一收益或投入资本口径。 |
| `new_business_value` | `NBV_LIFE` | 元 | 寿险及健康险新业务价值；年初至报告期累计新业务价值，按公司公布假设；不是当季利润 |
| `new_business_value_margin` | `NBV_RATE` | % | 新业务价值率；保留公司/报告期原始定义。平安2026Q3上游为首年保费FYP口径24%，2026H1为年化新保费ANP口径29%；同列不同报告期分母口径会变化，不能宣称统一ANP/FYP。 |
| `embedded_value` | `NHJZ_CURRENT_AMT` | 元 | 寿险及健康险内含价值；报告期末寿险及健康险业务内含价值。 |
| `total_assets` | `TOTAL_ASSETS_PK` | 元 | 总资产；独立复核公式：balance.TOTAL_ASSETS。期末合并总资产；与同报告期资产负债表 TOTAL_ASSETS 一致。 |
| `operating_revenue` | `OPERATE_INCOME_PK` | 元 | 营业收入；独立复核公式：income.OPERATE_INCOME。年初至报告期末累计营业收入；与利润表 OPERATE_INCOME 一致。 |
| `operating_profit` | `OPERATE_PROFIT_PK` | 元 | 营业利润；独立复核公式：income.OPERATE_PROFIT。年初至报告期末累计营业利润；与利润表 OPERATE_PROFIT 一致。 |
| `operating_cash_flow` | `NETCASH_OPERATE_PK` | 元 | 经营活动现金流量净额；独立复核公式：cash_flow.NETCASH_OPERATE。年初至报告期末累计现金流量净额；与同报告期合并现金流量表对应科目一致。 |
| `investing_cash_flow` | `NETCASH_INVEST_PK` | 元 | 投资活动现金流量净额；独立复核公式：cash_flow.NETCASH_INVEST。年初至报告期末累计现金流量净额；与同报告期合并现金流量表对应科目一致。 |
| `financing_cash_flow` | `NETCASH_FINANCE_PK` | 元 | 筹资活动现金流量净额；独立复核公式：cash_flow.NETCASH_FINANCE。年初至报告期末累计现金流量净额；与同报告期合并现金流量表对应科目一致。 |
| `period_expense_ratio` | `SALE_ER_PK` | % | 期间费用率；独立复核公式：(SALE_EXPENSE+MANAGE_EXPENSE+RESEARCH_EXPENSE+FINANCE_EXPENSE)/OPERATE_INCOME*100。销售、管理、研发及财务费用之和除以营业收入乘100；不是仅销售费用率。 |
| `research_expense_ratio` | `RE_RATIO_PK` | % | 研发费用率；独立复核公式：RESEARCH_EXPENSE/OPERATE_INCOME*100。利润表费用化研发费用除以营业收入乘100。 |
| `operating_revenue_yoy` | `OI_YOYRATIO_PK` | % | 营业收入同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `total_assets_yoy` | `TA_YOYRATIO_PK` | % | 总资产同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `total_equity_yoy` | `EQUITY_YOYRATIO_PK` | % | 所有者权益同比增长；保留上游合并所有者权益同比。多数时期等于正式资产负债表TOTAL_EQUITY_YOY；301389 2022年报和601318 2022年报存在修订/可比基数差异，因此不承诺用当前下载的上年值逐条复算。 |
| `total_equity` | `TOTAL_EQUITY_PK` | 元 | 所有者权益合计；独立复核公式：balance.TOTAL_EQUITY。期末合并所有者权益，含少数股东权益；与资产负债表 TOTAL_EQUITY 一致。 |
| `total_shares` | `TOTAL_SHARE` | 股 | 总股本；上游附加的总股本。历史报告期存在较新股本回填，不保证是报告期末股本，不能用于历史截面或自行重算每股指标。官方股本表及页面万股显示换算已核对。 |
| `listed_a_shares` | `A_FREE_SHARE` | 股 | 已上市流通A股；上游附加的已上市流通A股数量。历史报告期存在较新股本回填，不保证报告期末值；不等于自由流通股FREELIQCI_SHARES。 |
| `listed_b_shares` | `B_FREE_SHARE` | 股 | 已上市流通B股；上游附加的已上市流通B股数量。B股实样200557500与正式股本变动表相符；历史报告期不保证同期快照，null与0分别保留。 |
| `quarter_revenue_yoy` | `DJD_TOI_YOY` | % | 单季营业总收入同比增长；单季金额与上年同季金额的相对增长率，单位百分数。取报告期报表自身的单季增长字段；历史修订值与单季度报表可能不一致，部分旧期也不能由当前累计值精确复算。保留各报表原值，不跨报表替换或统一重算。 |
| `quarter_parent_net_profit_yoy` | `DJD_DPNP_YOY` | % | 单季归属净利润同比增长；单季金额与上年同季金额的相对增长率，单位百分数。取报告期报表自身的单季增长字段；历史修订值与单季度报表可能不一致，部分旧期也不能由当前累计值精确复算。保留各报表原值，不跨报表替换或统一重算。 |
| `quarter_deducted_net_profit_yoy` | `DJD_DEDUCTDPNP_YOY` | % | 单季扣非净利润同比增长；单季金额与上年同季金额的相对增长率，单位百分数。取报告期报表自身的单季增长字段；历史修订值与单季度报表可能不一致，部分旧期也不能由当前累计值精确复算。保留各报表原值，不跨报表替换或统一重算。 |
| `quarter_revenue_qoq` | `DJD_TOI_QOQ` | % | 单季营业总收入环比增长；单季金额与前一季度金额的相对增长率，单位百分数。取报告期报表自身的单季增长字段；历史修订值与单季度报表可能不一致，部分旧期也不能由当前累计值精确复算。保留各报表原值，不跨报表替换或统一重算。 |
| `quarter_parent_net_profit_qoq` | `DJD_DPNP_QOQ` | % | 单季归属净利润环比增长；单季金额与前一季度金额的相对增长率，单位百分数。取报告期报表自身的单季增长字段；历史修订值与单季度报表可能不一致，部分旧期也不能由当前累计值精确复算。保留各报表原值，不跨报表替换或统一重算。 |
| `quarter_deducted_net_profit_qoq` | `DJD_DEDUCTDPNP_QOQ` | % | 单季扣非净利润环比增长；单季金额与前一季度金额的相对增长率，单位百分数。取报告期报表自身的单季增长字段；历史修订值与单季度报表可能不一致，部分旧期也不能由当前累计值精确复算。保留各报表原值，不跨报表替换或统一重算。 |
| `gross_margin_yoy` | `XSMLL_TB` | % | 毛利率同比增长；年初至报告期末累计指标或期末余额与上年同报告期比较的相对增长率；不是百分点差。保留上游原始精度和修订口径，不由客户端重算。 |
| `revenue_per_share` | `PER_TOI` | 元/股 | 每股营业总收入；年初至报告期末营业总收入的每股值；普通企业及北交所多期可由正式利润表/同期股本复算。历史注册资本、股份变动及报表修订可能造成精度或分母差异，不使用同条TOTAL_SHARE重算。 |
| `operating_revenue_per_share` | `PER_OI` | 元/股 | 每股营业收入；年初至报告期末营业收入的每股值，区别于营业总收入；历史股本/重述限制同每股营业总收入。 |
| `ebit_per_share` | `PER_EBIT` | 元/股 | 每股息税前利润；年初至报告期末每股息税前利润；已独立匹配利润总额加利息费用再减利息收入后除以同期报表股本，不能用财务费用净额或只加利息费用替代。历史股本/修订影响保留原值。 |
| `employee_count` | `STAFF_NUM` | 人 | 员工人数；报告披露的员工人数；923与官方CompanySurvey的雇员人数EMP_NUM及该公司2025年报期一致。空值不代表人数为零，未证实其为期间平均人数。 |
| `revenue_per_employee` | `AVG_TOI` | 元/人 | 人均营业总收入；年初至报告期末营业总收入除以该条员工人数，未年化；不表示平均员工人数口径。 |
| `parent_net_profit_per_employee` | `AVG_NET_PROFIT` | 元/人 | 人均归母净利润；年初至报告期末归属于母公司股东的净利润除以该条员工人数。五类企业多期与归母净利润一致；不是合并净利润除以人数。 |
| `prepayment_turnover` | `PREPAID_ACCOUNTS_RATIO` | 次 | 预付账款周转率；独立复核公式：营业成本 / ((期初预付款项+期末预付款项)/2)。预付账款周转率 |
| `payable_turnover` | `ACCOUNTS_PAYABLE_TR` | 次 | 应付账款周转率；独立复核公式：营业成本 / ((期初应付账款+期末应付账款)/2)。应付账款周转率 |
| `fixed_asset_turnover` | `FIXED_ASSET_TR` | 次 | 固定资产周转率；独立复核公式：营业收入 / ((期初固定资产+期末固定资产)/2)。固定资产周转率 |
| `current_asset_turnover` | `CURRENT_ASSET_TR` | 次 | 流动资产周转率；独立复核公式：营业收入 / ((期初流动资产合计+期末流动资产合计)/2)。流动资产周转率 |
| `prepayment_turnover_days` | `PREPAID_ACCOUNTS_TDAYS` | 天 | 预付账款周转天数；独立复核公式：累计月数×30 / 预付账款周转率。预付账款周转天数 |
| `inventory_turnover_yoy` | `INVENTORY_TR_YOY` | % | 存货周转率同比增长；独立复核公式：(本期存货周转率-上年同报告期存货周转率)/abs(上年同报告期存货周转率)×100。存货周转率同比增长 |
| `payable_turnover_days` | `PAYABLE_TDAYS` | 天 | 应付账款周转天数；独立复核公式：累计月数×30 / 应付账款周转率。应付账款周转天数 |
| `operating_cycle` | `OPERATE_CYCLE` | 天 | 营业周期；独立复核公式：累计月数×30/round(存货周转率,4)+累计月数×30/round(应收账款周转率,4)；上游中间值四位小数导致与两个返回天数直接求和有微差。营业周期 |
| `conservative_quick_ratio` | `GUARD_SPEED_RATIO` | 倍 | 保守速动比率；独立复核公式：(货币资金+交易性金融资产+应收账款+应收票据+其他应收款合计) / 流动负债合计。保守速动比率 |
| `cash_ratio` | `CASH_RATIO` | 倍 | 现金比率；独立复核公式：(货币资金+交易性金融资产) / 流动负债合计。现金比率 |
| `cash_interest_coverage` | `INTEREST_COVERAGE_RATIO` | 倍 | 现金流量利息保障倍数；独立复核公式：经营活动现金流量净额/利润表利息费用；不同于INTSTCOVRATE的利润口径。现金流量利息保障倍数 |
| `current_asset_ratio` | `CA_TA` | % | 流动资产占比；独立复核公式：流动资产合计 / 总资产×100。流动资产占比 |
| `noncurrent_asset_ratio` | `NCA_TA` | % | 非流动资产占比；独立复核公式：非流动资产合计 / 总资产×100。非流动资产占比 |
| `liquidation_ratio` | `LIQUIDATION_RATIO` | % | 清算价值比率；独立复核公式：(总资产-无形资产-递延所得税资产) / 总负债×100。清算价值比率 |
| `interest_bearing_debt_ratio` | `INTEREST_DEBT_RATIO` | % | 有息负债率；独立复核公式：(短期借款+长期借款+应付债券+一年内到期非流动负债+租赁负债) / 总资产×100。有息负债率 |
| `cash_current_liabilities_ratio` | `FC_LIABILITIES` | % | 货币资金/流动负债；独立复核公式：货币资金 / 流动负债合计×100。货币资金/流动负债 |
| `fcff_forward` | `FCFF_FORWARD` | 元 | 企业自由现金流（前瞻）；东方财富掘金量化文档定义企业自由现金流FCFF为元口径；公开F10字段映射将FORWARD标为前瞻。301389 2026Q3上游345,465,618.76元，与CFO减长期资产购建、CFO加税后利息减资本开支候选均不一致，F10具体公式仍未确认。 |
| `fcff_back` | `FCFF_BACK` | 元 | 企业自由现金流（回溯）；东方财富掘金量化文档定义企业自由现金流FCFF为元口径；公开F10字段映射将BACK标为回溯。301389 2026Q3上游-113,812,459.33元，与NOPAT减长期资产购建候选不一致，F10具体公式仍未确认。 |
| `sales_cash_revenue_ratio` | `SS_OI` | 倍 | 销售收现/营业收入；独立复核公式：销售商品提供劳务收到现金 / 营业收入。销售收现/营业收入 |
| `sales_cash_asset_ratio` | `SS_TA` | 倍 | 销售收现/总资产；独立复核公式：销售商品提供劳务收到现金 / 期末总资产。销售收现/总资产 |
| `operating_cash_profit_ratio` | `NCO_OP` | 倍 | 经营现金流/营业利润；独立复核公式：经营活动现金流量净额 / 营业利润。经营现金流/营业利润 |
| `operating_cash_net_profit_ratio` | `NCO_NETPROFIT` | 倍 | 经营现金流/净利润；独立复核公式：经营活动现金流量净额 / 合并净利润（不是归母净利润）。经营现金流/净利润 |
| `operating_cash_fixed_asset_ratio` | `NCO_FIXED` | 倍 | 经营现金流/固定资产；独立复核公式：经营活动现金流量净额 / 期末固定资产（不含在建工程）。经营现金流/固定资产 |
| `tier1_capital_adequacy_ratio` | `FIRST_ADEQUACY_RATIO` | % | 一级资本充足率；期末集团监管资本口径；招商银行样本采用高级法。不是核心一级资本充足率，也不是母公司单体口径。 |
| `net_interest_spread` | `NET_INTEREST_SPREAD` | % | 净利差；总生息资产平均收益率减总计息负债平均成本率；年初至报告期末累计期间的年化指标，Q3不是7-9月单季净利差1.75%。 |
| `net_interest_margin` | `NET_INTEREST_MARGIN` | % | 净息差（净利息收益率）；净利息收入除以总生息资产平均余额；年初至报告期末累计期间的年化指标。 |
| `loans_and_advances` | `LOAN_ADVANCES` | 元 | 贷款和垫款（资产负债表）；合并资产负债表贷款和垫款账面值；包括按各计量类别计算的减值/公允价值及应计利息影响。不能直接称“贷款净额”后用GROSSLOANS减贷款损失准备验证：管理层表中不含应计利息的贷款和垫款净额是7,184,811百万元，和本字段不同。 |
| `non_performing_loans` | `NON_PERFORMING_LOAN` | 元 | 不良贷款余额；报告期末集团不良贷款金额，与NONPERLOAN不良贷款率区分。 |
| `overdue_loans` | `OVERDUE_LOANS` | 元 | 逾期贷款余额；报告期末集团逾期贷款总额；招商银行定义贷款本金或利息逾期超过1天即为逾期。2026Q3上游null但报告披露985.34亿元，不能把null解释为零或报告未披露。 |
| `loan_provision_ratio` | `LOAN_PROVISION_RATIO` | % | 贷款拨备率；贷款损失准备除以贷款和垫款总额。与拨备覆盖率BLDKBBL（分母不良贷款）不同。 |
| `cost_to_income_ratio` | `REVENUE_RATIO` | % | 成本收入比；业务及管理费除以营业收入；年初至报告期末累计期间集团口径。 |
| `total_liabilities` | `LIABILITY` | 元 | 负债总额；报告期末合并口径负债总额，不是券商监管风险表中净资本/负债指标使用的负债。 |
| `risk_reserves_total` | `CAPITAL_PROVISIONS_SUM` | 元 | 各项风险准备之和；母公司监管风险控制口径，不是合并财报口径 |
| `risk_coverage_ratio` | `RISK_COVERAGE` | % | 风险覆盖率；母公司监管风险控制口径，不是合并财报口径 |
| `capital_leverage_ratio` | `CAPITAL_LEVERAGE_RATIO` | % | 资本杠杆率；母公司监管风险控制口径，不是合并财报口径 |
| `liquidity_coverage_ratio` | `LIQUIDITY_COVERAGE_RATIO` | % | 流动性覆盖率；母公司监管风险控制口径，不是合并财报口径 |
| `net_stable_funding_ratio` | `NET_FUNDING_RATIO` | % | 净稳定资金率；母公司监管风险控制口径，不是合并财报口径 |
| `net_capital_liabilities_ratio` | `NET_CAPITAL_LIABILITIES` | % | 净资本/负债；母公司监管风险控制口径，不是合并财报口径 |
| `net_assets_liabilities_ratio` | `NET_ASSETS_LIABILITIES` | % | 净资产/负债；母公司监管风险控制口径，不是合并财报口径 |
| `proprietary_equity_net_capital_ratio` | `PROPRIETARY_CAPITAL` | % | 自营权益类证券及其衍生品/净资本；母公司监管风险控制口径，不是合并财报口径 |
| `is_bz` | `IS_BZ` | — | 上游报表标记 IS_BZ；上游报表级标记，保留原始字符串，不转布尔值。001237、301531、603407仅在上市前2025年报为1，上市后各期为0；8xxxxx、A/Q开头非上市或申报期样本也出现1。官方未公开枚举定义，不能确定=1代表的具体申报或报表类型。 |
| `research_staff_count` | `RDPERSONNEL` | 人 | 研发人员数量；报告披露的研发人员数量；不把空值解释为没有研发人员。 |
| `research_staff_ratio` | `PRATIO` | % | 研发人员占比；研发人员数量占员工总人数的比例，保留上游百分数原值。 |
| `research_expenditure` | `RDEXPEND` | 元 | 研发投入金额；年初至报告期末研发投入总额，含费用化及资本化研发支出；不必等于利润表研发费用。 |
| `research_capitalization_ratio` | `RCAPITAL_RATIO` | % | 研发投入资本化比例；资本化研发支出除以研发投入总额乘100；保留上游百分数原值。 |
| `research_expensing_ratio` | `RCOST_RATIO` | % | 研发投入费用化比例；费用化研发支出除以研发投入总额乘100；保留上游百分数原值。 |
| `revenue_research_expenditure_ratio` | `TOTALOPER_RATIO` | % | 营业总收入/研发投入；营业总收入除以费用化与资本化研发投入总额乘100；保留上游反向比率。 |
| `interest_coverage` | `INTSTCOVRATE` | 倍 | 利息保障倍数；独立复核公式：(利润总额+利润表利息费用) / 利息费用。利息保障倍数 |
| `current_liability_ratio` | `CL_TL` | % | 流动负债占比；独立复核公式：流动负债合计 / 总负债×100。流动负债占比 |

### quarterly

报表：`RPT_F10_QTR_MAINFINADATA`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码及市场 |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `security_type` | `SECURITY_TYPE_CODE` | — | 证券类型代码 |
| `quarter_eps` | `EPSJB` | 元/股 | 单季摊薄每股收益 |
| `bps` | `BPS` | 元/股 | 每股净资产 |
| `capital_reserve_per_share` | `PER_CAPITAL_RESERVE` | 元/股 | 每股公积金；期末每股余额，不是当季新增额；官方旧版财务分析单季度表直接给出本列标签和元单位。 |
| `undistributed_profit_per_share` | `PER_UNASSIGN_PROFIT` | 元/股 | 每股未分配利润；期末每股余额，不是当季新增额；官方旧版财务分析单季度表直接给出本列标签和元单位。 |
| `operating_cash_flow_per_share` | `PER_NETCASH` | 元/股 | 每股经营现金流 |
| `revenue` | `TOTALOPERATEREVE` | 元 | 营业总收入 |
| `gross_profit` | `GROSS_PROFIT` | 元 | 毛利润 |
| `parent_net_profit` | `PARENTNETPROFIT` | 元 | 归属净利润 |
| `deducted_net_profit` | `DEDU_PARENT_PROFIT` | 元 | 扣非净利润 |
| `revenue_yoy` | `TOTALOPERATEREVETZ` | % | 营业总收入同比增长 |
| `parent_net_profit_yoy` | `PARENTNETPROFITTZ` | % | 归属净利润同比增长 |
| `deducted_net_profit_yoy` | `DPNP_YOY_RATIO` | % | 扣非净利润同比增长 |
| `revenue_qoq` | `YYZSRGDHBZC` | % | 营业总收入滚动环比增长 |
| `parent_net_profit_qoq` | `NETPROFITRPHBZC` | % | 归属净利润滚动环比增长 |
| `deducted_net_profit_qoq` | `KFJLRGDHBZC` | % | 扣非净利润滚动环比增长 |
| `diluted_roe` | `ROE_DILUTED` | % | 摊薄净资产收益率 |
| `diluted_roa` | `JROA` | % | 摊薄总资产收益率 |
| `gross_margin` | `GROSS_PROFIT_RATIO` | % | 毛利率 |
| `net_margin` | `NET_PROFIT_RATIO` | % | 净利率 |
| `quarter_label` | `SEASON_LABEL` | — | 季度名称 |

## 接口示例（领域模型）

```python
from em import stock_financial_indicator_em
from em.domain.queries import StockFinancialIndicatorQuery

print("按报告期主要财务指标（report）")
page = stock_financial_indicator_em(
    StockFinancialIndicatorQuery(code="301389", market="sz", dataset="report")
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("按单季度主要财务指标（quarterly）")
page = stock_financial_indicator_em(
    StockFinancialIndicatorQuery(code="301389", market="sz", dataset="quarterly")
)
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-07。[原始请求与响应](../../../../tests/fixtures/eastmoney/financial_indicators.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
按报告期主要财务指标（report）
total: 26
{'secucode': '301389.SZ', 'code': '301389', 'name': '隆扬电子', 'org_code': '10000214749', 'org_type': '通用', 'report_date': '2026-09-30', 'report_type': '三季报', 'report_name': '2026三季报', 'security_type': '058001001', 'notice_date': '2026-10-28', 'update_date': '2026-10-28', 'currency': 'CNY', 'eps': 0.24, 'deducted_eps': None, 'diluted_eps': 0.24, 'bps': 7.986798927407, 'capital_reserve_per_share': 5.69753310836, 'undistributed_profit_per_share': 1.068201458236, 'operating_cash_flow_per_share': 0.522678493086, 'revenue': 538620005.9, 'gross_profit': 259781632.8, 'parent_net_profit': 68332437.77, 'deducted_net_profit': 52966331.14, 'revenue_yoy': 84.990069701089, 'parent_net_profit_yoy': -16.378578012222, 'deducted_net_profit_yoy': -27.192970840366, 'revenue_rolling_qoq': 8.738021759158, 'parent_net_profit_rolling_qoq': -0.26716180959, 'deducted_net_profit_rolling_qoq': 3.078000779916, 'weighted_roe': 3.0, 'deducted_weighted_roe': None, 'weighted_roa': 2.7195270102, 'net_margin': 15.784561234, 'gross_margin': 48.2309661643, 'advance_receipts_revenue_ratio': None, 'sales_cash_flow_revenue_ratio': 0.678805784978, 'operating_cash_flow_revenue_ratio': 0.27510926287, 'effective_tax_rate': 19.1587413292, 'current_ratio': 3.701230877614, 'quick_ratio': 3.464040224203, 'cash_flow_ratio': 0.308815435903, 'debt_asset_ratio': 21.2184285768, 'equity_multiplier': 1.269332385652, 'debt_equity_ratio': 0.269332385651, 'total_asset_turnover_days': 1567.12234047896, 'inventory_turnover_days': 103.969789047657, 'receivable_turnover_days': 129.200640137028, 'total_asset_turnover': 0.172290313925, 'inventory_turnover': 2.596908221832, 'receivable_turnover': 2.089772927701, 'total_deposits': None, 'gross_loans': None, 'loan_deposit_ratio': None, 'capital_adequacy_ratio': None, 'core_tier1_capital_adequacy_ratio': None, 'npl_ratio': None, 'npl_provision_coverage': None, 'net_capital_amount': None, 'total_investment_yield': None, 'net_investment_yield': None, 'earned_premium': None, 'claim_expense': None, 'surrender_rate': None, 'solvency_adequacy_ratio': None, 'net_capital': None, 'net_assets': None, 'net_capital_net_assets_ratio': None, 'proprietary_stock_net_capital_ratio': None, 'proprietary_nonequity_net_capital_ratio': None, 'operating_risk_reserve': None, 'brokerage_risk_reserve': None, 'proprietary_trading_risk_reserve': None, 'underwriting_risk_reserve': None, 'margin_trading_risk_reserve': None, 'eps_yoy': -17.241379310345, 'bps_yoy': 1.7476686079, 'capital_reserve_per_share_yoy': 1.336343312257, 'undistributed_profit_per_share_yoy': 8.953344873183, 'operating_cash_flow_per_share_yoy': 366.522150258058, 'weighted_roe_yoy': -17.8082191781, 'weighted_roa_yoy': -13.139963308277, 'debt_asset_ratio_yoy': -17.833443168867, 'report_year': '2026', 'roic': 3.182437293565, 'roic_yoy': 12.389633224488, 'new_business_value': None, 'new_business_value_margin': None, 'embedded_value': None, 'total_assets': 3088502090.9, 'operating_revenue': 538620005.9, 'operating_profit': 105036977.88, 'operating_cash_flow': 148179352.79, 'investing_cash_flow': 625572363.65, 'financing_cash_flow': -184723454.02, 'period_expense_ratio': 28.2929431976, 'research_expense_ratio': 8.331667628092, 'operating_revenue_yoy': 84.9900697011, 'total_assets_yoy': -3.3278472323, 'total_equity_yoy': 2.6740621822, 'total_equity': 2433170480.65, 'total_shares': 283500000.0, 'listed_a_shares': 283500000.0, 'listed_b_shares': None, 'quarter_revenue_yoy': 44.134392095005, 'quarter_parent_net_profit_yoy': -0.891611606838, 'quarter_deducted_net_profit_yoy': 9.082340591276, 'quarter_revenue_qoq': 13.016318621179, 'quarter_parent_net_profit_qoq': 85.679846390415, 'quarter_deducted_net_profit_qoq': 340.579483058766, 'gross_margin_yoy': -6.658497971064, 'revenue_per_share': 1.899894200705, 'operating_revenue_per_share': 1.899894200705, 'ebit_per_share': 0.385212852487, 'employee_count': None, 'revenue_per_employee': None, 'parent_net_profit_per_employee': None, 'prepayment_turnover': 30.484734580878, 'payable_turnover': 2.851402271932, 'fixed_asset_turnover': 1.073424188724, 'current_asset_turnover': 0.311340029114, 'prepayment_turnover_days': 8.856891939921, 'inventory_turnover_yoy': 42.901626957894, 'payable_turnover_days': 94.690252111309, 'operating_cycle': 233.169084626144, 'conservative_quick_ratio': 2.954743095224, 'cash_ratio': 2.427338487279, 'cash_interest_coverage': None, 'current_asset_ratio': 57.5025322755, 'noncurrent_asset_ratio': 42.4974677245, 'liquidation_ratio': 445.729454923695, 'interest_bearing_debt_ratio': 10.6219970087, 'cash_current_liabilities_ratio': 173.503359515828, 'fcff_forward': 345465618.761119, 'fcff_back': -113812459.331849, 'sales_cash_revenue_ratio': 1.011387836402, 'sales_cash_asset_ratio': 0.176381205639, 'operating_cash_profit_ratio': 1.410735112346, 'operating_cash_net_profit_ratio': 1.742900919391, 'operating_cash_fixed_asset_ratio': 0.383562084693, 'tier1_capital_adequacy_ratio': None, 'net_interest_spread': None, 'net_interest_margin': None, 'loans_and_advances': None, 'non_performing_loans': None, 'overdue_loans': None, 'loan_provision_ratio': None, 'cost_to_income_ratio': None, 'total_liabilities': 655331610.25, 'risk_reserves_total': None, 'risk_coverage_ratio': None, 'capital_leverage_ratio': None, 'liquidity_coverage_ratio': None, 'net_stable_funding_ratio': None, 'net_capital_liabilities_ratio': None, 'net_assets_liabilities_ratio': None, 'proprietary_equity_net_capital_ratio': None, 'is_bz': '0', 'research_staff_count': None, 'research_staff_ratio': None, 'research_expenditure': 44876028.67, 'research_capitalization_ratio': None, 'research_expensing_ratio': None, 'revenue_research_expenditure_ratio': 1200.23990950891, 'interest_coverage': 14.954272882346, 'current_liability_ratio': 73.2196378681}
{'secucode': '301389.SZ', 'code': '301389', 'name': '隆扬电子', 'org_code': '10000214749', 'org_type': '通用', 'report_date': '2026-06-30', 'report_type': '中报', 'report_name': '2026中报', 'security_type': '058001001', 'notice_date': '2026-08-27', 'update_date': '2026-08-27', 'currency': 'CNY', 'eps': 0.15, 'deducted_eps': 0.1, 'diluted_eps': 0.15, 'bps': 7.8804063103, 'capital_reserve_per_share': 5.674391231887, 'undistributed_profit_per_share': 0.973260515838, 'operating_cash_flow_per_share': 0.446526067337, 'revenue': 341345745.65, 'gross_profit': 164464454.18, 'parent_net_profit': 41416680.6, 'deducted_net_profit': 27226827.95, 'revenue_yoy': 121.231735622599, 'parent_net_profit_yoy': -24.087611159752, 'deducted_net_profit_yoy': -44.607470842153, 'revenue_rolling_qoq': 15.667579975932, 'parent_net_profit_rolling_qoq': -9.384768461077, 'deducted_net_profit_rolling_qoq': -18.233600203626, 'weighted_roe': 1.85, 'deducted_weighted_roe': 1.22, 'weighted_roa': 1.6310593339, 'net_margin': 14.9879773989, 'gross_margin': 48.1811934896, 'advance_receipts_revenue_ratio': None, 'sales_cash_flow_revenue_ratio': 0.800986486969, 'operating_cash_flow_revenue_ratio': 0.370856065157, 'effective_tax_rate': 20.2048658348, 'current_ratio': 3.266504191357, 'quick_ratio': 3.060751210747, 'cash_flow_ratio': 0.256537413237, 'debt_asset_ratio': 22.9401398524, 'equity_multiplier': 1.29769246672, 'debt_equity_ratio': 0.29769246672, 'total_asset_turnover_days': 1654.03911168556, 'inventory_turnover_days': 103.017449045441, 'receivable_turnover_days': 130.275395847121, 'total_asset_turnover': 0.108824512509, 'inventory_turnover': 1.7472768125, 'receivable_turnover': 1.381688375073, 'total_deposits': None, 'gross_loans': None, 'loan_deposit_ratio': None, 'capital_adequacy_ratio': None, 'core_tier1_capital_adequacy_ratio': None, 'npl_ratio': None, 'npl_provision_coverage': None, 'net_capital_amount': None, 'total_investment_yield': None, 'net_investment_yield': None, 'earned_premium': None, 'claim_expense': None, 'surrender_rate': None, 'solvency_adequacy_ratio': None, 'net_capital': None, 'net_assets': None, 'net_capital_net_assets_ratio': None, 'proprietary_stock_net_capital_ratio': None, 'proprietary_nonequity_net_capital_ratio': None, 'operating_risk_reserve': None, 'brokerage_risk_reserve': None, 'proprietary_trading_risk_reserve': None, 'underwriting_risk_reserve': None, 'margin_trading_risk_reserve': None, 'eps_yoy': -21.052631578947, 'bps_yoy': 1.363035176, 'capital_reserve_per_share_yoy': 2.908365790752, 'undistributed_profit_per_share_yoy': -5.884212822634, 'operating_cash_flow_per_share_yoy': 181.682448470897, 'weighted_roe_yoy': -24.4897959184, 'weighted_roa_yoy': -31.115374281304, 'debt_asset_ratio_yoy': 459.058856938054, 'report_year': '2026', 'roic': 1.930438850262, 'roic_yoy': 1.963818614543, 'new_business_value': None, 'new_business_value_margin': None, 'embedded_value': None, 'total_assets': 3109356732.34, 'operating_revenue': 341345745.65, 'operating_profit': 64532185.5, 'operating_cash_flow': 126590140.09, 'investing_cash_flow': 97216400.13, 'financing_cash_flow': -112962466.7, 'period_expense_ratio': 29.9725585286, 'research_expense_ratio': 8.852537403816, 'operating_revenue_yoy': 121.2317356226, 'total_assets_yoy': 35.2857088287, 'total_equity_yoy': 8.7118034697, 'total_equity': 2396065949.43, 'total_shares': 283500000.0, 'listed_a_shares': 283500000.0, 'listed_b_shares': None, 'quarter_revenue_yoy': 115.725645057211, 'quarter_parent_net_profit_yoy': -39.304075184953, 'quarter_deducted_net_profit_yoy': -72.659979335885, 'quarter_revenue_qoq': 4.65359449884, 'quarter_parent_net_profit_qoq': -46.154132234201, 'quarter_deducted_net_profit_qoq': -72.68041815595, 'gross_margin_yoy': -11.937259509893, 'revenue_per_share': 1.204041430864, 'operating_revenue_per_share': 1.204041430864, 'ebit_per_share': 0.237365728007, 'employee_count': None, 'revenue_per_employee': None, 'parent_net_profit_per_employee': None, 'prepayment_turnover': 67.303613963078, 'payable_turnover': 1.8859029245, 'fixed_asset_turnover': 0.563935681289, 'current_asset_turnover': 0.207132100066, 'prepayment_turnover_days': 2.674447765892, 'inventory_turnover_yoy': 10.674215789328, 'payable_turnover_days': 95.444997545525, 'operating_cycle': 233.290381730655, 'conservative_quick_ratio': 2.985578196572, 'cash_ratio': 2.515137322213, 'cash_interest_coverage': 23.527703993197, 'current_asset_ratio': 51.8396234252, 'noncurrent_asset_ratio': 48.1603765748, 'liquidation_ratio': 410.544838691613, 'interest_bearing_debt_ratio': 12.7981114866, 'cash_current_liabilities_ratio': 72.423492936729, 'fcff_forward': 52559874.2428939, 'fcff_back': 96303915.4990602, 'sales_cash_revenue_ratio': 1.054680730807, 'sales_cash_asset_ratio': 0.11578304179, 'operating_cash_profit_ratio': 1.96165896303, 'operating_cash_net_profit_ratio': 2.474356981521, 'operating_cash_fixed_asset_ratio': 0.213346936965, 'tier1_capital_adequacy_ratio': None, 'net_interest_spread': None, 'net_interest_margin': None, 'loans_and_advances': None, 'non_performing_loans': None, 'overdue_loans': None, 'loan_provision_ratio': None, 'cost_to_income_ratio': None, 'total_liabilities': 713290782.91, 'risk_reserves_total': None, 'risk_coverage_ratio': None, 'capital_leverage_ratio': None, 'liquidity_coverage_ratio': None, 'net_stable_funding_ratio': None, 'net_capital_liabilities_ratio': None, 'net_assets_liabilities_ratio': None, 'proprietary_equity_net_capital_ratio': None, 'is_bz': '0', 'research_staff_count': None, 'research_staff_ratio': None, 'research_expenditure': 30217759.81, 'research_capitalization_ratio': None, 'research_expensing_ratio': None, 'revenue_research_expenditure_ratio': 1129.61962698849, 'interest_coverage': 12.916282260298, 'current_liability_ratio': 69.180318489}

按单季度主要财务指标（quarterly）
total: 23
{'secucode': '301389.SZ', 'code': '301389', 'name': '隆扬电子', 'org_code': '10000214749', 'report_date': '2026-09-30', 'security_type': '058001001', 'quarter_eps': 0.09, 'bps': 7.986798927407, 'capital_reserve_per_share': 5.69753310836, 'undistributed_profit_per_share': 1.068201458236, 'operating_cash_flow_per_share': 0.07615242575, 'revenue': 197274260.25, 'gross_profit': 95317178.62, 'parent_net_profit': 26915757.17, 'deducted_net_profit': 25739503.19, 'revenue_yoy': 44.134392095, 'parent_net_profit_yoy': -0.8916116068, 'deducted_net_profit_yoy': 9.0823405913, 'revenue_qoq': 13.0163186212, 'parent_net_profit_qoq': 85.6798463904, 'deducted_net_profit_qoq': 340.5794830588, 'diluted_roe': 1.196693948, 'diluted_roa': 1.09257027, 'gross_margin': 48.317088351621, 'net_margin': 17.162898696005, 'quarter_label': '三季度'}
{'secucode': '301389.SZ', 'code': '301389', 'name': '隆扬电子', 'org_code': '10000214749', 'report_date': '2026-06-30', 'security_type': '058001001', 'quarter_eps': 0.06, 'bps': 7.8804063103, 'capital_reserve_per_share': 5.674391231887, 'undistributed_profit_per_share': 0.973260515838, 'operating_cash_flow_per_share': 0.178593234885, 'revenue': 174553783.61, 'gross_profit': 82103811.32, 'parent_net_profit': 14495788.15, 'deducted_net_profit': 5842192.88, 'revenue_yoy': 115.7256450572, 'parent_net_profit_yoy': -39.304075185, 'deducted_net_profit_yoy': -72.6599793359, 'revenue_qoq': 4.6535944988, 'parent_net_profit_qoq': -46.1541322342, 'deducted_net_profit_qoq': -72.680418156, 'diluted_roe': 0.647206469, 'diluted_roa': 0.614372399, 'gross_margin': 47.0363973911, 'net_margin': 11.121316747492, 'quarter_label': '二季度'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_financial_indicator_em
from em.domain.queries import StockFinancialIndicatorQuery

print("按报告期主要财务指标（report）")
df = df_stock_financial_indicator_em(
    StockFinancialIndicatorQuery(code="301389", market="sz", dataset="report")
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("按单季度主要财务指标（quarterly）")
df = df_stock_financial_indicator_em(
    StockFinancialIndicatorQuery(code="301389", market="sz", dataset="quarterly")
)
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
按报告期主要财务指标（report）
     证券代码及市场    股票代码  股票简称         机构代码 机构类型         报告期 报告类型    报告期名称     证券类型代码        公告日期        更新日期   币种  基本每股收益  扣非每股收益  稀释每股收益     每股净资产     每股公积金  \
0  301389.SZ  301389  隆扬电子  10000214749   通用  2026-09-30  三季报  2026三季报  058001001  2026-10-28  2026-10-28  CNY    0.24    None    0.24  7.986799  5.697533
1  301389.SZ  301389  隆扬电子  10000214749   通用  2026-06-30   中报   2026中报  058001001  2026-08-27  2026-08-27  CNY    0.15     0.1    0.15  7.880406  5.674391

    每股未分配利润   每股经营现金流         营业总收入           毛利润        归属净利润        扣非净利润   营业总收入同比增长  归属净利润同比增长  扣非净利润同比增长  营业总收入滚动环比增长  归属净利润滚动环比增长  扣非净利润滚动环比增长  \
0  1.068201  0.522678  5.386200e+08  2.597816e+08  68332437.77  52966331.14   84.990070 -16.378578 -27.192971     8.738022    -0.267162     3.078001
1  0.973261  0.446526  3.413457e+08  1.644645e+08  41416680.60  27226827.95  121.231736 -24.087611 -44.607471    15.667580    -9.384768   -18.233600

   加权净资产收益率  扣非加权净资产收益率  加权总资产收益率        净利率        毛利率 预收账款/营业收入  销售净现金流/营业总收入  经营净现金流/营业总收入       实际税率      流动比率      速动比率    现金流量比率      资产负债率      权益乘数  \
0      3.00        None  2.719527  15.784561  48.230966      None      0.678806      0.275109  19.158741  3.701231  3.464040  0.308815  21.218429  1.269332
1      1.85        1.22  1.631059  14.987977  48.181193      None      0.800986      0.370856  20.204866  3.266504  3.060751  0.256537  22.940140  1.297692

       产权比率      总资产周转天数      存货周转天数    应收账款周转天数    总资产周转率     存货周转率   应收账款周转率  存款总额  贷款总额 存贷款比例 资本充足率 核心一级资本充足率 不良贷款率 不良贷款拨备覆盖率  资本净额 总投资收益率 净投资收益率  已赚保费  \
0  0.269332  1567.122340  103.969789  129.200640  0.172290  2.596908  2.089773  None  None  None  None      None  None      None  None   None   None  None
1  0.297692  1654.039112  103.017449  130.275396  0.108825  1.747277  1.381688  None  None  None  None      None  None      None  None   None   None  None

   赔付支出   退保率 偿付能力充足率   净资本   净资产 净资本/净资产 自营股票规模/净资本 自营非权益类证券及其衍生品/净资本 营运风险准备 经纪业务风险准备 证券自营业务风险准备 证券承销业务风险准备 融资融券业务风险准备  基本每股收益同比增长  每股净资产同比增长  每股公积金同比增长  \
0  None  None    None  None  None    None       None              None   None     None       None       None       None  -17.241379   1.747669   1.336343
1  None  None    None  None  None    None       None              None   None     None       None       None       None  -21.052632   1.363035   2.908366

   每股未分配利润同比增长  每股经营现金流同比增长  加权净资产收益率同比增长  加权总资产收益率同比增长   资产负债率同比增长  报告年度   投入资本回报率   ROIC同比增长 寿险及健康险新业务价值 新业务价值率 寿险及健康险内含价值           总资产          营业收入  \
0     8.953345   366.522150    -17.808219    -13.139963  -17.833443  2026  3.182437  12.389633        None   None       None  3.088502e+09  5.386200e+08
1    -5.884213   181.682448    -24.489796    -31.115374  459.058857  2026  1.930439   1.963819        None   None       None  3.109357e+09  3.413457e+08

           营业利润    经营活动现金流量净额    投资活动现金流量净额    筹资活动现金流量净额      期间费用率     研发费用率    营业收入同比增长    总资产同比增长  所有者权益同比增长       所有者权益合计          总股本      已上市流通A股  \
0  1.050370e+08  1.481794e+08  6.255724e+08 -1.847235e+08  28.292943  8.331668   84.990070  -3.327847   2.674062  2.433170e+09  283500000.0  283500000.0
1  6.453219e+07  1.265901e+08  9.721640e+07 -1.129625e+08  29.972559  8.852537  121.231736  35.285709   8.711803  2.396066e+09  283500000.0  283500000.0

  已上市流通B股  单季营业总收入同比增长  单季归属净利润同比增长  单季扣非净利润同比增长  单季营业总收入环比增长  单季归属净利润环比增长  单季扣非净利润环比增长    毛利率同比增长   每股营业总收入    每股营业收入   每股息税前利润  员工人数 人均营业总收入 人均归母净利润  \
0    None    44.134392    -0.891612     9.082341    13.016319    85.679846   340.579483  -6.658498  1.899894  1.899894  0.385213  None    None    None
1    None   115.725645   -39.304075   -72.659979     4.653594   -46.154132   -72.680418 -11.937260  1.204041  1.204041  0.237366  None    None    None

     预付账款周转率   应付账款周转率   固定资产周转率   流动资产周转率  预付账款周转天数  存货周转率同比增长   应付账款周转天数        营业周期    保守速动比率      现金比率  现金流量利息保障倍数     流动资产占比    非流动资产占比      清算价值比率  \
0  30.484735  2.851402  1.073424  0.311340  8.856892  42.901627  94.690252  233.169085  2.954743  2.427338        None  57.502532  42.497468  445.729455
1  67.303614  1.885903  0.563936  0.207132  2.674448  10.674216  95.444998  233.290382  2.985578  2.515137   23.527704  51.839623  48.160377  410.544839

       有息负债率   货币资金/流动负债   企业自由现金流（前瞻）   企业自由现金流（回溯）  销售收现/营业收入  销售收现/总资产  经营现金流/营业利润  经营现金流/净利润  经营现金流/固定资产 一级资本充足率   净利差 净息差（净利息收益率） 贷款和垫款（资产负债表） 不良贷款余额  \
0  10.621997  173.503360  3.454656e+08 -1.138125e+08   1.011388  0.176381    1.410735   1.742901    0.383562    None  None        None         None   None
1  12.798111   72.423493  5.255987e+07  9.630392e+07   1.054681  0.115783    1.961659   2.474357    0.213347    None  None        None         None   None

  逾期贷款余额 贷款拨备率 成本收入比          负债总额 各项风险准备之和 风险覆盖率 资本杠杆率 流动性覆盖率 净稳定资金率 净资本/负债 净资产/负债 自营权益类证券及其衍生品/净资本 上游报表标记 IS_BZ 研发人员数量 研发人员占比       研发投入金额 研发投入资本化比例  \
0   None  None  None  6.553316e+08     None  None  None   None   None   None   None             None            0   None   None  44876028.67      None
1   None  None  None  7.132908e+08     None  None  None   None   None   None   None             None            0   None   None  30217759.81      None

  研发投入费用化比例   营业总收入/研发投入     利息保障倍数     流动负债占比
0      None  1200.239910  14.954273  73.219638
1      None  1129.619627  12.916282  69.180318

按单季度主要财务指标（quarterly）
     证券代码及市场    股票代码  股票简称         机构代码         报告期     证券类型代码  单季摊薄每股收益     每股净资产     每股公积金   每股未分配利润   每股经营现金流         营业总收入          毛利润        归属净利润  \
0  301389.SZ  301389  隆扬电子  10000214749  2026-09-30  058001001      0.09  7.986799  5.697533  1.068201  0.076152  1.972743e+08  95317178.62  26915757.17
1  301389.SZ  301389  隆扬电子  10000214749  2026-06-30  058001001      0.06  7.880406  5.674391  0.973261  0.178593  1.745538e+08  82103811.32  14495788.15

         扣非净利润   营业总收入同比增长  归属净利润同比增长  扣非净利润同比增长  营业总收入滚动环比增长  归属净利润滚动环比增长  扣非净利润滚动环比增长  摊薄净资产收益率  摊薄总资产收益率        毛利率        净利率 季度名称
0  25739503.19   44.134392  -0.891612   9.082341    13.016319    85.679846   340.579483  1.196694  1.092570  48.317088  17.162899  三季度
1   5842192.88  115.725645 -39.304075 -72.659979     4.653594   -46.154132   -72.680418  0.647206  0.614372  47.036397  11.121317  二季度
```

> 黄金样本：`tests/fixtures/eastmoney/financial_indicators.json` ｜ 最近人工校验：2026-12-07
