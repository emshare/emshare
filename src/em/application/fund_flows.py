"""clist 资金流排行与大盘历史资金流的公开入口与自动翻页。"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from em.application.dataframe import (
    FUND_FLOW_RANK_COLUMNS_ZH,
    MAIN_FUND_FLOW_COLUMNS_ZH,
    MARKET_FUND_FLOW_COLUMNS_ZH,
    to_data_record_dataframe,
)
from em.application.reports import REPORT_FETCH_WORKERS, _effective_workers
from em.channels.eastmoney.ashare_indices.index_fund_flow.index_fund_flow_em import (
    fetch_index_fund_flow,
)
from em.channels.eastmoney.ashare_stocks.stock_fund_flow.stock_fund_flow_em import (
    stock_fund_flow_individual_rank_request,
    stock_fund_flow_main_request,
)
from em.channels.eastmoney.fund_flow_rankings import (
    _FLOW_FIELDS,
    _MAIN_FIELDS,
    _SECTOR_RANK_FIELDS,
    FundFlowRankRequest,
    _fetch_rank_page,
    _flow_record,
    _main_record,
    board_fund_flow_component_request,
    board_fund_flow_rank_request,
    index_fund_flow_request,
)
from em.core.errors import ChannelError, IncompleteReportError
from em.core.settings import Settings
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import (
    BoardFundFlowComponentQuery,
    BoardFundFlowRankQuery,
    IndexFundFlowQuery,
    StockFundFlowRankQuery,
    StockMainFundFlowQuery,
)

if TYPE_CHECKING:
    import pandas as pd


def fetch_flow_rank(
    client: HttpClient,
    request: FundFlowRankRequest,
    mapper: Callable[[dict[str, Any], int], DataRecord],
    fields: tuple[str, ...],
    rank_field: str | None = None,
) -> DataRecordPage:
    """取指定单页或自动翻完全部页，并校验总数与记录身份。

    自动模式下上游按代码稳定排序翻页，其余页按可用出口并发取回，收齐后按
    ``rank_field`` 降序重排并重编序号；单页模式保留上游指标排序，不重排。
    """
    first_total, first_items = _fetch_rank_page(client, request, mapper)
    if not request.automatic:
        return DataRecordPage(fields, first_total, first_items)
    page_count = (first_total + request.page_size - 1) // request.page_size
    page_numbers = range(2, page_count + 1)
    items = list(first_items)
    seen = {item.as_dict().get("code") for item in first_items}
    if len(seen) != len(first_items):
        partial = DataRecordPage(fields, first_total, tuple(items))
        raise IncompleteReportError(
            request.report, partial, len(items), first_total, "首页存在缺失或重复代码"
        )
    for page_number, result in zip(
        page_numbers, _fetch_rank_pages(client, request, mapper, page_numbers), strict=True
    ):
        if isinstance(result, ChannelError):
            partial = DataRecordPage(fields, first_total, tuple(items))
            raise IncompleteReportError(
                request.report,
                partial,
                len(items),
                first_total,
                f"第 {page_number} 页请求或解析失败：{result}",
            ) from result
        total, page_items = result
        if total != first_total:
            partial = DataRecordPage(fields, first_total, tuple(items))
            raise IncompleteReportError(
                request.report, partial, len(items), first_total, "跨页 total 漂移"
            )
        page_codes = [item.as_dict().get("code") for item in page_items]
        if len(set(page_codes)) != len(page_codes):
            partial = DataRecordPage(fields, first_total, tuple(items))
            raise IncompleteReportError(
                request.report, partial, len(items), first_total, f"第 {page_number} 页内代码重复"
            )
        repeated = [code for code in page_codes if code in seen]
        if repeated:
            partial = DataRecordPage(fields, first_total, tuple(items))
            raise IncompleteReportError(
                request.report,
                partial,
                len(items),
                first_total,
                f"跨页代码重复：{', '.join(map(str, repeated[:3]))}",
            )
        seen.update(page_codes)
        items.extend(page_items)
    if len(items) != first_total:
        partial = DataRecordPage(fields, first_total, tuple(items))
        raise IncompleteReportError(
            request.report, partial, len(items), first_total, "自动翻页后条数与 total 不一致"
        )
    if rank_field is not None:
        ordered = sorted(
            items,
            key=lambda item: (
                item.as_dict().get(rank_field) is not None,
                item.as_dict().get(rank_field) or 0,
            ),
            reverse=True,
        )
        items = [
            DataRecord(item.fields, (position, *item.values[1:]))
            for position, item in enumerate(ordered, start=1)
        ]
    return DataRecordPage(fields, first_total, tuple(items))


def _fetch_rank_pages(
    client: HttpClient,
    request: FundFlowRankRequest,
    mapper: Callable[[dict[str, Any], int], DataRecord],
    page_numbers: range,
) -> list[tuple[int, tuple[DataRecord, ...]] | ChannelError]:
    """并发取其余页；单页异常作为结果返回，保证已取页仍能保留在 partial 中。"""
    if not page_numbers:
        return []
    workers = _effective_workers(
        REPORT_FETCH_WORKERS, client.available_proxies(request.url), len(page_numbers)
    )

    def fetch(page_number: int) -> tuple[int, tuple[DataRecord, ...]] | ChannelError:
        try:
            return _fetch_rank_page(client, request.with_page(page_number), mapper)
        except ChannelError as exc:
            return exc

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fetch, page_numbers))


def _client(settings: Settings | None) -> HttpClient:
    from em.application.market_data import _build_client

    return _build_client(settings or Settings.from_env())


def stock_fund_flow_individual_rank_em(
    query: StockFundFlowRankQuery | None = None, settings: Settings | None = None
) -> DataRecordPage:
    query = query or StockFundFlowRankQuery()
    request = stock_fund_flow_individual_rank_request(query)

    def mapper(row: dict[str, Any], sequence: int) -> DataRecord:
        return _flow_record(row, request, sequence)

    return fetch_flow_rank(
        _client(settings),
        request,
        mapper,
        _FLOW_FIELDS,
        rank_field="main_net_inflow",
    )


def df_stock_fund_flow_individual_rank_em(
    query: StockFundFlowRankQuery | None = None,
    settings: Settings | None = None,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    page = stock_fund_flow_individual_rank_em(query, settings)
    return _to_dataframe(page, FUND_FLOW_RANK_COLUMNS_ZH, columns)


def stock_fund_flow_main_em(
    query: StockMainFundFlowQuery | None = None, settings: Settings | None = None
) -> DataRecordPage:
    query = query or StockMainFundFlowQuery()
    request = stock_fund_flow_main_request(query)
    return fetch_flow_rank(
        _client(settings),
        request,
        _main_record,
        _MAIN_FIELDS,
        rank_field="today_main_net_pct",
    )


def df_stock_fund_flow_main_em(
    query: StockMainFundFlowQuery | None = None,
    settings: Settings | None = None,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    page = stock_fund_flow_main_em(query, settings)
    return _to_dataframe(page, MAIN_FUND_FLOW_COLUMNS_ZH, columns)


def index_fund_flow_em(
    query: IndexFundFlowQuery | None = None, settings: Settings | None = None
) -> DataRecordPage:
    query = query or IndexFundFlowQuery()
    request = index_fund_flow_request(query)
    return fetch_index_fund_flow(_client(settings), request)


def df_index_fund_flow_em(
    query: IndexFundFlowQuery | None = None,
    settings: Settings | None = None,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    page = index_fund_flow_em(query, settings)
    return _to_dataframe(page, MARKET_FUND_FLOW_COLUMNS_ZH, columns)


def board_fund_flow_rank_em(
    query: BoardFundFlowRankQuery | None = None, settings: Settings | None = None
) -> DataRecordPage:
    query = query or BoardFundFlowRankQuery()
    request = board_fund_flow_rank_request(query)

    def mapper(row: dict[str, Any], sequence: int) -> DataRecord:
        return _flow_record(row, request, sequence, sector_rank=True)

    page = fetch_flow_rank(
        _client(settings),
        request,
        mapper,
        _SECTOR_RANK_FIELDS,
        rank_field="main_net_inflow",
    )
    return page


def df_board_fund_flow_rank_em(
    query: BoardFundFlowRankQuery | None = None,
    settings: Settings | None = None,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    page = board_fund_flow_rank_em(query, settings)
    return _to_dataframe(page, FUND_FLOW_RANK_COLUMNS_ZH, columns)


def board_fund_flow_component_em(
    query: BoardFundFlowComponentQuery | None = None, settings: Settings | None = None
) -> DataRecordPage:
    query = query or BoardFundFlowComponentQuery()
    if not isinstance(query.symbol, str) or not query.symbol.strip():
        raise ValueError("symbol 必须是板块代码或名称")
    if not isinstance(query.indicator, str) or query.indicator not in {"今日", "5日", "10日"}:
        raise ValueError("indicator 必须是 今日 / 5日 / 10日")
    from em.channels.eastmoney.request import positive_int

    if query.page is not None:
        positive_int(query.page, "page")
    positive_int(query.size, "size")
    if query.size > 100:
        raise ValueError("size 不能超过资金流排行接口 pageSize 上限 100")
    if not query.symbol.startswith("BK"):
        from em.application.resolve import resolve_board

        board = resolve_board(query.symbol, settings=settings)
        if board is None:
            raise ValueError(f"未找到板块：{query.symbol}")
        query = replace(query, symbol=board.code)
    request = board_fund_flow_component_request(query)

    def mapper(row: dict[str, Any], sequence: int) -> DataRecord:
        return _flow_record(row, request, sequence)

    return fetch_flow_rank(
        _client(settings),
        request,
        mapper,
        _FLOW_FIELDS,
        rank_field="main_net_inflow",
    )


def df_board_fund_flow_component_em(
    query: BoardFundFlowComponentQuery | None = None,
    settings: Settings | None = None,
    columns: dict[str, str] | None = None,
) -> pd.DataFrame:
    page = board_fund_flow_component_em(query, settings)
    return _to_dataframe(page, FUND_FLOW_RANK_COLUMNS_ZH, columns)


def _to_dataframe(
    page: DataRecordPage, naming: dict[str, str], columns: dict[str, str] | None
) -> pd.DataFrame:
    output_names = {
        field: (columns or {}).get(field, naming.get(field, field)) for field in page.fields
    }
    return to_data_record_dataframe(page, output_names)


__all__ = [
    "board_fund_flow_component_em",
    "board_fund_flow_rank_em",
    "df_board_fund_flow_component_em",
    "df_board_fund_flow_rank_em",
    "df_index_fund_flow_em",
    "df_stock_fund_flow_individual_rank_em",
    "df_stock_fund_flow_main_em",
    "index_fund_flow_em",
    "stock_fund_flow_individual_rank_em",
    "stock_fund_flow_main_em",
]
