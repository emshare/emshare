"""按 catalog、模块溯源与 DATASETS 生成并校验接口文档的机械章节。

第 4 步「完整生成模式」：目标地址、输入/输出参数表、字段映射表、领域模型与
DataFrame 示例代码全部由代码元数据渲染。``--sync`` 原地重写这些块，``--check``
按字节比对，CI 守卫复用同一逻辑；描述、dataset 条件、参数规则、DataFrame 列
说明由人工维护；数据示例由固定的上游响应 fixture 重放生成，并通过响应哈希校验。

安全约束：

- 生成草稿默认只打印到 stdout，必须显式 ``--write`` 才落盘；
- 目标草稿已存在时拒绝覆盖；
- ``--sync`` 不带 ``--write`` 时只做 dry-run；
- 模块 docstring 缺少 ``目标地址 / 字段样本 / 限量 / 最近人工校验`` 四行头时直接报错；
- 默认草稿写到 ``.arts/interface_docs/<接口>.md``，不直接进入正式文档目录。

用法::

    uv run python tools/gen_interface_doc.py shareholder_data_em \\
        --module src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py

    uv run python tools/gen_interface_doc.py shareholder_data_em \\
        --module src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py \\
        --output docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md --write
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import MISSING, replace
from dataclasses import fields as dataclass_fields
from datetime import datetime, timedelta, timezone
from functools import cache
from pathlib import Path
from typing import Any
from unittest.mock import patch

from em.application import dataframe as dataframe_module
from em.application import registry
from em.application.catalog import _INTERFACES, interface_info
from em.application.dataframe import (
    to_board_changes_dataframe,
    to_board_fund_flow_dataframe,
    to_board_list_dataframe,
    to_data_record_dataframe,
    to_dataframe,
    to_fund_flow_dataframe,
    to_fund_list_dataframe,
    to_hk_stock_list_dataframe,
    to_index_list_dataframe,
    to_kline_dataframe,
    to_limit_pool_dataframe,
    to_shareholder_data_dataframe,
    to_stock_bid_ask_dataframe,
    to_stock_changes_dataframe,
    to_stock_cyq_dataframe,
    to_stock_hsgt_fund_min_dataframe,
    to_stock_info_dataframe,
    to_stock_intraday_dataframe,
    to_stock_notices_dataframe,
    to_trend_dataframe,
)
from em.application.dataset_fields import DATASETS, Dataset
from em.channels.eastmoney import config as em_config
from em.channels.eastmoney.ashare_company_analysis.stock_goodwill.stock_goodwill_em import (
    stock_goodwill_request,
)
from em.channels.eastmoney.ashare_company_analysis.stock_peer_comparison.stock_peer_comparison_em import (
    stock_peer_comparison_request,
)
from em.channels.eastmoney.ashare_company_events.stock_company_event.stock_company_event_em import (
    stock_company_event_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_business_composition.stock_business_composition_em import (
    parse_business_composition_page,
)
from em.channels.eastmoney.ashare_issuance.stock_issuance.stock_issuance_em import (
    ApplyMergeRequest,
    merge_apply_pages,
    stock_issuance_request,
)
from em.channels.eastmoney.ashare_notices.stock_notice.stock_notice_em import stock_notice_request
from em.channels.eastmoney.ashare_pledge.pledge_data.pledge_data_em import pledge_request
from em.channels.eastmoney.ashare_shareholders.shareholder_data.shareholder_data_em import (
    shareholder_request,
)
from em.channels.eastmoney.ashare_stocks.stock_cyq.stock_cyq_em import (
    calculate_chip_distribution,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketRequest,
    parse_fund_market_page,
)
from em.channels.eastmoney.mapping import (
    to_board_changes_page,
    to_board_fund_flow_series,
    to_board_list_page,
    to_fund_flow_series,
    to_fund_list_page,
    to_hk_stock_list_page,
    to_hsgt_fund_min_series,
    to_index_list_page,
    to_intraday_series,
    to_kline_series,
    to_limit_pool_page,
    to_quote_page,
    to_stock_bid_ask,
    to_stock_changes_page,
    to_stock_info,
    to_trend_series,
)
from em.channels.eastmoney.source import EastMoneySource
from em.channels.eastmoney.stock_connect.stock_connect_em import stock_connect_request
from em.core import errors as em_errors
from em.core.errors import EmError
from em.domain import queries as query_models
from em.domain.models import ChipDistributionSeries, DataRecordPage, ReportPage
from em.domain.queries import (
    PledgeQuery,
    ShareholderQuery,
    StockCompanyEventQuery,
    StockConnectQuery,
    StockGoodwillQuery,
    StockIssuanceQuery,
    StockNoticeQuery,
    StockPeerComparisonQuery,
)

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_DRAFT_DIR = _REPO_ROOT / ".arts" / "interface_docs"
_HEADER_PREFIXES = ("目标地址：", "字段样本：", "限量：", "最近人工校验：")
_QUERY_RE = re.compile(r"from em\.domain\.queries import (\w+)")
_DOC_REGISTRY = {
    "institution_research_em": (
        "src/em/channels/eastmoney/ashare_research/institution_research/institution_research_em.py",
        "docs/interfaces/eastmoney/ashare_research/institution_research_em.md",
    ),
    "fund_holdings_em": (
        "src/em/channels/eastmoney/fund_market/fund_holdings/fund_holdings_em.py",
        "docs/interfaces/eastmoney/fund_market/fund_holdings_em.md",
    ),
    "shareholder_behavior_em": (
        "src/em/channels/eastmoney/ashare_shareholders/shareholder_behavior/shareholder_behavior_em.py",
        "docs/interfaces/eastmoney/ashare_shareholders/shareholder_behavior_em.md",
    ),
    "stock_financial_indicator_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/stock_financial_indicator/stock_financial_indicator_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/stock_financial_indicator_em.md",
    ),
    "stock_balance_sheet_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/stock_balance_sheet/stock_balance_sheet_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/stock_balance_sheet_em.md",
    ),
    "stock_income_statement_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/stock_income_statement/stock_income_statement_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/stock_income_statement_em.md",
    ),
    "stock_cash_flow_statement_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/stock_cash_flow_statement/stock_cash_flow_statement_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/stock_cash_flow_statement_em.md",
    ),
    "stock_share_structure_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/stock_share_structure/stock_share_structure_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/stock_share_structure_em.md",
    ),
    "stock_business_composition_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/stock_business_composition/stock_business_composition_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/stock_business_composition_em.md",
    ),
    "stock_profit_forecast_em": (
        "src/em/channels/eastmoney/ashare_research/stock_profit_forecast/stock_profit_forecast_em.py",
        "docs/interfaces/eastmoney/ashare_research/stock_profit_forecast_em.md",
    ),
    "stock_research_report_em": (
        "src/em/channels/eastmoney/ashare_research/stock_research_report/stock_research_report_em.py",
        "docs/interfaces/eastmoney/ashare_research/stock_research_report_em.md",
    ),
    "stock_fund_flow_individual_rank_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_fund_flow_individual_rank_em.md",
    ),
    "stock_fund_flow_main_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_fund_flow_main_em.md",
    ),
    "index_fund_flow_em": (
        "src/em/channels/eastmoney/ashare_indices/index_fund_flow/index_fund_flow_em.py",
        "docs/interfaces/eastmoney/ashare_indices/index_fund_flow_em.md",
    ),
    "board_fund_flow_rank_em": (
        "src/em/channels/eastmoney/ashare_boards/board_fund_flow_rank/board_fund_flow_rank_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_fund_flow_rank_em.md",
    ),
    "board_fund_flow_component_em": (
        "src/em/channels/eastmoney/ashare_boards/board_fund_flow_component/board_fund_flow_component_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_fund_flow_component_em.md",
    ),
    "shareholder_data_em": (
        "src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py",
        "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md",
    ),
    "shareholder_top10_em": (
        "src/em/channels/eastmoney/ashare_shareholders/shareholder_top10/shareholder_top10_em.py",
        "docs/interfaces/eastmoney/ashare_shareholders/shareholder_top10_em.md",
    ),
    "stock_account_em": (
        "src/em/channels/eastmoney/ashare_market/stock_account/stock_account_em.py",
        "docs/interfaces/eastmoney/ashare_market/stock_account_em.md",
    ),
    "stock_comment_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_comment/stock_comment_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_comment_em.md",
    ),
    "stock_hot_rank_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_hot_rank/stock_hot_rank_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_hot_rank_em.md",
    ),
    "hk_hot_rank_em": (
        "src/em/channels/eastmoney/hk_market/hk_hot_rank/hk_hot_rank_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_hot_rank_em.md",
    ),
    "hk_profile_em": (
        "src/em/channels/eastmoney/hk_market/hk_profile/hk_profile_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_profile_em.md",
    ),
    "hk_comparison_em": (
        "src/em/channels/eastmoney/hk_market/hk_comparison/hk_comparison_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_comparison_em.md",
    ),
    "hk_financial_indicator_em": (
        "src/em/channels/eastmoney/hk_market/hk_financial_indicator/hk_financial_indicator_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_financial_indicator_em.md",
    ),
    "hk_financial_report_em": (
        "src/em/channels/eastmoney/hk_market/hk_financial_report/hk_financial_report_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_financial_report_em.md",
    ),
    "hk_famous_spot_em": (
        "src/em/channels/eastmoney/hk_market/hk_famous_spot/hk_famous_spot_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_famous_spot_em.md",
    ),
    "stock_news_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_news/stock_news_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_news_em.md",
    ),
    "stock_ab_comparison_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_ab_comparison/stock_ab_comparison_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_ab_comparison_em.md",
    ),
    "stock_ah_spot_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_ah_spot/stock_ah_spot_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_ah_spot_em.md",
    ),
    "stock_b_spot_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_b_spot/stock_b_spot_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_b_spot_em.md",
    ),
    "stock_a_stop_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_a_stop/stock_a_stop_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_a_stop_em.md",
    ),
    "stock_analyst_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_analyst/stock_analyst_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_analyst_em.md",
    ),
    "pledge_data_em": (
        "src/em/channels/eastmoney/ashare_pledge/pledge_data/pledge_data_em.py",
        "docs/interfaces/eastmoney/ashare_pledge/pledge_data_em.md",
    ),
    "stock_issuance_em": (
        "src/em/channels/eastmoney/ashare_issuance/stock_issuance/stock_issuance_em.py",
        "docs/interfaces/eastmoney/ashare_issuance/stock_issuance_em.md",
    ),
    "stock_company_event_em": (
        "src/em/channels/eastmoney/ashare_company_events/stock_company_event/stock_company_event_em.py",
        "docs/interfaces/eastmoney/ashare_company_events/stock_company_event_em.md",
    ),
    "stock_goodwill_em": (
        "src/em/channels/eastmoney/ashare_company_analysis/stock_goodwill/stock_goodwill_em.py",
        "docs/interfaces/eastmoney/ashare_company_analysis/stock_goodwill_em.md",
    ),
    "stock_peer_comparison_em": (
        "src/em/channels/eastmoney/ashare_company_analysis/stock_peer_comparison/stock_peer_comparison_em.py",
        "docs/interfaces/eastmoney/ashare_company_analysis/stock_peer_comparison_em.md",
    ),
    "stock_connect_em": (
        "src/em/channels/eastmoney/stock_connect/stock_connect_em.py",
        "docs/interfaces/eastmoney/stock_connect/stock_connect_em.md",
    ),
    "stock_hsgt_fund_min_em": (
        "src/em/channels/eastmoney/stock_connect/stock_hsgt_fund_min/stock_hsgt_fund_min_em.py",
        "docs/interfaces/eastmoney/stock_connect/stock_hsgt_fund_min_em.md",
    ),
    "stock_hsgt_sh_hk_spot_em": (
        "src/em/channels/eastmoney/stock_connect/stock_hsgt_sh_hk_spot/stock_hsgt_sh_hk_spot_em.py",
        "docs/interfaces/eastmoney/stock_connect/stock_hsgt_sh_hk_spot_em.md",
    ),
    "stock_notices_em": (
        "src/em/channels/eastmoney/ashare_notices/stock_notice/stock_notice_em.py",
        "docs/interfaces/eastmoney/ashare_notices/stock_notices_em.md",
    ),
    "stock_info_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_info/stock_info_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_info_em.md",
    ),
    "stock_valuation_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_valuation/stock_valuation_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_valuation_em.md",
    ),
    "stock_dividend_em": (
        "src/em/channels/eastmoney/ashare_corporate_actions/stock_dividend/stock_dividend_em.py",
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_dividend_em.md",
    ),
    "stock_repurchase_em": (
        "src/em/channels/eastmoney/ashare_corporate_actions/stock_repurchase/stock_repurchase_em.py",
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_repurchase_em.md",
    ),
    "stock_restricted_release_em": (
        "src/em/channels/eastmoney/ashare_corporate_actions/stock_restricted_release/stock_restricted_release_em.py",
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_restricted_release_em.md",
    ),
    "stock_suspension_em": (
        "src/em/channels/eastmoney/ashare_corporate_actions/stock_suspension/stock_suspension_em.py",
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_suspension_em.md",
    ),
    "stock_bid_ask_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_bid_ask/stock_bid_ask_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_bid_ask_em.md",
    ),
    "stock_trends_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_trends/stock_trends_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_trends_em.md",
    ),
    "stock_zh_a_hist_pre_min_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_zh_a_hist_pre_min/stock_zh_a_hist_pre_min_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_zh_a_hist_pre_min_em.md",
    ),
    "stock_intraday_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_intraday/stock_intraday_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_intraday_em.md",
    ),
    "stock_cyq_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_cyq/stock_cyq_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_cyq_em.md",
    ),
    "board_constituent_em": (
        "src/em/channels/eastmoney/ashare_boards/board_constituent/board_constituent_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_constituent_em.md",
    ),
    "board_constituent_full_em": (
        "src/em/channels/eastmoney/ashare_boards/board_constituent_full/board_constituent_full_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_constituent_full_em.md",
    ),
    "stock_list_full_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_list_full/stock_list_full_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_list_full_em.md",
    ),
    "hk_stock_list_full_em": (
        "src/em/channels/eastmoney/hk_market/hk_stock_list_full/hk_stock_list_full_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_stock_list_full_em.md",
    ),
    "board_list_full_em": (
        "src/em/channels/eastmoney/ashare_boards/board_list_full/board_list_full_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_list_full_em.md",
    ),
    "board_spot_em": (
        "src/em/channels/eastmoney/ashare_boards/board_spot/board_spot_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_spot_em.md",
    ),
    "index_list_em": (
        "src/em/channels/eastmoney/ashare_indices/index_list/index_list_em.py",
        "docs/interfaces/eastmoney/ashare_indices/index_list_em.md",
    ),
    "fund_list_em": (
        "src/em/channels/eastmoney/fund_market/fund_list/fund_list_em.py",
        "docs/interfaces/eastmoney/fund_market/fund_list_em.md",
    ),
    "stock_kline_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_kline/stock_kline_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_kline_em.md",
    ),
    "us_stock_kline_em": (
        "src/em/channels/eastmoney/us_market/us_stock_kline/us_stock_kline_em.py",
        "docs/interfaces/eastmoney/us_market/us_stock_kline_em.md",
    ),
    "us_stock_min_em": (
        "src/em/channels/eastmoney/us_market/us_stock_min/us_stock_min_em.py",
        "docs/interfaces/eastmoney/us_market/us_stock_min_em.md",
    ),
    "us_stock_spot_em": (
        "src/em/channels/eastmoney/us_market/us_stock_spot/us_stock_spot_em.py",
        "docs/interfaces/eastmoney/us_market/us_stock_spot_em.md",
    ),
    "us_famous_spot_em": (
        "src/em/channels/eastmoney/us_market/us_famous_spot/us_famous_spot_em.py",
        "docs/interfaces/eastmoney/us_market/us_famous_spot_em.md",
    ),
    "us_pink_spot_em": (
        "src/em/channels/eastmoney/us_market/us_pink_spot/us_pink_spot_em.py",
        "docs/interfaces/eastmoney/us_market/us_pink_spot_em.md",
    ),
    "us_financial_indicator_em": (
        "src/em/channels/eastmoney/us_market/us_financial_indicator/us_financial_indicator_em.py",
        "docs/interfaces/eastmoney/us_market/us_financial_indicator_em.md",
    ),
    "us_financial_report_em": (
        "src/em/channels/eastmoney/us_market/us_financial_report/us_financial_report_em.py",
        "docs/interfaces/eastmoney/us_market/us_financial_report_em.md",
    ),
    "board_kline_em": (
        "src/em/channels/eastmoney/ashare_boards/board_kline/board_kline_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_kline_em.md",
    ),
    "billboard_detail_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_detail/billboard_detail_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_detail_em.md",
    ),
    "billboard_stock_stats_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_stock_stats/billboard_stock_stats_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_stock_stats_em.md",
    ),
    "billboard_institution_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_institution/billboard_institution_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_institution_em.md",
    ),
    "billboard_institution_stats_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_institution_stats/billboard_institution_stats_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_institution_stats_em.md",
    ),
    "billboard_branch_active_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_branch_active/billboard_branch_active_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_active_em.md",
    ),
    "billboard_branch_rank_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_branch_rank/billboard_branch_rank_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_rank_em.md",
    ),
    "billboard_branch_stats_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_branch_stats/billboard_branch_stats_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_stats_em.md",
    ),
    "billboard_branch_trades_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_branch_trades/billboard_branch_trades_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_trades_em.md",
    ),
    "billboard_stock_dates_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_stock_dates/billboard_stock_dates_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_stock_dates_em.md",
    ),
    "billboard_stock_em": (
        "src/em/channels/eastmoney/ashare_billboard/billboard_stock/billboard_stock_em.py",
        "docs/interfaces/eastmoney/ashare_billboard/billboard_stock_em.md",
    ),
    "block_trade_branch_active_em": (
        "src/em/channels/eastmoney/ashare_block_trade/block_trade_branch_active/block_trade_branch_active_em.py",
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_branch_active_em.md",
    ),
    "block_trade_market_daily_em": (
        "src/em/channels/eastmoney/ashare_block_trade/block_trade_market_daily/block_trade_market_daily_em.py",
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_market_daily_em.md",
    ),
    "block_trade_stock_daily_em": (
        "src/em/channels/eastmoney/ashare_block_trade/block_trade_stock_daily/block_trade_stock_daily_em.py",
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_stock_daily_em.md",
    ),
    "block_trade_detail_em": (
        "src/em/channels/eastmoney/ashare_block_trade/block_trade_detail/block_trade_detail_em.py",
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_detail_em.md",
    ),
    "block_trade_stock_stats_em": (
        "src/em/channels/eastmoney/ashare_block_trade/block_trade_stock_stats/block_trade_stock_stats_em.py",
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_stock_stats_em.md",
    ),
    "block_trade_branch_rank_em": (
        "src/em/channels/eastmoney/ashare_block_trade/block_trade_branch_rank/block_trade_branch_rank_em.py",
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_branch_rank_em.md",
    ),
    "board_changes_em": (
        "src/em/channels/eastmoney/ashare_boards/board_changes/board_changes_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_changes_em.md",
    ),
    "board_fund_flow_em": (
        "src/em/channels/eastmoney/ashare_boards/board_fund_flow/board_fund_flow_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_fund_flow_em.md",
    ),
    "board_industry_list_em": (
        "src/em/channels/eastmoney/ashare_boards/board_industry_list/board_industry_list_em.py",
        "docs/interfaces/eastmoney/ashare_boards/board_industry_list_em.md",
    ),
    "earnings_express_em": (
        "src/em/channels/eastmoney/ashare_earnings/earnings_express/earnings_express_em.py",
        "docs/interfaces/eastmoney/ashare_earnings/earnings_express_em.md",
    ),
    "earnings_forecast_em": (
        "src/em/channels/eastmoney/ashare_earnings/earnings_forecast/earnings_forecast_em.py",
        "docs/interfaces/eastmoney/ashare_earnings/earnings_forecast_em.md",
    ),
    "earnings_report_em": (
        "src/em/channels/eastmoney/ashare_earnings/earnings_report/earnings_report_em.py",
        "docs/interfaces/eastmoney/ashare_earnings/earnings_report_em.md",
    ),
    "earnings_schedule_em": (
        "src/em/channels/eastmoney/ashare_earnings/earnings_schedule/earnings_schedule_em.py",
        "docs/interfaces/eastmoney/ashare_earnings/earnings_schedule_em.md",
    ),
    "balance_sheet_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/balance_sheet/balance_sheet_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/balance_sheet_em.md",
    ),
    "cash_flow_statement_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/cash_flow_statement/cash_flow_statement_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/cash_flow_statement_em.md",
    ),
    "income_statement_em": (
        "src/em/channels/eastmoney/ashare_financial_statements/income_statement/income_statement_em.py",
        "docs/interfaces/eastmoney/ashare_financial_statements/income_statement_em.md",
    ),
    "stock_changes_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_changes/stock_changes_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_changes_em.md",
    ),
    "stock_fund_flow_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_fund_flow_em.md",
    ),
    "hk_stock_list_em": (
        "src/em/channels/eastmoney/hk_market/hk_stock_list/hk_stock_list_em.py",
        "docs/interfaces/eastmoney/hk_market/hk_stock_list_em.md",
    ),
    "stock_list_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_list/stock_list_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_list_em.md",
    ),
    "stock_limit_pool_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_limit_pool/stock_limit_pool_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_limit_pool_em.md",
    ),
    "stock_list_all_em": (
        "src/em/channels/eastmoney/ashare_stocks/stock_list/stock_list_em.py",
        "docs/interfaces/eastmoney/ashare_stocks/stock_list_all_em.md",
    ),
}


# 同一模块承载多个接口时，按接口覆盖模块溯源头：目标地址 / 字段样本 / 限量 / 最近人工校验。
# 用于 ``stock_fund_flow_em.py`` 这类「一个模块、多个入口」的接口族。
_PROVENANCE_OVERRIDES: dict[str, dict[str, str]] = {
    "stock_list_all_em": {
        "限量": "上游单页 pz 上限 100；应用层按 100 并发翻完全量，调用方无需分页",
    },
    "stock_fund_flow_individual_rank_em": {
        "目标地址": "https://data.eastmoney.com/zjlx/detail.html",
        "字段样本": "tests/fixtures/eastmoney/fund_flow_rankings_probe.json",
        "限量": "应用页长限制 100；2026-12-11 以每页 100 条完整回放 54 页、5303 条；默认自动翻页，也可指定 page 取单页",
        "最近人工校验": "2026-12-11",
    },
    "stock_fund_flow_main_em": {
        "目标地址": "https://data.eastmoney.com/zjlx/list.html",
        "字段样本": "tests/fixtures/eastmoney/fund_flow_rankings_probe.json",
        "限量": "应用页长限制 100；2026-12-11 以每页 100 条完整回放全部股票范围 54 页、5303 条；默认自动翻页，也可指定 page 取单页",
        "最近人工校验": "2026-12-11",
    },
}


_FIXTURE_DIR = _REPO_ROOT / "tests/fixtures/eastmoney"


# 接口 -> (样本类型, fixture 文件名, 案例 / 键, 展示行数)
_SAMPLE_SPECS: dict[str, tuple[str, str, str, int]] = {
    "institution_research_em": (
        "live_report",
        "research_holdings_behavior.json",
        "research_detail,research_statistics",
        2,
    ),
    "fund_holdings_em": (
        "live_report",
        "research_holdings_behavior.json",
        "fund_market,fund_detail",
        2,
    ),
    "shareholder_behavior_em": (
        "live_report",
        "research_holdings_behavior.json",
        "shareholder_free_analysis,shareholder_free_change,shareholder_free_statistics,shareholder_free_teamwork,shareholder_meeting,shareholder_executive_change,shareholder_action_in_concert,shareholder_management_detail,shareholder_management_person",
        2,
    ),
    "stock_financial_indicator_em": (
        "live_report",
        "financial_indicators.json",
        "financial_indicator_report,financial_indicator_quarterly",
        2,
    ),
    "stock_balance_sheet_em": (
        "live_report",
        "f10_statements.json",
        "balance_report,balance_yearly",
        2,
    ),
    "stock_income_statement_em": (
        "live_report",
        "f10_statements.json",
        "income_report,income_yearly,income_quarterly",
        2,
    ),
    "stock_cash_flow_statement_em": (
        "live_report",
        "f10_statements.json",
        "cashflow_report,cashflow_yearly,cashflow_quarterly",
        2,
    ),
    "stock_share_structure_em": (
        "live_report",
        "f10_statements.json",
        "share_structure",
        2,
    ),
    "stock_business_composition_em": (
        "live_report",
        "stock_business_composition.json",
        "business_composition",
        2,
    ),
    "stock_profit_forecast_em": (
        "live_research",
        "research_reports_live.json",
        "profit_forecast",
        2,
    ),
    "stock_research_report_em": (
        "live_research",
        "research_reports_live.json",
        "research_report",
        2,
    ),
    "stock_fund_flow_individual_rank_em": (
        "live_fund_flow",
        "fund_flow_rankings_probe.json",
        "individual_rank",
        2,
    ),
    "stock_fund_flow_main_em": (
        "live_fund_flow",
        "fund_flow_rankings_probe.json",
        "main_rank",
        2,
    ),
    "index_fund_flow_em": (
        "live_fund_flow",
        "fund_flow_rankings_probe.json",
        "market_history",
        2,
    ),
    "board_fund_flow_rank_em": (
        "live_fund_flow",
        "fund_flow_rankings_matrix_2026-12-10.json",
        "sector_rank",
        2,
    ),
    "board_fund_flow_component_em": (
        "live_fund_flow",
        "fund_flow_rankings_probe.json",
        "sector_summary",
        2,
    ),
    "shareholder_data_em": (
        "replay",
        "unified_reports_comprehensive.json",
        "shareholder_count,shareholder_count_history",
        2,
    ),
    "shareholder_top10_em": (
        "live_custom",
        "shareholder_top10_live.json",
        "top_holding,top_free_holding",
        2,
    ),
    "stock_account_em": (
        "live_report",
        "stock_account_margin.json",
        "account_stock,account_margin",
        2,
    ),
    "stock_comment_em": (
        "live_report",
        "stock_comment_live.json",
        "market,desire,focus,score,institution",
        2,
    ),
    "stock_hot_rank_em": (
        "live_custom",
        "stock_hot_rank_live.json",
        "rank,up,history,profile,realtime,latest,relate,keyword",
        2,
    ),
    "hk_hot_rank_em": (
        "live_custom",
        "hk_hot_rank_live.json",
        "rank,history,realtime,latest",
        2,
    ),
    "hk_profile_em": (
        "live_custom",
        "hk_profile_live.json",
        "security,company,dividend,indicator",
        2,
    ),
    "hk_comparison_em": (
        "live_report",
        "hk_comparison_live.json",
        "compare_growth,compare_valuation,compare_scale",
        2,
    ),
    "hk_financial_indicator_em": (
        "live_custom",
        "hk_financial_indicator_live.json",
        "annual,period",
        2,
    ),
    "hk_financial_report_em": (
        "live_report",
        "hk_financial_report_live.json",
        "balance_annual,balance_period,income_annual,income_period,cashflow_annual,cashflow_period",
        2,
    ),
    "hk_famous_spot_em": (
        "live_custom",
        "hk_famous_spot_live.json",
        "famous",
        2,
    ),
    "stock_ab_comparison_em": (
        "live_custom",
        "stock_ab_comparison_live.json",
        "ab_comparison",
        2,
    ),
    "stock_ah_spot_em": (
        "live_custom",
        "stock_ah_spot_live.json",
        "ah_spot",
        2,
    ),
    "stock_b_spot_em": (
        "live_custom",
        "stock_b_spot_live.json",
        "b_spot",
        2,
    ),
    "stock_a_stop_em": (
        "live_custom",
        "stock_a_stop_live.json",
        "a_stop",
        2,
    ),
    "us_stock_kline_em": (
        "live_custom",
        "us_stock_kline_live.json",
        "nvda_daily_qfq",
        2,
    ),
    "us_stock_min_em": (
        "live_custom",
        "us_stock_min_live.json",
        "tsla_5d",
        2,
    ),
    "us_financial_indicator_em": (
        "live_custom",
        "us_financial_indicator_live.json",
        "annual,single,cumulative",
        2,
    ),
    "us_financial_report_em": (
        "live_custom",
        "us_financial_report_live.json",
        "balance_annual,balance_single,balance_cumulative,"
        "income_annual,income_single,income_cumulative,"
        "cashflow_annual,cashflow_single,cashflow_cumulative",
        2,
    ),
    "us_stock_spot_em": (
        "live_custom",
        "us_stock_spot_live.json",
        "all",
        2,
    ),
    "us_famous_spot_em": (
        "live_custom",
        "us_famous_spot_live.json",
        "tech,finance,medical_food,media,auto_energy,manufacturing_retail",
        2,
    ),
    "us_pink_spot_em": (
        "live_custom",
        "us_pink_spot_live.json",
        "all",
        2,
    ),
    "stock_news_em": (
        "live_custom",
        "stock_news_live.json",
        "news_breakfast,news_global,news_stock",
        2,
    ),
    "stock_analyst_em": (
        "live_custom",
        "stock_analyst_live.json",
        "analyst_rank,analyst_latest,analyst_history,analyst_index",
        2,
    ),
    "pledge_data_em": ("replay", "unified_reports_comprehensive.json", "pledge_ratio_code", 1),
    "stock_issuance_em": (
        "live_report",
        "stock_issuance_events.json",
        "issuance_apply,issuance_apply_bj,issuance_declare,issuance_review,issuance_tutor,issuance_register,issuance_qualified,issuance_allotment,issuance_seasoned_issue",
        2,
    ),
    "stock_company_event_em": (
        "live_report",
        "stock_issuance_events.json",
        "event_calendar,event_contract,event_broker_monthly",
        2,
    ),
    "stock_goodwill_em": (
        "live_report",
        "stock_goodwill_peer.json",
        "goodwill_detail,goodwill_industry,goodwill_market,goodwill_forecast",
        2,
    ),
    "stock_peer_comparison_em": (
        "live_report",
        "stock_goodwill_peer.json",
        "peer_dupont,peer_growth,peer_scale,peer_valuation",
        2,
    ),
    "stock_connect_em": ("replay", "unified_reports_comprehensive.json", "connect_individual_a", 1),
    "stock_hsgt_fund_min_em": ("live_report", "stock_hsgt_fund_min.json", "south", 2),
    "stock_hsgt_sh_hk_spot_em": ("live_report", "stock_hsgt_hk_spot.json", "hsgt_hk_spot", 2),
    "stock_notices_em": (
        "replay",
        "unified_reports_comprehensive.json",
        "notice_stock,notice_kcb",
        2,
    ),
    "stock_info_em": ("stock_info", "stock_get.json", "1.600519", 1),
    "stock_bid_ask_em": ("stock_bid_ask", "stock_get.json", "0.000001", 1),
    "hk_stock_list_em": ("hk_list", "clist_hk_stock.json", "", 3),
    "board_industry_list_em": ("board_list", "clist_board_industry.json", "", 2),
    "stock_kline_em": ("kline", "kline_daily.json", "day|qfq", 2),
    "board_kline_em": ("kline", "board_kline_daily.json", "day|none", 3),
    "stock_trends_em": ("trend", "trends_intraday.json", "1", 3),
    "stock_zh_a_hist_pre_min_em": ("live_report", "stock_pre_min_trends.json", "pre_min", 2),
    "stock_intraday_em": ("live_report", "stock_intraday_ticks.json", "intraday", 2),
    "stock_cyq_em": ("live_report", "stock_cyq_kline.json", "cyq", 2),
    "stock_fund_flow_em": ("fund_flow", "fund_flow_daily.json", "sz", 3),
    "board_fund_flow_em": ("board_fund_flow", "board_fund_flow_daily.json", "", 3),
    "index_list_em": ("index_list", "clist_index.json", "", 3),
    "fund_list_em": ("fund_list", "clist_fund.json", "", 3),
    "board_constituent_em": ("quote_page", "clist_board.json", "f62", 2),
    "board_constituent_full_em": (
        "live_custom",
        "board_constituent_full_live.json",
        "board_constituent_full",
        2,
    ),
    "board_list_full_em": (
        "live_custom",
        "board_list_full_live.json",
        "board_list_concept,board_list_industry",
        2,
    ),
    "stock_list_full_em": ("live_custom", "stock_list_full_live.json", "stock_list_full", 2),
    "hk_stock_list_full_em": (
        "live_custom",
        "hk_stock_list_full_live.json",
        "hk_stock_list_full",
        2,
    ),
    "board_spot_em": ("live_custom", "board_spot_live.json", "board_spot", 1),
    "stock_list_em": ("quote_page", "clist_board.json", "", 2),
    "stock_list_all_em": ("quote_page", "clist_board.json", "", 2),
    "board_changes_em": ("board_changes", "push2ex_changes.json", "", 2),
    "stock_changes_em": ("stock_changes", "push2ex_changes.json", "big_buy", 2),
    "stock_limit_pool_em": ("limit_pool", "push2ex_limit_pool.json", "limit_up", 2),
    "billboard_detail_em": (
        "report",
        "datacenter_billboard.json",
        "BILLBOARD_DETAIL|detail_page",
        2,
    ),
    "billboard_stock_stats_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_STOCK_STATS|stock_stats",
        2,
    ),
    "billboard_institution_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_INSTITUTION|institution_two_reasons",
        2,
    ),
    "billboard_institution_stats_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_INSTITUTION_STATS|institution_stats",
        2,
    ),
    "billboard_branch_active_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_BRANCH_ACTIVE|branch_active_same_code",
        2,
    ),
    "billboard_branch_rank_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_BRANCH_RANK|branch_rank",
        2,
    ),
    "billboard_branch_stats_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_BRANCH_STATS|branch_stats",
        2,
    ),
    "billboard_branch_trades_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_BRANCH_TRADES|branch_trades",
        1,
    ),
    "billboard_stock_dates_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_STOCK_DATES|stock_dates",
        2,
    ),
    "billboard_stock_em": (
        "report",
        "datacenter_billboard_reports.json",
        "BILLBOARD_STOCK_SIDES/buy|stock_buy_two_reasons",
        2,
    ),
    "block_trade_market_daily_em": (
        "report",
        "datacenter_block_trade.json",
        "BLOCK_TRADE_MARKET_DAILY|market_daily",
        2,
    ),
    "block_trade_detail_em": (
        "live_report",
        "corporate_actions.json",
        "block_trade_detail,block_trade_bshare,block_trade_fund,block_trade_bond",
        2,
    ),
    "stock_valuation_em": (
        "live_report",
        "corporate_actions.json",
        "valuation,valuation_bounded",
        2,
    ),
    "stock_dividend_em": (
        "live_report",
        "corporate_actions.json",
        "dividend_report,dividend_detail",
        2,
    ),
    "stock_repurchase_em": (
        "live_report",
        "corporate_actions.json",
        "repurchase,repurchase_filtered",
        2,
    ),
    "stock_restricted_release_em": (
        "live_report",
        "corporate_actions.json",
        "restricted_summary,restricted_detail,restricted_queue,restricted_stockholders",
        2,
    ),
    "stock_suspension_em": ("live_report", "corporate_actions.json", "suspension", 2),
    "block_trade_stock_daily_em": (
        "report",
        "datacenter_block_trade.json",
        "BLOCK_TRADE_STOCK_DAILY|stock_daily",
        2,
    ),
    "block_trade_stock_stats_em": (
        "report",
        "datacenter_block_trade.json",
        "BLOCK_TRADE_STOCK_STATS|stock_stats",
        2,
    ),
    "block_trade_branch_active_em": (
        "report",
        "datacenter_block_trade.json",
        "BLOCK_TRADE_BRANCH_ACTIVE|branch_active",
        2,
    ),
    "block_trade_branch_rank_em": (
        "report",
        "datacenter_block_trade.json",
        "BLOCK_TRADE_BRANCH_RANK|branch_rank",
        2,
    ),
    "earnings_report_em": (
        "report",
        "datacenter_financials.json",
        "EARNINGS_REPORT|report",
        2,
    ),
    "earnings_express_em": (
        "report",
        "datacenter_financials.json",
        "EARNINGS_EXPRESS|express",
        1,
    ),
    "earnings_forecast_em": (
        "report",
        "datacenter_financials.json",
        "EARNINGS_FORECAST|forecast",
        2,
    ),
    "earnings_schedule_em": (
        "report",
        "datacenter_financials.json",
        "EARNINGS_SCHEDULE|schedule",
        2,
    ),
    "balance_sheet_em": (
        "report",
        "datacenter_financials.json",
        "BALANCE_SHEET|balance",
        1,
    ),
    "cash_flow_statement_em": (
        "report",
        "datacenter_financials.json",
        "CASH_FLOW_STATEMENT|cash_flow",
        1,
    ),
    "income_statement_em": (
        "report",
        "datacenter_financials.json",
        "INCOME_STATEMENT|income",
        1,
    ),
}


class _ReplayClient:
    """按 fixture 中记录的请求与响应重放，用于离线生成数据示例。"""

    def __init__(self, case: dict[str, Any]) -> None:
        self.calls = case["calls"]
        self.sent = 0

    def get_text(self, url, params, _headers, validator, *, read_timeout=None) -> str:
        expected = self.calls[self.sent]
        self.sent += 1
        if url != expected["url"] or params != expected["params"]:
            raise ValueError("样例请求与 fixture 记录不一致")
        body = json.dumps(expected["payload"], ensure_ascii=False)
        if not validator(body):
            raise ValueError("样例响应未通过协议校验")
        return body


def _sample_request(name: str, query: dict[str, Any]):
    if name == "shareholder_data_em":
        return shareholder_request(ShareholderQuery(**query))
    if name == "pledge_data_em":
        return pledge_request(PledgeQuery(**query))
    if name == "stock_issuance_em":
        return stock_issuance_request(StockIssuanceQuery(**query))
    if name == "stock_company_event_em":
        return stock_company_event_request(StockCompanyEventQuery(**query))
    if name == "stock_goodwill_em":
        return stock_goodwill_request(StockGoodwillQuery(**query))
    if name == "stock_peer_comparison_em":
        return stock_peer_comparison_request(StockPeerComparisonQuery(**query))
    if name == "stock_connect_em":
        return stock_connect_request(StockConnectQuery(**query))
    return stock_notice_request(StockNoticeQuery(**query))


def _docstring(path: Path) -> str:
    module = ast.parse(path.read_text(encoding="utf-8"))
    first = module.body[0] if module.body else None
    match first:
        case ast.Expr(value=ast.Constant(value=str() as text)):
            return text
    raise ValueError(f"{path} 缺少模块 docstring")


def provenance(path: Path, name: str | None = None) -> dict[str, str]:
    """读取模块 docstring 末尾的四行头；同模块多接口按接口覆盖。"""
    lines = [line.strip() for line in _docstring(path).splitlines() if line.strip()]
    block = lines[-len(_HEADER_PREFIXES) :]
    if len(block) != len(_HEADER_PREFIXES):
        raise ValueError(f"{path} 的 docstring 过短，缺少溯源四行头")
    found: dict[str, str] = {}
    for line, prefix in zip(block, _HEADER_PREFIXES, strict=True):
        if not line.startswith(prefix):
            raise ValueError(f"{path} 的 docstring 未以四行头收尾：{prefix}")
        found[prefix.rstrip("：")] = line.removeprefix(prefix).split("（", 1)[0].strip()
    if name is not None:
        found.update(_PROVENANCE_OVERRIDES.get(name, {}))
    return found


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def _display(path: Path) -> str:
    try:
        return path.relative_to(_REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def _query_name(info: dict[str, Any]) -> str:
    example = str(info.get("example") or "")
    match = _QUERY_RE.search(example)
    if match:
        return match.group(1)
    match = re.search(r"(\w+Query)\(", example)
    return match.group(1) if match else ""


def render_targets(meta: dict[str, str]) -> list[str]:
    """由溯源四行头渲染目标地址列表。"""
    return [f"- <{url}>" for url in meta["目标地址"].split()]


def render_input_table(info: dict[str, Any]) -> list[str]:
    rows = [
        "| 名称 | 类型 | 必填 | 默认值 | 描述 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in info["inputs"]:
        required = "是" if item["required"] else "否"
        rows.append(
            f"| `{_cell(item['name'])}` | `{_cell(item['type'])}` | {required} | "
            f"`{_cell(item['default'])}` | {_cell(item['desc'])} |"
        )
    return rows


def render_input_block(info: dict[str, Any]) -> list[str]:
    if info["inputs"]:
        return render_input_table(info)
    return ["无参数（本接口不提供业务筛选参数，保留查询句柄以与其他接口签名一致）。"]


def _field_desc(item: dict[str, Any]) -> str:
    desc = _cell(item["desc"])
    source = _cell(item.get("source") or "")
    if source and source not in desc:
        return f"{desc}（`{source}`）"
    return desc


def _classic_rows(fields: Any, compact: bool = False) -> list[str]:
    if compact:
        rows = ["| 名称 | 类型 | 描述 |", "| --- | --- | --- |"]
        rows.extend(
            f"| `{_cell(item['name'])}` | `{_cell(item['type'])}` | {_field_desc(item)} |"
            for item in fields
        )
        return rows
    if any(item.get("scope") for item in fields):
        rows = ["| 名称 | 类型 | 单位 | 适用股池 | 描述 |", "| --- | --- | --- | --- | --- |"]
        rows.extend(
            f"| `{_cell(item['name'])}` | `{_cell(item['type'])}` | {_cell(item['unit'])} | "
            f"{_cell(item.get('scope') or '')} | {_field_desc(item)} |"
            for item in fields
        )
        return rows
    rows = ["| 名称 | 类型 | 单位 | 描述 |", "| --- | --- | --- | --- |"]
    rows.extend(
        f"| `{_cell(item['name'])}` | `{_cell(item['type'])}` | "
        f"{_cell(item['unit'])} | {_field_desc(item)} |"
        for item in fields
    )
    return rows


def _item_type(container_fields: Any) -> str:
    for item in container_fields:
        if item["name"] == "items":
            match = re.search(r"tuple\[(\w+)", str(item["type"]))
            if match:
                return match.group(1)
    raise ValueError("container_fields 缺少 items 字段")


def render_output_table(info: dict[str, Any], unified: bool) -> list[str]:
    """渲染输出参数表；统一查询接口的页模型按模板使用三列。"""
    if unified:
        rows = ["| 名称 | 类型 | 描述 |", "| --- | --- | --- |"]
        rows.extend(
            f"| `{_cell(item['name'])}` | `{_cell(item['type'])}` | {_field_desc(item)} |"
            for item in info["outputs"]
        )
        return rows
    return _classic_rows(info["outputs"])


def render_output_block(info: dict[str, Any], unified: bool) -> list[str]:
    """渲染输出章节：有 container_fields 时先页模型、再条目字段。"""
    container = info.get("container_fields") or ()
    if not container:
        return render_output_table(info, unified)
    return [
        *_classic_rows(container, compact=bool(info.get("compact_container"))),
        "",
        f"`{_item_type(container)}` 字段：",
        "",
        *_classic_rows(info["outputs"]),
    ]


_LIVE_QUERY_TYPES = {
    "institution_research_em": "InstitutionResearchQuery",
    "fund_holdings_em": "FundHoldingsQuery",
    "shareholder_behavior_em": "ShareholderBehaviorQuery",
    "stock_financial_indicator_em": "StockFinancialIndicatorQuery",
    "stock_balance_sheet_em": "StockBalanceSheetQuery",
    "stock_income_statement_em": "StockIncomeStatementQuery",
    "stock_cash_flow_statement_em": "StockCashFlowStatementQuery",
    "stock_share_structure_em": "StockShareStructureQuery",
    "stock_business_composition_em": "StockBusinessCompositionQuery",
    "stock_profit_forecast_em": "StockProfitForecastQuery",
    "stock_research_report_em": "StockResearchReportQuery",
    "stock_fund_flow_individual_rank_em": "StockFundFlowRankQuery",
    "stock_fund_flow_main_em": "StockMainFundFlowQuery",
    "index_fund_flow_em": "IndexFundFlowQuery",
    "board_fund_flow_rank_em": "BoardFundFlowRankQuery",
    "board_fund_flow_component_em": "BoardFundFlowComponentQuery",
    "stock_valuation_em": "StockValuationQuery",
    "stock_dividend_em": "StockDividendQuery",
    "stock_repurchase_em": "StockRepurchaseQuery",
    "stock_restricted_release_em": "StockRestrictedReleaseQuery",
    "stock_suspension_em": "StockSuspensionQuery",
    "block_trade_detail_em": "BlockTradeDetailQuery",
    "stock_issuance_em": "StockIssuanceQuery",
    "stock_company_event_em": "StockCompanyEventQuery",
    "stock_goodwill_em": "StockGoodwillQuery",
    "stock_peer_comparison_em": "StockPeerComparisonQuery",
    "stock_account_em": "StockAccountQuery",
    "stock_comment_em": "StockCommentQuery",
    "stock_ab_comparison_em": "StockAbComparisonQuery",
    "stock_ah_spot_em": "StockAhSpotQuery",
    "stock_b_spot_em": "StockBSpotQuery",
    "stock_a_stop_em": "StockAStopQuery",
    "us_stock_kline_em": "UsKlineQuery",
    "us_stock_min_em": "UsMinuteQuery",
    "us_financial_indicator_em": "UsFinancialIndicatorQuery",
    "us_financial_report_em": "UsFinancialReportQuery",
    "us_stock_spot_em": "UsStockSpotQuery",
    "us_famous_spot_em": "UsFamousSpotQuery",
    "us_pink_spot_em": "UsPinkSpotQuery",
    "stock_hot_rank_em": "StockHotRankQuery",
    "hk_hot_rank_em": "HkHotRankQuery",
    "hk_profile_em": "HkProfileQuery",
    "hk_comparison_em": "HkComparisonQuery",
    "hk_financial_indicator_em": "HkFinancialIndicatorQuery",
    "hk_financial_report_em": "HkFinancialReportQuery",
    "hk_famous_spot_em": "HkFamousSpotQuery",
    "stock_news_em": "StockNewsQuery",
    "stock_analyst_em": "StockAnalystQuery",
    "stock_zh_a_hist_pre_min_em": "PreMinTrendQuery",
    "stock_intraday_em": "IntradayQuery",
    "stock_cyq_em": "ChipDistributionQuery",
    "stock_hsgt_fund_min_em": "HsgtFundMinQuery",
    "stock_hsgt_sh_hk_spot_em": "HsgtHkSpotQuery",
    "shareholder_data_em": "ShareholderQuery",
    "shareholder_top10_em": "ShareholderTop10Query",
    "stock_notices_em": "StockNoticeQuery",
}


# 展示沿用 K 线文档：简短调用、每条记录一行、完整中文表格。
_SAMPLE_TITLES = {
    "board_constituent_full": "板块成分股完整行情（BK0438）",
    "stock_list_full": "A 股全字段实时列表（all）",
    "hk_stock_list_full": "港股全字段实时列表（all）",
    "board_list_concept": "概念板块列表完整列（concept）",
    "board_list_industry": "行业板块列表完整列（industry）",
    "board_spot": "单板块实时指标（BK0438）",
    "research_detail": "机构调研明细（detail）",
    "research_statistics": "机构调研统计（statistics）",
    "fund_market": "机构投资者持仓汇总（market）",
    "fund_detail": "单只基金持仓明细（fund_detail）",
    "shareholder_free_analysis": "十大流通股东持股分析（free_analysis）",
    "shareholder_free_change": "十大流通股东持股变动统计（free_change）",
    "shareholder_free_statistics": "十大流通股东持股统计（free_statistics）",
    "shareholder_free_teamwork": "十大流通股东协同（free_teamwork）",
    "shareholder_meeting": "股东大会（meeting）",
    "shareholder_executive_change": "股东增减持（executive_change）",
    "shareholder_action_in_concert": "一致行动人（action_in_concert）",
    "shareholder_management_detail": "董监高持股变动明细（management_detail）",
    "shareholder_management_person": "人员持股变动明细（management_person）",
    "shareholder_count": "全市场股东户数（count）",
    "shareholder_count_history": "个股股东户数全历史（count_history）",
    "top_holding": "十大股东（holding）",
    "top_free_holding": "十大流通股东（free_holding）",
    "financial_indicator_report": "按报告期主要财务指标（report）",
    "financial_indicator_quarterly": "按单季度主要财务指标（quarterly）",
    "balance_report": "完整资产负债表（report）",
    "balance_yearly": "完整资产负债表（yearly）",
    "income_report": "完整利润表（report）",
    "income_yearly": "完整利润表（yearly）",
    "income_quarterly": "完整利润表（quarterly）",
    "cashflow_report": "完整现金流量表（report）",
    "cashflow_yearly": "完整现金流量表（yearly）",
    "cashflow_quarterly": "完整现金流量表（quarterly，旧版单季接口）",
    "share_structure": "股本结构",
    "business_composition": "主营构成",
    "profit_forecast": "分析师盈利预测（profit_forecast）",
    "research_report": "个股研报（research_report）",
    "individual_rank": "个股资金流排行（individual_rank）",
    "main_rank": "主力净流入排名（main_rank）",
    "market_history": "沪深大盘历史资金流（market_history）",
    "sector_rank": "板块资金流排行（sector_rank）",
    "sector_summary": "板块成分股资金流（sector_summary）",
    "valuation_bounded": "指定交易日区间估值",
    "repurchase_filtered": "按代码、公告日和进度筛选回购",
    "block_trade_bshare": "B 股大宗交易（bshare）",
    "block_trade_fund": "基金大宗交易（fund）",
    "block_trade_bond": "债券大宗交易（bond）",
    "valuation": "历史估值",
    "dividend_report": "市场分红方案（report）",
    "dividend_detail": "个股历史分红（detail）",
    "repurchase": "回购计划",
    "restricted_summary": "市场解禁汇总（summary）",
    "restricted_detail": "市场解禁明细（detail）",
    "restricted_queue": "个股解禁批次（queue）",
    "restricted_stockholders": "解禁股东（stockholders）",
    "suspension": "停复牌",
    "block_trade_detail": "大宗交易",
    "issuance_apply": "新股申购与打新收益率（apply）",
    "issuance_apply_bj": "北交所新股申购（apply，北交所分支）",
    "issuance_declare": "首发申报企业（declare）",
    "issuance_review": "新股上会信息（review）",
    "issuance_tutor": "IPO 辅导信息（tutor）",
    "issuance_register": "IPO 审核信息（register）",
    "issuance_qualified": "注册制达标企业（qualified）",
    "issuance_allotment": "配股（allotment）",
    "issuance_seasoned_issue": "增发（seasoned_issue）",
    "event_calendar": "公司动态（calendar）",
    "event_contract": "重大合同（major_contract）",
    "event_broker_monthly": "券商业绩月报（broker_monthly）",
    "goodwill_detail": "个股商誉明细（detail）",
    "goodwill_industry": "行业商誉（industry）",
    "goodwill_market": "商誉市场概况（market）",
    "goodwill_forecast": "商誉减值预期（forecast）",
    "peer_dupont": "杜邦分析比较（dupont）",
    "peer_growth": "成长性比较（growth）",
    "peer_scale": "规模比较（scale）",
    "peer_valuation": "估值比较（valuation）",
    "notice_stock": "A 股公告（ann_type=A）",
    "notice_kcb": "科创板公告（ann_type=KCB）",
    "account_stock": "股票账户统计（stock_account）",
    "account_margin": "两融账户统计（margin_account）",
    "pre_min": "含盘前集合竞价分钟的当日分时（pre_min）",
    "intraday": "当日逐笔成交（intraday）",
    "cyq": "筹码分布（cyq）",
    "south": "南向资金分时（south）",
    "north": "北向资金分时（north）",
    "hsgt_hk_spot": "港股通（沪>港）标的行情",
    "market": "千股千评市场横截面（market）",
    "desire": "市场参与意愿（desire）",
    "focus": "用户关注指数（focus）",
    "score": "历史评分（score）",
    "institution": "机构参与度（institution）",
    "rank": "人气榜（rank）",
    "up": "飙升榜（up）",
    "history": "历史趋势（history）",
    "security": "证券资料（security）",
    "company": "公司资料（company）",
    "dividend": "分红派息（dividend）",
    "indicator": "最新指标（indicator）",
    "compare_growth": "成长性比较（growth）",
    "compare_valuation": "估值比较（valuation）",
    "compare_scale": "规模比较（scale）",
    "annual": "年度指标（annual）",
    "period": "全部报告期指标（period）",
    "balance_annual": "资产负债表-年度（balance_annual）",
    "balance_period": "资产负债表-报告期（balance_period）",
    "income_annual": "利润表-年度（income_annual）",
    "income_period": "利润表-报告期（income_period）",
    "cashflow_annual": "现金流量表-年度（cashflow_annual）",
    "cashflow_period": "现金流量表-报告期（cashflow_period）",
    "famous": "知名港股（famous）",
    "ab_comparison": "全部 AB 股比价（ab_comparison）",
    "ah_spot": "全部 AH 股比价（ah_spot）",
    "b_spot": "全部沪深 B 股行情（b_spot）",
    "a_stop": "两网及退市当前板块行情（a_stop）",
    "nvda_daily_qfq": "NVDA 日线前复权窗口（nvda_daily_qfq）",
    "tsla_5d": "TSLA 最近 5 个交易日分钟（tsla_5d）",
    "single": "单季报指标（single）",
    "cumulative": "累计季报指标（cumulative）",
    "balance_single": "资产负债表-单季报（balance_single）",
    "balance_cumulative": "资产负债表-累计季报（balance_cumulative）",
    "income_single": "利润表-单季报（income_single）",
    "income_cumulative": "利润表-累计季报（income_cumulative）",
    "cashflow_single": "现金流量表-单季报（cashflow_single）",
    "cashflow_cumulative": "现金流量表-累计季报（cashflow_cumulative）",
    "tech": "知名美股-科技类（tech）",
    "finance": "知名美股-金融类（finance）",
    "medical_food": "知名美股-医药食品类（medical_food）",
    "media": "知名美股-媒体类（media）",
    "auto_energy": "知名美股-汽车能源类（auto_energy）",
    "manufacturing_retail": "知名美股-制造零售类（manufacturing_retail）",
    "all": "全部记录（all）",
    "profile": "粉丝特征（profile）",
    "realtime": "实时变动（realtime）",
    "latest": "最新排名（latest）",
    "relate": "相关股票（relate）",
    "keyword": "热门关键词（keyword）",
    "news_breakfast": "财经早餐（breakfast）",
    "news_global": "全球财经快讯（global）",
    "news_stock": "个股新闻（stock）",
    "analyst_rank": "分析师年度排行（rank）",
    "analyst_latest": "最新跟踪成分股（latest）",
    "analyst_history": "历史跟踪成分股（history）",
    "analyst_index": "历史指数（index）",
}
_SAMPLE_FRAME_WIDTH = 160  # pandas 分栏提示，保留全部字段，不作为字段数或行宽的验收上限。
_MULTI_DATASET_SAMPLE_NAMES = {
    "institution_research_em",
    "fund_holdings_em",
    "shareholder_behavior_em",
    "stock_issuance_em",
    "stock_company_event_em",
    "stock_goodwill_em",
    "stock_peer_comparison_em",
    "stock_account_em",
    "stock_comment_em",
    "stock_hot_rank_em",
    "stock_news_em",
    "stock_analyst_em",
    "hk_hot_rank_em",
    "hk_profile_em",
}
_MULTI_DATASET_PRINT_ALL_NAMES = {
    "institution_research_em",
    "fund_holdings_em",
    "shareholder_behavior_em",
    "stock_issuance_em",
    "stock_company_event_em",
    "stock_goodwill_em",
    "stock_peer_comparison_em",
    "stock_account_em",
    "stock_comment_em",
    "stock_hot_rank_em",
}


def _sample_title(key: str) -> str:
    if key not in _SAMPLE_TITLES or not _SAMPLE_TITLES[key]:
        raise ValueError(f"{key}: 缺少数据示例中文分组标题")
    return _SAMPLE_TITLES[key]


def _sample_case(data: dict[str, Any], key: str, kind: str) -> dict[str, Any]:
    if kind == "live_fund_flow":
        cases = data.get("cases")
        if not isinstance(cases, list):
            raise ValueError("资金流样例 fixture 缺少 cases 列表")
        for case in cases:
            if isinstance(case, dict) and case.get("name") == key:
                return case
        raise ValueError(f"资金流样例 fixture 缺少案例 {key!r}")
    sample = data.get(key)
    if not isinstance(sample, dict):
        raise ValueError(f"在线样例 fixture 缺少案例 {key!r}")
    return sample


@cache
def _format_python_example(code: str) -> tuple[str, ...]:
    """复用 CI 的格式器，避免生成文档后又被 Ruff 改写。"""
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "format", "--stdin-filename", "example.py", "-"],
        input=code,
        text=True,
        capture_output=True,
        check=True,
        cwd=_REPO_ROOT,
    )
    return tuple(result.stdout.rstrip().splitlines())


def _live_example(info: dict[str, Any], *, dataframe: bool) -> list[str] | None:
    """复用接口的默认输出，不让调用者为文档排版手写选列和改名。"""
    name = info["name"]
    spec = _SAMPLE_SPECS.get(name)
    if spec is None:
        return None
    # replay 样例同样复用统一调用式，但只在多 dataset 时接管示例，单 dataset 继续用登记示例。
    if spec[0] == "replay" and "," not in spec[2]:
        return None
    if spec[0] not in {"live_report", "live_research", "live_fund_flow", "replay"}:
        return None
    _, fixture, keys, rows = spec
    data = json.loads((_FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    query_type = _LIVE_QUERY_TYPES[name]
    # replay 样例的 query 由采集脚本整份 asdict 记录，含与默认值相同的项；示例只保留非默认参数。
    defaults = (
        {
            field.name: field.default
            for field in dataclass_fields(getattr(query_models, query_type))
            if field.default is not MISSING
        }
        if spec[0] == "replay"
        else {}
    )
    function = info["dataframe_variant"] if dataframe else name
    lines = [f"from em import {function}", f"from em.domain.queries import {query_type}"]
    multiple = "," in keys
    for index, key in enumerate(keys.split(",")):
        if spec[0] == "replay":
            query = {
                field: value
                for field, value in data["cases"][key]["query"].items()
                if value is not None and value != defaults.get(field)
            }
        else:
            sample = _sample_case(data, key, spec[0])
            query = dict(sample["query"])
            if name == "index_fund_flow_em" and isinstance(query.get("indices"), list):
                query["indices"] = tuple(query["indices"])
        args = ", ".join(
            f"{param}={value!r}" for param, value in query.items() if value is not None
        )
        call = f"{function}({query_type}({args}))"
        lines.append("")
        if multiple:
            if index:
                lines.append("print()")
            lines.append(f"print({_sample_title(key)!r})")
        if name in _SERIES_LIVE_NAMES:
            if dataframe:
                lines.extend(
                    [
                        f"df = {call}",
                        f'print(df.head({rows}).to_string(na_rep="None", line_width={_SAMPLE_FRAME_WIDTH}))',
                    ]
                )
            else:
                total = "page.total" if name == "stock_hsgt_sh_hk_spot_em" else "len(page.items)"
                lines.extend(
                    [
                        f"page = {call}",
                        f'print(f"total: {{{total}}}")',
                        f"for item in page.items[:{rows}]:",
                        "    print(item)",
                    ]
                )
            continue
        if dataframe:
            if name == "stock_notices_em":
                lines.extend(
                    [
                        f"df = {call}",
                        f'print(df.head({rows}).to_string(na_rep="None", line_width={_SAMPLE_FRAME_WIDTH}))',
                    ]
                )
                continue
            if name in _MULTI_DATASET_SAMPLE_NAMES:
                display = (
                    'df.to_string(na_rep="None")'
                    if name in _MULTI_DATASET_PRINT_ALL_NAMES
                    else f'df.head({rows}).to_string(na_rep="None")'
                )
                lines.extend([f"df = {call}", f"print({display})"])
            elif spec[0] in {"live_research", "live_fund_flow"}:
                tail = name == "index_fund_flow_em"
                selection = f"df.tail({rows})" if tail else f"df.head({rows})"
                lines.extend(
                    [
                        f"df = {call}",
                        f'print({selection}.to_string(na_rep="None", line_width={_SAMPLE_FRAME_WIDTH}))',
                    ]
                )
            else:
                lines.extend(
                    [
                        f"df = {call}",
                        f'print(df.head({rows}).to_string(na_rep="None", line_width={_SAMPLE_FRAME_WIDTH}))',
                    ]
                )
        else:
            if name == "stock_notices_em":
                lines.extend(
                    [
                        f"page = {call}",
                        f"for notice in page.items[:{rows}]:",
                        "    print(notice.notice_date, notice.title, notice.url)",
                    ]
                )
                continue
            if name in _MULTI_DATASET_PRINT_ALL_NAMES:
                items = "page.items"
            elif name in _MULTI_DATASET_SAMPLE_NAMES:
                items = f"page.items[:{rows}]"
            elif name == "index_fund_flow_em":
                items = f"page.items[-{rows}:]"
            else:
                items = f"page.items[:{rows}]"
            lines.extend(
                [
                    f"page = {call}",
                    'print(f"total: {page.total}")',
                    f"for item in {items}:",
                ]
            )
            expression = "item.as_dict()" if name != "block_trade_detail_em" else "item"
            lines.append(f"    print({expression})")
    return list(_format_python_example("\n".join(lines)))


def render_domain_example(info: dict[str, Any]) -> list[str]:
    return _live_example(info, dataframe=False) or str(info["example"]).split("\n")


def render_dataframe_example(info: dict[str, Any]) -> list[str]:
    """由领域模型示例复用完整调用表达式，渲染 DataFrame 示例。"""
    variant = info.get("dataframe_variant")
    if not variant:
        return ["# 本接口没有 DataFrame 版本。"]
    live = _live_example(info, dataframe=True)
    if live:
        return live
    name = str(info["name"])
    example = str(info["example"])
    start = example.find(f"{name}(")
    if start < 0:
        raise ValueError(f"接口 {name} 的示例中没有可复用的调用")
    depth = 0
    for index in range(start, len(example)):
        if example[index] == "(":
            depth += 1
        elif example[index] == ")":
            depth -= 1
            if depth == 0:
                call = example[start : index + 1]
                break
    else:
        raise ValueError(f"接口 {name} 的示例调用括号不完整")
    lines = [f"from em import {variant}"]
    query = _query_name(info)
    if "from em.domain.queries import" in example and query and query in call:
        lines.append(f"from em.domain.queries import {query}")
    lines.extend(["", *("df = " + variant + call[len(name) :]).split("\n")])
    return lines


def _paging_line(name: str) -> str | None:
    """由 catalog 分页契约渲染标准限量说明；未登记或按 dataset 分页时返回 None。"""
    from em.application.catalog import paging_spec

    spec = paging_spec(name)
    if spec is None or spec.mode == "per_dataset":
        return None
    if spec.mode == "single_call":
        return "单次调用返回全部结果，无分页。"
    if spec.default_size and spec.max_size and spec.default_size != spec.max_size:
        tail = "默认自动翻页" if spec.automatic else "单页取数，调用方自行翻页"
        return f"默认 {spec.default_size} 条/页；上游单页上限 {spec.max_size}；{tail}。"
    size = spec.default_size or spec.max_size
    tail = "默认自动翻页" if spec.automatic else "单页取数，调用方自行翻页"
    return f"每页 {size} 条；{tail}。"


def build_doc(info: dict[str, Any], module: Path) -> str:
    """按 catalog、模块溯源和固定响应样例生成一份文档草稿。"""
    name = str(info["name"])
    meta = provenance(module, name)
    if name not in _SAMPLE_SPECS:
        raise ValueError(f"{name}: 缺少真实上游响应 fixture，拒绝生成数据示例")
    domain_sample, dataframe_sample = _generate_sample(name)
    df_variant = info.get("dataframe_variant")
    query = _query_name(info)
    unified = bool(DATASETS.get(name))
    lines = [
        "<!-- 本文件由 tools/gen_interface_doc.py 生成骨架：请补全 TODO 后按手工文档审查。 -->",
        "",
        f"> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`{module.relative_to(_REPO_ROOT).as_posix()}`",
        "",
        f"# {info['desc']}",
        "",
        "## 接口名称",
        "",
        f"`{name}`" + (f" / `{df_variant}`" if df_variant else "") + f"：{info['desc']}",
        "",
        "## 目标地址",
        "",
        *render_targets(meta),
        "",
        "## 描述",
        "",
        "TODO：补数据来源、上游报表、返回模型、翻页行为和已知差异。",
        "",
        "## 限量 / 参数规则",
        "",
        _paging_line(name) or meta["限量"],
        "",
        f"## 输入参数 `{query}`" if query else "## 输入参数",
        "",
        *render_input_block(info),
        "",
        "## 输出参数",
        "",
        *render_output_block(info, unified),
        "",
        "## DataFrame 列",
        "",
        "TODO：补中文列名、顺序和空结果列行为。",
        "",
        "## 接口示例（领域模型）",
        "",
        "```python",
        *render_domain_example(info),
        "```",
        "",
        "## 数据示例（领域模型）",
        "",
        *render_sample_note(name),
        "",
        "```text",
        *domain_sample,
        "```",
        "",
        "## 接口示例（DataFrame）",
        "",
        "```python",
        *render_dataframe_example(info),
        "```",
        "",
        "## 数据示例（DataFrame）",
        "",
        "```text",
        *dataframe_sample,
        "```",
        "",
        f"> 黄金样本：`{meta['字段样本']}` ｜ 最近人工校验：{meta['最近人工校验']}",
        "",
    ]
    return "\n".join(lines)


def render_field_table(dataset: Dataset) -> list[str]:
    """由 Dataset 元数据渲染四列字段表。"""
    lines = [
        "| 领域字段 | 上游列 | 单位 | 含义 |",
        "| --- | --- | --- | --- |",
    ]
    lines.extend(
        f"| `{_cell(field.name)}` | `{_cell(field.source)}` | "
        f"{_cell(field.unit)} | {_cell(field.description)} |"
        for field in dataset.fields
    )
    return lines


def _dataset_section(text: str, dataset: str) -> str | None:
    match = re.search(rf"^### {re.escape(dataset)}\n(.*?)(?=^### |^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else None


def _field_table_lines(text: str, dataset: str) -> list[str] | None:
    section = re.search(rf"^### {re.escape(dataset)}\n(.*?)(?=^##? |\Z)", text, re.M | re.S)
    if section is None:
        return None
    lines = section.group(1).splitlines()
    for index, line in enumerate(lines):
        if line.startswith("| 领域字段 |"):
            table = []
            for row in lines[index:]:
                if not row.startswith("|"):
                    break
                table.append(row.rstrip())
            return table
    return None


def sync_field_table(text: str, dataset: Dataset) -> str:
    """用 DATASETS 元数据替换文档中某个 dataset 的字段表。"""
    pattern = re.compile(
        rf"(^### {re.escape(dataset.name)}\n(?:.*?)^\| 领域字段 \|[^\n]*\n(?:\|[^\n]*\n)*)",
        re.M | re.S,
    )
    match = pattern.search(text)
    if match is None:
        raise ValueError(f"找不到 dataset {dataset.name!r} 的字段表")
    table = "\n".join(render_field_table(dataset)) + "\n"
    body = match.group(1)
    table_start = body.index("| 领域字段 |")
    return text[: match.start()] + body[:table_start] + table + text[match.end() :]


def _section_span(text: str, heading: str) -> re.Match[str] | None:
    return re.search(rf"^(## {re.escape(heading)}[^\n]*\n)(.*?)(?=^## |\Z)", text, re.M | re.S)


def _section(text: str, heading: str) -> str | None:
    match = _section_span(text, heading)
    return match.group(2) if match else None


def _table_block(body: str) -> tuple[int, int, list[str]] | None:
    lines = body.split("\n")
    start = next((i for i, line in enumerate(lines) if line.startswith("|")), None)
    if start is None:
        return None
    end = start
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    return start, end, [line.rstrip() for line in lines[start:end]]


def _table_span(body: str) -> tuple[int, int] | None:
    """返回章节内第一张表到最后一行的范围，覆盖页模型与条目字段两张表。"""
    lines = body.split("\n")
    starts = [i for i, line in enumerate(lines) if line.startswith("|")]
    return (starts[0], starts[-1]) if starts else None


def _code_block(body: str) -> re.Match[str] | None:
    return re.search(r"```python\n(.*?)\n```", body, re.S)


def _example_span(text: str, kind: str) -> re.Match[str] | None:
    """定位领域模型或 DataFrame 示例章节，兼容存量文档的章节后缀。"""
    for match in re.finditer(r"^(## 接口示例[^\n]*\n)(.*?)(?=^## |\Z)", text, re.M | re.S):
        has_dataframe = "DataFrame" in match.group(1)
        if (kind == "DataFrame") == has_dataframe:
            return match
    return None


def _data_example_span(text: str, kind: str) -> re.Match[str] | None:
    """定位与示例一一对应的数据示例章节。"""
    for match in re.finditer(r"^(## 数据示例[^\n]*\n)(.*?)(?=^## |\Z)", text, re.M | re.S):
        has_dataframe = "DataFrame" in match.group(1)
        if (kind == "DataFrame") == has_dataframe:
            return match
    return None


def _replace_section(text: str, heading: str, lines: list[str]) -> str:
    match = _section_span(text, heading)
    if match is None:
        raise ValueError(f"找不到章节 ## {heading}")
    body = "\n" + "\n".join(lines) + "\n\n"
    return text[: match.start(2)] + body + text[match.end(2) :]


def _replace_table(text: str, heading: str, rows: list[str]) -> str:
    match = _section_span(text, heading)
    if match is None:
        raise ValueError(f"找不到章节 ## {heading}")
    body = match.group(2)
    found = _table_block(body)
    if found is None:
        raise ValueError(f"章节 ## {heading} 没有表格")
    start, end, _ = found
    lines = body.split("\n")
    new_body = "\n".join(lines[:start] + rows + lines[end:])
    return text[: match.start(2)] + new_body + text[match.end(2) :]


def _replace_output(text: str, info: dict[str, Any], unified: bool) -> str:
    match = _section_span(text, "输出参数")
    if match is None:
        raise ValueError("找不到章节 ## 输出参数")
    body = match.group(2)
    span = _table_span(body)
    if span is None:
        raise ValueError("章节 ## 输出参数 没有表格")
    lines = body.split("\n")
    new_body = "\n".join(
        lines[: span[0]] + render_output_block(info, unified) + lines[span[1] + 1 :]
    )
    return text[: match.start(2)] + new_body + text[match.end(2) :]


def _replace_example(text: str, kind: str, lines: list[str]) -> str:
    match = _example_span(text, kind)
    if match is None:
        raise ValueError(f"找不到 {kind} 示例章节")
    body = match.group(2)
    found = _code_block(body)
    if found is None:
        raise ValueError(f"{kind} 示例章节没有 python 代码块")
    new_body = body[: found.start(1)] + "\n".join(lines) + body[found.end(1) :]
    return text[: match.start(2)] + new_body + text[match.end(2) :]


_DATA_FENCE_RE = re.compile(r"```(?:text)?\n(.*?)\n```", re.S)


def _frame_text(frame: Any, **kwargs: Any) -> str:
    """空值统一显示 None，避免 pandas/numpy 按 Python 版本输出 NaN。"""
    return frame.to_string(na_rep="None", **kwargs)


def _labeled_page_sample(
    page: Any, rows: int, to_frame: Any, label: str
) -> tuple[list[str], list[str]]:
    domain = [label]
    domain.extend(repr(item) for item in page.items[:rows])
    frame = to_frame(page).head(rows).reset_index(drop=True)
    return domain, _frame_text(frame, max_cols=None, line_width=None).split("\n")


def _page_sample(page: Any, rows: int, to_frame: Any) -> tuple[list[str], list[str]]:
    return _labeled_page_sample(page, rows, to_frame, f"total: {page.total}")


def _series_sample(
    series: Any,
    rows: int,
    to_frame: Any,
    label: str,
    unit: str = "条",
    *,
    tail: bool = False,
) -> tuple[list[str], list[str]]:
    shown = series.items[-rows:] if tail else series.items[:rows]
    position = "末" if tail else "前"
    domain = [f"{label} 共 {len(series.items)} {unit}，{position} {len(shown)} 条："]
    domain.extend(repr(item) for item in shown)
    frame = to_frame(series)
    frame = frame.tail(rows) if tail else frame.head(rows)
    return domain, _frame_text(frame.reset_index(drop=True), max_cols=None, line_width=None).split(
        "\n"
    )


def _report_module(name: str) -> Any:
    path = _DOC_REGISTRY[name][0].removesuffix(".py").replace("/", ".")
    return importlib.import_module(path.removeprefix("src."))


def _report_spec(module: Any, ref: str) -> Any:
    if "/" in ref:
        attr, side = ref.split("/", 1)
        return getattr(module, attr)[side]
    return getattr(module, ref)


def _sample_timestamp(sample: dict[str, Any], provenance: dict[str, Any]) -> datetime:
    value = sample.get("captured_at", provenance.get("captured_at"))
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("在线样例采集时间不是 ISO-8601 格式") from exc
    if timestamp.tzinfo is None:
        raise ValueError("在线样例采集时间必须包含时区")
    return timestamp


@contextmanager
def _sample_clock(sample: dict[str, Any], provenance: dict[str, Any]):
    """按实际采集日重建动态默认值，避免离线文档检查随墙钟日期变化。"""
    timestamp = _sample_timestamp(sample, provenance)
    with patch("em.channels.eastmoney.datacenter.datetime", wraps=datetime) as clock:
        clock.now.return_value = timestamp
        yield


def _live_sample_request(request_builder, query, sample, provenance, key):
    with _sample_clock(sample, provenance):
        request = request_builder(query)
    resolved_date = sample.get("resolved_date")
    if not request.latest_of:
        if resolved_date is not None or sample.get("date_lookup") is not None:
            raise ValueError(f"在线样例 {key!r} 含有不适用的默认日期解析记录")
        return request
    if not isinstance(resolved_date, str) or not resolved_date:
        raise ValueError(f"在线样例 {key!r} 缺少默认日期解析记录")
    lookup = sample.get("date_lookup")
    if not isinstance(lookup, dict):
        raise ValueError(f"在线样例 {key!r} 缺少默认日期查找的上游证据")
    with _sample_clock(lookup, provenance):
        expected = request_builder(query).latest_lookup()
    if lookup.get("request") != {"url": expected.url(), "params": expected.params()}:
        raise ValueError(f"在线样例 {key!r} 的默认日期查找请求与实现不一致")
    response = lookup.get("response")
    payload = json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if hashlib.sha256(payload).hexdigest() != lookup.get("response_sha256"):
        raise ValueError(f"在线样例 {key!r} 的默认日期查找响应哈希不匹配")
    if (
        not isinstance(response, dict)
        or response.get("code") != 0
        or response.get("success") is not True
    ):
        raise ValueError(f"在线样例 {key!r} 的默认日期查找未成功")
    chunk = to_report_chunk(response, expected.mapper)
    if chunk.items != (resolved_date,):
        raise ValueError(f"在线样例 {key!r} 的默认日期与真实查找响应不一致")
    upper_bounds = re.findall(
        rf"\({re.escape(request.latest_of)}<='(\d{{4}}-\d{{2}}-\d{{2}})'\)", expected.filter
    )
    if upper_bounds and resolved_date > min(upper_bounds):
        raise ValueError(f"在线样例 {key!r} 的默认日期超过查询上限")
    return request.on_day(resolved_date)


_SERIES_LIVE_NAMES = {
    "stock_zh_a_hist_pre_min_em",
    "stock_intraday_em",
    "stock_cyq_em",
    "stock_hsgt_fund_min_em",
    "stock_hsgt_sh_hk_spot_em",
}


def _live_series_sample(
    name: str, data: dict[str, Any], keys: str, rows: int
) -> tuple[list[str], list[str]]:
    """行情 / 派生序列的在线样例：校验请求与哈希后走正式映射和转换器。"""
    query_type = getattr(query_models, _LIVE_QUERY_TYPES[name])
    request_builder = getattr(registry, f"{name.removesuffix('_em')}_request")
    domain_lines: list[str] = []
    frame_lines: list[str] = []
    for key in keys.split(","):
        sample = data.get(key)
        if not isinstance(sample, dict):
            raise ValueError(f"在线样例缺少案例 {key!r}")
        query_data = sample.get("query")
        response = sample.get("response")
        request_data = sample.get("request")
        if (
            not isinstance(query_data, dict)
            or not isinstance(response, dict)
            or not isinstance(request_data, dict)
            or not isinstance(request_data.get("params"), dict)
        ):
            raise ValueError(f"在线样例 {key!r} 缺少领域查询、上游请求或响应")
        digest = hashlib.sha256(
            json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if digest != sample.get("response_sha256"):
            raise ValueError(f"在线样例 {key!r} 的响应哈希不匹配")
        query = query_type(**query_data)
        request = request_builder(query)
        if request_data.get("url") != request.url() or request_data["params"] != request.params():
            raise ValueError(f"在线样例 {key!r} 的查询条件与实际上游请求不一致")
        if name == "stock_zh_a_hist_pre_min_em":
            series = to_trend_series(response, 1)
            to_frame = to_trend_dataframe
        elif name == "stock_intraday_em":
            series = to_intraday_series(response)
            to_frame = to_stock_intraday_dataframe
        elif name == "stock_cyq_em":
            klines = to_kline_series(response, "day", query.adjust)
            series = ChipDistributionSeries(
                code=klines.code,
                name=klines.name,
                adjust=query.adjust,
                items=calculate_chip_distribution(klines.items),
            )
            to_frame = to_stock_cyq_dataframe
        elif name == "stock_hsgt_fund_min_em":
            series = to_hsgt_fund_min_series(response, query.market)

            def to_frame(value, market=query.market):
                return to_stock_hsgt_fund_min_dataframe(value, market)
        else:
            page = to_hk_stock_list_page(response, request.params().get("fltt", "1"))
            domain, frame = _page_sample(page, rows, to_hk_stock_list_dataframe)
            heading = [_sample_title(key)] if "," in keys else []
            domain_lines.extend([*heading, *domain, ""])
            frame_lines.extend([*heading, *frame, ""])
            continue
        shown = series.items[:rows]
        domain = [f"total: {len(series.items)}", *(repr(item) for item in shown)]
        frame = to_frame(series).head(rows)
        heading = [_sample_title(key)] if "," in keys else []
        domain_lines.extend([*heading, *domain, ""])
        frame_lines.extend(
            [
                *heading,
                *(
                    line.rstrip()
                    for line in _frame_text(
                        frame.reset_index(drop=True), max_cols=None, line_width=None
                    ).splitlines()
                ),
                "",
            ]
        )
    return domain_lines[:-1], frame_lines[:-1]


def _merge_bj_sample(request: Any, sample: dict[str, Any], page: Any) -> Any:
    """把沪深报表的北交所子集并入北交所样例页，与正式接口的字段并集一致。"""
    if not isinstance(request, ApplyMergeRequest) or not request.primary_is_bj:
        return page
    merge = sample.get("merge")
    if not isinstance(merge, dict) or not isinstance(merge.get("request"), dict):
        raise ValueError("北交所样例缺少沪深报表合并证据")
    secondary = replace(request.secondary, page_size=2)
    if merge["request"] != {"url": secondary.url(), "params": secondary.params()}:
        raise ValueError("北交所样例的沪深报表请求与实现不一致")
    response = merge.get("response")
    if not isinstance(response, dict):
        raise ValueError("北交所样例缺少沪深报表响应")
    digest = hashlib.sha256(
        json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if digest != merge.get("response_sha256"):
        raise ValueError("北交所样例的沪深报表响应哈希不匹配")
    chunk = to_report_chunk(response, secondary.mapper, secondary.identity_columns)
    secondary_page = DataRecordPage(secondary.result_fields, chunk.total, chunk.items)
    return merge_apply_pages(page, secondary_page, primary_is_bj=True)


def _live_report_sample(
    name: str, data: dict[str, Any], keys: str, rows: int
) -> tuple[list[str], list[str]]:
    provenance = data.get("_provenance")
    if name == "stock_business_composition_em":
        if (
            not isinstance(provenance, dict)
            or provenance.get("source") != "EastMoney F10"
            or provenance.get("transport") != "emshare HttpClient"
            or provenance.get("capture_tool") != "manual/urllib"
            or not isinstance(provenance.get("sample_rule"), str)
            or "captured live" not in provenance["sample_rule"]
        ):
            raise ValueError("在线样例缺少可验证的上游来源记录")
    elif (
        not isinstance(provenance, dict)
        or provenance.get("source") != "EastMoney Data Center"
        or provenance.get("transport") != "emshare HttpClient and EastMoneySource"
        or provenance.get("capture_tool")
        not in {
            "tools/capture_live_interface_samples.py",
            "tools/capture_live_issuance_event_samples.py",
            "tools/capture_live_company_analysis_samples.py",
            "tools/capture_live_p2_market_samples.py",
            "tools/capture_hk_samples.py",
            "tools/capture_p3_batch4_precheck_b.py",
        }
        or not isinstance(provenance.get("sample_rule"), str)
        or "captured live" not in provenance["sample_rule"]
    ):
        raise ValueError("在线样例缺少可验证的上游来源记录")
    captured_at = provenance.get("captured_at")
    if not isinstance(captured_at, str):
        raise ValueError("在线样例缺少采集时间")
    _sample_timestamp({}, provenance)

    if name in _SERIES_LIVE_NAMES:
        return _live_series_sample(name, data, keys, rows)

    query_type_name = _LIVE_QUERY_TYPES.get(name)
    if query_type_name is None:
        raise ValueError(f"{name}: 未配置在线样例查询类型")
    query_type = getattr(query_models, query_type_name)
    request_builder = getattr(registry, f"{name.removesuffix('_em')}_request")
    domain_lines: list[str] = []
    frame_lines: list[str] = []

    for key in keys.split(","):
        sample = data.get(key)
        if not isinstance(sample, dict):
            raise ValueError(f"在线样例缺少案例 {key!r}")
        response = sample.get("response")
        request_data = sample.get("request")
        query_data = sample.get("query")
        if (
            not isinstance(response, dict)
            or not isinstance(request_data, dict)
            or not isinstance(query_data, dict)
            or not isinstance(request_data.get("params"), dict)
        ):
            raise ValueError(f"在线样例 {key!r} 缺少领域查询、上游请求或响应")
        digest_payload = json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
        digest = hashlib.sha256(digest_payload).hexdigest()
        if digest != sample.get("response_sha256"):
            raise ValueError(f"在线样例 {key!r} 的响应哈希不匹配")
        if name == "stock_business_composition_em":
            query = query_type(**query_data)
            with _sample_clock(sample, provenance):
                request = request_builder(query)
            if (
                request_data.get("url") != request.url()
                or request_data["params"] != request.params()
            ):
                raise ValueError(f"在线样例 {key!r} 的查询条件与实际上游请求不一致")
            page = parse_business_composition_page(response)
            if not page.items or page.total != len(page.items):
                raise ValueError(f"在线样例 {key!r} 未包含真实主营构成记录")
            shown = [item.as_dict() for item in page.items[:rows]]
            domain_lines.extend([f"total: {page.total}", *(repr(item) for item in shown), ""])
            frame = dataframe_module.to_stock_business_composition_dataframe(page)
            if len(frame.columns) != len(page.fields):
                raise ValueError(f"{key}: 数据示例必须保留全部返回字段")
            rendered = _frame_text(
                frame.head(rows).reset_index(drop=True),
                max_cols=None,
                max_colwidth=None,
                line_width=_SAMPLE_FRAME_WIDTH,
            )
            frame_lines.extend([*(line.rstrip() for line in rendered.splitlines()), ""])
            continue
        if key == "cashflow_quarterly":
            from em.channels.eastmoney.ashare_financial_statements.f10_statement import (
                statement_mapper,
            )
            from em.channels.eastmoney.ashare_financial_statements.f10_statement_fields import (
                TABLE_FIELDS,
            )

            mapper = statement_mapper("cashflow_quarterly")
            items = tuple(mapper(row) for row in response["data"])
            page = DataRecordPage(TABLE_FIELDS["cashflow_quarterly"], len(items), items)
            frame = dataframe_module.to_stock_cash_flow_statement_dataframe(page, "quarterly")
            title = _sample_title(key)
            domain_lines.extend(
                [
                    title,
                    f"total: {page.total}",
                    *(repr(item.as_dict()) for item in items[:rows]),
                    "",
                ]
            )
            rendered = frame.head(rows).to_string(na_rep="None", line_width=_SAMPLE_FRAME_WIDTH)
            frame_lines.extend([title, *(line.rstrip() for line in rendered.splitlines()), ""])
            continue
        query = query_type(**query_data)
        request = _live_sample_request(request_builder, query, sample, provenance, key)
        request = replace(request, page_size=2)
        if request_data.get("url") != request.url() or request_data["params"] != request.params():
            raise ValueError(f"在线样例 {key!r} 的查询条件与实际上游请求不一致")

        params = request_data["params"]
        if isinstance(request, FundMarketRequest):
            raw_rows = response.get("data")
            if (
                params.get("pageSize") != "2"
                or response.get("success") is not True
                or not isinstance(raw_rows, list)
                or not 1 <= len(raw_rows) <= 2
                or not all(isinstance(row, dict) for row in raw_rows)
            ):
                raise ValueError(f"在线样例 {key!r} 不是成功的基金持仓原始响应")
            first_page = parse_fund_market_page(response, request)
            last = sample.get("last_page")
            if not isinstance(last, dict) or not isinstance(last.get("request"), dict):
                raise ValueError(f"在线样例 {key!r} 缺少计算上游总数所需的末页证据")
            last_request = replace(request, page=first_page.pages)
            if last["request"] != {"url": last_request.url(), "params": last_request.params()}:
                raise ValueError(f"在线样例 {key!r} 末页请求与 pages 不一致")
            last_response = last.get("response")
            if not isinstance(last_response, dict):
                raise ValueError(f"在线样例 {key!r} 末页缺少原始响应")
            last_digest = hashlib.sha256(
                json.dumps(last_response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            if last_digest != last.get("response_sha256"):
                raise ValueError(f"在线样例 {key!r} 末页响应哈希不匹配")
            last_page = parse_fund_market_page(last_response, last_request)
            if last_page.pages != first_page.pages or last_page.page != first_page.pages:
                raise ValueError(f"在线样例 {key!r} 末页号与首响应不一致")
            total = (first_page.pages - 1) * request.page_size + len(last_page.items)
            if total != sample.get("resolved_total"):
                raise ValueError(f"在线样例 {key!r} 由末页计算的总数与记录不一致")
            page = DataRecordPage(request.result_fields, total, first_page.items)
            shown = [item.as_dict() for item in page.items[:rows]]
        else:
            result = response.get("result")
            raw_rows = result.get("data") if isinstance(result, dict) else None
            page_size_param = params.get("pageSize", params.get("ps"))
            if (
                page_size_param != "2"
                or response.get("code") != 0
                or response.get("success") is not True
                or not isinstance(raw_rows, list)
                or not 1 <= len(raw_rows) <= 2
                or not all(isinstance(row, dict) for row in raw_rows)
            ):
                raise ValueError(f"在线样例 {key!r} 不是成功的原始上游响应（采集页最多两条）")

            chunk = to_report_chunk(response, request.mapper, request.identity_columns)
            if len(chunk.items) != min(chunk.total, 2):
                raise ValueError(f"在线样例 {key!r} 未保留采集页内的全部记录")
            if request.result_fields:
                page = DataRecordPage(request.result_fields, chunk.total, chunk.items)
                shown = [item.as_dict() for item in page.items[:rows]]
            else:
                page = ReportPage(chunk.total, chunk.items)
                shown = list(page.items[:rows])

        merged = _merge_bj_sample(request, sample, page)
        if merged is not page:
            page = merged
            shown = [item.as_dict() for item in page.items[:rows]]

        title = _sample_title(key)
        heading = [title] if "," in keys else []
        domain_lines.extend([*heading, f"total: {page.total}", *(repr(item) for item in shown), ""])
        to_frame = getattr(dataframe_module, f"to_{name.removesuffix('_em')}_dataframe")
        if name in {
            "institution_research_em",
            "fund_holdings_em",
            "shareholder_behavior_em",
            "stock_income_statement_em",
            "stock_cash_flow_statement_em",
            "stock_account_em",
            "stock_comment_em",
            "hk_comparison_em",
            "hk_financial_report_em",
        }:
            frame = to_frame(page, query.dataset).head(rows).reset_index(drop=True)
        else:
            frame = to_frame(page).head(rows).reset_index(drop=True)
        expected_fields = request.result_fields or tuple(page.items[0].__dataclass_fields__)
        if len(frame.columns) != len(expected_fields):
            raise ValueError(f"{key}: 数据示例必须保留全部返回字段")
        rendered_frame = (
            _frame_text(frame)
            if name in _MULTI_DATASET_SAMPLE_NAMES
            else _frame_text(
                frame, max_cols=None, max_colwidth=None, line_width=_SAMPLE_FRAME_WIDTH
            )
        )
        frame_lines.extend([*heading, *(line.rstrip() for line in rendered_frame.splitlines()), ""])

    return domain_lines[:-1], frame_lines[:-1]


def _live_research_sample(
    name: str, data: dict[str, Any], key: str, rows: int
) -> tuple[list[str], list[str]]:
    """校验两个新协议的真实响应，再经正式映射和 DataFrame 适配生成展示。"""
    provenance = data.get("_provenance")
    if (
        not isinstance(provenance, dict)
        or provenance.get("transport") != "emshare HttpClient and formal research request builders"
        or provenance.get("capture_tool") != "tools/capture_live_research_samples.py"
        or not isinstance(provenance.get("sample_rule"), str)
        or "Actual upstream response" not in provenance["sample_rule"]
    ):
        raise ValueError("研究接口在线样例缺少可验证的上游来源记录")
    sample = data.get(key)
    if not isinstance(sample, dict):
        raise ValueError(f"研究接口在线样例缺少案例 {key!r}")
    query_data = sample.get("query")
    response = sample.get("response")
    request_data = sample.get("request")
    if (
        not isinstance(query_data, dict)
        or not isinstance(response, dict)
        or not isinstance(request_data, dict)
        or not isinstance(request_data.get("params"), dict)
    ):
        raise ValueError(f"研究接口在线样例 {key!r} 缺少查询、请求或响应")
    digest = hashlib.sha256(
        json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if digest != sample.get("response_sha256"):
        raise ValueError(f"研究接口在线样例 {key!r} 的响应哈希不匹配")
    expected_source = {
        "stock_profit_forecast_em": "EastMoney Data Center",
        "stock_research_report_em": "EastMoney Research API",
    }[name]
    if sample.get("source") != expected_source:
        raise ValueError(f"研究接口在线样例 {key!r} 的来源不匹配")

    query_type = getattr(
        query_models,
        "StockProfitForecastQuery"
        if name == "stock_profit_forecast_em"
        else "StockResearchReportQuery",
    )
    query = query_type(**query_data)
    request_builder = getattr(registry, f"{name.removesuffix('_em')}_request")
    timestamp = _sample_timestamp(sample, provenance)
    with patch("em.channels.eastmoney.datacenter.datetime", wraps=datetime) as clock:
        clock.now.return_value = timestamp
        if name == "stock_research_report_em":
            beijing_day = timestamp.astimezone(timezone(timedelta(hours=8))).date().isoformat()
            with patch(
                "em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em.beijing_today",
                return_value=beijing_day,
            ):
                request = request_builder(query)
        else:
            request = request_builder(query)
    request = replace(request, page_size=2)
    if request_data.get("url") != request.url() or request_data["params"] != request.params():
        raise ValueError(f"研究接口在线样例 {key!r} 与正式请求构造器不一致")

    if name == "stock_profit_forecast_em":
        raw_rows = (response.get("result") or {}).get("data")
        if (
            response.get("code") != 0
            or response.get("success") is not True
            or request.page_size != 2
            or not isinstance(raw_rows, list)
            or not 1 <= len(raw_rows) <= 2
        ):
            raise ValueError(f"研究接口样例 {key!r} 不是 pageSize=2 的成功数据中心首页")
        chunk = to_report_chunk(response, request.mapper, request.identity_columns)
        page = DataRecordPage(request.result_fields, chunk.total, chunk.items)
    else:
        raw_rows = response.get("data")
        if (
            request.page_size != 2
            or not isinstance(raw_rows, list)
            or not 1 <= len(raw_rows) <= 2
            or not isinstance(response.get("hits"), int)
        ):
            raise ValueError(f"研究接口样例 {key!r} 不是 size=2 的成功研报首页")

        class _FixtureClient:
            def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
                if url != request.url() or params != request.params():
                    raise ValueError("研报回放请求与 fixture 不一致")
                body = json.dumps(response, ensure_ascii=False)
                if validator is not None and not validator(body):
                    raise ValueError("研报回放响应未通过协议校验")
                return body

        from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
            fetch_research_report_page,
        )

        page = fetch_research_report_page(_FixtureClient(), request)

    if len(page.items) != min(page.total, 2):
        raise ValueError(f"研究接口样例 {key!r} 未展示采集页的全部记录")
    shown = [item.as_dict() for item in page.items[:rows]]
    frame = getattr(dataframe_module, f"to_{name.removesuffix('_em')}_dataframe")(page)
    if len(frame.columns) != len(page.fields):
        raise ValueError(f"研究接口样例 {key!r} 的 DataFrame 未保留完整字段")
    rendered = _frame_text(
        frame.head(rows).reset_index(drop=True),
        max_cols=None,
        max_colwidth=None,
        line_width=_SAMPLE_FRAME_WIDTH,
    )
    return [f"total: {page.total}", *(str(item) for item in shown)], [
        line.rstrip() for line in rendered.splitlines()
    ]


def _live_fund_flow_sample(
    name: str, sample: dict[str, Any], rows: int
) -> tuple[list[str], list[str]]:
    """将完整的原始上游响应经各公开资金流入口重放。"""
    response_text = sample.get("response_text")
    if not isinstance(response_text, str):
        raise ValueError(f"资金流样例 {sample.get('name')} 缺少原始响应文本")
    digest = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
    if digest != sample.get("response_sha256"):
        raise ValueError(f"资金流样例 {sample.get('name')} 的响应哈希不匹配")
    if sample.get("http_status") != 200 or not isinstance(sample.get("request"), dict):
        raise ValueError(f"资金流样例 {sample.get('name')} 缺少成功请求记录")
    query_data = sample.get("query")
    if not isinstance(query_data, dict):
        raise ValueError(f"资金流样例 {sample.get('name')} 缺少查询参数")
    query_values = dict(query_data)
    if name == "index_fund_flow_em" and isinstance(query_values.get("indices"), list):
        query_values["indices"] = tuple(query_values["indices"])
    query_type = getattr(query_models, _LIVE_QUERY_TYPES[name])
    query = query_type(**query_values)
    builder_name = {
        "board_fund_flow_rank_em": "board_fund_flow_rank_request",
        "board_fund_flow_component_em": "board_fund_flow_component_request",
    }.get(name, f"{name.removesuffix('_em')}_request")
    builder = getattr(registry, builder_name)
    request = builder(query)
    recorded = sample["request"]
    request_url = request.url() if callable(getattr(request, "url", None)) else request.url
    if request_url != recorded.get("url"):
        raise ValueError(f"资金流样例 {sample.get('name')} 请求 URL 与正式构造器不一致")

    def stable(params: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in params.items() if key != "_"}

    if stable(request.params()) != stable(recorded.get("params", {})):
        raise ValueError(f"资金流样例 {sample.get('name')} 请求参数与正式构造器不一致")

    class _FixtureClient:
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            if url != request_url or stable(params) != stable(recorded["params"]):
                raise ValueError("资金流示例回放请求与真实 fixture 不一致")
            if validator is not None and not validator(response_text):
                raise ValueError("资金流样例未通过协议校验")
            return response_text

    from em.application import fund_flows

    endpoint = getattr(fund_flows, name)
    with patch("em.application.market_data._build_client", return_value=_FixtureClient()):
        page = endpoint(query)
    if not page.items:
        raise ValueError(f"资金流样例 {sample.get('name')} 映射后没有记录")
    frame_builder = getattr(dataframe_module, f"to_{name.removesuffix('_em')}_dataframe")
    frame = frame_builder(page)
    if tuple(frame.columns) != tuple(
        frame_builder(DataRecordPage(page.fields, page.total, ())).columns
    ):
        raise ValueError(f"资金流样例 {sample.get('name')} 的 DataFrame 字段不稳定")
    if len(frame.columns) != len(page.fields):
        raise ValueError(f"资金流样例 {sample.get('name')} 的 DataFrame 未保留完整字段")
    if name == "index_fund_flow_em":
        shown_items = page.items[-rows:]
        shown_frame = frame.tail(rows)
    else:
        shown_items = page.items[:rows]
        shown_frame = frame.head(rows)
    rendered = _frame_text(
        shown_frame,
        max_cols=None,
        max_colwidth=None,
        line_width=_SAMPLE_FRAME_WIDTH,
    )
    return [f"total: {page.total}", *(str(item.as_dict()) for item in shown_items)], [
        line.rstrip() for line in rendered.splitlines()
    ]


# 数据示例的来源说明之外，按接口补充读取说明：解释真实数据的时点差异，不改变展示排版。
_SAMPLE_READING_NOTES = {
    "stock_issuance_em": "示例取最新一批申购记录：单条记录尚未上市时，上市日期、首日均价、首日涨幅与每中一签获利等字段为空，上市后由上游回填。",
}


def render_sample_note(name: str) -> list[str]:
    """在输出之外用一处简短说明保留来源，不重复倾倒采集日志。"""
    spec = _SAMPLE_SPECS.get(name)
    if spec is None or spec[0] not in {"live_report", "live_research", "live_fund_flow"}:
        return []
    data = json.loads((_FIXTURE_DIR / spec[1]).read_text(encoding="utf-8"))
    if spec[0] in {"live_research", "live_fund_flow"}:
        sample = _sample_case(data, spec[2], spec[0])
        dates = [sample["captured_at"][:10]]
        source = sample["source"]
    else:
        dates = sorted(
            {
                data[key].get("captured_at", data["_provenance"]["captured_at"])[:10]
                for key in spec[2].split(",")
            }
        )
        source = "东方财富"
    date = "、".join(dates)
    doc_dir = (_REPO_ROOT / _DOC_REGISTRY[name][1]).parent
    fixture_link = Path(os.path.relpath(_FIXTURE_DIR / spec[1], doc_dir)).as_posix()
    direction = "末两条" if name == "index_fund_flow_em" else "前两条"
    note = [
        f"> 来源：{source}，采集于 {date}。[原始请求与响应]({fixture_link})。",
        "",
        f"以下取真实响应{direction}，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。",
    ]
    extra = _SAMPLE_READING_NOTES.get(name)
    if extra:
        note.extend(["", extra])
    return note


def _sync_sample_note(text: str, name: str) -> str:
    note = render_sample_note(name)
    if not note:
        return text
    match = _data_example_span(text, "领域模型")
    if match is None:
        raise ValueError("找不到领域模型数据示例章节")
    body = match.group(2)
    fence = _DATA_FENCE_RE.search(body)
    if fence is None:
        raise ValueError("领域模型数据示例章节没有代码块")
    new_body = "\n" + "\n".join(note) + "\n\n" + body[fence.start() :]
    return text[: match.start(2)] + new_body + text[match.end(2) :]


def _sample_readability_errors(lines: list[str]) -> list[str]:
    errors = []
    for number, line in enumerate(lines, 1):
        if re.search(r"\b(?:captured_at|source|query|response_sha256|fields)\s*=", line):
            errors.append(f"第 {number} 行含采集元数据或字段列表，应移到来源说明")
    return errors


class _CustomFixtureClient:
    """按 fixture 中记录的顺序回放 POST/GET 请求。"""

    def __init__(self, pending: list[dict[str, Any]], key: str) -> None:
        self._pending = pending
        self._key = key

    def post_text(self, url, json_body, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        if record.get("method") != "POST" or record.get("url") != url:
            raise ValueError(f"在线样例 {self._key!r} 的 POST 请求不一致")
        if record.get("params") != json_body:
            raise ValueError(f"在线样例 {self._key!r} 的 POST payload 不一致")
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        if record.get("method") != "GET" or record.get("url") != url:
            raise ValueError(f"在线样例 {self._key!r} 的 GET 请求不一致")
        if record.get("params") != dict(params):
            raise ValueError(f"在线样例 {self._key!r} 的 GET 参数不一致")
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _live_custom_sample(
    name: str, data: dict[str, Any], keys: str, rows: int
) -> tuple[list[str], list[str]]:
    """复用正式 fetch 逻辑回放 POST/GET 请求并生成文档样例。"""
    provenance = data.get("_provenance")
    if (
        not isinstance(provenance, dict)
        or provenance.get("capture_tool")
        not in {
            "tools/capture_live_interface_samples.py",
            "tools/capture_hk_samples.py",
            "tools/capture_p3_batch4_precheck_d.py",
            "tools/capture_p3_batch4_precheck_c.py",
            "tools/capture_p3_batch4_us_financial.py",
            "tools/capture_c_us_quotes.py",
            "tools/capture_shareholder_top10.py",
            "tools/capture_board_spot.py",
            "tools/capture_board_constituent_full.py",
            "tools/capture_board_list_full.py",
            "tools/capture_stock_list_full.py",
            "tools/capture_hk_stock_list_full.py",
        }
        or not isinstance(provenance.get("sample_rule"), str)
        or "captured live" not in provenance["sample_rule"]
    ):
        raise ValueError("在线样例缺少可验证的上游来源记录")
    from em.channels.eastmoney.ashare_stocks.stock_analyst.stock_analyst_em import (
        fetch_analyst,
    )
    from em.channels.eastmoney.ashare_stocks.stock_hot_rank.stock_hot_rank_em import (
        fetch_hot_rank,
    )
    from em.channels.eastmoney.ashare_stocks.stock_news.stock_news_em import fetch_news
    from em.domain.queries import (
        BoardConstituentFullQuery,
        BoardListQuery,
        BoardSpotQuery,
        HkFamousSpotQuery,
        HkFinancialIndicatorQuery,
        HkHotRankQuery,
        HkProfileQuery,
        HkStockListFullQuery,
        ShareholderTop10Query,
        StockAbComparisonQuery,
        StockAhSpotQuery,
        StockAnalystQuery,
        StockAStopQuery,
        StockBSpotQuery,
        StockHotRankQuery,
        StockListFullQuery,
        StockNewsQuery,
        UsFamousSpotQuery,
        UsFinancialIndicatorQuery,
        UsFinancialReportQuery,
        UsKlineQuery,
        UsMinuteQuery,
        UsPinkSpotQuery,
        UsStockSpotQuery,
    )

    if name == "stock_news_em":
        fetch_impl, query_cls, frame_impl = (
            fetch_news,
            StockNewsQuery,
            dataframe_module.to_stock_news_dataframe,
        )
    elif name == "stock_analyst_em":
        fetch_impl, query_cls, frame_impl = (
            fetch_analyst,
            StockAnalystQuery,
            dataframe_module.to_stock_analyst_dataframe,
        )
    elif name == "hk_hot_rank_em":
        from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import (
            fetch_hot_rank as fetch_hk_hot_rank,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_hk_hot_rank,
            HkHotRankQuery,
            dataframe_module.to_hk_hot_rank_dataframe,
        )
    elif name == "hk_profile_em":
        from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import (
            fetch_hk_profile,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_hk_profile,
            HkProfileQuery,
            dataframe_module.to_hk_profile_dataframe,
        )
    elif name == "shareholder_top10_em":
        from em.channels.eastmoney.ashare_shareholders.shareholder_top10.shareholder_top10_em import (
            fetch_shareholder_top10,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_shareholder_top10,
            ShareholderTop10Query,
            dataframe_module.to_shareholder_top10_dataframe,
        )
    elif name == "board_constituent_full_em":
        from em.channels.eastmoney.ashare_boards.board_constituent_full.board_constituent_full_em import (
            fetch_board_constituent_full,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_board_constituent_full,
            BoardConstituentFullQuery,
            dataframe_module.to_board_constituent_full_dataframe,
        )
    elif name == "board_list_full_em":
        from em.channels.eastmoney.ashare_boards.board_list_full.board_list_full_em import (
            fetch_board_list_full,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_board_list_full,
            BoardListQuery,
            dataframe_module.to_board_list_full_dataframe,
        )
    elif name == "stock_list_full_em":
        from em.channels.eastmoney.ashare_stocks.stock_list_full.stock_list_full_em import (
            fetch_stock_list_full,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_stock_list_full,
            StockListFullQuery,
            dataframe_module.to_stock_list_full_dataframe,
        )
    elif name == "hk_stock_list_full_em":
        from em.channels.eastmoney.hk_market.hk_stock_list_full.hk_stock_list_full_em import (
            fetch_hk_stock_list_full,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_hk_stock_list_full,
            HkStockListFullQuery,
            dataframe_module.to_hk_stock_list_full_dataframe,
        )
    elif name == "board_spot_em":
        from em.channels.eastmoney.ashare_boards.board_spot.board_spot_em import (
            fetch_board_spot,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_board_spot,
            BoardSpotQuery,
            dataframe_module.to_board_spot_dataframe,
        )
    elif name == "hk_financial_indicator_em":
        from em.channels.eastmoney.hk_market.hk_financial_indicator.hk_financial_indicator_em import (
            fetch_hk_financial_indicator,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_hk_financial_indicator,
            HkFinancialIndicatorQuery,
            dataframe_module.to_hk_financial_indicator_dataframe,
        )
    elif name == "hk_famous_spot_em":
        from em.channels.eastmoney.hk_market.hk_famous_spot.hk_famous_spot_em import (
            fetch_hk_famous_spot,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_hk_famous_spot,
            HkFamousSpotQuery,
            dataframe_module.to_hk_stock_list_dataframe,
        )
    elif name == "stock_ab_comparison_em":
        from em.channels.eastmoney.ashare_stocks.stock_ab_comparison.stock_ab_comparison_em import (
            fetch_stock_ab_comparison,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_stock_ab_comparison,
            StockAbComparisonQuery,
            dataframe_module.to_stock_ab_comparison_dataframe,
        )
    elif name == "stock_ah_spot_em":
        from em.channels.eastmoney.ashare_stocks.stock_ah_spot.stock_ah_spot_em import (
            fetch_stock_ah_spot,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_stock_ah_spot,
            StockAhSpotQuery,
            dataframe_module.to_stock_ah_spot_dataframe,
        )
    elif name == "stock_b_spot_em":
        from em.channels.eastmoney.ashare_stocks.stock_b_spot.stock_b_spot_em import (
            fetch_stock_b_spot,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_stock_b_spot,
            StockBSpotQuery,
            dataframe_module.to_stock_b_spot_dataframe,
        )
    elif name == "stock_a_stop_em":
        from em.channels.eastmoney.ashare_stocks.stock_a_stop.stock_a_stop_em import (
            fetch_stock_a_stop,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_stock_a_stop,
            StockAStopQuery,
            dataframe_module.to_stock_a_stop_dataframe,
        )
    elif name == "us_stock_kline_em":
        from em.channels.eastmoney.us_market.us_stock_kline.us_stock_kline_em import (
            fetch_us_stock_kline,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_us_stock_kline,
            UsKlineQuery,
            dataframe_module.to_us_stock_kline_dataframe,
        )
    elif name == "us_stock_min_em":
        from em.channels.eastmoney.us_market.us_stock_min.us_stock_min_em import (
            fetch_us_stock_min,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_us_stock_min,
            UsMinuteQuery,
            dataframe_module.to_us_stock_min_dataframe,
        )
    elif name == "us_financial_indicator_em":
        from em.channels.eastmoney.us_market.us_financial_indicator.us_financial_indicator_em import (
            fetch_us_financial_indicator,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_us_financial_indicator,
            UsFinancialIndicatorQuery,
            dataframe_module.to_us_financial_indicator_dataframe,
        )
    elif name == "us_financial_report_em":
        from em.channels.eastmoney.us_market.us_financial_report.us_financial_report_em import (
            fetch_us_financial_report,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_us_financial_report,
            UsFinancialReportQuery,
            dataframe_module.to_us_financial_report_dataframe,
        )
    elif name == "us_famous_spot_em":
        from em.channels.eastmoney.us_market.us_famous_spot.us_famous_spot_em import (
            fetch_us_famous_spot,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_us_famous_spot,
            UsFamousSpotQuery,
            dataframe_module.to_us_famous_spot_dataframe,
        )
    elif name == "us_stock_spot_em":
        from em.channels.eastmoney.us_market.us_stock_spot.us_stock_spot_em import (
            fetch_us_stock_spot,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_us_stock_spot,
            UsStockSpotQuery,
            dataframe_module.to_us_stock_spot_dataframe,
        )
    elif name == "us_pink_spot_em":
        from em.channels.eastmoney.us_market.us_pink_spot.us_pink_spot_em import (
            fetch_us_pink_spot,
        )

        fetch_impl, query_cls, frame_impl = (
            fetch_us_pink_spot,
            UsPinkSpotQuery,
            dataframe_module.to_us_pink_spot_dataframe,
        )
    else:
        fetch_impl, query_cls, frame_impl = (
            fetch_hot_rank,
            StockHotRankQuery,
            dataframe_module.to_stock_hot_rank_dataframe,
        )

    domain_lines: list[str] = []
    frame_lines: list[str] = []
    for key in keys.split(","):
        sample = data.get(key)
        if not isinstance(sample, dict):
            raise ValueError(f"在线样例缺少案例 {key!r}")
        query_data = sample.get("query")
        requests = sample.get("requests")
        if not isinstance(query_data, dict) or not isinstance(requests, list):
            raise ValueError(f"在线样例 {key!r} 缺少查询或请求记录")
        pending = list(requests)
        for request in pending:
            response = request.get("response")
            digest = hashlib.sha256(
                json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest()
            if digest != request.get("response_sha256"):
                raise ValueError(f"在线样例 {key!r} 的响应哈希不匹配")

        client = _CustomFixtureClient(pending, key)

        query = query_cls(**query_data)
        page = fetch_impl(client, query)  # type: ignore[arg-type]
        if pending:
            raise ValueError(f"在线样例 {key!r} 存在未使用的请求")
        if name == "board_spot_em":
            title = _sample_title(key)
            heading = [title]
            domain_lines.extend([*heading, repr(page), ""])
            frame = frame_impl(page)
            rendered = _frame_text(frame.reset_index(drop=True), max_cols=None, line_width=None)
            frame_lines.extend([*heading, *(line.rstrip() for line in rendered.splitlines()), ""])
            continue
        if not page.items:
            raise ValueError(f"在线样例 {key!r} 映射后没有记录")
        title = _sample_title(key)
        heading = [title]
        if hasattr(page, "fields"):
            page_fields = page.fields
            item_lines = [repr(item.as_dict()) for item in page.items[:rows]]
        else:
            page_fields = tuple(page.items[0].__dataclass_fields__) if page.items else ()
            item_lines = [repr(item) for item in page.items[:rows]]
        total_line = (
            f"total: {page.total}" if hasattr(page, "total") else f"共 {len(page.items)} 条"
        )
        domain_lines.extend(
            [
                *heading,
                total_line,
                *item_lines,
                "",
            ]
        )
        if hasattr(query, "dataset"):
            frame = frame_impl(page, query.dataset)
        else:
            frame = frame_impl(page)
        if len(frame.columns) != len(page_fields):
            raise ValueError(f"{key}: 数据示例必须保留全部返回字段")
        rendered = _frame_text(
            frame.head(rows).reset_index(drop=True), max_cols=None, line_width=None
        )
        frame_lines.extend([title, *(line.rstrip() for line in rendered.splitlines()), ""])
    return domain_lines[:-1], frame_lines[:-1]


def _generate_sample(name: str) -> tuple[list[str], list[str]]:
    """按 spec 从固定 fixture 生成领域模型与 DataFrame 数据示例。"""
    kind, fixture, key, rows = _SAMPLE_SPECS[name]
    data = json.loads((_FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    if kind == "live_report":
        return _live_report_sample(name, data, key, rows)
    if kind == "live_research":
        return _live_research_sample(name, data, key, rows)
    if kind == "live_fund_flow":
        return _live_fund_flow_sample(name, _sample_case(data, key, kind), rows)
    if kind == "live_custom":
        return _live_custom_sample(name, data, key, rows)
    if kind == "stock_info":
        info = to_stock_info(data["info"][key], "sh")
        return [repr(info)], _frame_text(to_stock_info_dataframe(info)).split("\n")
    if kind == "stock_bid_ask":
        book = to_stock_bid_ask(data["bid_ask"][key], "sz")
        return [repr(book)], _frame_text(to_stock_bid_ask_dataframe(book)).split("\n")
    if kind == "hk_list":
        return _page_sample(to_hk_stock_list_page(data), rows, to_hk_stock_list_dataframe)
    if kind == "board_list":
        return _page_sample(to_board_list_page(data), rows, to_board_list_dataframe)
    if kind == "index_list":
        return _page_sample(to_index_list_page(data), rows, to_index_list_dataframe)
    if kind == "fund_list":
        return _page_sample(to_fund_list_page(data), rows, to_fund_list_dataframe)
    if kind == "quote_page":
        return _page_sample(to_quote_page(data, key), rows, to_dataframe)
    if kind == "board_changes":
        page = to_board_changes_page(data["board"])
        return _labeled_page_sample(
            page, rows, to_board_changes_dataframe, f"{page.date} {page.time} {page.total}"
        )
    if kind == "stock_changes":
        page = to_stock_changes_page(data["stock"][key], key)
        return _labeled_page_sample(
            page, rows, to_stock_changes_dataframe, f"{page.change_type} {page.total}"
        )
    if kind == "limit_pool":
        qdate = str((data[key].get("data") or {}).get("qdate", ""))
        page = to_limit_pool_page(data[key], key, qdate)
        return _labeled_page_sample(
            page, rows, to_limit_pool_dataframe, f"{page.pool_type} {page.date} {page.total}"
        )
    if kind == "kline":
        period, adjust = key.split("|")
        series = to_kline_series(data, period, adjust)
        label = (
            f"code={series.code} name={series.name} period={series.period} adjust={series.adjust}"
        )
        return _series_sample(series, rows, to_kline_dataframe, label, tail=True)
    if kind == "trend":
        series = to_trend_series(data, int(key))
        label = (
            f"code={series.code} name={series.name} pre_close={series.pre_close} "
            f"pre_price={series.pre_price} ndays={series.ndays}"
        )
        return _series_sample(series, rows, to_trend_dataframe, label, unit="个分时点")
    if kind == "intraday":
        series = to_intraday_series(data)
        label = f"code={series.code} pre_close={series.pre_close}"
        return _series_sample(series, rows, to_stock_intraday_dataframe, label, unit="笔逐笔成交")
    if kind == "hsgt_fund_min":
        market = key or "south"
        series = to_hsgt_fund_min_series(data, market)
        label = f"market={series.market} date={series.date}"
        return _series_sample(
            series,
            rows,
            lambda value: to_stock_hsgt_fund_min_dataframe(value, market),
            label,
            unit="个分时点",
        )
    if kind == "cyq":
        adjust = key or "none"
        klines = to_kline_series(data, "day", adjust)
        series = ChipDistributionSeries(
            code=klines.code,
            name=klines.name,
            adjust=adjust,
            items=calculate_chip_distribution(klines.items),
        )
        label = f"code={series.code} name={series.name} adjust={series.adjust}"
        return _series_sample(
            series, rows, to_stock_cyq_dataframe, label, unit="个交易日", tail=True
        )
    if kind == "fund_flow":
        series = to_fund_flow_series(data, key or "sz")
        label = f"code={series.code} name={series.name} market={series.market}"
        return _series_sample(series, rows, to_fund_flow_dataframe, label, tail=True)
    if kind == "board_fund_flow":
        series = to_board_fund_flow_series(data)
        return _series_sample(
            series,
            rows,
            to_board_fund_flow_dataframe,
            f"code={series.code} name={series.name}",
            tail=True,
        )

    if kind == "report":
        spec_ref, case_key = key.split("|")
        spec = _report_spec(_report_module(name), spec_ref)
        chunk = to_report_chunk(data[case_key], spec.map_row)
        page = ReportPage(chunk.total, chunk.items)
        to_frame = getattr(dataframe_module, f"to_{name.removesuffix('_em')}_dataframe")
        return _page_sample(page, rows, to_frame)

    cases = data["cases"]
    keys = key.split(",")
    multiple = len(keys) > 1
    domain: list[str] = []
    frame_lines: list[str] = []
    for key in keys:
        case = cases[key]
        source = EastMoneySource(_ReplayClient(case))
        request = _sample_request(name, case["query"])
        request = replace(request, page_size=case.get("page_size", 2))
        heading = [_sample_title(key)] if multiple else []
        if name == "stock_notices_em":
            total, items = source.fetch_notice_page(request)
            page = ReportPage(total, items)
            domain.extend([*heading, *(repr(item) for item in items[:rows]), ""])
            frame_text = _frame_text(
                to_stock_notices_dataframe(page).head(rows), max_cols=None, line_width=400
            )
        else:
            chunk = source.fetch_report_page(request)
            page = DataRecordPage(request.result_fields, chunk.total, chunk.items)
            # 单 dataset 保留字段顺序行；多 dataset 每组只报 total，字段顺序见字段映射表。
            lead = f"total: {page.total}" if multiple else f"{page.fields} {page.total}"
            domain.extend(
                [*heading, lead, *(repr(item.as_dict()) for item in page.items[:rows]), ""]
            )
            frame = (
                to_shareholder_data_dataframe(page, case["query"]["dataset"])
                if name == "shareholder_data_em"
                else to_data_record_dataframe(page)
            )
            frame_text = _frame_text(
                frame.head(rows),
                max_cols=None if multiple else 8,
                line_width=_SAMPLE_FRAME_WIDTH if multiple else 240,
            )
        lines = frame_text.split("\n")
        if multiple:
            lines = [line.rstrip() for line in lines]
        frame_lines.extend([*heading, *lines, ""])
    return domain[:-1], frame_lines[:-1]


def _replace_data_example(text: str, kind: str, lines: list[str]) -> str:
    match = _data_example_span(text, kind)
    if match is None:
        raise ValueError(f"找不到 {kind} 数据示例章节")
    body = match.group(2)
    found = _DATA_FENCE_RE.search(body)
    if found is None:
        raise ValueError(f"{kind} 数据示例章节没有代码块")
    new_body = body[: found.start(1)] + "\n".join(lines) + body[found.end(1) :]
    return text[: match.start(2)] + new_body + text[match.end(2) :]


def _check_data_example(text: str, kind: str, lines: list[str]) -> bool:
    match = _data_example_span(text, kind)
    found = _DATA_FENCE_RE.search(match.group(2)) if match else None
    return found is not None and found.group(1) == "\n".join(lines)


def sync_doc(text: str, info: dict[str, Any], meta: dict[str, str]) -> str:
    """把一篇文档的全部机械章节重写为代码元数据。"""
    name = str(info["name"])
    unified = bool(DATASETS.get(name))
    text = _replace_section(text, "目标地址", render_targets(meta))
    if info["inputs"]:
        text = _replace_table(text, "输入参数", render_input_block(info))
    else:
        text = _replace_section(text, "输入参数", render_input_block(info))
    text = _replace_output(text, info, unified)
    text = _replace_example(text, "领域模型", render_domain_example(info))
    text = _replace_example(text, "DataFrame", render_dataframe_example(info))
    if name in _SAMPLE_SPECS:
        domain, frame = _generate_sample(name)
        text = _replace_data_example(text, "领域模型", domain)
        text = _replace_data_example(text, "DataFrame", frame)
        text = _sync_sample_note(text, name)
    for dataset in DATASETS.get(name, ()):
        text = sync_field_table(text, dataset)
    return text


# ---------------------------------------------------------------- 描述锚点校验

_PROSE_CELL_RE = re.compile(r"`([^`\n]+)`")
_PROSE_FIELD_RE = re.compile(r"f\d+")
_PROSE_REPORT_RE = re.compile(r"RPT_[A-Z0-9_]+")
_PROSE_IFACE_RE = re.compile(r"[a-z][a-z0-9_]*_em")
_PROSE_ERROR_RE = re.compile(r"[A-Z][A-Za-z0-9_]*Error")
_PROSE_KLT_RE = re.compile(r"klt=(\d+)")
_PROSE_FQT_RE = re.compile(r"fqt=(\d+)")
_PROSE_RC_RE = re.compile(r"rc=(\d+)")
_PROSE_CODE_RE = re.compile(r"(?:上游\s*)?code\s*(\d{3,4})(?!\d)|[（(](\d{3,4})[：:]")
_PROSE_PAGE_RE = re.compile(r"每页 (\d+) 条")
_BUILTIN_ERRORS = frozenset(
    {
        "AttributeError",
        "ImportError",
        "IndexError",
        "KeyError",
        "OSError",
        "RuntimeError",
        "TimeoutError",
        "TypeError",
        "ValueError",
    }
)


@cache
def _module_ast(module: Path) -> ast.Module:
    return ast.parse(module.read_text(encoding="utf-8"))


def _field_tokens(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if _PROSE_FIELD_RE.fullmatch(item.strip())}


def _field_anchors(info: dict[str, Any], source_text: str) -> set[str]:
    """描述里可引用的字段名：config 字段常量、接口源码与输出字段的上游列。"""
    anchors: set[str] = set(_PROSE_FIELD_RE.findall(source_text))
    for value in vars(em_config).values():
        if isinstance(value, str):
            anchors |= _field_tokens(value)
        elif isinstance(value, dict):
            for item in value.values():
                if isinstance(item, str):
                    anchors |= _field_tokens(item)
    for field in (*info.get("outputs", ()), *info.get("container_fields", ())):
        source = (field.get("source") or "").strip()
        if _PROSE_FIELD_RE.fullmatch(source):
            anchors.add(source)
    return anchors


@cache
def _interface_source_text(module: Path) -> str:
    """接口模块、同目录文件与公共数据中心模块的源码，用于锚定报表代码与注释。"""
    files = list(module.parent.glob("*.py"))
    root = _REPO_ROOT / "src" / "em" / "channels" / "eastmoney"
    files.extend([root / "datacenter.py", root / "request.py"])
    return "\n".join(path.read_text(encoding="utf-8") for path in files if path.is_file())


@cache
def _known_interface_tokens() -> frozenset[str]:
    return frozenset(
        token for itf in _INTERFACES for token in (itf.name, itf.dataframe_variant) if token
    )


@cache
def _known_errors() -> frozenset[str]:
    return frozenset(name for name in dir(em_errors) if name.endswith("Error"))


@cache
def _host_urls() -> frozenset[str]:
    return frozenset(
        value
        for name, value in vars(em_config).items()
        if name.endswith("_HOST") and isinstance(value, str)
    )


def _prose_region(text: str) -> str:
    """人工描述区域：``## 描述`` 到 ``## 输入参数`` 之前的所有内容。"""
    start = text.find("## 描述")
    if start < 0:
        return ""
    end = text.find("## 输入参数", start)
    return text[start : end if end >= 0 else len(text)]


