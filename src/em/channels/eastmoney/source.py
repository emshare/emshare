"""东财列表取数来源：请求 -> 传输 -> 映射，返回领域模型。"""

import logging
from collections.abc import Callable
from typing import Any, TypeVar, cast

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_boards.board_constituent_full.board_constituent_full_em import (
    fetch_board_constituent_full_request,
)
from em.channels.eastmoney.ashare_boards.board_list_full.board_list_full_em import (
    fetch_board_list_full_request,
)
from em.channels.eastmoney.ashare_boards.board_spot.board_spot_em import (
    BoardSpotRequest,
    fetch_board_spot_request,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    ActionInConcertRequest,
    is_action_in_concert_response,
    parse_action_in_concert_json,
    parse_action_in_concert_page,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_top10.shareholder_top10_em import (
    ShareholderTop10Request,
    fetch_shareholder_top10_request,
)
from em.channels.eastmoney.ashare_stocks.stock_list_full.stock_list_full_em import (
    fetch_stock_list_full_request,
)
from em.channels.eastmoney.datacenter import (
    ReportChunk,
    is_answer,
    is_query_error,
    to_report_chunk,
    validate_datacenter,
)
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketPage,
    FundMarketRequest,
    is_fund_market_envelope,
    parse_fund_market_page,
)
from em.channels.eastmoney.hk_market.hk_famous_spot.hk_famous_spot_em import (
    HkFamousSpotRequest,
    fetch_hk_famous_spot_request,
)
from em.channels.eastmoney.hk_market.hk_financial_indicator.hk_financial_indicator_em import (
    HkFinancialIndicatorRequest,
    fetch_hk_financial_indicator_request,
)
from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import (
    HkHotRankRequest,
    fetch_hk_hot_rank_request,
)
from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import (
    HkProfileRequest,
    fetch_hk_profile_request,
)
from em.channels.eastmoney.hk_market.hk_stock_list_full.hk_stock_list_full_em import (
    fetch_hk_stock_list_full_request,
)
from em.channels.eastmoney.mapping import (
    is_ok,
    is_security_not_found,
    parse_jsonp,
    to_board_changes_page,
    to_board_fund_flow_series,
    to_board_list_page,
    to_fund_flow_series,
    to_fund_list_page,
    to_hk_stock_list_page,
    to_hsgt_fund_min_series,
    to_index_list_page,
    to_intraday_series,
    to_kline_series,
    to_limit_pool_page,
    to_quote_page,
    to_stock_bid_ask,
    to_stock_changes_page,
    to_stock_info,
    to_trend_series,
)
from em.channels.eastmoney.request import (
    BoardChangesRequest,
    ClistRequest,
    DatacenterRequest,
    FundFlowRequest,
    HsgtFundMinRequest,
    IntradayRequest,
    KlineRequest,
    LimitPoolRequest,
    NoticeRequest,
    StockChangesRequest,
    StockGetRequest,
    TrendsRequest,
)
from em.core.errors import (
    InvalidContentError,
    QueryRejectedError,
    SecurityNotFoundError,
    UpstreamBusyError,
)
from em.core.transport import HttpClient
from em.domain.models import (
    BoardChangesPage,
    BoardConstituentPage,
    BoardFundFlowSeries,
    BoardListFullPage,
    BoardListPage,
    BoardSpot,
    DataRecord,
    DataRecordPage,
    FundFlowSeries,
    FundListPage,
    HkStockListFullPage,
    HkStockListPage,
    HsgtFundMinSeries,
    IndexListPage,
    IntradaySeries,
    KlineSeries,
    LimitPoolPage,
    QuotePage,
    StockBidAsk,
    StockChangesPage,
    StockInfo,
    StockListFullPage,
    StockNotice,
    TrendSeries,
)

T = TypeVar("T")

log = logging.getLogger(__name__)


def _is_valid_payload(text: str) -> bool:
    """传输层协议校验：东财所有接口成功时均为 JSON/JSONP 且 rc==0。

    放在传输层而非映射层：HTTP 200 的代理劫持页在此即判失败，
    让路由把坏代理 IP 拉黑并换 IP，而不是误记一次成功。
    """
    return is_ok(parse_jsonp(text))


