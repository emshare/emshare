"""P3 第四批工作包 C（美股行情与财务）上游可用性预检采集。"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from capture_p3_batch4_precheck import Recorder
from capture_p3_batch4_precheck_b import ProxyRecorder, _datacenter_request, _diff_rows

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "tests/fixtures/eastmoney/p3_batch4_precheck_c.json"
DATACENTER = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
KLINE = "https://63.push2his.eastmoney.com/api/qt/stock/kline/get"
TRENDS = "https://push2his.eastmoney.com/api/qt/stock/trends2/get"
UA = {"User-Agent": "Mozilla/5.0", "Accept": "*/*"}
FIELDS1 = "f1,f2,f3,f4,f5,f6"
FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"


def _analyze_kline(record: dict[str, Any], payload: Any) -> None:
    data = (payload or {}).get("data") if isinstance(payload, dict) else None
    rows = data.get("klines") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        record["analysis"] = {"error": "无 klines"}
        return
    record["analysis"] = {
        "row_count": len(rows),
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
        "columns": len(rows[0].split(",")) if rows and isinstance(rows[0], str) else None,
        "date_span": (
            [rows[0].split(",")[0], rows[-1].split(",")[0]]
            if rows and isinstance(rows[0], str)
            else None
        ),
    }


def _analyze_trends(record: dict[str, Any], payload: Any) -> None:
    data = (payload or {}).get("data") if isinstance(payload, dict) else None
    rows = data.get("trends") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        record["analysis"] = {"error": "无 trends"}
        return
    record["analysis"] = {
        "row_count": len(rows),
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
        "time_span": (
            [rows[0].split(",")[0], rows[-1].split(",")[0]]
            if rows and isinstance(rows[0], str)
            else None
        ),
    }


def _kline_request(
    proxy: ProxyRecorder,
    *,
    key: str,
    branch: str,
    secid: str,
    klt: str,
    fqt: str,
    beg: str,
    end: str,
) -> dict[str, Any] | None:
    payload = proxy.get(
        key=key,
        interface="stock_us_hist_em",
        branch=branch,
        url=KLINE,
        params={
            "secid": secid,
            "fields1": FIELDS1,
            "fields2": FIELDS2,
            "klt": klt,
            "fqt": fqt,
            "beg": beg,
            "end": end,
            "lmt": "1000000",
        },
        note=f"预检窗口 {beg}–{end}；AKShare 原始参数为 end=20500000、lmt=1000000",
    )
    if payload is not None:
        _analyze_kline(proxy.records[-1], payload)
    return payload


def _collect_us_lists(recorder: Recorder, proxy: ProxyRecorder) -> None:
    spot_params = {
        "pn": "1",
        "pz": "100",
        "po": "1",
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f12",
        "fs": "m:105,m:106,m:107",
        "fields": (
            "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,"
            "f21,f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152"
        ),
    }
    first = proxy.get(
        key="us_spot_p1",
        interface="stock_us_spot_em",
        branch="美股全市场第1页",
        url="https://72.push2.eastmoney.com/api/qt/clist/get",
        params=spot_params,
        note="pz=100；核对 total、代码格式与字段",
    )
    total = 0
    pages = 1
    if first and isinstance(first.get("data"), dict):
        data = first["data"]
        total = int(data.get("total") or 0)
        pages = math.ceil(total / 100) if total else 1
        rows = _diff_rows(data)
        proxy.records[-1]["analysis"] = {
            "total": total,
            "pages": pages,
            "row_count": len(rows),
            "first": rows[0] if rows else None,
            "last": rows[-1] if rows else None,
            "code_rule": "f13.f12（市场号.代码）",
            "sample_codes": [f"{row.get('f13')}.{row.get('f12')}" for row in rows[:3]],
        }
        last = proxy.get(
            key="us_spot_last",
            interface="stock_us_spot_em",
            branch=f"美股全市场第{pages}页",
            url="https://72.push2.eastmoney.com/api/qt/clist/get",
            params={**spot_params, "pn": str(pages)},
            note="末页核对分页完整性",
        )
        if last and isinstance(last.get("data"), dict):
            last_rows = _diff_rows(last["data"])
            proxy.records[-1]["analysis"] = {
                "total": last["data"].get("total"),
                "row_count": len(last_rows),
                "first": last_rows[0] if last_rows else None,
                "last": last_rows[-1] if last_rows else None,
            }

    categories = {
        "科技类": "0216",
        "金融类": "0217",
        "医药食品类": "0218",
        "媒体类": "0220",
        "汽车能源类": "0219",
        "制造零售类": "0221",
    }
    for name, code in categories.items():
        payload = proxy.get(
            key=f"us_famous_{name}",
            interface="stock_us_famous_spot_em",
            branch=f"知名美股-{name}",
            url="https://69.push2.eastmoney.com/api/qt/clist/get",
            params={
                "pn": "1",
                "pz": "500",
                "po": "1",
                "np": "2",
                "ut": "bd1d9ddb04089700cf9c27f6f7426281",
                "fltt": "2",
                "invt": "2",
                "fid": "f3",
                "fs": f"b:MK{code}",
                "fields": (
                    "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,"
                    "f21,f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152"
                ),
            },
            note=f"AKShare category={name} → MK{code}",
        )
        if payload and isinstance(payload.get("data"), dict):
            data = payload["data"]
            rows = _diff_rows(data)
            proxy.records[-1]["analysis"] = {
                "total": data.get("total"),
                "row_count": len(rows),
                "first": rows[0] if rows else None,
                "last": rows[-1] if rows else None,
                "sample_codes": [f"{row.get('f13')}.{row.get('f12')}" for row in rows[:3]],
            }

    pink_params = {
        "np": "1",
        "fltt": "1",
        "invt": "1",
        "fs": "m:153",
        "fields": (
            "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,"
            "f21,f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152"
        ),
        "fid": "f3",
        "pn": "1",
        "pz": "100",
        "po": "1",
        "dect": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
    }
    pink = proxy.get(
        key="us_pink_p1",
        interface="stock_us_pink_spot_em",
        branch="粉单市场第1页",
        url="https://23.push2.eastmoney.com/api/qt/clist/get",
        params=pink_params,
        note="fltt=1；价格/涨跌幅缩放需与页面核对",
    )
    if pink and isinstance(pink.get("data"), dict):
        data = pink["data"]
        total = int(data.get("total") or 0)
        pages = math.ceil(total / 100) if total else 1
        rows = _diff_rows(data)
        proxy.records[-1]["analysis"] = {
            "total": total,
            "pages": pages,
            "row_count": len(rows),
            "first": rows[0] if rows else None,
            "last": rows[-1] if rows else None,
            "samples": rows[:5],
        }
        last = proxy.get(
            key="us_pink_last",
            interface="stock_us_pink_spot_em",
            branch=f"粉单市场第{pages}页",
            url="https://23.push2.eastmoney.com/api/qt/clist/get",
            params={**pink_params, "pn": str(pages)},
            note="末页核对分页完整性",
        )
        if last and isinstance(last.get("data"), dict):
            last_rows = _diff_rows(last["data"])
            proxy.records[-1]["analysis"] = {
                "total": last["data"].get("total"),
                "row_count": len(last_rows),
                "first": last_rows[0] if last_rows else None,
                "last": last_rows[-1] if last_rows else None,
            }


def _collect_us_hist(proxy: ProxyRecorder) -> None:
    _kline_request(
        proxy,
        key="us_hist_nvda_daily_none",
        branch="NVDA 日线不复权",
        secid="105.NVDA",
        klt="101",
        fqt="0",
        beg="20240601",
        end="20240620",
    )
    _kline_request(
        proxy,
        key="us_hist_nvda_daily_qfq",
        branch="NVDA 日线前复权",
        secid="105.NVDA",
        klt="101",
        fqt="1",
        beg="20240601",
        end="20240620",
    )
    _kline_request(
        proxy,
        key="us_hist_nvda_daily_hfq",
        branch="NVDA 日线后复权",
        secid="105.NVDA",
        klt="101",
        fqt="2",
        beg="20240601",
        end="20240620",
    )
    _kline_request(
        proxy,
        key="us_hist_nvda_weekly",
        branch="NVDA 周线",
        secid="105.NVDA",
        klt="102",
        fqt="0",
        beg="20240101",
        end="20241231",
    )
    _kline_request(
        proxy,
        key="us_hist_nvda_monthly",
        branch="NVDA 月线",
        secid="105.NVDA",
        klt="103",
        fqt="0",
        beg="20240101",
        end="20251231",
    )
    _kline_request(
        proxy,
        key="us_hist_tsla_daily_qfq",
        branch="TSLA 日线前复权",
        secid="105.TSLA",
        klt="101",
        fqt="1",
        beg="20261201",
        end="20261212",
    )
    trends = proxy.get(
        key="us_hist_tsla_min",
        interface="stock_us_hist_min_em",
        branch="TSLA 最近 5 个交易日分钟",
        url=TRENDS,
        params={
            "fields1": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58",
            "iscr": "0",
            "ndays": "5",
            "secid": "105.TSLA",
        },
        note="AKShare ndays=5；核对时间戳时区与窗口",
    )
    if trends is not None:
        _analyze_trends(proxy.records[-1], trends)


def _collect_us_financial(recorder: Recorder) -> None:
    for code in ("TSLA", "BRK_A", "BRK.A"):
        _datacenter_request(
            recorder,
            key=f"us_profile_{code}",
            interface="stock_financial_us_report_em",
            branch=f"{code} 证券代码解析",
            report_name="RPT_USF10_INFO_ORGPROFILE",
            columns="SECUCODE,SECURITY_CODE,ORG_CODE,SECURITY_INNER_CODE,ORG_NAME,ORG_EN_ABBR",
            filter_text=f'(SECURITY_CODE="{code}")',
            page_size="200",
            note="验证 SECUCODE 解析；BRK.A 预期为空",
        )
        payload = recorder.records[-1].get("response")
        result = (payload or {}).get("result") if isinstance(payload, dict) else None
        rows = result.get("data") if isinstance(result, dict) else []
        recorder.records[-1]["analysis"] = {
            "row_count": len(rows) if isinstance(rows, list) else 0,
            "first": rows[0] if isinstance(rows, list) and rows else None,
        }

    indicator_columns = (
        "ORG_CODE,SECURITY_CODE,SECUCODE,SECURITY_NAME_ABBR,SECURITY_INNER_CODE,"
        "STD_REPORT_DATE,REPORT_DATE,DATE_TYPE,DATE_TYPE_CODE,REPORT_TYPE,REPORT_DATA_TYPE,"
        "FISCAL_YEAR,START_DATE,NOTICE_DATE,ACCOUNT_STANDARD,ACCOUNT_STANDARD_NAME,CURRENCY,"
        "CURRENCY_NAME,ORGTYPE,TOTAL_INCOME,TOTAL_INCOME_YOY,PREMIUM_INCOME,PREMIUM_INCOME_YOY,"
        "PARENT_HOLDER_NETPROFIT,PARENT_HOLDER_NETPROFIT_YOY,BASIC_EPS_CS,BASIC_EPS_CS_YOY,"
        "DILUTED_EPS_CS,PAYOUT_RATIO,CAPITIAL_RATIO,ROE,ROE_YOY,ROA,ROA_YOY,DEBT_RATIO,"
        "DEBT_RATIO_YOY,EQUITY_RATIO"
    )
    for suffix, date_filter in (
        ("annual", '(DATE_TYPE_CODE="001")'),
        ("single", '(DATE_TYPE_CODE in ("003","006","007","008"))'),
        ("cumulative", '(DATE_TYPE_CODE in ("002","004"))'),
    ):
        recorder.request(
            key=f"us_indicator_TSLA_{suffix}",
            interface="stock_financial_us_analysis_indicator_em",
            branch=f"TSLA {suffix}",
            method="GET",
            url=DATACENTER,
            params={
                "reportName": "RPT_USF10_FN_GMAININDICATOR",
                "columns": "USF10_FN_GMAININDICATOR",
                "quoteColumns": "",
                "pageNumber": "",
                "pageSize": "",
                "sortTypes": "-1",
                "sortColumns": "REPORT_DATE",
                "source": "SECURITIES",
                "client": "PC",
                "filter": f'(SECUCODE="TSLA.O"){date_filter}',
            },
            headers=UA,
            note="TSLA.O；正常 ticker 分支",
        )
        payload = recorder.records[-1].get("response")
        result = (payload or {}).get("result") if isinstance(payload, dict) else None
        rows = result.get("data") if isinstance(result, dict) else []
        recorder.records[-1]["analysis"] = {
            "pages": result.get("pages") if isinstance(result, dict) else None,
            "row_count": len(rows) if isinstance(rows, list) else 0,
            "first": rows[0] if isinstance(rows, list) and rows else None,
            "last": rows[-1] if isinstance(rows, list) and rows else None,
        }

    recorder.request(
        key="us_indicator_BRK_A_annual",
        interface="stock_financial_us_analysis_indicator_em",
        branch="BRK_A 年报（IMAININDICATOR 分支）",
        method="GET",
        url=DATACENTER,
        params={
            "reportName": "RPT_USF10_FN_IMAININDICATOR",
            "columns": indicator_columns,
            "quoteColumns": "",
            "pageNumber": "",
            "pageSize": "",
            "sortTypes": "-1",
            "sortColumns": "REPORT_DATE",
            "source": "SECURITIES",
            "client": "PC",
            "filter": '(SECUCODE="BRK_A.N")(DATE_TYPE_CODE="001")',
        },
        headers=UA,
        note="下划线 ticker 走 IMAININDICATOR 分支",
    )
    payload = recorder.records[-1].get("response")
    result = (payload or {}).get("result") if isinstance(payload, dict) else None
    rows = result.get("data") if isinstance(result, dict) else []
    recorder.records[-1]["analysis"] = {
        "pages": result.get("pages") if isinstance(result, dict) else None,
        "row_count": len(rows) if isinstance(rows, list) else 0,
        "first": rows[0] if isinstance(rows, list) and rows else None,
    }

    report_types = (
        ("balance", "RPT_USF10_FN_BALANCE"),
        ("income", "RPT_USF10_FN_INCOME"),
        ("cashflow", "RPT_USSK_FN_CASHFLOW"),
    )
    for name, report in report_types:
        _datacenter_request(
            recorder,
            key=f"us_report_list_{name}",
            interface="stock_financial_us_report_em",
            branch=f"{name} 报告列表",
            report_name=report,
            columns=(
                "SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,REPORT,REPORT_DATE,FISCAL_YEAR,"
                "CURRENCY,ACCOUNT_STANDARD,REPORT_TYPE,DATE_TYPE_CODE"
            ),
            filter_text='(SECUCODE="TSLA.O")',
            page_size="5000",
            sort_types="-1",
            sort_columns="REPORT_DATE",
            note="用于核对 REPORT/DATE_TYPE_CODE/REPORT_TYPE",
        )
        payload = recorder.records[-1].get("response")
        result = (payload or {}).get("result") if isinstance(payload, dict) else None
        rows = result.get("data") if isinstance(result, dict) else []
        groups: dict[str, int] = {}
        samples: dict[str, list[str]] = {}
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict):
                continue
            key = f"{row.get('DATE_TYPE_CODE')}|{row.get('REPORT_TYPE')}"
            groups[key] = groups.get(key, 0) + 1
            samples.setdefault(key, [])
            if len(samples[key]) < 3:
                samples[key].append(str(row.get("REPORT")))
        recorder.records[-1]["analysis"] = {
            "pages": result.get("pages") if isinstance(result, dict) else None,
            "row_count": len(rows) if isinstance(rows, list) else 0,
            "groups": groups,
            "samples": samples,
        }

    report_periods = {
        "balance": {
            "annual": ("2025/FY", "2024/FY"),
            "single": ("2026/Q1", "2025/Q1"),
            "cumulative": ("2026/Q9", "2025/Q9"),
        },
        "income": {
            "annual": ("2025/FY", "2024/FY"),
            "single": ("2025/Q4", "2026/Q3"),
            "cumulative": ("2026/Q9", "2025/Q9"),
        },
        "cashflow": {
            "annual": ("2025/FY", "2024/FY"),
            "single": ("2025/Q4", "2026/Q3"),
            "cumulative": ("2026/Q9", "2025/Q9"),
        },
    }
    columns = (
        "SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,REPORT_DATE,REPORT_TYPE,REPORT,"
        "STD_ITEM_CODE,AMOUNT,ITEM_NAME"
    )
    for name, report in report_types:
        for period, reports in report_periods[name].items():
            report_filter = "(" + ",".join(f'"{item}"' for item in reports) + ")"
            _datacenter_request(
                recorder,
                key=f"us_report_{name}_{period}",
                interface="stock_financial_us_report_em",
                branch=f"TSLA {name} {period}",
                report_name=report,
                columns=columns,
                filter_text=f'(SECUCODE="TSLA.O")(REPORT in {report_filter})',
                page_size="5",
                sort_types="1,-1",
                sort_columns="STD_ITEM_CODE,REPORT_DATE",
                note="预检取第一页 5 条；正式实现需按 pages 翻页",
            )
            payload = recorder.records[-1].get("response")
            result = (payload or {}).get("result") if isinstance(payload, dict) else None
            rows = result.get("data") if isinstance(result, dict) else []
            recorder.records[-1]["analysis"] = {
                "pages": result.get("pages") if isinstance(result, dict) else None,
                "row_count": len(rows) if isinstance(rows, list) else 0,
                "first": rows[0] if isinstance(rows, list) and rows else None,
            }


def collect() -> list[dict[str, Any]]:
    recorder = Recorder()
    proxy = ProxyRecorder()
    try:
        _collect_us_lists(recorder, proxy)
        _collect_us_hist(proxy)
        _collect_us_financial(recorder)
        return [*recorder.records, *proxy.records]
    finally:
        recorder.close()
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
        record["package"] = "C"
    output = {
        "_provenance": {
            "purpose": "P3 第四批工作包 C 上游可用性预检",
            "captured_date": "2026-12-13",
            "transport": "datacenter 用 ExplicitProxySession 直连；push2/push2his 用项目 HttpClient 代理路由",
            "sample_rule": (
                "行情列表第 1 页与末页；历史/分钟按 AKShare 参数加窗口；财务报告列表 pageSize=5000，"
                "三表每个期间取第一页 5 条并登记 pages；响应原样保留"
            ),
            "sha256_rule": "对解析后的 JSON 按 UTF-8 无空白序列化计算 SHA-256",
            "baseline": "AKShare 1.20.74 @ 0aa4d480560b67493da1af3ef40055c1d0590beb",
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
