"""日期行为：真实请求响应经公开入口、正式分页、映射和 DataFrame 回放。"""

from __future__ import annotations

import hashlib
import importlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

import em
from em.application import market_data
from em.channels.eastmoney.datacenter import beijing_today
from em.domain.queries import StockRestrictedReleaseQuery, StockSuspensionQuery

_FIXTURE = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures/eastmoney/corporate_action_dates.json"
    ).read_text(encoding="utf-8")
)
_CALLS = {call["name"]: call for call in _FIXTURE["calls"]}
_MODULE_PREFIX = "em.channels.eastmoney.ashare_corporate_actions."


def _channel_module(name: str):
    return importlib.import_module(f"{_MODULE_PREFIX}{name.removesuffix('_em')}.{name}")


def _freeze_today(monkeypatch) -> None:
    for name in ("stock_suspension_em", "stock_restricted_release_em"):
        module = _channel_module(name)
        monkeypatch.setattr(module, "beijing_today", lambda: "2026-12-06")


class _ReplayClient:
    def __init__(self, calls):
        self.pending = list(calls)

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        expected = self.pending.pop(0)
        assert url == expected["request"]["url"]
        assert params == expected["request"]["params"]
        text = json.dumps(expected["response"], ensure_ascii=False)
        if validator:
            assert validator(text)
        return text

    def available_proxies(self, host):
        return 0


def _replay(monkeypatch, name):
    _freeze_today(monkeypatch)
    calls = [_CALLS[name + "_lookup"]] if name + "_lookup" in _CALLS else []
    client = _ReplayClient([*calls, _CALLS[name]])
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    return client


def test_date_evidence_retains_original_responses_and_hashes() -> None:
    for call in _FIXTURE["calls"]:
        assert datetime.fromisoformat(call["captured_at"]).tzinfo is not None
        assert call["request"]["url"].startswith("https://")
        payload = json.dumps(call["response"], ensure_ascii=False, separators=(",", ":")).encode()
        assert hashlib.sha256(payload).hexdigest() == call["response_sha256"]
    assert "RPT_SUSPEND_DATE" in _CALLS["suspension_script"]["response"]
    assert "(DATETIME='" in _CALLS["suspension_script"]["response"]
    assert _CALLS["suspension_legacy_default_lookup"]["response"]["code"] == 9501
    for name in ("legacy_20261202", "legacy_20240102"):
        assert _CALLS[name]["response"]["result"]["data"][0]["SUSPEND_START_DATE"] == (
            "2026-12-07 00:00:00"
        )
    for dataset in ("summary", "detail"):
        assert _CALLS[dataset + "_unbounded_latest"]["response"]["result"]["data"][0] == {
            "FREE_DATE": "2035-10-29 00:00:00"
        }


@pytest.mark.parametrize(
    "case,date,expected_codes",
    [
        (
            "20261202",
            "20261202",
            [
                "000698",
                "300663",
                "603030",
                "600180",
                "688059",
                "300366",
                "688121",
                "002717",
                "688496",
            ],
        ),
        (
            "20261204",
            "20261204",
            ["603213", "000877", "688059", "603030", "600180", "002717", "688496"],
        ),
        ("20240102", "20240102", ["000657", "688337", "000801"]),
        ("default", None, ["603213", "002717", "688496"]),
    ],
)
def test_suspension_historical_dates_and_default_through_public_entries(
    monkeypatch, case, date, expected_codes
) -> None:
    name = "suspension_corrected_" + case
    query = StockSuspensionQuery(date=date)
    client = _replay(monkeypatch, name)
    page = em.stock_suspension_em(query)
    assert not client.pending
    assert page.total == len(page.items) == len(expected_codes)
    values = [item.as_dict() for item in page.items]
    assert [item["code"] for item in values] == expected_codes
    cutoff = f"{date[:4]}-{date[4:6]}-{date[6:]}" if date else "2026-12-06"
    assert all(item["suspend_start_date"] <= cutoff for item in values)
    if case == "20261202":
        # 当日预计复牌的科蓝软件保留；连续停牌的空截止日也保留。
        assert values[1]["suspend_end_date"] == "2026-12-01"
        assert values[1]["expected_resume_date"] == "2026-12-02"
        assert values[7]["suspend_end_date"] is None
    client = _replay(monkeypatch, name)
    frame = em.df_stock_suspension_em(query)
    assert not client.pending
    assert frame["代码"].tolist() == expected_codes
    assert frame.shape == (len(expected_codes), 8)


