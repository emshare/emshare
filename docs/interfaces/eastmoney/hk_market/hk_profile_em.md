# 港股资料与最新指标接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/hk_market/hk_profile/hk_profile_em.py`

## 接口名称

`hk_profile_em` / `df_hk_profile_em`：港股资料与最新指标：证券资料、公司资料、分红派息与最新指标；由 dataset 和 code 选择口径

## 目标地址

- <https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html>

## 描述

查询东方财富港股 F10：`security` 证券资料、`company` 公司资料、`dividend` 分红派息、`indicator` 最新指标。数据来自东财证券数据中心 F10 报表；返回 `DataRecordPage`，单只证券按 500 条/页自动翻完并校验记录身份与总数。最新指标的币种用同报告期财报摘要 `CURRENCY` 覆盖（主表自身 `CURRENCY` 与摘要冲突）；分红方案是文本原样保留，四个日期分别输出并统一为日期文本。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `security` | 证券资料 | 必须提供 5 位港股代码 |
| `company` | 公司资料 | 必须提供 5 位港股代码 |
| `dividend` | 分红派息 | 必须提供 5 位港股代码；只取上游基本方案 |
| `indicator` | 最新指标 | 必须提供 5 位港股代码；币种取同报告期财报摘要 |

## 限量 / 参数规则

每页 500 条，单只证券自动翻完全部页并校验总数、页长与身份唯一；公司/证券资料上游各返回 1 行。`dataset` 只接受上述四个值，`code` 必须是 5 位数字并保留前导零。最新指标 `PER_SHARES` 字符串转为数值；`NET_PROFIT_RATIO`、`ROE_AVG`、`ROA` 上游已是百分数，不再乘 100；`IS_CNY_CODE` 不能当作币种。分红 `PLAN_EXPLAIN` 为原文，除净日与发放日、截至过户日区间分别保留。

## 输入参数 `HkProfileQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"security"` | security 证券资料 / company 公司资料 / dividend 分红派息 / indicator 最新指标 |
| `code` | `str` | 否 | `"03900"` | 5 位港股代码（保留前导零） |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：security 15 列、company 19 列、dividend 8 列、indicator 40 列，顺序与 `fields` 一致。价格与市值单位为港元，比例与增长率为百分数，最新指标金额与每股指标按报告期币种（每股为报告期币种/股）；空结果仍保留全部列头。传 `columns={"name": "证券简称"}` 可按领域字段覆盖列名。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成。

### security

报表：`RPT_HKF10_INFO_SECURITYINFO`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 5 位证券代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 证券简称 |
| `security_type` | `SECURITY_TYPE` | — | 证券类型（如 H 股 / 非 H 股） |
| `listing_date` | `LISTING_DATE` | — | 上市日期 |
| `isin_code` | `ISIN_CODE` | — | ISIN（国际证券识别编码） |
| `board` | `BOARD` | — | 板块 |
| `trade_unit` | `TRADE_UNIT` | 股 | 每手股数 |
| `trade_market` | `TRADE_MARKET` | — | 交易所 |
| `sh_connect` | `GANGGUTONGBIAODISHEN` | — | 是否沪港通标的 |
| `sz_connect` | `GANGGUTONGBIAODIHU` | — | 是否深港通标的 |
| `par_value` | `PAR_VALUE` | — | 每股面值（带币种字符串原值） |
| `issue_price` | `ISSUE_PRICE` | — | 发行价（上游未标注币种） |
| `issue_num` | `ISSUE_NUM` | 股 | 发行量 |
| `year_settle_day` | `YEAR_SETTLE_DAY` | — | 年结日（MM-DD） |

### company

