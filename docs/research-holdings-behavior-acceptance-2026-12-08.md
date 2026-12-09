# 机构调研、基金持仓与股东行为实施与验收记录（2026-12-08）

## 状态：验收通过（受限于已记录的查询条件）

这批接口的 13 个 dataset 已接入公开入口。15 个真实查询场景全部逐页采集并经正式请求构造器、解析器、分页器和公开入口重放，共核对 489,202 条记录、1,049 页，另复取 15 个首页。所有查询总数、页数、记录身份、首末页、映射结果和字段顺序均一致；全部测试、守卫、格式、类型与文档检查通过。结论限于下表所列的报告期和查询参数，不代表所有历史时期或所有筛选组合。

## 接口与真实采集

| 接口 | dataset | 来源与采集时间（UTC） |
| --- | --- | --- |
| `institution_research_em` | `detail` | `datacenter-web.eastmoney.com`；2026-12-08 08:42:53 |
| `institution_research_em` | `statistics` | `datacenter-web.eastmoney.com`；2026-12-08 08:42:53 |
| `fund_holdings_em` | `market` | `data.eastmoney.com/dataapi/zlsj/list`；2026-12-08 07:25:28 |
| `fund_holdings_em` | `fund_detail` | `datacenter-web.eastmoney.com`；2026-12-08 07:25:27 |
| `shareholder_behavior_em` | `free_analysis` | `datacenter-web.eastmoney.com`；2026-12-08 07:35:55 |
| `shareholder_behavior_em` | `free_change` | `datacenter-web.eastmoney.com`；2026-12-08 11:52:06 |
| `shareholder_behavior_em` | `free_statistics` | `datacenter-web.eastmoney.com`；2026-12-08 11:52:07 |
| `shareholder_behavior_em` | `free_teamwork` | `datacenter-web.eastmoney.com`；2026-12-08 07:25:28 |
| `shareholder_behavior_em` | `meeting` | `datacenter-web.eastmoney.com`；2026-12-08 11:52:07 |
| `shareholder_behavior_em` | `executive_change` | `datacenter-web.eastmoney.com`；2026-12-08 08:22:00 |
| `shareholder_behavior_em` | `action_in_concert` | `datacenter.eastmoney.com/api/data/get`；2026-12-08 08:31:27 |
| `shareholder_behavior_em` | `management_detail` | `datacenter-web.eastmoney.com`；2026-12-08 12:42:25 |
| `shareholder_behavior_em` | `management_person` | `datacenter-web.eastmoney.com`；2026-12-08 12:42:25 |

文档样例每组最多两条，13 个 dataset 的查询参数、实际请求、完整原始响应和响应 SHA-256 保存在 [接口样例 fixture](../tests/fixtures/eastmoney/research_holdings_behavior.json)。完整分页证据由 [15 个全量查询 fixture](../tests/fixtures/eastmoney/research_holdings_behavior_full_validation/) 保存，逐页保留请求、原始响应正文、响应摘要、身份和映射结果摘要。每个场景复取首页，所有页数、记录数和身份校验通过。

| dataset | 上游总数 | 页数 | 采集时间（UTC） |
| --- | ---: | ---: | --- |
| `research_detail` | 3,442 | 69 | 2026-12-08 11:34:00 |
| `research_statistics` | 2,755 | 6 | 2026-12-08 11:34:01 |
| `fund_market` | 3,863 | 8 | 2026-12-08 11:34:04 |
| `fund_detail` | 8 | 1 | 2026-12-08 11:34:05 |
| `shareholder_free_analysis` | 56,559 | 114 | 2026-12-08 11:34:28 |
| `shareholder_free_change_all` | 35,176 | 71 | 2026-12-08 11:34:38 |
| `shareholder_free_change_social` | 65 | 1 | 2026-12-08 11:34:41 |
| `shareholder_free_statistics_all` | 35,178 | 71 | 2026-12-08 11:39:45 |
| `shareholder_free_statistics_social` | 65 | 1 | 2026-12-08 11:40:05 |
| `shareholder_free_teamwork` | 21,976 | 44 | 2026-12-08 11:40:10 |
| `shareholder_meeting` | 3,855 | 8 | 2026-12-08 11:45:19 |
| `shareholder_executive_change` | 147,752 | 296 | 2026-12-08 11:46:16 |
| `shareholder_action_in_concert` | 4,732 | 10 | 2026-12-08 11:46:34 |
| `shareholder_management_detail` | 173,775 | 348 | 2026-12-08 12:41:45 |
| `shareholder_management_person` | 1 | 1 | 2026-12-08 12:42:04 |

