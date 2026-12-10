"""通过正式公开入口采集资金流排行响应。

每次写入新的证据文件（含失败记录），不覆盖原始探测样本；
使用 --full 采集全部排行页与全部大盘历史。
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

import em
from em.application.market_data import _build_client
from em.core.settings import Settings
from em.domain.queries import (
    BoardFundFlowComponentQuery,
    BoardFundFlowRankQuery,
    IndexFundFlowQuery,
    StockFundFlowRankQuery,
    StockMainFundFlowQuery,
)

_ROOT = Path(__file__).resolve().parents[1]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class CapturingClient:
    """在网络边界上保留解码后的精确响应文本。"""

    def __init__(self, client: Any) -> None:
        self.client = client
        self.calls: list[dict[str, Any]] = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        call: dict[str, Any] = {
            "captured_at": _now(),
            "request": {"url": url, "params": dict(params)},
        }
        try:
            body = self.client.get_text(url, params, headers, validator, read_timeout=read_timeout)
        except Exception as exc:
            # Transport errors can include configured proxy URLs. Persist only
            # the type, never credential-bearing exception text.
            call.update(success=False, error_type=type(exc).__name__)
            self.calls.append(call)
            raise
        call.update(
            success=True,
            response_text=body,
            response_sha256=hashlib.sha256(body.encode("utf-8")).hexdigest(),
        )
        self.calls.append(call)
        return body


def capture(
    full: bool,
    direct: bool,
    branches: bool,
    component_size: int = 100,
    only: set[str] | None = None,
    output: Path | None = None,
) -> dict[str, Any]:
    settings = (
        Settings(proxy_api="", proxy_enabled=False, proxy_mode="never")
        if direct
        else Settings.from_env()
    )
    underlying = _build_client(settings, isolated=True)
    client = CapturingClient(underlying)
    page = None if full else 1
    size = 100 if full else 2
    queries: list[tuple[str, Any]] = [
        ("stock_fund_flow_individual_rank_em", StockFundFlowRankQuery(page=page, size=size)),
        ("stock_fund_flow_main_em", StockMainFundFlowQuery(page=page, size=size)),
        ("index_fund_flow_em", IndexFundFlowQuery(limit=0 if full else 10)),
        ("board_fund_flow_rank_em", BoardFundFlowRankQuery(page=page, size=size)),
        (
            "board_fund_flow_component_em",
            BoardFundFlowComponentQuery(page=page, size=component_size if full else 2),
        ),
    ]
    if branches:
        queries.extend(
            ("stock_fund_flow_individual_rank_em", StockFundFlowRankQuery(indicator, 1, 2))
            for indicator in ("3日", "5日", "10日")
        )
        queries.extend(
            (
                "board_fund_flow_rank_em",
                BoardFundFlowRankQuery(indicator, sector, 1, 2),
            )
            for sector in ("行业资金流", "概念资金流", "地域资金流")
            for indicator in ("今日", "5日", "10日")
            if (sector, indicator) != ("行业资金流", "今日")
        )
        queries.extend(
            (
                "board_fund_flow_component_em",
                BoardFundFlowComponentQuery("BK1034", indicator, 1, 2),
            )
            for indicator in ("5日", "10日")
        )
        queries.append(("stock_fund_flow_main_em", StockMainFundFlowQuery("沪深A股", 1, 2)))
    if only:
        queries = [(endpoint, query) for endpoint, query in queries if endpoint in only]
    evidence: dict[str, Any] = {
        "captured_at": _now(),
        "source": "EastMoney push2 / push2his",
        "transport": "emshare HttpClient and formal public funding-flow endpoints",
        "cases": [],
    }

    def persist() -> None:
        if output is not None:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(
                json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )

    try:
        with patch("em.application.market_data._build_client", return_value=client):
            for endpoint, query in queries:
                start = len(client.calls)
                result: dict[str, Any] = {"endpoint": endpoint, "query": asdict(query)}
                try:
                    records = getattr(em, endpoint)(query, settings)
                    result.update(success=True, total=records.total, count=len(records.items))
                except Exception as exc:
                    result.update(success=False, error_type=type(exc).__name__)
                result["calls"] = client.calls[start:]
                evidence["cases"].append(result)
                persist()
                print(endpoint, result["success"], result.get("count", result.get("error_type")))
    finally:
        underlying.close()
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--branches", action="store_true")
    parser.add_argument("--direct", action="store_true")
    parser.add_argument(
        "--component-size",
        type=int,
        default=100,
        help="--full 时板块成分股页长，1-100；默认 100",
    )
    parser.add_argument("--only", help="只采集指定接口，逗号分隔")
    parser.add_argument(
        "--output",
        type=Path,
        default=_ROOT / "tests/fixtures/eastmoney/fund_flow_rankings_validation.json",
    )
    args = parser.parse_args()
    if not args.write:
        parser.error("采集和写入证据需要显式传入 --write")
    if args.output.exists():
        parser.error("目标文件已存在；请指定新的 --output 保留历史证据")
    if not 1 <= args.component_size <= 100:
        parser.error("--component-size 必须在 1 到 100 之间")
    known = {
        "stock_fund_flow_individual_rank_em",
        "stock_fund_flow_main_em",
        "index_fund_flow_em",
        "board_fund_flow_rank_em",
        "board_fund_flow_component_em",
    }
    only = {item.strip() for item in args.only.split(",") if item.strip()} if args.only else None
    if only:
        unknown = only - known
        if unknown:
            parser.error(f"未知接口：{', '.join(sorted(unknown))}")
    evidence = capture(
        args.full,
        args.direct,
        args.branches,
        component_size=args.component_size,
        only=only,
        output=args.output,
    )
    args.output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