报表：`RPT_HKF10_INFO_ORGPROFILE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 5 位证券代码 |
| `org_name` | `ORG_NAME` | — | 公司名称 |
| `org_en_abbr` | `ORG_EN_ABBR` | — | 英文名称 |
| `belong_industry` | `BELONG_INDUSTRY` | — | 所属行业 |
| `found_date` | `FOUND_DATE` | — | 公司成立日期 |
| `chairman` | `CHAIRMAN` | — | 董事长 |
| `secretary` | `SECRETARY` | — | 公司秘书 |
| `account_firm` | `ACCOUNT_FIRM` | — | 核数师 |
| `reg_address` | `REG_ADDRESS` | — | 注册地址 |
| `address` | `ADDRESS` | — | 办公地址 |
| `year_settle_day` | `YEAR_SETTLE_DAY` | — | 年结日（MM-DD） |
| `emp_num` | `EMP_NUM` | 人 | 员工人数 |
| `org_tel` | `ORG_TEL` | — | 联系电话 |
| `org_fax` | `ORG_FAX` | — | 传真 |
| `org_email` | `ORG_EMAIL` | — | E-MAIL |
| `org_web` | `ORG_WEB` | — | 公司网址 |
| `org_profile` | `ORG_PROFILE` | — | 公司介绍（上游长文本） |
| `reg_place` | `REG_PLACE` | — | 注册地 |

### dividend

报表：`RPT_HKF10_MAIN_DIVBASIC`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 5 位证券代码 |
| `update_date` | `UPDATE_DATE` | — | 最新公告日期 |
| `report_type` | `REPORT_TYPE` | — | 分配类型（如年度分配） |
| `year` | `YEAR` | — | 财政年度 |
| `plan_explain` | `PLAN_EXPLAIN` | — | 分红方案原文（文本，不按每 10 股解析） |
| `ex_dividend_date` | `EX_DIVIDEND_DATE` | — | 除净日 |
| `transfer_end_date` | `TRANSFER_END_DATE` | — | 截至过户日（区间文本，末端以 ~ 分隔） |
| `dividend_date` | `DIVIDEND_DATE` | — | 发放日 |

### indicator

报表：`RPT_CUSTOM_HKF10_FN_MAININDICATORMAX`；币种来自同报告期财报摘要。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `secucode` | `SECUCODE` | — | 证券代码（带 .HK 后缀） |
| `code` | `SECURITY_CODE` | — | 5 位证券代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `security_inner_code` | `SECURITY_INNER_CODE` | — | 证券内部代码 |
| `report_date` | `REPORT_DATE` | — | 报告期 |
| `basic_eps` | `BASIC_EPS` | 报告期币种/股 | 基本每股收益 |
| `per_netcash_operate` | `PER_NETCASH_OPERATE` | 报告期币种/股 | 每股经营现金流 |
| `bps` | `BPS` | 报告期币种/股 | 每股净资产 |
| `bps_nediluted` | `BPS_NEDILUTED` | 报告期币种/股 | 每股净资产（摊薄） |
| `authorized_shares` | `COMMON_ACS` | 股 | 法定股本（上游列 COMMON_ACS） |
| `per_shares` | `PER_SHARES` | 股 | 每手股数（上游字符串转数值） |
| `issued_common_shares` | `ISSUED_COMMON_SHARES` | 股 | 已发行股本 |
| `hk_common_shares` | `HK_COMMON_SHARES` | 股 | 已发行股本-H 股 |
| `total_market_cap` | `TOTAL_MARKET_CAP` | 港元 | 总市值 |
| `hk_market_cap` | `HKSK_MARKET_CAP` | 港元 | 港股市值 |
| `operate_income` | `OPERATE_INCOME` | 报告期币种 | 营业总收入（财报币种） |
| `operate_income_sq` | `OPERATE_INCOME_SQ` | 报告期币种 | 营业总收入单季值（上游 SQ） |
| `operate_income_qoq` | `OPERATE_INCOME_QOQ` | % | 营业总收入滚动环比增长 |
| `operate_income_qoq_sq` | `OPERATE_INCOME_QOQ_SQ` | % | 营业总收入单季滚动环比增长（上游 SQ） |
| `holder_profit` | `HOLDER_PROFIT` | 报告期币种 | 净利润（财报币种） |
| `holder_profit_sq` | `HOLDER_PROFIT_SQ` | 报告期币种 | 净利润单季值（上游 SQ） |
| `holder_profit_qoq` | `HOLDER_PROFIT_QOQ` | % | 净利润滚动环比增长 |
| `holder_profit_qoq_sq` | `HOLDER_PROFIT_QOQ_SQ` | % | 净利润单季滚动环比增长（上游 SQ） |
| `pe_ttm` | `PE_TTM` | 倍 | 市盈率 TTM |
| `pe_ttm_sq` | `PE_TTM_SQ` | 倍 | 市盈率 TTM 单季值（上游 SQ） |
| `pb_ttm` | `PB_TTM` | 倍 | 市净率 TTM |
| `pb_ttm_sq` | `PB_TTM_SQ` | 倍 | 市净率 TTM 单季值（上游 SQ） |
| `net_profit_ratio` | `NET_PROFIT_RATIO` | % | 销售净利率（上游已是百分数） |
| `net_profit_ratio_sq` | `NET_PROFIT_RATIO_SQ` | % | 销售净利率单季值（上游 SQ） |
| `roe_avg` | `ROE_AVG` | % | 股东权益回报率（上游已是百分数） |
| `roe_avg_sq` | `ROE_AVG_SQ` | % | 股东权益回报率单季值（上游 SQ） |
| `roa` | `ROA` | % | 总资产回报率（上游已是百分数） |
| `roa_sq` | `ROA_SQ` | % | 总资产回报率单季值（上游 SQ） |
| `dividend_ttm` | `DIVIDEND_TTM` | 港元 | 每股股息 TTM |
| `dividend_lfy` | `DIVIDEND_LFY` | 港元 | 每股股息 LFY |
| `divi_ratio` | `DIVI_RATIO` | % | 派息比率 |
| `dividend_rate` | `DIVIDEND_RATE` | % | 股息率 TTM |
| `is_cny_code` | `IS_CNY_CODE` | — | 上游币种标记原值（不能作为币种） |
| `currency` | `CURRENCY` | — | 同报告期财报摘要币种（覆盖主表冲突的 CURRENCY） |

## 接口示例（领域模型）

```python
from em import hk_profile_em
from em.domain.queries import HkProfileQuery

