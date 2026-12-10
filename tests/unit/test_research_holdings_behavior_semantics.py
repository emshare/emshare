"""基于留存真实响应的稳定语义回归。"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
from pathlib import Path

from em.channels.eastmoney.ashare_research.institution_research.institution_research_em import (
    institution_research_request,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    parse_action_in_concert_page,
    shareholder_behavior_request,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketRequest,
    fund_holdings_request,
    parse_fund_market_page,
)
from em.domain.queries import (
    FundHoldingsQuery,
    InstitutionResearchQuery,
    ShareholderBehaviorQuery,
)

_FIXTURE = (
    Path(__file__).resolve().parents[1] / "fixtures/eastmoney/research_holdings_behavior.json"
)


def _samples() -> dict:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


def _first(name: str, builder, query_type):
    sample = _samples()[name]
    request = builder(query_type(**sample["query"]))
    if isinstance(request, FundMarketRequest):
        page = parse_fund_market_page(sample["response"], request)
        values = page.items[0].as_dict()
    elif name == "shareholder_action_in_concert":
        page = parse_action_in_concert_page(sample["response"], request)
        values = page.items[0].as_dict()
    else:
        page = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
        values = page.items[0].as_dict()
    return values


def test_institution_research_dates_and_derived_quotes_keep_upstream_meaning() -> None:
    detail = _first("research_detail", institution_research_request, InstitutionResearchQuery)
    statistics = _first(
        "research_statistics", institution_research_request, InstitutionResearchQuery
    )

    assert detail["code"] == "600159"
    assert detail["latest_price"] == 2.12
    assert detail["change_pct"] == 5.47
    assert detail["research_date"] == "2026-12-08"
    assert detail["notice_date"] == "2026-12-09"
    assert detail["institution_type"] is None

    assert statistics["code"] == "600159"
    assert statistics["institution_count"] == 1
    assert statistics["research_date"] == "2026-12-08"
    assert statistics["notice_date"] == "2026-12-09"


def test_fund_holding_amounts_and_share_units_match_live_rows() -> None:
    market = _first("fund_market", fund_holdings_request, FundHoldingsQuery)
    detail = _first("fund_detail", fund_holdings_request, FundHoldingsQuery)

    assert market["code"] == "300308"
    assert market["fund_count"] == 2429
    assert market["shares"] == 211_549_985
    assert market["market_value"] == 171_025_469_873.4
    assert market["shares_change"] == -3_182_632
    assert market["shares_change_pct"] == -1.48

    assert detail["code"] == "601333"
    assert detail["shares"] == 90_000_001
    assert detail["market_value"] == 277_200_003.08
    assert detail["total_shares_pct"] == 1.27055172
    assert detail["float_shares_pct"] == 1.59228994
    assert round(detail["market_value"] / detail["shares"], 2) == 3.08


def test_shareholder_counts_and_management_amount_reconcile_to_live_values() -> None:
    changes = _first(
        "shareholder_free_change", shareholder_behavior_request, ShareholderBehaviorQuery
    )
    management = _first(
        "shareholder_management_person",
        shareholder_behavior_request,
        ShareholderBehaviorQuery,
    )

    assert changes["holder_name"] == "全国社保基金四一三组合"
    assert changes["holder_type"] == "社保"
    assert changes["total_holdings"] == 64
    assert changes["new_holdings"] == 7
    assert changes["increased_holdings"] == 33
    assert changes["unchanged_holdings"] == 18
    assert changes["reduced_holdings"] == 6
    assert (
        changes["new_holdings"]
        + changes["increased_holdings"]
        + changes["unchanged_holdings"]
        + changes["reduced_holdings"]
        == changes["total_holdings"]
    )

    assert management["shares_change"] == 38_800
    assert management["average_price"] == 25
    assert management["amount"] == 970_000
    assert management["shares_change"] * management["average_price"] == management["amount"]
    assert management["date"] == "2023-08-08"


def test_freeholder_statistic_returns_are_ratios_of_underlying_percent_values() -> None:
    fixture_dir = (
        Path(__file__).resolve().parents[1]
        / "fixtures/eastmoney/research_holdings_behavior_full_validation"
    )
    with gzip.open(fixture_dir / "shareholder_free_statistics_social.json.gz", "rt") as stream:
        statistics_evidence = json.load(stream)
    with gzip.open(fixture_dir / "shareholder_free_analysis.json.gz", "rt") as stream:
        analysis_evidence = json.load(stream)

    statistics_rows = [
        row
        for page in statistics_evidence["full_pages"]
        for row in page["response"]["result"]["data"]
    ]
    statistic = next(row for row in statistics_rows if row["HOLDER_NAME"] == "全国社保基金413组合")
    stock_codes = {item.split("|", 1)[0] for item in statistic["SEAB_JOIN"].split(",") if item}
    analysis_rows = [
        row
        for page in analysis_evidence["full_pages"]
        for row in page["response"]["result"]["data"]
        if str(row["SECURITY_CODE"]) in stock_codes
    ]
    by_code = {str(row["SECURITY_CODE"]): row for row in analysis_rows}
    assert len(stock_codes) == statistic["STATISTICS_TIMES"] == len(by_code) == 59

    for horizon in (10,):
        values = [float(by_code[code][f"D{horizon}_ADJCHRATE"]) for code in stock_codes]
        average = sum(values) / len(values)
        assert math.isclose(
            float(statistic[f"AVG_CHANGE_{horizon}TD"]) * 100,
            average,
            rel_tol=0,
            abs_tol=1e-6,
        )
        assert math.isclose(
            float(statistic[f"MAX_CHANGE_{horizon}TD"]) * 100,
            max(values),
            rel_tol=0,
            abs_tol=1e-6,
        )
        assert math.isclose(
            float(statistic[f"MIN_CHANGE_{horizon}TD"]) * 100,
            min(values),
            rel_tol=0,
            abs_tol=1e-6,
        )


def test_freeholder_statistics_page_displays_all_raw_ratios_as_percent() -> None:
    fixture = (
        Path(__file__).resolve().parents[1]
        / "fixtures/eastmoney/research_holdings_behavior_source_evidence/shareholder_statistics_page.json.gz"
    )
    with gzip.open(fixture, "rt", encoding="utf-8") as stream:
        evidence = json.load(stream)
    body = evidence["response_text"]
    assert hashlib.sha256(body.encode("utf-8")).hexdigest() == evidence["response_text_sha256"]
    assert "公告日后涨幅统计(%)" in body
    for horizon in (10, 30, 60):
        for kind in ("AVG", "MAX", "MIN"):
            column = f"{kind}_CHANGE_{horizon}TD"
            offset = body.index(f'data-field="{column}"')
            assert '"zoom": 2' in body[offset : offset + 180]


def test_executive_change_preserves_signed_amounts_and_wan_share_units() -> None:
    record = _first(
        "shareholder_executive_change",
        shareholder_behavior_request,
        ShareholderBehaviorQuery,
    )
    assert record["code"] == "688373"
    assert record["change_direction"] == "增持"
    assert record["shares_change_wan"] == 1105.8454
    assert record["shares_change_total_pct"] == 1.685153269354
    assert record["shares_change_float_pct"] == 1.69
    assert record["shares_after_wan"] == 2737.2632
    assert record["change_start_date"] == "2026-11-25"
    assert record["change_end_date"] == "2026-12-07"
    assert record["notice_date"] == "2026-12-08"


def test_legacy_concert_and_freeholder_statistics_preserve_raw_values() -> None:
    concert = _first(
        "shareholder_action_in_concert",
        shareholder_behavior_request,
        ShareholderBehaviorQuery,
    )
    statistics = _first(
        "shareholder_free_statistics",
        shareholder_behavior_request,
        ShareholderBehaviorQuery,
    )
    assert concert["code"] == "688981"
    assert concert["shares"] == 701_230_022
    assert concert["holding_pct"] == 8.19
    assert concert["shares_change_pct"] is None
    assert concert["notice_date"] == "2026-11-13"

    assert statistics["holder_name"] == "全国社保基金413组合"
    assert statistics["statistics_count"] == 59
    assert statistics["avg_change_10d"] == 0.03452525
    assert statistics["max_change_10d"] == 0.36174017
    assert statistics["min_change_10d"] == -0.07493857
    assert statistics["avg_change_30d"] == -0.01185824
    assert statistics["max_change_30d"] == 0.28268659
    assert statistics["min_change_30d"] == -0.18681889
    assert statistics["avg_change_60d"] == -0.00581079
    assert statistics["max_change_60d"] == 0.28268659
    assert statistics["min_change_60d"] == -0.18681889


def test_freeholder_type_filter_is_sent_for_change_and_statistics() -> None:
    change = shareholder_behavior_request(
        ShareholderBehaviorQuery(dataset="free_change", report_date="20260930", holder_type="社保")
    )
    statistics = shareholder_behavior_request(
        ShareholderBehaviorQuery(
            dataset="free_statistics", report_date="20260930", holder_type="社保"
        )
    )
    analysis = shareholder_behavior_request(
        ShareholderBehaviorQuery(
            dataset="free_analysis", report_date="20260930", holder_type="社保"
        )
    )
    assert '(HOLDER_TYPE="社保")' in change.filter
    assert '(HOLDER_TYPE="社保")' in statistics.filter
    assert '(HOLDER_TYPE="社保")' not in analysis.filter


def test_freeholder_change_uses_complete_live_identity_and_stable_tiebreakers() -> None:
    request = shareholder_behavior_request(
        ShareholderBehaviorQuery(dataset="free_change", report_date="20260930")
    )

    assert {"HOLDER_NEW", "HOLDER_NAME", "SEAB_JOIN"}.issubset(request.columns)
    assert request.identity_columns == (
        "HOLDER_CODE",
        "HOLDER_NAME",
        "END_DATE",
        "SEAB_JOIN",
    )
    assert request.sort_columns == (
        "HOLDER_NUM",
        "HOLDER_NEW",
        "HOLDER_CODE",
        "HOLDER_NAME",
        "SEAB_JOIN",
    )
    assert request.sort_types == (-1, -1, 1, 1, 1)


def test_freeholder_statistics_distinguishes_holder_categories_and_ties() -> None:
    request = shareholder_behavior_request(
        ShareholderBehaviorQuery(dataset="free_statistics", report_date="20260930")
    )

    assert request.identity_columns == (
        "COOPERATION_HOLDER_MARK",
        "HOLDER_TYPE",
        "HOLDER_NAME",
        "END_DATE",
        "HOLDNUM_CHANGE_TYPE",
        "SEAB_JOIN",
    )
    assert request.sort_columns == (
        "STATISTICS_TIMES",
        "COOPERATION_HOLDER_MARK",
        "HOLDER_TYPE",
        "HOLDER_NAME",
    )
    assert request.sort_types == (-1, -1, 1, 1)


def test_shareholder_meetings_use_upstream_row_number_for_repeated_serials() -> None:
    request = shareholder_behavior_request(ShareholderBehaviorQuery(dataset="meeting"))

    assert "RN" in request.columns
    assert request.identity_columns == ("SECURITY_CODE", "SERIAL_NUM", "RN")
    assert request.sort_columns == ("NOTICE_DATE", "SERIAL_NUM", "RN")
    assert request.sort_types == (-1, -1, 1)


def test_management_detail_uses_the_observed_500_row_page_size() -> None:
    request = shareholder_behavior_request(ShareholderBehaviorQuery(dataset="management_detail"))

    assert request.page_size == 500
    assert request.params()["pageSize"] == "500"
