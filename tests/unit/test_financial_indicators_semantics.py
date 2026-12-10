"""以独立三表及正式财报固定金额复核指标，避免用当前映射反推期望值。"""

import base64
import gzip
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import pytest

from em.application.registry import FINANCIAL_INDICATOR_SCHEMAS, stock_financial_indicator_request
from em.domain.queries import StockFinancialIndicatorQuery

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"


@pytest.fixture(scope="module")
def evidence() -> dict[str, Any]:
    with gzip.open(_FIXTURES / "financial_indicators_field_evidence.json.gz", "rt") as file:
        return json.load(file)


@pytest.fixture(scope="module")
def examples() -> dict[str, Any]:
    return json.loads((_FIXTURES / "financial_indicators.json").read_text())


@pytest.fixture(scope="module")
def validation() -> dict[str, Any]:
    with gzip.open(_FIXTURES / "financial_indicators_validation.json.gz", "rt") as file:
        return json.load(file)


def _data(raw: dict[str, Any], dataset: str = "report") -> dict[str, Any]:
    return (
        stock_financial_indicator_request(StockFinancialIndicatorQuery(dataset=dataset))
        .mapper(raw)
        .as_dict()
    )


def _raw(examples: dict[str, Any], case: str) -> dict[str, Any]:
    return examples[case]["response"]["result"]["data"][0]


def test_quarterly_field_findings_cover_official_labels_and_metadata_boundaries(
    evidence: dict[str, Any], examples: dict[str, Any], validation: dict[str, Any]
) -> None:
    schema = FINANCIAL_INDICATOR_SCHEMAS["quarterly"]
    findings = {
        item["source"]: item
        for item in evidence["root"]["findings"]
        if item.get("dataset") == "quarterly"
    }
    assert set(findings) == {field.source for field in schema}
    raw = _raw(examples, "financial_indicator_quarterly")
    page = evidence["root"]["quarterly_labels"]
    captures = evidence["official_quarterly_frontend_2026_12_08"]["captures"]
    official_raw = next(
        row
        for row in captures["single_quarter"]["response"]["data"]
        if row["REPORT_DATE"] == raw["REPORT_DATE"]
    )
    official_report_raw = next(
        row
        for row in captures["report_period"]["response"]["data"]
        if row["REPORT_DATE"] == raw["REPORT_DATE"]
    )
    official_rows = re.findall(r"<tr\b[^>]*>.*?</tr>", page["content"], flags=re.DOTALL)

    identifier_sources = {
        "SECUCODE",
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "ORG_CODE",
        "REPORT_DATE",
        "SECURITY_TYPE_CODE",
    }
    for field in schema:
        finding = findings[field.source]
        assert finding["verified"] is True
        assert finding["field"] == field.field
        assert finding["label"] == field.label
        assert finding["unit"] == field.unit
        if field.source in official_raw:
            expected_value = official_raw[field.source]
            assert finding["expected_value_source"] == (
                "official_quarterly_frontend_2026_12_08.captures.single_quarter"
            )
        elif field.source == "SECURITY_TYPE_CODE":
            expected_value = official_report_raw[field.source]
            assert finding["expected_value_source"] == (
                "official_quarterly_frontend_2026_12_08.captures.report_period"
            )
        else:
            assert field.source == "SEASON_LABEL"
            expected_value = {
                "03-31": "一季度",
                "06-30": "二季度",
                "09-30": "三季度",
                "12-31": "四季度",
            }[raw["REPORT_DATE"][5:10]]
            assert finding["expected_value_source"].startswith(
                "REPORT_DATE calendar quarter mapping"
            )
        assert finding["expected_value"] == expected_value
        assert expected_value == raw[field.source]
        assert finding["evidence_sha256"] == page["content_sha256"]

        if finding["official_template_row"]:
            assert field.source not in identifier_sources | {"SEASON_LABEL"}
            assert finding["official_display_unit"] in {"元", "%"}
            assert any(
                finding["official_label"] in row
                and f"value.{field.source}" in row
                and f"({finding['official_display_unit']})" in row
                for row in official_rows
            ), field.source
        elif field.source in identifier_sources:
            assert finding["evidence_kind"] in {
                "security_identifier",
                "security_metadata",
                "organization_identifier",
                "period_identifier",
                "security_classification",
            }
            assert finding["official_label"] is None
        else:
            assert field.source == "SEASON_LABEL"
            assert finding["evidence_kind"] == "upstream_quarter_label"
            assert finding["official_label"] is None

    quarter_name = {
        "03-31": "一季度",
        "06-30": "二季度",
        "09-30": "三季度",
        "12-31": "四季度",
    }
    checked_rows = 0
    checked_identities: set[tuple[str, str]] = set()
    for case_name, case in validation["cases"].items():
        if not case_name.endswith("_quarterly"):
            continue
        for call in case["calls"]:
            for row in (call["response"].get("result") or {}).get("data", ()):
                date = row["REPORT_DATE"][:10]
                assert row["SEASON_LABEL"] == quarter_name[date[5:]]
                checked_rows += 1
                checked_identities.add((row["SECUCODE"], date))
    assert checked_rows == 319  # 含有边界筛选重复捕获的两个记录
    assert len(checked_identities) == 317


