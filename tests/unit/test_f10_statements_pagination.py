"""F10 三表与股本结构的真实分页回放和边界测试。"""

from __future__ import annotations

import gzip
import hashlib
import json
import logging
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from em.application import market_data
from em.application.reports import fetch_data_records
from em.channels.eastmoney.ashare_financial_statements.f10_statement import (
    TABLE_FIELDS,
    legacy_cashflow_data_request,
    statement_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_share_structure.stock_share_structure_em import (
    stock_share_structure_request,
)
from em.core.errors import IncompleteReportError, InvalidContentError
from em.domain.queries import StockBalanceSheetQuery, StockShareStructureQuery

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/f10_pagination.json.gz"
with gzip.open(FIXTURE, "rt", encoding="utf-8") as stream:
    CASES: dict[str, Any] = json.load(stream)["cases"]


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()
    ).hexdigest()


class ReplayClient:
    """按真实请求参数回放 fixture 中的分页响应。"""

    def __init__(self, pages: list[dict[str, Any]]) -> None:
        self.pages = {(page["url"].split("?")[0], _digest(page["params"])): page for page in pages}
        self.requests: list[dict[str, Any]] = []

    def get_text(self, url, params, _headers, validator=None, *, read_timeout=None) -> str:
        record = self.pages[(url, _digest(params))]
        self.requests.append(dict(params))
        body = record["response_text"]
        assert hashlib.sha256(body.encode()).hexdigest() == record["response_sha256"]
        if validator is not None:
            assert validator(body)
        return body

    def available_proxies(self, _host: str) -> int:
        return 0


class FixedClient:
    """每次返回同一份响应，用于构造分页漂移和异常响应。"""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.body = json.dumps(payload, ensure_ascii=False)
        self.calls = 0

    def get_text(self, _url, _params, _headers, validator=None, *, read_timeout=None) -> str:
        self.calls += 1
        if validator is not None:
            assert validator(self.body)
        return self.body

    def available_proxies(self, _host: str) -> int:
        return 0


def _balance_request(start: str = "20250101", end: str = "20261231"):
    return replace(
        statement_request("balance", "report", "600519", "sh", "general", start, end),
        page_size=2,
    )


def test_balance_sheet_full_pagination_replay() -> None:
    client = ReplayClient(CASES["balance_report"]["pages"])
    page = fetch_data_records(client, _balance_request())
    assert page.total == len(page.items) == 7
    assert page.fields == TABLE_FIELDS["balance"]
    rows = [item.as_dict() for item in page.items]
    assert [row["REPORT_DATE"] for row in rows] == [
        "2026-09-30",
        "2026-06-30",
        "2026-03-31",
        "2025-12-31",
        "2025-09-30",
        "2025-06-30",
        "2025-03-31",
    ]
    assert {row["SECUCODE"] for row in rows} == {"600519.SH"}
    assert all(row["TOTAL_ASSETS"] and row["TOTAL_ASSETS"] > 0 for row in rows)
    assert sorted(int(call["pageNumber"]) for call in client.requests) == [1, 2, 3, 4]


def test_share_structure_full_pagination_replay() -> None:
    client = ReplayClient(CASES["share_structure"]["pages"])
    request = replace(
        stock_share_structure_request(StockShareStructureQuery(code="603392")), page_size=2
    )
    page = fetch_data_records(client, request)
    assert page.total == len(page.items) == 13
    rows = [item.as_dict() for item in page.items]
    dates = [row["change_date"] for row in rows]
    assert dates == sorted(dates, reverse=True)
    assert len(set(dates)) == 13
    assert rows[0]["total_shares"] and rows[0]["total_shares"] > 0
    assert sorted(int(call["pageNumber"]) for call in client.requests) == list(range(1, 8))


def test_empty_result_returns_empty_page() -> None:
    client = ReplayClient(CASES["empty"]["pages"])
    request = replace(
        statement_request("balance", "report", "999999", "sh", "general", "20250101", "20261231"),
        page_size=2,
    )
    page = fetch_data_records(client, request)
    assert page.total == 0
    assert page.items == ()
    assert len(client.requests) == 1


def test_single_page_replay() -> None:
    client = ReplayClient(CASES["single"]["pages"])
    page = fetch_data_records(client, _balance_request("20260930", "20260930"))
    assert page.total == len(page.items) == 1
    assert page.items[0].as_dict()["REPORT_DATE"] == "2026-09-30"
    assert len(client.requests) == 1


def test_auto_company_type_probes_only_first_page() -> None:
    client = ReplayClient(CASES["auto_probe"]["pages"])
    query = StockBalanceSheetQuery(code="600036")
    assert market_data._resolve_company_type(client, query) == "bank"
    assert len(client.requests) == 1
    request = statement_request("balance", "report", "600036", "sh", "bank")
    assert request.report == "RPT_F10_FINANCE_BBALANCE"


def test_pagination_drift_raises_incomplete_report() -> None:
    row = {"SECUCODE": "600519.SH", "REPORT_DATE": "2026-09-30 00:00:00"}
    client = FixedClient({"code": 0, "result": {"pages": 2, "count": 2, "data": [row]}})
    with pytest.raises(IncompleteReportError, match="记录身份重复"):
        fetch_data_records(client, _balance_request())


def test_missing_identity_column_rejected() -> None:
    row = {"SECUCODE": "600519.SH"}
    client = FixedClient({"code": 0, "result": {"pages": 1, "count": 1, "data": [row]}})
    with pytest.raises(InvalidContentError, match="缺少记录身份列"):
        fetch_data_records(client, _balance_request())


def test_unknown_field_ignored(caplog) -> None:
    row = {
        "SECUCODE": "600519.SH",
        "REPORT_DATE": "2026-09-30 00:00:00",
        "NEW_FIELD": 1,
    }
    client = FixedClient({"code": 0, "result": {"pages": 1, "count": 1, "data": [row]}})
    with caplog.at_level(logging.WARNING):
        page = fetch_data_records(client, _balance_request())
    assert "NEW_FIELD" in caplog.text
    assert len(page.items) == 1
    assert "NEW_FIELD" not in page.items[0].as_dict()


def test_legacy_cashflow_batch_size_boundaries() -> None:
    with pytest.raises(ValueError, match="1 到 5"):
        legacy_cashflow_data_request("600519", "sh", "general", ())
    with pytest.raises(ValueError, match="1 到 5"):
        legacy_cashflow_data_request(
            "600519", "sh", "general", tuple(f"2026-{month:02d}-30" for month in range(1, 7))
        )


def test_share_structure_rejects_invalid_code_and_market() -> None:
    with pytest.raises(ValueError, match="code"):
        stock_share_structure_request(StockShareStructureQuery(code="60339"))
    with pytest.raises(ValueError, match="market"):
        stock_share_structure_request(StockShareStructureQuery(market="us"))


def test_statement_request_rejects_invalid_arguments() -> None:
    with pytest.raises(ValueError, match="statement"):
        statement_request("equity", "report", "600519", "sh", "general")
    with pytest.raises(ValueError, match="market"):
        statement_request("balance", "report", "600519", "us", "general")
    with pytest.raises(ValueError, match="start_date"):
        statement_request("balance", "report", "600519", "sh", "general", 20250101)
