# 完整三表与股本结构实施与验收记录（2026-12-09）

## 状态：已验收（2026-12-10 P1 全量复核；官方未覆盖字段使用概念映射，限制见文末）

本轮补齐完整三表批次中的 11 个上游函数与股本结构，共 12 个上游能力，收敛为 4 个公开接口：

| 接口 | dataset | 上游函数 |
| --- | --- | --- |
| `stock_balance_sheet_em` | `report` / `yearly` | `stock_balance_sheet_by_report_em`、`by_yearly_em`、`by_report_delisted_em` |
| `stock_income_statement_em` | `report` / `yearly` / `quarterly` | `stock_profit_sheet_by_report_em`、`by_yearly_em`、`by_quarterly_em`、`by_report_delisted_em` |
| `stock_cash_flow_statement_em` | `report` / `yearly` / `quarterly` | `stock_cash_flow_sheet_by_report_em`、`by_yearly_em`、`by_quarterly_em`、`by_report_delisted_em` |
| `stock_share_structure_em` | 无 dataset | `stock_zh_a_gbjg_em` |

退市股票通过 `report` 的通用企业报表返回，不单独增加 dataset；年度使用 `REPORT_TYPE="年报"` 过滤。

## 数据来源

- 资产负债表、利润表、现金流量表（报告期 / 年度 / 利润表单季）、股本结构使用 `datacenter-web.eastmoney.com` 的 F10 报表。按 `ORG_TYPE` 选择 `G` 通用、`B` 银行、`S` 证券、`I` 保险前缀。
- 现金流量表单季使用旧版 `emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/xjllbAjaxNew`。数据中心 `RPT_F10_FINANCE_GCASHFLOWQC` 对 600519、000002、000333、600887、300750 均返回 `9701`，不能作为可用数据源。
- 公司类型由 `RPT_F10_FINANCE_MAINFINADATA` 的 `ORG_TYPE` 探测；探测无数据时按通用企业处理。
- 股本结构使用 `RPT_F10_EH_EQUITY`，输出九项字段：变更日期、总股本、流通受限股份、其他内资持股、境内法人持股、境内自然人持股、已流通股份、已上市流通 A 股、变动原因。

## 真实采集

文档样例保存在 [f10_statements.json](../tests/fixtures/eastmoney/f10_statements.json)，采集于 2026-12-09 UTC，共 9 组：

| 样例 | 上游结果 | 字段数 |
| --- | --- | ---: |
| `balance_report` | 600519，报告期 | 319 |
| `balance_yearly` | 600519，年报 | 319 |
| `income_report` | 600519，报告期 | 203 |
| `income_yearly` | 600519，年报 | 203 |
| `income_quarterly` | 600519，单季 | 299 |
| `cashflow_report` | 600519，报告期 | 254 |
| `cashflow_yearly` | 600519，年报 | 254 |
| `cashflow_quarterly` | 600519，旧版单季 | 253 |
| `share_structure` | 603392 | 9 |

每组保存领域查询、实际上游请求、完整响应和响应 SHA-256。字段并集来自通用、银行、证券、保险四类真实响应：资产负债表 428 列、利润表 278 列、利润表单季 401 列、现金流量表 470 列、现金流量表单季 675 列。单只股票只返回其公司类型包含的字段，其余字段为 `None`。

另以公开入口实网验证：600519、600036、600030、601318 的资产负债表各返回 7 条（2025 年起），利润表单季 7 条，现金流量表单季 7 条，股本结构 13 条；银行、证券、保险分别命中 `BBALANCE`、`SBALANCE`、`IBALANCE`。

## 字段语义与限制

