# 统一报表在线验收（2026-12-03）

> 当前默认参数补充（2026-12-05）：股东有报告期的全市场查询取最近季末，指定代码的个股持股报表取该股最新报告期，户数取各股最新统计；股东协同不使用报告期。下文保留原验收时间、原始响应和测试结果，当前调用规则见 [股东接口](./ashare_shareholders/shareholder_data_em.md)。

后续已完成 [56 场景全面验证和三代理出口对照](./unified_reports_comprehensive.md)：53 个场景返回非空，仅北向每日持股三个市场分支返回 9701；三个实际可用代理出口与直连结果一致。还修复了股东分析计算列语法、机构持股只数映射。2026-12-04 起，股东/质押/公告的空日期默认取最新报告期、交易日或最近一天，并清理了冗余请求列；以下保留最初小范围验收的过程与单位证据，部分样本请求参数按当前构建器重建。

本轮使用项目 `_build_client` / `HttpClient` 与实际请求构建器、来源解析器进行只读核对。数据中心每页取 2 条；资金流汇总仅有 4 条；公告每页取 10 条。原始响应、请求参数、UTC 采集时间与官网页面/脚本的 SHA-256 见 [真实响应样本](../../../tests/fixtures/eastmoney/unified_reports_live.json)。未保存代理配置或凭证。

## 实际结果

| 查询 | 条件 | 真实结果 | 验收结论 |
| --- | --- | --- | --- |
| 沪股通每日持股 | `MUTUAL_TYPE="001"`，2024-08-16 | `9701 服务器繁忙` | 本轮未通过；`columns=ALL` 对照同样失败 |
| 深股通每日持股 | `MUTUAL_TYPE="003"`，2024-08-16 | `9701 服务器繁忙` | 本轮未通过；`columns=ALL` 对照同样失败 |
| 银行质押分布 | `PFORG_TYPE="银行Ⅱ"` | 总数 42，小页 2 条，分类一致 | 通过过滤、映射、百分比核对 |
| 证券质押分布 | `PFORG_TYPE="证券Ⅱ"` | 总数 39，小页 2 条，分类一致 | 通过过滤、映射、百分比核对 |
| `flow_summary` | 默认全市场快照 | 4 条；行情派生列齐全 | 通过请求依赖、映射核对 |
| A 股公告 | 财务报告，2026-12-02 | 共 24 条，页号 1/2/3，各 10/10/4 条 | 应用层全部取完，24 个详情链接无重复 |
| `flow_history` | 北向，2024-08-01 至 08-02 | 修正后 2 条，`columns=ALL` 对照字段一致 | 通过；金额保留原始口径 |
| 南向每日持股 | 2026-11-12 | 总数 667，小页 2 条 | 通过字段及数量/市值单位核对 |
| 港股个股历史 | 00700，2026-11-12 | 1 条 | 通过数量/市值单位核对 |
| 质押市场/行业/公司比例/明细 | 各取 1～2 条 | 均返回非空 | 通过字段及单位核对 |

原有代理路径未能提供数据中心响应，抛 `ProxyUnavailableError`；随后用项目配置支持的直连模式完成以上核对。直连下其他报表成功、沪深每日持股及 `ALL` 对照持续返回 `9701`，证明本次拿不到该历史持股结果；不能据此认定该报表永久停服，也不能把它记为空结果或验收通过。

## 在线发现并修正的字段问题

`RPT_MUTUAL_DEAL_HISTORY` 请求 `BOARD_TYPE` 时上游明确返回 `9501：BOARD_TYPE返回字段不存在`。已从历史资金流移除误用的 `BOARD_TYPE`、`MUTUAL_TYPE_NAME`、`FUNDS_DIRECTION`、`INDEX_NAME`，仅保留本表真实字段；这四列仍由 `RPT_MUTUAL_QUOTA`（`flow_summary`）提供。修正后的请求真实返回两行，另以 `columns=ALL` 确认字段集合。

`flow_summary` 的基础请求包含 `BOARD_CODE`、`INDEX_CODE` 和 `MUTUAL_TYPE`。实际响应返回全部九个行情派生字段；其中额度阈值、涨跌只数、指数涨跌幅有非空数值，净买入等列的零值正常保留。

## 单位证据

接口保留原始股数、金额，不自动采用网页的展示放大。官网 `fieldfmt` 的 `zoom` 是十进制指数：`zoom: 4` 表示乘 10000，`zoom: 2` 表示乘 100，`zoom: -2` 表示除 100。

| 上游字段 | 接口保留单位 | 官网展示证据 |
| --- | --- | --- |
| `TOTAL_PLEDGED_SHARES` | 万股 | 市场概况表头为股，脚本 `zoom: 4` |
| `PLEDGE_MARKET_VALUE` | 万元 | 市场概况表头为元，脚本 `zoom: 4` |
| `TOTAL_PLEDGE_SHARES` / `PLEDGE_TOTAL_MARKETCAP` | 万股 / 万元 | 行业脚本及分布脚本使用 `zoom: 4` |
| `PLEDGE_NUM` | 万股 | 机构分布表头为股，脚本 `zoom: 4` |
| `PM_RATIO` | %（映射除以 100） | 市场概况脚本 `zoom: -2` |
| `WARNING_STATE_*_RATE` | %（映射乘以 100） | 分布脚本 `zoom: 2`；真实三项原始比例之和为 1 |
| 北向每日 `HOLD_SHARES` / `HOLD_MARKET_CAP` | 万股 / 万元 | 官网北向分支使用 `zoom: 4`，显示股/元；本轮接口未返回数据 |
| 南向每日 `HOLD_SHARES` / `HOLD_MARKET_CAP` | 股 / 港元 | 官网南向分支不放大；真实样本 `64216571 × 69.35 = 4453419198.85` |
| 港股个股历史数量 / 市值 | 股 / 港元 | 真实样本 `1087407551 × 398.8 = 433658131338.8` |

核对使用的东方财富原始页面与脚本：

- [质押市场概况](https://data.eastmoney.com/gpzy/marketProfile.aspx)、[市场脚本](https://data.eastmoney.com/newstatic/js/gpzy/scgk.js)
- [质押机构分布](https://data.eastmoney.com/gpzy/distributeStatistics.aspx)、[分布脚本](https://data.eastmoney.com/newstatic/js/gpzy/fbtj.js)
- [行业质押数据](https://data.eastmoney.com/gpzy/industryData.aspx)、[行业脚本](https://data.eastmoney.com/newstatic/js/gpzy/hysj.js)
- [每日持股统计](https://data.eastmoney.com/hsgtcg/StockStatistics.aspx)、[持股脚本](https://data.eastmoney.com/newstatic/js/hsgtcg/mrggtj.js)

## 离线回归范围

真实响应回放覆盖历史资金流允许字段、汇总派生值、质押过滤和百分比、股数/金额原值、南向及港股数量与市值关系、三页公告的次序与完整性，以及 `9701` 不被视为空结果。其他离线测试覆盖零条、整页与跨页边界、DataFrame 改名和空列结构，字段文档守卫检查输出顺序与上游映射。

本轮修正后的本地验收：全量 `1299 passed`，其中架构/文档守卫 `59 passed`；Ruff、Mypy、改动文件格式检查与 `git diff --check` 均通过。
