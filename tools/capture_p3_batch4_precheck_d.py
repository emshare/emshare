"""P3 第四批工作包 D（B 股、AB/AH 比价与退市行情）上游可用性预检采集。"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from capture_p3_batch4_precheck_b import ProxyRecorder, _diff_rows

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "tests/fixtures/eastmoney/p3_batch4_precheck_d.json"


def _add_price_views(rows: list[dict[str, Any]], views: tuple[tuple[str, str, str], ...]) -> None:
    """把原始价格/涨跌幅按指定除数追加为可读值，仅用于预检说明。"""
    for row in rows:
        for source, target, divisor in views:
            value = row.get(source)
            if isinstance(value, (int, float)):
                row[target] = round(value / float(divisor), 6)


def _collect_pages(
    proxy: ProxyRecorder,
    *,
    key_prefix: str,
    interface: str,
    branch: str,
    url: str,
    params: dict[str, Any],
    note: str,
    transform: Any | None = None,
) -> dict[str, Any] | None:
    first = proxy.get(
        key=f"{key_prefix}_p1",
        interface=interface,
        branch=f"{branch}第1页",
        url=url,
        params=params,
        note=note,
    )
    if not first or not isinstance(first.get("data"), dict):
        return None
    data = first["data"]
    total = int(data.get("total") or 0)
    pages = math.ceil(total / 100) if total else 1
    first_rows = [dict(row) for row in _diff_rows(data)]
    if transform is not None:
        transform(first_rows)
    first_record = proxy.records[-1]
    all_rows = list(first_rows)
    first_record["analysis"] = {
        "total": total,
        "pages": pages,
        "row_count": len(first_rows),
        "first": first_rows[0] if first_rows else None,
        "last": first_rows[-1] if first_rows else None,
    }
    for page in range(2, pages + 1):
        payload = proxy.get(
            key=f"{key_prefix}_p{page}",
            interface=interface,
            branch=f"{branch}第{page}页",
            url=url,
            params={**params, "pn": str(page)},
            note="自动翻页核对",
        )
        if payload and isinstance(payload.get("data"), dict):
            rows = [dict(row) for row in _diff_rows(payload["data"])]
            if transform is not None:
                transform(rows)
            all_rows.extend(rows)
            proxy.records[-1]["analysis"] = {
                "total": payload["data"].get("total"),
                "row_count": len(rows),
            }
    codes = [str(row.get("f12")) for row in all_rows if isinstance(row, dict)]
    prefixes = [code[:3] for code in codes if len(code) >= 3]
    first_record["analysis"].update(
        {
            "all_rows": len(all_rows),
            "unique_codes": len(set(codes)),
            "duplicate_codes": sorted({code for code in codes if codes.count(code) > 1}),
            "prefix_counts": {prefix: prefixes.count(prefix) for prefix in sorted(set(prefixes))},
        }
    )
    first_record["analysis"]["sample_rows"] = all_rows[:5]
    return first_record


def _collect_ah(proxy: ProxyRecorder) -> None:
    fields = "f193,f191,f192,f12,f13,f14,f1,f2,f4,f3,f152,f186,f190,f187,f189,f188"
    record = _collect_pages(
        proxy,
        key_prefix="ah_spot",
        interface="stock_zh_ah_spot_em",
        branch="AH 股比价",
        url="https://push2.eastmoney.com/api/qt/clist/get",
        params={
            "np": "1",
            "fltt": "1",
            "invt": "2",
            "fs": "b:DLMK0101",
            "fields": fields,
            "fid": "f3",
            "pn": "1",
            "pz": "100",
            "po": "1",
            "dect": "1",
            "wbp2u": "|0|0|0|web",
        },
        note="上游参考实现 fltt=1；H股价格 f2 需÷1000，A股 f186 需÷100，比价/溢价需÷100",
        transform=lambda rows: _add_price_views(
            rows,
            (
                ("f2", "h_price_hkd", 1000),
                ("f186", "a_price_rmb", 100),
                ("f189", "ratio", 100),
                ("f188", "premium_pct", 100),
                ("f3", "h_change_pct", 100),
                ("f187", "a_change_pct", 100),
            ),
        ),
    )
    if record:
        record["analysis"]["note"] = "H股港元、A股人民币；比价/溢价是否含汇率需按源站说明确认"


def _collect_ab(proxy: ProxyRecorder) -> None:
    fields = "f201,f202,f203,f196,f200,f197,f152,f12,f13,f14,f1,f2,f4,f3,f199"
    record = _collect_pages(
        proxy,
        key_prefix="ab_comparison",
        interface="stock_zh_ab_comparison_em",
        branch="AB 股比价",
        url="https://push2.eastmoney.com/api/qt/clist/get",
        params={
            "np": "1",
            "fltt": "1",
            "invt": "2",
            "fs": "m:1+b:BK0498,m:0+b:BK0498",
            "fields": fields,
            "fid": "f199",
            "pn": "1",
            "pz": "100",
            "po": "1",
            "dect": "1",
            "wbp2u": "|0|0|0|web",
        },
        note="上游参考实现 fltt=1；B股价格 f2 与 A股价格 f196 均按函数注释÷100，比价 f199÷100",
        transform=lambda rows: _add_price_views(
            rows,
            (
                ("f2", "b_price", 100),
                ("f196", "a_price", 100),
                ("f199", "ratio", 100),
                ("f3", "b_change_pct", 100),
                ("f197", "a_change_pct", 100),
            ),
        ),
    )
    if record:
        record["analysis"]["note"] = "AB 两边币种与比价公式不能直接按原价相除；需按源站公式确认"


def _collect_b(proxy: ProxyRecorder) -> None:
    fields = (
        "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,"
        "f22,f11,f62,f128,f136,f115,f152"
    )
    record = _collect_pages(
        proxy,
        key_prefix="b_spot",
        interface="stock_zh_b_spot_em",
        branch="B 股实时行情",
        url="https://28.push2.eastmoney.com/api/qt/clist/get",
        params={
            "pn": "1",
            "pz": "100",
            "po": "1",
            "np": "1",
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": "2",
            "invt": "2",
            "fid": "f12",
            "fs": "m:0 t:7,m:1 t:3",
            "fields": fields,
        },
        note="上游参考实现 fltt=2；沪 B(900xxx)/深 B(200xxx) 币种不同",
    )
    if record:
        rows = record["analysis"].get("sample_rows") or []
        record["analysis"]["market_prefixes"] = record["analysis"].get("prefix_counts", {})
        record["analysis"]["f13_values_sample"] = sorted(
            {row.get("f13") for row in rows if isinstance(row, dict)}
        )
        record["analysis"]["note"] = (
            "沪 B 价格为美元、深 B 价格为港元；上游参考实现 未在字段中标注币种"
        )


def _collect_stop(proxy: ProxyRecorder) -> None:
    fields = (
        "f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,"
        "f11,f62,f128,f136,f115,f152"
    )
    record = _collect_pages(
        proxy,
        key_prefix="a_stop",
        interface="stock_zh_a_stop_em",
        branch="两网及退市行情",
        url="https://40.push2.eastmoney.com/api/qt/clist/get",
        params={
            "pn": "1",
            "pz": "100",
            "po": "1",
            "np": "1",
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": "m:0 s:3",
            "fields": fields,
        },
        note="上游参考实现 fltt=2；当前板块行情，不代表全部历史退市公司",
    )
    if record:
        record["analysis"]["code_prefixes"] = record["analysis"].get("prefix_counts", {})
        record["analysis"]["note"] = "两网及退市当前集合；是否支持历史行情需另做验证"


def collect() -> list[dict[str, Any]]:
    proxy = ProxyRecorder()
    try:
        _collect_ah(proxy)
        _collect_ab(proxy)
        _collect_b(proxy)
        _collect_stop(proxy)
        return proxy.records
    finally:
        proxy.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="确认联网采集并写入证据文件")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if not args.write:
        parser.error("在线抓取会访问东财；确认后请显式传入 --write")

    records = collect()
    for record in records:
        record["package"] = "D"
    output = {
        "_provenance": {
            "purpose": "P3 第四批工作包 D 上游可用性预检",
            "captured_date": "2026-12-13",
            "transport": "emshare HttpClient (ProxyRouter auto)",
            "sample_rule": "四个 clist 板块按 100 条/页自动翻页取全；响应原样保留",
            "sha256_rule": "对解析后的 JSON 按 UTF-8 无空白序列化计算 SHA-256",
            "baseline": "上游参考实现 1.20.74 @ 0aa4d480560b67493da1af3ef40055c1d0590beb",
        },
        "checks": records,
    }
    args.output.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    failed = [record["key"] for record in records if record.get("error")]
    print(f"已写入 {len(records)} 组请求：{args.output}")
    print(f"失败 {len(failed)} 组：{', '.join(failed) if failed else '无'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
