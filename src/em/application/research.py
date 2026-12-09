"""研报接口的自动翻页与跨页一致性校验。"""

from __future__ import annotations

from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
    StockResearchReportRequest,
    _fetch_research_report_chunk,
)
from em.core.errors import ChannelError, IncompleteReportError, InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecordPage


def fetch_research_reports(
    client: HttpClient, request: StockResearchReportRequest
) -> DataRecordPage:
    """自动翻完研报；跨页元数据漂移、缺页或重复身份均显式失败。"""
    first_request = request.with_page(1)
    first, total_pages, current_year, first_identities = _fetch_research_report_chunk(
        client, first_request
    )
    if total_pages == 0:
        return first

    items = list(first.items)
    identities = set(first_identities)
    last_page = 1
    reason = ""
    for page_number in range(2, total_pages + 1):
        page_request = request.with_page(page_number)
        try:
            page, observed_pages, observed_year, page_identities = _fetch_research_report_chunk(
                client, page_request
            )
        except ChannelError as exc:
            reason = f"第 {page_number} 页请求失败：{exc}"
            break
        except InvalidContentError as exc:
            reason = f"第 {page_number} 页响应无效：{exc}"
            break
        if page.total != first.total or observed_pages != total_pages:
            reason = "跨页 hits 或 TotalPage 漂移"
            break
        if observed_year != current_year:
            reason = "跨页 currentYear 漂移"
            break
        repeated = identities.intersection(page_identities)
        if repeated:
            reason = f"跨页 infoCode 重复：{', '.join(sorted(repeated)[:3])}"
            break
        identities.update(page_identities)
        items.extend(page.items)
        last_page = page_number

    if not reason and len(items) != first.total:
        reason = f"实际返回 {len(items)} 条，hits 为 {first.total}"
    if reason:
        partial = DataRecordPage(first.fields, first.total, tuple(items))
        raise IncompleteReportError(
            "STOCK_RESEARCH_REPORT",
            partial,
            len(items),
            first.total,
            f"已读取至第 {last_page} / {total_pages} 页；{reason}",
        )
    return DataRecordPage(first.fields, first.total, tuple(items))


__all__ = ["fetch_research_reports"]
