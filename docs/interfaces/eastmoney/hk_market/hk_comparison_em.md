# 港股同行比较接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/hk_market/hk_comparison/hk_comparison_em.py`

## 接口名称

`hk_comparison_em` / `df_hk_comparison_em`：港股同行比较：成长性、估值与规模比较；由 dataset 和 code 选择口径

## 目标地址

- <https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html>

## 描述

查询东方财富港股 F10 行业对比：`growth` 成长性比较、`valuation` 估值比较、`scale` 规模比较。过滤条件只用目标股票 `SECUCODE`，不再叠加 `CORRE_SECUCODE` 双重过滤，因此返回该行业全部同行而非目标自身一行。数据来自东财证券数据中心 F10 报表，每页 500 条自动翻完并校验总数、页长与同行身份；返回 `DataRecordPage`。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `growth` | 成长性比较 | 必须提供 5 位港股代码；返回目标所属行业同行 |
| `valuation` | 估值比较 | 必须提供 5 位港股代码；返回目标所属行业同行 |
| `scale` | 规模比较 | 必须提供 5 位港股代码；返回目标所属行业同行 |

## 限量 / 参数规则

每页 500 条自动翻完全部页；成长、估值、规模均按目标行业返回完整同行列表，实测成长性 273 行、估值与规模各 262 行（采集日）。`dataset` 只接受上述三个值，`code` 必须是 5 位数字并保留前导零。成长性字段 `TOTAL_ASSET_YOY` 已在领域名中纠正为总资产同比增长率，`OPERATE_PROFIT_YOY` 按营业利润增长解释；规模表的 `GROSS_PROFIT` 与最新指标净利润一致，按净利润处理而不是毛利；估值倍数与排名字段均按上游原值保留。

## 输入参数 `HkComparisonQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"growth"` | growth 成长性比较 / valuation 估值比较 / scale 规模比较 |
| `code` | `str` | 否 | `"03900"` | 5 位港股代码（保留前导零） |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：growth 18 列、valuation 26 列、scale 18 列，顺序与 `fields` 一致。成长率与比率为百分数、估值指标为倍数、排名为名次，规模金额保留上游原值且上游未标注币种；空结果仍保留全部列头。传 `columns={"peer_name": "同行名称"}` 可按领域字段覆盖列名。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成。

### growth

报表：`RPT_PCF10_INDUSTRY_HKGROWTH`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 目标证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 目标 5 位代码 |
| `peer_code` | `CORRE_SECURITY_CODE` | — | 同行对比代码 |
| `peer_secucode` | `CORRE_SECUCODE` | — | 同行对比证券代码（部分行为空） |
| `peer_name` | `CORRE_SECURITY_NAME` | — | 同行对比名称（部分行为空） |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `type_id` | `TYPE_ID` | — | 行业类型 ID |
| `type_type` | `TYPE_TYPE` | — | 行业类型代码 |
| `industry_name` | `TYPE_NAME` | — | 行业名称 |
| `industry_name_en` | `TYPE_NAME_EN` | — | 行业英文名 |
| `eps_yoy` | `EPS_YOY` | % | 基本每股收益同比增长率 |
| `eps_yoy_rank` | `EPS_YOY_RANK` | 名 | 基本每股收益同比增长率排名 |
| `revenue_yoy` | `OPERATE_INCOME_YOY` | % | 营业收入同比增长率 |
| `revenue_yoy_rank` | `OPINCOME_YOY_RANK` | 名 | 营业收入同比增长率排名 |
| `operating_profit_yoy` | `OPERATE_PROFIT_YOY` | % | 营业利润同比增长率（上游 OPERATE_PROFIT_YOY，不是利润率） |
| `operating_profit_yoy_rank` | `OPROFIT_YOY_RANK` | 名 | 营业利润同比增长率排名 |
| `total_asset_yoy` | `TOTAL_ASSET_YOY` | % | 总资产同比增长率 |
| `total_asset_yoy_rank` | `TOASSET_YOY_RANK` | 名 | 总资产同比增长率排名 |

### valuation

