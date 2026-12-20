"""命令行入口：解析参数、调用应用层服务、渲染领域模型。"""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import TypeVar

from em import __version__
from em.application import hints
from em.application.dataframe import CHANGE_TYPE_LABELS_ZH
from em.application.market_data import (
    billboard_detail_em,
    board_changes_em,
    board_constituent_em,
    board_constituent_full_em,
    board_fund_flow_em,
    board_industry_list_em,
    board_kline_em,
    board_list_full_em,
    board_spot_em,
    fund_list_em,
    hk_stock_list_em,
    hk_stock_list_full_em,
    index_list_em,
    pledge_data_em,
    shareholder_data_em,
    shareholder_top10_em,
    stock_bid_ask_em,
    stock_changes_em,
    stock_connect_em,
    stock_fund_flow_em,
    stock_info_em,
    stock_kline_em,
    stock_limit_pool_em,
    stock_list_all_em,
    stock_list_em,
    stock_list_full_em,
    stock_notices_em,
    stock_trends_em,
)
from em.channels.eastmoney.ashare_indices.index_list import INDEX_SERIES_FS
from em.channels.eastmoney.ashare_stocks.stock_changes import STOCK_CHANGE_TYPES
from em.channels.eastmoney.ashare_stocks.stock_limit_pool import (
    LIMIT_POOL_ENDPOINTS,
    resolve_date,
)
from em.channels.eastmoney.ashare_stocks.stock_list import MARKET_SCOPE_FS
from em.channels.eastmoney.config import (
    FQT_ADJUSTS,
    FUND_FLOW_FIELDS,
    KLINE_MARKET_IDS,
    KLT_PERIODS,
    MARKET_IDS,
    NOTICE_TYPE_CODES,
    TREND_MARKET_IDS,
)
from em.channels.eastmoney.datacenter import date_span
from em.channels.eastmoney.fund_market.fund_list import FUND_TYPE_FS
from em.channels.eastmoney.hk_market.hk_stock_list import HK_SCOPE_FS
from em.core import env
from em.core.errors import EmError
from em.core.settings import Settings
from em.domain.models import (
    BoardChangesPage,
    BoardConstituentPage,
    BoardFundFlowSeries,
    BoardListFullPage,
    BoardListPage,
    BoardSpot,
    DataRecordPage,
    FundFlowSeries,
    FundListPage,
    HkStockListFullPage,
    HkStockListPage,
    IndexListPage,
    Kline,
    KlineSeries,
    LimitPoolPage,
    LimitPoolStock,
    Quote,
    QuotePage,
    ReportPage,
    StockBidAsk,
    StockChangesPage,
    StockInfo,
    StockListFullPage,
    StockNotice,
    TrendSeries,
)
from em.domain.queries import (
    BillboardDetailQuery,
    BoardChangesQuery,
    BoardConstituentFullQuery,
    BoardFundFlowQuery,
    BoardKlineQuery,
    BoardListQuery,
    BoardQuery,
    BoardSpotQuery,
    FundFlowQuery,
    FundListQuery,
    HkStockListFullQuery,
    HkStockListQuery,
    IndexListQuery,
    KlineQuery,
    LimitPoolQuery,
    MarketQuery,
    PledgeQuery,
    ShareholderQuery,
    ShareholderTop10Query,
    StockBidAskQuery,
    StockChangesQuery,
    StockConnectQuery,
    StockInfoQuery,
    StockListFullQuery,
    StockNoticeQuery,
    TrendQuery,
)


def _fmt(value: float | int | None, pattern: str) -> str:
    return "-" if value is None else format(value, pattern)


def _fmt_amount(value: float | None) -> str:
    """把金额（元）格式化为 亿/万 友好字符串；``None`` 显示 ``-``。"""
    if value is None:
        return "-"
    if abs(value) >= 1e8:
        return f"{value / 1e8:.2f}亿"
    if abs(value) >= 1e4:
        return f"{value / 1e4:.2f}万"
    return f"{value:.2f}"


def _quote_line(quote: Quote) -> str:
    cols = [
        f"{quote.code:<8}",
        f"{quote.name:<10}",
        f"最新价:{_fmt(quote.price, '>8.2f')}",
        f"涨跌幅:{_fmt(quote.change_pct, '>6.2f')}%",
    ]
    if quote.main_net_inflow is not None:
        cols.append(f"主力净流入:{quote.main_net_inflow:>16.0f}")
    if quote.turnover is not None:
        cols.append(f"成交额:{quote.turnover:>16.0f}")
    return "  " + "  ".join(cols)


def _render(page: QuotePage) -> None:
    print(f"\n✅ 共 {page.total} 条，本次返回 {len(page.items)} 条")
    print("-" * 90)
    for quote in page.items:
        print(_quote_line(quote))
    print("-" * 90)


def _render_quotes(page: QuotePage, head: int | None = None, tail: int | None = None) -> None:
    """全市场快照渲染：5580 条不全打，按 head/tail 切片展示（默认末 20 条）。"""
    parts = _select_slices(page.items, head, tail)
    print(f"\n✅ 共 {page.total} 条，本次返回 {len(page.items)} 条")
    print("-" * 90)
    for label, shown in parts:
        print(f"—— {label} ——")
        for quote in shown:
            print(_quote_line(quote))
    print("-" * 90)


_T = TypeVar("_T")


def _select_slices(
    items: tuple[_T, ...],
    head: int | None,
    tail: int | None,
) -> list[tuple[str, tuple[_T, ...]]]:
    """选择要展示的片段（``--head`` 与 ``--tail`` 可同时生效）。

    - 都未指定：末 20 条
    - 仅 ``head``：前 head 条（0=全部）
    - 仅 ``tail``：末 tail 条（0=全部）
    - 同时指定：前 head 条 + 末 tail 条（两段，数据少时可能重叠）
    """
    parts: list[tuple[str, tuple[_T, ...]]] = []
    if head is not None:
        shown = items[:head] if head > 0 else items
        parts.append((f"前 {len(shown)} 条", shown))
    if tail is not None:
        shown = items[-tail:] if tail and tail > 0 else items
        parts.append((f"末 {len(shown)} 条", shown))
    if not parts:
        parts.append(("末 20 条", items[-20:]))
    return parts


