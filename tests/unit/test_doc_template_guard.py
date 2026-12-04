"""接口文档模板与结构守卫的离线单测。"""

from pathlib import Path

import pytest

from tests.guards.test_docs_sync import (
    _REQUIRED_INTERFACE_HEADINGS,
    _interface_doc_violations,
    _interface_docs,
)

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "docs" / "interfaces"

VALID_DOC = """# 测试接口

## 接口名称

`test_em` / `df_test_em`

## 目标地址

- <https://example.com>

## 描述

测试接口。

## 输入参数 `TestQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"000001"` | 代码 |

## 输出参数 `TestPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `items` | `tuple` | 记录 |

## 接口示例（领域模型）

```python
page = test_em(TestQuery())
```

## 数据示例（领域模型）

```text
sample
```
"""


@pytest.mark.parametrize("name", ["_template.md", "_template-unified.md"])
def test_template_contains_required_sections(name: str) -> None:
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    assert _interface_doc_violations(text, name) == []
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    for required in _REQUIRED_INTERFACE_HEADINGS:
        assert any(line.startswith(required) for line in headings)
    assert "## 目标地址\n\n- <https://" in text
    assert "akshare" in text


def test_unified_template_keeps_dataset_and_mapping_sections() -> None:
    text = (TEMPLATES / "_template-unified.md").read_text(encoding="utf-8")
    assert "## dataset 与条件" in text
    assert "## 字段映射" in text
    assert "### `<dataset>`" in text


def test_guard_accepts_valid_doc() -> None:
    assert _interface_doc_violations(VALID_DOC, "valid.md") == []


def test_guard_reports_missing_section() -> None:
    doc = VALID_DOC.replace("## 目标地址\n\n- <https://example.com>\n\n", "")
    violations = _interface_doc_violations(doc, "missing.md")
    assert any("缺少章节" in violation and "## 目标地址" in violation for violation in violations)


def test_guard_requires_target_url() -> None:
    doc = VALID_DOC.replace("- <https://example.com>", "- 上游页面")
    violations = _interface_doc_violations(doc, "no-url.md")
    assert any("目标地址缺少" in violation for violation in violations)


def test_guard_requires_data_example_code_block() -> None:
    doc = VALID_DOC.replace("```text\nsample\n```", "sample")
    violations = _interface_doc_violations(doc, "no-code-block.md")
    assert any("数据示例缺少代码块" in violation for violation in violations)


def test_interface_docs_excludes_summary_and_templates(tmp_path: Path) -> None:
    (tmp_path / "normal.md").write_text("normal", encoding="utf-8")
    (tmp_path / "overview.md").write_text("overview", encoding="utf-8")
    (tmp_path / "directory_tree.md").write_text("tree", encoding="utf-8")
    (tmp_path / "eastmoney.md").write_text("channel", encoding="utf-8")
    (tmp_path / "unified_reports_livecheck.md").write_text("livecheck", encoding="utf-8")
    (tmp_path / "_template.md").write_text("template", encoding="utf-8")
    nested = tmp_path / "feature"
    nested.mkdir()
    (nested / "feature_em.md").write_text("feature", encoding="utf-8")

    names = {doc.name for doc in _interface_docs(tmp_path)}
    assert names == {"normal.md", "feature_em.md"}
