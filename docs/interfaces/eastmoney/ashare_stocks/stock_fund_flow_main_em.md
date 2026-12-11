# 主力净流入排名接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_fund_flow/stock_fund_flow_em.py`

## 接口名称

`stock_fund_flow_main_em` / `df_stock_fund_flow_main_em`：主力净流入排名；返回今日、5日、10日主力净占比排名

## 目标地址

- <https://data.eastmoney.com/zjlx/list.html>

## 描述

东方财富数据中心主力净流入排名接口，按证券范围返回最新价、今日 / 5日 / 10日主力净占比、各周期排名和涨跌幅及所属板块。自动模式先按代码稳定翻页，收齐后按今日主力净占比降序重排并重编序号；指定 `page` 时只取该页并保留上游排序。`total` 是上游记录总数。

各周期主力净占比和涨跌幅直接保留为百分数，不做比例缩放；排名字段是对应周期上游排名。上游响应不提供这里展示的主力净额字段，因此本接口不从百分比和金额推算净额。2026-12-10 已复核全部股票、沪深A股、沪市A股、科创板、深市A股、创业板、沪市B股、深市B股八个证券范围，样本总数分别为 5304、5227、2320、620、2907、1413、41、36；排名保留上游全市场口径，不按证券范围重新编号。

## 限量 / 参数规则

应用页长限制 100；2026-12-11 以每页 100 条完整回放全部股票范围 54 页、5303 条；默认自动翻页，也可指定 page 取单页

## 输入参数 `StockMainFundFlowQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `symbol` | `str` | 否 | `"全部股票"` | 全部股票 / 沪深A股 / 沪市A股 / 科创板 / 深市A股 / 创业板 / 沪市B股 / 深市B股 |
| `page` | `int \| None` | 否 | `None` | 留空自动翻完；指定正整数时只取一页 |
| `size` | `int` | 否 | `100` | 每页条数，应用上限 100 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前结果的领域字段顺序 |
| `total` | `int` | — | 上游查询的总记录数 |
| `items` | `tuple[DataRecord, ...]` | — | page 留空时自动翻页取得完整结果；指定 page 时仅取该页。记录保留上游顺序，可用 as_dict() 读取 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `sequence` | `int` | — | 按上游排序的查询结果全局序号 |
| `code` | `str \| None` | — | 证券代码（f12） |
| `name` | `str \| None` | — | 证券简称（f14） |
| `price` | `float \| None` | 依市场 | 最新价（f2）；A 股元、沪 B 股美元、深 B 股港元 |
| `today_main_net_pct` | `float \| None` | % | 今日主力净流入净占比（f184） |
| `today_rank` | `int \| None` | 名次 | 今日排行榜名次（f225） |
| `today_change_pct` | `float \| None` | % | 今日涨跌幅（f3） |
| `five_day_main_net_pct` | `float \| None` | % | 5日主力净流入净占比（f165） |
| `five_day_rank` | `int \| None` | 名次 | 5日排行榜名次（f263） |
| `five_day_change_pct` | `float \| None` | % | 5日涨跌幅（f109） |
| `ten_day_main_net_pct` | `float \| None` | % | 10日主力净流入净占比（f175） |
| `ten_day_rank` | `int \| None` | 名次 | 10日排行榜名次（f264） |
| `ten_day_change_pct` | `float \| None` | % | 10日涨跌幅（f160） |
| `industry` | `str \| None` | — | 所属板块（f100） |

## DataFrame 列

DataFrame 按领域字段顺序提供完整中文列：序号、代码、名称、最新价、今日排行榜主力净占比、今日排行榜名次、今日排行榜涨跌幅、5日排行榜主力净占比、5日排行榜名次、5日排行榜涨跌幅、10日排行榜主力净占比、10日排行榜名次、10日排行榜涨跌幅、所属板块。空结果保留全部列；可通过 `columns` 自定义列名。

## 接口示例（领域模型）

```python
from em import stock_fund_flow_main_em
from em.domain.queries import StockMainFundFlowQuery

page = stock_fund_flow_main_em(StockMainFundFlowQuery(symbol="全部股票", page=1, size=2))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：EastMoney official data endpoint，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/fund_flow_rankings_probe.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 5304
{'sequence': 1, 'code': '200488', 'name': 'ST晨鸣B', 'price': 0.44, 'today_main_net_pct': 64.01, 'today_rank': 1, 'today_change_pct': 4.76, 'five_day_main_net_pct': 6.31, 'five_day_rank': 174, 'five_day_change_pct': 7.32, 'ten_day_main_net_pct': -5.93, 'ten_day_rank': 5539, 'ten_day_change_pct': 22.22, 'industry': '造纸'}
{'sequence': 2, 'code': '603316', 'name': '诚邦股份', 'price': 10.3, 'today_main_net_pct': 61.17, 'today_rank': 2, 'today_change_pct': 10.04, 'five_day_main_net_pct': 4.85, 'five_day_rank': 338, 'five_day_change_pct': 3.52, 'ten_day_main_net_pct': 2.29, 'ten_day_rank': 871, 'ten_day_change_pct': 12.94, 'industry': '半导体'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_fund_flow_main_em
from em.domain.queries import StockMainFundFlowQuery

df = df_stock_fund_flow_main_em(StockMainFundFlowQuery(symbol="全部股票", page=1, size=2))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
   序号      代码     名称    最新价  今日排行榜主力净占比  今日排行榜名次  今日排行榜涨跌幅  5日排行榜主力净占比  5日排行榜名次  5日排行榜涨跌幅  10日排行榜主力净占比  10日排行榜名次  10日排行榜涨跌幅 所属板块
0   1  200488  ST晨鸣B   0.44       64.01        1      4.76        6.31      174      7.32        -5.93      5539      22.22   造纸
1   2  603316   诚邦股份  10.30       61.17        2     10.04        4.85      338      3.52         2.29       871      12.94  半导体
```

> 黄金样本：`tests/fixtures/eastmoney/fund_flow_rankings_probe.json` ｜ 最近人工校验：2026-12-11

## 使用限制

2026-12-11 09:07（开盘前）经正式公开入口完整回放全部股票范围 54 页、5303 条，验证自动翻页、代码唯一性、总数和序号，证据见 [全量分页样本](../../../../tests/fixtures/eastmoney/fund_flow_rankings_full_validation_2026-12-11.json.gz)；该时段今日主力净占比为空，数值与八个证券范围由 2026-12-10 参数矩阵验证。每页 100 条是应用限制，超过 100 会在请求前报错，上游硬上限未单独测定；盘中排行跨页变化可能触发完整性错误，异常的 `partial` 保留已取部分。
