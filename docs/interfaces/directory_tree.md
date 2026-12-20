# 工程目录结构

`em` 包采用分层 + 领域模型架构，依赖方向 `domain ← core ← channels ← application`，由 `tests/guards/test_layering.py` 守卫。本页给出整个工程的目录树；渠道内代码与文档的逐目录对照见 [eastmoney/directory_tree.md](./eastmoney/directory_tree.md)。

```
em/                                          # 东方财富行情抓取
├── src/em/                                  # 源码包
│   ├── domain/                              # 领域模型（最内层，零渠道依赖）
│   │   ├── models.py                        # Quote/Kline/Trend/FundFlow/IndexQuote/HkQuote/FundQuote/LimitPoolStock/StockInfo/StockBidAsk/StockChange/BoardChange 及各自 Series/Page，BillboardEntry 及其余龙虎榜模型（BillboardStockStats/BillboardInstitutionTrade/BillboardInstitutionStats/BillboardBranchActive/BillboardBranchRank/BillboardBranchStats/BillboardBranchTrade/BillboardStockDate/BillboardSeat）、大宗交易模型（BlockTradeMarketDaily/BlockTrade/BlockTradeStockDaily/BlockTradeStockStats/BlockTradeBranchActive/BlockTradeBranchRank）、业绩与财报模型（EarningsReport/EarningsExpress/EarningsForecast/EarningsSchedule/BalanceSheet/IncomeStatement/CashFlowStatement），报表结果 ReportPage
│   │   ├── queries.py                       # BoardQuery/MarketQuery/KlineQuery/TrendQuery/FundFlowQuery/BoardKlineQuery/IndexListQuery/HkStockListQuery/FundListQuery/LimitPoolQuery/StockInfoQuery/StockBidAskQuery/StockChangesQuery/BoardChangesQuery/BillboardDetailQuery 及其余 9 个 Billboard*Query、6 个 BlockTrade*Query、7 个业绩与财报 Query 等
│   │   ├── units.py                         # 单位别名与换算（元 / % / 手 / 点 / 港元 / 股）
│   │   └── __init__.py
│   ├── core/                                # 基座：配置 / 弹性 / 代理 / 传输
│   │   ├── errors.py                        # 异常分层 + retryable 归类
│   │   ├── settings.py                      # 环境变量配置（Settings.from_env）
│   │   ├── resilience.py                    # RetryPolicy 退避重试
│   │   ├── proxy.py                         # ProxyPool + ProxyRouter（预筛 / 连败熔断 / TTL 续期 / 按 host 路由）
│   │   ├── transport.py                     # HttpClient（重试 + 代理 + 异常归类）
│   │   ├── env.py                           # .env 加载：import em 时自动读取（只取 EM_ 变量；含 & 不被 bash 截断）
│   │   ├── defaults.py                      # 默认值常量
│   │   ├── budget.py                        # 共享绝对时间预算（锁等待 / 新请求 / 重试）
│   │   ├── fixed_proxy.py                   # 固定出口路由（无采购 / TTL / 自动换 IP）
│   │   ├── session.py                       # 统一网络会话策略与有界代理连接管理
│   │   └── __init__.py
│   ├── channels/eastmoney/                  # 东财渠道适配
│   │   ├── ashare_boards/                   # 沪深京板块
│   │   │   ├── board_constituent/           # 板块成分股（board_constituent_em.py）
│   │   │   ├── board_constituent_full/      # 成分股完整行情（board_constituent_full_em.py）
│   │   │   ├── board_spot/                  # 单板块实时指标（board_spot_em.py，stock/get）
│   │   │   ├── board_fund_flow/             # 板块历史资金流（board_fund_flow_em.py）
│   │   │   ├── board_kline/                 # 板块历史 K 线（board_kline_em.py）
│   │   │   ├── board_industry_list/         # 板块列表（board_industry_list_em.py）
│   │   │   ├── board_list_full/             # 板块列表完整上游列（board_list_full_em.py）
│   │   │   ├── board_fund_flow_rank/        # 板块资金流排行（board_fund_flow_rank_em.py）
│   │   │   ├── board_fund_flow_component/   # 板块成分股资金流（board_fund_flow_component_em.py）
│   │   │   └── board_changes/               # 板块异动（board_changes_em.py，push2ex）
│   │   ├── ashare_stocks/                   # 沪深京个股
│   │   │   ├── stock_list/                  # 全市场列表（stock_list_em.py）
│   │   │   ├── stock_list_full/             # A 股全字段实时列表（stock_list_full_em.py）
│   │   │   ├── stock_kline/                 # 历史 K 线（stock_kline_em.py）
│   │   │   ├── stock_trends/                # 分时行情（stock_trends_em.py）
│   │   │   ├── stock_fund_flow/             # 个股资金流族：历史资金流、排行、主力排名（stock_fund_flow_em.py）
│   │   │   ├── stock_limit_pool/            # 涨跌停股池（stock_limit_pool_em.py，push2ex）
│   │   │   ├── stock_info/                  # 个股基本信息（stock_info_em.py，stock/get）
│   │   │   ├── stock_valuation/             # 个股历史估值（stock_valuation_em.py）
│   │   │   ├── stock_bid_ask/               # 个股五档盘口（stock_bid_ask_em.py，stock/get）
│   │   │   ├── stock_changes/               # 盘口异动（stock_changes_em.py，push2ex）
│   │   │   ├── stock_comment/               # 千股千评（stock_comment_em.py，数据中心）
│   │   │   ├── stock_hot_rank/              # 个股人气榜（stock_hot_rank_em.py，POST）
│   │   │   ├── stock_news/                  # 资讯（stock_news_em.py，GET）
│   │   │   ├── stock_analyst/               # 分析师（stock_analyst_em.py，GET）
│   │   │   ├── stock_cyq/                   # 筹码分布（stock_cyq_em.py，本地算法）
│   │   │   ├── stock_intraday/              # 当日逐笔成交（stock_intraday_em.py，details/get）
│   │   │   ├── stock_zh_a_hist_pre_min/     # 含盘前分钟的当日分时（stock_zh_a_hist_pre_min_em.py）
│   │   │   ├── stock_ab_comparison/         # AB 股比价（stock_ab_comparison_em.py）
│   │   │   ├── stock_ah_spot/               # AH 股比价（stock_ah_spot_em.py）
│   │   │   ├── stock_b_spot/                # B 股行情（stock_b_spot_em.py）
│   │   │   ├── stock_a_stop/                # 两网及退市行情（stock_a_stop_em.py）
│   │   │   └── clist_snapshot.py            # clist 板块快照通用翻页与完整性校验
│   │   ├── ashare_corporate_actions/        # 公司行动
│   │   │   ├── stock_dividend/              # 分红送配（stock_dividend_em.py）
│   │   │   ├── stock_repurchase/            # 股票回购（stock_repurchase_em.py）
│   │   │   ├── stock_restricted_release/    # 限售股解禁（stock_restricted_release_em.py）
│   │   │   └── stock_suspension/            # 停复牌（stock_suspension_em.py）
│   │   ├── ashare_issuance/                 # 发行与 IPO 审核
│   │   │   └── stock_issuance/              # 统一查询（stock_issuance_em.py）
│   │   ├── ashare_company_events/           # 公司动态与重大合同
│   │   │   └── stock_company_event/         # 统一查询（stock_company_event_em.py）
│   │   ├── ashare_company_analysis/         # 公司分析
│   │   │   ├── stock_goodwill/              # 商誉（stock_goodwill_em.py）
│   │   │   └── stock_peer_comparison/       # 同行比较（stock_peer_comparison_em.py）
│   │   ├── ashare_market/                   # 市场账户
│   │   │   └── stock_account/               # 股票账户与两融账户（stock_account_em.py）
│   │   ├── ashare_billboard/                # 龙虎榜（数据中心）
│   │   │   ├── billboard_detail/            # 龙虎榜详情（billboard_detail_em.py）
│   │   │   ├── billboard_stock_stats/       # 个股上榜统计（billboard_stock_stats_em.py）
│   │   │   ├── billboard_institution/       # 机构买卖每日统计（billboard_institution_em.py）
│   │   │   ├── billboard_institution_stats/ # 机构席位追踪（billboard_institution_stats_em.py）
│   │   │   ├── billboard_branch_active/     # 每日活跃营业部（billboard_branch_active_em.py）
│   │   │   ├── billboard_branch_rank/       # 营业部排行（billboard_branch_rank_em.py）
│   │   │   ├── billboard_branch_stats/      # 营业部统计（billboard_branch_stats_em.py）
│   │   │   ├── billboard_branch_trades/     # 营业部详情（billboard_branch_trades_em.py）
│   │   │   ├── billboard_stock_dates/       # 个股上榜日期（billboard_stock_dates_em.py）
│   │   │   └── billboard_stock/             # 个股龙虎榜详情（billboard_stock_em.py）
│   │   ├── ashare_block_trade/              # 大宗交易（数据中心）
│   │   │   ├── block_trade_market_daily/    # 市场统计（block_trade_market_daily_em.py）
│   │   │   ├── block_trade_detail/          # 每日明细（block_trade_detail_em.py）
│   │   │   ├── block_trade_stock_daily/     # 每日统计（block_trade_stock_daily_em.py）
│   │   │   ├── block_trade_stock_stats/     # 活跃 A 股统计（block_trade_stock_stats_em.py）
│   │   │   ├── block_trade_branch_active/   # 活跃营业部统计（block_trade_branch_active_em.py）
│   │   │   └── block_trade_branch_rank/     # 营业部排行（block_trade_branch_rank_em.py）
│   │   ├── ashare_earnings/                 # 业绩（数据中心）
│   │   │   ├── earnings_report/             # 业绩报告（earnings_report_em.py）
│   │   │   ├── earnings_express/            # 业绩快报（earnings_express_em.py）
│   │   │   ├── earnings_forecast/           # 业绩预告（earnings_forecast_em.py）
│   │   │   └── earnings_schedule/           # 预约披露时间（earnings_schedule_em.py）
│   │   ├── ashare_financial_statements/     # 财务报表与指标（数据中心）
│   │   │   ├── f10_statement.py             # 完整三表共享请求与公司类型
│   │   │   ├── f10_statement_fields.py      # 完整三表字段目录
│   │   │   ├── stock_financial_indicator/   # 主要财务指标（stock_financial_indicator_em.py）
│   │   │   ├── balance_sheet/               # 资产负债表（balance_sheet_em.py）
│   │   │   ├── income_statement/            # 利润表（income_statement_em.py）
│   │   │   ├── cash_flow_statement/         # 现金流量表（cash_flow_statement_em.py）
│   │   │   ├── stock_balance_sheet/         # 完整资产负债表（stock_balance_sheet_em.py）
│   │   │   ├── stock_income_statement/      # 完整利润表（stock_income_statement_em.py）
│   │   │   ├── stock_cash_flow_statement/   # 完整现金流量表（stock_cash_flow_statement_em.py）
│   │   │   ├── stock_share_structure/       # 股本结构（stock_share_structure_em.py）
│   │   │   └── stock_business_composition/  # 主营构成（stock_business_composition_em.py）
│   │   ├── ashare_research/                 # 研报、盈利预测与机构调研
│   │   │   ├── stock_profit_forecast/       # 分析师盈利预测（stock_profit_forecast_em.py）
│   │   │   ├── stock_research_report/       # 个股研报（stock_research_report_em.py）
│   │   │   └── institution_research/        # 机构调研（institution_research_em.py）
│   │   ├── ashare_shareholders/             # 股东与董监高行为
│   │   │   ├── shareholder_data/            # 股东数据（shareholder_data_em.py）
│   │   │   ├── shareholder_behavior/        # 股东大会、增减持与一致行动人（shareholder_behavior_em.py）
│   │   │   └── shareholder_top10/           # F10 十大股东（shareholder_top10_em.py）
│   │   ├── ashare_pledge/                   # 股权质押统一查询
│   │   │   └── pledge_data/                 # 质押数据（pledge_data_em.py）
│   │   ├── ashare_notices/                  # A 股公告统一查询
│   │   │   └── stock_notice/                # 公告数据（stock_notice_em.py）
│   │   ├── ashare_indices/                  # 沪深京指数
│   │   │   ├── index_list/                  # 指数列表（index_list_em.py）
│   │   │   └── index_fund_flow/             # 大盘指数资金流（index_fund_flow_em.py）
│   │   ├── hk_market/                       # 港股市场
│   │   │   ├── hk_datacenter.py             # 港股 F10 公共请求与分页
│   │   │   ├── hk_stock_list/               # 港股列表（hk_stock_list_em.py）
│   │   │   ├── hk_stock_list_full/          # 港股全字段实时列表（hk_stock_list_full_em.py）
│   │   │   ├── hk_hot_rank/                 # 港股人气榜（hk_hot_rank_em.py，POST）
│   │   │   ├── hk_profile/                  # 港股资料与最新指标（hk_profile_em.py，F10）
│   │   │   ├── hk_comparison/               # 港股同行比较（hk_comparison_em.py，F10）
│   │   │   ├── hk_financial_indicator/      # 港股历史主要指标（hk_financial_indicator_em.py，F10）
│   │   │   ├── hk_financial_report/         # 港股三表（hk_financial_report_em.py，F10）
│   │   │   └── hk_famous_spot/              # 知名港股行情（hk_famous_spot_em.py，push2）
│   │   ├── us_market/                       # 美股市场
│   │   │   ├── us_stock_spot/               # 美股全市场行情（us_stock_spot_em.py）
│   │   │   ├── us_famous_spot/              # 知名美股六类（us_famous_spot_em.py）
│   │   │   ├── us_pink_spot/                # 美股粉单市场（us_pink_spot_em.py）
│   │   │   ├── us_stock_kline/              # 美股历史 K 线（us_stock_kline_em.py）
│   │   │   ├── us_stock_min/                # 美股最近窗口分钟（us_stock_min_em.py）
│   │   │   ├── us_financial_indicator/      # 美股历史主要指标（us_financial_indicator_em.py，F10）
│   │   │   ├── us_financial_report/         # 美股三表（us_financial_report_em.py，F10）
│   │   │   └── us_datacenter.py             # 美股 F10 请求与分页取数公共部分
│   │   ├── fund_market/                     # 基金市场
│   │   │   ├── fund_list/                   # 场内基金列表（fund_list_em.py）
│   │   │   └── fund_holdings/               # 机构投资者持仓（fund_holdings_em.py）
│   │   ├── bond_market/.gitkeep             # 债券市场（占位）
│   │   ├── global_indices/.gitkeep          # 全球指数（占位）
│   │   ├── forex_market/.gitkeep            # 外汇市场（占位）
│   │   ├── gold_market/.gitkeep             # 黄金市场（占位）
│   │   ├── option_market/.gitkeep           # 期权市场（占位）
│   │   ├── futures_market/.gitkeep          # 期货市场（占位）
│   │   ├── special_quotes/.gitkeep          # 特色行情（占位）
│   │   ├── stock_connect/                   # 沪深港通
│   │   │   ├── stock_connect_em.py          # 统一查询（stock_connect_em.py）
│   │   │   ├── stock_hsgt_fund_min/         # 北向/南向资金分时（stock_hsgt_fund_min_em.py）
│   │   │   └── stock_hsgt_sh_hk_spot/       # 港股通（沪>港）行情（stock_hsgt_sh_hk_spot_em.py）
│   │   ├── fund_flow_rankings.py            # 资金流排行公共请求构造与响应映射（跨分组共用）
│   │   ├── config.py                        # 域名 / 请求头 / 字段集 / 周期与复权映射
│   │   ├── request.py                       # ClistRequest / KlineRequest / TrendsRequest / FundFlowRequest / LimitPoolRequest / StockGetRequest / StockChangesRequest / BoardChangesRequest / DatacenterRequest / NoticeRequest
│   │   ├── datacenter.py                    # 数据中心报表公共部分：列映射 / 单位换算 / 过滤条件 / 单页解析
│   │   ├── mapping.py                       # JSONP 解析 + f* -> 领域模型
│   │   ├── network.py                       # 东财网络故障判据（注入通用传输层）
│   │   ├── source.py                        # 取数来源
│   │   └── __init__.py
│   ├── application/                         # 组合根
│   │   ├── registry.py                      # 唯一的渠道入口登记
│   │   ├── market_data.py                   # board_constituent_em/industry_list/board_kline/market/index_list/hk_stock_list/fund_list/limit_pool/stock_info/bid_ask/stock_changes/board_changes/billboard_*（10 个龙虎榜接口）/block_trade_*（6 个大宗交易接口）/earnings_*（4 个业绩接口）/三大报表/kline/trends/fund_flow + _df 版
│   │   ├── reports.py                       # 数据中心报表翻页（并发取页、条数校验、取最近一天）
│   │   ├── fund_flows.py                    # 五项资金流入口与排行自动翻页
│   │   ├── research.py                      # 研报自动翻页与跨页一致性校验
│   │   ├── pagination.py                    # 分页任务内共享的重试终止信号
│   │   ├── dataset_fields.py                # 数据中心统一查询的 dataset 字段元数据
│   │   ├── dataframe.py                     # 领域模型 -> DataFrame（中文列名）
│   │   ├── catalog.py                       # 接口检索：search/interface_info/list_categories
│   │   ├── resolve.py                       # 中文名 -> 代码解析（东财搜索接口）
│   │   ├── convenience.py                   # 面向自然语言的高层便捷接口
│   │   ├── ledger.py                        # 代理观测账本落盘（JSONL）
│   │   ├── hints.py                         # 出口被封且代理用不上时的配置指引（库异常与命令行共用）
│   │   └── __init__.py
│   ├── cli.py                               # 命令行入口
│   ├── __main__.py                          # python -m em
│   ├── py.typed                             # PEP 561 类型标记
│   ├── env.example                          # 随包分发的 .env 模板（emshare --init-env 写出）
│   └── __init__.py                          # 公共面：*_em / df_*_em / search / interface_info
├── tests/                                   # 测试
│   ├── unit/                                # 单元测试（不触网，固定报文）
│   │   ├── test_kline.py                    # K 线映射 / 周期规范化 / 分钟级 klt
│   │   ├── test_kline_dataframe.py          # K 线 DataFrame 列名
│   │   ├── test_trends.py / test_trend_dataframe.py
│   │   ├── test_fund_flow.py / test_fund_flow_dataframe.py
│   │   ├── test_board_fund_flow.py / test_board_fund_flow_dataframe.py
│   │   ├── test_board_kline.py / test_board_kline_dataframe.py
│   │   ├── test_index_list.py / test_index_list_dataframe.py
│   │   ├── test_hk_stock_list.py / test_hk_stock_list_dataframe.py
│   │   ├── test_fund_list.py / test_fund_list_dataframe.py
│   │   ├── test_stock_limit_pool.py / test_stock_limit_pool_dataframe.py
│   │   ├── test_stock_info_bid_ask.py / test_stock_info_bid_ask_dataframe.py
│   │   ├── test_stock_changes.py / test_board_changes.py / test_changes_dataframe.py
│   │   ├── test_datacenter.py               # 数据中心底座：协议校验 / 单页解析 / 查询条件 / 翻页器
│   │   ├── test_billboard_detail.py
│   │   ├── test_billboard_reports.py        # 龙虎榜其余 9 张报表：映射 / 请求 / 端到端取数 / DataFrame
│   │   ├── test_block_trade.py              # 大宗交易 6 张报表：映射 / 请求 / 端到端取数 / DataFrame
│   │   ├── test_financials.py               # 业绩与财报 7 张报表：映射 / 请求 / 端到端取数 / DataFrame
│   │   ├── test_board_industry_list.py / test_board_industry_list_dataframe.py
│   │   ├── test_dataframe.py                # QuotePage DataFrame
│   │   ├── test_mapping.py                  # 报文映射
│   │   ├── test_catalog.py                  # 接口检索
│   │   ├── test_cli.py                      # CLI 渲染 + IP 封禁提示 + --init-env
│   │   ├── test_hints.py                    # 出口失败提示：何时给、内容、库异常是否携带
│   │   ├── test_proxy_pool.py / test_proxy_router.py
│   │   ├── test_transport.py / test_resilience.py
│   │   ├── test_settings.py / test_env.py
│   │   └── __init__.py
│   ├── guards/                              # 架构 / 文档守卫
│   │   ├── test_layering.py                 # 分层依赖方向守卫
│   │   ├── test_docs_sync.py                # 文档与源码同步守卫
│   │   ├── test_env_example.py              # .env 模板（src/em/env.example）完整性守卫
│   │   └── __init__.py
│   ├── fixtures/eastmoney/                  # 固定报文（kline/trends/fund_flow/board_fund_flow/board_kline/clist_board/clist_board_industry/clist_index/clist_hk_stock/clist_fund/push2ex_limit_pool/stock_get/push2ex_changes/datacenter_billboard/datacenter_billboard_reports/datacenter_block_trade/datacenter_financials）
│   ├── conftest.py
│   └── __init__.py
├── docs/interfaces/eastmoney/               # 接口文档（按渠道分组，详见该目录 directory_tree.md）
├── em_fetch.py                              # 抓取入口脚本（CLI 薄封装）
├── pyproject.toml                           # 项目配置（ruff / pytest / mypy）
├── uv.lock                                  # 依赖锁
├── README.md                                # 面向使用者的简短说明：GitHub 首页与 PyPI 项目页共用
└── .env                                     # 环境变量（不入库，含代理 API 凭证；模板在 src/em/env.example）
```

> - `bond_market/`、`global_indices/`、`forex_market/`、`gold_market/`、`option_market/`、`futures_market/`、`special_quotes/` 仍为空占位；其余已登记目录均有对应实现与接口文档。
> - `.env`、`uv.lock`、`123.txt` 不纳入接口文档视野，仅在此标注存在。
