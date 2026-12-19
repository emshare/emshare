"""港股 F10 数据中心分页/摘要币种审计回归测试。"""

from __future__ import annotations

import json

import pytest

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import Column, text
from em.channels.eastmoney.hk_market.hk_datacenter import (
    f10_record_request,
    fetch_datacenter_records,
    fetch_hk_report_currencies,
)
from em.core.errors import IncompleteReportError, InvalidContentError


class _JsonClient:
    def __init__(self, responses: list[dict]) -> None:
        self._pending = list(responses)

    def get_text(self, url, params, headers, validator=None, read_timeout=None):
        response = self._pending.pop(0)
        body = json.dumps(response, ensure_ascii=False)
        if validator is not None:
            assert validator(body)
        return body


def _summary(
    count: int,
    pages: int,
    rows: list[dict],
) -> dict:
    return {"code": 0, "success": True, "result": {"count": count, "pages": pages, "data": rows}}


def test_currency_summary_paginates_and_normalizes_dates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "DATACENTER_PAGE_SIZE", 2)
    first = _summary(
        3,
        2,
        [
            {"REPORT_LIST": [{"REPORT_DATE": "2025/06/27 00:00:00", "CURRENCY": "人民币"}]},
            {"REPORT_LIST": [{"REPORT_DATE": "2024-12-31", "CURRENCY": "美元"}]},
        ],
    )
    second = _summary(
        3,
        2,
        [{"REPORT_LIST": [{"REPORT_DATE": "2024/06/30", "CURRENCY": "人民币"}]}],
    )
    currencies = fetch_hk_report_currencies(_JsonClient([first, second]), "00700")
    assert currencies == {
        "2025-06-27": "人民币",
        "2024-12-31": "美元",
        "2024-06-30": "人民币",
    }


def test_currency_summary_rejects_conflict_and_bad_pages() -> None:
    conflict = _summary(
        1,
        1,
        [
            {
                "REPORT_LIST": [
                    {"REPORT_DATE": "2025-12-31", "CURRENCY": "人民币"},
                    {"REPORT_DATE": "2025-12-31", "CURRENCY": "美元"},
                ]
            }
        ],
    )
    with pytest.raises(InvalidContentError, match="币种冲突"):
        fetch_hk_report_currencies(_JsonClient([conflict]), "00700")

    bad_pages = _summary(3, 5, [{"REPORT_LIST": []}])
    with pytest.raises(InvalidContentError, match="页数与总数不一致"):
        fetch_hk_report_currencies(_JsonClient([bad_pages]), "00700")


def test_hk_datacenter_rejects_pages_inconsistent_with_total() -> None:
    request = f10_record_request(
        "RPT_TEST",
        (Column("code", "SECURITY_CODE", text),),
        page_size=2,
        identity_columns=("SECURITY_CODE",),
        strict_pagination=True,
    )
    response = {
        "code": 0,
        "success": True,
        "result": {
            "count": 2,
            "pages": 5,
            "data": [
                {"SECURITY_CODE": "000001"},
                {"SECURITY_CODE": "000002"},
            ],
        },
    }
    with pytest.raises(IncompleteReportError, match="页数"):
        fetch_datacenter_records(_JsonClient([response]), request)


def test_hk_datacenter_rejects_zero_total_with_rows() -> None:
    request = f10_record_request(
        "RPT_TEST",
        (Column("code", "SECURITY_CODE", text),),
        page_size=2,
        identity_columns=("SECURITY_CODE",),
        strict_pagination=True,
    )
    response = {
        "code": 0,
        "success": True,
        "result": {"count": 0, "pages": 0, "data": [{"SECURITY_CODE": "000001"}]},
    }
    with pytest.raises(IncompleteReportError, match="total=0"):
        fetch_datacenter_records(_JsonClient([response]), request)
