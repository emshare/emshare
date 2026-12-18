"""K 线映射、请求构建与周期/复权规范化的行为锁（用固定报文，不触网）。"""

import json
from pathlib import Path

import pytest

from em.application import registry
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.stock_kline.stock_kline_em import (
    kline_request,
    normalize_adjust,
    normalize_period,
    secid_of,
)
from em.channels.eastmoney.mapping import is_security_not_found, to_kline_series
from em.channels.eastmoney.source import EastMoneySource, _is_valid_kline, _is_valid_payload
from em.core.errors import InvalidContentError, SecurityNotFoundError
from em.domain.queries import KlineQuery

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "eastmoney" / "kline_daily.json"


def _load() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_to_kline_series_maps_all_fields() -> None:
    series = to_kline_series(_load(), period="day", adjust="qfq")
    assert series.code == "000001"
    assert series.name == "平安银行"
    assert series.period == "day"
    assert series.adjust == "qfq"
    assert len(series.items) == 3


def test_to_kline_prices_are_not_scaled() -> None:
    last = to_kline_series(_load()).items[-1]
    assert last.date == "2024-12-31"
    assert last.open == pytest.approx(11.40)
    assert last.close == pytest.approx(11.32)
    assert last.high == pytest.approx(11.42)
    assert last.low == pytest.approx(11.28)
    assert last.volume == pytest.approx(90000.0)
    assert last.amount == pytest.approx(102000000.0)
    assert last.amplitude == pytest.approx(1.23)
    assert last.change_pct == pytest.approx(-0.70)
    assert last.change == pytest.approx(-0.08)
    assert last.turnover_rate == pytest.approx(0.46)


def test_short_kline_line_is_rejected_as_invalid_content() -> None:
    data = {"rc": 0, "data": {"code": "x", "name": "y", "klines": ["2024-01-02,1.0"]}}
    with pytest.raises(InvalidContentError, match="K 线记录字段数错误"):
        to_kline_series(data)


@pytest.mark.parametrize(
    "line",
    [
        "2024-01-02,1.0,1.1,1.2,0.9,100,110,1,1,0.1",
        "2024-01-02,1.0,1.1,1.2,0.9,100,110,1,1,0.1,0.5,unexpected",
    ],
)
def test_kline_line_with_wrong_field_count_is_rejected(line: str) -> None:
    data = {"rc": 0, "data": {"code": "x", "name": "y", "klines": [line]}}
    with pytest.raises(InvalidContentError, match="预期 11 个"):
        to_kline_series(data)


def test_empty_klines() -> None:
    series = to_kline_series({"rc": 0, "data": {}})
    assert series.code == ""
    assert series.items == ()


def test_secid_of_by_market() -> None:
    assert secid_of(KlineQuery(code="000001", market="sz")) == "0.000001"
    assert secid_of(KlineQuery(code="600887", market="sh")) == "1.600887"
    assert secid_of(KlineQuery(code="830799", market="bj")) == "0.830799"
    assert secid_of(KlineQuery(code="000001", market="nope")) == "0.000001"


def test_secid_of_csi_and_hk() -> None:
    # 实测 2.932000 取到中证2000、116.00700 取到腾讯控股的 K 线
    assert secid_of(KlineQuery(code="932000", market="csi")) == "2.932000"
    assert secid_of(KlineQuery(code="00700", market="hk")) == "116.00700"


def test_kline_markets_cover_list_interfaces() -> None:
    # index_list_em / fund_list_em 产出的 market 都要能直接传进来
    for market in ("sz", "sh", "bj", "csi", "hk"):
        assert market in config.KLINE_MARKET_IDS


def test_trends_and_fund_flow_markets_unchanged() -> None:
    # csi / hk 只加给 K 线：分时与资金流仍只认沪深京
    assert set(config.MARKET_IDS) == {"sz", "sh", "bj"}


def test_normalize_period_and_adjust() -> None:
    assert normalize_period("week") == "week"
    assert normalize_period("5m") == "5m"
    assert normalize_period("quarter") == "day"
    assert normalize_adjust("hfq") == "hfq"
    assert normalize_adjust("weird") == "qfq"


def test_kline_request_default_day_qfq() -> None:
    request = kline_request(KlineQuery(code="000001", market="sz"))
    assert request.url() == f"{config.KLINE_HOST}{config.KLINE_PATH}"
    params = request.params()
    assert params["secid"] == "0.000001"
    assert params["klt"] == "101"
    assert params["fqt"] == "1"
    assert params["beg"] == "0"
    assert params["end"] == "20500101"
    assert params["rtntype"] == "6"
    assert params["fields2"] == config.KLINE_FIELDS2


def test_kline_request_week_hfq_mapping() -> None:
    request = kline_request(KlineQuery(code="600887", market="sh", period="week", adjust="hfq"))
    params = request.params()
    assert params["secid"] == "1.600887"
    assert params["klt"] == "102"
    assert params["fqt"] == "2"
    assert request.period == "week"
    assert request.adjust == "hfq"


def test_kline_request_unknown_falls_back() -> None:
    request = kline_request(KlineQuery(period="nope", adjust="nope"))
    assert request.klt == config.KLT_PERIODS["day"]
    assert request.fqt == config.FQT_ADJUSTS["qfq"]
    assert request.period == "day"
    assert request.adjust == "qfq"


def test_kline_request_validates_date_range() -> None:
    with pytest.raises(ValueError, match="beg"):
        kline_request(KlineQuery(beg="2026-01-01"))
    with pytest.raises(ValueError, match="end"):
        kline_request(KlineQuery(end="20261301"))
    with pytest.raises(ValueError, match="晚于"):
        kline_request(KlineQuery(beg="20260102", end="20260101"))
    assert kline_request(KlineQuery(beg="0", end="20260101")).beg == "0"


def test_kline_request_minute_periods_mapping() -> None:
    for period, klt in (("5m", "5"), ("15m", "15"), ("30m", "30"), ("60m", "60")):
        request = kline_request(KlineQuery(code="000001", market="sz", period=period))
        params = request.params()
        assert params["klt"] == klt
        assert request.period == period


# ---------------------------------------------------------------- 查无此券


class _FakeClient:
    def __init__(self, text: str) -> None:
        self._text = text

    def get_text(self, url, params, headers, validator=None, read_timeout=None) -> str:
        assert validator is None or validator(self._text)
        return self._text


def test_kline_validator_accepts_not_found_but_generic_does_not() -> None:
    """rc=100/102 且 data=null 是合法协议，kline 专属校验器接受，通用校验器不接受。"""
    text_100 = '{"rc":100,"data":null}'
    text_102 = '{"rc":102,"data":null}'
    assert _is_valid_kline(text_100) is True
    assert _is_valid_kline(text_102) is True
    assert _is_valid_payload(text_100) is False  # 通用校验会把它当劫持页
    assert _is_valid_kline("<html>502</html>") is False
    assert _is_valid_kline('{"rc":0,"data":{"klines":[]}}') is True
    assert not is_security_not_found({"rc": 100, "data": {"klines": []}})  # 有 data 不算查无


def test_fetch_kline_raises_not_found_on_rc100() -> None:
    """kline 端点回 rc=100/data=null 时抛 SecurityNotFoundError，不抛 InvalidContentError。"""
    text = '{"rc":100,"data":null}'
    source = EastMoneySource(_FakeClient(text))
    request = registry.kline_request(KlineQuery(code="999999", market="sz"))
    with pytest.raises(SecurityNotFoundError, match=r"secid=0\.999999"):
        source.fetch_kline(request)
