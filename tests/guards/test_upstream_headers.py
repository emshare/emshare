"""接口溯源四行头与目标地址一致性守卫。

新增渠道叶子模块的 docstring 必须以四行头收尾，把「目标地址、字段样本、限量、
最近人工校验」放在代码旁边，而不是只写在手工文档里。本守卫同时校验接口文档的
``## 目标地址`` 包含模块声明的 URL，避免代码与文档各写一个地址。

当前覆盖接口及本批新增接口；后续新增接口须把模块加入 ``_MODULES``，这是一份
只增不减的棘轮清单。
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_MODULES = {
    "src/em/channels/eastmoney/ashare_research/stock_profit_forecast/stock_profit_forecast_em.py": (
        "docs/interfaces/eastmoney/ashare_research/stock_profit_forecast_em.md"
    ),
    "src/em/channels/eastmoney/ashare_research/stock_research_report/stock_research_report_em.py": (
        "docs/interfaces/eastmoney/ashare_research/stock_research_report_em.md"
    ),
    "src/em/channels/eastmoney/ashare_financial_statements/stock_financial_indicator/stock_financial_indicator_em.py": (
        "docs/interfaces/eastmoney/ashare_financial_statements/stock_financial_indicator_em.md"
    ),
    "src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py": (
        "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    ),
    "src/em/channels/eastmoney/ashare_pledge/pledge_data/pledge_data_em.py": (
        "docs/interfaces/eastmoney/ashare_pledge/pledge_data_em.md"
    ),
    "src/em/channels/eastmoney/stock_connect/stock_connect_em.py": (
        "docs/interfaces/eastmoney/stock_connect/stock_connect_em.md"
    ),
    "src/em/channels/eastmoney/ashare_notices/stock_notice/stock_notice_em.py": (
        "docs/interfaces/eastmoney/ashare_notices/stock_notices_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_info/stock_info_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_info_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_bid_ask/stock_bid_ask_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_bid_ask_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_trends/stock_trends_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_trends_em.md"
    ),
    "src/em/channels/eastmoney/ashare_boards/board_constituent/board_constituent_em.py": (
        "docs/interfaces/eastmoney/ashare_boards/board_constituent_em.md"
    ),
    "src/em/channels/eastmoney/ashare_indices/index_list/index_list_em.py": (
        "docs/interfaces/eastmoney/ashare_indices/index_list_em.md"
    ),
    "src/em/channels/eastmoney/fund_market/fund_list/fund_list_em.py": (
        "docs/interfaces/eastmoney/fund_market/fund_list_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_kline/stock_kline_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_kline_em.md"
    ),
    "src/em/channels/eastmoney/ashare_boards/board_kline/board_kline_em.py": (
        "docs/interfaces/eastmoney/ashare_boards/board_kline_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_detail/billboard_detail_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_detail_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_stock_stats/billboard_stock_stats_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_stock_stats_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_institution/billboard_institution_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_institution_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_institution_stats/billboard_institution_stats_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_institution_stats_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_branch_active/billboard_branch_active_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_active_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_branch_rank/billboard_branch_rank_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_rank_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_branch_stats/billboard_branch_stats_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_stats_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_branch_trades/billboard_branch_trades_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_branch_trades_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_stock_dates/billboard_stock_dates_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_stock_dates_em.md"
    ),
    "src/em/channels/eastmoney/ashare_billboard/billboard_stock/billboard_stock_em.py": (
        "docs/interfaces/eastmoney/ashare_billboard/billboard_stock_em.md"
    ),
    "src/em/channels/eastmoney/ashare_block_trade/block_trade_branch_active/block_trade_branch_active_em.py": (
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_branch_active_em.md"
    ),
    "src/em/channels/eastmoney/ashare_block_trade/block_trade_market_daily/block_trade_market_daily_em.py": (
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_market_daily_em.md"
    ),
    "src/em/channels/eastmoney/ashare_block_trade/block_trade_stock_daily/block_trade_stock_daily_em.py": (
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_stock_daily_em.md"
    ),
    "src/em/channels/eastmoney/ashare_block_trade/block_trade_detail/block_trade_detail_em.py": (
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_detail_em.md"
    ),
    "src/em/channels/eastmoney/ashare_block_trade/block_trade_stock_stats/block_trade_stock_stats_em.py": (
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_stock_stats_em.md"
    ),
    "src/em/channels/eastmoney/ashare_block_trade/block_trade_branch_rank/block_trade_branch_rank_em.py": (
        "docs/interfaces/eastmoney/ashare_block_trade/block_trade_branch_rank_em.md"
    ),
    "src/em/channels/eastmoney/ashare_boards/board_changes/board_changes_em.py": (
        "docs/interfaces/eastmoney/ashare_boards/board_changes_em.md"
    ),
    "src/em/channels/eastmoney/ashare_boards/board_fund_flow/board_fund_flow_em.py": (
        "docs/interfaces/eastmoney/ashare_boards/board_fund_flow_em.md"
    ),
    "src/em/channels/eastmoney/ashare_boards/board_industry_list/board_industry_list_em.py": (
        "docs/interfaces/eastmoney/ashare_boards/board_industry_list_em.md"
    ),
    "src/em/channels/eastmoney/ashare_earnings/earnings_express/earnings_express_em.py": (
        "docs/interfaces/eastmoney/ashare_earnings/earnings_express_em.md"
    ),
    "src/em/channels/eastmoney/ashare_earnings/earnings_forecast/earnings_forecast_em.py": (
        "docs/interfaces/eastmoney/ashare_earnings/earnings_forecast_em.md"
    ),
    "src/em/channels/eastmoney/ashare_earnings/earnings_report/earnings_report_em.py": (
        "docs/interfaces/eastmoney/ashare_earnings/earnings_report_em.md"
    ),
    "src/em/channels/eastmoney/ashare_earnings/earnings_schedule/earnings_schedule_em.py": (
        "docs/interfaces/eastmoney/ashare_earnings/earnings_schedule_em.md"
    ),
    "src/em/channels/eastmoney/ashare_financial_statements/balance_sheet/balance_sheet_em.py": (
        "docs/interfaces/eastmoney/ashare_financial_statements/balance_sheet_em.md"
    ),
    "src/em/channels/eastmoney/ashare_financial_statements/cash_flow_statement/cash_flow_statement_em.py": (
        "docs/interfaces/eastmoney/ashare_financial_statements/cash_flow_statement_em.md"
    ),
    "src/em/channels/eastmoney/ashare_financial_statements/income_statement/income_statement_em.py": (
        "docs/interfaces/eastmoney/ashare_financial_statements/income_statement_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_changes/stock_changes_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_changes_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_fund_flow_em.md"
    ),
    "src/em/channels/eastmoney/hk_market/hk_stock_list/hk_stock_list_em.py": (
        "docs/interfaces/eastmoney/hk_market/hk_stock_list_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_list/stock_list_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_list_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_limit_pool/stock_limit_pool_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_limit_pool_em.md"
    ),
    "src/em/channels/eastmoney/ashare_stocks/stock_valuation/stock_valuation_em.py": (
        "docs/interfaces/eastmoney/ashare_stocks/stock_valuation_em.md"
    ),
    "src/em/channels/eastmoney/ashare_corporate_actions/stock_dividend/stock_dividend_em.py": (
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_dividend_em.md"
    ),
    "src/em/channels/eastmoney/ashare_corporate_actions/stock_repurchase/stock_repurchase_em.py": (
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_repurchase_em.md"
    ),
    "src/em/channels/eastmoney/ashare_corporate_actions/stock_restricted_release/stock_restricted_release_em.py": (
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_restricted_release_em.md"
    ),
    "src/em/channels/eastmoney/ashare_corporate_actions/stock_suspension/stock_suspension_em.py": (
        "docs/interfaces/eastmoney/ashare_corporate_actions/stock_suspension_em.md"
    ),
}
_HEADER_PREFIXES = ("目标地址：", "字段样本：", "限量：", "最近人工校验：")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_URL_RE = re.compile(r"https?://[^\s<>)]+")


def _docstring(path: Path) -> str:
    module = ast.parse(path.read_text(encoding="utf-8"))
    first = module.body[0] if module.body else None
    match first:
        case ast.Expr(value=ast.Constant(value=str() as text)):
            return text
    raise AssertionError(f"{path} 缺少模块 docstring")


def _trailer_lines(path: Path) -> list[str]:
    return [line.strip() for line in _docstring(path).splitlines() if line.strip()]


def _value(line: str, prefix: str) -> str:
    return line.removeprefix(prefix).split("（", 1)[0].strip()


def _doc_target_urls(doc: Path) -> list[str]:
    text = doc.read_text(encoding="utf-8")
    section = re.search(r"^## 目标地址\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert section is not None, f"{doc} 缺少 ## 目标地址"
    return _URL_RE.findall(section.group(1))


def test_guard_is_not_vacuous() -> None:
    assert len(_MODULES) >= 4
    for relative, doc in _MODULES.items():
        assert (_REPO_ROOT / relative).is_file(), f"守卫模块不存在：{relative}"
        assert (_REPO_ROOT / doc).is_file(), f"守卫文档不存在：{doc}"


@pytest.mark.parametrize("relative", sorted(_MODULES))
def test_docstring_ends_with_provenance_header(relative: str) -> None:
    lines = _trailer_lines(_REPO_ROOT / relative)
    assert len(lines) >= len(_HEADER_PREFIXES), f"{relative} 的 docstring 过短"
    actual = lines[-len(_HEADER_PREFIXES) :]
    for line, prefix in zip(actual, _HEADER_PREFIXES, strict=True):
        assert line.startswith(prefix), (
            f"{relative} 的 docstring 未以四行头收尾：期望末四行依次为 "
            f"{' / '.join(_HEADER_PREFIXES)}"
        )


@pytest.mark.parametrize("relative", sorted(_MODULES))
def test_target_address_is_http_and_matches_doc(relative: str) -> None:
    line = next(
        line for line in _trailer_lines(_REPO_ROOT / relative) if line.startswith("目标地址：")
    )
    urls = _value(line, "目标地址：").split()
    assert urls, f"{relative} 的目标地址为空"
    for url in urls:
        assert url.startswith(("http://", "https://")), (
            f"{relative} 的目标地址不是 http(s)：{url!r}"
        )
    doc_urls = _doc_target_urls(_REPO_ROOT / _MODULES[relative])
    missing = [url for url in urls if url not in doc_urls]
    assert not missing, (
        f"{relative} 的目标地址 {missing} 不在文档 {_MODULES[relative]} 的 ## 目标地址 中：{doc_urls}"
    )


@pytest.mark.parametrize("relative", sorted(_MODULES))
def test_sample_path_exists(relative: str) -> None:
    line = next(
        line for line in _trailer_lines(_REPO_ROOT / relative) if line.startswith("字段样本：")
    )
    sample = _value(line, "字段样本：")
    assert sample.startswith("tests/fixtures/"), (
        f"{relative} 的字段样本不在 tests/fixtures：{sample}"
    )
    assert (_REPO_ROOT / sample).is_file(), f"{relative} 引用的字段样本不存在：{sample}"


@pytest.mark.parametrize("relative", sorted(_MODULES))
def test_verified_date_format(relative: str) -> None:
    line = next(
        line for line in _trailer_lines(_REPO_ROOT / relative) if line.startswith("最近人工校验：")
    )
    value = _value(line, "最近人工校验：")
    assert _DATE_RE.match(value), f"{relative} 的最近人工校验日期格式不合法：{value!r}"


@pytest.mark.parametrize("relative", sorted(_MODULES))
def test_limits_are_declared(relative: str) -> None:
    line = next(line for line in _trailer_lines(_REPO_ROOT / relative) if line.startswith("限量："))
    assert len(_value(line, "限量：")) >= 5, f"{relative} 的限量说明过短"
