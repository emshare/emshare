"""美股 F10 数据中心请求与分页取数公共部分（datacenter /securities 路径）。"""

from __future__ import annotations

import re
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import (
    is_answer,
    is_busy,
    is_query_error,
    text,
    to_report_chunk,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.request import DatacenterRequest
from em.core.errors import (
    IncompleteReportError,
    InvalidContentError,
    QueryRejectedError,
    SecurityNotFoundError,
    UpstreamBusyError,
)
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage

US_INDICATOR_FIELDS = (
    "secucode",
    "code",
    "name",
    "org_code",
    "inner_code",
    "accounting_standard",
    "accounting_standard_code",
    "notice_date",
    "start_date",
    "report_date",
    "std_report_date",
    "fiscal_year",
    "currency",
    "currency_code",
    "date_type",
    "date_type_code",
    "report_type",
    "report_data_type",
    "orgtype",
    "operate_income",
    "operate_income_yoy",
    "gross_profit",
    "gross_profit_yoy",
    "gross_profit_ratio",
    "net_profit_ratio",
    "accounts_rece_tr",
    "inventory_tr",
    "total_assets_tr",
    "accounts_rece_tdays",
    "inventory_tdays",
    "total_assets_tdays",
    "roe_avg",
    "roe_avg_yoy",
    "current_ratio",
    "speed_ratio",
    "ocf_liqdebt",
    "debt_asset_ratio",
    "debt_asset_ratio_yoy",
    "current_ratio_yoy",
    "speed_ratio_yoy",
    "gross_profit_ratio_yoy",
    "net_profit_ratio_yoy",
    "total_income",
    "total_income_yoy",
    "premium_income",
    "premium_income_yoy",
    "payout_ratio",
    "capital_ratio",
    "roe",
    "roe_yoy",
    "debt_ratio",
    "debt_ratio_yoy",
    "parent_holder_netprofit",
    "parent_holder_netprofit_yoy",
    "basic_eps",
    "basic_eps_yoy",
    "diluted_eps",
    "roa",
    "roa_yoy",
    "equity_ratio",
)

US_REPORT_FIELDS = (
    "secucode",
    "code",
    "name",
    "report_date",
    "report_type",
    "report",
    "std_item_code",
    "amount",
    "item_name",
)


def us_raw_request(
    report: str,
    columns: tuple[str, ...],
    *,
    filter: str = "",
    sort: tuple[tuple[str, int], ...] = (),
    page_size: int = config.DATACENTER_PAGE_SIZE,
    source: str = "SECURITIES",
    version: str = config.US_F10_DATACENTER_VERSION,
) -> DatacenterRequest[dict[str, Any]]:
    """构造美股 F10 原始行请求（用于 profile 等非标准表形）。"""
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
        source=source,
        client="PC",
        version=version,
    )


def _validate_datacenter(text: str) -> bool:
    data = parse_jsonp(text)
    if is_busy(data):
        raise UpstreamBusyError("数据中心返回 9701 服务器繁忙")
    return is_answer(data)


def fetch_us_raw(client: HttpClient, request: DatacenterRequest[Any]) -> dict[str, Any]:
    """取一页原始美股 F10 响应并拒绝查询错误；返回完整响应体。"""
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


def fetch_us_datacenter_records(
    client: HttpClient, request: DatacenterRequest[DataRecord]
) -> DataRecordPage:
    """按总页数顺序翻完全部页，校验总数、页长与记录身份。"""
    result_fields = request.result_fields

    def page_response(
        current: DatacenterRequest[DataRecord],
    ) -> tuple[int, int, tuple[DataRecord, ...], tuple[str, ...], tuple[str, ...]]:
        data = fetch_us_raw(client, current)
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


def us_profile_request(code: str) -> DatacenterRequest[dict[str, Any]]:
    """按 ticker 查询美股证券的 SECUCODE（如 TSLA→TSLA.O、BRK_A→BRK_A.N）。"""
    return us_raw_request(
        "RPT_USF10_INFO_ORGPROFILE",
        (
            "SECUCODE",
            "SECURITY_CODE",
            "ORG_CODE",
            "SECURITY_INNER_CODE",
            "ORG_NAME",
            "ORG_EN_ABBR",
        ),
        filter=f'(SECURITY_CODE="{code}")',
        page_size=200,
        source="F10",
        version=config.F10_DATACENTER_VERSION,
    )


_TICKER_RE = re.compile(r"^[A-Z0-9]+(_[A-Z0-9]+)*$")


def validate_us_ticker(code: object) -> str:
    """校验美股 ticker：允许 BRK_A 下划线形式，显式拒绝点号形式。"""
    if not isinstance(code, str) or not code.strip():
        raise ValueError("美股代码 code 不能为空")
    value = code.strip()
    if "." in value:
        raise ValueError(f"美股代码不能使用点号形式，请使用下划线形式（如 BRK_A），收到 {value!r}")
    normalized = value.upper()
    if not _TICKER_RE.fullmatch(normalized):
        raise ValueError(f"美股代码仅支持字母、数字与单下划线（如 TSLA / BRK_A），收到 {value!r}")
    return normalized


def resolve_us_secucode(client: HttpClient, code: str) -> str:
    """通过 F10 profile 把 ticker 解析为上游正式 SECUCODE（如 TSLA.O / BRK_A.N）。"""
    data = fetch_us_raw(client, us_profile_request(code))
    rows = (data.get("result") or {}).get("data") or []
    if not rows:
        raise SecurityNotFoundError(f"未找到美股证券资料：code={code}")
    secucode = text(rows[0].get("SECUCODE")) if isinstance(rows[0], dict) else None
    if not secucode:
        raise InvalidContentError("美股证券资料响应缺少 SECUCODE")
    return secucode


__all__ = [
    "US_INDICATOR_FIELDS",
    "US_REPORT_FIELDS",
    "fetch_us_datacenter_records",
    "fetch_us_raw",
    "resolve_us_secucode",
    "us_profile_request",
    "us_raw_request",
    "validate_us_ticker",
]
