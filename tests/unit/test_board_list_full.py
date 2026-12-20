"""板块列表完整上游列（#04/#09）的请求、映射、校验与 DataFrame 行为锁。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import em
from em.application import market_data, registry
from em.application.dataframe import (
    BOARD_LIST_FULL_COLUMNS_ZH,
    to_board_list_full_dataframe,
)
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_boards.board_list_full.board_list_full_em import (
    board_list_full_request,
    fetch_board_list_full,
)
from em.channels.eastmoney.mapping import to_board_list_full_page
from em.channels.eastmoney.request import ClistRequest
from em.channels.eastmoney.source import EastMoneySource
from em.core.errors import InvalidContentError
from em.domain.models import BoardListFullItem, BoardListFullPage
from em.domain.queries import BoardListQuery

pd = pytest.importorskip("pandas")
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/board_list_full_live.json"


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


def _case(key: str) -> dict[str, Any]:
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    case = data[key]
    call = case["requests"][0]
    digest = hashlib.sha256(
        json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert call["response_sha256"] == digest
    return case


def test_request_params_and_url() -> None:
    request = board_list_full_request(
        BoardListQuery(board_type="concept", level="ignored", sort="f12", page=2, size=50)
    )
    assert isinstance(request, ClistRequest)
    assert request.url() == f"{config.QUOTE_HOST}{config.CLIST_PATH}"
    params = request.params()
    assert params["fs"] == config.BOARD_CONCEPT_FS
    assert params["fields"] == "f12,f14,f2,f3,f4,f8,f20,f104,f105,f128,f136,f140"
    assert params["fid"] == "f12"
    assert params["fltt"] == "2"
    assert params["pn"] == "2" and params["pz"] == "50"


def test_request_industry_level_and_fallback() -> None:
    assert (
        board_list_full_request(BoardListQuery(board_type="industry", level="2")).params()["fs"]
        == "m:90+s:4+f:!50"
    )
    assert (
        board_list_full_request(BoardListQuery(board_type="nope", level="2")).params()["fs"]
        == "m:90+s:4+f:!50"
    )
    assert (
        board_list_full_request(BoardListQuery(board_type="region")).params()["fs"]
        == config.BOARD_REGION_FS
    )


@pytest.mark.parametrize(
    ("query", "message"),
    [
        (BoardListQuery(sort="price"), "sort"),
        (BoardListQuery(page=0), "page"),
        (BoardListQuery(page=True), "page"),  # type: ignore[arg-type]
        (BoardListQuery(size=0), "size"),
        (BoardListQuery(size=101), "size"),
    ],
)
def test_request_rejects_invalid_fields(query: BoardListQuery, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        board_list_full_request(query)


@pytest.mark.parametrize(
    (
        "key",
        "total",
        "name",
        "code",
        "price",
        "change",
        "change_pct",
        "cap",
        "up",
        "down",
        "leader",
        "leader_pct",
        "leader_code",
    ),
    [
        (
            "board_list_concept",
            576,
            "昨日打二板以上表现",
            "BK1645",
            71164.43,
            3371.97,
            4.97,
            26362265000.0,
            2,
            0,
            "首开股份",
            6.59,
            "600376",
        ),
        (
            "board_list_industry",
            31,
            "公用事业",
            "BK0427",
            8482.18,
            91.58,
            1.09,
            4119780176000.0,
            104,
            29,
            "露笑科技",
            10.04,
            "002617",
        ),
    ],
)
def test_fixture_replays_both_board_types(
    key: str,
    total: int,
    name: str,
    code: str,
    price: float,
    change: float,
    change_pct: float,
    cap: float,
    up: int,
    down: int,
    leader: str,
    leader_pct: float,
    leader_code: str,
) -> None:
    case = _case(key)
    query = BoardListQuery(**case["query"])
    request = board_list_full_request(query)
    call = case["requests"][0]
    assert request.url() == call["url"]
    assert request.params() == call["params"]
    page = fetch_board_list_full(_FixtureClient(call["response"], call), query)
    assert isinstance(page, BoardListFullPage)
    assert page.total == total
    assert len(page.items) == 3
    first = page.items[0]
    assert isinstance(first, BoardListFullItem)
    assert first.sequence == 1
    assert (first.name, first.code) == (name, code)
    assert first.price == pytest.approx(price)
    assert first.change == pytest.approx(change)
    assert first.change_pct == pytest.approx(change_pct)
    assert first.total_market_cap == pytest.approx(cap)
    assert first.turnover_rate is not None
    assert (first.up_count, first.down_count) == (up, down)
    assert first.leader_name == leader
    assert first.leader_change_pct == pytest.approx(leader_pct)
    assert first.leader_code == leader_code


def test_sequence_offset_and_missing_fields() -> None:
    payload = {
        "rc": 0,
        "data": {
            "total": 5,
            "diff": [{"f12": "BK0001", "f14": "测试一"}, {"f12": "BK0002", "f14": "测试二"}],
        },
    }
    page = to_board_list_full_page(payload, page=2, page_size=2)
    assert page.total == 5
    assert [item.sequence for item in page.items] == [3, 4]
    assert page.items[0].price is None
    assert page.items[0].leader_name is None
    assert page.items[0].leader_code is None


def test_empty_page_and_bad_rc() -> None:
    empty = to_board_list_full_page({"rc": 0, "data": {"total": 0, "diff": []}})
    assert empty.total == 0 and empty.items == ()
    frame = to_board_list_full_dataframe(empty)
    assert frame.empty
    assert list(frame.columns) == list(BOARD_LIST_FULL_COLUMNS_ZH.values())

    class _StaticClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            return json.dumps({"rc": 1, "data": None})

    source = EastMoneySource(_StaticClient())  # type: ignore[arg-type]
    with pytest.raises(InvalidContentError, match="异常"):
        source.fetch_board_list_full(board_list_full_request(BoardListQuery()))


def test_out_of_range_page_returns_empty_and_rejects_malformed() -> None:
    class _EmptyClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            text = json.dumps({"rc": 102, "data": None})
            if validator is not None:
                assert validator(text)
            return text

    source = EastMoneySource(_EmptyClient())  # type: ignore[arg-type]
    page = source.fetch_board_list_full(board_list_full_request(BoardListQuery()))
    assert page.total == 0 and page.items == ()
    with pytest.raises(InvalidContentError, match="data"):
        to_board_list_full_page({"rc": 0, "data": []})
    with pytest.raises(InvalidContentError, match="diff"):
        to_board_list_full_page({"rc": 0, "data": {"diff": {}}})
    with pytest.raises(InvalidContentError, match="非对象"):
        to_board_list_full_page({"rc": 0, "data": {"diff": ["bad"]}})


def test_dataframe_default_custom_and_public_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case("board_list_concept")
    call = case["requests"][0]
    query = BoardListQuery(**case["query"])
    page = fetch_board_list_full(_FixtureClient(call["response"], call), query)
    frame = to_board_list_full_dataframe(page)
    assert list(frame.columns) == list(BOARD_LIST_FULL_COLUMNS_ZH.values())
    assert frame.columns.is_unique and len(frame) == 3
    assert frame.iloc[0]["排名"] == 1
    assert frame.iloc[0]["板块代码"] == "BK1645"
    assert frame.iloc[0]["总市值"] == pytest.approx(26362265000.0)
    assert frame.iloc[0]["领涨股票-代码"] == "600376"
    renamed = to_board_list_full_dataframe(
        page, {field: field for field in BOARD_LIST_FULL_COLUMNS_ZH}
    )
    assert list(renamed.columns) == list(BOARD_LIST_FULL_COLUMNS_ZH)
    partial = to_board_list_full_dataframe(page, {"code": "代码"})
    assert list(partial.columns)[2] == "代码"

    class _ReusableClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            assert url == call["url"]
            assert params == call["params"]
            text = json.dumps(call["response"], ensure_ascii=False)
            if validator is not None:
                assert validator(text)
            return text

    monkeypatch.setattr(market_data, "_build_client", lambda _: _ReusableClient())
    public_page = em.board_list_full_em(query)
    assert public_page.total == 576 and len(public_page.items) == 3
    public_frame = em.df_board_list_full_em(query)
    assert list(public_frame.columns) == list(BOARD_LIST_FULL_COLUMNS_ZH.values())


def test_registry_exposes_request_and_source_method() -> None:
    assert registry.board_list_full_request is board_list_full_request
    assert hasattr(registry.EastMoneySource, "fetch_board_list_full")