@pytest.mark.parametrize(
    "dataset,default_total,future_total", [("summary", 1, 1), ("detail", 4, 14)]
)
@pytest.mark.parametrize("future", [False, True])
def test_restricted_release_defaults_exclude_future_but_explicit_dates_allow_it(
    monkeypatch, dataset, default_total, future_total, future
) -> None:
    kind = "future" if future else "default"
    name = f"restricted_{dataset}_corrected_{kind}"
    query = StockRestrictedReleaseQuery(
        dataset=dataset,
        start_date="20261207" if future else None,
        end_date="20261207" if future else None,
    )
    expected_date = "2026-12-07" if future else "2026-12-04"
    expected_total = future_total if future else default_total
    client = _replay(monkeypatch, name)
    page = em.stock_restricted_release_em(query)
    assert not client.pending
    assert page.total == len(page.items) == expected_total
    assert {item.as_dict()["free_date"] for item in page.items} == {expected_date}
    if dataset == "detail" and not future:
        assert [item.as_dict()["code"] for item in page.items] == [
            "920924",
            "000010",
            "000913",
            "000697",
        ]
        row = page.items[0].as_dict()
        assert row["planned_shares"] == 275_000
        assert row["actual_shares"] == 143_750
        assert row["actual_market_value"] == 2_149_062.5
        assert row["pre_free_close"] == 14.95
        assert row["actual_shares"] * row["pre_free_close"] == row["actual_market_value"]
    if dataset == "summary" and not future:
        row = page.items[0].as_dict()
        assert row["company_count"] == 4
        assert row["planned_shares"] == 104_922_724
        assert row["actual_shares"] == 104_791_474
        assert row["actual_market_value"] == 940_216_771.34
    client = _replay(monkeypatch, name)
    frame = em.df_stock_restricted_release_em(query)
    assert not client.pending
    assert frame.shape == (expected_total, 7 if dataset == "summary" else 11)
    assert set(frame["解禁日期"]) == {expected_date}


@pytest.mark.parametrize("dataset", ["summary", "detail"])
def test_restricted_release_default_has_no_past_date(monkeypatch, dataset) -> None:
    _freeze_today(monkeypatch)
    calls = []

    class EmptyClient:
        def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
            calls.append(params)
            assert "(FREE_DATE<='2026-12-06')" in params["filter"]
            return '{"success":false,"code":9201,"result":null,"message":"无数据"}'

    monkeypatch.setattr(market_data, "_build_client", lambda _: EmptyClient())
    page = em.stock_restricted_release_em(StockRestrictedReleaseQuery(dataset=dataset))
    assert page.total == 0 and page.items == ()
    assert len(page.fields) == (7 if dataset == "summary" else 11)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "market,code", [("全部股票", "000300"), ("沪市A股", "000001"), ("京市A股", "999999")]
)
def test_summary_date_lookup_keeps_market_and_today_limit(monkeypatch, market, code) -> None:
    _freeze_today(monkeypatch)
    module = _channel_module("stock_restricted_release_em")
    request = module.stock_restricted_release_request(StockRestrictedReleaseQuery(market=market))
    assert request.latest_lookup().filter == f"(INDEX_CODE=\"{code}\")(FREE_DATE<='2026-12-06')"
    assert request.on_day("2026-12-04").filter == f"(INDEX_CODE=\"{code}\")(FREE_DATE='2026-12-04')"


def test_default_cutoff_uses_beijing_day_at_utc_midnight_boundary() -> None:
    assert beijing_today(datetime(2026, 12, 5, 15, 59, tzinfo=timezone.utc)) == "2026-12-05"
    assert beijing_today(datetime(2026, 12, 5, 16, 0, tzinfo=timezone.utc)) == "2026-12-06"


@pytest.mark.parametrize("key", ["restricted_summary", "restricted_detail"])
def test_documented_default_date_has_a_real_bounded_lookup(monkeypatch, key) -> None:
    samples = json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures/eastmoney/corporate_actions.json"
        ).read_text(encoding="utf-8")
    )
    sample = samples[key]
    lookup = sample["date_lookup"]
    cutoff = beijing_today(datetime.fromisoformat(lookup["captured_at"].replace("Z", "+00:00")))
    module = _channel_module("stock_restricted_release_em")
    monkeypatch.setattr(module, "beijing_today", lambda: cutoff)
    request = module.stock_restricted_release_request(
        StockRestrictedReleaseQuery(**sample["query"])
    )
    assert lookup["request"] == {
        "url": request.latest_lookup().url(),
        "params": request.latest_lookup().params(),
    }
    response = lookup["response"]
    assert response["code"] == 0 and response["success"] is True
    assert response["result"]["data"][0]["FREE_DATE"][:10] == sample["resolved_date"]
    assert sample["resolved_date"] <= cutoff
    assert lookup["request"]["params"]["filter"].endswith(f"(FREE_DATE<='{cutoff}')")
    assert all(
        row["FREE_DATE"][:10] == sample["resolved_date"]
        for row in sample["response"]["result"]["data"]
    )
    payload = json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode()
    assert hashlib.sha256(payload).hexdigest() == lookup["response_sha256"]
