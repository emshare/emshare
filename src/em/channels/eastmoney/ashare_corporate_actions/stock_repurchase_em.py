"""A 股回购计划与实施进度（数据中心 RPTA_WEB_GETHGLIST_NEW）。

目标地址：https://data.eastmoney.com/gphg/hglist.html
字段样本：tests/fixtures/eastmoney/corporate_actions.json（2026-12-06 在线上游响应，保留请求 / 原始行 / 响应哈希）
限量：数据中心自动翻完全部页
最近人工校验：2026-12-06（在线响应与字段映射复核）
"""

from em.channels.eastmoney.datacenter import (
    Column,
    day,
    number,
    record_request,
    required_text,
    text,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.domain.models import DataRecord
from em.domain.queries import StockRepurchaseQuery

_PROGRESS = {
    "001": "董事会预案",
    "002": "股东大会通过",
    "003": "股东大会否决",
    "004": "实施中",
    "005": "停止实施",
    "006": "完成实施",
}


def _progress(value: object) -> str | None:
    label = text(value)
    return _PROGRESS.get(label, label) if label else None


_FIELDS = (
    Column("code", "DIM_SCODE", required_text),
    Column("name", "SECURITYSHORTNAME", required_text),
    Column("latest_price", "NEWPRICE", number),
    Column("planned_price_cap", "REPURPRICECAP", number),
    Column("planned_shares_min", "REPURNUMLOWER", number),
    Column("planned_shares_max", "REPURNUMCAP", number),
    Column("share_ratio_min", "ZSZXX", number),
    Column("share_ratio_max", "ZSZSX", number),
    Column("planned_amount_min", "REPURAMOUNTLOWER", number),
    Column("planned_amount_max", "REPURAMOUNTLIMIT", number),
    Column("start_date", "REPURSTARTDATE", day),
    Column("progress", "REPURPROGRESS", _progress),
    Column("repurchased_price_min", "REPURPRICELOWER1", number),
    Column("repurchased_price_max", "REPURPRICECAP1", number),
    Column("repurchased_shares", "REPURNUM", number),
    Column("repurchased_amount", "REPURAMOUNT", number),
    Column("latest_notice_date", "UPD", day),
)


def stock_repurchase_request(query: StockRepurchaseQuery) -> DatacenterRequest[DataRecord]:
    return record_request(
        "RPTA_WEB_GETHGLIST_NEW",
        _FIELDS,
        sort=(("UPD", -1), ("DIM_DATE", -1), ("DIM_SCODE", -1)),
    )


__all__ = ["stock_repurchase_request"]
