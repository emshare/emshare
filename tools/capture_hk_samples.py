"""采集港股工作包真实上游响应，供接口文档样例与离线回放使用。"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import fetch_hot_rank
from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import fetch_hk_profile
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.settings import Settings
from em.domain.queries import HkHotRankQuery, HkProfileQuery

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


_CAPTURES = {
    "hk_hot_rank_em": ("hk_hot_rank_live.json", capture_hk_hot_rank),
    "hk_profile_em": ("hk_profile_live.json", capture_hk_profile),
}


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
            output = {
                "_provenance": {
                    "source": "EastMoney HK interfaces",
                    "transport": "emshare HttpClient reverse probes",
                    "capture_tool": "tools/capture_hk_samples.py",
                    "captured_at": _now(),
                    "sample_rule": (
                        "Each dataset sample is captured live with the formal request "
                        "builder and fetch implementation; responses retained unchanged."
                    ),
                },
                **captured,
            }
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