def _int_anchors(module: Path) -> set[int]:
    """描述里可引用的整数事实：config 常量、错误码与接口模块内的整数字面量。"""
    anchors = {value for value in vars(em_config).values() if isinstance(value, int)}
    anchors |= set(em_config.STOCK_NOT_FOUND_RCS)
    anchors |= {em_config.DATACENTER_OK, em_config.DATACENTER_EMPTY}
    anchors |= set(em_config.DATACENTER_QUERY_ERRORS)
    anchors |= {
        node.value
        for node in ast.walk(_module_ast(module))
        if isinstance(node, ast.Constant) and isinstance(node.value, int)
    }
    return anchors


def _prose_fields(token: str) -> list[str]:
    """把 token 展开成字段名：单个 fNN 或逗号分隔的 fNN 串。"""
    parts = [part.strip() for part in token.split(",")]
    if all(_PROSE_FIELD_RE.fullmatch(part) for part in parts):
        return parts
    return []


def _normalize_prose(text: str) -> str:
    return re.sub(r"[\s`*]", "", text)


def _check_name_section(text: str, info: dict[str, Any], doc: Path) -> list[str]:
    body = (_section(text, "接口名称") or "").strip()
    first_line = body.split("\n", 1)[0]
    tokens = _PROSE_CELL_RE.findall(first_line)
    errors: list[str] = []
    if not tokens or tokens[0] != info["name"]:
        errors.append(f"{doc}: ## 接口名称 首个接口名与 catalog 不一致")
    df_variant = info.get("dataframe_variant")
    if df_variant and (len(tokens) < 2 or tokens[1] != df_variant):
        errors.append(f"{doc}: ## 接口名称 DataFrame 变体与 catalog 不一致")
    desc = first_line.split("：", 1)[-1] if "：" in first_line else first_line
    doc_head = _normalize_prose(desc).split("（", 1)[0]
    catalog_head = _normalize_prose(info["desc"]).split("（", 1)[0]
    if not doc_head or not (doc_head in catalog_head or catalog_head in doc_head):
        errors.append(f"{doc}: ## 接口名称 描述与 catalog 不一致")
    return errors


