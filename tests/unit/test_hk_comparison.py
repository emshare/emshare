"""港股同行比较映射、过滤修正、校验与中文 DataFrame 列。"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from em.application.dataframe import to_hk_comparison_dataframe
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.hk_market.hk_comparison.hk_comparison_em import (
    hk_comparison_request,
)
from em.domain.models import DataRecordPage
from em.domain.queries import HkComparisonQuery

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/hk_comparison_live.json"
pd = pytest.importorskip("pandas")


def _sample(key: str) -> dict:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))[key]


def _page(key: str) -> tuple[object, DataRecordPage]:
    sample = _sample(key)
    query = HkComparisonQuery(**sample["query"])
    request = replace(hk_comparison_request(query), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    return query, DataRecordPage(request.result_fields, chunk.total, chunk.items)


def test_comparison_requests_remove_corre_secucode_filter() -> None:
    for key in ("compare_growth", "compare_valuation", "compare_scale"):
        sample = _sample(key)
        query = HkComparisonQuery(**sample["query"])
        request = replace(hk_comparison_request(query), page_size=2)
        assert request.params() == sample["request"]["params"]
        assert request.params()["filter"] == '(SECUCODE="03900.HK")'
        assert "CORRE_SECUCODE" not in request.params()["filter"]
        assert request.params()["source"] == "F10"
        assert request.params()["client"] == "PC"
        assert request.url() == "https://datacenter.eastmoney.com/securities/api/data/v1/get"


def test_growth_mapping_and_corrected_total_asset_name() -> None:
    _, page = _page("compare_growth")
    assert page.total == 273
    row = page.items[0].as_dict()
    assert row["peer_code"] == "00720"
    assert row["peer_name"] == "意达利控股"
    assert row["report_date"] == "2026-06-30"
    assert row["eps_yoy"] == pytest.approx(1441.71315587477)
    assert row["eps_yoy_rank"] == 1
    assert row["revenue_yoy"] == pytest.approx(34.196872274191)
    assert row["operating_profit_yoy"] == pytest.approx(404.387337149175)
    assert row["total_asset_yoy"] == pytest.approx(-0.313779979557)
    assert row["total_asset_yoy_rank"] == 53
    assert "gross_profit" not in row


def test_valuation_and_scale_mapping() -> None:
    _, valuation = _page("compare_valuation")
    assert valuation.total == 262
    row = valuation.items[0].as_dict()
    assert row["peer_code"] == "01638"
    assert row["report_date"] == "2026-12-17"
    assert row["pe_ttm"] == pytest.approx(0.002496617794)
    assert row["pb_mrq"] == pytest.approx(0.060198397616)
    assert row["pce_lyr"] == pytest.approx(-0.457848276674)
    assert row["pe_ttm_rank"] == 1

    _, scale = _page("compare_scale")
    assert scale.total == 262
    row = scale.items[0].as_dict()
    assert row["peer_code"] == "80016"
    assert row["hk_market_value"] == pytest.approx(256308665235.3)
    assert row["total_market_cap"] == pytest.approx(256308665235.3)
    assert row["net_profit"] is None


def test_scale_gross_profit_is_mapped_as_net_profit() -> None:
    sample = _sample("compare_scale")
    query = HkComparisonQuery(**sample["query"])
    request = replace(hk_comparison_request(query), page_size=2)
    first = dict(sample["response"]["result"]["data"][0])
    first.update(
        {
            "CORRE_SECURITY_CODE": "03900",
            "CORRE_SECUCODE": "03900.HK",
            "CORRE_SECURITY_NAME": "绿城中国",
            "OPERATE_INCOME": 39481421000,
            "GROSS_PROFIT": 81715000,
        }
    )
    row = request.mapper(first).as_dict()
    assert row["net_profit"] == 81715000
    assert row["operate_income"] == 39481421000
    assert "gross_profit" not in row


def test_validation_and_dataframe_columns() -> None:
    with pytest.raises(ValueError, match="dataset"):
        hk_comparison_request(HkComparisonQuery(dataset=0))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="未知港股同行比较数据集"):
        hk_comparison_request(HkComparisonQuery(dataset="bad"))
    with pytest.raises(ValueError, match="code"):
        hk_comparison_request(HkComparisonQuery(dataset="growth", code="3900"))

    expected_sizes = {"compare_growth": 18, "compare_valuation": 26, "compare_scale": 18}
    for key, size in expected_sizes.items():
        query, page = _page(key)
        frame = to_hk_comparison_dataframe(page, query.dataset)
        assert len(frame.columns) == size
        assert len(frame) == 2
        renamed = to_hk_comparison_dataframe(page, query.dataset, {"peer_code": "同行代码"})
        assert renamed.columns[2] == "同行代码"
        empty_page = DataRecordPage(page.fields, 0, ())
        empty = to_hk_comparison_dataframe(empty_page, query.dataset)
        assert empty.empty and list(empty.columns) == list(frame.columns)
    with pytest.raises(ValueError, match="未知港股同行比较数据集"):
        to_hk_comparison_dataframe(DataRecordPage((), 0, ()), "bad")
