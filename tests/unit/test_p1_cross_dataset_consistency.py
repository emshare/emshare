"""P1 跨数据集一致性：财务指标金额必须与同报告期 F10 三表一致。"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"


def _validation_rows() -> dict[str, dict]:
    with gzip.open(
        _FIXTURES / "financial_indicators_validation.json.gz", "rt", encoding="utf-8"
    ) as stream:
        data = json.load(stream)
    return {
        row["REPORT_DATE"][:10]: row
        for call in data["cases"]["normal_report"]["calls"]
        for row in call["response"]["result"]["data"]
    }


def _statement_rows(name: str) -> dict[str, dict]:
    with gzip.open(
        _FIXTURES / "financial_indicators_field_evidence.json.gz", "rt", encoding="utf-8"
    ) as stream:
        data = json.load(stream)
    rows = data["ratios"]["evidence"]["full_f10_statements"][name]["response"]["result"]["data"]
    return {row["REPORT_DATE"][:10]: row for row in rows}


def test_indicator_amounts_match_the_same_period_statements() -> None:
    indicator = _validation_rows()["2026-09-30"]
    income = _statement_rows("301389_GINCOME")["2026-09-30"]
    balance = _statement_rows("301389_GBALANCE")["2026-09-30"]

    assert indicator["TOTALOPERATEREVE"] == income["TOTAL_OPERATE_INCOME"] == 538620005.9
    assert indicator["PARENTNETPROFIT"] == income["PARENT_NETPROFIT"] == 68332437.77
    assert indicator["TOTAL_ASSETS_PK"] == balance["TOTAL_ASSETS"] == 3088502090.9
    assert indicator["LIABILITY"] == balance["TOTAL_LIABILITIES"] == 655331610.25
    assert indicator["TOTAL_EQUITY_PK"] == balance["TOTAL_EQUITY"] == 2433170480.65


def test_indicator_absolute_amounts_are_not_duplicated_units() -> None:
    indicator = _validation_rows()["2026-09-30"]
    # 同一金额在指标与三表中均为元，不做千元/万元缩放。
    assert indicator["TOTAL_ASSETS_PK"] / 1e8 == pytest.approx(30.885020909)
    assert indicator["TOTALOPERATEREVE"] / 1e8 == pytest.approx(5.386200059)
