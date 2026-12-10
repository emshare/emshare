"""对留存的在线验收响应做全页离线重放。"""

from __future__ import annotations

import gzip
import hashlib
import json
from dataclasses import replace
from datetime import datetime
from itertools import pairwise
from pathlib import Path

import pandas as pd
import pytest

import em
from em.application import dataframe, market_data, registry
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    ActionInConcertRequest,
    parse_action_in_concert_json,
    parse_action_in_concert_page,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketRequest,
    parse_fund_market_page,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.settings import Settings
from em.domain.models import DataRecordPage
from em.domain.queries import (
    FundHoldingsQuery,
    InstitutionResearchQuery,
    ShareholderBehaviorQuery,
)

_ROOT = Path(__file__).resolve().parents[1]
_EVIDENCE_DIR = _ROOT / "fixtures/eastmoney/research_holdings_behavior_full_validation"
_EXPECTED_CASES = {
    "research_detail",
    "research_statistics",
    "fund_market",
    "fund_detail",
    "shareholder_free_analysis",
    "shareholder_free_change_all",
    "shareholder_free_change_social",
    "shareholder_free_statistics_all",
    "shareholder_free_statistics_social",
    "shareholder_free_teamwork",
    "shareholder_meeting",
    "shareholder_executive_change",
    "shareholder_action_in_concert",
    "shareholder_management_detail",
    "shareholder_management_person",
}
_FIXTURES = sorted(_EVIDENCE_DIR.glob("*.json.gz"))


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _builder_and_query(evidence: dict):
    query_types = {
        "InstitutionResearchQuery": InstitutionResearchQuery,
        "FundHoldingsQuery": FundHoldingsQuery,
        "ShareholderBehaviorQuery": ShareholderBehaviorQuery,
    }
    builders = {
        "institution_research_em": registry.institution_research_request,
        "fund_holdings_em": registry.fund_holdings_request,
        "shareholder_behavior_em": registry.shareholder_behavior_request,
    }
    query = query_types[evidence["query_type"]](**evidence["query"])
    builder = builders[evidence["interface"]]
    return query, builder(query)


class _ReplayClient:
    def __init__(self, pages: list[dict]):
        self.pages = {
            (record["request"]["url"], _digest(record["request"]["params"])): record
            for record in pages
        }

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        record = self.pages[(url, _digest(params))]
        body = record["response_text"]
        assert validator is None or validator(body)
        return body

    def available_proxies(self, host: str) -> int:
        return 0


def test_full_validation_matrix_has_all_cases() -> None:
    found = {path.name.removesuffix(".json.gz") for path in _FIXTURES}
    assert found == _EXPECTED_CASES, (
        f"full validation matrix mismatch: missing={_EXPECTED_CASES - found}"
    )


