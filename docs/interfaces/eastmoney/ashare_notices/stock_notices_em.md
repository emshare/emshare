# A 股与科创板公告统一查询接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_notices/stock_notice/stock_notice_em.py`

## 接口名称

`stock_notices_em` / `df_stock_notices_em`：沪深京 A 股及科创板公告索引，可按公告类型、代码和日期范围过滤并返回详情链接；日期留空取最近一个有公告的完整自然日（跳过今天）

查询沪深京 A 股与科创板公告索引。`code` 留空查询市场公告；`ann_type` 选择 `A` 全部 A 股或 `KCB` 科创板；日期为 `YYYYMMDD`，支持公告类型 `全部`、`财务报告`、`融资公告`、`风险提示`、`信息变更`、`重大事项`、`资产重组`、`持股变动`。接口返回公告标题、类型、日期、证券代码、简称和详情 URL，自动按 `total_hits` 翻页。

## 目标地址

- <https://data.eastmoney.com/notices/>

## 描述

按证券代码、公告板块、公告类型和日期范围查询 A 股公告索引，返回标题、类型、日期、证券代码、简称和详情 URL。数据来自东方财富公告接口，`ann_type=A` 对应全部 A 股、`ann_type=KCB` 对应科创板；自动按 `total_hits` 翻页，不返回公告全文。科创板 `total_hits` 被上游截断为 50000（每页 100 条时最多 500 页），不能据此枚举科创板全部历史公告。

## 参数、日期与分页

`code`、`start_date`、`end_date` 默认 `None`，`notice_type` 默认“全部”，`ann_type` 默认 `A`。`code` 必须是 6 位 A 股代码，`ann_type` 只接受 `A` / `KCB`（大小写与首尾空白会归一）。日期必须为有效日历日期 `YYYYMMDD`，范围包含起止两天；两端留空时从北京时间今天向前查找最近一个有公告的完整自然日（跳过今天），再只取该日；只给起始取到北京时间今天；只给结束只取当天。格式错误、日期不存在、起始晚于结束均抛 `ValueError`。

`notice_type` 过滤使用上游一级分类；返回条目的 `notice_type` 是二级分类，例如选择“财务报告”会包含分配预案、半年度报告等子类。

## 输入参数 `StockNoticeQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `code` | `str \| None` | 否 | `None` | 6 位 A 股代码；留空查询市场公告 |
| `ann_type` | `str` | 否 | `"A"` | 公告板块：A 全部 A 股 / KCB 科创板；科创板 total_hits 上游截断为 50000 |
| `notice_type` | `str` | 否 | `"全部"` | 全部 / 财务报告 / 融资公告 / 风险提示 / 信息变更 / 重大事项 / 资产重组 / 持股变动 |
| `start_date` | `str \| None` | 否 | `None` | 起始日期 YYYYMMDD；两端留空取最近一个有公告的完整自然日（跳过今天），只给起始取到北京时间今天 |
| `end_date` | `str \| None` | 否 | `None` | 结束日期 YYYYMMDD；两端留空取最近一个有公告的完整自然日（跳过今天），只给结束只取那一天，范围包含两端 |

## 输出参数 `ReportPage[StockNotice]`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `total` | `int` | 本次日期范围内上游 total_hits |
| `items` | `tuple[StockNotice, ...]` | 解析后的公告元组，按上游顺序合并 |

每页 100 条；有明确日期时首页只取一次，再取第 2 页至末页；日期都留空时先多取一次用于确定最近公告日。零条结果不继续翻页，恰好 100 条不额外请求第 2 页。

每条公告采用第一个分类；单证券公告使用该证券，多证券公告采用第一个 A 股证券。缺少分类、可选证券、证券代码或公告编码的记录跳过，故 `len(items)` 可以小于 `total`。

## DataFrame 列

所有输出均为文本，日期为 `YYYY-MM-DD`，没有金额或比例列。DataFrame 使用下表中文列名与顺序，`columns={"title": "标题"}` 可单独改名，其他列保留默认中文名；空结果仍保留六列。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

