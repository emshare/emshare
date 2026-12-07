"""公开入口全分页真网证据回放；采集与故障注入相互独立。"""

from __future__ import annotations

import gzip
import hashlib
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from threading import Lock

import pytest

import em
from em.application import market_data
from em.channels.eastmoney import datacenter
from em.domain import queries
from em.domain.models import DataRecordPage

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney"
_EVIDENCE = json.loads(
    gzip.decompress((_FIXTURE / "corporate_actions_revalidation.json.gz").read_bytes())
)
_CALLS = defaultdict(list)
for _call in _EVIDENCE["calls"]:
    _CALLS[_call["case"]].append(_call)


def test_revalidation_preserves_complete_real_responses_and_fixed_regression_samples():
    assert not _EVIDENCE["errors"]
    records = list(_EVIDENCE["calls"])
    archived = json.loads(
        gzip.decompress((_FIXTURE / "corporate_actions_regression.json.gz").read_bytes())
    )
    for name, sample in archived.items():
        if name.startswith("_"):
            continue
        records.append(sample)
        if "date_lookup" in sample:
            records.append(sample["date_lookup"])
    for record in records:
        assert (
            datetime.fromisoformat(record["captured_at"].replace("Z", "+00:00")).tzinfo is not None
        )
        assert record["request"]["url"] == ("https://datacenter-web.eastmoney.com/api/data/v1/get")
        payload = json.dumps(record["response"], ensure_ascii=False, separators=(",", ":")).encode()
        assert hashlib.sha256(payload).hexdigest() == record["response_sha256"]


class _ReplayClient:
    def __init__(self, calls):
        self.pending = list(calls)
        self.lock = Lock()

    def get_text(self, url, params, headers, validator=None, *, read_timeout=None):
        with self.lock:
            matching = next(
                (
                    call
                    for call in self.pending
                    if call["request"] == {"url": url, "params": params}
                ),
                None,
            )
            assert matching is not None, (url, params)
            self.pending.remove(matching)
        text = json.dumps(matching["response"], ensure_ascii=False)
        if validator:
            assert validator(text)
        return text

    def available_proxies(self, host):
        return 0


@pytest.mark.parametrize("check", _EVIDENCE["checks"], ids=lambda check: check["case"])
def test_live_full_pagination_replays_through_public_domain_and_dataframe(check, monkeypatch):
    now = datetime.fromisoformat(_CALLS[check["case"]][0]["captured_at"].replace("Z", "+00:00"))

    class CaptureDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    monkeypatch.setattr(datacenter, "datetime", CaptureDatetime)
    query_name = (
        "".join(part.capitalize() for part in check["public"].removesuffix("_em").split("_"))
        + "Query"
    )
    query = getattr(queries, query_name)(**check["query"])
    for prefix, suffix in (("", ""), ("df_", "/dataframe")):
        client = _ReplayClient(_CALLS[check["case"] + suffix])
        monkeypatch.setattr(market_data, "_build_client", lambda _, client=client: client)
        result = getattr(em, prefix + check["public"])(query)
        assert not client.pending
        if prefix:
            assert list(result.shape) == check["dataframe_shape"]
            assert result.columns.is_unique
        else:
            assert result.total == len(result.items) == check["total"]
            if isinstance(result, DataRecordPage):
                assert list(result.fields) == check["fields"]
