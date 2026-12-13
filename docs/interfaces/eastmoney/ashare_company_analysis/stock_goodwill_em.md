# A 股商誉专题

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_company_analysis/stock_goodwill/stock_goodwill_em.py`

## 接口名称

`stock_goodwill_em` / `df_stock_goodwill_em`：A 股商誉专题：个股商誉明细、行业商誉、市场概况与减值预期

`StockGoodwillQuery.dataset` 选择报表，返回 `DataRecordPage`。

## 目标地址

- <https://data.eastmoney.com/sy/>
- <https://data.eastmoney.com/sy/scqx.html>

## 描述

查询 A 股商誉专题数据：个股商誉明细、行业商誉、市场概况与商誉减值预期。分别对应 `RPT_GOODWILL_STOCKDETAILS`、`RPT_GOODWILL_INDUSTATISTICS`、`RPT_GOODWILL_MARKETSTATISTICS`、`RPT_GOODWILL_STOCKPREDICT`。`detail` 与上游“商誉减值”排序视图共用同一报表，本接口统一返回个股商誉明细；`forecast` 同一公司可能按多个行业映射重复返回，`industry_code` 用于区分这些真实记录。

## dataset 与条件

| dataset | 数据集 | 可用条件 |
| --- | --- | --- |
| `detail` | 个股商誉明细 | `report_date` 可选；留空取最新报告期 |
| `industry` | 行业商誉 | `report_date` 可选 |
| `market` | 市场概况 | 不使用 `report_date` |
| `forecast` | 商誉减值预期 | `report_date` 可选 |

## 限量 / 参数规则

数据中心单页最多 500 条，自动翻完全部页。`report_date` 为 `YYYYMMDD`，留空时先取最新 `REPORT_DATE`。商誉、净资产、净利润为元；商誉占净资产比例与同比为百分数。`market` 固定 `TRADE_BOARD="all"`。个股明细与行业报表的 `goodwill_change`、`net_profit_change_pct` 在当前报告期抽样中上游为空；字段保留以兼容上游后续回填。

## 输入参数 `StockGoodwillQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"detail"` | detail 个股明细 / industry 行业 / market 市场概况 / forecast 减值预期 |
| `report_date` | `str \| None` | 否 | `None` | 报告期 YYYYMMDD；留空取最新报告期，market 不使用 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

默认中文列名，可通过 `columns={"code": "股票代码"}` 覆盖；空结果保留列。

## 字段映射

### detail

报表：`RPT_GOODWILL_STOCKDETAILS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `market` | `TRADE_BOARD` | — | 板块代码 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `listing_date` | `LISTING_DATE` | — | 上市日期 |
| `industry` | `INDUSTRY_CFT` | — | 所属行业 |
| `industry_code` | `INDUSTRY_CFTCODE` | — | 行业代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |
| `goodwill` | `GOODWILL` | 元 | 商誉 |
| `previous_goodwill` | `GOODWILL_PRE` | 元 | 上期商誉 |
| `goodwill_change` | `GOODWILL_CHANGE` | 元 | 商誉变动 |
| `net_assets` | `SUMSHEQUITY` | 元 | 净资产 |
| `goodwill_ratio` | `SUMSHEQUITY_RATIO` | % | 商誉占净资产比例，上游比例×100 |
| `net_profit` | `PARENTNETPROFIT` | 元 | 归母净利润 |
| `net_profit_change_pct` | `PNP_CHANGE_RATIO` | % | 净利润变动比例，上游比例×100 |
| `net_profit_yoy_pct` | `PNP_YOY_RATIO` | % | 净利润同比，上游比例×100 |

### industry

