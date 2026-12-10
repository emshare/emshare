from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from em.application import market_data
from em.application.reports import fetch_data_records
from em.channels.eastmoney.ashare_research.institution_research.institution_research_em import (
    institution_research_request,
)
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketRequest,
    fund_holdings_request,
)
from em.core.errors import IncompleteReportError
from em.domain.queries import (
    FundHoldingsQuery,
    InstitutionResearchQuery,
    ShareholderBehaviorQuery,
)


def test_institution_research_detail_uses_research_date_lower_bound() -> None:
    request = institution_research_request(
        InstitutionResearchQuery(dataset="detail", date="20261125", limit=75)
    )

    assert request.report == "RPT_ORG_SURVEY"
    assert request.page_size == 50
    assert request.max_items == 75
    assert request.filter == "(IS_SOURCE=\"1\")(RECEIVE_START_DATE>'2026-11-25')"
    assert request.quote_columns == (
        "f2~01~SECURITY_CODE~CLOSE_PRICE,f3~01~SECURITY_CODE~CHANGE_RATE"
    )
    assert request.result_fields == (
        "code",
        "name",
        "latest_price",
        "change_pct",
        "institution",
        "institution_type",
        "investigators",
        "reception_method",
        "receptionist",
        "venue",
        "research_date",
        "notice_date",
    )
    assert "NUMBERNEW" in request.identity_columns
    assert {"ORG_TYPE", "RECEIVE_WAY_EXPLAIN", "RECEIVE_PLACE"}.issubset(request.identity_columns)


def test_institution_research_statistics_filters_announcement_date() -> None:
    request = institution_research_request(
        InstitutionResearchQuery(dataset="statistics", date="20261101")
    )

    assert request.report == "RPT_ORG_SURVEYNEW"
    assert request.page_size == 500
    assert request.filter == ('(NUMBERNEW="1")(IS_SOURCE="1")(NOTICE_DATE>\'2026-11-01\')')
    assert "institution_count" in request.result_fields
    assert request.result_fields[2:4] == ("latest_price", "change_pct")
    assert {"RECEIVE_WAY_EXPLAIN", "RECEPTIONIST", "RECEIVE_PLACE"}.issubset(
        request.identity_columns
    )


def test_fund_market_request_preserves_legacy_endpoint_parameters() -> None:
    request = fund_holdings_request(
        FundHoldingsQuery(report_date="20260930", investor_type="基金持仓", limit=800)
    )

    assert isinstance(request, FundMarketRequest)
    assert request.url() == "https://data.eastmoney.com/dataapi/zlsj/list"
    assert request.params() == {
        "date": "2026-09-30",
        "type": "1",
        "zjc": "0",
        "sortField": "HOULD_NUM",
        "sortDirec": "1",
        "pageNum": "1",
        "pageSize": "500",
        "p": "1",
        "pageNo": "1",
    }
    assert request.max_items == 800
    assert request.with_page(2).params()["pageNum"] == "2"


def test_fund_detail_uses_report_period_and_fund_code_filters() -> None:
    request = fund_holdings_request(
        FundHoldingsQuery(dataset="fund_detail", report_date="20260930", code="005827")
    )

    assert request.report == "RPT_MAINDATA_MAIN_POSITIONDETAILS"
    assert request.filter == "(HOLDER_CODE=\"005827\")(REPORT_DATE='2026-09-30')"
    assert request.identity_columns == ("SECURITY_CODE",)
    assert request.result_fields == (
        "code",
        "name",
        "shares",
        "market_value",
        "total_shares_pct",
        "float_shares_pct",
    )


@pytest.mark.parametrize("limit", [-1, True, 1.5])
def test_negative_or_noninteger_limits_are_rejected(limit: int) -> None:
    with pytest.raises(ValueError, match="limit"):
        institution_research_request(InstitutionResearchQuery(limit=limit))


def test_unknown_datasets_and_unrecognized_fund_categories_are_rejected() -> None:
    with pytest.raises(ValueError, match="dataset"):
        institution_research_request(InstitutionResearchQuery(dataset="other"))
    with pytest.raises(ValueError, match="investor_type"):
        fund_holdings_request(FundHoldingsQuery(investor_type="bank"))
    with pytest.raises(ValueError, match="code"):
        fund_holdings_request(FundHoldingsQuery(dataset="fund_detail", code="12"))


@pytest.mark.parametrize(
    ("query", "field"),
    [
        (ShareholderBehaviorQuery(dataset="free_change", holder_type=None), "holder_type"),
        (ShareholderBehaviorQuery(dataset="executive_change", direction=None), "direction"),
    ],
)
def test_required_shareholder_text_parameters_reject_none(query, field: str, monkeypatch) -> None:
    monkeypatch.setattr(
        market_data, "_build_client", lambda _: pytest.fail("invalid query must not access network")
    )
    with pytest.raises(ValueError, match=field):
        market_data.shareholder_behavior_em(query)


@pytest.mark.parametrize(
    "dataset,column",
    [
        ("detail", "ORG_TYPE"),
        ("detail", "RECEIVE_WAY_EXPLAIN"),
        ("detail", "RECEIVE_PLACE"),
        ("detail", "NUMBERNEW"),
        ("statistics", "RECEIVE_WAY_EXPLAIN"),
        ("statistics", "RECEPTIONIST"),
        ("statistics", "RECEIVE_PLACE"),
    ],
)
def test_distinct_visits_with_equal_old_identity_survive_pagination(dataset, column) -> None:
    """边界构造行在对外值相同时仍保留彼此独立的调研记录。"""
    samples = json.loads(
        (
            Path(__file__).resolve().parents[1]
            / "fixtures/eastmoney/research_holdings_behavior.json"
        ).read_text()
    )
    sample = samples[f"research_{dataset}"]
    request = replace(
        institution_research_request(InstitutionResearchQuery(**sample["query"])),
        page_size=1,
        max_items=0,
    )
    first = sample["response"]["result"]["data"][0]
    second = {**first, column: "2" if column == "NUMBERNEW" else "独立调研记录"}

    class Client:
        def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
            row = first if params["pageNumber"] == "1" else second
            return json.dumps(
                {"success": True, "code": 0, "result": {"count": 2, "pages": 2, "data": [row]}}
            )

        def available_proxies(self, host):
            return 0

    result = fetch_data_records(Client(), request)
    assert result.total == 2
    assert len(result.items) == 2

    # Real repeated records must still fail instead of weakening the duplicate guard.
    second = dict(first)
    with pytest.raises(IncompleteReportError, match="记录身份重复"):
        fetch_data_records(Client(), request)
