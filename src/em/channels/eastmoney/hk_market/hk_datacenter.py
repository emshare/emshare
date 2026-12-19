"""港股 F10 数据中心请求与分页取数公共部分。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    Column,
    is_answer,
    is_busy,
    is_query_error,
    record_request,
    text,
    to_report_chunk,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.request import DatacenterRequest
from em.core.errors import (
    IncompleteReportError,
    InvalidContentError,
    QueryRejectedError,
    UpstreamBusyError,
)
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage


def f10_record_request(
    report: str,
    columns: tuple[Column, ...],
    *,
    filter: str = "",
    sort: tuple[tuple[str, int], ...] = (),
    page_size: int = config.DATACENTER_PAGE_SIZE,
    identity_columns: tuple[str, ...] = (),
    strict_pagination: bool = False,
    output_columns: tuple[Column, ...] | None = None,
) -> DatacenterRequest[DataRecord]:
    """构造港股 F10 报表请求：统一主机、路径与 F10 参数。"""
    if output_columns is None:
        return record_request(
            report,
            columns,
            filter=filter,
            sort=sort,
            page_size=page_size,
            identity_columns=identity_columns,
            strict_pagination=strict_pagination,
            host=config.SECURITIES_DATACENTER_HOST,
            path=config.SECURITIES_DATACENTER_PATH,
            source="F10",
            client="PC",
            version=config.F10_DATACENTER_VERSION,
        )
    return record_request(
        report,
        (*columns, *output_columns),
        filter=filter,
        sort=sort,
        page_size=page_size,
        identity_columns=identity_columns,
        strict_pagination=strict_pagination,
        host=config.SECURITIES_DATACENTER_HOST,
        path=config.SECURITIES_DATACENTER_PATH,
        source="F10",
        client="PC",
        version=config.F10_DATACENTER_VERSION,
    )


def f10_raw_request(
    report: str,
    columns: tuple[str, ...],
    *,
    filter: str = "",
    sort: tuple[tuple[str, int], ...] = (),
    page_size: int = config.DATACENTER_PAGE_SIZE,
) -> DatacenterRequest[dict[str, Any]]:
    """构造只取原始行的港股 F10 请求（用于财报摘要等非标准表形）。"""
    return DatacenterRequest(
        report=report,
        columns=columns,
        mapper=lambda row: row,
        filter=filter,
        sort_columns=tuple(column for column, _ in sort),
        sort_types=tuple(direction for _, direction in sort),
        page_size=page_size,
        host=config.SECURITIES_DATACENTER_HOST,
        path=config.SECURITIES_DATACENTER_PATH,
        source="F10",
        client="PC",
        version=config.F10_DATACENTER_VERSION,
    )


def _validate_datacenter(text: str) -> bool:
    data = parse_jsonp(text)
    if is_busy(data):
        raise UpstreamBusyError("数据中心返回 9701 服务器繁忙")
    return is_answer(data)


def fetch_raw_datacenter(client: HttpClient, request: DatacenterRequest[Any]) -> dict[str, Any]:
    """取一页原始数据中心响应并拒绝查询错误；返回完整响应体。"""
    text = client.get_text(
        request.url(),
        request.params(),
        config.HEADERS,
        _validate_datacenter,
        read_timeout=config.DATACENTER_READ_TIMEOUT_SEC,
    )
    data = parse_jsonp(text)
    if is_query_error(data if isinstance(data, dict) else {}):
        code = data.get("code") if isinstance(data, dict) else None
        message = data.get("message") if isinstance(data, dict) else ""
        raise QueryRejectedError(
            f"数据中心拒绝了查询（报表 {request.report}）：code={code} {str(message)[:120]}"
        )
    return data if isinstance(data, dict) else {}


def fetch_datacenter_records(
    client: HttpClient, request: DatacenterRequest[DataRecord]
) -> DataRecordPage:
    """按总页数顺序翻完全部页，校验总数、页长与记录身份。"""
    result_fields = request.result_fields

    def page_response(
        current: DatacenterRequest[DataRecord],
    ) -> tuple[int, int, tuple[DataRecord, ...], tuple[str, ...], tuple[str, ...]]:
        data = fetch_raw_datacenter(client, current)
        chunk = to_report_chunk(data, current.mapper, current.identity_columns)
        return chunk.total, chunk.pages, chunk.items, chunk.keys, chunk.identities

    def incomplete(
        reason: str, total: int, items: tuple[DataRecord, ...], fetched: int
    ) -> IncompleteReportError:
        partial = DataRecordPage(result_fields, total, items)
        return IncompleteReportError(request.report, partial, fetched, total, reason)

    chunks: list[tuple[tuple[DataRecord, ...], tuple[str, ...], tuple[str, ...]]] = []

    def collected_items() -> tuple[DataRecord, ...]:
        return tuple(item for items, _, _ in chunks for item in items)

    total, pages, first_items, first_keys, first_ids = page_response(request)
    if total < 0 or pages < 0:
        raise incomplete("总数或页数为负", max(total, 0), (), 0)
    expected_pages = (total + request.page_size - 1) // request.page_size if total > 0 else 0
    if pages != expected_pages:
        raise incomplete(
            f"页数与总数不一致：pages={pages}，期望 {expected_pages}",
            max(total, 0),
            first_items,
            len(first_items),
        )
    if total == 0:
        if first_items:
            raise incomplete("total=0 但返回了记录", 0, first_items, len(first_items))
        return DataRecordPage(result_fields, 0, ())
    expected_first = min(request.page_size, total)
    if len(first_items) != expected_first:
        raise incomplete("首页条数与上游总数不一致", total, first_items, len(first_items))
    chunks.append((first_items, first_keys, first_ids))
    for page in range(2, pages + 1):
        page_total, page_pages, page_items, page_keys, page_ids = page_response(
            request.with_page(page)
        )
        if page_total != total or page_pages != pages:
            collected = collected_items()
            raise incomplete("翻页期间总数或页数变化", total, collected, len(collected))
        expected = min(request.page_size, max(0, total - (page - 1) * request.page_size))
        if len(page_items) != expected:
            collected = collected_items()
            raise incomplete(f"第 {page} 页条数与上游总数不一致", total, collected, len(collected))
        chunks.append((page_items, page_keys, page_ids))
    items = tuple(item for chunk_items, _, _ in chunks for item in chunk_items)
    if len(items) != total:
        raise incomplete("返回条数与上游总数不一致", total, items, len(items))
    if request.identity_columns:
        identities = [identity for _, _, ids in chunks for identity in ids]
        if len(set(identities)) != len(identities):
            raise incomplete("记录身份重复，可能存在重复页或分页漂移", total, items, len(items))
    else:
        keys = [key for _, chunk_keys, _ in chunks for key in chunk_keys]
        if len(set(keys)) != len(keys):
            raise incomplete("跨页出现完全相同的原始行", total, items, len(items))
    return DataRecordPage(result_fields, total, items)


def fetch_hk_report_currencies(client: HttpClient, code: str) -> dict[str, str]:
    """读取港股财报摘要的全部报告期币种（报告期 YYYY-MM-DD → 币种中文名）。

    逐页读取摘要并校验 ``count/pages/页长``；同一报告期出现不同币种时显式报错，
    避免不同会计准则/报告类型行按响应顺序静默覆盖。
    """
    request = f10_raw_request(
        "RPT_CUSTOM_HKSK_APPFN_CASHFLOW_SUMMARY",
        (
            "SECUCODE",
            "SECURITY_CODE",
            "SECURITY_NAME_ABBR",
            "START_DATE",
            "REPORT_DATE",
            "FISCAL_YEAR",
            "CURRENCY",
            "ACCOUNT_STANDARD",
            "REPORT_TYPE",
        ),
        filter=f'(SECUCODE="{code}.HK")',
        page_size=config.DATACENTER_PAGE_SIZE,
    )
    rows: list[Any] = []
    total = 0
    pages = 0
    page = 1
    while True:
        current = request if page == 1 else request.with_page(page)
        data = fetch_raw_datacenter(client, current)
        raw_result = data.get("result")
        if raw_result is None:
            raw_result = {}
        if not isinstance(raw_result, dict):
            raise InvalidContentError("港股财报摘要 result 不是对象")
        page_total = int(raw_result.get("count") or 0)
        page_pages = int(raw_result.get("pages") or 0)
        page_rows = raw_result.get("data") or []
        if not isinstance(page_rows, list):
            raise InvalidContentError("港股财报摘要 result.data 不是列表")
        if page_total < 0 or page_pages < 0:
            raise InvalidContentError("港股财报摘要 count/pages 非法")
        expected_pages = (
            (page_total + request.page_size - 1) // request.page_size if page_total > 0 else 0
        )
        if page_pages != expected_pages:
            raise InvalidContentError(
                f"港股财报摘要页数与总数不一致：pages={page_pages}，期望 {expected_pages}"
            )
        if page == 1:
            total, pages = page_total, page_pages
            if total == 0 and page_rows:
                raise InvalidContentError("港股财报摘要 total=0 但返回了记录")
        elif page_total != total or page_pages != pages:
            raise InvalidContentError("港股财报摘要翻页期间总数或页数变化")
        expected_rows = min(request.page_size, total - (page - 1) * request.page_size)
        if len(page_rows) != max(0, expected_rows):
            raise InvalidContentError(f"港股财报摘要第 {page} 页条数与总数不一致")
        rows.extend(page_rows)
        if page >= pages:
            break
        page += 1
    currencies: dict[str, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        reports = row.get("REPORT_LIST")
        if not isinstance(reports, list):
            continue
        for report in reports:
            if not isinstance(report, dict):
                continue
            report_date = text(report.get("REPORT_DATE"))
            if not report_date:
                continue
            report_date = report_date[:10].replace("/", "-")
            currency = text(report.get("CURRENCY"))
            if not currency:
                continue
            previous = currencies.get(report_date)
            if previous is not None and previous != currency:
                raise InvalidContentError(
                    f"港股财报摘要同一报告期 {report_date} 币种冲突：{previous!r} / {currency!r}"
                )
            currencies[report_date] = currency
    return currencies


def column_mapper(
    columns: tuple[Column, ...],
) -> tuple[tuple[str, ...], Callable[[dict[str, Any]], DataRecord]]:
    """按列声明生成 DataRecord 映射器，供非标准字段集报表复用。"""
    result_fields = tuple(column.field for column in columns)

    def mapper(row: dict[str, Any]) -> DataRecord:
        values: list[Any] = []
        for column in columns:
            if isinstance(column.source, tuple):
                values.append(column.convert(tuple(row.get(source) for source in column.source)))
            else:
                values.append(column.convert(row.get(column.source)))
        return DataRecord(result_fields, tuple(values))

    return result_fields, mapper
