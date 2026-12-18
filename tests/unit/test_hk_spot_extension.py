"""港股通快照范围、fltt=2 映射与扩展字段请求。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from em.application import registry
from em.channels.eastmoney import config
from em.channels.eastmoney.mapping import to_hk_stock_list_page
from em.domain.queries import HsgtHkSpotQuery

_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/eastmoney/stock_hsgt_hk_spot.json"


@pytest.mark.parametrize(
    ("market", "fs"),
    [
        ("sh", "b:DLMK0144"),
        ("sz", "b:DLMK0146"),
        ("all", "b:DLMK0146,b:DLMK0144"),
    ],
)
def test_hk_spot_market_ranges_and_compact_fltt2_params(market: str, fs: str) -> None:
    request = registry.stock_hsgt_sh_hk_spot_request(HsgtHkSpotQuery(market=market), page=2)
    params = request.params()
    assert request.url() == "https://33.push2.eastmoney.com/api/qt/clist/get"
    assert params["fs"] == fs
    assert params["fltt"] == "2"
    assert params["ut"] == config.HSGT_HK_SPOT_UT
    assert params["fid"] == "f12"
    assert params["pn"] == "2"
    assert params["pz"] == "100"
    assert len(params["fields"].split(",")) == 32
    assert "invt" not in params and "wbp2u" not in params


def test_hk_spot_market_validation() -> None:
    with pytest.raises(ValueError, match="market"):
        registry.stock_hsgt_sh_hk_spot_request(HsgtHkSpotQuery(market="bad"))
    with pytest.raises(ValueError, match="market"):
        registry.stock_hsgt_sh_hk_spot_request(
            HsgtHkSpotQuery(market=0)  # type: ignore[arg-type]
        )


def test_fltt2_keeps_hkd_values_without_scaling() -> None:
    data = {
        "rc": 0,
        "data": {
            "total": 1,
            "diff": [
                {
                    "f1": 3,
                    "f2": 169.1,
                    "f3": 0.18,
                    "f4": 0.3,
                    "f5": 14648697,
                    "f6": 2482854768.0,
                    "f15": 171.6,
                    "f16": 164.5,
                    "f17": 164.5,
                    "f18": 168.8,
                    "f12": "09999",
                    "f14": "网易",
                }
            ],
        },
    }
    quote = to_hk_stock_list_page(data, "2").items[0]
    assert quote.price == pytest.approx(169.1)
    assert quote.change == pytest.approx(0.3)
    assert quote.change_pct == pytest.approx(0.18)
    assert quote.open == pytest.approx(164.5)
    assert quote.volume == pytest.approx(14648697)
    assert quote.turnover == pytest.approx(2482854768)
    scaled = to_hk_stock_list_page(data, "1").items[0]
    assert scaled.price == pytest.approx(0.1691)
    assert scaled.change_pct == pytest.approx(0.0018)


def test_hsgt_fixture_replays_all_pages_with_unique_codes() -> None:
    fixture = json.loads(_FIXTURE.read_text(encoding="utf-8"))["hsgt_hk_spot"]
    assert fixture["query"] == {"market": "all"}
    pages = fixture["pages"]
    assert len(pages) == 7
    codes: list[str] = []
    for page_index, page in enumerate(pages, start=1):
        query = HsgtHkSpotQuery(**fixture["query"])
        request = registry.stock_hsgt_sh_hk_spot_request(query, page=page_index)
        assert page["request"] == {"url": request.url(), "params": request.params()}
        parsed = to_hk_stock_list_page(page["response"], "2")
        assert parsed.total == 668
        assert len(parsed.items) == (100 if page_index <= 6 else 68)
        codes.extend(item.code for item in parsed.items)
    assert len(codes) == 668
    assert len(set(codes)) == 668
