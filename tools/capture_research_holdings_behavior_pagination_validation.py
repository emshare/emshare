"""采集相邻两页并复取首页，用于校验记录身份。

该探针有界，只检查分页边界，不覆盖完整历史结果集。
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application import registry
from em.application.market_data import _build_client
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    parse_action_in_concert_json,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.settings import Settings
from em.domain.queries import InstitutionResearchQuery, ShareholderBehaviorQuery

_OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "tests/fixtures/eastmoney/research_holdings_behavior_pagination_validation.json.gz"
)


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


class _CapturingClient:
    def __init__(self, client: Any) -> None:
        self.client = client
        self.calls: list[dict[str, Any]] = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        body = self.client.get_text(url, params, headers, validator, read_timeout=read_timeout)
        response = parse_jsonp(body) or parse_action_in_concert_json(body)
        self.calls.append(
            {
                "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "request": {"url": url, "params": dict(params)},
                "response_text": body,
                "response_text_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                "response": response,
                "response_sha256": _digest(response),
            }
        )
        return body


def capture(settings: Settings) -> dict[str, Any]:
    client = _CapturingClient(_build_client(settings))
    source = registry.EastMoneySource(client)
    cases = [
        ("research_detail", InstitutionResearchQuery(date="20261125")),
        ("research_statistics", InstitutionResearchQuery(dataset="statistics", date="20261101")),
        (
            "shareholder_free_change",
            ShareholderBehaviorQuery(dataset="free_change", report_date="20260930"),
        ),
        ("shareholder_meeting", ShareholderBehaviorQuery(dataset="meeting")),
        ("shareholder_executive_change", ShareholderBehaviorQuery(dataset="executive_change")),
        (
            "shareholder_action_in_concert",
            ShareholderBehaviorQuery(dataset="action_in_concert", report_date="20260930"),
        ),
        ("shareholder_management_detail", ShareholderBehaviorQuery(dataset="management_detail")),
    ]
    evidence: dict[str, Any] = {
        "source": "EastMoney, live via emshare HttpClient and EastMoneySource",
        "capture_tool": "tools/capture_research_holdings_behavior_pagination_validation.py",
        "scope": "Two adjacent pages of 50 rows, then repeat page 1; not full pagination",
        "cases": {},
    }
    try:
        for name, query in cases:
            research = isinstance(query, InstitutionResearchQuery)
            builder = (
                registry.institution_research_request
                if research
                else registry.shareholder_behavior_request
            )
            request = replace(builder(query), page_size=50)
            first = source.fetch_report_page(request)
            pages = [client.calls[-1]]
            seen = set(first.identities)
            if not first.items or len(seen) != len(first.items):
                raise RuntimeError(f"{name}: empty first page or duplicate identities")
            if first.pages > 1:
                second = source.fetch_report_page(request.with_page(2))
                if (second.total, second.pages) != (first.total, first.pages):
                    raise RuntimeError(f"{name}: total/pages drifted")
                if (
                    len(second.identities) != len(set(second.identities))
                    or seen.intersection(second.identities)
                    or not second.items
                ):
                    raise RuntimeError(f"{name}: adjacent pages overlap or are empty")
                pages.append(client.calls[-1])
            repeated = source.fetch_report_page(request)
            if repeated.identities != first.identities or (
                repeated.total,
                repeated.pages,
            ) != (first.total, first.pages):
                raise RuntimeError(f"{name}: repeated first page identities or totals changed")
            evidence["cases"][name] = {
                "query_type": type(query).__name__,
                "query": asdict(query),
                "page_size": request.page_size,
                "total": first.total,
                "pages": pages,
                "repeated_first_page": client.calls[-1],
            }
            print(f"{name}: {len(pages)} adjacent pages, repeated identities stable")
    finally:
        client.client.close()
    return evidence


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--direct", action="store_true")
    parser.add_argument("--output", type=Path, default=_OUTPUT)
    args = parser.parse_args()
    if not args.write:
        parser.error("live capture requires --write")
    settings = (
        Settings(proxy_api="", proxy_enabled=False, proxy_mode="never")
        if args.direct
        else Settings.from_env()
    )
    evidence = capture(settings)
    with gzip.open(args.output, "wt", encoding="utf-8") as stream:
        json.dump(evidence, stream, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
