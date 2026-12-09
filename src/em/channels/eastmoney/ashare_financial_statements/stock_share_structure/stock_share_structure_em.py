"""A 股股本结构：历史总股本、流通受限与已流通股份及变动原因。

目标地址：https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH603392#/gbjg
字段样本：tests/fixtures/eastmoney/f10_statements.json
限量：数据中心单页最多 500 条，自动翻完全部页
最近人工校验：2026-12-09
"""

from em.channels.eastmoney.datacenter import (
    Column,
    day,
    number,
    record_request,
    text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockShareStructureQuery

SHARE_STRUCTURE_COLUMNS = (
    Column("change_date", "END_DATE", day),
    Column("total_shares", "TOTAL_SHARES", number),
    Column("limited_shares", "LIMITED_SHARES", number),
    Column("limited_other_domestic", "LIMITED_OTHARS", number),
    Column("limited_domestic_legal", "LIMITED_DOMESTIC_NOSTATE", number),
    Column("limited_domestic_natural", "LIMITED_DOMESTIC_NATURAL", number),
    Column("free_shares", "FREE_SHARES", number),
    Column("listed_a_shares", "LISTED_A_SHARES", number),
    Column("change_reason", "CHANGE_REASON", text),
)


def stock_share_structure_request(
    query: StockShareStructureQuery,
) -> DatacenterRequest[DataRecord]:
    """构造单只 A 股的股本结构请求。"""
    validate_text_query(query)
    code = query.code
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        raise ValueError(f"code 必须是 6 位 A 股代码，收到 {code!r}")
    if query.market not in ("sh", "sz", "bj"):
        raise ValueError(f"market 必须是 sh / sz / bj，收到 {query.market!r}")
    return record_request(
        "RPT_F10_EH_EQUITY",
        SHARE_STRUCTURE_COLUMNS,
        filter=f'(SECUCODE="{code}.{query.market.upper()}")',
        sort=(("END_DATE", -1),),
        identity_columns=("SECUCODE", "END_DATE"),
    )


__all__ = ["SHARE_STRUCTURE_COLUMNS", "stock_share_structure_request"]
