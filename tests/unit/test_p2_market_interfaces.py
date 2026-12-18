"""第三批行情与账户接口的请求、映射和数值行为锁（用真实响应，不触网）。"""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from em.application import market_data, registry
from em.application.dataframe import STOCK_PEER_COMPARISON_COLUMNS_ZH
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_company_analysis.stock_goodwill.stock_goodwill_em import (
    stock_goodwill_request,
)
from em.channels.eastmoney.ashare_company_analysis.stock_peer_comparison.stock_peer_comparison_em import (
    stock_peer_comparison_request,
)
from em.channels.eastmoney.ashare_market.stock_account.stock_account_em import (
    stock_account_request,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_data.shareholder_data_em import (
    shareholder_request,
)
from em.channels.eastmoney.ashare_stocks.stock_cyq.stock_cyq_em import (
    calculate_chip_distribution,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.mapping import (
    to_hk_stock_list_page,
    to_hsgt_fund_min_series,
    to_intraday_series,
    to_kline_series,
    to_trend_series,
)
from em.core.errors import IncompleteSnapshotError
from em.domain.models import (
    ChipDistributionPoint,
    DataRecordPage,
    HkQuote,
    HkStockListPage,
    HsgtFundMinPoint,
    Kline,
)
from em.domain.queries import (
    ChipDistributionQuery,
    HsgtFundMinQuery,
    HsgtHkSpotQuery,
    IntradayQuery,
    PreMinTrendQuery,
    ShareholderQuery,
    StockAccountQuery,
    StockGoodwillQuery,
    StockNoticeQuery,
    StockPeerComparisonQuery,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "eastmoney"


def _sample(fixture: str, key: str) -> dict:
    return json.loads((_FIXTURES / fixture).read_text(encoding="utf-8"))[key]


def _account_page(query: StockAccountQuery, key: str):
    sample = _sample("stock_account_margin.json", key)
    request = replace(stock_account_request(query), page_size=2)
    return to_report_chunk(sample["response"], request.mapper, request.identity_columns)


def test_stock_account_reports_and_sort() -> None:
    stock = stock_account_request(StockAccountQuery())
    assert stock.report == "RPT_STOCK_OPEN_DATA"
    assert stock.params()["sortColumns"] == "STATISTICS_DATE"
    assert stock.params()["sortTypes"] == "-1"
    assert stock.identity_columns == ("STATISTICS_DATE",)
    margin = stock_account_request(StockAccountQuery(dataset="margin_account"))
    assert margin.report == "RPTA_WEB_MARGIN_DAILYTRADE"
    with pytest.raises(ValueError, match="未知账户数据类型"):
        stock_account_request(StockAccountQuery(dataset="unknown"))


def test_stock_account_units_are_normalized() -> None:
    chunk = _account_page(StockAccountQuery(), "account_stock")
    assert chunk.total == 101
    row = chunk.items[0].as_dict()
    assert row["statistics_month"] == "2023-08"
    assert row["new_investors"] == pytest.approx(995_900)
    assert row["new_investors_qoq_pct"] == pytest.approx(9.4)
    assert row["new_investors_yoy_pct"] == pytest.approx(-20.07)
    assert row["end_investors"] == pytest.approx(221_415_800)
    assert row["end_investors_a"] == pytest.approx(220_822_300)
    assert row["end_investors_b"] == pytest.approx(2_388_100)
    assert row["total_market_cap"] == pytest.approx(8.0866476831244e13)
    assert row["average_market_cap"] == pytest.approx(366_206)


def test_margin_account_units_are_normalized() -> None:
    chunk = _account_page(StockAccountQuery(dataset="margin_account"), "account_margin")
    assert chunk.total == 3447
    row = chunk.items[0].as_dict()
    assert row["statistics_date"] == "2026-12-10"
    assert row["financing_balance"] == pytest.approx(2.205968194387e12)
    assert row["securities_balance"] == pytest.approx(3.0206106195e10)
    assert row["margin_balance"] == pytest.approx(2.236174300581e12)
    assert row["balance_ratio"] == pytest.approx(2.4474)
    assert row["individual_investor_count"] == pytest.approx(8_499_754)
    assert row["institution_investor_count"] == 53_638
    assert row["total_guarantee"] == pytest.approx(6.72936412862e12)


def test_shareholder_count_history_requires_code_and_returns_23_columns() -> None:
    with pytest.raises(ValueError, match="需要提供 6 位股票代码"):
        shareholder_request(ShareholderQuery(dataset="count_history"))
    with pytest.raises(ValueError, match="6 位股票代码"):
        shareholder_request(ShareholderQuery(dataset="count_history", code="2631"))
    request = shareholder_request(
        ShareholderQuery(dataset="count_history", code="002631", report_date="20260930")
    )
    params = request.params()
    assert params["reportName"] == "RPT_HOLDERNUM_DET"
    assert params["filter"] == '(SECURITY_CODE="002631")'
    assert params["sortColumns"] == "END_DATE"
    assert params["sortTypes"] == "-1"
    assert request.identity_columns == ("SECURITY_CODE", "END_DATE")
    response = {
        "result": {
            "pages": 1,
            "data": [
                {
                    "SECURITY_CODE": "002631",
                    "SECUCODE": "002631.SZ",
                    "SECURITY_NAME_ABBR": "德尔未来",
                    "HOLDER_NUM": 31264,
                    "PRE_HOLDER_NUM": 31486,
                    "HOLDER_NUM_CHANGE": -222,
                    "HOLDER_NUM_RATIO": -0.705075271549,
                    "INTERVAL_CHRATE": 17.91044776,
                    "END_DATE": "2026-11-30 00:00:00",
                    "PRE_END_DATE": "2026-11-20 00:00:00",
                    "PRE_E_DATE": "11/20",
                    "AVG_MARKET_CAP": 221609.142652572,
                    "AVG_HOLD_NUM": 25501.6274628966,
                    "TOTAL_MARKET_CAP": 6928388235.89,
                    "TOTAL_A_SHARES": 797282881,
                    "HOLD_NOTICE_DATE": "2026-12-02 00:00:00",
                    "HOLD_N_DATE": "12/02",
                    "CHANGE_SHARES": 0,
                    "CHANGE_REASON": None,
                    "CLOSE_PRICE": 8.69,
                    "TRADE_MARKET_CODE": "069001002001",
                    "ORG_CODE": "10190953",
                    "REPORT": None,
                }
            ],
        },
        "success": True,
        "code": 0,
    }
    chunk = to_report_chunk(response, request.mapper, request.identity_columns)
    row = chunk.items[0].as_dict()
    assert len(row) == 23
    assert row["code"] == "002631"
    assert row["secucode"] == "002631.SZ"
    assert row["report_date"] == "2026-11-30"
    assert row["notice_date_short"] == "12/02"
    assert row["change_shares"] == 0
    assert row["close_price"] == pytest.approx(8.69)
    assert row["trade_market_code"] == "069001002001"


def test_shareholder_count_history_real_response() -> None:
    sample = _sample("stock_shareholder_history.json", "count_history")
    query = ShareholderQuery(**sample["query"])
    request = replace(shareholder_request(query), page_size=2)
    assert request.params() == sample["request"]["params"]
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    assert chunk.total == 136
    first = chunk.items[0].as_dict()
    assert first["code"] == "002631"
    assert first["report_date"] == "2026-11-30"
    assert first["holder_count"] == 31_264
    assert first["close_price"] == pytest.approx(8.69)


def test_shareholder_history_dataframe_uses_chinese_columns_without_changing_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def empty_page(query: ShareholderQuery, _settings: object = None) -> DataRecordPage:
        request = shareholder_request(query)
        return DataRecordPage(request.result_fields, 0, ())

    monkeypatch.setattr(market_data, "shareholder_data_em", empty_page)
    history = market_data.df_shareholder_data_em(
        ShareholderQuery(dataset="count_history", code="002631")
    )
    assert history.columns.tolist() == [
        "代码",
        "证券代码",
        "名称",
        "股东户数",
        "上期股东户数",
        "股东户数变化",
        "股东户数变化比例",
        "区间涨跌幅",
        "本次统计日",
        "上次统计日",
        "上次统计日文本",
        "户均市值",
        "户均持股数",
        "总市值",
        "总股本",
        "公告日",
        "公告日文本",
        "股本变动数量",
        "股本变动原因",
        "统计日收盘价",
        "交易市场代码",
        "机构代码",
        "报告标识",
    ]

    count = market_data.df_shareholder_data_em(ShareholderQuery(dataset="count"))
    assert count.columns.tolist() == list(
        shareholder_request(ShareholderQuery(dataset="count")).result_fields
    )


def test_chip_distribution_single_price_limit_up() -> None:
    bar = Kline(
        date="2026-01-05",
        open=10,
        close=10,
        high=10,
        low=10,
        volume=100,
        turnover_rate=100,
    )
    (point,) = calculate_chip_distribution((bar,))
    assert point == ChipDistributionPoint(
        date="2026-01-05",
        benefit_part=1.0,
        average_cost=10.0,
        cost_90_low=10.0,
        cost_90_high=10.0,
        concentration_90=0.0,
        cost_70_low=10.0,
        cost_70_high=10.0,
        concentration_70=0.0,
    )


def test_chip_distribution_matches_verified_upstream_values() -> None:
    """同一 210 根 K 线已与本机保留的上游 JS 原算法逐项比对。"""
    sample = _sample("stock_cyq_kline.json", "cyq")
    klines = to_kline_series(sample["response"], "day", "none")
    points = calculate_chip_distribution(klines.items)
    assert len(points) == 90
    last = points[-1]
    assert last.date == "2026-12-11"
    assert last.benefit_part == pytest.approx(0.8339083555391708)
    assert last.average_cost == pytest.approx(11.46)
    assert last.cost_90_low == pytest.approx(10.53)
    assert last.cost_90_high == pytest.approx(12.27)
    assert last.concentration_90 == pytest.approx(0.07638925676749483)
    assert last.cost_70_low == pytest.approx(10.87)
    assert last.cost_70_high == pytest.approx(12.12)
    assert last.concentration_70 == pytest.approx(0.05443749671588464)


def test_chip_distribution_request_uses_last_210_bars() -> None:
    request = registry.stock_cyq_request(ChipDistributionQuery(code="000001"))
    params = request.params()
    assert params["lmt"] == "210"
    assert "beg" not in params
    assert params["klt"] == "101"
    with pytest.raises(ValueError, match="adjust"):
        registry.stock_cyq_request(ChipDistributionQuery(adjust="bad"))


def test_intraday_parse_real_snapshot() -> None:
    sample = _sample("stock_intraday_ticks.json", "intraday")
    series = to_intraday_series(sample["response"])
    assert series.code == "000001"
    assert series.pre_close == pytest.approx(12.09)
    assert len(series.items) == 4786
    first = series.items[0]
    assert (first.time, first.price, first.volume, first.trades, first.direction) == (
        "09:15:00",
        12.09,
        114.0,
        0,
        "中性盘",
    )
    last = series.items[-1]
    assert (last.time, last.direction) == ("15:27:00", "买盘")


def test_intraday_preopen_ticks_are_virtual_auction() -> None:
    """09:15–09:25 的虚拟撮合记录 trades 为 0，其成交量不能与当日成交量相加。"""
    sample = _sample("stock_intraday_ticks.json", "intraday")
    series = to_intraday_series(sample["response"])
    virtual = [item for item in series.items if item.trades == 0]
    assert len(virtual) == 61
    assert all(item.time < "09:25:00" for item in virtual)
    assert sum(item.volume or 0 for item in virtual) == pytest.approx(236_078)


def test_hsgt_fund_min_units_and_north_zeros() -> None:
    sample = _sample("stock_hsgt_fund_min.json", "south")
    south = to_hsgt_fund_min_series(sample["response"], "south")
    assert south.date == "2026-12-11"
    assert len(south.items) == 371
    point = south.items[185]
    assert isinstance(point, HsgtFundMinPoint)
    assert point.time == "13:05"
    assert point.sh_connect == pytest.approx(2.292075e9)
    assert point.sz_connect == pytest.approx(1.949832e9)
    assert point.total == pytest.approx(4.241907e9)
    assert point.sh_connect + point.sz_connect == pytest.approx(point.total)
    north = to_hsgt_fund_min_series(sample["response"], "north")
    assert len(north.items) == 241
    assert all(item.total == 0 for item in north.items)
    with pytest.raises(ValueError, match="north / south"):
        to_hsgt_fund_min_series(sample["response"], "east")


def test_hsgt_hk_spot_parse_real_page() -> None:
    sample = _sample("stock_hsgt_hk_spot.json", "hsgt_hk_spot")
    page = to_hk_stock_list_page(sample["response"], "2")
    assert page.total == 668
    assert len(page.items) == 100
    first = page.items[0]
    assert isinstance(first, HkQuote)
    assert (first.code, first.name) == ("09999", "网易")
    assert first.price == pytest.approx(169.1)
    assert first.change_pct == pytest.approx(0.18)
    assert first.volume == pytest.approx(14_648_697)
    assert first.turnover == pytest.approx(2_482_854_768)
    assert to_hk_stock_list_page({"rc": 0, "data": None}).items == ()


def test_hsgt_hk_spot_full_pagination_and_duplicate_guard(monkeypatch) -> None:
    def quote(index: int) -> HkQuote:
        return HkQuote(code=f"{index:05d}", name=f"{index:05d}", price=1.0)

    first_page = tuple(quote(index) for index in range(1, 101))

    class FakeSource:
        def __init__(self, _client):
            pass

        def fetch_hk_stock_list(self, request):
            if request.page == 1:
                return HkStockListPage(total=101, items=first_page)
            return HkStockListPage(total=101, items=(quote(101),))

    monkeypatch.setattr(market_data, "_build_client", lambda _settings: object())
    monkeypatch.setattr(market_data.registry, "EastMoneySource", FakeSource)
    page = market_data.stock_hsgt_sh_hk_spot_em(HsgtHkSpotQuery(), settings=object())
    assert len(page.items) == 101
    assert page.items[-1].code == "00101"

    class DuplicateSource(FakeSource):
        def fetch_hk_stock_list(self, request):
            if request.page == 1:
                return HkStockListPage(total=101, items=first_page)
            return HkStockListPage(total=101, items=(quote(1),))

    monkeypatch.setattr(market_data.registry, "EastMoneySource", DuplicateSource)
    with pytest.raises(IncompleteSnapshotError):
        market_data.stock_hsgt_sh_hk_spot_em(HsgtHkSpotQuery(), settings=object())

    class FirstPageDuplicateSource(FakeSource):
        def fetch_hk_stock_list(self, request):
            return HkStockListPage(total=2, items=(quote(1), quote(1)))

    monkeypatch.setattr(market_data.registry, "EastMoneySource", FirstPageDuplicateSource)
    with pytest.raises(IncompleteSnapshotError):
        market_data.stock_hsgt_sh_hk_spot_em(HsgtHkSpotQuery(), settings=object())


def test_pre_min_request_and_real_points() -> None:
    request = registry.stock_zh_a_hist_pre_min_request(PreMinTrendQuery(code="000001"))
    assert request.params()["iscr"] == "1"
    assert request.params()["ndays"] == "1"
    assert request.params()["secid"] == "0.000001"
    sample = _sample("stock_pre_min_trends.json", "pre_min")
    series = to_trend_series(sample["response"], 1)
    assert len(series.items) == 256
    assert series.items[0].time == "2026-12-11 09:15"
    assert series.items[-1].time == "2026-12-11 15:00"
    with pytest.raises(ValueError, match="6 位数字"):
        registry.stock_zh_a_hist_pre_min_request(PreMinTrendQuery(code="1"))


def test_notice_ann_type_defaults_and_validation() -> None:
    default = registry.stock_notice_request(StockNoticeQuery())
    assert default.params()["ann_type"] == "A"
    kcb = registry.stock_notice_request(
        StockNoticeQuery(ann_type="kcb", start_date="20261201", end_date="20261202")
    )
    assert kcb.params()["ann_type"] == "KCB"
    with pytest.raises(ValueError, match="不支持的公告板块"):
        registry.stock_notice_request(StockNoticeQuery(ann_type="HK"))


def test_intraday_and_fund_min_requests_are_stable() -> None:
    intraday = registry.stock_intraday_request(IntradayQuery(code="600519", market="sh"))
    assert intraday.params()["secid"] == "1.600519"
    assert intraday.url() == f"{config.QUOTE_HOST}{config.INTRADAY_PATH}"
    fund_min = registry.stock_hsgt_fund_min_request(HsgtFundMinQuery(market="north"))
    assert fund_min.url() == f"{config.QUOTE_HOST}{config.HSGT_FUND_MIN_PATH}"
    assert fund_min.params()["fields2"] == config.HSGT_FUND_MIN_FIELDS2


def test_peer_dupont_period_labels_match_f10_and_valuation_is_ev_ebitda() -> None:
    """东财 F10 同行比较：杜邦 23A/24A/25A 对应 l3/l2/l1；估值 QYBS 列是 EV/EBITDA。"""
    dupont = _sample("stock_goodwill_peer.json", "peer_dupont")
    request = replace(
        stock_peer_comparison_request(StockPeerComparisonQuery(**dupont["query"])), page_size=2
    )
    chunk = to_report_chunk(dupont["response"], request.mapper, request.identity_columns)
    row = chunk.items[0].as_dict()
    # F10 杜邦表（000895.SZ）：3年平均 2.24、23A 2.31、24A 5.60、25A -1.18
    assert (row["roe_l3"], row["roe_l2"], row["roe_l1"], row["roe_avg"]) == (
        2.31,
        5.6,
        -1.18,
        2.24,
    )
    assert STOCK_PEER_COMPARISON_COLUMNS_ZH["roe_l1"] == "ROE 最近一年"
    assert STOCK_PEER_COMPARISON_COLUMNS_ZH["roe_l3"] == "ROE 两年前"

    valuation = _sample("stock_goodwill_peer.json", "peer_valuation")
    request = replace(
        stock_peer_comparison_request(StockPeerComparisonQuery(**valuation["query"])),
        page_size=2,
    )
    chunk = to_report_chunk(valuation["response"], request.mapper, request.identity_columns)
    row = chunk.items[0].as_dict()
    # F10 估值比较 EV/EBITDA 25A：行业中值 23.02、行业平均 28.65
    assert row["ev_ebitda"] == pytest.approx(23.021866485952)
    assert "equity_multiplier" not in row
    assert STOCK_PEER_COMPARISON_COLUMNS_ZH["ev_ebitda"] == "企业价值倍数（EV/EBITDA）"
    assert STOCK_PEER_COMPARISON_COLUMNS_ZH["ranking"] == "排名"


def test_peer_ranking_is_optional_and_maps_target_rows() -> None:
    """行业平均/中值行上游省略 PAIMING，映射为 None；目标行排名正常输出。

    目标排名真实值（东财 F10 同行比较 000895.SZ）：杜邦 1/28、估值 13/28。
    """
    for key, target_rank in (("peer_dupont", 1), ("peer_valuation", 13)):
        sample = _sample("stock_goodwill_peer.json", key)
        request = replace(
            stock_peer_comparison_request(StockPeerComparisonQuery(**sample["query"])),
            page_size=2,
        )
        assert request.optional_columns == ("PAIMING",)
        chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
        assert all(item.as_dict()["ranking"] is None for item in chunk.items)
        raw = dict(sample["response"]["result"]["data"][0])
        raw["PAIMING"] = target_rank
        assert request.mapper(raw).as_dict()["ranking"] == target_rank


def test_peer_target_code_and_forecast_aux_fields() -> None:
    """同行比较补目标代码（由 SECUCODE 解析），商誉预期补机构/期间辅助列。"""
    for key in ("peer_dupont", "peer_growth", "peer_valuation"):
        sample = _sample("stock_goodwill_peer.json", key)
        request = replace(
            stock_peer_comparison_request(StockPeerComparisonQuery(**sample["query"])),
            page_size=2,
        )
        chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
        row = chunk.items[0].as_dict()
        assert row["target_secucode"] == "000895.SZ"
        assert row["target_code"] == "000895"

    sample = _sample("stock_goodwill_peer.json", "goodwill_forecast")
    request = replace(stock_goodwill_request(StockGoodwillQuery(**sample["query"])), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    row = chunk.items[0].as_dict()
    assert row["org_code"] == "10184085"
    assert row["industry_code"] == "016089"
    assert row["predict_period"] == "06"
    assert row["newest_report_date"] == "2026-09-30"
    assert row["same_period_report_date"] == "2025-09-30"


def test_goodwill_detail_exposes_industry_code() -> None:
    """个股商誉明细补上行业代码，与行业商誉 dataset 的 industry_code 对齐。"""
    sample = _sample("stock_goodwill_peer.json", "goodwill_detail")
    request = replace(stock_goodwill_request(StockGoodwillQuery(**sample["query"])), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    row = next(item.as_dict() for item in chunk.items if item.as_dict()["code"] == "301248")
    assert row["industry"] == "IT服务Ⅱ"
    assert row["industry_code"] == "1238"


def test_new_quote_requests_reject_non_string_inputs() -> None:
    """行情类新接口与其他接口一致：非字符串参数在本地报 ValueError，而不是 AttributeError。"""
    with pytest.raises(ValueError, match="必须是字符串"):
        registry.stock_cyq_request(ChipDistributionQuery(code=1))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="必须是字符串"):
        registry.stock_intraday_request(IntradayQuery(code=None))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="必须是字符串"):
        registry.stock_zh_a_hist_pre_min_request(PreMinTrendQuery(code=1))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="必须是字符串"):
        registry.stock_hsgt_fund_min_request(HsgtFundMinQuery(market=None))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="market 必须是字符串"):
        registry.stock_cyq_request(ChipDistributionQuery(market=1))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="market 必须是字符串"):
        registry.stock_intraday_request(IntradayQuery(market=0))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="market 必须是字符串"):
        registry.stock_zh_a_hist_pre_min_request(PreMinTrendQuery(market=False))  # type: ignore[arg-type]


def test_peer_comparison_rejects_market_mismatch() -> None:
    """同行比较同样遵守 F10 代码-市场匹配守卫，避免静默请求错误 SECUCODE。"""
    with pytest.raises(ValueError, match="属于 sh 市场"):
        registry.stock_peer_comparison_request(StockPeerComparisonQuery(code="600519", market="sz"))