def _select_klines(
    items: tuple[Kline, ...],
    head: int | None,
    tail: int | None,
) -> list[tuple[str, tuple[Kline, ...]]]:
    """K 线展示选择（保留旧签名，委托 ``_select_slices``）。"""
    return _select_slices(items, head, tail)


def _render_kline(series: KlineSeries, head: int | None = None, tail: int | None = None) -> None:
    parts = _select_klines(series.items, head, tail)
    print(
        f"\n✅ {series.code} {series.name}  {series.period}/{series.adjust} 共 {len(series.items)} 条："
    )
    print("-" * 90)
    for label, shown in parts:
        print(f"—— {label} ——")
        for k in shown:
            print(
                f"  {k.date}  开:{_fmt(k.open, '>8.2f')}  收:{_fmt(k.close, '>8.2f')}"
                f"  高:{_fmt(k.high, '>8.2f')}  低:{_fmt(k.low, '>8.2f')}"
                f"  量:{_fmt(k.volume, '>12.0f')}  涨跌幅:{_fmt(k.change_pct, '>6.2f')}%"
            )
    print("-" * 90)


def _render_trend(series: TrendSeries, tail: int | None = None) -> None:
    shown = series.items if (tail is None or tail <= 0) else series.items[-tail:]
    label = "全部" if (tail is None or tail <= 0) else f"末 {len(shown)} 条"
    print(
        f"\n✅ {series.code} {series.name}  ndays={series.ndays}"
        f"  昨收:{_fmt(series.pre_close, '>8.2f')}  共 {len(series.items)} 个分时点，{label}："
    )
    print("-" * 90)
    for t in shown:
        print(
            f"  {t.time}  价:{_fmt(t.price, '>8.2f')}  均价:{_fmt(t.avg_price, '>8.2f')}"
            f"  高:{_fmt(t.high, '>8.2f')}  低:{_fmt(t.low, '>8.2f')}"
            f"  量:{_fmt(t.volume, '>10.0f')}  额:{_fmt(t.amount, '>14.0f')}"
        )
    print("-" * 90)


def _render_fund_flow(
    series: FundFlowSeries, head: int | None = None, tail: int | None = None
) -> None:
    parts = _select_slices(series.items, head, tail)
    print(f"\n✅ {series.code} {series.name}  资金流（{series.market}）共 {len(series.items)} 条：")
    print("-" * 90)
    for label, shown in parts:
        print(f"—— {label} ——")
        for f in shown:
            print(
                f"  {f.date}  收盘价:{_fmt(f.close, '>8.2f')}"
                f"  涨跌幅:{_fmt(f.change_pct, '>6.2f')}%"
                f"  主力净流入(净额:{_fmt_amount(f.main_net_inflow):>12}"
                f" 净占比:{_fmt(f.main_net_pct, '>6.2f')}%)"
                f"  超大单净流入(净额:{_fmt_amount(f.xlarge_net_inflow):>12}"
                f" 净占比:{_fmt(f.xlarge_net_pct, '>6.2f')}%)"
                f"  大单净流入(净额:{_fmt_amount(f.large_net_inflow):>12}"
                f" 净占比:{_fmt(f.large_net_pct, '>6.2f')}%)"
                f"  中单净流入(净额:{_fmt_amount(f.medium_net_inflow):>12}"
                f" 净占比:{_fmt(f.medium_net_pct, '>6.2f')}%)"
                f"  小单净流入(净额:{_fmt_amount(f.small_net_inflow):>12}"
                f" 净占比:{_fmt(f.small_net_pct, '>6.2f')}%)"
            )
    print("-" * 90)


def _render_board_fund_flow(
    series: BoardFundFlowSeries, head: int | None = None, tail: int | None = None
) -> None:
    parts = _select_slices(series.items, head, tail)
    print(f"\n✅ {series.code} {series.name}  板块资金流 共 {len(series.items)} 条：")
    print("-" * 90)
    for label, shown in parts:
        print(f"—— {label} ——")
        for f in shown:
            print(
                f"  {f.date}"
                f"  主力净流入(净额:{_fmt_amount(f.main_net_inflow):>12}"
                f" 净占比:{_fmt(f.main_net_pct, '>6.2f')}%)"
                f"  超大单净流入(净额:{_fmt_amount(f.xlarge_net_inflow):>12}"
                f" 净占比:{_fmt(f.xlarge_net_pct, '>6.2f')}%)"
                f"  大单净流入(净额:{_fmt_amount(f.large_net_inflow):>12}"
                f" 净占比:{_fmt(f.large_net_pct, '>6.2f')}%)"
                f"  中单净流入(净额:{_fmt_amount(f.medium_net_inflow):>12}"
                f" 净占比:{_fmt(f.medium_net_pct, '>6.2f')}%)"
                f"  小单净流入(净额:{_fmt_amount(f.small_net_inflow):>12}"
                f" 净占比:{_fmt(f.small_net_pct, '>6.2f')}%)"
            )
    print("-" * 90)


def _render_board_list(page: BoardListPage) -> None:
    print(f"\n✅ 共 {page.total} 条，本次返回 {len(page.items)} 条")
    print("-" * 100)
    for b in page.items:
        print(
            f"  {b.code:<8} {b.name:<10}"
            f"  最新价:{_fmt(b.price, '>10.2f')}"
            f"  涨跌幅:{_fmt(b.change_pct, '>6.2f')}%"
            f"  上涨:{_fmt(b.up_count, '>4')}"
            f"  下跌:{_fmt(b.down_count, '>4')}"
            f"  领涨:{b.leader_name or '-'}({_fmt(b.leader_change_pct, '>6.2f')}%)"
            f"  领跌:{b.laggard_name or '-'}({_fmt(b.laggard_change_pct, '>6.2f')}%)"
        )
    print("-" * 100)


