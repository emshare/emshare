# 大盘历史资金流接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_indices/index_fund_flow/index_fund_flow_em.py`

## 接口名称

`index_fund_flow_em` / `df_index_fund_flow_em`：上证与深证大盘历史资金流日线，返回双指数行情和主力/各单资金流

## 目标地址

- <https://data.eastmoney.com/zjlx/dpzjlx.html>

## 描述

东方财富数据中心大盘资金流日线接口，固定读取上证指数和深证成指的双指数序列及全市场主力、超大单、大单、中单、小单资金流。单次请求返回 `klines`，`limit` 传给上游 `lmt` 控制交易日数量；结果按上游日期顺序保留。交易日期为 `YYYY-MM-DD`，指数收盘值单位为点，涨跌幅和资金净占比保留上游百分数原值，不做缩放。资金金额单位为元，直接保留上游原值；官网大盘资金流脚本标明“单位:元”，图表刻度仅为展示而除以 10⁸ 显示为亿。样本中主力净额等于大单和超大单净额之和；2026-12-10 以 limit=0 复核返回 120 个交易日并按日期升序，limit=10 与 limit=0 仅上游 `lmt` 不同。

## 限量 / 参数规则

单请求返回大盘日线；limit=0 表示取上游可返回的全部交易日

## 输入参数 `IndexFundFlowQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `period` | `str` | 否 | `"daily"` | 仅支持 daily 日线 |
| `limit` | `int` | 否 | `0` | 最大交易日数；0 表示上游全部可用历史 |
| `indices` | `tuple[str, str]` | 否 | `("1.000001", "0.399001")` | 固定为上证与深证指数 secid，按此顺序返回两市点位与涨跌幅 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 大盘历史资金流领域字段顺序 |
| `total` | `int` | — | 本次响应返回的交易日条数 |
| `items` | `tuple[DataRecord, ...]` | — | 单请求返回的日线记录，按上游日期顺序排列 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `date` | `str \| None` | — | 交易日期 YYYY-MM-DD |
| `sh_close` | `float \| None` | 点 | 上证指数收盘点位（f62） |
| `sh_change_pct` | `float \| None` | % | 上证指数涨跌幅（f63） |
| `sz_close` | `float \| None` | 点 | 深证指数收盘点位（f64） |
| `sz_change_pct` | `float \| None` | % | 深证指数涨跌幅（f65） |
| `main_net_inflow` | `float \| None` | 元 | 主力净流入金额（f52） |
| `main_net_pct` | `float \| None` | % | 主力净流入净占比（f57） |
| `xlarge_net_inflow` | `float \| None` | 元 | 超大单净流入金额（f56） |
| `xlarge_net_pct` | `float \| None` | % | 超大单净流入净占比（f61） |
| `large_net_inflow` | `float \| None` | 元 | 大单净流入金额（f55） |
| `large_net_pct` | `float \| None` | % | 大单净流入净占比（f60） |
| `medium_net_inflow` | `float \| None` | 元 | 中单净流入金额（f54） |
| `medium_net_pct` | `float \| None` | % | 中单净流入净占比（f59） |
| `small_net_inflow` | `float \| None` | 元 | 小单净流入金额（f53） |
| `small_net_pct` | `float \| None` | % | 小单净流入净占比（f58） |

## DataFrame 列

DataFrame 按领域字段顺序提供完整中文列：日期、上证收盘点位、上证涨跌幅、深证收盘点位、深证涨跌幅、主力净流入净额、主力净流入净占比、超大单净流入净额、超大单净流入净占比、大单净流入净额、大单净流入净占比、中单净流入净额、中单净流入净占比、小单净流入净额、小单净流入净占比。空结果保留全部列；可通过 `columns` 自定义列名。

## 接口示例（领域模型）

```python
from em import index_fund_flow_em
from em.domain.queries import IndexFundFlowQuery

page = index_fund_flow_em(
    IndexFundFlowQuery(period="daily", limit=10, indices=("1.000001", "0.399001"))
)
print(f"total: {page.total}")
for item in page.items[-2:]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：EastMoney official data endpoint，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/fund_flow_rankings_probe.json)。

以下取真实响应末两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 10
{'date': '2026-12-04', 'sh_close': 3618.69, 'sh_change_pct': -1.24, 'sz_close': 10701.06, 'sz_change_pct': -3.03, 'main_net_inflow': -80012926976.0, 'main_net_pct': -3.95, 'xlarge_net_inflow': -37149593600.0, 'xlarge_net_pct': -1.84, 'large_net_inflow': -42863333376.0, 'large_net_pct': -2.12, 'medium_net_inflow': 7656263680.0, 'medium_net_pct': 0.38, 'small_net_inflow': 72356667392.0, 'small_net_pct': 3.58}
{'date': '2026-12-07', 'sh_close': 3600.62, 'sh_change_pct': -0.5, 'sz_close': 10599.24, 'sz_change_pct': -0.95, 'main_net_inflow': -38174068736.0, 'main_net_pct': -2.42, 'xlarge_net_inflow': -16680148992.0, 'xlarge_net_pct': -1.06, 'large_net_inflow': -21493919744.0, 'large_net_pct': -1.37, 'medium_net_inflow': 3090026496.0, 'medium_net_pct': 0.2, 'small_net_inflow': 35084042240.0, 'small_net_pct': 2.23}
```

## 接口示例（DataFrame）

```python
from em import df_index_fund_flow_em
from em.domain.queries import IndexFundFlowQuery

df = df_index_fund_flow_em(
    IndexFundFlowQuery(period="daily", limit=10, indices=("1.000001", "0.399001"))
)
print(df.tail(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
           日期   上证收盘点位  上证涨跌幅    深证收盘点位  深证涨跌幅       主力净流入净额  主力净流入净占比      超大单净流入净额  超大单净流入净占比       大单净流入净额  大单净流入净占比       中单净流入净额  中单净流入净占比       小单净流入净额  \
8  2026-12-04  3618.69  -1.24  10701.06  -3.03 -8.001293e+10     -3.95 -3.714959e+10      -1.84 -4.286333e+10     -2.12  7.656264e+09      0.38  7.235667e+10
9  2026-12-07  3600.62  -0.50  10599.24  -0.95 -3.817407e+10     -2.42 -1.668015e+10      -1.06 -2.149392e+10     -1.37  3.090026e+09      0.20  3.508404e+10

   小单净流入净占比
8      3.58
9      2.23
```

> 黄金样本：`tests/fixtures/eastmoney/fund_flow_rankings_probe.json` ｜ 最近人工校验：2026-12-08

## 使用限制

本轮真实样本为 `limit=10` 的十个交易日，日期为 2026-11-24 至 2026-12-07。2026-12-10 另以 `limit=0` 经正式公开入口复核，返回 120 个交易日并按日期升序；历史起点和最大长度以上游当前返回为准，不承诺无限历史。
