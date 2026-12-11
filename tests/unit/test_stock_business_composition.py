"""A 股主营构成接口的请求、真实响应解析与 DataFrame 契约。"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from em.application import market_data
from em.application.dataframe import (
    STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH,
    to_stock_business_composition_dataframe,
)
from em.channels.eastmoney.ashare_financial_statements.stock_business_composition.stock_business_composition_em import (
    COMPOSITION_FIELDS,
    fetch_business_composition,
    parse_business_composition_page,
    stock_business_composition_request,
)
from em.core.errors import InvalidContentError
from em.domain.models import DataRecordPage
from em.domain.queries import StockBusinessCompositionQuery

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/stock_business_composition.json"


def _response() -> dict:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return data["business_composition"]["response"]


class _FixtureClient:
    def __init__(self, body: str) -> None:
        self.body = body
        self.requests: list[tuple[str, dict[str, str]]] = []

    def get_text(self, url, params, _headers, validator=None, *, read_timeout=None) -> str:
        self.requests.append((url, dict(params)))
        if validator is not None:
            assert validator(self.body)
        return self.body


def test_request_and_query_validation() -> None:
    request = stock_business_composition_request(StockBusinessCompositionQuery())
    assert (
        request.url() == "https://emweb.securities.eastmoney.com/PC_HSF10/BusinessAnalysis/PageAjax"
    )
    assert request.params() == {"code": "SH600519"}
    assert stock_business_composition_request(
        StockBusinessCompositionQuery(code="000001", market="sz")
    ).params() == {"code": "SZ000001"}
    for query in (
        StockBusinessCompositionQuery(code="60051"),
        StockBusinessCompositionQuery(code="60051A"),
        StockBusinessCompositionQuery(market="us"),
    ):
        with pytest.raises(ValueError):
            stock_business_composition_request(query)


def test_error_payload_raises_instead_of_empty() -> None:
    client = _FixtureClient(json.dumps({"code": 1, "msg": "参数错误"}))
    with pytest.raises(InvalidContentError, match="参数错误"):
        fetch_business_composition(
            client, stock_business_composition_request(StockBusinessCompositionQuery())
        )


def test_real_fixture_parses_all_periods_and_key_values() -> None:
    page = parse_business_composition_page(_response())
    assert page.total == len(page.items) == 200
    assert page.fields == COMPOSITION_FIELDS
    first = page.items[0].as_dict()
    assert first == {
        "code": "600519.SH",
        "report_date": "2026-09-30",
        "composition_type": "产品",
        "item_name": "茅台酒",
        "main_business_income": 112925452300.0,
        "income_ratio": 0.862219,
        "main_business_cost": None,
        "cost_ratio": None,
        "main_business_profit": None,
        "profit_ratio": None,
        "gross_profit_ratio": None,
        "rank": 1,
    }
    annual = next(
        item.as_dict()
        for item in page.items
        if item.as_dict()["report_date"] == "2025-12-31"
        and item.as_dict()["composition_type"] == "产品分类"
        and item.as_dict()["item_name"] == "酒类"
    )
    assert annual["main_business_income"] == 168774585187.65
    assert annual["main_business_cost"] == 14805900139.59
    assert annual["gross_profit_ratio"] == 0.912274
    assert annual["rank"] == 1


def test_parse_preserves_unknown_type_and_empty_payload() -> None:
    page = parse_business_composition_page(
        {
            "zygcfx": [
                {
                    "SECUCODE": "000001.SZ",
                    "REPORT_DATE": "2026-06-30 00:00:00",
                    "MAINOP_TYPE": "5",
                    "ITEM_NAME": "其他",
                    "MAIN_BUSINESS_INCOME": "100",
                    "MBI_RATIO": "0.5",
                    "RANK": "3",
                }
            ]
        }
    )
    values = page.items[0].as_dict()
    assert values["composition_type"] == "5"
    assert values["report_date"] == "2026-06-30"
    assert values["main_business_income"] == 100.0
    assert values["income_ratio"] == 0.5
    assert values["main_business_cost"] is None
    assert values["rank"] == 3
    assert parse_business_composition_page({}).items == ()
    assert parse_business_composition_page({"zygcfx": None}).total == 0


def test_parse_rejects_missing_identity_and_bad_container() -> None:
    base = {
        "SECUCODE": "600519.SH",
        "REPORT_DATE": "2026-06-30 00:00:00",
        "ITEM_NAME": "茅台酒",
    }
    for field in ("SECUCODE", "REPORT_DATE", "ITEM_NAME"):
        row = dict(base)
        del row[field]
        with pytest.raises(InvalidContentError, match=field):
            parse_business_composition_page({"zygcfx": [row]})
    with pytest.raises(InvalidContentError, match="对象数组"):
        parse_business_composition_page({"zygcfx": {"SECUCODE": "600519.SH"}})
    with pytest.raises(InvalidContentError, match="对象数组"):
        parse_business_composition_page({"zygcfx": ["600519.SH"]})


def test_fetch_uses_formal_request_and_rejects_non_json() -> None:
    query = StockBusinessCompositionQuery()
    request = stock_business_composition_request(query)
    client = _FixtureClient(json.dumps(_response(), ensure_ascii=False))
    page = fetch_business_composition(client, request)
    assert page.total == 200
    assert client.requests == [
        (
            "https://emweb.securities.eastmoney.com/PC_HSF10/BusinessAnalysis/PageAjax",
            {"code": "SH600519"},
        )
    ]
    with pytest.raises(InvalidContentError, match="不是 JSON"):
        fetch_business_composition(_FixtureClient("<html>"), request)
    with pytest.raises(InvalidContentError, match="结构异常"):
        fetch_business_composition(_FixtureClient("[]"), request)


def test_dataframe_columns_values_custom_names_and_empty_page() -> None:
    page = parse_business_composition_page(_response())
    frame = to_stock_business_composition_dataframe(page)
    assert list(frame.columns) == list(STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH.values())
    assert len(frame) == 200
    first = frame.iloc[0]
    assert first[STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH["code"]] == "600519.SH"
    assert first["报告日期"] == "2026-09-30"
    assert first["主营构成类型"] == "产品"
    assert first["主营构成名称"] == "茅台酒"
    assert first["主营收入（元）"] == 112925452300.0
    assert first["收入比例（小数）"] == 0.862219
    assert pd.isna(first["主营成本（元）"])
    assert first["排名"] == 1

    renamed = to_stock_business_composition_dataframe(
        DataRecordPage(page.fields, 1, page.items[:1]),
        {"item_name": "业务名称"},
    )
    assert list(renamed.columns)[:4] == [
        STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH["code"],
        "报告日期",
        "主营构成类型",
        "业务名称",
    ]

    empty = to_stock_business_composition_dataframe(DataRecordPage(page.fields, 0, ()))
    assert empty.empty
    assert list(empty.columns) == list(STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH.values())


def test_public_entries_share_the_same_parsed_page(monkeypatch) -> None:
    page = parse_business_composition_page(_response())
    state = {"request": None}

    def fake_fetch(_client, request):
        state["request"] = request
        return page

    monkeypatch.setattr(market_data, "_build_client", lambda _settings: object())
    monkeypatch.setattr(market_data, "fetch_business_composition", fake_fetch)
    query = StockBusinessCompositionQuery(code="600519", market="sh")
    assert market_data.stock_business_composition_em(query) == page
    assert state["request"].params() == {"code": "SH600519"}
    frame = market_data.df_stock_business_composition_em(query)
    assert list(frame.columns) == list(STOCK_BUSINESS_COMPOSITION_COLUMNS_ZH.values())