def _render_board_list_full(page: BoardListFullPage, head: int | None = None) -> None:
    shown = _head_slice(page.items, head)
    print(f"\n✅ 共 {page.total} 条，展示 {len(shown)} 条")
    print("-" * 110)
    for b in shown:
        print(
            f"  #{b.sequence:<4} {b.code:<8} {b.name:<10}"
            f"  最新:{_fmt(b.price, '>10.2f')}"
            f"  涨跌幅:{_fmt(b.change_pct, '>6.2f')}%"
            f"  总市值:{_fmt_amount(b.total_market_cap):>10}"
            f"  换手率:{_fmt(b.turnover_rate, '>6.2f')}%"
            f"  涨/跌:{_fmt(b.up_count, '>4')}/{_fmt(b.down_count, '>4')}"
            f"  领涨:{b.leader_name or '-'}({_fmt(b.leader_change_pct, '>6.2f')}%)"
        )
    print("-" * 110)


def _render_board_constituent_full(page: BoardConstituentPage, head: int | None = None) -> None:
    shown = _head_slice(page.items, head)
    print(f"\n✅ 共 {page.total} 只成分股，展示 {len(shown)} 只")
    print("-" * 110)
    for q in shown:
        print(
            f"  #{q.sequence:<4} {q.code:<8} {q.name:<10}"
            f"  最新:{_fmt(q.price, '>8.2f')}"
            f"  涨跌幅:{_fmt(q.change_pct, '>6.2f')}%"
            f"  成交量:{_fmt(q.volume, '>10.0f')}手"
            f"  成交额:{_fmt_amount(q.turnover):>10}"
            f"  换手率:{_fmt(q.turnover_rate, '>5.2f')}%"
            f"  市盈率:{_fmt(q.pe_dynamic, '>7.2f')}"
            f"  市净率:{_fmt(q.pb, '>5.2f')}"
            f"  主力净流入:{_fmt_amount(q.main_net_inflow):>10}"
        )
    print("-" * 110)


def _render_stock_list_full(page: StockListFullPage, head: int | None = None) -> None:
    shown = _head_slice(page.items, head)
    print(f"\n✅ 共 {page.total} 条，展示 {len(shown)} 条")
    print("-" * 110)
    for q in shown:
        print(
            f"  #{q.sequence:<5} {q.code:<7} {q.name:<10}"
            f"  最新:{_fmt(q.price, '>8.2f')}"
            f"  涨跌幅:{_fmt(q.change_pct, '>6.2f')}%"
            f"  成交量:{_fmt(q.volume, '>10.0f')}手"
            f"  成交额:{_fmt_amount(q.turnover):>10}"
            f"  换手率:{_fmt(q.turnover_rate, '>5.2f')}%"
            f"  市盈率:{_fmt(q.pe_dynamic, '>7.2f')}"
            f"  市净率:{_fmt(q.pb, '>5.2f')}"
            f"  总市值:{_fmt_amount(q.total_market_cap):>10}"
        )
    print("-" * 110)


def _render_hk_stock_list_full(page: HkStockListFullPage, head: int | None = None) -> None:
    shown = _head_slice(page.items, head)
    print(f"\n✅ 共 {page.total} 条，展示 {len(shown)} 条（价格 / 成交额单位：港元）")
    print("-" * 110)
    for q in shown:
        print(
            f"  #{q.sequence:<5} {q.code:<6} {q.name:<10}"
            f"  最新:{_fmt(q.price, '>9.3f')}"
            f"  涨跌幅:{_fmt(q.change_pct, '>6.2f')}%"
            f"  今开:{_fmt(q.open, '>9.3f')}"
            f"  最高:{_fmt(q.high, '>9.3f')}"
            f"  最低:{_fmt(q.low, '>9.3f')}"
            f"  昨收:{_fmt(q.pre_close, '>9.3f')}"
            f"  成交量:{_fmt(q.volume, '>10.0f')}股"
            f"  成交额:{_fmt_amount(q.turnover):>10}"
        )
    print("-" * 110)


def _render_board_spot(spot: BoardSpot) -> None:
    print(f"\n✅ {spot.code} {spot.name} 板块实时指标")
    print("-" * 100)
    print(
        f"  最新:{_fmt(spot.price, '>10.2f')}"
        f"  最高:{_fmt(spot.high, '>10.2f')}"
        f"  最低:{_fmt(spot.low, '>10.2f')}"
        f"  开盘:{_fmt(spot.open, '>10.2f')}"
        f"  涨跌额:{_fmt(spot.change, '>8.2f')}"
    )
    print(
        f"  涨跌幅:{_fmt(spot.change_pct, '>6.2f')}%"
        f"  振幅:{_fmt(spot.amplitude, '>6.2f')}%"
        f"  换手率:{_fmt(spot.turnover_rate, '>6.2f')}%"
        f"  成交量:{_fmt(spot.volume, '>12.0f')}手"
        f"  成交额:{_fmt_amount(spot.turnover):>12}"
    )
    print("-" * 100)


def _render_index_list(page: IndexListPage) -> None:
    print(f"\n✅ 共 {page.total} 条，本次返回 {len(page.items)} 条")
    print("-" * 100)
    for i in page.items:
        print(
            f"  {i.code:<8} {i.market or '-':<4} {i.name:<10}"
            f"  最新:{_fmt(i.price, '>10.2f')}"
            f"  涨跌幅:{_fmt(i.change_pct, '>6.2f')}%"
            f"  成交额:{_fmt_amount(i.turnover):>10}"
            f"  量比:{_fmt(i.volume_ratio, '>5.2f')}"
        )
    print("-" * 100)


def _render_hk_stock_list(page: HkStockListPage) -> None:
    print(f"\n✅ 共 {page.total} 条，本次返回 {len(page.items)} 条（价格 / 成交额单位：港元）")
    print("-" * 90)
    for q in page.items:
        print(
            f"  {q.code:<6} {q.name:<10}"
            f"  最新价:{_fmt(q.price, '>9.3f')}"
            f"  涨跌幅:{_fmt(q.change_pct, '>6.2f')}%"
            f"  成交额:{_fmt_amount(q.turnover):>10}"
        )
    print("-" * 90)


def _render_fund_list(page: FundListPage) -> None:
    print(f"\n✅ 共 {page.total} 条，本次返回 {len(page.items)} 条")
    print("-" * 100)
    for q in page.items:
        print(
            f"  {q.code:<8} {q.market or '-':<3} {q.name:<12}"
            f"  最新价:{_fmt(q.price, '>7.3f')}"
            f"  IOPV:{_fmt(q.iopv, '>7.4f')}"
            f"  折价率:{_fmt(q.discount_rate, '>6.2f')}%"
            f"  涨跌幅:{_fmt(q.change_pct, '>6.2f')}%"
            f"  成交额:{_fmt_amount(q.turnover):>10}"
        )
    print("-" * 100)


