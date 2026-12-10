"""大盘历史资金流业务字段与来源。

目标地址：https://data.eastmoney.com/zjlx/dpzjlx.html
字段样本：tests/fixtures/eastmoney/fund_flow_rankings_probe.json
限量：单请求返回大盘日线；limit=0 表示取上游可返回的全部交易日
最近人工校验：2026-12-10
"""

from em.channels.eastmoney import config
from em.channels.eastmoney.datacenter import number, text
from em.channels.eastmoney.fund_flow_rankings import (
    IndexFundFlowRequest,
    index_fund_flow_request,
)
from em.channels.eastmoney.mapping import is_ok, parse_jsonp
from em.core.errors import InvalidContentError
from em.core.transport import HttpClient
from em.domain.models import DataRecord, DataRecordPage

_INDEX_FUND_FLOW_FIELDS = (
    "date",
    "sh_close",
    "sh_change_pct",
    "sz_close",
    "sz_change_pct",
    "main_net_inflow",
    "main_net_pct",
    "xlarge_net_inflow",
    "xlarge_net_pct",
    "large_net_inflow",
    "large_net_pct",
    "medium_net_inflow",
    "medium_net_pct",
    "small_net_inflow",
    "small_net_pct",
)


def fetch_index_fund_flow(client: HttpClient, request: IndexFundFlowRequest) -> DataRecordPage:
    raw_text = client.get_text(
        request.url(),
        request.params(),
        config.HEADERS,
        lambda body: is_ok(parse_jsonp(body)),
    )
    payload = parse_jsonp(raw_text)
    if not isinstance(payload, dict) or not is_ok(payload):
        raise InvalidContentError("大盘资金流上游未返回 rc=0 的 JSON 响应")
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("klines"), list):
        raise InvalidContentError("大盘资金流响应缺少 data.klines")
    items: list[DataRecord] = []
    for row_number, line in enumerate(data["klines"], start=1):
        parts = str(line).split(",")
        if len(parts) != 15:
            raise InvalidContentError(
                f"大盘资金流第 {row_number} 条记录应有 15 列，实际 {len(parts)} 列"
            )
        values = (
            text(parts[0]),
            number(parts[11]),
            number(parts[12]),
            number(parts[13]),
            number(parts[14]),
            number(parts[1]),
            number(parts[6]),
            number(parts[5]),
            number(parts[10]),
            number(parts[4]),
            number(parts[9]),
            number(parts[3]),
            number(parts[8]),
            number(parts[2]),
            number(parts[7]),
        )
        items.append(DataRecord(_INDEX_FUND_FLOW_FIELDS, values))
    return DataRecordPage(_INDEX_FUND_FLOW_FIELDS, len(items), tuple(items))


__all__ = ["fetch_index_fund_flow", "index_fund_flow_request"]
