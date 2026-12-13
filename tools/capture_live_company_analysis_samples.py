"""采集商誉与同行比较接口的真实首页响应，供文档样例与回放测试使用。"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney.ashare_company_analysis.stock_goodwill.stock_goodwill_em import (
    stock_goodwill_request,
)
from em.channels.eastmoney.ashare_company_analysis.stock_peer_comparison.stock_peer_comparison_em import (
    stock_peer_comparison_request,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.source import EastMoneySource
from em.core.settings import Settings
from em.domain.queries import StockGoodwillQuery, StockPeerComparisonQuery

_ROOT = Path(__file__).resolve().parents[1]
_OUTPUT = _ROOT / "tests/fixtures/eastmoney/stock_goodwill_peer.json"

_CASES = {
    "goodwill_detail": StockGoodwillQuery(dataset="detail", report_date="20260930"),
    "goodwill_industry": StockGoodwillQuery(dataset="industry", report_date="20260930"),
    "goodwill_market": StockGoodwillQuery(dataset="market"),
    "goodwill_forecast": StockGoodwillQuery(dataset="forecast", report_date="20260930"),
    "peer_dupont": StockPeerComparisonQuery(dataset="dupont"),
    "peer_growth": StockPeerComparisonQuery(dataset="growth"),
    "peer_scale": StockPeerComparisonQuery(dataset="scale"),
    "peer_valuation": StockPeerComparisonQuery(dataset="valuation"),
}


class _CapturingClient:
    """包装正式客户端，保存最后一次请求 URL/参数与解析后的响应。"""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.last_call: dict[str, Any] | None = None

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        text = self._client.get_text(url, params, headers, validator, read_timeout=read_timeout)
        self.last_call = {
            "url": url,
            "params": dict(params),
            "response": parse_jsonp(text),
        }
        return text

    def available_proxies(self, host: str) -> int:
        return self._client.available_proxies(host)

    def close(self) -> None:
        self._client.close()


def _request(query: Any):
    if isinstance(query, StockGoodwillQuery):
        return stock_goodwill_request(query)
    return stock_peer_comparison_request(query)


def capture(names: set[str], direct: bool) -> dict[str, Any]:
    settings = Settings(proxy_api="", proxy_enabled=False, proxy_mode="never") if direct else None
    client = _CapturingClient(_build_client(settings or Settings.from_env(), isolated=True))
    source = EastMoneySource(client)
    captured: dict[str, Any] = {}
    captured_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    try:
        for name, query in _CASES.items():
            if names and name not in names:
                continue
            chunk = source.fetch_report_page(replace(_request(query), page_size=2))
            if not chunk.items:
                raise RuntimeError(f"{name}: 上游响应为空，拒绝写入样例")
            call = client.last_call
            if call is None:
                raise RuntimeError(f"{name}: 没有捕获到实际请求")
            payload = json.dumps(
                call["response"], ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            captured[name] = {
                "query": asdict(query),
                "request": {"url": call["url"], "params": call["params"]},
                "response": call["response"],
                "response_sha256": hashlib.sha256(payload).hexdigest(),
            }
            print(f"{name}: total={chunk.total} rows={len(chunk.items)}")
    finally:
        client.close()
    return {
        "_provenance": {
            "source": "EastMoney Data Center",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_live_company_analysis_samples.py",
            "captured_at": captured_at,
            "sample_rule": "Actual upstream response captured live from the first page with pageSize=2; retained in original field order.",
        },
        **captured,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="写入固定 fixture")
    parser.add_argument("--only", nargs="+", choices=tuple(_CASES), help="只采集指定案例")
    parser.add_argument("--direct", action="store_true", help="强制直连，不走代理")
    args = parser.parse_args()
    data = capture(set(args.only or ()), args.direct)
    if not args.write:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    _OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {_OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
