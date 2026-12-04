"""按 catalog 与模块溯源生成接口文档骨架（第 2 步 MVP）。

只生成机械章节：接口名称、目标地址、限量、输入/输出参数表、示例骨架。
描述、DataFrame 列名、多 dataset 字段映射和数据示例仍由人工补全。

安全约束：

- 默认只打印到 stdout，必须显式 ``--write`` 才落盘；
- 目标文档已存在时拒绝覆盖；
- 模块 docstring 缺少 ``目标地址 / 字段样本 / 限量 / 最近人工校验`` 四行头时直接报错；
- 默认草稿写到 ``.arts/interface_docs/<接口>.md``，不直接进入正式文档目录。

用法::

    uv run python tools/gen_interface_doc.py shareholder_data_em \\
        --module src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py

    uv run python tools/gen_interface_doc.py shareholder_data_em \\
        --module src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py \\
        --output docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md --write
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path
from typing import Any

from em.application.catalog import interface_info
from em.application.dataset_fields import DATASETS, Dataset
from em.core.errors import EmError

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_DRAFT_DIR = _REPO_ROOT / ".arts" / "interface_docs"
_HEADER_PREFIXES = ("目标地址：", "字段样本：", "限量：", "最近人工校验：")
_QUERY_RE = re.compile(r"from em\.domain\.queries import (\w+)")
_PAGE_NAMES = frozenset({"total", "items"})
_DOC_REGISTRY = {
    "shareholder_data_em": (
        "src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py",
        "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md",
    ),
    "pledge_data_em": (
        "src/em/channels/eastmoney/ashare_pledge/pledge_data/pledge_data_em.py",
        "docs/interfaces/eastmoney/ashare_pledge/pledge_data_em.md",
    ),
    "stock_connect_em": (
        "src/em/channels/eastmoney/stock_connect/stock_connect_em.py",
        "docs/interfaces/eastmoney/stock_connect/stock_connect_em.md",
    ),
    "stock_notices_em": (
        "src/em/channels/eastmoney/ashare_notices/stock_notice/stock_notice_em.py",
        "docs/interfaces/eastmoney/ashare_notices/stock_notices_em.md",
    ),
}


def _docstring(path: Path) -> str:
    module = ast.parse(path.read_text(encoding="utf-8"))
    first = module.body[0] if module.body else None
    match first:
        case ast.Expr(value=ast.Constant(value=str() as text)):
            return text
    raise ValueError(f"{path} 缺少模块 docstring")


def provenance(path: Path) -> dict[str, str]:
    """读取模块 docstring 末尾的四行头。"""
    lines = [line.strip() for line in _docstring(path).splitlines() if line.strip()]
    block = lines[-len(_HEADER_PREFIXES) :]
    if len(block) != len(_HEADER_PREFIXES):
        raise ValueError(f"{path} 的 docstring 过短，缺少溯源四行头")
    found: dict[str, str] = {}
    for line, prefix in zip(block, _HEADER_PREFIXES, strict=True):
        if not line.startswith(prefix):
            raise ValueError(f"{path} 的 docstring 未以四行头收尾：{prefix}")
        found[prefix.rstrip("：")] = line.removeprefix(prefix).split("（", 1)[0].strip()
    return found


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def _display(path: Path) -> str:
    try:
        return path.relative_to(_REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def _query_name(info: dict[str, Any]) -> str:
    example = str(info.get("example") or "")
    match = _QUERY_RE.search(example)
    if match:
        return match.group(1)
    match = re.search(r"(\w+Query)\(", example)
    return match.group(1) if match else "Query"


def _input_table(info: dict[str, Any]) -> str:
    rows = [
        "| 名称 | 类型 | 必填 | 默认值 | 描述 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in info["inputs"]:
        required = "是" if item["required"] else "否"
        rows.append(
            f"| `{_cell(item['name'])}` | `{_cell(item['type'])}` | {required} | "
            f"`{_cell(item['default'])}` | {_cell(item['desc'])} |"
        )
    return "\n".join(rows)


def _output_table(info: dict[str, Any]) -> str:
    rows = [
        "| 名称 | 类型 | 单位 | 描述 |",
        "| --- | --- | --- | --- |",
    ]
    for item in info["outputs"]:
        rows.append(
            f"| `{_cell(item['name'])}` | `{_cell(item['type'])}` | "
            f"{_cell(item['unit'])} | {_cell(item['desc'])} |"
        )
    return "\n".join(rows)


def build_doc(info: dict[str, Any], module: Path) -> str:
    """按 catalog + 模块溯源生成一份文档草稿。"""
    meta = provenance(module)
    name = str(info["name"])
    df_variant = info.get("dataframe_variant")
    query = _query_name(info)
    df_line = (
        f"from em import {df_variant}\n"
        f"from em.domain.queries import {query}\n\n"
        f"# TODO: 按实际参数构造 {query}\n"
        f"df = {df_variant}({query}())\n"
        if df_variant
        else "# TODO: 本接口没有 DataFrame 版本。\n"
    )
    lines = [
        "<!-- 本文件由 tools/gen_interface_doc.py 生成骨架：请补全 TODO 后按手工文档审查。 -->",
        "",
        f"> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`{module.relative_to(_REPO_ROOT).as_posix()}`",
        "",
        f"# {info['desc']}",
        "",
        "## 接口名称",
        "",
        f"`{name}`" + (f" / `{df_variant}`" if df_variant else "") + f"：{info['desc']}",
        "",
        "## 目标地址",
        "",
        f"- <{meta['目标地址']}>",
        "",
        "## 描述",
        "",
        "TODO：补数据来源、上游报表、返回模型、翻页行为和已知差异。",
        "",
        "## 限量 / 参数规则",
        "",
        meta["限量"],
        "",
        f"## 输入参数 `{query}`",
        "",
        _input_table(info),
        "",
        "## 输出参数",
        "",
        _output_table(info),
        "",
        "## DataFrame 列",
        "",
        "TODO：补中文列名、顺序和空结果列行为。",
        "",
        "## 接口示例（领域模型）",
        "",
        "```python",
        str(info["example"]),
        "```",
        "",
        "## 数据示例（领域模型）",
        "",
        "```text",
        "TODO：填入真实响应片段。",
        "```",
        "",
        "## 接口示例（DataFrame）",
        "",
        "```python",
        df_line.rstrip(),
        "```",
        "",
        "## 数据示例（DataFrame）",
        "",
        "```text",
        "TODO：填入真实 DataFrame 片段。",
        "```",
        "",
        f"> 黄金样本：`{meta['字段样本']}` ｜ 最近人工校验：{meta['最近人工校验']}",
        "",
    ]
    return "\n".join(lines)


def render_field_table(dataset: Dataset) -> list[str]:
    """由 Dataset 元数据渲染四列字段表。"""
    lines = [
        "| 领域字段 | 上游列 | 单位 | 含义 |",
        "| --- | --- | --- | --- |",
    ]
    lines.extend(
        f"| `{_cell(field.name)}` | `{_cell(field.source)}` | "
        f"{_cell(field.unit)} | {_cell(field.description)} |"
        for field in dataset.fields
    )
    return lines


def _field_table_lines(text: str, dataset: str) -> list[str] | None:
    section = re.search(rf"^### {re.escape(dataset)}\n(.*?)(?=^##? |\Z)", text, re.M | re.S)
    if section is None:
        return None
    lines = section.group(1).splitlines()
    for index, line in enumerate(lines):
        if line.startswith("| 领域字段 |"):
            table = []
            for row in lines[index:]:
                if not row.startswith("|"):
                    break
                table.append(row.rstrip())
            return table
    return None


def sync_field_table(text: str, dataset: Dataset) -> str:
    """用 DATASETS 元数据替换文档中某个 dataset 的字段表。"""
    pattern = re.compile(
        rf"(^### {re.escape(dataset.name)}\n(?:.*?)^\| 领域字段 \|[^\n]*\n(?:\|[^\n]*\n)*)",
        re.M | re.S,
    )
    match = pattern.search(text)
    if match is None:
        raise ValueError(f"找不到 dataset {dataset.name!r} 的字段表")
    table = "\n".join(render_field_table(dataset)) + "\n"
    body = match.group(1)
    table_start = body.index("| 领域字段 |")
    return text[: match.start()] + body[:table_start] + table + text[match.end() :]


def _section(text: str, heading: str) -> str | None:
    match = re.search(rf"^## {heading}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else None


def _table_names(section: str | None) -> list[str]:
    if section is None:
        return []
    return re.findall(r"^\|\s*`([^`]+)`\s*\|", section, re.M)


def check_doc(info: dict[str, Any], module: Path, doc: Path) -> list[str]:
    """校验现有文档的机械章节是否与 catalog 和模块溯源一致。"""
    text = doc.read_text(encoding="utf-8")
    meta = provenance(module)
    errors: list[str] = []

    target = _section(text, "目标地址")
    if target is None or meta["目标地址"] not in target:
        errors.append(f"{doc}: ## 目标地址 未包含 {meta['目标地址']}")

    input_section = _section(text, "输入参数")
    input_names = _table_names(input_section)
    expected_inputs = [str(item["name"]) for item in info["inputs"]]
    if input_names != expected_inputs:
        errors.append(f"{doc}: 输入参数 {input_names} != catalog {expected_inputs}")

    output_names = _table_names(_section(text, "输出参数"))
    expected_outputs = [str(item["name"]) for item in info["outputs"]]
    if output_names != expected_outputs and set(output_names) != _PAGE_NAMES:
        errors.append(
            f"{doc}: 输出参数 {output_names} 既不等于 catalog {expected_outputs}，也不是分页字段"
        )

    for token in re.findall(r"每页 \d+ 条", meta["限量"]):
        if token not in text:
            errors.append(f"{doc}: 缺少限量口径 {token!r}")

    for dataset in DATASETS.get(str(info["name"]), ()):
        actual = _field_table_lines(text, dataset.name)
        expected = render_field_table(dataset)
        if actual != expected:
            errors.append(f"{doc}: dataset {dataset.name!r} 字段表与 DATASETS 不一致")
    return errors


def sync_registry(write: bool) -> int:
    """把注册表内文档的字段表同步为 DATASETS 元数据。"""
    changed = 0
    for name, (_module, doc_relative) in _DOC_REGISTRY.items():
        datasets = DATASETS.get(name)
        if not datasets:
            continue
        path = _REPO_ROOT / doc_relative
        original = path.read_text(encoding="utf-8")
        text = original
        for dataset in datasets:
            text = sync_field_table(text, dataset)
        if text == original:
            print(f"已同步 {doc_relative}")
            continue
        changed += 1
        if write:
            path.write_text(text, encoding="utf-8")
            print(f"已更新 {doc_relative}")
        else:
            print(f"待更新 {doc_relative}（加 --write 落盘）")
    print(f"字段表检查完成：{len(_DOC_REGISTRY)} 个接口，变更 {changed} 个")
    return 0


def check_registry() -> dict[str, list[str]]:
    """检查 _DOC_REGISTRY 中的全部接口文档。"""
    results: dict[str, list[str]] = {}
    for name, (module_relative, doc_relative) in _DOC_REGISTRY.items():
        errors = check_doc(
            interface_info(name),
            _REPO_ROOT / module_relative,
            _REPO_ROOT / doc_relative,
        )
        results[name] = errors
    return results


def write_doc(path: Path, content: str) -> None:
    if path.exists():
        raise FileExistsError(f"目标文档已存在，拒绝覆盖：{path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="按 catalog 与模块溯源生成接口文档骨架")
    parser.add_argument("name", nargs="?", help="接口名，如 shareholder_data_em")
    parser.add_argument("--module", help="渠道叶子模块（仓库相对路径）")
    parser.add_argument(
        "--output",
        help="输出文档路径；默认 .arts/interface_docs/<接口>.md；--check 时为待校验文档",
    )
    parser.add_argument("--write", action="store_true", help="写入文件（默认只打印）")
    parser.add_argument("--check", action="store_true", help="校验现有文档的机械章节")
    parser.add_argument("--all", action="store_true", help="配合 --check 校验注册表中的全部文档")
    parser.add_argument(
        "--sync-fields",
        action="store_true",
        help="用 DATASETS 元数据同步注册表内文档的字段表；默认 dry-run",
    )
    args = parser.parse_args(argv)

    if args.sync_fields:
        if args.check:
            print("--sync-fields 不能与 --check 同时使用", file=sys.stderr)
            return 2
        return sync_registry(args.write)

    if args.check:
        if args.all:
            results = check_registry()
            for _name, errors in results.items():
                for error in errors:
                    print(error, file=sys.stderr)
            failed = sum(bool(errors) for errors in results.values())
            print(f"已校验 {len(results)} 个接口，失败 {failed} 个")
            return 1 if failed else 0
        if not args.name or not args.module or not args.output:
            print("--check 需要 name、--module 和 --output", file=sys.stderr)
            return 2
        module = (_REPO_ROOT / args.module).resolve()
        doc = Path(args.output) if Path(args.output).is_absolute() else _REPO_ROOT / args.output
        if not module.is_file() or not doc.is_file():
            print(f"模块或文档不存在：{args.module} / {args.output}", file=sys.stderr)
            return 1
        try:
            errors = check_doc(interface_info(args.name), module, doc)
        except (EmError, ImportError, ValueError, KeyError) as exc:
            print(f"校验失败：{exc}", file=sys.stderr)
            return 1
        for error in errors:
            print(error, file=sys.stderr)
        return 1 if errors else 0

    if args.all:
        print("--all 只能与 --check 一起使用", file=sys.stderr)
        return 2
    if not args.name or not args.module:
        print("生成草稿需要 name 和 --module", file=sys.stderr)
        return 2
    module = (_REPO_ROOT / args.module).resolve()
    if not module.is_file():
        print(f"模块不存在：{args.module}", file=sys.stderr)
        return 1
    try:
        content = build_doc(interface_info(args.name), module)
    except (EmError, ImportError, ValueError, KeyError) as exc:
        print(f"生成失败：{exc}", file=sys.stderr)
        return 1

    output = Path(args.output) if args.output else _DEFAULT_DRAFT_DIR / f"{args.name}.md"
    if not output.is_absolute():
        output = _REPO_ROOT / output
    if not args.write:
        print(content)
        print(f"\n（未写入；草稿路径：{_display(output)}）", file=sys.stderr)
        return 0
    try:
        write_doc(output, content)
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"已生成 {_display(output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