def _is_valid_stock_get(text: str) -> bool:
    """stock/get 的协议校验：rc==0，或上游明确回复"查无此券"（rc 100 / 102 且 data 为 null）。

    后者是正常协议而非劫持页：若按 rc!=0 判失败，会把好 IP 拉黑并换 IP 重试到耗尽。
    """
    data = parse_jsonp(text)
    return is_ok(data) or is_security_not_found(data)


def _is_valid_kline(text: str) -> bool:
    """kline 的协议校验：rc==0，或上游明确回复"查无此券"（rc 100 / 102 且 data 为 null）。

    后者是正常协议而非劫持页：若按 rc!=0 判失败，会把好 IP 拉黑并换 IP 重试到耗尽。
    """
    data = parse_jsonp(text)
    return is_ok(data) or is_security_not_found(data)


def _fetch_json(
    client: HttpClient,
    request: Any,
    read_timeout: float | None = None,
    validator: Callable[[str], bool] = _is_valid_payload,
) -> dict[str, Any]:
    """取文本 → 解析为 JSON 字典（协议校验已在传输层完成，此处只做解析）。

    ``read_timeout`` 端点级读预算下限，供大响应体接口（如 K 线全量序列）声明。
    """
    text = client.get_text(
        request.url(),
        request.params(),
        config.HEADERS,
        validator,
        read_timeout=read_timeout,
    )
    return parse_jsonp(text)  # type: ignore[return-value]


def _fetch_stock_get(client: HttpClient, request: StockGetRequest) -> dict[str, Any]:
    data = _fetch_json(client, request, validator=_is_valid_stock_get)
    if is_security_not_found(data):
        raise SecurityNotFoundError(
            f"证券不存在：secid={request.secid}（上游 rc={data.get('rc')}）"
        )
    return data


def _is_valid_datacenter(text: str) -> bool:
    """数据中心协议校验：0 / 9201 / 9501 / 200 是上游的正常答复（见 ``datacenter.is_answer``）。

    9201 查无数据与 9501 / 200 查询写错若按失败处理，会把好 IP 拉黑并换 IP 重试到耗尽。
    """
    return is_answer(parse_jsonp(text))


def _validate_datacenter(text: str) -> bool:
    """兼容既有私有入口：转调公共 ``validate_datacenter``。"""
    return validate_datacenter(text)


def _is_valid_notice(text: str) -> bool:
    data = parse_jsonp(text)
    return (
        isinstance(data, dict) and isinstance(data.get("data"), dict) and data.get("success") == 1
    )


def _is_valid_fund_market(text: str) -> bool:
    """基金持仓汇总使用顶层 success/data/pages 包络。"""
    return is_fund_market_envelope(parse_jsonp(text))


