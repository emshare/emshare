"""禁止已跟踪文件出现特定上游品牌名。

研究资料只留本地（见 .gitignore），仓库内文件名与内容都不允许再出现品牌名。
提交信息由 CI 的 commit message 检查覆盖。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BRAND = "ak" + "share"
# .gitignore 必须写明本地研究资料的文件模式，是唯一例外。
_EXEMPT = {".gitignore"}


def _tracked_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files"], cwd=_REPO_ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [_REPO_ROOT / line for line in out.splitlines() if line]


def _violations() -> list[str]:
    violations: list[str] = []
    for path in _tracked_files():
        relative = path.relative_to(_REPO_ROOT).as_posix()
        if _BRAND in relative.lower():
            violations.append(f"{relative}: 文件名")
        if relative in _EXEMPT:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(lines, 1):
            if _BRAND in line.lower():
                violations.append(f"{relative}:{number}")
    return violations


def test_no_brand_name_in_tracked_files() -> None:
    violations = _violations()
    assert not violations, f"工程文件中禁止出现上游品牌名 {_BRAND!r}:\n  - " + "\n  - ".join(
        violations
    )


def test_guard_detects_brand_name() -> None:
    sample = "示例 " + "AK" + "Share" + " 说明"
    assert _BRAND in sample.lower()