def test_quarterly_values_match_the_live_official_f10_endpoint(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    captures = evidence["official_quarterly_frontend_2026_12_08"]["captures"]
    official_rows = captures["single_quarter"]["response"]["data"]
    report_rows = captures["report_period"]["response"]["data"]
    data_center_rows = {
        row["REPORT_DATE"]: row
        for call in validation["cases"]["normal_quarterly"]["calls"]
        for row in call["response"]["result"]["data"]
    }
    report_by_date = {row["REPORT_DATE"]: row for row in report_rows}
    schema = FINANCIAL_INDICATOR_SCHEMAS["quarterly"]
    common_sources = tuple(field.source for field in schema if field.source in official_rows[0])
    assert len(common_sources) == 24
    assert len(official_rows) == 9
    assert captures["single_quarter"]["response"]["count"] == 23

    for official in official_rows:
        date = official["REPORT_DATE"]
        upstream = data_center_rows[date]
        for source in common_sources:
            assert upstream[source] == official[source], (date, source)
        assert upstream["SECURITY_TYPE_CODE"] == report_by_date[date]["SECURITY_TYPE_CODE"]
        season = {
            "03-31": "一季度",
            "06-30": "二季度",
            "09-30": "三季度",
            "12-31": "四季度",
        }[date[5:10]]
        assert upstream["SEASON_LABEL"] == season


def test_report_values_match_the_live_official_f10_endpoint(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    capture_sets = {
        "normal_report": evidence["official_quarterly_frontend_2026_12_08"]["captures"][
            "report_period"
        ],
        "bank_report": evidence["official_industry_frontend_2026_12_08"]["captures"]["bank"],
        "broker_report": evidence["official_industry_frontend_2026_12_08"]["captures"]["broker"],
        "insurance_report": evidence["official_industry_frontend_2026_12_08"]["captures"][
            "insurance"
        ],
    }
    schema = FINANCIAL_INDICATOR_SCHEMAS["report"]
    all_official_fields: set[str] = set()
    for case_name, capture in capture_sets.items():
        official_response = capture["response"]
        official_rows = official_response["data"]
        case = validation["cases"][case_name]
        data_center_rows = {
            row["REPORT_DATE"]: row
            for call in case["calls"]
            for row in call["response"]["result"]["data"]
        }
        common_sources = tuple(field.source for field in schema if field.source in official_rows[0])
        assert len(common_sources) == 141
        assert len(official_rows) == 9
        assert official_response["count"] == case["total"]
        all_official_fields.update(common_sources)

        for official in official_rows:
            date = official["REPORT_DATE"]
            upstream = data_center_rows[date]
            assert all(source in upstream for source in common_sources)
            for source in common_sources:
                assert upstream[source] == official[source], (case_name, date, source)

    # The remaining 24 fields are absent from this frontend response and must
    # therefore have standalone statement/report/formula evidence.
    finding_sources = {
        item["source"]
        for item in evidence["root"]["findings"]
        if item.get("dataset", "report") == "report"
    }
    for group in ("finance", "ratios", "general", "roic_fcff"):
        findings = evidence[group]["findings"]
        findings = findings.get("findings", []) if isinstance(findings, dict) else findings
        finding_sources.update(item["source"] for item in findings)
    finding_sources.add(evidence["isbz"]["findings"]["source"])
    assert {field.source for field in schema} - all_official_fields <= finding_sources


def _sample_row(sample: dict[str, Any], code: str, report_date: str) -> dict[str, Any]:
    return next(
        row
        for row in sample["response"]["result"]["data"]
        if row["SECUCODE"] == code and row["REPORT_DATE"][:10] == report_date
    )


def _history_row(validation: dict[str, Any], case: str, report_date: str) -> dict[str, Any]:
    return next(
        row
        for call in validation["cases"][case]["calls"]
        for row in call["response"]["result"]["data"]
        if row["REPORT_DATE"][:10] == report_date
    )


def test_independent_evidence_keeps_request_response_and_document_hashes(
    evidence: dict[str, Any],
) -> None:
    """覆盖证据包内所有采集记录，不以手写固定记录清单限制后续新增证据。"""

    def check(node: Any) -> None:
        if isinstance(node, list):
            for child in node:
                check(child)
        elif isinstance(node, dict):
            if "response_sha256" in node:
                if "response" in node:
                    encoded = json.dumps(
                        node["response"], ensure_ascii=False, separators=(",", ":")
                    ).encode()
                    request = node.get("request")
                    if request is not None:
                        assert request["url"].startswith("https://")
                        assert request.get("params") is not None
                    else:
                        request_url = node.get("request_url") or node.get("url")
                        assert request_url.startswith("https://")
                        assert node["params"]
                else:
                    encoded = node["response_content"].encode()
                    assert node["url"].startswith(("https://", "http://"))
                assert hashlib.sha256(encoded).hexdigest() == node["response_sha256"]
                assert node["captured_at"]
            if "body_base64" in node:
                body = base64.b64decode(node["body_base64"], validate=True)
                assert hashlib.sha256(body).hexdigest() == node["body_sha256"]
                assert node["source_url"].startswith("https://")
                assert node["captured_at"] and node["time_basis"]
                assert body.startswith(b"%PDF-")
            if "content_sha256" in node and "content" in node:
                assert (
                    hashlib.sha256(node["content"].encode()).hexdigest() == node["content_sha256"]
                )
            if "response_content_sha256" in node and "response_content" in node:
                assert (
                    hashlib.sha256(node["response_content"].encode()).hexdigest()
                    == node["response_content_sha256"]
                )
            if "is_bz_present" in node:
                assert node["is_bz_present"] is False
                assert len(node["content_sha256"]) == 64
                assert node["captured_at"] and node["time_basis"]
            for child in node.values():
                check(child)

    check(evidence)


def test_researched_metadata_matches_verification_status(evidence: dict[str, Any]) -> None:
    findings = list(evidence["root"]["findings"])
    for name in (
        "finance",
        "ratios",
        "general",
        "roic_fcff",
        "pending_field_resolution_2026_12_10",
    ):
        if name not in evidence:
            continue
        group = evidence[name]["findings"]
        findings.extend(group if isinstance(group, list) else group["findings"])
    if "isbz" in evidence:
        findings.append(evidence["isbz"]["findings"])
    # 独立复核晚于最初的三表样本，取每字段最后一个研究结论；研发方向另有固定断言。
    reviewed = {(item.get("dataset", "report"), item["source"]): item for item in findings}
    for dataset, schema in FINANCIAL_INDICATOR_SCHEMAS.items():
        for field in schema:
            item = reviewed.get((dataset, field.source))
            if item is None:
                continue
            status = str(item.get("status", ""))
            verified = item.get("verified") is True or status.startswith("verified")
            if verified:
                assert field.field == item["field"], field.source
                assert field.label == item["label"], field.source
                assert field.unit == item["unit"], field.source
                assert "未核实" not in field.label, field.source
                assert "未核实" not in field.unit, field.source
            else:
                assert field.field == field.source.lower(), field.source
                assert field.label == f"原始上游字段 {field.source}（未核实）"
                assert "未核实" in field.unit


def test_new_report_field_ledger_is_complete_and_traceable(
    evidence: dict[str, Any],
) -> None:
    """每个新登记的报告期字段都单独记录证据维度。"""
    ledger = evidence["report_unrecorded_field_ledger_2026_12_08"]
    fields = {item["source"]: item for item in ledger["fields"]}
    report_sources = {field.source for field in FINANCIAL_INDICATOR_SCHEMAS["report"]}
    assert len(fields) == 72
    previous_sources = {evidence["isbz"]["findings"]["source"]}
    for group in ("root", "finance", "ratios", "general", "roic_fcff"):
        previous = evidence[group]["findings"]
        previous = previous["findings"] if isinstance(previous, dict) else previous
        previous_sources.update(
            item["source"] for item in previous if item.get("dataset", "report") == "report"
        )
    assert set(fields) == report_sources - previous_sources
    assert ledger["reviewed_at"]
    assert ledger["time_basis"].startswith("actual")
    for source, item in fields.items():
        assert item["cross_endpoint_value_check"]
        assert item["evidence_refs"]
        assert item["acceptance_status"]
        assert item["period_basis"]
        assert item["period_basis_status"]
        assert item["formula_status"]
        if item["acceptance_status"].startswith("verified"):
            assert item["independent_checks"], source
            assert item["independent_expected_value"] is not None, source


def test_common_and_industry_independent_reviews_keep_fixed_expectations(
    evidence: dict[str, Any],
) -> None:
    common = {
        item["source"]: item
        for item in evidence["report_common_independent_review_2026_12_08"]["findings"]
    }
    assert common["EPSKCJB"]["independent_expected_value"] == 0.32
    assert common["ROEJQ"]["independent_expected_value"] == 4.54
    assert common["ROEKCJQ"]["independent_expected_value"] == 4.01
    for source in ("EPSKCJB", "ROEJQ", "ROEKCJQ"):
        assert common[source]["match"] is True
    assert common["YSZKYYSR"]["status"] == "label_denominator_conflict"
    assert common["YSZKYYSR"]["independent_expected_value"] is not None
    resolved = {
        item["source"]: item for item in evidence["pending_field_resolution_2026_12_10"]["findings"]
    }
    assert resolved["YSZKYYSR"]["status"] == "verified_official_label_and_independent_denominator"
    assert resolved["YSZKYYSR"]["label"] == "预收账款/营业收入"
    yszk = evidence["pending_field_resolution_2026_12_10"]["independent_checks"]["YSZKYYSR"]
    assert round(yszk["advance_receipts"] / yszk["operating_income"], 12) == round(
        yszk["upstream"], 12
    )
    expected_status = {
        "TOTALOPERATEREVETZ": "formula_verified_in_captured_history",
        "PARENTNETPROFITTZ": "formula_verified_in_captured_history",
        "KCFJCXSYJLRTZ": "formula_matches_samples_with_historical_limits",
        "YYZSRGDHBZC": "formula_verified_in_captured_history",
        "NETPROFITRPHBZC": "formula_matches_samples_with_historical_limits",
        "KFJLRGDHBZC": "formula_matches_samples_with_historical_limits",
    }
    assert {source: common[source]["status"] for source in expected_status} == expected_status

    industry = {
        item["source"]: item for item in evidence["report_industry_review_2026_12_08"]["fields"]
    }
    assert industry["LTDRR"]["independent_expected_value"]["value"] == pytest.approx(
        0.726487538492, rel=1e-12
    )
    assert industry["JZBJZC"]["independent_expected_value"]["value_pct"] == 64.73
    for source in (
        "COMPENSATE_EXPENSE",
        "YYFXZB",
        "JJYWFXZB",
        "ZQZYYWFXZB",
        "ZQCXYWFXZB",
        "RZRQYWFXZB",
    ):
        assert not industry[source]["status"].startswith("verified")
    assert resolved["EARNED_PREMIUM"]["status"] == "verified_with_scope_limitation"
    assert resolved["COMPENSATE_EXPENSE"]["status"] == "verified_with_scope_limitation"
    for source in ("YYFXZB", "JJYWFXZB", "ZQZYYWFXZB", "ZQCXYWFXZB", "RZRQYWFXZB"):
        assert resolved[source]["status"] == "verified_official_label_unit_without_nonnull_sample"
    checks = evidence["pending_field_resolution_2026_12_10"]["independent_checks"]
    assert checks["EARNED_PREMIUM"]["matched_values"] == [739933000000, 422944000000]
    assert checks["COMPENSATE_EXPENSE"]["matched_values"] == [
        152267000000,
        268854000000,
        282122000000,
    ]
    assert industry["TOTAL_ROI"]["independent_expected_value"]["value_pct"] == 2.5
    assert industry["TOTAL_ROI"]["status"] == "verified_with_scope_limitation"


def test_all_191_fields_have_explicit_acceptance_and_evidence(evidence: dict[str, Any]) -> None:
    matrix = evidence["field_acceptance_matrix_2026_12_08"]
    rows = matrix["rows"]
    expected = {
        (dataset, field.source)
        for dataset, schema in FINANCIAL_INDICATOR_SCHEMAS.items()
        for field in schema
    }
    assert len(rows) == len(expected) == 191
    assert {(row["dataset"], row["source"]) for row in rows} == expected
    assert len(matrix["pending_fields"]) == 0
    assert sum(row["status"].startswith("verified") for row in rows) == 191
    for row in rows:
        assert row["limitation"]
        assert row["evidence_refs"]
        for ref in row["evidence_refs"]:
            node = evidence
            for key in ref:
                node = node[key]
            assert node["source"] == row["source"]


def test_new_report_formulas_use_independent_statement_inputs(
    evidence: dict[str, Any], examples: dict[str, Any]
) -> None:
    statements = evidence["root"]["statements"]
    b, i, c = (
        statements[name]["response"]["result"]["data"][0]
        for name in ("balance", "income", "cash_flow")
    )
    p = _sample_row(
        evidence["ratios"]["evidence"]["full_f10_statements"]["301389_GBALANCE"],
        "301389.SZ",
        "2025-12-31",
    )
    assert p["TOTAL_ASSETS"] == 3163967866.7
    assert b["SHARE_CAPITAL"] == 283500000
    assets = (b["TOTAL_ASSETS"] + p["TOTAL_ASSETS"]) / 2
    inventory = (b["INVENTORY"] + p["INVENTORY"]) / 2
    receivables = (b["ACCOUNTS_RECE"] + p["ACCOUNTS_RECE"]) / 2
    expected = {
        "EPSJB": i["BASIC_EPS"],
        "EPSXS": i["DILUTED_EPS"],
        "BPS": b["TOTAL_PARENT_EQUITY"] / b["SHARE_CAPITAL"],
        "MGZBGJ": b["CAPITAL_RESERVE"] / b["SHARE_CAPITAL"],
        "MGWFPLR": b["UNASSIGN_RPOFIT"] / b["SHARE_CAPITAL"],
        "MGJYXJJE": c["NETCASH_OPERATE"] / b["SHARE_CAPITAL"],
        "TOTALOPERATEREVE": i["TOTAL_OPERATE_INCOME"],
        "MLR": i["OPERATE_INCOME"] - i["OPERATE_COST"],
        "PARENTNETPROFIT": i["PARENT_NETPROFIT"],
        "KCFJCXSYJLR": i["DEDUCT_PARENT_NETPROFIT"],
        "XSJLL": i["NETPROFIT"] / i["OPERATE_INCOME"] * 100,
        "XSMLL": (i["OPERATE_INCOME"] - i["OPERATE_COST"]) / i["OPERATE_INCOME"] * 100,
        "XSJXLYYSR": (c["SALES_SERVICES"] - c["BUY_SERVICES"]) / i["TOTAL_OPERATE_INCOME"],
        "JYXJLYYSR": c["NETCASH_OPERATE"] / i["TOTAL_OPERATE_INCOME"],
        "TAXRATE": i["INCOME_TAX"] / i["TOTAL_PROFIT"] * 100,
        "LD": b["TOTAL_CURRENT_ASSETS"] / b["TOTAL_CURRENT_LIAB"],
        "SD": (b["TOTAL_CURRENT_ASSETS"] - b["INVENTORY"]) / b["TOTAL_CURRENT_LIAB"],
        "XJLLB": c["NETCASH_OPERATE"] / b["TOTAL_CURRENT_LIAB"],
        "ZCFZL": b["TOTAL_LIABILITIES"] / b["TOTAL_ASSETS"] * 100,
        "QYCS": b["TOTAL_ASSETS"] / b["TOTAL_EQUITY"],
        "CQBL": b["TOTAL_LIABILITIES"] / b["TOTAL_EQUITY"],
        "TOAZZL": i["TOTAL_OPERATE_INCOME"] / assets,
        "CHZZL": i["OPERATE_COST"] / inventory,
        "YSZKZZL": i["TOTAL_OPERATE_INCOME"] / receivables,
        "ZZCJLL": i["NETPROFIT"] / assets * 100,
        "ZZCZZTS": 270 / (i["TOTAL_OPERATE_INCOME"] / assets),
        "CHZZTS": 270 / (i["OPERATE_COST"] / inventory),
        "YSZKZZTS": 270 / (i["TOTAL_OPERATE_INCOME"] / receivables),
    }
    ledger = {
        item["source"]: item
        for item in evidence["report_unrecorded_field_ledger_2026_12_08"]["fields"]
    }
    raw = _raw(examples, "financial_indicator_report")
    data = _data(raw)
    schema = {field.source: field for field in FINANCIAL_INDICATOR_SCHEMAS["report"]}
    assert len(expected) == 28
    for source, value in expected.items():
        check = ledger[source]["independent_checks"][0]
        assert math.isclose(value, check["expected_value"], rel_tol=1e-9, abs_tol=1e-8)
        for item in check["inputs"]:
            node = evidence
            for key in item["path"]:
                node = node[key]
            assert node == item["value"]
        assert data[schema[source].field] == pytest.approx(value, rel=1e-9, abs=1e-8)


def test_denominator_conflict_is_preserved_at_upstream_precision(evidence: dict[str, Any]) -> None:
    review = next(
        item
        for item in evidence["report_common_independent_review_2026_12_08"]["findings"]
        if item["source"] == "YSZKYYSR"
    )
    assert review["actual_upstream_value"] == 0.000250154314
    assert round(5762623.64 / 23036275300.7, 12) == review["actual_upstream_value"]
    assert round(5762623.64 / 23036277153.4, 12) != review["actual_upstream_value"]
    text = evidence["ratios"]["evidence"]["resources"][1]["text"]
    for token in ("5,762,623.64", "23,036,275,300.70", "23,036,277,153.40"):
        assert token in text


def test_quarterly_profitability_and_flows_have_independent_regressions(
    evidence: dict[str, Any], examples: dict[str, Any]
) -> None:
    quarter = _data(_raw(examples, "financial_indicator_quarterly"), "quarterly")
    assert quarter["diluted_roe"] == pytest.approx(
        26915757.17 / ((2264257495.92 + 2234095188.97) / 2) * 100, rel=1e-10
    )
    assert quarter["diluted_roa"] == pytest.approx(
        33857981.44 / ((3088502090.90 + 3109356732.34) / 2) * 100, rel=1e-10
    )
    assert quarter["revenue"] == 197274260.25
    assert quarter["parent_net_profit"] == 26915757.17
    checks = evidence["quarterly_independent_review_2026_12_08"]["independent_single_period_checks"]
    schema = {field.source: field for field in FINANCIAL_INDICATOR_SCHEMAS["quarterly"]}
    assert len(checks) == 19
    for source, item in checks.items():
        assert item["matches"] is True
        assert quarter[schema[source].field] == pytest.approx(item["value"], rel=1e-9, abs=1e-8)


def test_report_growth_replays_independent_inputs_and_retains_counterexamples(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    def resolve(ref: str) -> Any:
        file, pointer = ref.split("#/")
        node = validation if file.endswith("financial_indicators_validation.json.gz") else evidence
        for key in pointer.split("/"):
            node = node[int(key)] if isinstance(node, list) else node[key]
        return node

    def amount(item: dict[str, Any]) -> float:
        if "operands" not in item:
            assert resolve(item["source_ref"]) == item["value"]
            return float(item["value"])
        values = []
        for operand in item["operands"]:
            assert resolve(operand["source_ref"]) == operand["value"]
            values.append(operand["value"])
        assert len(values) in (1, 3)
        return float(values[0] if len(values) == 1 else values[0] + values[1] - values[2])

    expected_counts = {
        "TOTALOPERATEREVETZ": (38, 0),
        "PARENTNETPROFITTZ": (176, 0),
        "KCFJCXSYJLRTZ": (169, 7),
        "YYZSRGDHBZC": (32, 0),
        "NETPROFITRPHBZC": (150, 17),
        "KFJLRGDHBZC": (136, 31),
    }
    findings = evidence["report_common_independent_review_2026_12_08"]["findings"]
    for finding in findings:
        source = finding["source"]
        if source not in expected_counts:
            continue
        matched = mismatched = 0
        for record in finding["records"]:
            current, previous = amount(record["current"]), amount(record["previous"])
            expected = (current - previous) / abs(previous) * 100
            assert record["expected_value"] == pytest.approx(expected, rel=1e-10)
            observed = resolve(record["observed_ref"])
            assert observed == record["actual_upstream_value"]
            matches = math.isclose(observed, expected, rel_tol=1e-8, abs_tol=1e-7)
            assert matches is record["match"]
            matched += matches
            mismatched += not matches
        assert (matched, mismatched) == expected_counts[source]


def test_industry_report_values_and_null_components_keep_distinct_evidence(
    evidence: dict[str, Any], examples: dict[str, Any], validation: dict[str, Any]
) -> None:
    bank = _raw(examples, "financial_indicator_bank")
    expected_bank = {
        "TOTALDEPOSITS": 10258911000000,
        "GROSSLOANS": 7452971000000,
        "NEWCAPITALADER": 18.65,
        "NONPERLOAN": 0.94,
        "BLDKBBL": 389.39,
        "NZBJE": 1490090000000,
    }
    assert {key: bank[key] for key in expected_bank} == expected_bank
    assert bank["LTDRR"] == pytest.approx(7452971000000 / 10258911000000, rel=1e-11)
    official_bank_text = evidence["finance"]["evidence"]["resources"][3]["extracted_text"]
    for token in ("102,589.11", "74,529.71", "18.65", "0.94", "389.39", "1,490,090"):
        assert token in official_bank_text
    broker = _raw(examples, "financial_indicator_broker")
    assert broker["JZB"] == 189613145491.98
    assert broker["JZC"] == 292939899181.74
    assert broker["JZBJZC"] == round(189613145491.98 / 292939899181.74 * 100, 2)
    assert _history_row(validation, "insurance_report", "2022-12-31")["TOTAL_ROI"] == 2.5
    pdf = evidence["pingan_2022_annual_report"]
    assert pdf["body_sha256"] == "b0c95d789e456ff787ea4fd7fa319a6f680dc938b4802020b5fb4f675d3334b1"
    assert "Modified Dietz" in pdf["extracted_text"]
    assert "Total investment yield" in pdf["extracted_text"]
    components = ("YYFXZB", "JJYWFXZB", "ZQZYYWFXZB", "ZQCXYWFXZB", "RZRQYWFXZB")
    broker_rows = [
        row
        for call in validation["cases"]["broker_report"]["calls"]
        for row in call["response"]["result"]["data"]
    ]
    assert len(broker_rows) == 101
    assert all(row[source] is None for row in broker_rows for source in components)


def test_statement_amounts_and_expense_ratios_have_independent_regressions(
    evidence: dict[str, Any], examples: dict[str, Any]
) -> None:
    statements = {
        name: sample["response"]["result"]["data"][0]
        for name, sample in evidence["root"]["statements"].items()
    }
    balance, income, cash = (
        statements["balance"],
        statements["income"],
        statements["cash_flow"],
    )
    assert {row["REPORT_DATE"] for row in (balance, income, cash)} == {"2026-09-30 00:00:00"}
    # 三表明确科目，而非指标响应中同名或近名的扩展列。
    assert balance["TOTAL_ASSETS"] == 3088502090.9
    assert balance["TOTAL_EQUITY"] == 2433170480.65
    assert income["OPERATE_INCOME"] == 538620005.9
    assert income["OPERATE_PROFIT"] == 105036977.88
    assert income["RESEARCH_EXPENSE"] == 44876028.67
    assert income["FE_INTEREST_EXPENSE"] == 7536586.99
    assert cash["NETCASH_OPERATE"] == 148179352.79
    assert cash["NETCASH_INVEST"] == 625572363.65
    assert cash["NETCASH_FINANCE"] == -184723454.02

    data = _data(_raw(examples, "financial_indicator_report"))
    expected = {
        "total_assets": 3088502090.9,
        "total_equity": 2433170480.65,
        "operating_revenue": 538620005.9,
        "operating_profit": 105036977.88,
        "operating_cash_flow": 148179352.79,
        "investing_cash_flow": 625572363.65,
        "financing_cash_flow": -184723454.02,
        "period_expense_ratio": (41154049.1 + 63429189.75 + 44876028.67 + 2932184.8)
        / 538620005.9
        * 100,
        "research_expense_ratio": 44876028.67 / 538620005.9 * 100,
        "interest_coverage": (105167591.46 + 7536586.99) / 7536586.99,
        "current_liability_ratio": 479831431.86 / 655331610.25 * 100,
    }
    for field, value in expected.items():
        assert data[field] == pytest.approx(value, rel=1e-10), field


def test_operating_solvency_and_cashflow_ratios_keep_exact_denominators(
    evidence: dict[str, Any], examples: dict[str, Any]
) -> None:
    balance = evidence["ratios"]["evidence"]["full_f10_statements"]["301389_GBALANCE"]
    previous = _sample_row(balance, "301389.SZ", "2025-12-31")
    current = _sample_row(balance, "301389.SZ", "2026-09-30")
    assert previous["PREPAYMENT"] == 2258324.81
    assert current["PREPAYMENT"] == 16035314.74
    assert previous["ACCOUNTS_PAYABLE"] == 98038105.56
    assert current["ACCOUNTS_PAYABLE"] == 97541715.53
    assert previous["FIXED_ASSET"] == 617230516.59
    assert current["FIXED_ASSET"] == 386324297.17
    assert previous["TOTAL_CURRENT_ASSETS"] == 1684044365.62
    assert current["TOTAL_CURRENT_ASSETS"] == 1775966911.65

    data = _data(_raw(examples, "financial_indicator_report"))
    prepayment = 278838373.1 / ((2258324.81 + 16035314.74) / 2)
    payable = 278838373.1 / ((98038105.56 + 97541715.53) / 2)
    expected = {
        "prepayment_turnover": prepayment,
        "payable_turnover": payable,
        "fixed_asset_turnover": 538620005.9 / ((617230516.59 + 386324297.17) / 2),
        "current_asset_turnover": 538620005.9 / ((1684044365.62 + 1775966911.65) / 2),
        # 上游使用累计月数×30，不把前三季度年化成360天。
        "prepayment_turnover_days": 270 / prepayment,
        "payable_turnover_days": 270 / payable,
        "conservative_quick_ratio": (
            832523654.29 + 332189647.67 + 239243516.38 + 12539422.3 + 1282369.52
        )
        / 479831431.86,
        "cash_ratio": (832523654.29 + 332189647.67) / 479831431.86,
        "current_asset_ratio": 1775966911.65 / 3088502090.9 * 100,
        "noncurrent_asset_ratio": (3088502090.9 - 1775966911.65) / 3088502090.9 * 100,
        "liquidation_ratio": (3088502090.9 - 150036261.02 - 17459815.57) / 655331610.25 * 100,
        "interest_bearing_debt_ratio": (54879513.34 + 141363200 + 119038621.3 + 12779265.07)
        / 3088502090.9
        * 100,
        "cash_current_liabilities_ratio": 832523654.29 / 479831431.86 * 100,
        "sales_cash_revenue_ratio": 544753722.41 / 538620005.9,
        "sales_cash_asset_ratio": 544753722.41 / 3088502090.9,
        "operating_cash_profit_ratio": 148179352.79 / 105036977.88,
        # 分母是合并净利润，不能误用归母净利润。
        "operating_cash_net_profit_ratio": 148179352.79 / 85018804.65,
        "operating_cash_fixed_asset_ratio": 148179352.79 / 386324297.17,
    }
    for field, value in expected.items():
        assert data[field] == pytest.approx(value, rel=1e-10), field
    assert data["cash_interest_coverage"] is None


@pytest.mark.parametrize(
    ("code", "revenue", "research", "staff", "staff_ratio", "capitalized"),
    [
        ("000008.SZ", 2120399134.77, 181078624.21, 489, 27.94, 3556447.54),
        ("000009.SZ", 23036277153.4, 1084780043.99, 1748, 10.93, 32053848.13),
    ],
)
def test_research_inputs_use_total_investment_and_total_revenue(
    evidence: dict[str, Any],
    code: str,
    revenue: float,
    research: float,
    staff: int,
    staff_ratio: float,
    capitalized: float,
) -> None:
    # 2025正式年报“研发投入”表的明确金额，含资本化研发；不能改成利润表费用。
    sample = evidence["ratios"]["evidence"]["rd_positive"]["rd_positive"]
    row = _sample_row(sample, code, "2025-12-31")
    assert row["RDEXPEND"] == research
    assert row["TOTALOPERATEREVE"] == revenue
    data = _data(row)
    assert data["research_expenditure"] == research
    assert data["research_staff_count"] == staff
    assert data["research_staff_ratio"] == staff_ratio
    assert data["research_capitalization_ratio"] == pytest.approx(capitalized / research * 100)
    assert data["revenue_research_expenditure_ratio"] == pytest.approx(
        revenue / research * 100, rel=1e-12
    )
    if code == "000009.SZ":
        # 同一期营业收入与营业总收入不同，足以区分分子口径。
        assert row["OPERATE_INCOME_PK"] == 23036275300.7
        assert (
            abs(data["revenue_research_expenditure_ratio"] - 23036275300.7 / research * 100) > 1e-5
        )


def test_research_expensing_ratio_is_not_capitalization_ratio(evidence: dict[str, Any]) -> None:
    sample = evidence["ratios"]["evidence"]["rd_expensing"]["rd_positive"]
    row = _sample_row(sample, "000004.SZ", "2024-06-30")
    # 公司2024半年报研发投入表：费用化15,378,033.48元，合计21,654,711.28元。
    assert row["RDEXPEND"] == 21654711.28
    data = _data(row)
    assert data["research_expensing_ratio"] == pytest.approx(15378033.48 / 21654711.28 * 100)
    assert data["research_capitalization_ratio"] == pytest.approx(
        (21654711.28 - 15378033.48) / 21654711.28 * 100
    )
    assert data["revenue_research_expenditure_ratio"] == pytest.approx(
        37117699.02 / 21654711.28 * 100
    )


def test_financial_sector_fields_use_reported_scope_and_units(examples: dict[str, Any]) -> None:
    broker = _data(_raw(examples, "financial_indicator_broker"))
    # 中信证券2026三季报“母公司的净资本及风险控制指标”，不是合并资产负债表。
    expected_broker = {
        "risk_reserves_total": 77292778867.95,
        "risk_coverage_ratio": 245.32,
        "capital_leverage_ratio": 12.98,
        "liquidity_coverage_ratio": 153.53,
        "net_stable_funding_ratio": 150.87,
        "net_capital_liabilities_ratio": 20.87,
        "net_assets_liabilities_ratio": 32.25,
        "proprietary_equity_net_capital_ratio": 40.05,
        "proprietary_nonequity_net_capital_ratio": 327.98,
    }
    for field, value in expected_broker.items():
        assert broker[field] == value, field
    insurance = _data(_raw(examples, "financial_indicator_insurance"))
    # 平安2026三季报寿险及健康险新业务价值30,987百万元；新业务价值率是FYP口径24%。
    assert insurance["new_business_value"] == 30987 * 1000000
    assert insurance["new_business_value_margin"] == 24
    bank = _data(_raw(examples, "financial_indicator_bank"))
    assert bank["tier1_capital_adequacy_ratio"] == 16.89
    assert bank["core_tier1_capital_adequacy_ratio"] == 14.39
    assert bank["capital_adequacy_ratio"] == 18.65
    assert bank["net_interest_spread"] == 1.76
    assert bank["net_interest_margin"] == 1.82
    assert bank["non_performing_loans"] == 70068000000
    assert bank["loan_provision_ratio"] == 3.66
    assert bank["cost_to_income_ratio"] == 29.23
    assert bank["total_liabilities"] == 12369990000000
    # 招商银行三季报有逾期余额披露，但上游为空；不得填0或拿报告值覆盖原值。
    assert bank["overdue_loans"] is None


def test_upstream_nulls_are_preserved_and_missing_columns_are_errors(
    examples: dict[str, Any],
) -> None:
    from em.core.errors import InvalidContentError

    request = stock_financial_indicator_request(StockFinancialIndicatorQuery())
    general = _raw(examples, "financial_indicator_report")
    assert "TOTALDEPOSITS" in general and general["TOTALDEPOSITS"] is None
    assert request.mapper(general).as_dict()["total_deposits"] is None

    bank = _raw(examples, "financial_indicator_bank")
    assert bank["TOTALDEPOSITS"] == 10258911000000
    assert "EARNED_PREMIUM" in bank and bank["EARNED_PREMIUM"] is None
    mapped_bank = request.mapper(bank).as_dict()
    assert mapped_bank["total_deposits"] == 10258911000000
    assert mapped_bank["earned_premium"] is None

    missing_column = dict(general)
    del missing_column["TOTALDEPOSITS"]
    with pytest.raises(InvalidContentError, match="TOTALDEPOSITS"):
        request.mapper(missing_column)


def test_report_and_quarterly_null_rates_are_measured_on_their_own_schemas(
    validation: dict[str, Any],
) -> None:
    # 采样期的原始 response：report包含行业专属扩展列，quarterly只有核心26列。
    expected = {
        "normal_report": (26, 1634, 26 * 165),
        "bank_report": (103, 8035, 103 * 165),
        "broker_report": (101, 8680, 101 * 165),
        "insurance_report": (85, 7221, 85 * 165),
        "beijing_report": (20, 1313, 20 * 165),
        "normal_quarterly": (23, 42, 23 * 26),
        "bank_quarterly": (99, 226, 99 * 26),
        "broker_quarterly": (97, 225, 97 * 26),
        "insurance_quarterly": (81, 179, 81 * 26),
        "beijing_quarterly": (17, 31, 17 * 26),
    }
    for name, (row_count, expected_nulls, total_cells) in expected.items():
        calls = validation["cases"][name]["calls"]
        rows = [
            row for call in calls for row in (call["response"].get("result") or {}).get("data", ())
        ]
        assert len(rows) == row_count
        assert all(len(row) == (26 if name.endswith("quarterly") else 165) for row in rows)
        assert sum(value is None for row in rows for value in row.values()) == expected_nulls
        assert sum(len(row) for row in rows) == total_cells


def test_per_share_balance_fields_do_not_become_quarterly_flows(examples: dict[str, Any]) -> None:
    quarterly = _data(_raw(examples, "financial_indicator_quarterly"), "quarterly")
    report = _data(_raw(examples, "financial_indicator_report"))
    assert quarterly["capital_reserve_per_share"] == 5.69753310836
    assert quarterly["undistributed_profit_per_share"] == 1.068201458236
    assert quarterly["capital_reserve_per_share"] == report["capital_reserve_per_share"]
    assert quarterly["undistributed_profit_per_share"] == report["undistributed_profit_per_share"]
    for dataset in ("report", "quarterly"):
        fields = {field.field: field for field in FINANCIAL_INDICATOR_SCHEMAS[dataset]}
        assert fields["capital_reserve_per_share"].unit == "元/股"
        assert fields["undistributed_profit_per_share"].unit == "元/股"


def test_cash_and_profit_interest_coverage_have_different_numerators(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    samples = evidence["ratios"]["evidence"]["full_f10_statements"]
    income = _sample_row(samples["301389_GINCOME"], "301389.SZ", "2025-12-31")
    cash = _sample_row(samples["301389_GCASHFLOW"], "301389.SZ", "2025-12-31")
    assert income["FE_INTEREST_EXPENSE"] == 4637931.09
    assert income["TOTAL_PROFIT"] == 141245020.15
    assert cash["NETCASH_OPERATE"] == 162012728.97
    data = _data(_history_row(validation, "normal_report", "2025-12-31"))
    assert data["cash_interest_coverage"] == pytest.approx(162012728.97 / 4637931.09)
    assert data["interest_coverage"] == pytest.approx((141245020.15 + 4637931.09) / 4637931.09)
    fields = {field.source: field for field in FINANCIAL_INDICATOR_SCHEMAS["report"]}
    assert fields["INTEREST_COVERAGE_RATIO"].unit == "倍"
    assert fields["INTSTCOVRATE"].unit == "倍"
    assert fields["INTEREST_COVERAGE_RATIO"].field != fields["INTSTCOVRATE"].field


def test_insurance_embedded_value_is_a_balance_and_margin_scope_changes(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    halfyear = _data(_history_row(validation, "insurance_report", "2026-06-30"))
    third_quarter = _data(_history_row(validation, "insurance_report", "2026-09-30"))
    # 平安半年报单位为百万元；EV为寿险及健康险期末内含价值，不是年化新保费。
    assert halfyear["embedded_value"] == 970839 * 1000000
    assert halfyear["new_business_value"] == 24847 * 1000000
    assert halfyear["new_business_value_margin"] == 29
    assert third_quarter["new_business_value"] == 30987 * 1000000
    assert third_quarter["new_business_value_margin"] == 24
    assert third_quarter["embedded_value"] is None
    fields = {field.source: field for field in FINANCIAL_INDICATOR_SCHEMAS["report"]}
    assert fields["NHJZ_CURRENT_AMT"].label == "寿险及健康险内含价值"
    assert fields["NHJZ_CURRENT_AMT"].unit == "元"
    assert "FYP" in fields["NBV_RATE"].description
    assert "ANP" in fields["NBV_RATE"].description
    reports = evidence["finance"]["evidence"]["resources"]
    halfyear_report = next(
        item for item in reports if item["source_url"].endswith("pingan-interim26-results.pdf")
    )
    assert "970,839" in halfyear_report["extracted_text"]


def test_bank_balance_values_keep_interest_and_impairment_scope(
    validation: dict[str, Any],
) -> None:
    halfyear = _data(_history_row(validation, "bank_report", "2026-06-30"))
    # 招商银行合并资产负债表7,194,263百万元，不是管理层表不含应计利息的7,184,811百万元。
    assert halfyear["loans_and_advances"] == 7194263 * 1000000
    assert halfyear["overdue_loans"] == 97348 * 1000000


@pytest.mark.parametrize(("report_date", "ratio"), [("2008-06-30", 7.59), ("2007-12-31", 16.56)])
def test_historical_proprietary_stock_ratio_does_not_expand_to_equity_derivatives(
    evidence: dict[str, Any], validation: dict[str, Any], report_date: str, ratio: float
) -> None:
    data = _data(_history_row(validation, "broker_report", report_date))
    assert data["proprietary_stock_net_capital_ratio"] == ratio
    assert data["proprietary_equity_net_capital_ratio"] is None
    fields = {field.source: field for field in FINANCIAL_INDICATOR_SCHEMAS["report"]}
    assert fields["ZYGPGMJZC"].field != fields["PROPRIETARY_CAPITAL"].field
    assert fields["ZYGPGMJZC"].label == "自营股票规模/净资本"
    report = next(
        item
        for item in evidence["finance"]["evidence"]["resources"]
        if item["source_url"].endswith("P020171018539545242281.pdf")
    )
    assert "自营股票规模/净资本（%）" in report["extracted_text"]


@pytest.mark.parametrize(
    ("source", "field", "base"),
    [
        ("EPSJBTZ", "eps_yoy", "EPSJB"),
        ("MGZBGJTZ", "capital_reserve_per_share_yoy", "MGZBGJ"),
        ("MGWFPLRTZ", "undistributed_profit_per_share_yoy", "MGWFPLR"),
        ("MGJYXJJETZ", "operating_cash_flow_per_share_yoy", "MGJYXJJE"),
        ("ROEJQTZ", "weighted_roe_yoy", "ROEJQ"),
        ("ZZCJLLTZ", "weighted_roa_yoy", "ZZCJLL"),
        ("ZCFZLTZ", "debt_asset_ratio_yoy", "ZCFZL"),
        ("XSMLL_TB", "gross_margin_yoy", "XSMLL"),
        ("OI_YOYRATIO_PK", "operating_revenue_yoy", "OPERATE_INCOME_PK"),
        ("TA_YOYRATIO_PK", "total_assets_yoy", "TOTAL_ASSETS_PK"),
        ("ROICTZ", "roic_yoy", "ROIC"),
    ],
)
def test_growth_fields_compare_same_report_period_and_preserve_percentage_scale(
    validation: dict[str, Any], source: str, field: str, base: str
) -> None:
    checked = 0
    for case_name, case in validation["cases"].items():
        if not case_name.endswith("_report") or case["query"].get("start_date"):
            continue
        rows = {
            row["REPORT_DATE"][:10]: row
            for call in case["calls"]
            for row in (call["response"].get("result") or {}).get("data", ())
        }
        for date, row in rows.items():
            previous = rows.get(f"{int(date[:4]) - 1}{date[4:]}")
            if previous is None or row[source] is None or row[base] is None:
                continue
            denominator = previous[base]
            if denominator in (None, 0):
                continue
            expected = (row[base] - denominator) / abs(denominator) * 100
            assert _data(row)[field] == pytest.approx(expected, abs=1e-4), (case_name, date)
            checked += 1
    assert checked > 0


def test_growth_is_relative_percentage_instead_of_percentage_point_change(
    examples: dict[str, Any],
) -> None:
    data = _data(_raw(examples, "financial_indicator_report"))
    assert data["eps_yoy"] == pytest.approx((0.24 - 0.29) / 0.29 * 100)
    assert data["weighted_roe_yoy"] == pytest.approx((3 - 3.65) / 3.65 * 100)
    assert data["debt_asset_ratio_yoy"] == pytest.approx(
        (21.2184285768 - 25.8236798463) / 25.8236798463 * 100
    )


def test_is_bz_keeps_raw_string_without_inferred_boolean_meaning(
    evidence: dict[str, Any], examples: dict[str, Any]
) -> None:
    raw = _raw(examples, "financial_indicator_report")
    assert raw["IS_BZ"] == "0"
    assert _data(raw)["is_bz"] == "0"
    probe = evidence["isbz"]["evidence"]
    one_capture = probe["captures"]["IS_BZ_1_2025_all_pages"]
    rows = one_capture["rows"]
    assert len(rows) == 102
    assert {row["IS_BZ"] for row in rows} == {"1"}
    assert {row["REPORT_TYPE"] for row in rows} == {"年报"}
    assert {row["ORG_TYPE"] for row in rows} == {"通用", "银行", "证券", "保险"}
    assert {call["response"]["result"]["count"] for call in one_capture["calls"]} == {102}
    field = {item.source: item for item in FINANCIAL_INDICATOR_SCHEMAS["report"]}["IS_BZ"]
    assert field.convert is not None
    assert field.label == "上游报表标记 IS_BZ"
    assert field.unit == "—"
    assert "不转布尔值" in field.description
    resolved = evidence["pending_field_resolution_2026_12_10"]
    transition = resolved["independent_checks"]["IS_BZ"]["listed_transition"]
    assert transition["001237"] == {
        "2025-12-31": "1",
        "2026-03-31": "0",
        "2026-06-30": "0",
        "2026-09-30": "0",
    }
    assert transition["600519"]["2025-12-31"] == "0"


def test_roic_and_fcff_labels_are_documented_while_formulas_remain_unresolved(
    evidence: dict[str, Any], examples: dict[str, Any]
) -> None:
    research = evidence["roic_fcff"]
    findings = {row["source"]: row for row in research["findings"]["findings"]}
    assert set(findings) == {"ROIC", "FCFF_FORWARD", "FCFF_BACK"}
    expected = {
        "ROIC": ("roic", "投入资本回报率", "%", "verified_vendor_label_with_unresolved_formula"),
        "FCFF_FORWARD": (
            "fcff_forward",
            "企业自由现金流（前瞻）",
            "元",
            "verified_vendor_abbreviation_with_unresolved_formula",
        ),
        "FCFF_BACK": (
            "fcff_back",
            "企业自由现金流（回溯）",
            "元",
            "verified_vendor_abbreviation_with_unresolved_formula",
        ),
    }
    for source, (field, label, unit, status) in expected.items():
        assert findings[source]["status"] == status
        assert (findings[source]["field"], findings[source]["label"], findings[source]["unit"]) == (
            field,
            label,
            unit,
        )
    report = _data(_raw(examples, "financial_indicator_report"))
    assert report["roic"] == 3.182437293565
    assert report["fcff_forward"] == 345465618.761119
    assert report["fcff_back"] == -113812459.331849

    comparison = next(
        row
        for row in research["evidence"]["cross_check_samples"]
        if row["code"] == "301389" and row["report_date"] == "2026-09-30"
    )
    actual = comparison["financial_indicator_values"]
    candidates = comparison["tested_common_formula_candidates"]
    assert actual["ROIC"] == 3.182437293565
    assert candidates["operating_profit_after_reported_tax_over_total_assets_pct"] == pytest.approx(
        2.749333252456664
    )
    assert candidates[
        "operating_profit_after_reported_tax_over_assets_minus_current_liabilities_pct"
    ] == pytest.approx(3.2550377600820415)
    assert candidates["CFO_minus_cash_purchases_of_long_assets"] == pytest.approx(70069001.61)
    assert candidates["CFO_plus_after_tax_interest_minus_capex"] == pytest.approx(76161673.39353368)
    assert actual["FCFF_FORWARD"] != pytest.approx(
        candidates["CFO_minus_cash_purchases_of_long_assets"]
    )
    assert actual["FCFF_BACK"] != pytest.approx(
        candidates["CFO_plus_after_tax_interest_minus_capex"]
    )

    api_probe = research["evidence"]["live_api_probes"]
    assert api_probe[0]["response"]["result"]["data"][0] == {
        "SECUCODE": "301389.SZ",
        "SECURITY_CODE": "301389",
        "REPORT_DATE": "2026-09-30 00:00:00",
        "FCFF_FORWARD": actual["FCFF_FORWARD"],
        "FCFF_BACK": actual["FCFF_BACK"],
        "ROIC": actual["ROIC"],
        "ROICTZ": 12.389633224488,
    }
    field_specs = {field.source: field for field in FINANCIAL_INDICATOR_SCHEMAS["report"]}
    for source, (field, label, unit, _status) in expected.items():
        assert field_specs[source].field == field
        assert field_specs[source].label == label
        assert field_specs[source].unit == unit
        assert "未核实" not in field_specs[source].label
        assert "未核实" not in field_specs[source].unit


def test_per_share_revenue_and_ebit_use_historical_statement_share_capital(
    examples: dict[str, Any], evidence: dict[str, Any]
) -> None:
    raw = _raw(examples, "financial_indicator_report")
    data = _data(raw)
    statements = evidence["root"]["statements"]
    income = statements["income"]["response"]["result"]["data"][0]
    balance = statements["balance"]["response"]["result"]["data"][0]
    assert balance["SHARE_CAPITAL"] == 283500000
    assert income["FE_INTEREST_INCOME"] == 3496334.77
    assert data["revenue_per_share"] == pytest.approx(538620005.9 / 283500000)
    assert data["operating_revenue_per_share"] == pytest.approx(538620005.9 / 283500000)
    assert data["ebit_per_share"] == pytest.approx(
        (105167591.46 + 7536586.99 - 3496334.77) / 283500000
    )


def test_employee_average_profit_uses_parent_profit_and_disclosed_employee_count(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    raw = _history_row(validation, "normal_report", "2025-12-31")
    company = evidence["general"]["evidence"]["live_captures"]["company_ajax"]
    assert company["response"]["jbzl"][0]["EMP_NUM"] == 923
    data = _data(raw)
    assert data["employee_count"] == 923
    assert data["revenue_per_employee"] == pytest.approx(504247989.04 / 923)
    assert data["parent_net_profit_per_employee"] == pytest.approx(103777176.5 / 923)
    assert abs(data["parent_net_profit_per_employee"] - 114637113.52 / 923) > 1000


def test_bps_growth_does_not_use_rounded_or_adjusted_returned_bps(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    rows = evidence["general"]["historical_statements"]["cases"]["beijing_balance"]["rows"]
    current = next(row for row in rows if row["REPORT_DATE"].startswith("2026-06-30"))
    previous = next(row for row in rows if row["REPORT_DATE"].startswith("2025-06-30"))
    assert current["TOTAL_PARENT_EQUITY"] == 759790435.42
    assert current["SHARE_CAPITAL"] == 63704155
    assert previous["TOTAL_PARENT_EQUITY"] == 707121352.24
    assert previous["SHARE_CAPITAL"] == 32502120
    data = _data(_history_row(validation, "beijing_report", "2026-06-30"))
    assert data["bps_yoy"] == pytest.approx(
        (759790435.42 / 63704155 / (707121352.24 / 32502120) - 1) * 100
    )
    assert data["bps"] == 11.93
    # 返回的上年BPS为15.54；它不能作为同比计算的可比基数。
    assert abs(data["bps_yoy"] - (11.93 / 15.54 - 1) * 100) > 20
    assert data["total_equity_yoy"] == current["TOTAL_EQUITY_YOY"] == 7.4483796894


def test_share_fields_can_be_backfilled_in_historical_financial_records(
    evidence: dict[str, Any], validation: dict[str, Any]
) -> None:
    raw = _history_row(validation, "normal_report", "2024-12-31")
    data = _data(raw)
    assert data["total_shares"] == 283500000
    assert data["listed_a_shares"] == 283500000
    assert data["listed_b_shares"] is None
    equity = evidence["general"]["evidence"]["live_captures"]["equity_structure"]["cases"]
    changes = equity["301389"]["response"]["result"]["data"]
    prior = max(
        (row for row in changes if row["END_DATE"][:10] <= "2024-12-31"),
        key=lambda row: row["END_DATE"],
    )
    assert prior["LISTED_A_SHARES"] == 82077047
    # 原始指标仍输出283,500,000；不把期末流通量覆盖回财务指标响应。
    assert data["listed_a_shares"] != prior["LISTED_A_SHARES"]
    fields = {field.source: field for field in FINANCIAL_INDICATOR_SCHEMAS["report"]}
    for source in ("TOTAL_SHARE", "A_FREE_SHARE", "B_FREE_SHARE"):
        assert fields[source].unit == "股"
        assert "不保证" in fields[source].description
    bshare = evidence["general"]["evidence"]["live_captures"]["bshare_company_financials"]
    bshare_raw = bshare["cases"]["main"]["response"]["result"]["data"][0]
    assert _data(bshare_raw)["listed_b_shares"] == 200557500


def test_report_single_quarter_growth_keeps_its_own_historical_revision(
    validation: dict[str, Any],
) -> None:
    report = _data(_history_row(validation, "insurance_report", "2022-12-31"))
    quarterly = _data(_history_row(validation, "insurance_quarterly", "2022-12-31"), "quarterly")
    assert report["quarter_parent_net_profit_yoy"] == -8.773773773774
    assert quarterly["parent_net_profit_yoy"] == -63.4084084084
    assert report["quarter_parent_net_profit_yoy"] != quarterly["parent_net_profit_yoy"]
