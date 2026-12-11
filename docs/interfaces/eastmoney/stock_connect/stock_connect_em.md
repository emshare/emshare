# 沪深港通统一查询接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/stock_connect/stock_connect_em.py`

## 接口名称

`stock_connect_em` / `df_stock_connect_em`：沪深港通历史资金流、每日个股持股、机构统计与个股持股明细；由 dataset 和 market 选择口径

接口以 `dataset` 覆盖沪深港通资金流、持股排行和机构明细，日期范围和分页由统一数据中心入口处理。返回 `DataRecordPage`，字段由 `page.fields` 给出。

## 目标地址

- <https://data.eastmoney.com/hsgt/>
- <https://data.eastmoney.com/hsgtcg/>

## 描述

查询沪深港通历史资金流、当日资金流快照、每日个股持股、每日机构统计、个股持股历史和个股机构持股明细。数据来自东方财富数据中心，对应上游同类接口；按 dataset 和 market 选择报表，返回动态字段 `DataRecordPage`，自动翻完全部页。

## dataset 与条件

| dataset | 数据集 | market |
| --- | --- | --- |
| `flow_history` | 沪深港通历史资金流 | `north` / `south` / `sh` / `sz` / `hk_sh` / `hk_sz` |
| `flow_summary` | 当日资金流向汇总 | 全市场汇总 |
| `daily_holdings` | 每日个股持股 | `north` / `south` / `sh` / `sz` |
| `institution_statistics` | 每日机构统计 | `north` / `south` / `sh` / `sz` |
| `individual_history` | 指定个股持股历史 | `code` 必填，A 股或港股代码 |
| `individual_detail` | 指定个股机构持股明细 | `code` 必填 |

`individual_history_hk` 不是可传入的 dataset 值，只是 `individual_history` 港股代码分支的字段表标识；直接传该值会报 `ValueError`。

## 参数与日期规则

默认 `dataset="flow_history"`、`market="north"`，其余参数为 `None`。`code` 只用于两个个股 dataset；`individual_history` 要求 5 位港股或 6 位 A 股纯数字代码，按长度区分，不依赖 `market`。`individual_detail` 只接受 6 位 A 股代码。

`start_date`、`end_date` 使用有效日历日期 `YYYYMMDD`，范围包含两端：

- 两端留空：`daily_holdings` 只取最近披露交易日；其他 dataset 不限制日期，翻完上游可用范围。
- 只给起始：取到北京时间今天。
- 只给结束：仅取结束日期当天。
- 日期格式、日历日期或范围倒置在本地抛 `ValueError`。

`flow_summary` 返回全市场当日快照，不按 `market`、`code`、日期范围过滤（日期参数仍会校验）。其余 dataset 使用上述日期规则。每日持股的 `sh` / `sz` 对应 `MUTUAL_TYPE="001"` / `"003"`；机构统计对应 `MARKET_TYPE="001"` / `"003"`。北向每日持股当前上游返回 9701，接口抛 `UpstreamBusyError`，不会把该错误当作空结果；上游恢复后仍按历史披露数据返回。

**北向披露截止**：`individual_history` 的 A 股分支上游最新到 2024-08-16；`institution_statistics` 的 north / sh / sz 上游最新到 2024-09-30；南向仍持续更新。查询更晚日期会得到空结果或 0 条，不是接口故障。`flow_history` 北向在披露调整后的金额字段为 null 或 0，不能据此判断当日无成交。

## 输入参数 `StockConnectQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"flow_history"` | flow_history / flow_summary / daily_holdings / institution_statistics / individual_history / individual_detail；flow_summary 为全市场当日快照，不按 market、code、日期范围过滤 |
| `market` | `str` | 否 | `"north"` | north / south / sh / sz；flow_history 另支持 hk_sh / hk_sz；individual_history 按代码区分 A 股和港股 |
| `code` | `str \| None` | 否 | `None` | 股票代码；individual_history / individual_detail 必填 |
| `start_date` | `str \| None` | 否 | `None` | 起始日期 YYYYMMDD；两端留空时 daily_holdings 取最近披露交易日，其他 dataset 不限制日期；只给起始取到北京时间今天 |
| `end_date` | `str \| None` | 否 | `None` | 结束日期 YYYYMMDD；只给结束日期时只取那一天，范围包含两端 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

汇总每页 2000 条，每日持股每页 1000 条，其他每页 500 条。空结果仍保留 `fields`。

## DataFrame 列

DataFrame 默认使用同序英文领域字段，`columns={"code": "代码"}` 可改名，空结果保留列。数值为 `float | None`，文本和日期为 `str | None`；`code` 缺失时为空串。日期输出 `YYYY-MM-DD`。百分比按上游百分数返回；金额、股数保持上游数值，不做货币兑换。不同报表的金额缩放不同，不能直接相加。2026-12-03 已按官网页面、格式化脚本及南向真实样本核对单位，见维护者本地在线验收记录。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

### flow_history

