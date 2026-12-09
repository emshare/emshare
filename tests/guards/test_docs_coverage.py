"""文档覆盖守卫：接口预览与目录树必须与真实代码和文档双向一致。

overview 少列接口、目录树漏收已发布模块或残留已删除条目，都属于文档与实现漂移，
由本页守卫拦住。
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import em

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OVERVIEW = _REPO_ROOT / "docs" / "interfaces" / "eastmoney" / "overview.md"
_EAST_TREE = _REPO_ROOT / "docs" / "interfaces" / "eastmoney" / "directory_tree.md"
_TOP_TREE = _REPO_ROOT / "docs" / "interfaces" / "directory_tree.md"
_CHANNEL_ROOT = _REPO_ROOT / "src" / "em" / "channels" / "eastmoney"
_DOC_ROOT = _REPO_ROOT / "docs" / "interfaces" / "eastmoney"

# 目录树条目只认树形前缀之后的名字，避免把注释里的 A/B 当成目录。
_ENTRY = re.compile(r"(?:├──|└──)\s+([\w.-]+(?:\.(?:py|md|toml|lock|typed|example))?)")
# 树中记录但不入库的本地文件。
_LOCAL_ONLY = frozenset({".env"})


def _tree_block(path: Path) -> str:
    """取目录树代码块，避免把正文里的路径当成树条目。"""
    parts = path.read_text(encoding="utf-8").split("```")
    return parts[1] if len(parts) > 1 else parts[0]


def _tracked_names() -> tuple[set[str], set[str]]:
    """已跟踪与未跟踪但未被忽略的文件名，以及它们的各级目录名。"""
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    files = {Path(line).name for line in listing if line}
    directories = {part for line in listing if line for part in Path(line).parts[:-1]}
    return files, directories


def test_overview_lists_every_public_interface() -> None:
    """接口预览必须列出全部公开入口及其 DataFrame 变体。"""
    text = _OVERVIEW.read_text(encoding="utf-8")
    names = sorted(name for name in em.__all__ if name.endswith("_em"))
    missing = [name for name in names if f"`{name}`" not in text]
    assert not missing, "overview.md 缺少公开入口:\n  - " + "\n  - ".join(missing)


def test_directory_trees_cover_every_source_entry() -> None:
    """目录树不得漏收真实存在的源码模块、渠道目录与接口文档。"""
    top = _TOP_TREE.read_text(encoding="utf-8")
    east = _EAST_TREE.read_text(encoding="utf-8")
    violations: list[str] = []
    for path in sorted((_REPO_ROOT / "src" / "em").rglob("*.py")):
        if path.name != "__init__.py" and path.name not in top:
            violations.append(f"{_TOP_TREE.name}: 未收录 {path.relative_to(_REPO_ROOT)}")
    for path in sorted(_CHANNEL_ROOT.rglob("*")):
        if "__pycache__" in path.parts:
            continue
        relative = path.relative_to(_REPO_ROOT)
        if path.is_dir():
            if path.name not in east:
                violations.append(f"{_EAST_TREE.name}: 未收录目录 {relative}")
        elif (
            path.parent == _CHANNEL_ROOT
            and path.suffix == ".py"
            and path.name != "__init__.py"
            and path.name not in east
        ):
            violations.append(f"{_EAST_TREE.name}: 未收录渠道公共模块 {relative}")
    for path in sorted(_DOC_ROOT.rglob("*_em.md")):
        if path.name not in east:
            violations.append(f"{_EAST_TREE.name}: 未收录文档 {path.relative_to(_REPO_ROOT)}")
    assert not violations, "目录树覆盖不全:\n  - " + "\n  - ".join(violations)


def test_directory_tree_entries_exist() -> None:
    """目录树里的每个条目都必须对应真实文件或目录，防止残留已删除条目。"""
    files, directories = _tracked_names()
    violations: list[str] = []
    matched = 0
    for path in (_TOP_TREE, _EAST_TREE):
        for token in sorted(set(_ENTRY.findall(_tree_block(path)))):
            matched += 1
            if token in _LOCAL_ONLY:
                continue
            if token not in files and token not in directories:
                violations.append(f"{path.name}: 条目不存在 {token}")
    assert matched >= 100, f"目录树条目解析结果过少（{matched}），正则可能已失效"
    assert not violations, "目录树含失效条目:\n  - " + "\n  - ".join(violations)
