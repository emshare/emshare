"""分页元数据守卫。

接口的页长契约统一登记在 ``em.application.catalog._PAGING``；本守卫确保：
- 每个公开接口都有契约；
- 溯源四行头与文档「限量」中出现的页长数字都属于该契约；
- 单次调用接口不出现页长数字。
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import em
from em.application.catalog import paging_spec

_REPO_ROOT = Path(__file__).resolve().parents[2]

# 页长类表述：只匹配明确指向每页条数的写法，避免把总条数、年份当成页长。
_PAGE_PATTERNS = (
    r"(\d+)\s*条\s*/\s*页",
    r"单页[^\d\n]{0,10}(\d+)\s*条",
    r"每页[^\d\n]{0,8}(\d+)\s*条",
    r"(?:pz|pageSize|size)[^\d\n]{0,8}上限[^\d\n]{0,6}(\d+)",
    r"(?:pz|pageSize|size)\s*[=＝]\s*(\d+)",
    r"封顶\s*(\d+)",
)


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", _REPO_ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _page_numbers(text: str) -> set[int]:
    numbers: set[int] = set()
    for pattern in _PAGE_PATTERNS:
        numbers |= {int(value) for value in re.findall(pattern, text)}
    return numbers


def _limit_section(text: str) -> str:
    match = re.search(r"^## 限量[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def test_every_interface_declares_paging() -> None:
    """公开接口必须在 catalog 登记分页契约，避免页长散落在文档散文中。"""
    tool = _load_tool()
    missing = [name for name in tool._DOC_REGISTRY if paging_spec(name) is None]
    assert not missing, "以下接口缺少分页契约:\n  - " + "\n  - ".join(missing)
    modes = {paging_spec(name).mode for name in tool._DOC_REGISTRY}
    assert len(modes) >= 3, f"分页模式过于单一（{modes}），元数据可能已失效"


def test_provenance_and_doc_page_sizes_fit_paging() -> None:
    """溯源与文档里的页长必须落在契约允许的集合内。"""
    tool = _load_tool()
    violations: list[str] = []
    for name, (module_relative, doc_relative) in tool._DOC_REGISTRY.items():
        spec = paging_spec(name)
        if spec is None:
            continue
        allowed = set(spec.sizes)
        meta_limits = tool.provenance(_REPO_ROOT / module_relative, name)["限量"]
        for source, text in (
            ("溯源四行头", meta_limits),
            ("文档限量", _limit_section((_REPO_ROOT / doc_relative).read_text(encoding="utf-8"))),
        ):
            numbers = _page_numbers(text)
            extra = sorted(numbers - allowed)
            if extra:
                violations.append(
                    f"{name} {source}出现页长 {extra}，契约允许 {sorted(allowed)}（{spec.mode}）"
                )
    assert not violations, "页长与分页契约不一致:\n  - " + "\n  - ".join(violations)


def test_paging_specs_cover_catalog() -> None:
    """catalog 里的接口与分页契约必须双向一致，避免遗留失效条目。"""
    from em.application.catalog import _PAGING

    names = {name for name in em.__all__ if name.endswith("_em") and not name.startswith("df_")}
    assert set(_PAGING) == names, (
        f"分页契约与公开接口不一致：多出 {sorted(set(_PAGING) - names)}，"
        f"缺少 {sorted(names - set(_PAGING))}"
    )
