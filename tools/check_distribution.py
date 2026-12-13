"""校验发布元数据、包内资源与 sdist 的分发内容。"""

from __future__ import annotations

import argparse
import hashlib
import tarfile
import zipfile
from email.parser import BytesParser
from fnmatch import fnmatch
from pathlib import Path

# PyPI 单文件上限 100 MB；发布前留 5 MB 余量，避免上传阶段才失败
MAX_SDIST_BYTES = 95 * 1024 * 1024

# 仅用于仓库内离线重放与语义复核的大型在线验收证据，不进入 sdist。
# MANIFEST.in 必须同步排除这些路径，避免源码包重新逼近 PyPI 单文件上限。
SDIST_EXCLUDED_FIXTURES = (
    "tests/fixtures/eastmoney/research_holdings_behavior_full_validation",
    "tests/fixtures/eastmoney/research_holdings_behavior_identity_probe",
    "tests/fixtures/eastmoney/financial_indicators_field_evidence.json.gz",
)
# 本地预检记录同样只保留在仓库内，被 .gitignore 忽略但可能被本地构建收集。
_LOCAL_PRECHECK_PATTERN = "tests/fixtures/eastmoney/*precheck*.json"


def _is_sdist_excluded(name: str) -> bool:
    return any(
        name == item or name.startswith(f"{item}/") for item in SDIST_EXCLUDED_FIXTURES
    ) or fnmatch(name, _LOCAL_PRECHECK_PATTERN)


def check_distribution(directory: Path, version: str) -> None:
    root = Path(__file__).resolve().parents[1]
    wheel = directory / f"emshare-{version}-py3-none-any.whl"
    sdist = directory / f"emshare-{version}.tar.gz"
    assert set(directory.glob("*.whl")) == {wheel}, "Expected exactly one versioned wheel"
    assert set(directory.glob("*.tar.gz")) == {sdist}, "Expected exactly one versioned sdist"
    sdist_size = sdist.stat().st_size
    assert sdist_size <= MAX_SDIST_BYTES, (
        f"sdist 体积 {sdist_size / 1024 / 1024:.1f} MB 超过 "
        f"{MAX_SDIST_BYTES / 1024 / 1024:.0f} MB 发布上限，请精简 tests/fixtures"
    )
    package_files = {
        path.relative_to(root / "src").as_posix()
        for path in (root / "src/em").rglob("*")
        if path.is_file() and (path.suffix == ".py" or path.name in {"py.typed", "env.example"})
    }
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        assert package_files <= names, f"Wheel missing: {sorted(package_files - names)}"
        metadata = BytesParser().parsebytes(archive.read(f"emshare-{version}.dist-info/METADATA"))
        assert metadata["Name"] == "emshare" and metadata["Version"] == version
        assert metadata["Requires-Python"] == ">=3.10"
        assert "pandas" in metadata.get_all("Provides-Extra", [])
        entry_points = archive.read(f"emshare-{version}.dist-info/entry_points.txt").decode()
        assert "emshare = em.cli:main" in entry_points
    with tarfile.open(sdist) as archive:
        prefix = f"emshare-{version}/"
        sdist_names = set(archive.getnames())
        fixture_files = {
            path.relative_to(root).as_posix()
            for path in (root / "tests/fixtures").rglob("*")
            if path.is_file()
            and (path.suffix == ".json" or path.name.endswith(".json.gz"))
            and not _is_sdist_excluded(path.relative_to(root).as_posix())
        }
        required = {
            "LICENSE",
            "README.md",
            "CHANGELOG.md",
            "pyproject.toml",
            "MANIFEST.in",
            "tools/gen_interface_doc.py",
            "tools/check_distribution.py",
            "tests/unit/test_corporate_actions_revalidation.py",
            *("src/" + name for name in package_files),
            *fixture_files,
        }
        missing = {prefix + name for name in required} - sdist_names
        assert not missing, f"Sdist missing: {sorted(missing)}"
        distributed = {name.removeprefix(prefix) for name in sdist_names}
        leaked_fixtures = sorted(name for name in distributed if _is_sdist_excluded(name))
        assert not leaked_fixtures, f"Sdist contains local-only evidence: {leaked_fixtures}"
        local_only = {
            path.relative_to(root).as_posix()
            for pattern in (
                "corporate-action*.md",
                "proxy-*.md",
                "p1-acceptance-*.md",
                "f10-statements-acceptance-*.md",
                "financial-indicators-acceptance-*.md",
                "research-*-acceptance-*.md",
            )
            for path in (root / "docs").glob(pattern)
        }
        leaked = {prefix + name for name in local_only} & sdist_names
        assert not leaked, f"Sdist contains local-only docs: {sorted(leaked)}"
        for name in sdist_names:
            parts = Path(name).parts
            assert not ({".env", ".git", ".venv", "__pycache__", "README.dev.md"} & set(parts)), (
                name
            )
            assert not name.endswith((".pyc", ".pyo")), name
    for path in (wheel, sdist):
        print(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    print(
        f"sdist size: {sdist_size / 1024 / 1024:.1f} MB "
        f"(limit {MAX_SDIST_BYTES / 1024 / 1024:.0f} MB)"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("dist"))
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    check_distribution(args.directory, args.version)


if __name__ == "__main__":
    main()
