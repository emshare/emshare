"""真实资金流样本字段映射与边界回归。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import em
from em.application import fund_flows, market_data
from em.application.fund_flows import fetch_flow_rank
from em.channels.eastmoney.ashare_indices.index_fund_flow.index_fund_flow_em import (
    _INDEX_FUND_FLOW_FIELDS,
    fetch_index_fund_flow,
)
from em.channels.eastmoney.fund_flow_rankings import (
    _FLOW_FIELDS,
    _MAIN_FIELDS,
    _SECTOR_RANK_FIELDS,
    _flow_record,
    _main_record,
    board_fund_flow_component_request,
    board_fund_flow_rank_request,
    index_fund_flow_request,
    stock_fund_flow_individual_rank_request,
    stock_fund_flow_main_request,
)
from em.core.errors import IncompleteReportError, InvalidContentError
from em.domain.queries import (
    BoardFundFlowComponentQuery,
    BoardFundFlowRankQuery,
    IndexFundFlowQuery,
    StockFundFlowRankQuery,
    StockMainFundFlowQuery,
)

_FIXTURE = Path(__file__).parents[1] / "fixtures/eastmoney/fund_flow_rankings_probe.json"


class _ReplayClient:
    def __init__(self, responses: dict[int, str] | str) -> None:
        self.responses = responses
        self.calls: list[dict[str, str]] = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        self.calls.append(dict(params))
        page = int(params.get("pn", "1"))
        body = self.responses[page] if isinstance(self.responses, dict) else self.responses
        if validator is not None and not validator(body):
            raise InvalidContentError("replay response failed protocol validation")
        return body

    def available_proxies(self, _url: str) -> int:
        return 0


def _cases() -> dict[str, dict[str, object]]:
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    return {item["name"]: item for item in data["cases"]}


def _parse_case(name: str):
    case = _cases()[name]
    response = case["response_text"]
    assert hashlib.sha256(response.encode()).hexdigest() == case["response_sha256"]
    if name == "individual_rank":
        query = StockFundFlowRankQuery(**case["query"])
        request = stock_fund_flow_individual_rank_request(query)

        def mapper(row, sequence):
            return _flow_record(row, request, sequence)

        return fetch_flow_rank(_ReplayClient(response), request, mapper, _FLOW_FIELDS)
    if name == "main_rank":
        request = stock_fund_flow_main_request(StockMainFundFlowQuery(**case["query"]))
        return fetch_flow_rank(_ReplayClient(response), request, _main_record, _MAIN_FIELDS)
    if name == "sector_rank":
        request = board_fund_flow_rank_request(BoardFundFlowRankQuery(**case["query"]))

        def mapper(row, sequence):
            return _flow_record(row, request, sequence, sector_rank=True)

        return fetch_flow_rank(_ReplayClient(response), request, mapper, _SECTOR_RANK_FIELDS)
    if name == "sector_summary":
        request = board_fund_flow_component_request(BoardFundFlowComponentQuery(**case["query"]))

        def mapper(row, sequence):
            return _flow_record(row, request, sequence)

        return fetch_flow_rank(_ReplayClient(response), request, mapper, _FLOW_FIELDS)
    query = IndexFundFlowQuery(**case["query"])
    request = index_fund_flow_request(query)
    return fetch_index_fund_flow(_ReplayClient(response), request)


@pytest.mark.parametrize(
    "name,expected_total,first_code",
    [
        ("individual_rank", 5304, "301661"),
        ("main_rank", 5304, "200488"),
        ("sector_rank", 496, "BK0420"),
        ("sector_summary", 36, "601727"),
    ],
)
def test_clist_flow_samples_keep_source_values_and_field_order(
    name: str, expected_total: int, first_code: str
) -> None:
    page = _parse_case(name)
    assert page.total == expected_total
    assert len(page.items) == 2
    first = page.items[0].as_dict()
    assert first["sequence"] == 1
    assert first["code"] == first_code
    if name == "individual_rank":
        assert first["price"] == 466.8
        assert first["change_pct"] == 378.62
        assert first["main_net_inflow"] == 922855722.0
        assert first["main_net_pct"] == 28.05
        assert first["xlarge_net_inflow"] + first["large_net_inflow"] == first["main_net_inflow"]
    elif name == "main_rank":
        assert first["today_rank"] == 1
        assert first["today_main_net_pct"] == 64.01
        assert first["five_day_rank"] == 174
        assert first["ten_day_rank"] == 5539
    elif name == "sector_rank":
        assert first["main_net_inflow"] == first["xlarge_net_inflow"] + first["large_net_inflow"]
        assert first["leader_name"] == "中国东航"
        assert first["leader_code"] == "600115"
    else:
        assert first["name"] == "上海电气"
        assert first["main_net_pct"] == 28.67


def test_market_history_preserves_date_dual_index_and_raw_values() -> None:
    page = _parse_case("market_history")
    first = page.items[0].as_dict()
    assert page.fields == _INDEX_FUND_FLOW_FIELDS
    assert page.total == 10
    assert first == {
        "date": "2026-11-24",
        "sh_close": 3548.37,
        "sh_change_pct": 0.27,
        "sz_close": 10423.6,
        "sz_change_pct": -0.29,
        "main_net_inflow": -3788763136.0,
        "main_net_pct": -0.23,
        "xlarge_net_inflow": 9130987520.0,
        "xlarge_net_pct": 0.55,
        "large_net_inflow": -12919750656.0,
        "large_net_pct": -0.78,
        "medium_net_inflow": -12821102592.0,
        "medium_net_pct": -0.77,
        "small_net_inflow": 16609857536.0,
        "small_net_pct": 1.0,
    }
    assert first["large_net_inflow"] + first["xlarge_net_inflow"] == first["main_net_inflow"]


def test_formal_request_builders_match_captured_business_parameters() -> None:
    cases = _cases()
    builders = {
        "individual_rank": (
            stock_fund_flow_individual_rank_request,
            StockFundFlowRankQuery,
        ),
        "main_rank": (stock_fund_flow_main_request, StockMainFundFlowQuery),
        "sector_rank": (
            board_fund_flow_rank_request,
            BoardFundFlowRankQuery,
        ),
        "sector_summary": (
            board_fund_flow_component_request,
            BoardFundFlowComponentQuery,
        ),
    }
    for name, (builder, query_type) in builders.items():
        sample = cases[name]
        request = builder(query_type(**sample["query"]))
        expected = dict(sample["request"]["params"])
        if name == "sector_rank":
            # 2026-12-10 起板块排行按官网脚本使用 fid 排序；历史样本记录的是 fid0。
            expected["fid"] = expected.pop("fid0")
        assert request.params() == expected
    sample = cases["market_history"]
    request = index_fund_flow_request(IndexFundFlowQuery(**sample["query"]))
    captured = sample["request"]["params"]
    assert {**request.params(), "_": captured["_"]} == captured


def test_auto_paging_checks_total_and_duplicate_identity() -> None:
    case = _cases()["sector_summary"]
    payload = json.loads(case["response_text"])
    first_row, second_row = list(payload["data"]["diff"].values())
    page_one = json.dumps({**payload, "data": {"total": 3, "diff": [first_row, second_row]}})
    duplicate_page = json.dumps({**payload, "data": {"total": 3, "diff": [first_row]}})
    query = BoardFundFlowComponentQuery(symbol="BK1034", page=None, size=2)
    request = board_fund_flow_component_request(query)

    def mapper(row, sequence):
        return _flow_record(row, request, sequence)

    client = _ReplayClient({1: page_one, 2: duplicate_page})
    with pytest.raises(IncompleteReportError, match="代码重复"):
        fetch_flow_rank(client, request, mapper, _FLOW_FIELDS)
    assert [call["pn"] for call in client.calls] == ["1", "2"]


def test_public_default_collects_all_pages_and_explicit_page_keeps_global_offset(
    monkeypatch,
) -> None:
    payload = json.loads(_cases()["sector_summary"]["response_text"])
    rows = list(payload["data"]["diff"].values())
    last_row = {**rows[0], "f12": "000001", "f14": "边界记录"}
    responses = {
        1: json.dumps({**payload, "data": {"total": 3, "diff": rows}}),
        2: json.dumps({**payload, "data": {"total": 3, "diff": [last_row]}}),
    }
    client = _ReplayClient(responses)
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    page = em.board_fund_flow_component_em(BoardFundFlowComponentQuery(size=2))
    assert page.total == len(page.items) == 3
    assert [item.as_dict()["sequence"] for item in page.items] == [1, 2, 3]
    expected = sorted(
        [rows[0], rows[1], last_row],
        key=lambda row: row.get("f62") or 0,
        reverse=True,
    )
    assert [item.as_dict()["code"] for item in page.items] == [row["f12"] for row in expected]
    client.calls.clear()
    single = em.board_fund_flow_component_em(BoardFundFlowComponentQuery(page=2, size=2))
    assert single.total == 3 and len(single.items) == 1
    assert single.items[0].as_dict()["sequence"] == 3
    assert [call["pn"] for call in client.calls] == ["2"]


def test_sector_default_ranks_complete_rows_by_net_amount(monkeypatch) -> None:
    payload = json.loads(_cases()["sector_rank"]["response_text"])
    rows = list(reversed(payload["data"]["diff"]))
    client = _ReplayClient(json.dumps({**payload, "data": {"total": 2, "diff": rows}}))
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    page = em.board_fund_flow_rank_em(BoardFundFlowRankQuery(size=2))
    assert [item.as_dict()["code"] for item in page.items] == ["BK0420", "BK0421"]
    assert [item.as_dict()["sequence"] for item in page.items] == [1, 2]
    single = em.board_fund_flow_rank_em(BoardFundFlowRankQuery(page=1, size=2))
    assert [item.as_dict()["code"] for item in single.items] == ["BK0421", "BK0420"]


def test_component_symbol_name_resolves_to_board_code(monkeypatch) -> None:
    payload = _cases()["sector_summary"]["response_text"]
    client = _ReplayClient(payload)
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    from em.application import resolve

    seen: list[str] = []

    def fake_resolve(name, settings=None):
        seen.append(name)
        return resolve.BoardRef(code="BK1034", name="其他电源设备Ⅱ")

    monkeypatch.setattr(resolve, "resolve_board", fake_resolve)
    page = em.board_fund_flow_component_em(
        BoardFundFlowComponentQuery(symbol="其他电源设备Ⅱ", page=1, size=2)
    )
    assert seen == ["其他电源设备Ⅱ"]
    assert page.total == 36
    assert client.calls[0]["fs"] == "b:BK1034"


def test_oversized_rank_page_is_rejected_before_request() -> None:
    with pytest.raises(ValueError, match="上限 100"):
        stock_fund_flow_individual_rank_request(StockFundFlowRankQuery(size=101))


@pytest.mark.parametrize(
    "query,expected_error",
    [
        (BoardFundFlowComponentQuery(symbol="银行", indicator="昨天"), "indicator"),
        (BoardFundFlowComponentQuery(symbol="银行", page=0), "page"),
        (BoardFundFlowComponentQuery(symbol="银行", size=101), "上限 100"),
        (BoardFundFlowComponentQuery(symbol=" "), "symbol"),
    ],
)
def test_invalid_sector_summary_query_fails_before_resolution_or_client_creation(
    monkeypatch, query: BoardFundFlowComponentQuery, expected_error: str
) -> None:
    def unexpected(*args, **kwargs):
        pytest.fail("无效查询不应触发名称解析或创建 HTTP client")

    from em.application import resolve

    monkeypatch.setattr(resolve, "resolve_board", unexpected)
    monkeypatch.setattr(fund_flows, "_client", unexpected)

    with pytest.raises(ValueError, match=expected_error):
        em.board_fund_flow_component_em(query)
