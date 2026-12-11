"""资金流排行全量分页与页长边界的真实响应回放。"""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import pytest

from em.application.fund_flows import fetch_flow_rank
from em.channels.eastmoney.fund_flow_rankings import (
    _FLOW_FIELDS,
    _MAIN_FIELDS,
    _flow_record,
    _main_record,
    board_fund_flow_component_request,
    board_fund_flow_rank_request,
    stock_fund_flow_individual_rank_request,
    stock_fund_flow_main_request,
)
from em.domain.queries import (
    BoardFundFlowComponentQuery,
    BoardFundFlowRankQuery,
    StockFundFlowRankQuery,
    StockMainFundFlowQuery,
)

_FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "fixtures/eastmoney/fund_flow_rankings_full_validation_2026-12-11.json.gz"
)
with gzip.open(_FIXTURE, "rt", encoding="utf-8") as _stream:
    _DATA = json.load(_stream)
_CASES = _DATA["cases"]

_BUILDERS = {
    "stock_fund_flow_individual_rank_em": stock_fund_flow_individual_rank_request,
    "stock_fund_flow_main_em": stock_fund_flow_main_request,
    "board_fund_flow_component_em": board_fund_flow_component_request,
}
_QUERY_TYPES = {
    "stock_fund_flow_individual_rank_em": StockFundFlowRankQuery,
    "stock_fund_flow_main_em": StockMainFundFlowQuery,
    "board_fund_flow_component_em": BoardFundFlowComponentQuery,
}
_EXPECTED = {
    ("stock_fund_flow_individual_rank_em", "", "今日", 100): (5303, 54),
    ("stock_fund_flow_main_em", "全部股票", "", 100): (5303, 54),
    ("board_fund_flow_component_em", "BK1034", "今日", 10): (36, 4),
    ("board_fund_flow_component_em", "BK1034", "5日", 100): (36, 1),
    ("board_fund_flow_component_em", "BK1034", "10日", 100): (36, 1),
}


class _Replay:
    def __init__(self, responses: dict[int, str]) -> None:
        self.responses = responses
        self.pages: list[int] = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        page = int(params.get("pn", 1))
        self.pages.append(page)
        body = self.responses[page]
        if validator is not None and not validator(body):
            raise AssertionError("replay response failed protocol validation")
        return body

    def available_proxies(self, _url: str) -> int:
        return 0


def _key(case: dict) -> tuple[str, str, str, int]:
    query = case["query"]
    return (
        case["endpoint"],
        query.get("symbol", ""),
        query.get("indicator", ""),
        query["size"],
    )


def _query_and_request(case: dict):
    query = _QUERY_TYPES[case["endpoint"]](**case["query"])
    return query, _BUILDERS[case["endpoint"]](query)


def _replay(case: dict):
    query, request = _query_and_request(case)
    responses = {
        int(call["request"]["params"]["pn"]): call["response_text"] for call in case["calls"]
    }
    replay = _Replay(responses)
    if case["endpoint"] == "stock_fund_flow_main_em":
        page = fetch_flow_rank(
            replay,
            request,
            _main_record,
            _MAIN_FIELDS,
            rank_field="today_main_net_pct",
        )
    else:
        page = fetch_flow_rank(
            replay,
            request,
            lambda row, sequence: _flow_record(row, request, sequence),
            _FLOW_FIELDS,
            rank_field="main_net_inflow",
        )
    return query, request, replay, page


def test_full_validation_cases_match_expected_pages() -> None:
    assert len(_CASES) == len(_EXPECTED)
    assert {_key(case) for case in _CASES} == set(_EXPECTED)
    for case in _CASES:
        key = _key(case)
        total, pages = _EXPECTED[key]
        assert case["success"] is True
        assert case["total"] == total
        assert case["count"] == total
        assert len(case["calls"]) == pages
        _, request = _query_and_request(case)
        for index, call in enumerate(case["calls"], start=1):
            assert call["success"] is True
            assert (
                hashlib.sha256(call["response_text"].encode()).hexdigest()
                == call["response_sha256"]
            )
            params = call["request"]["params"]
            assert params["pn"] == str(index)
            assert params["pz"] == str(key[3])
            assert params["fid"] == "f12" and params["po"] == "0"
            if index == 1:
                assert params == request.params()
            rows = json.loads(call["response_text"])["data"]["diff"]
            expected_rows = key[3] if index < pages else total - (pages - 1) * key[3]
            assert len(rows) == expected_rows


@pytest.mark.parametrize(
    "case", _CASES, ids=[f"{case['endpoint']}-{case['query']}" for case in _CASES]
)
def test_full_pagination_replays_every_page(case: dict) -> None:
    _, _, replay, page = _replay(case)
    total, pages = _EXPECTED[_key(case)]
    assert sorted(replay.pages) == list(range(1, pages + 1))
    assert page.total == total == len(page.items)
    fields = _MAIN_FIELDS if case["endpoint"] == "stock_fund_flow_main_em" else _FLOW_FIELDS
    assert page.fields == fields
    rows = [item.as_dict() for item in page.items]
    codes = [row["code"] for row in rows]
    assert len(set(codes)) == total
    assert [row["sequence"] for row in rows] == list(range(1, total + 1))
    rank_field = (
        "today_main_net_pct" if case["endpoint"] == "stock_fund_flow_main_em" else "main_net_inflow"
    )
    amounts = [row[rank_field] for row in rows]
    expected_order = sorted(
        amounts, key=lambda value: (value is not None, value or 0), reverse=True
    )
    assert amounts == expected_order
    if case["endpoint"] != "stock_fund_flow_main_em":
        for row in rows:
            if row["xlarge_net_inflow"] is None or row["large_net_inflow"] is None:
                continue
            assert row["main_net_inflow"] == pytest.approx(
                row["xlarge_net_inflow"] + row["large_net_inflow"]
            )


def test_component_historical_periods_keep_net_amounts() -> None:
    cases = [
        case
        for case in _CASES
        if case["endpoint"] == "board_fund_flow_component_em"
        and case["query"]["indicator"] in {"5日", "10日"}
    ]
    assert len(cases) == 2
    for case in cases:
        _, _, _, page = _replay(case)
        rows = [item.as_dict() for item in page.items]
        assert rows
        assert all(row["main_net_inflow"] is not None for row in rows)
        for row in rows:
            assert row["main_net_inflow"] == pytest.approx(
                row["xlarge_net_inflow"] + row["large_net_inflow"]
            )


@pytest.mark.parametrize(
    "query,builder",
    [
        (StockFundFlowRankQuery(size=101), stock_fund_flow_individual_rank_request),
        (StockMainFundFlowQuery(size=101), stock_fund_flow_main_request),
        (BoardFundFlowRankQuery(size=101), board_fund_flow_rank_request),
        (
            BoardFundFlowComponentQuery(symbol="BK1034", size=101),
            board_fund_flow_component_request,
        ),
    ],
)
def test_rank_page_size_above_100_is_rejected(query, builder) -> None:
    with pytest.raises(ValueError, match="上限 100"):
        builder(query)
