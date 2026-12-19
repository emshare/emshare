"""命名与文档结构守卫。

覆盖无法由文档生成器判断的约定：接口模块独占同名目录、``_em`` 后缀只给公开接口、
README 接口清单与 catalog 一致、查询句柄统一归口、接口文档首行结构与描述实质、
以及工程内禁止任务代号命名。
"""

from __future__ import annotations

import ast
import importlib.util
import re
import subprocess
from pathlib import Path
from types import ModuleType

import em

_REPO_ROOT = Path(__file__).resolve().parents[2]

# 2026-12-06 之前已发布的平铺模块，只减不增；新接口必须独占同名目录。
# 公开接口名与模块名不一致的历史命名，只减不增。
_MODULE_ALIASES = {
    "stock_notices_em": "stock_notice",
    "stock_list_all_em": "stock_list",
    # 个股资金流三个入口共用同一模块，模块名取接口族名。
    "stock_fund_flow_individual_rank_em": "stock_fund_flow",
    "stock_fund_flow_main_em": "stock_fund_flow",
}

_TASK_CODE = re.compile(r"(?i)\bp\d{1,2}[-_][a-z]\b")
_CJK = re.compile(r"[\u4e00-\u9fff]")
_SOURCE_SUFFIXES = {".py", ".md", ".json", ".toml", ".in", ".cfg", ".txt"}


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", _REPO_ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _public_interfaces() -> list[str]:
    return sorted(
        name for name in em.__all__ if name.endswith("_em") and not name.startswith("df_")
    )


def _repo_files() -> list[Path]:
    """已跟踪与未跟踪但未被忽略的文件；本地研究资料不参与守卫。"""
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    return [_REPO_ROOT / line for line in listing if line]


def test_interface_modules_live_in_their_own_directory() -> None:
    """每个接口模块独占一个同名目录，避免多个接口或公共模块混放。"""
    tool = _load_tool()
    violations: list[str] = []
    for name, (module_relative, _) in tool._DOC_REGISTRY.items():
        path = Path(module_relative)
        expected = _MODULE_ALIASES.get(name, name.removesuffix("_em"))
        stem = path.stem.removesuffix("_em")
        if stem != expected:
            violations.append(f"{module_relative}: {name} 的模块名应为 {expected}_em.py")
            continue
        if path.parent.name != stem:
            violations.append(f"{module_relative}: 接口模块须放在同名目录 {stem}/ 下")
    assert not violations, "接口模块目录违规:\n  - " + "\n  - ".join(violations)


def test_em_suffix_is_reserved_for_public_interfaces() -> None:
    """``*_em.py`` 只用于已登记的公开接口模块，公共构造器不得占用该后缀。"""
    tool = _load_tool()
    registered = {Path(module).name for module, _ in tool._DOC_REGISTRY.values()}
    violations = [
        path.relative_to(_REPO_ROOT).as_posix()
        for path in (_REPO_ROOT / "src" / "em" / "channels").rglob("*_em.py")
        if path.name not in registered
    ]
    assert not violations, "以下 *_em.py 未登记为公开接口:\n  - " + "\n  - ".join(violations)


# 接口名关键字 -> 渠道分组；按顺序匹配，命中即返回。
_GROUP_RULES = (
    (r"^board_", "ashare_boards"),
    (r"^index_", "ashare_indices"),
    (r"^hk_", "hk_market"),
    (r"^us_", "us_market"),
    (r"^fund_", "fund_market"),
    (r"^shareholder", "ashare_shareholders"),
    (r"^pledge", "ashare_pledge"),
    (r"^stock_notices_", "ashare_notices"),
    (r"^stock_(dividend|repurchase|restricted_release|suspension)_", "ashare_corporate_actions"),
    (
        r"^(balance_sheet|income_statement|cash_flow_statement|stock_financial_indicator|"
        r"stock_(balance_sheet|income_statement|cash_flow_statement|share_structure|"
        r"business_composition))_",
        "ashare_financial_statements",
    ),
    (r"^earnings_", "ashare_earnings"),
    (r"^stock_issuance_", "ashare_issuance"),
    (r"^stock_company_event_", "ashare_company_events"),
    (r"^stock_goodwill_", "ashare_company_analysis"),
    (r"^stock_peer_", "ashare_company_analysis"),
    (r"^stock_account_", "ashare_market"),
    (r"^billboard_", "ashare_billboard"),
    (r"^block_trade_", "ashare_block_trade"),
    (r"research|profit_forecast", "ashare_research"),
    (r"^stock_connect|^stock_hsgt_", "stock_connect"),
)


def _expected_group(name: str) -> str:
    for pattern, group in _GROUP_RULES:
        if re.search(pattern, name):
            return group
    return "ashare_stocks"


def test_interface_group_matches_data_object() -> None:
    """接口须按数据对象归组：板块进 ashare_boards、指数进 ashare_indices 等。"""
    tool = _load_tool()
    expected_groups = {_expected_group(name) for name in tool._DOC_REGISTRY}
    assert len(expected_groups) >= 10, f"分组规则命中过少（{expected_groups}），规则可能已失效"
    violations: list[str] = []
    for name, (module_relative, _) in tool._DOC_REGISTRY.items():
        parts = Path(module_relative).parts
        actual = parts[4]  # src/em/channels/eastmoney/<group>/...
        expected = _expected_group(name)
        if actual != expected:
            violations.append(f"{name} 属于 {expected}，实际放在 {actual}（{module_relative}）")
    assert not violations, "接口分组与数据对象不一致:\n  - " + "\n  - ".join(violations)


