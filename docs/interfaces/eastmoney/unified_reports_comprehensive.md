# 新增统一查询入口全面在线验收（2026-12-03）

> 当前默认参数补充（2026-12-05）：股东有报告期的全市场查询取最近季末，指定代码的个股持股报表取该股最新报告期，户数取各股最新统计；股东协同不使用报告期。下文保留原验收时间、原始响应和测试结果，当前调用规则见 [股东接口](./ashare_shareholders/shareholder_data_em.md)。

新增入口的全部 dataset、适用市场、机构类型、公告类型、代码过滤、默认参数和持股增减类型共验证 **56 个场景**。其中 **53 个返回非空数据，3 个返回上游 9701**；三个失败分支均使用 `RPT_MUTUAL_STOCK_NORTHSTA`。请求经过项目的 HttpClient、真实请求构建器、来源解析器与 DataFrame 转换。

2026-12-04 起，股东有报告期的报表与质押比例在日期留空时改为取最新报告期/交易日，`details` 未给代码时取最近公告日；公告日期留空时取最近一天。另外清理了冗余的 `key_columns` 与股东户数的 `quoteColumns`，部分样本请求参数已按当前构建器重建，payload 仍为原始真实响应；当前默认行为以各接口文档为准。

这次验证覆盖每个场景的前两页（有第二页时），每页 2 条；当日资金汇总只有 4 条。验证覆盖范围为所列场景，不代表穷尽全部日期、股票或上游记录。另对四个公开取数入口和四个 DataFrame 入口，以有界单股/日期查询取完全部页并检查条数一致。

真实请求、响应与 UTC 时间保存在 [56 场景样本](../../../tests/fixtures/eastmoney/unified_reports_comprehensive.json)；出口对照和公开入口验收保存在 [直连/代理证据](../../../tests/fixtures/eastmoney/unified_reports_routes.json)。样本不含代理源、IP 地址或认证凭证，代理出口仅用哈希标识。

## 按入口汇总

| 入口 | 场景数 | 非空成功 | 在线不可用 |
| --- | --- | --- | --- |
| 股东 | 17 | 17 | 0 |
| 质押 | 9 | 9 | 0 |
| 沪深港通 | 19 | 16 | 3：每日持股 north / sh / sz |
| A 股公告 | 11 | 11 | 0 |

股东覆盖七类报表、最新户数、单股过滤、全部协同、默认参数和新进/增加/不变/减少；质押覆盖五类 dataset、银行/证券、单股比例/明细及默认参数；沪深港通覆盖六个资金流市场、汇总、四个每日持股市场、四个机构统计市场、A 股/港股历史及机构明细；公告覆盖八类类型、个股、个股财报及默认参数。

## 9701 的原因对照

直连请求以 2024-08-16、2024-06-28、2024-01-10 三个日期分别查询 north / sh / sz，均返回 `9701：服务器繁忙`；同表最小列且不加过滤也返回 9701。其他数据中心报表在同一时间段可用。

使用用户提供的可用代理源，强制 `proxy_mode=always`，关闭本次测试的行情预筛选。三个独立代理出口分别进行八次请求：正常公司质押比例、north 普通列/ALL、sh 普通列/ALL、sz 普通列/ALL、再次查询正常公司质押比例。每轮开始与结束的正常报表都返回 `code=0`，中间六个请求均为 9701。每次请求的传输统计都是 `proxy_attempts=1`、`direct_attempts=0`，不存在以直连结果冒充代理对照的情况。

| 代理轮次 | 脱敏出口标识 | 前置正常报表 | 每日持股六次 | 后置正常报表 |
| --- | --- | --- | --- |
| 4 | `3793edcde043` | 0 | 6 × 9701 | 0 |
| 5 | `9d0b596736be` | 0 | 6 × 9701 | 0 |
| 6 | `9f2bd31b47af` | 0 | 6 × 9701 | 0 |