报表：`RPT_GOODWILL_INDUSTATISTICS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `industry_name` | `INDUSTRY_NAME` | — | 行业名称 |
| `industry_code` | `INDUSTRY_CODE` | — | 行业代码 |
| `company_count` | `ORG_NUM` | 家 | 公司数 |
| `goodwill` | `GOODWILL` | 元 | 商誉 |
| `goodwill_change` | `GOODWILL_CHANGE` | 元 | 商誉变动 |
| `net_assets` | `SUMSHEQUITY` | 元 | 净资产 |
| `goodwill_ratio` | `SUMSHEQUITY_RATIO` | % | 商誉占净资产比例 |
| `net_profit` | `PARENTNETPROFIT` | 元 | 归母净利润 |
| `net_profit_change_pct` | `PNP_CHANGE_RATIO` | % | 净利润变动比例 |

### market

报表：`RPT_GOODWILL_MARKETSTATISTICS`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `market` | `TRADE_BOARD` | — | 板块，all 表示全市场 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `goodwill` | `GOODWILL` | 元 | 商誉 |
| `goodwill_change` | `GOODWILL_CHANGE` | 元 | 商誉变动 |
| `net_assets` | `SUMSHEQUITY` | 元 | 净资产 |
| `goodwill_ratio` | `SUMSHEQUITY_RATIO` | % | 商誉占净资产比例 |
| `net_assets_change_pct` | `SUMSHEQUITY_CHANGE_RATIO` | % | 净资产变动比例 |
| `net_profit` | `PARENTNETPROFIT` | 元 | 归母净利润 |
| `net_profit_change_pct` | `PNP_CHANGE_RATIO` | % | 净利润变动比例 |
| `goodwill_state` | `GOODWILL_STATE` | — | 商誉状态上游编码 |
| `impairment_state` | `IMPAIRMENT_STATE` | — | 减值状态上游编码 |

### forecast

报表：`RPT_GOODWILL_STOCKPREDICT`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `market` | `TRADE_MARKET` | — | 板块代码 |
| `industry` | `INDUSTRY_NAME` | — | 所属行业 |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `predict_period` | `PREDICT_PERIOD` | — | 预测期间上游编码 |
| `forecast_report_date` | `PE_REPORT_DATE` | — | 预测基准报告期 |
| `newest_report_date` | `NEWEST_REPORT_DATE` | — | 最新报告期 |
| `predict_net_profit_lower` | `PREDICT_NETPROFIT_LOWER` | 元 | 预测净利润下限 |
| `predict_net_profit_upper` | `PREDICT_NETPROFIT_UPPER` | 元 | 预测净利润上限 |
| `change_upper_pct` | `PERFORM_CHANGE_UPPER` | % | 变动上限 |
| `change_lower_pct` | `PERFORM_CHANGE_LOWER` | % | 变动下限 |
| `forecast_summary` | `PERFORM_CHANGE` | — | 业绩预告摘要 |
| `forecast_reason` | `PERFORM_CHANGE_EXPLAIN` | — | 业绩预告原因 |
| `forecast_type` | `PREDICT_TYPE` | — | 预告类型 |
| `same_period_report_date` | `PE_SAMEREPORT_DATE` | — | 上年同期报告期 |
| `same_period_net_profit` | `PE_SAMEREPORT_NETPROFIT` | 元 | 上年同期净利润 |
| `net_profit` | `NETPROFIT` | 元 | 净利润 |
| `goodwill` | `PE_GOODWILL` | 元 | 商誉 |
| `newest_goodwill` | `NEWEST_GOODWILL` | 元 | 最新商誉 |
| `industry_code` | `INDUSTRY_CODE` | — | 行业代码 |

## 接口示例（领域模型）

```python
from em import stock_goodwill_em
from em.domain.queries import StockGoodwillQuery

