# 机构投资者与基金持仓接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/fund_market/fund_holdings/fund_holdings_em.py`

## 接口名称

`fund_holdings_em` / `df_fund_holdings_em`：指定报告期的机构投资者持仓汇总或单只基金逐股票持仓明细；两类结果字段与请求来源不同

## 目标地址

- <https://data.eastmoney.com/zlsj/>
- <https://datacenter-web.eastmoney.com/api/data/v1/get>

## 描述

持仓汇总 market 使用东方财富 `dataapi/zlsj/list`，上游返回独立的 `success` / `data` / `pages` 包络，应用层读取首末页以确认总数，并校验 `SECURITY_INNER_CODE`、`SECURITY_CODE`、`SECUCODE` 身份一致。fund_detail 使用数据中心报表 `RPT_MAINDATA_MAIN_POSITIONDETAILS`。两类 dataset 的字段和请求链路不同；股数、金额、比例保留上游原值。

## dataset 与条件

详见下表。

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `market` | 机构类别持仓汇总 | `report_date`、`investor_type` |
| `fund_detail` | 单只基金持股明细 | `report_date`、`code` |

## 限量 / 参数规则

market 500 条/页；fund_detail 500 条/页；自动翻页并验证原始证券身份

## 输入参数 `FundHoldingsQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"market"` | market 按股票汇总 / fund_detail 单只基金持仓明细 |
| `report_date` | `str \| None` | 否 | `None` | 报告期 YYYYMMDD，必须为季末；留空取最近已结束季末 |
| `code` | `str \| None` | 否 | `None` | 基金代码；fund_detail 必填 |
| `investor_type` | `str` | 否 | `"基金持仓"` | market 的投资者类别：基金持仓 / QFII持仓 / 社保持仓 / 券商持仓 / 保险持仓 / 信托持仓 |
| `limit` | `int \| None` | 否 | `None` | 最多返回条数；None 或 0 表示不限制 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## 字段映射

### market

报表：`dataapi/zlsj/list`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `fund_count` | `HOULD_NUM` | 家 | 持有基金家数 |
| `shares` | `TOTAL_SHARES` | 股 | 持股总数 |
| `market_value` | `HOLD_VALUE` | 元 | 持股市值 |
| `change_type` | `HOLDCHA` | — | 持股变化类别 |
| `shares_change` | `HOLDCHA_NUM` | 股 | 持股变动数值 |
| `shares_change_pct` | `HOLDCHA_RATIO` | % | 持股变动比例 |

### fund_detail

报表：`RPT_MAINDATA_MAIN_POSITIONDETAILS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `shares` | `TOTAL_SHARES` | 股 | 持股数 |
| `market_value` | `HOLD_MARKET_CAP` | 元 | 持股市值 |
| `total_shares_pct` | `TOTAL_SHARES_RATIO` | % | 占总股本比例 |
| `float_shares_pct` | `FREE_SHARES_RATIO` | % | 占流通股本比例 |

## DataFrame 列

默认 DataFrame 使用完整中文列名，顺序与当前 dataset 的 `fields` 一致；`columns` 可按领域字段覆盖名称，空结果仍保留完整列头。

## 接口示例（领域模型）

```python
from em import fund_holdings_em
from em.domain.queries import FundHoldingsQuery

print("机构投资者持仓汇总（market）")
page = fund_holdings_em(
    FundHoldingsQuery(dataset="market", report_date="20260930", investor_type="基金持仓", limit=2)
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("单只基金持仓明细（fund_detail）")
page = fund_holdings_em(
    FundHoldingsQuery(dataset="fund_detail", report_date="20260930", code="005827", limit=2)
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/research_holdings_behavior.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
机构投资者持仓汇总（market）
total: 3863
{'code': '300308', 'name': '中际旭创', 'fund_count': 2429, 'shares': 211549985, 'market_value': 171025469873.4, 'change_type': '减仓', 'shares_change': -3182632, 'shares_change_pct': -1.48}
{'code': '300750', 'name': '宁德时代', 'fund_count': 1845, 'shares': 301554657, 'market_value': 87785576199.2701, 'change_type': '减仓', 'shares_change': -19815245, 'shares_change_pct': -6.17}

单只基金持仓明细（fund_detail）
total: 8
{'code': '601333', 'name': '广深铁路', 'shares': 90000001.0, 'market_value': 277200003.08, 'total_shares_pct': 1.27055172, 'float_shares_pct': 1.59228994}
{'code': '600809', 'name': '山西汾酒', 'shares': 4730000.0, 'market_value': 546788000.0, 'total_shares_pct': 0.38771629, 'float_shares_pct': 0.38771629}
```

## 接口示例（DataFrame）

```python
from em import df_fund_holdings_em
from em.domain.queries import FundHoldingsQuery

print("机构投资者持仓汇总（market）")
df = df_fund_holdings_em(
    FundHoldingsQuery(dataset="market", report_date="20260930", investor_type="基金持仓", limit=2)
)
print(df.to_string(na_rep="None"))

print()
print("单只基金持仓明细（fund_detail）")
df = df_fund_holdings_em(
    FundHoldingsQuery(dataset="fund_detail", report_date="20260930", code="005827", limit=2)
)
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
机构投资者持仓汇总（market）
     股票代码  股票简称  持有基金家数       持股总数          持股市值 持股变化    持股变动数值  持股变动比例
0  300308  中际旭创    2429  211549985  1.710255e+11   减仓  -3182632   -1.48
1  300750  宁德时代    1845  301554657  8.778558e+10   减仓 -19815245   -6.17

单只基金持仓明细（fund_detail）
     股票代码  股票简称         持股数          持股市值    占总股本比例   占流通股本比例
0  601333  广深铁路  90000001.0  2.772000e+08  1.270552  1.592290
1  600809  山西汾酒   4730000.0  5.467880e+08  0.387716  0.387716
```

> 黄金样本：`tests/fixtures/eastmoney/research_holdings_behavior.json` ｜ 最近人工校验：2026-12-08
