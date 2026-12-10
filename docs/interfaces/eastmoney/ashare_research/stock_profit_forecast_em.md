# 分析师盈利预测接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_research/stock_profit_forecast/stock_profit_forecast_em.py`

## 接口名称

`stock_profit_forecast_em` / `df_stock_profit_forecast_em`：东方财富分析师盈利预测汇总；自动翻页返回全量当前年度 EPS 与评级统计

## 目标地址

- <https://data.eastmoney.com/report/profitforecast.jshtml>

## 描述

对应东方财富数据中心 `RPT_WEB_RESPREDICT`，返回全市场或指定行业板块的分析师预测汇总。上游以证券为行，含机构评级家数和至多四组随时间滚动的年度每股收益；本接口默认自动翻页，保留上游排序、原值、空值和年度标记。`size` 控制每次请求的页长，不限制最终返回记录数。该接口是分析师盈利预测汇总，不是公司发布的业绩预告。

`YEAR_MARKn` 实测值为 `A` / `E`：样本中的 `A` 对应已实现年度，`E` 对应预测年度；`YEARn` 决定每组数据的实际年份，不能把位置编号当作固定年份。`EPSn` 是元 / 股，评级数量为空时保留 `None`，不填成零。2026-12-10 复核 `industry="白酒Ⅱ"` 筛选：上游 `filter` 精确限定 `INDUSTRY_BOARD`，返回 18 条且全部属于该行业；未筛选全量仍为 2775 条、6 页。

## 限量 / 参数规则

默认按上游每页 500 条自动翻完全部结果；设置 `page` 时仅返回指定一页。`size` 取值为 1 至 500。年度列每次随上游更新。全量结果按上游排序合并，校验页数、总数和证券代码身份；中途漂移或缺页会显式报错并保留已取部分。

## 输入参数 `StockProfitForecastQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `industry` | `str \| None` | 否 | `None` | 行业板块名称；留空查询全市场 |
| `page` | `int \| None` | 否 | `None` | 留空自动翻完；指定正整数时只取对应上游页 |
| `size` | `int` | 否 | `500` | 每页条数，必须为正整数；全量模式按此页长翻页 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前结果的领域字段顺序 |
| `total` | `int` | — | 上游查询的总记录数 |
| `items` | `tuple[DataRecord, ...]` | — | page 留空时自动翻页取得完整结果；指定 page 时仅取该页。记录保留上游顺序，可用 as_dict() 读取 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 股票代码（SECURITY_CODE） |
| `name` | `str \| None` | — | 股票简称（SECURITY_NAME_ABBR） |
| `research_count` | `int \| None` | 篇 | 研报数（RATING_ORG_NUM） |
| `buy_rating_count` | `int \| None` | 篇 | 买入评级机构数（RATING_BUY_NUM） |
| `add_rating_count` | `int \| None` | 篇 | 增持评级机构数（RATING_ADD_NUM） |
| `neutral_rating_count` | `int \| None` | 篇 | 中性评级机构数（RATING_NEUTRAL_NUM） |
| `reduce_rating_count` | `int \| None` | 篇 | 减持评级机构数（RATING_REDUCE_NUM） |
| `sell_rating_count` | `int \| None` | 篇 | 卖出评级机构数（RATING_SALE_NUM） |
| `year_1` | `int \| None` | 年 | 第 1 组预测年度（YEAR1） |
| `year_mark_1` | `str \| None` | — | 年度 1 标记；上游 A 表示实际、E 表示预测（YEAR_MARK1） |
| `eps_1` | `float \| None` | 元/股 | 年度 1 每股收益（EPS1） |
| `year_2` | `int \| None` | 年 | 第 2 组预测年度（YEAR2） |
| `year_mark_2` | `str \| None` | — | 年度 2 标记；上游 A 表示实际、E 表示预测（YEAR_MARK2） |
| `eps_2` | `float \| None` | 元/股 | 年度 2 每股收益（EPS2） |
| `year_3` | `int \| None` | 年 | 第 3 组预测年度（YEAR3） |
| `year_mark_3` | `str \| None` | — | 年度 3 标记；上游 A 表示实际、E 表示预测（YEAR_MARK3） |
| `eps_3` | `float \| None` | 元/股 | 年度 3 每股收益（EPS3） |
| `year_4` | `int \| None` | 年 | 第 4 组预测年度（YEAR4） |
| `year_mark_4` | `str \| None` | — | 年度 4 标记；上游 A 表示实际、E 表示预测（YEAR_MARK4） |
| `eps_4` | `float \| None` | 元/股 | 年度 4 每股收益（EPS4） |
| `industry` | `str \| None` | — | 行业板块（INDUSTRY_BOARD） |

