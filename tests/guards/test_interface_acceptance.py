"""从注册表自动验收每个新增接口 / dataset，不依赖另添接口名测试清单。"""

from __future__ import annotations

import importlib.util
import json
import re
from dataclasses import fields as dataclass_fields
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

import em
from em.application import dataframe, market_data
from em.channels.eastmoney.datacenter import to_report_chunk
from em.core.errors import InvalidContentError
from em.core.settings import Settings
from em.domain.models import DataRecordPage, ReportPage

_ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "_acceptance_docs", _ROOT / "tools/gen_interface_doc.py"
)
assert _spec is not None and _spec.loader is not None
_tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tool)
_CASES = [
    (name, key)
    for name, (kind, _, keys, _) in _tool._SAMPLE_SPECS.items()
    if kind == "live_report"
    for key in keys.split(",")
]


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_new_public_dataframe_contract(name, key, monkeypatch) -> None:
    """完整中文列、顺序、真实值、自定义列名和空结果都经公开函数验证。"""
    _, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    sample = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))[key]
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    query = query_type(**sample["query"])
    request_builder = getattr(_tool.registry, f"{name.removesuffix('_em')}_request")
    expected_request = request_builder(query)
    chunk = _tool.to_report_chunk(sample["response"], expected_request.mapper)
    page = (
        DataRecordPage(expected_request.result_fields, chunk.total, chunk.items)
        if expected_request.result_fields
        else ReportPage(chunk.total, chunk.items)
    )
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
        assert request.result_fields == expected_request.result_fields
        assert request.latest_of == expected_request.latest_of
        assert request.identity_columns == expected_request.identity_columns
        return state["page"]

    monkeypatch.setattr(market_data, "_build_client", build_client)
    monkeypatch.setattr(market_data, "fetch_data_records", fetch)
    monkeypatch.setattr(market_data, "fetch_report", fetch)
    variant = _tool.interface_info(name)["dataframe_variant"]
    assert name in em.__all__ and variant in em.__all__, "两种公开入口均需导出"
    public = getattr(em, variant)
    assert getattr(em, name)(query, settings) == page
    frame = public(query, settings)
    naming = getattr(dataframe, f"{name.removesuffix('_em').upper()}_COLUMNS_ZH")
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
    _, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    sample = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))[key]
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    request_builder = getattr(_tool.registry, f"{name.removesuffix('_em')}_request")
    request = request_builder(query_type(**sample["query"]))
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


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_named_mappings_reject_missing_fields_but_preserve_explicit_nulls(name, key) -> None:
    _, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    sample = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))[key]
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    request = getattr(_tool.registry, f"{name.removesuffix('_em')}_request")(
        query_type(**sample["query"])
    )
    if request.columns == ("ALL",):
        return
    row = sample["response"]["result"]["data"][0]
    # 请求选择的展示、筛选和身份字段都必须存在；行情派生列也必须检查。
    required = set(request.columns)
    required.update(
        value.split("~", 1)[0]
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
    _, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    sample = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))[key]
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    original = query_type(**sample["query"])
    monkeypatch.setattr(
        market_data, "_build_client", lambda _: pytest.fail("非法查询不得创建客户端")
    )
    for field in dataclass_fields(original):
        for bad in (0, False, 20261202, 1.5, [], {}, b"20261202"):
            query = replace(original, **{field.name: bad})
            with pytest.raises(ValueError, match=field.name):
                getattr(em, name)(query)


@pytest.mark.parametrize("name,key", _CASES, ids=[f"{name}/{key}" for name, key in _CASES])
def test_registered_reports_have_real_unique_identity_columns(name, key) -> None:
    _, fixture, _, _ = _tool._SAMPLE_SPECS[name]
    sample = json.loads((_tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))[key]
    query_type = getattr(_tool.query_models, _tool._LIVE_QUERY_TYPES[name])
    request = getattr(_tool.registry, f"{name.removesuffix('_em')}_request")(
        query_type(**sample["query"])
    )
    assert request.identity_columns, "本批报表必须声明真实上游身份，不能只检查条数"
    chunk = _tool.to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    assert len(chunk.identities) == len(chunk.items) == len(set(chunk.identities))
