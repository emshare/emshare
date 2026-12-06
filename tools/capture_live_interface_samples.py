"""Capture up to two real EastMoney rows per new interface query for docs and mapping tests."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application import registry
from em.application.market_data import _build_client
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.source import EastMoneySource
from em.core.settings import Settings
from em.domain.queries import (
    BlockTradeDetailQuery,
    StockDividendQuery,
    StockRepurchaseQuery,
    StockRestrictedReleaseQuery,
    StockSuspensionQuery,
    StockValuationQuery,
)

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = _ROOT / "tests/fixtures/eastmoney/corporate_actions.json"


class _CapturingClient:
    def __init__(self, client: Any) -> None:
        self._client = client
        self.last_call: dict[str, Any] | None = None

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None) -> str:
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


def _capture(source: EastMoneySource, name: str, request, query) -> tuple[dict[str, Any], Any]:
    resolved_date = None
    date_lookup = None
    if request.latest_of:
        latest = source.fetch_report_page(request.latest_lookup())
        if not latest.items or latest.items[0] is None:
            raise RuntimeError(f"{name}: 上游没有可用于确定默认日期的数据")
        resolved_date = latest.items[0]
        date_lookup = _response_record(source._client.last_call)
        request = request.on_day(resolved_date)

    request = replace(request, page_size=2)
    chunk = source.fetch_report_page(request)
    if not chunk.items:
        raise RuntimeError(f"{name}: 上游响应没有记录，拒绝写入空样例")

    client = source._client
    call = client.last_call
    if call is None:
        raise RuntimeError(f"{name}: 没有捕获到实际 HTTP 响应")
    response = call["response"]
    result = response.get("result") if isinstance(response, dict) else None
    rows = result.get("data") if isinstance(result, dict) else None
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise RuntimeError(f"{name}: 上游响应不含可保存的原始记录")

    sample = {
        "query": asdict(query),
        "resolved_date": resolved_date,
        **_response_record(call),
    }
    if date_lookup is not None:
        sample["date_lookup"] = date_lookup
    return sample, chunk.items[0]


def _response_record(call: dict[str, Any]) -> dict[str, Any]:
    payload = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )
    return {
        "captured_at": call["captured_at"],
        "request": {"url": call["url"], "params": call["params"]},
        "response": call["response"],
        "response_sha256": hashlib.sha256(payload).hexdigest(),
    }


def capture_samples(
    names: set[str] | None = None, settings: Settings | None = None
) -> dict[str, Any]:
    client = _CapturingClient(_build_client(settings or Settings.from_env()))
    source = EastMoneySource(client)
    samples: dict[str, Any] = {}
    try:
        specifications = (
            (
                "valuation",
                StockValuationQuery(code="300766"),
                registry.stock_valuation_request,
            ),
            (
                "valuation_bounded",
                StockValuationQuery(code="300766", start_date="20261130", end_date="20261204"),
                registry.stock_valuation_request,
            ),
            (
                "dividend_report",
                StockDividendQuery(dataset="report", report_date="20251231"),
                registry.stock_dividend_request,
            ),
            (
                "dividend_detail",
                StockDividendQuery(dataset="detail", code="600000"),
                registry.stock_dividend_request,
            ),
            ("repurchase", StockRepurchaseQuery(), registry.stock_repurchase_request),
            (
                "repurchase_filtered",
                StockRepurchaseQuery(
                    code="605060", start_date="20261205", end_date="20261205", progress="004"
                ),
                registry.stock_repurchase_request,
            ),
            (
                "restricted_summary",
                StockRestrictedReleaseQuery(dataset="summary"),
                registry.stock_restricted_release_request,
            ),
            (
                "restricted_detail",
                StockRestrictedReleaseQuery(dataset="detail"),
                registry.stock_restricted_release_request,
            ),
            (
                "restricted_queue",
                StockRestrictedReleaseQuery(dataset="queue", code="600000"),
                registry.stock_restricted_release_request,
            ),
            (
                "suspension",
                StockSuspensionQuery(date="20261202"),
                registry.stock_suspension_request,
            ),
            (
                "block_trade_detail",
                BlockTradeDetailQuery(code="600000"),
                registry.block_trade_detail_request,
            ),
        )

        specifications = (
            *specifications,
            *(
                (
                    f"block_trade_{kind}",
                    BlockTradeDetailQuery(security_type=kind, code=code),
                    registry.block_trade_detail_request,
                )
                for kind, code in (("bshare", "900905"), ("fund", "159352"), ("bond", "123088"))
            ),
        )
        known = {name for name, _, _ in specifications} | {"restricted_stockholders"}
        if names is not None and names - known:
            raise ValueError(f"未知案例：{', '.join(sorted(names - known))}")
        queue_item = None
        for name, query, build_request in specifications:
            if (
                names is not None
                and name not in names
                and not (name == "restricted_queue" and "restricted_stockholders" in names)
            ):
                continue
            sample, item = _capture(source, name, build_request(query), query)
            samples[name] = sample
            if name == "restricted_queue":
                queue_item = item

        if names is None or "restricted_stockholders" in names:
            if queue_item is None:
                raise RuntimeError("restricted_queue: 缺少股东明细查询所需批次")
            queue_date = queue_item.as_dict().get("free_date")
            if not isinstance(queue_date, str) or not queue_date:
                raise RuntimeError("restricted_queue: 返回行没有解禁日期")

            holder_query = StockRestrictedReleaseQuery(
                dataset="stockholders", code="600000", free_date=queue_date.replace("-", "")
            )
            holder_request = registry.stock_restricted_release_request(holder_query)
            samples["restricted_stockholders"], _ = _capture(
                source, "restricted_stockholders", holder_request, holder_query
            )
    finally:
        client._client.close()

    if names is not None:
        samples = {name: sample for name, sample in samples.items() if name in names}
    captured_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "_provenance": {
            "captured_at": captured_at,
            "source": "EastMoney Data Center",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_live_interface_samples.py",
            "sample_rule": "Each response is a parsed upstream payload captured live with pageSize=2; response bodies are retained unchanged.",
        },
        **samples,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="write fresh live samples to tests/fixtures/eastmoney/corporate_actions.json",
    )
    parser.add_argument("--only", nargs="+", help="仅刷新指定案例，其他已采集响应保持原样")
    parser.add_argument("--direct", action="store_true", help="仅用直连，不提取或使用付费代理")
    args = parser.parse_args()
    if not args.write:
        parser.error("在线抓取会访问东财；确认后请显式传入 --write")

    names = set(args.only) if args.only else None
    settings = (
        Settings(proxy_api="", proxy_enabled=False, proxy_mode="never") if args.direct else None
    )
    samples = capture_samples(names, settings)
    if names is not None:
        existing = json.loads(_FIXTURE.read_text(encoding="utf-8"))
        existing.update({name: sample for name, sample in samples.items() if name != "_provenance"})
        samples = existing
    _FIXTURE.write_text(json.dumps(samples, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"已写入 {len(names) if names else len(samples) - 1} 组在线样例：{_FIXTURE.relative_to(_ROOT)}"
    )
    print("各案例的采集时间和默认日期查找响应已保存在样本中。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
