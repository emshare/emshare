"""F10 完整三表与股本结构的请求选择、字段目录和旧版单季分页回归。"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import pytest

from em.application import market_data, registry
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
from em.core.errors import IncompleteReportError, InvalidContentError
from em.domain.queries import (
    StockBalanceSheetQuery,
    StockBusinessCompositionQuery,
    StockCashFlowStatementQuery,
    StockFinancialIndicatorQuery,
    StockIncomeStatementQuery,
    StockShareStructureQuery,
)


def test_company_type_maps_org_type() -> None:
    assert _company_type({"ORG_TYPE": "银行"}) == "bank"
    assert _company_type({"ORG_TYPE": "证券"}) == "securities"
    assert _company_type({"ORG_TYPE": "保险"}) == "insurance"
    assert _company_type({"ORG_TYPE": "通用"}) == "general"
    assert _company_type({"ORG_TYPE": "未知"}) == "general"
    assert _company_type({"ORG_TYPE": None}) == "general"


def test_code_market_mismatch_rejected() -> None:
    cases = [
        (registry.stock_balance_sheet_request, StockBalanceSheetQuery),
        (registry.stock_income_statement_request, StockIncomeStatementQuery),
        (registry.stock_cash_flow_statement_request, StockCashFlowStatementQuery),
        (registry.stock_financial_indicator_request, StockFinancialIndicatorQuery),
        (registry.stock_share_structure_request, StockShareStructureQuery),
        (registry.stock_business_composition_request, StockBusinessCompositionQuery),
    ]
    for builder, query_type in cases:
        with pytest.raises(ValueError, match="属于 sz 市场"):
            builder(query_type(code="000001", market="sh"))
        with pytest.raises(ValueError, match="属于 sh 市场"):
            builder(query_type(code="600519", market="sz"))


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


def test_mapper_keeps_audit_opinion_as_text() -> None:
    fixture = json.loads(
        Path("tests/fixtures/eastmoney/f10_statements.json").read_text(encoding="utf-8")
    )
    for key, fieldset in (
        ("balance_yearly", "balance"),
        ("income_yearly", "income"),
        ("cashflow_yearly", "cashflow"),
    ):
        row = fixture[key]["response"]["result"]["data"][0]
        assert row["OPINION_TYPE"] == "标准无保留意见"
        assert statement_mapper(fieldset)(row).as_dict()["OPINION_TYPE"] == row["OPINION_TYPE"]


def test_mapper_rejects_known_field_from_another_statement() -> None:
    fixture = json.loads(
        Path("tests/fixtures/eastmoney/f10_statements.json").read_text(encoding="utf-8")
    )
    row = dict(fixture["balance_report"]["response"]["result"]["data"][0])
    row["TOTAL_OPERATE_INCOME"] = 1
    with pytest.raises(InvalidContentError, match="TOTAL_OPERATE_INCOME"):
        statement_mapper("balance")(row)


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


def test_legacy_cashflow_rejects_empty_batch() -> None:
    class EmptyBatchClient(_LegacyClient):
        def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
            if url.endswith("xjllbDateAjaxNew"):
                return json.dumps({"data": [{"REPORT_DATE": "2026-09-30 00:00:00"}]})
            return json.dumps({"data": None})

    query = StockCashFlowStatementQuery(code="600519", dataset="quarterly", company_type="general")
    with pytest.raises(IncompleteReportError, match="报告期批次返回空数据"):
        market_data._fetch_legacy_cashflow(EmptyBatchClient(), query, "general")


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


def _oci_row(key: str) -> dict:
    data = json.loads(
        Path("tests/fixtures/eastmoney/f10_oci_validation.json").read_text(encoding="utf-8")
    )
    sample = data[key]
    digest = hashlib.sha256(
        json.dumps(sample["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert digest == sample["response_sha256"]
    return sample["response"]["result"]["data"][0]


def _value(row: dict, field: str) -> float:
    return row.get(field) or 0


def test_oci_equations_from_real_quarters() -> None:
    """用三家公司 2026Q3 单季真实值锁定 OCI 层级与归母口径。"""
    for key in ("000002_2026Q3", "000333_2026Q3", "600519_2026Q3"):
        row = _oci_row(key)
        assert _value(row, "ABLE_OCI") + _value(row, "UNABLE_OCI") == pytest.approx(
            _value(row, "PARENT_OCI"), abs=0.01
        )
        assert _value(row, "PARENT_OCI") + _value(row, "MINORITY_OCI") == pytest.approx(
            _value(row, "OTHER_COMPRE_INCOME"), abs=0.01
        )
        assert _value(row, "NETPROFIT") + _value(row, "OTHER_COMPRE_INCOME") == pytest.approx(
            _value(row, "TOTAL_COMPRE_INCOME"), abs=0.01
        )
        assert _value(row, "PARENT_NETPROFIT") + _value(row, "PARENT_OCI") == pytest.approx(
            _value(row, "PARENT_TCI"), abs=0.01
        )
        assert _value(row, "MINORITY_INTEREST") + _value(row, "MINORITY_OCI") == pytest.approx(
            _value(row, "MINORITY_TCI"), abs=0.01
        )
        assert _value(row, "PARENT_TCI") + _value(row, "MINORITY_TCI") == pytest.approx(
            _value(row, "TOTAL_COMPRE_INCOME"), abs=0.01
        )


def test_oci_detail_mapping_from_real_quarters() -> None:
    """锁定外币折算、其他权益工具、套期储备与债权投资等明细的归属。"""
    row = _oci_row("000002_2026Q3")
    assert _value(row, "ABLE_OCI") == pytest.approx(_value(row, "CONVERT_DIFF"), abs=0.01)
    assert _value(row, "UNABLE_OCI") == pytest.approx(
        _value(row, "OTHERRIGHT_FAIRVALUE_CHANGE"), abs=0.01
    )
    row = _oci_row("000333_2026Q3")
    assert _value(row, "ABLE_OCI") == pytest.approx(
        _value(row, "RIGHTLAW_ABLE_OCI")
        + _value(row, "CASHFLOW_HEDGE_VALID")
        + _value(row, "CONVERT_DIFF"),
        abs=0.01,
    )
    row = _oci_row("600519_2026Q3")
    assert _value(row, "ABLE_OCI") == pytest.approx(
        _value(row, "CREDITOR_FAIRVALUE_CHANGE") + _value(row, "CONVERT_DIFF"),
        abs=0.01,
    )


def test_all_statement_fields_have_reviewed_labels() -> None:
    """所有三表字段必须有标签；未获官方证据的标签必须明确标注概念映射或旧准则口径。"""
    fields = {field for values in TABLE_FIELDS.values() for field in values}
    assert all(field in FIELD_LABELS for field in fields)
    assert not [field for field in fields if FIELD_LABELS[field].startswith("上游列名")]
    concept = {field for field in fields if FIELD_LABELS[field].endswith("（概念映射）")}
    assert len(concept) == 39
    assert {
        "CONSUMPTIVE_BIOLOGICAL_ASSET",
        "AGENT_BUSINESS_ASSET",
        "AGENT_BUSINESS_LIAB",
        "SUBROGATION_RECE",
        "ME_RESEARCH_EXPENSE",
        "CREDITRISK_FAIRVALUE_CHANGE",
        "OCI_BALANCE",
        "ABLE_OCI_BALANCE",
        "UNABLE_OCI_BALANCE",
        "PARENT_OCI_BALANCE",
        "PRECOMBINE_TCI",
        "EFFECT_TCI_BALANCE",
        "TCI_OTHER",
        "TCI_BALANCE",
        "LISTING_STATE",
    } <= concept
    legacy = {field for field in fields if "旧准则口径" in FIELD_LABELS[field]}
    assert {"OCI_OTHER", "PARENT_OCI_OTHER", "HMI_AFA", "OCI_OTHER_QOQ"} <= legacy