page = hk_profile_em(HkProfileQuery(dataset="security", code="03900"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富港股 F10，采集于 2026-12-18。[原始请求与响应](../../../../tests/fixtures/eastmoney/hk_profile_live.json)。

```text
证券资料（security）
total: 1
{'secucode': '03900.HK', 'code': '03900', 'name': '绿城中国', 'security_type': '非H股', 'listing_date': '2006-07-13', 'isin_code': 'KYG4100M1050', 'board': '主板', 'trade_unit': 500, 'trade_market': '香港交易所', 'sh_connect': '是', 'sz_connect': '是', 'par_value': '0.10 HKD', 'issue_price': 8.22, 'issue_num': 373376500.0, 'year_settle_day': '12-31'}

公司资料（company）
total: 1
{'secucode': '03900.HK', 'code': '03900', 'org_name': '绿城中国控股有限公司', 'org_en_abbr': 'Greentown China Holdings Limited', 'belong_industry': '地产', 'found_date': '2005-08-31', 'chairman': '赵晖', 'secretary': '徐瑛', 'account_firm': '毕马威会计师事务所', 'reg_address': 'PO Box 309, Ugland House, Grand Cayman, Cayman Islands', 'address': '香港中环皇后大道中16-18号新世界大厦1期1406-1408室,中国浙江省杭州市杭大路1号黄龙世纪广场A座10楼', 'year_settle_day': '12-31', 'emp_num': 8682, 'org_tel': '(852) 2523 3138', 'org_fax': '(852) 2523 6608', 'org_email': 'ir@chinagreentown.com', 'org_web': 'www.chinagreentown.com,www.greentownchina.com', 'org_profile': '绿城中国控股有限公司(以下简称“绿城中国”)(股票代码03900.HK),1995年成立于杭州,是中国领先的优质房产品开发及生活综合服务供应商,以优质的产品品质和服务品质引领行业。绿城中国坚持“品质为先”的理念,先后引入九龙仓集团、中交集团作为战略性股东,以打造“TOP10中的品质标杆”为核心目标,布局三大板块。历经29年的发展,绿城中国总资产规模超5300亿元,净资产规模超1100亿元,“绿城”品牌价值达1150亿元,并蝉联“中国房地产百强企业综合实力TOP10”和“中国房地产顾客满意度领先品牌”,多年荣获“社会责任感企业”。绿城致力于实现“全品质、高质量、可持续”的发展,以“高颜值、极贤惠、最聪明,房低碳、全周期、人健康”为目标建设绿城“好房子”,不断满足人们对理想生活的追求。', 'reg_place': 'Cayman Islands 开曼群岛（英属）'}

分红派息（dividend）
total: 19
{'code': '03900', 'update_date': '2025-06-20', 'report_type': '年度分配', 'year': '2024', 'plan_explain': '每股派人民币0.3元(相当于港币0.328元)', 'ex_dividend_date': '2025-06-25', 'transfer_end_date': '2025-06-27~2025-07-02', 'dividend_date': '2025-07-31'}
{'code': '03900', 'update_date': '2024-06-14', 'report_type': '年度分配', 'year': '2023', 'plan_explain': '每股派人民币0.43元(相当于港币0.472元)', 'ex_dividend_date': '2024-06-19', 'transfer_end_date': '2024-06-21~2024-06-25', 'dividend_date': '2024-07-31'}

最新指标（indicator）
total: 1
{'org_code': '10097256', 'secucode': '03900.HK', 'code': '03900', 'name': '绿城中国', 'security_inner_code': '1000145041', 'report_date': '2026-06-30', 'basic_eps': 0.03, 'per_netcash_operate': 3.578893403824, 'bps': 13.815729681291, 'bps_nediluted': 13.815729681291, 'authorized_shares': 10000000000.0, 'per_shares': 500, 'issued_common_shares': 2539598690.0, 'hk_common_shares': 2539598690.0, 'total_market_cap': 12024999797.15, 'hk_market_cap': 12024999797.15, 'operate_income': 39481421000.0, 'operate_income_sq': 53368264000.0, 'operate_income_qoq': -8.961208999819, 'operate_income_qoq_sq': -10.213916236513, 'holder_profit': 81715000.0, 'holder_profit_sq': 209907000.0, 'holder_profit_qoq': -180.580089873079, 'holder_profit_qoq_sq': -114.943943533869, 'pe_ttm': -209.144096530063, 'pe_ttm_sq': -74.296409532693, 'pb_ttm': 0.297674053045, 'pb_ttm_sq': 0.545615903726, 'net_profit_ratio': 0.2247994063, 'net_profit_ratio_sq': 2.2700288696, 'roe_avg': 0.232572562198, 'roe_avg_sq': 0.583899246774, 'roa': 0.018265945453, 'roa_sq': 0.040921567415, 'dividend_ttm': None, 'dividend_lfy': None, 'divi_ratio': None, 'dividend_rate': None, 'is_cny_code': '0', 'currency': '人民币'}
```

## 接口示例（DataFrame）

```python
from em import df_hk_profile_em
from em.domain.queries import HkProfileQuery

df = df_hk_profile_em(HkProfileQuery(dataset="security", code="03900"))
```

## 数据示例（DataFrame）

```text
证券资料（security）
       证券代码     代码    名称 证券类型        上市日期          ISIN  板块  每手股数    交易所 是否沪港通标的 是否深港通标的      每股面值   发行价       发行量（股）    年结日
0  03900.HK  03900  绿城中国  非H股  2006-07-13  KYG4100M1050  主板   500  香港交易所       是       是  0.10 HKD  8.22  373376500.0  12-31

公司资料（company）
       证券代码     代码        公司名称                              英文名称 所属行业        成立日期 董事长 公司秘书        核数师                                                    注册地址                                                       办公地址    年结日  员工人数             联系电话               传真                 E-MAIL                                           公司网址                                                                                                                                                                                                                                                                                                                                                       公司介绍                      注册地
0  03900.HK  03900  绿城中国控股有限公司  Greentown China Holdings Limited   地产  2005-08-31  赵晖   徐瑛  毕马威会计师事务所  PO Box 309, Ugland House, Grand Cayman, Cayman Islands  香港中环皇后大道中16-18号新世界大厦1期1406-1408室,中国浙江省杭州市杭大路1号黄龙世纪广场A座10楼  12-31  8682  (852) 2523 3138  (852) 2523 6608  ir@chinagreentown.com  www.chinagreentown.com,www.greentownchina.com  绿城中国控股有限公司(以下简称“绿城中国”)(股票代码03900.HK),1995年成立于杭州,是中国领先的优质房产品开发及生活综合服务供应商,以优质的产品品质和服务品质引领行业。绿城中国坚持“品质为先”的理念,先后引入九龙仓集团、中交集团作为战略性股东,以打造“TOP10中的品质标杆”为核心目标,布局三大板块。历经29年的发展,绿城中国总资产规模超5300亿元,净资产规模超1100亿元,“绿城”品牌价值达1150亿元,并蝉联“中国房地产百强企业综合实力TOP10”和“中国房地产顾客满意度领先品牌”,多年荣获“社会责任感企业”。绿城致力于实现“全品质、高质量、可持续”的发展,以“高颜值、极贤惠、最聪明,房低碳、全周期、人健康”为目标建设绿城“好房子”,不断满足人们对理想生活的追求。  Cayman Islands 开曼群岛（英属）

分红派息（dividend）
      代码      最新公告日期  分配类型  财政年度                      分红方案         除净日                  截至过户日         发放日
0  03900  2025-06-20  年度分配  2024   每股派人民币0.3元(相当于港币0.328元)  2025-06-25  2025-06-27~2025-07-02  2025-07-31
1  03900  2024-06-14  年度分配  2023  每股派人民币0.43元(相当于港币0.472元)  2024-06-19  2024-06-21~2024-06-25  2024-07-31

最新指标（indicator）
       机构代码      证券代码     代码    名称        内部代码         报告期  基本每股收益（报告期币种/股）  每股经营现金流（报告期币种/股）  每股净资产（报告期币种/股）  每股净资产（摊薄，报告期币种/股）       法定股本（股）  每手股数      已发行股本（股）   已发行股本-H股（股）       总市值（港元）      港股市值（港元）  营业总收入（报告期币种）  营业总收入（单季，报告期币种）  营业总收入滚动环比（%）  营业总收入单季滚动环比（%）  净利润（报告期币种）  净利润（单季，报告期币种）  净利润滚动环比（%）  净利润单季滚动环比（%）      市盈率TTM  市盈率TTM（单季）    市净率TTM  市净率TTM（单季）  销售净利率（%）  销售净利率（单季，%）  股东权益回报率（%）  股东权益回报率（单季，%）  总资产回报率（%）  总资产回报率（单季，%） 每股股息TTM（港元） 每股股息LFY（港元） 派息比率（%） 股息率TTM（%） 上游币种标记 财报币种
0  10097256  03900.HK  03900  绿城中国  1000145041  2026-06-30             0.03          3.578893        13.81573           13.81573  1.000000e+10   500  2.539599e+09  2.539599e+09  1.202500e+10  1.202500e+10  3.948142e+10     5.336826e+10     -8.961209      -10.213916  81715000.0    209907000.0  -180.58009   -114.943944 -209.144097   -74.29641  0.297674    0.545616  0.224799     2.270029    0.232573       0.583899   0.018266      0.040922        None        None    None      None      0  人民币
```

> 黄金样本：`tests/fixtures/eastmoney/hk_profile_live.json` ｜ 最近人工校验：2026-12-18