## 本次问题修复与分页补证

- 调研明细身份补充 `ORG_TYPE`、接待方式、地点及实网存在的 `NUMBERNEW`；统计身份补充接待方式、接待人和地点。排序覆盖上述身份维度，避免只凭日期等少量字段将不同记录判成同一条。边界测试构造“旧身份相同但上述字段不同”的两条记录，核对自动翻页后两条都保留；同一条记录重复时仍触发 `IncompleteReportError`。
- 流通股东变动的全类型查询共 35,176 条，其中 19,775 条 `HOLDER_CODE` 为空，且同名持有人会有不同股票集合。身份扩充为 `HOLDER_CODE`、名称、报告期和 `SEAB_JOIN`，排序请求额外取得 `HOLDER_NEW` 并以名称、股票集合收尾；全量排序无逆序，复取首页原始正文相同。
- 流通股东统计发现两组旧身份相同的记录分别属于“社保”和“其他”。身份加入股东类型、名称与股票集合，排序加入类型和名称；完整 35,178 条身份唯一。上游拒绝按 `SEAB_JOIN` 排序（9501/103），所以它保留为身份维度而不作为排序字段。已接受的排序在所选完整快照中严格有序。
- 股东大会 `SERIAL_NUM` 在一家公司内出现一对完全相同的展示记录。向上游请求隐藏字段 `RN` 后，两行分别为 52、53；身份增加证券代码和 `RN`，排序将 `RN` 作为尾键。上游接受该字段与排序，全量 3,855 条身份唯一。
- 董监高明细的上游实际最多返回 500 条/页，即使请求 5,000 条/页也报告 348 页。正式请求页长改为 500；重新采集两类管理层明细后，增加以真实响应回放 `limit=800` 的断言，确认会取第 2 页并准确返回 800 条。
- 董监高明细在同日期、证券和人员下按 `GGEID` 排序；一致行动人旧接口实测接受 `st=noticedate,dim_scode,sharehdname,rank` 与对应方向列表。完整响应已重新采集，公开字段及字段顺序未变。
- `dataset`、`holder_type`、`direction` 明确拒绝 `None`，在创建网络客户端前抛出带字段名的 `ValueError`。可选日期、证券代码、人员姓名仍允许 `None`，由相应分支校验必需值。
- 基金汇总对 `pages=0`、空数据但 `total>0` 的矛盾响应不再静默返回空结果；整轮复核后抛出 `IncompleteReportError` 并保留上游总数。删除该分页链路未消费的 `keys` 和 `identity_values`，不再逐行序列化完整原始记录，只保存分页身份；未做性能基准，不承诺具体加速比例。

[相邻页补证 fixture](../tests/fixtures/eastmoney/research_holdings_behavior_pagination_validation.json.gz) 由 `tools/capture_research_holdings_behavior_pagination_validation.py --write --direct` 于 2026-12-08 11:47 UTC 重新采集，逐请求保留完整 URL、参数、原始响应正文、解析响应、时间和两种 SHA-256。7 组均使用 50 条/页，采集第 1、2 页后复取第 1 页，共 21 次响应；总数、页数、身份唯一性和首页顺序一致。完整 15 场景的逐页采集另由上表对应 fixture 验收。

| dataset | 该查询上游总数 | 两页实际条数 | 覆盖边界 |
| --- | ---: | --- | --- |
| 机构调研明细 | 3,442 | 50 + 50 | 不同调研记录的跨页身份 |
| 机构调研统计 | 2,755 | 50 + 50 | 同公告日统计记录的跨页身份 |
| 流通股东变动统计（社保） | 65 | 50 + 15 | 收齐所选查询，含末页 |
| 股东大会 | 3,855 | 50 + 50 | 同公告日与 `RN` 次排序 |
| 股东增减持 | 147,752 | 50 + 50 | 增减持记录的跨页身份 |
| 一致行动人 | 4,732 | 50 + 50 | 同公告日证券代码递增生效 |
| 董监高明细 | 173,775 | 50 + 50 | 明细记录的跨页身份 |

