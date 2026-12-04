"""文档同步守卫：文档里的源码路径与文档链接必须指向真实存在的文件，违反即失败。

代码移动后若文档未同步更新，本测试报错。与 test_layering.py 同属 guards 套件。
"""

import re
from dataclasses import fields
from pathlib import Path

import pytest

from em.channels.eastmoney.ashare_pledge.pledge_data import pledge_data_em as pledge
from em.channels.eastmoney.ashare_shareholders.shareholder_data import (
    shareholder_data_em as holders,
)
from em.channels.eastmoney.datacenter import Column
from em.channels.eastmoney.stock_connect import stock_connect_em as connect
from em.domain.models import StockNotice

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "interfaces" / "eastmoney"

_SRC_PATH = re.compile(r"`([^`]*\.py)`")
_MD_LINK = re.compile(r"\]\(([^)]+\.md)\)")


def _check_source_path(raw: str) -> bool:
    """反引号里的 .py 路径必须指向真实文件；不含 / 的单独文件名跳过。"""
    if "/" not in raw:
        return True
    if (ROOT / raw).is_file():
        return True
    if raw.startswith("channels/"):
        return (ROOT / "src" / "em" / raw).is_file()
    return raw.startswith(("src/", "channels/")) is False


def _check_md_link(raw: str, current_doc: Path) -> bool:
    """markdown 链接里的 .md 路径必须指向真实文件。"""
    return (current_doc.parent / raw).resolve().is_file()


def test_docs_reference_existing_files() -> None:
    violations: list[str] = []
    for doc in DOCS.rglob("*.md"):
        text = doc.read_text(encoding="utf-8")
        for match in _SRC_PATH.finditer(text):
            raw = match.group(1)
            if not _check_source_path(raw):
                violations.append(f"{doc.relative_to(ROOT)}: 源码路径不存在 `{raw}`")
        for match in _MD_LINK.finditer(text):
            raw = match.group(1)
            if not _check_md_link(raw, doc):
                violations.append(f"{doc.relative_to(ROOT)}: 文档链接不存在 `{raw}`")
    assert not violations, "文档同步违规:\n" + "\n".join(violations)


@pytest.mark.parametrize(
    "document, dataset, columns",
    [
        ("ashare_shareholders/shareholder_data_em.md", "count", holders._COUNT_FIELDS),
        ("ashare_shareholders/shareholder_data_em.md", "holdings", holders._HOLDING_FIELDS),
        (
            "ashare_shareholders/shareholder_data_em.md",
            "free_holdings",
            holders._FREE_HOLDING_FIELDS,
        ),
        ("ashare_shareholders/shareholder_data_em.md", "holder_change", holders._CHANGE_FIELDS),
        ("ashare_shareholders/shareholder_data_em.md", "holder_statistics", holders._STAT_FIELDS),
        ("ashare_shareholders/shareholder_data_em.md", "holder_analysis", holders._ANALYSIS_FIELDS),
        ("ashare_shareholders/shareholder_data_em.md", "holder_teamwork", holders._TEAM_FIELDS),
        ("ashare_pledge/pledge_data_em.md", "profile", pledge._PROFILE_FIELDS),
        ("ashare_pledge/pledge_data_em.md", "ratio", pledge._RATIO_FIELDS),
        ("ashare_pledge/pledge_data_em.md", "details", pledge._DETAIL_FIELDS),
        ("ashare_pledge/pledge_data_em.md", "industry", pledge._INDUSTRY_FIELDS),
        ("ashare_pledge/pledge_data_em.md", "institutions", pledge._INSTITUTION_FIELDS),
        ("stock_connect/stock_connect_em.md", "flow_history", connect._FLOW_FIELDS),
        ("stock_connect/stock_connect_em.md", "flow_summary", connect._FLOW_SUMMARY_FIELDS),
        ("stock_connect/stock_connect_em.md", "daily_holdings", connect._HOLDING_FIELDS),
        (
            "stock_connect/stock_connect_em.md",
            "institution_statistics",
            connect._INSTITUTION_FIELDS,
        ),
        ("stock_connect/stock_connect_em.md", "individual_history", connect._INDIVIDUAL_A_FIELDS),
        (
            "stock_connect/stock_connect_em.md",
            "individual_history_hk",
            connect._INDIVIDUAL_HK_FIELDS,
        ),
        (
            "stock_connect/stock_connect_em.md",
            "individual_detail",
            connect._INDIVIDUAL_DETAIL_FIELDS,
        ),
    ],
    ids=lambda value: value if isinstance(value, str) else None,
)
def test_unified_report_field_docs_match_mapping(
    document: str,
    dataset: str,
    columns: tuple[Column, ...],
) -> None:
    """文档须完整列出每个 dataset 的输出顺序及其上游列，防止只更新映射。"""
    document_text = (DOCS / document).read_text(encoding="utf-8")
    section = re.search(rf"^### {dataset}\n(.*?)(?=^##? |^### |\Z)", document_text, re.M | re.S)
    assert section is not None, f"{document}: 缺少 {dataset} 字段表"
    mappings = re.findall(r"^\| `([^`]+)` \| `([^`]+)` \|", section.group(1), re.M)
    assert mappings == [(column.field, column.source) for column in columns]


