"""接口文档机械章节一致性守卫。

复用 ``tools/gen_interface_doc.py`` 的 ``--check`` 逻辑：目标地址来自模块溯源，
输入/输出字段名来自 catalog，限量口径来自溯源四行头。只校验这些机械项，
不把人工描述和字段映射强行生成。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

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
    assert len(tool._DOC_REGISTRY) >= 10
    for module, doc in tool._DOC_REGISTRY.values():
        assert (_REPO_ROOT / module).is_file()
        assert (_REPO_ROOT / doc).is_file()


def test_registered_docs_match_catalog_and_provenance() -> None:
    tool = _load_tool()
    results = tool.check_registry()
    violations = [error for errors in results.values() for error in errors]
    assert not violations, "接口文档机械章节违规:\n  - " + "\n  - ".join(violations)
