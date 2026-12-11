# A 股股本结构接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_share_structure/stock_share_structure_em.py`

## 接口名称

`stock_share_structure_em` / `df_stock_share_structure_em`：单只 A 股股本结构；RPT_F10_EH_EQUITY，保留变更日期、总股本、流通受限与已流通股份及变动原因

## 目标地址

- <https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH603392#/gbjg>

## 描述

数据来自东方财富 F10 股本结构，使用数据中心报表 `RPT_F10_EH_EQUITY`。返回 `DataRecordPage`，按 `END_DATE` 倒序，自动翻完全部页。每条记录对应一次股本变更，保留变更日期、总股本、流通受限股份、三类受限持股明细、已流通股份、已上市流通 A 股和变动原因。

## 限量 / 参数规则

数据中心单页 500 条，自动分页。记录身份为 `SECUCODE` 与 `END_DATE`；缺页、重复页或总数漂移会整轮重取，仍不完整抛 `IncompleteReportError`。只接受 6 位 A 股代码和 sh / sz / bj 市场；非法值在创建客户端前抛 `ValueError`。返回空结果时保留九列字段和中文列。

## 输入参数 `StockShareStructureQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"603392"` | 6 位 A 股代码 |
| `market` | `str` | 否 | `"sh"` | 市场：sh / sz / bj；必须与代码前缀匹配 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `change_date` | `str` | — | 变更日期（`END_DATE`） |
| `total_shares` | `float` | 股 | 总股本（`TOTAL_SHARES`） |
| `limited_shares` | `float` | 股 | 流通受限股份（`LIMITED_SHARES`） |
| `limited_other_domestic` | `float` | 股 | 其他内资持股(受限)（`LIMITED_OTHARS`） |
| `limited_domestic_legal` | `float` | 股 | 境内法人持股(受限)（`LIMITED_DOMESTIC_NOSTATE`） |
| `limited_domestic_natural` | `float` | 股 | 境内自然人持股(受限)（`LIMITED_DOMESTIC_NATURAL`） |
| `free_shares` | `float` | 股 | 已流通股份（`FREE_SHARES`） |
| `listed_a_shares` | `float` | 股 | 已上市流通A股（`LISTED_A_SHARES`） |
| `change_reason` | `str` | — | 变动原因（`CHANGE_REASON`） |

## DataFrame 列

默认九列中文名，顺序与领域字段一致；`columns={"total_shares": "总股本"}` 可覆盖部分列名。空结果保留列并检查列名冲突。

## 接口示例（领域模型）

```python
from em import stock_share_structure_em
from em.domain.queries import StockShareStructureQuery

page = stock_share_structure_em(StockShareStructureQuery(code="603392", market="sh"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-09。[原始请求与响应](../../../../tests/fixtures/eastmoney/f10_statements.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 13
{'change_date': '2025-12-17', 'total_shares': 1264392804.0, 'limited_shares': None, 'limited_other_domestic': None, 'limited_domestic_legal': None, 'limited_domestic_natural': None, 'free_shares': 1264392804.0, 'listed_a_shares': 1264392804.0, 'change_reason': '回购'}
{'change_date': '2024-09-12', 'total_shares': 1265122774.0, 'limited_shares': None, 'limited_other_domestic': None, 'limited_domestic_legal': None, 'limited_domestic_natural': None, 'free_shares': 1265122774.0, 'listed_a_shares': 1265122774.0, 'change_reason': '回购'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_share_structure_em
from em.domain.queries import StockShareStructureQuery

df = df_stock_share_structure_em(StockShareStructureQuery(code="603392", market="sh"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
         变更日期        总股本（股） 流通受限股份（股） 其他内资持股(受限)（股） 境内法人持股(受限)（股） 境内自然人持股(受限)（股）      已流通股份（股）    已上市流通A股（股） 变动原因
0  2025-12-17  1.264393e+09      None          None          None           None  1.264393e+09  1.264393e+09   回购
1  2024-09-12  1.265123e+09      None          None          None           None  1.265123e+09  1.265123e+09   回购
```
