# 个股历史资金流接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py`

## 接口名称

`stock_fund_flow_em` / `df_stock_fund_flow_em`：个股历史资金流（`fflow/daykline`，日线）

## 目标地址

- <https://data.eastmoney.com/zjlx/000001.html>

## 描述

按证券代码抓取历史资金流日线，返回日期、收盘价、涨跌幅，以及主力 / 小单 / 中单 / 大单 / 超大单的净流入净额与净占比。对应 akshare 的个股资金流系列接口。走 `push2his` 历史主机，固定 `klt=101`（日线）、`lmt=0`（取全部）。与 `clist` 接口不同，资金流金额**不做** 100 倍放大还原，映射层直接按原值读取。上游字段顺序为 `f51`–`f63`：日期、主力净额、小单净额、中单净额、大单净额、超大单净额、主力占比、小单占比、中单占比、大单占比、超大单占比、收盘价、涨跌幅；`f64`/`f65` 语义未确认，映射层忽略。主力净流入 = 大单净流入 + 超大单净流入（上游 `f52 = f55 + f56`）。

## 限量

- 单次返回全部历史资金流（`lmt=0`，如平安银行共 120 条）。
- 上游对境外 IP 封禁 / 限流，需经国内动态代理访问；本接口已内置代理池 + 自动换 IP 重试。
- 净额单位为元，占比单位为 %，价格单位为元。

## 输入参数 `FundFlowQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"000001"` | 证券代码，如 000001 |
| `market` | `str` | 否 | `"sz"` | 市场：sz 深市 / sh 沪市 / bj 北交所 |

## 输出参数 `FundFlowSeries`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 证券代码 |
| `name` | `str` | — | 证券简称 |
| `market` | `str` | — | 实际生效市场（规范化后） |
| `items` | `tuple[FundFlow, ...]` | — | 资金流序列，按日期升序 |

`FundFlow` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `date` | `str` | — | 交易日期 YYYY-MM-DD |
| `close` | `float \| None` | 元 | 收盘价（f62） |
| `change_pct` | `float \| None` | % | 涨跌幅（f63） |
| `main_net_inflow` | `float \| None` | 元 | 主力净流入-净额（f52 = 大单 + 超大单） |
| `main_net_pct` | `float \| None` | % | 主力净流入-净占比（f57） |
| `xlarge_net_inflow` | `float \| None` | 元 | 超大单净流入-净额（f56） |
| `xlarge_net_pct` | `float \| None` | % | 超大单净流入-净占比（f61） |
| `large_net_inflow` | `float \| None` | 元 | 大单净流入-净额（f55） |
| `large_net_pct` | `float \| None` | % | 大单净流入-净占比（f60） |
| `medium_net_inflow` | `float \| None` | 元 | 中单净流入-净额（f54） |
| `medium_net_pct` | `float \| None` | % | 中单净流入-净占比（f59） |
| `small_net_inflow` | `float \| None` | 元 | 小单净流入-净额（f53） |
| `small_net_pct` | `float \| None` | % | 小单净流入-净占比（f58） |

## 接口示例（领域模型 `FundFlowSeries`）

```python
from em import stock_fund_flow_em
from em.domain.queries import FundFlowQuery

series = stock_fund_flow_em(FundFlowQuery(code="000001", market="sz"))
print(series.code, series.name, len(series.items))
for f in series.items[-3:]:
    print(f.date, f.main_net_inflow, f.main_net_pct)
```

## 数据示例（领域模型）

```
code=000001 name=平安银行 market=sz 共 3 条，末 3 条：
FundFlow(date='2026-04-09', main_net_inflow=-30314508.0, small_net_inflow=-37481557.0, medium_net_inflow=67796066.0, large_net_inflow=20898638.0, xlarge_net_inflow=-51213146.0, main_net_pct=-4.53, small_net_pct=-5.6, medium_net_pct=10.13, large_net_pct=3.12, xlarge_net_pct=-7.65, close=10.49, change_pct=-1.13)
FundFlow(date='2026-04-10', main_net_inflow=29167268.0, small_net_inflow=-34600960.0, medium_net_inflow=5433693.0, large_net_inflow=71475502.0, xlarge_net_inflow=-42308234.0, main_net_pct=5.46, small_net_pct=-6.48, medium_net_pct=1.02, large_net_pct=13.38, xlarge_net_pct=-7.92, close=10.48, change_pct=-0.1)
FundFlow(date='2026-04-13', main_net_inflow=20557699.0, small_net_inflow=-31856029.0, medium_net_inflow=11298330.0, large_net_inflow=42377595.0, xlarge_net_inflow=-21819896.0, main_net_pct=4.58, small_net_pct=-7.09, medium_net_pct=2.52, large_net_pct=9.44, xlarge_net_pct=-4.86, close=10.46, change_pct=-0.19)
```

## 接口示例（`DataFrame`，akshare 风格中文列名）

```python
from em import df_stock_fund_flow_em
from em.domain.queries import FundFlowQuery

df = df_stock_fund_flow_em(FundFlowQuery(code="000001", market="sz"))
```

## 数据示例（`DataFrame`）

```
           日期    收盘价   涨跌幅    主力净流入-净额  主力净流入-净占比   超大单净流入-净额  超大单净流入-净占比    大单净流入-净额  大单净流入-净占比    中单净流入-净额  中单净流入-净占比    小单净流入-净额  小单净流入-净占比
0  2026-04-09  10.49 -1.13 -30314508.0      -4.53 -51213146.0       -7.65  20898638.0       3.12  67796066.0      10.13 -37481557.0      -5.60
1  2026-04-10  10.48 -0.10  29167268.0       5.46 -42308234.0       -7.92  71475502.0      13.38   5433693.0       1.02 -34600960.0      -6.48
2  2026-04-13  10.46 -0.19  20557699.0       4.58 -21819896.0       -4.86  42377595.0       9.44  11298330.0       2.52 -31856029.0      -7.09
```