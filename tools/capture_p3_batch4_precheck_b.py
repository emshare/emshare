"""P3 第四批工作包 B（港股行情、资料、情绪与基本面）上游可用性预检采集。"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from capture_p3_batch4_precheck import Recorder

from em.application.market_data import _build_client
from em.core.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "tests/fixtures/eastmoney/p3_batch4_precheck_b.json"
DATACENTER = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
UA_HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "*/*"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256_json(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _diff_rows(data: Any) -> list[dict[str, Any]]:
    """clist 的 diff 可能是列表，也可能以页码/索引为键；统一取记录列表。"""
    diff = data.get("diff") if isinstance(data, dict) else None
    if isinstance(diff, dict):
        return [item for item in diff.values() if isinstance(item, dict)]
    return [item for item in diff or [] if isinstance(item, dict)]


class ProxyRecorder:
    """通过项目 HttpClient 代理路由采集 push2 行情，并沿用统一证据结构。"""

    def __init__(self) -> None:
        self.client = _build_client(Settings.from_env())
        self.records: list[dict[str, Any]] = []

    def close(self) -> None:
        self.client.close()

    def get(
        self,
        *,
        key: str,
        interface: str,
        branch: str,
        url: str,
        params: dict[str, Any],
        note: str,
    ) -> Any | None:
        started = time.monotonic()
        try:
            text = self.client.get_text(url, params, UA_HEADERS, read_timeout=30)
            payload = json.loads(text)
            elapsed = round(time.monotonic() - started, 3)
            self.records.append(
                {
                    "key": key,
                    "package": "B",
                    "interface": interface,
                    "branch": branch,
                    "method": "GET",
                    "captured_at": _now(),
                    "transport": "emshare HttpClient (ProxyRouter auto)",
                    "url": url,
                    "params": params,
                    "note": note,
                    "attempts": 1,
                    "elapsed_sec": elapsed,
                    "status_code": 200,
                    "content_type": "application/json",
                    "response": payload,
                    "response_sha256": _sha256_json(payload),
                }
            )
            return payload
        except Exception as exc:
            self.records.append(
                {
                    "key": key,
                    "package": "B",
                    "interface": interface,
                    "branch": branch,
                    "method": "GET",
                    "captured_at": _now(),
                    "transport": "emshare HttpClient (ProxyRouter auto)",
                    "url": url,
                    "params": params,
                    "note": note,
                    "attempts": 1,
                    "elapsed_sec": round(time.monotonic() - started, 3),
                    "error": f"{type(exc).__name__}: {exc}",
                    "response": None,
                    "response_sha256": None,
                }
            )
            return None


def _datacenter_request(
    recorder: Recorder,
    *,
    key: str,
    interface: str,
    branch: str,
    report_name: str,
    columns: str,
    filter_text: str,
    page_size: str = "50",
    sort_types: str = "",
    sort_columns: str = "",
    note: str = "",
) -> Any | None:
    return recorder.request(
        key=key,
        interface=interface,
        branch=branch,
        method="GET",
        url=DATACENTER,
        params={
            "reportName": report_name,
            "columns": columns,
            "quoteColumns": "",
            "filter": filter_text,
            "pageNumber": "1",
            "pageSize": page_size,
            "sortTypes": sort_types,
            "sortColumns": sort_columns,
            "source": "F10",
            "client": "PC",
            "v": "04748497219912483",
        },
        headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"},
        note=note,
    )


def _analyze_rows(record: dict[str, Any], payload: Any, *, keys: tuple[str, ...] = ()) -> None:
    result = (payload or {}).get("result") if isinstance(payload, dict) else None
    rows = result.get("data") if isinstance(result, dict) else None
    if not isinstance(rows, list):
        return
    record["analysis"] = {
        "pages": result.get("pages"),
        "count": result.get("count"),
        "row_count": len(rows),
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
    }
    if rows and keys:
        record["analysis"]["field_values"] = {
            key: rows[0].get(key) for key in keys if isinstance(rows[0], dict)
        }


def _collect_hk_hot(recorder: Recorder, proxy: ProxyRecorder) -> None:
    payload = {
        "appId": "appId01",
        "globalId": "786e4c21-70dc-435a-93bb-38",
        "marketType": "000003",
        "pageNo": 1,
        "pageSize": 100,
    }
    rank = recorder.request(
        key="hk_hot_rank_list",
        interface="stock_hk_hot_rank_em",
        branch="港股人气榜",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getAllCurrHkUsList",
        json_body=payload,
        note="marketType=000003；sc 形如 HK|00700",
    )
    if not rank:
        return
    rows = rank.get("data") or []
    ranks = [item.get("rk") for item in rows if isinstance(item, dict)]
    symbols = [item.get("sc", "") for item in rows if isinstance(item, dict)]
    recorder.records[-1]["analysis"] = {
        "count": len(rows),
        "rank_min": min(ranks) if ranks else None,
        "rank_max": max(ranks) if ranks else None,
        "ranks_continuous": ranks == list(range(1, len(ranks) + 1)),
        "symbol_samples": symbols[:3],
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
    }
    codes = [str(item.get("sc", "")).split("|")[-1] for item in rows if isinstance(item, dict)]
    secids = [f"116.{code}" for code in codes if len(code) == 5]
    quote = proxy.get(
        key="hk_hot_rank_quotes",
        interface="stock_hk_hot_rank_em",
        branch="港股人气榜行情补充",
        url="https://push2.eastmoney.com/api/qt/ulist.np/get",
        params={
            "ut": "f057cbcbce2a86e2866ab8877db1d059",
            "fltt": "2",
            "invt": "2",
            "fields": "f14,f3,f12,f2",
            "secids": ",".join(secids),
        },
        note="116. 前缀港股行情；按代码与原始排名关联",
    )
    if quote:
        diff = _diff_rows(quote.get("data"))
        quote_codes = [item.get("f12") for item in diff if isinstance(item, dict)]
        proxy.records[-1]["analysis"] = {
            "rank_count": len(rows),
            "quote_count": len(diff),
            "same_order": quote_codes == codes,
            "missing_from_quote": sorted(set(codes) - set(quote_codes)),
            "extra_in_quote": sorted(set(quote_codes) - set(codes)),
            "top_quote_sample": diff[:3],
        }

    detail = recorder.request(
        key="hk_hot_rank_history",
        interface="stock_hk_hot_rank_detail_em",
        branch="历史趋势",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getHisHkUsList",
        json_body={
            "appId": "appId01",
            "globalId": "786e4c21-70dc-435a-93bb-38",
            "marketType": "000003",
            "srcSecurityCode": "HK|00700",
        },
        note="srcSecurityCode=HK|00700",
    )
    if detail and isinstance(detail.get("data"), list):
        rows = detail["data"]
        recorder.records[-1]["analysis"] = {
            "count": len(rows),
            "first": rows[0] if rows else None,
            "last": rows[-1] if rows else None,
        }

    realtime = recorder.request(
        key="hk_hot_rank_realtime",
        interface="stock_hk_hot_rank_detail_realtime_em",
        branch="实时变动",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getCurrentHkUsList",
        json_body={
            "appId": "appId01",
            "globalId": "786e4c21-70dc-435a-93bb-38",
            "marketType": "000003",
            "srcSecurityCode": "HK|00700",
        },
        note="盘中实时排名序列",
    )
    if realtime and isinstance(realtime.get("data"), list):
        rows = realtime["data"]
        recorder.records[-1]["analysis"] = {
            "count": len(rows),
            "first": rows[0] if rows else None,
            "last": rows[-1] if rows else None,
        }

    latest = recorder.request(
        key="hk_hot_rank_latest",
        interface="stock_hk_hot_rank_latest_em",
        branch="最新排名",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getCurrentHkUsLatest",
        json_body={
            "appId": "appId01",
            "globalId": "786e4c21-70dc-435a-93bb-38",
            "marketType": "000003",
            "srcSecurityCode": "HK|00700",
        },
        note="item/value 表形；核对键、类型与顺序",
    )
    if latest and isinstance(latest.get("data"), dict):
        data = latest["data"]
        recorder.records[-1]["analysis"] = {
            "keys": list(data.keys()),
            "value_types": {key: type(value).__name__ for key, value in data.items()},
            "values": data,
        }


def _collect_hk_profiles(recorder: Recorder) -> None:
    security = _datacenter_request(
        recorder,
        key="hk_security_profile",
        interface="stock_hk_security_profile_em",
        branch="证券资料",
        report_name="RPT_HKF10_INFO_SECURITYINFO",
        columns=(
            "SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,SECURITY_TYPE,LISTING_DATE,ISIN_CODE,BOARD,"
            "TRADE_UNIT,TRADE_MARKET,GANGGUTONGBIAODISHEN,GANGGUTONGBIAODIHU,PAR_VALUE,"
            "ISSUE_PRICE,ISSUE_NUM,YEAR_SETTLE_DAY"
        ),
        filter_text='(SECUCODE="03900.HK")',
        page_size="200",
        note="03900 绿城中国",
    )
    _analyze_rows(
        recorder.records[-1],
        security,
        keys=(
            "SECUCODE",
            "SECURITY_CODE",
            "SECURITY_NAME_ABBR",
            "SECURITY_TYPE",
            "LISTING_DATE",
            "TRADE_UNIT",
            "TRADE_MARKET",
            "GANGGUTONGBIAODISHEN",
            "GANGGUTONGBIAODIHU",
            "PAR_VALUE",
            "ISSUE_PRICE",
            "ISSUE_NUM",
            "YEAR_SETTLE_DAY",
        ),
    )

    company = _datacenter_request(
        recorder,
        key="hk_company_profile",
        interface="stock_hk_company_profile_em",
        branch="公司资料",
        report_name="RPT_HKF10_INFO_ORGPROFILE",
        columns=(
            "SECUCODE,SECURITY_CODE,ORG_NAME,ORG_EN_ABBR,BELONG_INDUSTRY,FOUND_DATE,CHAIRMAN,"
            "SECRETARY,ACCOUNT_FIRM,REG_ADDRESS,ADDRESS,YEAR_SETTLE_DAY,EMP_NUM,ORG_TEL,"
            "ORG_FAX,ORG_EMAIL,ORG_WEB,ORG_PROFILE,REG_PLACE"
        ),
        filter_text='(SECUCODE="03900.HK")',
        page_size="200",
        note="03900 绿城中国；公司资料文本较长",
    )
    _analyze_rows(
        recorder.records[-1],
        company,
        keys=("SECUCODE", "ORG_NAME", "ORG_EN_ABBR", "BELONG_INDUSTRY", "YEAR_SETTLE_DAY"),
    )

    indicator = _datacenter_request(
        recorder,
        key="hk_financial_indicator",
        interface="stock_hk_financial_indicator_em",
        branch="最新指标",
        report_name="RPT_CUSTOM_HKF10_FN_MAININDICATORMAX",
        columns=(
            "ORG_CODE,SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,SECURITY_INNER_CODE,REPORT_DATE,"
            "BASIC_EPS,PER_NETCASH_OPERATE,BPS,BPS_NEDILUTED,COMMON_ACS,PER_SHARES,"
            "ISSUED_COMMON_SHARES,HK_COMMON_SHARES,TOTAL_MARKET_CAP,HKSK_MARKET_CAP,"
            "OPERATE_INCOME,OPERATE_INCOME_SQ,OPERATE_INCOME_QOQ,OPERATE_INCOME_QOQ_SQ,"
            "HOLDER_PROFIT,HOLDER_PROFIT_SQ,HOLDER_PROFIT_QOQ,HOLDER_PROFIT_QOQ_SQ,PE_TTM,"
            "PE_TTM_SQ,PB_TTM,PB_TTM_SQ,NET_PROFIT_RATIO,NET_PROFIT_RATIO_SQ,ROE_AVG,"
            "ROE_AVG_SQ,ROA,ROA_SQ,DIVIDEND_TTM,DIVIDEND_LFY,DIVI_RATIO,DIVIDEND_RATE,IS_CNY_CODE"
        ),
        filter_text='(SECUCODE="03900.HK")',
        page_size="200",
        sort_types="-1",
        sort_columns="REPORT_DATE",
        note="03900；IS_CNY_CODE 与报告期币种待核对",
    )
    _analyze_rows(
        recorder.records[-1],
        indicator,
        keys=(
            "REPORT_DATE",
            "BASIC_EPS",
            "BPS",
            "PER_SHARES",
            "TOTAL_MARKET_CAP",
            "HKSK_MARKET_CAP",
            "OPERATE_INCOME",
            "HOLDER_PROFIT",
            "NET_PROFIT_RATIO",
            "ROE_AVG",
            "ROA",
            "IS_CNY_CODE",
        ),
    )

    dividend = _datacenter_request(
        recorder,
        key="hk_dividend_payout",
        interface="stock_hk_dividend_payout_em",
        branch="分红派息",
        report_name="RPT_HKF10_MAIN_DIVBASIC",
        columns=(
            "SECURITY_CODE,UPDATE_DATE,REPORT_TYPE,EX_DIVIDEND_DATE,DIVIDEND_DATE,"
            "TRANSFER_END_DATE,YEAR,PLAN_EXPLAIN,IS_BFP"
        ),
        filter_text='(SECURITY_CODE="03900")(IS_BFP="0")',
        page_size="200",
        sort_types="-1,-1",
        sort_columns="NOTICE_DATE,EX_DIVIDEND_DATE",
        note="03900；PLAN_EXPLAIN 为文本，日期格式与 A 股不同",
    )
    _analyze_rows(
        recorder.records[-1],
        dividend,
        keys=(
            "UPDATE_DATE",
            "REPORT_TYPE",
            "EX_DIVIDEND_DATE",
            "DIVIDEND_DATE",
            "TRANSFER_END_DATE",
            "YEAR",
            "PLAN_EXPLAIN",
        ),
    )


def _collect_comparisons(recorder: Recorder) -> None:
    reports = (
        ("growth", "RPT_PCF10_INDUSTRY_HKGROWTH"),
        ("valuation", "RPT_PCF10_INDUSTRY_HKCVALUE"),
        ("scale", "RPT_PCF10_INDUSTRY_SCALE"),
    )
    for name, report in reports:
        orig = _datacenter_request(
            recorder,
            key=f"hk_{name}_comparison_orig",
            interface=f"stock_hk_{name}_comparison_em",
            branch="AKShare 原始过滤",
            report_name=report,
            columns="ALL",
            filter_text='(SECUCODE="03900.HK")(CORRE_SECUCODE="03900.HK")',
            page_size="50",
            note="原参数同时过滤目标与 CORRE",
        )
        _analyze_rows(
            recorder.records[-1], orig, keys=("CORRE_SECURITY_CODE", "CORRE_SECURITY_NAME")
        )
        full = _datacenter_request(
            recorder,
            key=f"hk_{name}_comparison_all",
            interface=f"stock_hk_{name}_comparison_em",
            branch="移除 CORRE_SECUCODE 过滤",
            report_name=report,
            columns="ALL",
            filter_text='(SECUCODE="03900.HK")',
            page_size="50",
            note="探测同行范围；第一页 50 条",
        )
        if full and isinstance(full.get("result"), dict):
            rows = full["result"].get("data") or []
            recorder.records[-1]["analysis"] = {
                "pages": full["result"].get("pages"),
                "count": full["result"].get("count"),
                "row_count": len(rows),
                "first": rows[0] if rows else None,
                "peer_samples": [
                    (item.get("CORRE_SECURITY_CODE"), item.get("CORRE_SECURITY_NAME"))
                    for item in rows[:3]
                    if isinstance(item, dict)
                ],
                "field_list": list(rows[0].keys()) if rows and isinstance(rows[0], dict) else None,
            }


def _collect_hk_financial(recorder: Recorder) -> None:
    summary_columns = (
        "SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,START_DATE,REPORT_DATE,FISCAL_YEAR,"
        "CURRENCY,ACCOUNT_STANDARD,REPORT_TYPE"
    )
    summaries: dict[str, list[dict[str, Any]]] = {}
    for code in ("00700", "09988", "03900"):
        payload = _datacenter_request(
            recorder,
            key=f"hk_financial_summary_{code}",
            interface="stock_financial_hk_report_em",
            branch=f"{code} 报告列表与币种",
            report_name="RPT_CUSTOM_HKSK_APPFN_CASHFLOW_SUMMARY",
            columns=summary_columns,
            filter_text=f'(SECUCODE="{code}.HK")',
            page_size="200",
            note="报告类型、报告期、财年截止日与币种映射来源",
        )
        if payload and isinstance(payload.get("result"), dict):
            data = payload["result"].get("data") or []
            reports = data[0].get("REPORT_LIST") if data and isinstance(data[0], dict) else []
            reports = reports if isinstance(reports, list) else []
            summaries[code] = reports
            recorder.records[-1]["analysis"] = {
                "report_count": len(reports),
                "first": reports[0] if reports else None,
                "last": reports[-1] if reports else None,
                "currencies": sorted(
                    {item.get("CURRENCY") for item in reports if isinstance(item, dict)}
                ),
                "fiscal_years": sorted(
                    {item.get("FISCAL_YEAR") for item in reports if isinstance(item, dict)}
                ),
                "report_types": sorted(
                    {item.get("REPORT_TYPE") for item in reports if isinstance(item, dict)}
                ),
            }

    for code in ("00700", "09988"):
        for kind, suffix in (("年度", "annual"), ("报告期", "period")):
            filter_text = f'(SECUCODE="{code}.HK")'
            if kind == "年度":
                filter_text += '(DATE_TYPE_CODE="001")'
            payload = recorder.request(
                key=f"hk_analysis_indicator_{code}_{suffix}",
                interface="stock_financial_hk_analysis_indicator_em",
                branch=f"{code} {kind}",
                method="GET",
                url=DATACENTER,
                params={
                    "reportName": "RPT_HKF10_FN_MAININDICATOR",
                    "columns": "HKF10_FN_MAININDICATOR",
                    "quoteColumns": "",
                    "pageNumber": "1",
                    "pageSize": "9",
                    "sortTypes": "-1",
                    "sortColumns": "STD_REPORT_DATE",
                    "source": "F10",
                    "client": "PC",
                    "v": "01975982096513973",
                    "filter": filter_text,
                },
                headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"},
                note="AKShare pageSize=9；年度用 DATE_TYPE_CODE=001",
            )
            _analyze_rows(
                recorder.records[-1],
                payload,
                keys=("REPORT_DATE", "STD_REPORT_DATE", "CURRENCY", "BASIC_EPS", "ROE_AVG"),
            )

    reports_00700 = summaries.get("00700") or []
    annual_dates = sorted(
        {
            str(item.get("REPORT_DATE", "")).split(" ")[0]
            for item in reports_00700
            if item.get("REPORT_TYPE") == "年报"
        },
        reverse=True,
    )
    period_dates = sorted(
        {str(item.get("REPORT_DATE", "")).split(" ")[0] for item in reports_00700},
        reverse=True,
    )
    table_specs = (
        (
            "balance",
            "资产负债表",
            "RPT_HKF10_FN_BALANCE_PC",
            "SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,ORG_CODE,REPORT_DATE,DATE_TYPE_CODE,"
            "FISCAL_YEAR,STD_ITEM_CODE,STD_ITEM_NAME,AMOUNT,STD_REPORT_DATE",
        ),
        (
            "income",
            "利润表",
            "RPT_HKF10_FN_INCOME_PC",
            "SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,ORG_CODE,REPORT_DATE,DATE_TYPE_CODE,"
            "FISCAL_YEAR,START_DATE,STD_ITEM_CODE,STD_ITEM_NAME,AMOUNT",
        ),
        (
            "cashflow",
            "现金流量表",
            "RPT_HKF10_FN_CASHFLOW_PC",
            "SECUCODE,SECURITY_CODE,SECURITY_NAME_ABBR,ORG_CODE,REPORT_DATE,DATE_TYPE_CODE,"
            "FISCAL_YEAR,START_DATE,STD_ITEM_CODE,STD_ITEM_NAME,AMOUNT",
        ),
    )
    for key, label, report, columns in table_specs:
        for kind, dates in (("annual", annual_dates), ("period", period_dates)):
            date_list = "','".join(dates)
            filter_text = f"""(SECUCODE="00700.HK")(REPORT_DATE in ('{date_list}'))"""
            payload = _datacenter_request(
                recorder,
                key=f"hk_report_{key}_{kind}",
                interface="stock_financial_hk_report_em",
                branch=f"00700 {label} {kind}",
                report_name=report,
                columns=columns,
                filter_text=filter_text,
                page_size="5",
                sort_types="-1,1",
                sort_columns="REPORT_DATE,STD_ITEM_CODE",
                note=f"第一页 5 条；日期数 {len(dates)}；正式实现需按 pages 翻页",
            )
            _analyze_rows(
                recorder.records[-1],
                payload,
                keys=(
                    "REPORT_DATE",
                    "FISCAL_YEAR",
                    "DATE_TYPE_CODE",
                    "STD_ITEM_CODE",
                    "STD_ITEM_NAME",
                    "AMOUNT",
                ),
            )


def _collect_hk_quotes(recorder: Recorder, proxy: ProxyRecorder) -> None:
    url = "https://33.push2.eastmoney.com/api/qt/clist/get"
    base = {
        "pn": "1",
        "pz": "100",
        "po": "1",
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "fid": "f12",
        "fields": (
            "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f19,f20,f21,f23,f24,"
            "f25,f26,f22,f33,f11,f62,f128,f136,f115,f152"
        ),
    }
    first = proxy.get(
        key="hk_ggt_components_p1",
        interface="stock_hk_ggt_components_em",
        branch="港股通成分第1页",
        url=url,
        params={**base, "fs": "b:DLMK0146,b:DLMK0144"},
        note="AKShare fs=b:DLMK0146,b:DLMK0144；pz=100",
    )
    first_record = proxy.records[-1]
    all_rows: list[dict[str, Any]] = []
    if first and isinstance(first.get("data"), dict):
        data = first["data"]
        total = int(data.get("total") or 0)
        all_rows.extend(_diff_rows(data))
        pages = math.ceil(total / 100) if total else 1
        first_record["analysis"] = {
            "total": total,
            "pages": pages,
            "row_count": len(_diff_rows(data)),
        }
        for page in range(2, pages + 1):
            payload = proxy.get(
                key=f"hk_ggt_components_p{page}",
                interface="stock_hk_ggt_components_em",
                branch=f"港股通成分第{page}页",
                url=url,
                params={**base, "pn": str(page), "fs": "b:DLMK0146,b:DLMK0144"},
                note="AKShare 自动翻页范围",
            )
            if payload and isinstance(payload.get("data"), dict):
                rows = _diff_rows(payload["data"])
                all_rows.extend(rows)
                proxy.records[-1]["analysis"] = {
                    "total": payload["data"].get("total"),
                    "row_count": len(rows),
                }
        codes = [str(row.get("f12")) for row in all_rows if isinstance(row, dict)]
        p2_path = ROOT / "tests/fixtures/eastmoney/stock_hsgt_hk_spot.json"
        p2_codes: set[str] = set()
        if p2_path.exists():
            p2 = json.loads(p2_path.read_text(encoding="utf-8")).get("hsgt_hk_spot", {})
            for page in p2.get("pages") or []:
                for row in _diff_rows(page.get("response", {}).get("data", {})):
                    if isinstance(row, dict):
                        p2_codes.add(str(row.get("f12")))
        first_record["analysis"].update(
            {
                "all_pages": pages,
                "all_rows": len(all_rows),
                "unique_codes": len(set(codes)),
                "p2_spot_count": len(p2_codes),
                "p2_only": sorted(p2_codes - set(codes))[:20],
                "p2_only_count": len(p2_codes - set(codes)),
                "ggt_only": sorted(set(codes) - p2_codes)[:20],
                "ggt_only_count": len(set(codes) - p2_codes),
                "same_code_set": p2_codes == set(codes),
            }
        )
        first_record["analysis"]["first"] = all_rows[0] if all_rows else None
        first_record["analysis"]["last"] = all_rows[-1] if all_rows else None

    for board in ("b:DLMK0146", "b:DLMK0144"):
        payload = proxy.get(
            key=f"hk_ggt_board_{board.split(':')[1]}",
            interface="stock_hk_ggt_components_em",
            branch=f"板块 {board} 范围探测",
            url=url,
            params={**base, "pz": "3", "fs": board},
            note="单独核对沪/深板块总数与前 3 个代码",
        )
        if payload and isinstance(payload.get("data"), dict):
            data = payload["data"]
            proxy.records[-1]["analysis"] = {
                "total": data.get("total"),
                "first_codes": [row.get("f12") for row in _diff_rows(data)[:3]],
            }

    famous_params = {
        "pn": "1",
        "pz": "500",
        "po": "1",
        "np": "2",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "dect": "1",
        "wbp2u": "|0|0|0|web",
        "fid": "f3",
        "fs": "b:DLMK0106",
        "fields": (
            "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,"
            "f25,f26,f22,f33,f11,f62,f128,f136,f115,f152"
        ),
    }
    famous = proxy.get(
        key="hk_famous_spot",
        interface="stock_hk_famous_spot_em",
        branch="知名港股行情",
        url="https://69.push2.eastmoney.com/api/qt/clist/get",
        params=famous_params,
        note="AKShare pz=50000；上游单页上限 100，需要翻页取全",
    )
    if famous and isinstance(famous.get("data"), dict):
        data = famous["data"]
        rows = _diff_rows(data)
        total = int(data.get("total") or 0)
        pages = math.ceil(total / 100) if total else 1
        all_rows = list(rows)
        first_record = proxy.records[-1]
        for page in range(2, pages + 1):
            payload = proxy.get(
                key=f"hk_famous_spot_p{page}",
                interface="stock_hk_famous_spot_em",
                branch=f"知名港股第{page}页",
                url="https://69.push2.eastmoney.com/api/qt/clist/get",
                params={**famous_params, "pn": str(page)},
                note="补取第一页之外的剩余记录",
            )
            if payload and isinstance(payload.get("data"), dict):
                page_rows = _diff_rows(payload["data"])
                all_rows.extend(page_rows)
                proxy.records[-1]["analysis"] = {
                    "total": payload["data"].get("total"),
                    "row_count": len(page_rows),
                }
        first_record["analysis"] = {
            "total": total,
            "row_count": len(all_rows),
            "pages": pages,
            "unique_codes": len({str(item.get("f12")) for item in all_rows}),
            "first": all_rows[0] if all_rows else None,
            "last": all_rows[-1] if all_rows else None,
        }


def collect() -> list[dict[str, Any]]:
    recorder = Recorder()
    proxy = ProxyRecorder()
    try:
        _collect_hk_hot(recorder, proxy)
        _collect_hk_profiles(recorder)
        _collect_comparisons(recorder)
        _collect_hk_financial(recorder)
        _collect_hk_quotes(recorder, proxy)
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
        record["package"] = "B"
    output = {
        "_provenance": {
            "purpose": "P3 第四批工作包 B 上游可用性预检",
            "captured_date": "2026-12-13",
            "transport": "datacenter/emappdata 用 ExplicitProxySession 直连；push2 行情用项目 HttpClient 代理路由",
            "sample_rule": (
                "资料/指标/比较接口按 AKShare 固定提交 0aa4d480 的请求参数采集；"
                "三表第一页 5 条并登记 pages；行情列表自动翻页取全；响应原样保留"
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
