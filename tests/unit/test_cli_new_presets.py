"""新增 6 个 CLI 预设的参数传递、渲染与非法参数行为锁。"""

from __future__ import annotations

import pytest

from em.cli import main
from em.domain.models import (
    BoardConstituent,
    BoardConstituentPage,
    BoardListFullItem,
    BoardListFullPage,
    BoardSpot,
    DataRecord,
    DataRecordPage,
    HkStockListFullItem,
    HkStockListFullPage,
    StockListFullItem,
    StockListFullPage,
)
from em.domain.queries import (
    BoardConstituentFullQuery,
    BoardListQuery,
    BoardSpotQuery,
    HkStockListFullQuery,
    ShareholderTop10Query,
    StockListFullQuery,
)


def test_main_shareholdertop10_preset(monkeypatch, capsys) -> None:
    seen: list[ShareholderTop10Query] = []

    def fake(query: ShareholderTop10Query) -> DataRecordPage:
        seen.append(query)
        page = DataRecord(("code", "name"), ("600519", "贵州茅台"))
        return DataRecordPage(("code", "name"), 1, (page,))

    monkeypatch.setattr("em.cli.shareholder_top10_em", fake)
    rc = main(
        [
            "--preset",
            "shareholdertop10",
            "--dataset",
            "free_holding",
            "--code",
            "600519",
            "--report-date",
            "20260930",
            "--head",
            "1",
        ]
    )
    assert rc == 0
    assert seen == [
        ShareholderTop10Query(dataset="free_holding", code="600519", report_date="20260930")
    ]
    out = capsys.readouterr().out
    assert "F10 十大股东 free_holding" in out and "贵州茅台" in out


def test_main_boardspot_preset(monkeypatch, capsys) -> None:
    seen: list[BoardSpotQuery] = []

    def fake(query: BoardSpotQuery) -> BoardSpot:
        seen.append(query)
        return BoardSpot(code="BK0438", name="食品饮料", price=25547.4, turnover=26969235742.0)

    monkeypatch.setattr("em.cli.board_spot_em", fake)
    assert main(["--preset", "boardspot", "--board", "BK0438"]) == 0
    assert seen == [BoardSpotQuery(code="BK0438")]
    out = capsys.readouterr().out
    assert "食品饮料" in out and "成交额" in out


def test_main_boardconsfull_preset(monkeypatch, capsys) -> None:
    seen: list[BoardConstituentFullQuery] = []

    def fake(query: BoardConstituentFullQuery) -> BoardConstituentPage:
        seen.append(query)
        item = BoardConstituent(
            sequence=1, code="600519", name="贵州茅台", price=1500.0, change_pct=1.2
        )
        return BoardConstituentPage(total=1, items=(item,))

    monkeypatch.setattr("em.cli.board_constituent_full_em", fake)
    rc = main(
        [
            "--preset",
            "boardconsfull",
            "--board",
            "BK0438",
            "--sort",
            "f3",
            "--pn",
            "2",
            "--pz",
            "5",
            "--head",
            "1",
        ]
    )
    assert rc == 0
    assert seen == [BoardConstituentFullQuery(board="BK0438", sort="f3", page=2, size=5)]
    out = capsys.readouterr().out
    assert "贵州茅台" in out and "成分股" in out


def test_main_boardlistfull_preset(monkeypatch, capsys) -> None:
    seen: list[BoardListQuery] = []

    def fake(query: BoardListQuery) -> BoardListFullPage:
        seen.append(query)
        item = BoardListFullItem(
            sequence=1,
            name="食品饮料",
            code="BK0438",
            price=1000.0,
            change_pct=1.2,
            total_market_cap=123456789.0,
        )
        return BoardListFullPage(total=1, items=(item,))

    monkeypatch.setattr("em.cli.board_list_full_em", fake)
    rc = main(
        [
            "--preset",
            "boardlistfull",
            "--board-type",
            "concept",
            "--level",
            "2",
            "--sort",
            "f3",
            "--pn",
            "1",
            "--pz",
            "5",
            "--head",
            "1",
        ]
    )
    assert rc == 0
    assert seen == [BoardListQuery(board_type="concept", level="2", sort="f3", page=1, size=5)]
    out = capsys.readouterr().out
    assert "食品饮料" in out and "总市值" in out


def test_main_marketfull_preset(monkeypatch, capsys) -> None:
    seen: list[StockListFullQuery] = []

    def fake(query: StockListFullQuery) -> StockListFullPage:
        seen.append(query)
        item = StockListFullItem(
            sequence=1,
            code="600519",
            name="贵州茅台",
            price=1500.0,
            change_pct=1.2,
            total_market_cap=123456789.0,
        )
        return StockListFullPage(total=1, items=(item,))

    monkeypatch.setattr("em.cli.stock_list_full_em", fake)
    rc = main(
        [
            "--preset",
            "marketfull",
            "--scope",
            "kc",
            "--sort",
            "f12",
            "--pn",
            "1",
            "--pz",
            "5",
            "--head",
            "1",
        ]
    )
    assert rc == 0
    assert seen == [StockListFullQuery(scope="kc", sort="f12", page=1, size=5)]
    out = capsys.readouterr().out
    assert "贵州茅台" in out and "总市值" in out


def test_main_hklistfull_preset(monkeypatch, capsys) -> None:
    seen: list[HkStockListFullQuery] = []

    def fake(query: HkStockListFullQuery) -> HkStockListFullPage:
        seen.append(query)
        item = HkStockListFullItem(
            sequence=1,
            code="00700",
            name="腾讯控股",
            price=400.0,
            change_pct=-1.0,
            volume=1000.0,
            turnover=400000.0,
        )
        return HkStockListFullPage(total=1, items=(item,))

    monkeypatch.setattr("em.cli.hk_stock_list_full_em", fake)
    rc = main(
        [
            "--preset",
            "hklistfull",
            "--hk-scope",
            "main",
            "--sort",
            "f12",
            "--pn",
            "1",
            "--pz",
            "5",
            "--head",
            "1",
        ]
    )
    assert rc == 0
    assert seen == [HkStockListFullQuery(scope="main", sort="f12", page=1, size=5)]
    out = capsys.readouterr().out
    assert "腾讯控股" in out and "港元" in out


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--preset", "shareholdertop10", "--dataset", "holdings"], "不适用于 shareholdertop10"),
        (["--preset", "shareholdertop10", "--report-date", "20261101"], "季末"),
        (["--preset", "shareholdertop10", "--code", "60051"], "6 位 A 股代码"),
    ],
)
def test_main_rejects_invalid_shareholder_top10_arguments(argv, message, capsys) -> None:
    with pytest.raises(SystemExit) as exc:
        main(argv)
    assert exc.value.code == 2
    assert message in capsys.readouterr().err