报表：`RPT_PCF10_INDUSTRY_HKCVALUE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 目标证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 目标 5 位代码 |
| `peer_code` | `CORRE_SECURITY_CODE` | — | 同行对比代码 |
| `peer_secucode` | `CORRE_SECUCODE` | — | 同行对比证券代码 |
| `peer_name` | `CORRE_SECURITY_NAME` | — | 同行对比名称 |
| `report_date` | `REPORT_DATE` | — | 估值日期 |
| `type_id` | `TYPE_ID` | — | 行业类型 ID |
| `type_type` | `TYPE_TYPE` | — | 行业类型代码 |
| `industry_name` | `TYPE_NAME` | — | 行业名称 |
| `industry_name_en` | `TYPE_NAME_EN` | — | 行业英文名 |
| `pe_ttm` | `PE_TTM` | 倍 | 市盈率 TTM |
| `pe_ttm_rank` | `PE_TTM_RANK` | 名 | 市盈率 TTM 排名 |
| `pe_lyr` | `PE_LYR` | 倍 | 市盈率 LYR |
| `pe_lyr_rank` | `PE_LYR_RANK` | 名 | 市盈率 LYR 排名 |
| `pb_mrq` | `PB_MQR` | 倍 | 市净率 MRQ |
| `pb_mrq_rank` | `PB_MQR_RANK` | 名 | 市净率 MRQ 排名 |
| `pb_lyr` | `PB_LYR` | 倍 | 市净率 LYR |
| `pb_lyr_rank` | `PB_LYR_RANK` | 名 | 市净率 LYR 排名 |
| `ps_ttm` | `PS_TTM` | 倍 | 市销率 TTM |
| `ps_ttm_rank` | `PS_TTM_RANK` | 名 | 市销率 TTM 排名 |
| `ps_lyr` | `PS_LYR` | 倍 | 市销率 LYR |
| `ps_lyr_rank` | `PS_LYR_RANK` | 名 | 市销率 LYR 排名 |
| `pce_ttm` | `PCE_TTM` | 倍 | 市现率 TTM |
| `pce_ttm_rank` | `PCE_TTM_RANK` | 名 | 市现率 TTM 排名 |
| `pce_lyr` | `PCE_LYR` | 倍 | 市现率 LYR |
| `pce_lyr_rank` | `PCE_LYR_RANK` | 名 | 市现率 LYR 排名 |

### scale

报表：`RPT_PCF10_INDUSTRY_SCALE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 目标证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 目标 5 位代码 |
| `peer_code` | `CORRE_SECURITY_CODE` | — | 同行对比代码 |
| `peer_secucode` | `CORRE_SECUCODE` | — | 同行对比证券代码 |
| `peer_name` | `CORRE_SECURITY_NAME` | — | 同行对比名称 |
| `report_date` | `MAXSTDREPORTDATE` | — | 最新标准报告期 |
| `type_id` | `TYPE_ID` | — | 行业类型 ID |
| `type_type` | `TYPE_TYPE` | — | 行业类型代码 |
| `industry_name` | `TYPE_NAME` | — | 行业名称 |
| `industry_name_en` | `TYPE_NAME_EN` | — | 行业英文名 |
| `hk_market_value` | `HKSDQMV` | — | 港股口径市值（上游未标注币种；样本与总市值同值） |
| `hk_market_value_rank` | `HKSDQMV_RANK` | 名 | 港股口径市值排名 |
| `total_market_cap` | `HKTOTAL_MARKET_CAP` | — | 总市值（上游未标注币种） |
| `total_market_cap_rank` | `HKTOTAL_CAP_RANK` | 名 | 总市值排名 |
| `operate_income` | `OPERATE_INCOME` | — | 营业总收入（上游未标注币种） |
| `operate_income_rank` | `OPERATE_INCOME_RANK` | 名 | 营业总收入排名 |
| `net_profit` | `GROSS_PROFIT` | — | 净利润（上游列名 GROSS_PROFIT，与最新指标 HOLDER_PROFIT 一致） |
| `net_profit_rank` | `GROSS_PROFIT_RANK` | 名 | 净利润排名 |

## 接口示例（领域模型）

