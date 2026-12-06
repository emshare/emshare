# A 股停复牌信息

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_suspension_em.py`

## 接口名称

`stock_suspension_em` / `df_stock_suspension_em`：A 股停牌时间、原因、期限与预计复牌日期；日期留空取上游最近数据日

## 目标地址

- <https://data.eastmoney.com/tfpxx/>

## 描述

查询指定交易日的 A 股停复牌信息，包含停牌原因、停牌期限、所属市场和预计复牌日期。日期留空时先查询上游最新数据日。2026-12-06 实测传入 date="20261202" 时，首行停牌开始日期仍为 2026-12-07；以下保留实际响应，此样本不能证明历史日期筛选有效。接口返回 `DataRecordPage` 并自动翻页。

## 输入参数 `StockSuspensionQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `date` | `str \| None` | 否 | `None` | 交易日期 YYYYMMDD；留空取最近数据日 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前 dataset 的领域字段顺序 |
| `total` | `int` | — | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | — | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

`DataRecord` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 股票代码（`ALL[0]`） |
| `name` | `str \| None` | — | 股票简称（`ALL[1]`） |
| `suspend_start_date` | `str \| None` | — | 停牌开始日期（`ALL[2]`） |
| `suspend_end_date` | `str \| None` | — | 停牌截止日期（`ALL[3]`） |
| `duration` | `str \| None` | — | 停牌期限（`ALL[4]`） |
| `reason` | `str \| None` | — | 停牌原因（`ALL[5]`） |
| `market` | `str \| None` | — | 所属市场（`ALL[6]`） |
| `expected_resume_date` | `str \| None` | — | 预计复牌日期（`ALL[8]`） |

## DataFrame 列

DataFrame 默认使用完整中文列，顺序与领域字段一致，可通过 `columns={"code": "证券代码"}` 改名；空结果保留列。日期输出 `YYYY-MM-DD`，未知日期和缺失值保持 `None`。

## 接口示例（领域模型）

```python
from em import stock_suspension_em
from em.domain.queries import StockSuspensionQuery

page = stock_suspension_em(StockSuspensionQuery(date="20261202"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-06。[原始请求与响应](../../../../tests/fixtures/eastmoney/corporate_actions.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 12
{'code': '920023', 'name': '*ST田野', 'suspend_start_date': '2026-12-07', 'suspend_end_date': '2026-12-07', 'duration': '停牌一天', 'reason': '刊登重要公告', 'market': '北京证券交易所', 'expected_resume_date': '2026-12-08'}
{'code': '603213', 'name': '镇洋发展', 'suspend_start_date': '2026-12-04', 'suspend_end_date': None, 'duration': '连续停牌', 'reason': '刊登重要公告', 'market': '上交所主板', 'expected_resume_date': None}
```

## 接口示例（DataFrame）

```python
from em import df_stock_suspension_em
from em.domain.queries import StockSuspensionQuery

df = df_stock_suspension_em(StockSuspensionQuery(date="20261202"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
       代码     名称        停牌日期       停牌截止日  停牌期限    停牌原因       市场       预计复牌日
0  920023  *ST田野  2026-12-07  2026-12-07  停牌一天  刊登重要公告  北京证券交易所  2026-12-08
1  603213   镇洋发展  2026-12-04        None  连续停牌  刊登重要公告    上交所主板        None
```
