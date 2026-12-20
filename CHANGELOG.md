# 更新日志

版本号遵循语义化版本。PyPI 发行名为 `emshare`，导入名为 `em`。

## [0.1.15] - 2026-12-20

- 新增 `board_kline_by_name` 便捷入口：按中文板块名称解析后取板块历史 K 线，查不到返回 `None`；底层 `board_kline_em` 保持不变。
- K 线参数兼容增强：`stock_kline_em` / `board_kline_em` 的 `period` 兼容上游别名 `daily` / `weekly` / `monthly` 与 `日k` / `周k` / `月k`，`stock_kline_em` 的 `adjust` 兼容空字符串 `""` 表示不复权。
- 文档维护：修正 `board_industry_list_em` 文档中的板块数量快照并注明数量随上游实时变化。

## [0.1.14] - 2026-12-20

- 新增显式全量/迭代翻页辅助：`board_constituent_full_all`、`board_list_full_all`、`stock_list_full_all`、`hk_stock_list_full_all` 及其 `iter_*` 版本；固定 `f12` 稳定排序，支持有界并发、`max_pages` 上限、每页最多 `max_rounds` 轮尝试、`checkpoint` 断点续取与 `IncompleteSnapshotError` 部分结果，单页接口保持不变。
- CLI 新增 6 个预设：`shareholdertop10`、`boardspot`、`boardconsfull`、`boardlistfull`、`marketfull`、`hklistfull`，分别对应 F10 十大股东、单板块实时指标、板块成分股完整行情、板块列表完整列、A 股全字段列表与港股全字段列表接口。

## [0.1.13] - 2026-12-20

- 新增 `shareholder_top10_em` / `df_shareholder_top10_em`：F10 单股十大股东与十大流通股东，按 6 位 A 股代码与季末报告期查询（`dataset="holding"` / `"free_holding"`），自动补 SH / SZ / BJ 市场前缀；返回最多前 10 名股东，保留全部 10 / 11 个字段与中文 DataFrame 列。
- 修正 `board_industry_list_em` / `df_board_industry_list_em` 历史字段口径：上游 `f20` 实为总市值，`Board.turnover` 更名为 `Board.total_market_cap`，DataFrame 列「成交额」更正为「总市值」（数值不变；迁移：`b.turnover` → `b.total_market_cap`，列「成交额」→「总市值」）。
- 新增 `board_spot_em` / `df_board_spot_em`：按 `BK` 板块代码查询单板块完整实时指标，保留代码、名称与最新/最高/最低/开盘/成交量/成交额/涨跌幅/振幅/换手率/涨跌额，DataFrame 输出 `item` / `value` 纵表。
- 新增 `board_constituent_full_em` / `df_board_constituent_full_em`：板块成分股完整行情，包含成交量、振幅、开高低、昨收、市盈率-动态、市净率与主力净流入，并保留页内连续序号。
- 新增 `board_list_full_em` / `df_board_list_full_em`：按上游完整列返回板块列表（排名、总市值、换手率、涨跌家数与领涨股），概念/行业/地域板块共用。
- 新增 `stock_list_full_em` / `df_stock_list_full_em`：A 股实时列表完整上游 23 列（估值、市值、涨速与多周期涨跌幅），支持全市场、沪深北、科创/创业、新股/ST 范围筛选。
- 新增 `hk_stock_list_full_em` / `df_hk_stock_list_full_em`：港股实时列表完整上游 12 列（含序号），支持全部港股、主板与创业板范围。

## [0.1.12] - 2026-12-19

- `stock_trends_em` 的 `market` 扩展支持 `hk` 港股与 `bk` 板块，覆盖上游港股与板块 1 分钟分时分支；1 分钟仅最近交易日窗口，板块/港股单位与 A 股有别，详见文档。
- CLI 的 `trends` 预设同步支持 `--market hk` / `--market bk`，并拒绝预设与市场不匹配的组合（如 `kline --market bk`、`trends --market csi`）。
- 4 个港股接口（`hk_hot_rank_em`、`hk_profile_em`、`hk_financial_indicator_em`、`hk_famous_spot_em`）的请求构造与异常处理路径统一，公开参数与返回结构不变，原渠道函数保留为兼容包装。

