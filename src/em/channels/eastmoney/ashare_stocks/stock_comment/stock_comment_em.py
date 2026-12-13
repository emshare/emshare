"""千股千评：市场横截面、参与意愿、关注指数、历史评分与机构参与度（东方财富数据中心）。

目标地址：https://data.eastmoney.com/stockcomment/
字段样本：tests/fixtures/eastmoney/stock_comment_live.json（五个 dataset 案例）
限量：市场横截面每页 500 条自动翻页；参与意愿/关注指数/评分/机构参与度按上游返回条数取全
最近人工校验：2026-12-13
"""

from em.channels.eastmoney.datacenter import (
    Column,
    day,
    integer,
    number,
    pct_of_ratio,
    record_request,
    required_text,
    text,
    validate_optional_text,
    validate_required_text,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockCommentQuery

_COMMENT_DATASETS = {"market", "desire", "focus", "score", "institution"}

_MARKET_FIELDS = (
    Column("security_inner_code", "SECURITY_INNER_CODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("secucode", "SECUCODE", text),
    Column("trade_date", "TRADE_DATE", day),
    Column("name", "SECURITY_NAME_ABBR", text),
    Column("superdeal_inflow", "SUPERDEAL_INFLOW", number),
    Column("superdeal_outflow", "SUPERDEAL_OUTFLOW", number),
    Column("prime_inflow", "PRIME_INFLOW", number),
    Column("close", "CLOSE_PRICE", number),
    Column("change_pct", "CHANGE_RATE", number),
    Column("trade_market_code", "TRADE_MARKET_CODE", text),
    Column("turnover_rate", "TURNOVERRATE", number),
    Column("prime_cost", "PRIME_COST", number),
    Column("pe_dynamic", "PE_DYNAMIC", number),
    Column("prime_cost_20d", "PRIME_COST_20DAYS", number),
    Column("prime_cost_60d", "PRIME_COST_60DAYS", number),
    Column("institution_participation_pct", "ORG_PARTICIPATE", pct_of_ratio),
    Column("participation_type", "PARTICIPATE_TYPE", text),
    Column("bigdeal_inflow", "BIGDEAL_INFLOW", number),
    Column("bigdeal_outflow", "BIGDEAL_OUTFLOW", number),
    Column("buy_superdeal_ratio", "BUY_SUPERDEAL_RATIO", number),
    Column("buy_bigdeal_ratio", "BUY_BIGDEAL_RATIO", number),
    Column("ratio", "RATIO", number),
    Column("ratio_3d", "RATIO_3DAYS", number),
    Column("ratio_50d", "RATIO_50DAYS", number),
    Column("total_score", "TOTALSCORE", number),
    Column("rank_change", "RANK_UP", integer),
    Column("rank", "RANK", integer),
    Column("focus", "FOCUS", number),
    Column("security_type_code", "SECURITY_TYPE_CODE", text),
    Column("listing_state", "LISTING_STATE", text),
)

_INSTITUTION_FIELDS = (
    *_MARKET_FIELDS[:-1],
    Column("participation_type_cn", "PARTICIPATE_TYPE_CN", text),
)

_DESIRE_FIELDS = (
    Column("security_inner_code", "SECURITY_INNER_CODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("trade_date", "TRADE_DATE", day),
    Column("participation_wish", "PARTICIPATION_WISH", number),
    Column("participation_wish_5d", "PARTICIPATION_WISH_5DAYS", number),
    Column("participation_wish_change", "PARTICIPATION_WISH_CHANGE", number),
    Column("participation_wish_5d_change", "PARTICIPATION_WISH_5DAYSCHANGE", number),
)

_FOCUS_FIELDS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", text),
    Column("trade_date", "TRADE_DATE", day),
    Column("market_focus", "MARKET_FOCUS", number),
    Column("market_focus_rank", "MARKET_FOCUS_RANK", integer),
    Column("total_market", "TOTAL_MARKET", integer),
    Column("market_focus_change", "MARKET_FOCUS_CHANGE", integer),
    Column("close", "CLOSE_PRICE", number),
)

_SCORE_FIELDS = (
    Column("secucode", "SECUCODE", text),
    Column("code", "SECURITY_CODE", required_text),
    Column("name", "SECURITY_NAME_ABBR", text),
    Column("diagnose_date", "DIAGNOSE_DATE", day),
    Column("close", "CLOSE", number),
    Column("total_score", "TOTAL_SCORE", number),
)

_QUOTE_COLUMNS = (
    "f2~01~SECURITY_CODE~CLOSE_PRICE,f8~01~SECURITY_CODE~TURNOVERRATE,"
    "f3~01~SECURITY_CODE~CHANGE_RATE,f9~01~SECURITY_CODE~PE_DYNAMIC"
)


def _detail_code(query: StockCommentQuery, dataset: str) -> str:
    if not query.code:
        raise ValueError(f"{dataset} 必须提供 code")
    code = validate_required_text(query.code, "code")
    if not code.isdigit() or len(code) != 6:
        raise ValueError(f"{dataset} 的 code 必须是 6 位 A 股代码，收到 {code!r}")
    return code


def stock_comment_request(query: StockCommentQuery) -> DatacenterRequest[DataRecord]:
    """按 dataset 选择千股千评报表；市场横截面使用 500 条/页自动翻页。"""
    validate_optional_text(query.code, "code")
    dataset = validate_required_text(query.dataset, "dataset")
    if dataset not in _COMMENT_DATASETS:
        raise ValueError(f"未知千股千评数据集：{dataset}")

    if dataset == "market":
        return record_request(
            "RPT_DMSK_TS_STOCKNEW",
            _MARKET_FIELDS,
            quote_columns=_QUOTE_COLUMNS,
            sort=(("SECURITY_CODE", 1),),
            page_size=500,
            identity_columns=("SECURITY_CODE",),
            strict_pagination=True,
        )

    code = _detail_code(query, dataset)
    if dataset == "desire":
        return record_request(
            "RPT_STOCK_PARTICIPATION",
            _DESIRE_FIELDS,
            filter=f'(SECURITY_CODE="{code}")',
            sort=(("TRADE_DATE", -1),),
            page_size=30,
            identity_columns=("TRADE_DATE",),
            strict_pagination=True,
        )
    if dataset == "focus":
        return record_request(
            "RPT_STOCK_MARKETFOCUS",
            _FOCUS_FIELDS,
            filter=f'(SECURITY_CODE="{code}")',
            sort=(("TRADE_DATE", -1),),
            page_size=30,
            identity_columns=("TRADE_DATE",),
            strict_pagination=True,
        )
    if dataset == "score":
        return record_request(
            "RPT_STOCK_HISTORYMARK",
            _SCORE_FIELDS,
            filter=f'(SECURITY_CODE="{code}")',
            sort=(("DIAGNOSE_DATE", 1),),
            page_size=30,
            identity_columns=("DIAGNOSE_DATE",),
            strict_pagination=True,
        )
    return record_request(
        "RPT_DMSK_TS_STOCKEVALUATE",
        _INSTITUTION_FIELDS,
        filter=f'(SECURITY_CODE="{code}")',
        sort=(("TRADE_DATE", -1),),
        page_size=500,
        identity_columns=("TRADE_DATE",),
        strict_pagination=True,
    )


__all__ = ["stock_comment_request"]
