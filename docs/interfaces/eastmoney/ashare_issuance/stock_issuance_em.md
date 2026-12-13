# A 股发行与 IPO 审核数据

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_issuance/stock_issuance/stock_issuance_em.py`

## 接口名称

`stock_issuance_em` / `df_stock_issuance_em`：新股发行与打新收益率、首发申报、上会、IPO 辅导、注册审核、注册制达标企业、配股与增发

`StockIssuanceQuery.dataset` 选择报表，返回 `DataRecordPage`。`fields` 是当前 dataset 的稳定领域字段顺序，DataFrame 版按该顺序输出列。

## 目标地址

- <https://data.eastmoney.com/xg/xg/default_2.html>
- <https://data.eastmoney.com/xg/ipo/>
- <https://data.eastmoney.com/xg/pg/>
- <https://data.eastmoney.com/other/gkzf.html>

## 描述

查询 A 股发行与 IPO 审核链路的八类数据：新股申购与打新收益率、首发申报企业、上会信息、IPO 辅导、注册审核信息、注册制达标企业、配股与增发。数据来自东方财富数据中心，按 dataset 选择 `RPTA_APP_IPOAPPLY`、`RPT_NEEQ_ISSUEINFO_LIST`、`RPT_IPO_DECORGNEWEST`、`RPT_IPO_REVIEW`、`RPT_IPO_TUTRECORD`、`RPT_IPO_INFOALLNEW`、`RPT_KCB_IPO`、`RPT_IPO_ALLOTMENT`、`RPT_SEO_DETAIL` 等报表；返回动态字段 `DataRecordPage`，自动翻完全部页。

`apply` 的沪市范围包含科创板，`kcb` 只取科创板；`register` 的 `sh` / `sz` 分别只取沪主板 / 深主板。北交所新股申购以北交所报表为骨架，并用沪深报表的北交所子集补齐首日开盘溢价、网上有效申购等字段。

## dataset 与条件

| dataset | 数据集 | 可用条件 |
| --- | --- | --- |
| `apply` | 新股申购与打新收益率 | `market`；`bj` 走 `RPT_NEEQ_ISSUEINFO_LIST` |
| `declare` | 首发申报企业 | 无额外条件 |
| `review` | 新股上会信息 | 无额外条件 |
| `tutor` | IPO 辅导信息 | 无额外条件 |
| `register` | IPO 审核信息 | `market`：all / sh / sz / bj / kcb / cy |
| `qualified` | 注册制达标企业 | 无额外条件，固定 `ORG_TYPE_CODE` 为 03 |
| `allotment` | 配股 | 无额外条件 |
| `seasoned_issue` | 增发 | 无额外条件 |

## 限量 / 参数规则

数据中心单页最多 500 条，自动翻完全部页；`pageSize` 传更大值也只返回 500 条。`market` 未知值回退 `all`。`apply` 与北交所分支输出同一套 52 个字段：沪深提供发行、网上/网下申购、首日涨幅与每中一签获利，北交所提供申购资金/人数、稳获百股资金、每百股获利、年化收益与资金占用天数；两边报表没有的列一律为 `None`。`apply` 的 `all` 与 `bj` 都合并沪深报表与北交所报表，按代码取两边非空字段：`all` 以沪深报表为骨架（`total` 为沪深报表总数），`bj` 以北交所报表为骨架；北交所行的 `apply_fund_upper` 等取北交所报表，网上有效申购、首日开盘溢价、中签日期等取沪深报表。`top_apply_market_cap` 在北交所行仍为空：沪深报表该列是顶格资金，与“需配市值”口径不同。上会信息报表的北交所行拟融资额上游为万元，已换算为元。增发报表存在整行重复，接口按整行去重，`total` 为上游总数、`items` 可能少 2 条。增发报表的 `placing_ratio`、`offline_placing_shares`、`frozen_capital`、`ballot_num` 在抽样中上游为空；字段保留以兼容上游后续回填。发行总数与网上/网下有效申购股数统一为股，顶格需配市值统一为元；缺失值与 `-` 不转换为零。查无数据返回空 `items`，保留 `fields`。

## 输入参数 `StockIssuanceQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"apply"` | apply / declare / review / tutor / register / qualified / allotment / seasoned_issue |
| `market` | `str` | 否 | `"all"` | apply 与 register 的市场范围：all / sh / sz / bj / kcb / cy；apply.sh 含科创板，register.sh 仅沪主板；未知回退 all |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

`df_stock_issuance_em` 默认使用中文列名，可通过 `columns={"code": "股票代码"}` 覆盖；空结果也保留列。日期输出 `YYYY-MM-DD`；缺失值与 `-` 保留为 `None`，不转换为零。股数、金额和比例按字段表单位输出。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

### apply

报表：`RPTA_APP_IPOAPPLY`；北交所分支为 `RPT_NEEQ_ISSUEINFO_LIST`，同名字段直接复用，名称或单位不同的列按分支映射，首日均价分别取 `LD_AVERAGE_PRICE` 与 `AVERAGE_PRICE`。首日收盘涨跌幅沪深取 `LD_CLOSE_CHANGE`，北交所取 `FRIST_CLOSE_CHANGE`：北交所报表的 `LD_CLOSE_CHANGE` 是首日均价相对发行价的变化（实测 920113 为 46.60，而收盘涨跌幅为 35.52），未上市时 `FRIST_CLOSE_CHANGE` 为 -100，映射为空。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `market` | `SECURITY_CODE` | — | 由代码前缀推断的市场 |
| `apply_code` | `APPLY_CODE` | — | 申购代码 |
| `apply_date` | `APPLY_DATE` | — | 申购日期 |
| `result_date` | `RESULT_NOTICE_DATE` | — | 发行结果公告日（北交所；沪深为空） |
| `ballot_num_date` | `BALLOT_NUM_DATE` | — | 中签号公布日 |
| `ballot_pay_date` | `BALLOT_PAY_DATE` | — | 中签缴款日期 |
| `listing_date` | `LISTING_DATE` | — | 上市日期 |
| `issue_price` | `ISSUE_PRICE` | 元 | 发行价 |
| `issue_shares` | `ISSUE_NUM` | 股 | 发行总数 |
| `online_issue_shares` | `ONLINE_ISSUE_NUM` | 股 | 网上发行数量 |
| `online_apply_upper` | `ONLINE_APPLY_UPPER` | 股 | 网上申购上限 |
| `top_apply_market_cap` | `TOP_APPLY_MARKETCAP` | 元 | 顶格申购需配市值（沪深） |
| `latest_price` | `LATELY_PRICE` | 元 | 最新价 |
| `close_price` | `CLOSE_PRICE` | 元 | 收盘价 |
| `issue_pe` | `AFTER_ISSUE_PE` | 倍 | 发行市盈率 |
| `industry_pe` | `INDUSTRY_PE_RATIO` | 倍 | 行业市盈率 |
| `online_lottery_rate` | `ONLINE_ISSUE_LWR` | % | 网上中签率 |
| `online_valid_shares` | `SECURITY_CODE + ONLINE_VA_SHARES` | 股 | 网上有效申购股数（沪深为万股、北交所行为股，统一换算为股） |
| `online_valid_accounts` | `ONLINE_VA_NUM` | 户 | 网上有效申购户数 |
| `online_oversubscribe` | `ONLINE_ES_MULTIPLE` | 倍 | 网上超额认购倍数 |
| `offline_lottery_rate` | `OFFLINE_VAP_RATIO` | % | 网下配售中签率（沪深） |
| `offline_valid_shares` | `OFFLINE_VATS` | 股 | 网下有效申购股数（沪深） |
| `offline_valid_accounts` | `OFFLINE_VAP_OBJECT` | 户 | 网下有效申购户数（沪深） |
| `offline_oversubscribe` | `OFFLINE_VAS_MULTIPLE` | 倍 | 网下配售认购倍数（沪深） |
| `inquiry_multiple` | `INITIAL_MULTIPLE` | 倍 | 询价累计报价倍数 |
| `offline_quote_count` | `OFFLINE_EP_OBJECT` | 家 | 配售对象报价家数（沪深） |
| `first_day_open_premium_pct` | `LD_OPEN_PREMIUM` | % | 首日开盘溢价 |
| `first_day_close_change_pct` | `LD_CLOSE_CHANGE` | % | 上市首日收盘涨跌幅 |
| `first_day_high_change_pct` | `LD_HIGH_CHANG` | % | 首日最高涨幅（沪深） |
| `first_day_average_price` | `LD_AVERAGE_PRICE` | 元 | 首日成交均价 |
| `profit_per_lot` | `PROFIT` | 元 | 每中一签获利（沪深，首日均价与发行价之差 × 500） |
| `apply_fund_upper` | `APPLY_AMT_UPPER` | 元 | 顶格申购所需资金（北交所） |
| `apply_fund_100` | `APPLY_AMT_100` | 元 | 稳获百股所需资金（北交所） |
| `profit_per_100_shares` | `PER_SHARES_INCOME` | 元 | 每百股获利（北交所，首日均价与发行价之差 × 100） |
| `annualized_return_pct` | `CAPTURE_PROFIT` | % | 约合年化收益（北交所） |
| `apply_fund` | `VA_AMT` | 元 | 参与申购资金（北交所） |
| `apply_account_count` | `ORG_VAN` | 户 | 参与申购人数（北交所） |
| `fund_lock_days` | `TAKE_UP_TIME` | 天 | 资金占用天数（北交所） |
| `turnover_rate` | `TURNOVERRATE` | % | 换手率 |
| `ipo_yield` | `IPO_YIELD` | % | 打新收益率（沪深） |
| `info_code` | `INFO_CODE` | — | 招股说明书信息代码 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `raise_funds` | `TOTAL_RAISE_FUNDS` | 元 | 募集资金，上游亿元换算为元 |
| `ballot_num` | `BALLOT_NUM` | — | 中签号 |
| `online_apply_lower` | `ONLINE_APPLY_LOWER` | 股 | 网上申购下限 |
| `recommend_org` | `RECOMMEND_ORG` | — | 保荐机构 |
| `industry_name` | `INDUSTRY_NAME` | — | 所属行业 |
| `industry_code` | `INDUSTRY_CODE` | — | 行业代码 |
| `open_price` | `OPEN_PRICE` | 元 | 上市首日开盘价 |
| `amplitude` | `AMPLITUDE` | % | 上市首日振幅 |

### declare

报表：`RPT_IPO_DECORGNEWEST`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 证券代码 |
| `declare_org` | `DECLARE_ORG` | — | 申报企业 |
| `state` | `STATE` | — | 审核状态 |
| `market` | `PREDICT_LISTING_MARKET` | — | 拟上市地点 |
| `reg_address` | `REG_ADDRESS` | — | 注册地 |
| `recommend_org` | `RECOMMEND_ORG` | — | 保荐机构 |
| `law_firm` | `LAW_FIRM` | — | 律师事务所 |
| `account_firm` | `ACCOUNT_FIRM` | — | 会计师事务所 |
| `end_date` | `END_DATE` | — | 更新日期 |
| `info_code` | `INFO_CODE` | — | 招股说明书信息代码 |
| `org_code` | `ORG_CODE` | — | 机构代码 |
| `is_register` | `IS_REGISTER` | — | 是否注册制上游编码 |

### review

报表：`RPT_IPO_REVIEW`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 证券代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 证券简称 |
| `market` | `TRADE_MARKET` | — | 审核市场 |
| `review_date` | `REVIEW_DATE` | — | 上会日期 |
| `review_state` | `REVIEW_STATE` | — | 审核状态 |
| `review_member` | `REVIEW_MEMBER` | — | 参会委员 |
| `notice_date` | `NOTICE_DATE` | — | 公告日期 |
| `listing_date` | `LISTING_DATE` | — | 上市日期，未上市可空 |
| `issue_shares` | `ISSUE_NUM` | 股 | 发行数量 |
| `finance_amount` | `TRADE_MARKET + FINANCE_AMT_UPPER` | 元 | 拟融资额（北交所上游为万元，已换算为元） |
| `par_value` | `PAR_VALUE` | 元 | 每股面值 |
| `shares_before` | `TOTAL_SHARES` | 股 | 发行前总股本 |
| `total_shares_after` | `TOTAL_SHARES_AFTER` | 股 | 发行后总股本 |
| `issue_ratio_after` | `ISSUE_RATIO_AFTER` | % | 发行后发行比例，上游比例×100 |
| `lead_underwriter` | `LEAD_UNDERWRITER` | — | 主承销商 |
| `underwrite_way` | `UNDERWRITE_WAY` | — | 承销方式 |
| `info_code` | `INFO_CODE` | — | 招股说明书信息代码 |
| `org_code` | `ORG_CODE` | — | 机构代码 |

### tutor

报表：`RPT_IPO_TUTRECORD`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `tutor_object` | `TUTOR_OBJECT` | — | 辅导对象 |
| `org_code` | `ORG_CODE` | — | 辅导对象机构代码 |
| `tutor_org_code` | `TUTOR_ORG_CODE` | — | 辅导机构代码 |
| `tutor_org` | `TUTOR_ORG` | — | 辅导机构 |
| `process_state` | `TUTOR_PROCESS_STATE` | — | 辅导备案状态 |
| `dispatch_org` | `DISPATCH_ORG` | — | 派出机构 |
| `report_type` | `REPORT_TYPE` | — | 报告类型 |
| `report_title` | `REPORT_TITLE` | — | 报告标题 |
| `record_date` | `RECORD_DATE` | — | 备案日期 |

### register

报表：`RPT_IPO_INFOALLNEW`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 证券代码 |
| `declare_org` | `DECLARE_ORG` | — | 申报企业 |
| `state` | `STATE` | — | 最新审核状态 |
| `market` | `PREDICT_LISTING_MARKET` | — | 拟上市地点 |
| `reg_address` | `REG_ADDRESS` | — | 注册地 |
| `industry` | `CSRC_INDUSTRY` | — | 所属行业 |
| `accept_date` | `ACCEPT_DATE` | — | 受理日期 |
| `update_date` | `UPDATE_DATE` | — | 更新日期 |
| `recommend_org` | `RECOMMEND_ORG` | — | 保荐机构 |
| `law_firm` | `LAW_FIRM` | — | 律师事务所 |
| `account_firm` | `ACCOUNT_FIRM` | — | 会计师事务所 |
| `is_registration` | `IS_REGISTRATION` | — | 是否注册制上游编码 |
| `info_code` | `INFO_CODE` | — | 招股说明书信息代码 |
| `org_code` | `ORG_CODE` | — | 机构代码 |

### qualified

报表：`RPT_KCB_IPO`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `org_name` | `ORG_NAME` | — | 企业名称 |
| `code` | `SECURITY_CODE` | — | 证券代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 证券简称 |
| `org_type` | `ORG_TYPE` | — | 企业类型 |
| `business_scope` | `BUSINESS_SCOPE` | — | 经营范围 |
| `year_1y` | `YEAR_1Y` | — | 最近年度 |
| `operate_income_1y` | `OPERATE_INCOME_1Y` | 元 | 最近一年营业收入 |
| `net_profit_1y` | `NETPROFIT_1Y` | 元 | 最近一年净利润 |
| `accum_net_profit_2y` | `ACCUM_NETPROFIT_2Y` | 元 | 最近两年累计净利润 |
| `accum_operate_income_3y` | `ACCUM_OPERATEINCOME_3Y` | 元 | 最近三年累计营业收入 |
| `accum_research_3y` | `ACCUM_RESEARCH_3Y` | 元 | 最近三年累计研发投入 |
| `research_ratio_3y` | `RESEARCH_RATIO_3Y` | % | 最近三年研发投入占比 |
| `accum_cashflow_3y` | `ACCUM_CASHFLOW_3Y` | 元 | 最近三年累计经营现金流 |
| `total_market_cap` | `ZSZ` | 元 | 总市值 |
| `listing_date` | `LISTING_DATE` | — | 挂牌日期 |
| `review_date` | `REVIEW_DATE` | — | 审核日期 |
| `review_result` | `REVIEW_RESLUT` | — | 审核结果 |
| `found_date` | `FOUND_DATE` | — | 成立日期 |
| `legal_person` | `LEGAL_PERSON` | — | 法定代表人 |
| `chairman` | `CHAIRMAN` | — | 董事长 |
| `area` | `AREA` | — | 地区代码 |
| `listing_state` | `LISTING_STATE` | — | 挂牌状态上游编码 |
| `is_margin_target` | `IS_MARGININFO` | — | 是否两融标的上游编码 |

### allotment

报表：`RPT_IPO_ALLOTMENT`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `allotment_code` | `CORRECODE` | — | 配股代码 |
| `allotment_name` | `CORRECODE_NAME_ABBR` | — | 配股简称 |
| `allotment_ratio` | `PLACING_RATIO` | 股/10股 | 每 10 股配股数 |
| `issue_price` | `ISSUE_PRICE` | 元 | 配股价 |
| `total_shares_before` | `TOTAL_SHARES_BEFORE` | 股 | 配股前总股本 |
| `issue_shares` | `ISSUE_NUM` | 股 | 配股数量 |
| `total_shares_after` | `TOTAL_SHARES_AFTER` | 股 | 配股后总股本 |
| `equity_record_date` | `EQUITY_RECORD_DATE` | — | 股权登记日 |
| `pay_start_date` | `PAY_START_DATE` | — | 缴款起始日 |
| `pay_end_date` | `PAY_END_DATE` | — | 缴款截止日 |
| `listing_date` | `LISTING_DATE` | — | 上市日期 |
| `ex_dividend_date` | `EX_DIVIDEND_DATE` | — | 除权日 |
| `raise_funds` | `TOTAL_RAISE_FUNDS` | 元 | 募集资金 |
| `net_raise_funds` | `NET_RAISE_FUNDS` | 元 | 募集净额 |
| `underwrite_way` | `UNDERWRITE_WAY` | — | 承销方式 |
| `first_notice_date` | `FIRST_NOTICE_DATE` | — | 首次公告日 |
| `change_pct` | `CHANGE_RATE` | % | 最新价相对配股价涨跌幅 |
| `org_code` | `ORG_CODE` | — | 机构代码 |

### seasoned_issue

报表：`RPT_SEO_DETAIL`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `market` | `TRADE_MARKET` | — | 上市市场 |
| `issue_shares` | `ISSUE_NUM` | 股 | 发行数量 |
| `issue_way` | `ISSUE_WAY` | — | 发行方式 |
| `issue_price` | `ISSUE_PRICE` | 元 | 发行价 |
| `placing_ratio` | `PLACING_RATIO` | — | 配售比例上游原值 |
| `shares_before` | `ISSUE_SHARE_BEFORE` | 股 | 发行前总股本 |
| `shares_after` | `ISSUE_SHARE_AFTER` | 股 | 发行后总股本 |
| `seo_type` | `SEO_TYPE` | — | 增发类型上游编码 |
| `raise_funds` | `TOTAL_RAISE_FUNDS` | 元 | 募集资金 |
| `net_raise_funds` | `NET_RAISE_FUNDS` | 元 | 募集净额 |
| `issue_object` | `ISSUE_OBJECT` | — | 发行对象 |
| `issue_listing_date` | `ISSUE_LISTING_DATE` | — | 发行上市日 |
| `equity_record_date` | `EQUITY_RECORD_DATE` | — | 股权登记日 |
| `online_issue_shares` | `ONLINE_ISSUE_NUM` | 股 | 网上发行数量 |
| `offline_placing_shares` | `OFFLINE_PLACING_NUM` | 股 | 网下配售数量 |
| `frozen_capital` | `FROZEN_CAPITAL` | 元 | 冻结资金 |
| `online_lottery_rate` | `ONLINE_ISSUE_LWR` | % | 网上中签率 |
| `bvps_before` | `BVPS_BEFORE` | 元 | 发行前每股净资产 |
| `bvps_after` | `BVPS_AFTER` | 元 | 发行后每股净资产 |
| `price_principle` | `PRICE_PRINCIPLE` | — | 定价原则 |
| `ballot_num` | `BALLOT_NUM` | — | 中签号码 |
| `lead_underwriter` | `LEAD_UNDER_WRITER` | — | 主承销商 |
| `issue_date` | `ISSUE_DATE` | — | 发行日期 |
| `lockin_period` | `LOCKIN_PERIOD` | — | 锁定期限文本，如 1年 / 3年 |

## 接口示例（领域模型）

```python
from em import stock_issuance_em
from em.domain.queries import StockIssuanceQuery