## [0.1.11] - 2026-12-18

- 新增 21 个接口，均提供对应 `df_` 版本：
  - A 股情绪与资讯：`stock_hot_rank_em`（人气榜/飙升/历史/粉丝特征/实时/最新/关联/热词）、`stock_comment_em`（千股千评/参与意愿/关注指数/历史评分/机构参与度）、`stock_news_em`（财经早餐/全球快讯/个股新闻）、`stock_analyst_em`（分析师排行/跟踪成分/历史指数）。
  - 港股：`hk_hot_rank_em`、`hk_profile_em`、`hk_comparison_em`、`hk_financial_indicator_em`、`hk_financial_report_em`、`hk_famous_spot_em`。
  - 美股：`us_stock_spot_em`（全市场 140 页全量）、`us_famous_spot_em`（六类知名美股）、`us_pink_spot_em`（粉单全量并还原缩放）、`us_stock_kline_em`（显式 secid 日/周/月与复权）、`us_stock_min_em`（最近 5 个交易日分钟）、`us_financial_indicator_em`、`us_financial_report_em`（三表 × 年报/单季/累计）。
  - B 股与比价：`stock_ab_comparison_em`、`stock_ah_spot_em`、`stock_b_spot_em`、`stock_a_stop_em`。
- `stock_hsgt_sh_hk_spot_em` 扩展 `market` 支持 `sh` / `sz` / `all`，覆盖沪、深及全部港股通标的完整快照。
- 美股列表代码统一为 `f13.f12`，同一 ticker 跨市场不再误判重复；全市场与粉单自动翻完全部页并校验总数、页长和代码唯一性。
- 港股与美股 F10 历史指标、三表按 dataset 过滤并自动翻完全部页，统一校验总数、页长、记录身份与响应结构；港股指标币种改由同报告期财报摘要覆盖并检测冲突，三表及指标金额单位按报告期币种说明。
- 加固港股人气榜分页元数据与唯一键检测、AB/AH/B 股/两网及退市与美股列表的上游列完整性校验；拒绝未知 B 股市场、非法分页元数据、重复或缺失记录及业务错误被当作网络故障重试。
- 说明：港股人气榜 `rank` 为前 100 名，`history`/`realtime`/`latest` 按单只港股返回当前窗口；美股分钟仅最近 5 个交易日；两网及退市为当前板块行情而非全部历史名录。

## [0.1.10] - 2026-12-13

- 新增 10 个接口：A 股新股发行与 IPO 审核（`stock_issuance_em`）、公司动态与重大合同（`stock_company_event_em`）、商誉明细与减值预期（`stock_goodwill_em`）、同行比较（`stock_peer_comparison_em`）、股票与两融账户统计（`stock_account_em`）、筹码分布（`stock_cyq_em`）、当日逐笔（`stock_intraday_em`）、盘前分时（`stock_zh_a_hist_pre_min_em`）、沪深港通资金分时（`stock_hsgt_fund_min_em`）、沪港通标的快照（`stock_hsgt_sh_hk_spot_em`）；均提供 `df_` 版本。
- 股东户数历史与公告接口扩充 dataset / `ann_type` 选项。
- 行情接口统一拒绝非字符串市场参数；同行比较增加代码与市场匹配校验。
- 修复筹码分布计算性能、趋势与逐笔接口“查无此券”响应识别、港股通快照首屏完整性校验、申购合并顶格市值口径、上会信息身份列等问题。
- 商誉减值预期补充行业代码，便于区分同一公司多行业层级记录。

## [0.1.9] - 2026-12-11

