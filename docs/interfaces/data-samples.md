# 接口数据示例维护规范

接口的“数据示例”必须来自一次实际请求的响应。字段说明、测试构造值、按字段类型拼出的对象都不能代替真实输出。

## 每次新增接口的固定验收流程

| 顺序 | 必须完成 | 可核对的证据 | 验收方式 |
| --- | --- | --- | --- |
| 1 | 先阅读 K 线与全市场参考页，复用同类结构 | 两种示例的完整生成结果 | 对照审阅 |
| 2 | 每个 dataset 实际联网采集，优先两行 | 来源、时间、参数、原始响应、哈希 | 实际采集并复核；守卫验证记录完整与一致性 |
| 3 | 核对字段名、日期、单位、比例、空值与条件筛选 | 明确期望值的映射断言；异常行为说明 | 业务语义复核和回归测试 |
| 4 | 正式公开入口提供完整中文 DataFrame | 完整列序、原值、自定义列名、空结果 | 自动遍历注册表的通用守卫 |
| 5 | 同一响应生成领域模型和 DataFrame 示例 | 调用代码与打印输出、原始样本链接 | 公开入口重放与逐字节比较 |
| 6 | 同时审阅两种数据示例，简短调用且完整展示 | 与 K 线 / 全市场参考页对照的结果 | 展示复核，不能用列数或行宽数字代替 |
| 7 | 文档、格式、类型与全量测试通过 | 本次命令及实际检查结果 | 现有 CI 和发布前检查 |

这些步骤每次都执行。缺少证据、发现错误或展示不合格时，状态是“未验收”，必须修正或如实列出限制，不能以“已有守卫”作为完成依据。无须每次改一套展示规则，也不能通过新增豁免、删列、改原始值或放宽守卫来通过验收。

## 新增接口检查单

新增接口先用脚手架生成模块与文档骨架，再补齐下列登记点；任一项遗漏都会被守卫拦下：

```bash
python tools/new_interface.py --name <name>_em --group <渠道分组> --desc "<中文说明>" --query <Query>
python tools/sync_docs_index.py --write   # 同步 README / overview / eastmoney 索引
pytest tests/guards                        # 剩余待补项会一次性列出
```

| 登记点 | 位置 | 守卫 |
| --- | --- | --- |
| 接口元数据（类目、参数、字段、示例） | `src/em/application/catalog.py` 的 `_INTERFACES` | `test_new_interface_registration_checklist` |
| 分页契约（页长、自动翻页、单次全量） | `src/em/application/catalog.py` 的 `_PAGING` | `test_paging_metadata.py` |
| 请求构造器导入与导出 | `src/em/application/registry.py` | `test_interface_acceptance.py` |
| 公共面导出（`<name>_em` / `df_<name>_em`） | `src/em/__init__.py` | `test_interface_doc_mechanical.py` |
| 文档注册与样例注册 | `tools/gen_interface_doc.py` | `test_interface_doc_mechanical.py` |
| 真实响应 fixture | `tests/fixtures/eastmoney/` | `test_interface_doc_mechanical.py` |
| README / overview / eastmoney 索引 | 自动生成 | `test_docs_index_sync.py` |
| 目录树与分组归属 | 两份 `directory_tree.md` | `test_docs_coverage.py`、`test_naming_conventions.py` |

分页契约是限量说明的唯一事实源：新文档的「限量」由 `paging_spec` 渲染，既有文档的页长数字须落在契约允许的集合内。合并多个接口到同一模块时，非主接口必须在 `_PROVENANCE_OVERRIDES` 登记目标地址、样本与限量，否则守卫失败。

全列位置映射还须固定真实响应的列名与顺序，不能只校验列数；默认日期样例需保留实际查找请求和响应，文档回放按采集日重建动态默认值。

通用守卫从注册表发现新增接口及全部 dataset，无需再向某个测试清单逐个添加接口名：

```bash
uv run pytest -q tests/guards tests/unit/test_gen_interface_doc.py
```

