"""采集账户、沪深港通、逐笔、筹码与盘前分时的真实上游响应。

数据中心账户报表写入 ``stock_account_margin.json``（文档样例格式）；
行情类接口写入纯响应 fixture，并在 ``stock_p2_market_capture.json`` 保留请求、
采集时间与响应哈希。所有请求都经过项目正式 ``HttpClient`` 与请求构造器。
"""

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
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_market.stock_account.stock_account_em import (
    stock_account_request,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_data.shareholder_data_em import (
    shareholder_request,
)
from em.channels.eastmoney.mapping import parse_jsonp
from em.channels.eastmoney.source import EastMoneySource
from em.core.settings import Settings
from em.domain.queries import (
    ChipDistributionQuery,
    HsgtFundMinQuery,
    HsgtHkSpotQuery,
    IntradayQuery,
    PreMinTrendQuery,
    ShareholderQuery,
    StockAccountQuery,
)

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_DIR = _ROOT / "tests/fixtures/eastmoney"
_ACCOUNT_OUTPUT = _FIXTURE_DIR / "stock_account_margin.json"

_ACCOUNT_CASES = {
    "account_stock": StockAccountQuery(dataset="stock_account"),
    "account_margin": StockAccountQuery(dataset="margin_account"),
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


def _digest(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"written {path}")


def _capture_account(client: _CapturingClient, source: EastMoneySource, names: set[str]):
    captured: dict[str, Any] = {}
    captured_at = _now()
    for name, query in _ACCOUNT_CASES.items():
        if names and name not in names:
            continue
        chunk = source.fetch_report_page(replace(stock_account_request(query), page_size=2))
        if not chunk.items:
            raise RuntimeError(f"{name}: 上游响应为空，拒绝写入样例")
        call = client.last_call
        if call is None:
            raise RuntimeError(f"{name}: 没有捕获到实际请求")
        captured[name] = {
            "query": asdict(query),
            "request": {"url": call["url"], "params": call["params"]},
            "response": call["response"],
            "response_sha256": _digest(call["response"]),
        }
        print(f"{name}: total={chunk.total} rows={len(chunk.items)}")
    return {
        "_provenance": {
            "source": "EastMoney Data Center",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_live_p2_market_samples.py",
            "captured_at": captured_at,
            "sample_rule": "Actual upstream response captured live from the first page with "
            "pageSize=2; retained in original field order.",
        },
        **captured,
    }


def _capture_report(
    client: _CapturingClient,
    source: EastMoneySource,
    query: Any,
    builder,
    label: str,
    path: str,
) -> None:
    chunk = source.fetch_report_page(replace(builder(query), page_size=2))
    if not chunk.items:
        raise RuntimeError(f"{label}: 上游响应为空，拒绝写入样例")
    call = client.last_call
    if call is None:
        raise RuntimeError(f"{label}: 没有捕获到实际请求")
    payload = {
        "_provenance": {
            "source": "EastMoney Data Center",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_live_p2_market_samples.py",
            "captured_at": _now(),
            "sample_rule": "Actual upstream response captured live from the first page with "
            "pageSize=2; retained in original field order.",
        },
        label: {
            "query": asdict(query),
            "request": {"url": call["url"], "params": call["params"]},
            "response": call["response"],
            "response_sha256": _digest(call["response"]),
        },
    }
    _write_json(_FIXTURE_DIR / path, payload)
    print(f"{label}: total={chunk.total} rows={len(chunk.items)}")


def _capture_raw(
    client: _CapturingClient,
    label: str,
    path: str,
    query: Any,
    fetch,
) -> None:
    fetch()
    call = client.last_call
    if call is None or not isinstance(call["response"], dict):
        raise RuntimeError(f"{label}: 没有捕获到有效响应")
    payload = {
        "_provenance": {
            "source": "EastMoney Data Center",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_live_p2_market_samples.py",
            "captured_at": _now(),
            "sample_rule": "Actual upstream response captured live; full response and request retained.",
        },
        label: {
            "query": asdict(query),
            "request": {"url": call["url"], "params": call["params"]},
            "response": call["response"],
            "response_sha256": _digest(call["response"]),
        },
    }
    _write_json(_FIXTURE_DIR / path, payload)


def _capture_spot(client: _CapturingClient, source: EastMoneySource) -> None:
    query = HsgtHkSpotQuery()
    pages: list[dict[str, Any]] = []
    total = 0
    page_number = 1
    while True:
        chunk = source.fetch_hk_stock_list(
            registry.stock_hsgt_sh_hk_spot_request(query, page=page_number)
        )
        total = chunk.total
        call = client.last_call
        if call is None or not isinstance(call["response"], dict):
            raise RuntimeError("hsgt_hk_spot: 没有捕获到有效响应")
        pages.append(
            {
                "request": {"url": call["url"], "params": call["params"]},
                "response": call["response"],
                "response_sha256": _digest(call["response"]),
            }
        )
        if page_number * config.HSGT_HK_SPOT_PAGE_SIZE >= total:
            break
        page_number += 1
    payload = {
        "_provenance": {
            "source": "EastMoney Data Center",
            "transport": "emshare HttpClient and EastMoneySource",
            "capture_tool": "tools/capture_live_p2_market_samples.py",
            "captured_at": _now(),
            "sample_rule": "Actual upstream responses captured live for every page.",
        },
        "hsgt_hk_spot": {
            "query": asdict(query),
            "request": pages[0]["request"],
            "response": pages[0]["response"],
            "response_sha256": _digest(pages[0]["response"]),
            "pages": pages,
        },
    }
    _write_json(_FIXTURE_DIR / "stock_hsgt_hk_spot.json", payload)
    print(f"hsgt_hk_spot: total={total} pages={len(pages)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="写入固定 fixture")
    parser.add_argument("--only", nargs="+", help="只采集指定案例")
    parser.add_argument("--direct", action="store_true", help="强制直连，不走代理")
    args = parser.parse_args()
    names = set(args.only or ())
    settings = (
        Settings(proxy_api="", proxy_enabled=False, proxy_mode="never")
        if args.direct
        else Settings.from_env()
    )
    client = _CapturingClient(_build_client(settings, isolated=True))
    source = EastMoneySource(client)
    fund_min_query = HsgtFundMinQuery(market="south")
    cyq_query = ChipDistributionQuery(code="000001")
    pre_min_query = PreMinTrendQuery()
    try:
        account = _capture_account(client, source, names)
        if args.write and (not names or {"account_stock", "account_margin"} & names):
            _write_json(_ACCOUNT_OUTPUT, account)
        if not names or "hsgt_fund_min" in names:
            _capture_raw(
                client,
                "south",
                "stock_hsgt_fund_min.json",
                fund_min_query,
                lambda: source.fetch_hsgt_fund_min(
                    registry.stock_hsgt_fund_min_request(fund_min_query)
                ),
            )
        if not names or "shareholder_history" in names:
            _capture_report(
                client,
                source,
                ShareholderQuery(dataset="count_history", code="002631"),
                shareholder_request,
                "count_history",
                "stock_shareholder_history.json",
            )
        if not names or "hsgt_hk_spot" in names:
            _capture_spot(client, source)
        if not names or "intraday" in names:
            _capture_raw(
                client,
                "intraday",
                "stock_intraday_ticks.json",
                IntradayQuery(),
                lambda: source.fetch_intraday(registry.stock_intraday_request(IntradayQuery())),
            )
        if not names or "cyq" in names:
            _capture_raw(
                client,
                "cyq",
                "stock_cyq_kline.json",
                cyq_query,
                lambda: source.fetch_kline(registry.stock_cyq_request(cyq_query)),
            )
        if not names or "pre_min" in names:
            _capture_raw(
                client,
                "pre_min",
                "stock_pre_min_trends.json",
                pre_min_query,
                lambda: source.fetch_trends(
                    registry.stock_zh_a_hist_pre_min_request(pre_min_query)
                ),
            )
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
