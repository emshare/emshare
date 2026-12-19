"""分时映射与请求构建的行为锁（用固定报文，不触网）。"""

import hashlib
import json
from pathlib import Path

import pytest

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.stock_trends.stock_trends_em import (
    secid_of,
    trends_request,
)
from em.channels.eastmoney.mapping import to_trend_series
from em.domain.queries import TrendQuery

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "eastmoney" / "trends_intraday.json"
EXTRA_FIXTURE = (
    Path(__file__).resolve().parents[1] / "fixtures" / "eastmoney" / "trends_extra_markets.json"
)


def _load() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_to_trend_series_maps_meta_and_items() -> None:
    series = to_trend_series(_load(), ndays=1)
    assert series.code == "000001"
    assert series.name == "平安银行"
    assert series.pre_close == pytest.approx(11.35)
    assert series.pre_price == pytest.approx(11.35)
    assert series.ndays == 1
    assert len(series.items) == 3


def test_to_trend_prices_not_scaled() -> None:
    first = to_trend_series(_load()).items[0]
    assert first.time == "2026-09-30 09:30"
    assert first.price == pytest.approx(11.36)
    assert first.avg_price == pytest.approx(11.36)
    assert first.high == pytest.approx(11.36)
    assert first.low == pytest.approx(11.36)
    assert first.volume == pytest.approx(2625.0)
    assert first.amount == pytest.approx(2982000.0)
    assert first.avg_price2 == pytest.approx(11.360)


def test_short_trend_line_pads_with_none() -> None:
    data = {
        "rc": 0,
        "data": {"code": "x", "name": "y", "preClose": 1.0, "trends": ["2026-09-30 09:30,11.0"]},
    }
    t = to_trend_series(data).items[0]
    assert t.price == pytest.approx(11.0)
    assert t.avg_price is None
    assert t.avg_price2 is None


def test_empty_trends() -> None:
    series = to_trend_series({"rc": 0, "data": {}})
    assert series.code == ""
    assert series.pre_close is None
    assert series.items == ()


def test_secid_of_by_market() -> None:
    assert secid_of(TrendQuery(code="000001", market="sz")) == "0.000001"
    assert secid_of(TrendQuery(code="600887", market="sh")) == "1.600887"
    assert secid_of(TrendQuery(code="830799", market="bj")) == "0.830799"
    assert secid_of(TrendQuery(code="00700", market="hk")) == "116.00700"
    assert secid_of(TrendQuery(code="BK0438", market="bk")) == "90.BK0438"
    assert secid_of(TrendQuery(code="000001", market="nope")) == "0.000001"


def test_trends_request_rejects_invalid_ndays() -> None:
    for ndays in (0, -1, "5", 5.0, True):
        with pytest.raises(ValueError, match="ndays"):
            trends_request(TrendQuery(ndays=ndays))  # type: ignore[arg-type]


def _extra_case(name: str) -> dict:
    data = json.loads(EXTRA_FIXTURE.read_text(encoding="utf-8"))
    case = data[name]
    digest = hashlib.sha256(
        json.dumps(case["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert case["response_sha256"] == digest
    return case


@pytest.mark.parametrize(
    ("name", "code", "market", "secid", "title", "pre_close", "points", "first_time", "last_time"),
    [
        (
            "board_min",
            "BK0438",
            "bk",
            "90.BK0438",
            "食品饮料",
            25515.5,
            241,
            "2026-12-18 09:30",
            "2026-12-18 15:00",
        ),
        (
            "hk_min",
            "00700",
            "hk",
            "116.00700",
            "腾讯控股",
            342.0,
            331,
            "2026-12-18 09:30",
            "2026-12-18 16:00",
        ),
    ],
)
def test_extra_market_trends_fixture_replays(
    name: str,
    code: str,
    market: str,
    secid: str,
    title: str,
    pre_close: float,
    points: int,
    first_time: str,
    last_time: str,
) -> None:
    case = _extra_case(name)
    query = TrendQuery(**case["query"])
    request = trends_request(query)
    assert query.code == code and query.market == market
    assert request.url() == case["request"]["url"]
    assert request.params() == case["request"]["params"]
    assert request.params()["secid"] == secid
    series = to_trend_series(case["response"], ndays=query.ndays)
    assert series.code == code
    assert series.name == title
    assert series.pre_close == pytest.approx(pre_close)
    assert len(series.items) == points
    assert series.items[0].time == first_time
    assert series.items[-1].time == last_time


def test_trends_request_params() -> None:
    request = trends_request(TrendQuery(code="000001", market="sz", ndays=5))
    assert request.url() == f"{config.KLINE_HOST}{config.TRENDS_PATH}"
    params = request.params()
    assert params["secid"] == "0.000001"
    assert params["ndays"] == "5"
    assert params["iscr"] == "0"
    assert params["iscca"] == "0"
    assert params["fields2"] == config.TRENDS_FIELDS2