_POOL_LABELS = {
    "limit_up": "涨停股池",
    "prev_limit_up": "昨日涨停股池",
    "strong": "强势股池",
    "sub_new": "次新股池",
    "broken": "炸板股池",
    "limit_down": "跌停股池",
}


def _pool_extra(s: LimitPoolStock, pool_type: str) -> str:
    """各股池最有用的一两个专属字段。"""
    if pool_type == "limit_up":
        return (
            f"  连板:{_fmt(s.limit_up_streak, '>2')}  首封:{s.first_seal_time or '-'}"
            f"  封板资金:{_fmt_amount(s.seal_fund):>10}"
        )
    if pool_type == "prev_limit_up":
        return (
            f"  昨日连板:{_fmt(s.prev_limit_up_streak, '>2')}  昨日封板:{s.prev_seal_time or '-'}"
        )
    if pool_type == "strong":
        return f"  量比:{_fmt(s.volume_ratio, '>5.2f')}  理由:{s.reason or '-'}"
    if pool_type == "sub_new":
        return f"  上市:{s.listing_date or '-'}  开板几日:{_fmt(s.open_days, '>3')}"
    if pool_type == "broken":
        return f"  炸板:{_fmt(s.broken_count, '>2')}次  首封:{s.first_seal_time or '-'}"
    return f"  连续跌停:{_fmt(s.limit_down_streak, '>2')}  封单资金:{_fmt_amount(s.seal_fund):>10}"


def _render_limit_pool(page: LimitPoolPage, head: int | None = None) -> None:
    label = _POOL_LABELS.get(page.pool_type, page.pool_type)
    shown = page.items if (head is None or head <= 0) else page.items[:head]
    print(f"\n✅ {page.date} {label} 共 {page.total} 只，展示 {len(shown)} 只")
    print("-" * 100)
    for s in shown:
        print(
            f"  {s.code:<7} {s.market or '-':<3} {s.name:<8}"
            f"  最新价:{_fmt(s.price, '>8.2f')}"
            f"  涨跌幅:{_fmt(s.change_pct, '>6.2f')}%" + _pool_extra(s, page.pool_type)
        )
    print("-" * 100)


def _render_stock_info(info: StockInfo) -> None:
    print(f"\n✅ {info.code} {info.name}（{info.market or '-'}）")
    print("-" * 60)
    print(f"  行业:{info.industry or '-'}  上市时间:{info.listing_date or '-'}")
    print(f"  最新价:{_fmt(info.price, '.2f')}")
    print(f"  总股本:{_fmt_amount(info.total_shares)}股  流通股:{_fmt_amount(info.float_shares)}股")
    print(
        f"  总市值:{_fmt_amount(info.total_market_cap)}  流通市值:{_fmt_amount(info.float_market_cap)}"
    )
    print("-" * 60)


def _render_bid_ask(book: StockBidAsk) -> None:
    print(
        f"\n✅ {book.code} {book.name}（{book.market or '-'}）"
        f"  最新:{_fmt(book.price, '.2f')}  均价:{_fmt(book.avg_price, '.2f')}"
        f"  昨收:{_fmt(book.pre_close, '.2f')}"
    )
    print("-" * 60)
    for i in range(len(book.asks), 0, -1):
        a = book.asks[i - 1]
        print(f"  卖{i}  {_fmt(a.price, '>9.2f')}  {_fmt(a.volume, '>10.0f')} 手")
    print("  " + "-" * 30)
    for i, b in enumerate(book.bids, start=1):
        print(f"  买{i}  {_fmt(b.price, '>9.2f')}  {_fmt(b.volume, '>10.0f')} 手")
    print("-" * 60)
    print(
        f"  今开:{_fmt(book.open, '.2f')}  最高:{_fmt(book.high, '.2f')}  最低:{_fmt(book.low, '.2f')}"
        f"  涨停:{_fmt(book.limit_up, '.2f')}  跌停:{_fmt(book.limit_down, '.2f')}"
    )
    print(
        f"  总手:{_fmt(book.volume, '.0f')}  金额:{_fmt_amount(book.turnover)}"
        f"  外盘:{_fmt(book.outer_volume, '.0f')}  量比:{_fmt(book.volume_ratio, '.2f')}"
    )


# 异动列表动辄上千条：不指定 --head 时只展示前 20 条（0=全部）
_CHANGES_DEFAULT_HEAD = 20


def _head_slice(items: tuple[_T, ...], head: int | None) -> tuple[_T, ...]:
    if head is not None and head <= 0:
        return items
    return items[: head or _CHANGES_DEFAULT_HEAD]


def _change_label(change_type: str | None) -> str:
    return CHANGE_TYPE_LABELS_ZH.get(change_type, change_type) if change_type else "-"


def _render_stock_changes(page: StockChangesPage, head: int | None = None) -> None:
    shown = _head_slice(page.items, head)
    print(
        f"\n✅ {_change_label(page.change_type)} 共 {page.total} 条，展示 {len(shown)} 条"
        "（最近一个交易日，按时间倒序）"
    )
    print("-" * 100)
    for c in shown:
        extra = ""
        if c.volume is not None or c.amount is not None:
            extra = f"  数量:{_fmt(c.volume, '>10.0f')}股  金额:{_fmt_amount(c.amount):>10}"
        print(
            f"  {c.time}  {c.code:<7} {c.market or '-':<3} {c.name:<8}"
            f"  价格:{_fmt(c.price, '>8.2f')}  涨跌幅:{_fmt(c.change_pct, '>7.2f')}%" + extra
        )
    print("-" * 100)


def _render_board_changes(page: BoardChangesPage, head: int | None = None) -> None:
    shown = _head_slice(page.items, head)
    print(f"\n✅ {page.date} {page.time} 板块异动 共 {page.total} 个板块，展示 {len(shown)} 个")
    print("-" * 110)
    for b in shown:
        top = f"{b.top_stock_name or '-'}({_change_label(b.top_stock_change_type)})"
        kinds = " / ".join(f"{_change_label(t.change_type)}{t.count}" for t in b.type_counts[:3])
        print(
            f"  {b.code:<7} {b.name:<8}  涨跌幅:{_fmt(b.change_pct, '>6.2f')}%"
            f"  主力净流入:{_fmt_amount(b.main_net_inflow):>10}"
            f"  异动:{_fmt(b.change_count, '>5')}次  最频繁:{top}  前三类:{kinds or '-'}"
        )
    print("-" * 110)


