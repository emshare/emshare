"""东方财富 A 股公告查询请求构建。

目标地址：https://data.eastmoney.com/notices/
字段样本：tests/fixtures/eastmoney/unified_reports_comprehensive.json（notice_stock / notice_kcb 案例）
限量：每页 100 条，按 total_hits 自动翻页；日期都留空时先取最近公告日
最近人工校验：2026-12-12
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import date_span, validate_text_query
from em.channels.eastmoney.request import NoticeRequest
from em.domain.queries import StockNoticeQuery


def stock_notice_request(query: StockNoticeQuery) -> NoticeRequest:
    validate_text_query(query)
    if query.notice_type not in config.NOTICE_TYPE_CODES:
        raise ValueError(f"不支持的公告类型：{query.notice_type}")
    ann_type = query.ann_type.strip().upper()
    if ann_type not in config.NOTICE_ANN_TYPES:
        raise ValueError(f"不支持的公告板块：{query.ann_type}")
    code = query.code.strip() if query.code else None
    if code is not None and (not code.isdigit() or len(code) != 6):
        raise ValueError(f"股票代码必须是 6 位 A 股代码：{query.code!r}")
    span = date_span(query.start_date, query.end_date)
    start, end = span if span else (None, None)
    return NoticeRequest(
        code=code,
        notice_type=query.notice_type,
        start_date=start,
        end_date=end,
        ann_type=ann_type,
    )


__all__ = ["stock_notice_request"]
