"""采集板块列表完整上游列的真实响应（概念与行业案例）。

写入 ``tests/fixtures/eastmoney/board_list_full_live.json``，保留领域查询、
实际请求、完整响应与响应 SHA-256。请求经过项目正式 ``HttpClient`` 与请求构造器。
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney.ashare_boards.board_list_full.board_list_full_em import (
    fetch_board_list_full,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.core.settings import Settings
from em.domain.queries import BoardListQuery

_ROOT = Path(__file__).resolve().parents[1]
_OUTPUT = _ROOT / "tests/fixtures/eastmoney/board_list_full_live.json"

_CASES = {
    "board_list_concept": BoardListQuery(board_type="concept", sort="f3", page=1, size=3),
    "board_list_industry": BoardListQuery(
        board_type="industry", level="1", sort="f3", page=1, size=3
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
            page = fetch_board_list_full(client, query)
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
            print(f"{name}: total={page.total} rows={len(page.items)}")
    finally:
        client.close()

    data = {
        "_provenance": {
            "source": "EastMoney clist",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_board_list_full.py",
            "captured_at": captured_at,
            "sample_rule": "Actual upstream response captured live; full response and request retained.",
        },
        **captured,
    }
    _OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {_OUTPUT}")


if __name__ == "__main__":
    main()
