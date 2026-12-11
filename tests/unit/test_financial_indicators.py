"""财务指标的实测语义回归，防止金额、百分数、倍数与季度口径串位。"""

import json
from pathlib import Path

import pytest

from em.application.registry import stock_financial_indicator_request
from em.domain.queries import StockFinancialIndicatorQuery

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/financial_indicators.json"


def _rows() -> dict[str, dict]:
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    return {
        name: sample["response"]["result"]["data"][0]
        for name, sample in data.items()
        if name != "_provenance"
    }


@pytest.mark.parametrize(
    ("case", "dataset", "market"),
    [
        ("financial_indicator_report", "report", "sz"),
        ("financial_indicator_quarterly", "quarterly", "sz"),
        ("financial_indicator_bank", "report", "sh"),
        ("financial_indicator_broker", "report", "sh"),
        ("financial_indicator_insurance", "report", "sh"),
        ("financial_indicator_beijing", "report", "bj"),
    ],
)
def test_live_schemas_preserve_all_fields_and_order(case: str, dataset: str, market: str) -> None:
    # 本测试只验证字段目录与映射顺序，代码仅用于通过代码-市场匹配校验。
    code = {"sz": "000001", "sh": "600000", "bj": "920001"}[market]
    query = StockFinancialIndicatorQuery(dataset=dataset, market=market, code=code)
    request = stock_financial_indicator_request(query)
    raw = _rows()[case]
    item = request.mapper(raw)
    assert len(item.fields) == (26 if dataset == "quarterly" else 165)
    assert item.fields == request.result_fields
    assert len(item.values) == len(item.fields)
    assert item.as_dict()["report_date"] == raw["REPORT_DATE"][:10]


def test_unverified_extensions_keep_raw_names_and_units_explicitly_unverified() -> None:
    from em.application.registry import FINANCIAL_INDICATOR_SCHEMAS

    for fields in FINANCIAL_INDICATOR_SCHEMAS.values():
        assert len({field.field for field in fields}) == len(fields)
        assert len({field.label for field in fields}) == len(fields)
        unverified = [
            field for field in fields if "未核实" in field.unit or "待独立核实" in field.unit
        ]
        for field in unverified:
            assert field.field == field.source.lower()
            assert field.label.startswith("原始上游字段")


def test_report_values_keep_percentages_multiples_and_amount_units() -> None:
    rows = _rows()
    raw = rows["financial_indicator_report"]
    item = stock_financial_indicator_request(StockFinancialIndicatorQuery()).mapper(raw)
    data = item.as_dict()

    # 固定金额期望值来自同一份被哈希的真实响应；独立算比率，不拿当前映射反推期望值。
    assert data["revenue"] == 538620005.9
    assert raw["NETCASH_OPERATE_PK"] == 148179352.79
    assert data["operating_cash_flow_revenue_ratio"] == pytest.approx(148179352.79 / 538620005.9)
    assert data["weighted_roe"] == 3.0  # 3 表示 3%，不乘 100
    assert data["gross_margin"] == pytest.approx(48.2309661643)
    assert data["debt_asset_ratio"] == pytest.approx(655331610.25 / 3088502090.9 * 100)
    assert data["current_ratio"] == pytest.approx(3.701230877614)
    assert data["equity_multiplier"] == pytest.approx(1 / (1 - data["debt_asset_ratio"] / 100))


def test_quarterly_earnings_are_not_report_period_cumulative_values() -> None:
    rows = _rows()
    report = stock_financial_indicator_request(StockFinancialIndicatorQuery()).mapper(
        rows["financial_indicator_report"]
    )
    quarterly = stock_financial_indicator_request(
        StockFinancialIndicatorQuery(dataset="quarterly")
    ).mapper(rows["financial_indicator_quarterly"])
    assert report.as_dict()["revenue"] == 538620005.9
    assert quarterly.as_dict()["revenue"] == 197274260.25
    assert report.as_dict()["revenue"] > quarterly.as_dict()["revenue"]
    assert quarterly.as_dict()["quarter_eps"] == 0.09
    assert quarterly.as_dict()["diluted_roe"] == pytest.approx(1.196693948)


def test_financial_company_ratios_match_reported_amounts() -> None:
    rows = _rows()
    bank = (
        stock_financial_indicator_request(StockFinancialIndicatorQuery(code="600036", market="sh"))
        .mapper(rows["financial_indicator_bank"])
        .as_dict()
    )
    assert bank["loan_deposit_ratio"] == pytest.approx(7452971000000 / 10258911000000)

    broker = (
        stock_financial_indicator_request(StockFinancialIndicatorQuery(code="600030", market="sh"))
        .mapper(rows["financial_indicator_broker"])
        .as_dict()
    )
    assert broker["net_capital_net_assets_ratio"] == round(
        189613145491.98 / 292939899181.74 * 100, 2
    )

    insurance = (
        stock_financial_indicator_request(StockFinancialIndicatorQuery(code="601318", market="sh"))
        .mapper(rows["financial_indicator_insurance"])
        .as_dict()
    )
    # 官方平安三季报：新业务价值30,987百万元，新业务价值率按首年保费口径24%。
    assert insurance["new_business_value"] == 30987000000
    assert insurance["new_business_value_margin"] == 24


def test_report_date_query_uses_full_market_code_and_inclusive_bounds() -> None:
    request = stock_financial_indicator_request(
        StockFinancialIndicatorQuery(
            code="600036", market="sh", start_date="20260630", end_date="20260930"
        )
    )
    assert request.filter == (
        "(SECUCODE=\"600036.SH\")(REPORT_DATE>='2026-06-30')(REPORT_DATE<='2026-09-30')"
    )
    assert request.sort_columns == ("REPORT_DATE",)
    assert request.sort_types == (-1,)


@pytest.mark.parametrize(
    "query",
    [
        StockFinancialIndicatorQuery(code="123"),
        StockFinancialIndicatorQuery(code="１２３４５６"),
        StockFinancialIndicatorQuery(code=123),  # type: ignore[arg-type]
        StockFinancialIndicatorQuery(market="hk"),
        StockFinancialIndicatorQuery(dataset="annual"),
        StockFinancialIndicatorQuery(start_date="20260230"),
        StockFinancialIndicatorQuery(end_date="2026-09-30"),
        StockFinancialIndicatorQuery(start_date="20260630", end_date="20260331"),
    ],
    ids=(
        "short-code",
        "non-ascii-code",
        "non-text-code",
        "unsupported-market",
        "unsupported-dataset",
        "invalid-calendar-date",
        "invalid-date-format",
        "reversed-date-range",
    ),
)
def test_invalid_queries_are_rejected_before_building_an_upstream_request(
    query: StockFinancialIndicatorQuery,
) -> None:
    with pytest.raises(ValueError):
        stock_financial_indicator_request(query)
