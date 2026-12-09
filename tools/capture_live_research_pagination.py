"""采集两个研究接口的每一页，作为审计证据。"""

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
from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
    _fetch_research_report_chunk,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.errors import IncompleteReportError
from em.core.settings import Settings
from em.domain.queries import StockProfitForecastQuery, StockResearchReportQuery

_ROOT = Path(__file__).resolve().parents[1]
_OUTPUT = _ROOT / "tests/fixtures/eastmoney/research_reports_pagination_probe.json.gz"


def _digest(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class _CaptureClient:
    def __init__(self, client: Any) -> None:
        self._client = client
        self.calls: list[dict[str, Any]] = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        body = self._client.get_text(url, params, headers, validator, read_timeout=read_timeout)
        response = parse_jsonp(body)
        self.calls.append(
            {
                "captured_at": datetime.now(timezone.utc)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z"),
                "request": {"url": url, "params": dict(params)},
                "response": response,
                "response_sha256": _digest(response),
            }
        )
        return body

    def available_proxies(self, host: str) -> int:
        return self._client.available_proxies(host)


def _capture_forecast(client: _CaptureClient) -> dict[str, Any]:
    query = StockProfitForecastQuery()
    base = registry.stock_profit_forecast_request(query)
    request = replace(base, page_size=500, page=1)
    source = registry.EastMoneySource(client)
    pages = []
    total = None
    page_count = None
    identities: set[str] = set()
    for number in range(1, 10000):
        request = replace(request, page=number)
        before = len(client.calls)
        chunk = source.fetch_report_page(request)
        if len(client.calls) != before + 1:
            raise RuntimeError("盈利预测页采集未对应恰好一次请求")
        call = client.calls[-1]
        if total is None:
            total = chunk.total
            page_count = chunk.pages
        if chunk.total != total or chunk.pages != page_count:
            raise IncompleteReportError(
                request.report, None, len(identities), chunk.total, "分页 total/pages 漂移"
            )
        page_ids = set(chunk.identities)
        if len(page_ids) != len(chunk.identities) or identities.intersection(page_ids):
            raise IncompleteReportError(
                request.report, None, len(identities), total, "证券身份重复"
            )
        identities.update(page_ids)
        pages.append({**call, "items": [item.as_dict() for item in chunk.items]})
        if number == page_count:
            break
    if total is None or page_count is None or len(pages) != page_count or len(identities) != total:
        raise RuntimeError("盈利预测没有收齐全部页")
    return {"query": asdict(query), "page_size": request.page_size, "total": total, "pages": pages}


def _capture_research(client: _CaptureClient) -> dict[str, Any]:
    query = StockResearchReportQuery()
    base = registry.stock_research_report_request(query)
    request = replace(base, page_size=100, page=1)
    pages = []
    total = None
    page_count = None
    current_year = None
    identities: set[str] = set()
    for number in range(1, 10000):
        request = request.with_page(number)
        before = len(client.calls)
        page, observed_pages, year, page_ids = _fetch_research_report_chunk(client, request)
        if len(client.calls) != before + 1:
            raise RuntimeError("个股研报页采集未对应恰好一次请求")
        call = client.calls[-1]
        if total is None:
            total, page_count, current_year = page.total, observed_pages, year
        if page.total != total or observed_pages != page_count or year != current_year:
            raise IncompleteReportError(
                "STOCK_RESEARCH_REPORT", None, len(identities), total or 0, "分页元数据漂移"
            )
        if identities.intersection(page_ids):
            raise IncompleteReportError(
                "STOCK_RESEARCH_REPORT", None, len(identities), total or 0, "跨页 infoCode 重复"
            )
        identities.update(page_ids)
        pages.append({**call, "items": [item.as_dict() for item in page.items]})
        if number == page_count:
            break
    if (
        total is None
        or page_count is None
        or current_year is None
        or len(pages) != page_count
        or len(identities) != total
    ):
        raise RuntimeError("个股研报没有收齐全部页")
    return {
        "query": asdict(query),
        "page_size": request.page_size,
        "total": total,
        "current_year": current_year,
        "pages": pages,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--direct", action="store_true")
    args = parser.parse_args()
    if not args.write:
        parser.error("真实分页采集须显式传入 --write")
    settings = (
        Settings(proxy_api="", proxy_enabled=False, proxy_mode="never") if args.direct else None
    )
    client = _CaptureClient(_build_client(settings or Settings.from_env(), isolated=True))
    try:
        captured = {
            "_provenance": {
                "captured_at": datetime.now(timezone.utc)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z"),
                "source": "EastMoney Data Center and Research API",
                "transport": "emshare HttpClient with official research request builders",
                "capture_tool": "tools/capture_live_research_pagination.py",
                "page_rule": "Every response page retained in request order with original field order and SHA-256.",
            },
            "profit_forecast": _capture_forecast(client),
            "research_report": _capture_research(client),
        }
    finally:
        client._client.close()
    payload = json.dumps(captured, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.open(_OUTPUT, "wb", compresslevel=9) as stream:
        stream.write(payload)
    print(
        f"已保存完整分页证据：{_OUTPUT} ({len(captured['profit_forecast']['pages'])} + {len(captured['research_report']['pages'])} 页)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
