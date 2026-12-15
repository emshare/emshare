"""接口文档机械章节一致性守卫。

复用 ``tools/gen_interface_doc.py`` 的 ``--check`` 逻辑：目标地址来自模块溯源，
输入/输出字段名来自 catalog，限量口径来自溯源四行头，数据示例由原始响应重放。
旧样例格式仅保留既有接口；新增接口必须校验在线来源、请求参数与响应完整性。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import em

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", _REPO_ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_registry_is_not_vacuous() -> None:
    tool = _load_tool()
    assert len(tool._DOC_REGISTRY) >= 49
    for module, doc in tool._DOC_REGISTRY.values():
        assert (_REPO_ROOT / module).is_file()
        assert (_REPO_ROOT / doc).is_file()


def test_registered_docs_match_catalog_and_provenance() -> None:
    tool = _load_tool()
    results = tool.check_registry()
    violations = [error for errors in results.values() for error in errors]
    assert not violations, "接口文档机械章节违规:\n  - " + "\n  - ".join(violations)


# 2026-12-06 之前的既有样例格式，只能减少，不能把新接口追加到豁免名单。
_LEGACY_SAMPLE_INTERFACES = frozenset(
    [
        "balance_sheet_em",
        "billboard_branch_active_em",
        "billboard_branch_rank_em",
        "billboard_branch_stats_em",
        "billboard_branch_trades_em",
        "billboard_detail_em",
        "billboard_institution_em",
        "billboard_institution_stats_em",
        "billboard_stock_dates_em",
        "billboard_stock_em",
        "billboard_stock_stats_em",
        "block_trade_branch_active_em",
        "block_trade_branch_rank_em",
        "block_trade_market_daily_em",
        "block_trade_stock_daily_em",
        "block_trade_stock_stats_em",
        "board_changes_em",
        "board_constituent_em",
        "board_fund_flow_em",
        "board_industry_list_em",
        "board_kline_em",
        "cash_flow_statement_em",
        "earnings_express_em",
        "earnings_forecast_em",
        "earnings_report_em",
        "earnings_schedule_em",
        "fund_list_em",
        "hk_stock_list_em",
        "income_statement_em",
        "index_list_em",
        "pledge_data_em",
        "shareholder_data_em",
        "stock_bid_ask_em",
        "stock_changes_em",
        "stock_connect_em",
        "stock_fund_flow_em",
        "stock_info_em",
        "stock_kline_em",
        "stock_limit_pool_em",
        "stock_list_all_em",
        "stock_list_em",
        "stock_notices_em",
        "stock_trends_em",
    ]
)


def test_every_catalog_interface_has_document_and_sample() -> None:
    tool = _load_tool()
    names = {interface.name for interface in tool._INTERFACES}
    exported = {name for name in em.__all__ if name.endswith("_em") and not name.startswith("df_")}
    assert exported == names, "公开接口与 catalog 必须双向一致，不能漏登新接口"
    assert {name for name in em.__all__ if name.startswith("df_") and name.endswith("_em")} == {
        interface.dataframe_variant for interface in tool._INTERFACES
    }, "DataFrame 公开入口必须登记并导出"
    assert set(tool._DOC_REGISTRY) == names, "新增接口必须登记文档，不能遗漏校验"
    assert set(tool._SAMPLE_SPECS) == names, "新增接口必须登记真实数据示例"


def test_new_interfaces_require_live_samples_for_every_dataset() -> None:
    import json

    tool = _load_tool()
    for name in set(tool._DOC_REGISTRY) - _LEGACY_SAMPLE_INTERFACES:
        kind, fixture, keys, _ = tool._SAMPLE_SPECS[name]
        assert kind in {"live_report", "live_research", "live_fund_flow", "live_custom"}, (
            f"{name}: 新接口必须使用带来源校验的在线采集格式"
        )
        data = json.loads((tool._FIXTURE_DIR / fixture).read_text(encoding="utf-8"))
        assert tool.provenance(_REPO_ROOT / tool._DOC_REGISTRY[name][0], name)["字段样本"] == (
            f"tests/fixtures/eastmoney/{fixture}"
        ), f"{name}: 源码与文档必须引用同一份原始样本"
        expected = {dataset.name for dataset in tool.DATASETS.get(name, ())}
        if expected:
            actual = {
                tool._sample_case(data, key, kind)["query"].get("dataset")
                for key in keys.split(",")
            }
            assert actual == expected, f"{name}: 每种 dataset 都需要真实示例"
        for key in keys.split(","):
            assert tool._sample_title(key), f"{name}: 每种 dataset 必须有中文分组标题"
        domain, frame = tool._generate_sample(name)  # 来源、哈希、请求与映射校验；CI 全程离线。
        assert not tool._sample_readability_errors(domain + frame), (
            f"{name}: 数据示例需保持紧凑可读"
        )