```python
from em import hk_comparison_em
from em.domain.queries import HkComparisonQuery

print("成长性比较（growth）")
page = hk_comparison_em(HkComparisonQuery(dataset="growth", code="03900"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("估值比较（valuation）")
page = hk_comparison_em(HkComparisonQuery(dataset="valuation", code="03900"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())

print()
print("规模比较（scale）")
page = hk_comparison_em(HkComparisonQuery(dataset="scale", code="03900"))
print(f"total: {page.total}")
for item in page.items[:2]:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-18。[原始请求与响应](../../../../tests/fixtures/eastmoney/hk_comparison_live.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
成长性比较（growth）
total: 273
{'secucode': '03900.HK', 'code': '03900', 'peer_code': '00720', 'peer_secucode': '00720.HK', 'peer_name': '意达利控股', 'report_date': '2026-06-30', 'type_id': '403009001', 'type_type': '2', 'industry_name': '地产', 'industry_name_en': 'Properties', 'eps_yoy': 1441.71315587477, 'eps_yoy_rank': 1, 'revenue_yoy': 34.196872274191, 'revenue_yoy_rank': 24, 'operating_profit_yoy': 404.387337149175, 'operating_profit_yoy_rank': 15, 'total_asset_yoy': -0.313779979557, 'total_asset_yoy_rank': 53}
{'secucode': '03900.HK', 'code': '03900', 'peer_code': '03603', 'peer_secucode': '03603.HK', 'peer_name': '信基沙溪', 'report_date': '2026-06-30', 'type_id': '403009001', 'type_type': '2', 'industry_name': '地产', 'industry_name_en': 'Properties', 'eps_yoy': 700.0, 'eps_yoy_rank': 3, 'revenue_yoy': -7.54762292762, 'revenue_yoy_rank': 124, 'operating_profit_yoy': 3294.18685927307, 'operating_profit_yoy_rank': 2, 'total_asset_yoy': 30.492304719229, 'total_asset_yoy_rank': 1}

估值比较（valuation）
total: 262
{'secucode': '03900.HK', 'code': '03900', 'peer_code': '01638', 'peer_secucode': '01638.HK', 'peer_name': '佳兆业集团', 'report_date': '2026-12-17', 'type_id': '403009001', 'type_type': '2', 'industry_name': '地产', 'industry_name_en': 'Properties', 'pe_ttm': 0.002496617794, 'pe_ttm_rank': 1, 'pe_lyr': 0.002507711881, 'pe_lyr_rank': 1, 'pb_mrq': 0.060198397616, 'pb_mrq_rank': 24, 'pb_lyr': 0.012071331698, 'pb_lyr_rank': 4, 'ps_ttm': 0.016232362313, 'ps_ttm_rank': 15, 'ps_lyr': 0.013872574992, 'ps_lyr_rank': 18, 'pce_ttm': 0.287808132477, 'pce_ttm_rank': 21, 'pce_lyr': -0.457848276674, 'pce_lyr_rank': 242}
{'secucode': '03900.HK', 'code': '03900', 'peer_code': '01628', 'peer_secucode': '01628.HK', 'peer_name': '禹洲集团', 'report_date': '2026-12-17', 'type_id': '403009001', 'type_type': '2', 'industry_name': '地产', 'industry_name_en': 'Properties', 'pe_ttm': 0.003941479223, 'pe_ttm_rank': 2, 'pe_lyr': 0.004043182608, 'pe_lyr_rank': 2, 'pb_mrq': 0.011234419173, 'pb_mrq_rank': 2, 'pb_lyr': 0.007485949226, 'pb_lyr_rank': 1, 'ps_ttm': 0.014117136666, 'ps_ttm_rank': 10, 'ps_lyr': 0.014930211463, 'ps_lyr_rank': 20, 'pce_ttm': 0.073493150293, 'pce_ttm_rank': 6, 'pce_lyr': -1.176878551084, 'pce_lyr_rank': 221}

规模比较（scale）
total: 262
{'secucode': '03900.HK', 'code': '03900', 'peer_code': '80016', 'peer_secucode': '80016.HK', 'peer_name': '新鸿基地产-R', 'report_date': '2026-12-17', 'type_id': '403009001', 'type_type': '2', 'industry_name': '地产', 'industry_name_en': 'Properties', 'hk_market_value': 256308665235.3, 'hk_market_value_rank': 1, 'total_market_cap': 256308665235.3, 'total_market_cap_rank': 1, 'operate_income': None, 'operate_income_rank': 255, 'net_profit': None, 'net_profit_rank': 256}
{'secucode': '03900.HK', 'code': '03900', 'peer_code': '00016', 'peer_secucode': '00016.HK', 'peer_name': '新鸿基地产', 'report_date': '2026-12-17', 'type_id': '403009001', 'type_type': '2', 'industry_name': '地产', 'industry_name_en': 'Properties', 'hk_market_value': 256092259004.438, 'hk_market_value_rank': 2, 'total_market_cap': 256092259004.438, 'total_market_cap_rank': 2, 'operate_income': None, 'operate_income_rank': 256, 'net_profit': None, 'net_profit_rank': 253}
```