报表：`RPT_MUTUAL_DEAL_HISTORY`。金额列保持上游百万元口径，未转换为上游的亿元或万亿元。本表不提供 `BOARD_TYPE`、`MUTUAL_TYPE_NAME`、`FUNDS_DIRECTION`、`INDEX_NAME`，这些字段仅在 `flow_summary` 输出；请求本表的不存在字段会被上游以 `9501` 拒绝。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `mutual_type` | `MUTUAL_TYPE` | — | 通道编码 |
| `net_buy` | `NET_DEAL_AMT` | 百万元 | 净买入额 |
| `fund_inflow` | `FUND_INFLOW` | 百万元 | 资金流入额 |
| `quota_balance` | `QUOTA_BALANCE` | 百万元 | 额度余额 |
| `accumulated_net_buy` | `ACCUM_DEAL_AMT` | 百万元 | 累计净买入额 |
| `buy_amount` | `BUY_AMT` | 百万元 | 买入金额 |
| `sell_amount` | `SELL_AMT` | 百万元 | 卖出金额 |
| `leader_code` | `LEAD_STOCKS_CODE` | — | 领涨股代码 |
| `leader_name` | `LEAD_STOCKS_NAME` | — | 领涨股名称 |
| `leader_change_pct` | `LS_CHANGE_RATE` | % | 领涨股涨跌幅 |
| `index_close` | `INDEX_CLOSE_PRICE` | 点 | 指数收盘点位 |
| `index_change_pct` | `INDEX_CHANGE_RATE` | % | 指数涨跌幅 |
| `holding_market_value` | `HOLD_MARKET_CAP` | 元 | 持股市值 |

### flow_summary

报表：`RPT_MUTUAL_QUOTA`。后九列来自 `quoteColumns`；基础请求同时携带派生计算依赖 `BOARD_CODE`、`INDEX_CODE` 及排序列 `MUTUAL_TYPE`，这些辅助列不公开输出。金额保留上游万元口径。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `type_name` | `MUTUAL_TYPE_NAME` | — | 通道名称 |
| `board_type` | `BOARD_TYPE` | — | 板块类型 |
| `fund_direction` | `FUNDS_DIRECTION` | — | 资金方向 |
| `index_name` | `INDEX_NAME` | — | 相关指数名称 |
| `status` | `status` | — | 交易状态，3 为收盘 |
| `net_buy` | `netBuyAmt` | 万元 | 净买入额 |
| `fund_inflow` | `dayNetAmtIn` | 万元 | 资金流入额 |
| `quota_balance` | `dayAmtRemain` | 万元 | 额度余额 |
| `quota_threshold` | `dayAmtThreshold` | 万元 | 额度阈值 |
| `up_count` | `f104` | — | 上涨只数 |
| `down_count` | `f105` | — | 下跌只数 |
| `flat_count` | `f106` | — | 持平只数 |
| `index_change_pct` | `INDEX_f3` | % | 由指数行情 f3 派生 |

### daily_holdings

报表：南向 `RPT_MUTUAL_STOCK_HOLDRANKS`，其余 `RPT_MUTUAL_STOCK_NORTHSTA`。北向原始持股数量 / 市值为万股 / 万元，官网显示时乘 10000；南向原始数量 / 市值为股 / 港元，不放大。市值变化列直接返回元 / 港元。

