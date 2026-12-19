"""真实采集美股财务指标与三表 live_custom 样例（项目 HttpClient，原响应不改写）。

用法：uv run python tools/capture_p3_batch4_us_financial.py --write
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.us_market.us_financial_indicator.us_financial_indicator_em import (
    fetch_us_financial_indicator,
)
from em.channels.eastmoney.us_market.us_financial_report.us_financial_report_em import (
    fetch_us_financial_report,
)
from em.core.settings import Settings
from em.domain.queries import UsFinancialIndicatorQuery, UsFinancialReportQuery

_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "eastmoney"


class _RecordingClient:
    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.requests: list[dict[str, Any]] = []

    def get_text(
        self,
        url: str,
        params: dict[str, Any],
        headers: dict[str, str],
        validator: Any = None,
        *,
        read_timeout: float | None = None,
    ) -> str:
        text = self._inner.get_text(url, params, headers, validator, read_timeout=read_timeout)
        response = parse_jsonp(text)
        if response is None:
            raise ValueError(f"响应不是有效 JSON：{url}")
        digest = hashlib.sha256(
            json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        self.requests.append(
            {
                "method": "GET",
                "url": url,
                "params": dict(params),
                "response": response,
                "response_sha256": digest,
                "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        return text

    def close(self) -> None:
        self._inner.close()


def _capture(fetch: Any, query: Any) -> dict[str, Any]:
    inner = _build_client(Settings.from_env(), isolated=True)
    recorder = _RecordingClient(inner)
    try:
        page = fetch(recorder, query)
        return {
            "query": asdict(query),
            "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "requests": recorder.requests,
            "_total": page.total,
        }
    finally:
        recorder.close()


def _write(path: Path, key: str, samples: dict[str, dict[str, Any]]) -> None:
    payload = {
        "_provenance": {
            "source": "EastMoney F10 (datacenter securities API)",
            "transport": "emshare HttpClient",
            "capture_tool": "tools/capture_p3_batch4_us_financial.py",
            "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sample_rule": "All responses for each live_custom dataset are captured live "
            "through the project HttpClient; raw responses are retained unchanged.",
        },
    }
    for name, sample in samples.items():
        total = sample.pop("_total")
        payload[name] = sample
        print(key, name, "requests", len(sample["requests"]), "total", total)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("written", path, path.stat().st_size, "bytes")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if not args.write:
        raise SystemExit("use --write")

    indicator_queries = {
        "annual": UsFinancialIndicatorQuery(code="TSLA", dataset="annual"),
        "single": UsFinancialIndicatorQuery(code="TSLA", dataset="single"),
        "cumulative": UsFinancialIndicatorQuery(code="TSLA", dataset="cumulative"),
        "brk_a_annual": UsFinancialIndicatorQuery(code="BRK_A", dataset="annual"),
    }
    indicator_samples = {
        key: _capture(fetch_us_financial_indicator, query)
        for key, query in indicator_queries.items()
    }
    _write(_FIXTURE_DIR / "us_financial_indicator_live.json", "indicator", indicator_samples)

    report_samples: dict[str, dict[str, Any]] = {}
    for statement in ("balance", "income", "cashflow"):
        for period in ("annual", "single", "cumulative"):
            dataset = f"{statement}_{period}"
            query = UsFinancialReportQuery(code="TSLA", dataset=dataset)
            report_samples[dataset] = _capture(fetch_us_financial_report, query)
    _write(_FIXTURE_DIR / "us_financial_report_live.json", "report", report_samples)


if __name__ == "__main__":
    main()
