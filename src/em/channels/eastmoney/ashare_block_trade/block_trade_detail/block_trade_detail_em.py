"""大宗交易每日明细（数据中心 RPT_DATA_BLOCKTRADE），按证券类型和交易日期区间取全部成交，一笔成交一行。

目标地址：https://data.eastmoney.com/dzjy/dzjy_mrmx.html
字段样本：tests/fixtures/eastmoney/corporate_actions.json（按代码查询的在线原始响应；每日明细另见 datacenter_block_trade.json）
限量：数据中心单页最多 500 条，自动翻完全部页
最近人工校验：2026-12-07（按代码查询的在线响应与映射复核）
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    ReportSpec,
    between,
    date_span,
    day,
    equals,
    market_of,
    number,
    pct_of_ratio,
    required_text,
    safe_value,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import BlockTrade
from em.domain.queries import BlockTradeDetailQuery

# A 股、B 股、基金、债券是同一张表（SECURITY_TYPE_WEB 区分），列相同；B 股、基金、债券没有
# “成交额 / 流通市值”和之后 N 日涨跌幅，这些列为 null。
# 上游没有成交编号，同一只证券同一天可以有几笔买卖双方、价格、数量完全相同的成交；DAILY_RANK 是
# 这只证券当天各笔成交的序号，(代码, 日期, DAILY_RANK) 唯一（实测 2025-11 起 34678 条无重复）。
# 只按代码排序（上游的排序）时同一只证券的各笔成交先后不定，按页取会重复和丢行（实测一个月
# 1794 条、每页 500 条时重复 7 条）；这里在代码升序后补日期倒序与 DAILY_RANK，并把 DAILY_RANK
# 一并请求，相同的几笔成交也各自保留
BLOCK_TRADE_DETAIL = ReportSpec(
    report="RPT_DATA_BLOCKTRADE",
    model=BlockTrade,
    columns=(
        Column("code", "SECURITY_CODE", required_text),
        Column("name", "SECURITY_NAME_ABBR", required_text),
        Column("market", "SECUCODE", market_of),
        Column("trade_date", "TRADE_DATE", day),
        Column("change_pct", "CHANGE_RATE", number),
        Column("close", "CLOSE_PRICE", number),
        Column("price", "DEAL_PRICE", number),
        Column("premium_rate", "PREMIUM_RATIO", pct_of_ratio),
        Column("volume", "DEAL_VOLUME", number),
        Column("amount", "DEAL_AMT", number),
        Column("float_market_cap_ratio", "TURNOVER_RATE", number),
        Column("buyer_code", "BUYER_CODE"),
        Column("buyer_name", "BUYER_NAME"),
        Column("seller_code", "SELLER_CODE"),
        Column("seller_name", "SELLER_NAME"),
        Column("change_after_1d", "CHANGE_RATE_1DAYS", number),
        Column("change_after_5d", "CHANGE_RATE_5DAYS", number),
        Column("change_after_10d", "CHANGE_RATE_10DAYS", number),
        Column("change_after_20d", "CHANGE_RATE_20DAYS", number),
    ),
    sort=(("SECURITY_CODE", 1), ("TRADE_DATE", -1), ("DAILY_RANK", 1)),
    key_columns=("DAILY_RANK",),
    identity_columns=("SECURITY_CODE", "TRADE_DATE", "DAILY_RANK"),
)

__all__ = ["BLOCK_TRADE_DETAIL", "block_trade_detail_request", "normalize_security_type"]


def normalize_security_type(security_type: str) -> str:
    """未知回退 ashare。"""
    return security_type if security_type in config.BLOCK_TRADE_SECURITY_TYPES else "ashare"


def block_trade_detail_request(query: BlockTradeDetailQuery) -> DatacenterRequest[BlockTrade]:
    """按日取市场明细，或按代码取个股历史明细。"""
    validate_text_query(query)
    kind = equals(
        "SECURITY_TYPE_WEB",
        config.BLOCK_TRADE_SECURITY_TYPES[normalize_security_type(query.security_type)],
    )
    if query.code:
        code = safe_value(query.code, "code")
        if len(code) != 6 or not code.isdigit():
            raise ValueError(f"code 必须是 6 位证券代码，收到 {query.code!r}")
        kind += f'(SECURITY_CODE="{code}")'
    span = date_span(query.start_date, query.end_date)
    if span is None and not query.code:
        return BLOCK_TRADE_DETAIL.request(kind, latest_of="TRADE_DATE")
    if span is not None:
        kind += between("TRADE_DATE", *span)
    return BLOCK_TRADE_DETAIL.request(kind)
