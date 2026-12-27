"""渠道注册表：应用层唯一允许接触具体渠道的地方，按能力解析请求构建器与来源。

新增渠道时只改这里与 ``channels/``，``market_data`` / ``cli`` 无需改动。
"""

from em.channels.eastmoney.ashare_billboard.billboard_branch_active.billboard_branch_active_em import (
    billboard_branch_active_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_branch_rank.billboard_branch_rank_em import (
    billboard_branch_rank_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_branch_stats.billboard_branch_stats_em import (
    billboard_branch_stats_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_branch_trades.billboard_branch_trades_em import (
    billboard_branch_trades_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_detail.billboard_detail_em import (
    billboard_detail_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_institution.billboard_institution_em import (
    billboard_institution_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_institution_stats.billboard_institution_stats_em import (
    billboard_institution_stats_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_stock.billboard_stock_em import (
    billboard_stock_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_stock_dates.billboard_stock_dates_em import (
    billboard_stock_dates_request,
)
from em.channels.eastmoney.ashare_billboard.billboard_stock_stats.billboard_stock_stats_em import (
    billboard_stock_stats_request,
)
from em.channels.eastmoney.ashare_block_trade.block_trade_branch_active.block_trade_branch_active_em import (
    block_trade_branch_active_request,
)
from em.channels.eastmoney.ashare_block_trade.block_trade_branch_rank.block_trade_branch_rank_em import (
    block_trade_branch_rank_request,
)
from em.channels.eastmoney.ashare_block_trade.block_trade_detail.block_trade_detail_em import (
    block_trade_detail_request,
)
from em.channels.eastmoney.ashare_block_trade.block_trade_market_daily.block_trade_market_daily_em import (
    block_trade_market_daily_request,
)
from em.channels.eastmoney.ashare_block_trade.block_trade_stock_daily.block_trade_stock_daily_em import (
    block_trade_stock_daily_request,
)
from em.channels.eastmoney.ashare_block_trade.block_trade_stock_stats.block_trade_stock_stats_em import (
    block_trade_stock_stats_request,
)
from em.channels.eastmoney.ashare_boards.board_changes.board_changes_em import (
    board_changes_request,
)
from em.channels.eastmoney.ashare_boards.board_constituent.board_constituent_em import (
    board_constituent_request,
    flow_field,
)
from em.channels.eastmoney.ashare_boards.board_constituent_full.board_constituent_full_em import (
    board_constituent_full_request,
)
from em.channels.eastmoney.ashare_boards.board_fund_flow.board_fund_flow_em import (
    board_fund_flow_request,
)
from em.channels.eastmoney.ashare_boards.board_industry_list.board_industry_list_em import (
    board_industry_list_request,
)
from em.channels.eastmoney.ashare_boards.board_kline.board_kline_em import board_kline_request
from em.channels.eastmoney.ashare_boards.board_list_full.board_list_full_em import (
    board_list_full_request,
)
from em.channels.eastmoney.ashare_boards.board_spot.board_spot_em import board_spot_request
from em.channels.eastmoney.ashare_company_analysis.stock_goodwill.stock_goodwill_em import (
    stock_goodwill_request,
)
from em.channels.eastmoney.ashare_company_analysis.stock_peer_comparison.stock_peer_comparison_em import (
    stock_peer_comparison_request,
)
from em.channels.eastmoney.ashare_company_events.stock_company_event.stock_company_event_em import (
    stock_company_event_request,
)
from em.channels.eastmoney.ashare_corporate_actions.stock_dividend.stock_dividend_em import (
    stock_dividend_request,
)
from em.channels.eastmoney.ashare_corporate_actions.stock_repurchase.stock_repurchase_em import (
    stock_repurchase_request,
)
from em.channels.eastmoney.ashare_corporate_actions.stock_restricted_release.stock_restricted_release_em import (
    stock_restricted_release_request,
)
from em.channels.eastmoney.ashare_corporate_actions.stock_suspension.stock_suspension_em import (
    stock_suspension_request,
)
from em.channels.eastmoney.ashare_earnings.earnings_express.earnings_express_em import (
    earnings_express_request,
)
from em.channels.eastmoney.ashare_earnings.earnings_forecast.earnings_forecast_em import (
    earnings_forecast_request,
)
from em.channels.eastmoney.ashare_earnings.earnings_report.earnings_report_em import (
    earnings_report_request,
)
from em.channels.eastmoney.ashare_earnings.earnings_schedule.earnings_schedule_em import (
    earnings_schedule_request,
)
from em.channels.eastmoney.ashare_financial_statements.balance_sheet.balance_sheet_em import (
    balance_sheet_request,
)
from em.channels.eastmoney.ashare_financial_statements.cash_flow_statement.cash_flow_statement_em import (
    cash_flow_statement_request,
)
from em.channels.eastmoney.ashare_financial_statements.f10_statement import company_type_request
from em.channels.eastmoney.ashare_financial_statements.income_statement.income_statement_em import (
    income_statement_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_balance_sheet.stock_balance_sheet_em import (
    stock_balance_sheet_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_business_composition.stock_business_composition_em import (
    stock_business_composition_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_cash_flow_statement.stock_cash_flow_statement_em import (
    stock_cash_flow_statement_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_financial_indicator.stock_financial_indicator_em import (
    FINANCIAL_INDICATOR_SCHEMAS,
    stock_financial_indicator_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_income_statement.stock_income_statement_em import (
    stock_income_statement_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_share_structure.stock_share_structure_em import (
    stock_share_structure_request,
)
from em.channels.eastmoney.ashare_indices.index_list.index_list_em import index_list_request
from em.channels.eastmoney.ashare_issuance.stock_issuance.stock_issuance_em import (
    stock_issuance_request,
)
from em.channels.eastmoney.ashare_market.stock_account.stock_account_em import (
    stock_account_request,
)
from em.channels.eastmoney.ashare_notices.stock_notice.stock_notice_em import stock_notice_request
from em.channels.eastmoney.ashare_pledge.pledge_data.pledge_data_em import pledge_request
from em.channels.eastmoney.ashare_research.institution_research.institution_research_em import (
    institution_research_request,
)
from em.channels.eastmoney.ashare_research.stock_profit_forecast.stock_profit_forecast_em import (
    stock_profit_forecast_request,
)
from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
    stock_research_report_request,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    shareholder_behavior_request,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_data.shareholder_data_em import (
    shareholder_request,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_top10.shareholder_top10_em import (
    shareholder_top10_request,
)
from em.channels.eastmoney.ashare_stocks.stock_a_stop.stock_a_stop_em import (
    stock_a_stop_request,
)
from em.channels.eastmoney.ashare_stocks.stock_ab_comparison.stock_ab_comparison_em import (
    stock_ab_comparison_request,
)
from em.channels.eastmoney.ashare_stocks.stock_ah_spot.stock_ah_spot_em import (
    stock_ah_spot_request,
)
from em.channels.eastmoney.ashare_stocks.stock_b_spot.stock_b_spot_em import (
    stock_b_spot_request,
)
from em.channels.eastmoney.ashare_stocks.stock_bid_ask.stock_bid_ask_em import (
    stock_bid_ask_request,
)
from em.channels.eastmoney.ashare_stocks.stock_changes.stock_changes_em import (
    stock_changes_request,
)
from em.channels.eastmoney.ashare_stocks.stock_comment.stock_comment_em import (
    stock_comment_request,
)
from em.channels.eastmoney.ashare_stocks.stock_cyq.stock_cyq_em import stock_cyq_request
from em.channels.eastmoney.ashare_stocks.stock_fund_flow.stock_fund_flow_em import (
    fund_flow_request,
    stock_fund_flow_individual_rank_request,
    stock_fund_flow_main_request,
)
from em.channels.eastmoney.ashare_stocks.stock_info.stock_info_em import stock_info_request
from em.channels.eastmoney.ashare_stocks.stock_intraday.stock_intraday_em import (
    stock_intraday_request,
)
from em.channels.eastmoney.ashare_stocks.stock_kline.stock_kline_em import kline_request
from em.channels.eastmoney.ashare_stocks.stock_limit_pool.stock_limit_pool_em import (
    stock_limit_pool_request,
)
from em.channels.eastmoney.ashare_stocks.stock_list.stock_list_em import stock_list_request
from em.channels.eastmoney.ashare_stocks.stock_list_full.stock_list_full_em import (
    stock_list_full_request,
)
from em.channels.eastmoney.ashare_stocks.stock_trends.stock_trends_em import trends_request
from em.channels.eastmoney.ashare_stocks.stock_valuation.stock_valuation_em import (
    stock_valuation_request,
)
from em.channels.eastmoney.ashare_stocks.stock_zh_a_hist_pre_min.stock_zh_a_hist_pre_min_em import (
    stock_zh_a_hist_pre_min_request,
)
from em.channels.eastmoney.fund_flow_rankings import (
    board_fund_flow_component_request,
    board_fund_flow_rank_request,
    index_fund_flow_request,
)
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import fund_holdings_request
from em.channels.eastmoney.fund_market.fund_list.fund_list_em import fund_list_request
from em.channels.eastmoney.hk_market.hk_comparison.hk_comparison_em import (
    hk_comparison_request,
)
from em.channels.eastmoney.hk_market.hk_famous_spot.hk_famous_spot_em import (
    hk_famous_spot_request,
)
from em.channels.eastmoney.hk_market.hk_financial_indicator.hk_financial_indicator_em import (
    hk_financial_indicator_request,
)
from em.channels.eastmoney.hk_market.hk_financial_report.hk_financial_report_em import (
    hk_financial_report_request,
)
from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import hk_hot_rank_request
from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import hk_profile_request
from em.channels.eastmoney.hk_market.hk_stock_list.hk_stock_list_em import hk_stock_list_request
from em.channels.eastmoney.hk_market.hk_stock_list_full.hk_stock_list_full_em import (
    hk_stock_list_full_request,
)
from em.channels.eastmoney.source import EastMoneySource
from em.channels.eastmoney.source import _is_valid_payload as is_valid_payload
from em.channels.eastmoney.stock_connect.stock_connect_em import stock_connect_request
from em.channels.eastmoney.stock_connect.stock_hsgt_fund_min.stock_hsgt_fund_min_em import (
    stock_hsgt_fund_min_request,
)
from em.channels.eastmoney.stock_connect.stock_hsgt_sh_hk_spot.stock_hsgt_sh_hk_spot_em import (
    stock_hsgt_sh_hk_spot_request,
)
from em.channels.eastmoney.us_market.us_famous_spot.us_famous_spot_em import (
    us_famous_spot_request,
)
from em.channels.eastmoney.us_market.us_pink_spot.us_pink_spot_em import (
    us_pink_spot_request,
)
from em.channels.eastmoney.us_market.us_stock_kline.us_stock_kline_em import (
    us_stock_kline_request,
)
from em.channels.eastmoney.us_market.us_stock_min.us_stock_min_em import (
    us_stock_min_request,
)
from em.channels.eastmoney.us_market.us_stock_spot.us_stock_spot_em import (
    us_stock_spot_request,
)

__all__ = [
    "FINANCIAL_INDICATOR_SCHEMAS",
    "EastMoneySource",
    "balance_sheet_request",
    "billboard_branch_active_request",
    "billboard_branch_rank_request",
    "billboard_branch_stats_request",
    "billboard_branch_trades_request",
    "billboard_detail_request",
    "billboard_institution_request",
    "billboard_institution_stats_request",
    "billboard_stock_dates_request",
    "billboard_stock_request",
    "billboard_stock_stats_request",
    "block_trade_branch_active_request",
    "block_trade_branch_rank_request",
    "block_trade_detail_request",
    "block_trade_market_daily_request",
    "block_trade_stock_daily_request",
    "block_trade_stock_stats_request",
    "board_changes_request",
    "board_constituent_full_request",
    "board_constituent_request",
    "board_fund_flow_component_request",
    "board_fund_flow_rank_request",
    "board_fund_flow_request",
    "board_industry_list_request",
    "board_kline_request",
    "board_list_full_request",
    "board_spot_request",
    "cash_flow_statement_request",
    "company_type_request",
    "earnings_express_request",
    "earnings_forecast_request",
    "earnings_report_request",
    "earnings_schedule_request",
    "flow_field",
    "fund_flow_request",
    "fund_holdings_request",
    "fund_list_request",
    "hk_comparison_request",
    "hk_famous_spot_request",
    "hk_financial_indicator_request",
    "hk_financial_report_request",
    "hk_hot_rank_request",
    "hk_profile_request",
    "hk_stock_list_full_request",
    "hk_stock_list_request",
    "income_statement_request",
    "index_fund_flow_request",
    "index_list_request",
    "institution_research_request",
    "is_valid_payload",
    "kline_request",
    "pledge_request",
    "shareholder_behavior_request",
    "shareholder_request",
    "shareholder_top10_request",
    "stock_a_stop_request",
    "stock_ab_comparison_request",
    "stock_account_request",
    "stock_ah_spot_request",
    "stock_b_spot_request",
    "stock_balance_sheet_request",
    "stock_bid_ask_request",
    "stock_business_composition_request",
    "stock_cash_flow_statement_request",
    "stock_changes_request",
    "stock_comment_request",
    "stock_company_event_request",
    "stock_connect_request",
    "stock_cyq_request",
    "stock_dividend_request",
    "stock_financial_indicator_request",
    "stock_fund_flow_individual_rank_request",
    "stock_fund_flow_main_request",
    "stock_goodwill_request",
    "stock_hsgt_fund_min_request",
    "stock_hsgt_sh_hk_spot_request",
    "stock_income_statement_request",
    "stock_info_request",
    "stock_intraday_request",
    "stock_issuance_request",
    "stock_limit_pool_request",
    "stock_list_full_request",
    "stock_list_request",
    "stock_notice_request",
    "stock_peer_comparison_request",
    "stock_profit_forecast_request",
    "stock_repurchase_request",
    "stock_research_report_request",
    "stock_restricted_release_request",
    "stock_share_structure_request",
    "stock_suspension_request",
    "stock_valuation_request",
    "stock_zh_a_hist_pre_min_request",
    "trends_request",
    "us_famous_spot_request",
    "us_pink_spot_request",
    "us_stock_kline_request",
    "us_stock_min_request",
    "us_stock_spot_request",
]
