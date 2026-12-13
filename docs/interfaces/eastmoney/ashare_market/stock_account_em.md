# 股票账户与两融账户统计接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_market/stock_account/stock_account_em.py`

## 接口名称

`stock_account_em` / `df_stock_account_em`：全市场股票账户与两融账户历史统计；由 dataset 选择月度股票账户或日度两融账户

## 目标地址

- <https://data.eastmoney.com/cjsj/gpkhsj.html>
- <https://data.eastmoney.com/rzrq/zhtjday.html>

## 描述

查询全市场股票账户与两融账户历史统计。数据来自东方财富数据中心：`stock_account` 对应 `RPT_STOCK_OPEN_DATA`（月度，上游最新止于 2023-08），`margin_account` 对应 `RPTA_WEB_MARGIN_DAILYTRADE`（日度）。返回 `DataRecordPage`，`fields` 随 dataset 变化；应用层按统计日期降序自动翻完全部页。

上游单位并不统一：投资者数量为万户、市值为亿元、户均市值为万元，两融个人投资者为万户而机构/参与交易投资者为户。本接口统一换算为户、元与百分数，换算关系见字段表。`margin_account` 为日度全历史，约 3400 余条。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `stock_account` | 股票账户统计（月度） | 无筛选；上游止于 2023-08 |
| `margin_account` | 两融账户统计（日度） | 无筛选；返回全部日度历史 |

## 限量 / 参数规则

每页 500 条；默认自动翻页。`dataset` 只接受 `stock_account` / `margin_account`，无日期或代码筛选参数。`stock_account` 是历史数据集，不代表当前账户统计。

## 输入参数 `StockAccountQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"stock_account"` | stock_account 股票账户统计（月度，上游止于 2023-08）/ margin_account 两融账户统计（日度） |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：`stock_account` 12 列、`margin_account` 22 列，顺序与 `fields` 一致。金额统一为元、投资者数量为户、比例/涨跌幅为 %；空结果仍保留全部列头。传 `columns={"statistics_date": "交易日"}` 可按领域字段覆盖列名，未指定的列保持默认中文名。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

金额统一为元、投资者数量为户、比例为百分数；`stock_account` 是月度历史序列，`margin_account` 是日度历史序列。

### stock_account

报表：`RPT_STOCK_OPEN_DATA`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `statistics_month` | `STATISTICS_DATE` | — | 统计月份 YYYY-MM |
| `new_investors` | `ADD_INVESTOR` | 户 | 新增投资者数量（上游万户） |
| `new_investors_qoq_pct` | `ADD_INVESTOR_QOQ` | % | 新增投资者环比 |
| `new_investors_yoy_pct` | `ADD_INVESTOR_YOY` | % | 新增投资者同比 |
| `end_investors` | `END_INVESTOR` | 户 | 期末投资者数量 |
| `end_investors_a` | `END_INVESTOR_A` | 户 | 期末 A 股账户数 |
| `end_investors_b` | `END_INVESTOR_B` | 户 | 期末 B 股账户数 |
| `close_price` | `CLOSE_PRICE` | 点 | 上证指数收盘 |
| `change_pct` | `CHANGE_RATE` | % | 上证指数涨跌幅 |
| `total_market_cap` | `TOTAL_MARKET_CAP` | 元 | 沪深总市值 |
| `average_market_cap` | `AVERAGE_MARKET_CAP` | 元 | 沪深户均市值 |
| `statistics_month_text` | `STATISTICS_DATE_NY` | — | 上游统计月份文本 |

### margin_account

报表：`RPTA_WEB_MARGIN_DAILYTRADE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `statistics_date` | `STATISTICS_DATE` | — | 统计日期 |
| `date_mark` | `DATE_MARK` | — | 上游日期标记 |
| `financing_balance` | `FIN_BALANCE` | 元 | 融资余额 |
| `securities_balance` | `LOAN_BALANCE` | 元 | 融券余额 |
| `margin_balance` | `MARGIN_BALANCE` | 元 | 融资融券余额 |
| `balance_ratio` | `BALANCE_RATIO` | % | 融资融券余额占流通市值比例 |
| `financing_buy_amount` | `FIN_BUY_AMT` | 元 | 融资买入额 |
| `securities_sell_amount` | `LOAN_SELL_AMT` | 元 | 融券卖出额 |
| `margin_trade_amount` | `MARGIN_TRADE_AMT` | 元 | 融资融券交易额 |
| `trade_amount_ratio` | `TRADE_AMT_RATIO` | % | 融资融券交易额占比 |
| `security_company_count` | `SECURITY_ORG_NUM` | 家 | 证券公司数量 |
| `business_department_count` | `OPERATEDEPT_NUM` | 家 | 营业部数量 |
| `individual_investor_count` | `PERSONAL_INVESTOR_NUM` | 户 | 个人投资者数量 |
| `institution_investor_count` | `ORG_INVESTOR_NUM` | 户 | 机构投资者数量 |
| `trading_investor_count` | `INVESTOR_NUM` | 户 | 参与交易的投资者数量 |
| `margin_liability_investor_count` | `MARGINLIAB_INVESTOR_NUM` | 户 | 有融资融券负债的投资者数量 |
| `fund_market_cap` | `FUND_MARKET_CAP` | 元 | 基金总市值 |
| `total_guarantee` | `TOTAL_GUARANTEE` | 元 | 担保物总价值 |
| `average_guarantee_ratio` | `AVG_GUARANTEE_RATIO` | % | 平均维持担保比例 |
| `sci_close_price` | `SCI_CLOSE_PRICE` | 点 | 上证指数收盘 |
| `sci_change_pct` | `SCI_CHANGE_RATE` | % | 上证指数涨跌幅 |
| `substitution_cap` | `SUBSITUTION__CAP` | 元 | 补充担保物市值 |

## 接口示例（领域模型）

```python
from em import stock_account_em
from em.domain.queries import StockAccountQuery