@pytest.mark.parametrize(
    "name",
    ["shareholder_data_em", "pledge_data_em", "stock_connect_em", "stock_notices_em"],
)
def test_unified_interfaces_are_in_preview(name: str) -> None:
    preview = (DOCS / "overview.md").read_text(encoding="utf-8")
    assert f"`{name}`" in preview and f"`df_{name}`" in preview


_INTERFACE_DOC_EXCLUDE = {"overview.md", "directory_tree.md", "eastmoney.md"}
_REQUIRED_INTERFACE_HEADINGS = (
    "## 接口名称",
    "## 目标地址",
    "## 描述",
    "## 输入参数",
    "## 输出参数",
    "## 接口示例",
    "## 数据示例",
)


def _interface_docs(root: Path = DOCS) -> list[Path]:
    return [
        doc
        for doc in root.rglob("*.md")
        if doc.name not in _INTERFACE_DOC_EXCLUDE
        and not doc.name.startswith(("_", "unified_reports"))
    ]


def _interface_doc_violations(text: str, label: str) -> list[str]:
    """返回单篇接口文档的结构违规；label 用于错误信息。"""
    violations: list[str] = []
    headings = re.findall(r"^## .+$", text, re.M)
    missing = [
        heading
        for heading in _REQUIRED_INTERFACE_HEADINGS
        if not any(line.startswith(heading) for line in headings)
    ]
    if missing:
        violations.append(f"{label}: 缺少章节 {', '.join(missing)}")
    target_section = re.search(r"^## 目标地址\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if target_section is not None and not re.search(
        r"^\s*-\s*<https?://", target_section.group(1), re.M
    ):
        violations.append(f"{label}: 目标地址缺少 - <https://...> 链接")
    data_section = re.search(r"^## 数据示例[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if data_section is None or "```" not in data_section.group(1):
        violations.append(f"{label}: 数据示例缺少代码块")
    return violations


def test_interface_docs_follow_common_template() -> None:
    """接口文档必须具备与 stock_list_em.md 相同的公共章节和数据示例。"""
    violations: list[str] = []
    for doc in _interface_docs():
        violations.extend(
            _interface_doc_violations(doc.read_text(encoding="utf-8"), str(doc.relative_to(ROOT)))
        )
    assert not violations, "接口文档结构违规:\n" + "\n".join(violations)


def test_notice_field_docs_match_model() -> None:
    document_text = (DOCS / "ashare_notices/stock_notices_em.md").read_text(encoding="utf-8")
    section = re.search(r"^### notices\n(.*?)(?=^##? |\Z)", document_text, re.M | re.S)
    assert section is not None, "stock_notices_em.md: 缺少 notices 字段表"
    documented = re.findall(r"^\| `([^`]+)` \| `[^`]+` \|", section.group(1), re.M)
    assert documented == [field.name for field in fields(StockNotice)]
