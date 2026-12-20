"""DataFrame 适配：把领域模型 ``QuotePage`` 转为 pandas DataFrame。

pandas 为可选依赖（``pip install emshare[pandas]``），此处延迟导入，缺失时给清晰错误。
默认列名对齐上游常用中文风格（代码 / 名称 / 最新价 / 涨跌幅 ...），传 ``columns`` 可覆盖。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from em.application import registry
from em.channels.eastmoney.ashare_financial_statements.f10_statement_fields import (
    FIELD_LABELS,
    TABLE_FIELDS,
)
from em.domain.models import (
    BalanceSheet,
    BillboardBranchActive,
    BillboardBranchRank,
    BillboardBranchStats,
    BillboardBranchTrade,
    BillboardEntry,
    BillboardInstitutionStats,
    BillboardInstitutionTrade,
    BillboardSeat,
    BillboardStockDate,
    BillboardStockStats,
    BlockTrade,
    BlockTradeBranchActive,
    BlockTradeBranchRank,
    BlockTradeMarketDaily,
    BlockTradeStockDaily,
    BlockTradeStockStats,
    BoardChangesPage,
    BoardConstituentPage,
    BoardFundFlowSeries,
    BoardListFullPage,
    BoardListPage,
    BoardSpot,
    CashFlowStatement,
    ChipDistributionSeries,
    DataRecordPage,
    EarningsExpress,
    EarningsForecast,
    EarningsReport,
    EarningsSchedule,
    FundFlowSeries,
    FundListPage,
    HkStockListFullPage,
    HkStockListPage,
    HsgtFundMinSeries,
    IncomeStatement,
    IndexListPage,
    IntradaySeries,
    KlineSeries,
    LimitPoolPage,
    QuotePage,
    ReportPage,
    StockBidAsk,
    StockChangesPage,
    StockInfo,
    StockListFullPage,
    StockNotice,
    TrendSeries,
    UsKlineSeries,
    UsMinuteSeries,
)

if TYPE_CHECKING:
    import pandas as pd

# 领域字段 -> 默认中文列名（对齐上游）
COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change_pct": "涨跌幅",
    "change": "涨跌额",
    "main_net_inflow": "主力净流入",
    "turnover": "成交额",
    "turnover_rate": "换手率",
}

# K 线字段 -> 默认中文列名（对齐上游同类接口）
KLINES_COLUMNS_ZH: dict[str, str] = {
    "date": "日期",
    "open": "开盘",
    "close": "收盘",
    "high": "最高",
    "low": "最低",
    "volume": "成交量",
    "amount": "成交额",
    "amplitude": "振幅",
    "change_pct": "涨跌幅",
    "change": "涨跌额",
    "turnover_rate": "换手率",
}

# 分时字段 -> 默认中文列名
TRENDS_COLUMNS_ZH: dict[str, str] = {
    "time": "时间",
    "price": "最新价",
    "avg_price": "均价",
    "high": "最高",
    "low": "最低",
    "volume": "成交量",
    "amount": "成交额",
    "avg_price2": "均价2",
}

# 资金流字段 -> 默认中文列名（对齐上游同类接口）
FUND_FLOW_COLUMNS_ZH: dict[str, str] = {
    "date": "日期",
    "close": "收盘价",
    "change_pct": "涨跌幅",
    "main_net_inflow": "主力净流入-净额",
    "main_net_pct": "主力净流入-净占比",
    "xlarge_net_inflow": "超大单净流入-净额",
    "xlarge_net_pct": "超大单净流入-净占比",
    "large_net_inflow": "大单净流入-净额",
    "large_net_pct": "大单净流入-净占比",
    "medium_net_inflow": "中单净流入-净额",
    "medium_net_pct": "中单净流入-净占比",
    "small_net_inflow": "小单净流入-净额",
    "small_net_pct": "小单净流入-净占比",
}

_FIELD_ORDER = tuple(COLUMNS_ZH.keys())
_KLINE_FIELD_ORDER = tuple(KLINES_COLUMNS_ZH.keys())
_TREND_FIELD_ORDER = tuple(TRENDS_COLUMNS_ZH.keys())
_FUND_FLOW_FIELD_ORDER = tuple(FUND_FLOW_COLUMNS_ZH.keys())


def _column_names(defaults: dict[str, str], overrides: dict[str, str] | None) -> dict[str, str]:
    """将自定义列名合并到完整的默认字段映射中。"""
    return {**defaults, **(overrides or {})}


def to_dataframe(
    page: QuotePage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``QuotePage`` 转为 ``DataFrame``；默认中文列名，传 ``columns`` 覆盖。

    列顺序固定为 ``COLUMNS_ZH`` 的字段顺序，空页也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _FIELD_ORDER])
    ordered_cols = [naming[f] for f in _FIELD_ORDER]
    rows = [{naming[f]: getattr(q, f) for f in _FIELD_ORDER} for q in page.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


def to_kline_dataframe(
    series: KlineSeries,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``KlineSeries`` 转为 ``DataFrame``；默认 上游常用风格中文列名。

    列顺序固定为 ``KLINES_COLUMNS_ZH`` 的字段顺序，空序列也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(KLINES_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _KLINE_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _KLINE_FIELD_ORDER]
    rows = [{naming[f]: getattr(k, f) for f in _KLINE_FIELD_ORDER} for k in series.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


def to_trend_dataframe(
    series: TrendSeries,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``TrendSeries`` 转为 ``DataFrame``；默认中文列名。

    列顺序固定为 ``TRENDS_COLUMNS_ZH`` 的字段顺序，空序列也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(TRENDS_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _TREND_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _TREND_FIELD_ORDER]
    rows = [{naming[f]: getattr(t, f) for f in _TREND_FIELD_ORDER} for t in series.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


def to_fund_flow_dataframe(
    series: FundFlowSeries,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``FundFlowSeries`` 转为 ``DataFrame``；默认 上游常用风格中文列名。

    列顺序固定为 ``FUND_FLOW_COLUMNS_ZH`` 的字段顺序，空序列也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(FUND_FLOW_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _FUND_FLOW_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _FUND_FLOW_FIELD_ORDER]
    rows = [{naming[f]: getattr(x, f) for f in _FUND_FLOW_FIELD_ORDER} for x in series.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


# 板块资金流字段 -> 默认中文列名（对齐上游同类接口，不含收盘价 / 涨跌幅）
BOARD_FUND_FLOW_COLUMNS_ZH: dict[str, str] = {
    "date": "日期",
    "main_net_inflow": "主力净流入-净额",
    "main_net_pct": "主力净流入-净占比",
    "xlarge_net_inflow": "超大单净流入-净额",
    "xlarge_net_pct": "超大单净流入-净占比",
    "large_net_inflow": "大单净流入-净额",
    "large_net_pct": "大单净流入-净占比",
    "medium_net_inflow": "中单净流入-净额",
    "medium_net_pct": "中单净流入-净占比",
    "small_net_inflow": "小单净流入-净额",
    "small_net_pct": "小单净流入-净占比",
}
_BOARD_FUND_FLOW_FIELD_ORDER = tuple(BOARD_FUND_FLOW_COLUMNS_ZH.keys())


def to_board_fund_flow_dataframe(
    series: BoardFundFlowSeries,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``BoardFundFlowSeries`` 转为 ``DataFrame``；默认 上游常用风格中文列名。

    列顺序固定为 ``BOARD_FUND_FLOW_COLUMNS_ZH`` 的字段顺序，空序列也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(BOARD_FUND_FLOW_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _BOARD_FUND_FLOW_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _BOARD_FUND_FLOW_FIELD_ORDER]
    rows = [{naming[f]: getattr(x, f) for f in _BOARD_FUND_FLOW_FIELD_ORDER} for x in series.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


# 板块列表字段 -> 默认中文列名（对齐上游同类接口）
STOCK_LIST_FULL_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change_pct": "涨跌幅",
    "change": "涨跌额",
    "volume": "成交量",
    "turnover": "成交额",
    "amplitude": "振幅",
    "high": "最高",
    "low": "最低",
    "open": "今开",
    "pre_close": "昨收",
    "volume_ratio": "量比",
    "turnover_rate": "换手率",
    "pe_dynamic": "市盈率-动态",
    "pb": "市净率",
    "total_market_cap": "总市值",
    "float_market_cap": "流通市值",
    "speed": "涨速",
    "change_5min": "5分钟涨跌",
    "change_60d": "60日涨跌幅",
    "change_ytd": "年初至今涨跌幅",
}
_STOCK_LIST_FULL_FIELD_ORDER = tuple(STOCK_LIST_FULL_COLUMNS_ZH.keys())


def to_stock_list_full_dataframe(
    page: StockListFullPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``StockListFullPage`` 转为完整中文列 ``DataFrame``；空页保留列头。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(STOCK_LIST_FULL_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _STOCK_LIST_FULL_FIELD_ORDER])
    ordered_cols = [naming[field] for field in _STOCK_LIST_FULL_FIELD_ORDER]
    rows = [
        {naming[field]: getattr(item, field) for field in _STOCK_LIST_FULL_FIELD_ORDER}
        for item in page.items
    ]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


HK_STOCK_LIST_FULL_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change": "涨跌额",
    "change_pct": "涨跌幅",
    "open": "今开",
    "high": "最高",
    "low": "最低",
    "pre_close": "昨收",
    "volume": "成交量",
    "turnover": "成交额",
}
_HK_STOCK_LIST_FULL_FIELD_ORDER = tuple(HK_STOCK_LIST_FULL_COLUMNS_ZH.keys())


def to_hk_stock_list_full_dataframe(
    page: HkStockListFullPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``HkStockListFullPage`` 转为完整中文列 ``DataFrame``；空页保留列头。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(HK_STOCK_LIST_FULL_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _HK_STOCK_LIST_FULL_FIELD_ORDER])
    ordered_cols = [naming[field] for field in _HK_STOCK_LIST_FULL_FIELD_ORDER]
    rows = [
        {naming[field]: getattr(item, field) for field in _HK_STOCK_LIST_FULL_FIELD_ORDER}
        for item in page.items
    ]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


BOARD_LIST_FULL_COLUMNS_ZH: dict[str, str] = {
    "sequence": "排名",
    "name": "板块名称",
    "code": "板块代码",
    "price": "最新价",
    "change": "涨跌额",
    "change_pct": "涨跌幅",
    "total_market_cap": "总市值",
    "turnover_rate": "换手率",
    "up_count": "上涨家数",
    "down_count": "下跌家数",
    "leader_name": "领涨股票",
    "leader_change_pct": "领涨股票-涨跌幅",
    "leader_code": "领涨股票-代码",
}
_BOARD_LIST_FULL_FIELD_ORDER = tuple(BOARD_LIST_FULL_COLUMNS_ZH.keys())


def to_board_list_full_dataframe(
    page: BoardListFullPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``BoardListFullPage`` 转为完整中文列 ``DataFrame``；空页保留列头。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(BOARD_LIST_FULL_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _BOARD_LIST_FULL_FIELD_ORDER])
    ordered_cols = [naming[field] for field in _BOARD_LIST_FULL_FIELD_ORDER]
    rows = [
        {naming[field]: getattr(item, field) for field in _BOARD_LIST_FULL_FIELD_ORDER}
        for item in page.items
    ]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


BOARD_LIST_COLUMNS_ZH: dict[str, str] = {
    "code": "板块代码",
    "name": "板块名称",
    "price": "最新价",
    "change_pct": "涨跌幅",
    "change": "涨跌额",
    "total_market_cap": "总市值",
    "turnover_rate": "换手率",
    "up_count": "上涨家数",
    "down_count": "下跌家数",
    "leader_code": "领涨股票代码",
    "leader_name": "领涨股票",
    "leader_change_pct": "领涨股票-涨跌幅",
    "laggard_code": "领跌股票代码",
    "laggard_name": "领跌股票",
    "laggard_change_pct": "领跌股票-涨跌幅",
}
_BOARD_LIST_FIELD_ORDER = tuple(BOARD_LIST_COLUMNS_ZH.keys())


BOARD_CONSTITUENT_FULL_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change_pct": "涨跌幅",
    "change": "涨跌额",
    "volume": "成交量",
    "turnover": "成交额",
    "amplitude": "振幅",
    "high": "最高",
    "low": "最低",
    "open": "今开",
    "pre_close": "昨收",
    "turnover_rate": "换手率",
    "pe_dynamic": "市盈率-动态",
    "pb": "市净率",
    "main_net_inflow": "主力净流入",
}
_BOARD_CONSTITUENT_FULL_FIELD_ORDER = tuple(BOARD_CONSTITUENT_FULL_COLUMNS_ZH.keys())


def to_board_constituent_full_dataframe(
    page: BoardConstituentPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``BoardConstituentPage`` 转为完整中文列 ``DataFrame``；空页保留列头。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(BOARD_CONSTITUENT_FULL_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _BOARD_CONSTITUENT_FULL_FIELD_ORDER])
    ordered_cols = [naming[field] for field in _BOARD_CONSTITUENT_FULL_FIELD_ORDER]
    rows = [
        {naming[field]: getattr(item, field) for field in _BOARD_CONSTITUENT_FULL_FIELD_ORDER}
        for item in page.items
    ]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


BOARD_SPOT_ITEMS_ZH: dict[str, str] = {
    "code": "板块代码",
    "name": "板块名称",
    "price": "最新",
    "high": "最高",
    "low": "最低",
    "open": "开盘",
    "volume": "成交量",
    "turnover": "成交额",
    "change_pct": "涨跌幅",
    "amplitude": "振幅",
    "turnover_rate": "换手率",
    "change": "涨跌额",
}


def to_board_spot_dataframe(spot: BoardSpot) -> pd.DataFrame:
    """把 ``BoardSpot`` 转为 ``item`` / ``value`` 纵表（对齐上游同类接口）。"""
    return _item_value_frame(
        [(zh, getattr(spot, field)) for field, zh in BOARD_SPOT_ITEMS_ZH.items()]
    )


def to_board_list_dataframe(
    page: BoardListPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``BoardListPage`` 转为 ``DataFrame``；默认 上游常用风格中文列名。

    列顺序固定为 ``BOARD_LIST_COLUMNS_ZH`` 的字段顺序，空页也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(BOARD_LIST_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _BOARD_LIST_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _BOARD_LIST_FIELD_ORDER]
    rows = [{naming[f]: getattr(b, f) for f in _BOARD_LIST_FIELD_ORDER} for b in page.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


# 指数列表字段 -> 默认中文列名（对齐上游同类接口，另加“市场”消歧代码）
INDEX_LIST_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "price": "最新价",
    "change_pct": "涨跌幅",
    "change": "涨跌额",
    "volume": "成交量",
    "turnover": "成交额",
    "amplitude": "振幅",
    "high": "最高",
    "low": "最低",
    "open": "今开",
    "pre_close": "昨收",
    "volume_ratio": "量比",
}

_INDEX_LIST_FIELD_ORDER = tuple(INDEX_LIST_COLUMNS_ZH.keys())


def to_index_list_dataframe(
    page: IndexListPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``IndexListPage`` 转为 ``DataFrame``；默认 上游常用风格中文列名。

    列顺序固定为 ``INDEX_LIST_COLUMNS_ZH`` 的字段顺序，空页也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(INDEX_LIST_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _INDEX_LIST_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _INDEX_LIST_FIELD_ORDER]
    rows = [{naming[f]: getattr(i, f) for f in _INDEX_LIST_FIELD_ORDER} for i in page.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


# 港股列表字段 -> 默认中文列名（对齐上游同类接口 的列与顺序）
HK_STOCK_LIST_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change": "涨跌额",
    "change_pct": "涨跌幅",
    "open": "今开",
    "high": "最高",
    "low": "最低",
    "pre_close": "昨收",
    "volume": "成交量",
    "turnover": "成交额",
}

_HK_STOCK_LIST_FIELD_ORDER = tuple(HK_STOCK_LIST_COLUMNS_ZH.keys())


def to_hk_stock_list_dataframe(
    page: HkStockListPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``HkStockListPage`` 转为 ``DataFrame``；默认 上游常用风格中文列名。

    列顺序固定为 ``HK_STOCK_LIST_COLUMNS_ZH`` 的字段顺序，空页也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(HK_STOCK_LIST_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _HK_STOCK_LIST_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _HK_STOCK_LIST_FIELD_ORDER]
    rows = [{naming[f]: getattr(q, f) for f in _HK_STOCK_LIST_FIELD_ORDER} for q in page.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


# 场内基金字段 -> 默认中文列名（对齐上游同类接口，另加“市场”）
FUND_LIST_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "price": "最新价",
    "iopv": "IOPV实时估值",
    "discount_rate": "基金折价率",
    "change": "涨跌额",
    "change_pct": "涨跌幅",
    "volume": "成交量",
    "turnover": "成交额",
    "open": "开盘价",
    "high": "最高价",
    "low": "最低价",
    "pre_close": "昨收",
    "turnover_rate": "换手率",
    "float_market_cap": "流通市值",
    "total_market_cap": "总市值",
}

_FUND_LIST_FIELD_ORDER = tuple(FUND_LIST_COLUMNS_ZH.keys())


def to_fund_list_dataframe(
    page: FundListPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``FundListPage`` 转为 ``DataFrame``；默认 上游常用风格中文列名。

    列顺序固定为 ``FUND_LIST_COLUMNS_ZH`` 的字段顺序，空页也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(FUND_LIST_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in _FUND_LIST_FIELD_ORDER])
    ordered_cols = [naming[f] for f in _FUND_LIST_FIELD_ORDER]
    rows = [{naming[f]: getattr(q, f) for f in _FUND_LIST_FIELD_ORDER} for q in page.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


# 涨跌停股池字段 -> 默认中文列名（对齐上游同类接口*_em）
LIMIT_POOL_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "change_pct": "涨跌幅",
    "price": "最新价",
    "limit_up_price": "涨停价",
    "turnover": "成交额",
    "float_market_cap": "流通市值",
    "total_market_cap": "总市值",
    "pe": "动态市盈率",
    "turnover_rate": "换手率",
    "seal_fund": "封板资金",
    "first_seal_time": "首次封板时间",
    "last_seal_time": "最后封板时间",
    "board_turnover": "板上成交额",
    "broken_count": "炸板次数",
    "limit_up_streak": "连板数",
    "prev_seal_time": "昨日封板时间",
    "prev_limit_up_streak": "昨日连板数",
    "limit_down_streak": "连续跌停",
    "open_count": "开板次数",
    "speed": "涨速",
    "amplitude": "振幅",
    "volume_ratio": "量比",
    "new_high": "是否新高",
    "open_days": "开板几日",
    "open_date": "开板日期",
    "listing_date": "上市日期",
    "stat_days": "涨停统计-天数",
    "stat_limit_ups": "涨停统计-板数",
    "reason": "入选理由",
    "industry": "所属行业",
}

# 各股池输出哪些列、什么顺序（对齐上游各接口，另在名称后加“市场”）
LIMIT_POOL_FIELDS_BY_TYPE: dict[str, tuple[str, ...]] = {
    "limit_up": (
        "code", "name", "market", "change_pct", "price", "turnover", "float_market_cap",
        "total_market_cap", "turnover_rate", "seal_fund", "first_seal_time", "last_seal_time",
        "broken_count", "stat_days", "stat_limit_ups", "limit_up_streak", "industry",
    ),
    "prev_limit_up": (
        "code", "name", "market", "change_pct", "price", "limit_up_price", "turnover",
        "float_market_cap", "total_market_cap", "turnover_rate", "speed", "amplitude",
        "prev_seal_time", "prev_limit_up_streak", "stat_days", "stat_limit_ups", "industry",
    ),
    "strong": (
        "code", "name", "market", "change_pct", "price", "limit_up_price", "turnover",
        "float_market_cap", "total_market_cap", "turnover_rate", "speed", "new_high",
        "volume_ratio", "stat_days", "stat_limit_ups", "reason", "industry",
    ),
    "sub_new": (
        "code", "name", "market", "change_pct", "price", "limit_up_price", "turnover",
        "float_market_cap", "total_market_cap", "turnover_rate", "open_days", "open_date",
        "listing_date", "new_high", "stat_days", "stat_limit_ups", "industry",
    ),
    "broken": (
        "code", "name", "market", "change_pct", "price", "limit_up_price", "turnover",
        "float_market_cap", "total_market_cap", "turnover_rate", "speed", "first_seal_time",
        "broken_count", "stat_days", "stat_limit_ups", "amplitude", "industry",
    ),
    "limit_down": (
        "code", "name", "market", "change_pct", "price", "turnover", "float_market_cap",
        "total_market_cap", "pe", "turnover_rate", "seal_fund", "last_seal_time",
        "board_turnover", "limit_down_streak", "open_count", "industry",
    ),
}  # fmt: skip

# 同一字段在个别股池里叫法不同（对齐上游）
_LIMIT_POOL_LABEL_OVERRIDES: dict[str, dict[str, str]] = {
    "limit_down": {"seal_fund": "封单资金"},
}


def to_limit_pool_dataframe(
    page: LimitPoolPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``LimitPoolPage`` 转为 ``DataFrame``；只输出该股池适用的列，默认 上游常用风格中文列名。

    列顺序固定为 ``LIMIT_POOL_FIELDS_BY_TYPE[page.pool_type]``，空池也保留列头。
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    fields = LIMIT_POOL_FIELDS_BY_TYPE.get(page.pool_type, LIMIT_POOL_FIELDS_BY_TYPE["limit_up"])
    naming = _column_names(
        {
            **LIMIT_POOL_COLUMNS_ZH,
            **_LIMIT_POOL_LABEL_OVERRIDES.get(page.pool_type, {}),
        },
        columns,
    )
    _check_unique_columns([naming[field] for field in fields])
    ordered_cols = [naming[f] for f in fields]
    rows = [{naming[f]: getattr(s, f) for f in fields} for s in page.items]
    return pd.DataFrame(rows, columns=ordered_cols)  # type: ignore[no-any-return, unused-ignore]


def _item_value_frame(rows: list[tuple[str, object]]) -> pd.DataFrame:
    """两列 ``item`` / ``value`` 的纵表（对齐上游同类接口）。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc
    return pd.DataFrame(rows, columns=["item", "value"])  # type: ignore[no-any-return, unused-ignore]


