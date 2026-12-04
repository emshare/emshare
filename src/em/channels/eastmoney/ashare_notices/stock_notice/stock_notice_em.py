"""东方财富 A 股公告查询请求构建。"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import date_span
from em.channels.eastmoney.request import NoticeRequest
from em.domain.queries import StockNoticeQuery


def stock_notice_request(query: StockNoticeQuery) -> NoticeRequest:
    if query.notice_type not in config.NOTICE_TYPE_CODES:
        raise ValueError(f"不支持的公告类型：{query.notice_type}")
    code = query.code.strip() if query.code else None
    if code is not None and (not code.isdigit() or len(code) != 6):
        raise ValueError(f"股票代码必须是 6 位 A 股代码：{query.code!r}")
    span = date_span(query.start_date, query.end_date)
    start, end = span if span else (None, None)
    return NoticeRequest(code=code, notice_type=query.notice_type, start_date=start, end_date=end)


__all__ = ["stock_notice_request"]