class EastMoneySource:
    """单个 clist 请求的取数来源（分页由上层驱动）。"""

    name = "eastmoney"

    def __init__(self, client: HttpClient) -> None:
        self._client = client

    def fetch_page(self, request: ClistRequest, flow_field: str = "f62") -> QuotePage:
        data = _fetch_json(self._client, request)
        return to_quote_page(data, flow_field)

    def fetch_board_constituent_full(self, request: ClistRequest) -> BoardConstituentPage:
        return fetch_board_constituent_full_request(self._client, request)

    def fetch_board_list_full(self, request: ClistRequest) -> BoardListFullPage:
        return fetch_board_list_full_request(self._client, request)

    def fetch_stock_list_full(self, request: ClistRequest) -> StockListFullPage:
        return fetch_stock_list_full_request(self._client, request)

    def fetch_hk_stock_list_full(self, request: ClistRequest) -> HkStockListFullPage:
        return fetch_hk_stock_list_full_request(self._client, request)

    def fetch_kline(self, request: KlineRequest) -> KlineSeries:
        # 全量序列（单请求无分页）：用更大的读预算，避免首轮就被判超时
        data = _fetch_json(self._client, request, config.KLINE_READ_TIMEOUT_SEC, _is_valid_kline)
        if is_security_not_found(data):
            raise SecurityNotFoundError(
                f"证券不存在：secid={request.secid}（上游 rc={data.get('rc')}）"
            )
        return to_kline_series(data, request.period, request.adjust)

    def fetch_trends(self, request: TrendsRequest) -> TrendSeries:
        data = _fetch_json(self._client, request, validator=_is_valid_stock_get)
        if is_security_not_found(data):
            raise SecurityNotFoundError(
                f"证券不存在：secid={request.secid}（上游 rc={data.get('rc')}）"
            )
        return to_trend_series(data, request.ndays)

    def fetch_intraday(self, request: IntradayRequest) -> IntradaySeries:
        data = _fetch_json(
            self._client,
            request,
            config.KLINE_READ_TIMEOUT_SEC,
            _is_valid_stock_get,
        )
        if is_security_not_found(data):
            raise SecurityNotFoundError(
                f"证券不存在：secid={request.secid}（上游 rc={data.get('rc')}）"
            )
        return to_intraday_series(data)

    def fetch_hsgt_fund_min(self, request: HsgtFundMinRequest) -> HsgtFundMinSeries:
        data = _fetch_json(self._client, request)
        return to_hsgt_fund_min_series(data, request.market)

    def fetch_fund_flow(self, request: FundFlowRequest) -> FundFlowSeries:
        data = _fetch_json(self._client, request)
        return to_fund_flow_series(data, request.market)

    def fetch_board_fund_flow(self, request: FundFlowRequest) -> BoardFundFlowSeries:
        data = _fetch_json(self._client, request)
        return to_board_fund_flow_series(data)

    def fetch_board_list(self, request: ClistRequest) -> BoardListPage:
        data = _fetch_json(self._client, request)
        return to_board_list_page(data)

    def fetch_index_list(self, request: ClistRequest) -> IndexListPage:
        data = _fetch_json(self._client, request)
        return to_index_list_page(data)

    def fetch_hk_stock_list(self, request: ClistRequest) -> HkStockListPage:
        data = _fetch_json(self._client, request)
        return to_hk_stock_list_page(data, request.fltt)

    def fetch_hk_hot_rank(self, request: HkHotRankRequest) -> DataRecordPage:
        return fetch_hk_hot_rank_request(self._client, request)

    def fetch_hk_profile(self, request: HkProfileRequest) -> DataRecordPage:
        return fetch_hk_profile_request(self._client, request)

    def fetch_hk_financial_indicator(self, request: HkFinancialIndicatorRequest) -> DataRecordPage:
        return fetch_hk_financial_indicator_request(self._client, request)

    def fetch_hk_famous_spot(self, request: HkFamousSpotRequest) -> HkStockListPage:
        return fetch_hk_famous_spot_request(self._client, request)

    def fetch_shareholder_top10(self, request: ShareholderTop10Request) -> DataRecordPage:
        return fetch_shareholder_top10_request(self._client, request)

    def fetch_fund_list(self, request: ClistRequest) -> FundListPage:
        data = _fetch_json(self._client, request)
        return to_fund_list_page(data)

    def fetch_limit_pool(self, request: LimitPoolRequest) -> LimitPoolPage:
        data = _fetch_json(self._client, request)
        return to_limit_pool_page(data, request.pool_type, request.date)

    def fetch_stock_info(self, request: StockGetRequest) -> StockInfo:
        return to_stock_info(_fetch_stock_get(self._client, request), request.market)

    def fetch_stock_bid_ask(self, request: StockGetRequest) -> StockBidAsk:
        return to_stock_bid_ask(_fetch_stock_get(self._client, request), request.market)

    def fetch_board_spot(self, request: BoardSpotRequest) -> BoardSpot:
        return fetch_board_spot_request(self._client, request)

    def fetch_stock_changes(self, request: StockChangesRequest) -> StockChangesPage:
        # 一次取全量，响应体与 K 线同量级：声明更大的读预算
        data = _fetch_json(self._client, request, config.CHANGES_READ_TIMEOUT_SEC)
        return to_stock_changes_page(data, request.change_type)

    def fetch_board_changes(self, request: BoardChangesRequest) -> BoardChangesPage:
        data = _fetch_json(self._client, request, config.CHANGES_READ_TIMEOUT_SEC)
        return to_board_changes_page(data)

    def fetch_report_page(
        self, request: DatacenterRequest[T] | ActionInConcertRequest
    ) -> ReportChunk[T]:
        """数据中心报表的一页（翻页由上层驱动）。查询写错（9501 / 200）抛 ``QueryRejectedError``：
        换 IP 也一样，不重试、不拉黑出口；查无数据（9201）返回空页。
        9701 抛 ``UpstreamBusyError``，由传输层按出口情况决定是否短暂重试。"""
        if isinstance(request, ActionInConcertRequest):
            return cast(ReportChunk[T], self.fetch_action_in_concert_page(request))
        try:
            data = _fetch_json(
                self._client, request, config.DATACENTER_READ_TIMEOUT_SEC, _validate_datacenter
            )
        except UpstreamBusyError:
            log.warning("数据中心报表 %s 上游繁忙（9701 服务器繁忙）", request.report)
            raise UpstreamBusyError(
                f"数据中心报表 {request.report} 上游繁忙（9701 服务器繁忙），请稍后重试"
            ) from None
        if is_query_error(data):
            raise QueryRejectedError(
                f"数据中心拒绝了查询（报表 {request.report}）："
                f"code={data.get('code')} {str(data.get('message') or '')[:120]}"
            )
        return to_report_chunk(data, request.mapper, request.identity_columns)

    def fetch_action_in_concert_page(
        self, request: ActionInConcertRequest
    ) -> ReportChunk[DataRecord]:
        text = self._client.get_text(
            request.url(),
            request.params(),
            config.HEADERS,
            is_action_in_concert_response,
            read_timeout=config.DATACENTER_READ_TIMEOUT_SEC,
        )
        payload = parse_action_in_concert_json(text)
        if not isinstance(payload, dict):
            raise InvalidContentError("一致行动人响应不是有效 JSON / JSONP")
        if payload.get("success") is not True or payload.get("code") != 0:
            raise QueryRejectedError(
                f"一致行动人查询被上游拒绝：{str(payload.get('message') or '')[:120]}"
            )
        return parse_action_in_concert_page(payload, request)

    def fetch_fund_market_page(self, request: FundMarketRequest) -> FundMarketPage:
        """取旧版基金持仓汇总的一页，并校验原始行身份。"""
        data = _fetch_json(
            self._client,
            request,
            config.DATACENTER_READ_TIMEOUT_SEC,
            _is_valid_fund_market,
        )
        if not is_fund_market_envelope(data):
            raise InvalidContentError("基金持仓汇总响应不是预期的 success/data/pages 格式")
        return parse_fund_market_page(data, request)

    def fetch_notice_page(self, request: NoticeRequest) -> tuple[int, tuple[StockNotice, ...]]:
        """取公告接口一页，返回上游总条数和逐条映射结果。"""
        text = self._client.get_text(
            request.url(), request.params(), config.HEADERS, _is_valid_notice
        )
        payload = parse_jsonp(text)
        if not isinstance(payload, dict):
            raise ValueError("公告接口返回内容不是 JSON 对象")
        data = payload.get("data") or {}
        total = int(data.get("total_hits") or 0)
        records: list[StockNotice] = []
        for item in data.get("list") or []:
            columns = item.get("columns") or []
            codes = item.get("codes") or []
            selected_code: dict[str, Any] | None = None
            if len(codes) == 1:
                selected_code = codes[0]
            else:
                selected_code = next(
                    (code for code in codes if str(code.get("ann_type") or "").startswith("A")),
                    None,
                )
            if not columns or selected_code is None:
                continue
            code = str(selected_code.get("stock_code") or "")
            art_code = str(item.get("art_code") or "")
            if not code or not art_code:
                continue
            column = columns[0]
            records.append(
                StockNotice(
                    code=code,
                    name=selected_code.get("short_name"),
                    title=str(item.get("title") or ""),
                    notice_type=column.get("column_name"),
                    notice_date=str(item.get("notice_date") or "")[:10] or None,
                    url=config.NOTICE_DETAIL_URL.format(code=code, art_code=art_code),
                )
            )
        return total, tuple(records)
