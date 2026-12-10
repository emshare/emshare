"""离线重放留存的分页边界响应，不发起网络请求。"""

from __future__ import annotations

import gzip
import hashlib
import json
from dataclasses import replace
from datetime import datetime
from itertools import pairwise
from pathlib import Path

import pytest

from em.application import registry
from em.application.reports import fetch_data_records
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    parse_action_in_concert_json,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.domain.queries import InstitutionResearchQuery, ShareholderBehaviorQuery

_FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "fixtures/eastmoney/research_holdings_behavior_pagination_validation.json.gz"
)
with gzip.open(_FIXTURE, "rt", encoding="utf-8") as _stream:
    _EVIDENCE = json.load(_stream)


@pytest.mark.parametrize("name", list(_EVIDENCE["cases"]))
def test_live_adjacent_pages_and_repeated_first_page(name: str) -> None:
    case = _EVIDENCE["cases"][name]
    research = case["query_type"] == "InstitutionResearchQuery"
    query_type = InstitutionResearchQuery if research else ShareholderBehaviorQuery
    builder = (
        registry.institution_research_request if research else registry.shareholder_behavior_request
    )
    request = replace(builder(query_type(**case["query"])), page_size=case["page_size"])
    records = [*case["pages"], case["repeated_first_page"]]
    assert len(case["pages"]) == 2
    for index, record in enumerate(records):
        page = index + 1 if index < len(case["pages"]) else 1
        expected = request.with_page(page)
        assert record["request"] == {"url": expected.url(), "params": expected.params()}
        assert (
            datetime.fromisoformat(record["captured_at"].replace("Z", "+00:00")).tzinfo is not None
        )
        body = record["response_text"]
        assert hashlib.sha256(body.encode("utf-8")).hexdigest() == record["response_text_sha256"]
        parsed = parse_jsonp(body) or parse_action_in_concert_json(body)
        assert parsed == record["response"]
        assert (
            hashlib.sha256(
                json.dumps(parsed, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            == record["response_sha256"]
        )

    class ReplayClient:
        def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
            matches = [
                record
                for record in case["pages"]
                if record["request"] == {"url": url, "params": params}
            ]
            assert len(matches) == 1
            body = matches[0]["response_text"]
            assert validator is None or validator(body)
            return body

        def available_proxies(self, host):
            return 0

    client = ReplayClient()
    source = registry.EastMoneySource(client)
    chunks = [source.fetch_report_page(request.with_page(page)) for page in (1, 2)]
    for chunk in chunks:
        assert chunk.total == case["total"]
        assert chunk.pages == chunks[0].pages
        assert len(chunk.items) == len(chunk.identities) > 0
    identities = [identity for chunk in chunks for identity in chunk.identities]
    assert len(identities) == len(set(identities))

    class RepeatClient:
        def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
            record = case["repeated_first_page"]
            assert record["request"] == {"url": url, "params": params}
            body = record["response_text"]
            assert validator is None or validator(body)
            return body

    repeated = registry.EastMoneySource(RepeatClient()).fetch_report_page(request)
    assert repeated.identities == chunks[0].identities
    page = fetch_data_records(client, replace(request, max_items=request.page_size * 2))
    assert page.total == case["total"]
    assert page.fields == request.result_fields
    assert page.items == tuple(item for chunk in chunks for item in chunk.items)


def _rows(name: str) -> list[dict]:
    return [
        row
        for page in _EVIDENCE["cases"][name]["pages"]
        for row in page["response"]["result"]["data"]
    ]


def test_live_meeting_serial_numbers_break_announcement_date_ties() -> None:
    rows = _rows("shareholder_meeting")
    pairs = [(a, b) for a, b in pairwise(rows) if a["NOTICE_DATE"] == b["NOTICE_DATE"]]
    assert pairs, "live evidence must exercise the tied announcement date"
    assert all(int(a["SERIAL_NUM"]) > int(b["SERIAL_NUM"]) for a, b in pairs)


def test_live_legacy_concert_codes_break_announcement_date_ties() -> None:
    rows = _rows("shareholder_action_in_concert")
    pairs = [
        (a, b)
        for a, b in pairwise(rows)
        if a["NOTICEDATE"] == b["NOTICEDATE"] and a["DIM_SCODE"] != b["DIM_SCODE"]
    ]
    assert pairs, "live evidence must exercise different codes with the same announcement date"
    assert all(a["DIM_SCODE"] < b["DIM_SCODE"] for a, b in pairs)
