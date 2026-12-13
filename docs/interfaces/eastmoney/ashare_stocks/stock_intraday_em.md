# 当日逐笔成交接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_intraday/stock_intraday_em.py`

## 接口名称

`stock_intraday_em` / `df_stock_intraday_em`：当日逐笔成交快照（details，一次返回采集时点前的当日全部逐笔）

## 目标地址

- <https://quote.eastmoney.com/f1.html?newcode=0.000001>

## 描述

使用东方财富 `details/get` JSON 快照端点，一次返回采集时点前的当日全部逐笔成交，不建立 SSE 长连接。实测收盘后返回 4786 笔，首笔为 09:15:00 集合竞价、末笔为 15:27:00 盘后固定价格交易；盘中调用时只含截至采集时的成交。

每行映射为时间、成交价、成交量（手）、上游聚合笔数和买卖盘性质；性质 1 映射为卖盘、2 为买盘、4 为中性盘，未知值保留 `None`。价格不做 100 倍还原，成交量单位为手。09:15–09:25 的集合竞价记录 `trades` 为 0，是上游每几秒发布的虚拟撮合量，不是实际成交：这 61 笔的 `volume` 合计约 23.6 万手，不能与当日成交量相加；15:00 后的记录为盘后固定价格交易。

## 限量 / 参数规则

单次调用返回全部结果，无分页；盘中结果不是完整交易日，需要完整当日逐笔应在收盘后调用。`code` 必须是 6 位数字，`market` 未知时按深市处理。

## 输入参数 `IntradayQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"000001"` | 证券代码，如 000001 |
| `market` | `str` | 否 | `"sz"` | 市场：sz 深市 / sh 沪市 / bj 北交所 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 证券代码 |
| `pre_close` | `float \| None` | 元 | 昨收 |
| `items` | `tuple[IntradayTick, ...]` | — | 逐笔序列，按时间升序 |

`IntradayTick` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `time` | `str` | — | 时间 HH:MM:SS |
| `price` | `float \| None` | 元 | 成交价 |
| `volume` | `float \| None` | 手 | 成交量 |
| `trades` | `int \| None` | 笔 | 上游聚合笔数 |
| `direction` | `str \| None` | — | 买盘 / 卖盘 / 中性盘 |

## DataFrame 列

默认 5 列中文名：时间、成交价、成交量（手）、笔数、买卖盘性质；顺序与 `fields` 一致，空结果保留列头。`columns={"price": "成交均价"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import stock_intraday_em
from em.domain.queries import IntradayQuery

page = stock_intraday_em(IntradayQuery(code="000001", market="sz"))
print(f"total: {len(page.items)}")
for item in page.items[:2]:
    print(item)
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-13。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_intraday_ticks.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 4786
IntradayTick(time='09:15:00', price=12.09, volume=114.0, trades=0, direction='中性盘')
IntradayTick(time='09:15:09', price=12.08, volume=787.0, trades=0, direction='中性盘')
```

## 接口示例（DataFrame）

```python
from em import df_stock_intraday_em
from em.domain.queries import IntradayQuery

df = df_stock_intraday_em(IntradayQuery(code="000001", market="sz"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
         时间    成交价  成交量（手）  笔数 买卖盘性质
0  09:15:00  12.09   114.0   0   中性盘
1  09:15:09  12.08   787.0   0   中性盘
```

> 黄金样本：`tests/fixtures/eastmoney/stock_intraday_ticks.json` ｜ 最近人工校验：2026-12-12
