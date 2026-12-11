# 机构调研接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_research/institution_research/institution_research_em.py`

## 接口名称

`institution_research_em` / `df_institution_research_em`：机构调研明细或机构调研统计；调研明细按调研日期筛选，统计按公告日期筛选

## 目标地址

- <https://data.eastmoney.com/jgdy/xx.html>

## 描述

机构调研数据来自东方财富数据中心 `RPT_ORG_SURVEY` 与 `RPT_ORG_SURVEYNEW`。detail 按调研日期严格下界筛选，statistics 按公告日期严格下界筛选；报价由上游 `quoteColumns` 返回为 `CLOSE_PRICE` / `CHANGE_RATE`。返回 `DataRecordPage`，自动翻页并检查总数与记录身份；留空日期使用北京时间最近 30 天作为本地有界默认窗口。真实响应中的机构类型、调研人员和地点允许为空。

## dataset 与条件

详见下表。

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `detail` | 调研明细 | `date` 下界按调研日期，严格大于该日 |
| `statistics` | 调研统计 | `date` 下界按公告日期，严格大于该日 |

## 限量 / 参数规则

detail 50 条/页；statistics 500 条/页；自动翻页。留空日期时 detail 取最近 30 天、statistics 取最近 30 天公告；无参调用会翻完全部页（detail 当前约 1.1 万条 / 227 页），建议按需传 `limit` 控制。

## 输入参数 `InstitutionResearchQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"detail"` | detail 调研明细 / statistics 调研统计 |
| `date` | `str \| None` | 否 | `None` | 严格下界 YYYYMMDD；detail 对应调研日期，statistics 对应公告日期；留空取滚动近期窗口 |
| `limit` | `int \| None` | 否 | `None` | 最多返回条数；None 或 0 表示不限制 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## 字段映射

### detail

报表：`RPT_ORG_SURVEY`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 证券代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 证券简称 |
| `latest_price` | `CLOSE_PRICE` | 元 | 查询时点最新价 |
| `change_pct` | `CHANGE_RATE` | % | 查询时点涨跌幅 |
| `institution` | `RECEIVE_OBJECT` | — | 调研机构 |
| `institution_type` | `ORG_TYPE` | — | 机构类型 |
| `investigators` | `INVESTIGATORS` | — | 调研人员 |
| `reception_method` | `RECEIVE_WAY_EXPLAIN` | — | 接待方式 |
| `receptionist` | `RECEPTIONIST` | — | 接待人员 |
| `venue` | `RECEIVE_PLACE` | — | 接待地点 |
| `research_date` | `RECEIVE_START_DATE` | — | 调研日期 |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |

### statistics

报表：`RPT_ORG_SURVEYNEW`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 证券代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 证券简称 |
| `latest_price` | `CLOSE_PRICE` | 元 | 查询时点最新价 |
| `change_pct` | `CHANGE_RATE` | % | 查询时点涨跌幅 |
| `institution_count` | `SUM` | 家 | 接待机构数量 |
| `reception_method` | `RECEIVE_WAY_EXPLAIN` | — | 接待方式 |
| `receptionist` | `RECEPTIONIST` | — | 接待人员 |
| `venue` | `RECEIVE_PLACE` | — | 接待地点 |
| `research_date` | `RECEIVE_START_DATE` | — | 接待日期 |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |

## DataFrame 列

默认 DataFrame 使用完整中文列名，顺序与当前 dataset 的 `fields` 一致；`columns` 可按领域字段覆盖名称，空结果仍保留完整列头。

## 接口示例（领域模型）

