"""对全部研究 / 持仓 / 股东行为公开入口跑完整在线翻页并留存证据。

采集范围限定在文档记录的报告期与代表性参数：
只校验每个选定查询的每一页，不宣称扫描全部历史或全部参数组合。
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from collections import Counter
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, cast
from unittest.mock import patch

from em.application import market_data, registry
from em.application.market_data import _build_client
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    ActionInConcertRequest,
    parse_action_in_concert_json,
    parse_action_in_concert_page,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketPage,
    FundMarketRequest,
    parse_fund_market_page,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.source import EastMoneySource
from em.core.settings import Settings
from em.core.transport import HttpClient
from em.domain.queries import (
    FundHoldingsQuery,
    InstitutionResearchQuery,
    ShareholderBehaviorQuery,
)

_ROOT = Path(__file__).resolve().parents[1]
_OUTPUT = _ROOT / "tests/fixtures/eastmoney/research_holdings_behavior_full_validation"


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


class _CaptureClient:
    """HttpClient 代理：按精确请求留存每个被接受的响应正文。"""

    def __init__(self, client: Any) -> None:
        self.client = client
        self.calls: list[dict[str, Any]] = []
        self.lock = Lock()
        self.attempts: Counter[tuple[str, str]] = Counter()

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        body = self.client.get_text(url, params, headers, validator, read_timeout=read_timeout)
        response = parse_jsonp(body)
        if response is None:
            response = parse_action_in_concert_json(body)
        if not isinstance(response, dict):
            raise RuntimeError("上游正文无法解析为 JSON 对象")
        request = {"url": url, "params": dict(params)}
        page_key = str(params.get("pageNumber", params.get("pageNum", params.get("p", "1"))))
        with self.lock:
            self.attempts[(url, page_key)] += 1
            attempt = self.attempts[(url, page_key)]
            self.calls.append(
                {
                    "captured_at": datetime.now(timezone.utc)
                    .isoformat(timespec="seconds")
                    .replace("+00:00", "Z"),
                    "request": request,
                    "page": int(page_key),
                    "attempt": attempt,
                    "response_text": body,
                    "response_text_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                    "response": response,
                    "response_sha256": _digest(response),
                }
            )
        return body

    def available_proxies(self, host: str) -> int:
        return self.client.available_proxies(host)


def _cases() -> dict[str, tuple[str, Any, Any]]:
    """案例名 -> （公开接口、查询对象、正式请求构造器）。"""
    return {
        "research_detail": (
            "institution_research_em",
            InstitutionResearchQuery(dataset="detail", date="20261125"),
            registry.institution_research_request,
        ),
        "research_statistics": (
            "institution_research_em",
            InstitutionResearchQuery(dataset="statistics", date="20261101"),
            registry.institution_research_request,
        ),
        "fund_market": (
            "fund_holdings_em",
            FundHoldingsQuery(dataset="market", report_date="20260930", investor_type="基金持仓"),
            registry.fund_holdings_request,
        ),
        "fund_detail": (
            "fund_holdings_em",
            FundHoldingsQuery(dataset="fund_detail", report_date="20260930", code="005827"),
            registry.fund_holdings_request,
        ),
        "shareholder_free_analysis": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(dataset="free_analysis", report_date="20260930"),
            registry.shareholder_behavior_request,
        ),
        "shareholder_free_change_all": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(
                dataset="free_change", report_date="20260930", holder_type="全部"
            ),
            registry.shareholder_behavior_request,
        ),
        "shareholder_free_change_social": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(
                dataset="free_change", report_date="20260930", holder_type="社保"
            ),
            registry.shareholder_behavior_request,
        ),
        "shareholder_free_statistics_all": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(
                dataset="free_statistics", report_date="20260930", holder_type="全部"
            ),
            registry.shareholder_behavior_request,
        ),
        "shareholder_free_statistics_social": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(
                dataset="free_statistics", report_date="20260930", holder_type="社保"
            ),
            registry.shareholder_behavior_request,
        ),
        "shareholder_free_teamwork": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(dataset="free_teamwork", holder_type="社保"),
            registry.shareholder_behavior_request,
        ),
        "shareholder_meeting": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(dataset="meeting"),
            registry.shareholder_behavior_request,
        ),
        "shareholder_executive_change": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(dataset="executive_change", direction="全部"),
            registry.shareholder_behavior_request,
        ),
        "shareholder_action_in_concert": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(dataset="action_in_concert", report_date="20260930"),
            registry.shareholder_behavior_request,
        ),
        "shareholder_management_detail": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(dataset="management_detail"),
            registry.shareholder_behavior_request,
        ),
        "shareholder_management_person": (
            "shareholder_behavior_em",
            ShareholderBehaviorQuery(
                dataset="management_person", code="001308", person_name="孙建华"
            ),
            registry.shareholder_behavior_request,
        ),
    }


def _parse_page(request: Any, response: dict[str, Any]) -> Any:
    if isinstance(request, FundMarketRequest):
        return parse_fund_market_page(response, request)
    if isinstance(request, ActionInConcertRequest):
        return parse_action_in_concert_page(response, request)
    return to_report_chunk(response, request.mapper, request.identity_columns)


def _page_count(parsed: Any) -> int:
    return int(parsed.pages)


def _total(parsed: Any) -> int:
    if isinstance(parsed, FundMarketPage):
        return parsed.reported_total if parsed.reported_total is not None else -1
    return int(parsed.total)


def _check_complete_scan(
    case: str, request: Any, records: list[dict[str, Any]], result: Any
) -> dict[str, Any]:
    by_page: dict[int, dict[str, Any]] = {}
    for record in records:
        if record.get("is_repeat_first_page"):
            continue
        if record["request"]["url"] != request.url():
            continue
        by_page[record["page"]] = record  # final successful attempt for this page
    if not by_page or min(by_page) != 1:
        raise RuntimeError(f"{case}: full request did not capture page 1")
    parsed_by_page = {
        page: _parse_page(replace(request, page=page), record["response"])
        for page, record in by_page.items()
    }
    first = parsed_by_page[1]
    pages = _page_count(first)
    if set(parsed_by_page) != set(range(1, pages + 1)):
        raise RuntimeError(
            f"{case}: expected pages 1..{pages}, captured {len(parsed_by_page)} page numbers"
        )
    totals = {_total(parsed) for parsed in parsed_by_page.values()}
    page_counts = {_page_count(parsed) for parsed in parsed_by_page.values()}
    if len(totals) != 1 or len(page_counts) != 1:
        raise RuntimeError(f"{case}: upstream total/pages changed during complete scan")
    identities = [identity for parsed in parsed_by_page.values() for identity in parsed.identities]
    row_count = sum(len(parsed.items) for parsed in parsed_by_page.values())
    if len(identities) != row_count or len(set(identities)) != row_count:
        raise RuntimeError(f"{case}: identity missing or repeated across the full result")
    for page_number, parsed in parsed_by_page.items():
        by_page[page_number]["identities"] = list(parsed.identities)
    exact_total = _total(first)
    if isinstance(request, FundMarketRequest):
        final = parsed_by_page[pages]
        reported = {
            p.reported_total for p in parsed_by_page.values() if p.reported_total is not None
        }
        if len(reported) > 1:
            raise RuntimeError(f"{case}: legacy endpoint reported inconsistent totals")
        exact_total = next(iter(reported), (pages - 1) * request.page_size + len(final.items))
    if exact_total != row_count or result.total != exact_total or len(result.items) != exact_total:
        raise RuntimeError(
            f"{case}: full result mismatch, response={exact_total}, pages={row_count}, public={len(result.items)}"
        )
    result_hash = _digest([item.as_dict() for item in result.items])
    repeated_record = next(
        (record for record in reversed(records) if record.get("is_repeat_first_page")), None
    )
    if repeated_record is None:
        raise RuntimeError(f"{case}: missing repeated first-page capture")
    repeated = _parse_page(replace(request, page=1), repeated_record["response"])
    if repeated.identities != parsed_by_page[1].identities:
        raise RuntimeError(f"{case}: first-page identities moved during repeated request")
    repeated_record["identities"] = list(repeated.identities)
    return {
        "case": case,
        "request": {"url": request.url(), "params": request.params()},
        "page_size": request.page_size,
        "total": exact_total,
        "pages": pages,
        "rows_checked": row_count,
        "unique_identities": len(set(identities)),
        "page_attempts": len(records) - 1,
        "repeated_first_page_stable": True,
        "mapped_result_sha256": result_hash,
        "full_pages": [by_page[number] for number in range(1, pages + 1)],
        "repeated_first_page": repeated_record,
    }


def capture(settings: Settings, names: set[str] | None = None) -> dict[str, Any]:
    all_cases = _cases()
    if names is not None and names - all_cases.keys():
        raise ValueError(f"unknown cases: {', '.join(sorted(names - all_cases.keys()))}")
    selected = {key: value for key, value in all_cases.items() if names is None or key in names}
    completed = {}
    for name, (interface, query, builder) in selected.items():
        request = builder(query)
        capture_client = _CaptureClient(_build_client(settings, isolated=True))
        try:
            with patch.object(
                market_data,
                "_build_client",
                lambda _settings, captured=capture_client: captured,
            ):
                result = getattr(market_data, interface)(query, settings)
            first_request = request.with_page(1)
            source = EastMoneySource(cast(HttpClient, capture_client))
            if isinstance(first_request, FundMarketRequest):
                source.fetch_fund_market_page(first_request)
            else:
                source.fetch_report_page(first_request)
            repeat_call = capture_client.calls[-1]
            repeat_call["is_repeat_first_page"] = True
            public_result = result
            summary = _check_complete_scan(name, request, capture_client.calls, public_result)
            summary["query_type"] = type(query).__name__
            summary["interface"] = interface
            summary["query"] = asdict(query)
            summary["source"] = "EastMoney; official public entry and emshare HttpClient"
            summary["captured_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            completed[name] = summary
            pages = summary["pages"]
            print(f"{name}: validated {summary['total']} rows across {pages} pages")
        finally:
            capture_client.client.close()
    return completed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--direct", action="store_true")
    parser.add_argument("--only", nargs="+", help="capture selected case names")
    parser.add_argument("--output-dir", type=Path, default=_OUTPUT)
    args = parser.parse_args()
    if not args.write:
        parser.error("live capture requires --write")
    settings = (
        Settings(proxy_api="", proxy_enabled=False, proxy_mode="never")
        if args.direct
        else Settings.from_env()
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    selected = args.only or list(_cases())
    for name in selected:
        evidence = capture(settings, {name})[name]
        destination = args.output_dir / f"{name}.json.gz"
        with gzip.open(destination, "wt", encoding="utf-8") as stream:
            json.dump(evidence, stream, ensure_ascii=False, separators=(",", ":"))
        print(f"wrote {name}: {destination}", flush=True)


if __name__ == "__main__":
    main()