**结论：换三个实际可用代理出口没有消除 9701，现有证据不支持仅当前直连 IP 被封的解释。问题集中在北向每日持股这张报表，更像是上游报表服务或报表访问策略的限制。** 错误码本身不能确定内部原因，也不能排除更细的 IP/权限策略；是否停服、后端故障或访问策略变更，仍需上游确认。接口将这类答复作为错误，不返回伪造的空结果。

初次代理源因白名单拒绝，用户添加后变为账号过期/无额度；用户提供新代理链接后完成上述实际代理测试。未修改持久环境配置。

## 本轮发现并修复的问题

- 股东 `holder_analysis` 的三个公告后涨幅是计算字段，必须放在 `columns` 分号之后。直接作为基础列会返回 `9501：D10_ADJCHRATE返回字段不存在`。已增加独立计算列支持；修复后无代码过滤的报告期查询返回总数 67335，单股查询返回 10 条，前两页和三个涨幅值均非空。
- 沪深港通机构统计的持股只数上游列为 `HOLD_NUM`，原先误映射为 `HOLD_STOCK_NUM`，会静默全空。已更正并复测 north/south/sh/sz 四个市场，数量均真实非空。

## 四个公开入口及 DataFrame 整页核对

| 入口 | 有界条件 | 领域记录 / DataFrame 行数 |
| --- | --- | --- |
| shareholder | `{"dataset":"count","report_date":"20260930","code":"600519","holder_type":"个人","change_type":"新进"}` | 1 / 1 |
| pledge | `{"dataset":"ratio","date":"20261127","code":"600370","institution_type":"securities"}` | 1 / 1 |
| connect | `{"dataset":"individual_history","market":"north","code":"00700","start_date":"20261111","end_date":"20261112"}` | 2 / 2 |
| notice | `{"code":"600519","notice_type":"财务报告","start_date":"20260101","end_date":"20261202"}` | 13 / 13 |

## 逐场景结果

