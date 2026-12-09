"""新增接口脚手架：生成模块与文档骨架，并列出剩余登记点。

示例::

    python tools/new_interface.py --name stock_foo_em --group ashare_stocks \
        --desc "A 股 Foo 数据" --query StockFooQuery

生成后按输出的清单补齐 catalog、registry、导出、文档注册、样例与分页契约，
再运行 ``python tools/sync_docs_index.py --write`` 与 ``pytest tests/guards``。
"""

from __future__ import annotations

import argparse
import re
from datetime import date
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_CHANNEL_ROOT = _REPO_ROOT / "src" / "em" / "channels" / "eastmoney"
_DOC_ROOT = _REPO_ROOT / "docs" / "interfaces" / "eastmoney"
_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*_em$")


def _module_source(name: str, desc: str) -> str:
    return (
        f'"""{desc}。\n\n'
        "目标地址：<待填写：上游页面地址>\n"
        "字段样本：<待填写：tests/fixtures/eastmoney/xxx.json>\n"
        "限量：<待填写：页长与翻页方式>\n"
        f"最近人工校验：{date.today().isoformat()}\n"
        '"""\n'
    )


def _doc_source(name: str, stem: str, desc: str, query: str, module: str) -> str:
    template = (_REPO_ROOT / "docs/interfaces/_template.md").read_text(encoding="utf-8")
    replacements = {
        "<接口中文名>": desc,
        "<name>": stem,
        "<填写实际源码路径>": module,
        "<Query>": query,
        "<Model / Page>": "DataRecordPage",
        "(data-samples.md)": "(../../data-samples.md)",
        "(eastmoney/ashare_stocks/stock_kline_em.md)": "(../ashare_stocks/stock_kline_em.md)",
    }
    for old, new in replacements.items():
        template = template.replace(old, new)
    return template


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成新增接口的模块与文档骨架")
    parser.add_argument("--name", required=True, help="公开接口名，如 stock_foo_em")
    parser.add_argument("--group", required=True, help="渠道分组目录，如 ashare_stocks")
    parser.add_argument("--desc", required=True, help="接口中文说明")
    parser.add_argument("--query", default="StockFooQuery", help="查询类名")
    parser.add_argument("--dry-run", action="store_true", help="只打印将写入的内容")
    args = parser.parse_args(argv)

    if not _NAME_RE.match(args.name):
        parser.error("接口名须为小写蛇形并以 _em 结尾")
    group_dir = _CHANNEL_ROOT / args.group
    if not group_dir.is_dir():
        parser.error(f"渠道分组不存在：{group_dir}")
    stem = args.name.removesuffix("_em")
    module_dir = group_dir / stem
    module_path = module_dir / f"{stem}_em.py"
    doc_path = _DOC_ROOT / args.group / f"{args.name}.md"
    module_relative = module_path.relative_to(_REPO_ROOT).as_posix()

    if module_path.exists() or doc_path.exists():
        parser.error("目标模块或文档已存在，拒绝覆盖")

    module_text = _module_source(args.name, args.desc)
    init_text = f'"""{args.desc}接口族。"""\n'
    doc_text = _doc_source(args.name, stem, args.desc, args.query, module_relative)

    if args.dry_run:
        print(f"--- {module_path.relative_to(_REPO_ROOT)} ---\n{module_text}")
        print(f"--- {doc_path.relative_to(_REPO_ROOT)} ---\n{doc_text[:400]}...")
    else:
        module_dir.mkdir(parents=True, exist_ok=True)
        (module_dir / "__init__.py").write_text(init_text, encoding="utf-8")
        module_path.write_text(module_text, encoding="utf-8")
        doc_path.parent.mkdir(parents=True, exist_ok=True)
        doc_path.write_text(doc_text, encoding="utf-8")
        print(f"已生成 {module_relative}")
        print(f"已生成 {doc_path.relative_to(_REPO_ROOT)}")

    print(
        "\n剩余登记点（缺一不可）：\n"
        f"  1. src/em/application/catalog.py：_INTERFACES 增加 {args.name}（含 category/inputs/outputs/example）\n"
        f"  2. src/em/application/catalog.py：_PAGING 增加 {args.name} 的分页契约\n"
        f"  3. src/em/application/registry.py：导入请求构造器并加入 __all__\n"
        f"  4. src/em/__init__.py：导出 {args.name} 与 df_{args.name}\n"
        f"  5. tools/gen_interface_doc.py：_DOC_REGISTRY、_SAMPLE_SPECS、_SAMPLE_TITLES\n"
        "  6. tests/fixtures/：保存真实响应样本\n"
        "  7. 运行 python tools/sync_docs_index.py --write\n"
        "  8. 运行 pytest tests/guards，按报错补齐"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
