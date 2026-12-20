"""dataset 字段元数据守卫。

``application/dataset_fields.py`` 统一记录统一查询接口的 dataset 字段名、上游列和
单位/含义；``interface_info`` 把它暴露给调用方。本守卫保证元数据与接口文档的字段
映射表保持一致，避免文档、目录、运行时三处各写一份。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from em.application.catalog import interface_info
from em.application.dataset_fields import DATASETS

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DOCS = {
    "institution_research_em": "docs/interfaces/eastmoney/ashare_research/institution_research_em.md",
    "fund_holdings_em": "docs/interfaces/eastmoney/fund_market/fund_holdings_em.md",
    "shareholder_behavior_em": "docs/interfaces/eastmoney/ashare_shareholders/shareholder_behavior_em.md",
    "stock_financial_indicator_em": "docs/interfaces/eastmoney/ashare_financial_statements/stock_financial_indicator_em.md",
    "stock_balance_sheet_em": "docs/interfaces/eastmoney/ashare_financial_statements/stock_balance_sheet_em.md",
    "stock_income_statement_em": "docs/interfaces/eastmoney/ashare_financial_statements/stock_income_statement_em.md",
    "stock_cash_flow_statement_em": "docs/interfaces/eastmoney/ashare_financial_statements/stock_cash_flow_statement_em.md",
    "shareholder_data_em": "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md",
    "shareholder_top10_em": "docs/interfaces/eastmoney/ashare_shareholders/shareholder_top10_em.md",
    "pledge_data_em": "docs/interfaces/eastmoney/ashare_pledge/pledge_data_em.md",
    "stock_connect_em": "docs/interfaces/eastmoney/stock_connect/stock_connect_em.md",
    "stock_notices_em": "docs/interfaces/eastmoney/ashare_notices/stock_notices_em.md",
    "stock_dividend_em": "docs/interfaces/eastmoney/ashare_corporate_actions/stock_dividend_em.md",
    "stock_restricted_release_em": "docs/interfaces/eastmoney/ashare_corporate_actions/stock_restricted_release_em.md",
    "stock_issuance_em": "docs/interfaces/eastmoney/ashare_issuance/stock_issuance_em.md",
    "stock_company_event_em": "docs/interfaces/eastmoney/ashare_company_events/stock_company_event_em.md",
    "stock_goodwill_em": "docs/interfaces/eastmoney/ashare_company_analysis/stock_goodwill_em.md",
    "stock_peer_comparison_em": "docs/interfaces/eastmoney/ashare_company_analysis/stock_peer_comparison_em.md",
    "stock_account_em": "docs/interfaces/eastmoney/ashare_market/stock_account_em.md",
    "stock_comment_em": "docs/interfaces/eastmoney/ashare_stocks/stock_comment_em.md",
    "stock_hot_rank_em": "docs/interfaces/eastmoney/ashare_stocks/stock_hot_rank_em.md",
    "stock_news_em": "docs/interfaces/eastmoney/ashare_stocks/stock_news_em.md",
    "stock_analyst_em": "docs/interfaces/eastmoney/ashare_stocks/stock_analyst_em.md",
    "hk_hot_rank_em": "docs/interfaces/eastmoney/hk_market/hk_hot_rank_em.md",
    "hk_profile_em": "docs/interfaces/eastmoney/hk_market/hk_profile_em.md",
    "hk_comparison_em": "docs/interfaces/eastmoney/hk_market/hk_comparison_em.md",
    "hk_financial_indicator_em": "docs/interfaces/eastmoney/hk_market/hk_financial_indicator_em.md",
    "hk_financial_report_em": "docs/interfaces/eastmoney/hk_market/hk_financial_report_em.md",
    "stock_ab_comparison_em": "docs/interfaces/eastmoney/ashare_stocks/stock_ab_comparison_em.md",
    "stock_ah_spot_em": "docs/interfaces/eastmoney/ashare_stocks/stock_ah_spot_em.md",
    "stock_b_spot_em": "docs/interfaces/eastmoney/ashare_stocks/stock_b_spot_em.md",
    "stock_a_stop_em": "docs/interfaces/eastmoney/ashare_stocks/stock_a_stop_em.md",
    "us_financial_indicator_em": "docs/interfaces/eastmoney/us_market/us_financial_indicator_em.md",
    "us_financial_report_em": "docs/interfaces/eastmoney/us_market/us_financial_report_em.md",
    "us_stock_spot_em": "docs/interfaces/eastmoney/us_market/us_stock_spot_em.md",
    "us_pink_spot_em": "docs/interfaces/eastmoney/us_market/us_pink_spot_em.md",
}


def _doc_datasets(path: Path) -> dict[str, list[tuple[str, str, str, str]]]:
    text = path.read_text(encoding="utf-8")
    start = text.index("## 字段映射")
    body = text[start:]
    end = body.find("\n## ", 3)
    if end != -1:
        body = body[:end]
    found: dict[str, list[tuple[str, str, str, str]]] = {}
    current: str | None = None
    for line in body.splitlines()[1:]:
        if line.startswith("### "):
            current = line[4:].strip()
            found[current] = []
        elif line.startswith("| `") and current is not None:
            match = re.match(r"\| `([^`]+)` \| `([^`]+)` \| ([^|]+) \| ([^|]+) \|$", line)
            if match:
                found[current].append(tuple(part.strip() for part in match.groups()))
    return found


def test_guard_is_not_vacuous() -> None:
    assert len(DATASETS) >= 4
    assert sum(len(datasets) for datasets in DATASETS.values()) >= 20


def test_dataset_kind_is_known() -> None:
    assert {dataset.kind for datasets in DATASETS.values() for dataset in datasets} <= {
        "dataset",
        "branch",
    }


@pytest.mark.parametrize("name", sorted(DATASETS))
def test_docs_match_dataset_metadata(name: str) -> None:
    documented = _doc_datasets(_REPO_ROOT / _DOCS[name])
    expected = {
        dataset.name: [
            (field.name, field.source, field.unit, field.description) for field in dataset.fields
        ]
        for dataset in DATASETS[name]
    }
    assert documented == expected


@pytest.mark.parametrize("name", sorted(DATASETS))
def test_dataset_fields_have_source_unit_and_description(name: str) -> None:
    for dataset in DATASETS[name]:
        assert dataset.fields, f"{name}.{dataset.name} 没有字段"
        names = [field.name for field in dataset.fields]
        assert len(names) == len(set(names)), f"{name}.{dataset.name} 字段名重复"
        for field in dataset.fields:
            assert field.source, f"{name}.{dataset.name}.{field.name} 缺少上游列"
            assert field.unit, f"{name}.{dataset.name}.{field.name} 缺少单位"
            assert field.description, f"{name}.{dataset.name}.{field.name} 缺少含义"


def test_split_units_and_descriptions() -> None:
    count = next(dataset for dataset in DATASETS["shareholder_data_em"] if dataset.name == "count")
    by_name = {field.name: field for field in count.fields}
    assert (by_name["holder_count"].unit, by_name["holder_count"].description) == ("户", "股东户数")
    assert (by_name["code"].unit, by_name["code"].description) == ("—", "股票代码")


@pytest.mark.parametrize("name", sorted(DATASETS))
def test_interface_info_exposes_datasets(name: str) -> None:
    info = interface_info(name)
    assert [dataset["name"] for dataset in info["datasets"]] == [
        dataset.name for dataset in DATASETS[name] if dataset.kind == "dataset"
    ]
    assert [branch["name"] for branch in info.get("field_branches", [])] == [
        dataset.name for dataset in DATASETS[name] if dataset.kind != "dataset"
    ]


def test_non_dataset_interface_has_no_dataset_key() -> None:
    assert "datasets" not in interface_info("board_constituent_em")


def test_individual_history_hk_is_a_field_branch() -> None:
    info = interface_info("stock_connect_em")
    assert "individual_history_hk" not in [dataset["name"] for dataset in info["datasets"]]
    assert [branch["name"] for branch in info["field_branches"]] == ["individual_history_hk"]
