"""数据中心报表的翻页：取首页定总页数，并发取其余页，校验条数，必要时整轮重取一次。

各报表接口只拼请求（``registry.*_request``），翻页、去重、“未给日期取最近一天”都在这里统一处理。
"""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, timedelta
from typing import Any, TypeVar, cast

from em.application import registry
from em.application.pagination import PageRetryGuard
from em.channels.eastmoney.ashare_issuance.stock_issuance.stock_issuance_em import (
    ApplyMergeRequest,
    merge_apply_pages,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    ActionInConcertRequest,
)
from em.channels.eastmoney.datacenter import ReportChunk, beijing_today
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketPage,
    FundMarketRequest,
)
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
# 公告默认日期向前回退的最大自然日数，覆盖周末与长假
_NOTICE_DEFAULT_LOOKBACK_DAYS = 14


def fetch_report(client: HttpClient, request: DatacenterRequest[T]) -> ReportPage[T]:
    """取完一张报表的全部页，返回 ``ReportPage``（``items`` 保持上游排序）。

    - ``request.latest_of`` 非空（查询没给日期）：先查该日期列的最新值，再过滤到那一天；表为空时返回空页。
    - 查无数据（9201）返回 ``total=0`` 的空页；查询写错抛 ``QueryRejectedError``，不重试。
    - 各页报告的总数不一致、或取到的条数与总数不等，说明翻页期间上游有增删，整轮重取一次；
      声明 ``identity_columns`` 或 ``strict_pagination`` 的报表仍不一致抛
      ``IncompleteReportError``，partial 保留最后一轮；其他既有报表保留告警返回行为。
      身份重复同样整轮重取，不能以条数相等视为完整。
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
        reason = (
            _incomplete_reason(chunks, request)
            if request.identity_columns or request.strict_pagination
            else ""
        )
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
    if (request.identity_columns or request.strict_pagination) and reason:
        raise IncompleteReportError(request.report, page, len(page.items), page.total, reason)
    if request.max_items > 0:
        page = ReportPage(total=page.total, items=page.items[: request.max_items])
    return page


def _incomplete_reason(chunks: list[ReportChunk[T]], request: DatacenterRequest[T]) -> str:
    """严格检查页数、总数和记录身份；保留相同数值的不同真实记录。"""
    totals = {chunk.total for chunk in chunks}
    pages = {chunk.pages for chunk in chunks}
    if len(totals) != 1 or len(pages) != 1:
        return "各页总数或页数不一致"
    total = chunks[0].total
    upstream_pages = chunks[0].pages
    if request.strict_pagination:
        reason = _strict_reason(chunks, request, total, upstream_pages)
        if reason:
            return reason
    if not request.identity_columns:
        return ""

    expected_pages = upstream_pages
    limit = _page_limit(request)
    if limit is not None:
        expected_pages = min(expected_pages, limit)
    if len(chunks) != max(1, expected_pages):
        return "分页缺失"
    rows = sum(len(chunk.items) for chunk in chunks)
    expected_rows = min(total, request.max_items) if request.max_items > 0 else total
    if (request.max_items <= 0 and rows != expected_rows) or rows < expected_rows:
        return "返回条数与上游总数不一致"
    if request.distinct:
        # 已知会整行重复的报表先去重再校验身份；身份不同的真实记录仍不能重复。
        distinct_identities: dict[str, str] = {}
        for chunk in chunks:
            for key, identity in zip(chunk.keys, chunk.identities, strict=True):
                distinct_identities[key] = identity
        identities = list(distinct_identities.values())
    else:
        identities = [identity for chunk in chunks for identity in chunk.identities]
        if len(identities) != rows:
            return "缺少记录身份"
    if len(set(identities)) != len(identities):
        return "记录身份重复，可能存在重复页或分页漂移"
    return ""


def _strict_reason(
    chunks: list[ReportChunk[T]],
    request: DatacenterRequest[T],
    total: int,
    upstream_pages: int,
) -> str:
    """未声明身份时的分页完整性：页数、每页行数及跨页完全相同的原始行。"""
    if upstream_pages == 0:
        if total != 0 or any(chunk.items for chunk in chunks):
            return "空响应却报告了总数或记录"
        return ""
    if total <= 0:
        return "页数大于 0 但总条数为 0"
    expected_upstream_pages = (total + request.page_size - 1) // request.page_size
    if upstream_pages != expected_upstream_pages:
        return "上游页数与总条数不匹配"
    limit = _page_limit(request)
    expected_pages = min(upstream_pages, limit) if limit is not None else upstream_pages
    if len(chunks) != expected_pages:
        return "分页缺失"
    for index, chunk in enumerate(chunks, start=1):
        expected_count = min(request.page_size, max(0, total - (index - 1) * request.page_size))
        if len(chunk.items) != expected_count:
            return f"第 {index} 页条数与上游总数不一致"
    rows = sum(len(chunk.items) for chunk in chunks)
    expected_fetched_rows = min(total, expected_pages * request.page_size)
    if rows != expected_fetched_rows:
        return "返回条数与上游总数不一致"
    if not request.distinct:
        seen: set[str] = set()
        for chunk in chunks:
            keys = set(chunk.keys)
            if keys & seen:
                return "跨页出现完全相同的原始行，可能存在重复页"
            seen |= keys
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
    source: registry.EastMoneySource,
    request: DatacenterRequest[T],
    retry_guard: PageRetryGuard,
) -> ReportChunk[T]:
    """取单页：传输层已换 IP 重试，耗尽后页级再兜底一次；查询写错等非渠道异常直接上抛。"""
    for attempt in range(1, _PAGE_ATTEMPTS + 1):
        try:
            with retry_guard.attempt():
                return cast(ReportChunk[T], source.fetch_report_page(request))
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
    client: HttpClient,
    request: DatacenterRequest[DataRecord]
    | FundMarketRequest
    | ActionInConcertRequest
    | ApplyMergeRequest,
) -> DataRecordPage:
    """取完一张宽字段数据中心报表并保留领域字段名。"""
    if isinstance(request, FundMarketRequest):
        return fetch_fund_market_data_records(client, request)
    if isinstance(request, ApplyMergeRequest):
        # 沪深与北交所报表互相独立；两张报表各自已有页级并发，外层只开 2 个任务。
        with ThreadPoolExecutor(max_workers=2) as pool:
            primary_future = pool.submit(fetch_data_records, client, request.primary)
            secondary_future = pool.submit(fetch_data_records, client, request.secondary)
            primary_page = primary_future.result()
            secondary_page = secondary_future.result()
        return merge_apply_pages(
            primary_page,
            secondary_page,
            primary_is_bj=request.primary_is_bj,
        )
    datacenter_request = cast(DatacenterRequest[DataRecord], request)
    try:
        page = fetch_report(client, datacenter_request)
    except IncompleteReportError as exc:
        if isinstance(exc.partial, ReportPage):
            exc.partial = DataRecordPage(
                datacenter_request.result_fields, exc.partial.total, exc.partial.items
            )
        raise
    return DataRecordPage(
        fields=datacenter_request.result_fields, total=page.total, items=page.items
    )


def fetch_fund_market_data_records(
    client: HttpClient, request: FundMarketRequest
) -> DataRecordPage:
    """读取旧版基金持仓汇总端点，并校验其页数与包络。

    上游只返回 ``pages``，没有总行数字段；因此取到最后一页后，用其页长补出精确总数。
    即使指定 ``limit`` 也会取最后一页，保证 ``DataRecordPage.total`` 准确，
    而返回内容仍只保留请求的前缀部分。
    """
    source = registry.EastMoneySource(client)
    for attempt in range(1, _ROUND_ATTEMPTS + 1):
        chunks = _fetch_fund_market_round(client, source, request)
        reason, total, items = _fund_market_result(chunks, request)
        if not reason:
            return DataRecordPage(fields=request.result_fields, total=total, items=items)
        if attempt < _ROUND_ATTEMPTS:
            log.info("基金持仓汇总分页不完整（%s），整轮重取", reason)

    partial = DataRecordPage(fields=request.result_fields, total=total, items=items)
    raise IncompleteReportError(request.report, partial, len(items), total, reason)


def _fetch_fund_market_round(
    client: HttpClient, source: registry.EastMoneySource, request: FundMarketRequest
) -> list[FundMarketPage]:
    retry_guard = PageRetryGuard()
    first = _fetch_fund_market_page(source, request.with_page(1), retry_guard)
    if first.pages == 0:
        return [first]

    if request.max_items > 0:
        result_page_count = min(
            first.pages, max(1, (request.max_items + request.page_size - 1) // request.page_size)
        )
    else:
        result_page_count = first.pages
    page_numbers = set(range(1, result_page_count + 1))
    # 实测包络只给出页数，因此调用方只要前缀时也要读真正的最后一页，
    # 用它的行数补出精确总数。
    page_numbers.add(first.pages)
    rest_numbers = sorted(page_numbers - {1})
    if not rest_numbers:
        return [first]
    workers = _effective_workers(
        REPORT_FETCH_WORKERS, client.available_proxies(request.url()), len(rest_numbers)
    )
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rest = list(
            pool.map(
                lambda page: _fetch_fund_market_page(source, request.with_page(page), retry_guard),
                rest_numbers,
            )
        )
    return [first, *rest]


def _fetch_fund_market_page(
    source: registry.EastMoneySource, request: FundMarketRequest, retry_guard: PageRetryGuard
) -> FundMarketPage:
    for attempt in range(1, _PAGE_ATTEMPTS + 1):
        try:
            with retry_guard.attempt():
                return source.fetch_fund_market_page(request)
        except ChannelError as exc:
            if isinstance(exc, UpstreamBusyError) or not exc.retryable or attempt == _PAGE_ATTEMPTS:
                raise
            log.info(
                "基金持仓汇总第 %d 页失败，%.1fs 后重取",
                request.page,
                _PAGE_RETRY_BACKOFF_SEC,
            )
            time.sleep(_PAGE_RETRY_BACKOFF_SEC)
    raise AssertionError("unreachable")  # pragma: no cover


def _fund_market_result(
    chunks: list[FundMarketPage], request: FundMarketRequest
) -> tuple[str, int, tuple[DataRecord, ...]]:
    """校验请求页、原始记录身份与条数，并返回前缀行。"""
    if not chunks:
        return "没有收到基金持仓汇总页", 0, ()
    by_page = {chunk.page: chunk for chunk in chunks}
    pages_set = {chunk.pages for chunk in chunks}
    if len(by_page) != len(chunks):
        return "页码重复", 0, _fund_market_items(chunks, request)
    if len(pages_set) != 1:
        return "各页报告的 pages 不一致", 0, _fund_market_items(chunks, request)

    pages = chunks[0].pages
    reported_totals = {chunk.reported_total for chunk in chunks if chunk.reported_total is not None}
    if len(reported_totals) > 1:
        return "各页上游总条数不一致", max(reported_totals), _fund_market_items(chunks, request)

    if pages == 0:
        if any(chunk.items for chunk in chunks):
            return "pages=0 但响应含记录", 0, ()
        reported_total = next(iter(reported_totals), 0)
        if reported_total != 0:
            return "pages=0 但上游总条数非零", reported_total, ()
        return "", 0, ()

    final_page = by_page.get(pages)
    if final_page is None:
        known_total = next(iter(reported_totals), 0)
        return "未取得末页，无法确认总条数", known_total, _fund_market_items(chunks, request)
    total = (
        next(iter(reported_totals))
        if reported_totals
        else (pages - 1) * request.page_size + len(final_page.items)
    )
    if total == 0:
        return "pages 大于 0 但总条数为 0", total, _fund_market_items(chunks, request)
    if (pages - 1) * request.page_size >= total or total > pages * request.page_size:
        return "pages 与总条数 / page_size 不匹配", total, _fund_market_items(chunks, request)
    expected_pages = (total + request.page_size - 1) // request.page_size
    if expected_pages != pages:
        return "pages 与上游总条数不匹配", total, _fund_market_items(chunks, request)

    for page, chunk in by_page.items():
        if page < 1 or page > pages:
            return "响应页码超出上游 pages", total, _fund_market_items(chunks, request)
        expected_count = (
            request.page_size if page < pages else total - (pages - 1) * request.page_size
        )
        if len(chunk.items) != expected_count:
            return (
                f"第 {page} 页记录数应为 {expected_count}，实际为 {len(chunk.items)}",
                total,
                _fund_market_items(chunks, request),
            )

    result_page_count = min(
        pages,
        max(1, (request.max_items + request.page_size - 1) // request.page_size)
        if request.max_items > 0
        else pages,
    )
    expected_result_pages = set(range(1, result_page_count + 1))
    if not expected_result_pages.issubset(by_page):
        return "查询结果页缺失", total, _fund_market_items(chunks, request)

    identities = [identity for chunk in chunks for identity in chunk.identities]
    if len(identities) != sum(len(chunk.items) for chunk in chunks):
        return "缺少原始身份字段", total, _fund_market_items(chunks, request)
    if len(set(identities)) != len(identities):
        return (
            "原始身份重复，可能存在重复页或上游分页漂移",
            total,
            _fund_market_items(chunks, request),
        )

    items = tuple(item for page in range(1, result_page_count + 1) for item in by_page[page].items)
    if request.max_items > 0:
        items = items[: request.max_items]
    expected_items = min(total, request.max_items) if request.max_items > 0 else total
    if len(items) != expected_items:
        return "返回记录数与 limit / 总条数不匹配", total, items
    return "", total, items


def _fund_market_items(
    chunks: list[FundMarketPage], request: FundMarketRequest
) -> tuple[DataRecord, ...]:
    by_page = {chunk.page: chunk for chunk in chunks}
    items = tuple(item for page in sorted(by_page) for item in by_page[page].items)
    return items[: request.max_items] if request.max_items > 0 else items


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
    """按公告 API 的 total_hits 翻页；日期都留空时取最近一个有公告的完整自然日（跳过今天）。

    每轮固定首页总量，检查后续页总量、条数和真实公告身份；不完整时整轮重取一次，
    仍不完整抛 ``IncompleteReportError``，``partial`` 保留最后一轮的原始记录顺序。
    """
    source = registry.EastMoneySource(client)
    retry_guard = PageRetryGuard()
    if not request.start_date and not request.end_date:
        today = date.fromisoformat(beijing_today())
        for days_back in range(1, _NOTICE_DEFAULT_LOOKBACK_DAYS + 1):
            day = (today - timedelta(days=days_back)).isoformat()
            probe = replace(request, start_date=day, end_date=day, page=1)
            total, first = _fetch_notice_page(source, probe, retry_guard)
            if total > 0 or first:
                request = probe
                break
        else:
            return ReportPage(total=0, items=())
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
    raw_records = tuple(item for _, items in chunks for item in items)
    # 首页 total 是本次调用的快照上限：公告当天持续新增时只截断多出的记录，
    # 不把整轮结果判为失败；总量回退、缺页和重复身份仍显式报错。
    page = ReportPage(total=total, items=raw_records[: max(total, 0)])
    if total < 0 or (total == 0 and raw_records):
        return page, "返回条数与上游总数不一致"
    if any(chunk_total < total for chunk_total, _ in chunks):
        return page, "上游总数回退，数据可能缺失"
    if len(raw_records) < total:
        return page, "返回条数少于首页快照总数"
    if len(raw_records) > total:
        log.info("公告翻页期间上游新增 %d 条，按首页快照截断", len(raw_records) - total)
    for index, (_, items) in enumerate(chunks):
        expected = min(request.page_size, max(0, total - index * request.page_size))
        if index < len(chunks) - 1:
            if len(items) != request.page_size:
                return page, "单页条数与上游总数不一致"
        elif len(items) < expected:
            return page, "返回条数少于首页快照总数"
    # 来源层把真实 art_code 放在详情 URL 的末段；同一公告即使关联不同证券，身份仍相同。
    identities = [item.url.rsplit("/", 1)[-1] for item in page.items]
    if len(set(identities)) != len(identities):
        return page, "公告身份重复，可能存在重复页或分页漂移"
    return page, ""
