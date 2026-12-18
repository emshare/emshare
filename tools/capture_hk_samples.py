"""采集港股工作包真实上游响应，供接口文档样例与离线回放使用。"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney.hk_market.hk_comparison.hk_comparison_em import (
    hk_comparison_request,
)
from em.channels.eastmoney.hk_market.hk_famous_spot.hk_famous_spot_em import (
    fetch_hk_famous_spot,
)
from em.channels.eastmoney.hk_market.hk_financial_indicator.hk_financial_indicator_em import (
    fetch_hk_financial_indicator,
)
from em.channels.eastmoney.hk_market.hk_financial_report.hk_financial_report_em import (
    hk_financial_report_request,
)
from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import fetch_hot_rank
from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import fetch_hk_profile
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.source import EastMoneySource
from em.core.settings import Settings
from em.domain.queries import (
    HkComparisonQuery,
    HkFamousSpotQuery,
    HkFinancialIndicatorQuery,
    HkFinancialReportQuery,
    HkHotRankQuery,
    HkProfileQuery,
)

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_DIR = _ROOT / "tests" / "fixtures" / "eastmoney"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class _RecordingClient:
    """保存每次 GET / POST 的请求与解析后的完整响应。"""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.calls: list[dict[str, Any]] = []

    def post_text(self, url, json_body, headers, validator=None, read_timeout=None) -> str:
        text = self._client.post_text(url, json_body, headers, validator, read_timeout)
        self.calls.append(
            {
                "method": "POST",
                "url": url,
                "params": dict(json_body),
                "response": parse_jsonp(text),
            }
        )
        return text

    def get_text(self, url, params, headers, validator=None, read_timeout=None) -> str:
        text = self._client.get_text(url, params, headers, validator, read_timeout)
        self.calls.append(
            {
                "method": "GET",
                "url": url,
                "params": dict(params),
                "response": parse_jsonp(text),
            }
        )
        return text

    def available_proxies(self, host: str) -> int:
        return self._client.available_proxies(host)

    def close(self) -> None:
        self._client.close()


def _live_custom_fixture(
    client: _RecordingClient,
    cases: dict[str, Any],
    fetch: Any,
) -> dict[str, Any]:
    captured: dict[str, Any] = {}
    for key, query in cases.items():
        client.calls = []
        page = fetch(client, query)
        if not page.items:
            raise RuntimeError(f"{key}: 上游响应为空，拒绝写入样例")
        requests = []
        for call in client.calls:
            record = dict(call)
            record["response_sha256"] = _sha256(call["response"])
            requests.append(record)
        captured[key] = {"query": asdict(query), "requests": requests}
        print(f"{key}: {len(requests)} request(s), {len(page.items)} rows")
    return captured


def capture_hk_hot_rank(client: _RecordingClient) -> dict[str, Any]:
    cases = {
        "rank": HkHotRankQuery(dataset="rank"),
        "history": HkHotRankQuery(dataset="history", code="00700"),
        "realtime": HkHotRankQuery(dataset="realtime", code="00700"),
        "latest": HkHotRankQuery(dataset="latest", code="00700"),
    }
    return _live_custom_fixture(client, cases, fetch_hot_rank)


def capture_hk_profile(client: _RecordingClient) -> dict[str, Any]:
    cases = {
        "security": HkProfileQuery(dataset="security", code="03900"),
        "company": HkProfileQuery(dataset="company", code="03900"),
        "dividend": HkProfileQuery(dataset="dividend", code="03900"),
        "indicator": HkProfileQuery(dataset="indicator", code="03900"),
    }
    return _live_custom_fixture(client, cases, fetch_hk_profile)


def _live_report_fixture(
    client: _RecordingClient,
    cases: dict[str, Any],
    request_builder: Any,
) -> dict[str, Any]:
    source = EastMoneySource(client)
    captured: dict[str, Any] = {}
    for key, query in cases.items():
        client.calls = []
        request = replace(request_builder(query), page_size=2)
        chunk = source.fetch_report_page(request)
        if not chunk.items:
            raise RuntimeError(f"{key}: 上游响应为空，拒绝写入样例")
        call = client.calls[-1]
        response = call["response"]
        captured[key] = {
            "query": asdict(query),
            "captured_at": _now(),
            "request": {
                "url": request.url(),
                "params": request.params(),
            },
            "response": response,
            "response_sha256": _sha256(response),
        }
        print(f"{key}: total={chunk.total} rows={len(chunk.items)}")
    return captured


def capture_hk_comparison(client: _RecordingClient) -> dict[str, Any]:
    cases = {
        "compare_growth": HkComparisonQuery(dataset="growth", code="03900"),
        "compare_valuation": HkComparisonQuery(dataset="valuation", code="03900"),
        "compare_scale": HkComparisonQuery(dataset="scale", code="03900"),
    }
    return _live_report_fixture(client, cases, hk_comparison_request)


def capture_hk_financial_indicator(client: _RecordingClient) -> dict[str, Any]:
    cases = {
        "annual": HkFinancialIndicatorQuery(dataset="annual", code="00700"),
        "period": HkFinancialIndicatorQuery(dataset="period", code="00700"),
    }
    return _live_custom_fixture(client, cases, fetch_hk_financial_indicator)


def capture_hk_financial_report(client: _RecordingClient) -> dict[str, Any]:
    cases = {
        "balance_annual": HkFinancialReportQuery(dataset="balance_annual", code="00700"),
        "balance_period": HkFinancialReportQuery(dataset="balance_period", code="00700"),
        "income_annual": HkFinancialReportQuery(dataset="income_annual", code="00700"),
        "income_period": HkFinancialReportQuery(dataset="income_period", code="00700"),
        "cashflow_annual": HkFinancialReportQuery(dataset="cashflow_annual", code="00700"),
        "cashflow_period": HkFinancialReportQuery(dataset="cashflow_period", code="00700"),
    }
    return _live_report_fixture(client, cases, hk_financial_report_request)


def capture_hk_famous_spot(client: _RecordingClient) -> dict[str, Any]:
    cases = {"famous": HkFamousSpotQuery()}
    return _live_custom_fixture(client, cases, fetch_hk_famous_spot)


_CAPTURES = {
    "hk_hot_rank_em": ("hk_hot_rank_live.json", capture_hk_hot_rank),
    "hk_profile_em": ("hk_profile_live.json", capture_hk_profile),
    "hk_comparison_em": ("hk_comparison_live.json", capture_hk_comparison),
    "hk_financial_indicator_em": (
        "hk_financial_indicator_live.json",
        capture_hk_financial_indicator,
    ),
    "hk_financial_report_em": ("hk_financial_report_live.json", capture_hk_financial_report),
    "hk_famous_spot_em": ("hk_famous_spot_live.json", capture_hk_famous_spot),
}
_REPORT_CAPTURES = {"hk_comparison_em", "hk_financial_report_em"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="写入固定 fixture")
    parser.add_argument("--only", nargs="+", choices=tuple(_CAPTURES))
    args = parser.parse_args(argv)
    names = args.only or list(_CAPTURES)
    client = _RecordingClient(_build_client(Settings.from_env()))
    try:
        for name in names:
            fixture, capture = _CAPTURES[name]
            captured = capture(client)
            if name in _REPORT_CAPTURES:
                provenance = {
                    "source": "EastMoney Data Center",
                    "transport": "emshare HttpClient and EastMoneySource",
                    "capture_tool": "tools/capture_hk_samples.py",
                    "captured_at": _now(),
                    "sample_rule": (
                        "Each dataset case is captured live from the first page with "
                        "pageSize=2; responses retained unchanged."
                    ),
                }
            else:
                provenance = {
                    "source": "EastMoney HK interfaces",
                    "transport": "emshare HttpClient and formal HK request builders",
                    "capture_tool": "tools/capture_hk_samples.py",
                    "captured_at": _now(),
                    "sample_rule": (
                        "Each dataset sample is captured live with the formal request "
                        "builder and fetch implementation; responses retained unchanged."
                    ),
                }
            output = {"_provenance": provenance, **captured}
            if not args.write:
                print(json.dumps(output, ensure_ascii=False)[:400] + " ...")
                continue
            path = _FIXTURE_DIR / fixture
            path.write_text(
                json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(f"written {path}")
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
