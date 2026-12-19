"""美股行情列表：全市场/知名六类/粉单的请求契约、真实样例、翻页与 DataFrame。"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

import em
from em.application import dataframe, market_data, registry
from em.channels.eastmoney.us_market.us_famous_spot.us_famous_spot_em import (
    US_FAMOUS_SPOT_FIELDS,
    fetch_us_famous_spot,
    normalize_famous_category,
    us_famous_spot_request,
)
from em.channels.eastmoney.us_market.us_pink_spot.us_pink_spot_em import (
    US_PINK_SPOT_FIELDS,
    fetch_us_pink_spot,
    to_us_pink_page,
    us_pink_spot_request,
)
from em.channels.eastmoney.us_market.us_stock_spot.us_stock_spot_em import (
    US_STOCK_SPOT_FIELDS,
    fetch_us_stock_spot,
    to_us_spot_page,
    us_stock_spot_request,
)
from em.core.errors import IncompleteSnapshotError
from em.core.settings import Settings
from em.domain.models import DataRecordPage
from em.domain.queries import UsFamousSpotQuery, UsPinkSpotQuery, UsStockSpotQuery

_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "eastmoney"


class _ReplayClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == dict(params)
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text

    @property
    def pending(self) -> list[dict]:
        return self._pending


class _PagedClient:
    """返回按请求页码生成的合成 clist 响应（仅用于分页与映射行为锁）。"""

    def __init__(self, rows: list[dict[str, Any]], total: int | None = None) -> None:
        self.rows = rows
        self.total = len(rows) if total is None else total
        self.pages_requested: list[str] = []

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        assert url.endswith("/api/qt/clist/get")
        page = int(params["pn"])
        size = int(params["pz"])
        if page == 3:
            raise ValueError("第二页后不应继续请求")
        self.pages_requested.append(params["pn"])
        start = (page - 1) * size
        block = {
            "total": self.total,
            "diff": self.rows[start : start + size],
        }
        response = {"rc": 0, "data": block}
        text = json.dumps(response, ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _load(filename: str) -> dict:
    return json.loads((_FIXTURE_DIR / filename).read_text(encoding="utf-8"))


def _row(ticker: str, f13: int, f2: float, f20: float) -> dict[str, Any]:
    return {
        "f1": 3,
        "f2": f2,
        "f3": -7.89,
        "f4": -0.024,
        "f5": 640942,
        "f6": 179828.0,
        "f7": 10.36,
        "f8": 10.44,
        "f9": -0.55,
        "f10": 0.02,
        "f12": ticker,
        "f13": f13,
        "f14": f"名称{ticker}",
        "f15": 0.3,
        "f16": 0.269,
        "f17": 0.3,
        "f18": 0.304,
        "f20": f20,
        "f21": f20,
    }


def _row_pink(ticker: str, f2: int) -> dict[str, Any]:
    return {
        "f1": 4,
        "f2": f2,
        "f3": 990000,
        "f4": 99,
        "f5": 750,
        "f6": 7.0,
        "f7": 0,
        "f8": 0,
        "f9": 0,
        "f10": 2,
        "f12": ticker,
        "f13": 153,
        "f14": f"粉单{ticker}",
        "f15": 100,
        "f16": 100,
        "f17": 100,
        "f18": 1,
        "f20": 0,
        "f21": 0,
    }


def test_quote_requests_match_live_fixture_params_and_urls() -> None:
    spot = _load("us_stock_spot_live.json")["all"]["requests"][0]
    spot_request = us_stock_spot_request(UsStockSpotQuery())
    assert spot_request.url() == spot["url"]
    assert spot_request.params() == spot["params"]

    pink = _load("us_pink_spot_live.json")["all"]["requests"][0]
    pink_request = us_pink_spot_request(UsPinkSpotQuery())
    assert pink_request.url() == pink["url"]
    assert pink_request.params() == pink["params"]

    famous_data = _load("us_famous_spot_live.json")
    catmap = {
        "tech": "科技类",
        "finance": "金融类",
        "medical_food": "医药食品类",
        "media": "媒体类",
        "auto_energy": "汽车能源类",
        "manufacturing_retail": "制造零售类",
    }
    for category, chinese in catmap.items():
        sample = famous_data[category]["requests"][0]
        request = us_famous_spot_request(UsFamousSpotQuery(chinese))
        assert request.url() == sample["url"]
        assert request.params() == sample["params"]


def test_quote_request_options_match_exact_precheck_styles() -> None:
    spot = us_stock_spot_request().params()
    assert spot["fltt"] == "2" and spot["invt"] == "2" and spot["np"] == "1"
    assert spot["pz"] == "100" and spot["fid"] == "f12" and spot["fs"] == "m:105,m:106,m:107"
    assert "dect" not in spot and "wbp2u" not in spot
    pink = us_pink_spot_request().params()
    assert pink["fltt"] == "1" and pink["invt"] == "1" and pink["fid"] == "f3"
    assert pink["fs"] == "m:153" and "dect" in pink and "wbp2u" not in pink
    famous = us_famous_spot_request(UsFamousSpotQuery("科技类")).params()
    assert famous["fs"] == "b:MK0216" and famous["pz"] == "500" and famous["np"] == "2"
    assert famous["fltt"] == "2" and famous["invt"] == "2" and famous["fid"] == "f3"


def test_quote_request_validation() -> None:
    for bad in ("bad", "", None):
        with pytest.raises(ValueError, match="未知美股全市场数据集"):
            us_stock_spot_request(UsStockSpotQuery(dataset=bad))  # type: ignore[arg-type]
        with pytest.raises(ValueError, match="未知美股粉单数据集"):
            us_pink_spot_request(UsPinkSpotQuery(dataset=bad))  # type: ignore[arg-type]
        with pytest.raises(ValueError, match="未知知名美股类别"):
            us_famous_spot_request(UsFamousSpotQuery(category=bad))  # type: ignore[arg-type]
    for alias, normalized in (
        ("科技类", "tech"),
        ("金融类", "finance"),
        ("医药食品类", "medical_food"),
        ("媒体类", "media"),
        ("汽车能源类", "auto_energy"),
        ("制造零售类", "manufacturing_retail"),
        ("  TECH ", "tech"),
    ):
        assert normalize_famous_category(alias) == normalized


def test_famous_six_categories_full_replay_and_values() -> None:
    data = _load("us_famous_spot_live.json")
    expected = {
        "tech": (
            29,
            "105.GRPN",
            "Groupon Inc-A",
            11.85,
            12.43,
            1.31,
            10.7,
            11.93,
            10.41,
            10.54,
            474_073_565.0,
            -56.73,
        ),
        "finance": (
            20,
            "106.GS",
            "高盛",
            792.53,
            0.24,
            1.89,
            788.0,
            804.87,
            785.79,
            790.64,
            228_593_060_065.0,
            10.31,
        ),
        "medical_food": (
            15,
            "106.BAX",
            "百特国际",
            25.59,
            1.91,
            0.48,
            25.2,
            26.08,
            25.2,
            25.11,
            13_238_940_131.0,
            -18.31,
        ),
        "media": (
            4,
            "106.CCU",
            "智利CCU",
            9.48,
            2.38,
            0.22,
            9.46,
            9.653,
            9.43,
            9.26,
            1_751_443_613.0,
            15.3,
        ),
        "auto_energy": (
            17,
            "106.F",
            "福特汽车",
            11.67,
            2.28,
            0.26,
            11.51,
            11.89,
            11.49,
            11.41,
            46_600_847_828.0,
            -5.98,
        ),
        "manufacturing_retail": (
            19,
            "106.GE",
            "GE航空航天",
            346.19,
            3.34,
            11.19,
            341.0,
            349.15,
            340.005,
            335.0,
            357_736_101_531.0,
            39.3,
        ),
    }
    for category, (
        total,
        code,
        name,
        price,
        pct,
        change,
        open_price,
        high,
        low,
        pre_close,
        cap,
        pe,
    ) in expected.items():
        sample = data[category]
        request = sample["requests"][0]
        digest = hashlib.sha256(
            json.dumps(request["response"], ensure_ascii=False, separators=(",", ":")).encode()
        ).hexdigest()
        assert digest == request["response_sha256"]
        client = _ReplayClient(sample["requests"])
        page = fetch_us_famous_spot(client, UsFamousSpotQuery(**sample["query"]))
        assert not client.pending
        assert page.fields == US_FAMOUS_SPOT_FIELDS
        assert page.total == total and len(page.items) == total
        first = page.items[0].as_dict()
        assert first == {
            "sequence": 1,
            "name": name,
            "price": pytest.approx(price),
            "change": pytest.approx(change),
            "change_pct": pytest.approx(pct),
            "open": pytest.approx(open_price),
            "high": pytest.approx(high),
            "low": pytest.approx(low),
            "pre_close": pytest.approx(pre_close),
            "total_market_cap": pytest.approx(cap),
            "pe": pytest.approx(pe),
            "code": code,
        }


def test_famous_rejects_total_mismatch_with_partial() -> None:
    class Client:
        def get_text(self, *args, **kwargs):
            return json.dumps(
                {
                    "rc": 0,
                    "data": {
                        "total": 3,
                        "diff": {"0": _row("AAA", 105, 1.0, 100.0)},
                    },
                },
                ensure_ascii=False,
            )

    with pytest.raises(IncompleteSnapshotError) as exc:
        fetch_us_famous_spot(Client(), UsFamousSpotQuery())  # type: ignore[arg-type]
    assert exc.value.total == 3 and len(exc.value.partial.items) == 1


def test_spot_and_pink_full_fixture_replay_and_values() -> None:
    spot_data = _load("us_stock_spot_live.json")
    assert spot_data["_provenance"]["capture_tool"] == "tools/capture_c_us_quotes.py"
    spot = spot_data["all"]
    assert spot["query"] == {"dataset": "all"}
    assert len(spot["requests"]) == 140
    spot_request = us_stock_spot_request(UsStockSpotQuery())
    assert {
        "url": spot["requests"][0]["url"],
        "params": spot["requests"][0]["params"],
    } == {"url": spot_request.url(), "params": spot_request.params()}
    spot_last_request = replace(spot_request, page=140)
    assert {
        "url": spot["requests"][-1]["url"],
        "params": spot["requests"][-1]["params"],
    } == {"url": spot_last_request.url(), "params": spot_last_request.params()}
    first_block = spot["requests"][0]["response"]["data"]
    last_block = spot["requests"][-1]["response"]["data"]
    assert first_block["total"] == 13924 and len(first_block["diff"]) == 100
    assert last_block["total"] == 13924 and len(last_block["diff"]) == 24
    assert f"{last_block['diff'][-1]['f13']}.{last_block['diff'][-1]['f12']}" == "106.A"
    page = fetch_us_stock_spot(_ReplayClient(spot["requests"]), UsStockSpotQuery(**spot["query"]))
    assert page.fields == US_STOCK_SPOT_FIELDS
    assert page.total == 13924 and len(page.items) == 13924
    assert page.items[0].as_dict() == {
        "sequence": 1,
        "name": "长安能源",
        "price": pytest.approx(2.54),
        "change": pytest.approx(-0.04),
        "change_pct": pytest.approx(-1.55),
        "open": pytest.approx(2.755),
        "high": pytest.approx(3.09),
        "low": pytest.approx(2.5),
        "pre_close": pytest.approx(2.58),
        "total_market_cap": pytest.approx(1_329_507.0),
        "pe": pytest.approx(-0.41),
        "volume": pytest.approx(81_195.0),
        "turnover": pytest.approx(224_954.0),
        "amplitude": pytest.approx(22.87),
        "turnover_rate": pytest.approx(15.87),
        "code": "105.ZYN",
    }
    last = page.items[-1].as_dict()
    assert last == {
        "sequence": 13924,
        "name": "安捷伦",
        "price": pytest.approx(184.58),
        "change": pytest.approx(-0.61),
        "change_pct": pytest.approx(-0.33),
        "open": pytest.approx(184.52),
        "high": pytest.approx(187.29),
        "low": pytest.approx(183.99),
        "pre_close": pytest.approx(185.19),
        "total_market_cap": pytest.approx(52_023_765_021.0),
        "pe": pytest.approx(35.71),
        "volume": pytest.approx(3_723_146.0),
        "turnover": pytest.approx(687_969_984.0),
        "amplitude": pytest.approx(1.78),
        "turnover_rate": pytest.approx(1.32),
        "code": "106.A",
    }

    pink_data = _load("us_pink_spot_live.json")
    assert pink_data["_provenance"]["capture_tool"] == "tools/capture_c_us_quotes.py"
    pink = pink_data["all"]
    assert pink["query"] == {"dataset": "all"} and len(pink["requests"]) == 10
    pink_request = us_pink_spot_request(UsPinkSpotQuery())
    assert {
        "url": pink["requests"][0]["url"],
        "params": pink["requests"][0]["params"],
    } == {"url": pink_request.url(), "params": pink_request.params()}
    pink_last_request = replace(pink_request, page=10)
    assert {
        "url": pink["requests"][-1]["url"],
        "params": pink["requests"][-1]["params"],
    } == {"url": pink_last_request.url(), "params": pink_last_request.params()}
    assert len(pink["requests"][0]["response"]["data"]["diff"]) == 100
    assert len(pink["requests"][-1]["response"]["data"]["diff"]) == 80
    ppage = fetch_us_pink_spot(_ReplayClient(pink["requests"]), UsPinkSpotQuery(**pink["query"]))
    assert ppage.fields == US_PINK_SPOT_FIELDS
    assert ppage.total == 980 and len(ppage.items) == 980
    assert ppage.items[0].as_dict() == {
        "sequence": 1,
        "name": "Harrison Global Holdings Inc",
        "price": pytest.approx(0.1),
        "change": pytest.approx(0.097),
        "change_pct": pytest.approx(3233.33),
        "open": pytest.approx(0.002),
        "high": pytest.approx(0.1),
        "low": pytest.approx(0.002),
        "pre_close": pytest.approx(0.003),
        "total_market_cap": pytest.approx(495_832.0),
        "pe": pytest.approx(-18.0),
        "code": "153.BLMZF",
    }
    last_row = ppage.items[-1].as_dict()
    assert last_row == {
        "sequence": 980,
        "name": "华夏博雅",
        "price": pytest.approx(0.002),
        "change": pytest.approx(-0.248),
        "change_pct": pytest.approx(-99.2),
        "open": pytest.approx(0.002),
        "high": pytest.approx(0.1),
        "low": pytest.approx(0.002),
        "pre_close": pytest.approx(0.25),
        "total_market_cap": pytest.approx(673.0),
        "pe": pytest.approx(0.0),
        "code": "153.CLEUF",
    }


def test_spot_pink_full_pagination_order_and_scale() -> None:
    rows = [_row(f"T{i:03d}", 105 if i < 60 else 106, 1.0 + i, 100.0 + i) for i in range(101)]
    client = _PagedClient(rows)
    page = fetch_us_stock_spot(client, UsStockSpotQuery())
    assert client.pages_requested == ["1", "2"]
    assert page.total == 101 and len(page.items) == 101
    assert page.items[0].as_dict()["code"] == "105.T000"
    assert page.items[99].as_dict()["code"] == "106.T099"
    assert page.items[100].as_dict()["sequence"] == 101
    assert page.items[100].as_dict()["code"] == "106.T100"
    assert page.items[100].as_dict()["price"] == pytest.approx(101.0)

    pink_rows = [_row_pink(f"P{i:03d}", 100 + i) for i in range(101)]
    pclient = _PagedClient(pink_rows)
    ppage = fetch_us_pink_spot(pclient, UsPinkSpotQuery())
    assert pclient.pages_requested == ["1", "2"]
    assert ppage.total == 101 and len(ppage.items) == 101
    assert ppage.items[0].as_dict()["code"] == "153.P000"
    assert ppage.items[0].as_dict()["price"] == pytest.approx(0.1)
    assert ppage.items[100].as_dict()["change_pct"] == pytest.approx(9900.0)
    assert ppage.items[100].as_dict()["price"] == pytest.approx(0.2)


def test_spot_allows_same_ticker_on_different_us_markets() -> None:
    client = _PagedClient([_row("DUP", 105, 1.5, 100.0), _row("DUP", 106, 2.5, 200.0)])
    page = fetch_us_stock_spot(client, UsStockSpotQuery())
    assert page.total == 2
    assert [item.as_dict()["code"] for item in page.items] == ["105.DUP", "106.DUP"]


def test_spot_pink_reject_duplicate_cross_page_and_nonpositive_total() -> None:
    rows = [_row(f"T{i:03d}", 105, 1.0, 100.0) for i in range(100)]
    rows_dup = [_row("T000", 105, 1.0, 100.0)]
    with pytest.raises(IncompleteSnapshotError) as exc:
        fetch_us_stock_spot(_PagedClient(rows + rows_dup), UsStockSpotQuery())
    assert exc.value.fetched == 100 and exc.value.total == 101
    assert len(exc.value.partial.items) == 100

    empty = fetch_us_stock_spot(_PagedClient([], total=0), UsStockSpotQuery())
    assert empty.total == 0 and empty.items == () and empty.fields == US_STOCK_SPOT_FIELDS
    pempty = fetch_us_pink_spot(_PagedClient([], total=0), UsPinkSpotQuery())
    assert pempty.total == 0 and pempty.items == () and pempty.fields == US_PINK_SPOT_FIELDS


def test_quote_dataframes_columns_custom_empty_and_public(monkeypatch) -> None:
    famous = _load("us_famous_spot_live.json")["tech"]
    fpage = fetch_us_famous_spot(
        _ReplayClient(famous["requests"]), UsFamousSpotQuery(category="tech")
    )
    famous_columns = list(dataframe.US_FAMOUS_SPOT_COLUMNS_ZH.values())
    fdf = dataframe.to_us_famous_spot_dataframe(fpage)
    assert list(fdf.columns) == famous_columns and len(fdf.columns) == 12
    assert fdf.iloc[0]["名称"] == "Groupon Inc-A"
    assert fdf.iloc[0]["最新价（美元）"] == pytest.approx(11.85)
    assert fdf.iloc[0]["代码（secid）"] == "105.GRPN"
    frem = dataframe.to_us_famous_spot_dataframe(fpage, {"code": "代码"})
    assert frem.columns[-1] == "代码"
    fempty = dataframe.to_us_famous_spot_dataframe(DataRecordPage(US_FAMOUS_SPOT_FIELDS, 0, ()))
    assert fempty.empty and list(fempty.columns) == famous_columns
    with pytest.raises(ValueError, match="列名冲突"):
        dataframe.to_us_famous_spot_dataframe(fpage, {"code": famous_columns[0]})

    spot_sample = _load("us_stock_spot_live.json")["all"]
    spage = to_us_spot_page(spot_sample["requests"][0]["response"])
    spot_columns = list(dataframe.US_STOCK_SPOT_COLUMNS_ZH.values())
    sdf = dataframe.to_us_stock_spot_dataframe(spage, "all")
    assert list(sdf.columns) == spot_columns and len(sdf.columns) == 16
    assert sdf.iloc[0]["名称"] == "长安能源"
    assert sdf.iloc[0]["成交量（股）"] == pytest.approx(81_195.0)
    assert sdf.iloc[0]["成交额（美元）"] == pytest.approx(224_954.0)
    assert sdf.iloc[0]["代码（secid）"] == "105.ZYN"
    assert sdf.iloc[0]["最新价（美元）"] == pytest.approx(2.54)
    srem = dataframe.to_us_stock_spot_dataframe(spage, "all", {"code": "代码"})
    assert srem.columns[-1] == "代码"
    sempty = dataframe.to_us_stock_spot_dataframe(
        DataRecordPage(US_STOCK_SPOT_FIELDS, 0, ()), "all"
    )
    assert sempty.empty and list(sempty.columns) == spot_columns
    with pytest.raises(ValueError, match="未知美股全市场数据集"):
        dataframe.to_us_stock_spot_dataframe(spage, "bad")
    with pytest.raises(ValueError, match="列名冲突"):
        dataframe.to_us_stock_spot_dataframe(spage, "all", {"code": spot_columns[0]})

    pink_sample = _load("us_pink_spot_live.json")["all"]
    ppage = to_us_pink_page(pink_sample["requests"][0]["response"])
    pink_columns = list(dataframe.US_PINK_SPOT_COLUMNS_ZH.values())
    pdf = dataframe.to_us_pink_spot_dataframe(ppage, "all")
    assert list(pdf.columns) == pink_columns and len(pdf.columns) == 12
    assert pdf.iloc[0]["名称"] == "Harrison Global Holdings Inc"
    assert pdf.iloc[0]["最新价（美元）"] == pytest.approx(0.1)
    assert pdf.iloc[0]["涨跌幅（%）"] == pytest.approx(3233.33)
    assert pdf.iloc[0]["代码（secid）"] == "153.BLMZF"
    prem = dataframe.to_us_pink_spot_dataframe(ppage, "all", {"price": "价格"})
    assert prem.columns[2] == "价格"
    pempty = dataframe.to_us_pink_spot_dataframe(DataRecordPage(US_PINK_SPOT_FIELDS, 0, ()), "all")
    assert pempty.empty and list(pempty.columns) == pink_columns
    with pytest.raises(ValueError, match="未知美股粉单数据集"):
        dataframe.to_us_pink_spot_dataframe(ppage, "bad")
    with pytest.raises(ValueError, match="列名冲突"):
        dataframe.to_us_pink_spot_dataframe(ppage, "all", {"price": pink_columns[0]})

    assert registry.us_stock_spot_request is us_stock_spot_request
    assert registry.us_famous_spot_request is us_famous_spot_request
    assert registry.us_pink_spot_request is us_pink_spot_request
    monkeypatch.setattr(
        market_data,
        "_build_client",
        lambda _settings: _ReplayClient(list(famous["requests"])),
    )
    public_famous = em.us_famous_spot_em(UsFamousSpotQuery("tech"), Settings())
    assert public_famous.total == 29
    assert (
        list(em.df_us_famous_spot_em(UsFamousSpotQuery("tech"), Settings()).columns)
        == famous_columns
    )

    monkeypatch.setattr(
        market_data,
        "_build_client",
        lambda _settings: _PagedClient([_row("T000", 105, 1.5, 100.0)]),
    )
    public_spot = em.us_stock_spot_em(UsStockSpotQuery("all"), Settings())
    assert public_spot.total == 1 and public_spot.items[0].as_dict()["code"] == "105.T000"
    assert list(em.df_us_stock_spot_em(UsStockSpotQuery("all"), Settings()).columns) == spot_columns
    monkeypatch.setattr(
        market_data,
        "_build_client",
        lambda _settings: _PagedClient([_row_pink("P000", 100)]),
    )
    public_pink = em.us_pink_spot_em(UsPinkSpotQuery("all"), Settings())
    assert public_pink.total == 1 and public_pink.items[0].as_dict()["price"] == pytest.approx(0.1)
    assert list(em.df_us_pink_spot_em(UsPinkSpotQuery("all"), Settings()).columns) == pink_columns


def test_famous_spot_rejects_malformed_payloads() -> None:
    from em.core.errors import InvalidContentError

    class _Client:
        def __init__(self, response: dict) -> None:
            self.response = response

        def get_text(self, *_args, **_kwargs):
            return json.dumps(self.response, ensure_ascii=False)

    with pytest.raises(IncompleteSnapshotError, match="total=0"):
        fetch_us_famous_spot(
            _Client({"rc": 0, "data": {"total": 0, "diff": {"0": {"f12": "X"}}}}),
            UsFamousSpotQuery(),
        )
    with pytest.raises(InvalidContentError, match="索引"):
        fetch_us_famous_spot(
            _Client({"rc": 0, "data": {"total": 1, "diff": {"bad": {"f12": "X"}}}}),
            UsFamousSpotQuery(),
        )
    with pytest.raises(InvalidContentError, match="非对象行"):
        fetch_us_famous_spot(
            _Client({"rc": 0, "data": {"total": 1, "diff": [1]}}),
            UsFamousSpotQuery(),
        )


def test_famous_spot_rejects_missing_upstream_column() -> None:
    from em.core.errors import InvalidContentError

    class _Client:
        def get_text(self, *_args, **_kwargs):
            return json.dumps(
                {"rc": 0, "data": {"total": 1, "diff": [{"f12": "X"}]}},
                ensure_ascii=False,
            )

    with pytest.raises(InvalidContentError, match="缺少上游列"):
        fetch_us_famous_spot(_Client(), UsFamousSpotQuery())