# 个股信息字段 -> item 名（对齐上游同类接口，另加“市场”）
STOCK_INFO_ITEMS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "price": "最新",
    "total_shares": "总股本",
    "float_shares": "流通股",
    "total_market_cap": "总市值",
    "float_market_cap": "流通市值",
    "industry": "行业",
    "listing_date": "上市时间",
}


def to_stock_info_dataframe(info: StockInfo) -> pd.DataFrame:
    """把 ``StockInfo`` 转为 ``item`` / ``value`` 纵表。"""
    return _item_value_frame([(zh, getattr(info, f)) for f, zh in STOCK_INFO_ITEMS_ZH.items()])


# 五档之外的行情项 -> item 名（对齐上游同类接口；上游默认字段集没有涨幅 / 涨跌 / 换手 / 内盘）
_BID_ASK_QUOTE_ITEMS_ZH: dict[str, str] = {
    "price": "最新",
    "avg_price": "均价",
    "volume": "总手",
    "turnover": "金额",
    "volume_ratio": "量比",
    "high": "最高",
    "low": "最低",
    "open": "今开",
    "pre_close": "昨收",
    "limit_up": "涨停",
    "limit_down": "跌停",
    "outer_volume": "外盘",
}


def to_stock_bid_ask_dataframe(book: StockBidAsk) -> pd.DataFrame:
    """把 ``StockBidAsk`` 转为 ``item`` / ``value`` 纵表：卖五 → 卖一、买一 → 买五，再接行情项。

    挂单量单位为手（上游 乘 100 换成股，本表不换）。
    """
    rows: list[tuple[str, object]] = []
    for i in range(len(book.asks), 0, -1):
        level = book.asks[i - 1]
        rows += [(f"卖{i}", level.price), (f"卖{i}量", level.volume)]
    for i, level in enumerate(book.bids, start=1):
        rows += [(f"买{i}", level.price), (f"买{i}量", level.volume)]
    rows += [(zh, getattr(book, f)) for f, zh in _BID_ASK_QUOTE_ITEMS_ZH.items()]
    return _item_value_frame(rows)


# 异动类型 -> 中文名（东财页面 / 上游的叫法）
CHANGE_TYPE_LABELS_ZH: dict[str, str] = {
    "rocket_launch": "火箭发射",
    "quick_rebound": "快速反弹",
    "big_buy": "大笔买入",
    "limit_up_sealed": "封涨停板",
    "limit_down_opened": "打开跌停板",
    "big_bid": "有大买盘",
    "auction_up": "竞价上涨",
    "open_above_ma5": "高开5日线",
    "gap_up": "向上缺口",
    "new_high_60d": "60日新高",
    "big_rise_60d": "60日大幅上涨",
    "accelerated_drop": "加速下跌",
    "high_dive": "高台跳水",
    "big_sell": "大笔卖出",
    "limit_down_sealed": "封跌停板",
    "limit_up_opened": "打开涨停板",
    "big_ask": "有大卖盘",
    "auction_down": "竞价下跌",
    "open_below_ma5": "低开5日线",
    "gap_down": "向下缺口",
    "new_low_60d": "60日新低",
    "big_drop_60d": "60日大幅下跌",
}


def _change_label(change_type: str | None) -> str | None:
    return CHANGE_TYPE_LABELS_ZH.get(change_type) if change_type else None


# 盘口异动字段 -> 默认中文列名（上游 只有 时间/代码/名称/板块/相关信息，其“板块”列实为异动类型）
STOCK_CHANGES_COLUMNS_ZH: dict[str, str] = {
    "time": "时间",
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "change_type": "异动类型",
    "price": "价格",
    "change_pct": "涨跌幅",
    "volume": "数量",
    "amount": "金额",
    "info": "相关信息",
}
# 数量 / 金额只有这四类有（成交量 / 成交额或挂单量 / 挂单金额），其余类型不输出这两列
STOCK_CHANGES_TRADE_TYPES = frozenset({"big_buy", "big_sell", "big_bid", "big_ask"})


def stock_changes_fields(change_type: str) -> tuple[str, ...]:
    """某类盘口异动在 DataFrame 中输出的字段与顺序。"""
    trade = ("volume", "amount") if change_type in STOCK_CHANGES_TRADE_TYPES else ()
    return (
        "time",
        "code",
        "name",
        "market",
        "change_type",
        "price",
        "change_pct",
        *trade,
        "info",
    )


def to_stock_changes_dataframe(
    page: StockChangesPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``StockChangesPage`` 转为 ``DataFrame``；异动类型显示中文名，空页也保留列头。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    fields = stock_changes_fields(page.change_type)
    naming = _column_names(STOCK_CHANGES_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in fields])
    rows = [
        {
            naming[f]: _change_label(c.change_type) if f == "change_type" else getattr(c, f)
            for f in fields
        }
        for c in page.items
    ]
    return pd.DataFrame(rows, columns=[naming[f] for f in fields])  # type: ignore[no-any-return, unused-ignore]


# 板块异动字段 -> 默认中文列名（对齐上游同类接口；另加板块代码与最频繁个股的市场，
# 上游的“买卖方向”实为把市场前缀 m 误当方向，这里换成该股的异动类型）
BOARD_CHANGES_COLUMNS_ZH: dict[str, str] = {
    "code": "板块代码",
    "name": "板块名称",
    "change_pct": "涨跌幅",
    "main_net_inflow": "主力净流入",
    "change_count": "板块异动总次数",
    "top_stock_code": "板块异动最频繁个股及所属类型-股票代码",
    "top_stock_name": "板块异动最频繁个股及所属类型-股票名称",
    "top_stock_market": "板块异动最频繁个股及所属类型-市场",
    "top_stock_change_type": "板块异动最频繁个股及所属类型-异动类型",
    "type_counts": "板块具体异动类型列表及出现次数",
}


def to_board_changes_dataframe(
    page: BoardChangesPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把 ``BoardChangesPage`` 转为 ``DataFrame``；各类异动次数放成 ``{中文类型: 次数}`` 字典。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc

    naming = _column_names(BOARD_CHANGES_COLUMNS_ZH, columns)
    _check_unique_columns([naming[field] for field in BOARD_CHANGES_COLUMNS_ZH])
    rows: list[dict[str, object]] = []
    for b in page.items:
        row = {naming[f]: getattr(b, f) for f in BOARD_CHANGES_COLUMNS_ZH}
        row[naming["top_stock_change_type"]] = _change_label(b.top_stock_change_type)
        row[naming["type_counts"]] = {
            CHANGE_TYPE_LABELS_ZH.get(t.change_type, t.change_type): t.count for t in b.type_counts
        }
        rows.append(row)
    return pd.DataFrame(  # type: ignore[no-any-return, unused-ignore]
        rows, columns=[naming[f] for f in BOARD_CHANGES_COLUMNS_ZH]
    )


def _check_unique_columns(columns: list[str]) -> None:
    if len(columns) != len(set(columns)):
        duplicates = sorted({name for name in columns if columns.count(name) > 1})
        raise ValueError(f"自定义列名冲突：{', '.join(duplicates)}")


def _records_frame(
    items: tuple[object, ...], naming: dict[str, str], fields: tuple[str, ...]
) -> pd.DataFrame:
    """把一组领域对象按 ``fields`` 顺序转成 DataFrame；空结果也保留列头。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc
    _check_unique_columns([naming[f] for f in fields])
    rows = [{naming[f]: getattr(item, f) for f in fields} for item in items]
    return pd.DataFrame(rows, columns=[naming[f] for f in fields])  # type: ignore[no-any-return, unused-ignore]


# 龙虎榜详情字段 -> 默认中文列名（对齐上游同类接口，另在名称后加“市场”）
BILLBOARD_DETAIL_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "trade_date": "上榜日",
    "interpretation": "解读",
    "close": "收盘价",
    "change_pct": "涨跌幅",
    "net_buy": "龙虎榜净买额",
    "buy": "龙虎榜买入额",
    "sell": "龙虎榜卖出额",
    "billboard_turnover": "龙虎榜成交额",
    "turnover": "市场总成交额",
    "net_buy_ratio": "净买额占总成交比",
    "billboard_turnover_ratio": "成交额占总成交比",
    "turnover_rate": "换手率",
    "float_market_cap": "流通市值",
    "reason": "上榜原因",
    "change_after_1d": "上榜后1日",
    "change_after_2d": "上榜后2日",
    "change_after_5d": "上榜后5日",
    "change_after_10d": "上榜后10日",
}


def to_billboard_detail_dataframe(
    page: ReportPage[BillboardEntry], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把龙虎榜详情转为 ``DataFrame``，列顺序与上游一致（另加“市场”）。"""
    naming = _column_names(BILLBOARD_DETAIL_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_DETAIL_COLUMNS_ZH))


# 个股上榜统计字段 -> 默认中文列名（对齐上游同类接口，另在名称后加“市场”）
BILLBOARD_STOCK_STATS_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "latest_date": "最近上榜日",
    "close": "收盘价",
    "change_pct": "涨跌幅",
    "billboard_times": "上榜次数",
    "net_buy": "龙虎榜净买额",
    "buy": "龙虎榜买入额",
    "sell": "龙虎榜卖出额",
    "billboard_turnover": "龙虎榜总成交额",
    "institution_buy_times": "买方机构次数",
    "institution_sell_times": "卖方机构次数",
    "institution_net_buy": "机构买入净额",
    "institution_buy": "机构买入总额",
    "institution_sell": "机构卖出总额",
    "change_1mo": "近1个月涨跌幅",
    "change_3mo": "近3个月涨跌幅",
    "change_6mo": "近6个月涨跌幅",
    "change_1y": "近1年涨跌幅",
}


def to_billboard_stock_stats_dataframe(
    page: ReportPage[BillboardStockStats], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把个股上榜统计转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_STOCK_STATS_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_STOCK_STATS_COLUMNS_ZH))


# 机构买卖每日统计字段 -> 默认中文列名（对齐上游同类接口，另在名称后加“市场”，末尾加上榜后 1 / 2 / 3 / 5 / 10 日涨跌幅）
BILLBOARD_INSTITUTION_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "close": "收盘价",
    "change_pct": "涨跌幅",
    "buy_institutions": "买方机构数",
    "sell_institutions": "卖方机构数",
    "institution_buy": "机构买入总额",
    "institution_sell": "机构卖出总额",
    "institution_net_buy": "机构买入净额",
    "turnover": "市场总成交额",
    "net_buy_ratio": "机构净买额占总成交额比",
    "turnover_rate": "换手率",
    "float_market_cap": "流通市值",
    "reason": "上榜原因",
    "trade_date": "上榜日期",
    "change_after_1d": "上榜后1日",
    "change_after_2d": "上榜后2日",
    "change_after_3d": "上榜后3日",
    "change_after_5d": "上榜后5日",
    "change_after_10d": "上榜后10日",
}


def to_billboard_institution_dataframe(
    page: ReportPage[BillboardInstitutionTrade], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把机构买卖每日统计转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_INSTITUTION_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_INSTITUTION_COLUMNS_ZH))


# 机构席位追踪字段 -> 默认中文列名（对齐上游同类接口，另在名称后加“市场”）
BILLBOARD_INSTITUTION_STATS_COLUMNS_ZH: dict[str, str] = {
    "code": "代码",
    "name": "名称",
    "market": "市场",
    "close": "收盘价",
    "change_pct": "涨跌幅",
    "billboard_turnover": "龙虎榜成交金额",
    "billboard_times": "上榜次数",
    "institution_buy": "机构买入额",
    "institution_buy_times": "机构买入次数",
    "institution_sell": "机构卖出额",
    "institution_sell_times": "机构卖出次数",
    "institution_net_buy": "机构净买额",
    "change_1mo": "近1个月涨跌幅",
    "change_3mo": "近3个月涨跌幅",
    "change_6mo": "近6个月涨跌幅",
    "change_1y": "近1年涨跌幅",
}


