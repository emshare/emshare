"""索引同步守卫：README / overview / eastmoney 的功能清单必须与 catalog 一致。"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_sync_docs_index", _REPO_ROOT / "tools" / "sync_docs_index.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_indexes_match_catalog() -> None:
    """索引文件由 catalog 生成，出现漂移时运行 tools/sync_docs_index.py --write。"""
    stale = _load_tool().check_indexes()
    assert not stale, (
        "以下索引与 catalog 不同步，请运行 python tools/sync_docs_index.py --write：\n  - "
        + "\n  - ".join(stale)
    )
