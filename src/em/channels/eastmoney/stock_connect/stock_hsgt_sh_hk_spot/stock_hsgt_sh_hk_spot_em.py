"""港股通标的行情（东方财富 clist 接口；支持沪/深/合并范围）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#hk_sh_stocks
字段样本：tests/fixtures/eastmoney/stock_hsgt_hk_spot.json（hsgt_hk_spot 案例）
限量：上游每页 100 条，共 7 页左右；应用层翻完全部页并校验代码唯一
最近人工校验：2026-12-18
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import validate_required_text
from em.channels.eastmoney.request import ClistRequest
from em.domain.queries import HsgtHkSpotQuery


def stock_hsgt_sh_hk_spot_request(
    query: HsgtHkSpotQuery | None = None,
    page: int = 1,
    page_size: int = config.HSGT_HK_SPOT_PAGE_SIZE,
) -> ClistRequest:
    """构造港股通行情单页请求；按 ``query.market`` 选择沪/深/合并板块。"""
    query = query or HsgtHkSpotQuery()
    market = validate_required_text(query.market, "market")
    if market not in config.HSGT_HK_SPOT_MARKETS:
        raise ValueError(f"market 必须是 sh / sz / all，收到 {market!r}")
    return ClistRequest(
        host=config.HK_GGT_SPOT_HOST,
        fs=config.HSGT_HK_SPOT_MARKETS[market],
        fields=config.HSGT_HK_SPOT_FIELDS,
        fid="f12",
        page=page,
        page_size=min(page_size, config.HSGT_HK_SPOT_PAGE_SIZE),
        fltt="2",
        ut=config.HSGT_HK_SPOT_UT,
        compact=True,
    )


__all__ = ["stock_hsgt_sh_hk_spot_request"]
