"""美股 K 线与最近窗口分钟：US secid 契约、复权回归、北京时间与美元/股口径。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import em
from em.application import dataframe, market_data
from em.channels.eastmoney.mapping import (
    to_us_kline_series,
    to_us_minute_series,
)
from em.channels.eastmoney.us_market.us_stock_kline.us_stock_kline_em import (
    fetch_us_stock_kline,
    normalize_us_adjust,
    normalize_us_period,
    us_stock_kline_request,
)
from em.channels.eastmoney.us_market.us_stock_min.us_stock_min_em import (
    fetch_us_stock_min,
    us_stock_min_request,
)
from em.core.errors import InvalidContentError
from em.core.settings import Settings
from em.domain.models import UsKlineSeries, UsMinuteSeries
from em.domain.queries import UsKlineQuery, UsMinuteQuery

_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"


class _ReplayClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == params
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _fixture(filename: str, key: str) -> dict:
    return json.loads((_FIXTURE_DIR / filename).read_text(encoding="utf-8"))[key]


def test_us_kline_request_matches_precheck_contract() -> None:
    query = UsKlineQuery(
        secid="105.NVDA", period="day", adjust="qfq", beg="20240601", end="20240620"
    )
    request = us_stock_kline_request(query)
    sample_request = _fixture("us_stock_kline_live.json", "nvda_daily_qfq")["requests"][0]
    assert request.url() == sample_request["url"]
    assert request.params() == sample_request["params"]
    assert request.params()["secid"] == "105.NVDA"
    assert request.params()["klt"] == "101"
    assert request.params()["fqt"] == "1"
    assert request.params()["lmt"] == "1000000"
    assert request.period == "day" and request.adjust == "qfq"


@pytest.mark.parametrize(
    ("period", "klt"),
    [
        ("day", 101),
        ("week", 102),
        ("month", 103),
        ("daily", 101),
        ("weekly", 102),
        ("monthly", 103),
    ],
)
def test_us_kline_period_mapping(period: str, klt: int) -> None:
    request = us_stock_kline_request(UsKlineQuery(period=period))
    assert request.params()["klt"] == str(klt)


@pytest.mark.parametrize(("adjust", "fqt"), [("none", 0), ("", 0), ("qfq", 1), ("hfq", 2)])
def test_us_kline_adjust_mapping(adjust: str, fqt: int) -> None:
    request = us_stock_kline_request(UsKlineQuery(adjust=adjust))
    assert request.params()["fqt"] == str(fqt)


def test_us_kline_request_validation_explicit_errors() -> None:
    for secid in ("NVDA", "105.NVDA.O", "", "us.NVDA", "105."):
        with pytest.raises(ValueError, match="secid"):
            us_stock_kline_request(UsKlineQuery(secid=secid))
    for period in ("daily2", "5m", "", None):
        with pytest.raises(ValueError, match="period"):
            normalize_us_period(period)
    for adjust in ("bad", None):
        with pytest.raises(ValueError, match="adjust"):
            normalize_us_adjust(adjust)
    with pytest.raises(ValueError, match="晚于"):
        us_stock_kline_request(UsKlineQuery(beg="20240620", end="20240601"))
    with pytest.raises(ValueError, match="YYYYMMDD"):
        us_stock_kline_request(UsKlineQuery(beg="2024-06-01"))


def test_us_kline_live_sample_and_split_adjusted_regression() -> None:
    sample = _fixture("us_stock_kline_live.json", "nvda_daily_qfq")
    page = fetch_us_stock_kline(_ReplayClient(sample["requests"]), UsKlineQuery(**sample["query"]))
    assert isinstance(page, UsKlineSeries)
    assert (page.code, page.name, page.market) == ("NVDA", "英伟达", 105)
    assert (page.period, page.adjust) == ("day", "qfq")
    assert len(page.items) == 13
    first = page.items[0]
    assert first.date == "2024-06-03"
    assert first.open == pytest.approx(112.791)
    assert first.close == pytest.approx(114.17)
    assert first.high == pytest.approx(114.17)
    assert first.low == pytest.approx(111.173)
    assert first.volume == pytest.approx(43839176.0)
    assert first.amount == pytest.approx(49_838_364_160.0)
    assert first.amplitude == pytest.approx(2.75)
    assert first.change_pct == pytest.approx(4.93)
    assert first.change == pytest.approx(5.367)
    assert first.turnover_rate == pytest.approx(1.78)
    # 2024-06-20 不复权 130.78 / 前复权 129.96 / 后复权 62852.937，跨拆股复权确实生效
    none_series = to_us_kline_series(
        _fixture("us_kline_variants_live.json", "nvda_daily_none")["response"], "day", "none"
    )
    qfq_series = to_us_kline_series(
        _fixture("us_kline_variants_live.json", "nvda_daily_qfq")["response"], "day", "qfq"
    )
    hfq_series = to_us_kline_series(
        _fixture("us_kline_variants_live.json", "nvda_daily_hfq")["response"], "day", "hfq"
    )
    assert none_series.items[0].close == pytest.approx(1150.0)
    assert qfq_series.items[0].close == pytest.approx(114.17)
    assert hfq_series.items[0].close == pytest.approx(55273.738)
    assert none_series.items[-1].close == pytest.approx(130.78)
    assert qfq_series.items[-1].close == pytest.approx(129.96)
    assert hfq_series.items[-1].close == pytest.approx(62852.937)
    weekly = to_us_kline_series(
        _fixture("us_kline_variants_live.json", "nvda_weekly")["response"], "week", "none"
    )
    monthly = to_us_kline_series(
        _fixture("us_kline_variants_live.json", "nvda_monthly")["response"], "month", "none"
    )
    assert len(weekly.items) == 52
    assert len(monthly.items) == 24
    assert weekly.items[0].date == "2024-01-05"
    assert monthly.items[-1].date == "2025-12-31"


def test_us_minute_request_and_sample_timezone_values() -> None:
    query = UsMinuteQuery(secid="105.TSLA")
    request = us_stock_min_request(query)
    sample = _fixture("us_stock_min_live.json", "tsla_5d")
    sample_request = sample["requests"][0]
    assert request.url() == sample_request["url"]
    assert request.params() == sample_request["params"]
    assert request.params()["ndays"] == "5"
    assert request.params()["secid"] == "105.TSLA"
    series = fetch_us_stock_min(_ReplayClient(sample["requests"]), query)
    assert isinstance(series, UsMinuteSeries)
    assert (series.code, series.name, series.market) == ("TSLA", "特斯拉", 105)
    assert series.pre_close == pytest.approx(347.87)
    assert len(series.items) == 1955
    first = series.items[0]
    assert first.time == "2026-12-07 22:30"
    assert first.open == pytest.approx(0.0)
    assert first.close == pytest.approx(371.03)
    assert first.high == pytest.approx(371.35)
    assert first.low == pytest.approx(370.49)
    assert first.volume == pytest.approx(8324205.0)
    assert first.amount == pytest.approx(3_137_975_088.0)
    assert first.price == pytest.approx(376.9699)
    assert series.items[-1].time == "2026-12-12 05:00"
    assert series.items[-1].close == pytest.approx(349.17)


def test_us_minute_local_window_filter_and_validation() -> None:
    sample = _fixture("us_stock_min_live.json", "tsla_5d")
    query = UsMinuteQuery(
        secid="105.TSLA",
        start_date="2026-12-07 22:30",
        end_date="2026-12-07 22:31",
    )
    series = fetch_us_stock_min(_ReplayClient(sample["requests"]), query)
    assert [item.time for item in series.items] == ["2026-12-07 22:30", "2026-12-07 22:31"]
    for bad in ("bad", "2026-13-01 09:30", 123):
        with pytest.raises(ValueError, match="start_date"):
            us_stock_min_request(UsMinuteQuery(start_date=bad))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="晚于"):
        us_stock_min_request(
            UsMinuteQuery(start_date="2026-12-08 00:00", end_date="2026-12-07 00:00")
        )
    with pytest.raises(ValueError, match="secid"):
        us_stock_min_request(UsMinuteQuery(secid="TSLA"))


def test_us_kline_and_minute_reject_bad_line_shapes() -> None:
    with pytest.raises(InvalidContentError, match="美股 K 线"):
        to_us_kline_series({"rc": 0, "data": {"klines": ["2024-01-02,1.0"]}})
    with pytest.raises(InvalidContentError, match="美股分钟"):
        to_us_minute_series({"rc": 0, "data": {"trends": ["2026-12-07 22:30,1.0"]}})
    assert to_us_kline_series({"rc": 0, "data": {}}, "day", "none").items == ()
    assert to_us_minute_series({"rc": 0, "data": {}}).items == ()


def test_us_series_dataframes_columns_custom_empty_and_public(monkeypatch) -> None:
    kline_sample = _fixture("us_stock_kline_live.json", "nvda_daily_qfq")
    kline = fetch_us_stock_kline(
        _ReplayClient(kline_sample["requests"]), UsKlineQuery(**kline_sample["query"])
    )
    columns = [
        "日期",
        "开盘（美元）",
        "收盘（美元）",
        "最高（美元）",
        "最低（美元）",
        "成交量（股）",
        "成交额（美元）",
        "振幅（%）",
        "涨跌幅（%）",
        "涨跌额（美元）",
        "换手率（%）",
    ]
    frame = dataframe.to_us_stock_kline_dataframe(kline)
    assert list(frame.columns) == columns
    assert frame.iloc[0]["日期"] == "2024-06-03"
    assert frame.iloc[0]["收盘（美元）"] == pytest.approx(114.17)
    renamed = dataframe.to_us_stock_kline_dataframe(kline, {"close": "收盘"})
    assert next(iter(renamed.columns)) == "日期"
    assert renamed.columns[2] == "收盘"
    empty = dataframe.to_us_stock_kline_dataframe(
        UsKlineSeries(code="x", name="y", market=105, period="day", adjust="qfq", items=())
    )
    assert empty.empty and list(empty.columns) == columns
    with pytest.raises(ValueError, match="列名冲突"):
        dataframe.to_us_stock_kline_dataframe(kline, {"close": columns[1]})

    min_sample = _fixture("us_stock_min_live.json", "tsla_5d")
    minute = fetch_us_stock_min(
        _ReplayClient(min_sample["requests"]), UsMinuteQuery(**min_sample["query"])
    )
    min_columns = [
        "时间（北京时间）",
        "开盘（美元）",
        "收盘（美元）",
        "最高（美元）",
        "最低（美元）",
        "成交量（股）",
        "成交额（美元）",
        "最新价（美元）",
    ]
    mframe = dataframe.to_us_stock_min_dataframe(minute)
    assert list(mframe.columns) == min_columns
    assert mframe.iloc[0]["时间（北京时间）"] == "2026-12-07 22:30"
    assert mframe.iloc[0]["收盘（美元）"] == pytest.approx(371.03)
    mrenamed = dataframe.to_us_stock_min_dataframe(minute, {"price": "最新价"})
    assert mrenamed.columns[-1] == "最新价"
    mempty = dataframe.to_us_stock_min_dataframe(
        UsMinuteSeries(code="x", name="y", market=105, pre_close=None, items=())
    )
    assert mempty.empty and list(mempty.columns) == min_columns
    with pytest.raises(ValueError, match="列名冲突"):
        dataframe.to_us_stock_min_dataframe(minute, {"price": min_columns[1]})

    monkeypatch.setattr(
        market_data, "_build_client", lambda _settings: _ReplayClient(kline_sample["requests"])
    )
    public = em.us_stock_kline_em(UsKlineQuery(**kline_sample["query"]), Settings())
    assert len(public.items) == 13
    df_public = em.df_us_stock_kline_em(UsKlineQuery(**kline_sample["query"]), Settings())
    assert list(df_public.columns) == columns
    monkeypatch.setattr(
        market_data, "_build_client", lambda _settings: _ReplayClient(min_sample["requests"])
    )
    minute_public = em.us_stock_min_em(UsMinuteQuery(**min_sample["query"]), Settings())
    assert len(minute_public.items) == 1955
    mdf_public = em.df_us_stock_min_em(UsMinuteQuery(**min_sample["query"]), Settings())
    assert list(mdf_public.columns) == min_columns


def test_us_series_mappings_reject_bad_data_shape() -> None:
    with pytest.raises(InvalidContentError, match="data"):
        to_us_kline_series({"rc": 0, "data": None})
    with pytest.raises(InvalidContentError, match="klines"):
        to_us_kline_series({"rc": 0, "data": {"klines": "bad"}})
    with pytest.raises(InvalidContentError, match="data"):
        to_us_minute_series({"rc": 0, "data": []})
    with pytest.raises(InvalidContentError, match="trends"):
        to_us_minute_series({"rc": 0, "data": {"trends": {}}})
