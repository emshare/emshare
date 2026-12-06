"""公司行动隐藏问题：官网字段与真实控制响应的明确期望值回归。"""

from __future__ import annotations

import gzip
import hashlib
import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

import em
from em.application import market_data, registry
from em.channels.eastmoney.source import EastMoneySource
from em.domain.queries import StockRepurchaseQuery, StockRestrictedReleaseQuery, StockValuationQuery

_DATA = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures/eastmoney/corporate_actions_audit.json"
    ).read_text(encoding="utf-8")
)
_CALLS = {call["name"]: call for call in _DATA["calls"]}
_FIXES = json.loads(
    gzip.decompress(
        (
            Path(__file__).resolve().parents[1]
            / "fixtures/eastmoney/corporate_actions_fixes.json.gz"
        ).read_bytes()
    )
)
_FIXED_CALLS = {call["name"]: call for call in _FIXES["calls"]}


class ReplayClient:
    def __init__(self, call):
        self.call = call
        self.used = False

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        assert not self.used
        assert {"url": url, "params": params} == self.call["request"]
        self.used = True
        text = json.dumps(self.call["response"], ensure_ascii=False)
        if validator is not None:
            assert validator(text)
        return text

    def available_proxies(self, host):
        return 0


def test_audit_keeps_live_provenance_and_response_hashes() -> None:
    assert _DATA["_provenance"]["transport"] == "emshare HttpClient"
    for call in _DATA["calls"]:
        assert datetime.fromisoformat(call["captured_at"]).tzinfo is not None
        raw = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode()
        assert hashlib.sha256(raw).hexdigest() == call["response_sha256"]
    script = _CALLS["restricted_script"]["response"]
    assert '"cyb": "399006"' in script and '"sza": "399001"' in script
    script = _CALLS["repurchase_official_script"]["response"]
    assert "getValRegion(item.REPURAMOUNTLOWER, item.REPURAMOUNTLIMIT" in script
    assert "REPURSTARTDATE:" in script and "UPD:" in script


@pytest.mark.parametrize(
    "market,code,total,companies,price,change",
    [
        ("全部股票", "000300", 24, 7, 4005.79, -1.33),
        ("沪市A股", "000001", 19, 3, 3618.69, -1.24),
        ("科创板", "000688", 13, 1, 1361.08, -1.6),
        ("深市A股", "399001", 21, 3, 10701.06, -3.03),
        ("创业板", "399006", 15, 2, 2354.09, -4.48),
        ("京市A股", "999999", 12, 1, None, None),
    ],
)
def test_all_restricted_release_markets_have_their_own_data_and_index(
    monkeypatch, market, code, total, companies, price, change
) -> None:
    query = StockRestrictedReleaseQuery(
        dataset="summary", market=market, start_date="20261101", end_date="20261204"
    )
    call = _CALLS["restricted_corrected_" + market]
    client = ReplayClient(call)
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    page = em.stock_restricted_release_em(query)
    assert client.used
    assert page.total == len(page.items) == total
    values = page.items[0].as_dict()
    assert values["company_count"] == companies
    assert values["index_price"] == price and values["index_change_pct"] == change
    assert "csi_300" not in page.fields, "不能把每个市场的指数都命名为沪深300"
    assert all(row["INDEX_CODE"] == code for row in call["response"]["result"]["data"])
    assert all("2026-11-01" <= item.as_dict()["free_date"] <= "2026-12-04" for item in page.items)
    client = ReplayClient(call)
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    frame = em.df_stock_restricted_release_em(query)
    assert client.used
    assert "对应指数点位" in frame.columns and "对应指数涨跌幅" in frame.columns
    if price is None:
        assert pd.isna(frame.iloc[0]["对应指数点位"])
    else:
        assert frame.iloc[0]["对应指数点位"] == price


@pytest.mark.parametrize(
    "progress,code,minimum,maximum,start,actual,label",
    [
        ("001", "688797", 80_000_000, 120_000_000, None, None, "董事会预案"),
        ("004", "605060", 25_000_000, 50_000_000, "2026-12-01", 5_014_100, "实施中"),
        ("006", "603306", 60_000_000, 120_000_000, "2026-11-02", 119_984_135, "完成实施"),
    ],
)
def test_repurchase_keeps_planned_amount_and_start_date_separate_from_actuals(
    progress, code, minimum, maximum, start, actual, label
) -> None:
    request = replace(
        registry.stock_repurchase_request(StockRepurchaseQuery()),
        filter=f'(REPURPROGRESS="{progress}")',
        page_size=2,
    )
    client = ReplayClient(_FIXED_CALLS["repurchase_status_" + progress])
    chunk = EastMoneySource(client).fetch_report_page(request)
    item = chunk.items[0].as_dict()
    assert client.used
    assert item["code"] == code
    assert item["planned_amount_min"] == minimum and item["planned_amount_max"] == maximum
    assert item["start_date"] == start
    assert item["repurchased_amount"] == actual and item["progress"] == label
    assert item["latest_notice_date"] == "2026-12-05"
    raw = _CALLS["repurchase_all_" + progress]["response"]["result"]["data"][0]
    assert request.mapper(raw).as_dict() == item
    if progress == "004":
        assert raw["JEXX"] == raw["JESX"] == 5_014_100
        assert raw["DIM_TRADEDATE"] == "2026-12-02 00:00:00"
        assert minimum != actual and maximum != actual
        assert (
            item["repurchased_price_min"]
            <= actual / item["repurchased_shares"]
            <= item["repurchased_price_max"]
        )
    if progress == "001":
        assert raw["DIM_TRADEDATE"] == "2026-12-04 00:00:00" and raw["REPURSTARTDATE"] is None


@pytest.mark.parametrize(
    "code,close,shares,market_cap",
    [
        ("000001", 12.19, 19_405_918_198, 236_558_142_833.62),
        ("600519", 1513, 1_250_081_601, 1_891_373_462_313),
    ],
)
def test_valuation_price_shares_and_market_value_have_consistent_units(
    code, close, shares, market_cap
) -> None:
    request = registry.stock_valuation_request(StockValuationQuery(code=code))
    call = _CALLS["valuation_" + code]
    assert replace(request, page_size=2).params() == call["request"]["params"]
    raw = call["response"]["result"]["data"][0]
    assert raw["SECURITY_CODE"] == code
    values = request.mapper(raw).as_dict()
    assert values["close"] == close and values["total_shares"] == shares
    assert values["market_cap"] == market_cap
    assert values["market_cap"] == pytest.approx(close * shares, abs=0.01)