def test_readme_matches_catalog() -> None:
    """README 的接口总数与清单必须与 catalog 同步。"""
    names = _public_interfaces()
    readme = (_REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert f"共 {len(names)} 个接口" in readme, f"README 接口总数应写为 {len(names)}"
    missing = [name for name in names if f"`{name}`" not in readme]
    assert not missing, "README 接口清单缺少:\n  - " + "\n  - ".join(missing)


def test_queries_live_in_domain_queries() -> None:
    """查询句柄统一在 domain/queries.py，不另起临时模块。"""
    violations: list[str] = []
    for path in (_REPO_ROOT / "src" / "em" / "domain").rglob("*.py"):
        if path.name == "queries.py":
            continue
        for match in re.finditer(r"^class (\w*Query)\b", path.read_text(encoding="utf-8"), re.M):
            relative = path.relative_to(_REPO_ROOT)
            violations.append(f"{relative}: {match.group(1)} 应定义在 domain/queries.py")
    assert not violations, "查询句柄归口违规:\n  - " + "\n  - ".join(violations)


def test_interface_docs_start_with_title_and_channel_line() -> None:
    """接口文档首行是标题、第三行是渠道与源码行，标题为短语而非整句说明。"""
    tool = _load_tool()
    violations: list[str] = []
    for name, (_, doc_relative) in tool._DOC_REGISTRY.items():
        lines = (_REPO_ROOT / doc_relative).read_text(encoding="utf-8").split("\n")
        if not lines or not lines[0].startswith("# "):
            violations.append(f"{doc_relative}: 首行必须是 # 标题")
            continue
        if len(lines) < 3 or not lines[2].startswith("> 渠道："):
            violations.append(f"{doc_relative}: 第三行必须是 > 渠道：… ｜ 源码：`…`")
        title = lines[0][2:].strip()
        if "；" in title or "。" in title:
            violations.append(f"{doc_relative}: 标题应为短语，不得含 ； 或 。")
        name_line = next((line for line in lines if line.startswith(f"`{name}`")), "")
        description = name_line.split("：", 1)[1].strip() if "：" in name_line else ""
        if description and title == description:
            violations.append(f"{doc_relative}: 标题不得与 ## 接口名称 的说明重复")
    assert not violations, "接口文档首部违规:\n  - " + "\n  - ".join(violations)


def test_interface_descriptions_are_substantive() -> None:
    """## 描述 必须写明来源与行为，不得只留指路占位。"""
    tool = _load_tool()
    violations: list[str] = []
    for _, (_, doc_relative) in tool._DOC_REGISTRY.items():
        text = (_REPO_ROOT / doc_relative).read_text(encoding="utf-8")
        match = re.search(r"^## 描述\n(.*?)(?=^## )", text, re.M | re.S)
        body = match.group(1).strip() if match else ""
        if len(body) < 80 or body.startswith("见下方"):
            violations.append(f"{doc_relative}: ## 描述 过短或只是指路占位（{len(body)} 字）")
    assert not violations, "接口文档描述违规:\n  - " + "\n  - ".join(violations)


def test_no_task_code_names() -> None:
    """工程文件名与源码内容不得出现「p 加数字加连字符加字母」这类任务代号。"""
    violations: list[str] = []
    for path in _repo_files():
        relative = path.relative_to(_REPO_ROOT).as_posix()
        if _TASK_CODE.search(relative):
            violations.append(f"{relative}: 文件名")
        if path.suffix not in _SOURCE_SUFFIXES:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(lines, 1):
            if _TASK_CODE.search(line):
                violations.append(f"{relative}:{number}")
    assert not violations, "工程内禁止任务代号:\n  - " + "\n  - ".join(violations)


def test_docstrings_are_written_in_chinese() -> None:
    """文档字符串首行须用中文，避免英文摘要掩盖在中文溯源四行头之前。"""
    violations: list[str] = []
    checked = 0
    for base in ("src", "tools", "tests"):
        for path in sorted((_REPO_ROOT / base).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            entries = [(0, "<module>", ast.get_docstring(tree, clean=True) or "")]
            for node in ast.walk(tree):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    entries.append(
                        (node.lineno, node.name, ast.get_docstring(node, clean=True) or "")
                    )
            for lineno, name, doc in entries:
                if not doc:
                    continue
                checked += 1
                summary = next((line.strip() for line in doc.splitlines() if line.strip()), "")
                if not _CJK.search(summary):
                    relative = path.relative_to(_REPO_ROOT)
                    violations.append(f"{relative}:{lineno} {name} 首行没有中文：{summary[:60]}")
    assert checked > 500, f"文档字符串解析结果过少（{checked}），AST 逻辑可能已失效"
    assert not violations, "文档字符串首行须用中文:\n  - " + "\n  - ".join(violations)
