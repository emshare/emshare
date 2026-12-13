"""发行与公司事件接口的请求构造与参数校验。"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from em.application import reports
from em.channels.eastmoney.ashare_company_events.stock_company_event import (
    stock_company_event_em as company_event_module,
)
from em.channels.eastmoney.ashare_company_events.stock_company_event.stock_company_event_em import (
    stock_company_event_request,
)
from em.channels.eastmoney.ashare_issuance.stock_issuance.stock_issuance_em import (
    APPLY_BJ_FIELDS,
    APPLY_FIELDS,
    ApplyMergeRequest,
    merge_apply_pages,
    stock_issuance_request,
)
from em.channels.eastmoney.datacenter import to_report_chunk
from em.domain.models import DataRecord, DataRecordPage
from em.domain.queries import StockCompanyEventQuery, StockIssuanceQuery

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/stock_issuance_events.json"


def test_apply_routes_shanghai_and_beijing_to_different_reports() -> None:
    sh = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="sh"))
    assert sh.report == "RPTA_APP_IPOAPPLY"
    assert 'TRADE_MARKET_CODE in ("069001001001","069001001003","069001001006")' in sh.filter
    assert sh.identity_columns == ("SECURITY_CODE",)

    bj = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="bj"))
    assert bj.report == "RPT_NEEQ_ISSUEINFO_LIST"
    assert bj.identity_columns == ("SECURITY_CODE",)
    assert tuple(bj.result_fields) == tuple(column.field for column in APPLY_BJ_FIELDS)


def test_apply_bj_keeps_same_output_fields_as_main_report() -> None:
    main = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="all"))
    bj = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="bj"))
    assert main.result_fields == bj.result_fields
    assert "ipo_yield" in main.result_fields
    assert tuple(column.field for column in APPLY_FIELDS) == main.result_fields


def test_apply_covers_offer_and_subscription_fields() -> None:
    """申购覆盖上市/发行、网上与网下申购、首日表现与北交所资金指标；两报表同序。"""
    fields = tuple(column.field for column in APPLY_FIELDS)
    assert len(fields) == 52
    assert fields[:9] == (
        "code",
        "name",
        "market",
        "apply_code",
        "apply_date",
        "result_date",
        "ballot_num_date",
        "ballot_pay_date",
        "listing_date",
    )
    assert {
        "issue_shares",
        "online_apply_upper",
        "top_apply_market_cap",
        "issue_pe",
        "online_valid_shares",
        "online_valid_accounts",
        "online_oversubscribe",
        "offline_lottery_rate",
        "offline_valid_shares",
        "offline_valid_accounts",
        "offline_oversubscribe",
        "inquiry_multiple",
        "offline_quote_count",
        "first_day_open_premium_pct",
        "first_day_high_change_pct",
        "first_day_average_price",
        "profit_per_lot",
        "apply_fund_upper",
        "apply_fund_100",
        "profit_per_100_shares",
        "annualized_return_pct",
        "apply_fund",
        "apply_account_count",
        "fund_lock_days",
        "raise_funds",
        "ballot_num",
        "online_apply_lower",
        "recommend_org",
        "industry_name",
        "industry_code",
        "open_price",
        "amplitude",
    } <= set(fields)
    assert tuple(column.field for column in APPLY_BJ_FIELDS) == fields


@pytest.mark.parametrize(
    ("case", "share_field", "wan_units"),
    [
        ("issuance_apply", "ISSUE_NUM", True),
        ("issuance_apply_bj", "EXPECT_ISSUE_NUM", False),
    ],
)
def test_apply_normalizes_units_from_real_response(
    case: str, share_field: str, wan_units: bool
) -> None:
    """沪深发行总数为万股、顶格市值为万元；北交所同名列已是股，不能重复放大。"""
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))[case]
    request = replace(stock_issuance_request(StockIssuanceQuery(**sample["query"])), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    raw_rows = sample["response"]["result"]["data"]
    factor = 10_000 if wan_units else 1
    scaled = {"issue_shares": share_field}
    plain = {
        "online_apply_upper": "ONLINE_APPLY_UPPER" if wan_units else "APPLY_NUM_UPPER",
        "issue_pe": "AFTER_ISSUE_PE" if wan_units else "ISSUE_PE_RATIO",
        "latest_price": "LATELY_PRICE" if wan_units else "NEWEST_PRICE",
        "inquiry_multiple": "INITIAL_MULTIPLE",
        "first_day_average_price": "LD_AVERAGE_PRICE" if wan_units else "AVERAGE_PRICE",
    }
    if wan_units:
        scaled.update(
            {
                "top_apply_market_cap": "TOP_APPLY_MARKETCAP",
                "online_valid_shares": "ONLINE_VA_SHARES",
                "offline_valid_shares": "OFFLINE_VATS",
            }
        )
        plain.update(
            {
                "online_valid_accounts": "ONLINE_VA_NUM",
                "offline_quote_count": "OFFLINE_EP_OBJECT",
                "profit_per_lot": "PROFIT",
                "first_day_high_change_pct": "LD_HIGH_CHANG",
            }
        )
    else:
        plain.update(
            {
                "apply_fund_upper": "APPLY_AMT_UPPER",
                "apply_fund_100": "APPLY_AMT_100",
                "profit_per_100_shares": "PER_SHARES_INCOME",
                "annualized_return_pct": "CAPTURE_PROFIT",
                "apply_fund": "VA_AMT",
                "apply_account_count": "ORG_VAN",
                "fund_lock_days": "TAKE_UP_TIME",
            }
        )
    for item, row in zip(chunk.items, raw_rows, strict=True):
        record = item.as_dict()
        for field, source in scaled.items():
            value = row[source]
            assert record[field] == (None if value is None else pytest.approx(value * factor))
        for field, source in plain.items():
            value = row[source]
            assert record[field] == (None if value is None else pytest.approx(value))
        listing = row["LISTING_DATE" if wan_units else "SELECT_LISTING_DATE"]
        assert record["listing_date"] == (None if listing is None else listing[:10])
        if not wan_units:
            for field in (
                "top_apply_market_cap",
                "online_valid_shares",
                "offline_valid_shares",
                "offline_lottery_rate",
                "online_valid_accounts",
                "offline_quote_count",
                "ipo_yield",
                "profit_per_lot",
                "first_day_high_change_pct",
            ):
                assert record[field] is None


def test_apply_bj_funding_metrics_match_real_values() -> None:
    """北交所资金申购指标可用原始列复算：顶格资金、稳获百股资金、每百股获利与年化收益。"""
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))["issuance_apply_bj"]
    request = replace(stock_issuance_request(StockIssuanceQuery(**sample["query"])), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    raw_rows = sample["response"]["result"]["data"]
    checked = 0
    for item, row in zip(chunk.items, raw_rows, strict=True):
        record = item.as_dict()
        issue_price = row["ISSUE_PRICE"]
        assert record["apply_fund_upper"] == pytest.approx(
            row["APPLY_NUM_UPPER"] * issue_price, rel=1e-9
        )
        assert record["apply_fund"] == pytest.approx(
            row["ONLINE_ISSUE_NUM"] / (row["ONLINE_ISSUE_LWR"] / 100) * issue_price, rel=1e-3
        )
        assert record["apply_fund_100"] == pytest.approx(
            100 / (row["ONLINE_ISSUE_LWR"] / 100) * issue_price, rel=1e-3
        )
        if row["PER_SHARES_INCOME"] is None:
            continue
        checked += 1
        assert record["profit_per_100_shares"] == pytest.approx(
            (row["AVERAGE_PRICE"] - issue_price) * 100, rel=1e-6
        )
        assert record["annualized_return_pct"] == pytest.approx(
            row["PER_SHARES_INCOME"] / row["APPLY_AMT_100"] * 365 / row["TAKE_UP_TIME"] * 100,
            rel=1e-4,
        )
    assert checked >= 1


def test_apply_bj_first_day_close_change_uses_close_column() -> None:
    """北交所报表的 LD_CLOSE_CHANGE 是均价涨幅，首日收盘涨跌幅应取 FRIST_CLOSE_CHANGE。

    实测 920113：FRIST_CLOSE_CHANGE=35.5166（与沪深报表 LD_CLOSE_CHANGE 一致），
    而北交所报表的 LD_CLOSE_CHANGE=46.6021 是首日均价 47.675 相对发行价 32.52 的涨幅；
    未上市（920097）上游以 -100 占位，应映射为 None。
    """
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))["issuance_apply_bj"]
    request = replace(stock_issuance_request(StockIssuanceQuery(**sample["query"])), page_size=2)
    chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
    by_code = {item.as_dict()["code"]: item.as_dict() for item in chunk.items}
    assert by_code["920113"]["first_day_close_change_pct"] == pytest.approx(35.516605166052)
    assert by_code["920097"]["first_day_close_change_pct"] is None


def test_apply_all_includes_bj_rows_with_share_unit() -> None:
    """沪深报表 all 范围含北交所行：其网上有效申购股数上游为股，不能再按万股放大。

    真实值：920097（2026-12-09 申购）ONLINE_VA_SHARES=102957318400，与冻结资金
    VA_AMT 1388894225216 ÷ 发行价 13.49 一致；301639 的 6995571.3 才是万股。
    """
    request = stock_issuance_request(StockIssuanceQuery(dataset="apply"))

    def record(**values: object) -> dict[str, object]:
        row: dict[str, object] = dict.fromkeys(request.columns, None)
        row.update(values)
        return request.mapper(row).as_dict()  # type: ignore[arg-type]

    bj = record(
        SECURITY_CODE="920097", SECURITY_NAME_ABBR="泓毅股份", ONLINE_VA_SHARES=102_957_318_400
    )
    assert bj["market"] == "bj"
    assert bj["online_valid_shares"] == 102_957_318_400

    sz = record(SECURITY_CODE="301639", SECURITY_NAME_ABBR="优邦科技", ONLINE_VA_SHARES=6_995_571.3)
    assert sz["market"] == "sz"
    assert sz["online_valid_shares"] == pytest.approx(69_955_713_000)


def _apply_page(
    fields: tuple[str, ...], total: int, rows: list[dict[str, object]]
) -> DataRecordPage:
    items = tuple(DataRecord(fields, tuple(row.get(field) for field in fields)) for row in rows)
    return DataRecordPage(fields, total, items)


def test_apply_all_request_carries_bj_report() -> None:
    """apply 的 all/bj 都是复合请求：沪深报表与北交所报表互相补齐字段。"""
    request = stock_issuance_request(StockIssuanceQuery(dataset="apply"))
    assert isinstance(request, ApplyMergeRequest)
    assert request.primary.report == "RPTA_APP_IPOAPPLY"
    assert request.secondary.report == "RPT_NEEQ_ISSUEINFO_LIST"
    assert request.primary_is_bj is False
    assert request.result_fields == request.secondary.result_fields
    assert request.params()["reportName"] == "RPTA_APP_IPOAPPLY"

    bj = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="bj"))
    assert isinstance(bj, ApplyMergeRequest)
    assert bj.primary.report == "RPT_NEEQ_ISSUEINFO_LIST"
    assert bj.secondary.report == "RPTA_APP_IPOAPPLY"
    assert bj.primary_is_bj is True
    assert bj.secondary.filter == "(APPLY_DATE>'2010-01-01')(TRADE_MARKET_CODE=\"069001017\")"


def test_review_identity_includes_review_date() -> None:
    """同一机构可能多次上会，身份需包含上会日期与证券代码。"""
    request = stock_issuance_request(StockIssuanceQuery(dataset="review"))
    assert request.identity_columns == ("SECURITY_CODE", "ORG_CODE", "REVIEW_DATE")


def test_merge_apply_pages_unions_bj_and_sh_fields() -> None:
    """北交所资金指标取北交所，沪深独有的网上有效申购/首日开盘溢价由沪深补。"""
    fields = tuple(column.field for column in APPLY_FIELDS)
    primary = _apply_page(
        fields,
        3,
        [
            {"code": "688815", "market": "sh", "apply_date": "2026-12-10"},
            {
                "code": "920097",
                "market": "bj",
                "apply_date": "2026-12-09",
                "online_valid_shares": 102_957_318_400,
                "online_valid_accounts": 475_910,
                "first_day_open_premium_pct": -9.547738693467,
                "top_apply_market_cap": 30_871_865.0,
            },
            {"code": "301639", "market": "sz", "apply_date": "2026-12-08"},
        ],
    )
    secondary = _apply_page(
        fields,
        1,
        [
            {
                "code": "920097",
                "market": "bj",
                "apply_date": "2026-12-09",
                "apply_fund_upper": 30_871_865.0,
                "apply_fund": 1_388_894_225_216.0,
                "fund_lock_days": 3,
            }
        ],
    )
    merged = merge_apply_pages(primary, secondary, primary_is_bj=False)
    assert merged.total == 3
    assert [item.values[merged.fields.index("code")] for item in merged.items] == [
        "688815",
        "920097",
        "301639",
    ]
    bj = merged.items[1].as_dict()
    assert bj["apply_fund_upper"] == 30_871_865.0
    assert bj["apply_fund"] == 1_388_894_225_216.0
    assert bj["fund_lock_days"] == 3
    assert bj["online_valid_shares"] == 102_957_318_400
    assert bj["online_valid_accounts"] == 475_910
    assert bj["first_day_open_premium_pct"] == pytest.approx(-9.547738693467)
    # 沪深报表的 TOP_APPLY_MARKETCAP 在北交所行是顶格资金，不补到需配市值字段。
    assert bj["top_apply_market_cap"] is None


def test_merge_apply_nulls_top_market_cap_for_sh_only_bj_row() -> None:
    """北交所报表缺行时，沪深报表的北交所行也不能把顶格资金当需配市值输出。"""
    fields = tuple(column.field for column in APPLY_FIELDS)
    primary = _apply_page(
        fields,
        1,
        [
            {
                "code": "920097",
                "market": "bj",
                "apply_date": "2026-12-09",
                "top_apply_market_cap": 30_871_865.0,
            }
        ],
    )
    secondary = _apply_page(
        fields,
        1,
        [{"code": "920113", "market": "bj", "apply_date": "2026-12-02"}],
    )
    merged = merge_apply_pages(primary, secondary, primary_is_bj=False)
    row = next(item.as_dict() for item in merged.items if item.as_dict()["code"] == "920097")
    assert row["top_apply_market_cap"] is None


def test_merge_apply_pages_appends_rows_missing_from_primary() -> None:
    """次级报表独有的代码也要按申购日、代码降序插回结果并同步 total。"""
    fields = tuple(column.field for column in APPLY_FIELDS)
    primary = _apply_page(
        fields,
        2,
        [
            {"code": "688815", "market": "sh", "apply_date": "2026-12-10"},
            {"code": "688816", "market": "sh", "apply_date": "2026-12-08"},
        ],
    )
    secondary = _apply_page(
        fields,
        2,
        [
            {
                "code": "920113",
                "market": "bj",
                "apply_date": "2026-12-11",
                "apply_fund": 1.0,
            },
            {
                "code": "920114",
                "market": "bj",
                "apply_date": "2026-12-09",
                "apply_fund": 2.0,
            },
        ],
    )
    merged = merge_apply_pages(primary, secondary, primary_is_bj=False)
    assert merged.total == 4
    assert [item.as_dict()["code"] for item in merged.items] == [
        "920113",
        "688815",
        "920114",
        "688816",
    ]


def test_fetch_apply_all_merges_both_reports(monkeypatch: pytest.MonkeyPatch) -> None:
    """fetch_data_records 对复合请求分别取两张报表并按字段并集合并。"""
    fields = tuple(column.field for column in APPLY_FIELDS)
    primary = _apply_page(
        fields,
        2,
        [
            {"code": "688815", "apply_date": "2026-12-10"},
            {
                "code": "920097",
                "apply_date": "2026-12-09",
                "online_valid_shares": 102_957_318_400,
            },
        ],
    )
    secondary = _apply_page(
        fields,
        1,
        [{"code": "920097", "apply_date": "2026-12-09", "apply_fund_upper": 30_871_865.0}],
    )
    request = stock_issuance_request(StockIssuanceQuery(dataset="apply"))
    assert isinstance(request, ApplyMergeRequest)

    def fetch(_client: object, sub_request: object) -> DataRecordPage:
        return primary if getattr(sub_request, "report", "") == "RPTA_APP_IPOAPPLY" else secondary

    monkeypatch.setattr(reports, "fetch_report", fetch)
    page = reports.fetch_data_records(object(), request)  # type: ignore[arg-type]
    record = page.items[1].as_dict()
    assert record["apply_fund_upper"] == 30_871_865.0
    assert record["online_valid_shares"] == 102_957_318_400


def test_apply_bj_merges_sh_side_fields() -> None:
    """北交所分支用沪深报表的北交所子集补齐首日开盘溢价与网上有效申购字段。"""
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))["issuance_apply_bj"]
    request = stock_issuance_request(StockIssuanceQuery(**sample["query"]))
    assert isinstance(request, ApplyMergeRequest)
    primary = replace(request.primary, page_size=2)
    secondary = replace(request.secondary, page_size=2)
    primary_chunk = to_report_chunk(sample["response"], primary.mapper, primary.identity_columns)
    merge = sample["merge"]
    secondary_chunk = to_report_chunk(
        merge["response"], secondary.mapper, secondary.identity_columns
    )
    merged = merge_apply_pages(
        DataRecordPage(primary.result_fields, primary_chunk.total, primary_chunk.items),
        DataRecordPage(secondary.result_fields, secondary_chunk.total, secondary_chunk.items),
        primary_is_bj=True,
    )
    row = next(item.as_dict() for item in merged.items if item.as_dict()["code"] == "920113")
    assert row["apply_fund_upper"] == 13_821_000
    assert row["first_day_open_premium_pct"] == pytest.approx(45.879458794588)
    assert row["online_valid_shares"] == 31_516_176_100
    assert row["online_valid_accounts"] == 454_056
    assert row["online_oversubscribe"] == pytest.approx(3707.78542)
    assert row["online_apply_lower"] == 100
    assert row["amplitude"] == pytest.approx(18.7577)
    assert row["top_apply_market_cap"] is None


def test_issuance_added_fields_have_real_values() -> None:
    """补齐的 declare / review / allotment / seasoned_issue 字段取真实上游值。"""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    cases = (
        ("issuance_declare", "A26125", "info_code", "AN202606301826611809"),
        ("issuance_review", "A26161", "shares_before", 85_432_042),
        ("issuance_allotment", "300176", "org_code", "10157982"),
        ("issuance_seasoned_issue", "600529", "lockin_period", "3年"),
    )
    for key, code, field, expected in cases:
        sample = data[key]
        request = replace(
            stock_issuance_request(StockIssuanceQuery(**sample["query"])), page_size=2
        )
        assert not isinstance(request, ApplyMergeRequest)
        chunk = to_report_chunk(sample["response"], request.mapper, request.identity_columns)
        row = next(item.as_dict() for item in chunk.items if item.as_dict()["code"] == code)
        assert row[field] == expected


def test_calendar_and_qualified_added_fields() -> None:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    calendar = data["event_calendar"]
    request = replace(
        stock_company_event_request(StockCompanyEventQuery(**calendar["query"])), page_size=2
    )
    chunk = to_report_chunk(calendar["response"], request.mapper, request.identity_columns)
    row = next(item.as_dict() for item in chunk.items if item.as_dict()["code"] == "000032")
    assert row["event_code"] == "01"

    qualified = data["issuance_qualified"]
    request = replace(stock_issuance_request(StockIssuanceQuery(**qualified["query"])), page_size=2)
    chunk = to_report_chunk(qualified["response"], request.mapper, request.identity_columns)
    row = next(item.as_dict() for item in chunk.items if item.as_dict()["code"] == "875295")
    assert (row["area"], row["listing_state"], row["is_margin_target"]) == ("510000", "0", "0")


def test_apply_added_sh_fields_have_real_values() -> None:
    """apply 沪深报表新增的募集资金、保荐机构、行业等字段取真实值。"""
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))["issuance_apply"]
    request = stock_issuance_request(StockIssuanceQuery(**sample["query"]))
    assert isinstance(request, ApplyMergeRequest)
    primary = replace(request.primary, page_size=2)
    chunk = to_report_chunk(sample["response"], primary.mapper, primary.identity_columns)
    row = next(item.as_dict() for item in chunk.items if item.as_dict()["code"] == "301639")
    assert row["raise_funds"] == pytest.approx(748_800_000)  # 上游 7.488 亿元
    assert row["recommend_org"] == "申万宏源证券承销保荐有限责任公司"
    assert row["industry_name"] == "计算机、通信和其他电子设备制造业"
    assert row["industry_code"] == "39"


def test_review_bj_finance_amount_is_ten_thousand_yuan() -> None:
    """上会信息北交所行拟融资额上游为万元，沪深行为元，统一换算为元。

    真实值：A25156（北交所）FINANCE_AMT_UPPER=25092.18 万元；
    A26161（深交所创业板）FINANCE_AMT_UPPER=568591000 元。
    """
    request = stock_issuance_request(StockIssuanceQuery(dataset="review"))

    def record(**values: object) -> dict[str, object]:
        row: dict[str, object] = dict.fromkeys(request.columns, None)
        row.update(values)
        return request.mapper(row).as_dict()  # type: ignore[arg-type]

    bj = record(
        SECURITY_CODE="A25156",
        SECURITY_NAME_ABBR="华脉泰科",
        TRADE_MARKET="北交所",
        FINANCE_AMT_UPPER=25_092.18,
        ORG_CODE="10500000",
    )
    assert bj["market"] == "北交所"
    assert bj["finance_amount"] == pytest.approx(250_921_800)

    sz = record(
        SECURITY_CODE="A26161",
        SECURITY_NAME_ABBR="柳鑫股份",
        TRADE_MARKET="深交所创业板",
        FINANCE_AMT_UPPER=568_591_000,
        ORG_CODE="10483546",
    )
    assert sz["finance_amount"] == pytest.approx(568_591_000)


def test_unknown_market_falls_back_to_all() -> None:
    request = stock_issuance_request(StockIssuanceQuery(dataset="apply", market="unknown"))
    assert request.filter == "(APPLY_DATE>'2010-01-01')"


def test_register_market_filters() -> None:
    bj = stock_issuance_request(StockIssuanceQuery(dataset="register", market="bj"))
    assert bj.report == "RPT_IPO_INFOALLNEW"
    assert bj.filter == '(PREDICT_LISTING_MARKET="北交所")'
    assert bj.identity_columns == ("SECURITY_CODE",)


def test_allotment_and_seasoned_issue_identity() -> None:
    allotment = stock_issuance_request(StockIssuanceQuery(dataset="allotment"))
    seasoned = stock_issuance_request(StockIssuanceQuery(dataset="seasoned_issue"))
    assert allotment.report == "RPT_IPO_ALLOTMENT"
    assert seasoned.report == "RPT_SEO_DETAIL"
    assert allotment.identity_columns == ("FINANCE_CODE",)
    assert seasoned.identity_columns == ("FINANCE_CODE",)


def test_unknown_issuance_dataset_raises() -> None:
    with pytest.raises(ValueError, match="未知发行数据类型"):
        stock_issuance_request(StockIssuanceQuery(dataset="unknown"))


def test_calendar_without_date_uses_latest_trade_date() -> None:
    request = stock_company_event_request(StockCompanyEventQuery(dataset="calendar"))
    assert request.latest_of == "TRADE_DATE"
    assert request.filter == ""
    assert request.identity_columns == ("SECURITY_CODE", "EVENT_TYPE", "EVENT_CONTENT")


def test_calendar_with_date_filters_that_day() -> None:
    request = stock_company_event_request(
        StockCompanyEventQuery(dataset="calendar", date="20261210")
    )
    assert request.latest_of == ""
    assert "(TRADE_DATE='2026-12-10')" in request.filter


def test_broker_monthly_without_date_uses_latest_end_date() -> None:
    request = stock_company_event_request(StockCompanyEventQuery(dataset="broker_monthly"))
    assert request.report == "RPT_PERFORMANCE"
    assert request.latest_of == "END_DATE"


def test_contract_defaults_to_last_year(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(company_event_module, "beijing_today", lambda: "2026-12-11")
    request = stock_company_event_request(StockCompanyEventQuery(dataset="major_contract"))
    assert "(DIM_RDATE>='2025-12-11')" in request.filter
    assert "(DIM_RDATE<='2026-12-11')" in request.filter


def test_contract_explicit_range() -> None:
    request = stock_company_event_request(
        StockCompanyEventQuery(dataset="major_contract", start_date="20261201", end_date="20261211")
    )
    assert "(DIM_RDATE>='2026-12-01')" in request.filter
    assert "(DIM_RDATE<='2026-12-11')" in request.filter


def test_invalid_date_and_unknown_event_dataset_raise() -> None:
    with pytest.raises(ValueError, match="date"):
        stock_company_event_request(StockCompanyEventQuery(dataset="calendar", date="2026-12-10"))
    with pytest.raises(ValueError, match="未知公司事件类型"):
        stock_company_event_request(StockCompanyEventQuery(dataset="unknown"))