| 场景 | 查询条件 | 上游总数 | 第 1 / 2 页条数 | 结论 |
| --- | --- | --- | --- | --- |
| `connect_daily_north` | `{"dataset":"daily_holdings","market":"north","end_date":"20240816"}` | — | 0 | 9701，在线不可用 |
| `connect_daily_sh` | `{"dataset":"daily_holdings","market":"sh","end_date":"20240816"}` | — | 0 | 9701，在线不可用 |
| `connect_daily_south` | `{"dataset":"daily_holdings","market":"south","end_date":"20261112"}` | 667 | 2 / 2 | 非空通过 |
| `connect_daily_sz` | `{"dataset":"daily_holdings","market":"sz","end_date":"20240816"}` | — | 0 | 9701，在线不可用 |
| `connect_default` | `{"dataset":"flow_history","market":"north"}` | 2803 | 2 / 2 | 非空通过 |
| `connect_flow_hk_sh` | `{"dataset":"flow_history","market":"hk_sh","start_date":"20240801","end_date":"20240802"}` | 2 | 2 | 非空通过 |
| `connect_flow_hk_sz` | `{"dataset":"flow_history","market":"hk_sz","start_date":"20240801","end_date":"20240802"}` | 2 | 2 | 非空通过 |
| `connect_flow_north` | `{"dataset":"flow_history","market":"north","start_date":"20240801","end_date":"20240802"}` | 2 | 2 | 非空通过 |
| `connect_flow_sh` | `{"dataset":"flow_history","market":"sh","start_date":"20240801","end_date":"20240802"}` | 2 | 2 | 非空通过 |
| `connect_flow_south` | `{"dataset":"flow_history","market":"south","start_date":"20240801","end_date":"20240802"}` | 2 | 2 | 非空通过 |
| `connect_flow_summary` | `{"dataset":"flow_summary","market":"north"}` | 4 | 4 | 非空通过 |
| `connect_flow_sz` | `{"dataset":"flow_history","market":"sz","start_date":"20240801","end_date":"20240802"}` | 2 | 2 | 非空通过 |
| `connect_individual_a` | `{"dataset":"individual_history","market":"north","code":"002008","start_date":"20240812","end_date":"20240816"}` | 5 | 2 / 2 | 非空通过 |
| `connect_individual_detail` | `{"dataset":"individual_detail","market":"north","code":"002008","start_date":"20240812","end_date":"20240816"}` | 265 | 2 / 2 | 非空通过 |
| `connect_individual_hk` | `{"dataset":"individual_history","market":"north","code":"00700","start_date":"20261111","end_date":"20261112"}` | 2 | 2 | 非空通过 |
| `connect_institution_north` | `{"dataset":"institution_statistics","market":"north","start_date":"20240812","end_date":"20240816"}` | 743 | 2 / 2 | 非空通过 |
| `connect_institution_sh` | `{"dataset":"institution_statistics","market":"sh","start_date":"20240812","end_date":"20240816"}` | 677 | 2 / 2 | 非空通过 |
| `connect_institution_south` | `{"dataset":"institution_statistics","market":"south","start_date":"20240812","end_date":"20240816"}` | 10 | 2 / 2 | 非空通过 |
| `connect_institution_sz` | `{"dataset":"institution_statistics","market":"sz","start_date":"20240812","end_date":"20240816"}` | 687 | 2 / 2 | 非空通过 |
| `notice_default` | `{"notice_type":"全部"}` | 50000 | 2 / 2 | 非空通过 |
| `notice_stock` | `{"code":"600519","notice_type":"全部","start_date":"20260101","end_date":"20261202"}` | 69 | 2 / 2 | 非空通过 |
| `notice_stock_financial` | `{"code":"600519","notice_type":"财务报告","start_date":"20260101","end_date":"20261202"}` | 13 | 2 / 2 | 非空通过 |
| `notice_type_0` | `{"notice_type":"全部","start_date":"20261101","end_date":"20261202"}` | 34798 | 2 / 2 | 非空通过 |
| `notice_type_1` | `{"notice_type":"财务报告","start_date":"20261101","end_date":"20261202"}` | 472 | 2 / 2 | 非空通过 |
| `notice_type_2` | `{"notice_type":"融资公告","start_date":"20261101","end_date":"20261202"}` | 623 | 2 / 2 | 非空通过 |
| `notice_type_3` | `{"notice_type":"风险提示","start_date":"20261101","end_date":"20261202"}` | 835 | 2 / 2 | 非空通过 |
| `notice_type_4` | `{"notice_type":"信息变更","start_date":"20261101","end_date":"20261202"}` | 4080 | 2 / 2 | 非空通过 |
| `notice_type_5` | `{"notice_type":"重大事项","start_date":"20261101","end_date":"20261202"}` | 4317 | 2 / 2 | 非空通过 |
| `notice_type_6` | `{"notice_type":"资产重组","start_date":"20261101","end_date":"20261202"}` | 3423 | 2 / 2 | 非空通过 |
| `notice_type_7` | `{"notice_type":"持股变动","start_date":"20261101","end_date":"20261202"}` | 479 | 2 / 2 | 非空通过 |
| `pledge_bank` | `{"dataset":"institutions","institution_type":"bank"}` | 42 | 2 / 2 | 非空通过 |
| `pledge_default` | `{"dataset":"ratio","institution_type":"securities"}` | 1657790 | 2 / 2 | 非空通过 |
| `pledge_details` | `{"dataset":"details","institution_type":"securities"}` | 127961 | 2 / 2 | 非空通过 |
| `pledge_details_code` | `{"dataset":"details","code":"600370","institution_type":"securities"}` | 73 | 2 / 2 | 非空通过 |
| `pledge_industry` | `{"dataset":"industry","institution_type":"securities"}` | 128 | 2 / 2 | 非空通过 |
| `pledge_profile` | `{"dataset":"profile","institution_type":"securities"}` | 650 | 2 / 2 | 非空通过 |
| `pledge_ratio` | `{"dataset":"ratio","date":"20261127","institution_type":"securities"}` | 2266 | 2 / 2 | 非空通过 |
| `pledge_ratio_code` | `{"dataset":"ratio","date":"20261127","code":"600370","institution_type":"securities"}` | 1 | 1 | 非空通过 |
| `pledge_securities` | `{"dataset":"institutions","institution_type":"securities"}` | 39 | 2 / 2 | 非空通过 |
| `shareholder_analysis_code` | `{"dataset":"holder_analysis","report_date":"20260930","code":"600519","holder_type":"个人","change_type":"新进"}` | 10 | 2 / 2 | 非空通过 |
| `shareholder_change_decrease` | `{"dataset":"holdings","report_date":"20260930","holder_type":"个人","change_type":"减少"}` | 3837 | 2 / 2 | 非空通过 |
| `shareholder_change_increase` | `{"dataset":"holdings","report_date":"20260930","holder_type":"个人","change_type":"增加"}` | 4828 | 2 / 2 | 非空通过 |
| `shareholder_change_unchanged` | `{"dataset":"holdings","report_date":"20260930","holder_type":"个人","change_type":"不变"}` | 16842 | 2 / 2 | 非空通过 |
| `shareholder_count` | `{"dataset":"count","report_date":"20260930","holder_type":"个人","change_type":"新进"}` | 5414 | 2 / 2 | 非空通过 |
| `shareholder_count_code` | `{"dataset":"count","report_date":"20260930","code":"600519","holder_type":"个人","change_type":"新进"}` | 1 | 1 | 非空通过 |
| `shareholder_count_latest` | `{"dataset":"count","code":"600519","holder_type":"个人","change_type":"新进"}` | 1 | 1 | 非空通过 |
| `shareholder_count_latest_all` | `{"dataset":"count","holder_type":"个人","change_type":"新进"}` | 5584 | 2 / 2 | 非空通过 |
| `shareholder_default` | `{"dataset":"holdings","holder_type":"个人","change_type":"新进"}` | 1016903 | 2 / 2 | 非空通过 |
| `shareholder_free_code` | `{"dataset":"free_holdings","report_date":"20260930","code":"600519","holder_type":"个人","change_type":"新进"}` | 10 | 2 / 2 | 非空通过 |
| `shareholder_free_holdings` | `{"dataset":"free_holdings","report_date":"20260930","holder_type":"个人","change_type":"新进"}` | 56559 | 2 / 2 | 非空通过 |
| `shareholder_holder_analysis` | `{"dataset":"holder_analysis","report_date":"20260930","holder_type":"个人","change_type":"新进"}` | 67335 | 2 / 2 | 非空通过 |
| `shareholder_holder_change` | `{"dataset":"holder_change","report_date":"20260930","holder_type":"个人","change_type":"新进"}` | 36750 | 2 / 2 | 非空通过 |
| `shareholder_holder_statistics` | `{"dataset":"holder_statistics","report_date":"20260930","holder_type":"个人","change_type":"新进"}` | 36964 | 2 / 2 | 非空通过 |
| `shareholder_holder_teamwork` | `{"dataset":"holder_teamwork","report_date":"20260930","holder_type":"个人","change_type":"新进"}` | 774282 | 2 / 2 | 非空通过 |
| `shareholder_holdings` | `{"dataset":"holdings","report_date":"20260930","holder_type":"个人","change_type":"新进"}` | 5123 | 2 / 2 | 非空通过 |
| `shareholder_teamwork_all` | `{"dataset":"holder_teamwork","holder_type":"全部","change_type":"新进"}` | 1555693 | 2 / 2 | 非空通过 |

## 回归与限制

最终回归已通过：`ruff check .`、`ruff format --check .`、`mypy`（143 个源码文件）和 `pytest -q`（**1362 passed**）。报表回归使用已保存的真实响应进行离线回放；在线验证范围仍为上述场景、分页和有界公开入口查询。

真实响应回放会锁定全部 56 场景的请求参数、字段、两页解析、DataFrame、计算列和四个机构持股只数字段。代理证据回归检查三个不同代理哈希、正常报表前后成功、实际代理尝试及 9701 响应。最新资金流中上游未披露的金额、个人新进持股的变动量，以及未解押记录的结束日允许为空，不将其填为零或造数。

本次未从其他报表拼接或推测北向每日持股结果，三个失败分支的在线状态明确保留为不可用。
