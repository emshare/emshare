"""真实公开入口完整取数证据回放，覆盖金融行业、跨页、日期与空结果。"""

import gzip
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from threading import Lock
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from em import df_stock_financial_indicator_em, stock_financial_indicator_em
from em.application import market_data
from em.application.dataframe import STOCK_FINANCIAL_INDICATOR_COLUMNS_ZH
from em.application.registry import FINANCIAL_INDICATOR_SCHEMAS
from em.channels.eastmoney.ashare_financial_statements.stock_financial_indicator import (
    stock_financial_indicator_em as indicator_channel,
)
from em.core.settings import Settings
from em.domain.queries import StockFinancialIndicatorQuery

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"
with gzip.open(_FIXTURES / "financial_indicators_validation.json.gz", "rt", encoding="utf-8") as f:
    _EVIDENCE = json.load(f)


class _ReplayClient:
    def __init__(self, calls: list[dict]) -> None:
        self.calls = {
            (call["request"]["url"], json.dumps(call["request"]["params"], sort_keys=True)): call
            for call in calls
        }
        self.sent: list[tuple[str, str]] = []
        self.lock = Lock()
        assert len(self.calls) == len(calls)

    def available_proxies(self, host: str) -> int:
        return 0

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None) -> str:
        key = (url, json.dumps(params, sort_keys=True))
        with self.lock:
            assert key not in self.sent
            self.sent.append(key)
        call = self.calls[key]
        body = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":"))
        assert hashlib.sha256(body.encode()).hexdigest() == call["response_sha256"]
        assert validator is not None and validator(body)
        return body


@pytest.mark.parametrize("case_name", list(_EVIDENCE["cases"]))
def test_complete_public_queries_from_live_evidence(case_name: str, monkeypatch) -> None:
    case = _EVIDENCE["cases"][case_name]
    query = StockFinancialIndicatorQuery(**case["query"])
    if case_name == "market_mismatch":
        # 旧行为是把这个错配请求发到上游并静默返回空页；现在本地直接拒绝。
        with pytest.raises(ValueError, match="属于 sz 市场"):
            stock_financial_indicator_em(query)
        return
    if query.start_date and not query.end_date:
        # 冻结“起始日至北京时间当天”的默认范围到原采集日，避免测试跨午夜漂移。
        original_date_span = indicator_channel.date_span
        captured_filter = case["calls"][0]["request"]["params"]["filter"]
        capture_end = re.search(r"REPORT_DATE<='(\d{4}-\d{2}-\d{2})'", captured_filter)
        assert capture_end is not None
        capture_day = datetime.fromisoformat(capture_end.group(1) + "T12:00:00+08:00").astimezone(
            ZoneInfo("Asia/Shanghai")
        )
        monkeypatch.setattr(
            indicator_channel,
            "date_span",
            lambda start, end: original_date_span(start, end, now=capture_day),
        )
    settings = Settings()
    clients: list[_ReplayClient] = []

    def build_client(actual_settings):
        assert actual_settings is settings
        client = _ReplayClient(case["calls"])
        clients.append(client)
        return client

    monkeypatch.setattr(market_data, "_build_client", build_client)
    page = stock_financial_indicator_em(query, settings)
    frame = df_stock_financial_indicator_em(query, settings)
    assert page.total == case["total"] == len(page.items) == len(frame)
    schema = FINANCIAL_INDICATOR_SCHEMAS[query.dataset]
    assert len(page.fields) == len(case["fields"])
    for call in case["calls"]:
        result = call["response"].get("result")
        for raw in (result or {}).get("data", ()):
            assert list(raw) == [field.source for field in schema]
    # 采集文件里的 fields 是当时尚未核实的领域名称；原始上游列和值保持不变，
    # 本轮经独立证据修正的名称由字段语义证据和专门回归守卫约束。
    assert page.fields == tuple(field.field for field in schema)
    assert list(frame.columns) == [STOCK_FINANCIAL_INDICATOR_COLUMNS_ZH[f] for f in page.fields]
    rows = [row.as_dict() for row in page.items]
    assert all(row["secucode"] == f"{query.code}.{query.market.upper()}" for row in rows)
    dates = [row["report_date"] for row in rows]
    assert dates == sorted(dates, reverse=True)
    assert (dates[0] if dates else None) == case["first_date"]
    assert (dates[-1] if dates else None) == case["last_date"]
    if query.start_date:
        assert all(date.replace("-", "") >= query.start_date for date in dates)
    if query.end_date:
        assert all(date.replace("-", "") <= query.end_date for date in dates)
    if query.end_date and not query.start_date:
        assert all(date.replace("-", "") == query.end_date for date in dates)

    # 对每个真实分页原始行逐字段重建期望值，确保公开查询没有丢行、错映射或改值。
    expected_rows = {}
    for call in case["calls"]:
        result = call["response"].get("result") or {}
        for raw in result.get("data", ()):
            identity = (raw["SECUCODE"], raw["REPORT_DATE"][:10])
            expected_rows[identity] = {
                field.field: field.convert(raw[field.source]) for field in schema
            }
    actual_rows = {(row["secucode"], row["report_date"]): row for row in rows}
    assert len(actual_rows) == len(rows) == len(expected_rows)
    assert actual_rows == expected_rows

    for index, row in enumerate(rows):
        for field in schema:
            value = row[field.field]
            displayed = frame.iloc[index][STOCK_FINANCIAL_INDICATOR_COLUMNS_ZH[field.field]]
            if value is None:
                assert pd.isna(displayed)
            else:
                assert displayed == value

    for client in clients:
        assert set(client.sent) == set(client.calls), "公开入口必须翻完所有已采集页"


def test_report_page_size_uses_the_working_live_limit() -> None:
    with gzip.open(
        _FIXTURES / "financial_indicators_pagination_probe.json.gz", "rt", encoding="utf-8"
    ) as file:
        evidence = json.load(file)
    probe = evidence["explicit_limit_probe"]
    assert probe["50"]["rows"] == 26
    assert probe["50"]["response"]["success"] is True
    # 100 条那次在采集器记录前被 validator 拒绝，保留的 last_call 是前一次 50 条，
    # 不能把它当作 100 条原始响应。证据文件如实保留这一采集限制。
    assert "pageSize=100" in evidence["capture_limitation"]
    assert "not admissible evidence" in evidence["capture_limitation"]
    bank = _EVIDENCE["cases"]["bank_report"]
    assert bank["total"] == 103
    assert {call["request"]["params"]["pageSize"] for call in bank["calls"]} == {"50"}
    assert {call["request"]["params"]["pageNumber"] for call in bank["calls"]} == {"1", "2", "3"}
