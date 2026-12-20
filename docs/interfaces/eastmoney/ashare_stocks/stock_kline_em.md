# 历史 K 线接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_kline/stock_kline_em.py`

## 接口名称

`stock_kline_em` / `df_stock_kline_em`：个股 / 指数 / 基金 / 港股历史 K 线（日 / 周 / 月 / 5分 / 15分 / 30分 / 60分，前 / 后 / 不复权）

## 目标地址

- <https://quote.eastmoney.com/sz000001.html#fullScreenChart>

## 描述

按证券代码抓取历史 K 线序列，返回日期、开盘、收盘、最高、最低、成交量、成交额、振幅、涨跌幅、涨跌额、换手率。对应上游同类接口。走 `push2his` 历史行情主机。`period` 决定周期（`day`→`klt=101` 日 K、`week`→`klt=102` 周 K、`month`→`klt=103` 月 K、`5m`→`klt=5` 5 分钟、`15m`→`klt=15` 15 分钟、`30m`→`klt=30` 30 分钟、`60m`→`klt=60` 60 分钟），`adjust` 决定复权（`qfq`→`fqt=1` 前复权、`hfq`→`fqt=2` 后复权、`none`→`fqt=0` 不复权）。与 `clist` 接口不同，K 线价格**不做** 100 倍放大还原，映射层直接按原值读取。

## 限量

- 单次返回所请求区间内的全部 K 线；`beg=0` 且 `end=20500101` 可取全历史（如平安银行日 K 共 8490 条）。
- 上游对境外 IP 封禁 / 限流，需经国内动态代理访问；本接口已内置代理池 + 自动换 IP 重试。
- `beg` / `end` 必须是有效 `YYYYMMDD`（`beg="0"` 除外），`beg` 晚于 `end` 时在本地报错，不向上游透传。
- `period` / `adjust` 传未知值时回退 `day` / `qfq`；分钟级周期（`5m`/`15m`/`30m`/`60m`）的 `date` 字段为 `YYYY-MM-DD HH:MM` 时间戳，数据量远大于日级，建议用 `beg`/`end` 限定区间。
- 价格单位为元，成交量单位为手，成交额单位为元；`market="hk"` 时价格与成交额单位为**港元**、成交量单位为**股**。
- `market` 支持 `sz` / `sh` / `bj`，以及 `csi` 中证指数（secid 前缀 `2`）与 `hk` 港股（前缀 `116`），可直接衔接 `index_list_em` / `fund_list_em` / `hk_stock_list_em` 的结果。`csi` 只加给 K 线，分时与资金流不认该值；`hk` 除 K 线外也可用于 `stock_trends_em` 港股分时；`bk` 板块只用于 `stock_trends_em` 分时。CLI 会拒绝预设与市场不匹配的组合（如 `trends --market csi`、`fundflow --market hk`）。

## 输入参数 `KlineQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"000001"` | 证券代码，如 000001 |
| `market` | `str` | 否 | `"sz"` | 市场：sz 深市 / sh 沪市 / bj 北交所 / csi 中证指数 / hk 港股（hk 时价格单位港元、成交量单位股），未知回退 sz |
| `period` | `str` | 否 | `"day"` | 周期：day 日K / week 周K / month 月K（兼容上游别名 daily/weekly/monthly 与 日k/周k/月k），未知回退 day |
| `adjust` | `str` | 否 | `"qfq"` | 复权：qfq 前复权 / hfq 后复权 / none 不复权（兼容空字符串表示不复权），未知回退 qfq |
| `beg` | `str` | 否 | `"0"` | 起始日期 YYYYMMDD，0 表示不限 |
| `end` | `str` | 否 | `"20500101"` | 结束日期 YYYYMMDD |

## 输出参数 `KlineSeries`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 证券代码 |
| `name` | `str` | — | 证券简称 |
| `period` | `str` | — | 实际生效周期（规范化后） |
| `adjust` | `str` | — | 实际生效复权方式（规范化后） |
| `items` | `tuple[Kline, ...]` | — | K 线序列，按日期升序 |

`Kline` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `date` | `str` | — | 交易日期/时间（日/周/月为 YYYY-MM-DD；分钟级为 YYYY-MM-DD HH:MM） |
| `open` | `float \| None` | 元 | 开盘价 |
| `close` | `float \| None` | 元 | 收盘价 |
| `high` | `float \| None` | 元 | 最高价 |
| `low` | `float \| None` | 元 | 最低价 |
| `volume` | `float \| None` | 手 | 成交量 |
| `amount` | `float \| None` | 元 | 成交额 |
| `amplitude` | `float \| None` | % | 振幅 |
| `change_pct` | `float \| None` | % | 涨跌幅 |
| `change` | `float \| None` | 元 | 涨跌额 |
| `turnover_rate` | `float \| None` | % | 换手率 |

## 接口示例（领域模型 `KlineSeries`）

```python
from em import stock_kline_em
from em.domain.queries import KlineQuery

series = stock_kline_em(KlineQuery(code="000001", market="sz", period="day", adjust="qfq"))
print(series.code, series.name, len(series.items))
for k in series.items[-3:]:
    print(k.date, k.open, k.close, k.change_pct)
```

## 数据示例（领域模型）

```
code=000001 name=平安银行 period=day adjust=qfq 共 3 条，末 2 条：
Kline(date='2024-12-30', open=11.35, close=11.4, high=11.45, low=11.3, volume=100000.0, amount=113500000.0, amplitude=1.32, change_pct=0.53, change=0.06, turnover_rate=0.52)
Kline(date='2024-12-31', open=11.4, close=11.32, high=11.42, low=11.28, volume=90000.0, amount=102000000.0, amplitude=1.23, change_pct=-0.7, change=-0.08, turnover_rate=0.46)
```

## 接口示例（`DataFrame`，上游常用中文列名）

```python
from em import df_stock_kline_em
from em.domain.queries import KlineQuery

df = df_stock_kline_em(KlineQuery(code="000001", market="sz", period="day", adjust="qfq"))
```

## 数据示例（`DataFrame`）

```
           日期     开盘     收盘     最高     最低       成交量          成交额    振幅   涨跌幅   涨跌额   换手率
0  2024-12-30  11.35  11.40  11.45  11.30  100000.0  113500000.0  1.32  0.53  0.06  0.52
1  2024-12-31  11.40  11.32  11.42  11.28   90000.0  102000000.0  1.23 -0.70 -0.08  0.46
```