- 资金流排行全量翻页改为按可用出口并发取回，缩短全市场拉取时间，并保持页序、总数与记录身份校验。
- 公告接口日期留空时改为取最近一个有公告的完整自然日（跳过今天），翻页期间新增公告按首页快照处理，避免默认调用因当天公告持续新增而失败。
- 6 个新增 F10 财务接口增加代码与市场匹配校验：代码前缀与市场不一致时本地报错，不再静默返回空页。
- 主营构成 `code` 列中文名改为“证券代码（含市场）”；利润表与现金流量表 DataFrame 按 `dataset` 选择字段映射。
- 一致行动人解析异常改抛 `InvalidContentError`，纳入渠道异常与页级重试；研报请求年份改用北京时间。
- 发布检查增加 sdist 体积上限，避免超过 PyPI 单文件限制。
- 机构调研与股东行为文档补充无参调用的默认规模提示。

## [0.1.8] - 2026-12-11

- 新增 16 个接口：A 股完整资产负债表、利润表、现金流量表、股本结构、主营构成、主要财务指标，机构调研、基金持仓、个股研报、分析师盈利预测，以及个股/板块/大盘资金流排行与板块成分股资金流；均提供对应 `df_` 版本。
- 统一报表增加分页完整性校验：未声明记录身份的报表也会检查页数、页长、响应列和跨页重复行，异常时抛 `IncompleteReportError` 并保留已取记录。
- 修正 F10 审计意见、上市状态等文本字段的类型映射，避免被当作数值处理。
- 修复沪深港通每日持股未指定日期时未取最近披露交易日的问题。
- 加强股东、质押等统一查询的文本参数类型校验，非字符串参数不再被静默当作空值。
- 完善资金流排行全量分页与页长边界说明；每页上限 100 条，超过会在请求前报错。

## [0.1.7] - 2026-12-07

- 修复 K 线端点对"查无此券"响应（rc=100/102 且 data=null）的处理：此前通用校验器将其误判为代理劫持页，导致有效 IP 被拉黑并耗尽换 IP 重试；现在新增专属校验器，该响应直接抛出 `SecurityNotFoundError`。
- 修复代理探测被 `UpstreamBusyError` 中断后单飞标记未清除的问题：此后同一 host 的所有探测请求都无法发出。
- 修复公告接口分页完整性校验缺失：翻页期间上游条数变动不再静默返回残缺结果。
- 修复主源回源超慢时降级备用源的窗口时长：从函数入口时刻起算改为回源完成时刻起算，使窗口时长与配置值一致。

## [0.1.6] - 2026-12-07

- 新增历史估值、分红方案、回购进度、限售解禁和停复牌接口及完整中文 DataFrame；大宗交易明细支持按证券代码查询，覆盖 A 股、B 股、基金和债券。
- 估值支持交易日区间；回购支持代码、公告日和进度组合筛选。修正停复牌历史日期筛选与解禁默认日期上限，保留显式查询未来计划的能力。
- 修正回购计划金额与已回购金额、解禁市场指数的字段语义；拒绝非法参数类型和自定义列名冲突，防止静默默认查询或覆盖原值。
- 报表缺少请求字段或持续分页不完整时明确报错；`IncompleteReportError` 保留已获取的领域记录，便于调用方处理。
- 源码包补齐运行接口示例和回归检查所需的配套文件。

## [0.1.5] - 2026-12-06

- 修复全市场股东报表报告期留空时直接取全表 `MAX(END_DATE)` 的问题：`holdings` / `free_holdings` / `holder_change` / `holder_analysis` / `holder_statistics` 改为取北京时间今天之前最近的季末，避免拿到稀疏甚至未来日期的报告期。
- `holdings` / `free_holdings` / `holder_analysis` 未显式指定 `limit` 时默认只取前 10000 条，与 `holder_change` / `holder_statistics` 一致；`0` 仍表示不限制。
- 股东类型传“其它”时按上游写法“其他”归一，避免 `holdings` / `holder_teamwork` 静默返回空结果。
- 异常类从 `em` 顶层导出，可直接 `from em import EmError`；README 股东示例改为可实际运行的命令并补充异常处理说明。
- K 线 `beg` / `end` 校验有效 `YYYYMMDD` 与先后顺序，列表接口 `page` / `size` 小于 1 时本地报错，不再透传上游。
- sdist 只打包已跟踪文档，避免本地构建把 `.gitignore` 排除的研究资料带入，保证与 CI 产物一致。

