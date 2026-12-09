"""F10 完整三表与股本结构的请求选择、字段目录和旧版单季分页回归。"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pytest

from em.application import market_data
from em.channels.eastmoney.ashare_financial_statements.f10_statement import (
    FIELD_LABELS,
    TABLE_FIELDS,
    _company_type,
    legacy_cashflow_data_request,
    legacy_cashflow_date_request,
    statement_mapper,
    statement_request,
)
from em.channels.eastmoney.ashare_financial_statements.stock_share_structure.stock_share_structure_em import (
    stock_share_structure_request,
)
from em.domain.queries import StockCashFlowStatementQuery, StockShareStructureQuery


def test_company_type_maps_org_type() -> None:
    assert _company_type({"ORG_TYPE": "银行"}) == "bank"
    assert _company_type({"ORG_TYPE": "证券"}) == "securities"
    assert _company_type({"ORG_TYPE": "保险"}) == "insurance"
    assert _company_type({"ORG_TYPE": "通用"}) == "general"
    assert _company_type({"ORG_TYPE": "未知"}) == "general"
    assert _company_type({"ORG_TYPE": None}) == "general"


@pytest.mark.parametrize(
    "statement,dataset,company_type,expected",
    [
        ("balance", "report", "general", "RPT_F10_FINANCE_GBALANCE"),
        ("balance", "yearly", "bank", "RPT_F10_FINANCE_BBALANCE"),
        ("income", "report", "securities", "RPT_F10_FINANCE_SINCOME"),
        ("income", "quarterly", "insurance", "RPT_F10_FINANCE_IINCOMEQC"),
        ("cashflow", "report", "general", "RPT_F10_FINANCE_GCASHFLOW"),
        ("cashflow", "yearly", "bank", "RPT_F10_FINANCE_BCASHFLOW"),
    ],
)
def test_report_selection(statement, dataset, company_type, expected) -> None:
    request = statement_request(statement, dataset, "600519", "sh", company_type)
    assert request.report == expected


def test_yearly_filter_and_date_range() -> None:
    request = statement_request(
        "balance", "yearly", "600519", "sh", "general", "20200101", "20251231"
    )
    assert '(REPORT_TYPE="年报")' in request.filter
    assert "(REPORT_DATE>='2020-01-01')" in request.filter
    assert "(REPORT_DATE<='2025-12-31')" in request.filter
    assert request.sort_columns == ("REPORT_DATE",)
    assert request.sort_types == (-1,)
    assert request.identity_columns == ("SECUCODE", "REPORT_DATE")


def test_field_catalog_covers_all_datasets() -> None:
    assert len(TABLE_FIELDS["balance"]) == 428
    assert len(TABLE_FIELDS["income"]) == 278
    assert len(TABLE_FIELDS["income_quarterly"]) == 401
    assert len(TABLE_FIELDS["cashflow"]) == 470
    assert len(TABLE_FIELDS["cashflow_quarterly"]) == 675
    assert all(field in FIELD_LABELS for fields in TABLE_FIELDS.values() for field in fields)
    first = TABLE_FIELDS["balance"][:12]
    assert first[0] == "SECUCODE" and "REPORT_DATE" in first


def test_mapper_preserves_missing_industry_fields_as_none() -> None:
    mapper = statement_mapper("balance")
    record = mapper(
        {
            "SECUCODE": "600036.SH",
            "SECURITY_CODE": "600036",
            "SECURITY_NAME_ABBR": "招商银行",
            "REPORT_DATE": "2026-09-30 00:00:00",
            "NOTICE_DATE": "2026-10-31 00:00:00",
            "TOTAL_ASSETS": 100,
        }
    )
    values = record.as_dict()
    assert values["SECUCODE"] == "600036.SH"
    assert values["REPORT_DATE"] == "2026-09-30"
    assert values["NOTICE_DATE"] == "2026-10-31"
    assert values["TOTAL_ASSETS"] == 100
    assert values["ACCOUNTS_PAYABLE"] is None


def test_share_structure_request_and_mapping() -> None:
    request = stock_share_structure_request(StockShareStructureQuery(code="603392"))
    fixture = json.loads(
        Path("tests/fixtures/eastmoney/f10_statements.json").read_text(encoding="utf-8")
    )
    row = fixture["share_structure"]["response"]["result"]["data"][0]
    values = request.mapper(row).as_dict()
    assert values["change_date"] == "2025-12-17"
    assert values["total_shares"] == 1264392804
    assert values["free_shares"] == 1264392804
    assert values["change_reason"] == "回购"


def test_legacy_request_parameters() -> None:
    request = legacy_cashflow_data_request("600519", "sh", "general", ("2026-09-30", "2026-06-30"))
    params = request.params_dict()
    assert request.url().endswith("/PC_HSF10/NewFinanceAnalysis/xjllbAjaxNew")
    assert params["companyType"] == "4"
    assert params["reportType"] == "2"
    assert params["dates"] == "2026-09-30,2026-06-30"
    dates = legacy_cashflow_date_request("600519", "sh", "bank")
    assert dates.params_dict()["companyType"] == "3"


class _LegacyClient:
    def __init__(self) -> None:
        self.calls: list[dict[str, str]] = []

    def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
        self.calls.append(dict(params))
        if url.endswith("xjllbDateAjaxNew"):
            rows = [
                {"REPORT_DATE": f"{value} 00:00:00"}
                for value in (
                    "2026-09-30",
                    "2026-06-30",
                    "2026-03-31",
                    "2025-12-31",
                    "2025-09-30",
                    "2025-06-30",
                )
            ]
            return json.dumps({"data": rows})
        dates = params["dates"].split(",")
        rows = [
            {
                "SECUCODE": "600519.SH",
                "SECURITY_CODE": "600519",
                "SECURITY_NAME_ABBR": "贵州茅台",
                "REPORT_DATE": f"{value} 00:00:00",
                "NETCASH_OPERATE": index,
            }
            for index, value in enumerate(dates)
        ]
        return json.dumps({"data": rows})


def test_legacy_cashflow_batches_dates_and_filters_range() -> None:
    client = _LegacyClient()
    query = StockCashFlowStatementQuery(
        code="600519", dataset="quarterly", company_type="general", start_date="20250601"
    )
    page = market_data._fetch_legacy_cashflow(client, query, "general")
    assert page.total == len(page.items) == 6
    assert page.fields == TABLE_FIELDS["cashflow_quarterly"]
    assert [item.as_dict()["REPORT_DATE"] for item in page.items] == [
        "2026-09-30",
        "2026-06-30",
        "2026-03-31",
        "2025-12-31",
        "2025-09-30",
        "2025-06-30",
    ]
    detail_calls = [call for call in client.calls if call.get("reportType") == "2"]
    assert [call["dates"] for call in detail_calls] == [
        "2026-09-30,2026-06-30,2026-03-31,2025-12-31,2025-09-30",
        "2025-06-30",
    ]


def test_legacy_cashflow_rejects_duplicate_identity() -> None:
    class DuplicateClient(_LegacyClient):
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            if url.endswith("xjllbDateAjaxNew"):
                return json.dumps({"data": [{"REPORT_DATE": "2026-09-30 00:00:00"}]})
            row = {
                "SECUCODE": "600519.SH",
                "SECURITY_CODE": "600519",
                "SECURITY_NAME_ABBR": "贵州茅台",
                "REPORT_DATE": "2026-09-30 00:00:00",
            }
            return json.dumps({"data": [row, row]})

    query = StockCashFlowStatementQuery(code="600519", dataset="quarterly", company_type="general")
    with pytest.raises(Exception, match="记录身份重复"):
        market_data._fetch_legacy_cashflow(DuplicateClient(), query, "general")


def test_query_rejects_invalid_dataset_and_company_type() -> None:
    with pytest.raises(ValueError, match="dataset"):
        statement_request("balance", "quarterly", "600519", "sh", "general")
    with pytest.raises(ValueError, match="company_type"):
        statement_request("income", "report", "600519", "sh", "unknown")
    with pytest.raises(ValueError, match="code"):
        statement_request("income", "report", "60051", "sh", "general")


def test_share_structure_query_values() -> None:
    assert asdict(StockShareStructureQuery()) == {"code": "603392", "market": "sh"}
