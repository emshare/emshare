"""港股资料与最新指标映射、币种覆盖、校验与中文 DataFrame 列。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from em.application.dataframe import to_hk_profile_dataframe
from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import fetch_hk_profile
from em.core.errors import InvalidContentError
from em.domain.queries import HkProfileQuery

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/hk_profile_live.json"
pd = pytest.importorskip("pandas")


class _FixtureClient:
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


def _sample(dataset: str) -> dict:
    data = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    return data[dataset]


def _page(dataset: str) -> object:
    sample = _sample(dataset)
    return fetch_hk_profile(_FixtureClient(sample["requests"]), HkProfileQuery(**sample["query"]))


def test_security_profile_fields_and_units() -> None:
    page = _page("security")
    assert page.total == 1
    row = page.items[0].as_dict()
    assert row["secucode"] == "03900.HK"
    assert row["code"] == "03900"
    assert row["name"] == "绿城中国"
    assert row["security_type"] == "非H股"
    assert row["listing_date"] == "2006-07-13"
    assert row["board"] == "主板"
    assert row["trade_unit"] == 500
    assert row["sh_connect"] == "是" and row["sz_connect"] == "是"
    assert row["par_value"] == "0.10 HKD"
    assert row["issue_price"] == 8.22
    assert row["issue_num"] == 373376500
    assert row["year_settle_day"] == "12-31"


def test_company_profile_fields() -> None:
    page = _page("company")
    assert page.total == 1
    row = page.items[0].as_dict()
    assert row["org_name"] == "绿城中国控股有限公司"
    assert row["org_en_abbr"] == "Greentown China Holdings Limited"
    assert row["belong_industry"] == "地产"
    assert row["found_date"] == "2005-08-31"
    assert row["emp_num"] == 8682
    assert row["year_settle_day"] == "12-31"
    assert row["org_profile"].startswith("绿城中国控股有限公司")


def test_dividend_text_and_separate_dates() -> None:
    page = _page("dividend")
    assert page.total == 19
    row = page.items[0].as_dict()
    assert row["code"] == "03900"
    assert row["year"] == "2024"
    assert row["report_type"] == "年度分配"
    assert row["plan_explain"] == "每股派人民币0.3元(相当于港币0.328元)"
    assert row["update_date"] == "2025-06-20"
    assert row["ex_dividend_date"] == "2025-06-25"
    assert row["transfer_end_date"] == "2025-06-27~2025-07-02"
    assert row["dividend_date"] == "2025-07-31"


def test_latest_indicator_currency_from_summary_and_percent_values() -> None:
    sample = _sample("indicator")
    assert len(sample["requests"]) == 2
    page = _page("indicator")
    assert page.total == 1
    row = page.items[0].as_dict()
    assert row["report_date"] == "2026-06-30"
    assert row["per_shares"] == 500
    assert row["currency"] == "人民币"
    assert row["is_cny_code"] == "0"
    assert row["net_profit_ratio"] == pytest.approx(0.2247994063)
    assert row["roe_avg"] == pytest.approx(0.232572562198)
    assert row["roa"] == pytest.approx(0.018265945453)
    assert row["holder_profit"] == 81715000


def test_validation_and_empty_page() -> None:
    with pytest.raises(ValueError, match="未知港股资料数据集"):
        fetch_hk_profile(_FixtureClient([]), HkProfileQuery(dataset="bad"))
    with pytest.raises(ValueError, match="5 位港股代码"):
        fetch_hk_profile(_FixtureClient([]), HkProfileQuery(dataset="security", code="3900"))

    class _EmptyClient:
        def get_text(self, *_args, **_kwargs):
            return json.dumps({"code": 0, "success": True, "result": None})

    empty = fetch_hk_profile(_EmptyClient(), HkProfileQuery(dataset="indicator"))
    assert empty.total == 0 and empty.items == ()

    class _MissingCurrencyClient:
        def __init__(self) -> None:
            self.calls = 0

        def get_text(self, *_args, **_kwargs):
            self.calls += 1
            if self.calls == 1:
                return json.dumps(
                    {
                        "code": 0,
                        "success": True,
                        "result": {
                            "count": 1,
                            "pages": 1,
                            "data": [
                                {
                                    "ORG_CODE": "1",
                                    "SECUCODE": "03900.HK",
                                    "SECURITY_CODE": "03900",
                                    "SECURITY_NAME_ABBR": "绿城中国",
                                    "SECURITY_INNER_CODE": "x",
                                    "REPORT_DATE": "2026-06-30 00:00:00",
                                    "BASIC_EPS": 0.03,
                                    "PER_NETCASH_OPERATE": 1.0,
                                    "BPS": 1.0,
                                    "BPS_NEDILUTED": 1.0,
                                    "COMMON_ACS": 1,
                                    "PER_SHARES": "500",
                                    "ISSUED_COMMON_SHARES": 1,
                                    "HK_COMMON_SHARES": 1,
                                    "TOTAL_MARKET_CAP": 1,
                                    "HKSK_MARKET_CAP": 1,
                                    "OPERATE_INCOME": 1,
                                    "OPERATE_INCOME_SQ": 1,
                                    "OPERATE_INCOME_QOQ": 1,
                                    "OPERATE_INCOME_QOQ_SQ": 1,
                                    "HOLDER_PROFIT": 1,
                                    "HOLDER_PROFIT_SQ": 1,
                                    "HOLDER_PROFIT_QOQ": 1,
                                    "HOLDER_PROFIT_QOQ_SQ": 1,
                                    "PE_TTM": 1,
                                    "PE_TTM_SQ": 1,
                                    "PB_TTM": 1,
                                    "PB_TTM_SQ": 1,
                                    "NET_PROFIT_RATIO": 1,
                                    "NET_PROFIT_RATIO_SQ": 1,
                                    "ROE_AVG": 1,
                                    "ROE_AVG_SQ": 1,
                                    "ROA": 1,
                                    "ROA_SQ": 1,
                                    "DIVIDEND_TTM": 1,
                                    "DIVIDEND_LFY": 1,
                                    "DIVI_RATIO": 1,
                                    "DIVIDEND_RATE": 1,
                                    "IS_CNY_CODE": "0",
                                }
                            ],
                        },
                    }
                )
            return json.dumps(
                {
                    "code": 0,
                    "success": True,
                    "result": {
                        "count": 1,
                        "pages": 1,
                        "data": [{"REPORT_LIST": []}],
                    },
                }
            )

    with pytest.raises(InvalidContentError, match="币种"):
        fetch_hk_profile(
            _MissingCurrencyClient(), HkProfileQuery(dataset="indicator", code="03900")
        )


def test_dataframe_full_columns_custom_and_empty() -> None:
    page = _page("security")
    frame = to_hk_profile_dataframe(page, "security")
    assert list(frame.columns) == [
        "证券代码",
        "代码",
        "名称",
        "证券类型",
        "上市日期",
        "ISIN",
        "板块",
        "每手股数",
        "交易所",
        "是否沪港通标的",
        "是否深港通标的",
        "每股面值",
        "发行价",
        "发行量（股）",
        "年结日",
    ]
    renamed = to_hk_profile_dataframe(page, "security", {"name": "证券简称"})
    assert renamed.iloc[0]["证券简称"] == "绿城中国"
    empty_page = type(page)(page.fields, 0, ())
    empty = to_hk_profile_dataframe(empty_page, "security")
    assert empty.empty and list(empty.columns) == list(frame.columns)
    indicator = to_hk_profile_dataframe(_page("indicator"), "indicator")
    assert len(indicator.columns) == 40
    assert indicator.iloc[0]["财报币种"] == "人民币"
    with pytest.raises(ValueError, match="未知港股资料数据集"):
        to_hk_profile_dataframe(page, "bad")


def test_hk_date_helpers_keep_iso_hyphen_dates() -> None:
    from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import (
        _hk_date,
        _hk_date_range,
    )

    assert _hk_date("2025-06-27 00:00:00") == "2025-06-27"
    assert _hk_date("2025/06/27") == "2025-06-27"
    assert _hk_date_range("2025-06-27") == "2025-06-27"
    assert _hk_date_range("2025-06-27-2025-07-02") == "2025-06-27~2025-07-02"
    assert _hk_date_range("2025/06/27~2025/07/02") == "2025-06-27~2025-07-02"
    assert _hk_date_range("2025-06-27 00:00:00 至 2025-07-02 00:00:00") == "2025-06-27~2025-07-02"


def test_hk_profile_indicator_labels_use_report_currency() -> None:
    page = _page("indicator")
    frame = to_hk_profile_dataframe(page, "indicator")
    assert "基本每股收益（报告期币种/股）" in frame.columns
    assert "每股经营现金流（报告期币种/股）" in frame.columns
    assert "营业总收入（报告期币种）" in frame.columns
    assert "净利润（报告期币种）" in frame.columns


def test_registry_exposes_hk_profile_request() -> None:
    from em.application import registry
    from em.channels.eastmoney.hk_market.hk_profile.hk_profile_em import (
        HkProfileRequest,
        hk_profile_request,
    )

    assert registry.hk_profile_request is hk_profile_request
    request = hk_profile_request(HkProfileQuery(dataset="security", code="03900"))
    assert request == HkProfileRequest(dataset="security", code="03900")
