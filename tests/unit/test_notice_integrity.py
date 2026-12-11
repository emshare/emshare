"""公告分页故障注入：重复、缺页与总量漂移不能作为完整结果返回。"""

from __future__ import annotations

import json
import logging

import pytest

import em
from em.application import market_data
from em.application.reports import fetch_notices
from em.channels.eastmoney.request import NoticeRequest
from em.core.errors import EgressRetryStopped, IncompleteReportError
from em.domain.models import ReportPage
from em.domain.queries import StockNoticeQuery


def _notice(number, *, code="600519", title=None):
    return {
        "art_code": f"AN{number:08d}",
        "title": title or f"公告 {number}",
        "notice_date": "2026-12-02 00:00:00",
        "columns": [{"column_name": "财务报告"}],
        "codes": [{"ann_type": "A", "stock_code": code, "short_name": "公司"}],
    }


def _payload(rows, total=4):
    return {"success": 1, "data": {"total_hits": total, "list": rows}}


class NoticeClient:
    def __init__(self, pages, recovered=None):
        self.pages = pages
        self.recovered = recovered
        self.rounds = 0
        self.calls = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        page = int(params["page_index"])
        if page == 1:
            self.rounds += 1
        self.calls.append(page)
        pages = self.recovered if self.rounds > 1 and self.recovered is not None else self.pages
        payload = pages[page]
        if isinstance(payload, Exception):
            raise payload
        text = json.dumps(payload)
        if validator is not None:
            assert validator(text)
        return text


class DatedNoticeClient:
    """按 begin_time 返回不同日期的公告页，用于验证默认日期回退。"""

    def __init__(self, pages_by_day):
        self.pages_by_day = pages_by_day
        self.calls = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        day = params.get("begin_time")
        page = int(params["page_index"])
        self.calls.append((day, page))
        pages = self.pages_by_day.get(day)
        if pages is None:
            payload = _payload([], total=0)
        elif page in pages:
            payload = pages[page]
        elif "success" in pages:
            payload = pages
        else:
            payload = _payload([], total=0)
        if isinstance(payload, Exception):
            raise payload
        text = json.dumps(payload)
        if validator is not None:
            assert validator(text)
        return text


def _request():
    return NoticeRequest(start_date="2026-12-02", end_date="2026-12-02", page_size=2)


def test_duplicate_notice_page_recovers_after_one_full_refetch():
    first = _payload([_notice(0), _notice(1)])
    second = _payload([_notice(2), _notice(3)])
    client = NoticeClient({1: first, 2: first}, {1: first, 2: second})
    page = fetch_notices(client, _request())
    assert page.total == len(page.items) == 4
    assert [item.title for item in page.items] == [f"公告 {i}" for i in range(4)]
    assert client.calls == [1, 2, 1, 2]


@pytest.mark.parametrize(
    "failure,reason",
    [
        ("duplicate", "公告身份重复"),
        ("changed_duplicate", "公告身份重复"),
        ("different_stock", "公告身份重复"),
        ("missing", "返回条数"),
        ("short", "返回条数"),
        ("compensating_page_sizes", "单页条数"),
        ("unmappable", "返回条数"),
    ],
)
def test_persistent_notice_incompleteness_keeps_last_round_partial(failure, reason):
    first = _payload([_notice(0), _notice(1)])
    second = _payload([_notice(2), _notice(3)])
    if failure == "duplicate":
        second = first
    elif failure == "changed_duplicate":
        second = _payload([_notice(0, title="修改后的标题"), _notice(3)])
    elif failure == "different_stock":
        second = _payload([_notice(0, code="000001"), _notice(3)])
    elif failure == "missing":
        second = _payload([])
    elif failure == "drift":
        second = _payload([_notice(2), _notice(3)], total=5)
    elif failure == "short":
        second = _payload([_notice(2)])
    elif failure == "compensating_page_sizes":
        first = _payload([_notice(0)])
        second = _payload([_notice(1), _notice(2), _notice(3)])
    else:
        invalid = _notice(2)
        invalid.pop("art_code")
        second = _payload([invalid, _notice(3)])
    client = NoticeClient({1: first, 2: second})
    with pytest.raises(IncompleteReportError, match=reason) as error:
        fetch_notices(client, _request())
    assert client.calls == [1, 2, 1, 2]
    assert isinstance(error.value.partial, ReportPage)
    assert error.value.total == error.value.partial.total == 4
    assert error.value.fetched == len(error.value.partial.items)
    assert error.value.partial.items[0].title == "公告 0"
    assert not isinstance(error.value, em.ChannelError)


