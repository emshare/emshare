"""通过正式请求构造器采集真实研究接口响应。"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application import registry
from em.application.market_data import _build_client
from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
    fetch_research_report_page,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.source import EastMoneySource
from em.core.settings import Settings
from em.domain.queries import StockProfitForecastQuery, StockResearchReportQuery

_ROOT = Path(__file__).resolve().parents[1]
_OUTPUT = _ROOT / "tests/fixtures/eastmoney/research_reports_live.json"


class _CapturingClient:
    def __init__(self, client: Any) -> None:
        self._client = client
        self.last_call: dict[str, Any] | None = None

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        text = self._client.get_text(url, params, headers, validator, read_timeout=read_timeout)
        self.last_call = {
            "captured_at": datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z"),
            "url": url,
            "params": dict(params),
            "response": parse_jsonp(text),
        }
        return text

    def available_proxies(self, host: str) -> int:
        return self._client.available_proxies(host)


def _record(call: dict[str, Any], source: str, query: dict[str, Any]) -> dict[str, Any]:
    payload = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )
    return {
        "captured_at": call["captured_at"],
        "source": source,
        "query": query,
        "request": {"url": call["url"], "params": call["params"]},
        "response": call["response"],
        "response_sha256": hashlib.sha256(payload).hexdigest(),
    }


def capture(names: set[str], direct: bool) -> dict[str, Any]:
    settings = Settings(proxy_api="", proxy_enabled=False, proxy_mode="never") if direct else None
    client = _CapturingClient(_build_client(settings or Settings.from_env(), isolated=True))
    samples: dict[str, Any] = {}
    try:
        if "profit_forecast" in names:
            query = StockProfitForecastQuery(page=1, size=2)
            request = registry.stock_profit_forecast_request(query)
            result = EastMoneySource(client).fetch_report_page(request)
            if len(result.items) < 1 or client.last_call is None:
                raise RuntimeError("profit_forecast: 上游响应为空或未捕获到请求")
            samples["profit_forecast"] = _record(
                client.last_call, "EastMoney Data Center", asdict(query)
            )
        if "research_report" in names:
            query = StockResearchReportQuery(code="000001", page=1, size=2)
            request = registry.stock_research_report_request(query)
            result = fetch_research_report_page(client, request)
            if len(result.items) < 1 or client.last_call is None:
                raise RuntimeError("research_report: 上游响应为空或未捕获到请求")
            samples["research_report"] = _record(
                client.last_call, "EastMoney Research API", asdict(query)
            )
    finally:
        client._client.close()
    return {
        "_provenance": {
            "transport": "emshare HttpClient and formal research request builders",
            "capture_tool": "tools/capture_live_research_samples.py",
            "sample_rule": "Actual upstream response from the first page with pageSize=2, retained in original field order.",
        },
        **samples,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--only", nargs="+", choices=("profit_forecast", "research_report"))
    parser.add_argument("--direct", action="store_true")
    args = parser.parse_args()
    if not args.write or not args.only:
        parser.error("在线采集须显式传入 --write --only 案例名")
    samples = capture(set(args.only), args.direct)
    if _OUTPUT.exists():
        existing = json.loads(_OUTPUT.read_text(encoding="utf-8"))
        existing.update({key: value for key, value in samples.items() if key != "_provenance"})
        samples = existing
    _OUTPUT.write_text(json.dumps(samples, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已保存 {len(args.only)} 组由正式请求构造器发起的真实响应：{_OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
