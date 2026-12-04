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

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_DRAFT_DIR = _REPO_ROOT / ".arts" / "interface_docs"
_HEADER_PREFIXES = ("目标地址：", "字段样本：", "限量：", "最近人工校验：")
_QUERY_RE = re.compile(r"from em\.domain\.queries import (\w+)")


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


def write_doc(path: Path, content: str) -> None:
    if path.exists():
        raise FileExistsError(f"目标文档已存在，拒绝覆盖：{path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="按 catalog 与模块溯源生成接口文档骨架")
    parser.add_argument("name", help="接口名，如 shareholder_data_em")
    parser.add_argument("--module", required=True, help="渠道叶子模块（仓库相对路径）")
    parser.add_argument(
        "--output",
        help="输出文档路径；默认 .arts/interface_docs/<接口>.md",
    )
    parser.add_argument("--write", action="store_true", help="写入文件（默认只打印）")
    args = parser.parse_args(argv)

    module = (_REPO_ROOT / args.module).resolve()
    if not module.is_file():
        print(f"模块不存在：{args.module}", file=sys.stderr)
        return 1
    try:
        content = build_doc(interface_info(args.name), module)
    except (ImportError, ValueError, KeyError) as exc:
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
