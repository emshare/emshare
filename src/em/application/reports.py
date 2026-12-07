"""数据中心报表的翻页：取首页定总页数，并发取其余页，校验条数，必要时整轮重取一次。

各报表接口只拼请求（``registry.*_request``），翻页、去重、“未给日期取最近一天”都在这里统一处理。
"""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import Any, TypeVar

from em.application import registry
from em.application.pagination import PageRetryGuard
from em.channels.eastmoney.datacenter import ReportChunk
from em.channels.eastmoney.request import DatacenterRequest, NoticeRequest
from em.core.errors import ChannelError, IncompleteReportError, UpstreamBusyError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage, ReportPage, StockNotice

T = TypeVar("T")

log = logging.getLogger(__name__)

# 并发度：实测 10 并发 × 40 页全部 code=0、墙钟 1.4s；与全市场翻页一样取 5，并按可用出口收敛
REPORT_FETCH_WORKERS = 5
# 每个可用出口允许的并发数（同 market_data._WORKERS_PER_PROXY）
_WORKERS_PER_PROXY = 2
# 单页在传输层重试耗尽后，页级再兜底重取的次数与间隔（间隔长于代理池空返回负缓存 1s）
_PAGE_ATTEMPTS = 2
_PAGE_RETRY_BACKOFF_SEC = 1.1
# 条数对不上（翻页期间上游增删）时整轮重取的次数
_ROUND_ATTEMPTS = 2


def fetch_report(client: HttpClient, request: DatacenterRequest[T]) -> ReportPage[T]:
    """取完一张报表的全部页，返回 ``ReportPage``（``items`` 保持上游排序）。

    - ``request.latest_of`` 非空（查询没给日期）：先查该日期列的最新值，再过滤到那一天；表为空时返回空页。
    - 查无数据（9201）返回 ``total=0`` 的空页；查询写错抛 ``QueryRejectedError``，不重试。
    - 各页报告的总数不一致、或取到的条数与总数不等，说明翻页期间上游有增删，整轮重取一次，
      声明 ``identity_columns`` 的报表仍不一致抛 ``IncompleteReportError``，partial 保留最后一轮；
      其他既有报表保留告警返回行为。身份重复同样整轮重取，不能以条数相等视为完整。
    - ``request.distinct`` 为 True 时按上游原始整行去重（只对已知会重复返回同一行的报表打开）。
    """
    source = registry.EastMoneySource(client)
    if request.latest_of:
        latest = source.fetch_report_page(request.latest_lookup())
        day = latest.items[0] if latest.items else None
        if day is None:
            return ReportPage(total=0, items=())
        request = request.on_day(day)

    for attempt in range(1, _ROUND_ATTEMPTS + 1):
        chunks = _fetch_round(client, source, request)
        totals = {c.total for c in chunks if c.pages}
        rows = sum(len(c.items) for c in chunks)
        total = chunks[0].total
        reason = _incomplete_reason(chunks, request) if request.identity_columns else ""
        if len(totals) <= 1 and (request.max_items > 0 or rows == total) and not reason:
            break
        if attempt < _ROUND_ATTEMPTS:
            log.info(
                "报表 %s 翻页期间条数变动（各页总数 %s，取到 %d），整轮重取",
                request.report,
                sorted(totals),
                rows,
            )
            if reason:
                log.info("报表 %s 完整性检查：%s", request.report, reason)
        else:
            log.warning(
                "报表 %s 翻页结果不一致：上游总数 %d，取到 %d；%s",
                request.report,
                total,
                rows,
                reason or "翻页期间上游持续增删",
            )
    page = _merge(chunks, request.distinct)
    if request.identity_columns and reason:
        raise IncompleteReportError(request.report, page, len(page.items), page.total, reason)
    if request.max_items > 0:
        page = ReportPage(total=page.total, items=page.items[: request.max_items])
    return page