@pytest.mark.parametrize("fixture", _FIXTURES, ids=lambda path: path.name.removesuffix(".json.gz"))
def test_full_live_pages_replay_through_public_entry(fixture: Path, monkeypatch) -> None:
    with gzip.open(fixture, "rt", encoding="utf-8") as stream:
        evidence = json.load(stream)
    query, request = _builder_and_query(evidence)
    pages = evidence["full_pages"]
    assert len(pages) == evidence["pages"]
    assert [page["page"] for page in pages] == list(range(1, evidence["pages"] + 1))
    assert evidence["rows_checked"] == evidence["total"]
    assert evidence["unique_identities"] == evidence["total"]

    for record in [*pages, evidence["repeated_first_page"]]:
        assert (
            datetime.fromisoformat(record["captured_at"].replace("Z", "+00:00")).tzinfo is not None
        )
        page_request = replace(request, page=record["page"])
        assert record["request"] == {"url": page_request.url(), "params": page_request.params()}
        assert (
            hashlib.sha256(record["response_text"].encode()).hexdigest()
            == record["response_text_sha256"]
        )
        parsed_response = parse_jsonp(record["response_text"]) or parse_action_in_concert_json(
            record["response_text"]
        )
        assert parsed_response == record["response"]
        assert _digest(parsed_response) == record["response_sha256"]
        if isinstance(request, FundMarketRequest):
            parsed_page = parse_fund_market_page(parsed_response, page_request)
        elif isinstance(page_request, ActionInConcertRequest):
            parsed_page = parse_action_in_concert_page(parsed_response, page_request)
        else:
            parsed_page = to_report_chunk(
                parsed_response, page_request.mapper, page_request.identity_columns
            )
        assert list(parsed_page.identities) == record["identities"]

    # The official paginator and public entry must reproduce the complete live result.
    client = _ReplayClient(pages)
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    settings = Settings(proxy_api="", proxy_enabled=False, proxy_mode="never")
    result = getattr(em, evidence["interface"])(query, settings)
    assert result.total == evidence["total"]
    assert len(result.items) == evidence["total"]
    assert _digest([item.as_dict() for item in result.items]) == evidence["mapped_result_sha256"]

    identities = [identity for record in pages for identity in record["identities"]]
    assert len(identities) == len(set(identities)) == evidence["total"]
    repeat = evidence["repeated_first_page"]
    assert repeat["identities"] == pages[0]["identities"]

    if evidence["interface"] == "fund_holdings_em":
        frame = dataframe.to_fund_holdings_dataframe(
            DataRecordPage(result.fields, result.total, result.items[:2]), query.dataset
        )
    elif evidence["interface"] == "institution_research_em":
        frame = dataframe.to_institution_research_dataframe(
            DataRecordPage(result.fields, result.total, result.items[:2]), query.dataset
        )
    else:
        frame = dataframe.to_shareholder_behavior_dataframe(
            DataRecordPage(result.fields, result.total, result.items[:2]), query.dataset
        )
    assert len(frame.columns) == len(result.fields)
    for actual, expected in zip(frame.iloc[0].tolist(), result.items[0].values, strict=True):
        if expected is None:
            assert pd.isna(actual)
        else:
            assert actual == expected


def test_full_free_change_identity_distinguishes_missing_codes_and_same_names() -> None:
    fixture = _EVIDENCE_DIR / "shareholder_free_change_all.json.gz"
    with gzip.open(fixture, "rt", encoding="utf-8") as stream:
        evidence = json.load(stream)
    rows = [row for page in evidence["full_pages"] for row in page["response"]["result"]["data"]]

    assert any(row["HOLDER_CODE"] is None for row in rows)
    name_date_counts: dict[tuple[str, str], int] = {}
    for row in rows:
        key = (row["HOLDER_NAME"], row["END_DATE"])
        name_date_counts[key] = name_date_counts.get(key, 0) + 1
    assert any(count > 1 for count in name_date_counts.values())
    identities = [
        tuple(row[column] for column in ("HOLDER_CODE", "HOLDER_NAME", "END_DATE", "SEAB_JOIN"))
        for row in rows
    ]
    assert len(identities) == len(set(identities)) == evidence["total"]
    assert all(identity[1] and identity[2] and identity[3] for identity in identities)


def test_full_free_change_pages_follow_declared_sort_order() -> None:
    fixture = _EVIDENCE_DIR / "shareholder_free_change_all.json.gz"
    with gzip.open(fixture, "rt", encoding="utf-8") as stream:
        evidence = json.load(stream)
    rows = [row for page in evidence["full_pages"] for row in page["response"]["result"]["data"]]
    request = registry.shareholder_behavior_request(ShareholderBehaviorQuery(**evidence["query"]))

    def compare(left: dict, right: dict) -> int:
        for column, direction in zip(request.sort_columns, request.sort_types, strict=True):
            first, second = left[column], right[column]
            if first is None or second is None:
                comparison = (first is not None) - (second is not None)
            elif column == "HOLDER_NUM":
                comparison = (first > second) - (first < second)
            else:
                first, second = str(first), str(second)
                comparison = (first > second) - (first < second)
            if comparison:
                return comparison * direction
        return 0

    assert "HOLDER_NEW" in rows[0]
    assert all(compare(left, right) <= 0 for left, right in pairwise(rows))


