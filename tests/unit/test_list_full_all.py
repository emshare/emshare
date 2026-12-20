"""显式全量/迭代翻页辅助（all/iter）的并发、断点与上限保护行为锁。"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

import pytest

import em
from em.application import market_data
from em.core.errors import IncompleteSnapshotError, InvalidContentError, NetworkError
from em.domain.models import (
    BoardConstituent,
    BoardConstituentPage,
    BoardListFullItem,
    BoardListFullPage,
    HkStockListFullItem,
    HkStockListFullPage,
    StockListFullItem,
    StockListFullPage,
)
from em.domain.queries import (
    BoardConstituentFullQuery,
    BoardListQuery,
    HkStockListFullQuery,
    StockListFullQuery,
)

_KIND_BY_METHOD = {
    "fetch_board_constituent_full": "board_cons",
    "fetch_board_list_full": "board_list",
    "fetch_stock_list_full": "stock",
    "fetch_hk_stock_list_full": "hk",
}
_PAGE_CLASS = {
    "board_cons": BoardConstituentPage,
    "board_list": BoardListFullPage,
    "stock": StockListFullPage,
    "hk": HkStockListFullPage,
}


class _FakeClient:
    def __init__(self) -> None:
        self.closed = False
        self.calls: list[dict[str, Any]] = []

    def close(self) -> None:
        self.closed = True


def _patch_source(
    monkeypatch: pytest.MonkeyPatch,
    handler: Callable[[str, dict[str, str]], Any],
) -> tuple[_FakeClient, list[dict[str, Any]]]:
    client = _FakeClient()
    build_calls: list[dict[str, Any]] = []

    def fake_build(settings: Any = None, **kwargs: Any) -> _FakeClient:
        build_calls.append(kwargs)
        return client

    class _FakeSource:
        def __init__(self, inner: _FakeClient) -> None:
            self.inner = inner

        def _fetch(self, method: str, request: Any) -> Any:
            params = request.params()
            kind = _KIND_BY_METHOD[method]
            client.calls.append({"kind": kind, "params": params})
            return handler(kind, params)

        def fetch_board_constituent_full(self, request: Any) -> Any:
            return self._fetch("fetch_board_constituent_full", request)

        def fetch_board_list_full(self, request: Any) -> Any:
            return self._fetch("fetch_board_list_full", request)

        def fetch_stock_list_full(self, request: Any) -> Any:
            return self._fetch("fetch_stock_list_full", request)

        def fetch_hk_stock_list_full(self, request: Any) -> Any:
            return self._fetch("fetch_hk_stock_list_full", request)

    monkeypatch.setattr(market_data, "_build_client", fake_build)
    monkeypatch.setattr(market_data.registry, "EastMoneySource", _FakeSource)
    return client, build_calls


def _page(kind: str, page_no: int, page_size: int, total: int) -> Any:
    offset = (page_no - 1) * page_size
    count = max(0, min(page_size, total - offset))
    items: list[Any] = []
    for i in range(count):
        code = f"{offset + i + 1:06d}"
        seq = offset + i + 1
        if kind == "board_cons":
            items.append(BoardConstituent(sequence=seq, code=code, name=f"股{seq}", price=1.0))
        elif kind == "board_list":
            items.append(
                BoardListFullItem(sequence=seq, name=f"板块{seq}", code=f"BK{seq:04d}", price=1.0)
            )
        elif kind == "stock":
            items.append(StockListFullItem(sequence=seq, code=code, name=f"股{seq}", price=1.0))
        else:
            items.append(HkStockListFullItem(sequence=seq, code=code, name=f"股{seq}", price=1.0))
    return _PAGE_CLASS[kind](total=total, items=tuple(items))


def test_iter_stock_list_full_stable_sort_and_close(monkeypatch) -> None:
    total = 250
    client, _ = _patch_source(
        monkeypatch, lambda kind, params: _page(kind, int(params["pn"]), int(params["pz"]), total)
    )
    pages = list(
        market_data.iter_stock_list_full(
            StockListFullQuery(scope="bj", sort="f3", page=5, size=5), page_size=100
        )
    )
    assert [len(p.items) for p in pages] == [100, 100, 50]
    assert all(p.total == total for p in pages)
    assert [c["params"]["pn"] for c in client.calls] == ["1", "2", "3"]
    assert all(c["params"]["fid"] == "f12" for c in client.calls)
    assert all(c["params"]["pz"] == "100" for c in client.calls)
    assert client.closed

    client2, _ = _patch_source(
        monkeypatch, lambda kind, params: _page(kind, int(params["pn"]), int(params["pz"]), total)
    )
    iterator = market_data.iter_stock_list_full(StockListFullQuery(), page_size=100)
    first = next(iterator)
    assert first.items[0].sequence == 1
    iterator.close()  # type: ignore[attr-defined]
    assert client2.closed


def test_full_all_concurrent_retry_merge_and_probe(monkeypatch) -> None:
    total = 250
    lock = threading.Lock()
    attempts: dict[int, int] = {}

    def handler(kind: str, params: dict[str, str]) -> Any:
        page_no = int(params["pn"])
        with lock:
            attempts[page_no] = attempts.get(page_no, 0) + 1
            fail = page_no == 2 and attempts[page_no] == 1
        if fail:
            raise NetworkError("模拟第 2 页首次失败")
        return _page(kind, page_no, int(params["pz"]), total)

    client, build_calls = _patch_source(monkeypatch, handler)
    result = market_data.stock_list_full_all(
        StockListFullQuery(scope="bj", sort="f3"),
        page_size=100,
        workers=3,
        max_rounds=2,
    )
    assert result.total == 250 and len(result.items) == 250
    assert [item.sequence for item in result.items] == list(range(1, 251))
    assert attempts[2] == 2
    assert build_calls and build_calls[0]["isolated"] is True
    assert build_calls[0]["probe_all"] is True
    assert client.closed


def test_full_all_checkpoint_resume_after_incomplete(monkeypatch) -> None:
    total = 250
    checkpoint: dict[int, StockListFullPage] = {}
    fail_page2 = [True]
    attempts: dict[int, int] = {}
    lock = threading.Lock()

    def handler(kind: str, params: dict[str, str]) -> Any:
        page_no = int(params["pn"])
        with lock:
            attempts[page_no] = attempts.get(page_no, 0) + 1
        if page_no == 2 and fail_page2[0]:
            raise NetworkError("第 2 页持续失败")
        return _page(kind, page_no, int(params["pz"]), total)

    client, _ = _patch_source(monkeypatch, handler)
    with pytest.raises(IncompleteSnapshotError) as exc_info:
        market_data.stock_list_full_all(
            StockListFullQuery(), max_rounds=1, workers=2, checkpoint=checkpoint
        )
    assert exc_info.value.total == 250
    assert exc_info.value.fetched == 150
    assert exc_info.value.partial.total == 250
    assert len(exc_info.value.partial.items) == 150
    assert set(checkpoint) == {1, 3}
    assert client.closed

    attempts.clear()
    fail_page2[0] = False
    resumed = market_data.stock_list_full_all(
        StockListFullQuery(), max_rounds=1, workers=2, checkpoint=checkpoint
    )
    assert resumed.total == 250 and len(resumed.items) == 250
    assert [item.sequence for item in resumed.items] == list(range(1, 251))
    assert attempts == {2: 1}  # 第 1/3 页从 checkpoint 续取，不重复请求
    assert set(checkpoint) == {1, 2, 3}


def test_full_all_first_page_retries(monkeypatch) -> None:
    total = 2
    attempts: dict[int, int] = {}
    lock = threading.Lock()

    def handler(kind: str, params: dict[str, str]) -> Any:
        page_no = int(params["pn"])
        with lock:
            attempts[page_no] = attempts.get(page_no, 0) + 1
            fail = page_no == 1 and attempts[page_no] == 1
        if fail:
            raise NetworkError("首页首次失败")
        return _page(kind, page_no, int(params["pz"]), total)

    client, _ = _patch_source(monkeypatch, handler)
    result = market_data.stock_list_full_all(StockListFullQuery(), max_rounds=2, workers=1)
    assert result.total == 2 and len(result.items) == 2
    assert attempts[1] == 2
    assert client.closed

    attempts.clear()
    with pytest.raises(NetworkError):
        market_data.stock_list_full_all(StockListFullQuery(), max_rounds=1, workers=1)


def test_full_all_retries_short_and_total_mismatch_pages(monkeypatch) -> None:
    total = 250
    attempts: dict[int, int] = {}
    mode = ["short"]
    lock = threading.Lock()

    def handler(kind: str, params: dict[str, str]) -> Any:
        page_no = int(params["pn"])
        page_size = int(params["pz"])
        with lock:
            attempts[page_no] = attempts.get(page_no, 0) + 1
            first_try = attempts[page_no] == 1
        if page_no == 2 and mode[0] == "short" and first_try:
            return StockListFullPage(total=total, items=())
        if page_no == 2 and mode[0] == "mismatch":
            return StockListFullPage(
                total=total - 1, items=_page(kind, page_no, page_size, total).items
            )
        return _page(kind, page_no, page_size, total)

    client, _ = _patch_source(monkeypatch, handler)
    result = market_data.stock_list_full_all(StockListFullQuery(), max_rounds=2, workers=2)
    assert result.total == 250 and len(result.items) == 250
    assert attempts[2] == 2

    # 持续 total 不一致：重试耗尽后按不完整处理
    attempts.clear()
    mode[0] = "mismatch"
    with pytest.raises(IncompleteSnapshotError):
        market_data.stock_list_full_all(StockListFullQuery(), max_rounds=2, workers=2)
    assert attempts[2] == 2
    assert client.closed


def test_full_all_duplicate_code_dedupes_and_renumbers(monkeypatch) -> None:
    pages = {
        1: StockListFullPage(
            total=3,
            items=(
                StockListFullItem(sequence=1, code="000001", name="A"),
                StockListFullItem(sequence=2, code="000002", name="B"),
            ),
        ),
        2: StockListFullPage(
            total=3,
            items=(
                StockListFullItem(sequence=3, code="000002", name="B"),
                StockListFullItem(sequence=4, code="000003", name="C"),
            ),
        ),
    }
    _patch_source(monkeypatch, lambda kind, params: pages[int(params["pn"])])
    result = market_data.stock_list_full_all(StockListFullQuery(), page_size=2, workers=2)
    assert [i.code for i in result.items] == ["000001", "000002", "000003"]
    assert [i.sequence for i in result.items] == [1, 2, 3]
    assert result.total == 3


def test_full_all_cap_and_validation(monkeypatch) -> None:
    client, _ = _patch_source(
        monkeypatch, lambda kind, params: _page(kind, int(params["pn"]), int(params["pz"]), 250)
    )
    with pytest.raises(ValueError, match="max_pages"):
        market_data.stock_list_full_all(StockListFullQuery(), page_size=100, max_pages=2)
    assert [c["params"]["pn"] for c in client.calls] == ["1"]
    assert client.closed

    for kwargs in (
        {"page_size": 0},
        {"page_size": 101},
        {"page_size": True},
        {"max_pages": 0},
        {"max_pages": 1001},
        {"workers": 0},
        {"workers": 21},
        {"workers": True},
        {"max_rounds": 0},
        {"max_rounds": 11},
    ):
        with pytest.raises(ValueError):
            market_data.stock_list_full_all(StockListFullQuery(), **kwargs)


def test_iter_rejects_short_or_total_mismatch_pages(monkeypatch) -> None:
    def handler(kind: str, params: dict[str, str]) -> Any:
        page_no = int(params["pn"])
        page_size = int(params["pz"])
        if page_no == 2:
            return StockListFullPage(total=250, items=())
        return _page(kind, page_no, page_size, 250)

    client, _ = _patch_source(monkeypatch, handler)
    iterator = market_data.iter_stock_list_full(StockListFullQuery(), page_size=100)
    first = next(iterator)
    assert first.total == 250
    with pytest.raises(InvalidContentError, match="第2页返回异常"):
        next(iterator)
    assert client.closed


def test_iter_cap_and_empty_total(monkeypatch) -> None:
    _patch_source(
        monkeypatch, lambda kind, params: _page(kind, int(params["pn"]), int(params["pz"]), 250)
    )
    with pytest.raises(ValueError, match="max_pages"):
        list(market_data.iter_stock_list_full(StockListFullQuery(), page_size=100, max_pages=2))

    empty_client, _ = _patch_source(
        monkeypatch, lambda kind, params: _page(kind, int(params["pn"]), int(params["pz"]), 0)
    )
    result = market_data.stock_list_full_all(StockListFullQuery())
    assert result.total == 0 and result.items == ()
    assert [c["params"]["pn"] for c in empty_client.calls] == ["1"]
    assert empty_client.closed


@pytest.mark.parametrize(
    ("wrapper_name", "query", "kind", "expected_fs", "page_cls"),
    [
        (
            "board_constituent_full_all",
            BoardConstituentFullQuery(board="BK0438"),
            "board_cons",
            "b:BK0438 f:!50",
            BoardConstituentPage,
        ),
        (
            "board_list_full_all",
            BoardListQuery(board_type="concept", level="1"),
            "board_list",
            "m:90+t:3+f:!50",
            BoardListFullPage,
        ),
        (
            "stock_list_full_all",
            StockListFullQuery(scope="kc", sort="f3"),
            "stock",
            "m:1 t:23",
            StockListFullPage,
        ),
        (
            "hk_stock_list_full_all",
            HkStockListFullQuery(scope="gem", sort="f3"),
            "hk",
            "m:128 t:4",
            HkStockListFullPage,
        ),
    ],
)
def test_all_wrappers_dispatch(
    monkeypatch, wrapper_name, query, kind, expected_fs, page_cls
) -> None:
    client, _ = _patch_source(
        monkeypatch,
        lambda got_kind, params: _page(got_kind, int(params["pn"]), int(params["pz"]), 2),
    )
    wrapper = getattr(em, wrapper_name)
    result = wrapper(query, page_size=100, workers=1)
    assert isinstance(result, page_cls)
    assert result.total == 2 and len(result.items) == 2
    assert result.items[0].code == ("BK0001" if kind == "board_list" else "000001")
    assert [c["kind"] for c in client.calls] == [kind]
    assert client.calls[0]["params"]["fid"] == "f12"
    assert client.calls[0]["params"]["fs"] == expected_fs
    assert client.closed


@pytest.mark.parametrize(
    ("wrapper_name", "query", "kind", "page_cls"),
    [
        (
            "iter_board_constituent_full",
            BoardConstituentFullQuery(),
            "board_cons",
            BoardConstituentPage,
        ),
        ("iter_board_list_full", BoardListQuery(), "board_list", BoardListFullPage),
        ("iter_stock_list_full", StockListFullQuery(), "stock", StockListFullPage),
        ("iter_hk_stock_list_full", HkStockListFullQuery(), "hk", HkStockListFullPage),
    ],
)
def test_iter_wrappers_dispatch(monkeypatch, wrapper_name, query, kind, page_cls) -> None:
    _patch_source(
        monkeypatch,
        lambda got_kind, params: _page(got_kind, int(params["pn"]), int(params["pz"]), 1),
    )
    pages = list(getattr(em, wrapper_name)(query, page_size=100))
    assert len(pages) == 1 and isinstance(pages[0], page_cls)
    assert pages[0].total == 1