## DataFrame 列

默认列为：股票代码 / 股票简称 / 研报数 / 买入评级数 / 增持评级数 / 中性评级数 / 减持评级数 / 卖出评级数 / 预测年度1 / 年度1口径 / 年度1每股收益 / 预测年度2 / 年度2口径 / 年度2每股收益 / 预测年度3 / 年度3口径 / 年度3每股收益 / 预测年度4 / 年度4口径 / 年度4每股收益 / 行业。顺序对应领域字段；空结果保留完整列，可用 `columns` 按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import stock_profit_forecast_em
from em.domain.queries import StockProfitForecastQuery

page = stock_profit_forecast_em(StockProfitForecastQuery(page=1, size=2))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：EastMoney Data Center，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/research_reports_live.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 2775
{'code': '600519', 'name': '贵州茅台', 'research_count': 43, 'buy_rating_count': 34, 'add_rating_count': 9, 'neutral_rating_count': None, 'reduce_rating_count': None, 'sell_rating_count': None, 'year_1': 2025, 'year_mark_1': 'A', 'eps_1': 65.851754826108, 'year_2': 2026, 'year_mark_2': 'E', 'eps_2': 66.897906976744, 'year_3': 2027, 'year_mark_3': 'E', 'eps_3': 70.823023255814, 'year_4': 2028, 'year_mark_4': 'E', 'eps_4': 74.834285714286, 'industry': '白酒Ⅱ'}
{'code': '600887', 'name': '伊利股份', 'research_count': 40, 'buy_rating_count': 31, 'add_rating_count': 9, 'neutral_rating_count': None, 'reduce_rating_count': None, 'sell_rating_count': None, 'year_1': 2025, 'year_mark_1': 'A', 'eps_1': 1.828380563048, 'year_2': 2026, 'year_mark_2': 'E', 'eps_2': 1.605205128205, 'year_3': 2027, 'year_mark_3': 'E', 'eps_3': 2.075769230769, 'year_4': 2028, 'year_mark_4': 'E', 'eps_4': 2.229026315789, 'industry': '饮料乳品'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_profit_forecast_em
from em.domain.queries import StockProfitForecastQuery

df = df_stock_profit_forecast_em(StockProfitForecastQuery(page=1, size=2))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
     股票代码  股票简称  研报数  买入评级数  增持评级数 中性评级数 减持评级数 卖出评级数  预测年度1 年度1口径    年度1每股收益  预测年度2 年度2口径    年度2每股收益  预测年度3 年度3口径    年度3每股收益  预测年度4 年度4口径    年度4每股收益    行业
0  600519  贵州茅台   43     34      9  None  None  None   2025     A  65.851755   2026     E  66.897907   2027     E  70.823023   2028     E  74.834286   白酒Ⅱ
1  600887  伊利股份   40     31      9  None  None  None   2025     A   1.828381   2026     E   1.605205   2027     E   2.075769   2028     E   2.229026  饮料乳品
```

> 黄金样本：`tests/fixtures/eastmoney/research_reports_live.json` ｜ 最近人工校验：2026-12-07
