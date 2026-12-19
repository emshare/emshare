"""同步接口索引：README 接口表 / overview 条目 / eastmoney 功能表。

索引内容全部由 catalog 与文档注册表派生，禁止手工维护：
- README「有哪些接口」表格与接口总数；
- overview.md「接口一览表」条目；
- eastmoney.md「功能」表格。

用法::

    python tools/sync_docs_index.py --check   # 只检查，发现漂移返回 1
    python tools/sync_docs_index.py --write   # 按生成结果覆写
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

_REPO_ROOT = Path(__file__).resolve().parents[1]

_CATEGORY_ORDER = (
    "market",
    "kline",
    "trends",
    "fund_flow",
    "board",
    "pool",
    "changes",
    "billboard",
    "block_trade",
    "earnings",
    "financial_statements",
    "corporate_action",
    "issuance",
    "company_event",
    "company_analysis",
    "account",
    "research",
    "fund",
    "shareholder",
    "pledge",
    "stock_connect",
    "notice",
    "stock",
    "index",
    "hk",
    "us",
)
_CATEGORY_LABELS = {
    "market": "行情列表",
    "kline": "K 线与分时",
    "trends": "分时",
    "fund_flow": "资金流",
    "board": "板块",
    "pool": "涨跌停股池",
    "changes": "盘中异动",
    "billboard": "龙虎榜",
    "block_trade": "大宗交易",
    "earnings": "业绩",
    "financial_statements": "财务报表",
    "corporate_action": "公司行动",
    "issuance": "发行与 IPO",
    "company_event": "公司事件",
    "company_analysis": "公司分析",
    "account": "市场账户",
    "research": "研报与预测",
    "fund": "基金与机构持仓",
    "shareholder": "股东",
    "pledge": "股权质押",
    "stock_connect": "沪深港通",
    "notice": "公告",
    "stock": "个股",
    "index": "指数",
    "hk": "港股",
    "us": "美股",
}


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", _REPO_ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _doc_title(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            import re

            return re.sub(r"接口(?=（|$)", "", line[2:].strip()).strip()
    return path.stem


def _records() -> list[dict[str, str]]:
    from em.application.catalog import _INTERFACES

    tool = _load_tool()
    order = {name: index for index, name in enumerate(_CATEGORY_ORDER)}
    records: list[dict[str, str]] = []
    for itf in _INTERFACES:
        module_relative, doc_relative = tool._DOC_REGISTRY[itf.name]
        doc_path = _REPO_ROOT / doc_relative
        records.append(
            {
                "name": itf.name,
                "df": itf.dataframe_variant or "",
                "category": itf.category,
                "desc": itf.desc,
                "doc": doc_relative,
                "doc_name": doc_path.name,
                "doc_link": "./"
                + doc_path.relative_to(_REPO_ROOT / "docs" / "interfaces" / "eastmoney").as_posix(),
                "module": Path(module_relative).relative_to("src/em").as_posix(),
                "module_src": module_relative,
                "title": _doc_title(doc_path),
            }
        )
    records.sort(key=lambda r: (order.get(r["category"], len(order)), r["name"]))
    return records


def _render_overview(records: list[dict[str, str]]) -> str:
    lines: list[str] = []
    for record in records:
        lines.extend(
            [
                f"### `{record['title']}`",
                f"接口：`{record['name']}`, `{record['df']}`->（DataFrame版）",
                f"描述：{record['desc']}",
                "",
                f"- 详情：[{record['doc_name']}]({record['doc_link']})",
                f"- 源码：`{record['module_src']}`",
                "",
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def _render_eastmoney_table(records: list[dict[str, str]]) -> str:
    lines = [
        "| 功能 | 接口文档 | 源码 | 公共面 |",
        "| --- | --- | --- | --- |",
    ]
    for record in records:
        lines.append(
            f"| {record['title']} | [{record['doc_name']}]({record['doc_link']}) | "
            f"`{record['module']}` | `{record['name']}` / `{record['df']}` |"
        )
    return "\n".join(lines) + "\n"


def _render_readme_table(records: list[dict[str, str]]) -> str:
    grouped: dict[str, list[dict[str, str]]] = {}
    for record in records:
        grouped.setdefault(record["category"], []).append(record)
    lines = ["| 类别 | 接口 |", "| --- | --- |"]
    for category in _CATEGORY_ORDER:
        items = grouped.get(category)
        if not items:
            continue
        cells = "、".join(f"`{item['name']}` {item['title']}" for item in items)
        lines.append(f"| {_CATEGORY_LABELS[category]} | {cells} |")
    return "\n".join(lines)


def _replace_between(text: str, start: str, end: str, body: str, *, keep_end: bool) -> str:
    left = text.index(start) + len(start)
    right = text.index(end, left)
    tail = text[right:] if keep_end else text[right + len(end) :]
    return text[:left] + body + ("\n" if keep_end else "") + tail


def sync_readme(text: str, records: list[dict[str, str]]) -> str:
    count = f"共 {len(records)} 个接口，各有对应的 `df_` 版本。不必记名字，包内自带离线检索："
    body = _render_readme_table(records) + "\n\n" + count
    start = "## 有哪些接口\n\n"
    left = text.index(start) + len(start)
    right = text.index("```python", left)
    return text[:left] + body + "\n\n" + text[right:]


def sync_overview(text: str, records: list[dict[str, str]]) -> str:
    count = len(records)
    heading = f"当前已注册 **{count} 个取数入口及其 {count} 个 DataFrame 包装**。"
    text = re.sub(
        r"当前已注册 \*\*\d+ 个取数入口及其 \d+ 个 DataFrame 包装\*\*。",
        heading,
        text,
        count=1,
    )
    body = _render_overview(records)
    return _replace_between(text, "## 接口一览表\n\n", "## 相关", body, keep_end=True)


def sync_eastmoney(text: str, records: list[dict[str, str]]) -> str:
    header = "| 功能 | 接口文档 | 源码 | 公共面 |"
    left = text.index(header)
    right = text.index("\n\n## 接口检索", left)
    return text[:left] + _render_eastmoney_table(records).rstrip() + text[right:]


def check_indexes() -> list[str]:
    """返回与 catalog 不同步的索引文件相对路径。"""
    records = _records()
    targets = {
        _REPO_ROOT / "README.md": lambda t: sync_readme(t, records),
        _REPO_ROOT / "docs/interfaces/eastmoney/overview.md": lambda t: sync_overview(t, records),
        _REPO_ROOT / "docs/interfaces/eastmoney/eastmoney.md": lambda t: sync_eastmoney(t, records),
    }
    stale: list[str] = []
    for path, render in targets.items():
        if render(path.read_text(encoding="utf-8")) != path.read_text(encoding="utf-8"):
            stale.append(path.relative_to(_REPO_ROOT).as_posix())
    return stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="同步接口索引文档")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="检查索引是否与代码同步")
    group.add_argument("--write", action="store_true", help="按生成结果覆写索引")
    args = parser.parse_args(argv)

    records = _records()
    targets = {
        _REPO_ROOT / "README.md": lambda t: sync_readme(t, records),
        _REPO_ROOT / "docs/interfaces/eastmoney/overview.md": lambda t: sync_overview(t, records),
        _REPO_ROOT / "docs/interfaces/eastmoney/eastmoney.md": lambda t: sync_eastmoney(t, records),
    }
    stale: list[str] = []
    for path, render in targets.items():
        original = path.read_text(encoding="utf-8")
        updated = render(original)
        if updated != original:
            stale.append(path.relative_to(_REPO_ROOT).as_posix())
            if args.write:
                path.write_text(updated, encoding="utf-8")
    if args.check and stale:
        print("以下索引与 catalog 不同步，请运行 --write：", file=sys.stderr)
        for item in stale:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print(f"索引检查完成：{len(targets)} 个文件，变更 {len(stale)} 个")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
