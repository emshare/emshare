"""D 包：AB/AH 比价、B 股与两网及退市行情的请求、翻页、映射与 DataFrame。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import em
from em.application import dataframe, market_data, registry
from em.application.dataset_fields import DATASETS
from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_stocks.clist_snapshot import fetch_clist_snapshot
from em.channels.eastmoney.ashare_stocks.stock_a_stop.stock_a_stop_em import (
    fetch_stock_a_stop,
)
from em.channels.eastmoney.ashare_stocks.stock_ab_comparison.stock_ab_comparison_em import (
    fetch_stock_ab_comparison,
)
from em.channels.eastmoney.ashare_stocks.stock_ah_spot.stock_ah_spot_em import (
    fetch_stock_ah_spot,
)
from em.channels.eastmoney.ashare_stocks.stock_b_spot.stock_b_spot_em import (
    fetch_stock_b_spot,
)
from em.core.errors import IncompleteSnapshotError
from em.core.settings import Settings
from em.domain.models import DataRecordPage
from em.domain.queries import (
    StockAbComparisonQuery,
    StockAhSpotQuery,
    StockAStopQuery,
    StockBSpotQuery,
)

_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"
_AB_FIELDS = (
    "sequence",
    "b_code",
    "b_name",
    "b_price",
    "b_change_pct",
    "a_code",
    "a_name",
    "a_price",
    "a_change_pct",
    "a_change",
    "ratio",
)
_AH_FIELDS = (
    "sequence",
    "h_name",
    "h_code",
    "h_price_hkd",
    "h_change_pct",
    "h_change_hkd",
    "a_code",
    "a_name",
    "a_price_rmb",
    "a_change_pct",
    "ratio",
    "premium_pct",
)
_B_FIELDS = (
    "sequence",
    "code",
    "name",
    "price",
    "change_pct",
    "change",
    "volume",
    "turnover",
    "amplitude",
    "high",
    "low",
    "open",
    "pre_close",
    "volume_ratio",
    "turnover_rate",
    "pe_dynamic",
    "pb",
    "total_market_cap",
    "float_market_cap",
    "change_speed",
    "change_5m",
    "change_60d",
    "change_ytd",
)
_STOP_FIELDS = (
    "sequence",
    "code",
    "name",
    "price",
    "change_pct",
    "change",
    "volume",
    "turnover",
    "amplitude",
    "high",
    "low",
    "open",
    "pre_close",
    "volume_ratio",
    "turnover_rate",
    "pe_dynamic",
    "pb",
)


class _ReplayClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)
        self._seen: list[dict] = []

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == params
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        self._seen.append(record)
        return text

    @property
    def pending(self) -> list[dict]:
        return self._pending


def _sample(filename: str, key: str) -> dict:
    return json.loads((_FIXTURE_DIR / filename).read_text(encoding="utf-8"))[key]


def _fetch(filename: str, key: str, fetch, query):
    sample = _sample(filename, key)
    client = _ReplayClient(sample["requests"])
    page = fetch(client, query)
    assert not client.pending
    return page


def _record(page: DataRecordPage, **where: str) -> dict:
    target = dict(where)
    for item in page.items:
        values = item.as_dict()
        if all(values.get(k) == v for k, v in target.items()):
            return values
    raise AssertionError(f"未找到记录：{where}")


@pytest.mark.parametrize(
    ("builder", "query", "url", "fs", "fields", "fid", "fltt"),
    [
        (
            registry.stock_ab_comparison_request,
            StockAbComparisonQuery(),
            "https://push2.eastmoney.com/api/qt/clist/get",
            "m:1+b:BK0498,m:0+b:BK0498",
            config.STOCK_AB_COMPARISON_FIELDS,
            "f199",
            "1",
        ),
        (
            registry.stock_ah_spot_request,
            StockAhSpotQuery(),
            "https://push2delay.eastmoney.com/api/qt/clist/get",
            "b:DLMK0101",
            config.STOCK_AH_SPOT_FIELDS,
            "f3",
            "1",
        ),
        (
            registry.stock_b_spot_request,
            StockBSpotQuery(),
            "https://28.push2.eastmoney.com/api/qt/clist/get",
            "m:0 t:7,m:1 t:3",
            config.STOCK_B_SPOT_FIELDS,
            "f12",
            "2",
        ),
        (
            registry.stock_a_stop_request,
            StockAStopQuery(),
            "https://40.push2.eastmoney.com/api/qt/clist/get",
            "m:0 s:3",
            config.STOCK_A_STOP_FIELDS,
            "f3",
            "2",
        ),
    ],
)
def test_d_requests_match_recorded_shape_and_cap_page_size(
    builder, query, url, fs, fields, fid, fltt
) -> None:
    request = builder(query, page=2, page_size=500)
    params = request.params()
    assert request.url() == url
    assert request.page == 2 and request.page_size == 100
    assert params["pn"] == "2"
    assert params["pz"] == "100"
    assert params["fs"] == fs
    assert params["fields"] == fields
    assert params["fid"] == fid
    assert params["fltt"] == fltt
    assert params["po"] == "1" and params["np"] == "1"


def test_d_request_param_styles() -> None:
    ab = registry.stock_ab_comparison_request(StockAbComparisonQuery()).params()
    ah = registry.stock_ah_spot_request(StockAhSpotQuery()).params()
    assert "ut" not in ab and "ut" not in ah
    assert ab["invt"] == "2" and ab["dect"] == "1" and ab["wbp2u"] == "|0|0|0|web"
    assert ah["invt"] == "2" and ah["dect"] == "1" and ah["wbp2u"] == "|0|0|0|web"
    for request in (
        registry.stock_b_spot_request(StockBSpotQuery()).params(),
        registry.stock_a_stop_request(StockAStopQuery()).params(),
    ):
        assert request["ut"] == config.CLIST_GUEST_UT
        assert request["invt"] == "2"
        assert "dect" not in request and "wbp2u" not in request


@pytest.mark.parametrize(
    ("request_builder", "query_cls"),
    [
        (registry.stock_ab_comparison_request, StockAbComparisonQuery),
        (registry.stock_ah_spot_request, StockAhSpotQuery),
        (registry.stock_b_spot_request, StockBSpotQuery),
        (registry.stock_a_stop_request, StockAStopQuery),
    ],
)
def test_d_dataset_validation(request_builder, query_cls) -> None:
    with pytest.raises(ValueError, match="数据集"):
        request_builder(query_cls(dataset="bad"))
    assert request_builder(None).params()["pn"] == "1"


def test_ab_comparison_values_and_corrected_currency_scaling() -> None:
    page = _fetch(
        "stock_ab_comparison_live.json",
        "ab_comparison",
        fetch_stock_ab_comparison,
        StockAbComparisonQuery(),
    )
    assert page.total == 71 and len(page.items) == 71
    assert page.fields == _AB_FIELDS
    assert [item.as_dict()["sequence"] for item in page.items] == list(range(1, 72))
    assert len({item.as_dict()["a_code"] for item in page.items}) == 71
    # 首行按 f3（A 股涨跌幅）降序排列，序号重排为 1..N
    assert page.items[0].as_dict()["a_code"] == "600818"
    assert page.items[0].as_dict()["a_change_pct"] == pytest.approx(10.06)
    # 深 B（200530）价格 1.78 港元，A 股 12.89 元，源站比价 8.49
    row = _record(page, a_code="000530")
    assert row == {
        "sequence": 3,
        "b_code": "200530",
        "b_name": "冰山B",
        "b_price": 1.78,
        "b_change_pct": 2.3,
        "a_code": "000530",
        "a_name": "冰山冷热",
        "a_price": 12.89,
        "a_change_pct": 9.98,
        "a_change": 1.17,
        "ratio": 8.49,
    }
    # 沪 B（900906）价格按 1000 倍还原为 0.172 美元，而不是 1.72
    usd = _record(page, a_code="600610")
    assert usd["b_code"] == "900906"
    assert usd["b_price"] == pytest.approx(0.172)
    assert usd["a_price"] == pytest.approx(6.27)
    assert usd["ratio"] == pytest.approx(5.46)


def test_ah_spot_values_and_hkd_rmb_fields() -> None:
    page = _fetch(
        "stock_ah_spot_live.json",
        "ah_spot",
        fetch_stock_ah_spot,
        StockAhSpotQuery(),
    )
    assert page.total == 211 and len(page.items) == 211
    assert page.fields == _AH_FIELDS
    assert [item.as_dict()["sequence"] for item in page.items] == list(range(1, 212))
    assert len({item.as_dict()["h_code"] for item in page.items}) == 211
    assert len({item.as_dict()["a_code"] for item in page.items}) == 211
    assert page.items[0].as_dict() == {
        "sequence": 1,
        "h_name": "中国东方航空股份",
        "h_code": "00670",
        "h_price_hkd": 2.515,
        "h_change_pct": 6.12,
        "h_change_hkd": 0.145,
        "a_code": "600115",
        "a_name": "中国东航",
        "a_price_rmb": 3.58,
        "a_change_pct": 4.37,
        "ratio": 1.67,
        "premium_pct": 66.88,
    }
    # 比价/溢价保留源站值，不能用原价直接相除重算
    assert page.items[-1].as_dict()["h_code"] == "03757"
    assert page.items[-1].as_dict()["h_price_hkd"] == pytest.approx(141.4)
    assert page.items[-1].as_dict()["ratio"] == pytest.approx(1.92)


def test_b_spot_values_units_and_suspended_none() -> None:
    page = _fetch(
        "stock_b_spot_live.json",
        "b_spot",
        fetch_stock_b_spot,
        StockBSpotQuery(),
    )
    assert page.total == 114 and len(page.items) == 114
    assert page.fields == _B_FIELDS
    assert [item.as_dict()["sequence"] for item in page.items] == list(range(1, 115))
    assert len({item.as_dict()["code"] for item in page.items}) == 114
    # 深 B 200869：港元计价，成交量手，成交额港元
    sz_b = _record(page, code="200869")
    assert sz_b["name"] == "张  裕Ｂ"
    assert sz_b["price"] == pytest.approx(7.48)
    assert sz_b["volume"] == pytest.approx(692)
    assert sz_b["turnover"] == pytest.approx(514579.18)
    assert sz_b["total_market_cap"] == pytest.approx(4793142875)
    assert sz_b["float_market_cap"] == pytest.approx(1387491432)
    # 沪 B 900948：美元计价，成交额 4869724 美元，成交量 17985 手
    sh_b = _record(page, code="900948")
    assert sh_b["name"] == "伊泰Ｂ股"
    assert sh_b["price"] == pytest.approx(2.729)
    assert sh_b["change"] == pytest.approx(0.031)
    assert sh_b["volume"] == pytest.approx(17985)
    assert sh_b["turnover"] == pytest.approx(4869724.0)
    # 停牌/无成交 '-' 不得填 0
    suspended = _record(page, code="900957")
    assert suspended["price"] is None
    assert suspended["change_pct"] is None
    assert suspended["volume"] is None
    assert suspended["turnover"] is None
    assert suspended["pe_dynamic"] is None
    assert suspended["pb"] is None
    assert suspended["pre_close"] == pytest.approx(0.086)


def test_a_stop_values_and_current_board_scope() -> None:
    page = _fetch(
        "stock_a_stop_live.json",
        "a_stop",
        fetch_stock_a_stop,
        StockAStopQuery(),
    )
    assert page.total == 309 and len(page.items) == 309
    assert page.fields == _STOP_FIELDS
    assert [item.as_dict()["sequence"] for item in page.items] == list(range(1, 310))
    assert len({item.as_dict()["code"] for item in page.items}) == 309
    assert page.items[0].as_dict() == {
        "sequence": 1,
        "code": "400134",
        "name": "金刚5",
        "price": 4.2,
        "change_pct": 153.01,
        "change": 2.54,
        "volume": 20601.0,
        "turnover": 8652420.0,
        "amplitude": 0.0,
        "high": 4.2,
        "low": 4.2,
        "open": 4.2,
        "pre_close": 1.66,
        "volume_ratio": 2.4,
        "turnover_rate": 0.33,
        "pe_dynamic": 68.03,
        "pb": 3.83,
    }
    assert page.items[1].as_dict()["code"] == "400195"
    assert page.items[1].as_dict()["change_pct"] == pytest.approx(25.0)


@pytest.mark.parametrize(
    ("filename", "key", "fetch", "query", "field"),
    [
        (
            "stock_ab_comparison_live.json",
            "ab_comparison",
            fetch_stock_ab_comparison,
            StockAbComparisonQuery(),
            "a_change_pct",
        ),
        (
            "stock_ah_spot_live.json",
            "ah_spot",
            fetch_stock_ah_spot,
            StockAhSpotQuery(),
            "h_change_pct",
        ),
        (
            "stock_b_spot_live.json",
            "b_spot",
            fetch_stock_b_spot,
            StockBSpotQuery(),
            "change_pct",
        ),
        (
            "stock_a_stop_live.json",
            "a_stop",
            fetch_stock_a_stop,
            StockAStopQuery(),
            "change_pct",
        ),
    ],
)
def test_d_rows_sorted_by_f3_descending_with_none_last(
    filename, key, fetch, query, field: str
) -> None:
    page = _fetch(filename, key, fetch, query)
    values = [item.as_dict()[field] for item in page.items]
    expected = sorted(values, key=lambda value: (value is None, -(value or 0.0)))
    assert values == expected


class _RawClient:
    def __init__(self, payloads: list[dict]) -> None:
        self._payloads = list(payloads)

    def get_text(self, *_args, **_kwargs):
        return json.dumps(self._payloads.pop(0), ensure_ascii=False)


def _payload(total: int, rows: list[dict]) -> dict:
    return {"rc": 0, "data": {"total": total, "diff": rows}}


def _row(code: str, f3: float | str) -> dict:
    return {"f12": code, "f14": code, "f3": f3, "f2": 100}


def test_clist_snapshot_empty_page() -> None:
    request = registry.stock_ab_comparison_request(StockAbComparisonQuery())
    page = fetch_clist_snapshot(
        _RawClient([_payload(0, [])]),
        request,
        subject="测试快照",
        fields=_AB_FIELDS,
        mapper=lambda row, seq: (seq, *([None] * 10)),
    )
    assert page.total == 0 and page.items == () and page.fields == _AB_FIELDS


@pytest.mark.parametrize(
    ("payloads", "expected_fetched"),
    [
        # 第 2 页总数漂移
        (
            [_payload(3, [_row("000001", 1), _row("000002", 2)]), _payload(4, [_row("000003", 3)])],
            2,
        ),
        # 第 2 页行数不足
        ([_payload(3, [_row("000001", 1), _row("000002", 2)]), _payload(3, [])], 2),
        # 跨页代码重复
        (
            [
                _payload(3, [_row("000001", 1), _row("000002", 2)]),
                _payload(3, [_row("000001", 3)]),
            ],
            2,
        ),
        # 首页内部代码重复
        ([_payload(2, [_row("000001", 1), _row("000001", 2)])], 1),
    ],
)
def test_clist_snapshot_incomplete_raises_with_partial(
    payloads: list[dict], expected_fetched: int
) -> None:
    request = registry.stock_b_spot_request(StockBSpotQuery(), page_size=2)
    with pytest.raises(IncompleteSnapshotError) as exc_info:
        fetch_clist_snapshot(
            _RawClient(payloads),
            request,
            subject="测试快照",
            fields=("sequence", "code", "change_pct"),
            mapper=lambda row, seq: (seq, row.get("f12"), row.get("f3")),
        )
    exc = exc_info.value
    assert exc.total == 3 or exc.total == 2
    assert isinstance(exc.partial, DataRecordPage)
    assert exc.fetched == expected_fetched


_COLUMNS = [
    (
        "stock_ab_comparison_em",
        "stock_ab_comparison_live.json",
        "ab_comparison",
        fetch_stock_ab_comparison,
        StockAbComparisonQuery,
        dataframe.to_stock_ab_comparison_dataframe,
        [
            "序号",
            "B股代码",
            "B股名称",
            "最新价B",
            "涨跌幅B（%）",
            "A股代码",
            "A股名称",
            "最新价A（元）",
            "涨跌幅A（%）",
            "涨跌额A（元）",
            "比价",
        ],
    ),
    (
        "stock_ah_spot_em",
        "stock_ah_spot_live.json",
        "ah_spot",
        fetch_stock_ah_spot,
        StockAhSpotQuery,
        dataframe.to_stock_ah_spot_dataframe,
        [
            "序号",
            "H股名称",
            "H股代码",
            "最新价-HKD",
            "H股-涨跌幅（%）",
            "H股-涨跌额（HKD）",
            "A股代码",
            "A股名称",
            "最新价-RMB",
            "A股-涨跌幅（%）",
            "比价",
            "溢价（%）",
        ],
    ),
    (
        "stock_b_spot_em",
        "stock_b_spot_live.json",
        "b_spot",
        fetch_stock_b_spot,
        StockBSpotQuery,
        dataframe.to_stock_b_spot_dataframe,
        [
            "序号",
            "代码",
            "名称",
            "最新价",
            "涨跌幅（%）",
            "涨跌额",
            "成交量（手）",
            "成交额",
            "振幅（%）",
            "最高",
            "最低",
            "今开",
            "昨收",
            "量比",
            "换手率（%）",
            "市盈率-动态",
            "市净率",
            "总市值",
            "流通市值",
            "涨速（%）",
            "5分钟涨跌（%）",
            "60日涨跌幅（%）",
            "年初至今涨跌幅（%）",
        ],
    ),
    (
        "stock_a_stop_em",
        "stock_a_stop_live.json",
        "a_stop",
        fetch_stock_a_stop,
        StockAStopQuery,
        dataframe.to_stock_a_stop_dataframe,
        [
            "序号",
            "代码",
            "名称",
            "最新价",
            "涨跌幅（%）",
            "涨跌额",
            "成交量（手）",
            "成交额",
            "振幅（%）",
            "最高",
            "最低",
            "今开",
            "昨收",
            "量比",
            "换手率（%）",
            "市盈率-动态",
            "市净率",
        ],
    ),
]


@pytest.mark.parametrize(
    ("name", "filename", "key", "fetch", "query_cls", "frame_fn", "expected_columns"),
    _COLUMNS,
    ids=[case[0] for case in _COLUMNS],
)
def test_d_dataframe_columns_custom_empty_and_dataset_validation(
    name, filename, key, fetch, query_cls, frame_fn, expected_columns, monkeypatch
) -> None:
    page = _fetch(filename, key, fetch, query_cls())
    frame = frame_fn(page, "all")
    assert list(frame.columns) == expected_columns
    assert len(frame) == len(page.items)
    assert set(page.fields) == {field.name for field in DATASETS[name][0].fields}
    for index in (0, len(page.items) - 1):
        values = page.items[index].as_dict()
        row = frame.iloc[index]
        for field, column in zip(
            [field.name for field in DATASETS[name][0].fields], frame.columns, strict=True
        ):
            value = values[field]
            if value is None:
                assert row[column] != row[column]
            else:
                assert row[column] == value
    renamed = frame_fn(page, "all", {"sequence": "行号"})
    assert next(iter(renamed.columns)) == "行号"
    assert list(renamed.columns[1:]) == expected_columns[1:]
    empty = frame_fn(DataRecordPage(fields=page.fields, total=0, items=()), "all")
    assert empty.empty and list(empty.columns) == expected_columns
    with pytest.raises(ValueError, match="数据集"):
        frame_fn(page, "bad")
    with pytest.raises(ValueError, match="列名冲突"):
        frame_fn(page, "all", {page.fields[0]: expected_columns[1]})
    query = query_cls()
    with pytest.raises(ValueError, match="数据集"):
        fetch(_RawClient([]), query_cls(dataset="bad"))

    sample = _sample(filename, key)
    monkeypatch.setattr(
        market_data, "_build_client", lambda _settings: _ReplayClient(sample["requests"])
    )
    public_page = getattr(em, name)(query, Settings())
    assert public_page.total == page.total
    public_frame = getattr(em, f"df_{name}")(query, Settings())
    assert list(public_frame.columns) == expected_columns
    assert isinstance(public_page, DataRecordPage)
    assert public_page.fields == page.fields


def test_clist_snapshot_business_rc_error_is_not_transport_retry() -> None:
    from em.core.errors import InvalidContentError

    class _Client:
        def __init__(self) -> None:
            self.calls = 0

        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            self.calls += 1
            body = json.dumps({"rc": 102, "message": "bad fs", "data": None})
            assert validator is None or validator(body) is True
            return body

    client = _Client()
    request = registry.stock_b_spot_request(StockBSpotQuery(), page_size=2)
    with pytest.raises(InvalidContentError, match="rc=102"):
        fetch_clist_snapshot(
            client,
            request,
            subject="测试快照",
            fields=("sequence", "code"),
            mapper=lambda row, seq: (seq, row.get("f12")),
        )
    assert client.calls == 1


def test_clist_snapshot_total_zero_with_rows_is_rejected() -> None:
    request = registry.stock_b_spot_request(StockBSpotQuery(), page_size=2)
    with pytest.raises(IncompleteSnapshotError, match="total=0"):
        fetch_clist_snapshot(
            _RawClient([{"rc": 0, "data": {"total": 0, "diff": [_row("000001", 1)]}}]),
            request,
            subject="测试快照",
            fields=("sequence", "code"),
            mapper=lambda row, seq: (seq, row.get("f12")),
        )


def test_clist_snapshot_composite_identity_accepts_numeric_zero_market() -> None:
    rows = [
        {"f13": 0, "f12": "000001", "f14": "A", "f3": 1.0},
        {"f13": 1, "f12": "000002", "f14": "B", "f3": 2.0},
    ]
    request = registry.stock_b_spot_request(StockBSpotQuery(), page_size=2)
    page = fetch_clist_snapshot(
        _RawClient([_payload(2, rows)]),
        request,
        subject="测试快照",
        fields=("sequence", "market", "code"),
        mapper=lambda row, seq: (seq, row.get("f13"), row.get("f12")),
        identity_field=("f13", "f12"),
        sort_desc_by=None,
    )
    assert page.items[0].values == (1, 0, "000001")
    assert page.items[1].values == (2, 1, "000002")


def test_ab_comparison_rejects_unknown_or_missing_b_market_code() -> None:
    from em.core.errors import InvalidContentError

    for b_code in (None, "", "123456"):
        row = {
            "f12": "600000",
            "f14": "浦发银行",
            "f2": 10.0,
            "f3": 1.0,
            "f4": 0.1,
            "f199": 1.0,
            "f196": 100.0,
            "f197": 1.0,
            "f201": b_code,
            "f203": "",
        }
        with pytest.raises(InvalidContentError, match="B 股代码"):
            fetch_stock_ab_comparison(
                _RawClient([{"rc": 0, "data": {"total": 1, "diff": [row]}}]),
                StockAbComparisonQuery(),
            )


def test_clist_snapshot_missing_required_column_raises() -> None:
    from em.core.errors import InvalidContentError

    with pytest.raises(InvalidContentError, match="缺少上游列"):
        fetch_stock_b_spot(
            _RawClient([{"rc": 0, "data": {"total": 1, "diff": [{"f12": "900948"}]}}]),
            StockBSpotQuery(),
        )
