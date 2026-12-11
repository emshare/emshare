"""沪深港通持股与资金流（东方财富数据中心）。

每日持股未给日期时只取最近披露交易日，避免默认拉取全部历史。

目标地址：https://data.eastmoney.com/hsgt/ https://data.eastmoney.com/hsgtcg/
字段样本：tests/fixtures/eastmoney/unified_reports_comprehensive.json（connect_* 案例）
限量：汇总每页 2000 条，每日持股每页 1000 条，其他每页 500 条；自动翻完全部页
最近人工校验：2026-12-04
"""

from dataclasses import replace

from em.channels.eastmoney.datacenter import (
    Column,
    between,
    date_span,
    day,
    number,
    record_request,
    required_text,
    safe_value,
    text,
    validate_optional_text,
    validate_required_text,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockConnectQuery

_FLOW_FIELDS = (
    Column("trade_date", "TRADE_DATE", day),
    Column("mutual_type", "MUTUAL_TYPE"),
    Column("net_buy", "NET_DEAL_AMT", number),
    Column("fund_inflow", "FUND_INFLOW", number),
    Column("quota_balance", "QUOTA_BALANCE", number),
    Column("accumulated_net_buy", "ACCUM_DEAL_AMT", number),
    Column("buy_amount", "BUY_AMT", number),
    Column("sell_amount", "SELL_AMT", number),
    Column("leader_code", "LEAD_STOCKS_CODE", text),
    Column("leader_name", "LEAD_STOCKS_NAME", text),
    Column("leader_change_pct", "LS_CHANGE_RATE", number),
    Column("index_close", "INDEX_CLOSE_PRICE", number),
    Column("index_change_pct", "INDEX_CHANGE_RATE", number),
    Column("holding_market_value", "HOLD_MARKET_CAP", number),
)

_FLOW_SUMMARY_FIELDS = (
    Column("trade_date", "TRADE_DATE", day),
    Column("type_name", "MUTUAL_TYPE_NAME"),
    Column("board_type", "BOARD_TYPE"),
    Column("fund_direction", "FUNDS_DIRECTION"),
    Column("index_name", "INDEX_NAME"),
    Column("status", "status", number),
    Column("net_buy", "netBuyAmt", number),
    Column("fund_inflow", "dayNetAmtIn", number),
    Column("quota_balance", "dayAmtRemain", number),
    Column("quota_threshold", "dayAmtThreshold", number),
    Column("up_count", "f104", number),
    Column("down_count", "f105", number),
    Column("flat_count", "f106", number),
    Column("index_change_pct", "INDEX_f3", number),
)

_HOLDING_FIELDS = (
    Column("trade_date", "TRADE_DATE", day),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME", text),
    Column("close", "CLOSE_PRICE", number),
    Column("change_pct", "CHANGE_RATE", number),
    Column("shares", "HOLD_SHARES", number),
    Column("market_value", "HOLD_MARKET_CAP", number),
    Column("shares_pct", "HOLD_SHARES_RATIO", number),
    Column("market_value_change_1d", "HOLD_MARKETCAP_CHG1", number),
    Column("market_value_change_5d", "HOLD_MARKETCAP_CHG5", number),
    Column("market_value_change_10d", "HOLD_MARKETCAP_CHG10", number),
)

_INSTITUTION_FIELDS = (
    Column("trade_date", "HOLD_DATE", day),
    Column("institution", "ORG_NAME", text),
    Column("stock_count", "HOLD_NUM", number),
    Column("market_value", "HOLD_MARKET_CAP", number),
    Column("market_value_change_1d", "HOLD_MARKET_CAPONE", number),
    Column("market_value_change_5d", "HOLD_MARKET_CAPFIVE", number),
    Column("market_value_change_10d", "HOLD_MARKET_CAPTEN", number),
)

_INDIVIDUAL_DETAIL_FIELDS = (
    Column("trade_date", "HOLD_DATE", day),
    Column("close", "CLOSE_PRICE", number),
    Column("change_pct", "CHANGE_RATE", number),
    Column("institution", "ORG_NAME", text),
    Column("shares", "HOLD_NUM", number),
    Column("market_value", "HOLD_MARKET_CAP", number),
    Column("shares_pct", "HOLD_SHARES_RATIO", number),
    Column("market_value_change_1d", "HOLD_MARKET_CAPONE", number),
    Column("market_value_change_5d", "HOLD_MARKET_CAPFIVE", number),
    Column("market_value_change_10d", "HOLD_MARKET_CAPTEN", number),
)

_INDIVIDUAL_A_FIELDS = (
    Column("trade_date", "TRADE_DATE", day),
    Column("code", "SECURITY_CODE", required_text),
    Column("close", "CLOSE_PRICE", number),
    Column("change_pct", "CHANGE_RATE", number),
    Column("shares", "HOLD_SHARES", number),
    Column("market_value", "HOLD_MARKET_CAP", number),
    Column("shares_pct", "HOLD_SHARES_RATIO", number),
    Column("shares_change", "ADD_SHARES_REPAIR", number),
    Column("shares_change_amount", "PREDICT_AMC", number),
    Column("market_value_change", "HMC_CHANGE", number),
)

_INDIVIDUAL_HK_FIELDS = (
    Column("trade_date", "TRADE_DATE", day),
    Column("close", "CLOSE_PRICE", number),
    Column("change_pct", "CHANGE_RATE", number),
    Column("shares", "HOLD_SHARES", number),
    Column("market_value", "HOLD_MARKET_CAP", number),
    Column("shares_pct", "HOLD_SHARES_RATIO", number),
    Column("market_value_change_1d", "HOLD_MARKETCAP_CHG1", number),
    Column("market_value_change_5d", "HOLD_MARKETCAP_CHG5", number),
    Column("market_value_change_10d", "HOLD_MARKETCAP_CHG10", number),
)

_MARKET_TYPES = {"north": "5", "sh": "1", "sz": "3", "south": "6", "hk_sh": "2", "hk_sz": "4"}


def stock_connect_request(query: StockConnectQuery) -> DatacenterRequest[DataRecord]:
    """构造沪深港通查询；北向持股的日期上限由上游历史披露决定。"""
    dataset = validate_required_text(query.dataset, "dataset")
    market = validate_required_text(query.market, "market")
    validate_optional_text(query.code, "code")
    validate_optional_text(query.start_date, "start_date")
    validate_optional_text(query.end_date, "end_date")
    code = safe_value(query.code, "code") if query.code else ""
    span = date_span(query.start_date, query.end_date)

    if dataset == "flow_history":
        if market not in _MARKET_TYPES:
            raise ValueError(f"未知沪深港通市场：{market}")
        filters = [f'(MUTUAL_TYPE="00{_MARKET_TYPES[market]}")']
        if span:
            filters.append(between("TRADE_DATE", *span))
        return record_request(
            "RPT_MUTUAL_DEAL_HISTORY",
            _FLOW_FIELDS,
            filter="".join(filters),
            sort=(("TRADE_DATE", -1),),
            strict_pagination=True,
        )

    if dataset == "flow_summary":
        quote_columns = (
            "status~07~BOARD_CODE,dayNetAmtIn~07~BOARD_CODE,dayAmtRemain~07~BOARD_CODE,"
            "dayAmtThreshold~07~BOARD_CODE,f104~07~BOARD_CODE,f105~07~BOARD_CODE,"
            "f106~07~BOARD_CODE,f3~03~INDEX_CODE~INDEX_f3,netBuyAmt~07~BOARD_CODE"
        )
        request = record_request(
            "RPT_MUTUAL_QUOTA",
            _FLOW_SUMMARY_FIELDS[:5],
            derived_columns=_FLOW_SUMMARY_FIELDS[5:],
            required_columns=("MUTUAL_TYPE", "BOARD_CODE", "INDEX_CODE"),
            sort=(("MUTUAL_TYPE", 1),),
            page_size=2000,
            quote_columns=quote_columns,
            strict_pagination=True,
        )
        return request

    if dataset == "daily_holdings":
        if market not in {"north", "south", "sh", "sz"}:
            raise ValueError("daily_holdings 的 market 必须是 north / south / sh / sz")
        report = "RPT_MUTUAL_STOCK_HOLDRANKS" if market == "south" else "RPT_MUTUAL_STOCK_NORTHSTA"
        filters = ['(INTERVAL_TYPE="1")']
        if market == "south":
            filters.append("(RN=1)")
        elif market in {"sh", "sz"}:
            filters.append(f'(MUTUAL_TYPE="00{_MARKET_TYPES[market]}")')
        if span:
            filters.append(between("TRADE_DATE", *span))
        return record_request(
            report,
            _HOLDING_FIELDS,
            filter="".join(filters),
            sort=(("TRADE_DATE", -1), ("SECURITY_CODE", 1)),
            page_size=1000,
            latest_of="" if span else "TRADE_DATE",
            strict_pagination=True,
        )

    if dataset == "institution_statistics":
        market_type = {"north": "N", "south": "S", "sh": "001", "sz": "003"}.get(market)
        if market_type is None:
            raise ValueError("institution_statistics 的 market 必须是 north / south / sh / sz")
        filters = [f'(MARKET_TYPE="{market_type}")']
        if span:
            filters.append(between("HOLD_DATE", *span))
        request = record_request(
            "PRT_MUTUAL_ORG_STA",
            _INSTITUTION_FIELDS,
            filter="".join(filters),
            sort=(("HOLD_DATE", -1),),
            strict_pagination=True,
        )
        # 上游机构统计字段表有版本差异；columns=ALL 保留向前兼容，映射仍只暴露稳定字段。
        return replace(request, columns=("ALL",))

    if dataset == "individual_history":
        if not code:
            raise ValueError("individual_history 必须提供 code")
        if not code.isdigit() or len(code) not in {5, 6}:
            raise ValueError("individual_history 的 code 必须是 6 位 A 股或 5 位港股代码")
        hong_kong = len(code) == 5
        report = "RPT_MUTUAL_STOCK_HOLDRANKS" if hong_kong else "RPT_MUTUAL_HOLDSTOCKNDATE_STA"
        security_filter = f'(SECUCODE="{code}.HK")' if hong_kong else f'(SECURITY_CODE="{code}")'
        filters = [security_filter]
        if hong_kong:
            filters.append('(MUTUAL_TYPE="002")')
        else:
            filters.append('(INTERVAL_TYPE="1")')
        if span:
            filters.append(between("TRADE_DATE", *span))
        return record_request(
            report,
            _INDIVIDUAL_HK_FIELDS if hong_kong else _INDIVIDUAL_A_FIELDS,
            filter="".join(filters),
            sort=(("TRADE_DATE", -1),),
            strict_pagination=True,
        )

    if dataset == "individual_detail":
        if not code:
            raise ValueError("individual_detail 必须提供 code")
        if not code.isdigit() or len(code) != 6:
            raise ValueError("individual_detail 的 code 必须是 6 位 A 股代码")
        filters = [f'(SECURITY_CODE="{code}")']
        if span:
            filters.append(between("HOLD_DATE", *span))
        request = record_request(
            "RPT_MUTUAL_HOLD_DET",
            _INDIVIDUAL_DETAIL_FIELDS,
            filter="".join(filters),
            sort=(("HOLD_DATE", -1),),
            strict_pagination=True,
        )
        return replace(request, columns=("ALL",))

    raise ValueError(f"未知沪深港通数据类型：{dataset}")


__all__ = ["stock_connect_request"]