def _check_dataset_conditions(text: str, info: dict[str, Any], doc: Path) -> list[str]:
    datasets = info.get("datasets") or []
    if not datasets:
        return []
    body = _section(text, "dataset 与条件")
    if body is None:
        if len(datasets) > 1:
            return [f"{doc}: 缺少 ## dataset 与条件 章节"]
        return []
    rows = [line for line in body.split("\n") if line.startswith("|")]
    names: list[str] = []
    conditions: list[str] = []
    for row in rows[2:]:
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if not cells:
            continue
        names.append(cells[0].strip("`"))
        conditions.extend(cells[1:])
    errors: list[str] = []
    expected = {dataset["name"] for dataset in datasets}
    if set(names) != expected:
        errors.append(f"{doc}: ## dataset 与条件 的 dataset 集合与 DATASETS 不一致")
    inputs = {param["name"] for param in info["inputs"]}
    for cell in conditions:
        for token in _PROSE_CELL_RE.findall(cell):
            field = token.split("=", 1)[0]
            if "=" in token and field not in inputs:
                errors.append(f"{doc}: dataset 条件 {field!r} 不在输入参数中")
    return errors


def check_prose(text: str, info: dict[str, Any], module: Path, doc: Path) -> list[str]:
    """校验人工描述里点名的代码事实是否仍与实现一致。"""
    prose = _prose_region(text)
    if not prose:
        return [f"{doc}: 缺少 ## 描述 章节"]
    errors = _check_name_section(text, info, doc)
    errors.extend(_check_dataset_conditions(text, info, doc))

    source_text = _interface_source_text(module)
    fields = _field_anchors(info, source_text)
    default_fields = "fields=None" in source_text
    hosts = _host_urls()
    known_interfaces = _known_interface_tokens()
    known_errors = _known_errors() | _BUILTIN_ERRORS

    for token in set(_PROSE_CELL_RE.findall(prose)):
        for field in _prose_fields(token):
            if field not in fields and not default_fields:
                errors.append(f"{doc}: 描述字段 {field} 不在代码字段锚点中")
        if (
            token.startswith(("push", "datacenter-", "np-"))
            and not any(token in host for host in hosts)
            and token not in source_text
        ):
            errors.append(f"{doc}: 描述主机 {token!r} 不在渠道配置或源码中")
        if _PROSE_IFACE_RE.fullmatch(token) and token not in known_interfaces:
            errors.append(f"{doc}: 描述接口 {token!r} 不在 catalog 中")
        if (
            _PROSE_ERROR_RE.fullmatch(token)
            and token not in known_errors
            and token not in source_text
        ):
            errors.append(f"{doc}: 描述异常 {token!r} 不在 em 异常层级中")

    for token in set(_PROSE_REPORT_RE.findall(prose)):
        if token not in source_text:
            errors.append(f"{doc}: 描述报表 {token!r} 不在接口源码中")

    for value in _PROSE_KLT_RE.findall(prose):
        if int(value) not in set(em_config.KLT_PERIODS.values()):
            errors.append(f"{doc}: 描述 klt={value} 不在周期映射中")
    for value in _PROSE_FQT_RE.findall(prose):
        if int(value) not in set(em_config.FQT_ADJUSTS.values()):
            errors.append(f"{doc}: 描述 fqt={value} 不在复权映射中")

    int_anchors = _int_anchors(module)
    for value in _PROSE_RC_RE.findall(prose):
        if int(value) not in int_anchors:
            errors.append(f"{doc}: 描述 rc={value} 不在错误码常量中")
    for left, right in _PROSE_CODE_RE.findall(prose):
        value = int(left or right)
        if value not in int_anchors:
            errors.append(f"{doc}: 描述错误码 {value} 不在常量中")

    meta_pages = {
        int(value)
        for value in _PROSE_PAGE_RE.findall(provenance(module, str(info["name"]))["限量"])
    }
    doc_pages = {int(value) for value in _PROSE_PAGE_RE.findall(prose)}
    if meta_pages and doc_pages - meta_pages:
        errors.append(f"{doc}: 描述每页条数与溯源限量不一致")
    return errors


