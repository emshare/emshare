"""采集发行与公司事件接口的真实首页响应，供文档样例与回放测试使用。"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.application.market_data import _build_client
from em.channels.eastmoney.ashare_company_events.stock_company_event.stock_company_event_em import (
    stock_company_event_request,
)
from em.channels.eastmoney.ashare_issuance.stock_issuance.stock_issuance_em import (
    ApplyMergeRequest,
    stock_issuance_request,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.source import EastMoneySource
from em.core.settings import Settings
from em.domain.queries import StockCompanyEventQuery, StockIssuanceQuery

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_DIR = _ROOT / "tests/fixtures/eastmoney"

_CASES = {
    "issuance_apply": StockIssuanceQuery(dataset="apply"),
    "issuance_apply_bj": StockIssuanceQuery(dataset="apply", market="bj"),
    "issuance_declare": StockIssuanceQuery(dataset="declare"),
    "issuance_review": StockIssuanceQuery(dataset="review"),
    "issuance_tutor": StockIssuanceQuery(dataset="tutor"),
    "issuance_register": StockIssuanceQuery(dataset="register"),
    "issuance_qualified": StockIssuanceQuery(dataset="qualified"),
    "issuance_allotment": StockIssuanceQuery(dataset="allotment"),
    "issuance_seasoned_issue": StockIssuanceQuery(dataset="seasoned_issue"),
    "event_calendar": StockCompanyEventQuery(dataset="calendar", date="20261210"),
    "event_contract": StockCompanyEventQuery(
        dataset="major_contract", start_date="20261201", end_date="20261211"
    ),
    "event_broker_monthly": StockCompanyEventQuery(dataset="broker_monthly", date="20200731"),
}


def _request(name: str, query: Any):
    if name.startswith("issuance_"):
        return stock_issuance_request(query)
    return stock_company_event_request(query)


def _call_payload(call: dict[str, Any]) -> dict[str, Any]:
    payload = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )
    return {
        "request": {"url": call["url"], "params": call["params"]},
        "response": call["response"],
        "response_sha256": hashlib.sha256(payload).hexdigest(),
    }


def _record(query: Any, call: dict[str, Any]) -> dict[str, Any]:
    return {"query": asdict(query), **_call_payload(call)}


def capture(names: set[str], output: Path, direct: bool) -> dict[str, Any]:
    settings = Settings(proxy_api="", proxy_enabled=False, proxy_mode="never") if direct else None
    client = _CapturingClient(_build_client(settings or Settings.from_env(), isolated=True))
    source = EastMoneySource(client)
    captured: dict[str, Any] = {}
    captured_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    try:
        for name, query in _CASES.items():
            if names and name not in names:
                continue
            request = _request(name, query)
            secondary = None
            if isinstance(request, ApplyMergeRequest):
                if request.primary_is_bj:
                    secondary = replace(request.secondary, page_size=2)
                request = request.primary
            request = replace(request, page_size=2)
            chunk = source.fetch_report_page(request)
            if not chunk.items:
                raise RuntimeError(f"{name}: 上游响应为空，拒绝写入样例")
            call = client.last_call
            if call is None:
                raise RuntimeError(f"{name}: 没有捕获到实际请求")
            record = _record(query, call)
            if secondary is not None:
                merge_chunk = source.fetch_report_page(secondary)
                if not merge_chunk.items:
                    raise RuntimeError(f"{name}: 合并报表响应为空，拒绝写入样例")
                merge_call = client.last_call
                if merge_call is None:
                    raise RuntimeError(f"{name}: 没有捕获到合并报表请求")
                record["merge"] = _call_payload(merge_call)
            captured[name] = record
            print(f"{name}: total={chunk.total} rows={len(chunk.items)}")
    finally:
        client.close()
    return {
        "_provenance": {
            "source": "EastMoney Data Center",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_live_issuance_event_samples.py",
            "captured_at": captured_at,
            "sample_rule": "Actual upstream response captured live from the first page with pageSize=2; retained in original field order.",
        },
        **captured,
    }


class _CapturingClient:
    """包装正式客户端，保存最后一次请求 URL/参数与解析后的响应。"""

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

    def close(self) -> None:
        self._client.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="写入固定 fixture")
    parser.add_argument("--only", nargs="+", choices=tuple(_CASES), help="只采集指定案例")
    parser.add_argument("--direct", action="store_true", help="强制直连，不走代理")
    parser.add_argument(
        "--output",
        type=Path,
        default=_FIXTURE_DIR / "stock_issuance_events.json",
        help="输出文件（默认 stock_issuance_events.json）",
    )
    args = parser.parse_args()
    data = capture(set(args.only or ()), args.output, args.direct)
    if not args.write:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
