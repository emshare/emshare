# 沪深港通资金分时接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/stock_connect/stock_hsgt_fund_min/stock_hsgt_fund_min_em.py`

## 接口名称

`stock_hsgt_fund_min_em` / `df_stock_hsgt_fund_min_em`：北向/南向资金当日分时净流入（金额单位元；北向上游当前全为 0）

## 目标地址

- <https://data.eastmoney.com/hsgt/hsgtDetail/scgk.html>

## 描述

调用东方财富 `kamtbs.rtmin` 接口，一次返回北向（`s2n`）与南向（`n2s`）当日全部分时点。每行取上游第 2、4、6 个数值列：沪股通 / 港股通（沪）、深股通 / 港股通（深）与北向 / 南向合计；上游单位为万元，本接口换算为元。

上游当前北向 `s2n` 的 241 个时间点全部为 0，不能据此判断北向资金强弱；南向 `n2s` 仍有实时数值（实测 371 个时间点）。时间文本保留上游 `H:MM` / `HH:MM` 写法，日期取上游 `s2nDate` / `n2sDate`。

## 限量 / 参数规则

单次调用返回全部结果，无分页；`market` 只接受 `north` / `south`。北向全 0 是上游现状，本接口不做本地过滤或补值。

## 输入参数 `HsgtFundMinQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `market` | `str` | 否 | `"south"` | north 北向（沪股通 / 深股通）/ south 南向（港股通沪 / 港股通深） |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `market` | `str` | — | north 北向 / south 南向 |
| `date` | `str` | — | 上游返回的日期 YYYY-MM-DD |
| `items` | `tuple[HsgtFundMinPoint, ...]` | — | 分时点序列，按时间升序 |

`HsgtFundMinPoint` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `date` | `str` | — | 交易日 YYYY-MM-DD |
| `time` | `str` | — | 上游时间文本 H:MM |
| `sh_connect` | `float \| None` | 元 | 沪股通 / 港股通（沪）净流入 |
| `sz_connect` | `float \| None` | 元 | 深股通 / 港股通（深）净流入 |
| `total` | `float \| None` | 元 | 北向 / 南向资金合计净流入 |

## DataFrame 列

北向与南向使用不同的 5 列中文名：日期、时间、沪股通（或港股通沪）净流入、深股通（或港股通深）净流入、北向（或南向）资金净流入，金额均为元；空结果保留列头。`columns={"total": "合计"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import stock_hsgt_fund_min_em
from em.domain.queries import HsgtFundMinQuery

page = stock_hsgt_fund_min_em(HsgtFundMinQuery(market="south"))
print(f"total: {len(page.items)}")
for item in page.items[:2]:
    print(item)
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-12。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_hsgt_fund_min.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 371
HsgtFundMinPoint(date='2026-12-11', time='9:00', sh_connect=0.0, sz_connect=0.0, total=0.0)
HsgtFundMinPoint(date='2026-12-11', time='9:01', sh_connect=0.0, sz_connect=0.0, total=0.0)
```

## 接口示例（DataFrame）

```python
from em import df_stock_hsgt_fund_min_em
from em.domain.queries import HsgtFundMinQuery

df = df_stock_hsgt_fund_min_em(HsgtFundMinQuery(market="south"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
           日期    时间  港股通（沪）净流入（元）  港股通（深）净流入（元）  南向资金净流入（元）
0  2026-12-11  9:00           0.0           0.0         0.0
1  2026-12-11  9:01           0.0           0.0         0.0
```

> 黄金样本：`tests/fixtures/eastmoney/stock_hsgt_min_spot.json` ｜ 最近人工校验：2026-12-12