```python
from em import institution_research_em
from em.domain.queries import InstitutionResearchQuery

print("机构调研明细（detail）")
page = institution_research_em(InstitutionResearchQuery(dataset="detail", date="20261125", limit=2))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("机构调研统计（statistics）")
page = institution_research_em(
    InstitutionResearchQuery(dataset="statistics", date="20261101", limit=2)
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-08。[原始请求与响应](../../../../tests/fixtures/eastmoney/research_holdings_behavior.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
机构调研明细（detail）
total: 3298
{'code': '600159', 'name': '大龙地产', 'latest_price': 2.12, 'change_pct': 5.47, 'institution': '投资者', 'institution_type': None, 'investigators': None, 'reception_method': '业绩说明会', 'receptionist': '公司董事、总经理 范学朋,董事、董事会秘书 刘宗,财务总监 贾子婷,独立董事 张小军', 'venue': '上海证券交易所上证路演中心(网址:https://roadshow.sseinfo.com/)', 'research_date': '2026-12-08', 'notice_date': '2026-12-09'}
{'code': '002115', 'name': '三维通信', 'latest_price': 8.25, 'change_pct': 5.1, 'institution': '中德证券', 'institution_type': '证券公司', 'investigators': None, 'reception_method': '特定对象调研,现场参观', 'receptionist': '投关经理 缪哲', 'venue': '三维大厦2楼会议室', 'research_date': '2026-12-08', 'notice_date': '2026-12-08'}

机构调研统计（statistics）
total: 2725
{'code': '600159', 'name': '大龙地产', 'latest_price': 2.12, 'change_pct': 5.47, 'institution_count': 1, 'reception_method': '业绩说明会', 'receptionist': '公司董事、总经理 范学朋,董事、董事会秘书 刘宗,财务总监 贾子婷,独立董事 张小军', 'venue': '上海证券交易所上证路演中心(网址:https://roadshow.sseinfo.com/)', 'research_date': '2026-12-08', 'notice_date': '2026-12-09'}
{'code': '002531', 'name': '天顺风能', 'latest_price': 5.6, 'change_pct': 10.02, 'institution_count': 78, 'reception_method': '特定对象调研,电话会议', 'receptionist': '董秘 朱彬,IR总监 邓子龙', 'venue': '线上', 'research_date': '2026-12-08', 'notice_date': '2026-12-08'}
```

## 接口示例（DataFrame）

```python
from em import df_institution_research_em
from em.domain.queries import InstitutionResearchQuery

print("机构调研明细（detail）")
df = df_institution_research_em(
    InstitutionResearchQuery(dataset="detail", date="20261125", limit=2)
)
print(df.to_string(na_rep="None"))

print()
print("机构调研统计（statistics）")
df = df_institution_research_em(
    InstitutionResearchQuery(dataset="statistics", date="20261101", limit=2)
)
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
机构调研明细（detail）
       代码    名称   最新价   涨跌幅  调研机构  机构类型  调研人员         接待方式                                        接待人员                                             接待地点        调研日期        公告日期
0  600159  大龙地产  2.12  5.47   投资者  None  None        业绩说明会  公司董事、总经理 范学朋,董事、董事会秘书 刘宗,财务总监 贾子婷,独立董事 张小军  上海证券交易所上证路演中心(网址:https://roadshow.sseinfo.com/)  2026-12-08  2026-12-09
1  002115  三维通信  8.25  5.10  中德证券  证券公司  None  特定对象调研,现场参观                                     投关经理 缪哲                                        三维大厦2楼会议室  2026-12-08  2026-12-08

机构调研统计（statistics）
       代码    名称   最新价    涨跌幅  接待机构数量         接待方式                                        接待人员                                             接待地点        接待日期        公告日期
0  600159  大龙地产  2.12   5.47       1        业绩说明会  公司董事、总经理 范学朋,董事、董事会秘书 刘宗,财务总监 贾子婷,独立董事 张小军  上海证券交易所上证路演中心(网址:https://roadshow.sseinfo.com/)  2026-12-08  2026-12-09
1  002531  天顺风能  5.60  10.02      78  特定对象调研,电话会议                              董秘 朱彬,IR总监 邓子龙                                               线上  2026-12-08  2026-12-08
```

> 黄金样本：`tests/fixtures/eastmoney/research_holdings_behavior.json` ｜ 最近人工校验：2026-12-08
