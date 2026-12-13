"""个股人气榜渠道映射与参数校验。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from em.application.dataframe import to_stock_hot_rank_dataframe
from em.channels.eastmoney.ashare_stocks.stock_hot_rank.stock_hot_rank_em import fetch_hot_rank
from em.domain.queries import StockHotRankQuery

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/stock_hot_rank_live.json"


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


@pytest.mark.parametrize(
    "dataset",
    ("rank", "up", "history", "profile", "realtime", "latest", "relate", "keyword"),
)
def test_fetch_hot_rank_maps_all_datasets(dataset: str) -> None:
    """八个 dataset 均能复用真实 fixture 完成映射。"""
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    sample = data[dataset]
    page = fetch_hot_rank(_FixtureClient(sample["requests"]), StockHotRankQuery(**sample["query"]))
    assert page.total > 0
    assert len(page.items) == page.total
    assert len(page.fields) == len(page.items[0].as_dict())
    frame = to_stock_hot_rank_dataframe(page, dataset)
    assert len(frame.columns) == len(page.fields)


def test_hot_rank_rejects_missing_or_bad_code() -> None:
    """历史与详情类 dataset 必须提供带市场前缀的 6 位代码。"""
    with pytest.raises(ValueError, match="code"):
        fetch_hot_rank(_FixtureClient([]), StockHotRankQuery(dataset="history", code="000665"))


class _StaticClient:
    """返回固定 POST 响应并记录行情请求参数。"""

    def __init__(self, payload: dict, quote: dict | None = None) -> None:
        self.payload = payload
        self.quote = quote or {"rc": 0, "data": {"total": 0, "diff": []}}
        self.quote_params: dict | None = None

    def post_text(self, url, json_body, headers, validator=None, read_timeout=None):
        text = json.dumps(self.payload, ensure_ascii=False)
        assert validator is None or validator(text)
        return text

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        self.quote_params = dict(params)
        text = json.dumps(self.quote, ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def test_hot_rank_bj_prefix_and_missing_quote() -> None:
    """北交所代码按 0. 前缀关联行情；行情缺失时保留排名并输出空价格。"""
    client = _StaticClient({"code": 0, "data": [{"sc": "BJ430047", "rk": 1}]})
    page = fetch_hot_rank(client, StockHotRankQuery(dataset="rank"))
    assert client.quote_params is not None
    assert client.quote_params["secids"] == "0.430047"
    assert page.items[0].as_dict()["price"] is None
    assert page.items[0].as_dict()["code"] == "BJ430047"


def test_hot_rank_empty_history_and_invalid_dataset() -> None:
    """空历史返回固定字段空页；未知 dataset 在发请求前报错。"""
    page = fetch_hot_rank(
        _StaticClient({"code": 0, "data": []}),
        StockHotRankQuery(dataset="history", code="BJ430047"),
    )
    assert page.total == 0
    assert page.fields == ("calc_date", "rank", "code")
    with pytest.raises(ValueError, match="未知人气榜数据集"):
        fetch_hot_rank(_StaticClient({"code": 0, "data": []}), StockHotRankQuery(dataset="bad"))
