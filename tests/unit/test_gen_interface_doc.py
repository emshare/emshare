"""接口文档骨架生成器单测。"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from em.application.catalog import interface_info

ROOT = Path(__file__).resolve().parents[2]
MODULE = (
    ROOT / "src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py"
)


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _load_tool()


def test_build_doc_contains_mechanical_sections() -> None:
    content = tool.build_doc(interface_info("shareholder_data_em"), MODULE)

    assert "## 目标地址" in content
    assert "https://data.eastmoney.com/gdhs/" in content
    assert "## 限量 / 参数规则" in content
    assert "## 输入参数 `ShareholderQuery`" in content
    assert "| `dataset` |" in content
    assert "## 输出参数" in content
    assert "| `fields` |" in content
    assert "## 接口示例（领域模型）" in content
    assert "TODO：填入真实响应片段。" in content


def test_output_block_renders_container_and_item_tables() -> None:
    block = tool.render_output_block(interface_info("stock_trends_em"), unified=False)
    assert "`Trend` 字段：" in block
    assert any(line.startswith("| `code` | `str` | — | 证券代码 |") for line in block)
    assert any(line.startswith("| `time` | `str` | — |") for line in block)


def test_no_param_input_block_has_no_table() -> None:
    block = tool.render_input_block(interface_info("board_changes_em"))
    assert len(block) == 1 and "无参数" in block[0]


def test_dataframe_example_omits_query_import_when_unused() -> None:
    lines = tool.render_dataframe_example(interface_info("board_changes_em"))
    assert not any("from em.domain.queries" in line for line in lines)


def test_output_block_renders_source_annotations() -> None:
    block = tool.render_output_block(interface_info("block_trade_detail_em"), unified=False)
    assert any("证券代码（`SECURITY_CODE`）" in line for line in block)
    assert any("成交价（`DEAL_PRICE`）" in line for line in block)


def test_output_block_renders_scope_column() -> None:
    block = tool.render_output_block(interface_info("stock_limit_pool_em"), unified=False)
    assert "| 名称 | 类型 | 单位 | 适用股池 | 描述 |" in block
    assert any("`stat_days`" in line and "除跌停外" in line for line in block)


def test_compact_output_block_renders_three_column_page_table() -> None:
    block = tool.render_output_block(interface_info("billboard_detail_em"), unified=False)
    assert block[0] == "| 名称 | 类型 | 描述 |"
    assert "`BillboardEntry` 字段：" in block
    assert block[-1].startswith("| `change_after_10d` |")


def test_missing_provenance_is_rejected(tmp_path: Path) -> None:
    module = tmp_path / "missing.py"
    module.write_text('"""没有溯源头的模块。"""\n', encoding="utf-8")
    with pytest.raises(ValueError, match="缺少溯源四行头"):
        tool.build_doc(interface_info("shareholder_data_em"), module)


def test_write_refuses_existing_document(tmp_path: Path) -> None:
    output = tmp_path / "doc.md"
    output.write_text("已有内容", encoding="utf-8")
    with pytest.raises(FileExistsError, match="拒绝覆盖"):
        tool.write_doc(output, "新内容")


def test_cli_dry_run_does_not_write(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    output = tmp_path / "dry-run.md"
    code = tool.main(
        [
            "shareholder_data_em",
            "--module",
            str(MODULE),
            "--output",
            str(output),
        ]
    )
    assert code == 0
    assert not output.exists()
    assert "未写入" in capsys.readouterr().err


def test_cli_write_and_refuse_overwrite(tmp_path: Path) -> None:
    output = tmp_path / "draft.md"
    args = [
        "shareholder_data_em",
        "--module",
        str(MODULE),
        "--output",
        str(output),
        "--write",
    ]
    assert tool.main(args) == 0
    assert output.is_file()
    assert tool.main(args) == 1


def test_check_valid_doc_passes() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    assert tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc) == []


def test_check_registry_passes() -> None:
    assert tool.check_registry() == {name: [] for name in tool._DOC_REGISTRY}


def test_sync_field_table_is_idempotent() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    text = doc.read_text(encoding="utf-8")
    count = next(
        dataset for dataset in tool.DATASETS["shareholder_data_em"] if dataset.name == "count"
    )
    assert tool.sync_field_table(text, count) == text


def test_sync_field_table_restores_stale_row() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    text = doc.read_text(encoding="utf-8")
    count = next(
        dataset for dataset in tool.DATASETS["shareholder_data_em"] if dataset.name == "count"
    )
    stale = text.replace("| `HOLDER_NUM` | 户 | 股东户数 |", "| `HOLDER_NUM` | 户 | 旧描述 |")
    assert stale != text
    assert tool.sync_field_table(stale, count) == text


def test_check_detects_field_table_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "fields.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace(
            "| `HOLDER_NUM` | 户 | 股东户数 |", "| `HOLDER_NUM` | 户 | 旧描述 |"
        ),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("字段表与 DATASETS 不一致" in error for error in errors)


def test_check_detects_input_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "drift.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("| `dataset` |", "| `unexpected` |"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("输入参数" in error for error in errors)


@pytest.mark.parametrize("name", sorted(tool._DOC_REGISTRY))
def test_sync_doc_is_idempotent(name: str) -> None:
    module_relative, doc_relative = tool._DOC_REGISTRY[name]
    text = (ROOT / doc_relative).read_text(encoding="utf-8")
    info = interface_info(name)
    assert tool.sync_doc(text, info, tool.provenance(ROOT / module_relative)) == text


def test_sync_doc_restores_mechanical_sections() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    text = doc.read_text(encoding="utf-8")
    info = interface_info("shareholder_data_em")
    stale = text.replace("- <https://data.eastmoney.com/gdfx/>\n", "").replace(
        "翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取",
        "旧的分页说明",
    )
    assert stale != text
    assert tool.sync_doc(stale, info, tool.provenance(MODULE)) == text


@pytest.mark.parametrize("name", sorted(tool._SAMPLE_SPECS))
def test_generate_sample_is_deterministic(name: str) -> None:
    domain, frame = tool._generate_sample(name)
    assert domain and frame
    assert (domain, frame) == tool._generate_sample(name)


def test_check_detects_data_sample_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "sample.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("2026-09-30", "2020-01-01"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("数据示例与 fixture 不一致" in error for error in errors)


def test_check_detects_target_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "target.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("- <https://data.eastmoney.com/gdfx/>\n", ""),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("目标地址" in error for error in errors)


def test_check_detects_output_table_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "output.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace(
            "翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取",
            "旧的分页说明",
        ),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("输出参数表" in error for error in errors)


def test_check_detects_report_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "report.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("RPT_DMSK_HOLDERS", "RPT_OLD_REPORT"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("报表明细" in error for error in errors)


def test_check_detects_missing_paired_data_example(tmp_path: Path) -> None:
    module_relative, doc_relative = tool._DOC_REGISTRY["stock_info_em"]
    source = ROOT / doc_relative
    doc = tmp_path / "paired.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("## 数据示例（DataFrame）", "## 其他示例"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("stock_info_em"), ROOT / module_relative, doc)
    assert any("一一对应" in error for error in errors)


def test_check_detects_example_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "example.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace(
            "print(page.items[0].as_dict())", "print(page.items[:3])"
        ),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("领域模型示例" in error for error in errors)
