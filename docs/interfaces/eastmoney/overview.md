# eastmoney 渠道接口预览

> 目录结构：[directory_tree.md](./directory_tree.md)

当前已注册 **102 个取数入口及其 102 个 DataFrame 包装**。股东、质押、沪深港通、分红和限售股解禁的统一入口通过 `dataset` 选择数据集；以下列出本包当前提供的入口。

## 接口一览表

### `沪深京 A 股全市场快照（全量翻页）`
接口：`stock_list_all_em`, `df_stock_list_all_em`->（DataFrame版）
描述：沪深京 A 股全市场快照（补漏后返回完整并集，按代码升序）

- 详情：[stock_list_all_em.md](./ashare_stocks/stock_list_all_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_list/stock_list_em.py`


### `沪深京 A 股全市场列表`
接口：`stock_list_em`, `df_stock_list_em`->（DataFrame版）
描述：沪深京 A 股全市场列表（游客接口，不含资金流，可按沪/深/北/科创/创业/新股/ST 筛选）

- 详情：[stock_list_em.md](./ashare_stocks/stock_list_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_list/stock_list_em.py`


### `A 股全字段实时列表`
接口：`stock_list_full_em`, `df_stock_list_full_em`->（DataFrame版）
描述：A 股实时列表完整上游列（序号、估值、市值、涨速与多周期涨跌幅，支持市场范围筛选）

- 详情：[stock_list_full_em.md](./ashare_stocks/stock_list_full_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_list_full/stock_list_full_em.py`


### `板块（行业 / 概念 / 地域）历史 K 线`
接口：`board_kline_em`, `df_board_kline_em`->（DataFrame版）
描述：板块历史 K 线（行业/概念/地域，日/周/月/分钟，板块指数点位）

- 详情：[board_kline_em.md](./ashare_boards/board_kline_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_kline/board_kline_em.py`


### `历史 K 线`
接口：`stock_kline_em`, `df_stock_kline_em`->（DataFrame版）
描述：个股/指数/基金/港股历史 K 线（日/周/月，前/后/不复权）

- 详情：[stock_kline_em.md](./ashare_stocks/stock_kline_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_kline/stock_kline_em.py`


### `当日逐笔成交`
接口：`stock_intraday_em`, `df_stock_intraday_em`->（DataFrame版）
描述：当日逐笔成交快照（details，一次返回采集时点前的当日全部逐笔）

- 详情：[stock_intraday_em.md](./ashare_stocks/stock_intraday_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_intraday/stock_intraday_em.py`


### `分时行情（个股 / 指数 / 港股 / 板块）`
接口：`stock_trends_em`, `df_stock_trends_em`->（DataFrame版）
描述：个股/指数/港股/板块分时行情（trends2，ndays 日分时）

- 详情：[stock_trends_em.md](./ashare_stocks/stock_trends_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_trends/stock_trends_em.py`


### `含盘前分钟的当日分时`
接口：`stock_zh_a_hist_pre_min_em`, `df_stock_zh_a_hist_pre_min_em`->（DataFrame版）
描述：含 09:15 起盘前集合竞价分钟的当日分时行情（trends2，iscr=1）

- 详情：[stock_zh_a_hist_pre_min_em.md](./ashare_stocks/stock_zh_a_hist_pre_min_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_zh_a_hist_pre_min/stock_zh_a_hist_pre_min_em.py`


### `板块成分股资金流`
接口：`board_fund_flow_component_em`, `df_board_fund_flow_component_em`->（DataFrame版）
描述：指定板块的成分股资金流排行；symbol 可传板块代码或精确名称

- 详情：[board_fund_flow_component_em.md](./ashare_boards/board_fund_flow_component_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_fund_flow_component/board_fund_flow_component_em.py`


### `板块（行业 / 概念 / 地域）历史资金流`
接口：`board_fund_flow_em`, `df_board_fund_flow_em`->（DataFrame版）
描述：板块历史资金流（行业/概念/地域，日线，主力/超大单/大单/中单/小单净流入，不含收盘价/涨跌幅）

- 详情：[board_fund_flow_em.md](./ashare_boards/board_fund_flow_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_fund_flow/board_fund_flow_em.py`


### `板块资金流排行`
接口：`board_fund_flow_rank_em`, `df_board_fund_flow_rank_em`->（DataFrame版）
描述：行业、概念、地域板块资金流排行；支持今日、5日和10日

- 详情：[board_fund_flow_rank_em.md](./ashare_boards/board_fund_flow_rank_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_fund_flow_rank/board_fund_flow_rank_em.py`


### `大盘历史资金流`
接口：`index_fund_flow_em`, `df_index_fund_flow_em`->（DataFrame版）
描述：上证与深证大盘历史资金流日线，返回双指数行情和主力/各单资金流

- 详情：[index_fund_flow_em.md](./ashare_indices/index_fund_flow_em.md)
- 源码：`src/em/channels/eastmoney/ashare_indices/index_fund_flow/index_fund_flow_em.py`


### `个股历史资金流`
接口：`stock_fund_flow_em`, `df_stock_fund_flow_em`->（DataFrame版）
描述：个股历史资金流（日线，主力/超大单/大单/中单/小单净流入）

- 详情：[stock_fund_flow_em.md](./ashare_stocks/stock_fund_flow_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py`


### `个股资金流排行`
接口：`stock_fund_flow_individual_rank_em`, `df_stock_fund_flow_individual_rank_em`->（DataFrame版）
描述：个股资金流排行；含沪深 A/B 股，支持今日、3日、5日、10日

- 详情：[stock_fund_flow_individual_rank_em.md](./ashare_stocks/stock_fund_flow_individual_rank_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py`


### `主力净流入排名`
接口：`stock_fund_flow_main_em`, `df_stock_fund_flow_main_em`->（DataFrame版）
描述：主力净流入排名；返回今日、5日、10日主力净占比排名

- 详情：[stock_fund_flow_main_em.md](./ashare_stocks/stock_fund_flow_main_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py`


### `板块成分股资金流`
接口：`board_constituent_em`, `df_board_constituent_em`->（DataFrame版）
描述：板块成分股（含主力净流入，可按当日/5日/10日资金流排序）

- 详情：[board_constituent_em.md](./ashare_boards/board_constituent_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_constituent/board_constituent_em.py`


### `板块成分股完整行情`
接口：`board_constituent_full_em`, `df_board_constituent_full_em`->（DataFrame版）
描述：板块成分股完整行情（含成交量、振幅、开高低收、市盈率、市净率与主力净流入）

- 详情：[board_constituent_full_em.md](./ashare_boards/board_constituent_full_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_constituent_full/board_constituent_full_em.py`


### `板块列表（行业 / 概念 / 地域）`
接口：`board_industry_list_em`, `df_board_industry_list_em`->（DataFrame版）
描述：板块列表（行业/概念/地域，行业支持一/二/三级，含上涨下跌家数与领涨领跌股）

- 详情：[board_industry_list_em.md](./ashare_boards/board_industry_list_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_industry_list/board_industry_list_em.py`


### `板块列表完整上游列`
接口：`board_list_full_em`, `df_board_list_full_em`->（DataFrame版）
描述：板块列表完整上游列（排名、总市值、换手率、涨跌家数与领涨股）

- 详情：[board_list_full_em.md](./ashare_boards/board_list_full_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_list_full/board_list_full_em.py`


### `单板块实时指标`
接口：`board_spot_em`, `df_board_spot_em`->（DataFrame版）
描述：单板块完整实时指标（开高低、成交量额、涨跌幅、振幅、换手率与涨跌额）

- 详情：[board_spot_em.md](./ashare_boards/board_spot_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_spot/board_spot_em.py`


### `涨跌停股池`
接口：`stock_limit_pool_em`, `df_stock_limit_pool_em`->（DataFrame版）
描述：涨跌停股池（涨停/昨日涨停/强势/次新/炸板/跌停，按交易日取整池，含封板资金与连板数）

- 详情：[stock_limit_pool_em.md](./ashare_stocks/stock_limit_pool_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_limit_pool/stock_limit_pool_em.py`


### `板块异动`
接口：`board_changes_em`, `df_board_changes_em`->（DataFrame版）
描述：板块异动（当日有异动的板块：异动总次数、异动最频繁个股、各类异动次数、主力净流入）

- 详情：[board_changes_em.md](./ashare_boards/board_changes_em.md)
- 源码：`src/em/channels/eastmoney/ashare_boards/board_changes/board_changes_em.py`


### `盘口异动`
接口：`stock_changes_em`, `df_stock_changes_em`->（DataFrame版）
描述：盘口异动（大笔买入/大笔卖出、火箭发射、高台跳水等 22 种，最近交易日按类型取全量）

- 详情：[stock_changes_em.md](./ashare_stocks/stock_changes_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_changes/stock_changes_em.py`


### `每日活跃营业部`
接口：`billboard_branch_active_em`, `df_billboard_branch_active_em`->（DataFrame版）
描述：每日活跃营业部（按上榜日期区间取各营业部的买卖个股数、买卖合计与当日交易的上榜股票）

- 详情：[billboard_branch_active_em.md](./ashare_billboard/billboard_branch_active_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_branch_active/billboard_branch_active_em.py`


### `营业部排行`
接口：`billboard_branch_rank_em`, `df_billboard_branch_rank_em`->（DataFrame版）
描述：营业部排行（统计周期内各营业部买入上榜后 1 / 2 / 3 / 5 / 10 天的买入次数、平均涨幅与上涨概率）

- 详情：[billboard_branch_rank_em.md](./ashare_billboard/billboard_branch_rank_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_branch_rank/billboard_branch_rank_em.py`


### `营业部统计`
接口：`billboard_branch_stats_em`, `df_billboard_branch_stats_em`->（DataFrame版）
描述：营业部统计（统计周期内各营业部的上榜次数与买卖次数、金额合计）

- 详情：[billboard_branch_stats_em.md](./ashare_billboard/billboard_branch_stats_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_branch_stats/billboard_branch_stats_em.py`


### `营业部详情`
接口：`billboard_branch_trades_em`, `df_billboard_branch_trades_em`->（DataFrame版）
描述：营业部详情（一家营业部的上榜买卖记录：股票、买卖金额、之后 1 ~ 30 日涨跌幅）

- 详情：[billboard_branch_trades_em.md](./ashare_billboard/billboard_branch_trades_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_branch_trades/billboard_branch_trades_em.py`


### `龙虎榜详情`
接口：`billboard_detail_em`, `df_billboard_detail_em`->（DataFrame版）
描述：龙虎榜详情（按上榜日期区间取全部上榜记录：上榜原因、净买额、成交占比、上榜后涨跌幅）

- 详情：[billboard_detail_em.md](./ashare_billboard/billboard_detail_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_detail/billboard_detail_em.py`


### `机构买卖每日统计`
接口：`billboard_institution_em`, `df_billboard_institution_em`->（DataFrame版）
描述：机构买卖每日统计（按上榜日期区间取有机构席位参与的上榜记录：买卖机构数、机构净买额、上榜后涨跌幅）

- 详情：[billboard_institution_em.md](./ashare_billboard/billboard_institution_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_institution/billboard_institution_em.py`


### `机构席位追踪`
接口：`billboard_institution_stats_em`, `df_billboard_institution_stats_em`->（DataFrame版）
描述：机构席位追踪（统计周期内各股上榜时机构席位的买卖次数与金额合计）

- 详情：[billboard_institution_stats_em.md](./ashare_billboard/billboard_institution_stats_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_institution_stats/billboard_institution_stats_em.py`


### `个股上榜日期`
接口：`billboard_stock_dates_em`, `df_billboard_stock_dates_em`->（DataFrame版）
描述：个股上榜日期（一只股票历次上榜的日期，倒序）

- 详情：[billboard_stock_dates_em.md](./ashare_billboard/billboard_stock_dates_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_stock_dates/billboard_stock_dates_em.py`


### `个股龙虎榜详情`
接口：`billboard_stock_em`, `df_billboard_stock_em`->（DataFrame版）
描述：个股龙虎榜详情（一只股票某个上榜日买入或卖出金额最大的前 5 家营业部席位）

- 详情：[billboard_stock_em.md](./ashare_billboard/billboard_stock_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_stock/billboard_stock_em.py`


### `个股上榜统计`
接口：`billboard_stock_stats_em`, `df_billboard_stock_stats_em`->（DataFrame版）
描述：个股上榜统计（统计周期内各股的上榜次数与龙虎榜、机构买卖合计）

- 详情：[billboard_stock_stats_em.md](./ashare_billboard/billboard_stock_stats_em.md)
- 源码：`src/em/channels/eastmoney/ashare_billboard/billboard_stock_stats/billboard_stock_stats_em.py`


### `大宗交易活跃营业部统计`
接口：`block_trade_branch_active_em`, `df_block_trade_branch_active_em`->（DataFrame版）
描述：大宗交易活跃营业部统计（最近 N 个交易日各营业部的买卖笔数、买卖金额、净买入额与买入的股票）

- 详情：[block_trade_branch_active_em.md](./ashare_block_trade/block_trade_branch_active_em.md)
- 源码：`src/em/channels/eastmoney/ashare_block_trade/block_trade_branch_active/block_trade_branch_active_em.py`


### `大宗交易营业部排行`
接口：`block_trade_branch_rank_em`, `df_block_trade_branch_rank_em`->（DataFrame版）
描述：大宗交易营业部排行（最近 N 个交易日各营业部买入后 1 / 5 / 10 / 20 天的买入次数、平均涨幅与上涨概率）

- 详情：[block_trade_branch_rank_em.md](./ashare_block_trade/block_trade_branch_rank_em.md)
- 源码：`src/em/channels/eastmoney/ashare_block_trade/block_trade_branch_rank/block_trade_branch_rank_em.py`


### `大宗交易每日明细`
接口：`block_trade_detail_em`, `df_block_trade_detail_em`->（DataFrame版）
描述：大宗交易明细（按证券类型、股票代码和交易日期区间查询；代码留空可查市场每日明细）

- 详情：[block_trade_detail_em.md](./ashare_block_trade/block_trade_detail_em.md)
- 源码：`src/em/channels/eastmoney/ashare_block_trade/block_trade_detail/block_trade_detail_em.py`


### `大宗交易市场统计`
接口：`block_trade_market_daily_em`, `df_block_trade_market_daily_em`->（DataFrame版）
描述：大宗交易市场统计（一个交易日一行：沪深京 A 股大宗交易的成交总额、溢价与折价成交额及占比、上证指数）

- 详情：[block_trade_market_daily_em.md](./ashare_block_trade/block_trade_market_daily_em.md)
- 源码：`src/em/channels/eastmoney/ashare_block_trade/block_trade_market_daily/block_trade_market_daily_em.py`


### `大宗交易每日统计`
接口：`block_trade_stock_daily_em`, `df_block_trade_stock_daily_em`->（DataFrame版）
描述：大宗交易每日统计（按交易日期区间取各 A 股当天的大宗交易汇总：成交笔数、成交总量、成交总额、成交均价、折溢率）

- 详情：[block_trade_stock_daily_em.md](./ashare_block_trade/block_trade_stock_daily_em.md)
- 源码：`src/em/channels/eastmoney/ashare_block_trade/block_trade_stock_daily/block_trade_stock_daily_em.py`


### `大宗交易活跃 A 股统计`
接口：`block_trade_stock_stats_em`, `df_block_trade_stock_stats_em`->（DataFrame版）
描述：大宗交易活跃 A 股统计（统计周期内各股的成交笔数、总成交额、折溢率与上榜日后平均涨跌幅）

- 详情：[block_trade_stock_stats_em.md](./ashare_block_trade/block_trade_stock_stats_em.md)
- 源码：`src/em/channels/eastmoney/ashare_block_trade/block_trade_stock_stats/block_trade_stock_stats_em.py`


### `业绩快报`
接口：`earnings_express_em`, `df_earnings_express_em`->（DataFrame版）
描述：业绩快报（按报告期取发布了快报的公司的营业收入、净利润及去年同期、同比环比、每股净资产）

- 详情：[earnings_express_em.md](./ashare_earnings/earnings_express_em.md)
- 源码：`src/em/channels/eastmoney/ashare_earnings/earnings_express/earnings_express_em.py`


### `业绩预告`
接口：`earnings_forecast_em`, `df_earnings_forecast_em`->（DataFrame版）
描述：业绩预告（按报告期取各公司的预测指标、预测数值上下限、业绩变动幅度、预告类型与变动原因）

- 详情：[earnings_forecast_em.md](./ashare_earnings/earnings_forecast_em.md)
- 源码：`src/em/channels/eastmoney/ashare_earnings/earnings_forecast/earnings_forecast_em.py`


### `业绩报告`
接口：`earnings_report_em`, `df_earnings_report_em`->（DataFrame版）
描述：业绩报告（按报告期取各公司的每股收益、营业总收入、净利润及同比环比、净资产收益率、销售毛利率）

- 详情：[earnings_report_em.md](./ashare_earnings/earnings_report_em.md)
- 源码：`src/em/channels/eastmoney/ashare_earnings/earnings_report/earnings_report_em.py`


### `预约披露时间`
接口：`earnings_schedule_em`, `df_earnings_schedule_em`->（DataFrame版）
描述：预约披露时间（按报告期取各公司定期报告的首次预约、历次变更与实际披露日期）

- 详情：[earnings_schedule_em.md](./ashare_earnings/earnings_schedule_em.md)
- 源码：`src/em/channels/eastmoney/ashare_earnings/earnings_schedule/earnings_schedule_em.py`


### `资产负债表`
接口：`balance_sheet_em`, `df_balance_sheet_em`->（DataFrame版）
描述：资产负债表（按报告期取各公司的货币资金、应收账款、存货、总资产、总负债、股东权益及同比、资产负债率）

- 详情：[balance_sheet_em.md](./ashare_financial_statements/balance_sheet_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/balance_sheet/balance_sheet_em.py`


### `现金流量表`
接口：`cash_flow_statement_em`, `df_cash_flow_statement_em`->（DataFrame版）
描述：现金流量表（按报告期取各公司的经营、投资、筹资活动现金流量净额及其净现金流占比、净现金流及同比）

- 详情：[cash_flow_statement_em.md](./ashare_financial_statements/cash_flow_statement_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/cash_flow_statement/cash_flow_statement_em.py`


### `利润表`
接口：`income_statement_em`, `df_income_statement_em`->（DataFrame版）
描述：利润表（按报告期取各公司的营业总收入、营业总支出及各项费用、营业利润、利润总额、净利润、扣非净利润及同比）

- 详情：[income_statement_em.md](./ashare_financial_statements/income_statement_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/income_statement/income_statement_em.py`


### `A 股完整资产负债表`
接口：`stock_balance_sheet_em`, `df_stock_balance_sheet_em`->（DataFrame版）
描述：单只 A 股 F10 完整资产负债表；report 全部报告期、yearly 仅年报；按 ORG_TYPE 选择 GBALANCE / BBALANCE / SBALANCE / IBALANCE，保留上游全部科目

- 详情：[stock_balance_sheet_em.md](./ashare_financial_statements/stock_balance_sheet_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_balance_sheet/stock_balance_sheet_em.py`


### `A 股主营构成`
接口：`stock_business_composition_em`, `df_stock_business_composition_em`->（DataFrame版）
描述：单只 A 股主营构成；按产品分类、产品、地区等口径返回收入、成本、利润、比例与毛利率

- 详情：[stock_business_composition_em.md](./ashare_financial_statements/stock_business_composition_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_business_composition/stock_business_composition_em.py`


### `A 股完整现金流量表`
接口：`stock_cash_flow_statement_em`, `df_stock_cash_flow_statement_em`->（DataFrame版）
描述：单只 A 股 F10 完整现金流量表；report / yearly 使用 GCASHFLOW 等数据中心报表，quarterly 使用旧版 xjllbAjaxNew 单季接口

- 详情：[stock_cash_flow_statement_em.md](./ashare_financial_statements/stock_cash_flow_statement_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_cash_flow_statement/stock_cash_flow_statement_em.py`


### `A 股主要财务指标`
接口：`stock_financial_indicator_em`, `df_stock_financial_indicator_em`->（DataFrame版）
描述：单只 A 股主要财务指标；report 为报告期累计口径，quarterly 为上游单季度口径，保留原值

- 详情：[stock_financial_indicator_em.md](./ashare_financial_statements/stock_financial_indicator_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_financial_indicator/stock_financial_indicator_em.py`


### `A 股完整利润表`
接口：`stock_income_statement_em`, `df_stock_income_statement_em`->（DataFrame版）
描述：单只 A 股 F10 完整利润表；report 全部报告期、yearly 仅年报、quarterly 单季度；对应 GINCOME / BINCOME / SINCOME / IINCOME 及其 QC 单季报表

- 详情：[stock_income_statement_em.md](./ashare_financial_statements/stock_income_statement_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_income_statement/stock_income_statement_em.py`


### `A 股股本结构`
接口：`stock_share_structure_em`, `df_stock_share_structure_em`->（DataFrame版）
描述：单只 A 股股本结构；RPT_F10_EH_EQUITY，保留变更日期、总股本、流通受限与已流通股份及变动原因

- 详情：[stock_share_structure_em.md](./ashare_financial_statements/stock_share_structure_em.md)
- 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_share_structure/stock_share_structure_em.py`


### `A 股分红送配查询`
接口：`stock_dividend_em`, `df_stock_dividend_em`->（DataFrame版）
描述：A 股分红送配市场预案与指定股票历史分红详情；由 dataset 选择口径

- 详情：[stock_dividend_em.md](./ashare_corporate_actions/stock_dividend_em.md)
- 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_dividend/stock_dividend_em.py`


### `A 股回购计划与实施情况`
接口：`stock_repurchase_em`, `df_stock_repurchase_em`->（DataFrame版）
描述：A 股回购计划、回购价格与实施进度

- 详情：[stock_repurchase_em.md](./ashare_corporate_actions/stock_repurchase_em.md)
- 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_repurchase/stock_repurchase_em.py`


### `A 股限售股解禁数据`
接口：`stock_restricted_release_em`, `df_stock_restricted_release_em`->（DataFrame版）
描述：限售股解禁市场日历、解禁明细、个股解禁批次和股东详情；由 dataset 选择报表

- 详情：[stock_restricted_release_em.md](./ashare_corporate_actions/stock_restricted_release_em.md)
- 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_restricted_release/stock_restricted_release_em.py`


### `A 股停复牌信息`
接口：`stock_suspension_em`, `df_stock_suspension_em`->（DataFrame版）
描述：A 股停牌时间、原因、期限与预计复牌日期；日期留空取北京时间今天

- 详情：[stock_suspension_em.md](./ashare_corporate_actions/stock_suspension_em.md)
- 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_suspension/stock_suspension_em.py`


### `A 股发行与 IPO 审核数据`
接口：`stock_issuance_em`, `df_stock_issuance_em`->（DataFrame版）
描述：A 股新股发行与打新收益率、首发申报、上会、IPO 辅导、注册审核、注册制达标企业、配股与增发

- 详情：[stock_issuance_em.md](./ashare_issuance/stock_issuance_em.md)
- 源码：`src/em/channels/eastmoney/ashare_issuance/stock_issuance/stock_issuance_em.py`


### `公司动态、重大合同与券商业绩月报`
接口：`stock_company_event_em`, `df_stock_company_event_em`->（DataFrame版）
描述：公司动态、重大合同与券商业绩月报；由 dataset 选择报表，日期留空时取最新可用日期或最近一年

- 详情：[stock_company_event_em.md](./ashare_company_events/stock_company_event_em.md)
- 源码：`src/em/channels/eastmoney/ashare_company_events/stock_company_event/stock_company_event_em.py`


### `A 股商誉专题`
接口：`stock_goodwill_em`, `df_stock_goodwill_em`->（DataFrame版）
描述：A 股商誉专题：个股商誉明细、行业商誉、市场概况与减值预期

- 详情：[stock_goodwill_em.md](./ashare_company_analysis/stock_goodwill_em.md)
- 源码：`src/em/channels/eastmoney/ashare_company_analysis/stock_goodwill/stock_goodwill_em.py`


### `A 股同行比较`
接口：`stock_peer_comparison_em`, `df_stock_peer_comparison_em`->（DataFrame版）
描述：A 股同行比较：杜邦分析、成长性、规模与估值四类比较，包含行业平均/中值行

- 详情：[stock_peer_comparison_em.md](./ashare_company_analysis/stock_peer_comparison_em.md)
- 源码：`src/em/channels/eastmoney/ashare_company_analysis/stock_peer_comparison/stock_peer_comparison_em.py`


### `股票账户与两融账户统计`
接口：`stock_account_em`, `df_stock_account_em`->（DataFrame版）
描述：全市场股票账户与两融账户历史统计；由 dataset 选择月度股票账户或日度两融账户

- 详情：[stock_account_em.md](./ashare_market/stock_account_em.md)
- 源码：`src/em/channels/eastmoney/ashare_market/stock_account/stock_account_em.py`


### `机构调研`
接口：`institution_research_em`, `df_institution_research_em`->（DataFrame版）
描述：机构调研明细或机构调研统计；调研明细按调研日期筛选，统计按公告日期筛选

- 详情：[institution_research_em.md](./ashare_research/institution_research_em.md)
- 源码：`src/em/channels/eastmoney/ashare_research/institution_research/institution_research_em.py`


### `东方财富分析师`
接口：`stock_analyst_em`, `df_stock_analyst_em`->（DataFrame版）
描述：东方财富分析师：年度排行、最新/历史跟踪成分股与历史指数；由 dataset、year 和 analyst_id 选择口径

- 详情：[stock_analyst_em.md](./ashare_stocks/stock_analyst_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_analyst/stock_analyst_em.py`


### `东方财富资讯`
接口：`stock_news_em`, `df_stock_news_em`->（DataFrame版）
描述：东方财富资讯：财经早餐、全球财经快讯与个股新闻搜索；由 dataset 和 keyword 选择来源

- 详情：[stock_news_em.md](./ashare_stocks/stock_news_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_news/stock_news_em.py`


### `分析师盈利预测`
接口：`stock_profit_forecast_em`, `df_stock_profit_forecast_em`->（DataFrame版）
描述：东方财富分析师盈利预测汇总；自动翻页返回全量当前年度 EPS 与评级统计

- 详情：[stock_profit_forecast_em.md](./ashare_research/stock_profit_forecast_em.md)
- 源码：`src/em/channels/eastmoney/ashare_research/stock_profit_forecast/stock_profit_forecast_em.py`


### `个股研报`
接口：`stock_research_report_em`, `df_stock_research_report_em`->（DataFrame版）
描述：指定 A 股的个股研报与滚动盈利预测；从 2000 年起自动翻页取全量

- 详情：[stock_research_report_em.md](./ashare_research/stock_research_report_em.md)
- 源码：`src/em/channels/eastmoney/ashare_research/stock_research_report/stock_research_report_em.py`


### `机构投资者与基金持仓`
接口：`fund_holdings_em`, `df_fund_holdings_em`->（DataFrame版）
描述：指定报告期的机构投资者持仓汇总或单只基金逐股票持仓明细；两类结果字段与请求来源不同

- 详情：[fund_holdings_em.md](./fund_market/fund_holdings_em.md)
- 源码：`src/em/channels/eastmoney/fund_market/fund_holdings/fund_holdings_em.py`


### `场内基金列表`
接口：`fund_list_em`, `df_fund_list_em`->（DataFrame版）
描述：场内基金列表（ETF/LOF，含 IOPV 实时估值、折价率与市值）

- 详情：[fund_list_em.md](./fund_market/fund_list_em.md)
- 源码：`src/em/channels/eastmoney/fund_market/fund_list/fund_list_em.py`


### `股东行为与董监高持股变动`
接口：`shareholder_behavior_em`, `df_shareholder_behavior_em`->（DataFrame版）
描述：股东大会、十大流通股东分析/变动/统计/协同、股东增减持、一致行动人与董监高持股行为；由 dataset 选择上游报表

- 详情：[shareholder_behavior_em.md](./ashare_shareholders/shareholder_behavior_em.md)
- 源码：`src/em/channels/eastmoney/ashare_shareholders/shareholder_behavior/shareholder_behavior_em.py`


### `股东数据统一查询`
接口：`shareholder_data_em`, `df_shareholder_data_em`->（DataFrame版）
描述：股东户数、十大股东/流通股东及股东变动、分析、统计、协同数据；由 dataset 选择报表，报告期留空取最新

- 详情：[shareholder_data_em.md](./ashare_shareholders/shareholder_data_em.md)
- 源码：`src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py`


### `F10 十大股东`
接口：`shareholder_top10_em`, `df_shareholder_top10_em`->（DataFrame版）
描述：F10 单股十大股东与十大流通股东；按 6 位 A 股代码与季末报告期查询

- 详情：[shareholder_top10_em.md](./ashare_shareholders/shareholder_top10_em.md)
- 源码：`src/em/channels/eastmoney/ashare_shareholders/shareholder_top10/shareholder_top10_em.py`


### `股权质押统一查询`
接口：`pledge_data_em`, `df_pledge_data_em`->（DataFrame版）
描述：股权质押市场概况、上市公司质押比例、明细、行业和机构分布；由 dataset 选择报表，日期留空取最近交易日

- 详情：[pledge_data_em.md](./ashare_pledge/pledge_data_em.md)
- 源码：`src/em/channels/eastmoney/ashare_pledge/pledge_data/pledge_data_em.py`


### `沪深港通统一查询`
接口：`stock_connect_em`, `df_stock_connect_em`->（DataFrame版）
描述：沪深港通历史资金流、每日个股持股、机构统计与个股持股明细；由 dataset 和 market 选择口径

- 详情：[stock_connect_em.md](./stock_connect/stock_connect_em.md)
- 源码：`src/em/channels/eastmoney/stock_connect/stock_connect_em.py`


### `沪深港通资金分时`
接口：`stock_hsgt_fund_min_em`, `df_stock_hsgt_fund_min_em`->（DataFrame版）
描述：北向/南向资金当日分时净流入（金额单位元；北向上游当前全为 0）

- 详情：[stock_hsgt_fund_min_em.md](./stock_connect/stock_hsgt_fund_min_em.md)
- 源码：`src/em/channels/eastmoney/stock_connect/stock_hsgt_fund_min/stock_hsgt_fund_min_em.py`


### `港股通标的行情`
接口：`stock_hsgt_sh_hk_spot_em`, `df_stock_hsgt_sh_hk_spot_em`->（DataFrame版）
描述：港股通全部标的行情快照（支持沪港通/深港通/合并，价格港元、成交量股、成交额港元）

- 详情：[stock_hsgt_sh_hk_spot_em.md](./stock_connect/stock_hsgt_sh_hk_spot_em.md)
- 源码：`src/em/channels/eastmoney/stock_connect/stock_hsgt_sh_hk_spot/stock_hsgt_sh_hk_spot_em.py`


### `A 股与科创板公告统一查询`
接口：`stock_notices_em`, `df_stock_notices_em`->（DataFrame版）
描述：沪深京 A 股及科创板公告索引，可按公告类型、代码和日期范围过滤并返回详情链接；日期留空取最近一个有公告的完整自然日（跳过今天）

- 详情：[stock_notices_em.md](./ashare_notices/stock_notices_em.md)
- 源码：`src/em/channels/eastmoney/ashare_notices/stock_notice/stock_notice_em.py`


### `两网及退市行情`
接口：`stock_a_stop_em`, `df_stock_a_stop_em`->（DataFrame版）
描述：两网及退市当前板块行情：非全部历史退市名录，价格与成交额人民币、成交量手

- 详情：[stock_a_stop_em.md](./ashare_stocks/stock_a_stop_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_a_stop/stock_a_stop_em.py`


### `AB 股比价`
接口：`stock_ab_comparison_em`, `df_stock_ab_comparison_em`->（DataFrame版）
描述：AB 股比价：全部 AB 股成对行情；A 股人民币、B 股沪市美元/深市港元，比价取源站值

- 详情：[stock_ab_comparison_em.md](./ashare_stocks/stock_ab_comparison_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_ab_comparison/stock_ab_comparison_em.py`


### `AH 股比价`
接口：`stock_ah_spot_em`, `df_stock_ah_spot_em`->（DataFrame版）
描述：AH 股比价实时行情：A 股人民币、H 股港元，延迟约 15 分钟；含比价与溢价

- 详情：[stock_ah_spot_em.md](./ashare_stocks/stock_ah_spot_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_ah_spot/stock_ah_spot_em.py`


### `B 股实时行情`
接口：`stock_b_spot_em`, `df_stock_b_spot_em`->（DataFrame版）
描述：B 股实时行情：沪 B 美元/深 B 港元，成交量手、成交额本地币种；停牌无成交为空

- 详情：[stock_b_spot_em.md](./ashare_stocks/stock_b_spot_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_b_spot/stock_b_spot_em.py`


### `个股五档盘口`
接口：`stock_bid_ask_em`, `df_stock_bid_ask_em`->（DataFrame版）
描述：个股五档盘口与行情快照（买卖五档、均价、涨跌停价、外盘、量比）

- 详情：[stock_bid_ask_em.md](./ashare_stocks/stock_bid_ask_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_bid_ask/stock_bid_ask_em.py`


### `千股千评`
接口：`stock_comment_em`, `df_stock_comment_em`->（DataFrame版）
描述：千股千评：市场横截面、参与意愿、关注指数、历史评分与机构参与度；由 dataset 和 code 选择口径

- 详情：[stock_comment_em.md](./ashare_stocks/stock_comment_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_comment/stock_comment_em.py`


### `个股筹码分布`
接口：`stock_cyq_em`, `df_stock_cyq_em`->（DataFrame版）
描述：个股筹码分布（由最近 210 根日 K 在本地按上游算法计算，返回最后 90 个交易日）

- 详情：[stock_cyq_em.md](./ashare_stocks/stock_cyq_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_cyq/stock_cyq_em.py`


### `个股人气榜`
接口：`stock_hot_rank_em`, `df_stock_hot_rank_em`->（DataFrame版）
描述：个股人气榜：榜单、飙升、历史趋势、粉丝特征、实时、最新、相关股票与热词；由 dataset 和 code 选择口径

- 详情：[stock_hot_rank_em.md](./ashare_stocks/stock_hot_rank_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_hot_rank/stock_hot_rank_em.py`


### `个股基本信息`
接口：`stock_info_em`, `df_stock_info_em`->（DataFrame版）
描述：个股基本信息（行业/上市时间/总股本/流通股/总市值/流通市值/最新价）

- 详情：[stock_info_em.md](./ashare_stocks/stock_info_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_info/stock_info_em.py`


### `个股历史估值`
接口：`stock_valuation_em`, `df_stock_valuation_em`->（DataFrame版）
描述：单只 A 股历史市值、股本与估值指标（收盘价、PE/PB/PEG/PCF/PS）

- 详情：[stock_valuation_em.md](./ashare_stocks/stock_valuation_em.md)
- 源码：`src/em/channels/eastmoney/ashare_stocks/stock_valuation/stock_valuation_em.py`


### `指数列表`
接口：`index_list_em`, `df_index_list_em`->（DataFrame版）
描述：指数列表（沪深重要指数/上证系列/深证系列/中证系列，含点位、成交量与量比）

- 详情：[index_list_em.md](./ashare_indices/index_list_em.md)
- 源码：`src/em/channels/eastmoney/ashare_indices/index_list/index_list_em.py`


### `港股同行比较`
接口：`hk_comparison_em`, `df_hk_comparison_em`->（DataFrame版）
描述：港股同行比较：成长性、估值与规模比较；由 dataset 和 code 选择口径

- 详情：[hk_comparison_em.md](./hk_market/hk_comparison_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_comparison/hk_comparison_em.py`


### `知名港股行情`
接口：`hk_famous_spot_em`, `df_hk_famous_spot_em`->（DataFrame版）
描述：知名港股实时行情快照（价格与成交额港元、成交量股，单页上限 100 条自动翻完）

- 详情：[hk_famous_spot_em.md](./hk_market/hk_famous_spot_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_famous_spot/hk_famous_spot_em.py`


### `港股历史主要指标`
接口：`hk_financial_indicator_em`, `df_hk_financial_indicator_em`->（DataFrame版）
描述：港股历史主要指标：年度或全部报告期；由 dataset 和 code 选择口径，币种取同报告期摘要

- 详情：[hk_financial_indicator_em.md](./hk_market/hk_financial_indicator_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_financial_indicator/hk_financial_indicator_em.py`


### `港股三表`
接口：`hk_financial_report_em`, `df_hk_financial_report_em`->（DataFrame版）
描述：港股三表：资产负债表、利润表与现金流量表；按报表类型与年度/报告期选择

- 详情：[hk_financial_report_em.md](./hk_market/hk_financial_report_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_financial_report/hk_financial_report_em.py`


### `港股个股人气榜`
接口：`hk_hot_rank_em`, `df_hk_hot_rank_em`->（DataFrame版）
描述：港股个股人气榜：榜单、历史趋势、实时变动与最新排名；由 dataset 和 code 选择口径

- 详情：[hk_hot_rank_em.md](./hk_market/hk_hot_rank_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_hot_rank/hk_hot_rank_em.py`


### `港股资料与最新指标`
接口：`hk_profile_em`, `df_hk_profile_em`->（DataFrame版）
描述：港股资料与最新指标：证券资料、公司资料、分红派息与最新指标；由 dataset 和 code 选择口径

- 详情：[hk_profile_em.md](./hk_market/hk_profile_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_profile/hk_profile_em.py`


### `港股列表`
接口：`hk_stock_list_em`, `df_hk_stock_list_em`->（DataFrame版）
描述：港股列表（主板/创业板，价格与成交额单位为港元，不含 ETF 与债券）

- 详情：[hk_stock_list_em.md](./hk_market/hk_stock_list_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_stock_list/hk_stock_list_em.py`


### `港股全字段实时列表`
接口：`hk_stock_list_full_em`, `df_hk_stock_list_full_em`->（DataFrame版）
描述：港股实时列表完整上游列（序号、代码、名称、最新价、涨跌、开高低收、成交量与成交额）

- 详情：[hk_stock_list_full_em.md](./hk_market/hk_stock_list_full_em.md)
- 源码：`src/em/channels/eastmoney/hk_market/hk_stock_list_full/hk_stock_list_full_em.py`


### `知名美股行情`
接口：`us_famous_spot_em`, `df_us_famous_spot_em`->（DataFrame版）
描述：知名美股六类行情：科技/金融/医药食品/媒体/汽车能源/制造零售，代码 f13.f12、美元

- 详情：[us_famous_spot_em.md](./us_market/us_famous_spot_em.md)
- 源码：`src/em/channels/eastmoney/us_market/us_famous_spot/us_famous_spot_em.py`


### `美股历史主要指标`
接口：`us_financial_indicator_em`, `df_us_financial_indicator_em`->（DataFrame版）
描述：美股历史主要指标：年报/单季报/累计季报；由 dataset 和 code 选择，普通与下划线 ticker 双分支

- 详情：[us_financial_indicator_em.md](./us_market/us_financial_indicator_em.md)
- 源码：`src/em/channels/eastmoney/us_market/us_financial_indicator/us_financial_indicator_em.py`


### `美股三表`
接口：`us_financial_report_em`, `df_us_financial_report_em`->（DataFrame版）
描述：美股三表：资产负债表/综合损益表/现金流量表 × 年报/单季报/累计季报；由 dataset 和 code 选择

- 详情：[us_financial_report_em.md](./us_market/us_financial_report_em.md)
- 源码：`src/em/channels/eastmoney/us_market/us_financial_report/us_financial_report_em.py`


### `美股粉单市场行情`
接口：`us_pink_spot_em`, `df_us_pink_spot_em`->（DataFrame版）
描述：美股粉单市场行情：10 页自动翻完，fltt=1 下价格÷1000、涨跌幅÷100 还原，代码 f13.f12

- 详情：[us_pink_spot_em.md](./us_market/us_pink_spot_em.md)
- 源码：`src/em/channels/eastmoney/us_market/us_pink_spot/us_pink_spot_em.py`


### `美股历史 K 线`
接口：`us_stock_kline_em`, `df_us_stock_kline_em`->（DataFrame版）
描述：美股历史 K 线（显式 secid，日/周/月，前/后/不复权；美元价格、成交量股）

- 详情：[us_stock_kline_em.md](./us_market/us_stock_kline_em.md)
- 源码：`src/em/channels/eastmoney/us_market/us_stock_kline/us_stock_kline_em.py`


### `美股历史分钟`
接口：`us_stock_min_em`, `df_us_stock_min_em`->（DataFrame版）
描述：美股最近窗口分钟行情（北京时间，仅最近 5 个交易日；美元价格、成交量股）

- 详情：[us_stock_min_em.md](./us_market/us_stock_min_em.md)
- 源码：`src/em/channels/eastmoney/us_market/us_stock_min/us_stock_min_em.py`


### `美股全市场行情`
接口：`us_stock_spot_em`, `df_us_stock_spot_em`->（DataFrame版）
描述：美股全市场实时行情：全部 140 页自动翻完，代码 f13.f12，价格美元、成交量股

- 详情：[us_stock_spot_em.md](./us_market/us_stock_spot_em.md)
- 源码：`src/em/channels/eastmoney/us_market/us_stock_spot/us_stock_spot_em.py`

## 相关

- 渠道总览（公共面 / 配置 / 异常）：[eastmoney.md](./eastmoney.md)
- 检索实现：`src/em/application/catalog.py`