# 报表预设（数据中心）的展示列：(字段, 标签, 格式)。格式 "amount" 按亿 / 万显示金额，
# 其余为 format() 格式串，空串原样显示
_ReportColumn = tuple[str, str, str]


def _cell(value: object, style: str) -> str:
    if value is None:
        return "-"
    if style == "amount" and isinstance(value, (int, float)):
        return _fmt_amount(float(value))
    if style and isinstance(value, (int, float)):
        return format(value, style)
    return str(value)


def _render_report(
    title: str, page: ReportPage[_T], columns: tuple[_ReportColumn, ...], head: int | None
) -> None:
    """数据中心报表的通用表格：每行按 ``columns`` 取字段，默认只展示前 20 条（``--head 0`` 全部）。"""
    shown = _head_slice(page.items, head)
    print(f"\n✅ {title} 共 {page.total} 条，展示 {len(shown)} 条")
    print("-" * 110)
    for item in shown:
        cells = [f"{label}:{_cell(getattr(item, field), style)}" for field, label, style in columns]
        print("  " + "  ".join(cells))
    print("-" * 110)


def _data_record_line(fields: tuple[str, ...], values: tuple[object, ...]) -> str:
    cells: list[str] = []
    for field, value in zip(fields, values, strict=True):
        text = "-" if value is None else str(value)
        if len(text) > 40:
            text = text[:37] + "..."
        cells.append(f"{field}:{text}")
    return "  " + "  ".join(cells)


def _render_data_records(
    title: str,
    page: DataRecordPage,
    head: int | None = None,
    tail: int | None = None,
) -> None:
    """统一报表的宽字段结果：默认展示前 20 条，超长字段截断，保留 head/tail 切片。"""
    if head is None and tail is None:
        head = 20
    parts = _select_slices(page.items, head, tail)
    print(f"\n✅ {title} 共 {page.total} 条，本次返回 {len(page.items)} 条")
    print("字段：" + " / ".join(page.fields))
    print("-" * 110)
    for label, shown in parts:
        if len(parts) > 1:
            print(f"—— {label} ——")
        for record in shown:
            print(_data_record_line(page.fields, record.values))
    print("-" * 110)


def _render_notices(page: ReportPage[StockNotice], head: int | None) -> None:
    """公告列表：标题和详情链接分两行显示，默认展示前 20 条。"""
    shown = _head_slice(page.items, head)
    print(f"\n✅ A 股公告 共 {page.total} 条，展示 {len(shown)} 条")
    print("-" * 110)
    for notice in shown:
        title = notice.title
        if len(title) > 60:
            title = title[:57] + "..."
        print(
            f"  {notice.notice_date or '-':<10} {notice.code:<6} {notice.name or '-':<8}"
            f" {notice.notice_type or '-':<8} {title}"
        )
        print(f"    {notice.url}")
    print("-" * 110)


_BILLBOARD_DETAIL_COLUMNS: tuple[_ReportColumn, ...] = (
    ("trade_date", "上榜日", ""),
    ("code", "代码", ""),
    ("name", "名称", ""),
    ("change_pct", "涨跌幅", ".2f"),
    ("net_buy", "净买额", "amount"),
    ("billboard_turnover", "龙虎榜成交额", "amount"),
    ("reason", "上榜原因", ""),
)


# 这些预设的 secid 只认沪深京；trends 额外支持 hk / bk，kline 额外支持 csi / hk
_SZ_SH_BJ_PRESETS = ("fundflow", "stockinfo", "bidask")

# 新接口 preset 可用 dataset；--dataset 留空时由 main 取各预设默认值
_PRESET_DATASETS = {
    "shareholder": (
        "count",
        "holdings",
        "free_holdings",
        "holder_change",
        "holder_analysis",
        "holder_statistics",
        "holder_teamwork",
    ),
    "pledge": ("profile", "ratio", "details", "industry", "institutions"),
    "connect": (
        "flow_history",
        "flow_summary",
        "daily_holdings",
        "institution_statistics",
        "individual_history",
        "individual_detail",
    ),
    "shareholdertop10": ("holding", "free_holding"),
}


