"""新增接口的跨接口边界行为锁：null 文本、重复列名与空响应。"""

from __future__ import annotations

import pytest

from em.application.dataframe import (
    to_board_constituent_full_dataframe,
    to_board_list_full_dataframe,
    to_hk_stock_list_full_dataframe,
    to_stock_list_full_dataframe,
)
from em.channels.eastmoney.mapping import (
    to_board_constituent_full_page,
    to_board_list_full_page,
    to_board_spot,
    to_hk_stock_list_full_page,
    to_stock_list_full_page,
)
from em.domain.models import (
    BoardConstituentPage,
    BoardListFullPage,
    HkStockListFullPage,
    StockListFullPage,
)

pd = pytest.importorskip("pandas")


@pytest.mark.parametrize(
    ("mapper", "label"),
    [
        (to_stock_list_full_page, "stock"),
        (to_hk_stock_list_full_page, "hk"),
        (to_board_list_full_page, "board"),
        (to_board_constituent_full_page, "board_cons"),
    ],
)
def test_null_code_and_name_are_empty_not_string_none(mapper, label: str) -> None:
    page = mapper({"rc": 0, "data": {"total": 1, "diff": [{"f12": None, "f14": None}]}})
    item = page.items[0]
    assert item.code == "", (label, item.code)
    assert item.name == "", (label, item.name)


def test_board_spot_null_code_name_are_empty() -> None:
    spot = to_board_spot({"rc": 0, "data": {"f57": None, "f58": None}}, None)
    assert spot.code == "" and spot.name == ""


@pytest.mark.parametrize(
    ("frame_fn", "page"),
    [
        (to_stock_list_full_dataframe, StockListFullPage(0, ())),
        (to_hk_stock_list_full_dataframe, HkStockListFullPage(0, ())),
        (to_board_list_full_dataframe, BoardListFullPage(0, ())),
        (to_board_constituent_full_dataframe, BoardConstituentPage(0, ())),
    ],
)
def test_duplicate_custom_columns_rejected(frame_fn, page) -> None:
    with pytest.raises(ValueError, match="重复"):
        frame_fn(page, {"code": "重复", "name": "重复"})


def test_empty_clist_page_dataframe_columns_preserved() -> None:
    for frame_fn, mapper in [
        (to_stock_list_full_dataframe, to_stock_list_full_page),
        (to_hk_stock_list_full_dataframe, to_hk_stock_list_full_page),
        (to_board_list_full_dataframe, to_board_list_full_page),
        (to_board_constituent_full_dataframe, to_board_constituent_full_page),
    ]:
        page = mapper({"rc": 102, "data": None})
        frame = frame_fn(page)
        assert frame.empty and len(frame.columns) >= 12