print("新股申购与打新收益率（apply）")
page = stock_issuance_em(StockIssuanceQuery(dataset="apply", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("北交所新股申购（apply，北交所分支）")
page = stock_issuance_em(StockIssuanceQuery(dataset="apply", market="bj"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("首发申报企业（declare）")
page = stock_issuance_em(StockIssuanceQuery(dataset="declare", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("新股上会信息（review）")
page = stock_issuance_em(StockIssuanceQuery(dataset="review", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("IPO 辅导信息（tutor）")
page = stock_issuance_em(StockIssuanceQuery(dataset="tutor", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("IPO 审核信息（register）")
page = stock_issuance_em(StockIssuanceQuery(dataset="register", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("注册制达标企业（qualified）")
page = stock_issuance_em(StockIssuanceQuery(dataset="qualified", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("配股（allotment）")
page = stock_issuance_em(StockIssuanceQuery(dataset="allotment", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("增发（seasoned_issue）")
page = stock_issuance_em(StockIssuanceQuery(dataset="seasoned_issue", market="all"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-13。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_issuance_events.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

示例取最新一批申购记录：单条记录尚未上市时，上市日期、首日均价、首日涨幅与每中一签获利等字段为空，上市后由上游回填。

```text
新股申购与打新收益率（apply）
total: 4041
{'code': '688815', 'name': '羲禾科技', 'market': 'sh', 'apply_code': '787815', 'apply_date': '2026-12-16', 'result_date': None, 'ballot_num_date': '2026-12-18', 'ballot_pay_date': '2026-12-18', 'listing_date': None, 'issue_price': None, 'issue_shares': 32547420.0, 'online_issue_shares': 7811000.0, 'online_apply_upper': 7500.0, 'top_apply_market_cap': 75000.0, 'latest_price': None, 'close_price': None, 'issue_pe': None, 'industry_pe': None, 'online_lottery_rate': None, 'online_valid_shares': None, 'online_valid_accounts': None, 'online_oversubscribe': None, 'offline_lottery_rate': None, 'offline_valid_shares': None, 'offline_valid_accounts': None, 'offline_oversubscribe': None, 'inquiry_multiple': None, 'offline_quote_count': None, 'first_day_open_premium_pct': None, 'first_day_close_change_pct': None, 'first_day_high_change_pct': None, 'first_day_average_price': None, 'profit_per_lot': None, 'apply_fund_upper': None, 'apply_fund_100': None, 'profit_per_100_shares': None, 'annualized_return_pct': None, 'apply_fund': None, 'apply_account_count': None, 'fund_lock_days': None, 'turnover_rate': None, 'ipo_yield': None, 'info_code': 'AN202610141830470301', 'org_code': '10000729619', 'raise_funds': None, 'ballot_num': None, 'online_apply_lower': None, 'recommend_org': '国泰海通证券股份有限公司', 'industry_name': None, 'industry_code': None, 'open_price': None, 'amplitude': None}
{'code': '301639', 'name': '优邦科技', 'market': 'sz', 'apply_code': '301639', 'apply_date': '2026-12-10', 'result_date': None, 'ballot_num_date': '2026-12-14', 'ballot_pay_date': '2026-12-14', 'listing_date': None, 'issue_price': 28.08, 'issue_shares': 26666667.0, 'online_issue_shares': 11600500.0, 'online_apply_upper': 6500.0, 'top_apply_market_cap': 65000.0, 'latest_price': None, 'close_price': None, 'issue_pe': 30.0, 'industry_pe': 52.31, 'online_lottery_rate': 0.0165826342, 'online_valid_shares': 69955713000.0, 'online_valid_accounts': 12841068, 'online_oversubscribe': 6030.4, 'offline_lottery_rate': None, 'offline_valid_shares': None, 'offline_valid_accounts': None, 'offline_oversubscribe': None, 'inquiry_multiple': 5021.53, 'offline_quote_count': 10543, 'first_day_open_premium_pct': None, 'first_day_close_change_pct': None, 'first_day_high_change_pct': None, 'first_day_average_price': None, 'profit_per_lot': None, 'apply_fund_upper': None, 'apply_fund_100': None, 'profit_per_100_shares': None, 'annualized_return_pct': None, 'apply_fund': None, 'apply_account_count': None, 'fund_lock_days': None, 'turnover_rate': None, 'ipo_yield': None, 'info_code': 'AN202608231828341837', 'org_code': '10511924', 'raise_funds': 748800000.0, 'ballot_num': None, 'online_apply_lower': None, 'recommend_org': '申万宏源证券承销保荐有限责任公司', 'industry_name': '计算机、通信和其他电子设备制造业', 'industry_code': '39', 'open_price': None, 'amplitude': None}

北交所新股申购（apply，北交所分支）
total: 365
{'code': '920097', 'name': '泓毅股份', 'market': 'bj', 'apply_code': '920097', 'apply_date': '2026-12-09', 'result_date': '2026-12-14', 'ballot_num_date': '2026-12-14', 'ballot_pay_date': None, 'listing_date': None, 'issue_price': 13.49, 'issue_shares': 51680000.0, 'online_issue_shares': 45771300.0, 'online_apply_upper': 2288500.0, 'top_apply_market_cap': None, 'latest_price': None, 'close_price': None, 'issue_pe': 9.76, 'industry_pe': 19.96, 'online_lottery_rate': 0.04445658, 'online_valid_shares': 102957318400.0, 'online_valid_accounts': 475910, 'online_oversubscribe': 2249.38593, 'offline_lottery_rate': None, 'offline_valid_shares': None, 'offline_valid_accounts': None, 'offline_oversubscribe': None, 'inquiry_multiple': None, 'offline_quote_count': None, 'first_day_open_premium_pct': None, 'first_day_close_change_pct': None, 'first_day_high_change_pct': None, 'first_day_average_price': None, 'profit_per_lot': None, 'apply_fund_upper': 30871865.0, 'apply_fund_100': 3034500.0, 'profit_per_100_shares': None, 'annualized_return_pct': None, 'apply_fund': 1388894225216.0, 'apply_account_count': 475910, 'fund_lock_days': 3, 'turnover_rate': None, 'ipo_yield': None, 'info_code': 'AN202612071832449475', 'org_code': '10493460', 'raise_funds': None, 'ballot_num': None, 'online_apply_lower': 100.0, 'recommend_org': None, 'industry_name': None, 'industry_code': None, 'open_price': None, 'amplitude': None}
{'code': '920113', 'name': '邦泽创科', 'market': 'bj', 'apply_code': '920113', 'apply_date': '2026-12-02', 'result_date': '2026-12-07', 'ballot_num_date': '2026-12-07', 'ballot_pay_date': None, 'listing_date': '2026-12-11', 'issue_price': 32.52, 'issue_shares': 10000000.0, 'online_issue_shares': 8500000.0, 'online_apply_upper': 425000.0, 'top_apply_market_cap': None, 'latest_price': 44.07, 'close_price': 44.07, 'issue_pe': 12.8, 'industry_pe': 37.78, 'online_lottery_rate': 0.02697028, 'online_valid_shares': 31516176100.0, 'online_valid_accounts': 454056, 'online_oversubscribe': 3707.78542, 'offline_lottery_rate': None, 'offline_valid_shares': None, 'offline_valid_accounts': None, 'offline_oversubscribe': None, 'inquiry_multiple': None, 'offline_quote_count': None, 'first_day_open_premium_pct': 45.879458794588, 'first_day_close_change_pct': 35.516605166052, 'first_day_high_change_pct': None, 'first_day_average_price': 47.675, 'profit_per_lot': None, 'apply_fund_upper': 13821000.0, 'apply_fund_100': 12057800.0, 'profit_per_100_shares': 1515.5, 'annualized_return_pct': 1.529183046106, 'apply_fund': 1024906046772.0, 'apply_account_count': 454056, 'fund_lock_days': 3, 'turnover_rate': 95.5457, 'ipo_yield': None, 'info_code': 'AN202611301832224940', 'org_code': '10000615630', 'raise_funds': None, 'ballot_num': None, 'online_apply_lower': 100.0, 'recommend_org': None, 'industry_name': None, 'industry_code': None, 'open_price': 47.44, 'amplitude': 18.7577}

首发申报企业（declare）
total: 3917
{'code': 'A26125', 'declare_org': '森泰英格(成都)数控刀具股份有限公司', 'state': '已问询', 'market': '北交所', 'reg_address': '四川', 'recommend_org': '开源证券股份有限公司', 'law_firm': '北京盈科(成都)律师事务所', 'account_firm': '大信会计师事务所(特殊普通合伙)', 'end_date': '2026-12-11', 'info_code': 'AN202606301826611809', 'org_code': '10566318', 'is_register': '1'}
{'code': 'A25156', 'declare_org': '北京华脉泰科医疗器械股份有限公司', 'state': '上市委会议通过', 'market': '北交所', 'reg_address': '北京', 'recommend_org': '中信证券股份有限公司', 'law_firm': '国浩律师(上海)事务所', 'account_firm': '容诚会计师事务所(特殊普通合伙)', 'end_date': '2026-12-11', 'info_code': 'AN202606221823744676', 'org_code': '10000206943', 'is_register': '1'}

新股上会信息（review）
total: 5221
{'code': 'A26161', 'name': '柳鑫股份', 'market': '深交所创业板', 'review_date': '2026-12-18', 'review_state': '未上会', 'review_member': '王靓,杨莉莉,钟文芳,高丁丁,喻婕', 'notice_date': '2026-11-13', 'listing_date': None, 'issue_shares': 28477400.0, 'finance_amount': 568591000.0, 'par_value': 1.0, 'shares_before': 85432042.0, 'total_shares_after': 113909442.0, 'issue_ratio_after': 25.0, 'lead_underwriter': '中信建投证券', 'underwrite_way': '余额包销', 'info_code': 'AN202611131831700905', 'org_code': '10483546'}
{'code': 'A26199', 'name': '点夺技术', 'market': '深交所创业板', 'review_date': '2026-12-17', 'review_state': '未上会', 'review_member': '王琨,李岚,贾蕊,高丁丁,黄路', 'notice_date': '2026-09-30', 'listing_date': None, 'issue_shares': 23000000.0, 'finance_amount': 987100000.0, 'par_value': 1.0, 'shares_before': 68997893.0, 'total_shares_after': 91997893.0, 'issue_ratio_after': 25.001, 'lead_underwriter': '兴业证券', 'underwrite_way': '余额包销', 'info_code': 'AN202609301830039198', 'org_code': '10000597051'}

IPO 辅导信息（tutor）
total: 5417
{'tutor_object': '青岛锐智智能装备科技股份有限公司', 'org_code': '10000257222', 'tutor_org_code': '10004894', 'tutor_org': '中泰证券股份有限公司', 'process_state': '辅导备案', 'dispatch_org': '青岛证监局', 'report_type': '辅导备案报告', 'report_title': '关于青岛锐智智能装备科技股份有限公司向不特定合格投资者公开发行股票并在北京证券交易所上市辅导备案报告', 'record_date': '2026-12-10'}
{'tutor_object': '湖南德智新材料股份有限公司', 'org_code': '10000573470', 'tutor_org_code': '10002269', 'tutor_org': '中信证券股份有限公司', 'process_state': '辅导备案', 'dispatch_org': '湖南证监局', 'report_type': '辅导备案报告', 'report_title': '关于湖南德智新材料股份有限公司首次公开发行股票并上市辅导备案报告', 'record_date': '2026-12-09'}

IPO 审核信息（register）
total: 4407
{'code': '874445', 'declare_org': '深圳市科金明电子股份有限公司', 'state': '注册', 'market': '北交所', 'reg_address': '广东省 深圳市', 'industry': '计算机、通信和其他电子设备制造业', 'accept_date': '2025-06-25', 'update_date': '2026-12-11', 'recommend_org': '浙商证券股份有限公司', 'law_firm': '北京德恒律师事务所', 'account_firm': '华兴会计师事务所(特殊普通合伙)', 'is_registration': '0', 'info_code': 'AN202607031826708324', 'org_code': '10702740'}
{'code': '873374', 'declare_org': '广州尚航信息科技股份有限公司', 'state': '终止', 'market': '北交所', 'reg_address': '广东省 广州市', 'industry': '软件和信息技术服务业', 'accept_date': '2024-12-23', 'update_date': '2026-12-11', 'recommend_org': '国泰海通证券股份有限公司', 'law_firm': '北京市中伦律师事务所', 'account_firm': '中兴华会计师事务所(特殊普通合伙)', 'is_registration': '0', 'info_code': 'AN202412231641400548', 'org_code': '10499186'}

注册制达标企业（qualified）
total: 213
{'org_name': '自贡东新电碳股份有限公司', 'code': '875295', 'name': '自贡东碳', 'org_type': '三板达标企业', 'business_scope': '一般项目:石墨及碳素制品制造;石墨及碳素制品销售;密封件制造;密封件销售;高性能密封材料销售;石墨烯材料销售;通用零部件制造;机械设备销售;通用设备制造(不含特种设备制造);橡胶制品制造;橡胶制品销售;锻件及粉末冶金制品制造;锻件及粉末冶金制品销售;五金产品零售;建筑材料销售;化工产品销售(不含许可类化工产品);金属材料销售;机械电气设备销售;新材料技术研发;技术服务、技术开发、技术咨询、技术交流、技术转让、技术推广;货物进出口;技术进出口;非居住房地产租赁;土地使用权租赁。(除依法须经批准的项目外,凭营业执照依法自主开展经营活动)', 'year_1y': '2025', 'operate_income_1y': 112131990.87, 'net_profit_1y': 24353700.0, 'accum_net_profit_2y': 25395500.0, 'accum_operate_income_3y': 203909089.11, 'accum_research_3y': 12371100.0, 'research_ratio_3y': 6.07, 'accum_cashflow_3y': -65335329.91, 'total_market_cap': 1063651008.0, 'listing_date': '2026-10-28', 'review_date': None, 'review_result': None, 'found_date': '2003-11-03', 'legal_person': '吴德华', 'chairman': '吴德华', 'area': '510000', 'listing_state': '0', 'is_margin_target': '0'}
{'org_name': '博创智能装备股份有限公司', 'code': '875282', 'name': '博创智能', 'org_type': '三板达标企业', 'business_scope': '塑料加工专用设备制造;塑料加工专用设备销售;日用化工专用设备制造;机械设备研发;机械设备销售;专用设备制造(不含许可类专业设备制造);模具销售;模具制造;建筑材料生产专用机械制造;工业自动控制系统装置制造;工业自动控制系统装置销售;工业机器人制造;物联网技术研发;大数据服务;数据处理和存储支持服务;信息系统集成服务;机械零件、零部件加工;电气设备销售;机械电气设备制造;包装专用设备制造;包装专用设备销售;铸造机械制造;铸造机械销售;有色金属铸造;黑色金属铸造;金属制日用品制造;金属制品销售;货物进出口;技术进出口。', 'year_1y': '2025', 'operate_income_1y': 1114841273.51, 'net_profit_1y': 70445200.0, 'accum_net_profit_2y': 123280100.0, 'accum_operate_income_3y': 3342392733.64, 'accum_research_3y': 174924566.93, 'research_ratio_3y': 5.23, 'accum_cashflow_3y': 55518985.26, 'total_market_cap': 3298350000.0, 'listing_date': '2026-11-03', 'review_date': None, 'review_result': None, 'found_date': '2002-12-26', 'legal_person': '朱康建', 'chairman': '朱康建', 'area': '440000', 'listing_state': '0', 'is_margin_target': '0'}

配股（allotment）
total: 982
{'code': '300176', 'name': '鸿特科技', 'allotment_code': '380176', 'allotment_name': '鸿特A1配', 'allotment_ratio': 4.0, 'issue_price': 3.36, 'total_shares_before': 387280800.0, 'issue_shares': 144173119.0, 'total_shares_after': 531453919.0, 'equity_record_date': '2026-08-12', 'pay_start_date': '2026-08-13', 'pay_end_date': '2026-08-19', 'listing_date': '2026-09-02', 'ex_dividend_date': '2026-08-21', 'raise_funds': 484421679.84, 'net_raise_funds': 475540531.83, 'underwrite_way': '代销', 'first_notice_date': '2026-08-10', 'change_pct': 26.5356, 'org_code': '10157982'}
{'code': '000049', 'name': '德赛电池', 'allotment_code': '080049', 'allotment_name': '德赛A1配', 'allotment_ratio': 3.0, 'issue_price': 21.16, 'total_shares_before': 299386862.0, 'issue_shares': 85251672.0, 'total_shares_after': 384638534.0, 'equity_record_date': '2023-11-29', 'pay_start_date': '2023-11-30', 'pay_end_date': '2023-12-06', 'listing_date': '2023-12-25', 'ex_dividend_date': '2023-12-08', 'raise_funds': 1803925379.52, 'net_raise_funds': 1798339155.6, 'underwrite_way': '代销', 'first_notice_date': '2023-11-27', 'change_pct': None, 'org_code': '10004132'}

增发（seasoned_issue）
total: 5961
{'code': '600529', 'name': '山东药玻', 'market': '上交所主板', 'issue_shares': 199084233.0, 'issue_way': '网下定价发行', 'issue_price': 14.29, 'placing_ratio': None, 'shares_before': 663614113.0, 'shares_after': 862698346.0, 'seo_type': '1', 'raise_funds': 2844913689.57, 'net_raise_funds': 2837592934.85, 'issue_object': '中国国际医药卫生有限公司,山东耀新健康产业有限公司', 'issue_listing_date': '2026-12-11', 'equity_record_date': '2026-12-11', 'online_issue_shares': None, 'offline_placing_shares': None, 'frozen_capital': None, 'online_lottery_rate': None, 'bvps_before': None, 'bvps_after': None, 'price_principle': '发行价格不低于定价基准日前20个交易日股票交易均价(定价基准日前20个交易日公司股票交易均价=定价基准日前20个交易日股票交易总额/定价基准日前20个交易日股票交易总量)的80%。', 'ballot_num': None, 'lead_underwriter': None, 'issue_date': '2026-12-07', 'lockin_period': '3年'}
{'code': '920113', 'name': '邦泽创科', 'market': '北京证券交易所', 'issue_shares': 10000000.0, 'issue_way': '战略配售,网上定价发行', 'issue_price': 32.52, 'placing_ratio': None, 'shares_before': 52678571.0, 'shares_after': 62678571.0, 'seo_type': '2', 'raise_funds': None, 'net_raise_funds': None, 'issue_object': None, 'issue_listing_date': '2026-12-11', 'equity_record_date': None, 'online_issue_shares': 8500000.0, 'offline_placing_shares': None, 'frozen_capital': None, 'online_lottery_rate': 0.02697028, 'bvps_before': None, 'bvps_after': None, 'price_principle': None, 'ballot_num': None, 'lead_underwriter': '东莞证券股份有限公司', 'issue_date': '2026-12-02', 'lockin_period': '0.5-1年'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_issuance_em
from em.domain.queries import StockIssuanceQuery

print("新股申购与打新收益率（apply）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="apply", market="all"))
print(df.to_string(na_rep="None"))

print()
print("北交所新股申购（apply，北交所分支）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="apply", market="bj"))
print(df.to_string(na_rep="None"))

print()
print("首发申报企业（declare）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="declare", market="all"))
print(df.to_string(na_rep="None"))

print()
print("新股上会信息（review）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="review", market="all"))
print(df.to_string(na_rep="None"))

print()
print("IPO 辅导信息（tutor）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="tutor", market="all"))
print(df.to_string(na_rep="None"))

print()
print("IPO 审核信息（register）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="register", market="all"))
print(df.to_string(na_rep="None"))

print()
print("注册制达标企业（qualified）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="qualified", market="all"))
print(df.to_string(na_rep="None"))

print()
print("配股（allotment）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="allotment", market="all"))
print(df.to_string(na_rep="None"))

print()
print("增发（seasoned_issue）")
df = df_stock_issuance_em(StockIssuanceQuery(dataset="seasoned_issue", market="all"))
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
新股申购与打新收益率（apply）
       代码    简称  市场    申购代码        申购日期 中签结果公告日      中签号公布日      中签缴款日期  上市日期    发行价        发行数量      网上发行数量  网上申购上限  顶格申购需配市值   最新价   收盘价  发行市盈率  行业市盈率     网上中签率      网上有效申购股数    网上有效申购户数  网上超额认购倍数 网下配售中签率 网下有效申购股数 网下有效申购户数 网下配售认购倍数  询价累计报价倍数  配售对象报价家数 首日开盘溢价 上市首日收盘涨跌幅 首日最高涨幅  首日均价 每中一签获利 顶格申购所需资金 稳获百股所需资金 每百股获利 约合年化收益 参与申购资金 参与申购人数 资金占用天数   换手率 打新收益率             招股说明书信息代码         机构代码         募集资金  中签号码 网上申购下限              保荐机构              所属行业  行业代码   开盘价    振幅
0  688815  羲禾科技  sh  787815  2026-12-16    None  2026-12-18  2026-12-18  None   None  32547420.0   7811000.0  7500.0   75000.0  None  None   None   None      None          None        None      None    None     None     None     None      None      None   None      None   None  None   None     None     None  None   None   None   None   None  None  None  AN202610141830470301  10000729619         None  None   None      国泰海通证券股份有限公司              None  None  None  None
1  301639  优邦科技  sz  301639  2026-12-10    None  2026-12-14  2026-12-14  None  28.08  26666667.0  11600500.0  6500.0   65000.0  None  None   30.0  52.31  0.016583  6.995571e+10  12841068.0    6030.4    None     None     None     None   5021.53   10543.0   None      None   None  None   None     None     None  None   None   None   None   None  None  None  AN202608231828341837     10511924  748800000.0  None   None  申万宏源证券承销保荐有限责任公司  计算机、通信和其他电子设备制造业    39  None  None

北交所新股申购（apply，北交所分支）
       代码    简称  市场    申购代码        申购日期     中签结果公告日      中签号公布日 中签缴款日期        上市日期    发行价        发行数量      网上发行数量     网上申购上限 顶格申购需配市值    最新价    收盘价  发行市盈率  行业市盈率     网上中签率      网上有效申购股数  网上有效申购户数    网上超额认购倍数 网下配售中签率 网下有效申购股数 网下有效申购户数 网下配售认购倍数 询价累计报价倍数 配售对象报价家数     首日开盘溢价  上市首日收盘涨跌幅 首日最高涨幅    首日均价 每中一签获利    顶格申购所需资金    稳获百股所需资金   每百股获利    约合年化收益        参与申购资金  参与申购人数  资金占用天数      换手率 打新收益率             招股说明书信息代码         机构代码  募集资金  中签号码  网上申购下限  保荐机构  所属行业  行业代码    开盘价       振幅
0  920097  泓毅股份  bj  920097  2026-12-09  2026-12-14  2026-12-14   None        None  13.49  51680000.0  45771300.0  2288500.0     None   None   None   9.76  19.96  0.044457  1.029573e+11    475910  2249.38593    None     None     None     None     None     None       None       None   None    None   None  30871865.0   3034500.0    None      None  1.388894e+12  475910       3     None  None  AN202612071832449475     10493460  None  None   100.0  None  None  None   None     None
1  920113  邦泽创科  bj  920113  2026-12-02  2026-12-07  2026-12-07   None  2026-12-11  32.52  10000000.0   8500000.0   425000.0     None  44.07  44.07  12.80  37.78  0.026970  3.151618e+10    454056  3707.78542    None     None     None     None     None     None  45.879459  35.516605   None  47.675   None  13821000.0  12057800.0  1515.5  1.529183  1.024906e+12  454056       3  95.5457  None  AN202611301832224940  10000615630  None  None   100.0  None  None  None  47.44  18.7577

首发申报企业（declare）
       代码                申报企业     审核状态   市场 注册地        保荐机构          律师事务所            会计师事务所        更新日期             招股说明书信息代码         机构代码 是否注册制
0  A26125  森泰英格(成都)数控刀具股份有限公司      已问询  北交所  四川  开源证券股份有限公司  北京盈科(成都)律师事务所  大信会计师事务所(特殊普通合伙)  2026-12-11  AN202606301826611809     10566318     1
1  A25156    北京华脉泰科医疗器械股份有限公司  上市委会议通过  北交所  北京  中信证券股份有限公司    国浩律师(上海)事务所  容诚会计师事务所(特殊普通合伙)  2026-12-11  AN202606221823744676  10000206943     1

新股上会信息（review）
       代码    简称      市场        上会日期 审核状态               参会委员        公告日期  上市日期        发行数量         拟融资额  每股面值      发行前总股本       发行后总股本  发行后发行比例    主承销商  承销方式             招股说明书信息代码         机构代码
0  A26161  柳鑫股份  深交所创业板  2026-12-18  未上会  王靓,杨莉莉,钟文芳,高丁丁,喻婕  2026-11-13  None  28477400.0  568591000.0   1.0  85432042.0  113909442.0   25.000  中信建投证券  余额包销  AN202611131831700905     10483546
1  A26199  点夺技术  深交所创业板  2026-12-17  未上会    王琨,李岚,贾蕊,高丁丁,黄路  2026-09-30  None  23000000.0  987100000.0   1.0  68997893.0   91997893.0   25.001    兴业证券  余额包销  AN202609301830039198  10000597051

IPO 辅导信息（tutor）
               辅导对象         机构代码    辅导机构代码        辅导机构 辅导备案状态   派出机构    报告类型                                                报告标题        备案日期
0  青岛锐智智能装备科技股份有限公司  10000257222  10004894  中泰证券股份有限公司   辅导备案  青岛证监局  辅导备案报告  关于青岛锐智智能装备科技股份有限公司向不特定合格投资者公开发行股票并在北京证券交易所上市辅导备案报告  2026-12-10
1     湖南德智新材料股份有限公司  10000573470  10002269  中信证券股份有限公司   辅导备案  湖南证监局  辅导备案报告                    关于湖南德智新材料股份有限公司首次公开发行股票并上市辅导备案报告  2026-12-09

IPO 审核信息（register）
       代码            申报企业 审核状态   市场      注册地              所属行业        受理日期        更新日期          保荐机构       律师事务所             会计师事务所 是否注册制             招股说明书信息代码      机构代码
0  874445  深圳市科金明电子股份有限公司   注册  北交所  广东省 深圳市  计算机、通信和其他电子设备制造业  2025-06-25  2026-12-11    浙商证券股份有限公司   北京德恒律师事务所   华兴会计师事务所(特殊普通合伙)     0  AN202607031826708324  10702740
1  873374  广州尚航信息科技股份有限公司   终止  北交所  广东省 广州市        软件和信息技术服务业  2024-12-23  2026-12-11  国泰海通证券股份有限公司  北京市中伦律师事务所  中兴华会计师事务所(特殊普通合伙)     0  AN202412231641400548  10499186

注册制达标企业（qualified）
           企业名称      代码    简称    企业类型                                                                                                                                                                                                                                                                           经营范围  最近年度      最近一年营业收入     最近一年净利润    最近两年累计净利润    最近三年累计营业收入    最近三年累计研发投入  最近三年研发投入占比  最近三年累计经营现金流           总市值        上市日期  上会日期  审核结果        成立日期 法定代表人  董事长    地区代码 挂牌状态 是否两融标的
0  自贡东新电碳股份有限公司  875295  自贡东碳  三板达标企业  一般项目:石墨及碳素制品制造;石墨及碳素制品销售;密封件制造;密封件销售;高性能密封材料销售;石墨烯材料销售;通用零部件制造;机械设备销售;通用设备制造(不含特种设备制造);橡胶制品制造;橡胶制品销售;锻件及粉末冶金制品制造;锻件及粉末冶金制品销售;五金产品零售;建筑材料销售;化工产品销售(不含许可类化工产品);金属材料销售;机械电气设备销售;新材料技术研发;技术服务、技术开发、技术咨询、技术交流、技术转让、技术推广;货物进出口;技术进出口;非居住房地产租赁;土地使用权租赁。(除依法须经批准的项目外,凭营业执照依法自主开展经营活动)  2025  1.121320e+08  24353700.0   25395500.0  2.039091e+08  1.237110e+07        6.07 -65335329.91  1.063651e+09  2026-10-28  None  None  2003-11-03   吴德华  吴德华  510000    0      0
1  博创智能装备股份有限公司  875282  博创智能  三板达标企业           塑料加工专用设备制造;塑料加工专用设备销售;日用化工专用设备制造;机械设备研发;机械设备销售;专用设备制造(不含许可类专业设备制造);模具销售;模具制造;建筑材料生产专用机械制造;工业自动控制系统装置制造;工业自动控制系统装置销售;工业机器人制造;物联网技术研发;大数据服务;数据处理和存储支持服务;信息系统集成服务;机械零件、零部件加工;电气设备销售;机械电气设备制造;包装专用设备制造;包装专用设备销售;铸造机械制造;铸造机械销售;有色金属铸造;黑色金属铸造;金属制日用品制造;金属制品销售;货物进出口;技术进出口。  2025  1.114841e+09  70445200.0  123280100.0  3.342393e+09  1.749246e+08        5.23  55518985.26  3.298350e+09  2026-11-03  None  None  2002-12-26   朱康建  朱康建  440000    0      0

配股（allotment）
       代码    简称    配股代码   配股简称  每 10 股配股数    发行价       配股前总股本         发行数量       发行后总股本       股权登记日       缴款起始日       缴款截止日        上市日期         除权日          募集资金          募集净额 承销方式       首次公告日      涨跌幅      机构代码
0  300176  鸿特科技  380176  鸿特A1配        4.0   3.36  387280800.0  144173119.0  531453919.0  2026-08-12  2026-08-13  2026-08-19  2026-09-02  2026-08-21  4.844217e+08  4.755405e+08   代销  2026-08-10  26.5356  10157982
1  000049  德赛电池  080049  德赛A1配        3.0  21.16  299386862.0   85251672.0  384638534.0  2023-11-29  2023-11-30  2023-12-06  2023-12-25  2023-12-08  1.803925e+09  1.798339e+09   代销  2023-11-27     None  10004132

增发（seasoned_issue）
       代码    简称       市场         发行数量         发行方式    发行价  配售比例       发行前总股本       发行后总股本 增发类型          募集资金          募集净额                       发行对象       发行上市日       股权登记日     网上发行数量 网下配售数量  冻结资金    网上中签率 发行前每股净资产 发行后每股净资产                                                                                        定价原则  中签号码        主承销商        发行日期    锁定期限
0  600529  山东药玻    上交所主板  199084233.0       网下定价发行  14.29  None  663614113.0  862698346.0    1  2.844914e+09  2.837593e+09  中国国际医药卫生有限公司,山东耀新健康产业有限公司  2026-12-11  2026-12-11       None   None  None     None     None     None  发行价格不低于定价基准日前20个交易日股票交易均价(定价基准日前20个交易日公司股票交易均价=定价基准日前20个交易日股票交易总额/定价基准日前20个交易日股票交易总量)的80%。  None        None  2026-12-07      3年
1  920113  邦泽创科  北京证券交易所   10000000.0  战略配售,网上定价发行  32.52  None   52678571.0   62678571.0    2          None          None                       None  2026-12-11        None  8500000.0   None  None  0.02697     None     None                                                                                        None  None  东莞证券股份有限公司  2026-12-02  0.5-1年
```
