"""接口检索层：提供接口发现与元数据查询能力，对齐上游同类接口检索。

核心函数返回纯 Python 结构（``list[dict]`` / ``dict``），不依赖 pandas；
``search_df`` / ``list_categories_df`` 为 DataFrame 包装（需 ``pip install pandas``）。
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any

from em.application.dataset_fields import DATASETS
from em.core.errors import InterfaceNotFoundError

if TYPE_CHECKING:
    import pandas as pd

# ------------------------------------------------------------------ 元数据

_QUOTE_FIELDS = (
    ("code", "str", "—", "证券代码"),
    ("name", "str", "—", "证券简称"),
    ("price", "float | None", "元", "最新价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("change", "float | None", "元", "涨跌额"),
    ("main_net_inflow", "float | None", "元", "主力净流入（按 period 周期）"),
    ("turnover", "float | None", "元", "成交额"),
    ("turnover_rate", "float | None", "%", "换手率"),
)

_STOCK_LIST_FIELDS = tuple(
    (
        name,
        typ,
        unit,
        "主力净流入（全市场接口不返回，恒为 None）" if name == "main_net_inflow" else desc,
    )
    for name, typ, unit, desc in _QUOTE_FIELDS
)

_KLINE_FIELDS = (
    ("date", "str", "—", "交易日期/时间（日/周/月为 YYYY-MM-DD；分钟级为 YYYY-MM-DD HH:MM）"),
    ("open", "float | None", "元", "开盘价"),
    ("close", "float | None", "元", "收盘价"),
    ("high", "float | None", "元", "最高价"),
    ("low", "float | None", "元", "最低价"),
    ("volume", "float | None", "手", "成交量"),
    ("amount", "float | None", "元", "成交额"),
    ("amplitude", "float | None", "%", "振幅"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("change", "float | None", "元", "涨跌额"),
    ("turnover_rate", "float | None", "%", "换手率"),
)

# 板块 K 线与个股共用 Kline 模型，但板块是指数：价格类字段的单位是点而不是元
_BOARD_KLINE_POINT_FIELDS = frozenset({"open", "close", "high", "low", "change"})
_BOARD_KLINE_FIELDS = tuple(
    (name, typ, "点" if name in _BOARD_KLINE_POINT_FIELDS else unit, desc)
    for name, typ, unit, desc in _KLINE_FIELDS
)

_TREND_FIELDS = (
    ("time", "str", "—", "时间 YYYY-MM-DD HH:MM"),
    ("price", "float | None", "元", "最新价"),
    ("avg_price", "float | None", "元", "均价"),
    ("high", "float | None", "元", "该分钟最高"),
    ("low", "float | None", "元", "该分钟最低"),
    ("volume", "float | None", "手", "成交量"),
    ("amount", "float | None", "元", "成交额"),
    ("avg_price2", "float | None", "元", "均价（3 位精度，f58）"),
)

_HSGT_FUND_MIN_FIELDS = (
    ("date", "str", "—", "交易日 YYYY-MM-DD"),
    ("time", "str", "—", "上游时间文本 H:MM"),
    ("sh_connect", "float | None", "元", "沪股通 / 港股通（沪）净流入"),
    ("sz_connect", "float | None", "元", "深股通 / 港股通（深）净流入"),
    ("total", "float | None", "元", "北向 / 南向资金合计净流入"),
)

_HSGT_FUND_MIN_SERIES_FIELDS = (
    ("market", "str", "—", "north 北向 / south 南向"),
    ("date", "str", "—", "上游返回的日期 YYYY-MM-DD"),
    ("items", "tuple[HsgtFundMinPoint, ...]", "—", "分时点序列，按时间升序"),
)

_INTRADAY_FIELDS = (
    ("time", "str", "—", "时间 HH:MM:SS"),
    ("price", "float | None", "元", "成交价"),
    ("volume", "float | None", "手", "成交量"),
    ("trades", "int | None", "笔", "上游聚合笔数"),
    ("direction", "str | None", "—", "买盘 / 卖盘 / 中性盘"),
)

_INTRADAY_SERIES_FIELDS = (
    ("code", "str", "—", "证券代码"),
    ("pre_close", "float | None", "元", "昨收"),
    ("items", "tuple[IntradayTick, ...]", "—", "逐笔序列，按时间升序"),
)

_CYQ_FIELDS = (
    ("date", "str", "—", "交易日 YYYY-MM-DD"),
    ("benefit_part", "float | None", "—", "获利比例（0–1 小数）"),
    ("average_cost", "float | None", "元", "平均成本（50% 筹码成本）"),
    ("cost_90_low", "float | None", "元", "90% 筹码成本下界"),
    ("cost_90_high", "float | None", "元", "90% 筹码成本上界"),
    ("concentration_90", "float | None", "—", "90% 集中度（0–1 小数）"),
    ("cost_70_low", "float | None", "元", "70% 筹码成本下界"),
    ("cost_70_high", "float | None", "元", "70% 筹码成本上界"),
    ("concentration_70", "float | None", "—", "70% 集中度（0–1 小数）"),
)

_CYQ_SERIES_FIELDS = (
    ("code", "str", "—", "证券代码"),
    ("name", "str", "—", "证券简称"),
    ("adjust", "str", "—", "复权方式 qfq / hfq / none"),
    ("items", "tuple[ChipDistributionPoint, ...]", "—", "筹码指标，按日期升序，最多 90 条"),
)

_FUND_FLOW_FIELDS = (
    ("date", "str", "—", "交易日期 YYYY-MM-DD"),
    ("close", "float | None", "元", "收盘价（f62）"),
    ("change_pct", "float | None", "%", "涨跌幅（f63）"),
    ("main_net_inflow", "float | None", "元", "主力净流入-净额（f52 = 大单 + 超大单）"),
    ("main_net_pct", "float | None", "%", "主力净流入-净占比（f57）"),
    ("xlarge_net_inflow", "float | None", "元", "超大单净流入-净额（f56）"),
    ("xlarge_net_pct", "float | None", "%", "超大单净流入-净占比（f61）"),
    ("large_net_inflow", "float | None", "元", "大单净流入-净额（f55）"),
    ("large_net_pct", "float | None", "%", "大单净流入-净占比（f60）"),
    ("medium_net_inflow", "float | None", "元", "中单净流入-净额（f54）"),
    ("medium_net_pct", "float | None", "%", "中单净流入-净占比（f59）"),
    ("small_net_inflow", "float | None", "元", "小单净流入-净额（f53）"),
    ("small_net_pct", "float | None", "%", "小单净流入-净占比（f58）"),
)

# 板块历史资金流字段（对齐上游同类接口，不含收盘价 / 涨跌幅）
_BOARD_FUND_FLOW_FIELDS = (
    ("date", "str", "—", "交易日期 YYYY-MM-DD"),
    ("main_net_inflow", "float | None", "元", "主力净流入-净额（f52 = 大单 + 超大单）"),
    ("main_net_pct", "float | None", "%", "主力净流入-净占比（f57）"),
    ("xlarge_net_inflow", "float | None", "元", "超大单净流入-净额（f56）"),
    ("xlarge_net_pct", "float | None", "%", "超大单净流入-净占比（f61）"),
    ("large_net_inflow", "float | None", "元", "大单净流入-净额（f55）"),
    ("large_net_pct", "float | None", "%", "大单净流入-净占比（f60）"),
    ("medium_net_inflow", "float | None", "元", "中单净流入-净额（f54）"),
    ("medium_net_pct", "float | None", "%", "中单净流入-净占比（f59）"),
    ("small_net_inflow", "float | None", "元", "小单净流入-净额（f53）"),
    ("small_net_pct", "float | None", "%", "小单净流入-净占比（f58）"),
)

# 板块列表字段（对齐上游同类接口，含上涨/下跌家数与领涨/领跌股）
_BOARD_LIST_FIELDS = (
    ("code", "str", "—", "板块代码"),
    ("name", "str", "—", "板块名称"),
    ("price", "float | None", "元", "板块指数最新点位"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("change", "float | None", "元", "涨跌额"),
    ("total_market_cap", "float | None", "元", "总市值（f20）"),
    ("turnover_rate", "float | None", "%", "换手率"),
    ("up_count", "int | None", "—", "上涨家数"),
    ("down_count", "int | None", "—", "下跌家数"),
    ("leader_code", "str | None", "—", "领涨股代码"),
    ("leader_name", "str | None", "—", "领涨股名称"),
    ("leader_change_pct", "float | None", "%", "领涨股涨跌幅"),
    ("laggard_code", "str | None", "—", "领跌股代码"),
    ("laggard_name", "str | None", "—", "领跌股名称"),
    ("laggard_change_pct", "float | None", "%", "领跌股涨跌幅"),
)

_INDEX_LIST_FIELDS = (
    ("code", "str", "—", "指数代码"),
    ("name", "str", "—", "指数名称"),
    ("market", "str | None", "—", "市场：sh / sz / bj / csi（f13 + 代码段）"),
    ("price", "float | None", "点", "最新点位（f2）"),
    ("change_pct", "float | None", "%", "涨跌幅（f3）"),
    ("change", "float | None", "点", "涨跌额（f4）"),
    ("volume", "float | None", "手", "成交量（f5）"),
    ("turnover", "float | None", "元", "成交额（f6）"),
    ("amplitude", "float | None", "%", "振幅（f7）"),
    ("high", "float | None", "点", "最高（f15）"),
    ("low", "float | None", "点", "最低（f16）"),
    ("open", "float | None", "点", "今开（f17）"),
    ("pre_close", "float | None", "点", "昨收（f18）"),
    ("volume_ratio", "float | None", "—", "量比（f10）"),
)

_HK_STOCK_LIST_FIELDS = (
    ("code", "str", "—", "港股代码（5 位）"),
    ("name", "str", "—", "证券简称"),
    ("price", "float | None", "港元", "最新价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("change", "float | None", "港元", "涨跌额"),
    ("open", "float | None", "港元", "今开"),
    ("high", "float | None", "港元", "最高"),
    ("low", "float | None", "港元", "最低"),
    ("pre_close", "float | None", "港元", "昨收"),
    ("volume", "float | None", "股", "成交量（单位股，不是手）"),
    ("turnover", "float | None", "港元", "成交额"),
)

_LIMIT_POOL_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("price", "float | None", "元", "最新价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("turnover", "float | None", "元", "成交额"),
    ("float_market_cap", "float | None", "元", "流通市值"),
    ("total_market_cap", "float | None", "元", "总市值"),
    ("turnover_rate", "float | None", "%", "换手率"),
    ("industry", "str | None", "—", "所属行业"),
    ("stat_days", "int | None", "天", "涨停统计：统计天数"),
    ("stat_limit_ups", "int | None", "次", "涨停统计：涨停次数"),
    ("limit_up_price", "float | None", "元", "涨停价（昨日涨停/强势/次新/炸板）"),
    ("seal_fund", "float | None", "元", "封板资金（涨停）/ 封单资金（跌停）"),
    ("first_seal_time", "str | None", "—", "首次封板时间 HH:MM:SS（涨停/炸板）"),
    ("last_seal_time", "str | None", "—", "最后封板时间 HH:MM:SS（涨停/跌停）"),
    ("broken_count", "int | None", "次", "炸板次数（涨停/炸板）"),
    ("limit_up_streak", "int | None", "板", "连板数（涨停）"),
    ("prev_seal_time", "str | None", "—", "昨日封板时间（昨日涨停）"),
    ("prev_limit_up_streak", "int | None", "板", "昨日连板数（昨日涨停）"),
    ("amplitude", "float | None", "%", "振幅（昨日涨停/炸板）"),
    ("speed", "float | None", "%", "涨速（昨日涨停/强势/炸板）"),
    ("volume_ratio", "float | None", "—", "量比（强势）"),
    ("new_high", "bool | None", "—", "是否 60 日新高（强势/次新）"),
    ("reason", "str | None", "—", "入选理由（强势）"),
    ("open_days", "int | None", "天", "开板几日（次新）"),
    ("open_date", "str | None", "—", "开板日期 YYYY-MM-DD（次新）"),
    ("listing_date", "str | None", "—", "上市日期 YYYY-MM-DD（次新）"),
    ("pe", "float | None", "—", "动态市盈率（跌停）"),
    ("board_turnover", "float | None", "元", "板上成交额（跌停）"),
    ("limit_down_streak", "int | None", "天", "连续跌停（跌停）"),
    ("open_count", "int | None", "次", "开板次数（跌停）"),
)

_STOCK_LIST_FULL_FIELDS = (
    ("sequence", "int", "—", "序号（按 page/size 从 1 起连续编号）"),
    ("code", "str", "—", "代码（f12）"),
    ("name", "str", "—", "名称（f14）"),
    ("price", "float | None", "元", "最新价（f2）"),
    ("change_pct", "float | None", "%", "涨跌幅（f3）"),
    ("change", "float | None", "元", "涨跌额（f4）"),
    ("volume", "float | None", "手", "成交量（f5）"),
    ("turnover", "float | None", "元", "成交额（f6）"),
    ("amplitude", "float | None", "%", "振幅（f7）"),
    ("high", "float | None", "元", "最高（f15）"),
    ("low", "float | None", "元", "最低（f16）"),
    ("open", "float | None", "元", "今开（f17）"),
    ("pre_close", "float | None", "元", "昨收（f18）"),
    ("volume_ratio", "float | None", "—", "量比（f10）"),
    ("turnover_rate", "float | None", "%", "换手率（f8）"),
    ("pe_dynamic", "float | None", "倍", "市盈率-动态（f9）"),
    ("pb", "float | None", "倍", "市净率（f23）"),
    ("total_market_cap", "float | None", "元", "总市值（f20）"),
    ("float_market_cap", "float | None", "元", "流通市值（f21）"),
    ("speed", "float | None", "%", "涨速（f22）"),
    ("change_5min", "float | None", "%", "5分钟涨跌（f11）"),
    ("change_60d", "float | None", "%", "60日涨跌幅（f24）"),
    ("change_ytd", "float | None", "%", "年初至今涨跌幅（f25）"),
)
_STOCK_LIST_FULL_PAGE_FIELDS = (
    ("total", "int", "—", "A 股快照总数"),
    ("items", "tuple[StockListFullItem, ...]", "—", "本页 A 股全字段实时列表"),
)
_HK_STOCK_LIST_FULL_FIELDS = (
    ("sequence", "int", "—", "序号（按 page/size 从 1 起连续编号）"),
    ("code", "str", "—", "代码（f12）"),
    ("name", "str", "—", "名称（f14）"),
    ("price", "float | None", "港元", "最新价（f2）"),
    ("change", "float | None", "港元", "涨跌额（f4）"),
    ("change_pct", "float | None", "%", "涨跌幅（f3）"),
    ("open", "float | None", "港元", "今开（f17）"),
    ("high", "float | None", "港元", "最高（f15）"),
    ("low", "float | None", "港元", "最低（f16）"),
    ("pre_close", "float | None", "港元", "昨收（f18）"),
    ("volume", "float | None", "股", "成交量（f5，单位股）"),
    ("turnover", "float | None", "港元", "成交额（f6）"),
)
_HK_STOCK_LIST_FULL_PAGE_FIELDS = (
    ("total", "int", "—", "港股快照总数"),
    ("items", "tuple[HkStockListFullItem, ...]", "—", "本页港股全字段实时列表"),
)

_BOARD_LIST_FULL_FIELDS = (
    ("sequence", "int", "—", "排名（按 page/size 从 1 起连续编号）"),
    ("name", "str", "—", "板块名称（f14）"),
    ("code", "str", "—", "板块代码（f12）"),
    ("price", "float | None", "点", "最新价（f2）"),
    ("change", "float | None", "点", "涨跌额（f4）"),
    ("change_pct", "float | None", "%", "涨跌幅（f3）"),
    ("total_market_cap", "float | None", "元", "总市值（f20）"),
    ("turnover_rate", "float | None", "%", "换手率（f8）"),
    ("up_count", "int | None", "家", "上涨家数（f104）"),
    ("down_count", "int | None", "家", "下跌家数（f105）"),
    ("leader_name", "str | None", "—", "领涨股票（f128）"),
    ("leader_change_pct", "float | None", "%", "领涨股票-涨跌幅（f136）"),
    ("leader_code", "str | None", "—", "领涨股票-代码（f140）"),
)
_BOARD_LIST_FULL_PAGE_FIELDS = (
    ("total", "int", "—", "板块总数"),
    ("items", "tuple[BoardListFullItem, ...]", "—", "本页板块列表完整结果"),
)

_BOARD_CONSTITUENT_FULL_FIELDS = (
    ("sequence", "int", "—", "页内连续序号（按 page/size 从 1 起）"),
    ("code", "str", "—", "股票代码（f12）"),
    ("name", "str", "—", "股票简称（f14）"),
    ("price", "float | None", "元", "最新价（f2）"),
    ("change_pct", "float | None", "%", "涨跌幅（f3）"),
    ("change", "float | None", "元", "涨跌额（f4）"),
    ("volume", "float | None", "手", "成交量（f5）"),
    ("turnover", "float | None", "元", "成交额（f6）"),
    ("amplitude", "float | None", "%", "振幅（f7）"),
    ("high", "float | None", "元", "最高（f15）"),
    ("low", "float | None", "元", "最低（f16）"),
    ("open", "float | None", "元", "今开（f17）"),
    ("pre_close", "float | None", "元", "昨收（f18）"),
    ("turnover_rate", "float | None", "%", "换手率（f8）"),
    ("pe_dynamic", "float | None", "倍", "市盈率-动态（f9）"),
    ("pb", "float | None", "倍", "市净率（f23）"),
    ("main_net_inflow", "float | None", "元", "主力净流入（f62）"),
)
_BOARD_CONSTITUENT_FULL_PAGE_FIELDS = (
    ("total", "int", "—", "板块成分股总数"),
    ("items", "tuple[BoardConstituent, ...]", "—", "本页成分股完整行情"),
)

_BOARD_SPOT_FIELDS = (
    ("code", "str", "—", "板块代码（f57）"),
    ("name", "str", "—", "板块名称（f58）"),
    ("price", "float | None", "点", "最新点位（f43）"),
    ("high", "float | None", "点", "最高点位（f44）"),
    ("low", "float | None", "点", "最低点位（f45）"),
    ("open", "float | None", "点", "开盘点位（f46）"),
    ("volume", "float | None", "手", "成交量（f47，上游原值）"),
    ("turnover", "float | None", "元", "成交额（f48，上游原值）"),
    ("change_pct", "float | None", "%", "涨跌幅（f170）"),
    ("amplitude", "float | None", "%", "振幅（f171）"),
    ("turnover_rate", "float | None", "%", "换手率（f168）"),
    ("change", "float | None", "点", "涨跌额（f169）"),
)

_STOCK_INFO_FIELDS = (
    ("code", "str", "—", "股票代码（f57）"),
    ("name", "str", "—", "股票简称（f58）"),
    ("market", "str | None", "—", "市场（规范化后的查询值）"),
    ("industry", "str | None", "—", "所属行业（f127）"),
    ("listing_date", "str | None", "—", "上市日期 YYYY-MM-DD（f189）"),
    ("price", "float | None", "元", "最新价（f43）"),
    ("total_shares", "float | None", "股", "总股本（f84）"),
    ("float_shares", "float | None", "股", "流通股（f85）"),
    ("total_market_cap", "float | None", "元", "总市值（f116）"),
    ("float_market_cap", "float | None", "元", "流通市值（f117）"),
)

_STOCK_VALUATION_FIELDS = (
    ("date", "str | None", "—", "数据日期 YYYY-MM-DD"),
    ("close", "float | None", "元", "当日收盘价"),
    ("change_pct", "float | None", "%", "当日涨跌幅"),
    ("market_cap", "float | None", "元", "总市值"),
    ("float_market_cap", "float | None", "元", "流通市值"),
    ("total_shares", "float | None", "股", "总股本"),
    ("float_shares", "float | None", "股", "流通股本"),
    ("pe_ttm", "float | None", "—", "市盈率 TTM"),
    ("pe_static", "float | None", "—", "静态市盈率"),
    ("pb", "float | None", "—", "市净率"),
    ("peg", "float | None", "—", "PEG"),
    ("pcf", "float | None", "—", "市现率"),
    ("ps", "float | None", "—", "市销率"),
)

_STOCK_REPURCHASE_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("latest_price", "float | None", "元", "最新价"),
    ("planned_price_cap", "float | None", "元", "计划回购价格上限"),
    ("planned_shares_min", "float | None", "股", "计划回购数量下限"),
    ("planned_shares_max", "float | None", "股", "计划回购数量上限"),
    ("share_ratio_min", "float | None", "%", "占公告前一日总股本比例下限"),
    ("share_ratio_max", "float | None", "%", "占公告前一日总股本比例上限"),
    ("planned_amount_min", "float | None", "元", "计划回购金额下限"),
    ("planned_amount_max", "float | None", "元", "计划回购金额上限"),
    ("start_date", "str | None", "—", "回购起始时间"),
    ("progress", "str | None", "—", "实施进度"),
    ("repurchased_price_min", "float | None", "元", "已回购股份价格下限"),
    ("repurchased_price_max", "float | None", "元", "已回购股份价格上限"),
    ("repurchased_shares", "float | None", "股", "已回购股份数量"),
    ("repurchased_amount", "float | None", "元", "已回购金额"),
    ("latest_notice_date", "str | None", "—", "最新公告日期"),
)

_STOCK_SUSPENSION_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str | None", "—", "股票简称"),
    ("suspend_start_date", "str | None", "—", "停牌开始日期"),
    ("suspend_end_date", "str | None", "—", "停牌截止日期"),
    ("duration", "str | None", "—", "停牌期限"),
    ("reason", "str | None", "—", "停牌原因"),
    ("market", "str | None", "—", "所属市场"),
    ("expected_resume_date", "str | None", "—", "预计复牌日期"),
)

_STOCK_BID_ASK_FIELDS = (
    ("code", "str", "—", "股票代码（f57）"),
    ("name", "str", "—", "股票简称（f58）"),
    ("market", "str | None", "—", "市场（规范化后的查询值）"),
    ("price", "float | None", "元", "最新价（f43）"),
    ("avg_price", "float | None", "元", "均价（f71）"),
    ("open", "float | None", "元", "今开（f46）"),
    ("high", "float | None", "元", "最高（f44）"),
    ("low", "float | None", "元", "最低（f45）"),
    ("pre_close", "float | None", "元", "昨收（f60）"),
    ("limit_up", "float | None", "元", "涨停价（f51），无涨跌幅限制时为 None"),
    ("limit_down", "float | None", "元", "跌停价（f52），无涨跌幅限制时为 None"),
    ("volume", "float | None", "手", "总手（f47）"),
    ("turnover", "float | None", "元", "成交额（f48）"),
    ("outer_volume", "float | None", "手", "外盘（f49）"),
    ("volume_ratio", "float | None", "—", "量比（f50）"),
    (
        "bids",
        "tuple[OrderLevel, ...]",
        "元 / 手",
        "买一 ~ 买五，下标 0 为买一（f19/f20 … f11/f12）",
    ),
    (
        "asks",
        "tuple[OrderLevel, ...]",
        "元 / 手",
        "卖一 ~ 卖五，下标 0 为卖一（f39/f40 … f31/f32）",
    ),
)

_STOCK_CHANGES_FIELDS = (
    ("time", "str", "—", "异动时间 HH:MM:SS（上游不给日期，属于最近一个交易日）"),
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("change_type", "str | None", "—", "异动类型（英文，如 big_buy）"),
    ("price", "float | None", "元", "异动时的价格（大笔买卖为成交价）"),
    ("change_pct", "float | None", "%", "异动时的涨跌幅"),
    ("volume", "float | None", "股", "成交量 / 挂单量（仅大笔买入卖出、有大买盘卖盘）"),
    ("amount", "float | None", "元", "成交额 / 挂单金额（仅大笔买入卖出、有大买盘卖盘）"),
    ("info", "str | None", "—", "上游原始相关信息（逗号分隔，各类型格式不同）"),
)

_BOARD_CHANGES_FIELDS = (
    ("code", "str", "—", "板块代码，可传给 board_kline_em 等板块接口"),
    ("name", "str", "—", "板块名称"),
    ("change_pct", "float | None", "%", "板块涨跌幅"),
    ("main_net_inflow", "float | None", "元", "主力净流入（上游单位万元，已换算）"),
    ("change_count", "int | None", "次", "板块异动总次数（含未公开类型）"),
    ("top_stock_code", "str | None", "—", "异动最频繁个股：代码"),
    ("top_stock_name", "str | None", "—", "异动最频繁个股：名称"),
    ("top_stock_market", "str | None", "—", "异动最频繁个股：sh / sz / bj"),
    (
        "top_stock_change_type",
        "str | None",
        "—",
        "异动最频繁个股：所属异动类型（未公开类型为 None）",
    ),
    (
        "type_counts",
        "tuple[ChangeTypeCount, ...]",
        "次",
        "各类异动次数（change_type / count），只含 22 种已知类型",
    ),
)

_FUND_LIST_FIELDS = (
    ("code", "str", "—", "基金代码"),
    ("name", "str", "—", "基金简称"),
    ("market", "str | None", "—", "市场：sh / sz（f13 前缀 1 / 0）"),
    ("price", "float | None", "元", "最新价（f2）"),
    ("iopv", "float | None", "元", "IOPV 实时估值（f441，LOF 与货币 ETF 为 None）"),
    ("discount_rate", "float | None", "%", "基金折价率（f402，负值表示溢价）"),
    ("change_pct", "float | None", "%", "涨跌幅（f3）"),
    ("change", "float | None", "元", "涨跌额（f4）"),
    ("volume", "float | None", "手", "成交量（f5）"),
    ("turnover", "float | None", "元", "成交额（f6）"),
    ("open", "float | None", "元", "开盘价（f17）"),
    ("high", "float | None", "元", "最高价（f15）"),
    ("low", "float | None", "元", "最低价（f16）"),
    ("pre_close", "float | None", "元", "昨收（f18）"),
    ("turnover_rate", "float | None", "%", "换手率（f8）"),
    ("float_market_cap", "float | None", "元", "流通市值（f21）"),
    ("total_market_cap", "float | None", "元", "总市值（f20）"),
)


_BILLBOARD_DETAIL_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("trade_date", "str | None", "—", "上榜日 YYYY-MM-DD"),
    ("reason", "str | None", "—", "上榜原因（同股同日多个原因时为多条记录）"),
    ("interpretation", "str | None", "—", "解读，如“2家机构卖出，成功率18.37%”"),
    ("close", "float | None", "元", "收盘价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("net_buy", "float | None", "元", "龙虎榜净买额"),
    ("buy", "float | None", "元", "龙虎榜买入额"),
    ("sell", "float | None", "元", "龙虎榜卖出额"),
    ("billboard_turnover", "float | None", "元", "龙虎榜成交额"),
    ("turnover", "float | None", "元", "市场总成交额"),
    ("net_buy_ratio", "float | None", "%", "净买额占总成交比"),
    ("billboard_turnover_ratio", "float | None", "%", "龙虎榜成交额占总成交比"),
    ("turnover_rate", "float | None", "%", "换手率"),
    ("float_market_cap", "float | None", "元", "流通市值"),
    ("change_after_1d", "float | None", "%", "上榜后 1 日涨跌幅（未到期为 None）"),
    ("change_after_2d", "float | None", "%", "上榜后 2 日涨跌幅"),
    ("change_after_5d", "float | None", "%", "上榜后 5 日涨跌幅"),
    ("change_after_10d", "float | None", "%", "上榜后 10 日涨跌幅"),
)

_MARKET_FIELD = ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em")
_PERIOD_CHANGE_FIELDS = (
    ("change_1mo", "float | None", "%", "近 1 个月涨跌幅"),
    ("change_3mo", "float | None", "%", "近 3 个月涨跌幅"),
    ("change_6mo", "float | None", "%", "近 6 个月涨跌幅"),
    ("change_1y", "float | None", "%", "近 1 年涨跌幅"),
)

_BILLBOARD_STOCK_STATS_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    _MARKET_FIELD,
    ("latest_date", "str | None", "—", "最近上榜日 YYYY-MM-DD"),
    ("close", "float | None", "元", "收盘价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("billboard_times", "int | None", "次", "上榜次数"),
    ("net_buy", "float | None", "元", "龙虎榜净买额"),
    ("buy", "float | None", "元", "龙虎榜买入额"),
    ("sell", "float | None", "元", "龙虎榜卖出额"),
    ("billboard_turnover", "float | None", "元", "龙虎榜总成交额"),
    ("institution_buy_times", "int | None", "次", "买方机构次数"),
    ("institution_sell_times", "int | None", "次", "卖方机构次数"),
    ("institution_net_buy", "float | None", "元", "机构买入净额"),
    ("institution_buy", "float | None", "元", "机构买入总额"),
    ("institution_sell", "float | None", "元", "机构卖出总额"),
    *_PERIOD_CHANGE_FIELDS,
)

_BILLBOARD_INSTITUTION_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    _MARKET_FIELD,
    ("trade_date", "str | None", "—", "上榜日 YYYY-MM-DD"),
    ("reason", "str | None", "—", "上榜原因（同股同日多个原因时为多条记录，各自统计，不能相加）"),
    ("close", "float | None", "元", "收盘价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("buy_institutions", "int | None", "家", "买方机构数"),
    ("sell_institutions", "int | None", "家", "卖方机构数"),
    ("institution_buy", "float | None", "元", "机构买入总额"),
    ("institution_sell", "float | None", "元", "机构卖出总额"),
    ("institution_net_buy", "float | None", "元", "机构买入净额"),
    ("turnover", "float | None", "元", "市场总成交额"),
    ("net_buy_ratio", "float | None", "%", "机构净买额占总成交额比"),
    ("turnover_rate", "float | None", "%", "换手率"),
    ("float_market_cap", "float | None", "元", "流通市值（上游亿元，已换算）"),
    ("change_after_1d", "float | None", "%", "上榜后 1 日涨跌幅（未到期为 None）"),
    ("change_after_2d", "float | None", "%", "上榜后 2 日涨跌幅"),
    ("change_after_3d", "float | None", "%", "上榜后 3 日涨跌幅"),
    ("change_after_5d", "float | None", "%", "上榜后 5 日涨跌幅"),
    ("change_after_10d", "float | None", "%", "上榜后 10 日涨跌幅"),
)

_BILLBOARD_INSTITUTION_STATS_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    _MARKET_FIELD,
    ("close", "float | None", "元", "收盘价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("billboard_turnover", "float | None", "元", "龙虎榜成交金额"),
    ("billboard_times", "int | None", "次", "上榜次数"),
    ("institution_buy", "float | None", "元", "机构买入额"),
    ("institution_buy_times", "int | None", "次", "机构买入次数"),
    ("institution_sell", "float | None", "元", "机构卖出额"),
    ("institution_sell_times", "int | None", "次", "机构卖出次数"),
    ("institution_net_buy", "float | None", "元", "机构净买额"),
    *_PERIOD_CHANGE_FIELDS,
)

_BILLBOARD_BRANCH_ACTIVE_FIELDS = (
    ("branch_code", "str", "—", "营业部代码，可传给 billboard_branch_trades_em"),
    ("branch_name", "str", "—", "营业部名称"),
    ("trade_date", "str | None", "—", "上榜日 YYYY-MM-DD"),
    ("buy_stock_count", "int | None", "只", "买入个股数"),
    ("sell_stock_count", "int | None", "只", "卖出个股数"),
    ("buy", "float | None", "元", "买入总金额"),
    ("sell", "float | None", "元", "卖出总金额"),
    ("net_buy", "float | None", "元", "总买卖净额"),
    (
        "stocks",
        "str | None",
        "—",
        "当日买入或卖出过的全部上榜股票的简称，空格分隔（东财页面叫“买入股票”，实际含只卖出的）",
    ),
    ("stock_codes", "tuple[str, ...]", "—", "上述股票的代码，与 stocks 一一对应"),
)

_BILLBOARD_BRANCH_RANK_FIELDS = (
    ("branch_code", "str", "—", "营业部代码，可传给 billboard_branch_trades_em"),
    ("branch_name", "str", "—", "营业部名称"),
    *(
        field
        for days in (1, 2, 3, 5, 10)
        for field in (
            (f"buy_times_{days}d", "int | None", "次", f"上榜后 {days} 天：买入次数"),
            (f"avg_change_{days}d", "float | None", "%", f"上榜后 {days} 天：平均涨幅"),
            (f"rise_prob_{days}d", "float | None", "%", f"上榜后 {days} 天：上涨概率"),
        )
    ),
)

_BILLBOARD_BRANCH_STATS_FIELDS = (
    ("branch_code", "str", "—", "营业部代码，可传给 billboard_branch_trades_em"),
    ("branch_name", "str", "—", "营业部名称"),
    ("billboard_turnover", "float | None", "元", "龙虎榜成交金额"),
    ("billboard_times", "int | None", "次", "上榜次数"),
    ("buy", "float | None", "元", "买入额"),
    ("buy_times", "int | None", "次", "买入次数"),
    ("sell", "float | None", "元", "卖出额"),
    ("sell_times", "int | None", "次", "卖出次数"),
)

_BILLBOARD_BRANCH_TRADES_FIELDS = (
    ("branch_code", "str", "—", "营业部代码"),
    ("branch_name", "str", "—", "营业部名称"),
    ("branch_short_name", "str | None", "—", "营业部简称"),
    ("trade_date", "str | None", "—", "交易日期 YYYY-MM-DD"),
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    _MARKET_FIELD,
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("buy", "float | None", "元", "买入金额（该营业部只卖出时为 None）"),
    ("sell", "float | None", "元", "卖出金额（该营业部只买入时为 None）"),
    ("net_buy", "float | None", "元", "净额"),
    ("reason", "str | None", "—", "上榜原因（同股同日多个原因时为多条记录）"),
    ("change_after_1d", "float | None", "%", "1 日后涨跌幅（未到期为 None）"),
    ("change_after_2d", "float | None", "%", "2 日后涨跌幅"),
    ("change_after_3d", "float | None", "%", "3 日后涨跌幅"),
    ("change_after_5d", "float | None", "%", "5 日后涨跌幅"),
    ("change_after_10d", "float | None", "%", "10 日后涨跌幅"),
    ("change_after_20d", "float | None", "%", "20 日后涨跌幅"),
    ("change_after_30d", "float | None", "%", "30 日后涨跌幅"),
)

_BILLBOARD_STOCK_DATES_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("trade_date", "str | None", "—", "上榜日 YYYY-MM-DD，可传给 billboard_stock_em 的 date"),
)

_BILLBOARD_STOCK_FIELDS = (
    ("code", "str", "—", "股票代码"),
    _MARKET_FIELD,
    ("trade_date", "str | None", "—", "上榜日 YYYY-MM-DD"),
    ("reason", "str | None", "—", "上榜原因（同一天多个原因时每个原因各有一组席位）"),
    ("branch_code", "str | None", "—", '营业部代码（机构专用为 "0"）'),
    ("branch_name", "str | None", "—", "交易营业部名称"),
    ("buy", "float | None", "元", "买入金额"),
    ("buy_ratio", "float | None", "%", "买入金额占总成交比例（上游比例，已换算）"),
    ("sell", "float | None", "元", "卖出金额"),
    ("sell_ratio", "float | None", "%", "卖出金额占总成交比例（上游比例，已换算）"),
    ("net_buy", "float | None", "元", "净额"),
    ("close", "float | None", "元", "收盘价"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("turnover", "float | None", "元", "总成交额（该上榜原因统计区间内）"),
)

_BLOCK_TRADE_MARKET_DAILY_FIELDS = (
    ("trade_date", "str", "—", "交易日期 YYYY-MM-DD"),
    ("sh_index", "float | None", "点", "上证指数收盘点位"),
    ("sh_index_change_pct", "float | None", "%", "上证指数涨跌幅"),
    ("amount", "float | None", "元", "大宗交易成交总额（只含 A 股）"),
    ("premium_amount", "float | None", "元", "溢价成交总额"),
    ("premium_ratio", "float | None", "%", "溢价成交总额占比"),
    ("discount_amount", "float | None", "元", "折价成交总额"),
    ("discount_ratio", "float | None", "%", "折价成交总额占比"),
)

_BLOCK_TRADE_DETAIL_FIELDS = (
    ("code", "str", "—", "证券代码"),
    ("name", "str", "—", "证券简称"),
    _MARKET_FIELD,
    ("trade_date", "str | None", "—", "交易日期 YYYY-MM-DD"),
    ("change_pct", "float | None", "%", "当日涨跌幅"),
    ("close", "float | None", "元", "当日收盘价"),
    ("price", "float | None", "元", "成交价"),
    ("premium_rate", "float | None", "%", "折溢率 = 成交价 / 收盘价 - 1（上游比例，已换算）"),
    (
        "volume",
        "float | None",
        "股 / 份 / 手",
        "成交量，上游原值：A 股、B 股为股，基金为份，债券 2015 年以来为手（1 手 = 10 张）",
    ),
    ("amount", "float | None", "元", "成交额（B 股为交易币种）"),
    ("float_market_cap_ratio", "float | None", "%", "成交额 / 流通市值（仅 A 股有）"),
    ("buyer_code", "str | None", "—", '买方营业部代码（机构专用为 "0"）'),
    ("buyer_name", "str | None", "—", "买方营业部"),
    ("seller_code", "str | None", "—", '卖方营业部代码（机构专用为 "0"）'),
    ("seller_name", "str | None", "—", "卖方营业部"),
    ("change_after_1d", "float | None", "%", "1 日后涨跌幅（仅 A 股有；未到期为 None）"),
    ("change_after_5d", "float | None", "%", "5 日后涨跌幅"),
    ("change_after_10d", "float | None", "%", "10 日后涨跌幅"),
    ("change_after_20d", "float | None", "%", "20 日后涨跌幅"),
)

_BLOCK_TRADE_STOCK_DAILY_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    _MARKET_FIELD,
    ("trade_date", "str | None", "—", "交易日期 YYYY-MM-DD"),
    ("change_pct", "float | None", "%", "当日涨跌幅"),
    ("close", "float | None", "元", "当日收盘价"),
    ("avg_price", "float | None", "元", "成交均价（各笔成交价按成交量加权）"),
    ("premium_rate", "float | None", "%", "折溢率 = 成交均价 / 收盘价 - 1（上游比例，已换算）"),
    ("deal_times", "int | None", "笔", "成交笔数"),
    ("premium_times", "int | None", "笔", "其中溢价成交的笔数"),
    ("discount_times", "int | None", "笔", "其中折价成交的笔数"),
    ("volume", "float | None", "股", "成交总量（上游万股，已换算）"),
    ("amount", "float | None", "元", "成交总额（上游万元，已换算）"),
    ("float_market_cap_ratio", "float | None", "%", "成交总额 / 流通市值"),
    ("change_after_1d", "float | None", "%", "1 日后涨跌幅（未到期为 None）"),
    ("change_after_5d", "float | None", "%", "5 日后涨跌幅"),
    ("change_after_10d", "float | None", "%", "10 日后涨跌幅"),
    ("change_after_20d", "float | None", "%", "20 日后涨跌幅"),
)

_BLOCK_TRADE_STOCK_STATS_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    _MARKET_FIELD,
    ("close", "float | None", "元", "最近上榜日的收盘价"),
    ("change_pct", "float | None", "%", "最近上榜日的涨跌幅"),
    ("latest_date", "str | None", "—", "最近上榜日 YYYY-MM-DD（周期内最后一次有大宗交易的交易日）"),
    ("deal_times", "int | None", "笔", "成交笔数（东财页面叫“上榜次数”）"),
    ("premium_times", "int | None", "笔", "其中溢价成交的笔数"),
    ("discount_times", "int | None", "笔", "其中折价成交的笔数"),
    ("amount", "float | None", "元", "总成交额（上游万元，已换算）"),
    (
        "premium_rate",
        "float | None",
        "%",
        "折溢率 = 总成交额 / Σ(成交量 × 当日收盘价) - 1（上游比例，已换算）",
    ),
    ("float_market_cap_ratio", "float | None", "%", "成交总额 / 流通市值（各笔之和）"),
    *(
        (
            f"avg_change_after_{days}d",
            "float | None",
            "%",
            f"上榜日后 {days} 日平均涨跌幅（已到期各笔之和 ÷ 全部笔数）",
        )
        for days in (1, 5, 10, 20)
    ),
)

_BLOCK_TRADE_BRANCH_ACTIVE_FIELDS = (
    ("branch_code", "str", "—", '营业部代码（机构专用为 "0"）'),
    ("branch_name", "str", "—", "营业部名称"),
    ("latest_date", "str | None", "—", "最近上榜日 YYYY-MM-DD（周期内最后一次买入或卖出的交易日）"),
    ("buy_times", "int | None", "笔", "买入笔数"),
    ("sell_times", "int | None", "笔", "卖出笔数"),
    ("buy", "float | None", "元", "买入金额（上游万元，已换算）"),
    ("sell", "float | None", "元", "卖出金额（上游万元，已换算）"),
    ("net_buy", "float | None", "元", "净买入额 = 买入 - 卖出"),
    ("buy_stocks", "str | None", "—", "买入股票的简称，空格分隔；只卖出的营业部为 None"),
    ("buy_stock_codes", "tuple[str, ...]", "—", "买入股票的代码，与 buy_stocks 一一对应"),
)

_BLOCK_TRADE_BRANCH_RANK_FIELDS = (
    ("branch_code", "str", "—", '营业部代码（机构专用为 "0"）'),
    ("branch_name", "str", "—", "营业部名称"),
    *(
        field
        for days in (1, 5, 10, 20)
        for field in (
            (
                f"buy_times_{days}d",
                "int | None",
                "次",
                f"上榜后 {days} 天：买入次数（只算已到期的买入；该档没有时为 None）",
            ),
            (f"avg_change_{days}d", "float | None", "%", f"上榜后 {days} 天：平均涨幅"),
            (f"rise_prob_{days}d", "float | None", "%", f"上榜后 {days} 天：上涨概率"),
        )
    ),
)


_EARNINGS_REPORT_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("report_date", "str | None", "—", "报告期 YYYY-MM-DD"),
    ("eps", "float | None", "元", "基本每股收益"),
    ("deducted_eps", "float | None", "元", "扣非每股收益（年报才有，其余报告期多为 None）"),
    ("revenue", "float | None", "元", "营业总收入"),
    ("revenue_yoy", "float | None", "%", "营业总收入同比增长"),
    ("revenue_qoq", "float | None", "%", "营业总收入季度环比增长"),
    ("net_profit", "float | None", "元", "归属于母公司股东的净利润"),
    ("net_profit_yoy", "float | None", "%", "净利润同比增长"),
    ("net_profit_qoq", "float | None", "%", "净利润季度环比增长"),
    ("bps", "float | None", "元", "每股净资产"),
    ("roe", "float | None", "%", "加权平均净资产收益率"),
    ("cash_flow_per_share", "float | None", "元", "每股经营现金流量"),
    ("gross_margin", "float | None", "%", "销售毛利率"),
    (
        "dividend_plan",
        "str | None",
        "—",
        "利润分配方案，如“10派3.60元(含税,扣税后3.24元)”（年报、中报才有）",
    ),
    ("dividend_yield", "float | None", "%", "股息率（有现金分红方案时才有）"),
    ("industry", "str | None", "—", "所处行业"),
    ("notice_date", "str | None", "—", "首次公告日期 YYYY-MM-DD"),
    ("update_date", "str | None", "—", "最新公告日期 YYYY-MM-DD（有更正公告时晚于首次公告日期）"),
)

_EARNINGS_EXPRESS_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("report_date", "str | None", "—", "报告期 YYYY-MM-DD"),
    ("eps", "float | None", "元", "基本每股收益"),
    ("revenue", "float | None", "元", "营业收入"),
    ("revenue_prev_year", "float | None", "元", "去年同期营业收入"),
    ("revenue_yoy", "float | None", "%", "营业收入同比增长"),
    ("revenue_qoq", "float | None", "%", "营业收入季度环比增长"),
    ("net_profit", "float | None", "元", "归属于母公司股东的净利润"),
    ("net_profit_prev_year", "float | None", "元", "去年同期净利润"),
    ("net_profit_yoy", "float | None", "%", "净利润同比增长"),
    ("net_profit_qoq", "float | None", "%", "净利润季度环比增长"),
    ("bps", "float | None", "元", "每股净资产"),
    ("roe", "float | None", "%", "加权平均净资产收益率"),
    ("industry", "str | None", "—", "所处行业"),
    ("notice_date", "str | None", "—", "公告日期 YYYY-MM-DD"),
    ("update_date", "str | None", "—", "最新公告日期 YYYY-MM-DD"),
)

_EARNINGS_FORECAST_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("report_date", "str | None", "—", "报告期 YYYY-MM-DD"),
    ("notice_date", "str | None", "—", "公告日期 YYYY-MM-DD"),
    (
        "indicator",
        "str | None",
        "—",
        "预测指标，如“归属于上市公司股东的净利润”“每股收益”（一家公司每项指标一行）",
    ),
    ("summary", "str | None", "—", "业绩变动的文字说明"),
    (
        "forecast_value",
        "float | None",
        "元",
        "预测数值：上下限的均值（指标为每股收益时单位是元 / 股）",
    ),
    ("lower", "float | None", "元", "预测下限"),
    ("upper", "float | None", "元", "预测上限"),
    ("change_pct", "float | None", "%", "业绩变动幅度：同比变动上下限的均值"),
    ("change_pct_lower", "float | None", "%", "同比变动幅度下限"),
    ("change_pct_upper", "float | None", "%", "同比变动幅度上限"),
    ("reason", "str | None", "—", "业绩变动原因"),
    (
        "forecast_type",
        "str | None",
        "—",
        "预告类型：预增 / 预减 / 略增 / 略减 / 扭亏 / 首亏 / 续亏 / 续盈 / 减亏 / 增亏 / 不确定",
    ),
    ("prev_year", "float | None", "元", "上年同期值"),
)

_EARNINGS_SCHEDULE_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("report_date", "str | None", "—", "报告期 YYYY-MM-DD"),
    ("first_appoint_date", "str | None", "—", "首次预约披露日期 YYYY-MM-DD"),
    ("first_change_date", "str | None", "—", "第一次变更后的预约日期（没有变更为 None）"),
    ("second_change_date", "str | None", "—", "第二次变更后的预约日期"),
    ("third_change_date", "str | None", "—", "第三次变更后的预约日期"),
    ("appoint_date", "str | None", "—", "当前生效的预约披露日期（最后一次变更后的日期）"),
    ("actual_date", "str | None", "—", "实际披露日期（尚未披露为 None）"),
)

_BALANCE_SHEET_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("industry", "str | None", "—", "所处行业"),
    ("report_date", "str | None", "—", "报告期 YYYY-MM-DD"),
    ("notice_date", "str | None", "—", "公告日期 YYYY-MM-DD"),
    ("cash", "float | None", "元", "货币资金"),
    ("cash_yoy", "float | None", "%", "货币资金同比"),
    ("accounts_receivable", "float | None", "元", "应收账款"),
    ("accounts_receivable_yoy", "float | None", "%", "应收账款同比"),
    ("inventory", "float | None", "元", "存货"),
    ("inventory_yoy", "float | None", "%", "存货同比"),
    ("fixed_assets", "float | None", "元", "固定资产"),
    ("total_assets", "float | None", "元", "总资产"),
    ("total_assets_yoy", "float | None", "%", "总资产同比"),
    ("accounts_payable", "float | None", "元", "应付账款"),
    ("accounts_payable_yoy", "float | None", "%", "应付账款同比"),
    ("advance_receipts", "float | None", "元", "预收账款"),
    ("advance_receipts_yoy", "float | None", "%", "预收账款同比"),
    ("total_liabilities", "float | None", "元", "总负债"),
    ("total_liabilities_yoy", "float | None", "%", "总负债同比"),
    ("debt_asset_ratio", "float | None", "%", "资产负债率 = 总负债 / 总资产"),
    ("current_ratio", "float | None", "%", "流动比率（以 % 表示，180 即 1.8 倍；金融类为 None）"),
    ("total_equity", "float | None", "元", "股东权益合计"),
    ("total_equity_yoy", "float | None", "%", "股东权益同比"),
    ("cash_deposit_pbc", "float | None", "元", "现金及存放中央银行款项（银行）"),
    ("cash_deposit_pbc_yoy", "float | None", "%", "现金及存放中央银行款项同比"),
    ("loans_advances", "float | None", "元", "发放贷款及垫款（银行）"),
    ("loans_advances_yoy", "float | None", "%", "发放贷款及垫款同比"),
    (
        "available_for_sale_assets",
        "float | None",
        "元",
        "可供出售金融资产（新金融工具准则后多为 None）",
    ),
    ("available_for_sale_assets_yoy", "float | None", "%", "可供出售金融资产同比"),
    ("borrowings_from_pbc", "float | None", "元", "向中央银行借款（银行）"),
    ("borrowings_from_pbc_yoy", "float | None", "%", "向中央银行借款同比"),
    ("deposits", "float | None", "元", "吸收存款（银行）"),
    ("deposits_yoy", "float | None", "%", "吸收存款同比"),
    ("repo_sold", "float | None", "元", "卖出回购金融资产款（银行、保险、券商）"),
    ("repo_sold_yoy", "float | None", "%", "卖出回购金融资产款同比"),
    ("settlement_reserves", "float | None", "元", "结算备付金（券商）"),
    ("settlement_reserves_yoy", "float | None", "%", "结算备付金同比"),
    ("interbank_borrowings", "float | None", "元", "拆入资金（券商）"),
    ("interbank_borrowings_yoy", "float | None", "%", "拆入资金同比"),
    ("customer_brokerage_deposits", "float | None", "元", "代理买卖证券款（券商）"),
    ("customer_brokerage_deposits_yoy", "float | None", "%", "代理买卖证券款同比"),
    ("premiums_receivable", "float | None", "元", "应收保费（保险）"),
    ("premiums_receivable_yoy", "float | None", "%", "应收保费同比"),
    ("short_term_loans", "float | None", "元", "短期借款（保险）"),
    ("short_term_loans_yoy", "float | None", "%", "短期借款同比"),
    ("advance_premiums", "float | None", "元", "预收保费（保险）"),
    ("advance_premiums_yoy", "float | None", "%", "预收保费同比"),
)

_INCOME_STATEMENT_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("industry", "str | None", "—", "所处行业"),
    ("report_date", "str | None", "—", "报告期 YYYY-MM-DD"),
    ("notice_date", "str | None", "—", "公告日期 YYYY-MM-DD"),
    ("net_profit", "float | None", "元", "归属于母公司股东的净利润"),
    ("net_profit_yoy", "float | None", "%", "净利润同比"),
    ("deducted_net_profit", "float | None", "元", "扣除非经常性损益后的净利润"),
    ("deducted_net_profit_yoy", "float | None", "%", "扣非净利润同比"),
    ("revenue", "float | None", "元", "营业总收入"),
    ("revenue_yoy", "float | None", "%", "营业总收入同比"),
    (
        "operating_expense",
        "float | None",
        "元",
        "营业支出：一般公司等于营业成本，银行、保险为营业支出",
    ),
    ("operating_expense_yoy", "float | None", "%", "营业支出同比"),
    ("operating_cost", "float | None", "元", "营业成本（金融类为 None）"),
    ("selling_expense", "float | None", "元", "销售费用"),
    ("admin_expense", "float | None", "元", "管理费用（银行、券商为业务及管理费）"),
    ("finance_expense", "float | None", "元", "财务费用"),
    ("taxes_and_surcharges", "float | None", "元", "税金及附加"),
    ("total_operating_cost", "float | None", "元", "营业总支出"),
    ("total_operating_cost_yoy", "float | None", "%", "营业总支出同比"),
    ("operating_profit", "float | None", "元", "营业利润"),
    ("operating_profit_yoy", "float | None", "%", "营业利润同比"),
    ("total_profit", "float | None", "元", "利润总额"),
    ("income_tax", "float | None", "元", "所得税费用"),
    ("operating_income", "float | None", "元", "营业收入（只有银行、保险有，等于营业总收入）"),
    ("net_interest_income", "float | None", "元", "利息净收入"),
    ("net_interest_income_yoy", "float | None", "%", "利息净收入同比（银行）"),
    ("net_fee_income", "float | None", "元", "手续费及佣金净收入"),
    ("net_fee_income_yoy", "float | None", "%", "手续费及佣金净收入同比"),
    ("business_admin_expense", "float | None", "元", "业务及管理费（银行，等于 admin_expense）"),
    ("earned_premiums", "float | None", "元", "已赚保费（保险）"),
    ("earned_premiums_yoy", "float | None", "%", "已赚保费同比"),
    ("investment_income", "float | None", "元", "投资收益（保险）"),
    ("surrenders", "float | None", "元", "退保金（保险）"),
    ("claims_expense", "float | None", "元", "赔付支出（保险）"),
)

_CASH_FLOW_STATEMENT_FIELDS = (
    ("code", "str", "—", "股票代码"),
    ("name", "str", "—", "股票简称"),
    ("market", "str | None", "—", "市场：sh / sz / bj，可连同 code 传给 stock_kline_em"),
    ("industry", "str | None", "—", "所处行业"),
    ("report_date", "str | None", "—", "报告期 YYYY-MM-DD"),
    ("notice_date", "str | None", "—", "公告日期 YYYY-MM-DD"),
    ("net_cash_flow", "float | None", "元", "现金及现金等价物净增加额"),
    ("net_cash_flow_yoy", "float | None", "%", "净现金流同比增长"),
    ("operating_net", "float | None", "元", "经营活动产生的现金流量净额"),
    ("operating_net_share", "float | None", "%", "经营活动现金流量净额的净现金流占比"),
    ("sales_cash", "float | None", "元", "销售商品、提供劳务收到的现金"),
    ("sales_cash_share", "float | None", "%", "销售商品、提供劳务收到的现金的净现金流占比"),
    ("staff_cash_paid", "float | None", "元", "支付给职工以及为职工支付的现金"),
    ("staff_cash_paid_share", "float | None", "%", "支付给职工的现金的净现金流占比"),
    ("investing_net", "float | None", "元", "投资活动产生的现金流量净额"),
    ("investing_net_share", "float | None", "%", "投资活动现金流量净额的净现金流占比"),
    ("investment_income_cash", "float | None", "元", "取得投资收益收到的现金"),
    ("investment_income_cash_share", "float | None", "%", "取得投资收益收到的现金的净现金流占比"),
    ("capex", "float | None", "元", "购建固定资产、无形资产和其他长期资产支付的现金"),
    ("capex_share", "float | None", "%", "购建长期资产支付的现金的净现金流占比"),
    ("financing_net", "float | None", "元", "筹资活动产生的现金流量净额"),
    ("financing_net_share", "float | None", "%", "筹资活动现金流量净额的净现金流占比"),
    ("customer_deposits_increase", "float | None", "元", "客户存款和同业存放款项净增加额（银行）"),
    ("customer_deposits_increase_share", "float | None", "%", "客户存款净增加额的净现金流占比"),
    (
        "interbank_deposits_increase",
        "float | None",
        "元",
        "同业及其他金融机构存放款净增加额（银行）",
    ),
    ("interbank_deposits_increase_share", "float | None", "%", "同业存放款净增加额的净现金流占比"),
    ("loans_increase", "float | None", "元", "客户贷款及垫款净增加额（银行）"),
    ("loans_increase_share", "float | None", "%", "客户贷款及垫款净增加额的净现金流占比"),
    ("interest_commission_cash", "float | None", "元", "收取利息、手续费及佣金的现金（券商）"),
    (
        "interest_commission_cash_share",
        "float | None",
        "%",
        "收取利息、手续费及佣金的现金的净现金流占比",
    ),
    ("investment_cash_paid", "float | None", "元", "投资支付的现金（保险、券商）"),
    ("investment_cash_paid_share", "float | None", "%", "投资支付的现金的净现金流占比"),
    ("begin_cash", "float | None", "元", "期初现金及现金等价物余额（券商）"),
    ("begin_cash_share", "float | None", "%", "期初现金及现金等价物余额的净现金流占比"),
    ("end_cash", "float | None", "元", "期末现金及现金等价物余额（券商）"),
    ("end_cash_share", "float | None", "%", "期末现金及现金等价物余额的净现金流占比"),
    ("premiums_cash", "float | None", "元", "收到原保险合同保费取得的现金（保险）"),
    ("premiums_cash_share", "float | None", "%", "收到原保险合同保费取得的现金的净现金流占比"),
    ("claims_cash_paid", "float | None", "元", "支付原保险合同赔付款项的现金（保险）"),
    ("claims_cash_paid_share", "float | None", "%", "支付原保险合同赔付款项的现金的净现金流占比"),
)

# 宽字段报表的输出字段由 ``dataset`` 决定；目录把页结构和动态记录明确标出，
# 具体字段映射见各接口文档。
_DATA_RECORD_PAGE_FIELDS = (
    ("fields", "tuple[str, ...]", "—", "当前 dataset 的领域字段顺序"),
    ("total", "int", "—", "上游记录总数"),
    (
        "items",
        "tuple[DataRecord, ...]",
        "—",
        "翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取",
    ),
)
_SORTED_DATA_RECORD_PAGE_FIELDS = (
    ("fields", "tuple[str, ...]", "—", "当前 dataset 的领域字段顺序"),
    ("total", "int", "—", "上游记录总数"),
    (
        "items",
        "tuple[DataRecord, ...]",
        "—",
        "翻完全部页并按 f3 降序重编号的记录（空值排后）；每项可用 as_dict() 读取",
    ),
)
_RECORD_PAGE_CONTAINER_FIELDS = (
    ("fields", "tuple[str, ...]", "—", "当前结果的领域字段顺序"),
    ("total", "int", "—", "上游查询的总记录数"),
    (
        "items",
        "tuple[DataRecord, ...]",
        "—",
        "page 留空时自动翻页取得完整结果；指定 page 时仅取该页。记录保留上游顺序，可用 as_dict() 读取",
    ),
)
_FLOW_RANK_BASE_FIELDS = (
    ("sequence", "int", "—", "按上游排序的查询结果全局序号"),
    ("code", "str | None", "—", "证券或板块代码（f12）"),
    ("name", "str | None", "—", "证券或板块名称（f14）"),
    ("price", "float | None", "依市场", "最新价（f2）；A 股元、沪 B 股美元、深 B 股港元"),
    ("change_pct", "float | None", "%", "所选周期涨跌幅；上游原值为百分数"),
    (
        "main_net_inflow",
        "float | None",
        "元",
        "所选周期主力净流入金额（今日 f62 / 5日 f164 / 10日 f174）",
    ),
    ("main_net_pct", "float | None", "%", "主力净流入净占比；不缩放"),
    ("xlarge_net_inflow", "float | None", "元", "超大单净流入金额"),
    ("xlarge_net_pct", "float | None", "%", "超大单净流入净占比；不缩放"),
    ("large_net_inflow", "float | None", "元", "大单净流入金额"),
    ("large_net_pct", "float | None", "%", "大单净流入净占比；不缩放"),
    ("medium_net_inflow", "float | None", "元", "中单净流入金额"),
    ("medium_net_pct", "float | None", "%", "中单净流入净占比；不缩放"),
    ("small_net_inflow", "float | None", "元", "小单净流入金额"),
    ("small_net_pct", "float | None", "%", "小单净流入净占比；不缩放"),
)
_MAIN_FLOW_RANK_FIELDS = (
    ("sequence", "int", "—", "按上游排序的查询结果全局序号"),
    ("code", "str | None", "—", "证券代码（f12）"),
    ("name", "str | None", "—", "证券简称（f14）"),
    ("price", "float | None", "依市场", "最新价（f2）；A 股元、沪 B 股美元、深 B 股港元"),
    ("today_main_net_pct", "float | None", "%", "今日主力净流入净占比（f184）"),
    ("today_rank", "int | None", "名次", "今日排行榜名次（f225）"),
    ("today_change_pct", "float | None", "%", "今日涨跌幅（f3）"),
    ("five_day_main_net_pct", "float | None", "%", "5日主力净流入净占比（f165）"),
    ("five_day_rank", "int | None", "名次", "5日排行榜名次（f263）"),
    ("five_day_change_pct", "float | None", "%", "5日涨跌幅（f109）"),
    ("ten_day_main_net_pct", "float | None", "%", "10日主力净流入净占比（f175）"),
    ("ten_day_rank", "int | None", "名次", "10日排行榜名次（f264）"),
    ("ten_day_change_pct", "float | None", "%", "10日涨跌幅（f160）"),
    ("industry", "str | None", "—", "所属板块（f100）"),
)
_MARKET_FUND_FLOW_FIELDS = (
    ("date", "str | None", "—", "交易日期 YYYY-MM-DD"),
    ("sh_close", "float | None", "点", "上证指数收盘点位（f62）"),
    ("sh_change_pct", "float | None", "%", "上证指数涨跌幅（f63）"),
    ("sz_close", "float | None", "点", "深证指数收盘点位（f64）"),
    ("sz_change_pct", "float | None", "%", "深证指数涨跌幅（f65）"),
    ("main_net_inflow", "float | None", "元", "主力净流入金额（f52）"),
    ("main_net_pct", "float | None", "%", "主力净流入净占比（f57）"),
    ("xlarge_net_inflow", "float | None", "元", "超大单净流入金额（f56）"),
    ("xlarge_net_pct", "float | None", "%", "超大单净流入净占比（f61）"),
    ("large_net_inflow", "float | None", "元", "大单净流入金额（f55）"),
    ("large_net_pct", "float | None", "%", "大单净流入净占比（f60）"),
    ("medium_net_inflow", "float | None", "元", "中单净流入金额（f54）"),
    ("medium_net_pct", "float | None", "%", "中单净流入净占比（f59）"),
    ("small_net_inflow", "float | None", "元", "小单净流入金额（f53）"),
    ("small_net_pct", "float | None", "%", "小单净流入净占比（f58）"),
)
_MARKET_FUND_FLOW_PAGE_FIELDS = (
    ("fields", "tuple[str, ...]", "—", "大盘历史资金流领域字段顺序"),
    ("total", "int", "—", "本次响应返回的交易日条数"),
    ("items", "tuple[DataRecord, ...]", "—", "单请求返回的日线记录，按上游日期顺序排列"),
)
_STOCK_PROFIT_FORECAST_FIELDS = (
    ("code", "str", "—", "股票代码（SECURITY_CODE）"),
    ("name", "str | None", "—", "股票简称（SECURITY_NAME_ABBR）"),
    ("research_count", "int | None", "篇", "研报数（RATING_ORG_NUM）"),
    ("buy_rating_count", "int | None", "篇", "买入评级机构数（RATING_BUY_NUM）"),
    ("add_rating_count", "int | None", "篇", "增持评级机构数（RATING_ADD_NUM）"),
    ("neutral_rating_count", "int | None", "篇", "中性评级机构数（RATING_NEUTRAL_NUM）"),
    ("reduce_rating_count", "int | None", "篇", "减持评级机构数（RATING_REDUCE_NUM）"),
    ("sell_rating_count", "int | None", "篇", "卖出评级机构数（RATING_SALE_NUM）"),
    ("year_1", "int | None", "年", "第 1 组预测年度（YEAR1）"),
    ("year_mark_1", "str | None", "—", "年度 1 标记；上游 A 表示实际、E 表示预测（YEAR_MARK1）"),
    ("eps_1", "float | None", "元/股", "年度 1 每股收益（EPS1）"),
    ("year_2", "int | None", "年", "第 2 组预测年度（YEAR2）"),
    ("year_mark_2", "str | None", "—", "年度 2 标记；上游 A 表示实际、E 表示预测（YEAR_MARK2）"),
    ("eps_2", "float | None", "元/股", "年度 2 每股收益（EPS2）"),
    ("year_3", "int | None", "年", "第 3 组预测年度（YEAR3）"),
    ("year_mark_3", "str | None", "—", "年度 3 标记；上游 A 表示实际、E 表示预测（YEAR_MARK3）"),
    ("eps_3", "float | None", "元/股", "年度 3 每股收益（EPS3）"),
    ("year_4", "int | None", "年", "第 4 组预测年度（YEAR4）"),
    ("year_mark_4", "str | None", "—", "年度 4 标记；上游 A 表示实际、E 表示预测（YEAR_MARK4）"),
    ("eps_4", "float | None", "元/股", "年度 4 每股收益（EPS4）"),
    ("industry", "str | None", "—", "行业板块（INDUSTRY_BOARD）"),
)
_STOCK_RESEARCH_REPORT_FIELDS = (
    (
        "sequence",
        "int",
        "—",
        "查询结果中的全局序号，按页码连续编号；显式请求后续页时保留其全局位置",
    ),
    ("code", "str | None", "—", "股票代码（stockCode）"),
    ("name", "str | None", "—", "股票简称（stockName）"),
    ("title", "str | None", "—", "研报标题（title）"),
    ("rating", "str | None", "—", "东财评级（emRatingName）"),
    ("organization", "str | None", "—", "机构简称（orgSName）"),
    ("monthly_report_count", "int | None", "篇", "近一月个股研报数（count）"),
    ("forecast_base_year", "int", "年", "上游 currentYear，滚动预测字段的基准年"),
    ("eps_this_year", "float | None", "元/股", "基准年度预测每股收益（predictThisYearEps）"),
    ("pe_this_year", "float | None", "倍", "基准年度预测市盈率（predictThisYearPe）"),
    ("eps_next_year", "float | None", "元/股", "下一年度预测每股收益（predictNextYearEps）"),
    ("pe_next_year", "float | None", "倍", "下一年度预测市盈率（predictNextYearPe）"),
    (
        "eps_year_after_next",
        "float | None",
        "元/股",
        "下两年度预测每股收益（predictNextTwoYearEps）",
    ),
    ("pe_year_after_next", "float | None", "倍", "下两年度预测市盈率（predictNextTwoYearPe）"),
    ("industry", "str | None", "—", "行业（indvInduName）"),
    ("publish_date", "str | None", "—", "发布日期 YYYY-MM-DD（publishDate）"),
    ("pdf_url", "str | None", "—", "由 infoCode 拼接的报告 PDF 地址"),
)
_NOTICE_PAGE_FIELDS = (
    ("total", "int", "—", "本次日期范围内上游 total_hits"),
    ("items", "tuple[StockNotice, ...]", "—", "解析后的公告元组，按上游顺序合并"),
)

# page / series 接口的顶层返回模型；条目字段仍放在 ``outputs``，避免影响字段检索。
_QUOTE_PAGE_FIELDS = (
    ("total", "int", "—", "全量条数"),
    ("items", "tuple[Quote, ...]", "—", "本页记录"),
)
_STOCK_LIST_ALL_PAGE_FIELDS = (
    ("total", "int", "—", "上游快照总数"),
    ("items", "tuple[Quote, ...]", "—", "全市场并集，按 code 升序"),
)
_TREND_SERIES_FIELDS = (
    ("code", "str", "—", "证券代码"),
    ("name", "str", "—", "证券简称"),
    ("pre_close", "float | None", "元", "昨收"),
    ("pre_price", "float | None", "元", "昨结算 / 盘前价"),
    ("ndays", "int", "—", "分时天数"),
    ("items", "tuple[Trend, ...]", "—", "分时点序列，按时间升序"),
)
_US_KLINE_FIELDS = (
    ("date", "str", "—", "交易日期 YYYY-MM-DD"),
    ("open", "float | None", "美元", "开盘价"),
    ("close", "float | None", "美元", "收盘价"),
    ("high", "float | None", "美元", "最高价"),
    ("low", "float | None", "美元", "最低价"),
    ("volume", "float | None", "股", "成交量（股，不是手）"),
    ("amount", "float | None", "美元", "成交额"),
    ("amplitude", "float | None", "%", "振幅"),
    ("change_pct", "float | None", "%", "涨跌幅"),
    ("change", "float | None", "美元", "涨跌额"),
    ("turnover_rate", "float | None", "%", "换手率"),
)
_US_KLINE_SERIES_FIELDS = (
    ("code", "str", "—", "股票代码（ticker，如 NVDA）"),
    ("name", "str", "—", "证券简称"),
    ("market", "int | None", "—", "行情市场号 f13（如 105）"),
    ("period", "str", "—", "实际生效周期 day / week / month"),
    ("adjust", "str", "—", "实际生效复权 none / qfq / hfq"),
    ("items", "tuple[UsKline, ...]", "—", "K 线序列，按日期升序"),
)
_US_MIN_FIELDS = (
    ("time", "str", "—", "时间（北京时间，YYYY-MM-DD HH:MM）"),
    ("open", "float | None", "美元", "该分钟开盘"),
    ("close", "float | None", "美元", "该分钟收盘"),
    ("high", "float | None", "美元", "该分钟最高"),
    ("low", "float | None", "美元", "该分钟最低"),
    ("volume", "float | None", "股", "成交量（股，不是手）"),
    ("amount", "float | None", "美元", "成交额"),
    ("price", "float | None", "美元", "最新价"),
)
_US_MIN_SERIES_FIELDS = (
    ("code", "str", "—", "股票代码（ticker，如 TSLA）"),
    ("name", "str", "—", "证券简称"),
    ("market", "int | None", "—", "行情市场号 f13（如 105）"),
    ("pre_close", "float | None", "美元", "昨收"),
    ("items", "tuple[UsMinutePoint, ...]", "—", "最近窗口分钟点，按时间升序"),
)
_INDEX_LIST_PAGE_FIELDS = (
    ("total", "int", "—", "该系列指数总数"),
    ("items", "tuple[IndexQuote, ...]", "—", "本页指数"),
)
_FUND_LIST_PAGE_FIELDS = (
    ("total", "int", "—", "该类型基金总数"),
    ("items", "tuple[FundQuote, ...]", "—", "本页基金"),
)
_KLINE_SERIES_FIELDS = (
    ("code", "str", "—", "证券代码"),
    ("name", "str", "—", "证券简称"),
    ("period", "str", "—", "实际生效周期（规范化后）"),
    ("adjust", "str", "—", "实际生效复权方式（规范化后）"),
    ("items", "tuple[Kline, ...]", "—", "K 线序列，按日期升序"),
)
_BOARD_KLINE_SERIES_FIELDS = (
    ("code", "str", "—", "板块代码"),
    ("name", "str", "—", "板块名称"),
    ("period", "str", "—", "实际生效周期（规范化后）"),
    ("adjust", "str", "—", "恒为 none"),
    ("items", "tuple[Kline, ...]", "—", "K 线序列，按日期升序"),
)
_BOARD_CHANGES_CONTAINER_FIELDS = (
    ("date", "str", "—", "数据日期 YYYY-MM-DD（dt）"),
    ("time", "str", "—", "数据时间 HH:MM:SS（dt）"),
    ("total", "int", "—", "有异动的板块数（tc）"),
    ("items", "tuple[BoardChange, ...]", "—", "全部板块，按异动总次数倒序"),
)
_BOARD_FUND_FLOW_SERIES_FIELDS = (
    ("code", "str", "—", "板块代码"),
    ("name", "str", "—", "板块名称"),
    ("items", "tuple[BoardFundFlow, ...]", "—", "资金流序列，按日期升序"),
)
_STOCK_CHANGES_CONTAINER_FIELDS = (
    ("change_type", "str", "—", "规范化后的异动类型"),
    ("total", "int", "—", "该类异动的记录数（上游 tc）"),
    ("items", "tuple[StockChange, ...]", "—", "全部记录，按时间倒序"),
)
_STOCK_FUND_FLOW_SERIES_FIELDS = (
    ("code", "str", "—", "证券代码"),
    ("name", "str", "—", "证券简称"),
    ("market", "str", "—", "实际生效市场（规范化后）"),
    ("items", "tuple[FundFlow, ...]", "—", "资金流序列，按日期升序"),
)
_HK_STOCK_PAGE_FIELDS = (
    ("total", "int", "—", "该范围港股总数"),
    ("items", "tuple[HkQuote, ...]", "—", "本页港股"),
)
_LIMIT_POOL_PAGE_FIELDS = (
    ("pool_type", "str", "—", "规范化后的股池类型"),
    ("date", "str", "—", "数据实际所属交易日 YYYY-MM-DD（规则见上）"),
    ("total", "int", "—", "池内股票数（上游 tc）"),
    ("items", "tuple[LimitPoolStock, ...]", "—", "整池股票，按各股池默认排序（与上游一致）"),
)


@dataclass(frozen=True)
class Param:
    name: str
    type: str
    required: bool
    default: str
    desc: str


@dataclass(frozen=True)
class Field:
    name: str
    type: str
    unit: str
    desc: str
    source: str = ""
    scope: str = ""


# 与 ``outputs`` 同序的上游列名；空字符串表示该字段没有单一上游列。
_FIELD_SOURCES: dict[str, tuple[str, ...]] = {
    "board_spot_em": (
        "f57",
        "f58",
        "f43",
        "f44",
        "f45",
        "f46",
        "f47",
        "f48",
        "f170",
        "f171",
        "f168",
        "f169",
    ),
    "stock_info_em": (
        "f57",
        "f58",
        "",
        "f127",
        "f189",
        "f43",
        "f84",
        "f85",
        "f116",
        "f117",
    ),
    "stock_valuation_em": (
        "TRADE_DATE",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "TOTAL_MARKET_CAP",
        "NOTLIMITED_MARKETCAP_A",
        "TOTAL_SHARES",
        "FREE_SHARES_A",
        "PE_TTM",
        "PE_LAR",
        "PB_MRQ",
        "PEG_CAR",
        "PCF_OCF_TTM",
        "PS_TTM",
    ),
    "stock_repurchase_em": (
        "DIM_SCODE",
        "SECURITYSHORTNAME",
        "NEWPRICE",
        "REPURPRICECAP",
        "REPURNUMLOWER",
        "REPURNUMCAP",
        "ZSZXX",
        "ZSZSX",
        "REPURAMOUNTLOWER",
        "REPURAMOUNTLIMIT",
        "REPURSTARTDATE",
        "REPURPROGRESS",
        "REPURPRICELOWER1",
        "REPURPRICECAP1",
        "REPURNUM",
        "REPURAMOUNT",
        "UPD",
    ),
    "stock_suspension_em": (
        "ALL[0]",
        "ALL[1]",
        "ALL[2]",
        "ALL[3]",
        "ALL[4]",
        "ALL[5]",
        "ALL[6]",
        "ALL[8]",
    ),
    "stock_bid_ask_em": (
        "f57",
        "f58",
        "",
        "f43",
        "f71",
        "f46",
        "f44",
        "f45",
        "f60",
        "f51",
        "f52",
        "f47",
        "f48",
        "f49",
        "f50",
        "f19/f20 … f11/f12",
        "f39/f40 … f31/f32",
    ),
    "billboard_detail_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "TRADE_DATE",
        "EXPLANATION",
        "EXPLAIN",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "BILLBOARD_NET_AMT",
        "BILLBOARD_BUY_AMT",
        "BILLBOARD_SELL_AMT",
        "BILLBOARD_DEAL_AMT",
        "ACCUM_AMOUNT",
        "DEAL_NET_RATIO",
        "DEAL_AMOUNT_RATIO",
        "TURNOVERRATE",
        "FREE_MARKET_CAP",
        "D1_CLOSE_ADJCHRATE",
        "D2_CLOSE_ADJCHRATE",
        "D5_CLOSE_ADJCHRATE",
        "D10_CLOSE_ADJCHRATE",
    ),
    "billboard_stock_stats_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "LATEST_TDATE",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "BILLBOARD_TIMES",
        "BILLBOARD_NET_BUY",
        "BILLBOARD_BUY_AMT",
        "BILLBOARD_SELL_AMT",
        "BILLBOARD_DEAL_AMT",
        "ORG_BUY_TIMES",
        "ORG_SELL_TIMES",
        "ORG_NET_BUY",
        "ORG_BUY_AMT",
        "ORG_SELL_AMT",
        "IPCT1M",
        "IPCT3M",
        "IPCT6M",
        "IPCT1Y",
    ),
    "billboard_institution_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "TRADE_DATE",
        "EXPLANATION",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "BUY_TIMES",
        "SELL_TIMES",
        "BUY_AMT",
        "SELL_AMT",
        "NET_BUY_AMT",
        "ACCUM_AMOUNT",
        "RATIO",
        "TURNOVERRATE",
        "FREECAP",
        "D1_CLOSE_ADJCHRATE",
        "D2_CLOSE_ADJCHRATE",
        "D3_CLOSE_ADJCHRATE",
        "D5_CLOSE_ADJCHRATE",
        "D10_CLOSE_ADJCHRATE",
    ),
    "billboard_institution_stats_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "AMOUNT",
        "ONLIST_TIMES",
        "BUY_AMT",
        "BUY_TIMES",
        "SELL_AMT",
        "SELL_TIMES",
        "NET_BUY_AMT",
        "M1_CLOSE_ADJCHRATE",
        "M3_CLOSE_ADJCHRATE",
        "M6_CLOSE_ADJCHRATE",
        "Y1_CLOSE_ADJCHRATE",
    ),
    "billboard_branch_active_em": (
        "OPERATEDEPT_CODE",
        "OPERATEDEPT_NAME",
        "ONLIST_DATE",
        "BUYER_APPEAR_NUM",
        "SELLER_APPEAR_NUM",
        "TOTAL_BUYAMT",
        "TOTAL_SELLAMT",
        "TOTAL_NETAMT",
        "SECURITY_NAME_ABBR",
        "BUY_STOCK",
    ),
    "billboard_branch_rank_em": (
        "OPERATEDEPT_CODE",
        "OPERATEDEPT_NAME",
        "TOTAL_BUYER_SALESTIMES_1DAY",
        "AVERAGE_INCREASE_1DAY",
        "RISE_PROBABILITY_1DAY",
        "TOTAL_BUYER_SALESTIMES_2DAY",
        "AVERAGE_INCREASE_2DAY",
        "RISE_PROBABILITY_2DAY",
        "TOTAL_BUYER_SALESTIMES_3DAY",
        "AVERAGE_INCREASE_3DAY",
        "RISE_PROBABILITY_3DAY",
        "TOTAL_BUYER_SALESTIMES_5DAY",
        "AVERAGE_INCREASE_5DAY",
        "RISE_PROBABILITY_5DAY",
        "TOTAL_BUYER_SALESTIMES_10DAY",
        "AVERAGE_INCREASE_10DAY",
        "RISE_PROBABILITY_10DAY",
    ),
    "billboard_branch_stats_em": (
        "OPERATEDEPT_CODE",
        "OPERATEDEPT_NAME",
        "AMOUNT",
        "SALES_ONLIST_TIMES",
        "ACT_BUY",
        "TOTAL_BUYER_SALESTIMES",
        "ACT_SELL",
        "TOTAL_SELLER_SALESTIMES",
    ),
    "billboard_branch_trades_em": (
        "OPERATEDEPT_CODE",
        "OPERATEDEPT_NAME",
        "ORG_NAME_ABBR",
        "TRADE_DATE",
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "CHANGE_RATE",
        "ACT_BUY",
        "ACT_SELL",
        "NET_AMT",
        "EXPLANATION",
        "D1_CLOSE_ADJCHRATE",
        "D2_CLOSE_ADJCHRATE",
        "D3_CLOSE_ADJCHRATE",
        "D5_CLOSE_ADJCHRATE",
        "D10_CLOSE_ADJCHRATE",
        "D20_CLOSE_ADJCHRATE",
        "D30_CLOSE_ADJCHRATE",
    ),
    "billboard_stock_dates_em": (
        "SECURITY_CODE",
        "TRADE_DATE",
    ),
    "billboard_stock_em": (
        "SECURITY_CODE",
        "SECUCODE",
        "TRADE_DATE",
        "EXPLANATION",
        "OPERATEDEPT_CODE",
        "OPERATEDEPT_NAME",
        "BUY",
        "TOTAL_BUYRIO",
        "SELL",
        "TOTAL_SELLRIO",
        "NET",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "ACCUM_AMOUNT",
    ),
    "block_trade_branch_active_em": (
        "OPERATEDEPT_CODE",
        "OPERATEDEPT_NAME",
        "ONLIST_DATE",
        "BUYER_NUM",
        "SELLER_NUM",
        "TOTAL_BUYAMT",
        "TOTAL_SELLAMT",
        "TOTAL_NETAMT",
        "STOCK_DETAILS",
        "STOCK_DETAILS",
    ),
    "block_trade_market_daily_em": (
        "TRADE_DATE",
        "SZ_INDEX",
        "SZ_CHANGE_RATE",
        "BLOCKTRADE_DEAL_AMT",
        "PREMIUM_DEAL_AMT",
        "PREMIUM_RATIO",
        "DISCOUNT_DEAL_AMT",
        "DISCOUNT_RATIO",
    ),
    "block_trade_stock_daily_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "TRADE_DATE",
        "CHANGE_RATE",
        "CLOSE_PRICE",
        "AVERAGE_PRICE",
        "PREMIUM_RATIO",
        "DEAL_NUM",
        "PREMIUM_TIMES",
        "DISCOUNT_TIMES",
        "VOLUME",
        "DEAL_AMT",
        "TURNOVERRATE",
        "D1_CLOSE_ADJCHRATE",
        "D5_CLOSE_ADJCHRATE",
        "D10_CLOSE_ADJCHRATE",
        "D20_CLOSE_ADJCHRATE",
    ),
    "block_trade_detail_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "TRADE_DATE",
        "CHANGE_RATE",
        "CLOSE_PRICE",
        "DEAL_PRICE",
        "PREMIUM_RATIO",
        "DEAL_VOLUME",
        "DEAL_AMT",
        "TURNOVER_RATE",
        "BUYER_CODE",
        "BUYER_NAME",
        "SELLER_CODE",
        "SELLER_NAME",
        "CHANGE_RATE_1DAYS",
        "CHANGE_RATE_5DAYS",
        "CHANGE_RATE_10DAYS",
        "CHANGE_RATE_20DAYS",
    ),
    "block_trade_stock_stats_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "CLOSE_PRICE",
        "CHANGE_RATE",
        "TRADE_DATE",
        "DEAL_NUM",
        "PREMIUM_TIMES",
        "DISCOUNT_TIMES",
        "DEAL_AMT",
        "PREMIUM_RATIO",
        "SUM_TURNOVERRATE",
        "D1_AVG_ADJCHRATE",
        "D5_AVG_ADJCHRATE",
        "D10_AVG_ADJCHRATE",
        "D20_AVG_ADJCHRATE",
    ),
    "block_trade_branch_rank_em": (
        "OPERATEDEPT_CODE",
        "OPERATEDEPT_NAME",
        "D1_BUYER_NUM",
        "D1_AVERAGE_INCREASE",
        "D1_RISE_PROBABILITY",
        "D5_BUYER_NUM",
        "D5_AVERAGE_INCREASE",
        "D5_RISE_PROBABILITY",
        "D10_BUYER_NUM",
        "D10_AVERAGE_INCREASE",
        "D10_RISE_PROBABILITY",
        "D20_BUYER_NUM",
        "D20_AVERAGE_INCREASE",
        "D20_RISE_PROBABILITY",
    ),
    "stock_limit_pool_em": (
        "c",
        "n",
        "",
        "p",
        "zdp",
        "amount",
        "ltsz",
        "tshare",
        "hs",
        "hybk",
        "zttj.days",
        "zttj.ct",
        "ztp",
        "fund",
        "fbt",
        "lbt",
        "zbc",
        "lbc",
        "yfbt",
        "ylbc",
        "zf",
        "zs",
        "lb",
        "nh",
        "cc",
        "ods",
        "od",
        "ipod",
        "pe",
        "fba",
        "days",
        "oc",
    ),
    "hk_stock_list_em": (
        "",
        "",
        "f2",
        "f3",
        "f4",
        "f17",
        "f15",
        "f16",
        "f18",
        "f5",
        "f6",
    ),
    "board_changes_em": (
        "c",
        "n",
        "u",
        "zjl",
        "ct",
        "ms.c",
        "ms.n",
        "ms.m",
        "ms.t",
        "ydl",
    ),
    "stock_changes_em": (
        "tm",
        "c",
        "n",
        "",
        "t",
        "",
        "",
        "",
        "",
        "i",
    ),
    "earnings_express_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "REPORT_DATE",
        "BASIC_EPS",
        "TOTAL_OPERATE_INCOME",
        "TOTAL_OPERATE_INCOME_SQ",
        "YSTZ",
        "DJDYSHZ",
        "PARENT_NETPROFIT",
        "PARENT_NETPROFIT_SQ",
        "JLRTBZCL",
        "DJDJLHZ",
        "PARENT_BVPS",
        "WEIGHTAVG_ROE",
        "PUBLISHNAME",
        "NOTICE_DATE",
        "UPDATE_DATE",
    ),
    "earnings_forecast_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "REPORT_DATE",
        "NOTICE_DATE",
        "PREDICT_FINANCE",
        "PREDICT_CONTENT",
        "FORECAST_JZ",
        "PREDICT_AMT_LOWER",
        "PREDICT_AMT_UPPER",
        "INCREASE_JZ",
        "ADD_AMP_LOWER",
        "ADD_AMP_UPPER",
        "CHANGE_REASON_EXPLAIN",
        "PREDICT_TYPE",
        "PREYEAR_SAME_PERIOD",
    ),
    "earnings_report_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "REPORTDATE",
        "BASIC_EPS",
        "DEDUCT_BASIC_EPS",
        "TOTAL_OPERATE_INCOME",
        "YSTZ",
        "YSHZ",
        "PARENT_NETPROFIT",
        "SJLTZ",
        "SJLHZ",
        "BPS",
        "WEIGHTAVG_ROE",
        "MGJYXJJE",
        "XSMLL",
        "ASSIGNDSCRPT",
        "ZXGXL",
        "PUBLISHNAME",
        "NOTICE_DATE",
        "UPDATE_DATE",
    ),
    "earnings_schedule_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "REPORT_DATE",
        "FIRST_APPOINT_DATE",
        "FIRST_CHANGE_DATE",
        "SECOND_CHANGE_DATE",
        "THIRD_CHANGE_DATE",
        "APPOINT_PUBLISH_DATE",
        "ACTUAL_PUBLISH_DATE",
    ),
    "balance_sheet_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "INDUSTRY_NAME",
        "REPORT_DATE",
        "NOTICE_DATE",
        "MONETARYFUNDS",
        "MONETARYFUNDS_RATIO",
        "ACCOUNTS_RECE",
        "ACCOUNTS_RECE_RATIO",
        "INVENTORY",
        "INVENTORY_RATIO",
        "FIXED_ASSET",
        "TOTAL_ASSETS",
        "TOTAL_ASSETS_RATIO",
        "ACCOUNTS_PAYABLE",
        "ACCOUNTS_PAYABLE_RATIO",
        "ADVANCE_RECEIVABLES",
        "ADVANCE_RECEIVABLES_RATIO",
        "TOTAL_LIABILITIES",
        "TOTAL_LIAB_RATIO",
        "DEBT_ASSET_RATIO",
        "CURRENT_RATIO",
        "TOTAL_EQUITY",
        "TOTAL_EQUITY_RATIO",
        "CASH_DEPOSIT_PBC",
        "CDP_RATIO",
        "LOAN_ADVANCE",
        "LOAN_ADVANCE_RATIO",
        "AVAILABLE_SALE_FINASSET",
        "ASF_RATIO",
        "LOAN_PBC",
        "LOAN_PBC_RATIO",
        "ACCEPT_DEPOSIT",
        "ACCEPT_DEPOSIT_RATIO",
        "SELL_REPO_FINASSET",
        "SRF_RATIO",
        "SETTLE_EXCESS_RESERVE",
        "SER_RATIO",
        "BORROW_FUND",
        "BORROW_FUND_RATIO",
        "AGENT_TRADE_SECURITY",
        "ATS_RATIO",
        "PREMIUM_RECE",
        "PREMIUM_RECE_RATIO",
        "SHORT_LOAN",
        "SHORT_LOAN_RATIO",
        "ADVANCE_PREMIUM",
        "ADVANCE_PREMIUM_RATIO",
    ),
    "cash_flow_statement_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "INDUSTRY_NAME",
        "REPORT_DATE",
        "NOTICE_DATE",
        "CCE_ADD",
        "CCE_ADD_RATIO",
        "NETCASH_OPERATE",
        "NETCASH_OPERATE_RATIO",
        "SALES_SERVICES",
        "SALES_SERVICES_RATIO",
        "PAY_STAFF_CASH",
        "PSC_RATIO",
        "NETCASH_INVEST",
        "NETCASH_INVEST_RATIO",
        "RECEIVE_INVEST_INCOME",
        "RII_RATIO",
        "CONSTRUCT_LONG_ASSET",
        "CLA_RATIO",
        "NETCASH_FINANCE",
        "NETCASH_FINANCE_RATIO",
        "CUSTOMER_DEPOSIT_ADD",
        "CDA_RATIO",
        "DEPOSIT_IOFI_OTHER",
        "DIO_RATIO",
        "LOAN_ADVANCE_ADD",
        "LAA_RATIO",
        "RECEIVE_INTEREST_COMMISSION",
        "RIC_RATIO",
        "INVEST_PAY_CASH",
        "IPC_RATIO",
        "BEGIN_CCE",
        "BEGIN_CCE_RATIO",
        "END_CCE",
        "END_CCE_RATIO",
        "RECEIVE_ORIGIC_PREMIUM",
        "ROP_RATIO",
        "PAY_ORIGIC_COMPENSATE",
        "POC_RATIO",
    ),
    "income_statement_em": (
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "SECUCODE",
        "INDUSTRY_NAME",
        "REPORT_DATE",
        "NOTICE_DATE",
        "PARENT_NETPROFIT",
        "PARENT_NETPROFIT_RATIO",
        "DEDUCT_PARENT_NETPROFIT",
        "DPN_RATIO",
        "TOTAL_OPERATE_INCOME",
        "TOI_RATIO",
        "OPERATE_EXPENSE",
        "OPERATE_EXPENSE_RATIO",
        "OPERATE_COST",
        "SALE_EXPENSE",
        "MANAGE_EXPENSE",
        "FINANCE_EXPENSE",
        "OPERATE_TAX_ADD",
        "TOTAL_OPERATE_COST",
        "TOE_RATIO",
        "OPERATE_PROFIT",
        "OPERATE_PROFIT_RATIO",
        "TOTAL_PROFIT",
        "INCOME_TAX",
        "OPERATE_INCOME",
        "INTEREST_NI",
        "INTEREST_NI_RATIO",
        "FEE_COMMISSION_NI",
        "FCN_RATIO",
        "MANAGE_EXPENSE_BANK",
        "EARNED_PREMIUM",
        "EARNED_PREMIUM_RATIO",
        "INVEST_INCOME",
        "SURRENDER_VALUE",
        "COMPENSATE_EXPENSE",
    ),
}


_FIELD_SCOPES: dict[str, tuple[str, ...]] = {
    "stock_limit_pool_em": (
        "全部",
        "全部",
        "全部",
        "全部",
        "全部",
        "全部",
        "全部",
        "全部",
        "全部",
        "全部",
        "除跌停外",
        "除跌停外",
        "昨日涨停 / 强势 / 次新 / 炸板",
        "涨停 / 跌停",
        "涨停 / 炸板",
        "涨停 / 跌停",
        "涨停 / 炸板",
        "涨停",
        "昨日涨停",
        "昨日涨停",
        "昨日涨停 / 炸板",
        "昨日涨停 / 强势 / 炸板",
        "强势",
        "强势 / 次新",
        "强势",
        "次新",
        "次新",
        "次新",
        "跌停",
        "跌停",
        "跌停",
        "跌停",
    ),
}


def _fields_with_sources(name: str, fields: tuple[tuple[str, ...], ...]) -> tuple[Field, ...]:
    sources = _FIELD_SOURCES.get(name, ())
    scopes = _FIELD_SCOPES.get(name, ())
    if not sources and not scopes:
        return tuple(Field(*field) for field in fields)
    if len(sources) != len(fields) or (scopes and len(scopes) != len(fields)):
        raise ValueError(f"{name} 的字段数与 source/scope 元数据不一致")
    sources = sources or ("",) * len(fields)
    scopes = scopes or ("",) * len(fields)
    return tuple(
        Field(
            name=field[0],
            type=field[1],
            unit=field[2],
            desc=field[3],
            source=source,
            scope=scope,
        )
        for field, source, scope in zip(fields, sources, scopes, strict=True)
    )


def _report_page_fields(
    item_type: str, item_desc: str = "全部记录，保持上游排序"
) -> tuple[Field, ...]:
    """数据中心报表的通用页模型：total + 指定类型的 items。"""
    return tuple(
        Field(*field)
        for field in (
            ("total", "int", "—", "上游报告的条数，通常等于 len(items)"),
            ("items", f"tuple[{item_type}, ...]", "—", item_desc),
        )
    )


@dataclass(frozen=True)
class Interface:
    name: str
    category: str
    desc: str
    documented: bool
    inputs: tuple[Param, ...]
    outputs: tuple[Field, ...]
    example: str
    dataframe_variant: str | None = None
    container_fields: tuple[Field, ...] = ()
    compact_container: bool = False


# 数据中心报表接口的公共参数说明
_DATE_RANGE_PARAMS = (
    Param(
        "start_date",
        "str | None",
        False,
        "None",
        "起始日期 YYYYMMDD；起止都留空取最近一个有数据的交易日，只给起始取到今天",
    ),
    Param("end_date", "str | None", False, "None", "结束日期 YYYYMMDD；只给结束日期时只取那一天"),
)
_ALL_HISTORY_DATE_RANGE_PARAMS = (
    Param(
        "start_date",
        "str | None",
        False,
        "None",
        "起始日期 YYYYMMDD；两端留空不限制日期，只给起始取到北京时间今天",
    ),
    Param(
        "end_date",
        "str | None",
        False,
        "None",
        "结束日期 YYYYMMDD；只给结束日期时只取那一天，范围包含两端",
    ),
)
_NOTICE_DATE_RANGE_PARAMS = (
    Param(
        "start_date",
        "str | None",
        False,
        "None",
        "起始日期 YYYYMMDD；两端留空取最近一个有公告的完整自然日（跳过今天），只给起始取到北京时间今天",
    ),
    Param(
        "end_date",
        "str | None",
        False,
        "None",
        "结束日期 YYYYMMDD；两端留空取最近一个有公告的完整自然日（跳过今天），只给结束只取那一天，范围包含两端",
    ),
)
_PERIOD_PARAMS = (
    Param(
        "period",
        "str",
        False,
        '"1mo"',
        "统计周期：1mo 近一月 / 3mo 近三月 / 6mo 近六月 / 1y 近一年，未知回退 1mo",
    ),
)

_REPORT_PERIOD_PARAMS = (
    Param(
        "report_date",
        "str | None",
        False,
        "None",
        "报告期 YYYYMMDD，必须是季末（0331 / 0630 / 0930 / 1231）；留空取今天之前最近的季末",
    ),
    Param(
        "scope",
        "str",
        False,
        '"all"',
        "市场范围：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all",
    ),
)


_INTERFACES: tuple[Interface, ...] = (
    Interface(
        name="board_list_full_em",
        category="board",
        desc="板块列表完整上游列（排名、总市值、换手率、涨跌家数与领涨股）",
        documented=True,
        inputs=(
            Param(
                "board_type",
                "str",
                False,
                '"industry"',
                "板块类型：industry 行业 / concept 概念 / region 地域，未知回退 industry",
            ),
            Param(
                "level",
                "str",
                False,
                '"1"',
                "行业分级：1 一级 / 2 二级 / 3 三级 / all 全级别，仅 industry 有效，未知回退 1",
            ),
            Param("sort", "str", False, '"f3"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，1–100"),
        ),
        outputs=tuple(Field(*f) for f in _BOARD_LIST_FULL_FIELDS),
        container_fields=tuple(Field(*f) for f in _BOARD_LIST_FULL_PAGE_FIELDS),
        example=(
            "from em import board_list_full_em\n"
            "from em.domain.queries import BoardListQuery\n\n"
            'page = board_list_full_em(BoardListQuery(board_type="concept", sort="f3", size=3))\n'
            "print(page.total)\n"
            "for item in page.items:\n"
            "    print(item.sequence, item.code, item.name, item.total_market_cap)"
        ),
        dataframe_variant="df_board_list_full_em",
    ),
    Interface(
        name="board_constituent_full_em",
        category="board",
        desc="板块成分股完整行情（含成交量、振幅、开高低收、市盈率、市净率与主力净流入）",
        documented=True,
        inputs=(
            Param("board", "str", False, '"BK0438"', "BK 开头的板块代码，如 BK0438"),
            Param("sort", "str", False, '"f3"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，1–100"),
        ),
        outputs=tuple(Field(*f) for f in _BOARD_CONSTITUENT_FULL_FIELDS),
        container_fields=tuple(Field(*f) for f in _BOARD_CONSTITUENT_FULL_PAGE_FIELDS),
        example=(
            "from em import board_constituent_full_em\n"
            "from em.domain.queries import BoardConstituentFullQuery\n\n"
            'page = board_constituent_full_em(BoardConstituentFullQuery(board="BK0438", size=3))\n'
            "print(page.total)\n"
            "for item in page.items:\n"
            "    print(item.sequence, item.code, item.name, item.price, item.pb)"
        ),
        dataframe_variant="df_board_constituent_full_em",
    ),
    Interface(
        name="board_spot_em",
        category="board",
        desc="单板块完整实时指标（开高低、成交量额、涨跌幅、振幅、换手率与涨跌额）",
        documented=True,
        inputs=(Param("code", "str", False, '"BK0438"', "BK 开头的板块代码，如 BK0438"),),
        outputs=_fields_with_sources("board_spot_em", _BOARD_SPOT_FIELDS),
        example=(
            "from em import board_spot_em\n"
            "from em.domain.queries import BoardSpotQuery\n\n"
            'spot = board_spot_em(BoardSpotQuery(code="BK0438"))\n'
            "print(spot.name, spot.price, spot.change_pct, spot.turnover)"
        ),
        dataframe_variant="df_board_spot_em",
    ),
    Interface(
        name="board_constituent_em",
        category="board",
        desc="板块成分股（含主力净流入，可按当日/5日/10日资金流排序）",
        documented=True,
        inputs=(
            Param("board", "str", False, '"BK0438"', "板块代码（如 BK0438 白酒）"),
            Param("period", "str", False, '"10d"', "资金流周期：day/5d/10d，未知值回退 10d"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "8", "每页条数，上游上限 50"),
        ),
        outputs=tuple(Field(*f) for f in _QUOTE_FIELDS),
        container_fields=tuple(Field(*f) for f in _QUOTE_PAGE_FIELDS),
        example=(
            "from em import board_constituent_em\n"
            "from em.domain.queries import BoardQuery\n"
            "\n"
            'page = board_constituent_em(BoardQuery(board="BK0438", period="10d", size=3))\n'
            "print(page.total)\n"
            "for q in page.items:\n"
            "    print(q.code, q.name, q.price, q.main_net_inflow)"
        ),
        dataframe_variant="df_board_constituent_em",
    ),
    Interface(
        name="stock_list_full_em",
        category="market",
        desc="A 股实时列表完整上游列（序号、估值、市值、涨速与多周期涨跌幅，支持市场范围筛选）",
        documented=True,
        inputs=(
            Param(
                "scope",
                "str",
                False,
                '"all"',
                "范围：all 全部 / sh 沪市 / sz 深市 / bj 北交所 / kc 科创板 / cy 创业板 / "
                "new 新股 / st 风险警示，未知回退 all",
            ),
            Param("sort", "str", False, '"f12"', "排序字段（上游 f* 字段名；新股上游默认 f26）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，1–100"),
        ),
        outputs=tuple(Field(*f) for f in _STOCK_LIST_FULL_FIELDS),
        container_fields=tuple(Field(*f) for f in _STOCK_LIST_FULL_PAGE_FIELDS),
        example=(
            "from em import stock_list_full_em\n"
            "from em.domain.queries import StockListFullQuery\n\n"
            'page = stock_list_full_em(StockListFullQuery(scope="all", sort="f12", size=3))\n'
            "print(page.total)\n"
            "for item in page.items:\n"
            "    print(item.sequence, item.code, item.name, item.price, item.pe_dynamic)"
        ),
        dataframe_variant="df_stock_list_full_em",
    ),
    Interface(
        name="stock_list_em",
        category="market",
        desc="沪深京 A 股全市场列表（游客接口，不含资金流，可按沪/深/北/科创/创业/新股/ST 筛选）",
        documented=True,
        inputs=(
            Param("sort", "str", False, '"f3"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，范围 1–100；上游上限 100"),
            Param(
                "scope",
                "str",
                False,
                '"all"',
                "范围：all 全部 / sh 沪市 / sz 深市 / bj 北交所 / kc 科创板 / cy 创业板 / "
                "new 新股 / st 风险警示，未知回退 all",
            ),
        ),
        outputs=tuple(Field(*f) for f in _STOCK_LIST_FIELDS),
        container_fields=tuple(Field(*f) for f in _QUOTE_PAGE_FIELDS),
        example=(
            "from em import stock_list_em\n"
            "from em.domain.queries import MarketQuery\n"
            "\n"
            'page = stock_list_em(MarketQuery(sort="f3", size=3))\n'
            "print(page.total)\n"
            "for q in page.items:\n"
            "    print(q.code, q.name, q.price, q.change_pct)\n"
            "\n"
            'kc = stock_list_em(MarketQuery(scope="kc", size=3))  # 只看科创板'
        ),
        dataframe_variant="df_stock_list_em",
    ),
    Interface(
        name="stock_list_all_em",
        category="market",
        desc="沪深京 A 股全市场快照（补漏后返回完整并集，按代码升序）",
        documented=True,
        inputs=(
            Param(
                "query",
                "MarketQuery | None",
                False,
                "None",
                "只有 scope 生效（范围同 stock_list_em，默认 all）；sort 被忽略（内部固定 f12），"
                "page/size 由内部接管",
            ),
            Param("settings", "Settings | None", False, "None", "留空从环境变量读取"),
            Param("max_rounds", "int", False, "5", "补漏轮上限（定向重抓轮数）"),
            Param("workers", "int", False, "5", "翻页并发线程数（≥1）"),
        ),
        outputs=tuple(Field(*f) for f in _STOCK_LIST_FIELDS),
        container_fields=tuple(Field(*f) for f in _STOCK_LIST_ALL_PAGE_FIELDS),
        example=(
            "from em import stock_list_all_em\n"
            "from em.domain.queries import MarketQuery\n\n"
            "page = stock_list_all_em()  # 默认 5 并发、至多 5 轮补漏\n"
            'kc = stock_list_all_em(MarketQuery(scope="kc"))  # 只拉科创板全量\n'
            "print(page.total, len(page.items))  # 5580 5580\n"
            "assert [q.code for q in page.items] == sorted(q.code for q in page.items)"
        ),
        dataframe_variant="df_stock_list_all_em",
    ),
    Interface(
        name="us_stock_kline_em",
        category="us",
        desc="美股历史 K 线（显式 secid，日/周/月，前/后/不复权；美元价格、成交量股）",
        documented=True,
        inputs=(
            Param("secid", "str", False, '"105.NVDA"', "美股代码 f13.f12，如 105.NVDA / 105.BRK_A"),
            Param("period", "str", False, '"day"', "周期：day 日 / week 周 / month 月，非法值报错"),
            Param(
                "adjust",
                "str",
                False,
                '"none"',
                "复权：none 不复权 / qfq 前复权 / hfq 后复权，非法值报错",
            ),
            Param("beg", "str", False, '"19700101"', "起始日期 YYYYMMDD，0 表示不限"),
            Param("end", "str", False, '"22220101"', "结束日期 YYYYMMDD"),
        ),
        outputs=tuple(Field(*f) for f in _US_KLINE_FIELDS),
        container_fields=tuple(Field(*f) for f in _US_KLINE_SERIES_FIELDS),
        example=(
            "from em import us_stock_kline_em\n"
            "from em.domain.queries import UsKlineQuery\n\n"
            "series = us_stock_kline_em(\n"
            '    UsKlineQuery(secid="105.NVDA", period="day", adjust="qfq", beg="20240601", end="20240620")\n'
            ")\n"
            "print(series.code, series.name, len(series.items))\n"
            "for k in series.items[:2]:\n"
            "    print(k.date, k.open, k.close, k.change_pct)"
        ),
        dataframe_variant="df_us_stock_kline_em",
    ),
    Interface(
        name="us_stock_min_em",
        category="us",
        desc="美股最近窗口分钟行情（北京时间，仅最近 5 个交易日；美元价格、成交量股）",
        documented=True,
        inputs=(
            Param("secid", "str", False, '"105.TSLA"', "美股代码 f13.f12，如 105.TSLA"),
            Param(
                "start_date", "str | None", False, "None", "本地筛选开始时间 YYYY-MM-DD HH:MM[:SS]"
            ),
            Param(
                "end_date", "str | None", False, "None", "本地筛选结束时间 YYYY-MM-DD HH:MM[:SS]"
            ),
        ),
        outputs=tuple(Field(*f) for f in _US_MIN_FIELDS),
        container_fields=tuple(Field(*f) for f in _US_MIN_SERIES_FIELDS),
        example=(
            "from em import us_stock_min_em\n"
            "from em.domain.queries import UsMinuteQuery\n\n"
            'series = us_stock_min_em(UsMinuteQuery(secid="105.TSLA"))\n'
            "print(series.code, series.name, len(series.items))\n"
            "for t in series.items[:2]:\n"
            "    print(t.time, t.open, t.close, t.price)"
        ),
        dataframe_variant="df_us_stock_min_em",
    ),
    Interface(
        name="stock_kline_em",
        category="kline",
        desc="个股/指数/基金/港股历史 K 线（日/周/月，前/后/不复权）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "证券代码，如 000001"),
            Param(
                "market",
                "str",
                False,
                '"sz"',
                "市场：sz 深市 / sh 沪市 / bj 北交所 / csi 中证指数 / hk 港股"
                "（hk 时价格单位港元、成交量单位股），未知回退 sz",
            ),
            Param(
                "period",
                "str",
                False,
                '"day"',
                "周期：day 日K / week 周K / month 月K（兼容上游别名 daily/weekly/monthly 与 日k/周k/月k），未知回退 day",
            ),
            Param(
                "adjust",
                "str",
                False,
                '"qfq"',
                "复权：qfq 前复权 / hfq 后复权 / none 不复权（兼容空字符串表示不复权），未知回退 qfq",
            ),
            Param("beg", "str", False, '"0"', "起始日期 YYYYMMDD，0 表示不限"),
            Param("end", "str", False, '"20500101"', "结束日期 YYYYMMDD"),
        ),
        outputs=tuple(Field(*f) for f in _KLINE_FIELDS),
        container_fields=tuple(Field(*f) for f in _KLINE_SERIES_FIELDS),
        example=(
            "from em import stock_kline_em\n"
            "from em.domain.queries import KlineQuery\n"
            "\n"
            'series = stock_kline_em(KlineQuery(code="000001", market="sz", period="day", adjust="qfq"))\n'
            "print(series.code, series.name, len(series.items))\n"
            "for k in series.items[-3:]:\n"
            "    print(k.date, k.open, k.close, k.change_pct)"
        ),
        dataframe_variant="df_stock_kline_em",
    ),
    Interface(
        name="stock_trends_em",
        category="trends",
        desc="个股/指数/港股/板块分时行情（trends2，ndays 日分时）",
        documented=True,
        inputs=(
            Param(
                "code",
                "str",
                False,
                '"000001"',
                "证券代码，如 000001；板块传 BKxxxx，港股传 5 位代码",
            ),
            Param(
                "market",
                "str",
                False,
                '"sz"',
                "市场：sz 深市 / sh 沪市 / bj 北交所 / hk 港股 / bk 板块",
            ),
            Param("ndays", "int", False, "1", "分时天数：1 当日 / 5 五日"),
            Param("iscr", "int", False, "0", "是否含前收盘"),
            Param("iscca", "int", False, "0", "是否含成交额累计"),
        ),
        outputs=tuple(Field(*f) for f in _TREND_FIELDS),
        container_fields=tuple(Field(*f) for f in _TREND_SERIES_FIELDS),
        example=(
            "from em import stock_trends_em\n"
            "from em.domain.queries import TrendQuery\n"
            "\n"
            'series = stock_trends_em(TrendQuery(code="000001", market="sz", ndays=1))\n'
            "print(series.code, series.name, series.pre_close, len(series.items))\n"
            "for t in series.items[:3]:\n"
            "    print(t.time, t.price, t.avg_price)"
        ),
        dataframe_variant="df_stock_trends_em",
    ),
    Interface(
        name="stock_zh_a_hist_pre_min_em",
        category="trends",
        desc="含 09:15 起盘前集合竞价分钟的当日分时行情（trends2，iscr=1）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "证券代码，如 000001"),
            Param("market", "str", False, '"sz"', "市场：sz 深市 / sh 沪市 / bj 北交所"),
        ),
        outputs=tuple(Field(*f) for f in _TREND_FIELDS),
        container_fields=tuple(Field(*f) for f in _TREND_SERIES_FIELDS),
        example=(
            "from em import stock_zh_a_hist_pre_min_em\n"
            "from em.domain.queries import PreMinTrendQuery\n"
            "\n"
            'series = stock_zh_a_hist_pre_min_em(PreMinTrendQuery(code="000001", market="sz"))\n'
            "print(series.code, series.name, len(series.items))\n"
            "for t in series.items[:3]:\n"
            "    print(t.time, t.price, t.volume)"
        ),
        dataframe_variant="df_stock_zh_a_hist_pre_min_em",
    ),
    Interface(
        name="stock_intraday_em",
        category="trends",
        desc="当日逐笔成交快照（details，一次返回采集时点前的当日全部逐笔）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "证券代码，如 000001"),
            Param("market", "str", False, '"sz"', "市场：sz 深市 / sh 沪市 / bj 北交所"),
        ),
        outputs=tuple(Field(*f) for f in _INTRADAY_FIELDS),
        container_fields=tuple(Field(*f) for f in _INTRADAY_SERIES_FIELDS),
        example=(
            "from em import stock_intraday_em\n"
            "from em.domain.queries import IntradayQuery\n"
            "\n"
            'series = stock_intraday_em(IntradayQuery(code="000001", market="sz"))\n'
            "print(series.code, series.pre_close, len(series.items))\n"
            "for tick in series.items[:3]:\n"
            "    print(tick.time, tick.price, tick.volume, tick.direction)"
        ),
        dataframe_variant="df_stock_intraday_em",
    ),
    Interface(
        name="stock_cyq_em",
        category="stock",
        desc="个股筹码分布（由最近 210 根日 K 在本地按上游算法计算，返回最后 90 个交易日）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "证券代码，如 000001"),
            Param("market", "str", False, '"sz"', "市场：sz 深市 / sh 沪市 / bj 北交所"),
            Param(
                "adjust",
                "str",
                False,
                '"none"',
                "复权：qfq 前复权 / hfq 后复权 / none 不复权",
            ),
        ),
        outputs=tuple(Field(*f) for f in _CYQ_FIELDS),
        container_fields=tuple(Field(*f) for f in _CYQ_SERIES_FIELDS),
        example=(
            "from em import stock_cyq_em\n"
            "from em.domain.queries import ChipDistributionQuery\n"
            "\n"
            'series = stock_cyq_em(ChipDistributionQuery(code="000001", market="sz"))\n'
            "print(series.code, series.name, series.adjust, len(series.items))\n"
            "print(series.items[-1])"
        ),
        dataframe_variant="df_stock_cyq_em",
    ),
    Interface(
        name="stock_fund_flow_em",
        category="fund_flow",
        desc="个股历史资金流（日线，主力/超大单/大单/中单/小单净流入）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "证券代码，如 000001"),
            Param("market", "str", False, '"sz"', "市场：sz 深市 / sh 沪市 / bj 北交所"),
        ),
        outputs=tuple(Field(*f) for f in _FUND_FLOW_FIELDS),
        container_fields=tuple(Field(*f) for f in _STOCK_FUND_FLOW_SERIES_FIELDS),
        example=(
            "from em import stock_fund_flow_em\n"
            "from em.domain.queries import FundFlowQuery\n"
            "\n"
            'series = stock_fund_flow_em(FundFlowQuery(code="000001", market="sz"))\n'
            "print(series.code, series.name, len(series.items))\n"
            "for f in series.items[-3:]:\n"
            "    print(f.date, f.main_net_inflow, f.main_net_pct)"
        ),
        dataframe_variant="df_stock_fund_flow_em",
    ),
    Interface(
        name="board_fund_flow_em",
        category="fund_flow",
        desc="板块历史资金流（行业/概念/地域，日线，主力/超大单/大单/中单/小单净流入，不含收盘价/涨跌幅）",
        documented=True,
        inputs=(Param("board", "str", False, '"BK0438"', "板块代码（如 BK0438 食品饮料）"),),
        outputs=tuple(Field(*f) for f in _BOARD_FUND_FLOW_FIELDS),
        container_fields=tuple(Field(*f) for f in _BOARD_FUND_FLOW_SERIES_FIELDS),
        example=(
            "from em import board_fund_flow_em\n"
            "from em.domain.queries import BoardFundFlowQuery\n"
            "\n"
            'series = board_fund_flow_em(BoardFundFlowQuery(board="BK0438"))\n'
            "print(series.code, series.name, len(series.items))\n"
            "for f in series.items[-3:]:\n"
            "    print(f.date, f.main_net_inflow, f.main_net_pct)"
        ),
        dataframe_variant="df_board_fund_flow_em",
    ),
    Interface(
        name="board_kline_em",
        category="kline",
        desc="板块历史 K 线（行业/概念/地域，日/周/月/分钟，板块指数点位）",
        documented=True,
        inputs=(
            Param("board", "str", False, '"BK0438"', "板块代码（如 BK0438 食品饮料）"),
            Param(
                "period",
                "str",
                False,
                '"day"',
                "周期：day 日K / week 周K / month 月K / 5m / 15m / 30m / 60m（兼容上游别名 daily/weekly/monthly 与 日k/周k/月k），未知回退 day",
            ),
            Param("beg", "str", False, '"0"', "起始日期 YYYYMMDD，0 表示不限"),
            Param("end", "str", False, '"20500101"', "结束日期 YYYYMMDD"),
        ),
        outputs=tuple(Field(*f) for f in _BOARD_KLINE_FIELDS),
        container_fields=tuple(Field(*f) for f in _BOARD_KLINE_SERIES_FIELDS),
        example=(
            "from em import board_kline_em\n"
            "from em.domain.queries import BoardKlineQuery\n"
            "\n"
            "series = board_kline_em(\n"
            '    BoardKlineQuery(board="BK0438", period="day", beg="20261102", end="20261104")\n'
            ")\n"
            "print(series.code, series.name, len(series.items))\n"
            "for k in series.items[-3:]:\n"
            "    print(k.date, k.open, k.close, k.change_pct)"
        ),
        dataframe_variant="df_board_kline_em",
    ),
    Interface(
        name="board_industry_list_em",
        category="board",
        desc="板块列表（行业/概念/地域，行业支持一/二/三级，含上涨下跌家数与领涨领跌股）",
        documented=True,
        inputs=(
            Param(
                "board_type",
                "str",
                False,
                '"industry"',
                "板块类型：industry 行业 / concept 概念 / region 地域，未知回退 industry",
            ),
            Param(
                "level",
                "str",
                False,
                '"1"',
                "行业分级：1 一级 / 2 二级 / 3 三级 / all 全级别，仅 industry 有效，未知回退 1",
            ),
            Param("sort", "str", False, '"f3"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，上游上限 100"),
        ),
        outputs=tuple(Field(*f) for f in _BOARD_LIST_FIELDS),
        example=(
            "from em import board_industry_list_em\n"
            "from em.domain.queries import BoardListQuery\n"
            "\n"
            'page = board_industry_list_em(BoardListQuery(board_type="industry", level="1", size=5))\n'
            "print(page.total)\n"
            "for b in page.items:\n"
            "    print(b.code, b.name, b.change_pct, b.up_count, b.down_count)"
        ),
        dataframe_variant="df_board_industry_list_em",
    ),
    Interface(
        name="index_list_em",
        category="index",
        desc="指数列表（沪深重要指数/上证系列/深证系列/中证系列，含点位、成交量与量比）",
        documented=True,
        inputs=(
            Param(
                "series",
                "str",
                False,
                '"main"',
                "指数系列：main 沪深重要指数 / sh 上证系列 / sz 深证系列 / csi 中证系列，"
                "未知回退 main",
            ),
            Param("sort", "str", False, '"f3"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，上游上限 100"),
        ),
        outputs=tuple(Field(*f) for f in _INDEX_LIST_FIELDS),
        container_fields=tuple(Field(*f) for f in _INDEX_LIST_PAGE_FIELDS),
        example=(
            "from em import index_list_em\n"
            "from em.domain.queries import IndexListQuery\n"
            "\n"
            'page = index_list_em(IndexListQuery(series="main", sort="f6", size=3))\n'
            "print(page.total)\n"
            "for i in page.items:\n"
            "    print(i.code, i.market, i.name, i.price, i.change_pct)"
        ),
        dataframe_variant="df_index_list_em",
    ),
    Interface(
        name="hk_hot_rank_em",
        category="hk",
        desc="港股个股人气榜：榜单、历史趋势、实时变动与最新排名；由 dataset 和 code 选择口径",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"rank"',
                "rank 人气榜前 100 名 / history 历史趋势 / realtime 实时变动 / latest 最新排名",
            ),
            Param(
                "code",
                "str",
                False,
                '"00700"',
                "5 位港股代码（保留前导零）；rank 不使用",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import hk_hot_rank_em\n"
            "from em.domain.queries import HkHotRankQuery\n\n"
            'page = hk_hot_rank_em(HkHotRankQuery(dataset="rank"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_hk_hot_rank_em",
    ),
    Interface(
        name="hk_comparison_em",
        category="hk",
        desc="港股同行比较：成长性、估值与规模比较；由 dataset 和 code 选择口径",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"growth"',
                "growth 成长性比较 / valuation 估值比较 / scale 规模比较",
            ),
            Param(
                "code",
                "str",
                False,
                '"03900"',
                "5 位港股代码（保留前导零）",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import hk_comparison_em\n"
            "from em.domain.queries import HkComparisonQuery\n\n"
            'page = hk_comparison_em(HkComparisonQuery(dataset="growth", code="03900"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_hk_comparison_em",
    ),
    Interface(
        name="hk_famous_spot_em",
        category="hk",
        desc="知名港股实时行情快照（价格与成交额港元、成交量股，单页上限 100 条自动翻完）",
        documented=True,
        inputs=(
            Param(
                "query",
                "HkFamousSpotQuery | None",
                False,
                "None",
                "无业务筛选参数，仅用于统一查询签名",
            ),
            Param("settings", "Settings | None", False, "None", "留空从环境变量读取"),
        ),
        outputs=tuple(Field(*f) for f in _HK_STOCK_LIST_FIELDS),
        container_fields=tuple(Field(*f) for f in _HK_STOCK_PAGE_FIELDS),
        example=(
            "from em import hk_famous_spot_em\n"
            "from em.domain.queries import HkFamousSpotQuery\n"
            "\n"
            "page = hk_famous_spot_em(HkFamousSpotQuery())\n"
            "print(page.total, len(page.items))\n"
            "for q in page.items[:3]:\n"
            "    print(q.code, q.name, q.price, q.change_pct)"
        ),
        dataframe_variant="df_hk_famous_spot_em",
    ),
    Interface(
        name="hk_financial_indicator_em",
        category="hk",
        desc="港股历史主要指标：年度或全部报告期；由 dataset 和 code 选择口径，币种取同报告期摘要",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"annual"',
                "annual 年度（DATE_TYPE_CODE=001）/ period 全部报告期",
            ),
            Param(
                "code",
                "str",
                False,
                '"00700"',
                "5 位港股代码（保留前导零）",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import hk_financial_indicator_em\n"
            "from em.domain.queries import HkFinancialIndicatorQuery\n\n"
            'page = hk_financial_indicator_em(HkFinancialIndicatorQuery(dataset="annual"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_hk_financial_indicator_em",
    ),
    Interface(
        name="hk_financial_report_em",
        category="hk",
        desc="港股三表：资产负债表、利润表与现金流量表；按报表类型与年度/报告期选择",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"balance_annual"',
                "balance_annual / balance_period / income_annual / income_period / "
                "cashflow_annual / cashflow_period",
            ),
            Param(
                "code",
                "str",
                False,
                '"00700"',
                "5 位港股代码（保留前导零）",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import hk_financial_report_em\n"
            "from em.domain.queries import HkFinancialReportQuery\n\n"
            'page = hk_financial_report_em(HkFinancialReportQuery(dataset="balance_annual"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_hk_financial_report_em",
    ),
    Interface(
        name="hk_profile_em",
        category="hk",
        desc="港股资料与最新指标：证券资料、公司资料、分红派息与最新指标；由 dataset 和 code 选择口径",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"security"',
                "security 证券资料 / company 公司资料 / dividend 分红派息 / indicator 最新指标",
            ),
            Param(
                "code",
                "str",
                False,
                '"03900"',
                "5 位港股代码（保留前导零）",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import hk_profile_em\n"
            "from em.domain.queries import HkProfileQuery\n\n"
            'page = hk_profile_em(HkProfileQuery(dataset="security", code="03900"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_hk_profile_em",
    ),
    Interface(
        name="hk_stock_list_full_em",
        category="hk",
        desc="港股实时列表完整上游列（序号、代码、名称、最新价、涨跌、开高低收、成交量与成交额）",
        documented=True,
        inputs=(
            Param(
                "scope",
                "str",
                False,
                '"all"',
                "范围：all 全部（主板 + 创业板 + ETF/基金 + 债券）/ main 主板 / gem 创业板，未知回退 all",
            ),
            Param("sort", "str", False, '"f12"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，1–100"),
        ),
        outputs=tuple(Field(*f) for f in _HK_STOCK_LIST_FULL_FIELDS),
        container_fields=tuple(Field(*f) for f in _HK_STOCK_LIST_FULL_PAGE_FIELDS),
        example=(
            "from em import hk_stock_list_full_em\n"
            "from em.domain.queries import HkStockListFullQuery\n\n"
            'page = hk_stock_list_full_em(HkStockListFullQuery(scope="all", size=3))\n'
            "print(page.total)\n"
            "for item in page.items:\n"
            "    print(item.sequence, item.code, item.name, item.price, item.turnover)"
        ),
        dataframe_variant="df_hk_stock_list_full_em",
    ),
    Interface(
        name="hk_stock_list_em",
        category="hk",
        desc="港股列表（主板/创业板，价格与成交额单位为港元，不含 ETF 与债券）",
        documented=True,
        inputs=(
            Param(
                "scope",
                "str",
                False,
                '"all"',
                "范围：all 主板 + 创业板 / main 主板 / gem 创业板，未知回退 all",
            ),
            Param("sort", "str", False, '"f3"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，上游上限 100"),
        ),
        outputs=_fields_with_sources("hk_stock_list_em", _HK_STOCK_LIST_FIELDS),
        container_fields=tuple(Field(*f) for f in _HK_STOCK_PAGE_FIELDS),
        example=(
            "from em import hk_stock_list_em\n"
            "from em.domain.queries import HkStockListQuery\n"
            "\n"
            'page = hk_stock_list_em(HkStockListQuery(scope="main", sort="f6", size=3))\n'
            "print(page.total)\n"
            "for q in page.items:\n"
            "    print(q.code, q.name, q.price, q.change_pct)"
        ),
        dataframe_variant="df_hk_stock_list_em",
    ),
    Interface(
        name="fund_list_em",
        category="fund",
        desc="场内基金列表（ETF/LOF，含 IOPV 实时估值、折价率与市值）",
        documented=True,
        inputs=(
            Param(
                "fund_type",
                "str",
                False,
                '"etf"',
                "基金类型：etf / lof / all（ETF + LOF），未知回退 etf",
            ),
            Param("sort", "str", False, '"f3"', "排序字段（上游 f* 字段名）"),
            Param("page", "int", False, "1", "页码，从 1 起"),
            Param("size", "int", False, "20", "每页条数，上游上限 100"),
        ),
        outputs=tuple(Field(*f) for f in _FUND_LIST_FIELDS),
        container_fields=tuple(Field(*f) for f in _FUND_LIST_PAGE_FIELDS),
        example=(
            "from em import fund_list_em\n"
            "from em.domain.queries import FundListQuery\n"
            "\n"
            'page = fund_list_em(FundListQuery(fund_type="etf", sort="f6", size=3))\n'
            "print(page.total)\n"
            "for q in page.items:\n"
            "    print(q.code, q.market, q.name, q.price, q.iopv, q.discount_rate)"
        ),
        dataframe_variant="df_fund_list_em",
    ),
    Interface(
        name="stock_limit_pool_em",
        category="pool",
        desc="涨跌停股池（涨停/昨日涨停/强势/次新/炸板/跌停，按交易日取整池，含封板资金与连板数）",
        documented=True,
        inputs=(
            Param(
                "pool_type",
                "str",
                False,
                '"limit_up"',
                "股池：limit_up 涨停 / prev_limit_up 昨日涨停 / strong 强势 / sub_new 次新 / "
                "broken 炸板 / limit_down 跌停，未知回退 limit_up",
            ),
            Param(
                "date",
                "str | None",
                False,
                "None",
                "交易日 YYYYMMDD，留空取最近交易日；上游只保留约 15 个交易日",
            ),
        ),
        outputs=_fields_with_sources("stock_limit_pool_em", _LIMIT_POOL_FIELDS),
        container_fields=tuple(Field(*f) for f in _LIMIT_POOL_PAGE_FIELDS),
        example=(
            "from em import stock_limit_pool_em\n"
            "from em.domain.queries import LimitPoolQuery\n"
            "\n"
            'page = stock_limit_pool_em(LimitPoolQuery(pool_type="limit_up", date="20261106"))\n'
            "print(page.date, page.total)\n"
            "for s in page.items[:5]:\n"
            "    print(s.code, s.name, s.limit_up_streak, s.first_seal_time, s.seal_fund)"
        ),
        dataframe_variant="df_stock_limit_pool_em",
    ),
    Interface(
        name="stock_info_em",
        category="stock",
        desc="个股基本信息（行业/上市时间/总股本/流通股/总市值/流通市值/最新价）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "股票代码，如 000001"),
            Param(
                "market", "str", False, '"sz"', "市场：sz 深市 / sh 沪市 / bj 北交所，未知回退 sz"
            ),
        ),
        outputs=_fields_with_sources("stock_info_em", _STOCK_INFO_FIELDS),
        example=(
            "from em import stock_info_em\n"
            "from em.domain.queries import StockInfoQuery\n"
            "\n"
            'info = stock_info_em(StockInfoQuery(code="600519", market="sh"))\n'
            "print(info.name, info.industry, info.listing_date, info.total_market_cap)"
        ),
        dataframe_variant="df_stock_info_em",
    ),
    Interface(
        name="stock_valuation_em",
        category="stock",
        desc="单只 A 股历史市值、股本与估值指标（收盘价、PE/PB/PEG/PCF/PS）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"300766"', "6 位 A 股代码"),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "交易起始日 YYYYMMDD；只给起始取到北京时间今天；两端留空取全部历史",
            ),
            Param("end_date", "str | None", False, "None", "交易结束日 YYYYMMDD；只给结束只查该日"),
        ),
        outputs=_fields_with_sources("stock_valuation_em", _STOCK_VALUATION_FIELDS),
        container_fields=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_valuation_em\n"
            "from em.domain.queries import StockValuationQuery\n\n"
            'page = stock_valuation_em(StockValuationQuery(code="300766"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_valuation_em",
    ),
    Interface(
        name="stock_repurchase_em",
        category="corporate_action",
        desc="A 股回购计划、回购价格与实施进度",
        documented=True,
        inputs=(
            Param("code", "str | None", False, "None", "6 位 A 股代码；留空不限制股票"),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "最新公告起始日 YYYYMMDD；只给起始取到北京时间今天；两端留空不限制日期",
            ),
            Param(
                "end_date", "str | None", False, "None", "最新公告结束日 YYYYMMDD；只给结束只查该日"
            ),
            Param(
                "progress",
                "str | None",
                False,
                "None",
                "001 董事会预案 / 002 股东大会通过 / 003 股东大会否决 / 004 实施中 / 005 停止实施 / 006 完成实施，也接受对应中文进度；留空不限",
            ),
        ),
        outputs=_fields_with_sources("stock_repurchase_em", _STOCK_REPURCHASE_FIELDS),
        container_fields=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_repurchase_em\n"
            "from em.domain.queries import StockRepurchaseQuery\n\n"
            "page = stock_repurchase_em(StockRepurchaseQuery())\n"
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_repurchase_em",
    ),
    Interface(
        name="stock_suspension_em",
        category="corporate_action",
        desc="A 股停牌时间、原因、期限与预计复牌日期；日期留空取北京时间今天",
        documented=True,
        inputs=(
            Param(
                "date",
                "str | None",
                False,
                "None",
                "查询日期 YYYYMMDD；留空取北京时间今天，含当日预计复牌的记录",
            ),
        ),
        outputs=_fields_with_sources("stock_suspension_em", _STOCK_SUSPENSION_FIELDS),
        container_fields=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_suspension_em\n"
            "from em.domain.queries import StockSuspensionQuery\n\n"
            'page = stock_suspension_em(StockSuspensionQuery(date="20261202"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_suspension_em",
    ),
    Interface(
        name="stock_bid_ask_em",
        category="stock",
        desc="个股五档盘口与行情快照（买卖五档、均价、涨跌停价、外盘、量比）",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "股票代码，如 000001"),
            Param(
                "market", "str", False, '"sz"', "市场：sz 深市 / sh 沪市 / bj 北交所，未知回退 sz"
            ),
        ),
        outputs=_fields_with_sources("stock_bid_ask_em", _STOCK_BID_ASK_FIELDS),
        example=(
            "from em import stock_bid_ask_em\n"
            "from em.domain.queries import StockBidAskQuery\n"
            "\n"
            'book = stock_bid_ask_em(StockBidAskQuery(code="000001", market="sz"))\n'
            "print(book.price, book.avg_price)\n"
            "for i, (b, a) in enumerate(zip(book.bids, book.asks), start=1):\n"
            '    print(f"买{i} {b.price} {b.volume}  卖{i} {a.price} {a.volume}")'
        ),
        dataframe_variant="df_stock_bid_ask_em",
    ),
    Interface(
        name="stock_changes_em",
        category="changes",
        # 描述里不写“封涨停板”等含“涨停”的类型：否则检索“涨停”会与涨跌停股池同分并按名字排到前面
        desc="盘口异动（大笔买入/大笔卖出、火箭发射、高台跳水等 22 种，最近交易日按类型取全量）",
        documented=True,
        inputs=(
            Param(
                "change_type",
                "str",
                False,
                '"big_buy"',
                "异动类型，22 种：rocket_launch 火箭发射 / quick_rebound 快速反弹 / big_buy 大笔买入 / "
                "limit_up_sealed 封涨停板 / limit_down_opened 打开跌停板 / big_bid 有大买盘 / "
                "auction_up 竞价上涨 / open_above_ma5 高开5日线 / gap_up 向上缺口 / "
                "new_high_60d 60日新高 / big_rise_60d 60日大幅上涨 / accelerated_drop 加速下跌 / "
                "high_dive 高台跳水 / big_sell 大笔卖出 / limit_down_sealed 封跌停板 / "
                "limit_up_opened 打开涨停板 / big_ask 有大卖盘 / auction_down 竞价下跌 / "
                "open_below_ma5 低开5日线 / gap_down 向下缺口 / new_low_60d 60日新低 / "
                "big_drop_60d 60日大幅下跌，未知回退 big_buy",
            ),
        ),
        outputs=_fields_with_sources("stock_changes_em", _STOCK_CHANGES_FIELDS),
        container_fields=tuple(Field(*f) for f in _STOCK_CHANGES_CONTAINER_FIELDS),
        example=(
            "from em import stock_changes_em\n"
            "from em.domain.queries import StockChangesQuery\n"
            "\n"
            'page = stock_changes_em(StockChangesQuery(change_type="big_buy"))\n'
            "print(page.total)\n"
            "for c in page.items[:5]:\n"
            "    print(c.time, c.code, c.name, c.price, c.volume, c.amount)"
        ),
        dataframe_variant="df_stock_changes_em",
    ),
    Interface(
        name="board_changes_em",
        category="changes",
        desc="板块异动（当日有异动的板块：异动总次数、异动最频繁个股、各类异动次数、主力净流入）",
        documented=True,
        inputs=(),
        outputs=_fields_with_sources("board_changes_em", _BOARD_CHANGES_FIELDS),
        container_fields=tuple(Field(*f) for f in _BOARD_CHANGES_CONTAINER_FIELDS),
        example=(
            "from em import board_changes_em\n"
            "\n"
            "page = board_changes_em()\n"
            "print(page.date, page.time, page.total)\n"
            "for b in page.items[:5]:\n"
            "    print(b.code, b.name, b.change_count, b.top_stock_name, b.type_counts[:3])"
        ),
        dataframe_variant="df_board_changes_em",
    ),
    Interface(
        name="billboard_detail_em",
        category="billboard",
        desc="龙虎榜详情（按上榜日期区间取全部上榜记录：上榜原因、净买额、成交占比、上榜后涨跌幅）",
        documented=True,
        inputs=_DATE_RANGE_PARAMS,
        outputs=_fields_with_sources("billboard_detail_em", _BILLBOARD_DETAIL_FIELDS),
        container_fields=_report_page_fields("BillboardEntry", "全部上榜记录"),
        compact_container=True,
        example=(
            "from em import billboard_detail_em\n"
            "from em.domain.queries import BillboardDetailQuery\n"
            "\n"
            'page = billboard_detail_em(BillboardDetailQuery("20261106", "20261106"))\n'
            "print(page.total)\n"
            "for e in page.items[:2]:\n    print(e)"
        ),
        dataframe_variant="df_billboard_detail_em",
    ),
    Interface(
        name="billboard_stock_stats_em",
        category="billboard",
        desc="个股上榜统计（统计周期内各股的上榜次数与龙虎榜、机构买卖合计）",
        documented=True,
        inputs=_PERIOD_PARAMS,
        outputs=_fields_with_sources("billboard_stock_stats_em", _BILLBOARD_STOCK_STATS_FIELDS),
        container_fields=_report_page_fields("BillboardStockStats"),
        compact_container=True,
        example=(
            "from em import billboard_stock_stats_em\n"
            "from em.domain.queries import BillboardStockStatsQuery\n"
            "\n"
            'page = billboard_stock_stats_em(BillboardStockStatsQuery(period="1mo"))\n'
            "print(page.total)\n"
            "for s in page.items[:5]:\n"
            "    print(s.code, s.name, s.billboard_times, s.net_buy, s.institution_net_buy)"
        ),
        dataframe_variant="df_billboard_stock_stats_em",
    ),
    Interface(
        name="billboard_institution_em",
        category="billboard",
        desc="机构买卖每日统计（按上榜日期区间取有机构席位参与的上榜记录：买卖机构数、机构净买额、上榜后涨跌幅）",
        documented=True,
        inputs=_DATE_RANGE_PARAMS,
        outputs=_fields_with_sources("billboard_institution_em", _BILLBOARD_INSTITUTION_FIELDS),
        container_fields=_report_page_fields("BillboardInstitutionTrade"),
        compact_container=True,
        example=(
            "from em import billboard_institution_em\n"
            "from em.domain.queries import BillboardInstitutionQuery\n"
            "\n"
            'page = billboard_institution_em(BillboardInstitutionQuery("20261111", "20261111"))\n'
            "print(page.total)\n"
            "for t in page.items[:5]:\n"
            "    print(t.trade_date, t.code, t.name, t.buy_institutions, t.institution_net_buy)"
        ),
        dataframe_variant="df_billboard_institution_em",
    ),
    Interface(
        name="billboard_institution_stats_em",
        category="billboard",
        desc="机构席位追踪（统计周期内各股上榜时机构席位的买卖次数与金额合计）",
        documented=True,
        inputs=_PERIOD_PARAMS,
        outputs=_fields_with_sources(
            "billboard_institution_stats_em", _BILLBOARD_INSTITUTION_STATS_FIELDS
        ),
        container_fields=_report_page_fields("BillboardInstitutionStats"),
        compact_container=True,
        example=(
            "from em import billboard_institution_stats_em\n"
            "from em.domain.queries import BillboardInstitutionStatsQuery\n"
            "\n"
            'page = billboard_institution_stats_em(BillboardInstitutionStatsQuery(period="1mo"))\n'
            "print(page.total)\n"
            "for s in page.items[:5]:\n"
            "    print(s.code, s.name, s.billboard_times, s.institution_net_buy)"
        ),
        dataframe_variant="df_billboard_institution_stats_em",
    ),
    Interface(
        name="billboard_branch_active_em",
        category="billboard",
        desc="每日活跃营业部（按上榜日期区间取各营业部的买卖个股数、买卖合计与当日交易的上榜股票）",
        documented=True,
        inputs=_DATE_RANGE_PARAMS,
        outputs=_fields_with_sources("billboard_branch_active_em", _BILLBOARD_BRANCH_ACTIVE_FIELDS),
        container_fields=_report_page_fields("BillboardBranchActive"),
        compact_container=True,
        example=(
            "from em import billboard_branch_active_em\n"
            "from em.domain.queries import BillboardBranchActiveQuery\n"
            "\n"
            'page = billboard_branch_active_em(BillboardBranchActiveQuery("20261111", "20261111"))\n'
            "print(page.total)\n"
            "for b in page.items[:5]:\n"
            "    print(b.trade_date, b.branch_code, b.branch_name, b.net_buy, b.stock_codes)"
        ),
        dataframe_variant="df_billboard_branch_active_em",
    ),
    Interface(
        name="billboard_branch_rank_em",
        category="billboard",
        desc="营业部排行（统计周期内各营业部买入上榜后 1 / 2 / 3 / 5 / 10 天的买入次数、平均涨幅与上涨概率）",
        documented=True,
        inputs=_PERIOD_PARAMS,
        outputs=_fields_with_sources("billboard_branch_rank_em", _BILLBOARD_BRANCH_RANK_FIELDS),
        container_fields=_report_page_fields("BillboardBranchRank"),
        compact_container=True,
        example=(
            "from em import billboard_branch_rank_em\n"
            "from em.domain.queries import BillboardBranchRankQuery\n"
            "\n"
            'page = billboard_branch_rank_em(BillboardBranchRankQuery(period="1mo"))\n'
            "print(page.total)\n"
            "for b in page.items[:5]:\n"
            "    print(b.branch_code, b.branch_name, b.buy_times_1d, b.avg_change_1d, b.rise_prob_1d)"
        ),
        dataframe_variant="df_billboard_branch_rank_em",
    ),
    Interface(
        name="billboard_branch_stats_em",
        category="billboard",
        desc="营业部统计（统计周期内各营业部的上榜次数与买卖次数、金额合计）",
        documented=True,
        inputs=_PERIOD_PARAMS,
        outputs=_fields_with_sources("billboard_branch_stats_em", _BILLBOARD_BRANCH_STATS_FIELDS),
        container_fields=_report_page_fields("BillboardBranchStats"),
        compact_container=True,
        example=(
            "from em import billboard_branch_stats_em\n"
            "from em.domain.queries import BillboardBranchStatsQuery\n"
            "\n"
            'page = billboard_branch_stats_em(BillboardBranchStatsQuery(period="1mo"))\n'
            "print(page.total)\n"
            "for b in page.items[:5]:\n"
            "    print(b.branch_code, b.branch_name, b.billboard_times, b.buy, b.sell)"
        ),
        dataframe_variant="df_billboard_branch_stats_em",
    ),
    Interface(
        name="billboard_branch_trades_em",
        category="billboard",
        desc="营业部详情（一家营业部的上榜买卖记录：股票、买卖金额、之后 1 ~ 30 日涨跌幅）",
        documented=True,
        inputs=(
            Param(
                "branch_code",
                "str",
                True,
                "—",
                "营业部代码（见活跃营业部 / 营业部排行 / 营业部统计的 branch_code）",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "起始日期 YYYYMMDD；起止都留空取该营业部的全部历史，只给起始取到今天",
            ),
            _DATE_RANGE_PARAMS[1],
        ),
        outputs=_fields_with_sources("billboard_branch_trades_em", _BILLBOARD_BRANCH_TRADES_FIELDS),
        container_fields=_report_page_fields("BillboardBranchTrade"),
        compact_container=True,
        example=(
            "from em import billboard_branch_trades_em\n"
            "from em.domain.queries import BillboardBranchTradesQuery\n"
            "\n"
            'page = billboard_branch_trades_em(BillboardBranchTradesQuery("10188715", "20261001", "20261031"))\n'
            "print(page.total)\n"
            "for t in page.items[:5]:\n"
            "    print(t.trade_date, t.code, t.name, t.buy, t.sell, t.net_buy)"
        ),
        dataframe_variant="df_billboard_branch_trades_em",
    ),
    Interface(
        name="billboard_stock_dates_em",
        category="billboard",
        desc="个股上榜日期（一只股票历次上榜的日期，倒序）",
        documented=True,
        inputs=(Param("code", "str", True, "—", "股票代码（如 000530）"),),
        outputs=_fields_with_sources("billboard_stock_dates_em", _BILLBOARD_STOCK_DATES_FIELDS),
        container_fields=_report_page_fields("BillboardStockDate"),
        compact_container=True,
        example=(
            "from em import billboard_stock_dates_em\n"
            "from em.domain.queries import BillboardStockDatesQuery\n"
            "\n"
            'page = billboard_stock_dates_em(BillboardStockDatesQuery("000530"))\n'
            "print(page.total, [d.trade_date for d in page.items[:5]])"
        ),
        dataframe_variant="df_billboard_stock_dates_em",
    ),
    Interface(
        name="billboard_stock_em",
        category="billboard",
        desc="个股龙虎榜详情（一只股票某个上榜日买入或卖出金额最大的前 5 家营业部席位）",
        documented=True,
        inputs=(
            Param("code", "str", True, "—", "股票代码（如 000530）"),
            Param(
                "date",
                "str | None",
                False,
                "None",
                "上榜日 YYYYMMDD（可取自 billboard_stock_dates_em）；留空取该股最近一个上榜日",
            ),
            Param(
                "side",
                "str",
                False,
                '"buy"',
                "buy 买入金额最大的前 5 名 / sell 卖出金额最大的前 5 名，未知回退 buy",
            ),
        ),
        outputs=_fields_with_sources("billboard_stock_em", _BILLBOARD_STOCK_FIELDS),
        container_fields=_report_page_fields("BillboardSeat"),
        compact_container=True,
        example=(
            "from em import billboard_stock_em\n"
            "from em.domain.queries import BillboardStockQuery\n"
            "\n"
            'page = billboard_stock_em(BillboardStockQuery("000530", "20261102", side="buy"))\n'
            "for s in page.items:\n"
            "    print(s.reason, s.branch_name, s.buy, s.sell, s.net_buy)"
        ),
        dataframe_variant="df_billboard_stock_em",
    ),
    Interface(
        name="block_trade_market_daily_em",
        category="block_trade",
        desc="大宗交易市场统计（一个交易日一行：沪深京 A 股大宗交易的成交总额、溢价与折价成交额及占比、上证指数）",
        documented=True,
        inputs=(
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "起始日期 YYYYMMDD；起止都留空取全部历史（2000-08-29 起），只给起始取到今天",
            ),
            _DATE_RANGE_PARAMS[1],
        ),
        outputs=_fields_with_sources(
            "block_trade_market_daily_em", _BLOCK_TRADE_MARKET_DAILY_FIELDS
        ),
        container_fields=_report_page_fields("BlockTradeMarketDaily"),
        compact_container=True,
        example=(
            "from em import block_trade_market_daily_em\n"
            "from em.domain.queries import BlockTradeMarketDailyQuery\n"
            "\n"
            'page = block_trade_market_daily_em(BlockTradeMarketDailyQuery("20261109", "20261113"))\n'
            "print(page.total)\n"
            "for d in page.items[:5]:\n"
            "    print(d.trade_date, d.amount, d.premium_ratio, d.discount_ratio)"
        ),
        dataframe_variant="df_block_trade_market_daily_em",
    ),
    Interface(
        name="block_trade_detail_em",
        category="block_trade",
        desc="大宗交易明细（按证券类型、股票代码和交易日期区间查询；代码留空可查市场每日明细）",
        documented=True,
        inputs=(
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "起始日期 YYYYMMDD；只给起始取到北京时间今天；日期全空时有代码查该证券历史、无代码查该类型最近交易日",
            ),
            Param("end_date", "str | None", False, "None", "结束日期 YYYYMMDD；只给结束只查该日"),
            Param(
                "security_type",
                "str",
                False,
                '"ashare"',
                "证券类型：ashare A 股 / bshare B 股 / fund 基金 / bond 债券，未知回退 ashare",
            ),
            Param(
                "code",
                "str | None",
                False,
                "None",
                "6 位证券代码，需与 security_type 匹配；日期留空查该证券全部可用历史，可与日期范围组合",
            ),
        ),
        outputs=_fields_with_sources("block_trade_detail_em", _BLOCK_TRADE_DETAIL_FIELDS),
        container_fields=_report_page_fields("BlockTrade"),
        compact_container=True,
        example=(
            "from em import block_trade_detail_em\n"
            "from em.domain.queries import BlockTradeDetailQuery\n"
            "\n"
            'page = block_trade_detail_em(BlockTradeDetailQuery(code="600000"))\n'
            "print(page.total)\n"
            "for t in page.items[:5]:\n"
            "    print(t.code, t.name, t.price, t.premium_rate, t.amount, t.buyer_name, t.seller_name)"
        ),
        dataframe_variant="df_block_trade_detail_em",
    ),
    Interface(
        name="block_trade_stock_daily_em",
        category="block_trade",
        desc="大宗交易每日统计（按交易日期区间取各 A 股当天的大宗交易汇总：成交笔数、成交总量、成交总额、成交均价、折溢率）",
        documented=True,
        inputs=_DATE_RANGE_PARAMS,
        outputs=_fields_with_sources("block_trade_stock_daily_em", _BLOCK_TRADE_STOCK_DAILY_FIELDS),
        container_fields=_report_page_fields("BlockTradeStockDaily"),
        compact_container=True,
        example=(
            "from em import block_trade_stock_daily_em\n"
            "from em.domain.queries import BlockTradeStockDailyQuery\n"
            "\n"
            'page = block_trade_stock_daily_em(BlockTradeStockDailyQuery("20261112", "20261112"))\n'
            "print(page.total)\n"
            "for s in page.items[:5]:\n"
            "    print(s.code, s.name, s.deal_times, s.amount, s.premium_rate)"
        ),
        dataframe_variant="df_block_trade_stock_daily_em",
    ),
    Interface(
        name="block_trade_stock_stats_em",
        category="block_trade",
        desc="大宗交易活跃 A 股统计（统计周期内各股的成交笔数、总成交额、折溢率与上榜日后平均涨跌幅）",
        documented=True,
        inputs=_PERIOD_PARAMS,
        outputs=_fields_with_sources("block_trade_stock_stats_em", _BLOCK_TRADE_STOCK_STATS_FIELDS),
        container_fields=_report_page_fields("BlockTradeStockStats"),
        compact_container=True,
        example=(
            "from em import block_trade_stock_stats_em\n"
            "from em.domain.queries import BlockTradeStockStatsQuery\n"
            "\n"
            'page = block_trade_stock_stats_em(BlockTradeStockStatsQuery(period="1mo"))\n'
            "print(page.total)\n"
            "for s in page.items[:5]:\n"
            "    print(s.code, s.name, s.deal_times, s.amount, s.premium_rate)"
        ),
        dataframe_variant="df_block_trade_stock_stats_em",
    ),
    Interface(
        name="block_trade_branch_active_em",
        category="block_trade",
        desc="大宗交易活跃营业部统计（最近 N 个交易日各营业部的买卖笔数、买卖金额、净买入额与买入的股票）",
        documented=True,
        inputs=(
            Param(
                "period",
                "str",
                False,
                '"1d"',
                "最近 N 个交易日：1d 最近一个交易日 / 3d / 5d / 10d / 30d，未知回退 1d",
            ),
        ),
        outputs=_fields_with_sources(
            "block_trade_branch_active_em", _BLOCK_TRADE_BRANCH_ACTIVE_FIELDS
        ),
        container_fields=_report_page_fields("BlockTradeBranchActive"),
        compact_container=True,
        example=(
            "from em import block_trade_branch_active_em\n"
            "from em.domain.queries import BlockTradeBranchActiveQuery\n"
            "\n"
            'page = block_trade_branch_active_em(BlockTradeBranchActiveQuery(period="3d"))\n'
            "print(page.total)\n"
            "for b in page.items[:5]:\n"
            "    print(b.branch_code, b.branch_name, b.buy_times, b.net_buy, b.buy_stock_codes[:5])"
        ),
        dataframe_variant="df_block_trade_branch_active_em",
    ),
    Interface(
        name="block_trade_branch_rank_em",
        category="block_trade",
        desc="大宗交易营业部排行（最近 N 个交易日各营业部买入后 1 / 5 / 10 / 20 天的买入次数、平均涨幅与上涨概率）",
        documented=True,
        inputs=(
            Param(
                "period",
                "str",
                False,
                '"30d"',
                "最近 N 个交易日：30d / 90d / 180d / 360d"
                "（东财页面叫近一月 / 近三月 / 近六月 / 近一年），未知回退 30d",
            ),
        ),
        outputs=_fields_with_sources("block_trade_branch_rank_em", _BLOCK_TRADE_BRANCH_RANK_FIELDS),
        container_fields=_report_page_fields("BlockTradeBranchRank"),
        compact_container=True,
        example=(
            "from em import block_trade_branch_rank_em\n"
            "from em.domain.queries import BlockTradeBranchRankQuery\n"
            "\n"
            'page = block_trade_branch_rank_em(BlockTradeBranchRankQuery(period="30d"))\n'
            "print(page.total)\n"
            "for b in page.items[:5]:\n"
            "    print(b.branch_code, b.branch_name, b.buy_times_5d, b.avg_change_5d, b.rise_prob_5d)"
        ),
        dataframe_variant="df_block_trade_branch_rank_em",
    ),
    Interface(
        name="earnings_report_em",
        category="earnings",
        desc="业绩报告（按报告期取各公司的每股收益、营业总收入、净利润及同比环比、净资产收益率、销售毛利率）",
        documented=True,
        inputs=_REPORT_PERIOD_PARAMS,
        outputs=_fields_with_sources("earnings_report_em", _EARNINGS_REPORT_FIELDS),
        container_fields=_report_page_fields("EarningsReport"),
        compact_container=True,
        example=(
            "from em import earnings_report_em\n"
            "from em.domain.queries import EarningsReportQuery\n"
            "\n"
            'page = earnings_report_em(EarningsReportQuery("20260930"))\n'
            "print(page.total)\n"
            "for r in page.items[:5]:\n"
            "    print(r.code, r.name, r.eps, r.revenue, r.net_profit, r.net_profit_yoy)"
        ),
        dataframe_variant="df_earnings_report_em",
    ),
    Interface(
        name="earnings_express_em",
        category="earnings",
        desc="业绩快报（按报告期取发布了快报的公司的营业收入、净利润及去年同期、同比环比、每股净资产）",
        documented=True,
        inputs=_REPORT_PERIOD_PARAMS,
        outputs=_fields_with_sources("earnings_express_em", _EARNINGS_EXPRESS_FIELDS),
        container_fields=_report_page_fields("EarningsExpress"),
        compact_container=True,
        example=(
            "from em import earnings_express_em\n"
            "from em.domain.queries import EarningsExpressQuery\n"
            "\n"
            'page = earnings_express_em(EarningsExpressQuery("20251231"))\n'
            "print(page.total)\n"
            "for r in page.items[:5]:\n"
            "    print(r.code, r.name, r.revenue, r.net_profit, r.net_profit_yoy, r.notice_date)"
        ),
        dataframe_variant="df_earnings_express_em",
    ),
    Interface(
        name="earnings_forecast_em",
        category="earnings",
        desc="业绩预告（按报告期取各公司的预测指标、预测数值上下限、业绩变动幅度、预告类型与变动原因）",
        documented=True,
        inputs=_REPORT_PERIOD_PARAMS,
        outputs=_fields_with_sources("earnings_forecast_em", _EARNINGS_FORECAST_FIELDS),
        container_fields=_report_page_fields("EarningsForecast"),
        compact_container=True,
        example=(
            "from em import earnings_forecast_em\n"
            "from em.domain.queries import EarningsForecastQuery\n"
            "\n"
            'page = earnings_forecast_em(EarningsForecastQuery("20251231"))\n'
            "print(page.total)\n"
            "for r in page.items[:5]:\n"
            "    print(r.code, r.name, r.indicator, r.forecast_type, r.lower, r.upper)"
        ),
        dataframe_variant="df_earnings_forecast_em",
    ),
    Interface(
        name="earnings_schedule_em",
        category="earnings",
        desc="预约披露时间（按报告期取各公司定期报告的首次预约、历次变更与实际披露日期）",
        documented=True,
        inputs=_REPORT_PERIOD_PARAMS,
        outputs=_fields_with_sources("earnings_schedule_em", _EARNINGS_SCHEDULE_FIELDS),
        container_fields=_report_page_fields("EarningsSchedule"),
        compact_container=True,
        example=(
            "from em import earnings_schedule_em\n"
            "from em.domain.queries import EarningsScheduleQuery\n"
            "\n"
            'page = earnings_schedule_em(EarningsScheduleQuery("20260930"))\n'
            "print(page.total)\n"
            "for r in page.items[:5]:\n"
            "    print(r.code, r.name, r.first_appoint_date, r.appoint_date, r.actual_date)"
        ),
        dataframe_variant="df_earnings_schedule_em",
    ),
    Interface(
        name="balance_sheet_em",
        category="financial_statements",
        desc="资产负债表（按报告期取各公司的货币资金、应收账款、存货、总资产、总负债、股东权益及同比、资产负债率）",
        documented=True,
        inputs=_REPORT_PERIOD_PARAMS,
        outputs=_fields_with_sources("balance_sheet_em", _BALANCE_SHEET_FIELDS),
        container_fields=_report_page_fields("BalanceSheet"),
        compact_container=True,
        example=(
            "from em import balance_sheet_em\n"
            "from em.domain.queries import BalanceSheetQuery\n"
            "\n"
            'page = balance_sheet_em(BalanceSheetQuery("20260930"))\n'
            "print(page.total)\n"
            "for r in page.items[:5]:\n"
            "    print(r.code, r.name, r.total_assets, r.total_liabilities, r.debt_asset_ratio)"
        ),
        dataframe_variant="df_balance_sheet_em",
    ),
    Interface(
        name="income_statement_em",
        category="financial_statements",
        desc="利润表（按报告期取各公司的营业总收入、营业总支出及各项费用、营业利润、利润总额、净利润、扣非净利润及同比）",
        documented=True,
        inputs=_REPORT_PERIOD_PARAMS,
        outputs=_fields_with_sources("income_statement_em", _INCOME_STATEMENT_FIELDS),
        container_fields=_report_page_fields("IncomeStatement"),
        compact_container=True,
        example=(
            "from em import income_statement_em\n"
            "from em.domain.queries import IncomeStatementQuery\n"
            "\n"
            'page = income_statement_em(IncomeStatementQuery("20260930"))\n'
            "print(page.total)\n"
            "for r in page.items[:5]:\n"
            "    print(r.code, r.name, r.revenue, r.operating_profit, r.net_profit, r.net_profit_yoy)"
        ),
        dataframe_variant="df_income_statement_em",
    ),
    Interface(
        name="cash_flow_statement_em",
        category="financial_statements",
        desc="现金流量表（按报告期取各公司的经营、投资、筹资活动现金流量净额及其净现金流占比、净现金流及同比）",
        documented=True,
        inputs=_REPORT_PERIOD_PARAMS,
        outputs=_fields_with_sources("cash_flow_statement_em", _CASH_FLOW_STATEMENT_FIELDS),
        container_fields=_report_page_fields("CashFlowStatement"),
        compact_container=True,
        example=(
            "from em import cash_flow_statement_em\n"
            "from em.domain.queries import CashFlowStatementQuery\n"
            "\n"
            'page = cash_flow_statement_em(CashFlowStatementQuery("20260930"))\n'
            "print(page.total)\n"
            "for r in page.items[:5]:\n"
            "    print(r.code, r.name, r.net_cash_flow, r.operating_net, r.investing_net, r.financing_net)"
        ),
        dataframe_variant="df_cash_flow_statement_em",
    ),
    Interface(
        name="shareholder_data_em",
        category="shareholder",
        desc="股东户数、十大股东/流通股东及股东变动、分析、统计、协同数据；由 dataset 选择报表，报告期留空取最新",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"holdings"',
                "count / count_history / holdings / free_holdings / holder_change / holder_analysis / holder_statistics / holder_teamwork",
            ),
            Param(
                "report_date",
                "str | None",
                False,
                "None",
                "报告期 YYYYMMDD，持股报表一般使用季末；留空时 count 取各股最新，未给 code 的其他报表取最近季末，给了 code 的个股报表取该股最新报告期；count_history 与 holder_teamwork 不使用",
            ),
            Param(
                "code",
                "str | None",
                False,
                "None",
                "股票代码；支持 count_history（必填 6 位）、holdings、free_holdings、holder_analysis、count",
            ),
            Param(
                "holder_type",
                "str",
                False,
                '"个人"',
                "股东类型过滤，仅 holdings / holder_teamwork 使用；“其它”会按上游写法“其他”归一（忽略首尾空白）",
            ),
            Param(
                "change_type",
                "str",
                False,
                '"新进"',
                "持股变动过滤，仅 holdings 使用：新进 / 增加 / 不变 / 减少",
            ),
            Param(
                "limit",
                "int | None",
                False,
                "None",
                "最多返回条数；None 时 holdings / free_holdings / holder_change / holder_analysis / holder_statistics 默认 10000 条、holder_teamwork 默认 5000 条，其他数据集不限制；0 表示不限制",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import shareholder_data_em\n"
            "from em.domain.queries import ShareholderQuery\n\n"
            'page = shareholder_data_em(ShareholderQuery(dataset="count", code="600519"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_shareholder_data_em",
    ),
    Interface(
        name="shareholder_top10_em",
        category="shareholder",
        desc="F10 单股十大股东与十大流通股东；按 6 位 A 股代码与季末报告期查询",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"holding"',
                "holding 十大股东 / free_holding 十大流通股东",
            ),
            Param(
                "code",
                "str",
                False,
                '"600519"',
                "6 位 A 股代码（自动补 SH / SZ / BJ 市场前缀）",
            ),
            Param(
                "report_date",
                "str | None",
                False,
                "None",
                "报告期 YYYYMMDD，必须为季末（0331 / 0630 / 0930 / 1231）；留空取最近已结束季末",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import shareholder_top10_em\n"
            "from em.domain.queries import ShareholderTop10Query\n\n"
            "page = shareholder_top10_em(\n"
            '    ShareholderTop10Query(dataset="holding", code="600519", report_date="20260930")\n'
            ")\n"
            "print(page.fields, page.total)\n"
            "for item in page.items[:2]:\n"
            "    print(item.as_dict())"
        ),
        dataframe_variant="df_shareholder_top10_em",
    ),
    Interface(
        name="institution_research_em",
        category="research",
        desc="机构调研明细或机构调研统计；调研明细按调研日期筛选，统计按公告日期筛选",
        documented=True,
        inputs=(
            Param("dataset", "str", False, '"detail"', "detail 调研明细 / statistics 调研统计"),
            Param(
                "date",
                "str | None",
                False,
                "None",
                "严格下界 YYYYMMDD；detail 对应调研日期，statistics 对应公告日期；留空取滚动近期窗口",
            ),
            Param("limit", "int | None", False, "None", "最多返回条数；None 或 0 表示不限制"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import institution_research_em\n"
            "from em.domain.queries import InstitutionResearchQuery\n\n"
            'page = institution_research_em(InstitutionResearchQuery(dataset="detail", date="20261125", limit=2))\n'
            "print(page.total)\n"
            "for item in page.items:\n"
            "    print(item.as_dict())"
        ),
        dataframe_variant="df_institution_research_em",
    ),
    Interface(
        name="fund_holdings_em",
        category="fund",
        desc="指定报告期的机构投资者持仓汇总或单只基金逐股票持仓明细；两类结果字段与请求来源不同",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"market"',
                "market 按股票汇总 / fund_detail 单只基金持仓明细",
            ),
            Param(
                "report_date",
                "str | None",
                False,
                "None",
                "报告期 YYYYMMDD，必须为季末；留空取最近已结束季末",
            ),
            Param("code", "str | None", False, "None", "基金代码；fund_detail 必填"),
            Param(
                "investor_type",
                "str",
                False,
                '"基金持仓"',
                "market 的投资者类别：基金持仓 / QFII持仓 / 社保持仓 / 券商持仓 / 保险持仓 / 信托持仓",
            ),
            Param("limit", "int | None", False, "None", "最多返回条数；None 或 0 表示不限制"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import fund_holdings_em\n"
            "from em.domain.queries import FundHoldingsQuery\n\n"
            'page = fund_holdings_em(FundHoldingsQuery(dataset="fund_detail", report_date="20260930", code="005827"))\n'
            "print(page.total)\n"
            "for item in page.items:\n"
            "    print(item.as_dict())"
        ),
        dataframe_variant="df_fund_holdings_em",
    ),
    Interface(
        name="shareholder_behavior_em",
        category="shareholder",
        desc="股东大会、十大流通股东分析/变动/统计/协同、股东增减持、一致行动人与董监高持股行为；由 dataset 选择上游报表",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"free_analysis"',
                "free_analysis / free_change / free_statistics / free_teamwork / meeting / executive_change / action_in_concert / management_detail / management_person",
            ),
            Param(
                "report_date",
                "str | None",
                False,
                "None",
                "报告期 YYYYMMDD；适用于流通股东专题与一致行动人，留空取最近已结束季末",
            ),
            Param("code", "str | None", False, "None", "股票代码；management_person 必填"),
            Param(
                "person_name", "str | None", False, "None", "董监高人员姓名；management_person 必填"
            ),
            Param(
                "holder_type",
                "str",
                False,
                '"社保"',
                "free_change / free_statistics / free_teamwork 股东类型筛选，可传全部 / 个人 / 基金 / QFII / 社保 / 券商 / 信托 / 其他",
            ),
            Param(
                "direction",
                "str",
                False,
                '"全部"',
                "executive_change 的方向：全部 / 股东增持 / 股东减持",
            ),
            Param("limit", "int | None", False, "None", "最多返回条数；None 或 0 表示不限制"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import shareholder_behavior_em\n"
            "from em.domain.queries import ShareholderBehaviorQuery\n\n"
            'page = shareholder_behavior_em(ShareholderBehaviorQuery(dataset="free_analysis", report_date="20260930", limit=2))\n'
            "print(page.total)\n"
            "for item in page.items:\n"
            "    print(item.as_dict())"
        ),
        dataframe_variant="df_shareholder_behavior_em",
    ),
    Interface(
        name="stock_goodwill_em",
        category="company_analysis",
        desc="A 股商誉专题：个股商誉明细、行业商誉、市场概况与减值预期",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"detail"',
                "detail 个股明细 / industry 行业 / market 市场概况 / forecast 减值预期",
            ),
            Param(
                "report_date",
                "str | None",
                False,
                "None",
                "报告期 YYYYMMDD；留空取最新报告期，market 不使用",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_goodwill_em\n"
            "from em.domain.queries import StockGoodwillQuery\n\n"
            'page = stock_goodwill_em(StockGoodwillQuery(dataset="detail"))\n'
            "print(page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_goodwill_em",
    ),
    Interface(
        name="stock_peer_comparison_em",
        category="company_analysis",
        desc="A 股同行比较：杜邦分析、成长性、规模与估值四类比较，包含行业平均/中值行",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"dupont"',
                "dupont 杜邦 / growth 成长性 / scale 规模 / valuation 估值",
            ),
            Param("code", "str", False, '"000895"', "6 位 A 股代码"),
            Param("market", "str", False, '"sz"', "sh / sz / bj；未知回退 sz"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_peer_comparison_em\n"
            "from em.domain.queries import StockPeerComparisonQuery\n\n"
            'page = stock_peer_comparison_em(StockPeerComparisonQuery(dataset="dupont"))\n'
            "print(page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_peer_comparison_em",
    ),
    Interface(
        name="stock_issuance_em",
        category="issuance",
        desc="A 股新股发行与打新收益率、首发申报、上会、IPO 辅导、注册审核、注册制达标企业、配股与增发",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"apply"',
                "apply / declare / review / tutor / register / qualified / allotment / seasoned_issue",
            ),
            Param(
                "market",
                "str",
                False,
                '"all"',
                "apply 与 register 的市场范围：all / sh / sz / bj / kcb / cy；apply.sh 含科创板，register.sh 仅沪主板；未知回退 all",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_issuance_em\n"
            "from em.domain.queries import StockIssuanceQuery\n\n"
            'page = stock_issuance_em(StockIssuanceQuery(dataset="apply", market="sh"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_issuance_em",
    ),
    Interface(
        name="stock_company_event_em",
        category="company_event",
        desc="公司动态、重大合同与券商业绩月报；由 dataset 选择报表，日期留空时取最新可用日期或最近一年",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"calendar"',
                "calendar 公司动态 / major_contract 重大合同 / broker_monthly 券商业绩月报",
            ),
            Param(
                "date",
                "str | None",
                False,
                "None",
                "calendar 与 broker_monthly 的日期 YYYYMMDD；留空取上游最新可用日期",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "major_contract 起始日期 YYYYMMDD；两端留空取最近一年，只给起始取到今天",
            ),
            Param(
                "end_date",
                "str | None",
                False,
                "None",
                "major_contract 结束日期 YYYYMMDD；只给结束只取那一天",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_company_event_em\n"
            "from em.domain.queries import StockCompanyEventQuery\n\n"
            'page = stock_company_event_em(StockCompanyEventQuery(dataset="calendar", date="20261210"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_company_event_em",
    ),
    Interface(
        name="pledge_data_em",
        category="pledge",
        desc="股权质押市场概况、上市公司质押比例、明细、行业和机构分布；由 dataset 选择报表，日期留空取最近交易日",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"ratio"',
                "profile / ratio / details / industry / institutions",
            ),
            Param(
                "date",
                "str | None",
                False,
                "None",
                "ratio 的交易日 YYYYMMDD；留空取最近交易日",
            ),
            Param(
                "code",
                "str | None",
                False,
                "None",
                "股票代码，details / ratio 可用；details 未给 code 时取最近公告日",
            ),
            Param(
                "institution_type",
                "str",
                False,
                '"securities"',
                "institutions 的机构类型：bank / securities",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import pledge_data_em\n"
            "from em.domain.queries import PledgeQuery\n\n"
            'page = pledge_data_em(PledgeQuery(dataset="ratio", date="20261127", code="600370"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_pledge_data_em",
    ),
    Interface(
        name="stock_connect_em",
        category="stock_connect",
        desc="沪深港通历史资金流、每日个股持股、机构统计与个股持股明细；由 dataset 和 market 选择口径",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"flow_history"',
                "flow_history / flow_summary / daily_holdings / institution_statistics / individual_history / individual_detail；flow_summary 为全市场当日快照，不按 market、code、日期范围过滤",
            ),
            Param(
                "market",
                "str",
                False,
                '"north"',
                "north / south / sh / sz；flow_history 另支持 hk_sh / hk_sz；individual_history 按代码区分 A 股和港股",
            ),
            Param(
                "code",
                "str | None",
                False,
                "None",
                "股票代码；individual_history / individual_detail 必填",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "起始日期 YYYYMMDD；两端留空时 daily_holdings 取最近披露交易日，"
                "其他 dataset 不限制日期；只给起始取到北京时间今天",
            ),
            Param(
                "end_date",
                "str | None",
                False,
                "None",
                "结束日期 YYYYMMDD；只给结束日期时只取那一天，范围包含两端",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_connect_em\n"
            "from em.domain.queries import StockConnectQuery\n\n"
            "page = stock_connect_em(\n"
            "    StockConnectQuery(\n"
            '        dataset="individual_history", code="002008", '
            'start_date="20240812", end_date="20240816"\n'
            "    )\n"
            ")\n"
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_connect_em",
    ),
    Interface(
        name="stock_hsgt_fund_min_em",
        category="stock_connect",
        desc="北向/南向资金当日分时净流入（金额单位元；北向上游当前全为 0）",
        documented=True,
        inputs=(
            Param(
                "market",
                "str",
                False,
                '"south"',
                "north 北向（沪股通 / 深股通）/ south 南向（港股通沪 / 港股通深）",
            ),
        ),
        outputs=tuple(Field(*f) for f in _HSGT_FUND_MIN_FIELDS),
        container_fields=tuple(Field(*f) for f in _HSGT_FUND_MIN_SERIES_FIELDS),
        example=(
            "from em import stock_hsgt_fund_min_em\n"
            "from em.domain.queries import HsgtFundMinQuery\n"
            "\n"
            'series = stock_hsgt_fund_min_em(HsgtFundMinQuery(market="south"))\n'
            "print(series.market, series.date, len(series.items))\n"
            "print(series.items[-1])"
        ),
        dataframe_variant="df_stock_hsgt_fund_min_em",
    ),
    Interface(
        name="stock_hsgt_sh_hk_spot_em",
        category="stock_connect",
        desc="港股通全部标的行情快照（支持沪港通/深港通/合并，价格港元、成交量股、成交额港元）",
        documented=True,
        inputs=(
            Param(
                "query",
                "HsgtHkSpotQuery | None",
                False,
                "None",
                "market：sh 沪港通（默认）/ sz 深港通 / all 合并；仅用于统一签名",
            ),
            Param("settings", "Settings | None", False, "None", "留空从环境变量读取"),
        ),
        outputs=tuple(Field(*f) for f in _HK_STOCK_LIST_FIELDS),
        container_fields=tuple(Field(*f) for f in _HK_STOCK_PAGE_FIELDS),
        example=(
            "from em import stock_hsgt_sh_hk_spot_em\n"
            "from em.domain.queries import HsgtHkSpotQuery\n"
            "\n"
            "page = stock_hsgt_sh_hk_spot_em(HsgtHkSpotQuery())\n"
            "print(page.total, len(page.items))\n"
            "for q in page.items[:3]:\n"
            "    print(q.code, q.name, q.price, q.change_pct)"
        ),
        dataframe_variant="df_stock_hsgt_sh_hk_spot_em",
    ),
    Interface(
        name="stock_account_em",
        category="account",
        desc="全市场股票账户与两融账户历史统计；由 dataset 选择月度股票账户或日度两融账户",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"stock_account"',
                "stock_account 股票账户统计（月度，上游止于 2023-08）/ "
                "margin_account 两融账户统计（日度）",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_account_em\n"
            "from em.domain.queries import StockAccountQuery\n\n"
            'page = stock_account_em(StockAccountQuery(dataset="margin_account"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[-1].as_dict())"
        ),
        dataframe_variant="df_stock_account_em",
    ),
    Interface(
        name="stock_ab_comparison_em",
        category="stock",
        desc="AB 股比价：全部 AB 股成对行情；A 股人民币、B 股沪市美元/深市港元，比价取源站值",
        documented=True,
        inputs=(Param("dataset", "str", False, '"all"', "all 全部 AB 股比价"),),
        outputs=tuple(Field(*f) for f in _SORTED_DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_ab_comparison_em\n"
            "from em.domain.queries import StockAbComparisonQuery\n\n"
            'page = stock_ab_comparison_em(StockAbComparisonQuery(dataset="all"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_ab_comparison_em",
    ),
    Interface(
        name="stock_ah_spot_em",
        category="stock",
        desc="AH 股比价实时行情：A 股人民币、H 股港元，延迟约 15 分钟；含比价与溢价",
        documented=True,
        inputs=(Param("dataset", "str", False, '"all"', "all 全部 AH 股比价"),),
        outputs=tuple(Field(*f) for f in _SORTED_DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_ah_spot_em\n"
            "from em.domain.queries import StockAhSpotQuery\n\n"
            'page = stock_ah_spot_em(StockAhSpotQuery(dataset="all"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_ah_spot_em",
    ),
    Interface(
        name="stock_b_spot_em",
        category="stock",
        desc="B 股实时行情：沪 B 美元/深 B 港元，成交量手、成交额本地币种；停牌无成交为空",
        documented=True,
        inputs=(Param("dataset", "str", False, '"all"', "all 全部沪深 B 股"),),
        outputs=tuple(Field(*f) for f in _SORTED_DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_b_spot_em\n"
            "from em.domain.queries import StockBSpotQuery\n\n"
            'page = stock_b_spot_em(StockBSpotQuery(dataset="all"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_b_spot_em",
    ),
    Interface(
        name="stock_a_stop_em",
        category="stock",
        desc="两网及退市当前板块行情：非全部历史退市名录，价格与成交额人民币、成交量手",
        documented=True,
        inputs=(Param("dataset", "str", False, '"all"', "all 两网及退市当前板块"),),
        outputs=tuple(Field(*f) for f in _SORTED_DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_a_stop_em\n"
            "from em.domain.queries import StockAStopQuery\n\n"
            'page = stock_a_stop_em(StockAStopQuery(dataset="all"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_a_stop_em",
    ),
    Interface(
        name="stock_comment_em",
        category="stock",
        desc="千股千评：市场横截面、参与意愿、关注指数、历史评分与机构参与度；由 dataset 和 code 选择口径",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"market"',
                "market 市场横截面（无需 code）/ desire 参与意愿 / focus 关注指数 / "
                "score 历史评分 / institution 机构参与度",
            ),
            Param(
                "code",
                "str | None",
                False,
                "None",
                "6 位 A 股代码；除 market 外必填",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_comment_em\n"
            "from em.domain.queries import StockCommentQuery\n\n"
            'page = stock_comment_em(StockCommentQuery(dataset="desire", code="600000"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_comment_em",
    ),
    Interface(
        name="stock_news_em",
        category="research",
        desc="东方财富资讯：财经早餐、全球财经快讯与个股新闻搜索；由 dataset 和 keyword 选择来源",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"breakfast"',
                "breakfast 财经早餐 / global 全球财经快讯 / stock 个股新闻",
            ),
            Param(
                "keyword",
                "str | None",
                False,
                "None",
                "个股新闻关键词；stock dataset 必填",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_news_em\n"
            "from em.domain.queries import StockNewsQuery\n\n"
            'page = stock_news_em(StockNewsQuery(dataset="breakfast"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_news_em",
    ),
    Interface(
        name="stock_analyst_em",
        category="research",
        desc="东方财富分析师：年度排行、最新/历史跟踪成分股与历史指数；由 dataset、year 和 analyst_id 选择口径",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"rank"',
                "rank 年度排行 / latest 最新跟踪成分股 / history 历史跟踪成分股 / index 历史指数",
            ),
            Param("year", "str", False, '"2024"', "rank 的年度"),
            Param("analyst_id", "str", False, '"11000200926"', "详情 dataset 的分析师 ID"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_analyst_em\n"
            "from em.domain.queries import StockAnalystQuery\n\n"
            'page = stock_analyst_em(StockAnalystQuery(dataset="rank", year="2024"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_analyst_em",
    ),
    Interface(
        name="stock_hot_rank_em",
        category="stock",
        desc="个股人气榜：榜单、飙升、历史趋势、粉丝特征、实时、最新、相关股票与热词；由 dataset 和 code 选择口径",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"rank"',
                "rank 人气榜 / up 飙升榜 / history 历史趋势 / profile 粉丝特征 / "
                "realtime 实时变动 / latest 最新排名 / relate 相关股票 / keyword 热门关键词",
            ),
            Param(
                "code",
                "str",
                False,
                '"SZ000665"',
                "SZ/SH/BJ 加 6 位代码；rank/up 不使用",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_hot_rank_em\n"
            "from em.domain.queries import StockHotRankQuery\n\n"
            'page = stock_hot_rank_em(StockHotRankQuery(dataset="rank"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_hot_rank_em",
    ),
    Interface(
        name="us_stock_spot_em",
        category="us",
        desc="美股全市场实时行情：全部 140 页自动翻完，代码 f13.f12，价格美元、成交量股",
        documented=True,
        inputs=(Param("dataset", "str", False, '"all"', "all 全部美股行情"),),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import us_stock_spot_em\n"
            "from em.domain.queries import UsStockSpotQuery\n\n"
            'page = us_stock_spot_em(UsStockSpotQuery(dataset="all"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_us_stock_spot_em",
    ),
    Interface(
        name="us_famous_spot_em",
        category="us",
        desc="知名美股六类行情：科技/金融/医药食品/媒体/汽车能源/制造零售，代码 f13.f12、美元",
        documented=True,
        inputs=(
            Param(
                "category",
                "str",
                False,
                '"tech"',
                "tech/finance/medical_food/media/auto_energy/manufacturing_retail 或六类中文名",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import us_famous_spot_em\n"
            "from em.domain.queries import UsFamousSpotQuery\n\n"
            'page = us_famous_spot_em(UsFamousSpotQuery(category="tech"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_us_famous_spot_em",
    ),
    Interface(
        name="us_pink_spot_em",
        category="us",
        desc="美股粉单市场行情：10 页自动翻完，fltt=1 下价格÷1000、涨跌幅÷100 还原，代码 f13.f12",
        documented=True,
        inputs=(Param("dataset", "str", False, '"all"', "all 全部粉单市场行情"),),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import us_pink_spot_em\n"
            "from em.domain.queries import UsPinkSpotQuery\n\n"
            'page = us_pink_spot_em(UsPinkSpotQuery(dataset="all"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_us_pink_spot_em",
    ),
    Interface(
        name="us_financial_indicator_em",
        category="us",
        desc="美股历史主要指标：年报/单季报/累计季报；由 dataset 和 code 选择，普通与下划线 ticker 双分支",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"annual"',
                "annual 年报 / single 单季报 / cumulative 累计季报",
            ),
            Param("code", "str", False, '"TSLA"', "美股 ticker（如 TSLA、BRK_A，不接受点号形式）"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import us_financial_indicator_em\n"
            "from em.domain.queries import UsFinancialIndicatorQuery\n\n"
            'page = us_financial_indicator_em(UsFinancialIndicatorQuery(code="TSLA", dataset="annual"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_us_financial_indicator_em",
    ),
    Interface(
        name="us_financial_report_em",
        category="us",
        desc="美股三表：资产负债表/综合损益表/现金流量表 × 年报/单季报/累计季报；由 dataset 和 code 选择",
        documented=True,
        inputs=(
            Param(
                "dataset",
                "str",
                False,
                '"balance_annual"',
                "balance/income/cashflow 与 annual/single/cumulative 组合（9 个数据集）",
            ),
            Param("code", "str", False, '"TSLA"', "美股 ticker（如 TSLA、BRK_A，不接受点号形式）"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import us_financial_report_em\n"
            "from em.domain.queries import UsFinancialReportQuery\n\n"
            'page = us_financial_report_em(UsFinancialReportQuery(code="TSLA", dataset="balance_annual"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_us_financial_report_em",
    ),
    Interface(
        name="stock_financial_indicator_em",
        category="financial_statements",
        desc="单只 A 股主要财务指标；report 为报告期累计口径，quarterly 为上游单季度口径，保留原值",
        documented=True,
        inputs=(
            Param("code", "str", False, '"301389"', "6 位 A 股代码"),
            Param(
                "market",
                "str",
                False,
                '"sz"',
                "市场：sz 深市 / sh 沪市 / bj 北交所；必须与代码前缀匹配",
            ),
            Param(
                "dataset",
                "str",
                False,
                '"report"',
                "report 按报告期 / quarterly 按单季度；使用上游原始口径，不自行拆分或重算",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "报告期起始日 YYYYMMDD；两端留空取全部历史，只给起始取到北京时间今天",
            ),
            Param(
                "end_date",
                "str | None",
                False,
                "None",
                "报告期结束日 YYYYMMDD；只给结束只查该日，范围包含两端",
            ),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_financial_indicator_em\n"
            "from em.domain.queries import StockFinancialIndicatorQuery\n\n"
            'page = stock_financial_indicator_em(StockFinancialIndicatorQuery(code="301389"))\n'
            "for record in page.items[:2]:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_financial_indicator_em",
    ),
    Interface(
        name="stock_balance_sheet_em",
        category="financial_statements",
        desc="单只 A 股 F10 完整资产负债表；report 全部报告期、yearly 仅年报；按 ORG_TYPE 选择 GBALANCE / BBALANCE / SBALANCE / IBALANCE，保留上游全部科目",
        documented=True,
        inputs=(
            Param("code", "str", False, '"600519"', "6 位 A 股代码；退市股票使用 report"),
            Param(
                "market",
                "str",
                False,
                '"sh"',
                "市场：sh 沪市 / sz 深市 / bj 北交所；必须与代码前缀匹配",
            ),
            Param("dataset", "str", False, '"report"', "report 全部报告期 / yearly 仅年报"),
            Param(
                "company_type",
                "str",
                False,
                '"auto"',
                "auto 按 ORG_TYPE 自动判断；也可指定 general / bank / securities / insurance",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "报告期起始日 YYYYMMDD；两端留空取全部历史",
            ),
            Param("end_date", "str | None", False, "None", "报告期结束日 YYYYMMDD；范围包含两端"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_balance_sheet_em\n"
            "from em.domain.queries import StockBalanceSheetQuery\n\n"
            'page = stock_balance_sheet_em(StockBalanceSheetQuery(code="600519", start_date="20250101"))\n'
            "for record in page.items[:2]:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_balance_sheet_em",
    ),
    Interface(
        name="stock_income_statement_em",
        category="financial_statements",
        desc="单只 A 股 F10 完整利润表；report 全部报告期、yearly 仅年报、quarterly 单季度；对应 GINCOME / BINCOME / SINCOME / IINCOME 及其 QC 单季报表",
        documented=True,
        inputs=(
            Param("code", "str", False, '"600519"', "6 位 A 股代码"),
            Param("market", "str", False, '"sh"', "市场：sh / sz / bj；必须与代码前缀匹配"),
            Param(
                "dataset",
                "str",
                False,
                '"report"',
                "report 全部报告期 / yearly 仅年报 / quarterly 单季度",
            ),
            Param(
                "company_type",
                "str",
                False,
                '"auto"',
                "auto 按 ORG_TYPE 自动判断；也可指定 general / bank / securities / insurance",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "报告期起始日 YYYYMMDD；两端留空取全部历史",
            ),
            Param("end_date", "str | None", False, "None", "报告期结束日 YYYYMMDD；范围包含两端"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_income_statement_em\n"
            "from em.domain.queries import StockIncomeStatementQuery\n\n"
            "page = stock_income_statement_em(\n"
            '    StockIncomeStatementQuery(code="600519", dataset="quarterly", start_date="20250101")\n'
            ")\n"
            "for record in page.items[:2]:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_income_statement_em",
    ),
    Interface(
        name="stock_cash_flow_statement_em",
        category="financial_statements",
        desc="单只 A 股 F10 完整现金流量表；report / yearly 使用 GCASHFLOW 等数据中心报表，quarterly 使用旧版 xjllbAjaxNew 单季接口",
        documented=True,
        inputs=(
            Param("code", "str", False, '"600519"', "6 位 A 股代码"),
            Param("market", "str", False, '"sh"', "市场：sh / sz / bj；必须与代码前缀匹配"),
            Param(
                "dataset",
                "str",
                False,
                '"report"',
                "report 全部报告期 / yearly 仅年报 / quarterly 单季度",
            ),
            Param(
                "company_type",
                "str",
                False,
                '"auto"',
                "auto 按 ORG_TYPE 自动判断；也可指定 general / bank / securities / insurance",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "报告期起始日 YYYYMMDD；两端留空取全部历史",
            ),
            Param("end_date", "str | None", False, "None", "报告期结束日 YYYYMMDD；范围包含两端"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_cash_flow_statement_em\n"
            "from em.domain.queries import StockCashFlowStatementQuery\n\n"
            "page = stock_cash_flow_statement_em(\n"
            '    StockCashFlowStatementQuery(code="600519", dataset="quarterly", start_date="20250101")\n'
            ")\n"
            "for record in page.items[:2]:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_cash_flow_statement_em",
    ),
    Interface(
        name="stock_share_structure_em",
        category="financial_statements",
        desc="单只 A 股股本结构；RPT_F10_EH_EQUITY，保留变更日期、总股本、流通受限与已流通股份及变动原因",
        documented=True,
        inputs=(
            Param("code", "str", False, '"603392"', "6 位 A 股代码"),
            Param("market", "str", False, '"sh"', "市场：sh / sz / bj；必须与代码前缀匹配"),
        ),
        outputs=(
            Field("change_date", "str", "—", "变更日期", "END_DATE"),
            Field("total_shares", "float", "股", "总股本", "TOTAL_SHARES"),
            Field("limited_shares", "float", "股", "流通受限股份", "LIMITED_SHARES"),
            Field("limited_other_domestic", "float", "股", "其他内资持股(受限)", "LIMITED_OTHARS"),
            Field(
                "limited_domestic_legal",
                "float",
                "股",
                "境内法人持股(受限)",
                "LIMITED_DOMESTIC_NOSTATE",
            ),
            Field(
                "limited_domestic_natural",
                "float",
                "股",
                "境内自然人持股(受限)",
                "LIMITED_DOMESTIC_NATURAL",
            ),
            Field("free_shares", "float", "股", "已流通股份", "FREE_SHARES"),
            Field("listed_a_shares", "float", "股", "已上市流通A股", "LISTED_A_SHARES"),
            Field("change_reason", "str", "—", "变动原因", "CHANGE_REASON"),
        ),
        example=(
            "from em import stock_share_structure_em\n"
            "from em.domain.queries import StockShareStructureQuery\n\n"
            'page = stock_share_structure_em(StockShareStructureQuery(code="603392"))\n'
            "for record in page.items[:2]:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_share_structure_em",
    ),
    Interface(
        name="stock_business_composition_em",
        category="financial_statements",
        desc="单只 A 股主营构成；按产品分类、产品、地区等口径返回收入、成本、利润、比例与毛利率",
        documented=True,
        inputs=(
            Param("code", "str", False, '"600519"', "6 位 A 股代码"),
            Param("market", "str", False, '"sh"', "市场：sh / sz / bj；必须与代码前缀匹配"),
        ),
        outputs=(
            Field("code", "str", "—", "证券代码（含市场）", "SECUCODE"),
            Field("report_date", "str", "—", "报告日期", "REPORT_DATE"),
            Field("composition_type", "str", "—", "主营构成类型", "MAINOP_TYPE"),
            Field("item_name", "str", "—", "主营构成名称", "ITEM_NAME"),
            Field("main_business_income", "float", "元", "主营收入", "MAIN_BUSINESS_INCOME"),
            Field("income_ratio", "float", "小数", "收入比例", "MBI_RATIO"),
            Field("main_business_cost", "float", "元", "主营成本", "MAIN_BUSINESS_COST"),
            Field("cost_ratio", "float", "小数", "成本比例", "MBC_RATIO"),
            Field("main_business_profit", "float", "元", "主营利润", "MAIN_BUSINESS_RPOFIT"),
            Field("profit_ratio", "float", "小数", "利润比例", "MBR_RATIO"),
            Field("gross_profit_ratio", "float", "小数", "毛利率", "GROSS_RPOFIT_RATIO"),
            Field("rank", "int", "—", "排名", "RANK"),
        ),
        example=(
            "from em import stock_business_composition_em\n"
            "from em.domain.queries import StockBusinessCompositionQuery\n\n"
            'page = stock_business_composition_em(StockBusinessCompositionQuery(code="600519"))\n'
            "for record in page.items[:2]:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_business_composition_em",
    ),
    Interface(
        name="stock_profit_forecast_em",
        category="research",
        desc="东方财富分析师盈利预测汇总；自动翻页返回全量当前年度 EPS 与评级统计",
        documented=True,
        inputs=(
            Param("industry", "str | None", False, "None", "行业板块名称；留空查询全市场"),
            Param("page", "int | None", False, "None", "留空自动翻完；指定正整数时只取对应上游页"),
            Param("size", "int", False, "500", "每页条数，必须为正整数；全量模式按此页长翻页"),
        ),
        outputs=tuple(Field(*f) for f in _STOCK_PROFIT_FORECAST_FIELDS),
        container_fields=tuple(Field(*f) for f in _RECORD_PAGE_CONTAINER_FIELDS),
        example=(
            "from em import stock_profit_forecast_em\n"
            "from em.domain.queries import StockProfitForecastQuery\n\n"
            "page = stock_profit_forecast_em(StockProfitForecastQuery(page=1, size=2))\n"
            "for record in page.items:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_profit_forecast_em",
    ),
    Interface(
        name="stock_research_report_em",
        category="research",
        desc="指定 A 股的个股研报与滚动盈利预测；从 2000 年起自动翻页取全量",
        documented=True,
        inputs=(
            Param("code", "str", False, '"000001"', "6 位 A 股代码"),
            Param("page", "int | None", False, "None", "留空自动翻完；指定正整数时只取对应上游页"),
            Param("size", "int", False, "100", "上游页长，必须为正整数；实际最大页长为100"),
        ),
        outputs=tuple(Field(*f) for f in _STOCK_RESEARCH_REPORT_FIELDS),
        container_fields=tuple(Field(*f) for f in _RECORD_PAGE_CONTAINER_FIELDS),
        example=(
            "from em import stock_research_report_em\n"
            "from em.domain.queries import StockResearchReportQuery\n\n"
            'page = stock_research_report_em(StockResearchReportQuery(code="000001", page=1, size=2))\n'
            "for record in page.items:\n"
            "    print(record.as_dict())"
        ),
        dataframe_variant="df_stock_research_report_em",
    ),
    Interface(
        name="stock_dividend_em",
        category="corporate_action",
        desc="A 股分红送配市场预案与指定股票历史分红详情；由 dataset 选择口径",
        documented=True,
        inputs=(
            Param("dataset", "str", False, '"report"', "report / detail"),
            Param(
                "report_date",
                "str | None",
                False,
                "None",
                "report 的报告期 YYYYMMDD，仅支持 0630 / 1231；留空取最近半年报或年报期",
            ),
            Param("code", "str | None", False, "None", "6 位 A 股代码，detail 必填"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_dividend_em\n"
            "from em.domain.queries import StockDividendQuery\n\n"
            'page = stock_dividend_em(StockDividendQuery(dataset="report", report_date="20251231"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_dividend_em",
    ),
    Interface(
        name="stock_restricted_release_em",
        category="corporate_action",
        desc="限售股解禁市场日历、解禁明细、个股解禁批次和股东详情；由 dataset 选择报表",
        documented=True,
        inputs=(
            Param("dataset", "str", False, '"summary"', "summary / detail / queue / stockholders"),
            Param(
                "market",
                "str",
                False,
                '"全部股票"',
                "summary 市场范围：全部股票 / 沪市A股 / 科创板 / 深市A股 / 创业板 / 京市A股",
            ),
            Param(
                "start_date",
                "str | None",
                False,
                "None",
                "summary / detail 起始日 YYYYMMDD；起止均留空取不晚于今天的最近解禁日",
            ),
            Param("end_date", "str | None", False, "None", "summary / detail 结束日 YYYYMMDD"),
            Param("code", "str | None", False, "None", "6 位 A 股代码，queue / stockholders 必填"),
            Param("free_date", "str | None", False, "None", "解禁日期 YYYYMMDD，stockholders 必填"),
        ),
        outputs=tuple(Field(*f) for f in _DATA_RECORD_PAGE_FIELDS),
        example=(
            "from em import stock_restricted_release_em\n"
            "from em.domain.queries import StockRestrictedReleaseQuery\n\n"
            'page = stock_restricted_release_em(StockRestrictedReleaseQuery(dataset="queue", code="600000"))\n'
            "print(page.fields, page.total)\n"
            "print(page.items[0].as_dict())"
        ),
        dataframe_variant="df_stock_restricted_release_em",
    ),
    Interface(
        name="stock_notices_em",
        category="notice",
        desc="沪深京 A 股及科创板公告索引，可按公告类型、代码和日期范围过滤并返回详情链接；日期留空取最近一个有公告的完整自然日（跳过今天）",
        documented=True,
        inputs=(
            Param("code", "str | None", False, "None", "6 位 A 股代码；留空查询市场公告"),
            Param(
                "ann_type",
                "str",
                False,
                '"A"',
                "公告板块：A 全部 A 股 / KCB 科创板；科创板 total_hits 上游截断为 50000",
            ),
            Param(
                "notice_type",
                "str",
                False,
                '"全部"',
                "全部 / 财务报告 / 融资公告 / 风险提示 / 信息变更 / 重大事项 / 资产重组 / 持股变动",
            ),
            *_NOTICE_DATE_RANGE_PARAMS,
        ),
        outputs=tuple(Field(*f) for f in _NOTICE_PAGE_FIELDS),
        example=(
            "from em import stock_notices_em\n"
            "from em.domain.queries import StockNoticeQuery\n\n"
            'page = stock_notices_em(StockNoticeQuery(code="600519", start_date="20260101"))\n'
            "for notice in page.items[:3]:\n    print(notice.notice_date, notice.title, notice.url)\n"
            "\n"
            'kcb = stock_notices_em(StockNoticeQuery(ann_type="KCB", start_date="20261201"))\n'
            "for notice in kcb.items[:2]:\n    print(notice.notice_date, notice.title, notice.url)"
        ),
        dataframe_variant="df_stock_notices_em",
    ),
    Interface(
        name="stock_fund_flow_individual_rank_em",
        category="fund_flow",
        desc="个股资金流排行；含沪深 A/B 股，支持今日、3日、5日、10日",
        documented=True,
        inputs=(
            Param("indicator", "str", False, '"今日"', "今日 / 3日 / 5日 / 10日"),
            Param("page", "int | None", False, "None", "留空自动翻完；指定正整数时只取一页"),
            Param("size", "int", False, "100", "每页条数，应用上限 100"),
        ),
        outputs=tuple(Field(*f) for f in _FLOW_RANK_BASE_FIELDS),
        container_fields=tuple(Field(*f) for f in _RECORD_PAGE_CONTAINER_FIELDS),
        example=(
            "from em import stock_fund_flow_individual_rank_em\n"
            "from em.domain.queries import StockFundFlowRankQuery\n\n"
            'page = stock_fund_flow_individual_rank_em(StockFundFlowRankQuery(indicator="今日", page=1, size=2))\n'
            "print(page.total)\n"
            "for item in page.items:\n    print(item.as_dict())"
        ),
        dataframe_variant="df_stock_fund_flow_individual_rank_em",
    ),
    Interface(
        name="stock_fund_flow_main_em",
        category="fund_flow",
        desc="主力净流入排名；返回今日、5日、10日主力净占比排名",
        documented=True,
        inputs=(
            Param(
                "symbol",
                "str",
                False,
                '"全部股票"',
                "全部股票 / 沪深A股 / 沪市A股 / 科创板 / 深市A股 / 创业板 / 沪市B股 / 深市B股",
            ),
            Param("page", "int | None", False, "None", "留空自动翻完；指定正整数时只取一页"),
            Param("size", "int", False, "100", "每页条数，应用上限 100"),
        ),
        outputs=tuple(Field(*f) for f in _MAIN_FLOW_RANK_FIELDS),
        container_fields=tuple(Field(*f) for f in _RECORD_PAGE_CONTAINER_FIELDS),
        example=(
            "from em import stock_fund_flow_main_em\n"
            "from em.domain.queries import StockMainFundFlowQuery\n\n"
            "page = stock_fund_flow_main_em(StockMainFundFlowQuery(page=1, size=2))\n"
            "print(page.total)\n"
            "for item in page.items:\n    print(item.as_dict())"
        ),
        dataframe_variant="df_stock_fund_flow_main_em",
    ),
    Interface(
        name="index_fund_flow_em",
        category="fund_flow",
        desc="上证与深证大盘历史资金流日线，返回双指数行情和主力/各单资金流",
        documented=True,
        inputs=(
            Param("period", "str", False, '"daily"', "仅支持 daily 日线"),
            Param("limit", "int", False, "0", "最大交易日数；0 表示上游全部可用历史"),
            Param(
                "indices",
                "tuple[str, str]",
                False,
                '("1.000001", "0.399001")',
                "固定为上证与深证指数 secid，按此顺序返回两市点位与涨跌幅",
            ),
        ),
        outputs=tuple(Field(*f) for f in _MARKET_FUND_FLOW_FIELDS),
        container_fields=tuple(Field(*f) for f in _MARKET_FUND_FLOW_PAGE_FIELDS),
        example=(
            "from em import index_fund_flow_em\n"
            "from em.domain.queries import IndexFundFlowQuery\n\n"
            'page = index_fund_flow_em(IndexFundFlowQuery(period="daily", limit=10, indices=("1.000001", "0.399001")))\n'
            "print(page.total)\n"
            "for item in page.items[-2:]:\n    print(item.as_dict())"
        ),
        dataframe_variant="df_index_fund_flow_em",
    ),
    Interface(
        name="board_fund_flow_rank_em",
        category="fund_flow",
        desc="行业、概念、地域板块资金流排行；支持今日、5日和10日",
        documented=True,
        inputs=(
            Param("indicator", "str", False, '"今日"', "今日 / 5日 / 10日"),
            Param(
                "sector_type", "str", False, '"行业资金流"', "行业资金流 / 概念资金流 / 地域资金流"
            ),
            Param("page", "int | None", False, "None", "留空自动翻完；指定正整数时只取一页"),
            Param("size", "int", False, "100", "每页条数，应用上限 100"),
        ),
        outputs=tuple(
            Field(*f)
            for f in (
                *(
                    (name, typ, "点", "板块指数最新点位（f2）")
                    if name == "price"
                    else (name, typ, unit, desc)
                    for name, typ, unit, desc in _FLOW_RANK_BASE_FIELDS
                ),
                (
                    "leader_name",
                    "str | None",
                    "—",
                    "所选周期主力净流入最大个股（今日 f204 / 5日 f257 / 10日 f260）",
                ),
                (
                    "leader_code",
                    "str | None",
                    "—",
                    "所选周期主力净流入最大个股代码（今日 f205 / 5日 f258 / 10日 f261）",
                ),
            )
        ),
        container_fields=tuple(Field(*f) for f in _RECORD_PAGE_CONTAINER_FIELDS),
        example=(
            "from em import board_fund_flow_rank_em\n"
            "from em.domain.queries import BoardFundFlowRankQuery\n\n"
            "page = board_fund_flow_rank_em(BoardFundFlowRankQuery(page=1, size=2))\n"
            "print(page.total)\n"
            "for item in page.items:\n    print(item.as_dict())"
        ),
        dataframe_variant="df_board_fund_flow_rank_em",
    ),
    Interface(
        name="board_fund_flow_component_em",
        category="fund_flow",
        desc="指定板块的成分股资金流排行；symbol 可传板块代码或精确名称",
        documented=True,
        inputs=(
            Param(
                "symbol",
                "str",
                False,
                '"BK1034"',
                "板块代码（如 BK1034）或精确名称（如 其他电源设备Ⅱ）",
            ),
            Param("indicator", "str", False, '"今日"', "今日 / 5日 / 10日"),
            Param("page", "int | None", False, "None", "留空自动翻完；指定正整数时只取一页"),
            Param("size", "int", False, "100", "每页条数，应用上限 100"),
        ),
        outputs=tuple(Field(*f) for f in _FLOW_RANK_BASE_FIELDS),
        container_fields=tuple(Field(*f) for f in _RECORD_PAGE_CONTAINER_FIELDS),
        example=(
            "from em import board_fund_flow_component_em\n"
            "from em.domain.queries import BoardFundFlowComponentQuery\n\n"
            'page = board_fund_flow_component_em(BoardFundFlowComponentQuery(symbol="BK1034", page=1, size=2))\n'
            "print(page.total)\n"
            "for item in page.items:\n    print(item.as_dict())"
        ),
        dataframe_variant="df_board_fund_flow_component_em",
    ),
)


@dataclass(frozen=True)
class Paging:
    """接口分页契约：页长与翻页方式，供文档限量渲染与守卫共用。

    ``mode`` 取值：``paginated``（按页取数）、``single_call``（单次返回全部）、
    ``per_dataset``（各 dataset 页长不同）。``sizes`` 记录该接口允许出现的页长，
    供守卫核对溯源与文档中的页长数字。
    """

    mode: str
    default_size: int | None = None
    max_size: int | None = None
    automatic: bool = True
    sizes: tuple[int, ...] = ()


def _paging(mode: str, *sizes: int, default: int | None = None, automatic: bool = True) -> Paging:
    return Paging(
        mode=mode,
        default_size=default,
        max_size=max(sizes) if sizes else None,
        automatic=automatic,
        sizes=tuple(sorted(set(sizes))),
    )


# 接口 -> 分页契约；新增接口必须登记，由 tests/guards/test_paging_metadata.py 校验。
_PAGING: dict[str, Paging] = {
    "balance_sheet_em": _paging("paginated", 500),
    "billboard_branch_active_em": _paging("paginated", 500),
    "billboard_branch_rank_em": _paging("paginated", 500),
    "billboard_branch_stats_em": _paging("paginated", 500),
    "billboard_branch_trades_em": _paging("paginated", 500),
    "billboard_detail_em": _paging("paginated", 500),
    "billboard_institution_em": _paging("paginated", 500),
    "billboard_institution_stats_em": _paging("paginated", 500),
    "billboard_stock_dates_em": _paging("paginated", 500),
    "billboard_stock_em": _paging("paginated", 500),
    "billboard_stock_stats_em": _paging("paginated", 500),
    "block_trade_branch_active_em": _paging("paginated", 500),
    "block_trade_branch_rank_em": _paging("paginated", 500),
    "block_trade_detail_em": _paging("paginated", 500),
    "block_trade_market_daily_em": _paging("paginated", 500),
    "block_trade_stock_daily_em": _paging("paginated", 500),
    "block_trade_stock_stats_em": _paging("paginated", 500),
    "board_changes_em": _paging("single_call"),
    "board_constituent_em": _paging("paginated", 8, 100, default=8, automatic=False),
    "board_constituent_full_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "board_list_full_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "board_fund_flow_component_em": _paging("paginated", 100, default=100),
    "board_fund_flow_em": _paging("single_call"),
    "board_fund_flow_rank_em": _paging("paginated", 100, default=100),
    "board_industry_list_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "board_kline_em": _paging("single_call"),
    "board_spot_em": _paging("single_call"),
    "cash_flow_statement_em": _paging("paginated", 500),
    "earnings_express_em": _paging("paginated", 500),
    "earnings_forecast_em": _paging("paginated", 500),
    "earnings_report_em": _paging("paginated", 500),
    "earnings_schedule_em": _paging("paginated", 500),
    "fund_holdings_em": _paging("paginated", 500),
    "fund_list_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "hk_comparison_em": _paging("paginated", 500),
    "hk_famous_spot_em": _paging("paginated", 100, default=100),
    "hk_financial_indicator_em": _paging("per_dataset", 500),
    "hk_financial_report_em": _paging("paginated", 500),
    "hk_hot_rank_em": _paging("per_dataset", 100),
    "hk_profile_em": _paging("per_dataset", 500),
    "hk_stock_list_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "hk_stock_list_full_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "income_statement_em": _paging("paginated", 500),
    "index_fund_flow_em": _paging("single_call"),
    "index_list_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "institution_research_em": _paging("per_dataset", 50, 500, default=50),
    "pledge_data_em": _paging("paginated", 500),
    "shareholder_behavior_em": _paging("paginated", 500),
    "shareholder_data_em": _paging("per_dataset", 50, 500),
    "shareholder_top10_em": _paging("single_call"),
    "stock_bid_ask_em": _paging("single_call"),
    "stock_changes_em": _paging("single_call"),
    "stock_company_event_em": _paging("paginated", 500),
    "stock_goodwill_em": _paging("paginated", 500),
    "stock_peer_comparison_em": _paging("single_call"),
    "stock_connect_em": _paging("per_dataset", 500, 1000, 2000),
    "stock_account_em": _paging("paginated", 500),
    "stock_a_stop_em": _paging("paginated", 100, default=100),
    "stock_ab_comparison_em": _paging("paginated", 100, default=100),
    "stock_ah_spot_em": _paging("paginated", 100, default=100),
    "stock_b_spot_em": _paging("paginated", 100, default=100),
    "stock_comment_em": _paging("per_dataset", 30, 500),
    "stock_hot_rank_em": _paging("per_dataset", 100),
    "stock_news_em": _paging("per_dataset", 100, 200),
    "stock_analyst_em": _paging("per_dataset", 50, 500),
    "stock_cyq_em": _paging("single_call"),
    "stock_hsgt_fund_min_em": _paging("single_call"),
    "stock_hsgt_sh_hk_spot_em": _paging("paginated", 100, default=100),
    "stock_intraday_em": _paging("single_call"),
    "stock_dividend_em": _paging("paginated", 500),
    "us_famous_spot_em": _paging("single_call"),
    "us_pink_spot_em": _paging("paginated", 100, default=100),
    "us_stock_spot_em": _paging("paginated", 100, default=100),
    "us_financial_indicator_em": _paging("per_dataset", 500),
    "us_financial_report_em": _paging("paginated", 500),
    "stock_financial_indicator_em": _paging("paginated", 50),
    "stock_balance_sheet_em": _paging("paginated", 500),
    "stock_income_statement_em": _paging("paginated", 500),
    "stock_cash_flow_statement_em": _paging("paginated", 500),
    "stock_share_structure_em": _paging("paginated", 500),
    "stock_business_composition_em": _paging("single_call"),
    "stock_fund_flow_em": _paging("single_call"),
    "stock_fund_flow_individual_rank_em": _paging("paginated", 100, default=100),
    "stock_fund_flow_main_em": _paging("paginated", 100, default=100),
    "stock_info_em": _paging("single_call"),
    "stock_issuance_em": _paging("paginated", 500),
    "stock_kline_em": _paging("single_call"),
    "us_stock_kline_em": _paging("single_call"),
    "us_stock_min_em": _paging("single_call"),
    "stock_limit_pool_em": _paging("single_call"),
    "stock_list_all_em": _paging("paginated", 100, default=100),
    "stock_list_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "stock_list_full_em": _paging("paginated", 20, 100, default=20, automatic=False),
    "stock_notices_em": _paging("paginated", 100, default=100),
    "stock_profit_forecast_em": _paging("paginated", 500),
    "stock_repurchase_em": _paging("paginated", 500),
    "stock_research_report_em": _paging("paginated", 100, default=100),
    "stock_restricted_release_em": _paging("paginated", 500),
    "stock_suspension_em": _paging("paginated", 500),
    "stock_trends_em": _paging("single_call"),
    "stock_zh_a_hist_pre_min_em": _paging("single_call"),
    "stock_valuation_em": _paging("paginated", 500),
}


def paging_spec(name: str) -> Paging | None:
    """返回接口的分页契约；未登记时返回 ``None``。"""
    return _PAGING.get(name)


# ------------------------------------------------------------------ 打分检索

_TOKEN_SPLIT_RE = re.compile(r"[\s,，、;；/|]+")
_WHITESPACE_RE = re.compile(r"\s+")

WEIGHT_NAME_EXACT = 100.0
WEIGHT_NAME = 10.0
WEIGHT_DESC = 5.0
WEIGHT_CATEGORY = 3.0
WEIGHT_OUTPUT = 2.0
BONUS_ALL_TOKENS = 1.5
PENALTY_UNDOCUMENTED = 0.5

SEARCH_KEYS = ("接口名", "类目", "描述", "有无文档", "匹配分")


def _tokenize(query: str) -> list[str]:
    return [t for t in _TOKEN_SPLIT_RE.split(query.strip()) if t]


def _normalize(text: str) -> str:
    return _WHITESPACE_RE.sub("", text)


def _bigrams(query: str) -> list[str]:
    compact = re.sub(r"\s+", "", query)
    return [compact[i : i + 2] for i in range(len(compact) - 1)]


def _score(tokens: list[str], itf: Interface) -> float:
    if not tokens:
        return 0.0
    if len(tokens) == 1 and tokens[0] == itf.name:
        return WEIGHT_NAME_EXACT
    columns = "\x00".join(f.name for f in itf.outputs)
    norm_name = _normalize(itf.name)
    norm_desc = _normalize(itf.desc)
    norm_cat = _normalize(itf.category)
    norm_cols = _normalize(columns)
    total = 0.0
    hit = 0
    for token in tokens:
        nt = _normalize(token)
        sub = 0.0
        if nt in norm_name:
            sub += WEIGHT_NAME
        if nt in norm_desc:
            sub += WEIGHT_DESC
        if nt in norm_cat:
            sub += WEIGHT_CATEGORY
        if nt in norm_cols:
            sub += WEIGHT_OUTPUT
        if sub:
            hit += 1
        total += sub
    if total and hit == len(tokens):
        total *= BONUS_ALL_TOKENS
    if not itf.documented:
        total *= PENALTY_UNDOCUMENTED
    return total


def _rank(query: str, records: list[Interface]) -> list[tuple[Interface, float]]:
    tokens = _tokenize(query)
    fallback = _bigrams(query)
    stripped = query.strip()
    scored: list[tuple[Interface, float, bool]] = []
    for itf in records:
        s = _score(tokens, itf)
        if fallback:
            s = max(s, _score(fallback, itf))
        if s > 0:
            is_exact = (len(tokens) == 1 and tokens[0] == itf.name) or itf.name == stripped
            scored.append((itf, s, is_exact))
    scored.sort(key=lambda item: (not item[2], -item[1], item[0].name))
    return [(itf, s) for itf, s, _ in scored]


# ------------------------------------------------------------------ 公共面


def search(
    query: str,
    limit: int = 20,
    category: str | None = None,
    documented_only: bool = False,
) -> list[dict[str, Any]]:
    """按关键词检索 em 接口，返回 ``接口名/类目/描述/有无文档/匹配分`` 列表。"""
    if limit < 0:
        raise ValueError(f"limit 不能为负数，收到 {limit}")
    if not query.strip():
        return []
    records = list(_INTERFACES)
    if category:
        records = [itf for itf in records if itf.category == category]
    if documented_only:
        records = [itf for itf in records if itf.documented]
    ranked = _rank(query, records)
    return [
        {
            "接口名": itf.name,
            "类目": itf.category,
            "描述": itf.desc,
            "有无文档": itf.documented,
            "匹配分": round(score, 2),
        }
        for itf, score in ranked[:limit]
    ]


def interface_info(name: str) -> dict[str, Any]:
    """返回单个接口的完整元数据；未知时抛 ``InterfaceNotFoundError`` 并给最接近候选。"""
    for itf in _INTERFACES:
        if itf.name == name:
            info = asdict(itf)
            container_fields = info.pop("container_fields", ())
            if container_fields:
                info["container_fields"] = container_fields
            if info.pop("compact_container", False):
                info["compact_container"] = True
            datasets = DATASETS.get(itf.name)
            if datasets:
                info["datasets"] = [
                    asdict(dataset) for dataset in datasets if dataset.kind == "dataset"
                ]
                branches = [asdict(dataset) for dataset in datasets if dataset.kind != "dataset"]
                if branches:
                    info["field_branches"] = branches
            return info
    candidates = [itf.name for itf, _ in _rank(name, list(_INTERFACES))[:3]]
    hint = "、".join(candidates) if candidates else "无"
    raise InterfaceNotFoundError(f"未知接口 {name}，最接近的候选: {hint}")


def list_categories() -> list[dict[str, Any]]:
    """列出全部类目及其接口数量。"""
    counter: dict[str, int] = {}
    for itf in _INTERFACES:
        counter[itf.category] = counter.get(itf.category, 0) + 1
    return [{"类目": k, "接口数": v} for k, v in sorted(counter.items())]


# ------------------------------------------------------------------ DataFrame 包装


def _to_df(rows: list[dict[str, Any]], columns: list[str]) -> pd.DataFrame:
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError("pandas 未安装：pip install pandas") from exc
    return pd.DataFrame(rows, columns=columns)  # type: ignore[no-any-return, unused-ignore]


def search_df(
    query: str,
    limit: int = 20,
    category: str | None = None,
    documented_only: bool = False,
) -> pd.DataFrame:
    """``search`` 的 DataFrame 版。"""
    return _to_df(search(query, limit, category, documented_only), list(SEARCH_KEYS))


def list_categories_df() -> pd.DataFrame:
    """``list_categories`` 的 DataFrame 版。"""
    return _to_df(list_categories(), ["类目", "接口数"])


_INPUT_COL_MAP = {
    "name": "名称",
    "type": "类型",
    "required": "必填",
    "default": "默认值",
    "desc": "描述",
}
_OUTPUT_COL_MAP = {"name": "名称", "type": "类型", "unit": "单位", "desc": "描述"}


def interface_info_df(name: str) -> dict[str, pd.DataFrame]:
    """``interface_info`` 的 DataFrame 版：返回 ``{"inputs": 参数表, "outputs": 字段表}``。"""
    info = interface_info(name)
    inputs = [{_INPUT_COL_MAP[k]: v for k, v in row.items()} for row in info["inputs"]]
    outputs = [
        {_OUTPUT_COL_MAP[k]: v for k, v in row.items() if k in _OUTPUT_COL_MAP}
        for row in info["outputs"]
    ]
    return {
        "inputs": _to_df(inputs, list(_INPUT_COL_MAP.values())),
        "outputs": _to_df(outputs, list(_OUTPUT_COL_MAP.values())),
    }
