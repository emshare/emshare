# A 股分红送配查询

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_corporate_actions/stock_dividend/stock_dividend_em.py`

## 接口名称

`stock_dividend_em` / `df_stock_dividend_em`：A 股分红送配市场预案与指定股票历史分红详情；由 dataset 选择口径

## 目标地址

- <https://data.eastmoney.com/yjfp/>

## 描述

查询 A 股半年报或年报分红配送预案，或指定股票历年分红送配详情。接口返回 `DataRecordPage`，具体字段由 `page.fields` 给出，并自动翻完全部页。

## dataset 与条件

| dataset | 数据集 | 条件 |
| --- | --- | --- |
| `report` | 半年报 / 年报分红方案横截面 | `report_date` 可选，仅支持 0630 / 1231；留空取最近报告期 |
| `detail` | 指定股票历年分红方案 | `code` 必填 |

## 参数与日期规则

默认 `dataset="report"`，查询日期留空取最近半年报或年报期。`report_date` 使用 `YYYYMMDD`，仅接受半年末 `0630` 或年末 `1231`。`dataset="detail"` 时需提供 6 位 A 股代码，结果按报告期倒序。横截面按预案公告日倒序、证券代码升序、报告期倒序排序，避免同一公告日的记录在分页边界漂移。证券代码与报告期共同作为记录身份；重复页、缺页或总数漂移整轮重取一次后仍不完整时抛 `IncompleteReportError`，异常 `partial` 保留最后一轮领域记录。

完整分页真网复核、字段缺失防护和质量检查见 [新增接口全量复核记录](../../../corporate-actions-revalidation-2026-12-07.md)。

## 输入参数 `StockDividendQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"report"` | report / detail |
| `report_date` | `str \| None` | 否 | `None` | report 的报告期 YYYYMMDD，仅支持 0630 / 1231；留空取最近半年报或年报期 |
| `code` | `str \| None` | 否 | `None` | 6 位 A 股代码，detail 必填 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

空结果仍保留 `fields`。

## DataFrame 列

DataFrame 默认使用完整中文列，顺序与领域字段一致，可通过 `columns={"code": "证券代码"}` 改名，空结果保留列。比例统一为百分比：股息率将上游比例乘以 100，净利润同比增长保留上游百分数；每股指标、现金分红方案和股数保持上游数值。日期输出 `YYYY-MM-DD`，缺失值不转换为零。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

### report

报表：`RPT_SHAREBONUS_DET`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `ALL[4]` | — | 股票代码 |
| `name` | `ALL[1]` | — | 股票简称 |
| `total_bonus_ratio` | `ALL[5]` | 股 / 10 股 | 送转总比例 |
| `stock_bonus_ratio` | `ALL[6]` | 股 / 10 股 | 送红股比例 |
| `transfer_ratio` | `ALL[7]` | 股 / 10 股 | 转增股比例 |
| `cash_dividend_ratio` | `ALL[8]` | 元 / 10 股 | 现金分红比例 |
| `dividend_yield` | `ALL[26]` | % | 股息率 |
| `eps` | `ALL[19]` | 元 | 每股收益 |
| `bps` | `ALL[20]` | 元 | 每股净资产 |
| `reserve_per_share` | `ALL[21]` | 元 | 每股公积金 |
| `undistributed_profit_per_share` | `ALL[22]` | 元 | 每股未分配利润 |
| `net_profit_yoy` | `ALL[23]` | % | 净利润同比增长 |
| `total_shares` | `ALL[24]` | 股 | 总股本 |
| `plan_notice_date` | `ALL[9]` | — | 预案公告日 |
| `record_date` | `ALL[10]` | — | 股权登记日 |
| `ex_dividend_date` | `ALL[11]` | — | 除权除息日 |
| `progress` | `ALL[13]` | — | 方案进度 |
| `latest_notice_date` | `ALL[15]` | — | 最新公告日期 |

### detail

报表：`RPT_SHAREBONUS_DET`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `report_date` | `ALL[12]` | — | 报告期 |
| `performance_notice_date` | `ALL[25]` | — | 业绩披露日期 |
| `total_bonus_ratio` | `ALL[5]` | 股 / 10 股 | 送转总比例 |
| `stock_bonus_ratio` | `ALL[6]` | 股 / 10 股 | 送红股比例 |
| `transfer_ratio` | `ALL[7]` | 股 / 10 股 | 转增股比例 |
| `cash_dividend_ratio` | `ALL[8]` | 元 / 10 股 | 现金分红比例 |
| `cash_dividend_desc` | `ALL[14]` | — | 现金分红说明 |
| `dividend_yield` | `ALL[26]` | % | 股息率 |
| `eps` | `ALL[19]` | 元 | 每股收益 |
| `bps` | `ALL[20]` | 元 | 每股净资产 |
| `reserve_per_share` | `ALL[21]` | 元 | 每股公积金 |
| `undistributed_profit_per_share` | `ALL[22]` | 元 | 每股未分配利润 |
| `net_profit_yoy` | `ALL[23]` | % | 净利润同比增长 |
| `total_shares` | `ALL[24]` | 股 | 总股本 |
| `plan_notice_date` | `ALL[9]` | — | 预案公告日 |
| `record_date` | `ALL[10]` | — | 股权登记日 |
| `ex_dividend_date` | `ALL[11]` | — | 除权除息日 |
| `progress` | `ALL[13]` | — | 方案进度 |
| `latest_notice_date` | `ALL[15]` | — | 最新公告日期 |

查询日期、代码等文本参数传入数字、布尔值、列表等错误类型会在创建 HTTP 客户端前抛 `ValueError`；可选文本参数只把 `None` 或空字符串视为留空。自定义列名不得彼此重名，也不得与保留的默认列名冲突，冲突时抛 `ValueError`，空结果同样校验。

## 接口示例（领域模型）

```python
from em import stock_dividend_em
from em.domain.queries import StockDividendQuery