def _non_negative_int(value: str) -> int:
    """解析允许为零的数量参数，并拒绝会被误解释为“全部”的负数。"""
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"必须是非负整数：{value!r}") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError(f"必须是非负整数：{value!r}")
    return parsed


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="东方财富行情抓取（动态代理 + 自动重试）")
    ap.add_argument(
        "--version", action="version", version=f"emshare {__version__}", help="显示版本号并退出"
    )
    ap.add_argument(
        "--preset",
        choices=[
            "board",
            "boardspot",
            "boardconsfull",
            "market",
            "market-all",
            "marketfull",
            "kline",
            "trends",
            "fundflow",
            "boardflow",
            "boardlist",
            "boardlistfull",
            "boardkline",
            "indexlist",
            "hklist",
            "hklistfull",
            "fundlist",
            "limitpool",
            "stockinfo",
            "bidask",
            "changes",
            "boardchanges",
            "billboard",
            "shareholder",
            "shareholdertop10",
            "pledge",
            "connect",
            "notices",
        ],
        default="board",
        help="接口预设",
    )
    ap.add_argument(
        "--pool-type",
        choices=list(LIMIT_POOL_ENDPOINTS),
        default="limit_up",
        help="股池（limitpool 预设）：limit_up / prev_limit_up / strong / sub_new / broken / limit_down",
    )
    ap.add_argument(
        "--change-type",
        choices=list(STOCK_CHANGE_TYPES),
        default="big_buy",
        help="盘口异动类型（changes 预设），如 big_buy 大笔买入 / rocket_launch 火箭发射，共 22 种",
    )
    ap.add_argument(
        "--dataset",
        default=None,
        help=(
            "数据集（shareholder / shareholdertop10 / pledge / connect 预设）："
            "shareholder 默认 holdings，shareholdertop10 默认 holding（可选 free_holding），"
            "pledge 默认 ratio，connect 默认 flow_history"
        ),
    )
    ap.add_argument(
        "--report-date",
        default=None,
        help="报告期 YYYYMMDD（shareholder 预设；留空时未给 --code 取最近季末，给了 --code 取该股最新报告期）",
    )
    ap.add_argument(
        "--holder-type", default="个人", help="股东类型（shareholder holdings / holder_teamwork）"
    )
    ap.add_argument(
        "--holder-change-type",
        choices=["新进", "增加", "不变", "减少"],
        default="新进",
        help="持股变动类型（shareholder holdings）",
    )
    ap.add_argument(
        "--limit",
        type=int,
        default=None,
        help=(
            "最多返回条数（shareholder 预设；holdings / free_holdings / holder_change / "
            "holder_analysis / holder_statistics 留空默认 10000，holder_teamwork 留空默认 5000，"
            "0 表示不限制）"
        ),
    )
    ap.add_argument(
        "--institution-type",
        choices=["bank", "securities"],
        default="securities",
        help="质押机构类型（pledge institutions 预设）：bank / securities",
    )
    ap.add_argument(
        "--connect-market",
        choices=["north", "south", "sh", "sz", "hk_sh", "hk_sz"],
        default="north",
        help="沪深港通市场（connect 预设）；flow_history 另支持 hk_sh / hk_sz",
    )
    ap.add_argument(
        "--notice-type",
        choices=list(NOTICE_TYPE_CODES),
        default="全部",
        help="公告类型（notices 预设）：全部 / 财务报告 / 融资公告 / 风险提示 / 信息变更 / 重大事项 / 资产重组 / 持股变动",
    )
    ap.add_argument(
        "--date",
        default=None,
        help="交易日 YYYYMMDD（limitpool / pledge 预设；留空取最近交易日）",
    )
    ap.add_argument(
        "--start-date",
        default=None,
        help="起始日期 YYYYMMDD（billboard / connect / notices 预设；留空按各接口规则）",
    )
    ap.add_argument(
        "--end-date", default=None, help="结束日期 YYYYMMDD（billboard / connect / notices 预设）"
    )
    ap.add_argument(
        "--fund-type",
        choices=list(FUND_TYPE_FS),
        default="etf",
        help="基金类型（fundlist 预设）：etf / lof / all",
    )
    ap.add_argument(
        "--hk-scope",
        choices=list(HK_SCOPE_FS),
        default="all",
        help="港股范围（hklist / hklistfull 预设）：all 主板 + 创业板（hklistfull 的全部港股）/ main 主板 / gem 创业板",
    )
    ap.add_argument(
        "--series",
        choices=list(INDEX_SERIES_FS),
        default="main",
        help="指数系列（indexlist 预设）：main 沪深重要 / sh 上证 / sz 深证 / csi 中证",
    )
    ap.add_argument(
        "--board",
        default="BK0438",
        help="板块代码（board/boardspot/boardconsfull/boardflow/boardkline 预设）",
    )
    ap.add_argument(
        "--board-type",
        choices=["industry", "concept", "region"],
        default="industry",
        help="板块类型（boardlist/boardlistfull 预设）",
    )
    ap.add_argument(
        "--level",
        choices=["1", "2", "3", "all"],
        default="1",
        help="行业分级（boardlist/boardlistfull 预设）",
    )
    ap.add_argument("--rank", choices=list(FUND_FLOW_FIELDS), default="10d", help="资金流周期")
    ap.add_argument(
        "--sort",
        default="f3",
        help="排序字段（market/marketfull/boardlist/boardlistfull/boardconsfull/indexlist/hklist/hklistfull/fundlist 预设）",
    )
    ap.add_argument(
        "--scope",
        choices=list(MARKET_SCOPE_FS),
        default="all",
        help="A 股范围（market/market-all/marketfull 预设）：沪/深/北/科创/创业/新股/ST",
    )
    ap.add_argument(
        "--code",
        default=None,
        help=(
            "证券代码；kline/trends/fundflow/stockinfo/bidask 留空默认 000001，"
            "shareholdertop10 留空默认 600519，"
            "shareholder / pledge / connect / notices 留空则不按代码过滤"
        ),
    )
    ap.add_argument(
        "--market",
        choices=[*KLINE_MARKET_IDS, "bk"],
        default="sz",
        help=(
            "市场（kline/trends/fundflow/stockinfo/bidask 预设；csi 中证指数仅 kline，"
            "hk 港股支持 kline / trends，bk 板块仅 trends）"
        ),
    )
    ap.add_argument(
        "--period",
        choices=list(KLT_PERIODS),
        default="day",
        help="K 线周期（kline/boardkline 预设）",
    )
    ap.add_argument(
        "--adjust", choices=list(FQT_ADJUSTS), default="qfq", help="复权方式（kline 预设）"
    )
    ap.add_argument("--ndays", type=int, default=1, help="分时天数（trends 预设，1 当日 / 5 五日）")
    ap.add_argument(
        "--head",
        type=_non_negative_int,
        default=None,
        help=(
            "展示前 N 条（kline/boardkline/fundflow/market-all/limitpool/changes/boardchanges/"
            "billboard/shareholder/pledge/connect/notices 等预设，0=全部；"
            "changes/boardchanges 与报表预设不指定时展示前 20 条；可与 --tail 同时使用）"
        ),
    )
    ap.add_argument(
        "--tail",
        type=_non_negative_int,
        default=None,
        help=(
            "展示末 N 条（kline/boardkline/fundflow/market-all/shareholder/pledge/connect 预设，"
            "0=全部，可与 --head 同时使用）"
        ),
    )
    ap.add_argument("--pn", type=int, default=1, help="页码")
    ap.add_argument(
        "--init-env",
        action="store_true",
        help="在当前目录生成带注释的 .env 配置模板后退出（已存在则不覆盖）",
    )
    ap.add_argument("--pz", type=int, default=None, help="每页条数")
    args = ap.parse_args(argv)
    # 各预设的 secid 市场前缀不同：csi 仅 K 线，bk 仅分时，hk 支持 K 线/分时
    if args.preset in _SZ_SH_BJ_PRESETS and args.market not in MARKET_IDS:
        ap.error(
            f"--market {args.market} 仅 kline / trends 预设支持，{args.preset} 只支持 sz / sh / bj"
        )
    if args.preset == "kline" and args.market not in KLINE_MARKET_IDS:
        ap.error(f"--market {args.market} 仅 trends 预设支持，kline 只支持 sz / sh / bj / csi / hk")
    if args.preset == "trends" and args.market not in TREND_MARKET_IDS:
        ap.error(f"--market {args.market} 仅 kline 预设支持，trends 只支持 sz / sh / bj / hk / bk")
    if args.date:
        try:
            resolve_date(args.date)
        except ValueError as exc:
            ap.error(str(exc))
    if args.preset == "pledge" and args.date:
        try:
            date_span(args.date, args.date)
        except ValueError as exc:
            ap.error(str(exc))
    if args.report_date:
        if args.preset not in {"shareholder", "shareholdertop10"}:
            ap.error("--report-date 仅 shareholder / shareholdertop10 预设支持")
        try:
            date_span(args.report_date, args.report_date)
        except ValueError as exc:
            ap.error(str(exc))
        if args.preset == "shareholdertop10" and args.report_date[4:] not in {
            "0331",
            "0630",
            "0930",
            "1231",
        }:
            ap.error("shareholdertop10 的 --report-date 必须为季末（0331 / 0630 / 0930 / 1231）")
    if args.limit is not None:
        if args.preset != "shareholder":
            ap.error("--limit 仅 shareholder 预设支持")
        if args.limit < 0:
            ap.error("--limit 不能为负数")
    if args.dataset is not None:
        allowed = _PRESET_DATASETS.get(args.preset)
        if allowed is None:
            ap.error("--dataset 仅 shareholder / shareholdertop10 / pledge / connect 预设支持")
        if args.dataset not in allowed:
            ap.error(f"--dataset {args.dataset} 不适用于 {args.preset} 预设")
    if args.preset == "connect":
        dataset = args.dataset or "flow_history"
        if dataset in {"individual_history", "individual_detail"} and not args.code:
            ap.error(f"--dataset {dataset} 需要 --code")
        if args.connect_market in {"hk_sh", "hk_sz"} and dataset != "flow_history":
            ap.error("--connect-market hk_sh / hk_sz 仅 flow_history 支持")
        if (
            args.code
            and dataset == "individual_history"
            and (not args.code.isdigit() or len(args.code) not in {5, 6})
        ):
            ap.error("--dataset individual_history 的 --code 必须是 5 位港股或 6 位 A 股代码")
        if (
            args.code
            and dataset == "individual_detail"
            and (not args.code.isdigit() or len(args.code) != 6)
        ):
            ap.error("--dataset individual_detail 的 --code 必须是 6 位 A 股代码")
    if args.preset == "notices" and args.code and (not args.code.isdigit() or len(args.code) != 6):
        ap.error("notices 预设的 --code 必须是 6 位 A 股代码")
    if (
        args.preset == "shareholdertop10"
        and args.code
        and (not args.code.isdigit() or len(args.code) != 6)
    ):
        ap.error("shareholdertop10 预设的 --code 必须是 6 位 A 股代码")
    try:
        date_span(args.start_date, args.end_date)
    except ValueError as exc:
        ap.error(str(exc))
    return args