### notices

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `codes[].stock_code` | — | 代码 |
| `name` | `codes[].short_name` | — | 名称 |
| `title` | `title` | — | 公告标题 |
| `notice_type` | `columns[0].column_name` | — | 公告类型 |
| `notice_date` | `notice_date` | — | 公告日期 |
| `url` | `art_code` | — | 网址，由证券代码与公告编码构造详情地址 |

## 接口示例（领域模型）

```python
from em import stock_notices_em
from em.domain.queries import StockNoticeQuery

print("A 股公告（ann_type=A）")
page = stock_notices_em(StockNoticeQuery(code="600519", start_date="20260101", end_date="20261202"))
for notice in page.items[:2]:
    print(notice.notice_date, notice.title, notice.url)

print()
print("科创板公告（ann_type=KCB）")
page = stock_notices_em(StockNoticeQuery(ann_type="KCB"))
for notice in page.items[:2]:
    print(notice.notice_date, notice.title, notice.url)
```

## 数据示例（领域模型）

```text
A 股公告（ann_type=A）
StockNotice(code='600519', name='贵州茅台', title='贵州茅台:贵州茅台第五届董事会2026年度第八次会议决议公告', notice_type='分配预案', notice_date='2026-11-28', url='https://data.eastmoney.com/notices/detail/600519/AN202611271832113732.html')
StockNotice(code='600519', name='贵州茅台', title='贵州茅台:贵州茅台2026年中期利润分配方案公告', notice_type='分配预案', notice_date='2026-11-28', url='https://data.eastmoney.com/notices/detail/600519/AN202611271832113728.html')

科创板公告（ann_type=KCB）
StockNotice(code='688523', name='航天环宇', title='航天环宇:关于湖南航天环宇通信科技股份有限公司向特定对象发行股票申请文件的审核问询函的回复', notice_type='回复问询函公告', notice_date='2026-12-12', url='https://data.eastmoney.com/notices/detail/688523/AN202612111832635328.html')
StockNotice(code='688523', name='航天环宇', title='航天环宇:天职国际会计师事务所关于湖南航天环宇通信科技股份有限公司向特定对象发行股票申请文件的审核问询函的回复', notice_type='会计师事务所问询函回复公告', notice_date='2026-12-12', url='https://data.eastmoney.com/notices/detail/688523/AN202612111832635326.html')
```

## 接口示例（DataFrame）

```python
from em import df_stock_notices_em
from em.domain.queries import StockNoticeQuery

print("A 股公告（ann_type=A）")
df = df_stock_notices_em(
    StockNoticeQuery(code="600519", start_date="20260101", end_date="20261202")
)
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("科创板公告（ann_type=KCB）")
df = df_stock_notices_em(StockNoticeQuery(ann_type="KCB"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
A 股公告（ann_type=A）
       代码    名称                            公告标题  公告类型        公告日期                                                                          网址
0  600519  贵州茅台  贵州茅台:贵州茅台第五届董事会2026年度第八次会议决议公告  分配预案  2026-11-28  https://data.eastmoney.com/notices/detail/600519/AN202611271832113732.html
1  600519  贵州茅台        贵州茅台:贵州茅台2026年中期利润分配方案公告  分配预案  2026-11-28  https://data.eastmoney.com/notices/detail/600519/AN202611271832113728.html

科创板公告（ann_type=KCB）
       代码    名称                                                     公告标题           公告类型        公告日期                                                                          网址
0  688523  航天环宇            航天环宇:关于湖南航天环宇通信科技股份有限公司向特定对象发行股票申请文件的审核问询函的回复        回复问询函公告  2026-12-12  https://data.eastmoney.com/notices/detail/688523/AN202612111832635328.html
1  688523  航天环宇  航天环宇:天职国际会计师事务所关于湖南航天环宇通信科技股份有限公司向特定对象发行股票申请文件的审核问询函的回复  会计师事务所问询函回复公告  2026-12-12  https://data.eastmoney.com/notices/detail/688523/AN202612111832635326.html
```
