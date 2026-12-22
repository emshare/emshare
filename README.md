# emshare

[![Python](https://img.shields.io/pypi/pyversions/emshare)](https://pypi.org/project/emshare/)
[![PyPI](https://img.shields.io/pypi/v/emshare)](https://pypi.org/project/emshare/)
[![Downloads](https://img.shields.io/pypi/dm/emshare)](https://pypi.org/project/emshare/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Publish to PyPI](https://github.com/emshare/emshare/actions/workflows/publish.yml/badge.svg)](https://github.com/emshare/emshare/actions/workflows/publish.yml)
[![License](https://img.shields.io/pypi/l/emshare)](https://github.com/emshare/emshare/blob/main/LICENSE)
[![Stars](https://img.shields.io/github/stars/emshare/emshare)](https://github.com/emshare/emshare/stargazers)
[![Forks](https://img.shields.io/github/forks/emshare/emshare)](https://github.com/emshare/emshare/network/members)
[![Issues](https://img.shields.io/github/issues/emshare/emshare)](https://github.com/emshare/emshare/issues)

行情数据的 Python 接口：A 股 / 港股 / 美股 / B 股 / 指数 / 场内基金的行情列表、K 线、分时、资金流、板块、涨跌停股池、盘口异动、估值、分红回购、限售股解禁、停复牌、龙虎榜、大宗交易、业绩与财务报表、研报与盈利预测、机构调研与基金持仓，以及股东、股东行为、股权质押、沪深港通和 A 股公告查询。

- 文档：[中文文档](https://emshare-docs.aition.top)（102 个接口的字段说明与真实数据示例，含[快速开始](https://emshare-docs.aition.top/guide/quickstart/)与[接口目录](https://emshare-docs.aition.top/interfaces/)）
- 返回带类型标注的数据对象；装上 pandas 后，大多数接口有返回 `DataFrame`（中文列名）的 `df_` 版本，股东、质押、沪深港通的 `df_` 默认使用英文领域字段
- 核心功能依赖 `requests` 和 `urllib3`
- 直连被封时可自动切换到你配置的动态代理

## 安装

```bash
pip install emshare                # 核心功能
pip install "emshare[pandas]"      # 需要 DataFrame 时
```

要求 Python >= 3.10。**安装名是 `emshare`，导入名是 `em`。**

## 快速开始

```python
from em import stock_kline_em, df_stock_kline_em
from em.domain.queries import KlineQuery

# 平安银行日 K（默认前复权）
series = stock_kline_em(KlineQuery(code="000001", market="sz", period="day"))
print(series.name, len(series.items))
last = series.items[-1]
print(last.date, last.open, last.close, last.change_pct)

# 同一个查询，直接拿 DataFrame（列：日期 / 开盘 / 收盘 / 最高 / 最低 / 成交量 / ...）
df = df_stock_kline_em(KlineQuery(code="000001", market="sz", period="day"))
```

每个接口都是「一个查询对象进，一个结果出」；查询对象在 `em.domain.queries` 里，参数都有默认值：

```python
from em import board_kline_by_name, df_billboard_detail_em, df_stock_list_em, kline_by_name
from em.domain.queries import MarketQuery

df_stock_list_em(MarketQuery(sort="f3", size=20))  # A 股按涨跌幅排序的前 20 只
df_billboard_detail_em()  # 最近一个交易日的龙虎榜
kline_by_name("贵州茅台")  # 不知道代码时按名称取 K 线
board_kline_by_name("食品饮料")  # 不知道板块代码时按板块名称取 K 线
```

## 有哪些接口

| 类别 | 接口 |
| --- | --- |
| 行情列表 | `stock_list_all_em` 沪深京 A 股全市场快照（全量翻页）、`stock_list_em` 沪深京 A 股全市场列表、`stock_list_full_em` A 股全字段实时列表 |
| K 线与分时 | `board_kline_em` 板块（行业 / 概念 / 地域）历史 K 线、`stock_kline_em` 历史 K 线 |
| 分时 | `stock_intraday_em` 当日逐笔成交、`stock_trends_em` 分时行情（个股 / 指数 / 港股 / 板块）、`stock_zh_a_hist_pre_min_em` 含盘前分钟的当日分时 |
| 资金流 | `board_fund_flow_component_em` 板块成分股资金流、`board_fund_flow_em` 板块（行业 / 概念 / 地域）历史资金流、`board_fund_flow_rank_em` 板块资金流排行、`index_fund_flow_em` 大盘历史资金流、`stock_fund_flow_em` 个股历史资金流、`stock_fund_flow_individual_rank_em` 个股资金流排行、`stock_fund_flow_main_em` 主力净流入排名 |
| 板块 | `board_constituent_em` 板块成分股资金流、`board_constituent_full_em` 板块成分股完整行情、`board_industry_list_em` 板块列表（行业 / 概念 / 地域）、`board_list_full_em` 板块列表完整上游列、`board_spot_em` 单板块实时指标 |
| 涨跌停股池 | `stock_limit_pool_em` 涨跌停股池 |
| 盘中异动 | `board_changes_em` 板块异动、`stock_changes_em` 盘口异动 |
| 龙虎榜 | `billboard_branch_active_em` 每日活跃营业部、`billboard_branch_rank_em` 营业部排行、`billboard_branch_stats_em` 营业部统计、`billboard_branch_trades_em` 营业部详情、`billboard_detail_em` 龙虎榜详情、`billboard_institution_em` 机构买卖每日统计、`billboard_institution_stats_em` 机构席位追踪、`billboard_stock_dates_em` 个股上榜日期、`billboard_stock_em` 个股龙虎榜详情、`billboard_stock_stats_em` 个股上榜统计 |
| 大宗交易 | `block_trade_branch_active_em` 大宗交易活跃营业部统计、`block_trade_branch_rank_em` 大宗交易营业部排行、`block_trade_detail_em` 大宗交易每日明细、`block_trade_market_daily_em` 大宗交易市场统计、`block_trade_stock_daily_em` 大宗交易每日统计、`block_trade_stock_stats_em` 大宗交易活跃 A 股统计 |
| 业绩 | `earnings_express_em` 业绩快报、`earnings_forecast_em` 业绩预告、`earnings_report_em` 业绩报告、`earnings_schedule_em` 预约披露时间 |
| 财务报表 | `balance_sheet_em` 资产负债表、`cash_flow_statement_em` 现金流量表、`income_statement_em` 利润表、`stock_balance_sheet_em` A 股完整资产负债表、`stock_business_composition_em` A 股主营构成、`stock_cash_flow_statement_em` A 股完整现金流量表、`stock_financial_indicator_em` A 股主要财务指标、`stock_income_statement_em` A 股完整利润表、`stock_share_structure_em` A 股股本结构 |
| 公司行动 | `stock_dividend_em` A 股分红送配查询、`stock_repurchase_em` A 股回购计划与实施情况、`stock_restricted_release_em` A 股限售股解禁数据、`stock_suspension_em` A 股停复牌信息 |
| 发行与 IPO | `stock_issuance_em` A 股发行与 IPO 审核数据 |
| 公司事件 | `stock_company_event_em` 公司动态、重大合同与券商业绩月报 |
| 公司分析 | `stock_goodwill_em` A 股商誉专题、`stock_peer_comparison_em` A 股同行比较 |
| 市场账户 | `stock_account_em` 股票账户与两融账户统计 |
| 研报与预测 | `institution_research_em` 机构调研、`stock_analyst_em` 东方财富分析师、`stock_news_em` 东方财富资讯、`stock_profit_forecast_em` 分析师盈利预测、`stock_research_report_em` 个股研报 |
| 基金与机构持仓 | `fund_holdings_em` 机构投资者与基金持仓、`fund_list_em` 场内基金列表 |
| 股东 | `shareholder_behavior_em` 股东行为与董监高持股变动、`shareholder_data_em` 股东数据统一查询、`shareholder_top10_em` F10 十大股东 |
| 股权质押 | `pledge_data_em` 股权质押统一查询 |
| 沪深港通 | `stock_connect_em` 沪深港通统一查询、`stock_hsgt_fund_min_em` 沪深港通资金分时、`stock_hsgt_sh_hk_spot_em` 港股通标的行情 |
| 公告 | `stock_notices_em` A 股与科创板公告统一查询 |
| 个股 | `stock_a_stop_em` 两网及退市行情、`stock_ab_comparison_em` AB 股比价、`stock_ah_spot_em` AH 股比价、`stock_b_spot_em` B 股实时行情、`stock_bid_ask_em` 个股五档盘口、`stock_comment_em` 千股千评、`stock_cyq_em` 个股筹码分布、`stock_hot_rank_em` 个股人气榜、`stock_info_em` 个股基本信息、`stock_valuation_em` 个股历史估值 |
| 指数 | `index_list_em` 指数列表 |
| 港股 | `hk_comparison_em` 港股同行比较、`hk_famous_spot_em` 知名港股行情、`hk_financial_indicator_em` 港股历史主要指标、`hk_financial_report_em` 港股三表、`hk_hot_rank_em` 港股个股人气榜、`hk_profile_em` 港股资料与最新指标、`hk_stock_list_em` 港股列表、`hk_stock_list_full_em` 港股全字段实时列表 |
| 美股 | `us_famous_spot_em` 知名美股行情、`us_financial_indicator_em` 美股历史主要指标、`us_financial_report_em` 美股三表、`us_pink_spot_em` 美股粉单市场行情、`us_stock_kline_em` 美股历史 K 线、`us_stock_min_em` 美股历史分钟、`us_stock_spot_em` 美股全市场行情 |

共 102 个接口，各有对应的 `df_` 版本。不必记名字，包内自带离线检索：

```python
import em

em.search("资金流")  # 按关键词找接口
em.interface_info("stock_kline_em")  # 参数、返回字段、调用示例
em.list_categories()  # 全部类目
```

## 命令行

```bash
emshare --preset kline --code 600519 --market sh --tail 5    # 贵州茅台最近 5 根日 K
emshare --preset market --sort f3 --pz 20                    # A 股涨幅榜
emshare --preset limitpool --head 20                         # 涨停股池
emshare --preset shareholder --dataset holder_analysis --code 600519 --report-date 20260930 --head 5
emshare --preset pledge --code 600370 --date 20261127
emshare --preset connect --dataset flow_history --connect-market north --start-date 20261120 --end-date 20261127
emshare --preset notices --code 600519 --start-date 20261101 --end-date 20261204 --head 5
emshare --preset shareholdertop10 --dataset holding --code 600519 --report-date 20260930
emshare --preset boardspot --board BK0438
emshare --preset boardconsfull --board BK0438 --head 5
emshare --preset boardlistfull --board-type concept --head 5
emshare --preset marketfull --scope all --pz 20 --head 5
emshare --preset hklistfull --hk-scope main --head 5
emshare --help                                               # 全部预设与参数
```

`shareholder` / `pledge` / `connect` 用 `--dataset` 选择数据集，留空分别取 `holdings` / `ratio` / `flow_history`；股东查询可用 `--limit` 控制返回条数（`holdings` / `free_holdings` / `holder_change` / `holder_analysis` / `holder_statistics` 留空默认 10000 条，`holder_teamwork` 默认 5000 条，`0` 表示不限制），报告期留空时未给 `--code` 取最近季末、给了 `--code` 取该股最新报告期。`holdings` 默认只看“个人 + 新进”的十大股东，查不到时会返回 0 条；要看全部十大股东用 `--dataset holder_analysis`，或调整 `--holder-type` / `--holder-change-type`。

## 全量翻页辅助（显式调用）

单页接口保持单页取数，不会自动翻完所有页。需要完整列表时显式调用：

- `board_constituent_full_all` / `iter_board_constituent_full`
- `board_list_full_all` / `iter_board_list_full`
- `stock_list_full_all` / `iter_stock_list_full`
- `hk_stock_list_full_all` / `iter_hk_stock_list_full`

```python
from em import iter_stock_list_full, stock_list_full_all
from em.domain.queries import StockListFullQuery

all_page = stock_list_full_all(StockListFullQuery(scope="bj"), workers=4, max_pages=10)
for page in iter_stock_list_full(StockListFullQuery(scope="bj"), page_size=100):
    print(len(page.items))
```

- 固定按 `f12` 稳定排序分页（忽略 `query.sort`，避免盘中排序漂移导致重复/缺页）；需要其他顺序请取回后本地排序。
- `page_size` 默认 100（上限 100）；`max_pages` 默认 200（上限 1000）；超过上限直接抛 `ValueError`，不会静默截断。
- `*_all` 有界并发（`workers` 默认 5，上限 20），每页最多尝试 `max_rounds` 轮（含首轮，默认 2）；缺少数据时抛 `IncompleteSnapshotError`，已取部分在 `partial`，并可通过传入同一个 `checkpoint={}` 断点续取。
- `iter_*` 顺序逐页产出，适合边取边处理；页 `total` 不一致或短页会抛 `InvalidContentError`，结束或提前关闭时释放独立客户端。

## 异常处理

库定义的业务与网络异常都继承 `em.EmError`（参数格式错误仍按 Python 惯例抛 `ValueError`），常见类型已从包顶层导出，可直接按类型捕获：

```python
import em

try:
    series = em.stock_kline_em()
except em.UpstreamBusyError:
    print("上游繁忙，稍后重试")
except em.EmError as exc:
    print(exc)  # 已包含可读说明
    print(exc.hint)  # 可选：处置建议，没有则为 None
```

常用子类：`UpstreamBusyError` 上游繁忙、`SecurityNotFoundError` 证券不存在、`QueryRejectedError` 查询被上游拒绝、`NetworkError` 网络/出口问题、`ConfigError` 配置错误。

## 被封 IP 时：配置代理

不配置也能用，默认直连。如果请求持续失败（连接被断开，或返回 403 / 429），多半是出口 IP 被封，这时需要你自己提供一个动态代理的提取接口。代理可在携趣注册：<https://www.xiequ.cn/index.html?f0b90f67>。已针对携趣渠道做深度优化；注册后每天有 1000 个免费短效 IP 可用（具体以官方为准），也可使用其他返回纯文本 `ip:port` 列表的供应商。

```bash
emshare --init-env      # 在当前目录生成带注释的 .env 模板
```

至少改两项：

```
EM_PROXY_API=<代理提取接口地址，需返回纯文本，每行一个 ip:port>
EM_PROXY_NUM=<该接口每次返回的 IP 数>
```

`import em` 和 `emshare` 命令都会自动读取运行目录下的 `.env`（只取 `EM_` 开头的变量，已设置的环境变量优先）。配好后直连正常时不走代理，失败后才自动切换。没配代理而请求全部失败时，报错信息里会直接写明该配什么。

## 说明

- 数据取自公开的网页接口，仅供学习与研究；字段含义与可用性以上游为准，上游调整时接口可能失效。
- 许可证：MIT。