## [0.1.4] - 2026-12-05

- 修复股东 `holdings` 在默认每页 500 条时被上游以 9701 拒绝的问题：该报表改为每页 50 条；取最新报告期时不再带股东类型/变动类型过滤，避免回退到多年前的记录。
- 修复股东 `holder_analysis` 报告期留空时因 filter 缺少 `END_DATE` 被上游以 9501 拒绝的问题。
- 股东查询新增 `limit`：`holder_change` / `holder_statistics` 未显式指定时默认只取前 10000 条，`holder_teamwork` 默认前 5000 条；`0` 表示不限制，其他数据集默认不限制。
- 数据中心 9701 改为 `UpstreamBusyError`：不归咎代理出口，无备用出口时快速失败，中间重试日志降为 debug，最终只保留一条 warning。
- 补充沪深港通北向披露截止说明：北向个股持股/机构统计上游最新约到 2024-08-16 / 2024-09-30，之后日期返回空或 0 条不代表接口故障。
- 命令行新增 `shareholder` / `pledge` / `connect` / `notices` 四个预设，支持 `--dataset`、`--report-date`、`--connect-market`、`--notice-type`、`--limit` 等参数。
- 命令行新增 `--version`；`individual_history_hk` 从 dataset 元数据拆为字段分支，`interface_info` 不再把它列为可查询 dataset。

## [0.1.3] - 2026-12-04

- 新增股东、股权质押、沪深港通、A 股公告四个统一查询入口及 `df_*` 版本；有报告期/日期的报表留空时取最新报告期、交易日或最近一天。
- 修复股东分析计算列语法与机构持股只数映射；公告分页增加页级重试和 6 位 A 股代码校验。

## [0.1.2] - 2026-11-19

- 包元数据新增项目链接（主页、仓库、问题反馈、更新日志），PyPI 项目页侧边栏可直接跳到 GitHub。
- **行为变更**：`stock_list_all_em` / `df_stock_list_all_em` 补漏后仍缺数据时抛 `IncompleteSnapshotError`，不再只记一条警告并返回残缺结果；已取到的部分在异常的 `partial` 属性里，`fetched` / `total` 为已取条数与上游总量。命令行 `--preset market-all` 相应以失败退出。
- 预筛够用即停：新增 `Settings.proxy_prefilter_target` / `EM_PROXY_PREFILTER_TARGET`（默认 1），探到指定数量的活 IP 即停止探测，同批其余 IP 留作预留，在池 IP 失效或并发挤不下时再按需探测，仍只把探活通过的 IP 交给业务。代理按"发出过请求的 IP"计费时，顺序请求场景可少付未用到的 IP；设为 0 恢复整批全探。全市场快照会用上整批出口，始终整批探测，行为不变。
- 代理池统计新增 `ips_touched`（发出过请求的 IP 数，含探测）、`prefilter_skipped`、`reserve_adopted`。

## [0.1.1] - 2026-11-18

- 配置了动态代理源时，名称搜索改走业务客户端的代理路由：auto 模式先直连，出口被封（403/429）或直连失败自动切代理并探测回直连，always 模式全程代理；此路径的网络故障抛 `ChannelError`。未配置动态源、代理关闭或 never 时行为不变。
- 修复 auto 模式下代理源失效后主机永久停留在代理态的问题：代理池无出口且冷却期已过时放行一次单飞直连探测，成功回直连，失败重置冷却。
- 代理回源与预筛不再继承调用方剩余预算，按自身固定超时执行，避免临近超期的请求把健康 IP 判死并熔断代理源；调用方预算只决定是否再开下一轮回源。
- 回源空返回只受 1 秒负缓存约束，不再封锁到旧 IP 到期；仅重复交付在池 IP 时抑制回源。
- 后台续期按"剩余租期 ≤ 准入需求 + 提前量"触发，旧 IP 不满足准入前新批次就绪；续期失败后退避 3 秒。
- 请求成功但越过时间预算时，成功结果仍计入路由与出口状态。