def to_billboard_institution_stats_dataframe(
    page: ReportPage[BillboardInstitutionStats], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把机构席位追踪转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_INSTITUTION_STATS_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_INSTITUTION_STATS_COLUMNS_ZH))


# 每日活跃营业部字段 -> 默认中文列名（对齐上游同类接口，末尾加“买入股票代码”）。
# “买入股票”是上游 与东财页面的列名，实际含只卖出的股票，模型字段因此叫 stocks / stock_codes
BILLBOARD_BRANCH_ACTIVE_COLUMNS_ZH: dict[str, str] = {
    "branch_name": "营业部名称",
    "trade_date": "上榜日",
    "buy_stock_count": "买入个股数",
    "sell_stock_count": "卖出个股数",
    "buy": "买入总金额",
    "sell": "卖出总金额",
    "net_buy": "总买卖净额",
    "stocks": "买入股票",
    "branch_code": "营业部代码",
    "stock_codes": "买入股票代码",
}


def to_billboard_branch_active_dataframe(
    page: ReportPage[BillboardBranchActive], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把每日活跃营业部转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_BRANCH_ACTIVE_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_BRANCH_ACTIVE_COLUMNS_ZH))


# 营业部排行字段 -> 默认中文列名（对齐上游同类接口，末尾加“营业部代码”）
BILLBOARD_BRANCH_RANK_COLUMNS_ZH: dict[str, str] = {
    "branch_name": "营业部名称",
    "buy_times_1d": "上榜后1天-买入次数",
    "avg_change_1d": "上榜后1天-平均涨幅",
    "rise_prob_1d": "上榜后1天-上涨概率",
    "buy_times_2d": "上榜后2天-买入次数",
    "avg_change_2d": "上榜后2天-平均涨幅",
    "rise_prob_2d": "上榜后2天-上涨概率",
    "buy_times_3d": "上榜后3天-买入次数",
    "avg_change_3d": "上榜后3天-平均涨幅",
    "rise_prob_3d": "上榜后3天-上涨概率",
    "buy_times_5d": "上榜后5天-买入次数",
    "avg_change_5d": "上榜后5天-平均涨幅",
    "rise_prob_5d": "上榜后5天-上涨概率",
    "buy_times_10d": "上榜后10天-买入次数",
    "avg_change_10d": "上榜后10天-平均涨幅",
    "rise_prob_10d": "上榜后10天-上涨概率",
    "branch_code": "营业部代码",
}


def to_billboard_branch_rank_dataframe(
    page: ReportPage[BillboardBranchRank], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把营业部排行转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_BRANCH_RANK_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_BRANCH_RANK_COLUMNS_ZH))


# 营业部统计字段 -> 默认中文列名（对齐上游同类接口，末尾加“营业部代码”）
BILLBOARD_BRANCH_STATS_COLUMNS_ZH: dict[str, str] = {
    "branch_name": "营业部名称",
    "billboard_turnover": "龙虎榜成交金额",
    "billboard_times": "上榜次数",
    "buy": "买入额",
    "buy_times": "买入次数",
    "sell": "卖出额",
    "sell_times": "卖出次数",
    "branch_code": "营业部代码",
}


def to_billboard_branch_stats_dataframe(
    page: ReportPage[BillboardBranchStats], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把营业部统计转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_BRANCH_STATS_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_BRANCH_STATS_COLUMNS_ZH))


# 营业部详情字段 -> 默认中文列名（对齐上游同类接口，另在股票名称后加“市场”）
BILLBOARD_BRANCH_TRADES_COLUMNS_ZH: dict[str, str] = {
    "branch_code": "营业部代码",
    "branch_name": "营业部名称",
    "branch_short_name": "营业部简称",
    "trade_date": "交易日期",
    "code": "股票代码",
    "name": "股票名称",
    "market": "市场",
    "change_pct": "涨跌幅",
    "buy": "买入金额",
    "sell": "卖出金额",
    "net_buy": "净额",
    "reason": "上榜原因",
    "change_after_1d": "1日后涨跌幅",
    "change_after_2d": "2日后涨跌幅",
    "change_after_3d": "3日后涨跌幅",
    "change_after_5d": "5日后涨跌幅",
    "change_after_10d": "10日后涨跌幅",
    "change_after_20d": "20日后涨跌幅",
    "change_after_30d": "30日后涨跌幅",
}


def to_billboard_branch_trades_dataframe(
    page: ReportPage[BillboardBranchTrade], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把营业部详情转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_BRANCH_TRADES_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_BRANCH_TRADES_COLUMNS_ZH))


# 个股上榜日期字段 -> 默认中文列名（对齐上游同类接口）
BILLBOARD_STOCK_DATES_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "trade_date": "交易日",
}


def to_billboard_stock_dates_dataframe(
    page: ReportPage[BillboardStockDate], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把个股上榜日期转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_STOCK_DATES_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_STOCK_DATES_COLUMNS_ZH))


# 个股龙虎榜详情字段 -> 默认中文列名（对齐上游同类接口，末尾加营业部代码、代码、市场、上榜日、收盘价、涨跌幅、总成交额）
BILLBOARD_STOCK_COLUMNS_ZH: dict[str, str] = {
    "branch_name": "交易营业部名称",
    "buy": "买入金额",
    "buy_ratio": "买入金额-占总成交比例",
    "sell": "卖出金额",
    "sell_ratio": "卖出金额-占总成交比例",
    "net_buy": "净额",
    "reason": "类型",
    "branch_code": "营业部代码",
    "code": "代码",
    "market": "市场",
    "trade_date": "上榜日",
    "close": "收盘价",
    "change_pct": "涨跌幅",
    "turnover": "总成交额",
}


def to_billboard_stock_dataframe(
    page: ReportPage[BillboardSeat], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把个股龙虎榜详情转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BILLBOARD_STOCK_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BILLBOARD_STOCK_COLUMNS_ZH))


# 大宗交易市场统计字段 -> 默认中文列名（对齐上游同类接口）
BLOCK_TRADE_MARKET_DAILY_COLUMNS_ZH: dict[str, str] = {
    "trade_date": "交易日期",
    "sh_index": "上证指数",
    "sh_index_change_pct": "上证指数涨跌幅",
    "amount": "大宗交易成交总额",
    "premium_amount": "溢价成交总额",
    "premium_ratio": "溢价成交总额占比",
    "discount_amount": "折价成交总额",
    "discount_ratio": "折价成交总额占比",
}


def to_block_trade_market_daily_dataframe(
    page: ReportPage[BlockTradeMarketDaily], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把大宗交易市场统计转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BLOCK_TRADE_MARKET_DAILY_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BLOCK_TRADE_MARKET_DAILY_COLUMNS_ZH))


# 大宗交易每日明细字段 -> 默认中文列名（对齐上游同类接口 的 A 股列，另在证券简称后加“市场”，
# 末尾加买卖方营业部代码与 1 / 5 / 10 / 20 日后涨跌幅）
BLOCK_TRADE_DETAIL_COLUMNS_ZH: dict[str, str] = {
    "trade_date": "交易日期",
    "code": "证券代码",
    "name": "证券简称",
    "market": "市场",
    "change_pct": "涨跌幅",
    "close": "收盘价",
    "price": "成交价",
    "premium_rate": "折溢率",
    "volume": "成交量",
    "amount": "成交额",
    "float_market_cap_ratio": "成交额/流通市值",
    "buyer_name": "买方营业部",
    "seller_name": "卖方营业部",
    "buyer_code": "买方营业部代码",
    "seller_code": "卖方营业部代码",
    "change_after_1d": "1日后涨跌幅",
    "change_after_5d": "5日后涨跌幅",
    "change_after_10d": "10日后涨跌幅",
    "change_after_20d": "20日后涨跌幅",
}


def to_block_trade_detail_dataframe(
    page: ReportPage[BlockTrade], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把大宗交易每日明细转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BLOCK_TRADE_DETAIL_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BLOCK_TRADE_DETAIL_COLUMNS_ZH))


# 大宗交易每日统计字段 -> 默认中文列名（对齐上游同类接口，另在证券简称后加“市场”，
# 末尾加溢价 / 折价笔数与 1 / 5 / 10 / 20 日后涨跌幅）。“成交价”是上游的列名，实际是成交均价
BLOCK_TRADE_STOCK_DAILY_COLUMNS_ZH: dict[str, str] = {
    "trade_date": "交易日期",
    "code": "证券代码",
    "name": "证券简称",
    "market": "市场",
    "change_pct": "涨跌幅",
    "close": "收盘价",
    "avg_price": "成交价",
    "premium_rate": "折溢率",
    "deal_times": "成交笔数",
    "volume": "成交总量",
    "amount": "成交总额",
    "float_market_cap_ratio": "成交总额/流通市值",
    "premium_times": "溢价笔数",
    "discount_times": "折价笔数",
    "change_after_1d": "1日后涨跌幅",
    "change_after_5d": "5日后涨跌幅",
    "change_after_10d": "10日后涨跌幅",
    "change_after_20d": "20日后涨跌幅",
}


def to_block_trade_stock_daily_dataframe(
    page: ReportPage[BlockTradeStockDaily], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把大宗交易每日统计转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BLOCK_TRADE_STOCK_DAILY_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BLOCK_TRADE_STOCK_DAILY_COLUMNS_ZH))


# 活跃 A 股统计字段 -> 默认中文列名（对齐上游同类接口，另在证券简称后加“市场”）。
# “最新价”“上榜次数”是上游的列名，实际是最近上榜日的收盘价与成交笔数
BLOCK_TRADE_STOCK_STATS_COLUMNS_ZH: dict[str, str] = {
    "code": "证券代码",
    "name": "证券简称",
    "market": "市场",
    "close": "最新价",
    "change_pct": "涨跌幅",
    "latest_date": "最近上榜日",
    "deal_times": "上榜次数-总计",
    "premium_times": "上榜次数-溢价",
    "discount_times": "上榜次数-折价",
    "amount": "总成交额",
    "premium_rate": "折溢率",
    "float_market_cap_ratio": "成交总额/流通市值",
    "avg_change_after_1d": "上榜日后平均涨跌幅-1日",
    "avg_change_after_5d": "上榜日后平均涨跌幅-5日",
    "avg_change_after_10d": "上榜日后平均涨跌幅-10日",
    "avg_change_after_20d": "上榜日后平均涨跌幅-20日",
}


def to_block_trade_stock_stats_dataframe(
    page: ReportPage[BlockTradeStockStats], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把活跃 A 股统计转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BLOCK_TRADE_STOCK_STATS_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BLOCK_TRADE_STOCK_STATS_COLUMNS_ZH))


# 活跃营业部统计字段 -> 默认中文列名（对齐上游同类接口，末尾加“营业部代码”“买入股票代码”）
BLOCK_TRADE_BRANCH_ACTIVE_COLUMNS_ZH: dict[str, str] = {
    "latest_date": "最近上榜日",
    "branch_name": "营业部名称",
    "buy_times": "次数总计-买入",
    "sell_times": "次数总计-卖出",
    "buy": "成交金额统计-买入",
    "sell": "成交金额统计-卖出",
    "net_buy": "成交金额统计-净买入额",
    "buy_stocks": "买入的股票",
    "branch_code": "营业部代码",
    "buy_stock_codes": "买入股票代码",
}


def to_block_trade_branch_active_dataframe(
    page: ReportPage[BlockTradeBranchActive], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把活跃营业部统计转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BLOCK_TRADE_BRANCH_ACTIVE_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BLOCK_TRADE_BRANCH_ACTIVE_COLUMNS_ZH))


# 大宗交易营业部排行字段 -> 默认中文列名（对齐上游同类接口，末尾加“营业部代码”）
BLOCK_TRADE_BRANCH_RANK_COLUMNS_ZH: dict[str, str] = {
    "branch_name": "营业部名称",
    "buy_times_1d": "上榜后1天-买入次数",
    "avg_change_1d": "上榜后1天-平均涨幅",
    "rise_prob_1d": "上榜后1天-上涨概率",
    "buy_times_5d": "上榜后5天-买入次数",
    "avg_change_5d": "上榜后5天-平均涨幅",
    "rise_prob_5d": "上榜后5天-上涨概率",
    "buy_times_10d": "上榜后10天-买入次数",
    "avg_change_10d": "上榜后10天-平均涨幅",
    "rise_prob_10d": "上榜后10天-上涨概率",
    "buy_times_20d": "上榜后20天-买入次数",
    "avg_change_20d": "上榜后20天-平均涨幅",
    "rise_prob_20d": "上榜后20天-上涨概率",
    "branch_code": "营业部代码",
}


def to_block_trade_branch_rank_dataframe(
    page: ReportPage[BlockTradeBranchRank], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把大宗交易营业部排行转为 ``DataFrame``，列顺序与上游一致。"""
    naming = _column_names(BLOCK_TRADE_BRANCH_RANK_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BLOCK_TRADE_BRANCH_RANK_COLUMNS_ZH))


# 业绩报告字段 -> 默认中文列名（上游 有的列沿用其列名）
EARNINGS_REPORT_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "report_date": "报告期",
    "eps": "每股收益",
    "deducted_eps": "扣非每股收益",
    "revenue": "营业总收入-营业总收入",
    "revenue_yoy": "营业总收入-同比增长",
    "revenue_qoq": "营业总收入-季度环比增长",
    "net_profit": "净利润-净利润",
    "net_profit_yoy": "净利润-同比增长",
    "net_profit_qoq": "净利润-季度环比增长",
    "bps": "每股净资产",
    "roe": "净资产收益率",
    "cash_flow_per_share": "每股经营现金流量",
    "gross_margin": "销售毛利率",
    "dividend_plan": "利润分配",
    "dividend_yield": "股息率",
    "industry": "所处行业",
    "notice_date": "首次公告日期",
    "update_date": "最新公告日期",
}


def to_earnings_report_dataframe(
    page: ReportPage[EarningsReport], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把业绩报告转为 ``DataFrame``（中文列名）。"""
    naming = _column_names(EARNINGS_REPORT_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(EARNINGS_REPORT_COLUMNS_ZH))


# 业绩快报字段 -> 默认中文列名（上游 有的列沿用其列名）
EARNINGS_EXPRESS_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "report_date": "报告期",
    "eps": "每股收益",
    "revenue": "营业收入-营业收入",
    "revenue_prev_year": "营业收入-去年同期",
    "revenue_yoy": "营业收入-同比增长",
    "revenue_qoq": "营业收入-季度环比增长",
    "net_profit": "净利润-净利润",
    "net_profit_prev_year": "净利润-去年同期",
    "net_profit_yoy": "净利润-同比增长",
    "net_profit_qoq": "净利润-季度环比增长",
    "bps": "每股净资产",
    "roe": "净资产收益率",
    "industry": "所处行业",
    "notice_date": "公告日期",
    "update_date": "最新公告日期",
}


def to_earnings_express_dataframe(
    page: ReportPage[EarningsExpress], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把业绩快报转为 ``DataFrame``（中文列名）。"""
    naming = _column_names(EARNINGS_EXPRESS_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(EARNINGS_EXPRESS_COLUMNS_ZH))


# 业绩预告字段 -> 默认中文列名（上游 有的列沿用其列名）
EARNINGS_FORECAST_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "report_date": "报告期",
    "notice_date": "公告日期",
    "indicator": "预测指标",
    "summary": "业绩变动",
    "forecast_value": "预测数值",
    "lower": "预测下限",
    "upper": "预测上限",
    "change_pct": "业绩变动幅度",
    "change_pct_lower": "变动幅度下限",
    "change_pct_upper": "变动幅度上限",
    "reason": "业绩变动原因",
    "forecast_type": "预告类型",
    "prev_year": "上年同期值",
}


def to_earnings_forecast_dataframe(
    page: ReportPage[EarningsForecast], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把业绩预告转为 ``DataFrame``（中文列名）。"""
    naming = _column_names(EARNINGS_FORECAST_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(EARNINGS_FORECAST_COLUMNS_ZH))


# 预约披露时间字段 -> 默认中文列名（上游 有的列沿用其列名）
EARNINGS_SCHEDULE_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "report_date": "报告期",
    "first_appoint_date": "首次预约时间",
    "first_change_date": "一次变更日期",
    "second_change_date": "二次变更日期",
    "third_change_date": "三次变更日期",
    "appoint_date": "最新预约时间",
    "actual_date": "实际披露时间",
}