print("个股商誉明细（detail）")
page = stock_goodwill_em(StockGoodwillQuery(dataset="detail", report_date="20260930"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("行业商誉（industry）")
page = stock_goodwill_em(StockGoodwillQuery(dataset="industry", report_date="20260930"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("商誉市场概况（market）")
page = stock_goodwill_em(StockGoodwillQuery(dataset="market"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("商誉减值预期（forecast）")
page = stock_goodwill_em(StockGoodwillQuery(dataset="forecast", report_date="20260930"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-13。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_goodwill_peer.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
个股商誉明细（detail）
total: 2768
{'code': '301248', 'name': '杰创智能', 'market': 'cyb', 'org_code': '10455577', 'listing_date': '2022-04-20', 'industry': 'IT服务Ⅱ', 'industry_code': '1238', 'report_date': '2026-09-30', 'notice_date': '2026-12-11', 'goodwill': 10995964.1, 'previous_goodwill': 10995964.1, 'goodwill_change': None, 'net_assets': 1541216124.72, 'goodwill_ratio': 0.7134602295, 'net_profit': 42717260.96, 'net_profit_change_pct': None, 'net_profit_yoy_pct': 87.5857839959}
{'code': '300665', 'name': '飞鹿股份', 'market': 'cyb', 'org_code': '10362225', 'listing_date': '2017-06-13', 'industry': '化学制品', 'industry_code': '538', 'report_date': '2026-09-30', 'notice_date': '2026-12-02', 'goodwill': 7734657.26, 'previous_goodwill': 7734657.26, 'goodwill_change': None, 'net_assets': 369098352.62, 'goodwill_ratio': 2.0955545331, 'net_profit': -53953041.36, 'net_profit_change_pct': None, 'net_profit_yoy_pct': 18.2133357396}

行业商誉（industry）
total: 127
{'report_date': '2026-09-30', 'industry_name': '酒店餐饮', 'industry_code': '1271', 'company_count': 5, 'goodwill': 16060049336.6, 'goodwill_change': None, 'net_assets': 30346057017.88, 'goodwill_ratio': 52.9230183913, 'net_profit': 1892148173.84, 'net_profit_change_pct': None}
{'report_date': '2026-09-30', 'industry_name': '数字媒体', 'industry_code': '1221', 'company_count': 6, 'goodwill': 5748742186.42, 'goodwill_change': None, 'net_assets': 22552528970.92, 'goodwill_ratio': 25.4904547239, 'net_profit': -186436308.23, 'net_profit_change_pct': None}

商誉市场概况（market）
total: 18
{'market': 'all', 'report_date': '2026-09-30', 'goodwill': 1251893824513.33, 'goodwill_change': None, 'net_assets': 58194353265605.6, 'goodwill_ratio': 2.1512290356, 'net_assets_change_pct': None, 'net_profit': 3544913338799.45, 'net_profit_change_pct': None, 'goodwill_state': '1', 'impairment_state': '0'}
{'market': 'all', 'report_date': '2026-06-30', 'goodwill': 1231331057032.08, 'goodwill_change': None, 'net_assets': 57020290198885.8, 'goodwill_ratio': 2.1594612247, 'net_assets_change_pct': None, 'net_profit': 2432362402019.87, 'net_profit_change_pct': None, 'goodwill_state': '0', 'impairment_state': '1'}

商誉减值预期（forecast）
total: 9
{'code': '688106', 'name': '金宏气体', 'org_code': '10184085', 'market': 'kcb', 'industry': '电子化学品Ⅱ', 'notice_date': '2026-10-17', 'report_date': '2026-09-30', 'predict_period': '06', 'forecast_report_date': '2025-12-31', 'newest_report_date': '2026-09-30', 'predict_net_profit_lower': 15259600.0, 'predict_net_profit_upper': 18245200.0, 'change_upper_pct': -84.27, 'change_lower_pct': -86.84, 'forecast_summary': '预计2026年1-9月归属于上市公司股东的净利润盈利:1,525.96万元至1,824.52万元,同比上年下降:84.27%至86.84%,同比上年降低9,772.29万元至10,070.85万元。', 'forecast_reason': '1、报告期内,公司积极把握市场机遇,营业收入持续增长。2、报告期内,公司归属于母公司所有者的净利润同比下滑明显,主要系公司前期逆势布局的项目投资逐步完工导致折旧费用增加以及部分原材料涨价,对公司综合毛利率水平有一定的影响;前期收并购的项目中,湖南区域受当地行业周期性影响业绩爬坡较慢,基于谨慎性原则对湖南区域计提商誉减值损失及无形资产减值损失约7,000万元,导致公司本期归母净利润大幅减少;此外,报告期内公司实施限制性股票激励计划,确认股份支付费用超1,000万元,对本期归母净利润也产生了一定影响。3、报告期内,公司归属于母公司所有者的净利润同比下滑幅度明显小于归属于母公司所有者的扣除非经常性损益的净利润的下滑幅度,主要系本期电子大宗载气等项目以融资租赁业务模式增加了资产处置损益超过4,600万元,导致本期非经常性损益金额同比增加明显。', 'forecast_type': '预减', 'same_period_report_date': '2025-09-30', 'same_period_net_profit': 115968100.0, 'net_profit': 15694630.83, 'goodwill': 352667445.87, 'newest_goodwill': 355308057.08, 'industry_code': '016089'}
{'code': '688106', 'name': '金宏气体', 'org_code': '10184085', 'market': 'kcb', 'industry': '电子化学品Ⅱ', 'notice_date': '2026-10-17', 'report_date': '2026-09-30', 'predict_period': '06', 'forecast_report_date': '2025-12-31', 'newest_report_date': '2026-09-30', 'predict_net_profit_lower': 15259600.0, 'predict_net_profit_upper': 18245200.0, 'change_upper_pct': -84.27, 'change_lower_pct': -86.84, 'forecast_summary': '预计2026年1-9月归属于上市公司股东的净利润盈利:1,525.96万元至1,824.52万元,同比上年下降:84.27%至86.84%,同比上年降低9,772.29万元至10,070.85万元。', 'forecast_reason': '1、报告期内,公司积极把握市场机遇,营业收入持续增长。2、报告期内,公司归属于母公司所有者的净利润同比下滑明显,主要系公司前期逆势布局的项目投资逐步完工导致折旧费用增加以及部分原材料涨价,对公司综合毛利率水平有一定的影响;前期收并购的项目中,湖南区域受当地行业周期性影响业绩爬坡较慢,基于谨慎性原则对湖南区域计提商誉减值损失及无形资产减值损失约7,000万元,导致公司本期归母净利润大幅减少;此外,报告期内公司实施限制性股票激励计划,确认股份支付费用超1,000万元,对本期归母净利润也产生了一定影响。3、报告期内,公司归属于母公司所有者的净利润同比下滑幅度明显小于归属于母公司所有者的扣除非经常性损益的净利润的下滑幅度,主要系本期电子大宗载气等项目以融资租赁业务模式增加了资产处置损益超过4,600万元,导致本期非经常性损益金额同比增加明显。', 'forecast_type': '预减', 'same_period_report_date': '2025-09-30', 'same_period_net_profit': 115968100.0, 'net_profit': 15694630.83, 'goodwill': 352667445.87, 'newest_goodwill': 355308057.08, 'industry_code': '016217'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_goodwill_em
from em.domain.queries import StockGoodwillQuery

print("个股商誉明细（detail）")
df = df_stock_goodwill_em(StockGoodwillQuery(dataset="detail", report_date="20260930"))
print(df.to_string(na_rep="None"))

print()
print("行业商誉（industry）")
df = df_stock_goodwill_em(StockGoodwillQuery(dataset="industry", report_date="20260930"))
print(df.to_string(na_rep="None"))

print()
print("商誉市场概况（market）")
df = df_stock_goodwill_em(StockGoodwillQuery(dataset="market"))
print(df.to_string(na_rep="None"))

print()
print("商誉减值预期（forecast）")
df = df_stock_goodwill_em(StockGoodwillQuery(dataset="forecast", report_date="20260930"))
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
个股商誉明细（detail）
       代码    简称   板块      机构代码        上市日期   所属行业  行业代码         报告期        公告日期           商誉         上期商誉  商誉变动           净资产  商誉占净资产比例        归母净利润 净利润变动比例      净利润同比
0  301248  杰创智能  cyb  10455577  2022-04-20  IT服务Ⅱ  1238  2026-09-30  2026-12-11  10995964.10  10995964.10  None  1.541216e+09  0.713460  42717260.96    None  87.585784
1  300665  飞鹿股份  cyb  10362225  2017-06-13   化学制品   538  2026-09-30  2026-12-02   7734657.26   7734657.26  None  3.690984e+08  2.095555 -53953041.36    None  18.213336

行业商誉（industry）
          报告期    行业  行业代码  公司数            商誉  商誉变动           净资产   商誉占净资产比例         归母净利润 净利润变动比例
0  2026-09-30  酒店餐饮  1271    5  1.606005e+10  None  3.034606e+10  52.923018  1.892148e+09    None
1  2026-09-30  数字媒体  1221    6  5.748742e+09  None  2.255253e+10  25.490455 -1.864363e+08    None

商誉市场概况（market）
    板块         报告期            商誉  商誉变动           净资产  商誉占净资产比例 净资产变动比例         归母净利润 净利润变动比例 商誉状态 减值状态
0  all  2026-09-30  1.251894e+12  None  5.819435e+13  2.151229    None  3.544913e+12    None    1    0
1  all  2026-06-30  1.231331e+12  None  5.702029e+13  2.159461    None  2.432362e+12    None    0    1

商誉减值预期（forecast）
       代码    简称      机构代码   板块    所属行业        公告日期         报告期 预测期间编码     预测基准报告期       最新报告期     预测净利润下限     预测净利润上限   变动上限   变动下限                                                                                               业绩预告摘要                                                                                                                                                                                                                                                                                                                                                                                业绩预告原因 预告类型     上年同期报告期      上年同期净利润        归母净利润            商誉          最新商誉    行业代码
0  688106  金宏气体  10184085  kcb  电子化学品Ⅱ  2026-10-17  2026-09-30     06  2025-12-31  2026-09-30  15259600.0  18245200.0 -84.27 -86.84  预计2026年1-9月归属于上市公司股东的净利润盈利:1,525.96万元至1,824.52万元,同比上年下降:84.27%至86.84%,同比上年降低9,772.29万元至10,070.85万元。  1、报告期内,公司积极把握市场机遇,营业收入持续增长。2、报告期内,公司归属于母公司所有者的净利润同比下滑明显,主要系公司前期逆势布局的项目投资逐步完工导致折旧费用增加以及部分原材料涨价,对公司综合毛利率水平有一定的影响;前期收并购的项目中,湖南区域受当地行业周期性影响业绩爬坡较慢,基于谨慎性原则对湖南区域计提商誉减值损失及无形资产减值损失约7,000万元,导致公司本期归母净利润大幅减少;此外,报告期内公司实施限制性股票激励计划,确认股份支付费用超1,000万元,对本期归母净利润也产生了一定影响。3、报告期内,公司归属于母公司所有者的净利润同比下滑幅度明显小于归属于母公司所有者的扣除非经常性损益的净利润的下滑幅度,主要系本期电子大宗载气等项目以融资租赁业务模式增加了资产处置损益超过4,600万元,导致本期非经常性损益金额同比增加明显。   预减  2025-09-30  115968100.0  15694630.83  3.526674e+08  3.553081e+08  016089
1  688106  金宏气体  10184085  kcb  电子化学品Ⅱ  2026-10-17  2026-09-30     06  2025-12-31  2026-09-30  15259600.0  18245200.0 -84.27 -86.84  预计2026年1-9月归属于上市公司股东的净利润盈利:1,525.96万元至1,824.52万元,同比上年下降:84.27%至86.84%,同比上年降低9,772.29万元至10,070.85万元。  1、报告期内,公司积极把握市场机遇,营业收入持续增长。2、报告期内,公司归属于母公司所有者的净利润同比下滑明显,主要系公司前期逆势布局的项目投资逐步完工导致折旧费用增加以及部分原材料涨价,对公司综合毛利率水平有一定的影响;前期收并购的项目中,湖南区域受当地行业周期性影响业绩爬坡较慢,基于谨慎性原则对湖南区域计提商誉减值损失及无形资产减值损失约7,000万元,导致公司本期归母净利润大幅减少;此外,报告期内公司实施限制性股票激励计划,确认股份支付费用超1,000万元,对本期归母净利润也产生了一定影响。3、报告期内,公司归属于母公司所有者的净利润同比下滑幅度明显小于归属于母公司所有者的扣除非经常性损益的净利润的下滑幅度,主要系本期电子大宗载气等项目以融资租赁业务模式增加了资产处置损益超过4,600万元,导致本期非经常性损益金额同比增加明显。   预减  2025-09-30  115968100.0  15694630.83  3.526674e+08  3.553081e+08  016217
```
