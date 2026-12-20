"""单板块实时指标（#05/#10）的请求、映射、校验与 DataFrame 行为锁。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import em
from em.application import market_data, registry
from em.application.dataframe import BOARD_SPOT_ITEMS_ZH, to_board_spot_dataframe
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_boards.board_spot.board_spot_em import (
    board_spot_request,
    fetch_board_spot,
)
from em.channels.eastmoney.mapping import to_board_spot
from em.channels.eastmoney.request import BoardSpotRequest
from em.channels.eastmoney.source import EastMoneySource
from em.core.errors import InvalidContentError, SecurityNotFoundError
from em.domain.models import BoardSpot
from em.domain.queries import BoardSpotQuery

pd = pytest.importorskip("pandas")
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/board_spot_live.json"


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
    case = data["board_spot"]
    call = case["requests"][0]
    digest = hashlib.sha256(
        json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert call["response_sha256"] == digest
    return case


def test_request_params_and_url() -> None:
    request = board_spot_request(BoardSpotQuery(code="BK0438"))
    assert isinstance(request, BoardSpotRequest)
    assert request.url() == f"{config.QUOTE_HOST}{config.STOCK_GET_PATH}"
    assert request.params() == {
        "fields": "f43,f44,f45,f46,f47,f48,f168,f169,f170,f171,f57,f58",
        "mpi": "1000",
        "invt": "2",
        "fltt": "1",
        "secid": "90.BK0438",
    }


@pytest.mark.parametrize("code", ["0438", "BK", "bk0438", "", 123, None])
def test_request_rejects_invalid_board_code(code: object) -> None:
    with pytest.raises(ValueError, match="code"):
        board_spot_request(BoardSpotQuery(code=code))  # type: ignore[arg-type]


def test_fixture_replays_board_spot() -> None:
    case = _case()
    query = BoardSpotQuery(**case["query"])
    request = board_spot_request(query)
    call = case["requests"][0]
    assert request.url() == call["url"]
    assert request.params() == call["params"]
    spot = fetch_board_spot(_FixtureClient(call["response"], call), query)
    assert spot == BoardSpot(
        code="BK0438",
        name="食品饮料",
        price=25547.4,
        high=25885.81,
        low=25406.35,
        open=25556.24,
        volume=14804174.0,
        turnover=26969235742.0,
        change_pct=0.13,
        amplitude=1.88,
        turnover_rate=1.54,
        change=31.9,
    )


def test_mapping_allows_missing_fields_as_none() -> None:
    spot = to_board_spot({"rc": 0, "data": {"f57": "BK0438", "f58": "测试板块"}}, "BK0438")
    assert spot.code == "BK0438"
    assert spot.name == "测试板块"
    assert spot.price is None
    assert spot.volume is None
    assert spot.change_pct is None


def test_mapping_requires_data_object() -> None:
    with pytest.raises(InvalidContentError, match="data"):
        to_board_spot({"rc": 0, "data": None}, "BK0438")


@pytest.mark.parametrize(
    ("payload", "error", "message"),
    [
        ({"rc": 100, "data": None}, SecurityNotFoundError, "板块不存在"),
        ({"rc": 1, "data": None}, InvalidContentError, "异常"),
        ({"rc": 0, "data": None}, InvalidContentError, "data"),
    ],
)
def test_source_handles_not_found_and_bad_rc(
    payload: dict[str, Any], error: type[Exception], message: str
) -> None:
    class _StaticClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            return json.dumps(payload)

    source = EastMoneySource(_StaticClient())  # type: ignore[arg-type]
    with pytest.raises(error, match=message):
        source.fetch_board_spot(board_spot_request(BoardSpotQuery()))


def test_board_spot_dataframe_item_value() -> None:
    case = _case()
    call = case["requests"][0]
    spot = fetch_board_spot(_FixtureClient(call["response"], call), BoardSpotQuery())
    frame = to_board_spot_dataframe(spot)
    assert list(frame.columns) == ["item", "value"]
    assert list(frame["item"]) == list(BOARD_SPOT_ITEMS_ZH.values())
    items = dict(zip(frame["item"], frame["value"], strict=True))
    assert items["板块代码"] == "BK0438"
    assert items["板块名称"] == "食品饮料"
    assert items["最新"] == pytest.approx(25547.4)
    assert items["最高"] == pytest.approx(25885.81)
    assert items["最低"] == pytest.approx(25406.35)
    assert items["开盘"] == pytest.approx(25556.24)
    assert items["成交量"] == pytest.approx(14804174.0)
    assert items["成交额"] == pytest.approx(26969235742.0)
    assert items["涨跌幅"] == pytest.approx(0.13)
    assert items["振幅"] == pytest.approx(1.88)
    assert items["换手率"] == pytest.approx(1.54)
    assert items["涨跌额"] == pytest.approx(31.9)


def test_public_entry_and_dataframe_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case()
    call = case["requests"][0]

    class _ReusableClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            assert url == call["url"]
            assert params == call["params"]
            text = json.dumps(call["response"], ensure_ascii=False)
            if validator is not None:
                assert validator(text)
            return text

    monkeypatch.setattr(market_data, "_build_client", lambda _: _ReusableClient())
    spot = em.board_spot_em(BoardSpotQuery())
    assert spot.code == "BK0438" and spot.name == "食品饮料"
    frame = em.df_board_spot_em(BoardSpotQuery())
    assert list(frame["item"]) == list(BOARD_SPOT_ITEMS_ZH.values())
    assert len(frame) == 12


def test_registry_exposes_request_and_source_method() -> None:
    assert registry.board_spot_request is board_spot_request
    assert hasattr(registry.EastMoneySource, "fetch_board_spot")