def to_earnings_schedule_dataframe(
    page: ReportPage[EarningsSchedule], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把预约披露时间转为 ``DataFrame``（中文列名）。"""
    naming = _column_names(EARNINGS_SCHEDULE_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(EARNINGS_SCHEDULE_COLUMNS_ZH))


# 资产负债表字段 -> 默认中文列名（上游 有的列沿用其列名）
BALANCE_SHEET_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "industry": "所处行业",
    "report_date": "报告期",
    "notice_date": "公告日期",
    "cash": "资产-货币资金",
    "cash_yoy": "资产-货币资金同比",
    "accounts_receivable": "资产-应收账款",
    "accounts_receivable_yoy": "资产-应收账款同比",
    "inventory": "资产-存货",
    "inventory_yoy": "资产-存货同比",
    "fixed_assets": "资产-固定资产",
    "total_assets": "资产-总资产",
    "total_assets_yoy": "资产-总资产同比",
    "accounts_payable": "负债-应付账款",
    "accounts_payable_yoy": "负债-应付账款同比",
    "advance_receipts": "负债-预收账款",
    "advance_receipts_yoy": "负债-预收账款同比",
    "total_liabilities": "负债-总负债",
    "total_liabilities_yoy": "负债-总负债同比",
    "debt_asset_ratio": "资产负债率",
    "current_ratio": "流动比率",
    "total_equity": "股东权益合计",
    "total_equity_yoy": "股东权益同比",
    "cash_deposit_pbc": "银行-现金及存放中央银行款项",
    "cash_deposit_pbc_yoy": "银行-现金及存放中央银行款项同比",
    "loans_advances": "银行-发放贷款及垫款",
    "loans_advances_yoy": "银行-发放贷款及垫款同比",
    "available_for_sale_assets": "银行-可供出售金融资产",
    "available_for_sale_assets_yoy": "银行-可供出售金融资产同比",
    "borrowings_from_pbc": "银行-向中央银行借款",
    "borrowings_from_pbc_yoy": "银行-向中央银行借款同比",
    "deposits": "银行-吸收存款",
    "deposits_yoy": "银行-吸收存款同比",
    "repo_sold": "金融-卖出回购金融资产款",
    "repo_sold_yoy": "金融-卖出回购金融资产款同比",
    "settlement_reserves": "券商-结算备付金",
    "settlement_reserves_yoy": "券商-结算备付金同比",
    "interbank_borrowings": "券商-拆入资金",
    "interbank_borrowings_yoy": "券商-拆入资金同比",
    "customer_brokerage_deposits": "券商-代理买卖证券款",
    "customer_brokerage_deposits_yoy": "券商-代理买卖证券款同比",
    "premiums_receivable": "保险-应收保费",
    "premiums_receivable_yoy": "保险-应收保费同比",
    "short_term_loans": "保险-短期借款",
    "short_term_loans_yoy": "保险-短期借款同比",
    "advance_premiums": "保险-预收保费",
    "advance_premiums_yoy": "保险-预收保费同比",
}


def to_balance_sheet_dataframe(
    page: ReportPage[BalanceSheet], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把资产负债表转为 ``DataFrame``（中文列名）。"""
    naming = _column_names(BALANCE_SHEET_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(BALANCE_SHEET_COLUMNS_ZH))


# 利润表字段 -> 默认中文列名（上游 有的列沿用其列名）
INCOME_STATEMENT_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "industry": "所处行业",
    "report_date": "报告期",
    "notice_date": "公告日期",
    "net_profit": "净利润",
    "net_profit_yoy": "净利润同比",
    "deducted_net_profit": "扣非净利润",
    "deducted_net_profit_yoy": "扣非净利润同比",
    "revenue": "营业总收入",
    "revenue_yoy": "营业总收入同比",
    "operating_expense": "营业总支出-营业支出",
    "operating_expense_yoy": "营业总支出-营业支出同比",
    "operating_cost": "营业总支出-营业成本",
    "selling_expense": "营业总支出-销售费用",
    "admin_expense": "营业总支出-管理费用",
    "finance_expense": "营业总支出-财务费用",
    "taxes_and_surcharges": "营业总支出-税金及附加",
    "total_operating_cost": "营业总支出-营业总支出",
    "total_operating_cost_yoy": "营业总支出-营业总支出同比",
    "operating_profit": "营业利润",
    "operating_profit_yoy": "营业利润同比",
    "total_profit": "利润总额",
    "income_tax": "所得税",
    "operating_income": "金融-营业收入",
    "net_interest_income": "金融-利息净收入",
    "net_interest_income_yoy": "金融-利息净收入同比",
    "net_fee_income": "金融-手续费及佣金净收入",
    "net_fee_income_yoy": "金融-手续费及佣金净收入同比",
    "business_admin_expense": "银行-业务及管理费",
    "earned_premiums": "保险-已赚保费",
    "earned_premiums_yoy": "保险-已赚保费同比",
    "investment_income": "保险-投资收益",
    "surrenders": "保险-退保金",
    "claims_expense": "保险-赔付支出",
}


