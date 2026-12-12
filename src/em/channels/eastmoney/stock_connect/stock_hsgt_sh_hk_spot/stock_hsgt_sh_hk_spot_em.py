"""港股通（沪>港）标的行情（东方财富 clist 游客接口）。

目标地址：https://quote.eastmoney.com/center/gridlist.html#hk_sh_stocks
字段样本：tests/fixtures/eastmoney/stock_hsgt_hk_spot.json（hsgt_hk_spot 案例）
限量：上游每页 100 条，共 7 页左右；应用层翻完全部页并校验代码唯一
最近人工校验：2026-12-12
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.request import ClistRequest
from em.domain.queries import HsgtHkSpotQuery


def stock_hsgt_sh_hk_spot_request(
    query: HsgtHkSpotQuery | None = None,
    page: int = 1,
    page_size: int = config.HSGT_HK_SPOT_PAGE_SIZE,
) -> ClistRequest:
    """构造港股通（沪）行情单页请求；``fs`` 固定为上游港股通（沪）板块。"""
    del query  # 该板块没有业务筛选参数，查询句柄仅用于统一签名。
    return ClistRequest(
        host=config.QUOTE_HOST,
        fs=config.HSGT_HK_SPOT_FS,
        fields=config.HSGT_HK_SPOT_FIELDS,
        fid="f12",
        page=page,
        page_size=min(page_size, config.HSGT_HK_SPOT_PAGE_SIZE),
    )


__all__ = ["stock_hsgt_sh_hk_spot_request"]