def check_doc(info: dict[str, Any], module: Path, doc: Path) -> list[str]:
    """按字节校验文档机械章节是否与代码元数据一致。"""
    text = doc.read_text(encoding="utf-8")
    name = str(info["name"])
    meta = provenance(module, name)
    unified = bool(DATASETS.get(name))
    errors: list[str] = []
    for marker in re.findall(
        r"\b(?:TODO|TBD|FIXME)\b|<真实[^>\n]*>|动态字段见 page\.fields|待填写|待补充",
        text,
    ):
        errors.append(f"{doc}: 正式文档仍含占位内容 {marker!r}")

    expected_target = "\n" + "\n".join(render_targets(meta)) + "\n\n"
    if _section(text, "目标地址") != expected_target:
        errors.append(f"{doc}: ## 目标地址 与溯源四行头不一致")

    if info["inputs"]:
        input_table = _table_block(_section(text, "输入参数") or "")
        if input_table is None or input_table[2] != render_input_block(info):
            errors.append(f"{doc}: 输入参数表与 catalog 不一致")
    else:
        expected_input = "\n" + "\n".join(render_input_block(info)) + "\n\n"
        if _section(text, "输入参数") != expected_input:
            errors.append(f"{doc}: 输入参数说明与 catalog 不一致")

    output_body = _section(text, "输出参数") or ""
    span = _table_span(output_body)
    actual_output = (
        [line.rstrip() for line in output_body.split("\n")[span[0] : span[1] + 1]] if span else None
    )
    if actual_output != render_output_block(info, unified):
        errors.append(f"{doc}: 输出参数表与 catalog 不一致")

    for kind, expected in (
        ("领域模型", render_domain_example(info)),
        ("DataFrame", render_dataframe_example(info)),
    ):
        example = _example_span(text, kind)
        block = _code_block(example.group(2)) if example else None
        if block is None or block.group(1) != "\n".join(expected):
            errors.append(f"{doc}: {kind}示例代码与 catalog 不一致")
        data_example = _data_example_span(text, kind)
        if (
            example is None
            or data_example is None
            or "```" not in data_example.group(2)
            or data_example.start() < example.end()
        ):
            errors.append(f"{doc}: 缺少与{kind}示例一一对应的数据示例")

    if name not in _SAMPLE_SPECS:
        errors.append(f"{doc}: 缺少有来源记录的固定数据样例 fixture")
    else:
        domain, frame = _generate_sample(name)
        for kind, expected_data in (("领域模型", domain), ("DataFrame", frame)):
            if not _check_data_example(text, kind, expected_data):
                errors.append(f"{doc}: {kind}数据示例与 fixture 不一致")
            if _SAMPLE_SPECS[name][0] in {"live_report", "live_research", "live_fund_flow"}:
                span = _data_example_span(text, kind)
                fence = _DATA_FENCE_RE.search(span.group(2)) if span else None
                if fence:
                    errors.extend(
                        f"{doc}: {kind}数据示例{error}"
                        for error in _sample_readability_errors(fence.group(1).splitlines())
                    )
        if render_sample_note(name) and _sync_sample_note(text, name) != text:
            errors.append(f"{doc}: 数据示例来源说明与采集记录不一致")

    for token in re.findall(r"每页 \d+ 条", meta["限量"]):
        if token not in text:
            errors.append(f"{doc}: 缺少限量口径 {token!r}")

    for dataset in DATASETS.get(name, ()):
        actual = _field_table_lines(text, dataset.name)
        expected = render_field_table(dataset)
        if actual != expected:
            errors.append(f"{doc}: dataset {dataset.name!r} 字段表与 DATASETS 不一致")
        if dataset.report:
            section = (_dataset_section(text, dataset.name) or "").replace("`", "")
            missing = [name for name in dataset.report.split("/") if name.strip() not in section]
            if missing:
                errors.append(f"{doc}: dataset {dataset.name!r} 报表明细与 DATASETS 不一致")
    errors.extend(check_prose(text, info, module, doc))
    return errors


