"""有界取数、稳定分红排序与四类代码的真实响应回放。"""

from __future__ import annotations

import gzip
import hashlib
import json
from dataclasses import replace
from datetime import datetime
from itertools import pairwise
from pathlib import Path

import pytest

import em
from em.application import market_data, registry
from em.domain.queries import (
    BlockTradeDetailQuery,
    StockDividendQuery,
    StockRepurchaseQuery,
    StockValuationQuery,
)

_DATA = json.loads(
    gzip.decompress(
        (
            Path(__file__).resolve().parents[1]
            / "fixtures/eastmoney/corporate_actions_fixes.json.gz"
        ).read_bytes()
    )
)
_CALLS = {call["name"]: call for call in _DATA["calls"]}


class Replay:
    def __init__(self, name):
        self.name = name
        self.pages = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        page = int(params["pageNumber"])
        call = _CALLS[self.name + ("_page" + str(page) if page > 1 else "")]
        assert {"url": url, "params": params} == call["request"]
        self.pages.append(page)
        text = json.dumps(call["response"], ensure_ascii=False)
        if validator:
            assert validator(text)
        return text

    def available_proxies(self, host):
        return 0


def test_fix_evidence_keeps_actual_requests_times_and_full_response_hashes():
    assert _DATA["_provenance"]["transport"] == "emshare HttpClient"
    for call in _DATA["calls"]:
        assert datetime.fromisoformat(call["captured_at"]).tzinfo is not None
        raw = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode()
        assert hashlib.sha256(raw).hexdigest() == call["response_sha256"]


@pytest.mark.parametrize(
    "name,function,query,total,pages",
    [
        (
            "valuation_formal",
            "stock_valuation_em",
            StockValuationQuery(code="300766", start_date="20261130", end_date="20261204"),
            5,
            1,
        ),
        (
            "repurchase_combined_formal",
            "stock_repurchase_em",
            StockRepurchaseQuery(
                code="605060", progress="004", start_date="20261205", end_date="20261205"
            ),
            1,
            1,
        ),
        (
            "repurchase_code_formal",
            "stock_repurchase_em",
            StockRepurchaseQuery(code="605060"),
            2,
            1,
        ),
        (
            "repurchase_date_formal",
            "stock_repurchase_em",
            StockRepurchaseQuery(start_date="20261205", end_date="20261205"),
            36,
            1,
        ),
        (
            "dividend_sorted_full",
            "stock_dividend_em",
            StockDividendQuery(report_date="20251231"),
            3650,
            8,
        ),
    ],
)
def test_formal_bounded_queries_and_sorted_dividend_replay_all_pages(
    monkeypatch, name, function, query, total, pages
):
    for public_name in (function, "df_" + function):
        client = Replay(name)
        monkeypatch.setattr(market_data, "_build_client", lambda _, client=client: client)
        result = getattr(em, public_name)(query)
        assert sorted(client.pages) == list(range(1, pages + 1))
        if public_name.startswith("df_"):
            assert len(result) == total and result.columns.is_unique
            continue
        assert result.total == len(result.items) == total
        values = [row.as_dict() for row in result.items]
        if name == "valuation_formal":
            assert [row["date"] for row in values] == [
                "2026-12-04",
                "2026-12-03",
                "2026-12-02",
                "2026-12-01",
                "2026-11-30",
            ]
            assert values[0]["close"] == 19.37
        elif name == "repurchase_combined_formal":
            assert values[0]["code"] == "605060" and values[0]["progress"] == "实施中"
            assert values[0]["latest_notice_date"] == "2026-12-05"
            assert values[0]["planned_amount_min"] == 25_000_000
            assert values[0]["planned_amount_max"] == 50_000_000
            assert values[0]["repurchased_amount"] == 5_014_100
        elif name == "repurchase_code_formal":
            assert {row["code"] for row in values} == {"605060"}
        elif name == "repurchase_date_formal":
            assert {row["latest_notice_date"] for row in values} == {"2026-12-05"}
        else:
            assert len({row["code"] for row in values}) == total
            # Independently validate tied announcement dates are ordered by code, including page boundaries.
            for left, right in pairwise(values):
                assert (left["plan_notice_date"] or "") >= (right["plan_notice_date"] or "")
                if left["plan_notice_date"] == right["plan_notice_date"]:
                    assert left["code"] < right["code"]


@pytest.mark.parametrize(
    "kind,code,total,currency,unit_factor",
    [
        ("ashare", "600000", 258, "CNY", 1),
        ("bshare", "900905", 18, "USD", 1),
        ("fund", "159352", 58, "CNY", 1),
        ("bond", "123088", 26, "CNY", 10),
    ],
)
def test_block_trade_code_filter_all_security_types(kind, code, total, currency, unit_factor):
    request = replace(
        registry.block_trade_detail_request(BlockTradeDetailQuery(code=code, security_type=kind)),
        page_size=2,
    )
    sample = _CALLS["block_code_" + kind]
    assert {"url": request.url(), "params": request.params()} == sample["request"]
    rows = sample["response"]["result"]["data"]
    assert sample["response"]["result"]["count"] == total
    assert {row["SECURITY_CODE"] for row in rows} == {code}
    for raw in rows:
        row = request.mapper(raw)
        assert row.code == code
        # Amounts can carry upstream rounding (B shares) so verify magnitude rather than rewrite them.
        assert row.amount == pytest.approx(row.price * row.volume * unit_factor, rel=0.01)


