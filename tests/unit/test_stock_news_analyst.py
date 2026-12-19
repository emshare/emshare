"""资讯与分析师接口的映射、分页与参数校验。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from em.application.dataframe import to_stock_analyst_dataframe, to_stock_news_dataframe
from em.channels.eastmoney.ashare_stocks.stock_analyst.stock_analyst_em import fetch_analyst
from em.channels.eastmoney.ashare_stocks.stock_news.stock_news_em import fetch_news
from em.domain.queries import StockAnalystQuery, StockNewsQuery

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"


class _GetClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)

    @property
    def pending(self) -> list[dict]:
        return self._pending

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == dict(params)
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text


@pytest.mark.parametrize(
    ("dataset", "expected"),
    (("news_breakfast", 722), ("news_global", 200), ("news_stock", 59)),
)
def test_fetch_news_all_datasets(dataset: str, expected: int) -> None:
    """财经早餐三源均能从真实 fixture 完成映射。"""
    data = json.loads((_FIXTURES / "stock_news_live.json").read_text(encoding="utf-8"))
    sample = data[dataset]
    client = _GetClient(sample["requests"])
    page = fetch_news(client, StockNewsQuery(**sample["query"]))
    assert not client.pending
    assert page.total == expected
    assert len(page.items) == expected
    frame = to_stock_news_dataframe(page, sample["query"]["dataset"])
    assert len(frame.columns) == len(page.fields)


@pytest.mark.parametrize(
    ("dataset", "expected"),
    (
        ("analyst_rank", 100),
        ("analyst_latest", 1),
        ("analyst_history", 137),
        ("analyst_index", 1957),
    ),
)
def test_fetch_analyst_all_datasets(dataset: str, expected: int) -> None:
    """分析师排行与详情三分支均能翻页并完成映射。"""
    data = json.loads((_FIXTURES / "stock_analyst_live.json").read_text(encoding="utf-8"))
    sample = data[dataset]
    client = _GetClient(sample["requests"])
    page = fetch_analyst(client, StockAnalystQuery(**sample["query"]))
    assert not client.pending
    assert page.total == expected
    assert len(page.items) == expected
    frame = to_stock_analyst_dataframe(page, sample["query"]["dataset"])
    assert len(frame.columns) == len(page.fields)


def test_a3_rejects_missing_stock_keyword_and_bad_analyst_year() -> None:
    """个股新闻必须给 keyword；排行 year 必须是四位年份。"""
    with pytest.raises(ValueError, match="keyword"):
        fetch_news(_GetClient([]), StockNewsQuery(dataset="stock"))
    with pytest.raises(ValueError, match="year"):
        fetch_analyst(_GetClient([]), StockAnalystQuery(dataset="rank", year="24"))


def test_a3_rejects_error_payloads() -> None:
    """缺少 data/result 的上游错误结构不得被当成空结果。"""
    from em.core.errors import InvalidContentError

    class _BadClient:
        def get_text(self, *args, **kwargs):
            return '{"code": 1, "message": "失败"}'

    with pytest.raises(InvalidContentError):
        fetch_news(_BadClient(), StockNewsQuery(dataset="breakfast"))
    with pytest.raises(InvalidContentError):
        fetch_analyst(_BadClient(), StockAnalystQuery(dataset="rank", year="2024"))
