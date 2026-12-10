# 研报、盈利预测与资金流排行实施与验收记录（2026-12-08）

## 状态：已验收（2026-12-10 补齐资金流与研报证据；限制见文末）

本轮已接入分析师盈利预测、个股研报和五项资金流入口。研究接口的全量分页已取得真实上游响应并完成回放；五项资金流的首屏真实响应也已采集，并从正式映射生成领域与 DataFrame 示例。由于资金流完整分页、关键参数分支、排序参数及固定 `ut` 仍缺少足够的真实上游验证，且本轮追加探测时连接失败，本批整批仍为未验收。

## 已落地接口

| 能力 | 入口 | 上游 | 本轮结果 |
| --- | --- | --- | --- |
| 分析师盈利预测 | `stock_profit_forecast_em` / `df_stock_profit_forecast_em` | `RPT_WEB_RESPREDICT` / `datacenter-web.eastmoney.com` | 历史 `'NoneType' object is not subscriptable` 错误本轮未复现；全量实测 2,775 条，500 条 / 页，共 6 页，末页 275 条。 |
| 个股研报 | `stock_research_report_em` / `df_stock_research_report_em` | `reportapi.eastmoney.com/report/list` | 全量实测 227 条，100 条 / 页，共 3 页，末页 27 条。逐页检查 `hits`、`TotalPage`、`currentYear`、实际响应页长及 `infoCode` 唯一身份；合并后序号 1–227 连续。 |
| 个股资金流排行 | `stock_fund_flow_individual_rank_em` / `df_stock_fund_flow_individual_rank_em` | EastMoney `push2` clist | 已接入自动/单页查询；真实样本覆盖今日 2 条。官网脚本确认资金金额原值单位为元。3/5/10 日、完整翻页和实际页长上限未验证。 |
| 主力净流入排行 | `stock_fund_flow_main_em` / `df_stock_fund_flow_main_em` | EastMoney `push2` clist | 已接入证券范围参数及自动/单页查询；真实样本覆盖“全部股票”首页 2 条。其他市场范围与完整翻页未验证。 |
| 大盘历史资金流 | `index_fund_flow_em` / `df_index_fund_flow_em` | EastMoney `push2his` daykline | 已接入双指数日线查询；真实样本覆盖 10 个交易日（2026-11-24 至 2026-12-07）。官网大盘资金流脚本确认金额原值单位为元。`limit=0` 全历史及历史长度未验证。 |
| 板块资金流排行 | `board_fund_flow_rank_em` / `df_board_fund_flow_rank_em` | EastMoney `push2` clist | 已接入行业/概念/地域及今日/5日/10日参数；真实样本仅覆盖行业资金流今日 2 条。官网板块资金流脚本确认金额原值单位为元；脚本默认按主力净额排序并传 `fid`，现有样本请求使用 `fid0`，二者应答差异尚无法验证。 |
| 板块成分股资金流 | `board_fund_flow_component_em` / `df_board_fund_flow_component_em` | EastMoney `push2` clist | 已接入板块代码/精确名称查询及自动/单页查询；真实样本覆盖 BK1034 今日 2 条，且 `diff` 为对象结构。官网板块资金流脚本确认金额原值单位为元。其他周期、分页和名称解析分支未验证。 |

首页样例、正式请求、领域查询、来源、采集时间和 SHA-256 保存在 [研究接口样本](../tests/fixtures/eastmoney/research_reports_live.json)。全页证据由正式请求构造器和项目 `HttpClient` 于 2026-12-08 04:32:20 UTC 采集，完整请求、响应和每页响应哈希保存在 [分页探测 fixture](../tests/fixtures/eastmoney/research_reports_pagination_probe.json.gz)。该文件包含盈利预测 6 页（500、500、500、500、500、275）和个股研报 3 页（100、100、27）；回放逐页验证 SHA-256、请求参数、源响应总数与身份唯一性。fixture 文件 SHA-256 为 `39678a31164aafb9104d6c8616cbdd85cc3c9c164f1f5141316baf81578e817c`。

主要字段复核：盈利预测的 `YEAR1=2025` / `YEAR_MARK1=A` / `EPS1=65.851754826108` 与 `YEAR2=2026` / `YEAR_MARK2=E` / `EPS2=66.897906976744` 原值保留；EPS 单位按每股收益使用元 / 股，缺失评级数量保留 `None`。研报样例的 `publishDate=2026-08-25 00:00:00.000` 映射为 `2026-08-25`，`currentYear=2026`，本年度预测 EPS / PE 为 2.15 元 / 股、5.17 倍，PDF 地址由 `infoCode` 生成。对应期望值由真实响应字段独立锁定在单元测试。