def test_repurchase_chinese_progress_and_empty_filters_keep_previous_defaults():
    assert (
        registry.stock_repurchase_request(StockRepurchaseQuery(progress="实施中")).params()
        == registry.stock_repurchase_request(StockRepurchaseQuery(progress="004")).params()
    )
    assert (
        registry.stock_valuation_request(StockValuationQuery(start_date="", end_date="")).filter
        == '(SECURITY_CODE="300766")'
    )
    assert registry.stock_repurchase_request(StockRepurchaseQuery()).filter == ""
    with pytest.raises(ValueError, match="progress"):
        registry.stock_repurchase_request(StockRepurchaseQuery(progress="进行中"))
    with pytest.raises(ValueError, match="start_date"):
        registry.stock_valuation_request(
            StockValuationQuery(start_date="20261205", end_date="20261204")
        )


def test_public_live_acceptance_evidence_replays_current_requests_and_record_identities():
    from em.channels.eastmoney.datacenter import to_report_chunk
    from em.domain.queries import StockRestrictedReleaseQuery

    path = (
        Path(__file__).resolve().parents[1]
        / "fixtures/eastmoney/corporate_actions_public_acceptance.json.gz"
    )
    evidence = json.loads(gzip.decompress(path.read_bytes()))
    query_types = {
        "RPTA_WEB_GETHGLIST_NEW": (StockRepurchaseQuery, registry.stock_repurchase_request),
        "RPT_VALUEANALYSIS_DET": (StockValuationQuery, registry.stock_valuation_request),
        "RPT_SHAREBONUS_DET": (StockDividendQuery, registry.stock_dividend_request),
        "RPT_LIFT_STAGE": (StockRestrictedReleaseQuery, registry.stock_restricted_release_request),
        "RPT_LIFT_GD": (StockRestrictedReleaseQuery, registry.stock_restricted_release_request),
    }
    # Each capture call remains complete, with no rewritten fields or reconstructed payloads.
    for call in evidence["calls"]:
        assert datetime.fromisoformat(call["captured_at"]).tzinfo is not None
        payload = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode()
        assert hashlib.sha256(payload).hexdigest() == call["response_sha256"]
    pending = list(evidence["calls"])
    for check in evidence["checks"]:
        report = {
            "stock_repurchase_em": "RPTA_WEB_GETHGLIST_NEW",
            "stock_valuation_em": "RPT_VALUEANALYSIS_DET",
            "stock_dividend_em": "RPT_SHAREBONUS_DET",
            "stock_restricted_release_em": "RPT_LIFT_GD"
            if check["query"].get("dataset") == "stockholders"
            else "RPT_LIFT_STAGE",
        }[check["public"].removeprefix("df_")]
        query_type, builder = query_types[report]
        request = builder(query_type(**check["query"]))
        matching = [
            call
            for call in pending
            if call["request"]["params"]["reportName"] == report
            and call["request"]["params"].get("filter") == request.params().get("filter")
        ]
        assert matching
        first = next(call for call in matching if call["request"]["params"]["pageNumber"] == "1")
        page_count = first["response"]["result"]["pages"]
        chunks = []
        for page_number in range(1, page_count + 1):
            call = next(
                call
                for call in matching
                if call["request"]["params"]["pageNumber"] == str(page_number)
            )
            pending.remove(call)
            params = call["request"]["params"]
            assert replace(request, page=int(params["pageNumber"])).params() == params
            chunks.append(
                to_report_chunk(call["response"], request.mapper, request.identity_columns)
            )
        identities = [identity for chunk in chunks for identity in chunk.identities]
        assert len(set(identities)) == len(identities)
        expected = check.get("total", check.get("shape", [0])[0])
        assert sum(len(chunk.items) for chunk in chunks) == expected
        assert all(chunk.total == expected for chunk in chunks)
    assert not pending


@pytest.mark.parametrize(
    "builder,query_type,date_field",
    [
        (registry.stock_valuation_request, StockValuationQuery, "TRADE_DATE"),
        (registry.stock_repurchase_request, StockRepurchaseQuery, "UPD"),
    ],
)
def test_new_bounded_query_end_only_start_only_and_empty_defaults(
    monkeypatch, builder, query_type, date_field
):
    from datetime import timezone
    from unittest.mock import patch

    request = builder(query_type(end_date="20261204"))
    assert f"({date_field}>='2026-12-04')({date_field}<='2026-12-04')" in request.filter
    with patch("em.channels.eastmoney.datacenter.datetime", wraps=datetime) as clock:
        clock.now.return_value = datetime(2026, 12, 6, tzinfo=timezone.utc)
        request = builder(query_type(start_date="20261204"))
    assert f"({date_field}>='2026-12-04')({date_field}<='2026-12-06')" in request.filter


@pytest.mark.parametrize(
    "name,query,columns",
    [
        ("df_stock_valuation_em", StockValuationQuery(code="000000", end_date="20261204"), 13),
        ("df_stock_repurchase_em", StockRepurchaseQuery(code="000000", end_date="20261204"), 17),
    ],
)
def test_no_matching_bounded_records_keep_empty_chinese_columns(monkeypatch, name, query, columns):
    class EmptyClient:
        def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
            assert "2026-12-04" in params["filter"]
            return '{"code":9201,"success":false,"result":null}'

    monkeypatch.setattr(market_data, "_build_client", lambda _: EmptyClient())
    frame = getattr(em, name)(query)
    assert frame.empty and frame.shape[1] == columns and frame.columns.is_unique
