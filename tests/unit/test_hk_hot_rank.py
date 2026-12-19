"""港股人气榜渠道映射、校验与中文 DataFrame 列。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from em.application.dataframe import to_hk_hot_rank_dataframe
from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import fetch_hot_rank
from em.domain.queries import HkHotRankQuery

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/hk_hot_rank_live.json"
pd = pytest.importorskip("pandas")


class _FixtureClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)

    def post_text(self, url, json_body, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "POST"
        assert record["url"] == url
        assert record["params"] == json_body
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == dict(params)
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _sample(dataset: str) -> dict:
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    return data[dataset]


def test_rank_request_uses_hk_prefix_and_quote_supplement() -> None:
    sample = _sample("rank")
    client = _FixtureClient(sample["requests"])
    page = fetch_hot_rank(client, HkHotRankQuery(**sample["query"]))
    assert page.total == 100
    assert page.items[0].as_dict() == {
        "rank": 1,
        "code": "00700",
        "name": "腾讯控股",
        "price": 343.6,
        "change_pct": 0.47,
        "change_amount": 1.61492,
    }
    post, quote = sample["requests"]
    assert post["params"]["marketType"] == "000003"
    assert quote["params"]["secids"].startswith("116.00700,116.")
    assert len(quote["params"]["secids"].split(",")) == 100


def test_history_realtime_latest_use_five_digit_code() -> None:
    history = fetch_hot_rank(
        _FixtureClient(_sample("history")["requests"]),
        HkHotRankQuery(**_sample("history")["query"]),
    )
    assert history.total == 120
    assert history.items[0].as_dict() == {
        "calc_date": "2026-08-21",
        "rank": 1,
        "code": "00700",
    }
    realtime = fetch_hot_rank(
        _FixtureClient(_sample("realtime")["requests"]),
        HkHotRankQuery(**_sample("realtime")["query"]),
    )
    assert realtime.total == 62
    assert realtime.items[0].as_dict()["calc_time"] == "2026-12-18 00:00:00"
    latest = fetch_hot_rank(
        _FixtureClient(_sample("latest")["requests"]),
        HkHotRankQuery(**_sample("latest")["query"]),
    )
    assert latest.items[0].as_dict() == {
        "market_type": "000003",
        "market_all_count": 2814,
        "calc_time": "2026-12-18 10:10:00",
        "inner_code": "00700_2",
        "code": "00700",
        "rank": 1,
        "rank_change": 0,
        "history_rank_change": 0,
        "history_rank_change_rank": 1285,
        "flag": 0,
    }


def test_validation_and_missing_quote() -> None:
    with pytest.raises(ValueError, match="未知港股人气榜数据集"):
        fetch_hot_rank(_FixtureClient([]), HkHotRankQuery(dataset="bad"))
    with pytest.raises(ValueError, match="5 位港股代码"):
        fetch_hot_rank(_FixtureClient([]), HkHotRankQuery(dataset="history", code="700"))

    class _Client:
        def post_text(self, *_args, **_kwargs):
            return json.dumps({"code": 0, "data": [{"sc": "HK|00700", "rk": 2}]})

        def get_text(self, *_args, **_kwargs):
            return json.dumps({"rc": 0, "data": {"diff": []}})

    page = fetch_hot_rank(_Client(), HkHotRankQuery(dataset="rank"))
    assert page.items[0].as_dict()["rank"] == 2
    assert page.items[0].as_dict()["price"] is None


def test_dataframe_columns_custom_and_empty() -> None:
    sample = _sample("rank")
    page = fetch_hot_rank(_FixtureClient(sample["requests"]), HkHotRankQuery(**sample["query"]))
    frame = to_hk_hot_rank_dataframe(page, "rank")
    assert list(frame.columns) == [
        "当前排名",
        "代码",
        "名称",
        "最新价（港元）",
        "涨跌幅（%）",
        "涨跌额（港元）",
    ]
    assert frame.iloc[0]["代码"] == "00700"
    renamed = to_hk_hot_rank_dataframe(page, "rank", {"code": "股票代码"})
    assert list(renamed.columns)[1] == "股票代码"
    empty = to_hk_hot_rank_dataframe(type(page)(page.fields, 0, ()), "rank")
    assert empty.empty
    assert list(empty.columns) == list(frame.columns)
    with pytest.raises(ValueError, match="未知港股人气榜数据集"):
        to_hk_hot_rank_dataframe(page, "bad")


def test_hot_rank_number_rejects_non_finite_and_bool() -> None:
    from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import _number

    assert _number("NaN") is None
    assert _number("Infinity") is None
    assert _number(True) is None
    assert _number("-") is None
    assert _number("3.5") == pytest.approx(3.5)


def test_hot_rank_rejects_bad_data_shape_and_latest_code_mismatch() -> None:
    from em.core.errors import InvalidContentError

    class _BadShape:
        def post_text(self, *_args, **_kwargs):
            return json.dumps({"code": 0, "data": {"not": "list"}})

    with pytest.raises(InvalidContentError, match="data 不是列表"):
        fetch_hot_rank(_BadShape(), HkHotRankQuery(dataset="history", code="00700"))

    class _WrongCode:
        def post_text(self, *_args, **_kwargs):
            return json.dumps(
                {
                    "code": 0,
                    "data": {"srcSecurityCode": "HK|09988", "rank": 1},
                }
            )

    with pytest.raises(InvalidContentError, match="不一致"):
        fetch_hot_rank(_WrongCode(), HkHotRankQuery(dataset="latest", code="00700"))


def test_hot_rank_uses_declared_total_supplement_and_rejects_duplicate_key() -> None:
    from em.core.errors import InvalidContentError

    class _PagedClient:
        def __init__(self) -> None:
            self.calls: list[int] = []

        def post_text(self, _url, payload, _headers, validator=None, read_timeout=None):
            self.calls.append(payload["pageNo"])
            if len(self.calls) == 1:
                body = {
                    "code": 0,
                    "total": 2,
                    "data": [{"calcTime": "2025-01-01", "rank": 2}],
                }
            else:
                body = {
                    "code": 0,
                    "total": 2,
                    "data": [{"calcTime": "2025-01-02", "rank": 1}],
                }
            text = json.dumps(body, ensure_ascii=False)
            assert validator is None or validator(text)
            return text

    paged = _PagedClient()
    page = fetch_hot_rank(paged, HkHotRankQuery(dataset="history", code="00700"))
    assert paged.calls == [1, 2]
    assert page.total == 2
    assert [item.as_dict()["calc_date"] for item in page.items] == [
        "2025-01-01",
        "2025-01-02",
    ]

    class _DuplicateClient:
        def post_text(self, _url, _payload, _headers, validator=None, read_timeout=None):
            body = {
                "code": 0,
                "data": [
                    {"calcTime": "2025-01-01", "rank": 2},
                    {"calcTime": "2025-01-01", "rank": 1},
                ],
            }
            text = json.dumps(body, ensure_ascii=False)
            assert validator is None or validator(text)
            return text

    with pytest.raises(InvalidContentError, match="重复记录键"):
        fetch_hot_rank(_DuplicateClient(), HkHotRankQuery(dataset="history", code="00700"))


def test_registry_exposes_hot_rank_request() -> None:
    from em.application import registry
    from em.channels.eastmoney.hk_market.hk_hot_rank.hk_hot_rank_em import (
        HkHotRankRequest,
        hk_hot_rank_request,
    )

    assert registry.hk_hot_rank_request is hk_hot_rank_request
    request = hk_hot_rank_request(HkHotRankQuery(dataset="history", code="00700"))
    assert request == HkHotRankRequest(dataset="history", code="00700")