分页采集使用 `tools/capture_live_research_pagination.py --write`；全部 9 页的完整请求、原始响应、响应顺序和每页哈希保存在 [完整分页证据](../tests/fixtures/eastmoney/research_reports_pagination_probe.json.gz)。首页两条样例仍由同一正式映射生成，并由独立测试逐页回放完整证据；接口默认自动翻完，设置 `page` 可明确请求单页。文档示例用 `page=1, size=2` 展示真实首页，避免演示代码为格式化而选列或改名。DataFrame 转换器提供完整 21 列和 17 列中文字段。接口文档为 [分析师盈利预测](interfaces/eastmoney/ashare_research/stock_profit_forecast_em.md) 与 [个股研报](interfaces/eastmoney/ashare_research/stock_research_report_em.md)。

## 资金流真实证据与未验证范围

五项接口的首屏原始请求、完整响应、采集时间、查询参数和逐响应 SHA-256 均保存在 [资金流探测 fixture](../tests/fixtures/eastmoney/fund_flow_rankings_probe.json)，样例文件 SHA-256 为 `fb5c5abe1b0fdae798006041a672b289a2eb01d4c4a792edaa4119be34b0d615`。排行响应各含两条真实记录；大盘历史响应含 10 个交易日。领域模型和完整中文 DataFrame 示例均由这些原始响应经正式映射生成。官网页面及脚本证据保存在 [页面字段证据](../tests/fixtures/eastmoney/fund_flow_rankings_page_scripts.json)，SHA-256 为 `be1817206ecaf5f1072a94432b80c2fda3c16fae29d62f2445494ac49e22f3e1`。

为确认自动分页、页长 100、其他周期/市场范围和大盘 `limit=0` 全历史，已通过正式入口再次请求所有五项接口及参数分支；采集于 2026-12-08 09:04:18 UTC 的 [验证记录](../tests/fixtures/eastmoney/fund_flow_rankings_validation.json) 中，所有请求均因 `ProxyUnavailableError` 失败，没有新增响应正文。该记录 SHA-256 为 `f994e380bebe1a07ca0ff34a39261a9ae6f1e5ccac4c96dc08ec4932210c4848`。因此现有真实样本可证明入口字段映射和首页展示，不足以验收完整分页、真实上游页长上限、各参数分支或全历史范围。

2026-12-08 10:39:03 UTC 又使用 `--full --branches --direct` 对五个入口及 14 个参数分支发起 19 项请求，覆盖个股 3/5/10 日、主力沪深 A 股、行业/概念/地域板块 5/10 日与今日、板块成分 5/10 日，以及应用页长 100 和大盘 `limit=0`。全部在响应头前断开，统一记录为 `EgressRetryStopped`，没有执行到可验证的翻页响应。完整请求与失败类型保存在 [直连全面复核记录](../tests/fixtures/eastmoney/fund_flow_rankings_full_validation_2026-12-08.json)，SHA-256 为 `5548a3a24274f17240eb93e2ee617a3e9e041cf41ee768d1c8c32ca710d9449c`。10:44:23 UTC 通过项目代理配置重复同一组 19 项请求，全部失败为 `ProxyUnavailableError`，记录在 [代理全面复核记录](../tests/fixtures/eastmoney/fund_flow_rankings_proxy_validation_2026-12-08.json)，SHA-256 为 `c4ad4663ef6227dc42406b32798b12d42a5d5e453bf82480b4060f3465c6a8f6`。另有固定 `FFLOW_UT` 的 `pz=100/500` 和板块 `fid`/`fid0` 对照请求记录在 [参数验证记录](../tests/fixtures/eastmoney/fund_flow_rankings_verification_2026-12-08.json)，同样未取得响应。每页 100 条仅是本地应用限制；上游实际最大页长仍未验证。

字段和行为复核：比例字段保留上游百分数原值；官方 `detail.js`、`bkzj/list.js` 与 `dapan.js` 将资金图表标为“单位:元”，图表刻度用除以 10⁸ 的方式显示“亿”，据此资金金额按元保留响应原值。样本支持主力净额等于大单与超大单净额之和。板块排行官网脚本默认按主力净额排序并把排序字段映射到 `fid`，现有真实样本请求使用 `fid0=f62`；为确认两种请求差异，分别用正式固定 `FFLOW_UT` 采集的 [验证记录](../tests/fixtures/eastmoney/fund_flow_rankings_verification_2026-12-08.json) 均在响应头前连接失败，记录 SHA-256 为 `036544057d43e47a9242897fd01c344301c44d6245b1dd7f577ee70d54ea4bf8`。现有样本记录的 `ut` 与项目固定 `FFLOW_UT` 不同，官网页面脚本还含用于页面初始化的另一枚 token；连接失败时无法判定数据接口接受哪一个固定值，故不把页面 token 当作正确值，也不以静态脚本替代接口重采。现有个股历史和通用板块历史资金流也不等同于这些排行与大盘接口；其历史窗口、字段及覆盖关系仍需逐项核对。

