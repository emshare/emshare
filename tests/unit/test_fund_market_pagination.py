from __future__ import annotations

import json
from dataclasses import replace

import pytest

from em.application.reports import fetch_data_records
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    FundMarketRequest,
    fund_holdings_request,
    parse_fund_market_page,
)
from em.core.errors import IncompleteReportError, InvalidContentError
from em.domain.queries import FundHoldingsQuery


def _row(index: int) -> dict[str, object]:
    code = f"60{index:04d}"
    return {
        "SECURITY_INNER_CODE": f"inner-{index}",
        "SECURITY_CODE": code,
        "SECUCODE": f"{code}.SH",
        "SECURITY_NAME_ABBR": f"样例{index}",
        "HOULD_NUM": index + 1,
        "TOTAL_SHARES": 1_000_000 + index,
        "HOLD_VALUE": 20_000_000 + index,
        "HOLDCHA": "增仓",
        "HOLDCHA_NUM": 1000 + index,
        "HOLDCHA_RATIO": 0.25 + index,
    }


def _request(limit: int = 0) -> FundMarketRequest:
    return replace(
        fund_holdings_request(
            FundHoldingsQuery(report_date="20260930", investor_type="基金持仓", limit=limit)
        ),
        page_size=2,
    )


class _ResponseClient:
    def __init__(self, page_payloads: dict[int, dict[str, object]]) -> None:
        self.page_payloads = page_payloads
        self.calls: list[int] = []

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        assert url == "https://data.eastmoney.com/dataapi/zlsj/list"
        page = int(params["pageNum"])
        self.calls.append(page)
        payload = self.page_payloads[page]
        response = json.dumps(payload, ensure_ascii=False)
        assert validator is None or validator(response)
        return response

    def available_proxies(self, host):
        return 0


def _payload(page_rows, pages: int = 3) -> dict[str, object]:
    # This endpoint's observed success envelope has pages but no exact total.
    return {"success": True, "pages": pages, "data": page_rows, "url": ""}


def test_aggregate_pagination_infers_exact_total_from_final_page_and_keeps_identity() -> None:
    client = _ResponseClient(
        {
            1: _payload([_row(1), _row(2)]),
            2: _payload([_row(3), _row(4)]),
            3: _payload([_row(5)]),
        }
    )

    result = fetch_data_records(client, _request())

    assert result.total == 5
    assert len(result.items) == 5
    assert result.items[0].as_dict() == {
        "code": "600001",
        "name": "样例1",
        "fund_count": 2,
        "shares": 1_000_001,
        "market_value": 20_000_001,
        "change_type": "增仓",
        "shares_change": 1001,
        "shares_change_pct": 1.25,
    }
    assert sorted(client.calls) == [1, 2, 3]


def test_limit_fetches_final_page_for_exact_total_but_returns_only_prefix() -> None:
    client = _ResponseClient(
        {
            1: _payload([_row(1), _row(2)]),
            2: _payload([_row(3), _row(4)]),
            3: _payload([_row(5)]),
        }
    )

    result = fetch_data_records(client, _request(limit=3))

    assert result.total == 5
    assert [item.as_dict()["code"] for item in result.items] == [
        "600001",
        "600002",
        "600003",
    ]
    assert sorted(client.calls) == [1, 2, 3]


def test_persistent_duplicate_identity_does_not_claim_complete_page() -> None:
    repeated = _row(1)
    client = _ResponseClient(
        {
            1: _payload([repeated, _row(2)]),
            2: _payload([repeated, _row(4)]),
            3: _payload([_row(5)]),
        }
    )

    with pytest.raises(IncompleteReportError, match="原始身份重复") as error:
        fetch_data_records(client, _request())
    assert error.value.partial.total == 5
    assert error.value.fetched == 5
    assert len(client.calls) == 6


def test_inconsistent_pages_retries_full_round_then_fails() -> None:
    client = _ResponseClient(
        {
            1: _payload([_row(1), _row(2)], pages=3),
            2: _payload([_row(3), _row(4)], pages=2),
            3: _payload([_row(5)], pages=3),
        }
    )

    with pytest.raises(IncompleteReportError, match="pages 不一致"):
        fetch_data_records(client, _request())
    assert len(client.calls) == 6


def test_raw_identity_and_mapping_columns_are_required_before_conversion() -> None:
    row = _row(1)
    del row["SECURITY_INNER_CODE"]
    with pytest.raises(InvalidContentError, match="SECURITY_INNER_CODE"):
        parse_fund_market_page(_payload([row]), replace(_request(), page=1))


def test_bad_code_to_secucode_pair_is_rejected_before_mapping() -> None:
    row = _row(1)
    row["SECUCODE"] = "600002.SH"
    with pytest.raises(InvalidContentError, match="身份列不一致"):
        parse_fund_market_page(_payload([row]), replace(_request(), page=1))


def test_reported_total_is_checked_against_page_count() -> None:
    client = _ResponseClient(
        {
            1: {**_payload([_row(1), _row(2)]), "total": 4},
            2: {**_payload([_row(3), _row(4)]), "total": 4},
            3: {**_payload([_row(5)]), "total": 4},
        }
    )

    with pytest.raises(IncompleteReportError, match="pages 与总条数"):
        fetch_data_records(client, _request())


def test_successful_empty_response_returns_empty_data_record_page() -> None:
    client = _ResponseClient({1: _payload([], pages=0)})

    result = fetch_data_records(client, _request())

    assert result.total == 0
    assert result.items == ()


def test_empty_page_count_cannot_override_a_nonzero_reported_total() -> None:
    client = _ResponseClient({1: {**_payload([], pages=0), "total": 5}})

    with pytest.raises(IncompleteReportError, match=r"pages=0.*总条数非零"):
        fetch_data_records(client, _request())

    assert client.calls == [1, 1]