- 修复代理 CONNECT/TLS 超时被误当上游读取超时的问题：受控连接按实际失败阶段分类，只有响应读取超时使用软重试；保留租期及总 deadline 限制。
- 关闭客户端或淘汰空闲代理管理器时显式关闭连接池，避免异常引用延迟释放保活连接；连接扩展仅作用于各自管理器，不修改 urllib3 全局状态。

- 移除代理使用额度保护及 SQLite 额度账本，代理采购和切换不再受免费、收费或进程新增上限影响。

- 新增 `Settings.proxy_url` / `EM_PROXY_URL` 固定代理：auto/always 直接使用，never/关闭仍直连，与动态源配置互斥；不采购、不预筛、不受短效 TTL 限制。
- 名称搜索和按名称取数支持同一 Settings，固定代理失败按不可换出口止损；隐藏固定代理认证信息的异常文本，新增出口与配置离线回归。

- 启用 Ruff TID251 与网络架构守卫，按函数限定三处会话创建和五条发送路径，拦截裸 HTTP 调用、常规别名绕过及环境代理策略修改。

- 无可替换出口时，行情主机连续两次远端断连提前终止，并传播到分页重试及补漏；保留瞬时故障恢复和动态代理轮换，不引入跨调用冷却。

- 统一业务、代理提取、预筛与名称搜索的网络策略：直连及重定向忽略环境/系统代理，动态出口只使用显式代理；保留环境 CA 证书配置与默认 TLS 校验，关闭隐式 netrc 认证。

- 路由关闭异常时仍关闭 HTTP Session；观测账本只保留 JSONL 运行指标。

- 修复后台续期虚假占用、池空隐式直连、多源全死重新入池及迟到请求污染路由状态。
- 30 秒短效代理从采购开始计时；全量分页预算传递至回源、锁等待、预筛和重试。
- 修复空末页覆盖总量、补漏误淘汰、读取超时分类及非出口 HTTP 错误误淘汰。
- 全量快照采用独立客户端与任务账本，结束释放资源；限制代理连接管理器和历史唯一 IP 集合。
- 校验无效超时、余量及非有限退避参数，实现随机退避抖动。
- 领取与复用代理时检查剩余租期，发送前再次验证并限制超时；大响应准入有上限，避免超时提示超过租期时循环采购。
- 重复交付临期 IP 时合并回源并抑制重复采购；保留有限旧出口供短预算请求使用，保存在途请求所需的租期信息。

## [0.1.0] - 2026-11-14

### 新增

- 首次发布：东方财富行情接口（板块 / 全市场 / K 线 / 分时 / 资金流 / 龙虎榜 / 大宗交易 / 财报等），返回领域模型。
- 可选 pandas 支持：`pip install "emshare[pandas]"` 后可用 `df_*_em` 系列。
- 动态代理池：多源冗余、预筛、连败熔断、TTL 续期、采购账本。
- 命令行入口 `emshare`（等价 `python -m em`）。
- 类型标注随包分发（`py.typed`），支持 `em.__version__`。

### 说明

- 采购账本默认写到 `$XDG_DATA_HOME/emshare/ledger.jsonl`，不再写入当前目录；`EM_LEDGER_PATH` 可改路径或设为 `none` 关闭。
- `import em` 与命令行都会自动读取运行目录下的 `.env`，只取 `EM_` 开头的变量，已设置的环境变量优先；`EM_ENV_FILE` 可指定路径或设为 `none` 关闭。装进 site-packages 后不再去包的上级目录找 `.env`。
- `emshare --init-env` 在当前目录生成带注释的 `.env` 模板（模板随 wheel 分发，已存在则不覆盖）。
- 没配代理源而直连全部失败时，异常信息与命令行输出会写明出口可能被封以及最少要配的 `EM_PROXY_API` / `EM_PROXY_NUM`。
