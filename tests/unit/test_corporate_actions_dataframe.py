"""新接口的默认中文表格保留完整字段、原值和空结果列结构。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from em.application import dataframe, market_data, registry
from em.channels.eastmoney.datacenter import to_report_chunk
from em.core.settings import Settings
from em.domain import queries
from em.domain.models import DataRecordPage

pd = pytest.importorskip("pandas")
_SAMPLES = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures/eastmoney/corporate_actions.json").read_text()
)
_CASES = [
    ("valuation", "stock_valuation", "StockValuationQuery"),
    ("dividend_report", "stock_dividend", "StockDividendQuery"),
    ("dividend_detail", "stock_dividend", "StockDividendQuery"),
    ("repurchase", "stock_repurchase", "StockRepurchaseQuery"),
    ("restricted_summary", "stock_restricted_release", "StockRestrictedReleaseQuery"),
    ("restricted_detail", "stock_restricted_release", "StockRestrictedReleaseQuery"),
    ("restricted_queue", "stock_restricted_release", "StockRestrictedReleaseQuery"),
    ("restricted_stockholders", "stock_restricted_release", "StockRestrictedReleaseQuery"),
    ("suspension", "stock_suspension", "StockSuspensionQuery"),
]


def _page(key: str, name: str, query_type: str):
    sample = _SAMPLES[key]
    query = getattr(queries, query_type)(**sample["query"])
    request = getattr(registry, f"{name}_request")(query)
    chunk = to_report_chunk(sample["response"], request.mapper)
    return query, DataRecordPage(request.result_fields, chunk.total, chunk.items)


@pytest.mark.parametrize("key,name,query_type", _CASES)
def test_default_chinese_dataframe_keeps_every_field_and_value(key, name, query_type) -> None:
    _, page = _page(key, name, query_type)
    converter = getattr(dataframe, f"to_{name}_dataframe")
    frame = converter(page)
    assert len(frame.columns) == len(page.fields)
    assert frame.columns.is_unique
    assert not set(page.fields) & set(frame.columns), "领域英文名必须有默认中文名称"
    assert len(frame) == len(page.items)
    for index, item in enumerate(page.items):
        for column, value in enumerate(item.values):
            actual = frame.iloc[index, column]
            if value is None:
                assert pd.isna(actual)
            else:
                assert actual == value
    empty = converter(DataRecordPage(page.fields, 0, ()))
    assert empty.empty
    assert list(empty.columns) == list(frame.columns)


@pytest.mark.parametrize("key,name,query_type", _CASES)
def test_partial_column_override_keeps_other_chinese_defaults(key, name, query_type) -> None:
    _, page = _page(key, name, query_type)
    converter = getattr(dataframe, f"to_{name}_dataframe")
    default = converter(page)
    renamed = converter(page, {page.fields[0]: "自定义列"})
    assert list(renamed.columns) == ["自定义列", *list(default.columns)[1:]]
    english = converter(page, {field: field for field in page.fields})
    assert list(english.columns) == list(page.fields)


@pytest.mark.parametrize("key,name,query_type", _CASES)
def test_public_dataframe_uses_default_converter(key, name, query_type, monkeypatch) -> None:
    query, page = _page(key, name, query_type)
    settings = Settings()
    calls = []

    def fetch(actual_query, actual_settings):
        calls.append((actual_query, actual_settings))
        return page

    monkeypatch.setattr(market_data, f"{name}_em", fetch)
    frame = getattr(market_data, f"df_{name}_em")(query, settings)
    assert calls == [(query, settings)]
    if key == "valuation":
        assert list(frame.columns) == [
            "日期",
            "收盘价",
            "涨跌幅",
            "总市值",
            "流通市值",
            "总股本",
            "流通股本",
            "市盈率TTM",
            "静态市盈率",
            "市净率",
            "PEG",
            "市现率",
            "市销率",
        ]
        assert frame.iloc[0]["收盘价"] == page.items[0].as_dict()["close"]
    assert list(frame.columns) == list(getattr(dataframe, f"to_{name}_dataframe")(page).columns)


def test_missing_chinese_name_requires_mapping_update() -> None:
    page = DataRecordPage(("unmapped_field",), 0, ())
    with pytest.raises(ValueError, match="缺少领域字段的默认中文列名"):
        dataframe.to_stock_valuation_dataframe(page)