## 检查结果与限制

- 文档展示已逐项复核：五项资金流接口均以正式映射从真实 fixture 生成领域对象和完整中文 DataFrame，调用使用采样查询，表格保留全部字段与顺序。文档机械章节由 `--sync --write` 生成；每页 100 条明确为应用限制，未描述成上游硬上限。
- `uv run python tools/gen_interface_doc.py --all --check`：60 个接口通过。
- `uv run pytest -q tests/guards tests/unit/test_gen_interface_doc.py`：747 项通过；资金流和研究分页单测 `uv run pytest -q tests/unit/test_fund_flow_rankings.py tests/unit/test_research_reports.py`：21 项通过；全量 `uv run pytest -q`：2,459 项通过。
- 本地请求构造矩阵对个股四周期、主力八种市场、板块三类别乘三周期、板块成分三周期、自动/单页模式和全历史参数共 27 种组合断言通过；这验证代码构造与应用边界，不替代上游响应验证。
- `uv run ruff check .`、`uv run ruff format --check .`（360 个文件）、`uv run mypy src`（167 个源文件）均通过；`git diff --check` 通过。
- 依用户确认按当前 emshare 已有接口清单映射 85 项：本地差异台账（`docs/` 下研究资料，不入库）的 85 个函数与库存 CSV 按类别、建议阶段筛出的 85 行逐名及顺序一致，全部指向当前 catalog 并从 `em.__all__` 导出的 42 个入口；新增两项研究入口和五项资金流入口在交叉表单独标识。映射目标存在不代表字段语义等价或该接口已验收。

后续验收还需在上游恢复连接后，取得资金流完整分页、页长边界、其他周期/市场分支、`limit=0` 全历史和 `fid` / `fid0` 排序对照的真实响应，并核对 `ut` 差异与历史类覆盖；在这些证据缺口关闭前，本批保持未验收。

## 2026-12-10 资金流与研报补证与验收

本轮改用直连 HTTP（不经代理池）并让正式请求构造器生成参数，补齐了资金流参数矩阵与研报筛选证据。原始响应、请求、采集时间和 SHA-256 保存在 [资金流矩阵证据](../tests/fixtures/eastmoney/fund_flow_rankings_matrix_2026-12-10.json) 与 [研报筛选证据](../tests/fixtures/eastmoney/research_reports_validation_2026-12-10.json)。

- 资金流共 25 个真实案例全部成功：个股排行今日/3日/5日/10日；主力排行全部股票、沪深A股、沪市A股、科创板、深市A股、创业板、沪市B股、深市B股；板块排行行业/概念/地域 × 今日/5日/10日；板块成分 BK1034 今日/5日/10日；大盘 `limit=0` 返回 120 个交易日。
- 关键参数对照发现板块排行的 `fid0=f62` 不会按主力净额排序；官网脚本使用 `fid`。已把板块排行改为 `fid`，真实响应首行为当日主力净流入最高的板块，与官网页面一致。
- 自动翻页改为代码稳定排序（`fid=f12&po=0`）收齐全部记录，再按目标指标降序重排并重编序号；单页模式保留上游指标排序。这样避免盘中资金流值变化造成跨页重复或漏行。个股、主力、板块成分的稳定排序首屏均实测 `rc=0` 且代码升序；行业板块今日完整 5 页、496 条真实响应回放无重复，客户端重排后序号连续 1–496。
- 研报：盈利预测 `industry="白酒Ⅱ"` 真实筛选返回 18 条且全部属于该行业；个股研报 `code="600519"` 返回 `hits=783`、首页 2 条。盈利预测 2,775 条 6 页与个股研报 227 条 3 页的全量分页证据保持有效。
- 名称解析实测：搜索接口对“电源设备”返回“其他电源设备Ⅱ/Ⅲ”，精确名匹配应使用“其他电源设备Ⅱ”（BK1034）；文档示例已更正。名称解析仍只做精确匹配，不做模糊推断。
- 领域与 DataFrame 示例继续由正式映射从真实响应生成；新增测试 `tests/unit/test_fund_flow_matrix_validation.py` 逐案例校验请求参数、完整字段、值域、主力净额等式、领涨个股字段、稳定分页和研报筛选。

仍保留的限制：页长 100 是应用限制，不代表上游硬上限；B 股价格分别按美元/港元解释；上游资金流值盘中会变化，单页响应与全量快照不是同一时点；股票历史资金流与通用板块历史资金流不属于本轮 7 个入口。上述限制不影响本批验收结论。
