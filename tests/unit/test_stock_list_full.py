"""A 股全字段实时列表（#62/#63/#68/#69/#70/#71/#74/#76/#77）行为锁。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import em
from em.application import market_data, registry
from em.application.dataframe import STOCK_LIST_FULL_COLUMNS_ZH, to_stock_list_full_dataframe
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.stock_list_full.stock_list_full_em import (
    fetch_stock_list_full,
    normalize_scope,
    scope_fs,
    stock_list_full_request,
)
from em.channels.eastmoney.mapping import to_stock_list_full_page
from em.channels.eastmoney.request import ClistRequest
from em.channels.eastmoney.source import EastMoneySource
from em.core.errors import InvalidContentError
from em.domain.models import StockListFullItem, StockListFullPage
from em.domain.queries import StockListFullQuery

pd = pytest.importorskip("pandas")
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/stock_list_full_live.json"


class _FixtureClient:
    def __init__(self, response: dict[str, Any], expected: dict[str, Any]) -> None:
        self._response = response
        self._expected = expected

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        assert url == self._expected["url"]
        assert params == self._expected["params"]
        text = json.dumps(self._response, ensure_ascii=False)
        if validator is not None:
            assert validator(text)
        return text


def _case() -> dict[str, Any]:
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    case = data["stock_list_full"]
    call = case["requests"][0]
    digest = hashlib.sha256(
        json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert call["response_sha256"] == digest
    return case


def test_request_params_and_url() -> None:
    request = stock_list_full_request(StockListFullQuery(scope="all", sort="f12", page=2, size=50))
    assert isinstance(request, ClistRequest)
    assert request.url() == f"{config.QUOTE_HOST}{config.CLIST_PATH}"
    params = request.params()
    assert params["fs"] == "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048"
    assert params["fields"] == config.STOCK_LIST_FULL_FIELDS
    assert params["fid"] == "f12"
    assert params["fltt"] == "2"
    assert params["pn"] == "2" and params["pz"] == "50"


@pytest.mark.parametrize(
    ("scope", "fs"),
    [
        ("all", "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048"),
        ("sh", "m:1 t:2,m:1 t:23"),
        ("sz", "m:0 t:6,m:0 t:80"),
        ("bj", "m:0 t:81 s:2048"),
        ("kc", "m:1 t:23"),
        ("cy", "m:0 t:80"),
        ("new", "m:0 f:8,m:1 f:8"),
        ("st", "m:0 f:4,m:1 f:4"),
        ("nope", "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048"),
    ],
)
def test_scope_fs_mapping(scope: str, fs: str) -> None:
    assert scope_fs(scope) == fs
    assert normalize_scope(scope) == ("all" if scope == "nope" else scope)


@pytest.mark.parametrize(
    ("query", "message"),
    [
        (StockListFullQuery(sort="price"), "sort"),
        (StockListFullQuery(page=0), "page"),
        (StockListFullQuery(page=True), "page"),  # type: ignore[arg-type]
        (StockListFullQuery(size=0), "size"),
        (StockListFullQuery(size=101), "size"),
    ],
)
def test_request_rejects_invalid_fields(query: StockListFullQuery, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        stock_list_full_request(query)


def test_fixture_replays_full_page() -> None:
    case = _case()
    query = StockListFullQuery(**case["query"])
    request = stock_list_full_request(query)
    call = case["requests"][0]
    assert request.url() == call["url"]
    assert request.params() == call["params"]
    page = fetch_stock_list_full(_FixtureClient(call["response"], call), query)
    assert isinstance(page, StockListFullPage)
    assert page.total == 5937 and len(page.items) == 3
    first = page.items[0]
    assert isinstance(first, StockListFullItem)
    assert first.sequence == 1
    assert (first.code, first.name) == ("920992", "中科美菱")
    assert first.price == pytest.approx(9.47)
    assert first.change_pct == pytest.approx(-0.94)
    assert first.change == pytest.approx(-0.09)
    assert first.volume == pytest.approx(5723)
    assert first.turnover == pytest.approx(5490310.14)
    assert first.amplitude == pytest.approx(2.72)
    assert first.high == pytest.approx(9.7)
    assert first.low == pytest.approx(9.44)
    assert first.open == pytest.approx(9.57)
    assert first.pre_close == pytest.approx(9.56)
    assert first.volume_ratio == pytest.approx(1.18)
    assert first.turnover_rate == pytest.approx(1.17)
    assert first.pe_dynamic == pytest.approx(66.84)
    assert first.pb == pytest.approx(1.46)
    assert first.total_market_cap == pytest.approx(916041945.0)
    assert first.float_market_cap == pytest.approx(464193670.0)
    assert first.speed == pytest.approx(0.0)
    assert first.change_5min == pytest.approx(0.0)
    assert first.change_60d == pytest.approx(-14.45)
    assert first.change_ytd == pytest.approx(-45.26)
    second = page.items[1]
    assert second.sequence == 2
    assert second.change_5min == pytest.approx(-0.51)
    assert second.speed == pytest.approx(-0.51)


def test_sequence_offset_missing_fields_and_empty_page() -> None:
    payload = {
        "rc": 0,
        "data": {
            "total": 5,
            "diff": [{"f12": "600000", "f14": "浦发银行"}, {"f12": "600519", "f14": "贵州茅台"}],
        },
    }
    page = to_stock_list_full_page(payload, page=2, page_size=2)
    assert page.total == 5
    assert [item.sequence for item in page.items] == [3, 4]
    assert page.items[0].price is None and page.items[0].change_ytd is None
    empty = to_stock_list_full_page({"rc": 0, "data": {"total": 0, "diff": []}})
    frame = to_stock_list_full_dataframe(empty)
    assert empty.total == 0 and frame.empty
    assert list(frame.columns) == list(STOCK_LIST_FULL_COLUMNS_ZH.values())


def test_bad_rc_rejected() -> None:
    class _StaticClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            return json.dumps({"rc": 1, "data": None})

    source = EastMoneySource(_StaticClient())  # type: ignore[arg-type]
    with pytest.raises(InvalidContentError, match="异常"):
        source.fetch_stock_list_full(stock_list_full_request(StockListFullQuery()))


def test_out_of_range_page_returns_empty_and_rejects_malformed() -> None:
    class _EmptyClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            text = json.dumps({"rc": 102, "data": None})
            if validator is not None:
                assert validator(text)
            return text

    source = EastMoneySource(_EmptyClient())  # type: ignore[arg-type]
    page = source.fetch_stock_list_full(stock_list_full_request(StockListFullQuery()))
    assert page.total == 0 and page.items == ()
    with pytest.raises(InvalidContentError, match="data"):
        to_stock_list_full_page({"rc": 0, "data": []})
    with pytest.raises(InvalidContentError, match="diff"):
        to_stock_list_full_page({"rc": 0, "data": {"diff": {}}})
    with pytest.raises(InvalidContentError, match="非对象"):
        to_stock_list_full_page({"rc": 0, "data": {"diff": ["bad"]}})


def test_dataframe_and_public_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case()
    call = case["requests"][0]
    query = StockListFullQuery(**case["query"])
    page = fetch_stock_list_full(_FixtureClient(call["response"], call), query)
    frame = to_stock_list_full_dataframe(page)
    assert list(frame.columns) == list(STOCK_LIST_FULL_COLUMNS_ZH.values())
    assert frame.columns.is_unique and len(frame) == 3
    assert frame.iloc[0]["序号"] == 1
    assert frame.iloc[0]["代码"] == "920992"
    assert frame.iloc[0]["市盈率-动态"] == pytest.approx(66.84)
    assert frame.iloc[0]["年初至今涨跌幅"] == pytest.approx(-45.26)
    renamed = to_stock_list_full_dataframe(
        page, {field: field for field in STOCK_LIST_FULL_COLUMNS_ZH}
    )
    assert list(renamed.columns) == list(STOCK_LIST_FULL_COLUMNS_ZH)
    partial = to_stock_list_full_dataframe(page, {"code": "股票代码"})
    assert list(partial.columns)[1] == "股票代码"

    class _ReusableClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            assert url == call["url"]
            assert params == call["params"]
            text = json.dumps(call["response"], ensure_ascii=False)
            if validator is not None:
                assert validator(text)
            return text

    monkeypatch.setattr(market_data, "_build_client", lambda _: _ReusableClient())
    public_page = em.stock_list_full_em(query)
    assert public_page.total == 5937 and len(public_page.items) == 3
    public_frame = em.df_stock_list_full_em(query)
    assert list(public_frame.columns) == list(STOCK_LIST_FULL_COLUMNS_ZH.values())


def test_registry_exposes_request_and_source_method() -> None:
    assert registry.stock_list_full_request is stock_list_full_request
    assert hasattr(registry.EastMoneySource, "fetch_stock_list_full")
