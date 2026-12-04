"""板块异动（push2ex getAllBKChanges），一次取最近交易日全部有异动的板块。

目标地址：https://quote.eastmoney.com/changes/ https://quote.eastmoney.com/changes/boardlist.html
字段样本：tests/fixtures/eastmoney/push2ex_changes.json（板块异动案例）
限量：单次返回最近交易日全部异动，无分页
最近人工校验：2026-12-04
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.request import BoardChangesRequest
from em.domain.queries import BoardChangesQuery


def board_changes_request(query: BoardChangesQuery) -> BoardChangesRequest:
    # 上游无可选参数；query 保留统一的 *_em(query, settings) 签名
    return BoardChangesRequest(host=config.PUSH2EX_HOST)
