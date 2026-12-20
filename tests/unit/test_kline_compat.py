"""K 线兼容增强：上游周期/复权别名与板块 K 线按名称解析。"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

import em
from em.application import convenience
from em.application.resolve import BoardRef
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_boards.board_kline.board_kline_em import (
    board_kline_request,
)
from em.channels.eastmoney.ashare_boards.board_kline.board_kline_em import (
    normalize_period as normalize_board_period,
)
from em.channels.eastmoney.ashare_stocks.stock_kline.stock_kline_em import (
    kline_request,
    normalize_adjust,
    normalize_period,
)
from em.core.settings import Settings
from em.domain.queries import BoardKlineQuery, KlineQuery

_URL = "http://proxy.example:8080"


@pytest.mark.parametrize(
    ("alias", "expected", "klt"),
    [
        ("daily", "day", 101),
        ("weekly", "week", 102),
        ("monthly", "month", 103),
        ("日k", "day", 101),
        ("周k", "week", 102),
        ("月k", "month", 103),
    ],
)
def test_period_aliases_compatible(alias: str, expected: str, klt: int) -> None:
    assert normalize_period(alias) == expected
    assert normalize_board_period(alias) == expected
    assert kline_request(KlineQuery(period=alias)).klt == klt == config.KLT_PERIODS[expected]
    assert board_kline_request(BoardKlineQuery(period=alias)).klt == klt
    assert kline_request(KlineQuery(period=alias)).period == expected
    assert board_kline_request(BoardKlineQuery(period=alias)).period == expected


def test_empty_adjust_alias_maps_to_none() -> None:
    assert normalize_adjust("") == "none"
    request = kline_request(KlineQuery(adjust=""))
    assert request.adjust == "none"
    assert request.fqt == 0
    assert normalize_adjust("unknown") == "qfq"


def test_board_kline_by_name_resolves_and_passes_settings(monkeypatch) -> None:
    settings = Settings(proxy_url=_URL)
    lookup = MagicMock(return_value=BoardRef("BK0438", "食品饮料"))
    fetch = MagicMock(return_value="series")
    monkeypatch.setattr(convenience, "resolve_board", lookup)
    monkeypatch.setattr(convenience, "board_kline_em", fetch)

    result = convenience.board_kline_by_name(
        "食品饮料",
        period="weekly",
        beg="20260101",
        end="20261218",
        settings=settings,
    )
    assert result == "series"
    lookup.assert_called_once_with("食品饮料", settings=settings)
    query = fetch.call_args.args[0]
    assert query == BoardKlineQuery(board="BK0438", period="weekly", beg="20260101", end="20261218")
    assert fetch.call_args.kwargs["settings"] is settings
    assert "board_kline_by_name" in em.__all__
    assert em.board_kline_by_name is convenience.board_kline_by_name


def test_board_kline_by_name_returns_none_when_not_found(monkeypatch) -> None:
    lookup = MagicMock(return_value=None)
    fetch = MagicMock()
    monkeypatch.setattr(convenience, "resolve_board", lookup)
    monkeypatch.setattr(convenience, "board_kline_em", fetch)
    assert convenience.board_kline_by_name("不存在的板块") is None
    fetch.assert_not_called()