2026-12-03 北向、沪股通、深股通历史持股请求及 `columns=ALL` 对照均返回 `9701 服务器繁忙`。已用三个实际可用代理出口验证，同出口正常报表前后成功，但本表仍为 9701；本轮在线不可用，原因尚不能仅凭错误码确定。详见维护者本地全面验证与代理对照记录。单位的北向分支依据官网脚本核对，南向另有真实响应验证。此类上游错误不会被当作空结果。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `TRADE_DATE` | — | 持股日 |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME` | — | 股票简称 |
| `close` | `CLOSE_PRICE` | 元 / 港元 | 收盘价 |
| `change_pct` | `CHANGE_RATE` | % | 涨跌幅 |
| `shares` | `HOLD_SHARES` | 北向万股 / 南向股 | 持股数量 |
| `market_value` | `HOLD_MARKET_CAP` | 北向万元 / 南向港元 | 持股市值 |
| `shares_pct` | `HOLD_SHARES_RATIO` | % | 持股比例 |
| `market_value_change_1d` | `HOLD_MARKETCAP_CHG1` | 北向元 / 南向港元 | 持股市值 1 日变化 |
| `market_value_change_5d` | `HOLD_MARKETCAP_CHG5` | 北向元 / 南向港元 | 持股市值 5 日变化 |
| `market_value_change_10d` | `HOLD_MARKETCAP_CHG10` | 北向元 / 南向港元 | 持股市值 10 日变化 |

### institution_statistics

报表：`PRT_MUTUAL_ORG_STA`。请求 `columns=ALL`，仅输出以下稳定领域字段。金额为北向元 / 南向港元。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `HOLD_DATE` | — | 持股日 |
| `institution` | `ORG_NAME` | — | 机构名称 |
| `stock_count` | `HOLD_NUM` | 只 | 持股只数 |
| `market_value` | `HOLD_MARKET_CAP` | 元 / 港元 | 持股市值 |
| `market_value_change_1d` | `HOLD_MARKET_CAPONE` | 元 / 港元 | 持股市值 1 日变化 |
| `market_value_change_5d` | `HOLD_MARKET_CAPFIVE` | 元 / 港元 | 持股市值 5 日变化 |
| `market_value_change_10d` | `HOLD_MARKET_CAPTEN` | 元 / 港元 | 持股市值 10 日变化 |

### individual_history

A 股报表：`RPT_MUTUAL_HOLDSTOCKNDATE_STA`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `TRADE_DATE` | — | 持股日 |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `close` | `CLOSE_PRICE` | 元 | 收盘价 |
| `change_pct` | `CHANGE_RATE` | % | 涨跌幅 |
| `shares` | `HOLD_SHARES` | 股 | 持股数量 |
| `market_value` | `HOLD_MARKET_CAP` | 元 | 持股市值 |
| `shares_pct` | `HOLD_SHARES_RATIO` | % | 持股比例 |
| `shares_change` | `ADD_SHARES_REPAIR` | 股 | 持股数量变化 |
| `shares_change_amount` | `PREDICT_AMC` | 元 | 持股市值变化 |
| `market_value_change` | `HMC_CHANGE` | 元 | 持股市值变化 |

### individual_history_hk

`dataset="individual_history"` 且 `code` 为港股代码时的字段；报表 `RPT_MUTUAL_STOCK_HOLDRANKS`，固定 `MUTUAL_TYPE="002"`，不聚合两条港股通通道。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `TRADE_DATE` | — | 持股日 |
| `close` | `CLOSE_PRICE` | 港元 | 收盘价 |
| `change_pct` | `CHANGE_RATE` | % | 涨跌幅 |
| `shares` | `HOLD_SHARES` | 股 | 持股数量 |
| `market_value` | `HOLD_MARKET_CAP` | 港元 | 持股市值 |
| `shares_pct` | `HOLD_SHARES_RATIO` | % | 持股比例 |
| `market_value_change_1d` | `HOLD_MARKETCAP_CHG1` | 港元 | 持股市值 1 日变化 |
| `market_value_change_5d` | `HOLD_MARKETCAP_CHG5` | 港元 | 持股市值 5 日变化 |
| `market_value_change_10d` | `HOLD_MARKETCAP_CHG10` | 港元 | 持股市值 10 日变化 |

### individual_detail

报表：`RPT_MUTUAL_HOLD_DET`；请求 `columns=ALL`，仅输出以下字段。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `HOLD_DATE` | — | 持股日 |
| `close` | `CLOSE_PRICE` | 元 | 收盘价 |
| `change_pct` | `CHANGE_RATE` | % | 涨跌幅 |
| `institution` | `ORG_NAME` | — | 机构名称 |
| `shares` | `HOLD_NUM` | 股 | 持股数量 |
| `market_value` | `HOLD_MARKET_CAP` | 元 | 持股市值 |
| `shares_pct` | `HOLD_SHARES_RATIO` | % | 持股比例 |
| `market_value_change_1d` | `HOLD_MARKET_CAPONE` | 元 | 持股市值 1 日变化 |
| `market_value_change_5d` | `HOLD_MARKET_CAPFIVE` | 元 | 持股市值 5 日变化 |
| `market_value_change_10d` | `HOLD_MARKET_CAPTEN` | 元 | 持股市值 10 日变化 |

## 接口示例（领域模型）

```python
from em import stock_connect_em
from em.domain.queries import StockConnectQuery

page = stock_connect_em(
    StockConnectQuery(
        dataset="individual_history", code="002008", start_date="20240812", end_date="20240816"
    )
)
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

```text
('trade_date', 'code', 'close', 'change_pct', 'shares', 'market_value', 'shares_pct', 'shares_change', 'shares_change_amount', 'market_value_change') 5
{'trade_date': '2024-08-16', 'code': '002008', 'close': 20.12, 'change_pct': -0.346706290243, 'shares': 16545828.0, 'market_value': 332902059.36, 'shares_pct': 1.57, 'shares_change': -835600.0, 'shares_change_amount': -16856642.36, 'market_value_change': -18028971.96}
```

## 接口示例（DataFrame）

```python
from em import df_stock_connect_em
from em.domain.queries import StockConnectQuery

df = df_stock_connect_em(
    StockConnectQuery(
        dataset="individual_history", code="002008", start_date="20240812", end_date="20240816"
    )
)
```

## 数据示例（DataFrame）

```text
   trade_date    code  close  change_pct  ...  shares_pct  shares_change  shares_change_amount  market_value_change
0  2024-08-16  002008  20.12   -0.346706  ...        1.57      -835600.0          -16856642.36         -18028971.96
```
