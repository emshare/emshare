"""板块成分股完整行情（#01/#06）的请求、映射、校验与 DataFrame 行为锁。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import em
from em.application import market_data, registry
from em.application.dataframe import (
    BOARD_CONSTITUENT_FULL_COLUMNS_ZH,
    to_board_constituent_full_dataframe,
)
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_boards.board_constituent_full.board_constituent_full_em import (
    board_constituent_full_request,
    fetch_board_constituent_full,
)
from em.channels.eastmoney.mapping import to_board_constituent_full_page
from em.channels.eastmoney.request import ClistRequest
from em.channels.eastmoney.source import EastMoneySource
from em.core.errors import InvalidContentError
from em.domain.models import BoardConstituent, BoardConstituentPage
from em.domain.queries import BoardConstituentFullQuery

pd = pytest.importorskip("pandas")
_FIXTURE = (
    Path(__file__).resolve().parents[1] / "fixtures/eastmoney/board_constituent_full_live.json"
)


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
    case = data["board_constituent_full"]
    call = case["requests"][0]
    digest = hashlib.sha256(
        json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert call["response_sha256"] == digest
    return case


def test_request_params_and_url() -> None:
    request = board_constituent_full_request(
        BoardConstituentFullQuery(board="BK0438", sort="f23", page=2, size=50)
    )
    assert isinstance(request, ClistRequest)
    assert request.url() == f"{config.QUOTE_HOST}{config.CLIST_PATH}"
    params = request.params()
    assert params["fs"] == "b:BK0438 f:!50"
    assert params["fields"] == "f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f15,f16,f17,f18,f23,f62"
    assert params["fid"] == "f23"
    assert params["fltt"] == "2"
    assert params["pn"] == "2" and params["pz"] == "50"


@pytest.mark.parametrize(
    ("query", "message"),
    [
        (BoardConstituentFullQuery(board="0438"), "board"),
        (BoardConstituentFullQuery(board="bk0438"), "board"),
        (BoardConstituentFullQuery(sort="price"), "sort"),
        (BoardConstituentFullQuery(page=0), "page"),
        (BoardConstituentFullQuery(page=True), "page"),  # type: ignore[arg-type]
        (BoardConstituentFullQuery(size=0), "size"),
        (BoardConstituentFullQuery(size=101), "size"),
    ],
)
def test_request_rejects_invalid_fields(query: BoardConstituentFullQuery, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        board_constituent_full_request(query)


def test_fixture_replays_full_page() -> None:
    case = _case()
    query = BoardConstituentFullQuery(**case["query"])
    request = board_constituent_full_request(query)
    call = case["requests"][0]
    assert request.url() == call["url"]
    assert request.params() == call["params"]
    page = fetch_board_constituent_full(_FixtureClient(call["response"], call), query)
    assert isinstance(page, BoardConstituentPage)
    assert page.total == 134
    assert len(page.items) == 20
    first = page.items[0]
    assert isinstance(first, BoardConstituent)
    assert first.sequence == 1
    assert (first.code, first.name) == ("605179", "一鸣食品")
    assert first.price == pytest.approx(24.65)
    assert first.change_pct == pytest.approx(8.4)
    assert first.change == pytest.approx(1.91)
    assert first.volume == pytest.approx(374340)
    assert first.turnover == pytest.approx(896486356.0)
    assert first.amplitude == pytest.approx(11.43)
    assert first.high == pytest.approx(25.0)
    assert first.low == pytest.approx(22.4)
    assert first.open == pytest.approx(22.5)
    assert first.pre_close == pytest.approx(22.74)
    assert first.turnover_rate == pytest.approx(9.34)
    assert first.pe_dynamic == pytest.approx(219.34)
    assert first.pb == pytest.approx(8.56)
    assert first.main_net_inflow == pytest.approx(56245541.0)
    assert page.items[1].sequence == 2


def test_sequence_respects_page_offset() -> None:
    payload = {
        "rc": 0,
        "data": {
            "total": 5,
            "diff": [{"f12": "600000", "f14": "浦发银行"}, {"f12": "600519", "f14": "贵州茅台"}],
        },
    }
    page = to_board_constituent_full_page(payload, page=2, page_size=2)
    assert page.total == 5
    assert [item.sequence for item in page.items] == [3, 4]
    assert page.items[0].price is None
    assert page.items[0].pb is None


def test_empty_page_and_missing_data() -> None:
    empty = to_board_constituent_full_page({"rc": 0, "data": {"total": 0, "diff": []}})
    assert empty.total == 0 and empty.items == ()
    frame = to_board_constituent_full_dataframe(empty)
    assert frame.empty
    assert list(frame.columns) == list(BOARD_CONSTITUENT_FULL_COLUMNS_ZH.values())


def test_out_of_range_page_and_nonexistent_board_return_empty() -> None:
    class _EmptyClient:
        def __init__(self) -> None:
            self.validated = False

        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            text = json.dumps({"rc": 102, "data": None})
            if validator is not None:
                assert validator(text)
                self.validated = True
            return text

    client = _EmptyClient()
    page = fetch_board_constituent_full(client, BoardConstituentFullQuery(board="BK9999"))
    assert client.validated
    assert page.total == 0 and page.items == ()


def test_malformed_clist_shapes_rejected() -> None:
    with pytest.raises(InvalidContentError, match="data"):
        to_board_constituent_full_page({"rc": 0, "data": []})
    with pytest.raises(InvalidContentError, match="diff"):
        to_board_constituent_full_page({"rc": 0, "data": {"diff": {}}})
    with pytest.raises(InvalidContentError, match="非对象"):
        to_board_constituent_full_page({"rc": 0, "data": {"diff": [1]}})


def test_source_rejects_bad_rc() -> None:
    class _StaticClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            return json.dumps({"rc": 1, "data": None})

    source = EastMoneySource(_StaticClient())  # type: ignore[arg-type]
    with pytest.raises(InvalidContentError, match="异常"):
        source.fetch_board_constituent_full(
            board_constituent_full_request(BoardConstituentFullQuery())
        )


def test_dataframe_default_custom_and_empty() -> None:
    case = _case()
    call = case["requests"][0]
    page = fetch_board_constituent_full(
        _FixtureClient(call["response"], call), BoardConstituentFullQuery()
    )
    frame = to_board_constituent_full_dataframe(page)
    assert list(frame.columns) == list(BOARD_CONSTITUENT_FULL_COLUMNS_ZH.values())
    assert frame.columns.is_unique and len(frame) == 20
    assert frame.iloc[0]["序号"] == 1
    assert frame.iloc[0]["代码"] == "605179"
    assert frame.iloc[0]["最新价"] == pytest.approx(24.65)
    assert frame.iloc[0]["市盈率-动态"] == pytest.approx(219.34)
    assert frame.iloc[0]["市净率"] == pytest.approx(8.56)
    assert frame.iloc[0]["主力净流入"] == pytest.approx(56245541.0)
    renamed = to_board_constituent_full_dataframe(
        page, {field: field for field in BOARD_CONSTITUENT_FULL_COLUMNS_ZH}
    )
    assert list(renamed.columns) == list(BOARD_CONSTITUENT_FULL_COLUMNS_ZH)
    partial = to_board_constituent_full_dataframe(page, {"code": "股票代码"})
    assert list(partial.columns)[1] == "股票代码"
    assert next(iter(partial.columns)) == "序号"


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
    query = BoardConstituentFullQuery(**case["query"])
    page = em.board_constituent_full_em(query)
    assert page.total == 134 and len(page.items) == 20
    frame = em.df_board_constituent_full_em(query)
    assert list(frame.columns) == list(BOARD_CONSTITUENT_FULL_COLUMNS_ZH.values())
    assert len(frame) == 20


def test_registry_exposes_request_and_source_method() -> None:
    assert registry.board_constituent_full_request is board_constituent_full_request
    assert hasattr(registry.EastMoneySource, "fetch_board_constituent_full")
