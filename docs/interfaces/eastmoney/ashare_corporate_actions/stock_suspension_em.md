# A 股停复牌信息

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_suspension/stock_suspension_em.py`

## 接口名称

`stock_suspension_em` / `df_stock_suspension_em`：A 股停牌时间、原因、期限与预计复牌日期；日期留空取北京时间今天

## 目标地址

- <https://data.eastmoney.com/tfpxx/>

## 描述

查询指定日期关联的 A 股停复牌事件，包含停牌原因、停牌期限、所属市场和预计复牌日期。日期留空取北京时间今天；休市日也按该日查询，不自动回退到最近交易日。接口返回 `DataRecordPage` 并自动翻页。

上游 `DATETIME` 会包含预计在查询日复牌的记录，也曾混入查询日之后才开始的停牌。接口在正式请求中同时限定停牌开始日不得晚于查询日，避免返回未来才开始的停牌，且保留上游总数与分页口径。它返回当日关联事件，不能直接当作“当日全天仍停牌的证券名单”；`suspend_end_date` 可能早于查询日，`expected_resume_date` 只是上游预计日期，空值不补造。

2026-12-06 实测核对了 2024-01-02、2026-12-02、2026-12-04 和默认日期，分别返回 3、9、7、3 条，全部停牌开始日不晚于查询日。2026-12-02 的科蓝软件预计当日复牌，因此保留；尚未开始的镇洋发展和 *ST田野被排除。历史查询依据当前上游记录，不能还原历史时点已知信息或保证覆盖所有历史事件。采集证据、明确期望值与限制见 [日期行为验收记录](../../../corporate-action-dates-validation-2026-12-06.md)。

按证券代码与停牌开始时间检查记录身份；重复页、缺页或总数漂移整轮重取一次后仍不完整时抛 `IncompleteReportError`，异常 `partial` 保留最后一轮领域记录。

完整分页真网复核、字段缺失防护和质量检查见 [新增接口全量复核记录](../../../corporate-actions-revalidation-2026-12-07.md)。

## 输入参数 `StockSuspensionQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `date` | `str \| None` | 否 | `None` | 查询日期 YYYYMMDD；留空取北京时间今天，含当日预计复牌的记录 |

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

查询日期、代码等文本参数传入数字、布尔值、列表等错误类型会在创建 HTTP 客户端前抛 `ValueError`；可选文本参数只把 `None` 或空字符串视为留空。自定义列名不得彼此重名，也不得与保留的默认列名冲突，冲突时抛 `ValueError`，空结果同样校验。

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

> 来源：东方财富，采集于 2026-12-07。[原始请求与响应](../../../../tests/fixtures/eastmoney/corporate_actions.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
total: 9
{'code': '000698', 'name': 'ST沈化', 'suspend_start_date': '2026-12-02', 'suspend_end_date': '2026-12-02', 'duration': '停牌一天', 'reason': '刊登重要公告', 'market': '深交所主板', 'expected_resume_date': '2026-12-03'}
{'code': '300663', 'name': '科蓝软件', 'suspend_start_date': '2026-12-01', 'suspend_end_date': '2026-12-01', 'duration': '停牌一天', 'reason': '刊登重要公告', 'market': '深交所风险警示板', 'expected_resume_date': '2026-12-02'}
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
       代码    名称        停牌日期       停牌截止日  停牌期限    停牌原因        市场       预计复牌日
0  000698  ST沈化  2026-12-02  2026-12-02  停牌一天  刊登重要公告     深交所主板  2026-12-03
1  300663  科蓝软件  2026-12-01  2026-12-01  停牌一天  刊登重要公告  深交所风险警示板  2026-12-02
```