print("股票账户统计（stock_account）")
page = stock_account_em(StockAccountQuery(dataset="stock_account"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("两融账户统计（margin_account）")
page = stock_account_em(StockAccountQuery(dataset="margin_account"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-13。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_account_margin.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
股票账户统计（stock_account）
total: 101
{'statistics_month': '2023-08', 'new_investors': 995900.0, 'new_investors_qoq_pct': 9.4, 'new_investors_yoy_pct': -20.07, 'end_investors': 221415800.0, 'end_investors_a': 220822300.0, 'end_investors_b': 2388100.0, 'close_price': 3119.8764, 'change_pct': -5.2009, 'total_market_cap': 80866476831244.31, 'average_market_cap': 366206.0, 'statistics_month_text': '2023年08月'}
{'statistics_month': '2023-07', 'new_investors': 910300.0, 'new_investors_qoq_pct': -7.24, 'new_investors_yoy_pct': -19.59, 'end_investors': 220420000.0, 'end_investors_a': 219826100.0, 'end_investors_b': 2388600.0, 'close_price': 3291.0398, 'change_pct': 2.7788, 'total_market_cap': 85061650546420.3, 'average_market_cap': 386950.0, 'statistics_month_text': '2023年07月'}

两融账户统计（margin_account）
total: 3447
{'statistics_date': '2026-12-10', 'date_mark': '1', 'financing_balance': 2205968194387.0, 'securities_balance': 30206106195.0, 'margin_balance': 2236174300581.0, 'balance_ratio': 2.4474, 'financing_buy_amount': 179031194714.0, 'securities_sell_amount': 868790593.0, 'margin_trade_amount': 179899985308.0, 'trade_amount_ratio': 10.7169, 'security_company_count': 96, 'business_department_count': 11660, 'individual_investor_count': 8499754.0, 'institution_investor_count': 53638, 'trading_investor_count': 402039, 'margin_liability_investor_count': 1986157, 'fund_market_cap': 426219527454.0001, 'total_guarantee': 6729364128620.0, 'average_guarantee_ratio': 255.1025, 'sci_close_price': 3652.7078, 'sci_change_pct': 0.16118658245, 'substitution_cap': 6303144601166.0}
{'statistics_date': '2026-12-09', 'date_mark': '1', 'financing_balance': 2197244756397.0, 'securities_balance': 30618571475.0, 'margin_balance': 2227863327872.0, 'balance_ratio': 2.456, 'financing_buy_amount': 135736113903.0, 'securities_sell_amount': 874546215.0, 'margin_trade_amount': 136610660117.0, 'trade_amount_ratio': 9.5448, 'security_company_count': 96, 'business_department_count': 11660, 'individual_investor_count': 8498558.0, 'institution_investor_count': 53626, 'trading_investor_count': 352957, 'margin_liability_investor_count': 1985146, 'fund_market_cap': 427193140152.0, 'total_guarantee': 6645542104546.0, 'average_guarantee_ratio': 252.7603, 'sci_close_price': 3635.0712, 'sci_change_pct': 0.137721793822, 'substitution_cap': 6218348964394.0}
```

## 接口示例（DataFrame）

```python
from em import df_stock_account_em
from em.domain.queries import StockAccountQuery

print("股票账户统计（stock_account）")
df = df_stock_account_em(StockAccountQuery(dataset="stock_account"))
print(df.to_string(na_rep="None"))

print()
print("两融账户统计（margin_account）")
df = df_stock_account_em(StockAccountQuery(dataset="margin_account"))
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
股票账户统计（stock_account）
      统计月份  新增投资者数量（户）  新增投资者环比（%）  新增投资者同比（%）   期末投资者数量（户）   期末A股账户数（户）  期末B股账户数（户）     上证指数收盘  上证指数涨跌幅（%）      沪深总市值（元）  沪深户均市值（元）    统计月份文本
0  2023-08    995900.0        9.40      -20.07  221415800.0  220822300.0   2388100.0  3119.8764     -5.2009  8.086648e+13   366206.0  2023年08月
1  2023-07    910300.0       -7.24      -19.59  220420000.0  219826100.0   2388600.0  3291.0398      2.7788  8.506165e+13   386950.0  2023年07月

两融账户统计（margin_account）
         统计日期 日期标记       融资余额（元）       融券余额（元）     融资融券余额（元）  融资融券余额占流通市值（%）      融资买入额（元）     融券卖出额（元）    融资融券交易额（元）  融资融券交易额占比（%）  证券公司数量（家）  营业部数量（家）  个人投资者数量（户）  机构投资者数量（户）  参与交易的投资者数量（户）  有融资融券负债的投资者数量（户）      基金总市值（元）     担保物总价值（元）  平均维持担保比例（%）     上证指数收盘  上证指数涨跌幅（%）    补充担保物市值（元）
0  2026-12-10    1  2.205968e+12  3.020611e+10  2.236174e+12          2.4474  1.790312e+11  868790593.0  1.799000e+11       10.7169         96     11660   8499754.0       53638         402039           1986157  4.262195e+11  6.729364e+12     255.1025  3652.7078    0.161187  6.303145e+12
1  2026-12-09    1  2.197245e+12  3.061857e+10  2.227863e+12          2.4560  1.357361e+11  874546215.0  1.366107e+11        9.5448         96     11660   8498558.0       53626         352957           1985146  4.271931e+11  6.645542e+12     252.7603  3635.0712    0.137722  6.218349e+12
```

> 黄金样本：`tests/fixtures/eastmoney/stock_account_margin.json` ｜ 最近人工校验：2026-12-12