## 接口示例（DataFrame）

```python
from em import df_hk_comparison_em
from em.domain.queries import HkComparisonQuery

print("成长性比较（growth）")
df = df_hk_comparison_em(HkComparisonQuery(dataset="growth", code="03900"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("估值比较（valuation）")
df = df_hk_comparison_em(HkComparisonQuery(dataset="valuation", code="03900"))
print(df.head(2).to_string(na_rep="None", line_width=160))

print()
print("规模比较（scale）")
df = df_hk_comparison_em(HkComparisonQuery(dataset="scale", code="03900"))
print(df.head(2).to_string(na_rep="None", line_width=160))
```

## 数据示例（DataFrame）

```text
成长性比较（growth）
     目标证券代码   目标代码   对比代码    对比证券代码   对比名称         报告期     行业类型ID 行业类型 行业名称       行业英文名  基本每股收益同比增长率（%）  基本每股收益同比增长率排名  营业收入同比增长率（%）  营业收入同比增长率排名  \
0  03900.HK  03900  00720  00720.HK  意达利控股  2026-06-30  403009001    2   地产  Properties     1441.713156              1     34.196872           24
1  03900.HK  03900  03603  03603.HK   信基沙溪  2026-06-30  403009001    2   地产  Properties      700.000000              3     -7.547623          124

   营业利润同比增长率（%）  营业利润同比增长率排名  总资产同比增长率（%）  总资产同比增长率排名
0    404.387337           15    -0.313780          53
1   3294.186859            2    30.492305           1

估值比较（valuation）
     目标证券代码   目标代码   对比代码    对比证券代码   对比名称        估值日期     行业类型ID 行业类型 行业名称       行业英文名  市盈率TTM（倍）  市盈率TTM排名  市盈率LYR（倍）  市盈率LYR排名  市净率MRQ（倍）  市净率MRQ排名  \
0  03900.HK  03900  01638  01638.HK  佳兆业集团  2026-12-17  403009001    2   地产  Properties   0.002497         1   0.002508         1   0.060198        24
1  03900.HK  03900  01628  01628.HK   禹洲集团  2026-12-17  403009001    2   地产  Properties   0.003941         2   0.004043         2   0.011234         2

   市净率LYR（倍）  市净率LYR排名  市销率TTM（倍）  市销率TTM排名  市销率LYR（倍）  市销率LYR排名  市现率TTM（倍）  市现率TTM排名  市现率LYR（倍）  市现率LYR排名
0   0.012071         4   0.016232        15   0.013873        18   0.287808        21  -0.457848       242
1   0.007486         1   0.014117        10   0.014930        20   0.073493         6  -1.176879       221

规模比较（scale）
     目标证券代码   目标代码   对比代码    对比证券代码     对比名称     最新标准报告期     行业类型ID 行业类型 行业名称       行业英文名        港股口径市值  港股口径市值排名           总市值  总市值排名 营业总收入  营业总收入排名   净利润  \
0  03900.HK  03900  80016  80016.HK  新鸿基地产-R  2026-12-17  403009001    2   地产  Properties  2.563087e+11         1  2.563087e+11      1  None      255  None
1  03900.HK  03900  00016  00016.HK    新鸿基地产  2026-12-17  403009001    2   地产  Properties  2.560923e+11         2  2.560923e+11      2  None      256  None

   净利润排名
0    256
1    253
```

> 黄金样本：`tests/fixtures/eastmoney/hk_comparison_live.json` ｜ 最近人工校验：2026-12-18
