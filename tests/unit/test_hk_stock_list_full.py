"""港股全字段实时列表（#66/#67）的请求、映射、校验与 DataFrame 行为锁。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import em
from em.application import market_data, registry
from em.application.dataframe import (
    HK_STOCK_LIST_FULL_COLUMNS_ZH,
    to_hk_stock_list_full_dataframe,
)
from em.channels.eastmoney import config
from em.channels.eastmoney.hk_market.hk_stock_list_full.hk_stock_list_full_em import (
    fetch_hk_stock_list_full,
    hk_stock_list_full_request,
    normalize_scope,
    scope_fs,
)
from em.channels.eastmoney.mapping import to_hk_stock_list_full_page
from em.channels.eastmoney.request import ClistRequest
from em.channels.eastmoney.source import EastMoneySource
from em.core.errors import InvalidContentError
from em.domain.models import HkStockListFullItem, HkStockListFullPage
from em.domain.queries import HkStockListFullQuery

pd = pytest.importorskip("pandas")
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/hk_stock_list_full_live.json"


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
    case = data["hk_stock_list_full"]
    call = case["requests"][0]
    digest = hashlib.sha256(
        json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert call["response_sha256"] == digest
    return case


def test_request_params_and_url() -> None:
    request = hk_stock_list_full_request(
        HkStockListFullQuery(scope="all", sort="f12", page=2, size=50)
    )
    assert isinstance(request, ClistRequest)
    assert request.url() == f"{config.HK_QUOTE_HOST}{config.CLIST_PATH}"
    params = request.params()
    assert params["fs"] == "m:128 t:3,m:128 t:4,m:128 t:1,m:128 t:2"
    assert params["fields"] == "f2,f3,f4,f5,f6,f12,f14,f15,f16,f17,f18"
    assert params["fid"] == "f12"
    assert params["fltt"] == "2"
    assert params["pn"] == "2" and params["pz"] == "50"


@pytest.mark.parametrize(
    ("scope", "fs"),
    [
        ("all", "m:128 t:3,m:128 t:4,m:128 t:1,m:128 t:2"),
        ("main", "m:128 t:3"),
        ("gem", "m:128 t:4"),
        ("nope", "m:128 t:3,m:128 t:4,m:128 t:1,m:128 t:2"),
    ],
)
def test_scope_fs_mapping(scope: str, fs: str) -> None:
    assert scope_fs(scope) == fs
    assert normalize_scope(scope) == ("all" if scope == "nope" else scope)


@pytest.mark.parametrize(
    ("query", "message"),
    [
        (HkStockListFullQuery(sort="price"), "sort"),
        (HkStockListFullQuery(page=0), "page"),
        (HkStockListFullQuery(size=0), "size"),
        (HkStockListFullQuery(size=101), "size"),
    ],
)
def test_request_rejects_invalid_fields(query: HkStockListFullQuery, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        hk_stock_list_full_request(query)


def test_fixture_replays_full_page() -> None:
    case = _case()
    query = HkStockListFullQuery(**case["query"])
    request = hk_stock_list_full_request(query)
    call = case["requests"][0]
    assert request.url() == call["url"]
    assert request.params() == call["params"]
    page = fetch_hk_stock_list_full(_FixtureClient(call["response"], call), query)
    assert isinstance(page, HkStockListFullPage)
    assert page.total == 4762 and len(page.items) == 3
    first = page.items[0]
    assert isinstance(first, HkStockListFullItem)
    assert first.sequence == 1
    assert (first.code, first.name) == ("89988", "阿里巴巴-WR")
    assert first.price == pytest.approx(69.3)
    assert first.change == pytest.approx(-0.95)
    assert first.change_pct == pytest.approx(-1.35)
    assert first.open == pytest.approx(70.95)
    assert first.high == pytest.approx(71.2)
    assert first.low == pytest.approx(69.1)
    assert first.pre_close == pytest.approx(70.25)
    assert first.volume == pytest.approx(23100.0)
    assert first.turnover == pytest.approx(1614250.0)
    assert page.items[1].sequence == 2


def test_sequence_offset_missing_fields_and_empty_page() -> None:
    payload = {
        "rc": 0,
        "data": {
            "total": 5,
            "diff": [{"f12": "00700", "f14": "腾讯控股"}, {"f12": "09988", "f14": "阿里巴巴-W"}],
        },
    }
    page = to_hk_stock_list_full_page(payload, page=2, page_size=2)
    assert page.total == 5
    assert [item.sequence for item in page.items] == [3, 4]
    assert page.items[0].price is None and page.items[0].open is None
    empty = to_hk_stock_list_full_page({"rc": 0, "data": {"total": 0, "diff": []}})
    frame = to_hk_stock_list_full_dataframe(empty)
    assert empty.total == 0 and frame.empty
    assert list(frame.columns) == list(HK_STOCK_LIST_FULL_COLUMNS_ZH.values())


def test_bad_rc_rejected() -> None:
    class _StaticClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            return json.dumps({"rc": 1, "data": None})

    source = EastMoneySource(_StaticClient())  # type: ignore[arg-type]
    with pytest.raises(InvalidContentError, match="异常"):
        source.fetch_hk_stock_list_full(hk_stock_list_full_request(HkStockListFullQuery()))


def test_out_of_range_page_returns_empty_and_rejects_malformed() -> None:
    class _EmptyClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            text = json.dumps({"rc": 102, "data": None})
            if validator is not None:
                assert validator(text)
            return text

    source = EastMoneySource(_EmptyClient())  # type: ignore[arg-type]
    page = source.fetch_hk_stock_list_full(hk_stock_list_full_request(HkStockListFullQuery()))
    assert page.total == 0 and page.items == ()
    with pytest.raises(InvalidContentError, match="data"):
        to_hk_stock_list_full_page({"rc": 0, "data": []})
    with pytest.raises(InvalidContentError, match="diff"):
        to_hk_stock_list_full_page({"rc": 0, "data": {"diff": {}}})
    with pytest.raises(InvalidContentError, match="非对象"):
        to_hk_stock_list_full_page({"rc": 0, "data": {"diff": ["bad"]}})


def test_dataframe_and_public_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case()
    call = case["requests"][0]
    query = HkStockListFullQuery(**case["query"])
    page = fetch_hk_stock_list_full(_FixtureClient(call["response"], call), query)
    frame = to_hk_stock_list_full_dataframe(page)
    assert list(frame.columns) == list(HK_STOCK_LIST_FULL_COLUMNS_ZH.values())
    assert frame.columns.is_unique and len(frame) == 3
    assert frame.iloc[0]["序号"] == 1
    assert frame.iloc[0]["代码"] == "89988"
    assert frame.iloc[0]["名称"] == "阿里巴巴-WR"
    assert frame.iloc[0]["最新价"] == pytest.approx(69.3)
    assert frame.iloc[0]["涨跌额"] == pytest.approx(-0.95)
    assert frame.iloc[0]["成交量"] == pytest.approx(23100.0)
    renamed = to_hk_stock_list_full_dataframe(
        page, {field: field for field in HK_STOCK_LIST_FULL_COLUMNS_ZH}
    )
    assert list(renamed.columns) == list(HK_STOCK_LIST_FULL_COLUMNS_ZH)

    class _ReusableClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            assert url == call["url"]
            assert params == call["params"]
            text = json.dumps(call["response"], ensure_ascii=False)
            if validator is not None:
                assert validator(text)
            return text

    monkeypatch.setattr(market_data, "_build_client", lambda _: _ReusableClient())
    public_page = em.hk_stock_list_full_em(query)
    assert public_page.total == 4762 and len(public_page.items) == 3
    public_frame = em.df_hk_stock_list_full_em(query)
    assert list(public_frame.columns) == list(HK_STOCK_LIST_FULL_COLUMNS_ZH.values())


def test_registry_exposes_request_and_source_method() -> None:
    assert registry.hk_stock_list_full_request is hk_stock_list_full_request
    assert hasattr(registry.EastMoneySource, "fetch_hk_stock_list_full")