print("市场分红方案（report）")
page = stock_dividend_em(StockDividendQuery(dataset="report", report_date="20251231"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("个股历史分红（detail）")
page = stock_dividend_em(StockDividendQuery(dataset="detail", code="600000"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-07。[原始请求与响应](../../../../tests/fixtures/eastmoney/corporate_actions.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
市场分红方案（report）
total: 3650
{'code': '300789', 'name': '唐源电气', 'total_bonus_ratio': None, 'stock_bonus_ratio': None, 'transfer_ratio': None, 'cash_dividend_ratio': 1.3, 'dividend_yield': 0.7869249395, 'eps': 0.1826, 'bps': 7.2348696712, 'reserve_per_share': 2.319500415008, 'undistributed_profit_per_share': 3.594296837413, 'net_profit_yoy': -63.975626454047, 'total_shares': 143849057.0, 'plan_notice_date': '2026-06-30', 'record_date': '2026-07-28', 'ex_dividend_date': '2026-07-29', 'progress': '实施分配', 'latest_notice_date': '2026-07-21'}
{'code': '300984', 'name': '金沃股份', 'total_bonus_ratio': 4.0, 'stock_bonus_ratio': None, 'transfer_ratio': 4.0, 'cash_dividend_ratio': 3.0, 'dividend_yield': 0.4995004995, 'eps': 0.4, 'bps': 8.548641117874, 'reserve_per_share': 5.865923902017, 'undistributed_profit_per_share': 1.607834855059, 'net_profit_yoy': 84.416428456371, 'total_shares': 137466196.0, 'plan_notice_date': '2026-06-16', 'record_date': '2026-07-07', 'ex_dividend_date': '2026-07-08', 'progress': '实施分配', 'latest_notice_date': '2026-07-01'}

个股历史分红（detail）
total: 26
{'report_date': '2025-12-31', 'performance_notice_date': '2026-03-31', 'total_bonus_ratio': None, 'stock_bonus_ratio': None, 'transfer_ratio': None, 'cash_dividend_ratio': 4.2, 'cash_dividend_desc': '10派4.20元(含税,扣税后3.78元)', 'dividend_yield': 4.5112781955, 'eps': 1.52, 'bps': 22.13, 'reserve_per_share': 4.037140455173, 'undistributed_profit_per_share': 7.53506875638, 'net_profit_yoy': 10.517709967519, 'total_shares': 33305838300.0, 'plan_notice_date': '2026-03-31', 'record_date': '2026-07-15', 'ex_dividend_date': '2026-07-16', 'progress': '实施分配', 'latest_notice_date': '2026-07-10'}
{'report_date': '2024-12-31', 'performance_notice_date': '2025-03-29', 'total_bonus_ratio': None, 'stock_bonus_ratio': None, 'transfer_ratio': None, 'cash_dividend_ratio': 4.1, 'cash_dividend_desc': '10派4.10元(含税,扣税后3.69元)', 'dividend_yield': 2.9432878679, 'eps': 1.36, 'bps': 22.36, 'reserve_per_share': 2.790985282093, 'undistributed_profit_per_share': 7.84958435541, 'net_profit_yoy': 23.309356438341, 'total_shares': 30267679579.0, 'plan_notice_date': '2025-03-29', 'record_date': '2025-07-15', 'ex_dividend_date': '2025-07-16', 'progress': '实施分配', 'latest_notice_date': '2025-07-10'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_dividend_em
from em.domain.queries import StockDividendQuery

print("市场分红方案（report）")
df = df_stock_dividend_em(StockDividendQuery(dataset="report", report_date="20251231"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("个股历史分红（detail）")
df = df_stock_dividend_em(StockDividendQuery(dataset="detail", code="600000"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
市场分红方案（report）
       代码    名称  送转总比例  送股比例  转增比例  每10股派息       股息率    每股收益     每股净资产     每股公积金   每股未分配利润      净利润同比          总股本       预案公告日         登记日       除权除息日    进度  \
0  300789  唐源电气   None  None  None     1.3  0.786925  0.1826  7.234870  2.319500  3.594297 -63.975626  143849057.0  2026-06-30  2026-07-28  2026-07-29  实施分配
1  300984  金沃股份    4.0  None   4.0     3.0  0.499500  0.4000  8.548641  5.865924  1.607835  84.416428  137466196.0  2026-06-16  2026-07-07  2026-07-08  实施分配

        最新公告日
0  2026-07-21
1  2026-07-01

个股历史分红（detail）
          报告期       业绩披露日 送转总比例  送股比例  转增比例  每10股派息                   分红方案       股息率  每股收益  每股净资产     每股公积金   每股未分配利润      净利润同比           总股本       预案公告日  \
0  2025-12-31  2026-03-31  None  None  None     4.2  10派4.20元(含税,扣税后3.78元)  4.511278  1.52  22.13  4.037140  7.535069  10.517710  3.330584e+10  2026-03-31
1  2024-12-31  2025-03-29  None  None  None     4.1  10派4.10元(含税,扣税后3.69元)  2.943288  1.36  22.36  2.790985  7.849584  23.309356  3.026768e+10  2025-03-29

          登记日       除权除息日    进度       最新公告日
0  2026-07-15  2026-07-16  实施分配  2026-07-10
1  2025-07-15  2025-07-16  实施分配  2025-07-10
```