def sync_registry(write: bool) -> int:
    """把注册表内文档的机械章节同步为代码元数据。"""
    changed = 0
    for name, (module_relative, doc_relative) in _DOC_REGISTRY.items():
        path = _REPO_ROOT / doc_relative
        original = path.read_text(encoding="utf-8")
        text = sync_doc(
            original,
            interface_info(name),
            provenance(_REPO_ROOT / module_relative, name),
        )
        if text == original:
            print(f"已同步 {doc_relative}")
            continue
        changed += 1
        if write:
            path.write_text(text, encoding="utf-8")
            print(f"已更新 {doc_relative}")
        else:
            print(f"待更新 {doc_relative}（加 --write 落盘）")
    print(f"机械章节检查完成：{len(_DOC_REGISTRY)} 个接口，变更 {changed} 个")
    return 0


def check_registry() -> dict[str, list[str]]:
    """检查 _DOC_REGISTRY 中的全部接口文档。"""
    results: dict[str, list[str]] = {}
    for name, (module_relative, doc_relative) in _DOC_REGISTRY.items():
        errors = check_doc(
            interface_info(name),
            _REPO_ROOT / module_relative,
            _REPO_ROOT / doc_relative,
        )
        results[name] = errors
    return results


def write_doc(path: Path, content: str) -> None:
    if path.exists():
        raise FileExistsError(f"目标文档已存在，拒绝覆盖：{path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="按 catalog 与模块溯源生成接口文档骨架")
    parser.add_argument("name", nargs="?", help="接口名，如 shareholder_data_em")
    parser.add_argument("--module", help="渠道叶子模块（仓库相对路径）")
    parser.add_argument(
        "--output",
        help="输出文档路径；默认 .arts/interface_docs/<接口>.md；--check 时为待校验文档",
    )
    parser.add_argument("--write", action="store_true", help="写入文件（默认只打印）")
    parser.add_argument("--check", action="store_true", help="校验现有文档的机械章节")
    parser.add_argument("--all", action="store_true", help="配合 --check 校验注册表中的全部文档")
    parser.add_argument(
        "--sync",
        action="store_true",
        help="同步注册表内文档的全部机械章节；默认 dry-run",
    )
    args = parser.parse_args(argv)

    if args.sync:
        if args.check:
            print("--sync 不能与 --check 同时使用", file=sys.stderr)
            return 2
        return sync_registry(args.write)

    if args.check:
        if args.all:
            results = check_registry()
            for _name, errors in results.items():
                for error in errors:
                    print(error, file=sys.stderr)
            failed = sum(bool(errors) for errors in results.values())
            print(f"已校验 {len(results)} 个接口，失败 {failed} 个")
            return 1 if failed else 0
        if not args.name or not args.module or not args.output:
            print("--check 需要 name、--module 和 --output", file=sys.stderr)
            return 2
        module = (_REPO_ROOT / args.module).resolve()
        doc = Path(args.output) if Path(args.output).is_absolute() else _REPO_ROOT / args.output
        if not module.is_file() or not doc.is_file():
            print(f"模块或文档不存在：{args.module} / {args.output}", file=sys.stderr)
            return 1
        try:
            errors = check_doc(interface_info(args.name), module, doc)
        except (EmError, ImportError, ValueError, KeyError) as exc:
            print(f"校验失败：{exc}", file=sys.stderr)
            return 1
        for error in errors:
            print(error, file=sys.stderr)
        return 1 if errors else 0

    if args.all:
        print("--all 只能与 --check 一起使用", file=sys.stderr)
        return 2
    if not args.name or not args.module:
        print("生成草稿需要 name 和 --module", file=sys.stderr)
        return 2
    module = (_REPO_ROOT / args.module).resolve()
    if not module.is_file():
        print(f"模块不存在：{args.module}", file=sys.stderr)
        return 1
    try:
        content = build_doc(interface_info(args.name), module)
    except (EmError, ImportError, ValueError, KeyError) as exc:
        print(f"生成失败：{exc}", file=sys.stderr)
        return 1

    output = Path(args.output) if args.output else _DEFAULT_DRAFT_DIR / f"{args.name}.md"
    if not output.is_absolute():
        output = _REPO_ROOT / output
    if not args.write:
        print(content)
        print(f"\n（未写入；草稿路径：{_display(output)}）", file=sys.stderr)
        return 0
    try:
        write_doc(output, content)
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"已生成 {_display(output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