def to_income_statement_dataframe(
    page: ReportPage[IncomeStatement], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把利润表转为 ``DataFrame``（中文列名）。"""
    naming = _column_names(INCOME_STATEMENT_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(INCOME_STATEMENT_COLUMNS_ZH))


# 现金流量表字段 -> 默认中文列名（上游 有的列沿用其列名）
CASH_FLOW_STATEMENT_COLUMNS_ZH: dict[str, str] = {
    "code": "股票代码",
    "name": "股票简称",
    "market": "市场",
    "industry": "所处行业",
    "report_date": "报告期",
    "notice_date": "公告日期",
    "net_cash_flow": "净现金流-净现金流",
    "net_cash_flow_yoy": "净现金流-同比增长",
    "operating_net": "经营性现金流-现金流量净额",
    "operating_net_share": "经营性现金流-净现金流占比",
    "sales_cash": "经营性现金流-销售商品收到的现金",
    "sales_cash_share": "经营性现金流-销售商品收到的现金占比",
    "staff_cash_paid": "经营性现金流-支付给职工的现金",
    "staff_cash_paid_share": "经营性现金流-支付给职工的现金占比",
    "investing_net": "投资性现金流-现金流量净额",
    "investing_net_share": "投资性现金流-净现金流占比",
    "investment_income_cash": "投资性现金流-取得投资收益收到的现金",
    "investment_income_cash_share": "投资性现金流-取得投资收益收到的现金占比",
    "capex": "投资性现金流-购建长期资产支付的现金",
    "capex_share": "投资性现金流-购建长期资产支付的现金占比",
    "financing_net": "融资性现金流-现金流量净额",
    "financing_net_share": "融资性现金流-净现金流占比",
    "customer_deposits_increase": "银行-客户存款净增加额",
    "customer_deposits_increase_share": "银行-客户存款净增加额占比",
    "interbank_deposits_increase": "银行-同业及其他金融机构存放款净增加额",
    "interbank_deposits_increase_share": "银行-同业及其他金融机构存放款净增加额占比",
    "loans_increase": "银行-客户贷款及垫款净增加额",
    "loans_increase_share": "银行-客户贷款及垫款净增加额占比",
    "interest_commission_cash": "券商-收取利息手续费及佣金的现金",
    "interest_commission_cash_share": "券商-收取利息手续费及佣金的现金占比",
    "investment_cash_paid": "金融-投资支付的现金",
    "investment_cash_paid_share": "金融-投资支付的现金占比",
    "begin_cash": "券商-期初现金及现金等价物余额",
    "begin_cash_share": "券商-期初现金及现金等价物余额占比",
    "end_cash": "券商-期末现金及现金等价物余额",
    "end_cash_share": "券商-期末现金及现金等价物余额占比",
    "premiums_cash": "保险-收到原保险合同保费取得的现金",
    "premiums_cash_share": "保险-收到原保险合同保费取得的现金占比",
    "claims_cash_paid": "保险-支付原保险合同赔付款项的现金",
    "claims_cash_paid_share": "保险-支付原保险合同赔付款项的现金占比",
}


def to_cash_flow_statement_dataframe(
    page: ReportPage[CashFlowStatement], columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """把现金流量表转为 ``DataFrame``（中文列名）。"""
    naming = _column_names(CASH_FLOW_STATEMENT_COLUMNS_ZH, columns)
    return _records_frame(page.items, naming, tuple(CASH_FLOW_STATEMENT_COLUMNS_ZH))


def to_data_record_dataframe(
    page: DataRecordPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把字段随查询类型变化的记录页转为 DataFrame。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc
    naming = _column_names({}, columns)
    output_columns = [naming.get(field, field) for field in page.fields]
    _check_unique_columns(output_columns)
    rows = [
        {naming.get(field, field): value for field, value in record.as_dict().items()}
        for record in page.items
    ]
    return pd.DataFrame(rows, columns=output_columns)  # type: ignore[no-any-return, unused-ignore]


STOCK_ISSUANCE_COLUMNS_ZH = {
    "code": "代码",
    "name": "简称",
    "market": "市场",
    "apply_code": "申购代码",
    "apply_date": "申购日期",
    "result_date": "中签结果公告日",
    "ballot_num_date": "中签号公布日",
    "ballot_pay_date": "中签缴款日期",
    "issue_price": "发行价",
    "industry_pe": "行业市盈率",
    "issue_pe": "发行市盈率",
    "online_issue_shares": "网上发行数量",
    "online_apply_upper": "网上申购上限",
    "top_apply_market_cap": "顶格申购需配市值",
    "latest_price": "最新价",
    "online_lottery_rate": "网上中签率",
    "online_valid_shares": "网上有效申购股数",
    "online_valid_accounts": "网上有效申购户数",
    "online_oversubscribe": "网上超额认购倍数",
    "offline_lottery_rate": "网下配售中签率",
    "offline_valid_shares": "网下有效申购股数",
    "offline_valid_accounts": "网下有效申购户数",
    "offline_oversubscribe": "网下配售认购倍数",
    "inquiry_multiple": "询价累计报价倍数",
    "offline_quote_count": "配售对象报价家数",
    "first_day_open_premium_pct": "首日开盘溢价",
    "first_day_close_change_pct": "上市首日收盘涨跌幅",
    "first_day_high_change_pct": "首日最高涨幅",
    "first_day_average_price": "首日均价",
    "profit_per_lot": "每中一签获利",
    "apply_fund_upper": "顶格申购所需资金",
    "apply_fund_100": "稳获百股所需资金",
    "profit_per_100_shares": "每百股获利",
    "annualized_return_pct": "约合年化收益",
    "apply_fund": "参与申购资金",
    "apply_account_count": "参与申购人数",
    "fund_lock_days": "资金占用天数",
    "close_price": "收盘价",
    "turnover_rate": "换手率",
    "info_code": "招股说明书信息代码",
    "org_code": "机构代码",
    "ipo_yield": "打新收益率",
    "online_apply_lower": "网上申购下限",
    "industry_name": "所属行业",
    "industry_code": "行业代码",
    "open_price": "开盘价",
    "amplitude": "振幅",
    "declare_org": "申报企业",
    "state": "审核状态",
    "reg_address": "注册地",
    "recommend_org": "保荐机构",
    "law_firm": "律师事务所",
    "account_firm": "会计师事务所",
    "end_date": "更新日期",
    "is_register": "是否注册制",
    "review_date": "上会日期",
    "review_state": "审核状态",
    "review_member": "参会委员",
    "notice_date": "公告日期",
    "listing_date": "上市日期",
    "issue_shares": "发行数量",
    "finance_amount": "拟融资额",
    "par_value": "每股面值",
    "total_shares_after": "发行后总股本",
    "issue_ratio_after": "发行后发行比例",
    "lead_underwriter": "主承销商",
    "underwrite_way": "承销方式",
    "tutor_object": "辅导对象",
    "tutor_org_code": "辅导机构代码",
    "tutor_org": "辅导机构",
    "process_state": "辅导备案状态",
    "dispatch_org": "派出机构",
    "report_type": "报告类型",
    "report_title": "报告标题",
    "record_date": "备案日期",
    "industry": "所属行业",
    "accept_date": "受理日期",
    "update_date": "更新日期",
    "is_registration": "是否注册制",
    "org_name": "企业名称",
    "org_type": "企业类型",
    "business_scope": "经营范围",
    "year_1y": "最近年度",
    "operate_income_1y": "最近一年营业收入",
    "net_profit_1y": "最近一年净利润",
    "accum_net_profit_2y": "最近两年累计净利润",
    "accum_operate_income_3y": "最近三年累计营业收入",
    "accum_research_3y": "最近三年累计研发投入",
    "research_ratio_3y": "最近三年研发投入占比",
    "accum_cashflow_3y": "最近三年累计经营现金流",
    "total_market_cap": "总市值",
    "review_result": "审核结果",
    "found_date": "成立日期",
    "legal_person": "法定代表人",
    "chairman": "董事长",
    "area": "地区代码",
    "listing_state": "挂牌状态",
    "is_margin_target": "是否两融标的",
    "allotment_code": "配股代码",
    "allotment_name": "配股简称",
    "allotment_ratio": "每 10 股配股数",
    "total_shares_before": "配股前总股本",
    "equity_record_date": "股权登记日",
    "pay_start_date": "缴款起始日",
    "pay_end_date": "缴款截止日",
    "ex_dividend_date": "除权日",
    "raise_funds": "募集资金",
    "net_raise_funds": "募集净额",
    "first_notice_date": "首次公告日",
    "change_pct": "涨跌幅",
    "issue_way": "发行方式",
    "placing_ratio": "配售比例",
    "shares_before": "发行前总股本",
    "shares_after": "发行后总股本",
    "seo_type": "增发类型",
    "issue_object": "发行对象",
    "issue_listing_date": "发行上市日",
    "lockin_period": "锁定期限",
    "offline_placing_shares": "网下配售数量",
    "frozen_capital": "冻结资金",
    "bvps_before": "发行前每股净资产",
    "bvps_after": "发行后每股净资产",
    "price_principle": "定价原则",
    "ballot_num": "中签号码",
    "issue_date": "发行日期",
}

STOCK_COMPANY_EVENT_COLUMNS_ZH = {
    "trade_date": "交易日",
    "code": "代码",
    "name": "简称",
    "event_type": "事件类型",
    "event_code": "事件代码",
    "content": "内容",
    "contract_name": "合同名称",
    "contract_type": "合同类型",
    "counterparty": "合同对方",
    "counterparty_relation": "对方关联关系",
    "signatory": "签署方",
    "signatory_relation": "签署方关联关系",
    "amount": "合同金额",
    "year": "年份",
    "sign_date": "签署日期",
    "notice_date": "公告日期",
    "update_date": "更新日期",
    "effect": "合同影响",
    "is_abolished": "是否废止",
    "remark": "备注",
    "recent_1d_change_pct": "公告后 1 日涨跌幅",
    "recent_20d_change_pct": "公告后 20 日涨跌幅",
    "last_year_revenue": "最近一年营业收入",
    "operating_revenue": "营业收入",
    "amount_to_revenue_pct": "合同金额占营收比例",
    "end_date": "统计月份末",
    "net_profit": "当月净利润",
    "net_profit_yoy": "净利润同比",
    "net_profit_qoq": "净利润环比",
    "accum_net_profit": "累计净利润",
    "accum_net_profit_yoy": "累计净利润同比",
    "operating_income": "当月营业收入",
    "operating_income_yoy": "营业收入同比",
    "operating_income_qoq": "营业收入环比",
    "accum_operating_income": "累计营业收入",
    "accum_operating_income_yoy": "累计营业收入同比",
    "net_assets": "净资产",
    "net_assets_yoy": "净资产同比",
}


def to_stock_issuance_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """发行与 IPO 审核数据的 DataFrame 版，字段随 dataset 变化。"""
    return _named_record_dataframe(page, STOCK_ISSUANCE_COLUMNS_ZH, columns)


STOCK_GOODWILL_COLUMNS_ZH = {
    "code": "代码",
    "name": "简称",
    "market": "板块",
    "org_code": "机构代码",
    "listing_date": "上市日期",
    "industry": "所属行业",
    "report_date": "报告期",
    "notice_date": "公告日期",
    "goodwill": "商誉",
    "previous_goodwill": "上期商誉",
    "goodwill_change": "商誉变动",
    "net_assets": "净资产",
    "goodwill_ratio": "商誉占净资产比例",
    "net_profit": "归母净利润",
    "net_profit_change_pct": "净利润变动比例",
    "net_profit_yoy_pct": "净利润同比",
    "industry_name": "行业",
    "industry_code": "行业代码",
    "company_count": "公司数",
    "net_assets_change_pct": "净资产变动比例",
    "goodwill_state": "商誉状态",
    "impairment_state": "减值状态",
    "forecast_report_date": "预测基准报告期",
    "predict_period": "预测期间编码",
    "newest_report_date": "最新报告期",
    "predict_net_profit_lower": "预测净利润下限",
    "predict_net_profit_upper": "预测净利润上限",
    "change_upper_pct": "变动上限",
    "change_lower_pct": "变动下限",
    "forecast_summary": "业绩预告摘要",
    "forecast_reason": "业绩预告原因",
    "forecast_type": "预告类型",
    "same_period_net_profit": "上年同期净利润",
    "same_period_report_date": "上年同期报告期",
    "newest_goodwill": "最新商誉",
}

STOCK_PEER_COMPARISON_COLUMNS_ZH = {
    "target_secucode": "目标证券代码",
    "peer_code": "对比代码",
    "peer_name": "对比名称",
    "target_code": "目标代码",
    "target_name": "目标名称",
    "peer_secucode": "对比证券代码",
    "roe_l3": "ROE 两年前",
    "roe_l2": "ROE 上一年",
    "roe_l1": "ROE 最近一年",
    "roe_avg": "ROE 三年平均",
    "net_margin_l3": "净利率两年前",
    "net_margin_l2": "净利率上一年",
    "net_margin_l1": "净利率最近一年",
    "net_margin_avg": "净利率三年平均",
    "asset_turnover_l3": "总资产周转率两年前",
    "asset_turnover_l2": "总资产周转率上一年",
    "asset_turnover_l1": "总资产周转率最近一年",
    "asset_turnover_avg": "总资产周转率三年平均",
    "equity_multiplier_l3": "权益乘数两年前",
    "equity_multiplier_l2": "权益乘数上一年",
    "equity_multiplier_l1": "权益乘数最近一年",
    "equity_multiplier_avg": "权益乘数三年平均",
    "revenue_yoy": "营收同比",
    "eps_yoy": "每股收益同比",
    "net_profit_yoy": "净利润同比",
    "net_profit_3y": "净利润三年复合",
    "revenue_3y": "营收三年复合",
    "eps_3y": "每股收益三年复合",
    "revenue_ttm": "营收 TTM",
    "eps_ttm": "每股收益 TTM",
    "net_profit_ttm": "净利润 TTM",
    "eps_forecast_1y": "每股收益预测 1 年",
    "eps_forecast_2y": "每股收益预测 2 年",
    "eps_forecast_3y": "每股收益预测 3 年",
    "net_profit_forecast_1y": "净利润预测 1 年",
    "net_profit_forecast_2y": "净利润预测 2 年",
    "net_profit_forecast_3y": "净利润预测 3 年",
    "revenue_forecast_1y": "营收预测 1 年",
    "revenue_forecast_2y": "营收预测 2 年",
    "revenue_forecast_3y": "营收预测 3 年",
    "ranking": "排名",
    "peer_count": "同行数",
    "total_market_cap": "总市值",
    "free_market_cap": "流通市值",
    "operating_income": "营业收入",
    "net_profit": "净利润",
    "report_type": "报告期名称",
    "total_market_cap_rank": "总市值排名",
    "free_market_cap_rank": "流通市值排名",
    "operating_income_rank": "营收排名",
    "net_profit_rank": "净利润排名",
    "pe": "PE",
    "pe_ttm": "PE 滚动",
    "pe_1y": "PE 预测第 1 年",
    "pe_2y": "PE 预测第 2 年",
    "pe_3y": "PE 预测第 3 年",
    "ps": "PS",
    "ps_ttm": "PS 滚动",
    "ps_1y": "PS 预测第 1 年",
    "ps_2y": "PS 预测第 2 年",
    "ps_3y": "PS 预测第 3 年",
    "pb": "PB",
    "pb_mrq": "PB 最新报告期",
    "pce_ttm": "市现率① TTM",
    "pce": "市现率①",
    "pcf_ttm": "市现率② TTM",
    "pcf": "市现率②",
    "ev_ebitda": "企业价值倍数（EV/EBITDA）",
    "peg": "PEG",
    "report_date": "报告期",
}


def to_stock_company_event_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """公司动态、重大合同与券商业绩月报的 DataFrame 版。"""
    return _named_record_dataframe(page, STOCK_COMPANY_EVENT_COLUMNS_ZH, columns)


def to_stock_goodwill_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """商誉专题数据的 DataFrame 版。"""
    return _named_record_dataframe(page, STOCK_GOODWILL_COLUMNS_ZH, columns)


def to_stock_peer_comparison_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """同行比较数据的 DataFrame 版。"""
    return _named_record_dataframe(page, STOCK_PEER_COMPARISON_COLUMNS_ZH, columns)


# 新增估值与公司行动接口沿用行情 / K 线的默认中文列名；领域字段仍为英文。
STOCK_FINANCIAL_INDICATOR_COLUMNS_ZH = {
    field.field: field.label
    for schema in registry.FINANCIAL_INDICATOR_SCHEMAS.values()
    for field in schema
}


def to_stock_financial_indicator_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """按所选财务指标口径输出全部中文列，保留列序、空值和自定义列名。"""
    return _named_record_dataframe(page, STOCK_FINANCIAL_INDICATOR_COLUMNS_ZH, columns)


def _statement_columns(fieldset: str) -> dict[str, str]:
    """完整三表的默认中文列；重复标签追加上游列名以保证列名唯一。"""
    fields = TABLE_FIELDS[fieldset]
    counts: dict[str, int] = {}
    for field in fields:
        label = FIELD_LABELS[field]
        counts[label] = counts.get(label, 0) + 1
    return {
        field: (
            FIELD_LABELS[field]
            if counts[FIELD_LABELS[field]] == 1
            else f"{FIELD_LABELS[field]}（{field}）"
        )
        for field in fields
    }


F10_BALANCE_COLUMNS_ZH = _statement_columns("balance")
F10_INCOME_COLUMNS_ZH = _statement_columns("income")
F10_INCOME_QUARTERLY_COLUMNS_ZH = _statement_columns("income_quarterly")
F10_INCOME_ALL_COLUMNS_ZH = {**F10_INCOME_COLUMNS_ZH, **F10_INCOME_QUARTERLY_COLUMNS_ZH}
F10_CASHFLOW_COLUMNS_ZH = _statement_columns("cashflow")
F10_CASHFLOW_QUARTERLY_COLUMNS_ZH = _statement_columns("cashflow_quarterly")
F10_CASHFLOW_ALL_COLUMNS_ZH = {**F10_CASHFLOW_COLUMNS_ZH, **F10_CASHFLOW_QUARTERLY_COLUMNS_ZH}

# 守卫按接口名推导默认中文映射名，这里保留同义别名
STOCK_BALANCE_SHEET_COLUMNS_ZH = F10_BALANCE_COLUMNS_ZH
STOCK_INCOME_STATEMENT_COLUMNS_ZH = F10_INCOME_ALL_COLUMNS_ZH
STOCK_CASH_FLOW_STATEMENT_COLUMNS_ZH = F10_CASHFLOW_ALL_COLUMNS_ZH

STOCK_SHARE_STRUCTURE_COLUMNS_ZH = {
    "change_date": "变更日期",
    "total_shares": "总股本（股）",
    "limited_shares": "流通受限股份（股）",
    "limited_other_domestic": "其他内资持股(受限)（股）",
    "limited_domestic_legal": "境内法人持股(受限)（股）",
    "limited_domestic_natural": "境内自然人持股(受限)（股）",
    "free_shares": "已流通股份（股）",
    "listed_a_shares": "已上市流通A股（股）",
    "change_reason": "变动原因",
}


def to_stock_balance_sheet_dataframe(
    page: DataRecordPage, dataset: str = "report", columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """完整资产负债表：保留 F10 全部科目与顺序，默认中文列。"""
    return _named_record_dataframe(page, F10_BALANCE_COLUMNS_ZH, columns)


def to_stock_income_statement_dataframe(
    page: DataRecordPage, dataset: str = "report", columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """完整利润表：按 dataset 选择报告期或单季度字段表，默认中文列。"""
    naming = F10_INCOME_QUARTERLY_COLUMNS_ZH if dataset == "quarterly" else F10_INCOME_COLUMNS_ZH
    return _named_record_dataframe(page, naming, columns)


def to_stock_cash_flow_statement_dataframe(
    page: DataRecordPage, dataset: str = "report", columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """完整现金流量表：按 dataset 选择报告期或单季度字段表，默认中文列。"""
    naming = (
        F10_CASHFLOW_QUARTERLY_COLUMNS_ZH if dataset == "quarterly" else F10_CASHFLOW_COLUMNS_ZH
    )
    return _named_record_dataframe(page, naming, columns)


def to_stock_share_structure_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """股本结构：九项历史变动字段，默认中文列。"""
    return _named_record_dataframe(page, STOCK_SHARE_STRUCTURE_COLUMNS_ZH, columns)


STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH = {
    "code": "证券代码（含市场）",
    "report_date": "报告日期",
    "composition_type": "主营构成类型",
    "item_name": "主营构成名称",
    "main_business_income": "主营收入（元）",
    "income_ratio": "收入比例（小数）",
    "main_business_cost": "主营成本（元）",
    "cost_ratio": "成本比例（小数）",
    "main_business_profit": "主营利润（元）",
    "profit_ratio": "利润比例（小数）",
    "gross_profit_ratio": "毛利率（小数）",
    "rank": "排名",
}


def to_stock_business_composition_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """主营构成：收入、成本、利润、比例与排名，默认中文列。"""
    return _named_record_dataframe(page, STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH, columns)


STOCK_PROFIT_FORECAST_COLUMNS_ZH = {
    "code": "股票代码",
    "name": "股票简称",
    "research_count": "研报数",
    "buy_rating_count": "买入评级数",
    "add_rating_count": "增持评级数",
    "neutral_rating_count": "中性评级数",
    "reduce_rating_count": "减持评级数",
    "sell_rating_count": "卖出评级数",
    "year_1": "预测年度1",
    "year_mark_1": "年度1口径",
    "eps_1": "年度1每股收益",
    "year_2": "预测年度2",
    "year_mark_2": "年度2口径",
    "eps_2": "年度2每股收益",
    "year_3": "预测年度3",
    "year_mark_3": "年度3口径",
    "eps_3": "年度3每股收益",
    "year_4": "预测年度4",
    "year_mark_4": "年度4口径",
    "eps_4": "年度4每股收益",
    "industry": "行业",
}


def to_stock_profit_forecast_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """输出完整盈利预测中文列；A/E 标记与空评级数均按上游原值保留。"""
    return _named_record_dataframe(page, STOCK_PROFIT_FORECAST_COLUMNS_ZH, columns)


STOCK_RESEARCH_REPORT_COLUMNS_ZH = {
    "sequence": "序号",
    "code": "股票代码",
    "name": "股票简称",
    "title": "报告名称",
    "rating": "东财评级",
    "organization": "机构",
    "monthly_report_count": "近一月个股研报数",
    "forecast_base_year": "预测基准年度",
    "eps_this_year": "本年度预测收益",
    "pe_this_year": "本年度预测市盈率",
    "eps_next_year": "下一年度预测收益",
    "pe_next_year": "下一年度预测市盈率",
    "eps_year_after_next": "下两年度预测收益",
    "pe_year_after_next": "下两年度预测市盈率",
    "industry": "行业",
    "publish_date": "日期",
    "pdf_url": "报告PDF链接",
}


def to_stock_research_report_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """输出当前年度滚动研报数据的完整中文列。"""
    return _named_record_dataframe(page, STOCK_RESEARCH_REPORT_COLUMNS_ZH, columns)


FUND_FLOW_RANK_COLUMNS_ZH = {
    "sequence": "序号",
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change_pct": "涨跌幅",
    "main_net_inflow": "主力净流入净额",
    "main_net_pct": "主力净流入净占比",
    "xlarge_net_inflow": "超大单净流入净额",
    "xlarge_net_pct": "超大单净流入净占比",
    "large_net_inflow": "大单净流入净额",
    "large_net_pct": "大单净流入净占比",
    "medium_net_inflow": "中单净流入净额",
    "medium_net_pct": "中单净流入净占比",
    "small_net_inflow": "小单净流入净额",
    "small_net_pct": "小单净流入净占比",
    "leader_name": "主力净流入最大个股",
    "leader_code": "主力净流入最大个股代码",
}
MAIN_FUND_FLOW_COLUMNS_ZH = {
    "sequence": "序号",
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "today_main_net_pct": "今日排行榜主力净占比",
    "today_rank": "今日排行榜名次",
    "today_change_pct": "今日排行榜涨跌幅",
    "five_day_main_net_pct": "5日排行榜主力净占比",
    "five_day_rank": "5日排行榜名次",
    "five_day_change_pct": "5日排行榜涨跌幅",
    "ten_day_main_net_pct": "10日排行榜主力净占比",
    "ten_day_rank": "10日排行榜名次",
    "ten_day_change_pct": "10日排行榜涨跌幅",
    "industry": "所属板块",
}
MARKET_FUND_FLOW_COLUMNS_ZH = {
    "date": "日期",
    "sh_close": "上证收盘点位",
    "sh_change_pct": "上证涨跌幅",
    "sz_close": "深证收盘点位",
    "sz_change_pct": "深证涨跌幅",
    "main_net_inflow": "主力净流入净额",
    "main_net_pct": "主力净流入净占比",
    "xlarge_net_inflow": "超大单净流入净额",
    "xlarge_net_pct": "超大单净流入净占比",
    "large_net_inflow": "大单净流入净额",
    "large_net_pct": "大单净流入净占比",
    "medium_net_inflow": "中单净流入净额",
    "medium_net_pct": "中单净流入净占比",
    "small_net_inflow": "小单净流入净额",
    "small_net_pct": "小单净流入净占比",
}
STOCK_FUND_FLOW_INDIVIDUAL_RANK_COLUMNS_ZH = FUND_FLOW_RANK_COLUMNS_ZH
STOCK_FUND_FLOW_SECTOR_RANK_COLUMNS_ZH = FUND_FLOW_RANK_COLUMNS_ZH
STOCK_FUND_FLOW_SECTOR_SUMMARY_COLUMNS_ZH = FUND_FLOW_RANK_COLUMNS_ZH
STOCK_FUND_FLOW_MAIN_COLUMNS_ZH = MAIN_FUND_FLOW_COLUMNS_ZH
STOCK_FUND_FLOW_MARKET_COLUMNS_ZH = MARKET_FUND_FLOW_COLUMNS_ZH


def to_stock_fund_flow_individual_rank_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _named_record_dataframe(page, FUND_FLOW_RANK_COLUMNS_ZH, columns)


def to_stock_fund_flow_main_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _named_record_dataframe(page, MAIN_FUND_FLOW_COLUMNS_ZH, columns)


def to_index_fund_flow_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _named_record_dataframe(page, MARKET_FUND_FLOW_COLUMNS_ZH, columns)


def to_board_fund_flow_rank_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _named_record_dataframe(page, FUND_FLOW_RANK_COLUMNS_ZH, columns)


def to_board_fund_flow_component_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _named_record_dataframe(page, FUND_FLOW_RANK_COLUMNS_ZH, columns)


STOCK_VALUATION_COLUMNS_ZH = {
    "date": "日期",
    "close": "收盘价",
    "change_pct": "涨跌幅",
    "market_cap": "总市值",
    "float_market_cap": "流通市值",
    "total_shares": "总股本",
    "float_shares": "流通股本",
    "pe_ttm": "市盈率TTM",
    "pe_static": "静态市盈率",
    "pb": "市净率",
    "peg": "PEG",
    "pcf": "市现率",
    "ps": "市销率",
}
STOCK_DIVIDEND_COLUMNS_ZH = {
    "code": "代码",
    "name": "名称",
    "report_date": "报告期",
    "performance_notice_date": "业绩披露日",
    "total_bonus_ratio": "送转总比例",
    "stock_bonus_ratio": "送股比例",
    "transfer_ratio": "转增比例",
    "cash_dividend_ratio": "每10股派息",
    "cash_dividend_desc": "分红方案",
    "dividend_yield": "股息率",
    "eps": "每股收益",
    "bps": "每股净资产",
    "reserve_per_share": "每股公积金",
    "undistributed_profit_per_share": "每股未分配利润",
    "net_profit_yoy": "净利润同比",
    "total_shares": "总股本",
    "plan_notice_date": "预案公告日",
    "record_date": "登记日",
    "ex_dividend_date": "除权除息日",
    "progress": "进度",
    "latest_notice_date": "最新公告日",
}
STOCK_REPURCHASE_COLUMNS_ZH = {
    "code": "代码",
    "name": "名称",
    "latest_price": "最新价",
    "planned_price_cap": "回购价格上限",
    "planned_shares_min": "计划股数下限",
    "planned_shares_max": "计划股数上限",
    "share_ratio_min": "股数占比下限",
    "share_ratio_max": "股数占比上限",
    "planned_amount_min": "计划金额下限",
    "planned_amount_max": "计划金额上限",
    "start_date": "起始日",
    "progress": "进度",
    "repurchased_price_min": "已回购最低价",
    "repurchased_price_max": "已回购最高价",
    "repurchased_shares": "已回购股数",
    "repurchased_amount": "已回购金额",
    "latest_notice_date": "最新公告日",
}
STOCK_RESTRICTED_RELEASE_COLUMNS_ZH = {
    "free_date": "解禁日期",
    "company_count": "解禁家数",
    "planned_shares": "计划解禁股数",
    "actual_shares": "实际解禁股数",
    "actual_market_value": "实际解禁市值",
    "index_price": "对应指数点位",
    "index_change_pct": "对应指数涨跌幅",
    "code": "代码",
    "name": "名称",
    "category": "限售股类型",
    "float_market_cap_pct": "流通市值占比",
    "pre_free_close": "解禁前收盘价",
    "change_before_20d": "前20日涨跌幅",
    "change_after_20d": "后20日涨跌幅",
    "shareholder_count": "股东数",
    "remaining_shares": "未解禁股数",
    "total_market_cap_pct": "总市值占比",
    "holder_name": "股东名称",
    "market_value": "解禁市值",
    "lock_months": "锁定期(月)",
    "progress": "进度",
}
STOCK_SUSPENSION_COLUMNS_ZH = {
    "code": "代码",
    "name": "名称",
    "suspend_start_date": "停牌日期",
    "suspend_end_date": "停牌截止日",
    "duration": "停牌期限",
    "reason": "停牌原因",
    "market": "市场",
    "expected_resume_date": "预计复牌日",
}


def _named_record_dataframe(
    page: DataRecordPage, defaults: dict[str, str], columns: dict[str, str] | None
) -> pd.DataFrame:
    missing = set(page.fields) - defaults.keys()
    if missing:
        raise ValueError(f"缺少领域字段的默认中文列名：{', '.join(sorted(missing))}")
    return to_data_record_dataframe(page, {**defaults, **(columns or {})})


INSTITUTION_RESEARCH_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "detail": {
        "code": "代码",
        "name": "名称",
        "latest_price": "最新价",
        "change_pct": "涨跌幅",
        "institution": "调研机构",
        "institution_type": "机构类型",
        "investigators": "调研人员",
        "reception_method": "接待方式",
        "receptionist": "接待人员",
        "venue": "接待地点",
        "research_date": "调研日期",
        "notice_date": "公告日期",
    },
    "statistics": {
        "code": "代码",
        "name": "名称",
        "latest_price": "最新价",
        "change_pct": "涨跌幅",
        "institution_count": "接待机构数量",
        "reception_method": "接待方式",
        "receptionist": "接待人员",
        "venue": "接待地点",
        "research_date": "接待日期",
        "notice_date": "公告日期",
    },
}

FUND_HOLDINGS_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "market": {
        "code": "股票代码",
        "name": "股票简称",
        "fund_count": "持有基金家数",
        "shares": "持股总数",
        "market_value": "持股市值",
        "change_type": "持股变化",
        "shares_change": "持股变动数值",
        "shares_change_pct": "持股变动比例",
    },
    "fund_detail": {
        "code": "股票代码",
        "name": "股票简称",
        "shares": "持股数",
        "market_value": "持股市值",
        "total_shares_pct": "占总股本比例",
        "float_shares_pct": "占流通股本比例",
    },
}

SHAREHOLDER_COUNT_HISTORY_COLUMNS_ZH = {
    "code": "代码",
    "secucode": "证券代码",
    "name": "名称",
    "holder_count": "股东户数",
    "previous_holder_count": "上期股东户数",
    "holder_count_change": "股东户数变化",
    "holder_count_change_pct": "股东户数变化比例",
    "interval_change_pct": "区间涨跌幅",
    "report_date": "本次统计日",
    "previous_report_date": "上次统计日",
    "previous_report_date_short": "上次统计日文本",
    "average_market_value": "户均市值",
    "average_shares": "户均持股数",
    "total_market_value": "总市值",
    "total_shares": "总股本",
    "notice_date": "公告日",
    "notice_date_short": "公告日文本",
    "change_shares": "股本变动数量",
    "change_reason": "股本变动原因",
    "close_price": "统计日收盘价",
    "trade_market_code": "交易市场代码",
    "org_code": "机构代码",
    "report": "报告标识",
}


def to_shareholder_data_dataframe(
    page: DataRecordPage, dataset: str, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """股东户数 DataFrame；为新增全历史 dataset 提供完整中文列名。"""
    if dataset == "count_history":
        return _named_record_dataframe(page, SHAREHOLDER_COUNT_HISTORY_COLUMNS_ZH, columns)
    return to_data_record_dataframe(page, columns)


SHAREHOLDER_DATA_COLUMNS_ZH = {
    # ``count`` 是既有公开出口，保留历史英文列名以维持兼容。
    "count": {
        "code": "code",
        "name": "name",
        "report_date": "report_date",
        "previous_report_date": "previous_report_date",
        "notice_date": "notice_date",
        "holder_count": "holder_count",
        "previous_holder_count": "previous_holder_count",
        "holder_count_change": "holder_count_change",
        "holder_count_change_pct": "holder_count_change_pct",
        "interval_change_pct": "interval_change_pct",
        "average_market_value": "average_market_value",
        "average_shares": "average_shares",
        "total_market_value": "total_market_value",
        "total_shares": "total_shares",
    },
    "count_history": SHAREHOLDER_COUNT_HISTORY_COLUMNS_ZH,
}

SHAREHOLDER_TOP10_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "holding": {
        "secucode": "证券代码",
        "code": "股票代码",
        "report_date": "报告期",
        "rank": "名次",
        "holder_name": "股东名称",
        "share_type": "股份类型",
        "shares": "持股数（股）",
        "shares_ratio": "占总股本持股比例（%）",
        "shares_change": "增减",
        "shares_change_pct": "变动比率（%）",
    },
    "free_holding": {
        "secucode": "证券代码",
        "code": "股票代码",
        "report_date": "报告期",
        "rank": "名次",
        "holder_name": "股东名称",
        "holder_type": "股东性质",
        "share_type": "股份类型",
        "shares": "持股数（股）",
        "shares_ratio": "占总流通股本持股比例（%）",
        "shares_change": "增减",
        "shares_change_pct": "变动比率（%）",
    },
}


def to_shareholder_top10_dataframe(
    page: DataRecordPage,
    dataset: str = "holding",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """F10 十大股东 / 十大流通股东的完整中文列 DataFrame。"""
    defaults = SHAREHOLDER_TOP10_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"dataset 必须是 holding / free_holding，收到 {dataset!r}")
    return _named_record_dataframe(page, defaults, columns)


SHAREHOLDER_BEHAVIOR_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "free_analysis": {
        "rank": "序号",
        "holder_name": "股东名称",
        "holder_type": "股东类型",
        "code": "股票代码",
        "name": "股票简称",
        "report_date": "报告期",
        "shares": "期末持股-数量",
        "shares_change": "期末持股-数量变化",
        "shares_change_pct": "期末持股-数量变化比例",
        "change_type": "期末持股-持股变动",
        "market_value": "期末持股-流通市值",
        "notice_date": "公告日",
        "change_after_10d": "公告日后涨跌幅-10个交易日",
        "change_after_30d": "公告日后涨跌幅-30个交易日",
        "change_after_60d": "公告日后涨跌幅-60个交易日",
    },
    "free_change": {
        "holder_name": "股东名称",
        "holder_type": "股东类型",
        "total_holdings": "期末持股只数统计-总持有",
        "new_holdings": "期末持股只数统计-新进",
        "increased_holdings": "期末持股只数统计-增加",
        "unchanged_holdings": "期末持股只数统计-不变",
        "reduced_holdings": "期末持股只数统计-减少",
        "market_value": "流通市值统计",
        "stocks": "持有个股",
    },
    "free_statistics": {
        "holder_name": "股东名称",
        "holder_type": "股东类型",
        "statistics_count": "统计次数",
        "avg_change_10d": "公告日后涨幅统计-10个交易日-平均涨幅",
        "max_change_10d": "公告日后涨幅统计-10个交易日-最大涨幅",
        "min_change_10d": "公告日后涨幅统计-10个交易日-最小涨幅",
        "avg_change_30d": "公告日后涨幅统计-30个交易日-平均涨幅",
        "max_change_30d": "公告日后涨幅统计-30个交易日-最大涨幅",
        "min_change_30d": "公告日后涨幅统计-30个交易日-最小涨幅",
        "avg_change_60d": "公告日后涨幅统计-60个交易日-平均涨幅",
        "max_change_60d": "公告日后涨幅统计-60个交易日-最大涨幅",
        "min_change_60d": "公告日后涨幅统计-60个交易日-最小涨幅",
        "stocks": "持有个股",
    },
    "free_teamwork": {
        "holder_name": "股东名称",
        "holder_type": "股东类型",
        "co_holder_name": "协同股东名称",
        "co_holder_type": "协同股东类型",
        "cooperation_count": "协同次数",
        "stocks": "个股详情",
    },
    "meeting": {
        "code": "代码",
        "name": "简称",
        "meeting_title": "股东大会名称",
        "start_date": "召开开始日",
        "equity_record_date": "股权登记日",
        "onsite_record_date": "现场登记日",
        "web_start_date": "网络投票时间-开始日",
        "web_end_date": "网络投票时间-结束日",
        "decision_notice_date": "决议公告日",
        "notice_date": "公告日",
        "serial_number": "序列号",
        "proposal": "提案",
    },
    "executive_change": {
        "code": "代码",
        "name": "名称",
        "price": "最新价",
        "change_pct": "涨跌幅",
        "holder_name": "股东名称",
        "change_direction": "持股变动信息-增减",
        "shares_change_wan": "持股变动信息-变动数量",
        "shares_change_total_pct": "持股变动信息-占总股本比例",
        "shares_change_float_pct": "持股变动信息-占流通股比例",
        "shares_after_wan": "变动后持股情况-持股总数",
        "shares_after_total_pct": "变动后持股情况-占总股本比例",
        "float_shares_after_wan": "变动后持股情况-持流通股数",
        "float_shares_after_pct": "变动后持股情况-占流通股比例",
        "change_start_date": "变动开始日",
        "change_end_date": "变动截止日",
        "notice_date": "公告日",
    },
    "action_in_concert": {
        "code": "股票代码",
        "name": "股票简称",
        "acting_in_concert": "一致行动人",
        "holder_ranks": "股东排名",
        "shares": "持股数量",
        "holding_pct": "持股比例",
        "shares_change_pct": "持股数量变动",
        "industry": "行业",
        "notice_date": "公告日期",
    },
    "management_detail": {
        "date": "日期",
        "code": "代码",
        "name": "名称",
        "person": "变动人",
        "shares_change": "变动股数",
        "average_price": "成交均价",
        "amount": "变动金额",
        "reason": "变动原因",
        "change_pct": "变动比例",
        "shares_after": "变动后持股数",
        "share_type": "持股种类",
        "executive_name": "董监高人员姓名",
        "position": "职务",
        "relationship": "变动人与董监高的关系",
        "shares_before": "开始时持有",
        "shares_end": "结束后持有",
    },
    "management_person": {
        "date": "日期",
        "code": "代码",
        "name": "名称",
        "person": "变动人",
        "shares_change": "变动股数",
        "average_price": "成交均价",
        "amount": "变动金额",
        "reason": "变动原因",
        "change_pct": "变动比例",
        "shares_after": "变动后持股数",
        "share_type": "持股种类",
        "executive_name": "董监高人员姓名",
        "position": "职务",
        "relationship": "变动人与董监高的关系",
        "shares_before": "开始时持有",
        "shares_end": "结束后持有",
    },
}


def _dataset_record_dataframe(
    page: DataRecordPage,
    dataset: str,
    defaults: dict[str, dict[str, str]],
    columns: dict[str, str] | None,
) -> pd.DataFrame:
    try:
        naming = defaults[dataset]
    except KeyError:
        raise ValueError(f"不支持的 dataset：{dataset}") from None
    return _named_record_dataframe(page, naming, columns)


def to_institution_research_dataframe(
    page: DataRecordPage, dataset: str, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _dataset_record_dataframe(page, dataset, INSTITUTION_RESEARCH_COLUMNS_ZH, columns)


def to_fund_holdings_dataframe(
    page: DataRecordPage, dataset: str, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _dataset_record_dataframe(page, dataset, FUND_HOLDINGS_COLUMNS_ZH, columns)


def to_shareholder_behavior_dataframe(
    page: DataRecordPage, dataset: str, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    return _dataset_record_dataframe(page, dataset, SHAREHOLDER_BEHAVIOR_COLUMNS_ZH, columns)


def to_stock_valuation_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """转为完整中文列的 DataFrame，空结果保留列，自定义名称按领域字段覆盖。"""
    return _named_record_dataframe(page, STOCK_VALUATION_COLUMNS_ZH, columns)


def to_stock_dividend_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """转为完整中文列的 DataFrame，空结果保留列，自定义名称按领域字段覆盖。"""
    return _named_record_dataframe(page, STOCK_DIVIDEND_COLUMNS_ZH, columns)


def to_stock_repurchase_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """转为完整中文列的 DataFrame，空结果保留列，自定义名称按领域字段覆盖。"""
    return _named_record_dataframe(page, STOCK_REPURCHASE_COLUMNS_ZH, columns)


def to_stock_restricted_release_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """转为完整中文列的 DataFrame，空结果保留列，自定义名称按领域字段覆盖。"""
    return _named_record_dataframe(page, STOCK_RESTRICTED_RELEASE_COLUMNS_ZH, columns)


def to_stock_suspension_dataframe(
    page: DataRecordPage, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """转为完整中文列的 DataFrame，空结果保留列，自定义名称按领域字段覆盖。"""
    return _named_record_dataframe(page, STOCK_SUSPENSION_COLUMNS_ZH, columns)


def to_stock_notices_dataframe(
    page: ReportPage[StockNotice],
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """把公告页转为 上游常用风格的中文列。"""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - 环境依赖
        raise ImportError(
            "pandas 未安装：pip install emshare[pandas] 或 pip install pandas"
        ) from exc
    fields = ("code", "name", "title", "notice_type", "notice_date", "url")
    default_names = {
        "code": "代码",
        "name": "名称",
        "title": "公告标题",
        "notice_type": "公告类型",
        "notice_date": "公告日期",
        "url": "网址",
    }
    naming = {**default_names, **(columns or {})}
    rows = [{naming[field]: getattr(item, field) for field in fields} for item in page.items]
    return pd.DataFrame(rows, columns=[naming[field] for field in fields])  # type: ignore[no-any-return, unused-ignore]


STOCK_ACCOUNT_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "stock_account": {
        "statistics_month": "统计月份",
        "new_investors": "新增投资者数量（户）",
        "new_investors_qoq_pct": "新增投资者环比（%）",
        "new_investors_yoy_pct": "新增投资者同比（%）",
        "end_investors": "期末投资者数量（户）",
        "end_investors_a": "期末A股账户数（户）",
        "end_investors_b": "期末B股账户数（户）",
        "close_price": "上证指数收盘",
        "change_pct": "上证指数涨跌幅（%）",
        "total_market_cap": "沪深总市值（元）",
        "average_market_cap": "沪深户均市值（元）",
        "statistics_month_text": "统计月份文本",
    },
    "margin_account": {
        "statistics_date": "统计日期",
        "date_mark": "日期标记",
        "financing_balance": "融资余额（元）",
        "securities_balance": "融券余额（元）",
        "margin_balance": "融资融券余额（元）",
        "balance_ratio": "融资融券余额占流通市值（%）",
        "financing_buy_amount": "融资买入额（元）",
        "securities_sell_amount": "融券卖出额（元）",
        "margin_trade_amount": "融资融券交易额（元）",
        "trade_amount_ratio": "融资融券交易额占比（%）",
        "security_company_count": "证券公司数量（家）",
        "business_department_count": "营业部数量（家）",
        "individual_investor_count": "个人投资者数量（户）",
        "institution_investor_count": "机构投资者数量（户）",
        "trading_investor_count": "参与交易的投资者数量（户）",
        "margin_liability_investor_count": "有融资融券负债的投资者数量（户）",
        "fund_market_cap": "基金总市值（元）",
        "total_guarantee": "担保物总价值（元）",
        "average_guarantee_ratio": "平均维持担保比例（%）",
        "sci_close_price": "上证指数收盘",
        "sci_change_pct": "上证指数涨跌幅（%）",
        "substitution_cap": "补充担保物市值（元）",
    },
}


def to_stock_account_dataframe(
    page: DataRecordPage,
    dataset: str = "stock_account",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """股票账户 / 两融账户统计的完整中文列；按 dataset 选择列名映射。"""
    defaults = STOCK_ACCOUNT_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知账户数据类型：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


STOCK_COMMENT_MARKET_COLUMNS_ZH: dict[str, str] = {
    "security_inner_code": "内部代码",
    "code": "代码",
    "secucode": "证券代码",
    "trade_date": "交易日",
    "name": "名称",
    "superdeal_inflow": "超大单流入（元）",
    "superdeal_outflow": "超大单流出（元）",
    "prime_inflow": "主力净流入（元）",
    "close": "最新价（元）",
    "change_pct": "涨跌幅（%）",
    "trade_market_code": "交易市场代码",
    "turnover_rate": "换手率（%）",
    "prime_cost": "主力成本（元）",
    "pe_dynamic": "市盈率（动态）",
    "prime_cost_20d": "20日主力成本（元）",
    "prime_cost_60d": "60日主力成本（元）",
    "institution_participation_pct": "机构参与度（%）",
    "participation_type": "参与类型",
    "bigdeal_inflow": "大单流入（元）",
    "bigdeal_outflow": "大单流出（元）",
    "buy_superdeal_ratio": "买入超大单占比",
    "buy_bigdeal_ratio": "买入大单占比",
    "ratio": "主买占比",
    "ratio_3d": "3日主买占比",
    "ratio_50d": "50日主买占比",
    "total_score": "综合得分",
    "rank_change": "排名较昨日变动",
    "rank": "目前排名",
    "focus": "关注指数",
    "security_type_code": "证券类型代码",
    "listing_state": "上市状态",
}

STOCK_COMMENT_INSTITUTION_COLUMNS_ZH = {
    key: value for key, value in STOCK_COMMENT_MARKET_COLUMNS_ZH.items() if key != "listing_state"
}
STOCK_COMMENT_INSTITUTION_COLUMNS_ZH["participation_type_cn"] = "参与类型中文"

STOCK_COMMENT_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "market": STOCK_COMMENT_MARKET_COLUMNS_ZH,
    "desire": {
        "security_inner_code": "内部代码",
        "code": "代码",
        "trade_date": "交易日",
        "participation_wish": "参与意愿（%）",
        "participation_wish_5d": "5日平均参与意愿（%）",
        "participation_wish_change": "参与意愿变化（百分点）",
        "participation_wish_5d_change": "5日平均变化（百分点）",
    },
    "focus": {
        "secucode": "证券代码",
        "code": "代码",
        "name": "名称",
        "trade_date": "交易日",
        "market_focus": "关注指数",
        "market_focus_rank": "关注指数排名",
        "total_market": "全市场股票数",
        "market_focus_change": "排名变化",
        "close": "最新价（元）",
    },
    "score": {
        "secucode": "证券代码",
        "code": "代码",
        "name": "名称",
        "diagnose_date": "诊断日期",
        "close": "收盘价（元）",
        "total_score": "评分",
    },
    "institution": STOCK_COMMENT_INSTITUTION_COLUMNS_ZH,
}


def to_stock_comment_dataframe(
    page: DataRecordPage,
    dataset: str = "market",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """千股千评五个 dataset 的完整中文列；机构参与度统一为百分数。"""
    defaults = STOCK_COMMENT_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知千股千评数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


STOCK_HOT_RANK_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "rank": {
        "rank": "当前排名",
        "code": "代码",
        "name": "名称",
        "price": "最新价（元）",
        "change_pct": "涨跌幅（%）",
        "change_amount": "涨跌额（元）",
    },
    "up": {
        "up_rank": "飙升排名",
        "rank": "当前排名",
        "rank_change": "排名较昨日变动",
        "code": "代码",
        "name": "名称",
        "price": "最新价（元）",
        "change_pct": "涨跌幅（%）",
        "change_amount": "涨跌额（元）",
    },
    "history": {"calc_date": "日期", "rank": "排名", "code": "代码"},
    "profile": {
        "calc_time": "时间",
        "code": "代码",
        "fan_count": "粉丝数",
        "new_fan_ratio_pct": "新晋粉丝占比（%）",
        "new_fan_change_pct": "新晋粉丝变化（百分点）",
        "loyal_fan_ratio_pct": "铁杆粉丝占比（%）",
        "loyal_fan_change_pct": "铁杆粉丝变化（百分点）",
    },
    "realtime": {"calc_time": "时间", "rank": "排名"},
    "latest": {
        "market_type": "市场类型",
        "market_all_count": "全市场股票数",
        "calc_time": "计算时间",
        "inner_code": "内部代码",
        "code": "证券代码",
        "rank": "当前排名",
        "rank_change": "排名变化",
        "history_rank_change": "历史排名变化",
        "history_rank_change_rank": "历史排名变化名次",
        "flag": "标记",
    },
    "relate": {
        "calc_time": "计算时间",
        "code": "股票代码",
        "related_code": "相关股票代码",
        "related_rate_pct": "相关度（%）",
    },
    "keyword": {
        "calc_time": "计算时间",
        "code": "股票代码",
        "concept_name": "概念名称",
        "concept_id": "概念代码",
        "hit_count": "热度",
    },
}


def to_stock_hot_rank_dataframe(
    page: DataRecordPage,
    dataset: str = "rank",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """个股人气榜八个 dataset 的完整中文列。"""
    defaults = STOCK_HOT_RANK_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知人气榜数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


HK_HOT_RANK_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "rank": {
        "rank": "当前排名",
        "code": "代码",
        "name": "名称",
        "price": "最新价（港元）",
        "change_pct": "涨跌幅（%）",
        "change_amount": "涨跌额（港元）",
    },
    "history": {"calc_date": "日期", "rank": "排名", "code": "代码"},
    "realtime": {"calc_time": "时间", "rank": "排名"},
    "latest": {
        "market_type": "市场类型",
        "market_all_count": "全市场股票数",
        "calc_time": "计算时间",
        "inner_code": "内部代码",
        "code": "证券代码",
        "rank": "当前排名",
        "rank_change": "排名变化",
        "history_rank_change": "历史排名变化",
        "history_rank_change_rank": "历史排名变化名次",
        "flag": "标记",
    },
}


def to_hk_hot_rank_dataframe(
    page: DataRecordPage,
    dataset: str = "rank",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """港股人气榜四个 dataset 的完整中文列。"""
    defaults = HK_HOT_RANK_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知港股人气榜数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


HK_PROFILE_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "security": {
        "secucode": "证券代码",
        "code": "代码",
        "name": "名称",
        "security_type": "证券类型",
        "listing_date": "上市日期",
        "isin_code": "ISIN",
        "board": "板块",
        "trade_unit": "每手股数",
        "trade_market": "交易所",
        "sh_connect": "是否沪港通标的",
        "sz_connect": "是否深港通标的",
        "par_value": "每股面值",
        "issue_price": "发行价",
        "issue_num": "发行量（股）",
        "year_settle_day": "年结日",
    },
    "company": {
        "secucode": "证券代码",
        "code": "代码",
        "org_name": "公司名称",
        "org_en_abbr": "英文名称",
        "belong_industry": "所属行业",
        "found_date": "成立日期",
        "chairman": "董事长",
        "secretary": "公司秘书",
        "account_firm": "核数师",
        "reg_address": "注册地址",
        "address": "办公地址",
        "year_settle_day": "年结日",
        "emp_num": "员工人数",
        "org_tel": "联系电话",
        "org_fax": "传真",
        "org_email": "E-MAIL",
        "org_web": "公司网址",
        "org_profile": "公司介绍",
        "reg_place": "注册地",
    },
    "dividend": {
        "code": "代码",
        "update_date": "最新公告日期",
        "report_type": "分配类型",
        "year": "财政年度",
        "plan_explain": "分红方案",
        "ex_dividend_date": "除净日",
        "transfer_end_date": "截至过户日",
        "dividend_date": "发放日",
    },
    "indicator": {
        "org_code": "机构代码",
        "secucode": "证券代码",
        "code": "代码",
        "name": "名称",
        "security_inner_code": "内部代码",
        "report_date": "报告期",
        "basic_eps": "基本每股收益（报告期币种/股）",
        "per_netcash_operate": "每股经营现金流（报告期币种/股）",
        "bps": "每股净资产（报告期币种/股）",
        "bps_nediluted": "每股净资产（摊薄，报告期币种/股）",
        "authorized_shares": "法定股本（股）",
        "per_shares": "每手股数",
        "issued_common_shares": "已发行股本（股）",
        "hk_common_shares": "已发行股本-H股（股）",
        "total_market_cap": "总市值（港元）",
        "hk_market_cap": "港股市值（港元）",
        "operate_income": "营业总收入（报告期币种）",
        "operate_income_sq": "营业总收入（单季，报告期币种）",
        "operate_income_qoq": "营业总收入滚动环比（%）",
        "operate_income_qoq_sq": "营业总收入单季滚动环比（%）",
        "holder_profit": "净利润（报告期币种）",
        "holder_profit_sq": "净利润（单季，报告期币种）",
        "holder_profit_qoq": "净利润滚动环比（%）",
        "holder_profit_qoq_sq": "净利润单季滚动环比（%）",
        "pe_ttm": "市盈率TTM",
        "pe_ttm_sq": "市盈率TTM（单季）",
        "pb_ttm": "市净率TTM",
        "pb_ttm_sq": "市净率TTM（单季）",
        "net_profit_ratio": "销售净利率（%）",
        "net_profit_ratio_sq": "销售净利率（单季，%）",
        "roe_avg": "股东权益回报率（%）",
        "roe_avg_sq": "股东权益回报率（单季，%）",
        "roa": "总资产回报率（%）",
        "roa_sq": "总资产回报率（单季，%）",
        "dividend_ttm": "每股股息TTM（港元）",
        "dividend_lfy": "每股股息LFY（港元）",
        "divi_ratio": "派息比率（%）",
        "dividend_rate": "股息率TTM（%）",
        "is_cny_code": "上游币种标记",
        "currency": "财报币种",
    },
}


def to_hk_profile_dataframe(
    page: DataRecordPage,
    dataset: str = "security",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """港股资料与最新指标四个 dataset 的完整中文列。"""
    defaults = HK_PROFILE_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知港股资料数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


HK_COMPARISON_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "growth": {
        "secucode": "目标证券代码",
        "code": "目标代码",
        "peer_code": "对比代码",
        "peer_secucode": "对比证券代码",
        "peer_name": "对比名称",
        "report_date": "报告期",
        "type_id": "行业类型ID",
        "type_type": "行业类型",
        "industry_name": "行业名称",
        "industry_name_en": "行业英文名",
        "eps_yoy": "基本每股收益同比增长率（%）",
        "eps_yoy_rank": "基本每股收益同比增长率排名",
        "revenue_yoy": "营业收入同比增长率（%）",
        "revenue_yoy_rank": "营业收入同比增长率排名",
        "operating_profit_yoy": "营业利润同比增长率（%）",
        "operating_profit_yoy_rank": "营业利润同比增长率排名",
        "total_asset_yoy": "总资产同比增长率（%）",
        "total_asset_yoy_rank": "总资产同比增长率排名",
    },
    "valuation": {
        "secucode": "目标证券代码",
        "code": "目标代码",
        "peer_code": "对比代码",
        "peer_secucode": "对比证券代码",
        "peer_name": "对比名称",
        "report_date": "估值日期",
        "type_id": "行业类型ID",
        "type_type": "行业类型",
        "industry_name": "行业名称",
        "industry_name_en": "行业英文名",
        "pe_ttm": "市盈率TTM（倍）",
        "pe_ttm_rank": "市盈率TTM排名",
        "pe_lyr": "市盈率LYR（倍）",
        "pe_lyr_rank": "市盈率LYR排名",
        "pb_mrq": "市净率MRQ（倍）",
        "pb_mrq_rank": "市净率MRQ排名",
        "pb_lyr": "市净率LYR（倍）",
        "pb_lyr_rank": "市净率LYR排名",
        "ps_ttm": "市销率TTM（倍）",
        "ps_ttm_rank": "市销率TTM排名",
        "ps_lyr": "市销率LYR（倍）",
        "ps_lyr_rank": "市销率LYR排名",
        "pce_ttm": "市现率TTM（倍）",
        "pce_ttm_rank": "市现率TTM排名",
        "pce_lyr": "市现率LYR（倍）",
        "pce_lyr_rank": "市现率LYR排名",
    },
    "scale": {
        "secucode": "目标证券代码",
        "code": "目标代码",
        "peer_code": "对比代码",
        "peer_secucode": "对比证券代码",
        "peer_name": "对比名称",
        "report_date": "最新标准报告期",
        "type_id": "行业类型ID",
        "type_type": "行业类型",
        "industry_name": "行业名称",
        "industry_name_en": "行业英文名",
        "hk_market_value": "港股口径市值",
        "hk_market_value_rank": "港股口径市值排名",
        "total_market_cap": "总市值",
        "total_market_cap_rank": "总市值排名",
        "operate_income": "营业总收入",
        "operate_income_rank": "营业总收入排名",
        "net_profit": "净利润",
        "net_profit_rank": "净利润排名",
    },
}


def to_hk_comparison_dataframe(
    page: DataRecordPage,
    dataset: str = "growth",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """港股同行比较三个 dataset 的完整中文列。"""
    defaults = HK_COMPARISON_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知港股同行比较数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


_HK_FINANCIAL_INDICATOR_COLUMNS_ZH: dict[str, str] = {
    "secucode": "证券代码",
    "code": "股票代码",
    "name": "股票简称",
    "org_code": "机构代码",
    "report_date": "报告期",
    "date_type_code": "报告期类型代码",
    "per_netcash_operate": "每股经营现金流（报告期币种/股）",
    "per_oi": "每股营业收入（报告期币种/股）",
    "bps": "每股净资产（报告期币种/股）",
    "basic_eps": "基本每股收益（报告期币种/股）",
    "diluted_eps": "稀释每股收益（报告期币种/股）",
    "operate_income": "营业总收入（报告期币种）",
    "operate_income_yoy": "营业总收入同比增长（%）",
    "gross_profit": "毛利润（报告期币种）",
    "gross_profit_yoy": "毛利润同比增长（%）",
    "holder_profit": "归母净利润（报告期币种）",
    "holder_profit_yoy": "归母净利润同比增长（%）",
    "gross_profit_ratio": "毛利率（%）",
    "eps_ttm": "每股收益TTM（报告期币种/股）",
    "operate_income_qoq": "营业总收入滚动环比（%）",
    "net_profit_ratio": "销售净利率（%）",
    "roe_avg": "平均净资产收益率（%）",
    "gross_profit_qoq": "毛利润滚动环比（%）",
    "roa": "总资产净利率（%）",
    "holder_profit_qoq": "归母净利润滚动环比（%）",
    "roe_yearly": "年化净资产收益率（%）",
    "roic_yearly": "年化投资回报率（%）",
    "tax_ebt": "所得税/利润总额（%）",
    "ocf_sales": "经营现金流/营业收入（%）",
    "debt_asset_ratio": "资产负债率（%）",
    "current_ratio": "流动比率（倍）",
    "currentdebt_debt": "流动负债/总负债（%）",
    "start_date": "报告开始日期",
    "fiscal_year": "财年截止日",
    "currency": "财报币种",
    "is_cny_code": "上游币种标记",
}

HK_FINANCIAL_INDICATOR_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "annual": _HK_FINANCIAL_INDICATOR_COLUMNS_ZH,
    "period": _HK_FINANCIAL_INDICATOR_COLUMNS_ZH,
}


def to_hk_financial_indicator_dataframe(
    page: DataRecordPage,
    dataset: str = "annual",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """港股历史主要指标年度 / 报告期 dataset 的完整中文列。"""
    defaults = HK_FINANCIAL_INDICATOR_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知港股历史指标数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


_HK_BALANCE_COLUMNS_ZH: dict[str, str] = {
    "secucode": "证券代码",
    "code": "股票代码",
    "name": "股票简称",
    "org_code": "机构代码",
    "report_date": "报告期",
    "date_type_code": "报告期类型代码",
    "fiscal_year": "财年截止日",
    "std_item_code": "项目代码",
    "std_item_name": "项目名称",
    "amount": "金额（报告期币种）",
    "std_report_date": "标准报告期",
}

_HK_FLOW_COLUMNS_ZH: dict[str, str] = {
    "secucode": "证券代码",
    "code": "股票代码",
    "name": "股票简称",
    "org_code": "机构代码",
    "report_date": "报告期",
    "date_type_code": "报告期类型代码",
    "fiscal_year": "财年截止日",
    "start_date": "报告开始日期",
    "std_item_code": "项目代码",
    "std_item_name": "项目名称",
    "amount": "金额（报告期币种）",
}

HK_FINANCIAL_REPORT_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "balance_annual": _HK_BALANCE_COLUMNS_ZH,
    "balance_period": _HK_BALANCE_COLUMNS_ZH,
    "income_annual": _HK_FLOW_COLUMNS_ZH,
    "income_period": _HK_FLOW_COLUMNS_ZH,
    "cashflow_annual": _HK_FLOW_COLUMNS_ZH,
    "cashflow_period": _HK_FLOW_COLUMNS_ZH,
}


def to_hk_financial_report_dataframe(
    page: DataRecordPage,
    dataset: str = "balance_annual",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """港股三表六个 dataset 的完整中文列。"""
    defaults = HK_FINANCIAL_REPORT_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知港股三表数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


STOCK_NEWS_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "breakfast": {
        "code": "资讯代码",
        "published_at": "发布时间",
        "title": "标题",
        "summary": "摘要",
        "media_name": "媒体名称",
        "url": "链接",
    },
    "global": {
        "code": "资讯代码",
        "published_at": "发布时间",
        "title": "标题",
        "summary": "摘要",
        "stock_list": "关联证券",
    },
    "stock": {
        "code": "资讯代码",
        "published_at": "发布时间",
        "title": "标题",
        "content": "正文",
        "media_name": "媒体名称",
        "url": "链接",
    },
}


def to_stock_news_dataframe(
    page: DataRecordPage,
    dataset: str = "breakfast",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """资讯三个 dataset 的完整中文列。"""
    defaults = STOCK_NEWS_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知资讯数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


STOCK_ANALYST_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "rank": {
        "analyst_id": "分析师ID",
        "analyst_name": "分析师名称",
        "update_date": "更新日期",
        "year": "年度",
        "org_name": "机构名称",
        "org_code": "机构代码",
        "index_value": "指数值",
        "year_yield": "年度收益率（%）",
        "yield_3m": "3月收益率（%）",
        "yield_6m": "6月收益率（%）",
        "yield_12m": "12月收益率（%）",
        "stock_count": "证券数量",
        "latest_stock_name": "最新跟踪证券",
        "secucode": "证券代码",
        "latest_stock_code": "最新证券代码",
        "newest_stock_rating": "最新评级",
        "industry_code": "行业代码",
        "industry_name": "行业名称",
    },
    "latest": {
        "rating_date": "评级日期",
        "trade_market_code": "交易市场代码",
        "analyst_id": "分析师ID",
        "analyst_name": "分析师名称",
        "trade_date": "交易日",
        "stock_code": "股票代码",
        "secucode": "证券代码",
        "stock_name": "股票名称",
        "change_date": "变更日期",
        "rating_name": "评级名称",
        "close_forward_adjprice": "成交价格（前复权）",
        "new_price": "最新价格",
        "current_change_pct": "阶段涨跌幅（%）",
    },
    "history": {
        "trade_market_code": "交易市场代码",
        "analyst_id": "分析师ID",
        "analyst_name": "分析师名称",
        "stock_code": "股票代码",
        "secucode": "证券代码",
        "stock_name": "股票名称",
        "change_date": "变更日期",
        "bfchange_date": "变更前日期",
        "rating_name": "评级名称",
        "reason": "变更原因",
        "change_rate": "变更涨跌幅（%）",
    },
    "index": {
        "analyst_id": "分析师ID",
        "analyst_name": "分析师名称",
        "org_code": "机构代码",
        "org_name": "机构名称",
        "index_pvalue": "指数基准值",
        "index_value": "指数值",
        "trade_date": "交易日",
        "update_date": "更新日期",
        "index_hvalue": "指数高值",
        "index_change": "指数变化",
        "index_change_pct": "指数涨跌幅（%）",
    },
}


def to_stock_analyst_dataframe(
    page: DataRecordPage,
    dataset: str = "rank",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """分析师四个 dataset 的完整中文列。"""
    defaults = STOCK_ANALYST_COLUMNS_ZH.get(dataset)
    if defaults is None:
        raise ValueError(f"未知分析师数据集：{dataset}")
    return _named_record_dataframe(page, defaults, columns)


STOCK_HSGT_FUND_MIN_COLUMNS_ZH: dict[str, dict[str, str]] = {
    "north": {
        "date": "日期",
        "time": "时间",
        "sh_connect": "沪股通净流入（元）",
        "sz_connect": "深股通净流入（元）",
        "total": "北向资金净流入（元）",
    },
    "south": {
        "date": "日期",
        "time": "时间",
        "sh_connect": "港股通（沪）净流入（元）",
        "sz_connect": "港股通（深）净流入（元）",
        "total": "南向资金净流入（元）",
    },
}
_HSGT_FUND_MIN_FIELDS = ("date", "time", "sh_connect", "sz_connect", "total")


def to_stock_hsgt_fund_min_dataframe(
    series: HsgtFundMinSeries,
    market: str = "south",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """沪深港通资金分时的完整中文列；北向 / 南向使用不同列名。"""
    naming = {**STOCK_HSGT_FUND_MIN_COLUMNS_ZH[market], **(columns or {})}
    return _records_frame(series.items, naming, _HSGT_FUND_MIN_FIELDS)


STOCK_INTRADAY_COLUMNS_ZH: dict[str, str] = {
    "time": "时间",
    "price": "成交价",
    "volume": "成交量（手）",
    "trades": "笔数",
    "direction": "买卖盘性质",
}
_INTRADAY_FIELDS = tuple(STOCK_INTRADAY_COLUMNS_ZH)


def to_stock_intraday_dataframe(
    series: IntradaySeries, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """当日逐笔成交的完整中文列，空结果保留列头。"""
    naming = {**STOCK_INTRADAY_COLUMNS_ZH, **(columns or {})}
    return _records_frame(series.items, naming, _INTRADAY_FIELDS)


STOCK_CYQ_COLUMNS_ZH: dict[str, str] = {
    "date": "日期",
    "benefit_part": "获利比例",
    "average_cost": "平均成本",
    "cost_90_low": "90%成本下界",
    "cost_90_high": "90%成本上界",
    "concentration_90": "90%集中度",
    "cost_70_low": "70%成本下界",
    "cost_70_high": "70%成本上界",
    "concentration_70": "70%集中度",
}
_CYQ_FIELDS = tuple(STOCK_CYQ_COLUMNS_ZH)


def to_stock_cyq_dataframe(
    series: ChipDistributionSeries, columns: dict[str, str] | None = None
) -> pd.DataFrame:
    """筹码分布的完整中文列，空结果保留列头。"""
    naming = {**STOCK_CYQ_COLUMNS_ZH, **(columns or {})}
    return _records_frame(series.items, naming, _CYQ_FIELDS)


STOCK_AB_COMPARISON_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "b_code": "B股代码",
    "b_name": "B股名称",
    "b_price": "最新价B",
    "b_change_pct": "涨跌幅B（%）",
    "a_code": "A股代码",
    "a_name": "A股名称",
    "a_price": "最新价A（元）",
    "a_change_pct": "涨跌幅A（%）",
    "a_change": "涨跌额A（元）",
    "ratio": "比价",
}


def to_stock_ab_comparison_dataframe(
    page: DataRecordPage,
    dataset: str = "all",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """全部 AB 股比价完整中文列；B 股最新价币种随沪/深 B 变化。"""
    if dataset != "all":
        raise ValueError(f"未知 AB 股比价数据集：{dataset!r}")
    return _named_record_dataframe(page, STOCK_AB_COMPARISON_COLUMNS_ZH, columns)


STOCK_AH_SPOT_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "h_name": "H股名称",
    "h_code": "H股代码",
    "h_price_hkd": "最新价-HKD",
    "h_change_pct": "H股-涨跌幅（%）",
    "h_change_hkd": "H股-涨跌额（HKD）",
    "a_code": "A股代码",
    "a_name": "A股名称",
    "a_price_rmb": "最新价-RMB",
    "a_change_pct": "A股-涨跌幅（%）",
    "ratio": "比价",
    "premium_pct": "溢价（%）",
}


def to_stock_ah_spot_dataframe(
    page: DataRecordPage,
    dataset: str = "all",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """全部 AH 股比价完整中文列；H 股港元、A 股人民币。"""
    if dataset != "all":
        raise ValueError(f"未知 AH 股比价数据集：{dataset!r}")
    return _named_record_dataframe(page, STOCK_AH_SPOT_COLUMNS_ZH, columns)


STOCK_B_SPOT_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change_pct": "涨跌幅（%）",
    "change": "涨跌额",
    "volume": "成交量（手）",
    "turnover": "成交额",
    "amplitude": "振幅（%）",
    "high": "最高",
    "low": "最低",
    "open": "今开",
    "pre_close": "昨收",
    "volume_ratio": "量比",
    "turnover_rate": "换手率（%）",
    "pe_dynamic": "市盈率-动态",
    "pb": "市净率",
    "total_market_cap": "总市值",
    "float_market_cap": "流通市值",
    "change_speed": "涨速（%）",
    "change_5m": "5分钟涨跌（%）",
    "change_60d": "60日涨跌幅（%）",
    "change_ytd": "年初至今涨跌幅（%）",
}


def to_stock_b_spot_dataframe(
    page: DataRecordPage,
    dataset: str = "all",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """沪深 B 股实时行情完整中文列；价格类币种随沪/深 B 变化。"""
    if dataset != "all":
        raise ValueError(f"未知 B 股行情数据集：{dataset!r}")
    return _named_record_dataframe(page, STOCK_B_SPOT_COLUMNS_ZH, columns)


STOCK_A_STOP_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "code": "代码",
    "name": "名称",
    "price": "最新价",
    "change_pct": "涨跌幅（%）",
    "change": "涨跌额",
    "volume": "成交量（手）",
    "turnover": "成交额",
    "amplitude": "振幅（%）",
    "high": "最高",
    "low": "最低",
    "open": "今开",
    "pre_close": "昨收",
    "volume_ratio": "量比",
    "turnover_rate": "换手率（%）",
    "pe_dynamic": "市盈率-动态",
    "pb": "市净率",
}


def to_stock_a_stop_dataframe(
    page: DataRecordPage,
    dataset: str = "all",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """两网及退市当前板块行情完整中文列。"""
    if dataset != "all":
        raise ValueError(f"未知两网及退市行情数据集：{dataset!r}")
    return _named_record_dataframe(page, STOCK_A_STOP_COLUMNS_ZH, columns)


US_STOCK_KLINE_COLUMNS_ZH: dict[str, str] = {
    "date": "日期",
    "open": "开盘（美元）",
    "close": "收盘（美元）",
    "high": "最高（美元）",
    "low": "最低（美元）",
    "volume": "成交量（股）",
    "amount": "成交额（美元）",
    "amplitude": "振幅（%）",
    "change_pct": "涨跌幅（%）",
    "change": "涨跌额（美元）",
    "turnover_rate": "换手率（%）",
}
_US_STOCK_KLINE_ORDER = tuple(US_STOCK_KLINE_COLUMNS_ZH)


def to_us_stock_kline_dataframe(
    series: UsKlineSeries,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """美股 K 线完整中文列（美元/股口径），空序列保留列头。"""
    naming = _column_names(US_STOCK_KLINE_COLUMNS_ZH, columns)
    return _records_frame(series.items, naming, _US_STOCK_KLINE_ORDER)


US_STOCK_MIN_COLUMNS_ZH: dict[str, str] = {
    "time": "时间（北京时间）",
    "open": "开盘（美元）",
    "close": "收盘（美元）",
    "high": "最高（美元）",
    "low": "最低（美元）",
    "volume": "成交量（股）",
    "amount": "成交额（美元）",
    "price": "最新价（美元）",
}
_US_STOCK_MIN_ORDER = tuple(US_STOCK_MIN_COLUMNS_ZH)


def to_us_stock_min_dataframe(
    series: UsMinuteSeries,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """美股最近窗口分钟完整中文列（北京时间、美元、股），空序列保留列头。"""
    naming = _column_names(US_STOCK_MIN_COLUMNS_ZH, columns)
    return _records_frame(series.items, naming, _US_STOCK_MIN_ORDER)


US_FINANCIAL_INDICATOR_COLUMNS_ZH: dict[str, str] = {
    "secucode": "证券代码（SECUCODE）",
    "code": "股票代码",
    "name": "股票简称",
    "org_code": "机构代码",
    "inner_code": "证券内部代码",
    "accounting_standard": "会计准则",
    "accounting_standard_code": "会计准则代码",
    "notice_date": "公告日期",
    "start_date": "报告起始日",
    "report_date": "报告期",
    "std_report_date": "标准报告期",
    "fiscal_year": "财年截止日",
    "currency": "报表币种",
    "currency_code": "币种代码",
    "date_type": "报告类型",
    "date_type_code": "报告类型代码",
    "report_type": "报告期标签",
    "report_data_type": "报告期说明",
    "orgtype": "公司类型",
    "operate_income": "营业总收入（美元）",
    "operate_income_yoy": "营业总收入同比（%）",
    "gross_profit": "毛利润（美元）",
    "gross_profit_yoy": "毛利润同比（%）",
    "gross_profit_ratio": "毛利率（%）",
    "net_profit_ratio": "净利率（%）",
    "accounts_rece_tr": "应收账款周转率（次）",
    "inventory_tr": "存货周转率（次）",
    "total_assets_tr": "总资产周转率（次）",
    "accounts_rece_tdays": "应收账款周转天数（天）",
    "inventory_tdays": "存货周转天数（天）",
    "total_assets_tdays": "总资产周转天数（天）",
    "roe_avg": "平均净资产收益率（%）",
    "roe_avg_yoy": "平均净资产收益率同比（%）",
    "current_ratio": "流动比率（倍）",
    "speed_ratio": "速动比率（倍）",
    "ocf_liqdebt": "经营现金流/流动负债（倍）",
    "debt_asset_ratio": "资产负债率（%）",
    "debt_asset_ratio_yoy": "资产负债率同比（%）",
    "current_ratio_yoy": "流动比率同比（%）",
    "speed_ratio_yoy": "速动比率同比（%）",
    "gross_profit_ratio_yoy": "毛利率同比（%）",
    "net_profit_ratio_yoy": "净利率同比（%）",
    "total_income": "总收入（美元）",
    "total_income_yoy": "总收入同比（%）",
    "premium_income": "保费收入（美元）",
    "premium_income_yoy": "保费收入同比（%）",
    "payout_ratio": "PAYOUT_RATIO（上游原值）",
    "capital_ratio": "CAPITIAL_RATIO（上游原值）",
    "roe": "净资产收益率（%）",
    "roe_yoy": "净资产收益率同比（%）",
    "debt_ratio": "负债率（%）",
    "debt_ratio_yoy": "负债率同比（%）",
    "parent_holder_netprofit": "归母净利润（美元）",
    "parent_holder_netprofit_yoy": "归母净利润同比（%）",
    "basic_eps": "基本每股收益（美元）",
    "basic_eps_yoy": "基本每股收益同比（%）",
    "diluted_eps": "稀释每股收益（美元）",
    "roa": "总资产收益率（%）",
    "roa_yoy": "总资产收益率同比（%）",
    "equity_ratio": "股东权益比率（%）",
}


def to_us_financial_indicator_dataframe(
    page: DataRecordPage,
    dataset: str = "annual",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """美股历史主要指标完整中文列（60 列，普通与下划线 ticker 合并并集）。"""
    if dataset not in {"annual", "single", "cumulative"}:
        raise ValueError(f"未知美股财务指标数据集：{dataset!r}")
    return _named_record_dataframe(page, US_FINANCIAL_INDICATOR_COLUMNS_ZH, columns)


US_FINANCIAL_REPORT_COLUMNS_ZH: dict[str, str] = {
    "secucode": "证券代码（SECUCODE）",
    "code": "股票代码",
    "name": "股票简称",
    "report_date": "报告期",
    "report_type": "报告类型",
    "report": "报告期标签",
    "std_item_code": "项目代码",
    "amount": "金额（报表币种）",
    "item_name": "项目名称",
}

US_FINANCIAL_REPORT_DATASETS = frozenset(
    {
        "balance_annual",
        "balance_single",
        "balance_cumulative",
        "income_annual",
        "income_single",
        "income_cumulative",
        "cashflow_annual",
        "cashflow_single",
        "cashflow_cumulative",
    }
)


def to_us_financial_report_dataframe(
    page: DataRecordPage,
    dataset: str = "balance_annual",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """美股三表完整中文列（9 列）；金额单位随报表币种变化并在列名标注。"""
    if dataset not in US_FINANCIAL_REPORT_DATASETS:
        raise ValueError(f"未知美股三表数据集：{dataset!r}")
    return _named_record_dataframe(page, US_FINANCIAL_REPORT_COLUMNS_ZH, columns)


US_STOCK_SPOT_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "name": "名称",
    "price": "最新价（美元）",
    "change": "涨跌额（美元）",
    "change_pct": "涨跌幅（%）",
    "open": "开盘价（美元）",
    "high": "最高价（美元）",
    "low": "最低价（美元）",
    "pre_close": "昨收价（美元）",
    "total_market_cap": "总市值（美元）",
    "pe": "市盈率（倍）",
    "volume": "成交量（股）",
    "turnover": "成交额（美元）",
    "amplitude": "振幅（%）",
    "turnover_rate": "换手率（%）",
    "code": "代码（secid）",
}


def to_us_stock_spot_dataframe(
    page: DataRecordPage,
    dataset: str = "all",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """美股全市场 16 列完整中文列；代码为 f13.f12，美元计价、成交量股。"""
    if dataset != "all":
        raise ValueError(f"未知美股全市场数据集：{dataset!r}")
    return _named_record_dataframe(page, US_STOCK_SPOT_COLUMNS_ZH, columns)


US_FAMOUS_SPOT_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "name": "名称",
    "price": "最新价（美元）",
    "change": "涨跌额（美元）",
    "change_pct": "涨跌幅（%）",
    "open": "开盘价（美元）",
    "high": "最高价（美元）",
    "low": "最低价（美元）",
    "pre_close": "昨收价（美元）",
    "total_market_cap": "总市值（美元）",
    "pe": "市盈率（倍）",
    "code": "代码（secid）",
}


def to_us_famous_spot_dataframe(
    page: DataRecordPage,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """知名美股 12 列完整中文列；六类均保留代码与市值口径。"""
    return _named_record_dataframe(page, US_FAMOUS_SPOT_COLUMNS_ZH, columns)


US_PINK_SPOT_COLUMNS_ZH: dict[str, str] = {
    "sequence": "序号",
    "name": "名称",
    "price": "最新价（美元）",
    "change": "涨跌额（美元）",
    "change_pct": "涨跌幅（%）",
    "open": "开盘价（美元）",
    "high": "最高价（美元）",
    "low": "最低价（美元）",
    "pre_close": "昨收价（美元）",
    "total_market_cap": "总市值（美元）",
    "pe": "市盈率（倍）",
    "code": "代码（secid）",
}


def to_us_pink_spot_dataframe(
    page: DataRecordPage,
    dataset: str = "all",
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    """粉单市场 12 列完整中文列；fltt=1 缩放已在映射层还原。"""
    if dataset != "all":
        raise ValueError(f"未知美股粉单数据集：{dataset!r}")
    return _named_record_dataframe(page, US_PINK_SPOT_COLUMNS_ZH, columns)