def _incomplete_reason(chunks: list[ReportChunk[T]], request: DatacenterRequest[T]) -> str:
    """声明身份的报表严格检查页数、总数及记录身份，保留相同数值的不同真实记录。"""
    totals = {chunk.total for chunk in chunks}
    pages = {chunk.pages for chunk in chunks}
    if len(totals) != 1 or len(pages) != 1:
        return "各页总数或页数不一致"
    total = chunks[0].total
    expected_pages = chunks[0].pages
    limit = _page_limit(request)
    if limit is not None:
        expected_pages = min(expected_pages, limit)
    if len(chunks) != max(1, expected_pages):
        return "分页缺失"
    rows = sum(len(chunk.items) for chunk in chunks)
    expected_rows = min(total, request.max_items) if request.max_items > 0 else total
    if (request.max_items <= 0 and rows != expected_rows) or rows < expected_rows:
        return "返回条数与上游总数不一致"
    identities = [identity for chunk in chunks for identity in chunk.identities]
    if len(identities) != rows:
        return "缺少记录身份"
    if len(set(identities)) != len(identities):
        return "记录身份重复，可能存在重复页或分页漂移"
    return ""


def _page_limit(request: DatacenterRequest[Any]) -> int | None:
    """按 ``max_items`` 计算最多翻到第几页；None 表示不限制。"""
    if request.max_items <= 0:
        return None
    return max(1, (request.max_items + request.page_size - 1) // request.page_size)


def _fetch_round(
    client: HttpClient,
    source: registry.EastMoneySource,
    request: DatacenterRequest[T],
) -> list[ReportChunk[T]]:
    """取一轮：首页定总页数，其余页并发取；返回按页号排列的各页。"""
    retry_guard = PageRetryGuard()
    first = _fetch_page(source, request, retry_guard)
    page_limit = _page_limit(request)
    if first.pages <= 1 or (page_limit is not None and page_limit <= 1):
        return [first]
    last_page = min(first.pages, page_limit) if page_limit is not None else first.pages
    workers = _effective_workers(
        REPORT_FETCH_WORKERS, client.available_proxies(request.url()), last_page - 1
    )
    pages = range(2, last_page + 1)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rest = list(
            pool.map(lambda page: _fetch_page(source, request.with_page(page), retry_guard), pages)
        )
    return [first, *rest]


def _fetch_page(
    source: registry.EastMoneySource, request: DatacenterRequest[T], retry_guard: PageRetryGuard
) -> ReportChunk[T]:
    """取单页：传输层已换 IP 重试，耗尽后页级再兜底一次；查询写错等非渠道异常直接上抛。"""
    for attempt in range(1, _PAGE_ATTEMPTS + 1):
        try:
            with retry_guard.attempt():
                return source.fetch_report_page(request)
        except ChannelError as exc:
            if isinstance(exc, UpstreamBusyError) or not exc.retryable or attempt == _PAGE_ATTEMPTS:
                raise
            log.info(
                "报表 %s 第 %d 页失败，%.1fs 后重取",
                request.report,
                request.page,
                _PAGE_RETRY_BACKOFF_SEC,
            )
            time.sleep(_PAGE_RETRY_BACKOFF_SEC)
    raise AssertionError("unreachable")  # pragma: no cover


def _effective_workers(workers: int, live_proxies: int, pages: int) -> int:
    """并发度按可用出口收敛（每出口 2 个），且不超过待取页数；拿不到代理（直连态）时保持给定并发。"""
    if live_proxies > 0:
        workers = min(workers, live_proxies * _WORKERS_PER_PROXY)
    return max(1, min(workers, pages))


def _merge(chunks: list[ReportChunk[T]], distinct: bool) -> ReportPage[T]:
    items: list[T] = []
    seen: set[str] = set()
    for chunk in chunks:
        for item, key in zip(chunk.items, chunk.keys, strict=True):
            if distinct:
                if key in seen:
                    continue
                seen.add(key)
            items.append(item)
    return ReportPage(total=chunks[0].total, items=tuple(items))


def fetch_data_records(
    client: HttpClient, request: DatacenterRequest[DataRecord]
) -> DataRecordPage:
    """取完一张宽字段数据中心报表并保留领域字段名。"""
    try:
        page = fetch_report(client, request)
    except IncompleteReportError as exc:
        if isinstance(exc.partial, ReportPage):
            exc.partial = DataRecordPage(
                request.result_fields, exc.partial.total, exc.partial.items
            )
        raise
    return DataRecordPage(fields=request.result_fields, total=page.total, items=page.items)


def _fetch_notice_page(
    source: registry.EastMoneySource,
    request: NoticeRequest,
    retry_guard: PageRetryGuard,
) -> tuple[int, tuple[StockNotice, ...]]:
    """取公告单页；传输层耗尽后页级再兜底一次，与数据中心报表分页策略一致。"""
    for attempt in range(1, _PAGE_ATTEMPTS + 1):
        try:
            with retry_guard.attempt():
                return source.fetch_notice_page(request)
        except ChannelError as exc:
            if not exc.retryable or attempt == _PAGE_ATTEMPTS:
                raise
            log.info(
                "公告第 %d 页失败，%.1fs 后重取",
                request.page,
                _PAGE_RETRY_BACKOFF_SEC,
            )
            time.sleep(_PAGE_RETRY_BACKOFF_SEC)
    raise AssertionError("unreachable")  # pragma: no cover


def fetch_notices(client: HttpClient, request: NoticeRequest) -> ReportPage[StockNotice]:
    """按公告 API 的 total_hits 翻页；日期都留空时只取最近一天。

    每轮固定首页总量，检查后续页总量、条数和真实公告身份；不完整时整轮重取一次，
    仍不完整抛 ``IncompleteReportError``，``partial`` 保留最后一轮的原始记录顺序。
    """
    source = registry.EastMoneySource(client)
    retry_guard = PageRetryGuard()
    if not request.start_date and not request.end_date:
        for attempt in range(1, _ROUND_ATTEMPTS + 1):
            total, first = _fetch_notice_page(source, request.with_page(1), retry_guard)
            latest = next((item.notice_date for item in first if item.notice_date), None)
            if latest is not None:
                request = replace(request, start_date=latest, end_date=latest, page=1)
                break
            if total == 0 and not first:
                return ReportPage(total=0, items=())
            if attempt == _ROUND_ATTEMPTS:
                raise IncompleteReportError(
                    "stock_notices",
                    ReportPage(total=total, items=first),
                    len(first),
                    total,
                    "缺少可用于确定默认日期的公告日期",
                )
    for attempt in range(1, _ROUND_ATTEMPTS + 1):
        page, reason = _fetch_notice_round(source, request)
        if not reason:
            return page
        if attempt < _ROUND_ATTEMPTS:
            log.info("公告分页不完整（%s），整轮重取", reason)
    raise IncompleteReportError("stock_notices", page, len(page.items), page.total, reason)


def _fetch_notice_round(
    source: registry.EastMoneySource, request: NoticeRequest
) -> tuple[ReportPage[StockNotice], str]:
    retry_guard = PageRetryGuard()
    total, first = _fetch_notice_page(source, request.with_page(1), retry_guard)
    chunks = [(total, first)]
    pages = max(1, -(-total // request.page_size))
    for page_number in range(2, pages + 1):
        chunks.append(_fetch_notice_page(source, request.with_page(page_number), retry_guard))
    records = tuple(item for _, items in chunks for item in items)
    page = ReportPage(total=total, items=records)
    if any(chunk_total != total for chunk_total, _ in chunks):
        return page, "各页总数不一致"
    if total < 0 or len(records) != total:
        return page, "返回条数与上游总数不一致"
    for index, (_, items) in enumerate(chunks):
        expected = min(request.page_size, max(0, total - index * request.page_size))
        if len(items) != expected:
            return page, "单页条数与上游总数不一致"
    # 来源层把真实 art_code 放在详情 URL 的末段；同一公告即使关联不同证券，身份仍相同。
    identities = [item.url.rsplit("/", 1)[-1] for item in records]
    if len(set(identities)) != len(identities):
        return page, "公告身份重复，可能存在重复页或分页漂移"
    return page, ""
