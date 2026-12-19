# A 股主营构成接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_financial_statements/stock_business_composition/stock_business_composition_em.py`

## 接口名称

`stock_business_composition_em` / `df_stock_business_composition_em`：单只 A 股主营构成；按产品分类、产品、地区等口径返回收入、成本、利润、比例与毛利率

## 目标地址

- <https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SH600519#/jyfx/zygcfx>

## 描述

数据来自东方财富 F10 主营构成，使用 `BusinessAnalysis/PageAjax` 接口。返回 `DataRecordPage`，一次请求返回上游全部报告期，按上游顺序保留产品分类、产品、地区等构成。每条记录包含报告日期、构成类型、构成名称、主营收入、收入比例、主营成本、成本比例、主营利润、利润比例、毛利率和排名。比例与毛利率为小数（0–1）。

## 限量 / 参数规则

上游单次返回全部报告期，不分页；当前样本为 38 个报告期、200 条记录。只接受 6 位 A 股代码和 sh / sz / bj 市场；非法值在创建客户端前抛 `ValueError`。查无数据时返回空 `DataRecordPage`，保留十二列字段和中文列。

## 输入参数 `StockBusinessCompositionQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"600519"` | 6 位 A 股代码 |
| `market` | `str` | 否 | `"sh"` | 市场：sh / sz / bj；必须与代码前缀匹配 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 证券代码（含市场）（`SECUCODE`） |
| `report_date` | `str` | — | 报告日期（`REPORT_DATE`） |
| `composition_type` | `str` | — | 主营构成类型（`MAINOP_TYPE`） |
| `item_name` | `str` | — | 主营构成名称（`ITEM_NAME`） |
| `main_business_income` | `float` | 元 | 主营收入（`MAIN_BUSINESS_INCOME`） |
| `income_ratio` | `float` | 小数 | 收入比例（`MBI_RATIO`） |
| `main_business_cost` | `float` | 元 | 主营成本（`MAIN_BUSINESS_COST`） |
| `cost_ratio` | `float` | 小数 | 成本比例（`MBC_RATIO`） |
| `main_business_profit` | `float` | 元 | 主营利润（`MAIN_BUSINESS_RPOFIT`） |
| `profit_ratio` | `float` | 小数 | 利润比例（`MBR_RATIO`） |
| `gross_profit_ratio` | `float` | 小数 | 毛利率（`GROSS_RPOFIT_RATIO`） |
| `rank` | `int` | — | 排名（`RANK`） |

## DataFrame 列

默认十二列中文名，顺序与领域字段一致；`columns={"item_name": "业务名称"}` 可覆盖部分列名。空结果保留列并检查列名冲突。

## 接口示例（领域模型）

```python
from em import stock_business_composition_em
from em.domain.queries import StockBusinessCompositionQuery

page = stock_business_composition_em(StockBusinessCompositionQuery(code="600519", market="sh"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-10。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_business_composition.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 200
{'code': '600519.SH', 'report_date': '2026-09-30', 'composition_type': '产品', 'item_name': '茅台酒', 'main_business_income': 112925452300.0, 'income_ratio': 0.862219, 'main_business_cost': None, 'cost_ratio': None, 'main_business_profit': None, 'profit_ratio': None, 'gross_profit_ratio': None, 'rank': 1}
{'code': '600519.SH', 'report_date': '2026-09-30', 'composition_type': '产品', 'item_name': '系列酒', 'main_business_income': 17968542700.0, 'income_ratio': 0.137195, 'main_business_cost': None, 'cost_ratio': None, 'main_business_profit': None, 'profit_ratio': None, 'gross_profit_ratio': None, 'rank': 2}
```

## 接口示例（DataFrame）

```python
from em import df_stock_business_composition_em
from em.domain.queries import StockBusinessCompositionQuery

df = df_stock_business_composition_em(StockBusinessCompositionQuery(code="600519", market="sh"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
   证券代码（含市场）        报告日期 主营构成类型 主营构成名称       主营收入（元）  收入比例（小数）  主营成本（元）  成本比例（小数）  主营利润（元）  利润比例（小数）  毛利率（小数）  排名
0  600519.SH  2026-09-30     产品    茅台酒  1.129255e+11  0.862219     None      None     None      None     None   1
1  600519.SH  2026-09-30     产品    系列酒  1.796854e+10  0.137195     None      None     None      None     None   2
```
