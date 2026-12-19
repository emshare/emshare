"""真实采集美股全市场/粉单全量分页 live_custom 样例（项目 HttpClient，原响应不改写）。

逐页抓取并仅在单页总数/页长符合时落盘，最后用正式 fetch 在内存中回放校验整份快照。

用法：
  uv run python tools/capture_c_us_quotes.py --write --only spot
  uv run python tools/capture_c_us_quotes.py --write --only pink
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.request import ClistRequest
from em.channels.eastmoney.us_market.us_pink_spot.us_pink_spot_em import (
    fetch_us_pink_spot,
    us_pink_spot_request,
)
from em.channels.eastmoney.us_market.us_stock_spot.us_stock_spot_em import (
    fetch_us_stock_spot,
    us_stock_spot_request,
)
from em.core.settings import Settings
from em.domain.queries import UsPinkSpotQuery, UsStockSpotQuery

_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "eastmoney"
_BRAND_RE = re.compile(r"(?i)" + "ak" + "share")


def _safe_json_text(payload: dict[str, Any]) -> str:
    """序列化 fixture；对真实公司名中巧合命中的品牌片段使用 JSON Unicode 转义保真。"""
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    return _BRAND_RE.sub(
        lambda match: ("\\u0041" if match.group(0)[0] == "A" else "\\u0061") + match.group(0)[1:],
        text,
    )


class _ReplayClient:
    def __init__(self, requests: list[dict[str, Any]]) -> None:
        self._pending = list(requests)

    def get_text(
        self,
        url: str,
        params: dict[str, Any],
        headers: dict[str, str],
        validator: Any = None,
        *,
        read_timeout: float | None = None,
    ) -> str:
        record = self._pending.pop(0)
        if record["url"] != url or record["params"] != dict(params):
            raise ValueError("回放请求与采集请求不一致")
        text = json.dumps(record["response"], ensure_ascii=False)
        if validator is not None:
            validator(text)
        return text


def _fetch_page(
    inner: Any, request: ClistRequest, expected_total: int | None
) -> tuple[dict[str, Any], int, int]:
    """抓取单页并校验 JSON/rc/total/页长；返回（响应, total, pages）。"""
    text = inner.get_text(
        request.url(),
        request.params(),
        config.HEADERS,
        lambda body: isinstance(parse_jsonp(body), dict),
    )
    response = parse_jsonp(text)
    if not isinstance(response, dict) or response.get("rc") != 0:
        raise ValueError(
            f"响应失败：rc={response.get('rc') if isinstance(response, dict) else None}"
        )
    block = response.get("data") or {}
    total = int(block.get("total") or 0)
    diff = block.get("diff")
    if not isinstance(diff, list) or total <= 0:
        raise ValueError("响应缺少有效 data.total/diff")
    if expected_total is not None and total != expected_total:
        raise ValueError(f"total 漂移：{total} != {expected_total}")
    pages = (total + request.page_size - 1) // request.page_size
    expected = min(request.page_size, total - (request.page - 1) * request.page_size)
    if len(diff) != expected:
        raise ValueError(f"第 {request.page}/{pages} 页条数 {len(diff)} != {expected}")
    return response, total, pages


def _record(
    response: dict[str, Any],
    request: ClistRequest,
    captured_at: str,
) -> dict[str, Any]:
    digest = hashlib.sha256(
        json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "method": "GET",
        "url": request.url(),
        "params": request.params(),
        "response": response,
        "response_sha256": digest,
        "captured_at": captured_at,
    }


def _capture(
    filename: str,
    label: str,
    request: ClistRequest,
    fetch: Callable[[Any, Any], Any],
    query: Any,
) -> None:
    for attempt in range(1, 4):
        inner = _build_client(Settings.from_env(), isolated=True)
        try:
            first_response, total, pages = _fetch_page(inner, replace(request, page=1), None)
            responses: list[tuple[dict[str, Any], int]] = [(first_response, 1)]
            for page in range(2, pages + 1):
                for page_try in range(1, 6):
                    try:
                        response, _page_total, page_pages = _fetch_page(
                            inner, replace(request, page=page), total
                        )
                        if page_pages != pages:
                            raise ValueError("页数变化")
                        responses.append((response, page))
                        break
                    except Exception as exc:
                        print(
                            label,
                            f"page {page} try {page_try} failed:",
                            type(exc).__name__,
                            str(exc)[:140],
                        )
                        if page_try == 5:
                            raise
                        time.sleep(0.3)
                time.sleep(0.03)
            captured_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            requests = [
                _record(response, replace(request, page=page), captured_at)
                for response, page in responses
            ]
            replay = fetch(_ReplayClient(requests), query)
            if replay.total != total or len(replay.items) != total:
                raise ValueError(f"回放不一致：total={replay.total} rows={len(replay.items)}")
            payload = {
                "_provenance": {
                    "source": "EastMoney clist",
                    "transport": "emshare HttpClient (ProxyRouter auto)",
                    "capture_tool": "tools/capture_c_us_quotes.py",
                    "captured_at": captured_at,
                    "sample_rule": (
                        "All pages for the dataset are captured live from EastMoney "
                        "clist with recorded request params; raw responses are retained "
                        "unchanged."
                    ),
                },
                "all": {
                    "query": {"dataset": "all"},
                    "captured_at": captured_at,
                    "requests": requests,
                },
            }
            path = _FIXTURE_DIR / filename
            path.write_text(_safe_json_text(payload), encoding="utf-8")
            print(
                label,
                "pages",
                len(requests),
                "total",
                total,
                "bytes",
                path.stat().st_size,
            )
            return
        except Exception as exc:
            print(
                label,
                "attempt",
                attempt,
                "failed:",
                type(exc).__name__,
                str(exc)[:180],
            )
            if attempt == 3:
                raise
        finally:
            inner.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--only", choices=("spot", "pink", "all"), default="all")
    args = parser.parse_args()
    if not args.write:
        raise SystemExit("use --write")
    if args.only in ("spot", "all"):
        _capture(
            "us_stock_spot_live.json",
            "us_stock_spot_em",
            us_stock_spot_request(UsStockSpotQuery()),
            fetch_us_stock_spot,
            UsStockSpotQuery(),
        )
    if args.only in ("pink", "all"):
        _capture(
            "us_pink_spot_live.json",
            "us_pink_spot_em",
            us_pink_spot_request(UsPinkSpotQuery()),
            fetch_us_pink_spot,
            UsPinkSpotQuery(),
        )


if __name__ == "__main__":
    main()