全量验收仍执行仓库的质量检查：

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run python tools/gen_interface_doc.py --all --check
uv run pytest -q
```

提交说明需列明接口与 dataset、真实采集证据、字段语义复核、展示复核和实际检查结果；仍未验证的行为必须明确写出。上述命令在本地完成自动检查，现有 CI 与发布流程也运行全部测试；此处未配置远程仓库分支保护。

## 新增与更新流程

1. 使用项目的 HttpClient 和正式请求构造器采集非空响应，每个 dataset 至少一组。保存领域查询、请求 URL 与参数、采集时间、来源、完整响应和 SHA-256；默认日期另存解析结果。不得保存代理凭证或认证信息。
2. 对照上游列名核对字段、日期含义、空值和单位。发现响应与预期不同，修正实现或说明实际限制，不得修改原始数据来配合预期。
3. 将样例加入 `tools/gen_interface_doc.py` 的 `_SAMPLE_SPECS`。新增接口同时加入 `_DOC_REGISTRY` 和源码溯源守卫；统一接口覆盖所有 dataset。
4. 从同一份响应经正式映射和 DataFrame 转换生成两种数据示例，调用代码也使用记录的参数。新增接口在正式 DataFrame 转换器中声明完整中文列，在 `_SAMPLE_TITLES` 登记分组标题，复用统一排版。文档注明采集日期和展示范围。
5. 对照 [stock_kline_em.md](eastmoney/ashare_stocks/stock_kline_em.md) 和 [stock_list_all_em.md](eastmoney/ashare_stocks/stock_list_all_em.md) 审查完整性与可读性，再运行离线检查。采集不成功时保留“未验证”状态，不能以占位示例完成验收。

本批估值、公司行动和个股大宗交易样例可用以下命令更新：

```bash
uv run python tools/capture_live_interface_samples.py --write
uv run python tools/gen_interface_doc.py --sync --write
uv run python tools/gen_interface_doc.py --all --check
uv run pytest tests/guards tests/unit/test_gen_interface_doc.py tests/unit/test_corporate_actions.py tests/unit/test_corporate_actions_dataframe.py
```

采集脚本仅在本次选择的全部案例成功后覆盖固定样本。可通过 `--only suspension restricted_summary restricted_detail` 只刷新相关案例，配合 `--direct` 使用直连；其余原始响应和采集时间保持原样。新采集案例分别保存采集时间，默认日期还保留查找请求、完整响应与哈希。其他协议需扩展采集器和重放器，保留同等来源与请求校验；禁止把新接口加入旧格式豁免清单。

主要财务指标的两个 dataset 使用同一采集器，分别登记 `financial_indicator_report` 和 `financial_indicator_quarterly`，写入独立样本：

```bash
uv run python tools/capture_live_interface_samples.py --write --direct --only financial_indicator_report financial_indicator_quarterly --output tests/fixtures/eastmoney/financial_indicators.json
```

该接口的字段语义仍存在证据缺口，详见维护者本地主要财务指标交付记录；样例更新或守卫通过不改变未验收状态。


机构调研、基金持仓及股东/董监高行为的 13 个 dataset 共用一份独立样本，分别保存每个 dataset 的完整原始响应和请求哈希；基金持仓汇总另保存末页响应以核对总数：

```bash
uv run python tools/capture_live_interface_samples.py --write --direct --only research_detail research_statistics fund_market fund_detail shareholder_free_analysis shareholder_free_change shareholder_free_statistics shareholder_free_teamwork shareholder_meeting shareholder_executive_change shareholder_action_in_concert shareholder_management_detail shareholder_management_person --output tests/fixtures/eastmoney/research_holdings_behavior.json
```


一致行动人使用 `datacenter.eastmoney.com/api/data/get` 的 `var mwUyirVm=...` 响应；采集器重放保留该包络并用正式兼容解析器映射，不得转换或改写原始 JSON。样例只展示公开接口实际映射的业务字段；上游 Python 包装层额外生成的“序号”是本地行号，不作为原始字段伪造。

这批接口的排序与身份字段修改还可独立采集相邻两页并复取首页，原始正文、解析响应及两种哈希写入 `tests/fixtures/eastmoney/research_holdings_behavior_pagination_validation.json.gz`：

```bash
uv run python tools/capture_research_holdings_behavior_pagination_validation.py --write --direct
uv run pytest -q tests/unit/test_research_holdings_behavior_pagination_validation.py
```

该补证固定为每页 50 条的相邻页和首页重复查询，覆盖 7 个受影响 dataset，不代表全部历史或长期并发下的快照一致性。字段值变化后仍须重新审阅映射与文档，不可仅替换哈希。

这批接口的完整分页验收另以 15 个指定查询覆盖全部 13 个 dataset，逐页保存独立 fixture，并通过正式公开入口回放；每个场景完成后立即落盘。报告期和筛选范围见维护者本地机构调研、基金持仓与股东行为验收记录：

```bash
uv run python tools/capture_research_holdings_behavior_full_validation.py --write --direct
uv run pytest -q tests/unit/test_research_holdings_behavior_full_validation.py
```

全量证据保存在 `tests/fixtures/eastmoney/research_holdings_behavior_full_validation/`。发现身份碰撞时的原始响应保存在 `research_holdings_behavior_identity_probe/`；源站涨幅比例展示依据保存在 `research_holdings_behavior_source_evidence/`。完整翻完指定查询不等于枚举所有报告期和参数组合。


个股研报与分析师盈利预测的首页样例由正式请求构造器采集，两个案例分别登记 `profit_forecast` 与 `research_report`，写入独立样本：

```bash
uv run python tools/capture_live_research_samples.py --write --direct --only profit_forecast research_report
uv run python tools/capture_live_research_pagination.py --write --direct
```

首页样例保存在 `tests/fixtures/eastmoney/research_reports_live.json`；完整分页证据保存在 `tests/fixtures/eastmoney/research_reports_pagination_probe.json.gz`，逐页保留请求、原始响应与哈希，回放测试逐页校验 SHA-256、请求参数、源响应总数与身份唯一性。


发行与公司事件的 12 个 dataset 共用一份首页样本，逐案例保存查询、请求、完整响应与哈希：

```bash
uv run python tools/capture_live_issuance_event_samples.py --write --direct
```

样本写入 `tests/fixtures/eastmoney/stock_issuance_events.json`。覆盖 apply（沪深与北交所）、declare、review、tutor、register、qualified、allotment、seasoned_issue，以及 calendar、major_contract、broker_monthly；每个案例只取 pageSize=2 的首屏，不对全量历史作完整性承诺。


五项资金流排行入口的首页证据保留在 `tests/fixtures/eastmoney/fund_flow_rankings_probe.json`，官网字段脚本依据保留在 `fund_flow_rankings_page_scripts.json`。追加采集写入新文件而不覆盖既有证据：

```bash
uv run python tools/capture_fund_flow_rankings.py --write --direct --output tests/fixtures/eastmoney/fund_flow_rankings_validation.json
```

资金流排行的四种个股周期、八个证券范围、三类板块与三个周期、板块成分股三个周期已由 2026-12-10 参数矩阵覆盖；板块排行完整 5 页、496 条也已在同一矩阵中回放。2026-12-11 09:06-09:07（开盘前）另经正式公开入口完整回放个股排行 54 页、5303 条，主力排名 54 页、5303 条，板块成分股今日 4 页、36 条及 5日/10日各 1 页、36 条；开盘前今日资金流值为空，数值映射以参数矩阵样本为准。每页 100 条为应用限制，超过 100 在请求前报错；上游硬上限未单独测定，盘中跨页变化仍可能触发完整性错误。全量样本见 [资金流全量分页证据](../../tests/fixtures/eastmoney/fund_flow_rankings_full_validation_2026-12-11.json.gz)。

## 展示标准

[stock_kline_em.md](eastmoney/ashare_stocks/stock_kline_em.md) 是主要排版参考：调用简短，领域对象每条一行，完整中文表格用多行数据横向比较。[stock_list_all_em.md](eastmoney/ashare_stocks/stock_list_all_em.md) 也沿用同样的结构。新增文档同时满足真实、完整、可读、能由调用代码复现四项条件。

- 来源、采集日期和原始样本链接只在代码块外简短注明；完整查询、请求、响应与哈希保存在 fixture。数据代码块不出现采集日志、查询 JSON 或字段名元组。
- 优先展示两条实际记录，每个领域对象一行；不足两条按实际展示，不编造数据，也不强制把每个字段竖排。
- DataFrame 展示全部返回字段，中文列名由正式接口提供，顺序与领域字段一致；调用示例不额外选列、改名或配置 pandas 全局选项。自定义列名使用原有 columns 参数，单独说明。
- 宽表按 pandas 分栏展示全部列，每组保留对应的行索引；不限制字段数，不因行宽阈值删除字段。K 线参考页本身有 11 列，“最多 8 列”无法作为共同标准。
- 多个 dataset 用中文业务说明并附 dataset 名，组间留空行；不使用采集器内部案例名称或长串参数作标题。
- 统一生成器负责排版。新增接口登记真实样本和中文分组标题即可，完整中文列复用正式转换器，避免文档和实现各维护一套列。
- 自动检查通过后，仍需把两种数据示例与参考页并排审阅。字段和值正确、某个行宽数字合格，都不能单独代表展示合格。

## 自动检查与复核边界

CI 离线双向核对公开导出、catalog、文档注册表和样例注册表，新增接口缺少任一项会失败。新格式按 pageSize=2 采集，要求来源记录、合法采集时间、成功的非空响应，并检查实际请求与正式查询构造器完全一致。统一接口缺少某种 dataset 的样例也会失败。

响应哈希按 UTF-8 JSON（无多余空白、保留键顺序）计算，能发现数值和字段顺序变化。领域模型与 DataFrame 示例重新生成后逐字节比对，手填占位说明或过期输出不能通过。CI 会拒绝正式文档残留的 TODO 等占位内容和混入数据块的采集元数据。`tests/guards/test_interface_acceptance.py` 自动发现新增接口 / dataset，经公开入口检查导出、请求、完整字段与原值、默认中文列、自定义列名和空结果；示例执行测试仅替换联网边界，保留实际公开入口、请求构造和转换器，确认打印输出与文档一致。回归检查保留 K 线参考页的 11 列，防止再次引入随意的列数与行宽上限。边界测试可以独立构造数据，但不能作为文档来源。

哈希只证明文件内容一致，不能单独证明来源真实；真实性依靠实际采集、保留请求与响应、审查来源建立。既有接口保留原样例格式，新增接口不得沿用缺少来源校验的旧路径。本批新格式覆盖 5 个新增接口和大宗交易按代码查询，共 15 组采样，包含估值日期区间、回购组合筛选及四类证券代码。


本批报表在正式请求中声明真实记录身份，公共分页器检查重复、缺页与总数漂移；大宗成交身份包含 `DAILY_RANK`，不可按映射后相同值去重。守卫自动检查自定义列名冲突（含空结果）、全部文本参数的错误类型，以及每组真实样例的身份列。边界故障注入与线上样例分开保存，禁止修改原始样例来凑出故障场景。
