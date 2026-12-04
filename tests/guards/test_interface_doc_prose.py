"""接口文档描述锚点守卫。

描述文字无法由代码生成，但其中点名的字段、报表、主机、接口、异常与错误码
必须仍能在代码里找到锚点：字段要出现在 config 字段常量、接口源码或输出
字段来源中，报表代码要在接口源码里，接口名要在 catalog 里，异常类要在
``em.core.errors`` 里，周期 / 复权 / 错误码要与 config 映射一致。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from em.application.catalog import interface_info

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", _REPO_ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_prose_anchors_match_code() -> None:
    tool = _load_tool()
    violations: list[str] = []
    for name, (module_relative, doc_relative) in tool._DOC_REGISTRY.items():
        module = _REPO_ROOT / module_relative
        doc = _REPO_ROOT / doc_relative
        violations.extend(
            tool.check_prose(
                doc.read_text(encoding="utf-8"),
                interface_info(name),
                module,
                doc,
            )
        )
    assert not violations, "接口文档描述锚点违规:\n  - " + "\n  - ".join(violations)


def test_prose_guard_detects_field_drift() -> None:
    tool = _load_tool()
    module_relative, doc_relative = tool._DOC_REGISTRY["stock_info_em"]
    module = _REPO_ROOT / module_relative
    doc = _REPO_ROOT / doc_relative
    text = doc.read_text(encoding="utf-8").replace("f57,f58", "f999,f58", 1)
    errors = tool.check_prose(text, interface_info("stock_info_em"), module, doc)
    assert any("f999" in error for error in errors)


def test_prose_guard_detects_report_drift() -> None:
    tool = _load_tool()
    module_relative, doc_relative = tool._DOC_REGISTRY["billboard_detail_em"]
    module = _REPO_ROOT / module_relative
    doc = _REPO_ROOT / doc_relative
    text = doc.read_text(encoding="utf-8").replace(
        "RPT_DAILYBILLBOARD_DETAILSNEW", "RPT_NOT_EXIST", 1
    )
    errors = tool.check_prose(text, interface_info("billboard_detail_em"), module, doc)
    assert any("RPT_NOT_EXIST" in error for error in errors)


def test_prose_guard_detects_error_drift() -> None:
    tool = _load_tool()
    module_relative, doc_relative = tool._DOC_REGISTRY["stock_info_em"]
    module = _REPO_ROOT / module_relative
    doc = _REPO_ROOT / doc_relative
    text = doc.read_text(encoding="utf-8").replace("SecurityNotFoundError", "MissingError", 1)
    errors = tool.check_prose(text, interface_info("stock_info_em"), module, doc)
    assert any("MissingError" in error for error in errors)