在线数据会变化，分页补证与文档样例各自采集时的总数可以不同。两页及一次复取不能证明长时间并发下的数据快照一致性；上游持续新增/更新时仍依靠分页完整性检查显式失败。全量分页矩阵覆盖指定查询下的完整结果，没有逐一枚举所有报告期、机构类别或筛选组合。

## 字段语义与展示复核

- 机构调研明细和统计分别按调研日期、公告日期严格使用 `date` 下界；核对价格为元、涨跌幅为百分数、机构数为家，空的机构类型和调研人员保留 `None`。
- 基金汇总核对 `TOTAL_SHARES` 为股、`HOLD_VALUE` 为元、`HOLDCHA_RATIO` 为百分数；基金明细核对 `TOTAL_SHARES` / `HOLD_MARKET_CAP`，并以持仓市值除持股数回算样例每股价格。
- 股东变动统计核对新进、增加、不变、减少数量之和等于总只数；董监高明细核对 38,800 股 × 25 元/股 = 970,000 元；高管增减持保留万股单位和正负方向。一致行动人保持 JSONP 原始包络，并保留股数、比例及公告日期。
- 股东统计九项涨幅来自上游比例值。2026-12-08 实际采集的[东财统计页面响应](../tests/fixtures/eastmoney/research_holdings_behavior_source_evidence/shareholder_statistics_page.json.gz)将九列标为百分数并对原值乘 100 展示；真实样例 `0.03452525` 对应 `3.452525%`。另将该股东对应的 59 只股票逐只与同报告期 `free_analysis` 比较，10 日平均、最大、最小涨幅换算后的误差都小于 `1e-6`。三个周期的接口返回值均保留原比例，不在映射中缩放。
- 股东类型筛选通过真实请求验证后接入 `free_change` 与 `free_statistics`；`free_analysis` 的上游类型筛选返回空，因此此 dataset 不发送该筛选。文档样例使用可读的社保记录，未裁剪长文本字段。
- 三份接口文档完整列出各 dataset 的字段映射，领域模型与默认中文 DataFrame 样例都从对应真实响应生成；调用仅查询并打印，展示全字段和完整行。共 13 个 dataset 的文档代码实际输出均由回放测试比较。目录索引和公共接口列表已更新。
- 本地 85 项差异台账（`docs/` 下研究资料，不入库）追加本批交叉表，逐项标出原函数基线、当前入口、字段/参数/单位及范围差异；静态上游清单不作为本轮真网证据。

## 前次检查结果（本次修复前）

- 本批 guards、文档生成器、样例语义、分页、catalog 与单位相关测试：842 passed；仅排除全仓公开入口 / catalog 总数守卫，该守卫被下方 5 个未登记的资金流导出阻断。
- `uv run python tools/gen_interface_doc.py --all --check`：55 个接口通过，失败 0。
- 本批涉及文件 Ruff 检查和格式检查通过；本批的 5 个源码模块 mypy 通过。
- `git diff --check` 通过。
- 全量 `uv run pytest -q`：2,369 passed、2 failed。一个失败是 5 个资金流入口已在 `em.__all__` 导出但尚未加入 catalog；另一个是主要财务指标单季度字段证据测试访问不到 `verified` 键。
- 全仓 `ruff check .`、`ruff format --check .` 与 `mypy src` 仍在资金流文件报错（导入/格式、缺类型注解等）。这些错误不在本批文件；在该共享工作区未修复，因此不能把全仓验收写成通过。

接口文档：[机构调研](interfaces/eastmoney/ashare_research/institution_research_em.md)、[基金持仓](interfaces/eastmoney/fund_market/fund_holdings_em.md)、[股东及高管行为](interfaces/eastmoney/ashare_shareholders/shareholder_behavior_em.md)。

## 本次检查结果

- 本批核心回归、15 场景真实全量分页重放、目录与文档生成器测试（含 `limit=800` 跨 500 条页界）：371 passed。
- 自动发现式接口守卫：546 passed；覆盖公开入口、全部 dataset 字段和值、默认中文列、自定义列名、空结果和文档样例实际打印。
- 全仓 `uv run pytest -q`：2,486 passed。
- `uv run ruff check .`：通过；`uv run ruff format --check .`：362 个文件已格式化；`uv run mypy src`：167 个源文件无错误。
- `uv run python tools/gen_interface_doc.py --all --check`：60 个接口通过；`git diff --check`：通过。三份本批文档已同步，并人工对照 K 线与全市场参考页确认调用简短、领域记录逐条一行、DataFrame 保留完整中文列及原值。
