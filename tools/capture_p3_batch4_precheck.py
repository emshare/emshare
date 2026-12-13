"""P3 第四批工作包 A（A 股情绪、千股千评、新闻与分析师）上游可用性预检采集。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from em.core.session import ExplicitProxySession

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "tests/fixtures/eastmoney/p3_batch4_precheck.json"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
)
DEFAULT_HEADERS = {"User-Agent": UA, "Accept": "*/*", "Accept-Language": "zh-CN,zh;q=0.9"}
JSON_HEADERS = {**DEFAULT_HEADERS, "Referer": "https://data.eastmoney.com/"}
SEARCH_HEADERS = {
    **DEFAULT_HEADERS,
    "Referer": "https://so.eastmoney.com/news/s?keyword=603777",
    "Accept": "*/*",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256_json(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _parse_jsonp(text: str) -> tuple[Any, str | None]:
    match = re.fullmatch(r"[^(]*\((.*)\)\s*;?\s*", text.strip(), re.DOTALL)
    if match is None:
        return None, None
    return json.loads(match.group(1)), match.group(0)


class Recorder:
    """直连会话 + 逐请求证据记录（预检工具，不进入业务渠道）。"""

    def __init__(self) -> None:
        self.session = ExplicitProxySession()
        self.records: list[dict[str, Any]] = []

    def close(self) -> None:
        self.session.close()

    def _parse(self, text: str) -> tuple[Any, str | None]:
        try:
            return json.loads(text), None
        except json.JSONDecodeError:
            return _parse_jsonp(text)

    def request(
        self,
        *,
        key: str,
        interface: str,
        branch: str,
        method: str,
        url: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        note: str = "",
    ) -> Any | None:
        started = time.monotonic()
        last_error: str | None = None
        response = None
        attempts = 0
        for attempt in range(3):
            attempts = attempt + 1
            try:
                if method == "POST":
                    response = self.session.post(
                        url,
                        json=json_body,
                        headers=headers or JSON_HEADERS,
                        timeout=(5, 30),
                    )
                else:
                    response = self.session.get(
                        url,
                        params=params,
                        headers=headers or DEFAULT_HEADERS,
                        timeout=(5, 30),
                    )
                if response.status_code != 200:
                    raise RuntimeError(f"HTTP {response.status_code}")
                break
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                response = None
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
        elapsed = round(time.monotonic() - started, 3)
        record: dict[str, Any] = {
            "key": key,
            "package": "A",
            "interface": interface,
            "branch": branch,
            "method": method,
            "captured_at": _now(),
            "transport": f"ExplicitProxySession direct ({method})",
            "url": url,
            "note": note,
            "attempts": attempts,
            "elapsed_sec": elapsed,
        }
        if params is not None:
            record["params"] = params
        if json_body is not None:
            record["json"] = json_body
        if response is None:
            record["error"] = last_error
            record["response"] = None
            record["response_sha256"] = None
            self.records.append(record)
            return None
        text = response.text
        record["status_code"] = response.status_code
        record["content_type"] = response.headers.get("content-type", "")
        parsed, raw_jsonp = self._parse(text)
        if parsed is None:
            record["error"] = "响应不是可解析的 JSON/JSONP"
            record["raw_text"] = text
            record["raw_text_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
            record["response"] = None
            record["response_sha256"] = None
        else:
            record["response"] = parsed
            record["response_sha256"] = _sha256_json(parsed)
            if raw_jsonp is not None:
                record["raw_text"] = raw_jsonp
                record["raw_text_sha256"] = hashlib.sha256(raw_jsonp.encode("utf-8")).hexdigest()
        self.records.append(record)
        return parsed


def _expect_data(payload: Any, key: str) -> list[dict[str, Any]]:
    """从常见响应结构中取记录列表；结构不符时抛错让调用方记录异常。"""
    if not isinstance(payload, dict):
        raise TypeError(f"{key}: 响应不是对象")
    result = payload.get("result") or payload.get("data") or {}
    if isinstance(result, dict):
        for field in ("data", "diff", "list", "fastNewsList", "cmsArticleWebOld"):
            rows = result.get(field)
            if isinstance(rows, list):
                return rows
    raise ValueError(f"{key}: 未找到记录列表")


def collect() -> list[dict[str, Any]]:
    recorder = Recorder()
    try:
        _collect_hot_rank(recorder)
        _collect_hot_up(recorder)
        _collect_hot_detail(recorder)
        _collect_comment(recorder)
        _collect_news(recorder)
        _collect_analyst(recorder)
    finally:
        recorder.close()
    return recorder.records


def _collect_hot_rank(recorder: Recorder) -> None:
    url = "https://emappdata.eastmoney.com/stockrank/getAllCurrentList"
    payload = {
        "appId": "appId01",
        "globalId": "786e4c21-70dc-435a-93bb-38",
        "marketType": "",
        "pageNo": 1,
        "pageSize": 100,
    }
    rank = recorder.request(
        key="hot_rank_list",
        interface="stock_hot_rank_em",
        branch="人气榜当前列表",
        method="POST",
        url=url,
        json_body=payload,
        note="AKShare 正式参数；返回 rk 排名与 sc 市场代码",
    )
    if not rank:
        return
    rows = rank.get("data") or []
    _annotate_rank_list(recorder, rows, "hot_rank_list")
    secids = [
        ("1." if "SH" in item.get("sc", "") else "0.") + item["sc"][2:]
        for item in rows
        if isinstance(item.get("sc"), str) and len(item["sc"]) > 2
    ]
    quote = recorder.request(
        key="hot_rank_quotes",
        interface="stock_hot_rank_em",
        branch="人气榜行情补充",
        method="GET",
        url="https://push2.eastmoney.com/api/qt/ulist.np/get",
        params={
            "ut": "f057cbcbce2a86e2866ab8877db1d059",
            "fltt": "2",
            "invt": "2",
            "fields": "f14,f3,f12,f2",
            "secids": ",".join(secids),
        },
        note="第二次行情请求；按代码与原始排名关联",
    )
    if quote:
        diff = (quote.get("data") or {}).get("diff") or []
        quote_codes = [item.get("f12") for item in diff if isinstance(item, dict)]
        rank_codes = [item["sc"][2:] for item in rows if isinstance(item.get("sc"), str)]
        recorder.records[-1]["analysis"] = {
            "rank_count": len(rows),
            "quote_count": len(diff),
            "same_order": quote_codes == rank_codes,
            "missing_from_quote": sorted(set(rank_codes) - set(quote_codes)),
            "extra_in_quote": sorted(set(quote_codes) - set(rank_codes)),
            "top_quote_sample": diff[:3],
        }


def _collect_hot_up(recorder: Recorder) -> None:
    url = "https://emappdata.eastmoney.com/stockrank/getAllHisRcList"
    payload = {
        "appId": "appId01",
        "globalId": "786e4c21-70dc-435a-93bb-38",
        "marketType": "",
        "pageNo": 1,
        "pageSize": 100,
    }
    rank = recorder.request(
        key="hot_up_list",
        interface="stock_hot_up_em",
        branch="飙升榜当前列表",
        method="POST",
        url=url,
        json_body=payload,
        note="AKShare 正式参数；返回 rk 排名与 hrc 排名较昨日变动",
    )
    if not rank:
        return
    rows = rank.get("data") or []
    _annotate_rank_list(recorder, rows, "hot_up_list")
    secids = [
        ("1." if "SH" in item.get("sc", "") else "0.") + item["sc"][2:]
        for item in rows
        if isinstance(item.get("sc"), str) and len(item["sc"]) > 2
    ]
    quote = recorder.request(
        key="hot_up_quotes",
        interface="stock_hot_up_em",
        branch="飙升榜行情补充",
        method="GET",
        url="https://push2.eastmoney.com/api/qt/ulist.np/get",
        params={
            "ut": "f057cbcbce2a86e2866ab8877db1d059",
            "fltt": "2",
            "invt": "2",
            "fields": "f14,f3,f12,f2",
            "secids": ",".join(secids),
        },
        note="第二次行情请求；按代码与原始排名关联",
    )
    if quote:
        diff = (quote.get("data") or {}).get("diff") or []
        quote_codes = [item.get("f12") for item in diff if isinstance(item, dict)]
        rank_codes = [item["sc"][2:] for item in rows if isinstance(item.get("sc"), str)]
        recorder.records[-1]["analysis"] = {
            "rank_count": len(rows),
            "quote_count": len(diff),
            "same_order": quote_codes == rank_codes,
            "missing_from_quote": sorted(set(rank_codes) - set(quote_codes)),
            "extra_in_quote": sorted(set(quote_codes) - set(rank_codes)),
            "hrc_samples": [item.get("hrc") for item in rows[:5]],
        }


def _annotate_rank_list(recorder: Recorder, rows: list[dict[str, Any]], key: str) -> None:
    record = next(item for item in reversed(recorder.records) if item["key"] == key)
    ranks = [item.get("rk") for item in rows if isinstance(item, dict)]
    prefixes = [item.get("sc", "")[:2] for item in rows if isinstance(item, dict)]
    record["analysis"] = {
        "count": len(rows),
        "rank_min": min(ranks) if ranks else None,
        "rank_max": max(ranks) if ranks else None,
        "ranks_continuous": ranks == list(range(1, len(ranks) + 1)),
        "market_prefixes": {prefix: prefixes.count(prefix) for prefix in sorted(set(prefixes))},
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
    }


def _collect_hot_detail(recorder: Recorder) -> None:
    payload = {
        "appId": "appId01",
        "globalId": "786e4c21-70dc-435a-93bb-38",
        "marketType": "",
        "srcSecurityCode": "SZ000665",
        "yearType": "5",
    }
    rank = recorder.request(
        key="hot_rank_history",
        interface="stock_hot_rank_detail_em",
        branch="历史趋势",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getHisList",
        json_body=payload,
        note="yearType=5；时间段待核对",
    )
    profile = recorder.request(
        key="hot_rank_history_profile",
        interface="stock_hot_rank_detail_em",
        branch="粉丝特征",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getHisProfileList",
        json_body=payload,
        note="newUidRate/oldUidRate 为带百分号字符串",
    )
    for record in (recorder.records[-2], recorder.records[-1]):
        data = record.get("response")
        if isinstance(data, dict) and isinstance(data.get("data"), list):
            rows = data["data"]
            times = [item.get("calcTime") for item in rows if isinstance(item, dict)]
            record["analysis"] = {
                "count": len(rows),
                "first": rows[0] if rows else None,
                "last": rows[-1] if rows else None,
                "first_time": times[0] if times else None,
                "last_time": times[-1] if times else None,
            }
    _ = rank, profile

    realtime = recorder.request(
        key="hot_rank_realtime",
        interface="stock_hot_rank_detail_realtime_em",
        branch="实时变动",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getCurrentList",
        json_body={
            "appId": "appId01",
            "globalId": "786e4c21-70dc-435a-93bb-38",
            "marketType": "",
            "srcSecurityCode": "SZ000665",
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
        key="hot_rank_latest",
        interface="stock_hot_rank_latest_em",
        branch="最新排名",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getCurrentLatest",
        json_body={
            "appId": "appId01",
            "globalId": "786e4c21-70dc-435a-93bb-38",
            "marketType": "",
            "srcSecurityCode": "SZ000665",
        },
        note="item/value 表形；核对全部键、类型与顺序",
    )
    if latest and isinstance(latest.get("data"), dict):
        data = latest["data"]
        recorder.records[-1]["analysis"] = {
            "keys": list(data.keys()),
            "value_types": {key: type(value).__name__ for key, value in data.items()},
            "values": data,
        }

    relate = recorder.request(
        key="hot_rank_relate",
        interface="stock_hot_rank_relate_em",
        branch="相关股票",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getFollowStockRankList",
        json_body={
            "appId": "appId01",
            "globalId": "786e4c21-70dc-435a-93bb-38",
            "marketType": "",
            "srcSecurityCode": "SZ000665",
        },
        note="AKShare 按 7 个原始列裁剪为 4 列，预检核对原始列含义",
    )
    if relate and isinstance(relate.get("data"), list):
        rows = relate["data"]
        recorder.records[-1]["analysis"] = {
            "count": len(rows),
            "row_lengths": sorted({len(row) for row in rows}),
            "first": rows[0] if rows else None,
        }

    keyword = recorder.request(
        key="hot_keyword",
        interface="stock_hot_keyword_em",
        branch="热门关键词",
        method="POST",
        url="https://emappdata.eastmoney.com/stockrank/getHotStockRankList",
        json_body={
            "appId": "appId01",
            "globalId": "786e4c21-70dc-435a-93bb-38",
            "marketType": "",
            "srcSecurityCode": "SZ000665",
        },
        note="AKShare 删除 flag 列后重命名",
    )
    if keyword and isinstance(keyword.get("data"), list):
        rows = keyword["data"]
        recorder.records[-1]["analysis"] = {
            "count": len(rows),
            "first": rows[0] if rows else None,
            "keys": list(rows[0].keys()) if rows and isinstance(rows[0], dict) else None,
        }


def _collect_comment(recorder: Recorder) -> None:
    recorder.request(
        key="comment_market",
        interface="stock_comment_em",
        branch="市场横截面",
        method="GET",
        url="https://datacenter-web.eastmoney.com/api/data/v1/get",
        params={
            "sortColumns": "SECURITY_CODE",
            "sortTypes": "1",
            "pageSize": "5",
            "pageNumber": "1",
            "reportName": "RPT_DMSK_TS_STOCKNEW",
            "quoteColumns": (
                "f2~01~SECURITY_CODE~CLOSE_PRICE,f8~01~SECURITY_CODE~TURNOVERRATE,"
                "f3~01~SECURITY_CODE~CHANGE_RATE,f9~01~SECURITY_CODE~PE_DYNAMIC"
            ),
            "columns": "ALL",
            "filter": "",
            "token": "894050c76af8597a853f5b408b759f5d",
        },
        headers=JSON_HEADERS,
        note="AKShare 正式参数 pageSize=500；预检用小样本核对 pages 与字段",
    )
    payload = recorder.records[-1].get("response")
    if isinstance(payload, dict) and isinstance(payload.get("result"), dict):
        result = payload["result"]
        rows = result.get("data") or []
        recorder.records[-1]["analysis"] = {
            "pages": result.get("pages"),
            "count": result.get("count"),
            "first": rows[0] if rows else None,
            "trade_date_type": type(rows[0].get("TRADE_DATE")).__name__
            if rows and isinstance(rows[0], dict)
            else None,
        }

    now_ms = int(time.time() * 1000)
    recorder.request(
        key="comment_desire",
        interface="stock_comment_detail_scrd_desire_em",
        branch="市场参与意愿",
        method="GET",
        url="https://datacenter-web.eastmoney.com/api/data/v1/get",
        params={
            "callback": f"jQuery11230899775623921407_{now_ms}",
            "filter": '(SECURITY_CODE="600000")',
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "reportName": "RPT_STOCK_PARTICIPATION",
            "sortColumns": "TRADE_DATE",
            "sortTypes": "-1",
            "pageSize": "30",
            "_": now_ms,
        },
        headers=JSON_HEADERS,
        note="JSONP 响应；参与意愿量纲待核对",
    )
    _comment_analysis(recorder, "comment_desire", "TRADE_DATE")

    recorder.request(
        key="comment_focus",
        interface="stock_comment_detail_scrd_focus_em",
        branch="用户关注指数",
        method="GET",
        url="https://datacenter-web.eastmoney.com/api/data/v1/get",
        params={
            "filter": '(SECURITY_CODE="600000")',
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "reportName": "RPT_STOCK_MARKETFOCUS",
            "sortColumns": "TRADE_DATE",
            "sortTypes": "-1",
            "pageSize": "30",
        },
        headers=JSON_HEADERS,
        note="用户关注指数；核对量纲与排名",
    )
    _comment_analysis(recorder, "comment_focus", "TRADE_DATE")

    recorder.request(
        key="comment_score_history",
        interface="stock_comment_detail_zhpj_lspf_em",
        branch="历史评分",
        method="GET",
        url="https://datacenter-web.eastmoney.com/api/data/v1/get",
        params={
            "filter": '(SECURITY_CODE="600000")',
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "reportName": "RPT_STOCK_HISTORYMARK",
            "sortColumns": "DIAGNOSE_DATE",
            "sortTypes": "1",
        },
        headers=JSON_HEADERS,
        note="历史评分序列",
    )
    _comment_analysis(recorder, "comment_score_history", "DIAGNOSE_DATE")

    recorder.request(
        key="comment_institution",
        interface="stock_comment_detail_zlkp_jgcyd_em",
        branch="机构参与度",
        method="GET",
        url="https://datacenter-web.eastmoney.com/api/data/v1/get",
        params={
            "reportName": "RPT_DMSK_TS_STOCKEVALUATE",
            "filter": '(SECURITY_CODE="600000")',
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "sortColumns": "TRADE_DATE",
            "sortTypes": "-1",
        },
        headers=JSON_HEADERS,
        note="ORG_PARTICIPATE 原始值量纲待核对",
    )
    payload = recorder.records[-1].get("response")
    if isinstance(payload, dict) and isinstance(payload.get("result"), dict):
        rows = payload["result"].get("data") or []
        recorder.records[-1]["analysis"] = {
            "count": len(rows),
            "pages": payload["result"].get("pages"),
            "first": rows[0] if rows else None,
            "org_participate_values": [
                item.get("ORG_PARTICIPATE") for item in rows[:5] if isinstance(item, dict)
            ],
        }


def _comment_analysis(recorder: Recorder, key: str, time_field: str) -> None:
    record = recorder.records[-1]
    payload = record.get("response")
    if not isinstance(payload, dict) or not isinstance(payload.get("result"), dict):
        return
    result = payload["result"]
    rows = result.get("data") or []
    record["analysis"] = {
        "pages": result.get("pages"),
        "count": result.get("count"),
        "row_count": len(rows),
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
        "time_field": time_field,
        "time_type": type(rows[0].get(time_field)).__name__
        if rows and isinstance(rows[0], dict) and time_field in rows[0]
        else None,
    }


def _collect_news(recorder: Recorder) -> None:
    for page in ("1", "2"):
        recorder.request(
            key=f"news_breakfast_p{page}",
            interface="stock_news_cjzc_em",
            branch=f"财经早餐第{page}页",
            method="GET",
            url="https://np-listapi.eastmoney.com/comm/web/getNewsByColumns",
            params={
                "client": "web",
                "biz": "web_news_col",
                "column": "1207",
                "order": "1",
                "needInteractData": "0",
                "page_index": page,
                "page_size": "200",
                "req_trace": "1710314682980",
                "fields": "code,showTime,title,mediaName,summary,image,url,uniqueUrl,Np_dst",
            },
            note="AKShare 正式参数：page_size=200，固定取第 1、2 页",
        )
        payload = recorder.records[-1].get("response")
        if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            data = payload["data"]
            rows = data.get("list") or []
            times = [item.get("showTime") for item in rows if isinstance(item, dict)]
            recorder.records[-1]["analysis"] = {
                "page_index": data.get("page_index"),
                "total": data.get("total"),
                "pages": data.get("pages"),
                "row_count": len(rows),
                "first": rows[0] if rows else None,
                "last": rows[-1] if rows else None,
                "oldest_time": times[-1] if times else None,
                "newest_time": times[0] if times else None,
            }

    recorder.request(
        key="news_global",
        interface="stock_news_global_em",
        branch="全球财经快讯",
        method="GET",
        url="https://np-weblist.eastmoney.com/comm/web/getFastNewsList",
        params={
            "client": "web",
            "biz": "web_724",
            "fastColumn": "102",
            "sortEnd": "",
            "pageSize": "200",
            "req_trace": "1710315450384",
        },
        note="AKShare 正式参数 pageSize=200；核对返回条数与 total",
    )
    payload = recorder.records[-1].get("response")
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        data = payload["data"]
        rows = data.get("fastNewsList") or []
        recorder.records[-1]["analysis"] = {
            "total": data.get("total"),
            "size": data.get("size"),
            "row_count": len(rows),
            "first": rows[0] if rows else None,
            "last": rows[-1] if rows else None,
        }

    inner = {
        "uid": "",
        "keyword": "603777",
        "type": ["cmsArticleWebOld"],
        "client": "web",
        "clientType": "web",
        "clientVersion": "curr",
        "param": {
            "cmsArticleWebOld": {
                "searchScope": "default",
                "sort": "default",
                "pageIndex": 1,
                "pageSize": 100,
                "preTag": "<em>",
                "postTag": "</em>",
            }
        },
    }
    recorder.request(
        key="news_stock",
        interface="stock_news_em",
        branch="个股新闻",
        method="GET",
        url="https://search-api-web.eastmoney.com/search/jsonp",
        params={
            "cb": "jQuery35101792940631092459_1764599530165",
            "param": json.dumps(inner, ensure_ascii=False),
            "_": "1764599530176",
        },
        headers=SEARCH_HEADERS,
        note="JSONP 响应；核对 hitsTotal 与返回条数",
    )
    payload = recorder.records[-1].get("response")
    if isinstance(payload, dict):
        rows = (payload.get("result") or {}).get("cmsArticleWebOld") or []
        recorder.records[-1]["analysis"] = {
            "hits_total": payload.get("hitsTotal"),
            "row_count": len(rows),
            "first": rows[0] if rows else None,
            "last": rows[-1] if rows else None,
        }


def _collect_analyst(recorder: Recorder) -> None:
    analyst_id = "11000200926"
    for year in ("2015", "2024", "2025"):
        recorder.request(
            key=f"analyst_rank_{year}",
            interface="stock_analyst_rank_em",
            branch=f"{year} 年度排行",
            method="GET",
            url="https://data.eastmoney.com/dataapi/invest/list",
            params={
                "sortColumns": "YEAR_YIELD",
                "sortTypes": "-1",
                "pageSize": "5",
                "pageNumber": "1",
                "reportName": "RPT_ANALYST_INDEX_RANK",
                "columns": "ALL",
                "source": "WEB",
                "client": "WEB",
                "filter": f'(YEAR="{year}")',
                "distinct": "ANALYST_CODE",
                "limit": "top100",
            },
            headers=JSON_HEADERS,
            note="预检用小样本；正式 pageSize=500",
        )
        payload = recorder.records[-1].get("response")
        if isinstance(payload, dict) and isinstance(payload.get("result"), dict):
            result = payload["result"]
            rows = result.get("data") or []
            recorder.records[-1]["analysis"] = {
                "pages": result.get("pages"),
                "row_count": len(rows),
                "first": rows[0] if rows else None,
                "last": rows[-1] if rows else None,
                "update_dates": sorted(
                    {item.get("TRADE_DATE") for item in rows if isinstance(item, dict)}
                ),
            }

    branches = (
        ("最新跟踪成分股", "RPT_RESEARCHER_NTCSTOCK", "CHANGE_DATE"),
        ("历史跟踪成分股", "RPT_RESEARCHER_HISTORYSTOCK", "CHANGE_DATE"),
        ("历史指数", "RPT_RESEARCHER_DETAILS", "TRADE_DATE"),
    )
    for branch, report, sort_column in branches:
        recorder.request(
            key=f"analyst_detail_{branch}",
            interface="stock_analyst_detail_em",
            branch=branch,
            method="GET",
            url="https://datacenter.eastmoney.com/special/api/data/v1/get",
            params={
                "reportName": report,
                "columns": "ALL",
                "source": "WEB",
                "client": "WEB",
                "sortColumns": sort_column,
                "sortTypes": "-1",
                "pageNumber": "1",
                "pageSize": "20",
                "filter": f'(ANALYST_CODE="{analyst_id}")',
            },
            headers=JSON_HEADERS,
            note=f"analyst_id={analyst_id}；正式参数 pageSize=1000（历史指数分支未传）",
        )
        payload = recorder.records[-1].get("response")
        if isinstance(payload, dict) and isinstance(payload.get("result"), dict):
            result = payload["result"]
            rows = result.get("data") or []
            recorder.records[-1]["analysis"] = {
                "pages": result.get("pages"),
                "row_count": len(rows),
                "first": rows[0] if rows else None,
                "last": rows[-1] if rows else None,
            }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="确认联网采集并写入证据文件")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if not args.write:
        parser.error("在线抓取会访问东财；确认后请显式传入 --write")

    records = collect()
    output = {
        "_provenance": {
            "purpose": "P3 第四批工作包 A 上游可用性预检",
            "captured_date": "2026-12-13",
            "transport": "ExplicitProxySession 直连，无代理",
            "sample_rule": (
                "榜单/详情/新闻/分析师按 AKShare 固定提交 0aa4d480 的请求结构与参数采集；"
                "超大列表改用小 pageSize 探测并在 note 注明；响应原样保留"
            ),
            "sha256_rule": "对解析后的 JSON 按 UTF-8 无空白序列化计算 SHA-256；JSONP 另存原文哈希",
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