def _hint_ip_blocked(exc: EmError) -> str | None:
    """出口类失败且代理用不上时的处置建议；库抛出的异常已自带建议时直接沿用。"""
    return exc.hint or hints.egress_hint(exc, Settings.from_env())


def _init_env() -> int:
    """把随包模板写成 .env（自动加载会去读的那个位置）；已存在则不动，避免盖掉填好的凭证。"""
    paths = env.search_paths()
    target = paths[0] if paths else Path(".env").absolute()
    try:
        # O_EXCL：已存在即失败，不覆盖；0600：里面要填代理凭证，不给同机其他用户读
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print(f"❌ {target} 已存在，未做改动。", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"❌ 无法创建 {target}：{exc}", file=sys.stderr)
        return 1
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(env.template_text())
    print(f"已生成 {target}")
    print("至少要改两项（文件里有逐项说明）：")
    print(
        "  EM_PROXY_API  代理提取接口地址：把 YOUR_UID / YOUR_VKEY 换成真实值，或整行换成你的接口"
    )
    print("                （接口需返回纯文本，每行一个 ip:port）")
    print("  EM_PROXY_NUM  与该接口每次返回的 IP 数一致")
    print(f"代理注册（携趣动态 IP）：{hints.PROXY_SIGNUP_URL}")
    print(
        "  已针对携趣渠道做深度优化；注册后每天有 1000 个免费短效 IP 可用（具体以官方为准），"
        "也可使用其他供应商的提取接口。"
    )
    print("import em 与 emshare 命令都会自动读取它；直连正常时不走代理，被封后才自动切换。")
    if not paths:
        print(
            f"注意：{env.ENV_FILE_VAR} 当前关闭了 .env 自动加载，这个文件不会被读取。",
            file=sys.stderr,
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    # .env 在 import em 时已加载（em.core.env.autoload），库调用与命令行读的是同一份配置。
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = _parse_args(argv)
    if args.init_env:
        return _init_env()
    try:
        code = args.code or "000001"
        if args.preset == "market":
            page = stock_list_em(
                MarketQuery(sort=args.sort, page=args.pn, size=args.pz or 20, scope=args.scope)
            )
            _render(page)
        elif args.preset == "marketfull":
            full_page = stock_list_full_em(
                StockListFullQuery(
                    scope=args.scope, sort=args.sort, page=args.pn, size=args.pz or 20
                )
            )
            _render_stock_list_full(full_page, head=args.head)
        elif args.preset == "market-all":
            # 全市场快照（约 56 页并发翻页），结果按代码升序，切片展示
            _render_quotes(
                stock_list_all_em(MarketQuery(scope=args.scope)), head=args.head, tail=args.tail
            )
        elif args.preset == "kline":
            series = stock_kline_em(
                KlineQuery(code=code, market=args.market, period=args.period, adjust=args.adjust)
            )
            _render_kline(series, head=args.head, tail=args.tail)
        elif args.preset == "trends":
            trend_series = stock_trends_em(
                TrendQuery(code=code, market=args.market, ndays=args.ndays)
            )
            _render_trend(trend_series, tail=args.tail)
        elif args.preset == "fundflow":
            flow_series = stock_fund_flow_em(FundFlowQuery(code=code, market=args.market))
            _render_fund_flow(flow_series, head=args.head, tail=args.tail)
        elif args.preset == "boardflow":
            board_flow = board_fund_flow_em(BoardFundFlowQuery(board=args.board))
            _render_board_fund_flow(board_flow, head=args.head, tail=args.tail)
        elif args.preset == "boardkline":
            board_series = board_kline_em(BoardKlineQuery(board=args.board, period=args.period))
            _render_kline(board_series, head=args.head, tail=args.tail)
        elif args.preset == "boardlist":
            board_page = board_industry_list_em(
                BoardListQuery(
                    board_type=args.board_type,
                    level=args.level,
                    sort=args.sort,
                    page=args.pn,
                    size=args.pz or 20,
                )
            )
            _render_board_list(board_page)
        elif args.preset == "boardlistfull":
            board_full = board_list_full_em(
                BoardListQuery(
                    board_type=args.board_type,
                    level=args.level,
                    sort=args.sort,
                    page=args.pn,
                    size=args.pz or 20,
                )
            )
            _render_board_list_full(board_full, head=args.head)
        elif args.preset == "boardspot":
            _render_board_spot(board_spot_em(BoardSpotQuery(code=args.board)))
        elif args.preset == "boardconsfull":
            cons_full = board_constituent_full_em(
                BoardConstituentFullQuery(
                    board=args.board, sort=args.sort, page=args.pn, size=args.pz or 20
                )
            )
            _render_board_constituent_full(cons_full, head=args.head)
        elif args.preset == "indexlist":
            index_page = index_list_em(
                IndexListQuery(series=args.series, sort=args.sort, page=args.pn, size=args.pz or 20)
            )
            _render_index_list(index_page)
        elif args.preset == "hklist":
            hk_page = hk_stock_list_em(
                HkStockListQuery(
                    scope=args.hk_scope, sort=args.sort, page=args.pn, size=args.pz or 20
                )
            )
            _render_hk_stock_list(hk_page)
        elif args.preset == "hklistfull":
            hk_full = hk_stock_list_full_em(
                HkStockListFullQuery(
                    scope=args.hk_scope, sort=args.sort, page=args.pn, size=args.pz or 20
                )
            )
            _render_hk_stock_list_full(hk_full, head=args.head)
        elif args.preset == "fundlist":
            fund_page = fund_list_em(
                FundListQuery(
                    fund_type=args.fund_type, sort=args.sort, page=args.pn, size=args.pz or 20
                )
            )
            _render_fund_list(fund_page)
        elif args.preset == "limitpool":
            pool_page = stock_limit_pool_em(
                LimitPoolQuery(pool_type=args.pool_type, date=args.date)
            )
            _render_limit_pool(pool_page, head=args.head)
        elif args.preset == "stockinfo":
            _render_stock_info(stock_info_em(StockInfoQuery(code=code, market=args.market)))
        elif args.preset == "bidask":
            _render_bid_ask(stock_bid_ask_em(StockBidAskQuery(code=code, market=args.market)))
        elif args.preset == "changes":
            changes_page = stock_changes_em(StockChangesQuery(change_type=args.change_type))
            _render_stock_changes(changes_page, head=args.head)
        elif args.preset == "boardchanges":
            _render_board_changes(board_changes_em(BoardChangesQuery()), head=args.head)
        elif args.preset == "billboard":
            billboard = billboard_detail_em(BillboardDetailQuery(args.start_date, args.end_date))
            _render_report("龙虎榜详情", billboard, _BILLBOARD_DETAIL_COLUMNS, args.head)
        elif args.preset == "shareholder":
            shareholder_query = ShareholderQuery(
                dataset=args.dataset or "holdings",
                report_date=args.report_date,
                code=args.code,
                holder_type=args.holder_type,
                change_type=args.holder_change_type,
                limit=args.limit,
            )
            _render_data_records(
                f"股东 {shareholder_query.dataset}",
                shareholder_data_em(shareholder_query),
                head=args.head,
                tail=args.tail,
            )
        elif args.preset == "shareholdertop10":
            top_query = ShareholderTop10Query(
                dataset=args.dataset or "holding",
                code=args.code or "600519",
                report_date=args.report_date,
            )
            _render_data_records(
                f"F10 十大股东 {top_query.dataset}",
                shareholder_top10_em(top_query),
                head=args.head,
                tail=args.tail,
            )
        elif args.preset == "pledge":
            pledge_query = PledgeQuery(
                dataset=args.dataset or "ratio",
                date=args.date,
                code=args.code,
                institution_type=args.institution_type,
            )
            _render_data_records(
                f"股权质押 {pledge_query.dataset}",
                pledge_data_em(pledge_query),
                head=args.head,
                tail=args.tail,
            )
        elif args.preset == "connect":
            connect_query = StockConnectQuery(
                dataset=args.dataset or "flow_history",
                market=args.connect_market,
                code=args.code,
                start_date=args.start_date,
                end_date=args.end_date,
            )
            _render_data_records(
                f"沪深港通 {connect_query.dataset}（{connect_query.market}）",
                stock_connect_em(connect_query),
                head=args.head,
                tail=args.tail,
            )
        elif args.preset == "notices":
            notice_query = StockNoticeQuery(
                code=args.code,
                notice_type=args.notice_type,
                start_date=args.start_date,
                end_date=args.end_date,
            )
            _render_notices(stock_notices_em(notice_query), args.head)
        else:
            page = board_constituent_em(
                BoardQuery(board=args.board, period=args.rank, page=args.pn, size=args.pz or 8)
            )
            _render(page)
    except KeyboardInterrupt:
        return 130
    except EmError as exc:
        # 库抛出的异常自带建议时 str(exc) 已含建议；这里拆开打印，避免同一段话出现两遍
        print(f"❌ 抓取失败：{Exception.__str__(exc)}", file=sys.stderr)
        hint = _hint_ip_blocked(exc)
        if hint:
            print(hint, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
