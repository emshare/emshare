# F10 十大股东接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_shareholders/shareholder_top10/shareholder_top10_em.py`

## 接口名称

`shareholder_top10_em` / `df_shareholder_top10_em`：F10 单股十大股东与十大流通股东；按 6 位 A 股代码与季末报告期查询

## 目标地址

- <https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/Index?type=web&code=SH600519#sdgd-0>

## 描述

查询东方财富 F10 个股股东研究页面的单股前十大股东（`holding`）与前十大流通股东（`free_holding`）。上游按 6 位股票代码与报告期返回最多 10 条股东记录，接口自动补 SH / SZ / BJ 市场前缀、校验季末报告期并返回 `DataRecordPage`。十大股东含占总股本持股比例，十大流通股东含股东性质与占总流通股本持股比例；增减列按上游文本原样保留（可能为“不变”“新进”或数字字符串），不做数值猜测。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `holding` | 十大股东 | 必须提供 6 位 `code` 与季末 `report_date` |
| `free_holding` | 十大流通股东 | 必须提供 6 位 `code` 与季末 `report_date` |

## 限量 / 参数规则

单次调用返回全部结果，无分页；每组最多 10 条。`code` 必须是 6 位数字 A 股代码，本地按前缀补 `SH` / `SZ` / `BJ` 后请求。`report_date` 使用 `YYYYMMDD` 且必须是季末（`0331` / `0630` / `0930` / `1231`），留空取北京时间今天之前最近已结束季末；查无该报告期数据时返回空页并保留字段结构。上游只返回前 10 名，不是全部股东。

## 输入参数 `ShareholderTop10Query`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"holding"` | holding 十大股东 / free_holding 十大流通股东 |
| `code` | `str` | 否 | `"600519"` | 6 位 A 股代码（自动补 SH / SZ / BJ 市场前缀） |
| `report_date` | `str \| None` | 否 | `None` | 报告期 YYYYMMDD，必须为季末（0331 / 0630 / 0930 / 1231）；留空取最近已结束季末 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

默认按 dataset 输出完整中文列，顺序与 `fields` 一致；`columns={"code": "股票代码"}` 可改名，未指定字段保留默认中文列，空结果也保留列。数值缺失为 `NaN`，文本/日期缺失为 `None`。十大股东与流通股东均保留证券代码、股票代码、报告期、名次、股东名称、股份类型、持股数、持股比例、增减与变动比率；`free_holding` 额外包含股东性质。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

股数单位为股，比例为百分数（%）；`shares_change` 保留上游原文。`secucode` 由上游 `SECUCODE` 提供并带市场后缀。

### holding

报表：`PageSDGD`（F10 十大股东）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 带市场后缀的证券代码 |
| `code` | `SECURITY_CODE` | — | 6 位股票代码 |
| `report_date` | `END_DATE` | — | 报告期 |
| `rank` | `HOLDER_RANK` | 名 | 股东名次 |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `share_type` | `SHARES_TYPE` | — | 股份类型 |
| `shares` | `HOLD_NUM` | 股 | 持股数量 |
| `shares_ratio` | `HOLD_NUM_RATIO` | % | 占总股本持股比例 |
| `shares_change` | `HOLD_NUM_CHANGE` | — | 增减（上游文本：不变 / 新进 / 数字字符串） |
| `shares_change_pct` | `CHANGE_RATIO` | % | 变动比率 |

### free_holding

报表：`PageSDLTGD`（F10 十大流通股东）。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 带市场后缀的证券代码 |
| `code` | `SECURITY_CODE` | — | 6 位股票代码 |
| `report_date` | `END_DATE` | — | 报告期 |
| `rank` | `HOLDER_RANK` | 名 | 股东名次 |
| `holder_name` | `HOLDER_NAME` | — | 股东名称 |
| `holder_type` | `HOLDER_TYPE` | — | 股东性质 |
| `share_type` | `SHARES_TYPE` | — | 股份类型 |
| `shares` | `HOLD_NUM` | 股 | 持股数量 |
| `shares_ratio` | `FREE_HOLDNUM_RATIO` | % | 占总流通股本持股比例 |
| `shares_change` | `HOLD_NUM_CHANGE` | — | 增减（上游文本：不变 / 新进 / 数字字符串） |
| `shares_change_pct` | `CHANGE_RATIO` | % | 变动比率 |

## 接口示例（领域模型）

```python
from em import shareholder_top10_em
from em.domain.queries import ShareholderTop10Query

page = shareholder_top10_em(
    ShareholderTop10Query(dataset="holding", code="600519", report_date="20260930")
)
print(page.fields, page.total)
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 F10，采集于 2026-12-19。[原始请求与响应](../../../../tests/fixtures/eastmoney/shareholder_top10_live.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
十大股东（holding）
total: 10
{'secucode': '600519.SH', 'code': '600519', 'report_date': '2026-09-30', 'rank': 1.0, 'holder_name': '中国贵州茅台酒厂(集团)有限责任公司', 'share_type': '流通A股', 'shares': 681282935.0, 'shares_ratio': 54.5, 'shares_change': '不变', 'shares_change_pct': None}
{'secucode': '600519.SH', 'code': '600519', 'report_date': '2026-09-30', 'rank': 2.0, 'holder_name': '贵州省国有资本运营有限责任公司', 'share_type': '流通A股', 'shares': 56996777.0, 'shares_ratio': 4.56, 'shares_change': '不变', 'shares_change_pct': None}

十大流通股东（free_holding）
total: 10
{'secucode': '600519.SH', 'code': '600519', 'report_date': '2026-09-30', 'rank': 1.0, 'holder_name': '中国贵州茅台酒厂(集团)有限责任公司', 'holder_type': '其它', 'share_type': 'A股', 'shares': 681282935.0, 'shares_ratio': 54.499077056651, 'shares_change': '不变', 'shares_change_pct': None}
{'secucode': '600519.SH', 'code': '600519', 'report_date': '2026-09-30', 'rank': 2.0, 'holder_name': '贵州省国有资本运营有限责任公司', 'holder_type': '投资公司', 'share_type': 'A股', 'shares': 56996777.0, 'shares_ratio': 4.559444515814, 'shares_change': '不变', 'shares_change_pct': None}
```

## 接口示例（DataFrame）

```python
from em import df_shareholder_top10_em
from em.domain.queries import ShareholderTop10Query

df = df_shareholder_top10_em(
    ShareholderTop10Query(dataset="holding", code="600519", report_date="20260930")
)
```

## 数据示例（DataFrame）

```text
十大股东（holding）
        证券代码    股票代码         报告期   名次                股东名称  股份类型       持股数（股）  占总股本持股比例（%）  增减  变动比率（%）
0  600519.SH  600519  2026-09-30  1.0  中国贵州茅台酒厂(集团)有限责任公司  流通A股  681282935.0        54.50  不变     None
1  600519.SH  600519  2026-09-30  2.0     贵州省国有资本运营有限责任公司  流通A股   56996777.0         4.56  不变     None

十大流通股东（free_holding）
        证券代码    股票代码         报告期   名次                股东名称  股东性质 股份类型       持股数（股）  占总流通股本持股比例（%）  增减  变动比率（%）
0  600519.SH  600519  2026-09-30  1.0  中国贵州茅台酒厂(集团)有限责任公司    其它   A股  681282935.0      54.499077  不变     None
1  600519.SH  600519  2026-09-30  2.0     贵州省国有资本运营有限责任公司  投资公司   A股   56996777.0       4.559445  不变     None
```
