# eastmoney 渠道目录结构

代码（`src/em/channels/eastmoney/`）与文档（`docs/interfaces/eastmoney/`）按市场分组一一对应：

```
src/em/channels/eastmoney/                 docs/interfaces/eastmoney/
├── ashare_boards/              # 沪深京板块    ├── ashare_boards/
│   ├── board_constituent/      # 板块成分股    │   ├── board_constituent_em.md
│   ├── board_constituent_full/ # 成分股完整行情│   ├── board_constituent_full_em.md
│   ├── board_fund_flow/        # 板块资金流    │   ├── board_fund_flow_em.md
│   ├── board_kline/            # 板块K线       │   ├── board_kline_em.md
│   ├── board_list_full/        # 板块列表完整列│   ├── board_list_full_em.md
│   ├── board_spot/             # 单板块实时    │   ├── board_spot_em.md
│   ├── board_industry_list/    # 板块列表      │   ├── board_industry_list_em.md
│   ├── board_fund_flow_rank/   # 板块资金流排行│   ├── board_fund_flow_rank_em.md
│   ├── board_fund_flow_component/ # 板块成分股资金流 │   ├── board_fund_flow_component_em.md
│   └── board_changes/          # 板块异动      │   └── board_changes_em.md
├── ashare_stocks/              # 沪深京个股    ├── ashare_stocks/
│   ├── stock_list/             # 个股列表      │   ├── stock_list_em.md
│   ├── stock_list_full/        # 全字段实时列表│   ├── stock_list_full_em.md
│   │                           # (全量翻页在   │   └── stock_list_all_em.md
│   │                           #  应用层)      │
│   ├── stock_fund_flow/        # 个股资金流族   │   ├── stock_fund_flow_em.md
│   │                           # (历史/排行/主力)│   ├── stock_fund_flow_individual_rank_em.md
│   │                           #               │   └── stock_fund_flow_main_em.md
│   ├── stock_kline/            # K线(个股+指数)│   ├── stock_kline_em.md
│   ├── stock_trends/           # 分时(个股+指数)│   ├── stock_trends_em.md
│   ├── stock_limit_pool/       # 涨跌停股池    │   ├── stock_limit_pool_em.md
│   ├── stock_info/             # 个股信息      │   ├── stock_info_em.md
│   ├── stock_valuation/        # 个股历史估值  │   ├── stock_valuation_em.md
│   ├── stock_bid_ask/          # 五档盘口      │   ├── stock_bid_ask_em.md
│   ├── stock_changes/          # 盘口异动      │   ├── stock_changes_em.md
│   ├── stock_comment/          # 千股千评      │   ├── stock_comment_em.md
│   ├── stock_hot_rank/         # 个股人气榜    │   ├── stock_hot_rank_em.md
│   ├── stock_news/             # 资讯          │   ├── stock_news_em.md
│   ├── stock_analyst/          # 分析师        │   ├── stock_analyst_em.md
│   ├── stock_cyq/              # 筹码分布      │   ├── stock_cyq_em.md
│   ├── stock_intraday/         # 当日逐笔      │   ├── stock_intraday_em.md
│   ├── stock_zh_a_hist_pre_min/ # 含盘前分钟分时│   ├── stock_zh_a_hist_pre_min_em.md
│   ├── stock_ab_comparison/    # AB 股比价      │   ├── stock_ab_comparison_em.md
│   ├── stock_ah_spot/          # AH 股比价      │   ├── stock_ah_spot_em.md
│   ├── stock_b_spot/           # B 股行情       │   ├── stock_b_spot_em.md
│   └── stock_a_stop/           # 两网及退市行情 │   └── stock_a_stop_em.md
├── ashare_corporate_actions/   # 公司行动      ├── ashare_corporate_actions/
│   ├── stock_dividend/         # 分红送配      │   ├── stock_dividend_em.md
│   ├── stock_repurchase/       # 股票回购      │   ├── stock_repurchase_em.md
│   ├── stock_restricted_release/ # 限售解禁    │   ├── stock_restricted_release_em.md
│   └── stock_suspension/       # 停复牌        │   └── stock_suspension_em.md
├── ashare_issuance/            # 发行与 IPO    ├── ashare_issuance/
│   └── stock_issuance/         # 统一查询      │   └── stock_issuance_em.md
├── ashare_company_events/      # 公司事件      ├── ashare_company_events/
│   └── stock_company_event/    # 统一查询      │   └── stock_company_event_em.md
├── ashare_company_analysis/    # 公司分析      ├── ashare_company_analysis/
│   ├── stock_goodwill/         # 商誉          │   ├── stock_goodwill_em.md
│   └── stock_peer_comparison/  # 同行比较      │   └── stock_peer_comparison_em.md
├── ashare_market/              # 市场账户      ├── ashare_market/
│   └── stock_account/          # 账户统计      │   └── stock_account_em.md
├── ashare_billboard/           # 龙虎榜        ├── ashare_billboard/
│   ├── billboard_detail/       # 龙虎榜详情    │   ├── billboard_detail_em.md
│   ├── billboard_stock_stats/  # 个股上榜统计  │   ├── billboard_stock_stats_em.md
│   ├── billboard_institution/  # 机构每日统计  │   ├── billboard_institution_em.md
│   ├── billboard_institution_stats/# 机构席位追踪  │   ├── billboard_institution_stats_em.md
│   ├── billboard_branch_active/# 活跃营业部    │   ├── billboard_branch_active_em.md
│   ├── billboard_branch_rank/  # 营业部排行    │   ├── billboard_branch_rank_em.md
│   ├── billboard_branch_stats/ # 营业部统计    │   ├── billboard_branch_stats_em.md
│   ├── billboard_branch_trades/# 营业部详情    │   ├── billboard_branch_trades_em.md
│   ├── billboard_stock_dates/  # 个股上榜日期  │   ├── billboard_stock_dates_em.md
│   └── billboard_stock/        # 个股龙虎榜    │   └── billboard_stock_em.md
├── ashare_block_trade/         # 大宗交易      ├── ashare_block_trade/
│   ├── block_trade_market_daily/# 市场统计      │   ├── block_trade_market_daily_em.md
│   ├── block_trade_detail/     # 每日明细      │   ├── block_trade_detail_em.md
│   ├── block_trade_stock_daily/# 每日统计      │   ├── block_trade_stock_daily_em.md
│   ├── block_trade_stock_stats/# 活跃A股统计   │   ├── block_trade_stock_stats_em.md
│   ├── block_trade_branch_active/# 活跃营业部    │   ├── block_trade_branch_active_em.md
│   └── block_trade_branch_rank/# 营业部排行    │   └── block_trade_branch_rank_em.md
├── ashare_earnings/            # 业绩          ├── ashare_earnings/
│   ├── earnings_report/        # 业绩报告      │   ├── earnings_report_em.md
│   ├── earnings_express/       # 业绩快报      │   ├── earnings_express_em.md
│   ├── earnings_forecast/      # 业绩预告      │   ├── earnings_forecast_em.md
│   └── earnings_schedule/      # 预约披露      │   └── earnings_schedule_em.md
├── ashare_financial_statements/# 财务报表与指标 ├── ashare_financial_statements/
│   ├── stock_financial_indicator/ # 主要财务指标 │   ├── stock_financial_indicator_em.md
│   ├── balance_sheet/          # 资产负债表    │   ├── balance_sheet_em.md
│   ├── income_statement/       # 利润表        │   ├── income_statement_em.md
│   ├── cash_flow_statement/    # 现金流量表    │   ├── cash_flow_statement_em.md
│   ├── stock_balance_sheet/    # 完整资产负债表│   ├── stock_balance_sheet_em.md
│   ├── stock_income_statement/ # 完整利润表    │   ├── stock_income_statement_em.md
│   ├── stock_cash_flow_statement/ # 完整现金流量表 │   ├── stock_cash_flow_statement_em.md
│   ├── stock_share_structure/  # 股本结构      │   ├── stock_share_structure_em.md
│   └── stock_business_composition/ # 主营构成  │   └── stock_business_composition_em.md
├── ashare_research/            # 研报、盈利预测与机构调研 ├── ashare_research/
│   ├── stock_profit_forecast/  # 分析师盈利预测│   ├── stock_profit_forecast_em.md
│   ├── stock_research_report/  # 个股研报      │   ├── stock_research_report_em.md
│   └── institution_research/   # 机构调研      │   └── institution_research_em.md
├── ashare_shareholders/         # 股东数据      ├── ashare_shareholders/
│   ├── shareholder_data/        # 统一查询      │   ├── shareholder_data_em.md
│   ├── shareholder_behavior/    # 股东行为      │   ├── shareholder_behavior_em.md
│   └── shareholder_top10/       # 十大股东      │   └── shareholder_top10_em.md
├── ashare_pledge/               # 股权质押      ├── ashare_pledge/
│   └── pledge_data/             # 统一查询      │   └── pledge_data_em.md
├── ashare_notices/              # A 股公告      ├── ashare_notices/
│   └── stock_notice/            # 统一查询      │   └── stock_notices_em.md
├── ashare_indices/              # 沪深京指数    ├── ashare_indices/
│   ├── index_list/             # 指数列表      │   ├── index_list_em.md
│   └── index_fund_flow/        # 大盘指数资金流│   └── index_fund_flow_em.md
├── hk_market/                  # 港股市场      ├── hk_market/
│   ├── hk_stock_list/          # 港股列表      │   ├── hk_stock_list_em.md
│   ├── hk_stock_list_full/     # 港股全字段列表│   ├── hk_stock_list_full_em.md
│   ├── hk_hot_rank/            # 港股人气榜    │   ├── hk_hot_rank_em.md
│   ├── hk_profile/             # 港股资料      │   ├── hk_profile_em.md
│   ├── hk_comparison/          # 港股同行比较  │   ├── hk_comparison_em.md
│   ├── hk_financial_indicator/ # 港股历史指标  │   ├── hk_financial_indicator_em.md
│   ├── hk_financial_report/    # 港股三表      │   ├── hk_financial_report_em.md
│   └── hk_famous_spot/         # 知名港股      │   └── hk_famous_spot_em.md
├── us_market/                  # 美股市场      ├── us_market/
│   ├── us_stock_spot/          # 美股全市场    │   ├── us_stock_spot_em.md
│   ├── us_famous_spot/         # 知名美股六类  │   ├── us_famous_spot_em.md
│   ├── us_pink_spot/           # 美股粉单市场  │   ├── us_pink_spot_em.md
│   ├── us_stock_kline/         # 美股历史 K 线  │   ├── us_stock_kline_em.md
│   ├── us_stock_min/           # 美股分钟      │   ├── us_stock_min_em.md
│   ├── us_financial_indicator/ # 美股历史指标  │   ├── us_financial_indicator_em.md
│   └── us_financial_report/    # 美股三表      │   └── us_financial_report_em.md
├── fund_market/                # 基金市场      ├── fund_market/
│   ├── fund_list/              # 场内基金列表  │   ├── fund_list_em.md
│   └── fund_holdings/          # 机构投资者持仓│   └── fund_holdings_em.md
├── bond_market/.gitkeep        # 债券市场      ├── bond_market/.gitkeep
├── global_indices/.gitkeep     # 全球指数      ├── global_indices/.gitkeep
├── forex_market/.gitkeep       # 外汇市场      ├── forex_market/.gitkeep
├── gold_market/.gitkeep        # 黄金市场      ├── gold_market/.gitkeep
├── option_market/.gitkeep      # 期权市场      ├── option_market/.gitkeep
├── futures_market/.gitkeep     # 期货市场      ├── futures_market/.gitkeep
├── special_quotes/.gitkeep     # 特色行情      ├── special_quotes/.gitkeep
├── stock_connect/              # 沪深港通      ├── stock_connect/
│   ├── stock_connect_em.py     # 统一查询      │   ├── stock_connect_em.md
│   ├── stock_hsgt_fund_min/    # 资金分时      │   ├── stock_hsgt_fund_min_em.md
│   └── stock_hsgt_sh_hk_spot/  # 港股通行情    │   └── stock_hsgt_sh_hk_spot_em.md
├── fund_flow_rankings.py       # 资金流排行公共请求构造与响应映射（跨分组共用）
├── config.py                   # 渠道配置      ├── overview.md          # 接口预览
├── request.py                  # 请求句柄      ├── directory_tree.md   # 目录结构(本页)
├── datacenter.py               # 数据中心报表公共部分（列映射 / 换算 / 过滤条件）
├── mapping.py                  # 报文映射      └── eastmoney.md         # 渠道总览
├── network.py                  # 东财网络故障判据（注入通用传输层）
├── source.py                   # 取数来源
└── __init__.py
```

> `bond_market/`、`global_indices/`、`forex_market/`、`gold_market/`、`option_market/`、`futures_market/`、`special_quotes/` 仍为空占位；其余已登记目录均有对应实现与接口文档。
