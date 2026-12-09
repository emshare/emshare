"""架构约定守卫：端点集中、职责分层、共享模块溯源显式化、新增接口清单。"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
from types import ModuleType

import em

_REPO_ROOT = Path(__file__).resolve().parents[2]
_CHANNELS = _REPO_ROOT / "src" / "em" / "channels"
_APPLICATION = _REPO_ROOT / "src" / "em" / "application"


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", _REPO_ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _docstring_nodes(tree: ast.AST) -> set[int]:
    """返回文档字符串 Constant 节点的 id 集合，用于排除溯源四行头。"""
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                found.add(id(body[0].value))
    return found


def test_endpoints_are_declared_in_config() -> None:
    """渠道代码里的 http(s) 端点必须集中在 config.py，不得散落在业务模块。"""
    violations: list[str] = []
    for path in sorted(_CHANNELS.rglob("*.py")):
        if path.name == "config.py" or "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstrings = _docstring_nodes(tree)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and "http" in node.value
                and id(node) not in docstrings
            ):
                violations.append(f"{path.relative_to(_REPO_ROOT)}:{node.lineno} {node.value[:60]}")
    assert not violations, "端点应登记到 config.py:\n  - " + "\n  - ".join(violations)


def test_application_does_not_parse_channel_payloads() -> None:
    """应用层只组合渠道入口，不得直接解析上游报文（mapping 归渠道层）。"""
    violations: list[str] = []
    for path in sorted(_APPLICATION.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
                "em.channels.eastmoney.mapping"
            ):
                violations.append(f"{path.name}: 导入了 {node.module}")
            if isinstance(node, ast.Name) and node.id in {"parse_jsonp", "is_ok"}:
                violations.append(f"{path.name}: 使用了 {node.id}")
    assert not violations, "应用层不得解析渠道报文:\n  - " + "\n  - ".join(violations)


def test_shared_modules_declare_provenance_overrides() -> None:
    """一个模块承载多个接口时，非主接口必须显式登记溯源覆盖，防止限量/样本被静默共用。"""
    tool = _load_tool()
    shared: dict[str, list[str]] = {}
    for name, (module_relative, _) in tool._DOC_REGISTRY.items():
        shared.setdefault(module_relative, []).append(name)
    violations: list[str] = []
    for module, names in shared.items():
        if len(names) < 2:
            continue
        stem = Path(module).stem.removesuffix("_em")
        for name in names:
            if name.removesuffix("_em") == stem:
                continue
            if name not in tool._PROVENANCE_OVERRIDES:
                violations.append(f"{name} 与 {Path(module).name} 共用模块，但未登记溯源覆盖")
    assert not violations, "共享模块溯源未显式登记:\n  - " + "\n  - ".join(violations)


def test_new_interface_registration_checklist() -> None:
    """汇总新增接口的全部登记点，缺任一项时一次性列出。"""
    from em.application.catalog import _INTERFACES, _PAGING

    tool = _load_tool()
    names = {name for name in em.__all__ if name.endswith("_em") and not name.startswith("df_")}
    catalogued = {itf.name for itf in _INTERFACES}
    readme = (_REPO_ROOT / "README.md").read_text(encoding="utf-8")
    overview = (_REPO_ROOT / "docs/interfaces/eastmoney/overview.md").read_text(encoding="utf-8")
    missing: list[str] = []
    for name in sorted(names):
        points = {
            "catalog": name in catalogued,
            "导出": hasattr(em, name) and hasattr(em, f"df_{name}"),
            "文档注册": name in tool._DOC_REGISTRY,
            "样例注册": name in tool._SAMPLE_SPECS,
            "分页契约": name in _PAGING,
            "README": f"`{name}`" in readme,
            "overview": name in overview,
        }
        absent = [key for key, ok in points.items() if not ok]
        if absent:
            missing.append(f"{name}: 缺少 {absent}")
    assert not missing, "新增接口登记不完整:\n  - " + "\n  - ".join(missing)
