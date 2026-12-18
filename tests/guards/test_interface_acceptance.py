"""从注册表自动验收每个新增接口 / dataset，不依赖另添接口名测试清单。"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import re
from dataclasses import fields as dataclass_fields
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

import em
from em.application import dataframe, market_data
from em.channels.eastmoney.ashare_financial_statements.stock_business_composition.stock_business_composition_em import (
    BusinessCompositionRequest,
    parse_business_composition_page,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    ActionInConcertRequest,
    parse_action_in_concert_page,
)
from em.channels.eastmoney.ashare_stocks.stock_cyq.stock_cyq_em import (
    calculate_chip_distribution,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    _INDEX_FUND_FLOW_FIELDS,
    FundMarketRequest,
    parse_fund_market_page,
)
from em.channels.eastmoney.mapping import (
    to_hk_stock_list_page,
    to_hsgt_fund_min_series,
    to_intraday_series,
    to_kline_series,
    to_trend_series,
)
from em.core.errors import InvalidContentError
from em.core.settings import Settings
from em.domain.models import ChipDistributionSeries, DataRecordPage, ReportPage

_ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "_acceptance_docs", _ROOT / "tools/gen_interface_doc.py"
)
assert _spec is not None and _spec.loader is not None
_tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tool)
_SERIES_LIVE_NAMES = {
    "stock_zh_a_hist_pre_min_em",
    "stock_intraday_em",
    "stock_cyq_em",
    "stock_hsgt_fund_min_em",
    "stock_hsgt_sh_hk_spot_em",
}
_CASES = [
    (name, key)
    for name, (kind, _, keys, _) in _tool._SAMPLE_SPECS.items()
    if kind in {"live_report", "live_research", "live_fund_flow"} and name not in _SERIES_LIVE_NAMES
    for key in keys.split(",")
]
_SERIES_CASES = [
    (name, key)
    for name, (kind, _, keys, _) in _tool._SAMPLE_SPECS.items()
    if kind in {"live_report", "live_research", "live_fund_flow"} and name in _SERIES_LIVE_NAMES
    for key in keys.split(",")
]


def _request_builder(name: str):
    builder_name = {
        "board_fund_flow_rank_em": "board_fund_flow_rank_request",
        "board_fund_flow_component_em": "board_fund_flow_component_request",
    }.get(name, f"{name.removesuffix('_em')}_request")
    return getattr(_tool.registry, builder_name)


def _query_for_sample(name: str, sample: dict[str, object]):
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    values = dict(sample["query"])
    if name == "index_fund_flow_em" and isinstance(values.get("indices"), list):
        values["indices"] = tuple(values["indices"])
    return query_type(**values)


def _flow_fixture_client(sample: dict[str, object]):
    request = sample["request"]
    params = request["params"]
    url = request["url"]
    response_text = sample["response_text"]

    class FixtureClient:
        def get_text(
            self, actual_url, actual_params, _headers, validator=None, *, read_timeout=None
        ):
            expected_params = {key: value for key, value in params.items() if key != "_"}
            sent_params = {key: value for key, value in actual_params.items() if key != "_"}
            assert actual_url == url
            assert sent_params == expected_params
            assert validator is None or validator(response_text)
            return response_text

    return FixtureClient()


def _merge_bj_page(request, sample: dict[str, object], page: DataRecordPage) -> DataRecordPage:
    """按正式接口的并集逻辑合并沪深北交所子集，作为公开输出的期望页。"""
    merge = sample.get("merge")
    if not isinstance(merge, dict) or not isinstance(merge.get("request"), dict):
        raise AssertionError("北交所样例缺少沪深报表合并证据")
    secondary = replace(request.secondary, page_size=2)
    assert merge["request"] == {"url": secondary.url(), "params": secondary.params()}
    response = merge.get("response")
    assert isinstance(response, dict)
    payload = json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(payload).hexdigest() == merge.get("response_sha256")
    chunk = _tool.to_report_chunk(response, secondary.mapper, secondary.identity_columns)
    secondary_page = DataRecordPage(secondary.result_fields, chunk.total, chunk.items)
    return _tool.merge_apply_pages(page, secondary_page, primary_is_bj=True)


def _sample_page(request, sample: dict[str, object]) -> DataRecordPage | ReportPage:
    if "dates_request" in sample:
        from em.channels.eastmoney.ashare_financial_statements.f10_statement import (
            statement_mapper,
        )
        from em.channels.eastmoney.ashare_financial_statements.f10_statement_fields import (
            TABLE_FIELDS,
        )

        mapper = statement_mapper("cashflow_quarterly")
        items = tuple(mapper(row) for row in sample["response"]["data"])
        return DataRecordPage(TABLE_FIELDS["cashflow_quarterly"], len(items), items)
    response = sample["response"]
    if isinstance(request, BusinessCompositionRequest):
        return parse_business_composition_page(response)
    request = replace(request, page_size=2)
    if isinstance(request, FundMarketRequest):
        chunk = parse_fund_market_page(response, request)
        last = sample["last_page"]
        last_request = replace(request, page=chunk.pages)
        last_chunk = parse_fund_market_page(last["response"], last_request)
        total = (chunk.pages - 1) * request.page_size + len(last_chunk.items)
        assert total == sample["resolved_total"]
        return DataRecordPage(request.result_fields, total, chunk.items)
    if isinstance(request, ActionInConcertRequest):
        chunk = parse_action_in_concert_page(response, request)
        return DataRecordPage(request.result_fields, chunk.total, chunk.items)
    chunk = _tool.to_report_chunk(response, request.mapper, request.identity_columns)
    page: DataRecordPage | ReportPage = (
        DataRecordPage(request.result_fields, chunk.total, chunk.items)
        if request.result_fields
        else ReportPage(chunk.total, chunk.items)
    )
    if (
        isinstance(request, _tool.ApplyMergeRequest)
        and request.primary_is_bj
        and isinstance(page, DataRecordPage)
    ):
        page = _merge_bj_page(request, sample, page)
    return page


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def _series_page(name: str, query, response: dict[str, object]):
    if name == "stock_zh_a_hist_pre_min_em":
        return to_trend_series(response, 1)
    if name == "stock_intraday_em":
        return to_intraday_series(response)
    if name == "stock_hsgt_fund_min_em":
        return to_hsgt_fund_min_series(response, query.market)
    if name == "stock_hsgt_sh_hk_spot_em":
        return to_hk_stock_list_page(response, "2")
    klines = to_kline_series(response, "day", query.adjust)
    return ChipDistributionSeries(
        code=klines.code,
        name=klines.name,
        adjust=query.adjust,
        items=calculate_chip_distribution(klines.items),
    )


def _series_naming(name: str, query):
    if name == "stock_zh_a_hist_pre_min_em":
        return dataframe.TRENDS_COLUMNS_ZH
    if name == "stock_hsgt_sh_hk_spot_em":
        return dataframe.HK_STOCK_LIST_COLUMNS_ZH
    naming = getattr(dataframe, f"{name.removesuffix('_em').upper()}_COLUMNS_ZH")
    return naming[query.market] if name == "stock_hsgt_fund_min_em" else naming


@pytest.mark.parametrize(
    "name,key", _SERIES_CASES, ids=[f"{name}/{key}" for name, key in _SERIES_CASES]
)
def test_new_series_public_dataframe_contract(name, key, monkeypatch) -> None:
    """行情 / 派生序列的完整中文列、真实值、自定义列名与空结果。"""
    kind, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    data = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    sample = _tool._sample_case(data, key, kind)
    query = _query_for_sample(name, sample)
    request = _request_builder(name)(query)
    assert request.url() == sample["request"]["url"]
    assert request.params() == sample["request"]["params"]

    expected_page = _series_page(name, query, sample["response"])
    if name == "stock_hsgt_sh_hk_spot_em":
        pages = {
            index + 1: to_hk_stock_list_page(page["response"], "2")
            for index, page in enumerate(sample["pages"])
        }
        expected_page = replace(
            expected_page,
            total=expected_page.total,
            items=tuple(item for page in pages.values() for item in page.items),
        )

        class PagedSource:
            def __init__(self, _client):
                pass

            def fetch_hk_stock_list(self, request):
                return pages[request.page]

        monkeypatch.setattr(market_data.registry, "EastMoneySource", PagedSource)
    else:

        class FixtureClient:
            def get_text(
                self, actual_url, actual_params, _headers, validator=None, *, read_timeout=None
            ):
                assert actual_url == request.url()
                assert actual_params == request.params()
                body = json.dumps(sample["response"], ensure_ascii=False)
                assert validator is None or validator(body)
                return body

        monkeypatch.setattr(market_data, "_build_client", lambda _settings: FixtureClient())

    settings = Settings()
    page = getattr(em, name)(query, settings)
    assert page == expected_page
    variant = _tool.interface_info(name)["dataframe_variant"]
    public = getattr(em, variant)
    frame = public(query, settings)
    naming = _series_naming(name, query)
    fields = tuple(vars(page.items[0]))
    assert set(fields) == set(naming), "中文列映射必须覆盖全部返回字段"
    expected_fields = tuple(naming)
    assert list(frame.columns) == [naming[field] for field in expected_fields]
    assert frame.columns.is_unique
    assert len(frame) == len(page.items)
    for index, item in enumerate(page.items):
        for field in expected_fields:
            value = getattr(item, field)
            actual = frame.iloc[index][naming[field]]
            if value is None:
                assert pd.isna(actual)
            else:
                assert actual == value

    renamed = public(query, settings, columns={field: field for field in expected_fields})
    assert list(renamed.columns) == list(expected_fields)

    empty_page = replace(page, items=())
    if hasattr(empty_page, "total"):
        empty_page = replace(empty_page, total=0)

    class StubSource:
        def __init__(self, _client):
            pass

        def __getattr__(self, _item):
            return lambda _request: empty_page

    monkeypatch.setattr(market_data.registry, "EastMoneySource", StubSource)
    empty = public(query, settings)
    assert empty.empty and list(empty.columns) == list(frame.columns)


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_new_public_dataframe_contract(name, key, monkeypatch) -> None:
    """完整中文列、顺序、真实值、自定义列名和空结果都经公开函数验证。"""
    kind, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    data = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    sample = _tool._sample_case(data, key, kind)
    query = _query_for_sample(name, sample)
    request_builder = _request_builder(name)
    expected_request = request_builder(query)
    if kind == "live_fund_flow":
        from em.application import fund_flows

        settings = Settings()
        actual_client = _flow_fixture_client(sample)
        monkeypatch.setattr(market_data, "_build_client", lambda _settings: actual_client)
        page = getattr(em, name)(query, settings)
        assert len(page.items) == (10 if name == "index_fund_flow_em" else 2)
        variant = _tool.interface_info(name)["dataframe_variant"]
        public = getattr(em, variant)
        frame = public(query, settings)
        mapping_name = {
            "stock_fund_flow_individual_rank_em": "FUND_FLOW_RANK_COLUMNS_ZH",
            "stock_fund_flow_main_em": "MAIN_FUND_FLOW_COLUMNS_ZH",
            "index_fund_flow_em": "MARKET_FUND_FLOW_COLUMNS_ZH",
            "board_fund_flow_rank_em": "FUND_FLOW_RANK_COLUMNS_ZH",
            "board_fund_flow_component_em": "FUND_FLOW_RANK_COLUMNS_ZH",
        }[name]
        naming = getattr(dataframe, mapping_name)
        assert list(frame.columns) == [naming[field] for field in page.fields]
        assert frame.columns.is_unique and len(frame) == len(page.items)
        for index, record in enumerate(page.items):
            values = record.as_dict()
            for field in page.fields:
                actual = frame.iloc[index][naming[field]]
                if values[field] is None:
                    assert pd.isna(actual)
                else:
                    assert actual == values[field]
        renamed = public(query, settings, columns={field: field for field in page.fields})
        assert list(renamed.columns) == list(page.fields)
        state = {"page": page}
        if name == "index_fund_flow_em":
            monkeypatch.setattr(
                fund_flows,
                "fetch_index_fund_flow",
                lambda _client, _request: state["page"],
            )
        else:
            monkeypatch.setattr(
                fund_flows,
                "fetch_flow_rank",
                lambda _client, _request, _mapper, _fields, rank_field=None: state["page"],
            )
        state["page"] = replace(page, total=0, items=())
        empty = public(query, settings)
        assert empty.empty and list(empty.columns) == list(frame.columns)
        for conflict in (
            {field: "重复列" for field in page.fields},
            {
                **{field: naming[field] for field in page.fields},
                page.fields[0]: naming[page.fields[1]],
            },
        ):
            with pytest.raises(ValueError, match="列名冲突"):
                public(query, settings, columns=conflict)
        return
    if kind == "live_research":
        sample_request = replace(expected_request, page_size=2)
        if name == "stock_research_report_em":
            from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
                fetch_research_report_page,
            )

            class FixtureClient:
                def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
                    assert url == sample_request.url()
                    assert params == sample["request"]["params"]
                    body = json.dumps(sample["response"], ensure_ascii=False)
                    assert validator is None or validator(body)
                    return body

            page = fetch_research_report_page(FixtureClient(), sample_request)
        else:
            chunk = _tool.to_report_chunk(
                sample["response"], sample_request.mapper, sample_request.identity_columns
            )
            page = DataRecordPage(sample_request.result_fields, chunk.total, chunk.items)
    else:
        page = _sample_page(expected_request, sample)
    state = {"page": page}
    client = object()
    settings = Settings()

    def build_client(actual_settings):
        assert actual_settings is settings
        return client

    def fetch(actual_client, request):
        assert actual_client is client
        assert request.url() == expected_request.url()
        assert request.params() == expected_request.params()
        assert getattr(request, "result_fields", ()) == getattr(
            expected_request, "result_fields", ()
        )
        assert getattr(request, "latest_of", "") == getattr(expected_request, "latest_of", "")
        assert getattr(request, "identity_columns", ()) == getattr(
            expected_request, "identity_columns", ()
        )
        return state["page"]

    monkeypatch.setattr(market_data, "_build_client", build_client)
    monkeypatch.setattr(market_data, "fetch_data_records", fetch)
    monkeypatch.setattr(market_data, "fetch_report", fetch)
    monkeypatch.setattr(market_data, "fetch_business_composition", fetch)
    monkeypatch.setattr(market_data, "fetch_profit_forecast_page", fetch)
    monkeypatch.setattr(market_data, "fetch_research_report_page", fetch)
    monkeypatch.setattr(market_data, "fetch_research_reports", fetch)
    if "dates_request" in sample:

        def fetch_legacy(_client, _query, _company_type):
            return state["page"]

        monkeypatch.setattr(market_data, "_fetch_legacy_cashflow", fetch_legacy)
    variant = _tool.interface_info(name)["dataframe_variant"]
    assert name in em.__all__ and variant in em.__all__, "两种公开入口均需导出"
    public = getattr(em, variant)
    assert getattr(em, name)(query, settings) == page
    frame = public(query, settings)
    naming = getattr(dataframe, f"{name.removesuffix('_em').upper()}_COLUMNS_ZH")
    dataset = getattr(query, "dataset", None)
    if name == "stock_income_statement_em":
        naming = (
            dataframe.F10_INCOME_QUARTERLY_COLUMNS_ZH
            if dataset == "quarterly"
            else dataframe.F10_INCOME_COLUMNS_ZH
        )
    elif name == "stock_cash_flow_statement_em":
        naming = (
            dataframe.F10_CASHFLOW_QUARTERLY_COLUMNS_ZH
            if dataset == "quarterly"
            else dataframe.F10_CASHFLOW_COLUMNS_ZH
        )
    if isinstance(naming, dict) and dataset in naming and isinstance(naming[dataset], dict):
        naming = naming[dataset]
    fields = page.fields if isinstance(page, DataRecordPage) else tuple(naming)
    assert set(fields) == set(
        page.items[0].as_dict()
        if isinstance(page, DataRecordPage)
        else page.items[0].__dataclass_fields__
    ), "中文列映射必须覆盖全部返回字段"
    assert list(frame.columns) == [naming[field] for field in fields]
    assert frame.columns.is_unique
    conventional_labels = {"PE", "PB", "PEG", "PCF", "PS", "TTM"}
    assert all(
        re.search(r"[\u3400-\u9fff]", column) or column in conventional_labels
        for column in frame.columns
    ), "默认列名须为中文说明或通用金融缩写"
    assert len(frame) == len(page.items)
    for index, item in enumerate(page.items):
        values = item.as_dict() if isinstance(page, DataRecordPage) else vars(item)
        for field in fields:
            value = values[field]
            actual = frame.iloc[index][naming[field]]
            if value is None:
                assert pd.isna(actual)
            else:
                assert actual == value

    renamed = public(query, settings, columns={field: field for field in fields})
    assert list(renamed.columns) == list(fields), "完整自定义英文列名仍可使用"
    if isinstance(page, DataRecordPage):
        partial = public(query, settings, columns={fields[0]: "自定义列"})
        assert list(partial.columns) == ["自定义列", *list(frame.columns)[1:]]
    state["page"] = replace(page, total=0, items=())
    empty = public(query, settings)
    assert empty.empty and list(empty.columns) == list(frame.columns)
    for current_page in (page, state["page"]):
        state["page"] = current_page
        for conflicting in (
            {field: "重复列" for field in fields},
            {**{field: naming[field] for field in fields}, fields[0]: naming[fields[1]]},
        ):
            with pytest.raises(ValueError, match="列名冲突"):
                public(query, settings, columns=conflicting)
        if isinstance(page, DataRecordPage):
            with pytest.raises(ValueError, match="列名冲突"):
                public(query, settings, columns={fields[0]: naming[fields[1]]})


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_full_column_mappings_reject_same_width_schema_drift(name, key) -> None:
    """自动覆盖所有 ALL 响应，列数不变时也不能静默串列。"""
    kind, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    if kind == "live_research" and name == "stock_research_report_em":
        return
    # 完整三表是跨行业字段并集，各公司类型的真实响应列序不同；
    # 改由 test_statement_fields_reject_unknown_and_duplicate_identity 检查字段漂移。
    if name in {
        "stock_balance_sheet_em",
        "stock_income_statement_em",
        "stock_cash_flow_statement_em",
    }:
        return
    data = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    sample = _tool._sample_case(data, key, kind)
    if kind == "live_fund_flow":
        _tool._live_fund_flow_sample(name, sample, 2)
        return
    if "dates_request" in sample:
        return
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    request_builder = _request_builder(name)
    request = request_builder(query_type(**sample["query"]))
    if isinstance(request, (BusinessCompositionRequest, FundMarketRequest, ActionInConcertRequest)):
        return
    if request.columns != ("ALL",):
        return
    row = sample["response"]["result"]["data"][0]
    pairs = list(row.items())
    pairs[0], pairs[1] = pairs[1], pairs[0]
    with pytest.raises(InvalidContentError, match="列名或顺序变化"):
        request.mapper(dict(pairs))
    renamed = dict(row)
    value = renamed.pop(pairs[0][0])
    renamed["UNEXPECTED_COLUMN"] = value
    with pytest.raises(InvalidContentError, match="列名或顺序变化"):
        request.mapper(renamed)


@pytest.mark.parametrize(
    "name,key",
    [
        ("stock_balance_sheet_em", "balance_report"),
        ("stock_income_statement_em", "income_report"),
        ("stock_income_statement_em", "income_quarterly"),
        ("stock_cash_flow_statement_em", "cashflow_report"),
    ],
)
def test_statement_fields_ignore_unknown_and_require_identity(name, key, caplog) -> None:
    """跨行业字段并集报表：未知字段告警忽略，缺失的非本行业字段保留 None。"""
    data = json.loads((_tool._FIXTURE_DIR / "f10_statements.json").read_text(encoding="utf-8"))
    sample = _tool._sample_case(data, key, "live_report")
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    request = _request_builder(name)(query_type(**sample["query"]))
    row = sample["response"]["result"]["data"][0]
    unknown = {**row, "UNREGISTERED_FIELD": 1}
    with caplog.at_level(logging.WARNING):
        record_with_unknown = request.mapper(unknown)
    assert "UNREGISTERED_FIELD" in caplog.text
    assert "UNREGISTERED_FIELD" not in record_with_unknown.as_dict()
    missing_identity = dict(row)
    del missing_identity["REPORT_DATE"]
    with pytest.raises(InvalidContentError, match="身份列"):
        request.mapper(missing_identity)
    missing_industry = {field: value for field, value in row.items() if field != "NOTICE_DATE"}
    record = request.mapper(missing_industry)
    assert record.as_dict()["NOTICE_DATE"] is None


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_named_mappings_reject_missing_fields_but_preserve_explicit_nulls(name, key) -> None:
    kind, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    data = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    sample = _tool._sample_case(data, key, kind)
    if kind == "live_fund_flow":
        _tool._live_fund_flow_sample(name, sample, 2)
        query = _query_for_sample(name, sample)
        payload = json.loads(sample["response_text"])

        class ChangedClient:
            def __init__(self, changed):
                self.changed = changed

            def get_text(self, *_args, **_kwargs):
                return json.dumps(self.changed, ensure_ascii=False)

        def fetch(changed):
            with _tool.patch(
                "em.application.market_data._build_client", return_value=ChangedClient(changed)
            ):
                return getattr(em, name)(query)

        if name == "index_fund_flow_em":
            changed = json.loads(sample["response_text"])
            parts = changed["data"]["klines"][0].split(",")
            changed["data"]["klines"][0] = ",".join(parts[:-1])
            with pytest.raises(InvalidContentError, match="15 列"):
                fetch(changed)
            for position in range(1, 15):
                changed = json.loads(sample["response_text"])
                parts = changed["data"]["klines"][0].split(",")
                parts[position] = "-"
                changed["data"]["klines"][0] = ",".join(parts)
                fetch(changed)
            return
        raw_rows = payload["data"]["diff"]
        first_key = next(iter(raw_rows)) if isinstance(raw_rows, dict) else 0
        row = raw_rows[first_key]
        ignored = {"f1", "f13", "f124", "f206", "f265"}
        if name != "board_fund_flow_rank_em":
            ignored.update({"f204", "f205"})
        if name == "stock_fund_flow_main_em":
            ignored.add("f62")
        required = set(row) - ignored
        assert required
        for column in required:
            changed = json.loads(sample["response_text"])
            del changed["data"]["diff"][first_key][column]
            with pytest.raises(InvalidContentError, match=column):
                fetch(changed)
            if column != "f12":
                changed = json.loads(sample["response_text"])
                changed["data"]["diff"][first_key][column] = None
                fetch(changed)
        return
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    request = _request_builder(name)(query_type(**sample["query"]))
    if kind == "live_research" and name == "stock_research_report_em":
        request = replace(request, page_size=2)
        # reportapi 的字段校验由正式解析器完整执行，并以明确期望锁定关键字段。
        from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
            fetch_research_report_page,
        )

        class FixtureClient:
            def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
                body = json.dumps(sample["response"], ensure_ascii=False)
                return body

        page = fetch_research_report_page(FixtureClient(), request)
        assert page.items[0].as_dict()["code"] == "000001"
        assert page.items[0].as_dict()["forecast_base_year"] == 2026
        for column in (
            "infoCode",
            "stockCode",
            "stockName",
            "title",
            "emRatingName",
            "orgSName",
            "count",
            "predictThisYearEps",
            "predictThisYearPe",
            "predictNextYearEps",
            "predictNextYearPe",
            "predictNextTwoYearEps",
            "predictNextTwoYearPe",
            "indvInduName",
            "publishDate",
        ):
            changed = json.loads(json.dumps(sample["response"]))
            del changed["data"][0][column]

            class MissingFieldClient:
                def __init__(self, response):
                    self.response = response

                def get_text(self, *_args, **_kwargs):
                    return json.dumps(self.response, ensure_ascii=False)

            with pytest.raises(InvalidContentError, match=column):
                fetch_research_report_page(MissingFieldClient(changed), request)
        return
    if isinstance(request, FundMarketRequest):
        request = replace(request, page_size=2)
        first = parse_fund_market_page(sample["response"], request)
        raw = sample["response"]["data"][0]
        raw_columns = tuple(
            dict.fromkeys(
                (
                    *(column.sources()[0] for column in _INDEX_FUND_FLOW_FIELDS),
                    *request.identity_columns,
                )
            )
        )
        for column in raw_columns:
            missing = dict(raw)
            del missing[column]
            with pytest.raises(InvalidContentError, match=column):
                parse_fund_market_page(
                    {**sample["response"], "data": [missing, *sample["response"]["data"][1:]]},
                    request,
                )
            explicit_null = {**raw, column: None}
            if column in request.identity_columns:
                with pytest.raises(InvalidContentError, match="身份字段为空"):
                    parse_fund_market_page(
                        {
                            **sample["response"],
                            "data": [explicit_null, *sample["response"]["data"][1:]],
                        },
                        request,
                    )
            else:
                parse_fund_market_page(
                    {
                        **sample["response"],
                        "data": [explicit_null, *sample["response"]["data"][1:]],
                    },
                    request,
                )
        assert len(first.identities) == len(first.items)
        return
    if isinstance(request, ActionInConcertRequest):
        chunk = parse_action_in_concert_page(sample["response"], request)
        row = sample["response"]["result"]["data"][0]
        for column in set(request.request.columns) | set(request.identity_columns):
            missing = dict(row)
            del missing[column]
            changed = json.loads(json.dumps(sample["response"]))
            changed["result"]["data"][0] = missing
            with pytest.raises(InvalidContentError, match=column):
                parse_action_in_concert_page(changed, request)
        assert len(chunk.identities) == len(chunk.items) == len(set(chunk.identities))
        return
    if isinstance(request, BusinessCompositionRequest):
        raw = sample["response"]["zygcfx"][0]
        for column in ("SECUCODE", "REPORT_DATE", "ITEM_NAME"):
            missing = dict(raw)
            del missing[column]
            with pytest.raises(InvalidContentError, match=column):
                parse_business_composition_page({"zygcfx": [missing]})
        nulled = dict(raw)
        nulled["MAIN_BUSINESS_COST"] = None
        record = parse_business_composition_page({"zygcfx": [nulled]}).items[0]
        assert record.as_dict()["main_business_cost"] is None
        return
    if request.columns == ("ALL",):
        return
    row = sample["response"]["result"]["data"][0]
    # 请求选择的展示、筛选和身份字段都必须存在；行情派生列也必须检查。
    required = set(request.columns)
    required.difference_update(getattr(request, "optional_columns", ()))
    required.update(
        (value.split("~")[-1] if len(value.split("~")) >= 4 else value.split("~")[0])
        for value in request.quote_columns.split(",")
        if value.startswith(("f2~", "f3~", "f124~"))
    )
    assert required
    for column in sorted(required):
        missing = dict(row)
        del missing[column]
        with pytest.raises(InvalidContentError, match=f"缺少请求字段.*{column}"):
            request.mapper(missing)
        explicit_null = {**row, column: None}
        request.mapper(explicit_null)
    for column in request.identity_columns:
        missing_response = json.loads(json.dumps(sample["response"]))
        del missing_response["result"]["data"][0][column]
        with pytest.raises(InvalidContentError, match="缺少记录身份列"):
            to_report_chunk(missing_response, request.mapper, request.identity_columns)


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_text_query_types_fail_before_client_creation(name, key, monkeypatch) -> None:
    kind, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    data = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    sample = _tool._sample_case(data, key, kind)
    original = _query_for_sample(name, sample)
    monkeypatch.setattr(
        market_data, "_build_client", lambda _: pytest.fail("非法查询不得创建客户端")
    )
    for field in dataclass_fields(original):
        numeric = isinstance(getattr(original, field.name), int) and not isinstance(
            getattr(original, field.name), bool
        )
        if numeric or field.name in {"page", "size"}:
            bad_values = (
                (False, 1.5, [], {}, b"invalid")
                if field.name == "limit"
                else (0, False, 1.5, [], {}, b"invalid")
            )
        else:
            bad_values = (0, False, 20261202, 1.5, [], {}, b"20261202")
        for bad in bad_values:
            query = replace(original, **{field.name: bad})
            with pytest.raises(ValueError, match=field.name):
                getattr(em, name)(query)


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_registered_reports_have_real_unique_identity_columns(name, key) -> None:
    kind, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    data = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
    sample = _tool._sample_case(data, key, kind)
    if kind == "live_fund_flow":
        _tool._live_fund_flow_sample(name, sample, 2)
        if name != "index_fund_flow_em":
            payload = json.loads(sample["response_text"])
            rows = payload["data"]["diff"]
            rows = list(rows.values()) if isinstance(rows, dict) else rows
            codes = [row["f12"] for row in rows]
            assert len(codes) == len(set(codes))
        return
    if "dates_request" in sample:
        return
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    request = getattr(_tool.registry, f"{name.removesuffix('_em')}_request")(
        query_type(**sample["query"])
    )
    if isinstance(request, BusinessCompositionRequest):
        page = parse_business_composition_page(sample["response"])
        identities = [
            (
                item.as_dict()["code"],
                item.as_dict()["report_date"],
                item.as_dict()["composition_type"],
                item.as_dict()["item_name"],
                item.as_dict()["rank"],
            )
            for item in page.items
        ]
        assert len(identities) == len(page.items) == len(set(identities))
        return
    assert request.identity_columns, "本批报表必须声明真实上游身份，不能只检查条数"
    if isinstance(request, FundMarketRequest):
        chunk = parse_fund_market_page(sample["response"], request)
        assert len(chunk.identities) == len(chunk.items) == len(set(chunk.identities))
        return
    if isinstance(request, ActionInConcertRequest):
        chunk = parse_action_in_concert_page(sample["response"], request)
        assert len(chunk.identities) == len(chunk.items) == len(set(chunk.identities))
        return
    if kind == "live_research" and name == "stock_research_report_em":
        identities = [row["infoCode"] for row in sample["response"]["data"]]
        assert request.identity_columns == ("infoCode",)
        assert len(identities) == len(set(identities)) == len(sample["response"]["data"])
        return
    chunk = _tool.to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    assert len(chunk.identities) == len(chunk.items) == len(set(chunk.identities))


def test_goodwill_forecast_identity_includes_industry_columns() -> None:
    """商誉减值预期同一股票同一行业代码会按行业层级名重复返回，身份必须含行业名。"""
    request = _tool.registry.stock_goodwill_request(
        _tool.query_models.StockGoodwillQuery(dataset="forecast")
    )
    assert request.identity_columns == (
        "SECURITY_CODE",
        "REPORT_DATE",
        "INDUSTRY_CODE",
        "INDUSTRY_NAME",
    )
    sample = json.loads(
        (_tool._FIXTURE_DIR / "stock_goodwill_peer.json").read_text(encoding="utf-8")
    )["goodwill_forecast"]
    rows = sample["response"]["result"]["data"]
    assert len({(row["SECURITY_CODE"], row["REPORT_DATE"]) for row in rows}) == 1
    assert len({row["INDUSTRY_CODE"] for row in rows}) > 1
