"""港股历史主要指标与三表映射、分页口径、校验与中文 DataFrame 列。"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from em.application.dataframe import (
    to_hk_financial_indicator_dataframe,
    to_hk_financial_report_dataframe,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.hk_market.hk_financial_indicator.hk_financial_indicator_em import (
    fetch_hk_financial_indicator,
)
from em.channels.eastmoney.hk_market.hk_financial_report.hk_financial_report_em import (
    hk_financial_report_request,
)
from em.domain.models import DataRecordPage
from em.domain.queries import HkFinancialIndicatorQuery, HkFinancialReportQuery

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"
_INDICATOR = _FIXTURES / "hk_financial_indicator_live.json"
_REPORT = _FIXTURES / "hk_financial_report_live.json"
pd = pytest.importorskip("pandas")


class _FixtureClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == dict(params)
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _indicator_page(key: str) -> DataRecordPage:
    sample = json.loads(_INDICATOR.read_text(encoding="utf-8"))[key]
    client = _FixtureClient(sample["requests"])
    page = fetch_hk_financial_indicator(client, HkFinancialIndicatorQuery(**sample["query"]))
    assert client._pending == []
    return page


def _report_page(key: str) -> tuple[HkFinancialReportQuery, DataRecordPage]:
    sample = json.loads(_REPORT.read_text(encoding="utf-8"))[key]
    query = HkFinancialReportQuery(**sample["query"])
    request = replace(hk_financial_report_request(query), page_size=2)
    assert request.params() == sample["request"]["params"]
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    return query, DataRecordPage(request.result_fields, chunk.total, chunk.items)


def test_indicator_annual_and_period_currency_override() -> None:
    sample = json.loads(_INDICATOR.read_text(encoding="utf-8"))
    annual_req = sample["annual"]["requests"][0]["params"]
    period_req = sample["period"]["requests"][0]["params"]
    assert annual_req["filter"] == '(SECUCODE="00700.HK")(DATE_TYPE_CODE="001")'
    assert period_req["filter"] == '(SECUCODE="00700.HK")'
    assert annual_req["columns"] == "HKF10_FN_MAININDICATOR"

    annual = _indicator_page("annual")
    assert annual.total == 25
    first = annual.items[0].as_dict()
    assert first["report_date"] == "2025-12-31"
    assert first["date_type_code"] == "001"
    assert first["operate_income"] == 751766000000
    assert first["roe_avg"] == pytest.approx(21.134746439818)
    assert first["currency"] == "人民币"
    assert first["is_cny_code"] == "0"
    assert first["start_date"] == "2025-01-01"
    assert all(item.as_dict()["currency"] == "人民币" for item in annual.items)

    period = _indicator_page("period")
    assert period.total == 97
    row = period.items[0].as_dict()
    assert row["report_date"] == "2026-09-30"
    assert row["date_type_code"] == "004"
    assert row["basic_eps"] == 19.697
    assert row["gross_profit_ratio"] == pytest.approx(56.789504731514)
    assert row["currency"] == "人民币"
    assert all(item.as_dict()["currency"] == "人民币" for item in period.items)


def test_indicator_validation_and_empty() -> None:
    with pytest.raises(ValueError, match="dataset"):
        fetch_hk_financial_indicator(
            _FixtureClient([]),
            HkFinancialIndicatorQuery(dataset=0),  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError, match="未知港股历史指标数据集"):
        fetch_hk_financial_indicator(_FixtureClient([]), HkFinancialIndicatorQuery(dataset="bad"))
    with pytest.raises(ValueError, match="code"):
        fetch_hk_financial_indicator(
            _FixtureClient([]), HkFinancialIndicatorQuery(dataset="annual", code="700")
        )

    class _EmptyClient:
        def get_text(self, *_args, **_kwargs):
            return json.dumps({"code": 0, "success": True, "result": None})

    page = fetch_hk_financial_indicator(_EmptyClient(), HkFinancialIndicatorQuery(dataset="annual"))
    assert page.total == 0 and page.items == ()
    assert "currency" in page.fields


def test_report_request_columns_and_filters() -> None:
    annual_sample = json.loads(_REPORT.read_text(encoding="utf-8"))["balance_annual"]
    period_sample = json.loads(_REPORT.read_text(encoding="utf-8"))["balance_period"]
    annual_params = replace(
        hk_financial_report_request(HkFinancialReportQuery(dataset="balance_annual")),
        page_size=2,
    ).params()
    period_params = replace(
        hk_financial_report_request(HkFinancialReportQuery(dataset="balance_period")),
        page_size=2,
    ).params()
    assert annual_params == annual_sample["request"]["params"]
    assert period_params == period_sample["request"]["params"]
    assert annual_params["filter"] == '(SECUCODE="00700.HK")(DATE_TYPE_CODE="001")'
    assert period_params["filter"] == '(SECUCODE="00700.HK")'
    assert "STD_REPORT_DATE" in annual_params["columns"]
    income_params = hk_financial_report_request(
        HkFinancialReportQuery(dataset="income_annual")
    ).params()
    assert "START_DATE" in income_params["columns"]
    assert "STD_REPORT_DATE" not in income_params["columns"]
    cashflow_params = hk_financial_report_request(
        HkFinancialReportQuery(dataset="cashflow_period")
    ).params()
    assert cashflow_params["filter"] == '(SECUCODE="00700.HK")'
    assert "START_DATE" in cashflow_params["columns"]


def test_report_mapping_across_six_datasets() -> None:
    expectations = {
        "balance_annual": (1124, "2025-12-31", "001", "004001002", "物业厂房及设备", 149905000000),
        "balance_period": (4343, "2026-09-30", "004", "004001002", "物业厂房及设备", 242500000000),
        "income_annual": (585, "2025-12-31", "001", "004001001", "营业额", 743689000000),
        "income_period": (2268, "2026-09-30", "004", "004001001", "营业额", 601461000000),
        "cashflow_annual": (
            963,
            "2025-12-31",
            "001",
            "001001",
            "除税前溢利(业务利润)",
            277249000000,
        ),
        "cashflow_period": (1816, "2026-09-30", "004", "003999", "经营业务现金净额", 156713000000),
    }
    for key, (total, report_date, type_code, item_code, item_name, amount) in expectations.items():
        _, page = _report_page(key)
        assert page.total == total
        row = page.items[0].as_dict()
        assert row["report_date"] == report_date
        assert row["date_type_code"] == type_code
        assert row["std_item_code"] == item_code
        assert row["std_item_name"] == item_name
        assert row["amount"] == amount
        if key.startswith("balance"):
            assert row["std_report_date"] == report_date
            assert "start_date" not in row
        else:
            assert row["start_date"] == "2025-01-01" if key.endswith("annual") else "2026-01-01"
            assert "std_report_date" not in row


def test_financial_dataframes_full_columns_custom_and_empty() -> None:
    annual = _indicator_page("annual")
    indicator_frame = to_hk_financial_indicator_dataframe(annual, "annual")
    assert len(indicator_frame.columns) == 36
    assert indicator_frame.iloc[0]["财报币种"] == "人民币"
    assert "每股经营现金流（报告期币种/股）" in indicator_frame.columns
    assert "营业总收入（报告期币种）" in indicator_frame.columns
    assert "归母净利润（报告期币种）" in indicator_frame.columns
    assert (
        to_hk_financial_indicator_dataframe(annual, "annual", {"name": "简称"}).iloc[0]["简称"]
        == "腾讯控股"
    )
    empty_indicator = to_hk_financial_indicator_dataframe(
        DataRecordPage(annual.fields, 0, ()), "annual"
    )
    assert empty_indicator.empty and list(empty_indicator.columns) == list(indicator_frame.columns)
    with pytest.raises(ValueError, match="未知港股历史指标数据集"):
        to_hk_financial_indicator_dataframe(annual, "bad")

    query, page = _report_page("balance_annual")
    frame = to_hk_financial_report_dataframe(page, query.dataset)
    assert len(frame.columns) == 11
    assert frame.iloc[0]["项目名称"] == "物业厂房及设备"
    renamed = to_hk_financial_report_dataframe(
        page, query.dataset, {"amount": "金额（报告期币种）"}
    )
    assert renamed.columns[9] == "金额（报告期币种）"
    empty_page = DataRecordPage(page.fields, 0, ())
    empty = to_hk_financial_report_dataframe(empty_page, query.dataset)
    assert empty.empty and list(empty.columns) == list(frame.columns)
    with pytest.raises(ValueError, match="未知港股三表数据集"):
        to_hk_financial_report_dataframe(page, "bad")


def test_registry_exposes_hk_financial_indicator_request() -> None:
    from em.application import registry
    from em.channels.eastmoney.hk_market.hk_financial_indicator.hk_financial_indicator_em import (
        HkFinancialIndicatorRequest,
        hk_financial_indicator_request,
    )

    assert registry.hk_financial_indicator_request is hk_financial_indicator_request
    request = hk_financial_indicator_request(
        HkFinancialIndicatorQuery(dataset="annual", code="00700")
    )
    assert request == HkFinancialIndicatorRequest(dataset="annual", code="00700")
