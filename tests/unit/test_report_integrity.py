"""重复 / 缺页故障注入：恢复后正常返回，持续失败携带完整 partial，合法同值成交保留。"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

import em
from em.application import market_data
from em.application.reports import fetch_report
from em.channels.eastmoney.request import DatacenterRequest
from em.core.errors import IncompleteReportError
from em.domain.models import DataRecordPage
from em.domain.queries import StockSuspensionQuery


class FaultClient:
    def __init__(self, pages, recovered=None):
        self.pages = pages
        self.recovered = recovered
        self.rounds = 0
        self.calls = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        page = int(params["pageNumber"])
        if page == 1:
            self.rounds += 1
        self.calls.append(page)
        pages = self.recovered if self.rounds > 1 and self.recovered else self.pages
        payload = pages[page]
        return json.dumps(payload)

    def available_proxies(self, host):
        return 0


def _payload(rows, total=4, pages=2):
    return {"code": 0, "success": True, "result": {"count": total, "pages": pages, "data": rows}}


def _request():
    return DatacenterRequest(
        report="BOUNDARY",
        columns=("ID", "VALUE"),
        mapper=lambda row: row["VALUE"],
        page_size=2,
        identity_columns=("ID",),
    )


def test_duplicate_page_recovers_after_one_full_refetch():
    first = _payload([{"ID": 1, "VALUE": "a"}, {"ID": 2, "VALUE": "b"}])
    second = _payload([{"ID": 3, "VALUE": "c"}, {"ID": 4, "VALUE": "d"}])
    client = FaultClient({1: first, 2: first}, {1: first, 2: second})
    result = fetch_report(client, _request())
    assert result.items == ("a", "b", "c", "d") and result.total == 4
    assert client.rounds == 2 and len(client.calls) == 4


@pytest.mark.parametrize("failure", ["duplicate", "changed_duplicate", "missing", "drift", "short"])
def test_persistent_incomplete_pages_raise_instead_of_claiming_success(failure):
    first = _payload([{"ID": 1, "VALUE": "a"}, {"ID": 2, "VALUE": "b"}])
    if failure == "duplicate":
        second = first
    elif failure == "changed_duplicate":
        second = _payload([{"ID": 1, "VALUE": "updated"}, {"ID": 3, "VALUE": "c"}])
    elif failure == "missing":
        second = {"code": 9201, "result": None}
    elif failure == "drift":
        second = _payload([{"ID": 3, "VALUE": "c"}, {"ID": 4, "VALUE": "d"}], total=5)
    else:
        second = _payload([{"ID": 3, "VALUE": "c"}])
    client = FaultClient({1: first, 2: second})
    with pytest.raises(IncompleteReportError) as error:
        fetch_report(client, _request())
    assert error.value.partial.total == 4
    assert error.value.fetched == len(error.value.partial.items)
    assert client.rounds == 2 and len(client.calls) == 4
    assert not isinstance(error.value, em.ChannelError)


def test_real_identical_block_trades_with_different_daily_rank_are_all_preserved():
    from em.application import registry
    from em.domain.queries import BlockTradeDetailQuery

    data = json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures/eastmoney/datacenter_block_trade.json"
        ).read_text()
    )
    rows = data["detail_same_trades"]["result"]["data"]
    pages = {1: _payload(rows[:2], total=3), 2: _payload(rows[2:], total=3)}
    request = replace(
        registry.block_trade_detail_request(BlockTradeDetailQuery(code="300750")), page_size=2
    )
    result = fetch_report(FaultClient(pages), request)
    assert result.total == len(result.items) == 3 and len(set(result.items)) == 1


def test_public_dataframe_incomplete_error_keeps_domain_fields_and_raw_items(monkeypatch):
    data = json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures/eastmoney/corporate_actions.json"
        ).read_text()
    )
    rows = data["suspension"]["response"]["result"]["data"]
    client = FaultClient({1: _payload(rows), 2: _payload(rows)})
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)
    with pytest.raises(IncompleteReportError, match="身份重复") as error:
        em.df_stock_suspension_em(StockSuspensionQuery(date="20261202"))
    assert isinstance(error.value.partial, DataRecordPage)
    assert error.value.partial.fields[0] == "code"
    assert [item.as_dict()["code"] for item in error.value.partial.items] == [
        "000698",
        "300663",
        "000698",
        "300663",
    ]


def test_item_limit_still_validates_fetched_pages_without_fetching_the_remainder():
    rows = [{"ID": i, "VALUE": str(i)} for i in range(4)]
    client = FaultClient(
        {1: _payload(rows[:2], total=10, pages=5), 2: _payload(rows[2:], total=10, pages=5)}
    )
    result = fetch_report(client, replace(_request(), max_items=3))
    assert result.items == ("0", "1", "2") and result.total == 10
    assert client.rounds == 1 and sorted(client.calls) == [1, 2]
