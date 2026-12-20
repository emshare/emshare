"""采集 F10 单股十大股东与十大流通股东真实上游响应。

写入 ``tests/fixtures/eastmoney/shareholder_top10_live.json``，保留领域查询、
实际请求地址与参数、完整响应及响应 SHA-256。请求经过项目正式 ``HttpClient``
与请求构造器。
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney.ashare_shareholders.shareholder_top10.shareholder_top10_em import (
    fetch_shareholder_top10,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.settings import Settings
from em.domain.queries import ShareholderTop10Query

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_DIR = _ROOT / "tests/fixtures/eastmoney"
_OUTPUT = _FIXTURE_DIR / "shareholder_top10_live.json"

_CASES = {
    "top_holding": ShareholderTop10Query(dataset="holding", code="600519", report_date="20260930"),
    "top_free_holding": ShareholderTop10Query(
        dataset="free_holding", code="600519", report_date="20260930"
    ),
}


class _CapturingClient:
    """包装正式客户端，保存最后一次请求的 URL、参数与解析后的响应。"""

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


def _digest(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def main() -> None:
    client = _CapturingClient(_build_client(Settings.from_env()))
    captured_at = _now()
    captured: dict[str, Any] = {}
    try:
        for name, query in _CASES.items():
            page = fetch_shareholder_top10(client, query)
            if not page.items:
                raise RuntimeError(f"{name}: 上游响应为空，拒绝写入样例")
            call = client.last_call
            if call is None:
                raise RuntimeError(f"{name}: 没有捕获到实际请求")
            captured[name] = {
                "query": asdict(query),
                "requests": [
                    {
                        "method": "GET",
                        "url": call["url"],
                        "params": call["params"],
                        "response": call["response"],
                        "response_sha256": _digest(call["response"]),
                    }
                ],
            }
            print(f"{name}: total={page.total} fields={len(page.fields)}")
    finally:
        client.close()

    data = {
        "_provenance": {
            "source": "EastMoney F10",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_shareholder_top10.py",
            "captured_at": captured_at,
            "sample_rule": "Actual upstream response captured live; full response and request retained.",
        },
        **captured,
    }
    _OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {_OUTPUT}")


if __name__ == "__main__":
    main()
