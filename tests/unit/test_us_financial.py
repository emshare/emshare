"""美股历史指标与三表：profile 转换、双分支字段并集、全量分页与 DataFrame。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import em
from em.application import dataframe, market_data
from em.channels.eastmoney.request import DatacenterRequest
from em.channels.eastmoney.us_market.us_datacenter import (
    US_INDICATOR_FIELDS,
    US_REPORT_FIELDS,
    fetch_us_datacenter_records,
    resolve_us_secucode,
    validate_us_ticker,
)
from em.channels.eastmoney.us_market.us_financial_indicator.us_financial_indicator_em import (
    fetch_us_financial_indicator,
)
from em.channels.eastmoney.us_market.us_financial_report.us_financial_report_em import (
    fetch_us_financial_report,
)
from em.core.errors import (
    IncompleteReportError,
    InvalidContentError,
    SecurityNotFoundError,
)
from em.core.settings import Settings
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import UsFinancialIndicatorQuery, UsFinancialReportQuery

_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"


class _ReplayClient:
    def __init__(self, requests: list[dict]) -> None:
        self._pending = list(requests)

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        record = self._pending.pop(0)
        assert record["method"] == "GET"
        assert record["url"] == url
        assert record["params"] == params
        text = json.dumps(record["response"], ensure_ascii=False)
        assert validator is None or validator(text)
        return text

    @property
    def pending(self) -> list[dict]:
        return self._pending


class _StaticClient:
    def __init__(self, responses: list[dict]) -> None:
        self._responses = list(responses)

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        response = self._responses.pop(0)
        text = json.dumps(response, ensure_ascii=False)
        assert validator is None or validator(text)
        return text


def _load(filename: str) -> dict:
    return json.loads((_FIXTURE_DIR / filename).read_text(encoding="utf-8"))


def _sample(filename: str, key: str) -> dict:
    return _load(filename)[key]


def _fetch_indicator(filename: str, key: str) -> DataRecordPage:
    sample = _sample(filename, key)
    client = _ReplayClient(sample["requests"])
    page = fetch_us_financial_indicator(client, UsFinancialIndicatorQuery(**sample["query"]))
    assert not client.pending
    return page


def _fetch_report(filename: str, key: str) -> DataRecordPage:
    sample = _sample(filename, key)
    client = _ReplayClient(sample["requests"])
    page = fetch_us_financial_report(client, UsFinancialReportQuery(**sample["query"]))
    assert not client.pending
    return page


def _verify_file_hashes(filename: str) -> None:
    data = _load(filename)
    for key, sample in data.items():
        if key.startswith("_"):
            continue
        for request in sample["requests"]:
            digest = hashlib.sha256(
                json.dumps(request["response"], ensure_ascii=False, separators=(",", ":")).encode(
                    "utf-8"
                )
            ).hexdigest()
            assert digest == request["response_sha256"], (filename, key)


def test_provenance_hashes_for_both_us_financial_fixtures() -> None:
    _verify_file_hashes("us_financial_indicator_live.json")
    _verify_file_hashes("us_financial_report_live.json")
    for filename in (
        "us_financial_indicator_live.json",
        "us_financial_report_live.json",
    ):
        provenance = _load(filename)["_provenance"]
        assert provenance["transport"] == "emshare HttpClient"
        assert provenance["capture_tool"] == "tools/capture_p3_batch4_us_financial.py"
        assert "captured live" in provenance["sample_rule"]


def test_indicator_annual_tsla_profile_and_values() -> None:
    page = _fetch_indicator("us_financial_indicator_live.json", "annual")
    assert page.fields == US_INDICATOR_FIELDS
    assert len(page.fields) == 60
    assert page.total == 20 and len(page.items) == 20
    first = page.items[0].as_dict()
    assert first["secucode"] == "TSLA.O"
    assert first["code"] == "TSLA"
    assert first["name"] == "特斯拉"
    assert first["accounting_standard"] == "美国会计准则"
    assert first["accounting_standard_code"] is None
    assert first["notice_date"] == "2026-01-29"
    assert first["start_date"] == "2025-01-01"
    assert first["report_date"] == "2025-12-31"
    assert first["std_report_date"] == "2025-12-31"
    assert first["fiscal_year"] == "12-31"
    assert first["currency"] == "美元" and first["currency_code"] == "USD"
    assert first["date_type"] == "年报" and first["date_type_code"] == "001"
    assert first["report_type"] == "2025/FY"
    assert first["report_data_type"] == "2025年 年报"
    assert first["orgtype"] == "一般企业"
    assert first["operate_income"] == pytest.approx(94_827_000_000.0)
    assert first["operate_income_yoy"] == pytest.approx(-2.9306991504)
    assert first["gross_profit"] == pytest.approx(17_094_000_000.0)
    assert first["gross_profit_ratio"] == pytest.approx(18.0265114366)
    assert first["net_profit_ratio"] == pytest.approx(4.0652978582)
    assert first["parent_holder_netprofit"] == pytest.approx(3_794_000_000.0)
    assert first["parent_holder_netprofit_yoy"] == pytest.approx(-46.4955577493)
    assert first["basic_eps"] == pytest.approx(1.18)
    assert first["basic_eps_yoy"] == pytest.approx(-47.0852017937)
    assert first["diluted_eps"] == pytest.approx(1.08)
    assert first["roe_avg"] == pytest.approx(4.8939051919)
    assert first["roe_avg_yoy"] == pytest.approx(-53.2256263543)
    assert first["roa"] == pytest.approx(2.9198540843)
    assert first["equity_ratio"] == pytest.approx(66.3018162071)
    assert first["current_ratio"] == pytest.approx(2.164406886549)
    assert first["speed_ratio"] == pytest.approx(1.773664627609)
    assert first["ocf_liqdebt"] == pytest.approx(0.464999684682)
    assert first["debt_asset_ratio"] == pytest.approx(39.8683656735)
    # 普通企业分支没有保险专属指标
    for field in (
        "total_income",
        "total_income_yoy",
        "premium_income",
        "payout_ratio",
        "capital_ratio",
        "roe",
        "roe_yoy",
        "debt_ratio",
        "debt_ratio_yoy",
    ):
        assert first[field] is None


@pytest.mark.parametrize(
    ("key", "total", "date_type_code", "report_label"),
    [
        ("single", 72, {"003", "006", "007", "008"}, "单季报"),
        ("cumulative", 37, {"002", "004"}, "累计季报"),
    ],
)
def test_indicator_other_datasets_full_pages(
    key: str, total: int, date_type_code: set[str], report_label: str
) -> None:
    page = _fetch_indicator("us_financial_indicator_live.json", key)
    assert page.total == total and len(page.items) == total
    assert {item.as_dict()["date_type_code"] for item in page.items} <= date_type_code
    assert {item.as_dict()["date_type"] for item in page.items} == {report_label}
    assert len({item.as_dict()["report_date"] for item in page.items}) == len(
        {item.as_dict()["report_date"] for item in page.items}
    )


def test_indicator_underscore_ticker_uses_insurance_branch_union() -> None:
    page = _fetch_indicator("us_financial_indicator_live.json", "brk_a_annual")
    assert page.total == 22 and len(page.items) == 22
    assert page.fields == US_INDICATOR_FIELDS
    first = page.items[0].as_dict()
    assert first["secucode"] == "BRK_A.N"
    assert first["code"] == "BRK_A"
    assert first["name"] == "伯克希尔哈撒韦-A"
    assert first["accounting_standard"] == "美国会计准则"
    assert first["accounting_standard_code"] == "005"
    assert first["fiscal_year"] == "12-31"
    assert first["currency"] == "美元" and first["currency_code"] == "USD"
    assert first["orgtype"] == "保险"
    assert first["total_income"] == pytest.approx(410_522_000_000.0)
    assert first["total_income_yoy"] == pytest.approx(-3.2317222652)
    assert first["premium_income"] == pytest.approx(88_902_000_000.0)
    assert first["premium_income_yoy"] == pytest.approx(0.7308202182)
    assert first["parent_holder_netprofit"] == pytest.approx(66_968_000_000.0)
    assert first["basic_eps"] == pytest.approx(46_563.0)
    assert first["diluted_eps"] is None
    assert first["payout_ratio"] == pytest.approx(1.184365133288)
    assert first["capital_ratio"] == pytest.approx(0.345548949373)
    assert first["roe"] == pytest.approx(9.7993323027)
    assert first["roe_yoy"] == pytest.approx(-33.3475281855)
    assert first["debt_ratio"] == pytest.approx(41.112982091)
    assert first["debt_ratio_yoy"] == pytest.approx(-5.5415512377)
    assert first["roa"] == pytest.approx(5.6369018083)
    assert first["equity_ratio"] == pytest.approx(69.816716062)
    # 保险分支没有普通企业专属指标
    for field in (
        "operate_income",
        "gross_profit",
        "gross_profit_ratio",
        "net_profit_ratio",
        "roe_avg",
        "current_ratio",
        "speed_ratio",
        "ocf_liqdebt",
        "debt_asset_ratio",
    ):
        assert first[field] is None


@pytest.mark.parametrize(
    ("dataset", "total", "first_report", "first_report_type", "first_amount", "last_report"),
    [
        ("balance_annual", 639, "2025/FY", "年报", 16_513_000_000.0, "2007/FY"),
        ("balance_single", 537, "2026/Q1", "一季报", 44_743_000_000.0, "2010/Q1"),
        ("balance_cumulative", 1125, "2026/Q9", "三季报", 17_853_000_000.0, "2009/Q9"),
        ("income_annual", 525, "2025/FY", "年报", 94_827_000_000.0, "2006/FY"),
        ("income_single", 1846, "2026/Q3", "单季报", 28_046_000_000.0, "2009/Q1"),
        ("income_cumulative", 982, "2026/Q9", "累计季报", 78_669_000_000.0, "2008/Q9"),
        ("cashflow_annual", 623, "2025/FY", "年报", 3_855_000_000.0, "2006/FY"),
        ("cashflow_single", 1702, "2026/Q3", "单季报", 804_000_000.0, "2008/Q4"),
        ("cashflow_cumulative", 1049, "2026/Q9", "累计季报", 2_423_000_000.0, "2008/Q9"),
    ],
)
def test_report_all_nine_datasets_full_pagination(
    dataset: str,
    total: int,
    first_report: str,
    first_report_type: str,
    first_amount: float,
    last_report: str,
) -> None:
    page = _fetch_report("us_financial_report_live.json", dataset)
    assert page.fields == US_REPORT_FIELDS
    assert page.total == total and len(page.items) == total
    first = page.items[0].as_dict()
    assert first == {
        "secucode": "TSLA.O",
        "code": "TSLA",
        "name": "特斯拉",
        "report_date": {
            "balance_annual": "2025-12-31",
            "balance_single": "2026-03-31",
            "balance_cumulative": "2026-09-30",
            "income_annual": "2025-12-31",
            "income_single": "2026-09-30",
            "income_cumulative": "2026-09-30",
            "cashflow_annual": "2025-12-31",
            "cashflow_single": "2026-09-30",
            "cashflow_cumulative": "2026-09-30",
        }[dataset],
        "report_type": first_report_type,
        "report": first_report,
        "std_item_code": ("004001001" if dataset.startswith(("balance", "income")) else "001001"),
        "amount": pytest.approx(first_amount),
        "item_name": (
            "现金及现金等价物"
            if dataset.startswith("balance")
            else ("主营收入" if dataset.startswith("income") else "净利润")
        ),
    }
    assert page.items[-1].as_dict()["report"] == last_report
    identities = {
        (
            item.as_dict()["report_date"],
            item.as_dict()["std_item_code"],
        )
        for item in page.items
    }
    assert len(identities) == total


@pytest.mark.parametrize("code", ["BRK.A", "brk.a", "A.B.C"])
def test_financial_ticker_rejects_dot_forms(code: str) -> None:
    with pytest.raises(ValueError, match="点号"):
        validate_us_ticker(code)


@pytest.mark.parametrize("code", ["", "   ", None, "TSLA-1", "BRK A"])
def test_financial_ticker_rejects_invalid_shape(code: object) -> None:
    with pytest.raises(ValueError, match="美股代码"):
        validate_us_ticker(code)


def test_financial_query_validation_uppercases_ticker_and_rejects_bad_dataset() -> None:
    assert validate_us_ticker("brk_a") == "BRK_A"
    assert validate_us_ticker(" tsla ") == "TSLA"
    with pytest.raises(ValueError, match="未知美股财务指标数据集"):
        fetch_us_financial_indicator(_StaticClient([]), UsFinancialIndicatorQuery(dataset="bad"))
    with pytest.raises(ValueError, match="未知美股三表数据集"):
        fetch_us_financial_report(_StaticClient([]), UsFinancialReportQuery(dataset="bad"))
    with pytest.raises(ValueError, match="点号"):
        fetch_us_financial_indicator(_StaticClient([]), UsFinancialIndicatorQuery(code="BRK.A"))
    with pytest.raises(ValueError, match="点号"):
        fetch_us_financial_report(_StaticClient([]), UsFinancialReportQuery(code="BRK.A"))


def test_profile_missing_raises_security_not_found_and_bad_secucode() -> None:
    empty = {
        "code": 0,
        "success": True,
        "result": {"count": 0, "pages": 0, "data": []},
    }
    with pytest.raises(SecurityNotFoundError, match="未找到美股证券资料"):
        resolve_us_secucode(_StaticClient([empty]), "NO_SUCH")
    missing_code = {
        "code": 0,
        "success": True,
        "result": {
            "count": 1,
            "pages": 1,
            "data": [{"SECURITY_CODE": "BAD"}],
        },
    }
    with pytest.raises(InvalidContentError, match="SECUCODE"):
        resolve_us_secucode(_StaticClient([missing_code]), "BAD")


def test_datacenter_full_paging_rejects_total_drift_page_len_and_duplicate_identity() -> None:
    def page(total: int, pages: int, rows: list[list[object]]) -> dict:
        keys = ("SECUCODE", "DATE_TYPE_CODE", "REPORT_DATE", "STD_ITEM_CODE", "AMOUNT")
        return {
            "code": 0,
            "success": True,
            "result": {
                "count": total,
                "pages": pages,
                "data": [dict(zip(keys, row, strict=True)) for row in rows],
            },
        }

    row_a = ["000001.SZ", "001", "2025-12-31", "001", 10.0]
    row_b = ["000001.SZ", "001", "2024-12-31", "001", 20.0]
    row_c = ["000001.SZ", "001", "2023-12-31", "001", 30.0]

    def request() -> DatacenterRequest[DataRecord]:
        return DatacenterRequest(
            report="RPT_TEST",
            columns=("SECUCODE", "DATE_TYPE_CODE", "REPORT_DATE", "STD_ITEM_CODE", "AMOUNT"),
            mapper=lambda row: DataRecord(
                ("secucode", "report_date", "std_item_code", "amount"),
                (
                    row.get("SECUCODE"),
                    row.get("REPORT_DATE"),
                    row.get("STD_ITEM_CODE"),
                    row.get("AMOUNT"),
                ),
            ),
            result_fields=("secucode", "report_date", "std_item_code", "amount"),
            identity_columns=("SECUCODE", "DATE_TYPE_CODE", "REPORT_DATE", "STD_ITEM_CODE"),
            page_size=2,
            host="https://datacenter.example",
            path="/api/data/v1/get",
        )

    ok = fetch_us_datacenter_records(
        _StaticClient([page(3, 2, [row_a, row_b]), page(3, 2, [row_c])]), request()
    )
    assert ok.total == 3 and len(ok.items) == 3
    assert ok.items[2].as_dict()["amount"] == 30.0

    # 第二页总数漂移
    with pytest.raises(IncompleteReportError) as exc:
        fetch_us_datacenter_records(
            _StaticClient([page(3, 2, [row_a, row_b]), page(4, 2, [row_c])]),
            request(),
        )
    assert exc.value.partial.total == 3 and len(exc.value.partial.items) == 2

    # 第二页页长不足
    with pytest.raises(IncompleteReportError, match="条数"):
        fetch_us_datacenter_records(
            _StaticClient([page(3, 2, [row_a, row_b]), page(3, 2, [])]), request()
        )

    # 身份重复
    with pytest.raises(IncompleteReportError, match="身份重复"):
        fetch_us_datacenter_records(
            _StaticClient([page(2, 1, [row_a, row_a])]),
            request(),
        )


def test_financial_dataframes_columns_custom_empty_public_and_error(monkeypatch) -> None:
    indicator_sample = _sample("us_financial_indicator_live.json", "annual")
    indicator_page = _fetch_indicator("us_financial_indicator_live.json", "annual")
    indicator_columns = [
        dataframe.US_FINANCIAL_INDICATOR_COLUMNS_ZH[field] for field in US_INDICATOR_FIELDS
    ]
    ind_df = dataframe.to_us_financial_indicator_dataframe(indicator_page, "annual")
    assert list(ind_df.columns) == indicator_columns
    assert len(ind_df.columns) == 60
    assert ind_df.columns.is_unique
    assert ind_df.iloc[0]["证券代码（SECUCODE）"] == "TSLA.O"
    assert ind_df.iloc[0]["营业总收入（美元）"] == pytest.approx(94_827_000_000.0)
    assert ind_df.iloc[0]["净资产收益率（%）"] is None
    renamed = dataframe.to_us_financial_indicator_dataframe(
        indicator_page, "annual", {"roe_avg": "ROE"}
    )
    assert renamed.columns[indicator_columns.index("平均净资产收益率（%）")] == "ROE"
    empty_ind = dataframe.to_us_financial_indicator_dataframe(
        DataRecordPage(US_INDICATOR_FIELDS, 0, ()), "annual"
    )
    assert empty_ind.empty and list(empty_ind.columns) == indicator_columns
    with pytest.raises(ValueError, match="列名冲突"):
        dataframe.to_us_financial_indicator_dataframe(
            indicator_page, "annual", {"roe_avg": indicator_columns[0]}
        )
    with pytest.raises(ValueError, match="未知美股财务指标数据集"):
        dataframe.to_us_financial_indicator_dataframe(indicator_page, "bad")

    report_sample = _sample("us_financial_report_live.json", "balance_annual")
    report_page = _fetch_report("us_financial_report_live.json", "balance_annual")
    report_columns = list(dataframe.US_FINANCIAL_REPORT_COLUMNS_ZH.values())
    rep_df = dataframe.to_us_financial_report_dataframe(report_page, "balance_annual")
    assert list(rep_df.columns) == report_columns
    assert rep_df.iloc[0]["证券代码（SECUCODE）"] == "TSLA.O"
    assert rep_df.iloc[0]["报告期"] == "2025-12-31"
    assert rep_df.iloc[0]["金额（报表币种）"] == pytest.approx(16_513_000_000.0)
    empty_rep = dataframe.to_us_financial_report_dataframe(
        DataRecordPage(US_REPORT_FIELDS, 0, ()), "balance_annual"
    )
    assert empty_rep.empty and list(empty_rep.columns) == report_columns
    with pytest.raises(ValueError, match="列名冲突"):
        dataframe.to_us_financial_report_dataframe(
            report_page, "balance_annual", {"amount": report_columns[0]}
        )
    with pytest.raises(ValueError, match="未知美股三表数据集"):
        dataframe.to_us_financial_report_dataframe(report_page, "bad")

    monkeypatch.setattr(
        market_data,
        "_build_client",
        lambda _settings: _ReplayClient(list(indicator_sample["requests"])),
    )
    public_ind = em.us_financial_indicator_em(
        UsFinancialIndicatorQuery(code="TSLA", dataset="annual"), Settings()
    )
    assert public_ind.total == 20
    assert len(public_ind.fields) == 60
    assert (
        list(
            em.df_us_financial_indicator_em(
                UsFinancialIndicatorQuery(code="TSLA", dataset="annual"), Settings()
            ).columns
        )
        == indicator_columns
    )
    monkeypatch.setattr(
        market_data,
        "_build_client",
        lambda _settings: _ReplayClient(list(report_sample["requests"])),
    )
    public_rep = em.us_financial_report_em(
        UsFinancialReportQuery(code="TSLA", dataset="balance_annual"), Settings()
    )
    assert public_rep.total == 639
    assert (
        list(
            em.df_us_financial_report_em(
                UsFinancialReportQuery(code="TSLA", dataset="balance_annual"), Settings()
            ).columns
        )
        == report_columns
    )


def test_us_datacenter_rejects_bad_page_metadata_and_zero_total_rows() -> None:
    from em.channels.eastmoney.us_market.us_datacenter import (
        fetch_us_datacenter_records,
    )

    def page(total: int, pages: int, rows: list[list[object]]) -> dict:
        keys = ("SECUCODE", "DATE_TYPE_CODE", "REPORT_DATE", "STD_ITEM_CODE", "AMOUNT")
        return {
            "code": 0,
            "success": True,
            "result": {
                "count": total,
                "pages": pages,
                "data": [dict(zip(keys, row, strict=True)) for row in rows],
            },
        }

    row_a = ["000001.SZ", "001", "2025-12-31", "001", 10.0]
    req = DatacenterRequest(
        report="RPT_TEST",
        columns=("SECUCODE", "DATE_TYPE_CODE", "REPORT_DATE", "STD_ITEM_CODE", "AMOUNT"),
        mapper=lambda row: DataRecord(
            ("secucode", "report_date"), (row.get("SECUCODE"), row.get("REPORT_DATE"))
        ),
        result_fields=("secucode", "report_date"),
        identity_columns=("SECUCODE", "DATE_TYPE_CODE", "REPORT_DATE", "STD_ITEM_CODE"),
        page_size=2,
    )
    with pytest.raises(IncompleteReportError, match="页数"):
        fetch_us_datacenter_records(_StaticClient([page(2, 5, [row_a, row_a])]), req)
    with pytest.raises(IncompleteReportError, match="total=0"):
        fetch_us_datacenter_records(_StaticClient([page(0, 0, [row_a])]), req)
