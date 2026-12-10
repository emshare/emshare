# 个股研报接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_research/stock_research_report/stock_research_report_em.py`

## 接口名称

`stock_research_report_em` / `df_stock_research_report_em`：指定 A 股的个股研报与滚动盈利预测；从 2000 年起自动翻页取全量

## 目标地址

- <https://data.eastmoney.com/report/stock.jshtml>

## 描述

对应 `reportapi.eastmoney.com/report/list` 的个股研报接口，按代码读取，时间范围固定为 2000-01-01 至下一自然年 1 月 1 日。默认每页 100 条并自动翻完；设置 `page` 时仅返回指定一页。`total` 是上游 `hits` 总数。接口逐页核对 `hits`、`TotalPage`、`currentYear` 和响应页码，按页序合并、用 `infoCode` 检查跨页身份重复，完整收齐后才返回；中途断连、元数据漂移或重复身份会显式报错并保留已取部分。`sequence` 是合并结果中的全局序号。

上游盈利预测列按当前年度滚动命名；接口保留 `currentYear` 为 `forecast_base_year`，并映射本年度、下一年度和下两年度的 EPS（元 / 股）与 PE（倍）。发布日期保留日期部分，报告链接按实际 `infoCode` 构造。上游报告可能缺少盈利预测值，映射保留为空值。2026-12-10 复核 `code="600519"` 返回 `hits=783`、首页 2 条；全量 000001 仍为 227 条三页。

## 限量 / 参数规则

默认 `size=100`（上游实际页长上限），自动按 pageNo 翻完所有页；上游实测总数为 227 条时按 100 / 100 / 27 三页返回。`size` 取值为 1 至 100，控制单页请求大小，完整响应仍按 `hits` 总数合并。

## 输入参数 `StockResearchReportQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str` | 否 | `"000001"` | 6 位 A 股代码 |
| `page` | `int \| None` | 否 | `None` | 留空自动翻完；指定正整数时只取对应上游页 |
| `size` | `int` | 否 | `100` | 上游页长，必须为正整数；实际最大页长为100 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前结果的领域字段顺序 |
| `total` | `int` | — | 上游查询的总记录数 |
| `items` | `tuple[DataRecord, ...]` | — | page 留空时自动翻页取得完整结果；指定 page 时仅取该页。记录保留上游顺序，可用 as_dict() 读取 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `sequence` | `int` | — | 查询结果中的全局序号，按页码连续编号；显式请求后续页时保留其全局位置 |
| `code` | `str \| None` | — | 股票代码（stockCode） |
| `name` | `str \| None` | — | 股票简称（stockName） |
| `title` | `str \| None` | — | 研报标题（title） |
| `rating` | `str \| None` | — | 东财评级（emRatingName） |
| `organization` | `str \| None` | — | 机构简称（orgSName） |
| `monthly_report_count` | `int \| None` | 篇 | 近一月个股研报数（count） |
| `forecast_base_year` | `int` | 年 | 上游 currentYear，滚动预测字段的基准年 |
| `eps_this_year` | `float \| None` | 元/股 | 基准年度预测每股收益（predictThisYearEps） |
| `pe_this_year` | `float \| None` | 倍 | 基准年度预测市盈率（predictThisYearPe） |
| `eps_next_year` | `float \| None` | 元/股 | 下一年度预测每股收益（predictNextYearEps） |
| `pe_next_year` | `float \| None` | 倍 | 下一年度预测市盈率（predictNextYearPe） |
| `eps_year_after_next` | `float \| None` | 元/股 | 下两年度预测每股收益（predictNextTwoYearEps） |
| `pe_year_after_next` | `float \| None` | 倍 | 下两年度预测市盈率（predictNextTwoYearPe） |
| `industry` | `str \| None` | — | 行业（indvInduName） |
| `publish_date` | `str \| None` | — | 发布日期 YYYY-MM-DD（publishDate） |
| `pdf_url` | `str \| None` | — | 由 infoCode 拼接的报告 PDF 地址 |

## DataFrame 列

默认列为：序号 / 股票代码 / 股票简称 / 报告名称 / 东财评级 / 机构 / 近一月个股研报数 / 预测基准年度 / 本年度预测收益 / 本年度预测市盈率 / 下一年度预测收益 / 下一年度预测市盈率 / 下两年度预测收益 / 下两年度预测市盈率 / 行业 / 日期 / 报告PDF链接。顺序对应领域字段；空结果保留完整列，可用 `columns` 按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import stock_research_report_em
from em.domain.queries import StockResearchReportQuery

page = stock_research_report_em(StockResearchReportQuery(code="000001", page=1, size=2))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：EastMoney Research API，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/research_reports_live.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 227
{'sequence': 1, 'code': '000001', 'name': '平安银行', 'title': '平安银行2026年中报点评：净息差企稳，财富管理带动中收增长', 'rating': '买入', 'organization': '太平洋', 'monthly_report_count': 0, 'forecast_base_year': 2026, 'eps_this_year': 2.15, 'pe_this_year': 5.17, 'eps_next_year': 2.28, 'pe_next_year': 4.87, 'eps_year_after_next': 2.4, 'pe_year_after_next': 4.64, 'industry': '银行Ⅱ', 'publish_date': '2026-08-25', 'pdf_url': 'https://pdf.dfcfw.com/pdf/H3_AP202608251828402313_1.pdf'}
{'sequence': 2, 'code': '000001', 'name': '平安银行', 'title': '2026年中报点评：资产质量改善', 'rating': '中性', 'organization': '国信证券', 'monthly_report_count': 0, 'forecast_base_year': 2026, 'eps_this_year': 2.13, 'pe_this_year': 5.2, 'eps_next_year': 2.16, 'pe_next_year': 5.1, 'eps_year_after_next': 2.19, 'pe_year_after_next': 5.1, 'industry': '银行Ⅱ', 'publish_date': '2026-08-16', 'pdf_url': 'https://pdf.dfcfw.com/pdf/H3_AP202608161828030027_1.pdf'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_research_report_em
from em.domain.queries import StockResearchReportQuery

df = df_stock_research_report_em(StockResearchReportQuery(code="000001", page=1, size=2))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
   序号    股票代码  股票简称                            报告名称 东财评级    机构  近一月个股研报数  预测基准年度  本年度预测收益  本年度预测市盈率  下一年度预测收益  下一年度预测市盈率  下两年度预测收益  下两年度预测市盈率   行业  \
0   1  000001  平安银行  平安银行2026年中报点评：净息差企稳，财富管理带动中收增长   买入   太平洋         0    2026     2.15      5.17      2.28       4.87      2.40       4.64  银行Ⅱ
1   2  000001  平安银行                2026年中报点评：资产质量改善   中性  国信证券         0    2026     2.13      5.20      2.16       5.10      2.19       5.10  银行Ⅱ

           日期                                                  报告PDF链接
0  2026-08-25  https://pdf.dfcfw.com/pdf/H3_AP202608251828402313_1.pdf
1  2026-08-16  https://pdf.dfcfw.com/pdf/H3_AP202608161828030027_1.pdf
```

> 黄金样本：`tests/fixtures/eastmoney/research_reports_live.json` ｜ 最近人工校验：2026-12-07