def test_growing_upstream_total_is_truncated_to_first_page_snapshot(caplog) -> None:
    first = _payload([_notice(0), _notice(1)])
    second = _payload([_notice(2), _notice(3), _notice(4)], total=5)
    client = NoticeClient({1: first, 2: second})
    with caplog.at_level(logging.INFO):
        page = fetch_notices(client, _request())
    assert page.total == len(page.items) == 4
    assert [item.title for item in page.items] == [f"公告 {i}" for i in range(4)]
    assert client.calls == [1, 2]
    assert "新增 1 条" in caplog.text


@pytest.mark.parametrize("total", [3, 2])
def test_shrinking_upstream_total_is_rejected(total) -> None:
    first = _payload([_notice(0), _notice(1)])
    second = _payload([_notice(2), _notice(3)], total=total)
    client = NoticeClient({1: first, 2: second})
    with pytest.raises(IncompleteReportError, match="上游总数回退"):
        fetch_notices(client, _request())
    assert client.calls == [1, 2, 1, 2]


def test_public_dataframe_failure_preserves_domain_partial_without_deduplicating(monkeypatch):
    rows = [_notice(0), _notice(1), _notice(0), _notice(1)]
    client = NoticeClient({1: _payload(rows)})
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    with pytest.raises(IncompleteReportError, match="公告身份重复") as error:
        em.df_stock_notices_em(StockNoticeQuery(end_date="20261202"))
    assert client.calls == [1, 1]
    assert [item.title for item in error.value.partial.items] == [
        "公告 0",
        "公告 1",
        "公告 0",
        "公告 1",
    ]


def test_notice_egress_stop_does_not_trigger_another_page_or_round():
    client = NoticeClient(
        {1: _payload([_notice(0), _notice(1)]), 2: EgressRetryStopped("出口不可再重试")}
    )
    with pytest.raises(EgressRetryStopped):
        fetch_notices(client, _request())
    assert client.calls == [1, 2]


@pytest.mark.parametrize("total", [-1, 0])
def test_nonempty_notice_page_cannot_claim_zero_or_negative_total(total):
    client = NoticeClient({1: _payload([_notice(0)], total=total)})
    with pytest.raises(IncompleteReportError, match="返回条数"):
        fetch_notices(client, _request())
    assert client.calls == [1, 1]


def test_default_day_skips_today_and_picks_latest_complete_day(monkeypatch):
    monkeypatch.setattr("em.application.reports.beijing_today", lambda: "2026-12-11")
    client = DatedNoticeClient({"2026-12-10": _payload([_notice(0)], total=1)})
    page = fetch_notices(client, NoticeRequest())
    assert page.total == len(page.items) == 1
    assert [day for day, _ in client.calls] == ["2026-12-10", "2026-12-10"]


def test_default_day_rolls_back_through_days_without_notices(monkeypatch):
    monkeypatch.setattr("em.application.reports.beijing_today", lambda: "2026-12-11")
    client = DatedNoticeClient({"2026-12-08": _payload([_notice(0)], total=1)})
    page = fetch_notices(client, NoticeRequest())
    assert page.total == len(page.items) == 1
    assert [day for day, _ in client.calls] == [
        "2026-12-10",
        "2026-12-09",
        "2026-12-08",
        "2026-12-08",
    ]


def test_default_day_returns_empty_after_lookback_without_notices(monkeypatch):
    monkeypatch.setattr("em.application.reports.beijing_today", lambda: "2026-12-11")
    client = DatedNoticeClient({})
    page = fetch_notices(client, NoticeRequest())
    assert page.total == 0 and page.items == ()
    assert len(client.calls) == 14
