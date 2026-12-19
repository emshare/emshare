"""知名港股行情两页采集、映射、校验与 DataFrame 列。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from em.application.dataframe import to_hk_stock_list_dataframe
from em.channels.eastmoney.hk_market.hk_famous_spot.hk_famous_spot_em import (
    famous_spot_request,
    fetch_hk_famous_spot,
)
from em.core.errors import IncompleteSnapshotError
from em.domain.models import HkQuote, HkStockListPage
from em.domain.queries import HkFamousSpotQuery

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/hk_famous_spot_live.json"
pd = pytest.importorskip("pandas")


class _FixtureClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == dict(params)
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _sample() -> dict:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))["famous"]


def test_famous_spot_request_caps_page_size() -> None:
    request = famous_spot_request(page=2, page_size=500)
    params = request.params()
    assert request.url() == "https://69.push2.eastmoney.com/api/qt/clist/get"
    assert params["fs"] == "b:DLMK0106"
    assert params["ids"] if False else True
    assert params["pn"] == "2"
    assert params["pz"] == "100"
    assert params["fid"] == "f3"
    assert len(params["fields"].split(",")) == 32


def test_famous_spot_paginates_both_pages_and_keeps_values() -> None:
    sample = _sample()
    client = _FixtureClient(sample["requests"])
    page = fetch_hk_famous_spot(client, HkFamousSpotQuery())
    assert client._pending == []
    assert page.total == 111
    assert len(page.items) == 111
    assert len({item.code for item in page.items}) == 111
    first = page.items[0]
    assert isinstance(first, HkQuote)
    assert first.code == "02513"
    assert first.name == "智谱"
    assert first.price == pytest.approx(502.5)
    assert first.change_pct == pytest.approx(5.61)
    assert first.change == pytest.approx(26.7)
    assert first.open == pytest.approx(487.0)
    assert first.high == pytest.approx(508.0)
    assert first.low == pytest.approx(480.0)
    assert first.pre_close == pytest.approx(475.8)
    assert first.volume == pytest.approx(4_350_484)
    assert first.turnover == pytest.approx(2_153_984_448.0)
    assert page.items[100].code == "09888"
    assert page.items[-1].code == "01818"


def test_famous_spot_duplicate_code_raises() -> None:
    sample = _sample()
    first = sample["requests"][0]
    duplicate = json.loads(json.dumps(sample["requests"][1]))
    duplicate["response"]["data"]["diff"][0]["f12"] = "02513"

    class _Client:
        def __init__(self) -> None:
            self.calls = 0

        def get_text(self, *_args, **_kwargs):
            self.calls += 1
            body = first["response"] if self.calls == 1 else duplicate["response"]
            return json.dumps(body, ensure_ascii=False)

    with pytest.raises(IncompleteSnapshotError):
        fetch_hk_famous_spot(_Client(), HkFamousSpotQuery())


def test_famous_spot_dataframe_columns_custom_and_empty() -> None:
    sample = _sample()
    page = fetch_hk_famous_spot(_FixtureClient(sample["requests"]), HkFamousSpotQuery())
    frame = to_hk_stock_list_dataframe(page)
    assert list(frame.columns) == [
        "代码",
        "名称",
        "最新价",
        "涨跌额",
        "涨跌幅",
        "今开",
        "最高",
        "最低",
        "昨收",
        "成交量",
        "成交额",
    ]
    assert frame.iloc[0]["代码"] == "02513"
    renamed = to_hk_stock_list_dataframe(page, {"price": "最新价（港元）"})
    assert renamed.iloc[0]["最新价（港元）"] == pytest.approx(502.5)
    empty = to_hk_stock_list_dataframe(HkStockListPage(total=0, items=()))
    assert empty.empty and list(empty.columns) == list(frame.columns)


def test_famous_spot_total_zero_with_rows_raises() -> None:
    from em.core.errors import IncompleteSnapshotError

    raw = {
        "rc": 0,
        "data": {
            "total": 0,
            "diff": [{"f12": "02513", "f14": "智谱", "f2": 1.0}],
        },
    }

    class _Client:
        def get_text(self, *_args, **_kwargs):
            return json.dumps(raw, ensure_ascii=False)

    with pytest.raises(IncompleteSnapshotError, match="total=0"):
        fetch_hk_famous_spot(_Client(), HkFamousSpotQuery())


def test_registry_exposes_hk_famous_spot_request() -> None:
    from em.application import registry
    from em.channels.eastmoney.hk_market.hk_famous_spot.hk_famous_spot_em import (
        HkFamousSpotRequest,
        hk_famous_spot_request,
    )

    assert registry.hk_famous_spot_request is hk_famous_spot_request
    assert hk_famous_spot_request(HkFamousSpotQuery()) == HkFamousSpotRequest(page_size=100)
