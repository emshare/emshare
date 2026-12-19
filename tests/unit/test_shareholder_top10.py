"""F10 十大股东 / 十大流通股东的请求、映射、校验与 DataFrame 行为锁。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import em
from em.application import dataframe, market_data, registry
from em.application.dataframe import (
    SHAREHOLDER_TOP10_COLUMNS_ZH,
    to_shareholder_top10_dataframe,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_top10.shareholder_top10_em import (
    ShareholderTop10Request,
    fetch_shareholder_top10,
    shareholder_top10_request,
)
from em.core.errors import InvalidContentError
from em.domain.models import DataRecordPage
from em.domain.queries import ShareholderTop10Query

pd = pytest.importorskip("pandas")
_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/shareholder_top10_live.json"


class _FixtureClient:
    def __init__(self, response: dict[str, Any], expected: dict[str, Any]) -> None:
        self._response = response
        self._expected = expected

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        assert url == self._expected["url"]
        assert params == self._expected["params"]
        text = json.dumps(self._response, ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _case(key: str) -> dict[str, Any]:
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    case = data[key]
    request = case["requests"][0]
    digest = hashlib.sha256(
        json.dumps(request["response"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert request["response_sha256"] == digest
    return case


def _client(case: dict[str, Any]) -> _FixtureClient:
    request = case["requests"][0]
    return _FixtureClient(request["response"], request)


@pytest.mark.parametrize(
    ("dataset", "code", "report_date", "path", "params"),
    [
        (
            "holding",
            "600519",
            "20260930",
            "PageSDGD",
            {"code": "SH600519", "date": "2026-09-30"},
        ),
        (
            "free_holding",
            "000001",
            "20240630",
            "PageSDLTGD",
            {"code": "SZ000001", "date": "2024-06-30"},
        ),
        (
            "holding",
            "920992",
            "20240930",
            "PageSDGD",
            {"code": "BJ920992", "date": "2024-09-30"},
        ),
        (
            "free_holding",
            "688686",
            "20240930",
            "PageSDLTGD",
            {"code": "SH688686", "date": "2024-09-30"},
        ),
    ],
)
def test_request_builds_market_prefix_and_dashed_date(
    dataset: str,
    code: str,
    report_date: str,
    path: str,
    params: dict[str, str],
) -> None:
    request = shareholder_top10_request(
        ShareholderTop10Query(dataset=dataset, code=code, report_date=report_date)
    )
    assert isinstance(request, ShareholderTop10Request)
    assert request.url().endswith(f"/PC_HSF10/ShareholderResearch/{path}")
    assert request.params() == params


def test_request_default_date_is_quarter_end() -> None:
    request = shareholder_top10_request(ShareholderTop10Query(code="600519", report_date=None))
    assert request.report_date.endswith(("03-31", "06-30", "09-30", "12-31"))


@pytest.mark.parametrize(
    ("query", "message"),
    [
        (ShareholderTop10Query(dataset="bad"), "dataset"),
        (ShareholderTop10Query(code="3900"), "code"),
        (ShareholderTop10Query(code=600519), "code"),  # type: ignore[arg-type]
        (ShareholderTop10Query(code="999999"), "code"),
        (ShareholderTop10Query(report_date="20240628"), "report_date"),
        (ShareholderTop10Query(report_date=20240630), "report_date"),  # type: ignore[arg-type]
    ],
)
def test_request_rejects_invalid_fields(query: ShareholderTop10Query, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        shareholder_top10_request(query)


@pytest.mark.parametrize(
    ("key", "dataset", "fields"),
    [
        (
            "top_holding",
            "holding",
            (
                "secucode",
                "code",
                "report_date",
                "rank",
                "holder_name",
                "share_type",
                "shares",
                "shares_ratio",
                "shares_change",
                "shares_change_pct",
            ),
        ),
        (
            "top_free_holding",
            "free_holding",
            (
                "secucode",
                "code",
                "report_date",
                "rank",
                "holder_name",
                "holder_type",
                "share_type",
                "shares",
                "shares_ratio",
                "shares_change",
                "shares_change_pct",
            ),
        ),
    ],
)
def test_fixture_replays_full_page(key: str, dataset: str, fields: tuple[str, ...]) -> None:
    case = _case(key)
    query = ShareholderTop10Query(**case["query"])
    assert query.dataset == dataset
    request = shareholder_top10_request(query)
    assert request.url() == case["requests"][0]["url"]
    assert request.params() == case["requests"][0]["params"]
    page = fetch_shareholder_top10(_client(case), query)
    assert page.fields == fields
    assert page.total == 10
    first = page.items[0].as_dict()
    third = page.items[2].as_dict()
    assert first["secucode"] == "600519.SH"
    assert first["code"] == "600519"
    assert first["report_date"] == "2026-09-30"
    assert first["rank"] == 1
    assert first["holder_name"] == "中国贵州茅台酒厂(集团)有限责任公司"
    assert first["shares"] == pytest.approx(681282935)
    assert first["shares_change"] == "不变"
    assert first["shares_change_pct"] is None
    assert third["shares_change"] == "1552026"
    assert third["shares_change_pct"] == pytest.approx(2.88955157)
    if dataset == "holding":
        assert first["share_type"] == "流通A股"
        assert first["shares_ratio"] == pytest.approx(54.5)
    else:
        assert first["holder_type"] == "其它"
        assert first["share_type"] == "A股"
        assert first["shares_ratio"] == pytest.approx(54.499077056651)
        assert third["shares_ratio"] == pytest.approx(4.42080596625)


def test_empty_rows_preserve_fields() -> None:
    response = {"sdgd": []}
    expected = {
        "url": "https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/PageSDGD",
        "params": {"code": "SH600519", "date": "2026-09-30"},
    }
    page = fetch_shareholder_top10(
        _FixtureClient(response, expected),
        ShareholderTop10Query(dataset="holding", code="600519", report_date="20260930"),
    )
    assert page.total == 0
    assert page.items == ()
    assert len(page.fields) == 10


def test_missing_column_rejected_and_explicit_null_preserved() -> None:
    case = _case("top_holding")
    response = json.loads(json.dumps(case["requests"][0]["response"]))
    del response["sdgd"][0]["HOLDER_NAME"]
    client = _FixtureClient(response, case["requests"][0])
    with pytest.raises(InvalidContentError, match="HOLDER_NAME"):
        fetch_shareholder_top10(client, ShareholderTop10Query(**case["query"]))

    explicit = json.loads(json.dumps(case["requests"][0]["response"]))
    explicit["sdgd"][0]["HOLDER_NAME"] = None
    page = fetch_shareholder_top10(
        _FixtureClient(explicit, case["requests"][0]), ShareholderTop10Query(**case["query"])
    )
    assert page.items[0].as_dict()["holder_name"] is None


@pytest.mark.parametrize(
    ("response", "message"),
    [
        ({"status": -1, "message": "日期不合法"}, "日期不合法"),
        ({"sdgd": "bad"}, "sdgd"),
        ({"sdgd": [1]}, "非对象"),
        ({"sdltgd": []}, "sdgd"),
    ],
)
def test_error_and_bad_shapes_rejected(response: dict[str, Any], message: str) -> None:
    expected = {
        "url": "https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/PageSDGD",
        "params": {"code": "SH600519", "date": "2026-09-30"},
    }
    with pytest.raises(InvalidContentError, match=message):
        fetch_shareholder_top10(
            _FixtureClient(response, expected),
            ShareholderTop10Query(dataset="holding", code="600519", report_date="20260930"),
        )


@pytest.mark.parametrize("key", ["top_holding", "top_free_holding"])
def test_dataframe_default_columns_values_and_custom_columns(key: str) -> None:
    case = _case(key)
    query = ShareholderTop10Query(**case["query"])
    page = fetch_shareholder_top10(_client(case), query)
    frame = to_shareholder_top10_dataframe(page, query.dataset)
    defaults = SHAREHOLDER_TOP10_COLUMNS_ZH[query.dataset]
    assert list(frame.columns) == [defaults[field] for field in page.fields]
    assert frame.columns.is_unique
    for index, item in enumerate(page.items):
        values = item.as_dict()
        for field in page.fields:
            actual = frame.iloc[index][defaults[field]]
            if values[field] is None:
                assert pd.isna(actual)
            else:
                assert actual == values[field]
    renamed = to_shareholder_top10_dataframe(
        page, query.dataset, {field: field for field in page.fields}
    )
    assert list(renamed.columns) == list(page.fields)
    partial = to_shareholder_top10_dataframe(page, query.dataset, {"code": "自定义代码"})
    assert list(partial.columns)[1] == "自定义代码"
    assert next(iter(partial.columns)) == defaults["secucode"]


def test_dataframe_empty_and_unknown_dataset() -> None:
    empty = DataRecordPage(
        tuple(SHAREHOLDER_TOP10_COLUMNS_ZH["holding"]),
        0,
        (),
    )
    frame = to_shareholder_top10_dataframe(empty, "holding")
    assert frame.empty
    assert list(frame.columns) == list(SHAREHOLDER_TOP10_COLUMNS_ZH["holding"].values())
    with pytest.raises(ValueError, match="dataset"):
        to_shareholder_top10_dataframe(empty, "bad")


def test_public_entry_and_dataframe_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case("top_holding")
    request_data = case["requests"][0]

    class _ReusableClient:
        def get_text(self, url, params, headers, validator=None, read_timeout=None):
            assert url == request_data["url"]
            assert params == request_data["params"]
            text = json.dumps(request_data["response"], ensure_ascii=False)
            assert validator is None or validator(text)
            return text

    monkeypatch.setattr(market_data, "_build_client", lambda _: _ReusableClient())
    query = ShareholderTop10Query(**case["query"])
    page = em.shareholder_top10_em(query)
    assert page.total == 10
    frame = em.df_shareholder_top10_em(query)
    assert list(frame.columns) == [
        SHAREHOLDER_TOP10_COLUMNS_ZH["holding"][field] for field in page.fields
    ]
    assert len(frame) == 10
    assert dataframe.SHAREHOLDER_TOP10_COLUMNS_ZH["holding"]["shares"] == "持股数（股）"


def test_registry_exposes_request_and_source_method() -> None:
    assert registry.shareholder_top10_request is shareholder_top10_request
    assert hasattr(registry.EastMoneySource, "fetch_shareholder_top10")