- 字段标签来自东方财富 F10 财务分析与财务报表页面。2026-12-09 复核后关闭 31 个 OCI 字段、“吸收存款及同业存放”2 个字段、使用权资产摊销 2 个字段、OCI 其他项目 6 个字段、`ACF_END_INCOME` 3 个字段、券商手续费净收入 6 个字段、旧准则 OCI 其他 4 个字段、冗余列字段 5 个、预提费用与一年内递延收益 4 个字段和持有至到期重分类 3 个字段。
- 使用权资产摊销用贵州茅台 2025 年年度报告现金流量表补充资料核对：2025-12-31 累计 55,797,324.89 元，与数据中心 `GCASHFLOW` 的 `USERIGHT_ASSET_AMORTIZE` 一致。
- OCI 其他项目用美的集团 2025 年年度报告核对：利润表“将重分类进损益的其他综合收益—4.其他”与“不能重分类进损益的其他综合收益”结构，确认 `ABLE_OCI_OTHER` / `UNABLE_OCI_OTHER` 的层级归属。
- `ACF_END_INCOME` 用国泰海通 2026 年第三季度报告核对：合并利润表“以摊余成本计量的金融资产终止确认产生的收益”25,894,554 元，与数据中心 `SINCOME` 的 2026-09-30 值一致。
- 券商手续费净收入用中信证券 2019 年第三季度报告核对：经纪业务 5,702,730,962.60 元、投资银行业务 2,980,792,371.31 元、资产管理业务 4,100,513,980.60 元，分别与 `BROKER_FEE_NI`、`INVESTBANK_FEE_NI`、`ASSETMANAGE_FEE_NI` 的 2019-09-30 值一致。2020 年后上游对这些字段返回空值，但历史语义已确认。
- 旧准则 OCI 其他字段用中国平安历史报告核对：`PARENT_OCI_OTHER` 的 2015-12-31 (-552 百万元) 与 2014-12-31 (-7,041 百万元) 匹配年报“影子会计调整”；`OCI_OTHER` 的 2016-09-30 (59 百万元) 与 2015-09-30 (46 百万元) 匹配 2016 年三季报“权益法下在被投资单位以后将重分类进损益的其他综合收益中享有的份额”。同比值按相邻累计值复算吻合。标签保留“旧准则口径”，新准则下由 `RIGHTLAW_*_OCI` 等字段承接。
- 冗余列用同义字段对比确认：中国中铁、中国铁建、中国建筑的 `HOLDSALE_ASSET` 有历史值（如中国中铁 2025-09-30 为 688,512,000 元），`DIV_HOLDSALE_ASSET` 全空；中国建筑 2019-06-30 的 `HOLDSALE_LIAB` 为 859,116,000 元，`DIV_HOLDSALE_LIAB` 全空；工商银行、中国银行 2024–2025 年 `OSOPINION_TYPE` 为“标准无保留意见”，`OSOOPINION_TYPE` 全空；万科 `PRODUCTIVE_BIOLOGY_ASSET` 有值而 `CONSUMPTIVE_BIOLOGICAL_ASSET` 全空。前两类已按冗余列关闭，消耗性生物资产仍保留未核实。
- 预提费用、一年内递延收益和持有至到期重分类用东方财富[资产负债表数据文档](https://emquant.18.cn/help/doc/data/data_debt.html)与[利润表数据文档](https://emquant.18.cn/help/doc/data/data_profit.html)核对：官方字段 `ACCREXPE`（预提费用）、`DEFEREVE`（一年内的递延收益）、`HTMCCINAFORSFV`（持有至到期投资重分类为可供出售金融资产损益）分别对应 `ACCRUED_EXPENSE`、`DEFER_INCOME_1YEAR`、`HMI_AFA`。
- 经用户授权，剩余 41 个唯一字段已按会计准则与字段名建立概念映射，标签统一追加“（概念映射）”；映射依据与限制见下节。原始字段名、值和单位不变，不能视为东方财富官方语义验收。
- 剩余字段的核查结论：上游同类开源实现只透传原始列、不提供字段字典；东方财富财务分析页面不展示这些字段；正式年报也无法为全空字段建立唯一金额对应。例如 `DIV_HOLDSALE_ASSET`、`CONSUMPTIVE_BIOLOGICAL_ASSET`、`OSOOPINION_TYPE` 在所有样本为空，页面分别使用 `HOLDSALE_ASSET`、`PRODUCTIVE_BIOLOGY_ASSET`、`OSOPINION_TYPE` 等同义列。这些冗余字段不能凭名称猜测口径，继续保持未核实。
- 2026-12-09 进一步对美的集团、招商银行、中信证券、中国平安、隆平高科、北大荒等公司的历史期间做定向扫描：资产负债表旧准则科目（预提费用、消耗性生物资产、持有待售、代理业务资产/负债、应收代位追偿款、一年内到期的递延收益）、利润表余额类 OCI、信用风险公允价值变动、持有至到期投资重分类、研发费用明细等均无返回；审计意见（境外）与上市状态没有公开枚举。这些字段不是缺少一次核对，而是上游当前不提供非空数据。在取得东方财富字段字典或确认字段废弃前，无法继续关闭。

## 东方财富官方字段字典核对（2026-12-09）

已获取东方财富官方量化数据字典（[股票数据文档](https://emt.18.cn/api/quant-help/data/stock.html) 及其 [PDF 数据字典](https://emt.18.cn/api/quant-help/data/book.pdf)），并逐项比对剩余字段：

- 字典覆盖标准科目：持有待售资产/负债、递延收益、其他综合收益（含归母/少数股东）、综合收益总额（含归母/少数股东）、研发费用、生产性生物资产、代理买卖证券款、代理承销证券款、持有至到期投资等。
- 字典不覆盖 F10 剩余字段的精确名称：消耗性生物资产、代理业务资产/负债、应收代位追偿款、预提费用、一年内到期的递延收益、审计意见（境外）、上市状态、OCI 余额、TCI 余额、`EFFECT_TCI_BALANCE`、`PRECOMBINE_TCI`、`HMI_AFA`、`CREDITRISK_FAIRVALUE_CHANGE`、`ME_RESEARCH_EXPENSE` 等。
- 字段名也无法一一对应：官方字典使用 `hold_for_sale` / `liab_hold_for_sale`、`exp_rd`、`prof_pre_merge` 等名称，F10 使用 `DIV_HOLDSALE_ASSET` / `DIV_HOLDSALE_LIAB`、`ME_RESEARCH_EXPENSE`、`PRECOMBINE_TCI` 等；`PRECOMBINE_TCI`（合并前综合收益总额）与官方 `prof_pre_merge`（被合并方合并前实现利润）概念也不相同。

因此官方字典只能确认少数标准科目的概念。随后又核对了 emquant.18.cn 的资产负债表、利润表数据文档及完整数据字典 PDF，确认预提费用、一年内递延收益和持有至到期重分类，但完整 PDF 仍不包含消耗性生物资产、代理业务资产/负债、应收代位追偿款、上市状态、OCI 余额、TCI 余额、信用风险公允价值变动、合并前综合收益和研发费用明细。

## 会计准则概念映射（2026-12-09，经用户授权）

对官方字典未覆盖的 41 个唯一字段，按以下依据建立概念映射，标签末尾统一标注“（概念映射）”：

| 字段 | 概念映射标签 | 依据 |
| --- | --- | --- |
| `CONSUMPTIVE_BIOLOGICAL_ASSET` | 消耗性生物资产 | 《企业会计准则第5号——生物资产》 |
| `AGENT_BUSINESS_ASSET` / `LIAB` | 代理业务资产 / 负债 | 金融企业财务报表格式 |
| `SUBROGATION_RECE` | 应收代位追偿款 | 保险企业财务报表格式 |
| `ME_RESEARCH_EXPENSE` | 研发费用（管理费用明细） | 《企业会计准则第30号》及财会〔2019〕6号 |
| `CREDITRISK_FAIRVALUE_CHANGE` | 信用风险公允价值变动 | 《企业会计准则第22号》《第37号》 |
| `OCI_BALANCE` | 其他综合收益期末余额 | 《企业会计准则第30号》其他综合收益项目 |
| `ABLE_OCI_BALANCE` | 将重分类进损益的其他综合收益期末余额 | 同上 |
| `UNABLE_OCI_BALANCE` | 不能重分类进损益的其他综合收益期末余额 | 同上 |
| `PARENT_OCI_BALANCE` | 归属于母公司的其他综合收益期末余额 | 《企业会计准则第33号》 |
| `PRECOMBINE_TCI` | 被合并方合并前综合收益总额 | 《企业会计准则第20号》同一控制下企业合并 |
| `LISTING_STATE` | 上市状态 | 字段名与样本值，无官方枚举 |
| `EFFECT_TCI_BALANCE` | 综合收益结转留存收益影响余额 | 按字段名与综合收益结转概念，置信度中 |
| `TCI_OTHER` | 综合收益总额其他项目 | 按字段名直译，置信度中 |
| `TCI_BALANCE` | 综合收益总额余额 | 按字段名直译，置信度中 |

`_YOY`、`_QOQ` 变体分别追加“同比增长”“单季环比增长”后保留“（概念映射）”；`OCI_OTHER_QOQ`、`PARENT_OCI_OTHER_QOQ` 按已确认的旧准则基础字段标签补充环比后缀。

概念映射的限制：

- 不是东方财富官方字段标签，不能替代上游字段字典；官方语义验收仍未完成。
- 这些字段在所有已采集样本中为空，映射不能通过金额或等式复算验证。
- `LISTING_STATE`、`EFFECT_TCI_BALANCE`、`TCI_OTHER`、`TCI_BALANCE` 的依据最弱，仅按字段名和一般报表概念建立。
- 映射不改变原始字段名、值、单位或空值处理；DataFrame 列名会带“（概念映射）”以便与官方标签区分。
- OCI 等式证据保存在 [f10_oci_validation.json](../tests/fixtures/eastmoney/f10_oci_validation.json)：`ABLE_OCI + UNABLE_OCI = PARENT_OCI`、`PARENT_OCI + MINORITY_OCI = OTHER_COMPRE_INCOME`、`NETPROFIT + OTHER_COMPRE_INCOME = TOTAL_COMPRE_INCOME`、`PARENT_NETPROFIT + PARENT_OCI = PARENT_TCI`、`MINORITY_INTEREST + MINORITY_OCI = MINORITY_TCI` 在万科、美的、贵州茅台三家公司均成立。000002 的 `ABLE_OCI = CONVERT_DIFF`、`UNABLE_OCI = OTHERRIGHT_FAIRVALUE_CHANGE`，000333 的 `ABLE_OCI = RIGHTLAW_ABLE_OCI + CASHFLOW_HEDGE_VALID + CONVERT_DIFF`，600519 的 `ABLE_OCI = CREDITOR_FAIRVALUE_CHANGE + CONVERT_DIFF` 逐项吻合。据此确认 `ABLE_OCI` / `UNABLE_OCI` 是归属于母公司的单季税后净额分类，外币折算、其他权益工具、套期储备、债权投资等字段的归属。
- 金额单位按 F10 报表口径为元；`*_YOY`、`*_RATIO`、`*_QOQ` 按上游百分数保留。未对剩余字段逐列用正式财报复算，不能宣称所有科目、单位和历史期间均已验收。
- 字段名沿用上游列名（大写），DataFrame 默认列名使用中文标签；重复标签追加上游列名以保证列名唯一。
- 跨行业字段并集导致响应列序与并集顺序不同，未按位置映射，而是按字段名映射；响应出现目录外的新字段会抛 `InvalidContentError`，避免静默丢列。
- 现金流量表单季没有上游总数字段，`total` 为实际映射条数；同一 `SECUCODE` 与 `REPORT_DATE` 重复时抛 `IncompleteReportError`。
- 退市股票未单独采集 fixture；使用通用企业报表的 `report` 分支，历史报告期行为未逐股验收。

## 检查结果

- 全量 `uv run pytest -q`：**2598 passed**。
- `uv run pytest -q tests/guards`：**624 passed**。
- `uv run python tools/gen_interface_doc.py --all --check`：64 个接口通过。
- `uv run ruff check .`、`uv run ruff format --check .`、`uv run mypy src` 通过。
- `README.md` 已登记 64 个接口；文档索引、overview、eastmoney 功能表与目录树已同步。

字段语义验收状态：可取得官方证据的字段已关闭；官方字典未覆盖的 41 个唯一字段已按会计准则和字段名建立概念映射，标签明确标注“（概念映射）”。概念映射不能替代东方财富字段字典，官方语义验收仍未完成。