def _assert_live_rows_follow_sort(request, rows: list[dict]) -> None:
    numeric_columns = {"HOLDER_NUM", "STATISTICS_TIMES", "RN"}

    def compare(left: dict, right: dict) -> int:
        for column, direction in zip(request.sort_columns, request.sort_types, strict=True):
            first, second = left[column], right[column]
            if first is None or second is None:
                result = (first is not None) - (second is not None)
            else:
                if column in numeric_columns:
                    first, second = float(first), float(second)
                else:
                    first, second = str(first), str(second)
                result = (first > second) - (first < second)
            if result:
                return result * direction
        return 0

    assert all(compare(left, right) <= 0 for left, right in pairwise(rows))


def test_full_free_statistics_all_identity_separates_holder_types() -> None:
    fixture = _EVIDENCE_DIR / "shareholder_free_statistics_all.json.gz"
    with gzip.open(fixture, "rt", encoding="utf-8") as stream:
        evidence = json.load(stream)
    rows = [row for page in evidence["full_pages"] for row in page["response"]["result"]["data"]]
    base_groups: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (row["COOPERATION_HOLDER_MARK"], row["END_DATE"], row["HOLDNUM_CHANGE_TYPE"])
        base_groups.setdefault(key, []).append(row)
    collisions = [group for group in base_groups.values() if len(group) > 1]
    assert collisions
    assert all(len({row["HOLDER_TYPE"] for row in group}) > 1 for group in collisions)

    request = registry.shareholder_behavior_request(ShareholderBehaviorQuery(**evidence["query"]))
    identities = [tuple(row[column] for column in request.identity_columns) for row in rows]
    assert len(identities) == len(set(identities)) == evidence["total"]
    _assert_live_rows_follow_sort(request, rows)


def test_full_shareholder_meeting_identity_uses_upstream_row_number() -> None:
    fixture = _EVIDENCE_DIR / "shareholder_meeting.json.gz"
    with gzip.open(fixture, "rt", encoding="utf-8") as stream:
        evidence = json.load(stream)
    rows = [row for page in evidence["full_pages"] for row in page["response"]["result"]["data"]]
    serial_counts: dict[str, list[dict]] = {}
    for row in rows:
        serial_counts.setdefault(row["SERIAL_NUM"], []).append(row)
    collisions = [group for group in serial_counts.values() if len(group) > 1]
    assert collisions
    assert all(len({row["RN"] for row in group}) == len(group) for group in collisions)

    request = registry.shareholder_behavior_request(ShareholderBehaviorQuery(**evidence["query"]))
    identities = [tuple(row[column] for column in request.identity_columns) for row in rows]
    assert len(identities) == len(set(identities)) == evidence["total"]
    _assert_live_rows_follow_sort(request, rows)


def test_management_detail_limit_crossing_500_fetches_the_next_live_page(monkeypatch) -> None:
    fixture = _EVIDENCE_DIR / "shareholder_management_detail.json.gz"
    with gzip.open(fixture, "rt", encoding="utf-8") as stream:
        evidence = json.load(stream)
    query = ShareholderBehaviorQuery(**{**evidence["query"], "limit": 800})
    request = registry.shareholder_behavior_request(query)
    assert request.page_size == 500

    client = _ReplayClient(evidence["full_pages"])
    monkeypatch.setattr(market_data, "_build_client", lambda _settings: client)
    result = em.shareholder_behavior_em(
        query, Settings(proxy_api="", proxy_enabled=False, proxy_mode="never")
    )

    first = to_report_chunk(
        evidence["full_pages"][0]["response"], request.mapper, request.identity_columns
    )
    second = to_report_chunk(
        evidence["full_pages"][1]["response"],
        request.with_page(2).mapper,
        request.identity_columns,
    )
    assert result.total == evidence["total"]
    assert len(result.items) == 800
    assert result.items == (first.items + second.items)[:800]
