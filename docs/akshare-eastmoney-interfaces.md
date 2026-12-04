# AkShare 东方财富渠道接口明细

核对日期：2026-12-03（UTC）；AkShare 版本：**1.20.73**。

GitHub `main` 已联网核对，提交为 [`4b9270c778d5c88a046dd33aaaf2eed866bd5c04`](https://github.com/akfamily/akshare/tree/4b9270c778d5c88a046dd33aaaf2eed866bd5c04)，提交时间为 2026-12-02T01:02:00+08:00。

**按公开、当前可调用名称去重，数据来源为东方财富及天天基金、并包含基于该行情整理的公开包装函数，共 400 个。** 逐项联网实测结果见 [AkShare 东方财富 400 接口联网实测](./akshare-eastmoney-livecheck.md)，同一批记录的 CSV 为 [接口明细 CSV](./akshare-eastmoney-interfaces.csv)。

其中 399 个为常规数据或查询接口，1 个是 `research_rv_input_stock_em` 分钟行情整理函数。若只算常规取数接口、不计该研究用包装，则为 399 个。

400 个接口中有 274 个以 `_em` 结尾，另有 126 个不以 `_em` 结尾。基金类 49 个中，40 个属于天天基金页面/服务口径，9 个属于东方财富 ETF、LOF、REITs 行情口径。

## 统计口径与核验方式

- 范围为该提交 `akshare.__all__` 公开导出且进入官方 `interfaces.json` 的数据接口；内部私有函数、旧别名、移除接口、`search` 等通用辅助 API 不计入。
- 先按官方登记的源站域名 `*.eastmoney.com`、`*.1234567.com.cn` 筛选，再核对函数定义、请求地址和本地/跨模块调用链，不把名称后缀当作唯一依据。
- 按 Python 公共函数数量计数：一个函数可有多个 period、indicator 或 report_type 分支；它们合计仍算一个接口。同一个 HTTP 端点被不同公开函数使用时，各公开函数分别计数。
- `research_rv_input_stock_em` 通过 `stock_zh_a_hist_min_em` 获取数据，因此计入派生包装。`research_yz_rv` 只是本地计算，不计入该渠道。
- `futures_settlement_price_sgx` 的主体数据来自新交所，只借东方财富指数行情推算文件编号，未计入上述 400 个；文末另列此依赖。若统计所有会直接或间接访问东方财富的公开数据函数，则为 401 个。
- 本次静态核对源码与官方文档，没有逐一实测 400 个接口。公开存在、数据范围描述中的“至今”，均不保证上游当前仍可访问或持续更新。

## 数量与功能概览

| 类别 | 数量 | 可获取的数据范围 |
| --- | ---: | --- |
| [股票](#category-stock) | 207 | A/B/港/美股行情、盘口、分笔、板块、人气、资金流、财报、估值、股东、龙虎榜、大宗交易、发行分红与资讯 |
| [宏观经济](#category-macro) | 103 | 中国及海外通胀、GDP、就业、贸易、房价、货币、信贷、产业与航运指数 |
| [基金与天天基金](#category-fund) | 49 | 基金名录、ETF/LOF/REITs 行情、净值、收益、排行、持仓、规模、费率、评级、分红与公告 |
| [债券](#category-bond) | 10 | 可转债行情与分析、质押式回购行情、中美国债收益率 |
| [指数](#category-index) | 10 | 境内/港股/全球指数的实时、日线、分钟行情，以及市场代码映射与费城半导体指数 |
| [期货](#category-futures) | 8 | 境内外期货行情、历史与分钟 K 线、合约字典、合约资料、库存和现货产业链 |
| [期权](#category-option) | 6 | 期权实时与分钟行情、折溢价、内在/时间价值、隐含波动率、Greeks 与龙虎榜 |
| [能源](#category-energy) | 2 | 地区油价及汽柴油历史调价 |
| [外汇](#category-fx) | 2 | 外汇实时与历史行情 |
| [利率](#category-interest_rate) | 2 | 全球银行间拆借利率和中国 LPR |
| [研究用行情整理](#category-research) | 1 | 把东方财富股票分钟行情整理为 Yang-Zhang 已实现波动率计算所需的格式 |
| **合计** | **400** | 399 个常规数据接口 + 1 个分钟行情整理包装 |

股票 207 个按当前源码模块细分：

| 源码业务模块 | 数量 |
| --- | ---: |
| 股票-资金与交易 | 35 |
| 股票-研报、预测与资讯 | 13 |
| 股票-财务与主营 | 30 |
| 股票-行情数据 | 48 |
| 股票-板块与热度 | 28 |
| 股票-发行、上市与分红 | 24 |
| 股票-股东与机构 | 28 |
| 股票-估值与市场指标 | 1 |

## 如何阅读逐项明细

- 每个接口都列出功能、源码中的调用签名、官方参数说明、返回字段及类型/单位、调用范围或限制、源站页面和固定提交的源码行。可用接口名搜索本文。
- 所有接口正常返回 `pandas.DataFrame`。字段表默认来自该提交官方注册表；dtype 为文档声明，未通过联网样本逐列验证。
- 不同参数分支的字段可能不同；合并列出的字段不代表同次返回。动态日期、年份、商品或指标列名是文档示例，不是固定 schema。
- 11 个 A 股原始三大报表接口没有静态固定字段清单，另有 1 个主要财务指标接口的字段表含省略号；已逐一注明，不把省略内容冒充完整列。
- `item/value` 形式表示纵向的“指标名/值”表；可以从源码确定的指标项目另行列出。`Date（索引）` 不算普通列。
- 96 个接口被官方注册表标记为 `eastmoney_push2`：这一标签提示上游共享限流风险，不能把未标记的接口理解为不限流。
- 分钟数据保留窗口、港股延迟、历史披露截止日等，以各条目限制为准；成交量的“股/手”、金额的“元/万元/亿元”和百分比应按字段单位处理。

## 400 个接口逐项明细

<a id="category-stock"></a>

## 股票：207 个

### 股票-估值与市场指标

<a id="stock_value_em"></a>

#### `stock_value_em`

**功能**：单只股票的历史市值与估值指标

**调用签名**：`ak.stock_value_em(symbol: str='300766')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="002044"; A 股代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `数据日期` | object | - |
| `当日收盘价` | float64 | 注意单位：元 |
| `当日涨跌幅` | float64 | 注意单位：% |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `总股本` | float64 | 注意单位：股 |
| `流通股本` | float64 | - |
| `PE(TTM)` | float64 | - |
| `PE(静)` | float64 | - |
| `市净率` | float64 | - |
| `PEG值` | float64 | - |
| `市现率` | float64 | - |
| `市销率` | float64 | - |

**取数范围/限制**：单次获取指定 symbol 的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/valuation/stock_value_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/valuation/stock_value_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/gzfx/detail/300766.html)。

### 股票-发行、上市与分红

<a id="stock_dxsyl_em"></a>

#### `stock_dxsyl_em`

**功能**：东方财富网-数据中心-新股申购-打新收益率

**调用签名**：`ak.stock_dxsyl_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `发行价` | float64 | - |
| `最新价` | float64 | - |
| `网上-发行中签率` | float64 | - |
| `网上-有效申购股数` | float64 | - |
| `网上-有效申购户数` | float64 | - |
| `网上-超额认购倍数` | float64 | - |
| `网下-配售中签率` | float64 | - |
| `网下-有效申购股数` | float64 | - |
| `网下-有效申购户数` | float64 | - |
| `网下-配售认购倍数` | float64 | - |
| `总发行数量` | int64 | - |
| `开盘溢价` | float64 | - |
| `首日涨幅` | float64 | - |
| `上市日期` | object | - |

**取数范围/限制**：单次获取所有打新收益率数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_dxsyl_em.py:18](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_dxsyl_em.py#L18)；[官方登记的源站页面](https://data.eastmoney.com/xg/xg/dxsyl.html)。

<a id="stock_fhps_detail_em"></a>

#### `stock_fhps_detail_em`

**功能**：东方财富网-数据中心-分红送配-分红送配详情

**调用签名**：`ak.stock_fhps_detail_em(symbol: str='300073')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="300073" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `报告期` | object | - |
| `业绩披露日期` | object | - |
| `送转股份-送转总比例` | float64 | - |
| `送转股份-送股比例` | float64 | - |
| `送转股份-转股比例` | float64 | - |
| `现金分红-现金分红比例` | float64 | - |
| `现金分红-现金分红比例描述` | str | - |
| `现金分红-股息率` | float64 | - |
| `每股收益` | float64 | - |
| `每股净资产` | float64 | - |
| `每股公积金` | float64 | - |
| `每股未分配利润` | float64 | - |
| `净利润同比增长` | float64 | - |
| `总股本` | int64 | - |
| `预案公告日` | object | - |
| `股权登记日` | object | - |
| `除权除息日` | object | - |
| `方案进度` | str | - |
| `最新公告日期` | object | - |

**取数范围/限制**：单次获取指定 symbol 的分红配送详情数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_fhps_em.py:141](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_fhps_em.py#L141)；[官方登记的源站页面](https://data.eastmoney.com/yjfp/detail/300073.html)。

<a id="stock_fhps_em"></a>

#### `stock_fhps_em`

**功能**：东方财富-数据中心-年报季报-分红配送

**调用签名**：`ak.stock_fhps_em(date: str='20231231')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20231231"; choice of {"XXXX0630", "XXXX1231"}；从 19901231 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `送转股份-送转总比例` | float64 | - |
| `送转股份-送转比例` | float64 | - |
| `送转股份-转股比例` | float64 | - |
| `现金分红-现金分红比例` | float64 | - |
| `现金分红-股息率` | float64 | - |
| `每股收益` | float64 | - |
| `每股净资产` | float64 | - |
| `每股公积金` | float64 | - |
| `每股未分配利润` | float64 | - |
| `净利润同比增长` | float64 | - |
| `总股本` | int64 | - |
| `预案公告日` | object | - |
| `股权登记日` | object | - |
| `除权除息日` | object | - |
| `方案进度` | str | - |
| `最新公告日期` | object | - |

**取数范围/限制**：单次获取指定日期的分红配送数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_fhps_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_fhps_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/yjfp/)。

<a id="stock_financial_analysis_indicator_em"></a>

#### `stock_financial_analysis_indicator_em`

**功能**：东方财富-A股-财务分析-主要指标

**调用签名**：`ak.stock_financial_analysis_indicator_em(symbol: str='301389.SZ', indicator: str='按报告期')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="301389.SZ"；股票代码 |
| `indicator` | str | indicator="按报告期"; choice of {"按报告期", "按单季度"} |

**返回数据**：`pandas.DataFrame`。

**字段说明**：官方输出字段表末尾为省略号，只列出了部分主要指标；下表忠实保留这种不完整状态，不能视为全部实际列。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `SECUCODE` | str | 股票代码（带后缀） |
| `SECURITY_CODE` | str | 股票代码 |
| `SECURITY_NAME_ABBR` | str | 股票名称 |
| `REPORT_DATE` | str | 报告日期 |
| `REPORT_TYPE` | str | 报告类型 |
| `REPORT_DATE_NAME` | str | 报告日期名称 |
| `EPSJB` | float64 | 基本每股收益（元） |
| `EPSKCJB` | float64 | 扣非每股收益（元） |
| `EPSXS` | float64 | 稀释每股收益（元） |
| `BPS` | float64 | 每股净资产（元） |
| `MGZBGJ` | float64 | 每股公积金（元） |
| `MGWFPLR` | float64 | 每股未分配利润（元） |
| `MGJYXJJE` | float64 | 每股经营现金流（元） |
| `TOTALOPERATEREVE` | float64 | 营业总收入（元） |
| `MLR` | float64 | 毛利润（元） |
| `PARENTNETPROFIT` | float64 | 归属净利润（元） |
| `KCFJCXSYJLR` | float64 | 扣非净利润（元） |
| `TOTALOPERATEREVETZ` | float64 | 营业总收入同比增长(%) |
| `PARENTNETPROFITTZ` | float64 | 归属净利润同比增长(%) |
| `KCFJCXSYJLRTZ` | float64 | 扣非净利润同比增长(%) |
| `YYZSRGDHBZC` | float64 | 营业总收入滚动环比增长(%) |
| `NETPROFITRPHBZC` | float64 | 归属净利润滚动环比增长(%) |
| `KFJLRGDHBZC` | float64 | 扣非净利润滚动环比增长(%) |
| `ROEJQ` | float64 | 净资产收益率（加权）(%) |
| `ROEKCJQ` | float64 | 净资产收益率（扣非/加权）(%) |
| `ZZCJLL` | float64 | 总资产收益率（加权）(%) |
| `XSJLL` | float64 | 净利率(%) |
| `XSMLL` | float64 | 毛利率(%) |
| `YSZKYYSR` | float64 | 预收账款/营业收入 |
| `XSJXLYYSR` | float64 | 销售净现金流/营业收入 |
| `JYXJLYYSR` | float64 | 经营净现金流/营业收入 |
| `TAXRATE` | float64 | 实际税率(%) |
| `LD` | float64 | 流动比率 |
| `SD` | float64 | 速动比率 |
| `XJLLB` | float64 | 现金流量比率 |
| `ZCFZL` | float64 | 资产负债率(%) |
| `QYCS` | float64 | 权益系数 |
| `CQBL` | float64 | 产权比率 |
| `ZZCZZTS` | float64 | 总资产周转天数（天） |
| `CHZZTS` | float64 | 存货周转天数（天） |
| `YSZKZZTS` | float64 | 应收账款周转天数（天） |
| `TOAZZL` | float64 | 总资产周转率（次） |
| `CHZZL` | float64 | 存货周转率（次） |
| `YSZKZZL` | float64 | 应收账款周转率（次） |
| `...` | ... | ... |

**取数范围/限制**：单次获取指定 symbol 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_finance_sina.py:188](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_finance_sina.py#L188)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SZ301389&color=b#/cwfx)。

<a id="stock_gsrl_gsdt_em"></a>

#### `stock_gsrl_gsdt_em`

**功能**：东方财富网-数据中心-股市日历-公司动态

**调用签名**：`ak.stock_gsrl_gsdt_em(date: str='20230808')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20230808"；交易日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `简称` | str | - |
| `事件类型` | str | - |
| `具体事项` | str | - |
| `交易日` | object | - |

**取数范围/限制**：单次返回指定交易日的数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_gsrl_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_gsrl_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/gsrl/gsdt.html)。

<a id="stock_ipo_declare_em"></a>

#### `stock_ipo_declare_em`

**功能**：东方财富网-数据中心-新股申购-首发申报信息-首发申报企业信息

**调用签名**：`ak.stock_ipo_declare_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `企业名称` | str | - |
| `最新状态` | str | - |
| `注册地` | str | - |
| `保荐机构` | str | - |
| `律师事务所` | str | - |
| `会计师事务所` | str | - |
| `拟上市地点` | str | - |
| `更新日期` | object | - |
| `招股说明书` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_ipo_declare.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_ipo_declare.py#L16)；[官方登记的源站页面](https://data.eastmoney.com/xg/xg/sbqy.html)。

<a id="stock_ipo_review_em"></a>

#### `stock_ipo_review_em`

**功能**：东方财富网-数据中心-新股申购-新股上会信息

**调用签名**：`ak.stock_ipo_review_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `企业名称` | str | - |
| `股票简称` | str | - |
| `股票代码` | str | - |
| `上市板块` | str | - |
| `上会日期` | object | - |
| `审核状态` | str | - |
| `发审委委员` | object | - |
| `主承销商` | str | - |
| `发行数量(股)` | str | - |
| `拟融资额(元)` | str | - |
| `公告日期` | object | - |
| `上市日期` | object | - |

**取数范围/限制**：单次获取所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_ipo_review.py:19](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_ipo_review.py#L19)；[官方登记的源站页面](https://data.eastmoney.com/xg/gh/default.html)。

<a id="stock_ipo_tutor_em"></a>

#### `stock_ipo_tutor_em`

**功能**：东方财富网-数据中心-新股申购-IPO辅导信息

**调用签名**：`ak.stock_ipo_tutor_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `企业名称` | str | - |
| `辅导机构` | str | - |
| `辅导状态` | str | - |
| `报告类型` | str | - |
| `派出机构` | str | - |
| `报告标题` | str | - |
| `备案日期` | object | - |

**取数范围/限制**：单次获取所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_ipo_tutor.py:19](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_ipo_tutor.py#L19)；[官方登记的源站页面](https://data.eastmoney.com/xg/gh/default.html)。

<a id="stock_pg_em"></a>

#### `stock_pg_em`

**功能**：东方财富网-数据中心-新股数据-配股

**调用签名**：`ak.stock_pg_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `配售代码` | object | - |
| `配股数量` | int64 | 注意单位：股 |
| `配股比例` | str | - |
| `配股价` | float64 | - |
| `最新价` | float64 | - |
| `配股前总股本` | int64 | 注意单位：股 |
| `配股后总股本` | int64 | 注意单位：股 |
| `股权登记日` | object | - |
| `缴款起始日期` | object | - |
| `缴款截止日期` | object | - |
| `上市日` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_zf_pg.py:98](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_zf_pg.py#L98)；[官方登记的源站页面](https://data.eastmoney.com/xg/pg/)。

<a id="stock_qbzf_em"></a>

#### `stock_qbzf_em`

**功能**：东方财富网-数据中心-新股数据-增发-全部增发

**调用签名**：`ak.stock_qbzf_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `增发代码` | object | - |
| `发行方式` | str | - |
| `发行总数` | int64 | 注意单位：股 |
| `网上发行` | object | 注意单位：股 |
| `发行价格` | float64 | - |
| `最新价` | float64 | - |
| `发行日期` | object | - |
| `增发上市日期` | object | - |
| `锁定期` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_zf_pg.py:18](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_zf_pg.py#L18)；[官方登记的源站页面](https://data.eastmoney.com/other/gkzf.html)。

<a id="stock_register_all_em"></a>

#### `stock_register_all_em`

**功能**：东方财富网-数据中心-新股数据-IPO审核信息-全部

**调用签名**：`ak.stock_register_all_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `企业名称` | str | - |
| `最新状态` | str | - |
| `注册地` | str | - |
| `行业` | str | - |
| `保荐机构` | str | - |
| `律师事务所` | str | - |
| `会计师事务所` | str | - |
| `更新日期` | object | - |
| `受理日期` | object | - |
| `拟上市地点` | str | - |
| `招股说明书` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_register_em.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_register_em.py#L16)；[官方登记的源站页面](https://data.eastmoney.com/xg/ipo/)。

<a id="stock_register_bj"></a>

#### `stock_register_bj`

**功能**：东方财富网-数据中心-新股数据-IPO审核信息-北交所

**调用签名**：`ak.stock_register_bj()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `企业名称` | str | - |
| `最新状态` | str | - |
| `注册地` | str | - |
| `行业` | str | - |
| `保荐机构` | str | - |
| `律师事务所` | str | - |
| `会计师事务所` | str | - |
| `更新日期` | object | - |
| `受理日期` | object | - |
| `拟上市地点` | str | - |
| `招股说明书` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_register_em.py:234](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_register_em.py#L234)；[官方登记的源站页面](https://data.eastmoney.com/xg/ipo/)。

<a id="stock_register_cyb"></a>

#### `stock_register_cyb`

**功能**：东方财富网-数据中心-新股数据-IPO审核信息-创业板

**调用签名**：`ak.stock_register_cyb()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `企业名称` | str | - |
| `最新状态` | str | - |
| `注册地` | str | - |
| `行业` | str | - |
| `保荐机构` | str | - |
| `律师事务所` | str | - |
| `会计师事务所` | str | - |
| `更新日期` | object | - |
| `受理日期` | object | - |
| `拟上市地点` | str | - |
| `招股说明书` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_register_em.py:161](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_register_em.py#L161)；[官方登记的源站页面](https://data.eastmoney.com/xg/ipo/)。

<a id="stock_register_db"></a>

#### `stock_register_db`

**功能**：东方财富网-数据中心-新股数据-注册制审核-达标企业，即财务指标达到上市标准的新三板挂牌企业

**调用签名**：`ak.stock_register_db()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `企业名称` | str | - |
| `证券代码` | str | 新三板挂牌代码 |
| `证券简称` | str | - |
| `经营范围` | str | - |
| `最近年度` | str | 以下财务数据对应的最近一个会计年度 |
| `最近一年营业收入` | float64 | 注意单位：元 |
| `最近一年净利润` | float64 | 注意单位：元 |
| `最近两年累计净利润` | float64 | 注意单位：元 |
| `最近三年累计营业收入` | float64 | 注意单位：元 |
| `最近三年累计研发投入` | float64 | 注意单位：元 |
| `最近三年研发投入占比` | float64 | 注意单位：% |
| `最近三年累计经营现金流` | float64 | 注意单位：元 |
| `总市值` | float64 | 注意单位：元 |

**取数范围/限制**：单次返回所有达标企业

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_register_em.py:453](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_register_em.py#L453)；[官方登记的源站页面](https://data.eastmoney.com/xg/cyb/)。

<a id="stock_register_kcb"></a>

#### `stock_register_kcb`

**功能**：东方财富网-数据中心-新股数据-IPO审核信息-科创板

**调用签名**：`ak.stock_register_kcb()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `企业名称` | str | - |
| `最新状态` | str | - |
| `注册地` | str | - |
| `行业` | str | - |
| `保荐机构` | str | - |
| `律师事务所` | str | - |
| `会计师事务所` | str | - |
| `更新日期` | object | - |
| `受理日期` | object | - |
| `拟上市地点` | str | - |
| `招股说明书` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_register_em.py:88](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_register_em.py#L88)；[官方登记的源站页面](https://data.eastmoney.com/xg/ipo/)。

<a id="stock_register_sh"></a>

#### `stock_register_sh`

**功能**：东方财富网-数据中心-新股数据-IPO审核信息-上海主板

**调用签名**：`ak.stock_register_sh()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `企业名称` | str | - |
| `最新状态` | str | - |
| `注册地` | str | - |
| `行业` | str | - |
| `保荐机构` | str | - |
| `律师事务所` | str | - |
| `会计师事务所` | str | - |
| `更新日期` | object | - |
| `受理日期` | object | - |
| `拟上市地点` | str | - |
| `招股说明书` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_register_em.py:307](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_register_em.py#L307)；[官方登记的源站页面](https://data.eastmoney.com/xg/ipo/)。

<a id="stock_register_sz"></a>

#### `stock_register_sz`

**功能**：东方财富网-数据中心-新股数据-IPO审核信息-深圳主板

**调用签名**：`ak.stock_register_sz()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `企业名称` | str | - |
| `最新状态` | str | - |
| `注册地` | str | - |
| `行业` | str | - |
| `保荐机构` | str | - |
| `律师事务所` | str | - |
| `会计师事务所` | str | - |
| `更新日期` | object | - |
| `受理日期` | object | - |
| `拟上市地点` | str | - |
| `招股说明书` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_register_em.py:380](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_register_em.py#L380)；[官方登记的源站页面](https://data.eastmoney.com/xg/ipo/)。

<a id="stock_repurchase_em"></a>

#### `stock_repurchase_em`

**功能**：东方财富网-数据中心-股票回购-股票回购数据

**调用签名**：`ak.stock_repurchase_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `最新价` | float64 | - |
| `计划回购价格区间` | float64 | 注意单位：元 |
| `计划回购数量区间-下限` | float64 | 注意单位：股 |
| `计划回购数量区间-上限` | float64 | 注意单位：股 |
| `占公告前一日总股本比例-下限` | float64 | 注意单位：% |
| `占公告前一日总股本比例-上限` | float64 | 注意单位：% |
| `计划回购金额区间-下限` | float64 | 注意单位：元 |
| `计划回购金额区间-上限` | float64 | 注意单位：元 |
| `回购起始时间` | object | - |
| `实施进度` | str | - |
| `已回购股份价格区间-下限` | float64 | 注意单位：% |
| `已回购股份价格区间-上限` | float64 | 注意单位：% |
| `已回购股份数量` | float64 | 注意单位：股 |
| `已回购金额` | float64 | 注意单位：元 |
| `最新公告日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_repurchase_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_repurchase_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/gphg/hglist.html)。

<a id="stock_restricted_release_detail_em"></a>

#### `stock_restricted_release_detail_em`

**功能**：东方财富网-数据中心-限售股解禁-解禁详情一览

**调用签名**：`ak.stock_restricted_release_detail_em(start_date: str='20221202', end_date: str='20241202')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_date` | str | start_date="20221202" |
| `end_date` | str | end_date="20241202" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `解禁时间` | object | - |
| `限售股类型` | str | 注意单位：股 |
| `解禁数量` | float64 | 注意单位：股 |
| `实际解禁数量` | float64 | 注意单位：股 |
| `实际解禁市值` | float64 | 注意单位：元 |
| `占解禁前流通市值比例` | float64 | - |
| `解禁前一交易日收盘价` | float64 | - |
| `解禁前20日涨跌幅` | float64 | 注意单位：% |
| `解禁后20日涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定时间段限售股解禁数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_restricted_em.py:102](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_restricted_em.py#L102)；[官方登记的源站页面](https://data.eastmoney.com/dxf/detail.html)。

<a id="stock_restricted_release_queue_em"></a>

#### `stock_restricted_release_queue_em`

**功能**：东方财富网-数据中心-个股限售解禁-解禁批次

**调用签名**：`ak.stock_restricted_release_queue_em(symbol: str='600000')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600000" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `解禁时间` | object | - |
| `解禁股东数` | int64 | - |
| `解禁数量` | float64 | 注意单位：股 |
| `实际解禁数量` | float64 | 注意单位：股 |
| `未解禁数量` | int64 | 注意单位：股 |
| `实际解禁数量市值` | float64 | 注意单位：元 |
| `占总市值比例` | float64 | - |
| `占流通市值比例` | float64 | - |
| `解禁前一交易日收盘价` | float64 | 注意单位：元 |
| `限售股类型` | str | - |
| `解禁前20日涨跌幅` | float64 | 注意单位：% |
| `解禁后20日涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定 symbol 的解禁批次数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_restricted_em.py:204](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_restricted_em.py#L204)；[官方登记的源站页面](https://data.eastmoney.com/dxf/q/600000.html)。

<a id="stock_restricted_release_stockholder_em"></a>

#### `stock_restricted_release_stockholder_em`

**功能**：东方财富网-数据中心-个股限售解禁-解禁股东

**调用签名**：`ak.stock_restricted_release_stockholder_em(symbol: str='600000', date: str='20200904')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600000" |
| `date` | str | date="20200904"；通过 ak.stock_restricted_release_queue_em(symbol="600000") 获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `解禁数量` | int64 | 注意单位：股 |
| `实际解禁数量` | int64 | 注意单位：股 |
| `解禁市值` | float64 | 注意单位：元 |
| `锁定期` | int64 | 注意单位：月 |
| `剩余未解禁数量` | int64 | 注意单位：股 |
| `限售股类型` | str | - |
| `进度` | str | - |

**取数范围/限制**：单次获取指定 symbol 的解禁批次数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_restricted_em.py:296](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_restricted_em.py#L296)；[官方登记的源站页面](https://data.eastmoney.com/dxf/q/600000.html)。

<a id="stock_restricted_release_summary_em"></a>

#### `stock_restricted_release_summary_em`

**功能**：东方财富网-数据中心-特色数据-限售股解禁

**调用签名**：`ak.stock_restricted_release_summary_em(symbol: str='全部股票', start_date: str='20261006', end_date: str='20261113')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="全部股票"; choice of {"全部股票", "沪市A股", "科创板", "深市A股", "创业板", "京市A股"} |
| `start_date` | str | start_date="20221101" |
| `end_date` | str | end_date="20221209" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `解禁时间` | object | - |
| `当日解禁股票家数` | int64 | - |
| `解禁数量` | float64 | 注意单位：股 |
| `实际解禁数量` | float64 | 注意单位：股 |
| `实际解禁市值` | int64 | 注意单位：元 |
| `沪深300指数` | float64 | - |
| `沪深300指数涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定 symbol 在近期限售股解禁数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_restricted_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_restricted_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/dxf/marketStatistics.html?type=day&startdate=2022-11-08&enddate=2022-12-19)。

<a id="stock_tfp_em"></a>

#### `stock_tfp_em`

**功能**：东方财富网-数据中心-特色数据-停复牌信息

**调用签名**：`ak.stock_tfp_em(date: str='20240426')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20240426" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | — |
| `代码` | str | — |
| `名称` | object | — |
| `停牌时间` | object | — |
| `停牌截止时间` | object | — |
| `停牌期限` | str | — |
| `停牌原因` | str | — |
| `所属市场` | str | — |
| `预计复牌时间` | object | — |

**取数范围/限制**：单次获取指定 date 的停复牌数据，具体更新逻辑跟目标网页统一

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_tfp_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_tfp_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/tfpxx/)。

<a id="stock_xgsglb_em"></a>

#### `stock_xgsglb_em`

**功能**：东方财富网-数据中心-新股数据-新股申购-新股申购与中签查询

**调用签名**：`ak.stock_xgsglb_em(symbol: str='全部股票')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="全部股票"; choice of {"全部股票", "沪市主板", "科创板", "深市主板", "创业板", "北交所"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `交易所` | str | - |
| `板块` | str | - |
| `申购代码` | str | - |
| `发行总数` | float64 | 注意单位：股 |
| `网上发行` | int64 | 注意单位：股 |
| `顶格申购需配市值` | float64 | 注意单位：股 |
| `申购上限` | int64 | - |
| `发行价格` | float64 | - |
| `最新价` | float64 | - |
| `首日收盘价` | float64 | - |
| `申购日期` | str | - |
| `中签号公布日` | object | - |
| `中签缴款日期` | str | - |
| `上市日期` | str | - |
| `发行市盈率` | float64 | - |
| `行业市盈率` | float64 | - |
| `中签率` | float64 | 注意单位：% |
| `询价累计报价倍数` | float64 | - |
| `配售对象报价家数` | float64 | - |
| `连续一字板数量` | str | - |
| `涨幅` | float64 | 注意单位：% |
| `每中一签获利` | float64 | 注意单位：元 |
| `代码` | str | - |
| `简称` | str | - |
| `网上-发行数量` | int64 | 注意单位：股 |
| `网上-申购上限` | int64 | 注意单位：股 |
| `网上-顶格所需资金` | int64 | 注意单位：元 |
| `申购日` | object | - |
| `稳获百股需配资金` | float64 | - |
| `最新价格-价格` | float64 | - |
| `最新价格-累计涨幅` | float64 | - |
| `上市首日-上市日` | object | - |
| `上市首日-均价` | float64 | - |
| `上市首日-涨幅` | float64 | - |
| `上市首日-每百股获利` | float64 | - |
| `上市首日-约合年化收益` | float64 | - |
| `参与申购资金` | float64 | - |
| `参与申购人数` | float64 | - |

**取数范围/限制**：单次获取指定 market 的新股申购与中签查询数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/issue/stock_dxsyl_em.py:127](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/issue/stock_dxsyl_em.py#L127)；[官方登记的源站页面](https://data.eastmoney.com/xg/xg/default_2.html)。

### 股票-板块与热度

<a id="stock_board_change_em"></a>

#### `stock_board_change_em`

**功能**：东方财富-行情中心-当日板块异动详情

**调用签名**：`ak.stock_board_change_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `板块名称` | str | - |
| `涨跌幅` | float64 | 注意单位：% |
| `主力净流入` | float64 | 注意单位：万元 |
| `板块异动总次数` | float64 | - |
| `板块异动最频繁个股及所属类型-股票代码` | str | - |
| `板块异动最频繁个股及所属类型-股票名称` | str | - |
| `板块异动最频繁个股及所属类型-买卖方向` | str | - |
| `板块具体异动类型列表及出现次数` | object | 返回具体异动的字典 |

**取数范围/限制**：返回最近交易日的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_pankou_em.py:84](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_pankou_em.py#L84)；[官方登记的源站页面](https://quote.eastmoney.com/changes/)。

<a id="stock_board_concept_cons_em"></a>

#### `stock_board_concept_cons_em`

**功能**：东方财富-沪深板块-概念板块-板块成份

**调用签名**：`ak.stock_board_concept_cons_em(symbol: str='融资融券')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="融资融券"；支持传入板块代码比如：BK0655，可以通过调用 **ak.stock_board_concept_name_em()** 查看东方财富-概念板块的所有行业名称 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |

**取数范围/限制**：单次返回当前时刻所有成份股

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`29.push2.eastmoney.com`、`79.push2.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_concept_em.py:400](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_concept_em.py#L400)；[官方登记的源站页面](http://quote.eastmoney.com/center/boardlist.html#boards-BK06551)。

<a id="stock_board_concept_hist_em"></a>

#### `stock_board_concept_hist_em`

**功能**：东方财富-沪深板块-概念板块-历史行情数据

**调用签名**：`ak.stock_board_concept_hist_em(symbol: str='绿色电力', period: str='daily', start_date: str='20220101', end_date: str='20221128', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="绿色电力"；可以通过调用 **ak.stock_board_concept_name_em()** 查看东方财富-概念板块的所有概念代码 |
| `period` | str | period="daily"; choice of {"daily", "weekly", "monthly"} |
| `start_date` | str | start_date="20220101" |
| `end_date` | str | end_date="20221128" |
| `adjust` | str | adjust=""; choice of {'': 不复权，默认；"qfq": 前复权，"hfq": 后复权} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | str | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 adjust 的历史数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`79.push2.eastmoney.com`、`91.push2his.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_concept_em.py:172](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_concept_em.py#L172)；[官方登记的源站页面](http://quote.eastmoney.com/bk/90.BK0715.html)。

<a id="stock_board_concept_hist_min_em"></a>

#### `stock_board_concept_hist_min_em`

**功能**：东方财富-沪深板块-概念板块-分时历史行情数据

**调用签名**：`ak.stock_board_concept_hist_min_em(symbol: str='长寿药', period: str='5')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="长寿药"；可以通过调用 **ak.stock_board_concept_name_em()** 查看东方财富-概念板块的所有概念代码 |
| `period` | str | period="5"; choice of {"1", "5", "15", "30", "60"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期时间` | str | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 period 的历史数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`79.push2.eastmoney.com`、`91.push2his.eastmoney.com`、`push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_concept_em.py:291](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_concept_em.py#L291)；[官方登记的源站页面](http://quote.eastmoney.com/bk/90.BK0715.html)。

<a id="stock_board_concept_name_em"></a>

#### `stock_board_concept_name_em`

**功能**：东方财富网-行情中心-沪深京板块-概念板块

**调用签名**：`ak.stock_board_concept_name_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `排名` | int64 | - |
| `板块名称` | str | - |
| `板块代码` | str | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `总市值` | int64 | - |
| `换手率` | float64 | 注意单位：% |
| `上涨家数` | int64 | - |
| `下跌家数` | int64 | - |
| `领涨股票` | str | - |
| `领涨股票-涨跌幅` | float64 | 注意单位：% |
| `领涨股票-代码` | str | - |

**取数范围/限制**：单次返回当前时刻所有概念板块的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`79.push2.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_concept_em.py:112](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_concept_em.py#L112)；[官方登记的源站页面](https://quote.eastmoney.com/center/boardlist.html#concept_board)。

<a id="stock_board_concept_spot_em"></a>

#### `stock_board_concept_spot_em`

**功能**：东方财富网-行情中心-沪深京板块-概念板块-实时行情

**调用签名**：`ak.stock_board_concept_spot_em(symbol: str='可燃冰')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="可燃冰"；概念板块名称或代码（如 "BK0818"），可以通过 ak.stock_board_concept_name_em() 获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `item` | str | - |
| `value` | float64 | - |

**`item` 项目**：`最新`、`最高`、`最低`、`开盘`、`成交量`、`成交额`、`涨跌幅`、`振幅`、`换手率`、`涨跌额`。

**取数范围/限制**：单次返回指定概念板块的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`79.push2.eastmoney.com`、`91.push2.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_concept_em.py:122](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_concept_em.py#L122)；[官方登记的源站页面](https://quote.eastmoney.com/bk/90.BK0818.html)。

<a id="stock_board_industry_cons_em"></a>

#### `stock_board_industry_cons_em`

**功能**：东方财富-沪深板块-行业板块-板块成份

**调用签名**：`ak.stock_board_industry_cons_em(symbol: str='小金属')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="小金属"；支持传入板块代码比如：BK1027，可以通过调用 **ak.stock_board_industry_name_em()** 查看东方财富-行业板块的所有行业代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 的所有成份股

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`29.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_industry_em.py:409](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_industry_em.py#L409)；[官方登记的源站页面](https://data.eastmoney.com/bkzj/BK1027.html)。

<a id="stock_board_industry_hist_em"></a>

#### `stock_board_industry_hist_em`

**功能**：东方财富-沪深板块-行业板块-历史行情数据

**调用签名**：`ak.stock_board_industry_hist_em(symbol: str='小金属', start_date: str='20211201', end_date: str='20220401', period: str='日k', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="小金属"；可以通过调用 **ak.stock_board_industry_name_em()** 查看东方财富-行业板块的所有行业代码 |
| `start_date` | str | start_date="20211201"; |
| `end_date` | str | end_date="20220401"; |
| `period` | str | period="日k"；周期；choice of {"日k", "周k", "月k"} |
| `adjust` | str | adjust=""; choice of {'': 不复权，默认；"qfq": 前复权，"hfq": 后复权} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | str | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 adjust 的所有历史数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`7.push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_industry_em.py:209](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_industry_em.py#L209)；[官方登记的源站页面](https://quote.eastmoney.com/bk/90.BK1027.html)。

<a id="stock_board_industry_hist_min_em"></a>

#### `stock_board_industry_hist_min_em`

**功能**：东方财富-沪深板块-行业板块-分时历史行情数据

**调用签名**：`ak.stock_board_industry_hist_min_em(symbol: str='小金属', period: str='5')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="小金属"；可以通过调用 **ak.stock_board_industry_name_em()** 查看东方财富-行业板块的所有行业代码 |
| `period` | str | period=""; choice of {"1", "5", "15", "30", "60"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期时间` | str | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 period 的所有历史数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`7.push2his.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_industry_em.py:299](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_industry_em.py#L299)；[官方登记的源站页面](http://quote.eastmoney.com/bk/90.BK1027.html)。

<a id="stock_board_industry_name_em"></a>

#### `stock_board_industry_name_em`

**功能**：东方财富-沪深京板块-行业板块

**调用签名**：`ak.stock_board_industry_name_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `排名` | int64 | - |
| `板块名称` | str | - |
| `板块代码` | str | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `总市值` | int64 | - |
| `换手率` | float64 | 注意单位：% |
| `上涨家数` | int64 | - |
| `下跌家数` | int64 | - |
| `领涨股票` | str | - |
| `领涨股票-涨跌幅` | float64 | 注意单位：% |
| `领涨股票-代码` | str | - |

**取数范围/限制**：单次返回当前时刻所有行业板的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_industry_em.py:89](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_industry_em.py#L89)；[官方登记的源站页面](https://quote.eastmoney.com/center/boardlist.html#industry_board)。

<a id="stock_board_industry_spot_em"></a>

#### `stock_board_industry_spot_em`

**功能**：东方财富网-沪深板块-行业板块-实时行情

**调用签名**：`ak.stock_board_industry_spot_em(symbol: str='小金属')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="小金属" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `item` | str | - |
| `value` | float64 | - |

**`item` 项目**：`最新`、`最高`、`最低`、`开盘`、`成交量`、`成交额`、`涨跌幅`、`振幅`、`换手率`、`涨跌额`。

**取数范围/限制**：单次返回指定板块的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`17.push2.eastmoney.com`、`91.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_board_industry_em.py:159](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_board_industry_em.py#L159)；[官方登记的源站页面](https://quote.eastmoney.com/bk/90.BK1027.html)。

<a id="stock_changes_em"></a>

#### `stock_changes_em`

**功能**：东方财富-行情中心-盘口异动数据

**调用签名**：`ak.stock_changes_em(symbol: str='大笔买入')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="大笔买入"; choice of {'火箭发射', '快速反弹', '大笔买入', '封涨停板', '打开跌停板', '有大买盘', '竞价上涨', '高开5日线', '向上缺口', '60日新高', '60日大幅上涨', '加速下跌', '高台跳水', '大笔卖出', '封跌停板', '打开涨停板', '有大卖盘', '竞价下跌', '低开5日线', '向下缺口', '60日新低', '60日大幅下跌'} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `代码` | str | - |
| `名称` | object | - |
| `板块` | str | - |
| `相关信息` | str | 注意：不同的 symbol 的单位不同 |

**取数范围/限制**：单次指定 symbol 的最近交易日的盘口异动数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_pankou_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_pankou_em.py#L14)；[官方登记的源站页面](http://quote.eastmoney.com/changes/)。

<a id="stock_comment_detail_scrd_desire_em"></a>

#### `stock_comment_detail_scrd_desire_em`

**功能**：东方财富网-数据中心-特色数据-千股千评-市场热度-市场参与意愿

**调用签名**：`ak.stock_comment_detail_scrd_desire_em(symbol: str='600000')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600000" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `交易日期` | object | - |
| `股票代码` | str | - |
| `参与意愿` | float64 | - |
| `5日平均参与意愿` | float64 | - |
| `参与意愿变化` | float64 | - |
| `5日平均变化` | float64 | - |

**取数范围/限制**：单次获取所有数据

**源码调用链内的东方财富服务域名**：`data.eastmoney.com`、`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_comment_em.py:224](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_comment_em.py#L224)；[官方登记的源站页面](https://data.eastmoney.com/stockcomment/stock/600000.html)。

<a id="stock_comment_detail_scrd_focus_em"></a>

#### `stock_comment_detail_scrd_focus_em`

**功能**：东方财富网-数据中心-特色数据-千股千评-市场热度-用户关注指数

**调用签名**：`ak.stock_comment_detail_scrd_focus_em(symbol: str='600000')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600000" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `交易日` | object | - |
| `用户关注指数` | float64 | - |

**取数范围/限制**：单次获取所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_comment_em.py:187](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_comment_em.py#L187)；[官方登记的源站页面](https://data.eastmoney.com/stockcomment/stock/600000.html)。

<a id="stock_comment_detail_zhpj_lspf_em"></a>

#### `stock_comment_detail_zhpj_lspf_em`

**功能**：东方财富网-数据中心-特色数据-千股千评-综合评价-历史评分

**调用签名**：`ak.stock_comment_detail_zhpj_lspf_em(symbol: str='600000')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600000" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `交易日` | str | - |
| `评分` | float64 | - |

**取数范围/限制**：单次获取指定 symbol 的数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_comment_em.py:151](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_comment_em.py#L151)；[官方登记的源站页面](https://data.eastmoney.com/stockcomment/stock/600000.html)。

<a id="stock_comment_detail_zlkp_jgcyd_em"></a>

#### `stock_comment_detail_zlkp_jgcyd_em`

**功能**：东方财富网-数据中心-特色数据-千股千评-主力控盘-机构参与度

**调用签名**：`ak.stock_comment_detail_zlkp_jgcyd_em(symbol: str='600000')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600000" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `交易日` | object | - |
| `机构参与度` | float64 | 注意单位：% |

**取数范围/限制**：单次获取所有 symbol 的数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_comment_em.py:120](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_comment_em.py#L120)；[官方登记的源站页面](https://data.eastmoney.com/stockcomment/stock/600000.html)。

<a id="stock_comment_em"></a>

#### `stock_comment_em`

**功能**：东方财富网-数据中心-特色数据-千股千评

**调用签名**：`ak.stock_comment_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率` | float64 | - |
| `主力成本` | float64 | - |
| `机构参与度` | float64 | - |
| `综合得分` | float64 | - |
| `上升` | int64 | 注意：正负号 |
| `目前排名` | int64 | - |
| `关注指数` | float64 | - |
| `交易日` | float64 | - |

**取数范围/限制**：单次获取所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_comment_em.py:19](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_comment_em.py#L19)；[官方登记的源站页面](https://data.eastmoney.com/stockcomment/)。

<a id="stock_hk_hot_rank_detail_em"></a>

#### `stock_hk_hot_rank_detail_em`

**功能**：东方财富网-股票热度-历史趋势

**调用签名**：`ak.stock_hk_hot_rank_detail_em(symbol: str='00700')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="00700" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `排名` | int64 | - |
| `证券代码` | str | - |

**取数范围/限制**：单次返回指定 symbol 的股票近期历史数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hk_hot_rank_em.py:61](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hk_hot_rank_em.py#L61)；[官方登记的源站页面](https://guba.eastmoney.com/rank/stock?code=HK_00700)。

<a id="stock_hk_hot_rank_detail_realtime_em"></a>

#### `stock_hk_hot_rank_detail_realtime_em`

**功能**：东方财富网-个股人气榜-实时变动

**调用签名**：`ak.stock_hk_hot_rank_detail_realtime_em(symbol: str='00700')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="00700" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `排名` | int64 | - |

**取数范围/限制**：单次返回指定 symbol 的股票近期历史数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hk_hot_rank_em.py:86](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hk_hot_rank_em.py#L86)；[官方登记的源站页面](https://guba.eastmoney.com/rank/stock?code=HK_00700)。

<a id="stock_hk_hot_rank_em"></a>

#### `stock_hk_hot_rank_em`

**功能**：东方财富-个股人气榜-人气榜-港股市场

**调用签名**：`ak.stock_hk_hot_rank_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `当前排名` | int64 | - |
| `代码` | object | - |
| `股票名称` | str | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回当前交易日前 100 个股票的人气排名数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hk_hot_rank_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hk_hot_rank_em.py#L14)；[官方登记的源站页面](https://guba.eastmoney.com/rank/)。

<a id="stock_hk_hot_rank_latest_em"></a>

#### `stock_hk_hot_rank_latest_em`

**功能**：东方财富-个股人气榜-最新排名

**调用签名**：`ak.stock_hk_hot_rank_latest_em(symbol: str='00700')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="00700" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `item` | str | - |
| `value` | object | - |

**补充说明**：item 项目名直接来自上游港股热度返回的字典，源码没有枚举固定项目集合。

**取数范围/限制**：单次返回指定 symbol 的股票近期历史数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hk_hot_rank_em.py:109](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hk_hot_rank_em.py#L109)；[官方登记的源站页面](https://guba.eastmoney.com/rank/stock?code=HK_00700)。

<a id="stock_hot_keyword_em"></a>

#### `stock_hot_keyword_em`

**功能**：东方财富-个股人气榜-热门关键词

**调用签名**：`ak.stock_hot_keyword_em(symbol: str='SZ000665')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000665" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `股票代码` | str | - |
| `概念名称` | str | - |
| `概念代码` | str | - |
| `热度` | int64 | - |

**取数范围/限制**：单次返回指定 symbol 的最近交易日时点数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hot_rank_em.py:128](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hot_rank_em.py#L128)；[官方登记的源站页面](http://guba.eastmoney.com/rank/stock?code=000665)。

<a id="stock_hot_rank_detail_em"></a>

#### `stock_hot_rank_detail_em`

**功能**：东方财富网-股票热度-历史趋势及粉丝特征

**调用签名**：`ak.stock_hot_rank_detail_em(symbol: str='SZ000665')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000665" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `排名` | int64 | - |
| `证券代码` | str | - |
| `新晋粉丝` | float64 | - |
| `铁杆粉丝` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 的股票近期历史数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hot_rank_em.py:68](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hot_rank_em.py#L68)；[官方登记的源站页面](http://guba.eastmoney.com/rank/stock?code=000665)。

<a id="stock_hot_rank_detail_realtime_em"></a>

#### `stock_hot_rank_detail_realtime_em`

**功能**：东方财富网-个股人气榜-实时变动

**调用签名**：`ak.stock_hot_rank_detail_realtime_em(symbol: str='SZ000665')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000665" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `排名` | int64 | - |

**取数范围/限制**：单次返回指定 symbol 的股票近期历史数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hot_rank_em.py:105](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hot_rank_em.py#L105)；[官方登记的源站页面](http://guba.eastmoney.com/rank/stock?code=000665)。

<a id="stock_hot_rank_em"></a>

#### `stock_hot_rank_em`

**功能**：东方财富网站-股票热度

**调用签名**：`ak.stock_hot_rank_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `当前排名` | int64 | - |
| `代码` | str | - |
| `股票名称` | str | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回当前交易日前 100 个股票的人气排名数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hot_rank_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hot_rank_em.py#L14)；[官方登记的源站页面](http://guba.eastmoney.com/rank/)。

<a id="stock_hot_rank_latest_em"></a>

#### `stock_hot_rank_latest_em`

**功能**：东方财富-个股人气榜-最新排名

**调用签名**：`ak.stock_hot_rank_latest_em(symbol: str='SZ000665')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000665" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `item` | str | - |
| `value` | object | - |

**补充说明**：item 项目名直接来自上游 getCurrentLatest 返回的字典，源码没有枚举固定项目集合。

**取数范围/限制**：单次返回指定 symbol 的股票近期历史数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hot_rank_em.py:151](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hot_rank_em.py#L151)；[官方登记的源站页面](http://guba.eastmoney.com/rank/stock?code=000665)。

<a id="stock_hot_rank_relate_em"></a>

#### `stock_hot_rank_relate_em`

**功能**：东方财富-个股人气榜-相关股票

**调用签名**：`ak.stock_hot_rank_relate_em(symbol: str='SZ000665')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000665" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `股票代码` | str | - |
| `相关股票代码` | str | - |
| `涨跌幅` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 的股票近期历史数据

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hot_rank_em.py:175](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hot_rank_em.py#L175)；[官方登记的源站页面](http://guba.eastmoney.com/rank/stock?code=000665)。

<a id="stock_hot_up_em"></a>

#### `stock_hot_up_em`

**功能**：东方财富-个股人气榜-飙升榜

**调用签名**：`ak.stock_hot_up_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `排名较昨日变动` | int64 | - |
| `当前排名` | int64 | - |
| `代码` | str | - |
| `股票名称` | str | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回当前交易日前 100 个股票的飙升榜排名数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`emappdata.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/board/stock_hot_up_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/board/stock_hot_up_em.py#L14)；[官方登记的源站页面](http://guba.eastmoney.com/rank/)。

### 股票-研报、预测与资讯

<a id="stock_analyst_detail_em"></a>

#### `stock_analyst_detail_em`

**功能**：东方财富网-数据中心-研究报告-东方财富分析师指数-分析师详情

**调用签名**：`ak.stock_analyst_detail_em(analyst_id: str='11000200926', indicator: str='最新跟踪成分股')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `analyst_id` | str | analyst_id="11000257131"；分析师ID，从 ak.stock_analyst_rank_em() 获取 |
| `indicator` | str | indicator="最新跟踪成分股"；从 {"最新跟踪成分股", "历史跟踪成分股", "历史指数"} 中选择 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票名称` | str | - |
| `调入日期` | object | - |
| `最新评级日期` | object | - |
| `当前评级名称` | str | - |
| `成交价格（前复权）` | float64 | - |
| `最新价格` | float64 | - |
| `阶段涨跌幅` | float64 | 注意单位：% |
| `调出日期` | object | - |
| `调入时评级名称` | str | - |
| `调出原因` | str | - |
| `累计涨跌幅` | float64 | 注意单位：% |
| `date` | object | 日期 |
| `value` | float64 | 指数数值；注意：此指数为东方财富制定 |

**取数范围/限制**：单次获取指定 indicator 指定的数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_analyst_em.py:105](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_analyst_em.py#L105)；[官方登记的源站页面](https://data.eastmoney.com/invest/invest/11000257131.html)。

<a id="stock_analyst_rank_em"></a>

#### `stock_analyst_rank_em`

**功能**：东方财富网-数据中心-研究报告-东方财富分析师指数

**调用签名**：`ak.stock_analyst_rank_em(year: str='2024')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `year` | str | year='2024'；从 2013 年至今 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `分析师名称` | str | - |
| `分析师单位` | str | - |
| `年度指数` | float64 | - |
| `xxxx年收益率` | float64 | 其中 xxxx 表示指定的年份；注意单位：% |
| `3个月收益率` | float64 | 注意单位：% |
| `6个月收益率` | float64 | 注意单位：% |
| `12个月收益率` | float64 | 注意单位：% |
| `成分股个数` | int64 | - |
| `xxxx最新个股评级-股票名称` | str | 其中 xxxx 表示指定的年份 |
| `xxxx最新个股评级-股票代码` | str | 其中 xxxx 表示指定的年份 |
| `分析师ID` | str | - |
| `行业代码` | str | - |
| `行业` | str | - |
| `更新日期` | object | 数据更新日期 |
| `年度` | str | 数据更新年度 |

**取数范围/限制**：单次获取指定年份的所有数据

**源码调用链内的东方财富服务域名**：`data.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_analyst_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_analyst_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/invest/invest/list.html)。

<a id="stock_hold_management_detail_em"></a>

#### `stock_hold_management_detail_em`

**功能**：东方财富网-数据中心-特色数据-高管持股-董监高及相关人员持股变动明细

**调用签名**：`ak.stock_hold_management_detail_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `代码` | str | - |
| `名称` | object | - |
| `变动人` | str | - |
| `变动股数` | int64 | - |
| `成交均价` | int64 | - |
| `变动金额` | float64 | - |
| `变动原因` | str | - |
| `变动比例` | float64 | - |
| `变动后持股数` | float64 | - |
| `持股种类` | str | - |
| `董监高人员姓名` | str | - |
| `职务` | str | - |
| `变动人与董监高的关系` | str | - |
| `开始时持有` | float64 | - |
| `结束后持有` | float64 | - |

**取数范围/限制**：单次返回所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_hold_control_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_hold_control_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/executive/list.html)。

<a id="stock_hold_management_person_em"></a>

#### `stock_hold_management_person_em`

**功能**：东方财富网-数据中心-特色数据-高管持股-人员增减持股变动明细

**调用签名**：`ak.stock_hold_management_person_em(symbol: str='001308', name: str='吴远')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="001308"；股票代码 |
| `name` | str | name="吴远"；高管名称 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `代码` | str | - |
| `名称` | object | - |
| `变动人` | str | - |
| `变动股数` | int64 | - |
| `成交均价` | int64 | - |
| `变动金额` | float64 | - |
| `变动原因` | str | - |
| `变动比例` | float64 | - |
| `变动后持股数` | float64 | - |
| `持股种类` | str | - |
| `董监高人员姓名` | str | - |
| `职务` | str | - |
| `变动人与董监高的关系` | str | - |
| `开始时持有` | float64 | - |
| `结束后持有` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 和 name 的数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_hold_control_em.py:111](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_hold_control_em.py#L111)；[官方登记的源站页面](https://data.eastmoney.com/executive/personinfo.html?name=%E5%90%B4%E8%BF%9C&code=001308)。

<a id="stock_individual_notice_report"></a>

#### `stock_individual_notice_report`

**功能**：东方财富网-数据中心-公告大全-个股

**调用签名**：`ak.stock_individual_notice_report(symbol: str='300237', indicator: str='全部', start_date: str=None, end_date: str=None)`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="300237"；股票代码 |
| `indicator` | str | indicator='财务报告'; choice of {"全部", "重大事项", "财务报告", "融资公告", "风险提示", "资产重组", "信息变更", "持股变动"} |
| `start_date` | str | date="20250408"；指定开始日期；默认为空即不限制开始日期 |
| `end_date` | str | date="20260408"；指定结束日期；默认为空即不限制结束日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `公告标题` | str | - |
| `公告类型` | str | - |
| `公告日期` | object | - |
| `网址` | str | - |

**补充说明**：这是按个股查询公告索引的接口；应以返回的公告链接进一步阅读原文。

**取数范围/限制**：单次获取指定 security, symbol, begin_date 和 end_date 的数据

**源码调用链内的东方财富服务域名**：`data.eastmoney.com`、`np-anotice-stock.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_notice.py:163](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_notice.py#L163)；[官方登记的源站页面](https://data.eastmoney.com/notices/stock/300237.html)。

<a id="stock_news_cjzc_em"></a>

#### `stock_news_cjzc_em`

**功能**：东方财富-财经早餐

**调用签名**：`ak.stock_news_cjzc_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `标题` | str | - |
| `摘要` | str | - |
| `发布时间` | str | - |
| `链接` | str | - |

**取数范围/限制**：单次返回全部历史数据

**源码调用链内的东方财富服务域名**：`np-listapi.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_info.py:21](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_info.py#L21)；[官方登记的源站页面](https://stock.eastmoney.com/a/czpnc.html)。

<a id="stock_news_em"></a>

#### `stock_news_em`

**功能**：东方财富指定个股的新闻资讯数据

**调用签名**：`ak.stock_news_em(symbol: str='603777')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="603777"；股票代码或其他关键词 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `关键词` | str | - |
| `新闻标题` | str | - |
| `新闻内容` | str | - |
| `发布时间` | str | - |
| `文章来源` | str | - |
| `新闻链接` | str | - |

**取数范围/限制**：指定 symbol 当日最近 100 条新闻资讯数据

**源码调用链内的东方财富服务域名**：`finance.eastmoney.com`、`search-api-web.eastmoney.com`、`so.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_news_stock.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_news_stock.py#L16)；[官方登记的源站页面](https://so.eastmoney.com/news/s?keyword=603777)。

<a id="stock_news_global_em"></a>

#### `stock_news_global_em`

**功能**：东方财富-全球财经快讯

**调用签名**：`ak.stock_news_global_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `标题` | str | - |
| `摘要` | str | - |
| `发布时间` | str | - |
| `链接` | str | - |

**取数范围/限制**：单次返回最近 200 条新闻数据

**源码调用链内的东方财富服务域名**：`finance.eastmoney.com`、`np-weblist.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_info.py:60](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_info.py#L60)；[官方登记的源站页面](https://kuaixun.eastmoney.com/7_24.html)。

<a id="stock_notice_report"></a>

#### `stock_notice_report`

**功能**：东方财富网-数据中心-公告大全-沪深京 A 股公告

**调用签名**：`ak.stock_notice_report(symbol: str='全部', date: str='20261113')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='财务报告'; choice of {"全部", "重大事项", "财务报告", "融资公告", "风险提示", "资产重组", "信息变更", "持股变动"} |
| `date` | str | date="20220511"；指定日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `公告标题` | str | - |
| `公告类型` | str | - |
| `公告日期` | object | - |
| `网址` | str | - |

**补充说明**：返回公告索引、标题、日期、代码和页面链接，不代表直接返回公告 PDF 全文。

**取数范围/限制**：单次获取指定 symbol 和 date 的数据

**源码调用链内的东方财富服务域名**：`data.eastmoney.com`、`np-anotice-stock.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_notice.py:145](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_notice.py#L145)；[官方登记的源站页面](https://data.eastmoney.com/notices/hsa/5.html)。

<a id="stock_profit_forecast_em"></a>

#### `stock_profit_forecast_em`

**功能**：东方财富网-数据中心-研究报告-盈利预测；该数据源网页端返回数据有异常，本接口已修复该异常

**调用签名**：`ak.stock_profit_forecast_em(symbol: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol=""，默认为获取全部数据；symbol="船舶制造"，则获取具体行业板块的数据；行业板块可以通过 ak.stock_board_industry_name_em() 接口获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `研报数` | int64 | - |
| `机构投资评级（近六个月）-买入` | float64 | - |
| `机构投资评级（近六个月）-增持` | float64 | - |
| `机构投资评级（近六个月）-中性` | float64 | - |
| `机构投资评级（近六个月）-减持` | int64 | - |
| `机构投资评级（近六个月）-卖出` | int64 | - |
| `xxxx预测每股收益` | float64 | - |
| `xxxx预测每股收益` | float64 | - |
| `xxxx预测每股收益` | float64 | - |
| `xxxx预测每股收益` | float64 | - |

**补充说明**：盈利预测列可能按上游预测年份变化，表中的年份只代表该版本文档示例。

**取数范围/限制**：单次返回指定 symbol 的数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_profit_forecast_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_profit_forecast_em.py#L15)；[官方登记的源站页面](http://data.eastmoney.com/report/profitforecast.jshtml)。

<a id="stock_qsjy_em"></a>

#### `stock_qsjy_em`

**功能**：东方财富网-数据中心-特色数据-券商业绩月报

**调用签名**：`ak.stock_qsjy_em(date: str='20200731')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20200430"；输入需要查询月份的最后一天的日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `简称` | str | - |
| `代码` | str | - |
| `当月净利润-净利润` | float64 | 注意单位：万元 |
| `当月净利润-同比增长` | float64 | - |
| `当月净利润-环比增长` | float64 | - |
| `当年累计净利润-累计净利润` | float64 | 注意单位：万元 |
| `当年累计净利润-同比增长` | float64 | - |
| `当月营业收入-营业收入` | float64 | 注意单位：万元 |
| `当月营业收入-环比增长` | float64 | - |
| `当月营业收入-同比增长` | float64 | - |
| `当年累计营业收入-累计营业收入` | float64 | 注意单位：万元 |
| `当年累计营业收入-同比增长` | float64 | - |
| `净资产-净资产` | float64 | 注意单位：万元 |
| `净资产-同比增长` | float64 | - |

**取数范围/限制**：单次获取所有数据，数据从 201006-202007，月频率

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_qsjy_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_qsjy_em.py#L14)；[官方登记的源站页面](http://data.eastmoney.com/other/qsjy.html)。

<a id="stock_research_report_em"></a>

#### `stock_research_report_em`

**功能**：东方财富网-数据中心-研究报告-个股研报

**调用签名**：`ak.stock_research_report_em(symbol: str='000001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `报告名称` | str | - |
| `东财评级` | str | - |
| `机构` | str | - |
| `近一月个股研报数` | int64 | - |
| `2024-盈利预测-收益` | float64 | - |
| `2024-盈利预测-市盈率` | float64 | - |
| `2025-盈利预测-收益` | float64 | - |
| `2025-盈利预测-市盈率` | float64 | - |
| `2026-盈利预测-收益` | float64 | - |
| `2026-盈利预测-市盈率` | float64 | - |
| `行业` | str | - |
| `日期` | object | - |
| `报告PDF链接` | str | - |

**补充说明**：盈利预测列名中的年份由上游决定；文档的 2024/2025/2026 是示例，不是固定年限。

**取数范围/限制**：单次返回指定 symbol 的所有数据

**源码调用链内的东方财富服务域名**：`reportapi.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_research_report_em.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_research_report_em.py#L16)；[官方登记的源站页面](https://data.eastmoney.com/report/stock.jshtml)。

<a id="stock_zdhtmx_em"></a>

#### `stock_zdhtmx_em`

**功能**：东方财富网-数据中心-重大合同-重大合同明细

**调用签名**：`ak.stock_zdhtmx_em(start_date: str='20200819', end_date: str='20230819')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_date` | str | start_date="20200819" |
| `end_date` | str | end_date="20230819" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `签署主体` | str | - |
| `签署主体-与上市公司关系` | str | - |
| `其他签署方` | str | - |
| `其他签署方-与上市公司关系` | str | - |
| `合同类型` | str | - |
| `合同名称` | str | - |
| `合同金额` | float64 | - |
| `上年度营业收入` | float64 | - |
| `占上年度营业收入比例` | float64 | - |
| `最新财务报表的营业收入` | float64 | - |
| `签署日期` | object | - |
| `公告日期` | object | - |

**取数范围/限制**：单次返回指定 start_date 和 end_date 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/research/stock_zdhtmx_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/research/stock_zdhtmx_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/zdht/mx.html)。

### 股票-股东与机构

<a id="stock_gddh_em"></a>

#### `stock_gddh_em`

**功能**：东方财富网-数据中心-股东大会

**调用签名**：`ak.stock_gddh_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `股东大会名称` | str | - |
| `召开开始日` | object | - |
| `股权登记日` | object | - |
| `现场登记日` | object | - |
| `网络投票时间-开始日` | object | - |
| `网络投票时间-结束日` | object | - |
| `决议公告日` | object | - |
| `公告日` | object | - |
| `序列号` | str | - |
| `提案` | str | - |

**取数范围/限制**：单次返回所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gddh_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gddh_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/gddh/)。

<a id="stock_gdfx_free_holding_analyse_em"></a>

#### `stock_gdfx_free_holding_analyse_em`

**功能**：东方财富网-数据中心-股东分析-股东持股分析-十大流通股东

**调用签名**：`ak.stock_gdfx_free_holding_analyse_em(date: str='20230930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20230930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `报告期` | object | - |
| `期末持股-数量` | float64 | 注意单位：股 |
| `期末持股-数量变化` | float64 | 注意单位：股 |
| `期末持股-数量变化比例` | float64 | 注意单位：% |
| `期末持股-持股变动` | float64 | - |
| `期末持股-流通市值` | float64 | 注意单位：元 |
| `公告日` | object | - |
| `公告日后涨跌幅-10个交易日` | float64 | 注意单位：% |
| `公告日后涨跌幅-30个交易日` | float64 | 注意单位：% |
| `公告日后涨跌幅-60个交易日` | float64 | 注意单位：% |

**取数范围/限制**：单次获取返回所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:666](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L666)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_free_holding_change_em"></a>

#### `stock_gdfx_free_holding_change_em`

**功能**：东方财富网-数据中心-股东分析-股东持股变动统计-十大流通股东

**调用签名**：`ak.stock_gdfx_free_holding_change_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20210930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `期末持股只数统计-总持有` | float64 | - |
| `期末持股只数统计-新进` | float64 | - |
| `期末持股只数统计-增加` | float64 | - |
| `期末持股只数统计-不变` | float64 | - |
| `期末持股只数统计-减少` | float64 | - |
| `流通市值统计` | float64 | 注意单位：元 |
| `持有个股` | str | - |

**取数范围/限制**：单次返回指定 date 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:220](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L220)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_free_holding_detail_em"></a>

#### `stock_gdfx_free_holding_detail_em`

**功能**：东方财富网-数据中心-股东分析-股东持股明细-十大流通股东

**调用签名**：`ak.stock_gdfx_free_holding_detail_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20210930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `报告期` | object | - |
| `期末持股-数量` | float64 | 注意单位：股 |
| `期末持股-数量变化` | float64 | 注意单位：股 |
| `期末持股-数量变化比例` | float64 | 注意单位：% |
| `期末持股-持股变动` | float64 | - |
| `期末持股-流通市值` | float64 | 注意单位：元 |
| `公告日` | object | - |

**取数范围/限制**：单次返回指定 date 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:482](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L482)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_free_holding_statistics_em"></a>

#### `stock_gdfx_free_holding_statistics_em`

**功能**：东方财富网-数据中心-股东分析-股东持股统计-十大股东

**调用签名**：`ak.stock_gdfx_free_holding_statistics_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20210930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `统计次数` | int64 | - |
| `公告日后涨幅统计-10个交易日-平均涨幅` | float64 | - |
| `公告日后涨幅统计-10个交易日-最大涨幅` | float64 | - |
| `公告日后涨幅统计-10个交易日-最小涨幅` | float64 | - |
| `公告日后涨幅统计-30个交易日-平均涨幅` | float64 | - |
| `公告日后涨幅统计-30个交易日-最大涨幅` | float64 | - |
| `公告日后涨幅统计-30个交易日-最小涨幅` | float64 | - |
| `公告日后涨幅统计-60个交易日-平均涨幅` | float64 | - |
| `公告日后涨幅统计-60个交易日-最大涨幅` | float64 | - |
| `公告日后涨幅统计-60个交易日-最小涨幅` | float64 | - |
| `持有个股` | str | - |

**取数范围/限制**：单次返回指定 date 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_free_holding_teamwork_em"></a>

#### `stock_gdfx_free_holding_teamwork_em`

**功能**：东方财富网-数据中心-股东分析-股东协同-十大流通股东

**调用签名**：`ak.stock_gdfx_free_holding_teamwork_em(symbol: str='社保')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="社保"; choice of {"全部", "个人", "基金", "QFII", "社保", "券商", "信托"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `协同股东名称` | str | - |
| `协同股东类型` | str | - |
| `协同次数` | int64 | - |
| `个股详情` | str | - |

**取数范围/限制**：单次返回所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:865](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L865)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_free_top_10_em"></a>

#### `stock_gdfx_free_top_10_em`

**功能**：东方财富网-个股-十大流通股东

**调用签名**：`ak.stock_gdfx_free_top_10_em(symbol: str='sh688686', date: str='20240930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="sh688686"；带市场标识的股票代码 |
| `date` | str | date="20240930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `名次` | int64 | - |
| `股东名称` | str | - |
| `股东性质` | str | - |
| `股份类型` | str | - |
| `持股数` | int64 | 注意单位：股 |
| `占总流通股本持股比例` | float64 | 注意单位：% |
| `增减` | str | 注意单位：股 |
| `变动比率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 date 的所有数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:374](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L374)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/Index?type=web&code=SH688686#sdltgd-0)。

<a id="stock_gdfx_holding_analyse_em"></a>

#### `stock_gdfx_holding_analyse_em`

**功能**：东方财富网-数据中心-股东分析-股东持股分析-十大股东

**调用签名**：`ak.stock_gdfx_holding_analyse_em(date: str='20230331')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20210930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `报告期` | object | - |
| `期末持股-数量` | float64 | 注意单位：股 |
| `期末持股-数量变化` | float64 | 注意单位：股 |
| `期末持股-数量变化比例` | float64 | 注意单位：% |
| `期末持股-持股变动` | float64 | - |
| `期末持股-流通市值` | float64 | 注意单位：元 |
| `公告日` | object | - |
| `公告日后涨跌幅-10个交易日` | float64 | 注意单位：% |
| `公告日后涨跌幅-30个交易日` | float64 | 注意单位：% |
| `公告日后涨跌幅-60个交易日` | float64 | 注意单位：% |

**取数范围/限制**：单次获取返回所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:763](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L763)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_holding_change_em"></a>

#### `stock_gdfx_holding_change_em`

**功能**：东方财富网-数据中心-股东分析-股东持股变动统计-十大股东

**调用签名**：`ak.stock_gdfx_holding_change_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20210930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `期末持股只数统计-总持有` | float64 | - |
| `期末持股只数统计-新进` | float64 | - |
| `期末持股只数统计-增加` | float64 | - |
| `期末持股只数统计-不变` | float64 | - |
| `期末持股只数统计-减少` | float64 | - |
| `流通市值统计` | float64 | 注意单位：元 |
| `持有个股` | str | - |

**取数范围/限制**：单次返回指定 date 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:302](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L302)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_holding_detail_em"></a>

#### `stock_gdfx_holding_detail_em`

**功能**：东方财富网-数据中心-股东分析-股东持股明细-十大股东

**调用签名**：`ak.stock_gdfx_holding_detail_em(date: str='20230331', indicator: str='个人', symbol: str='新进')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20230331"；财报发布季度最后日 |
| `indicator` | str | indicator="个人"；股东类型；choice of {"个人", "基金", "QFII", "社保", "券商", "信托"} |
| `symbol` | str | symbol="新进"；持股变动；choice of {"新进", "增加", "不变", "减少"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东排名` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `报告期` | object | - |
| `期末持股-数量` | float64 | 注意单位：股 |
| `期末持股-数量变化` | float64 | 注意单位：股 |
| `期末持股-数量变化比例` | float64 | 注意单位：% |
| `期末持股-持股变动` | float64 | - |
| `期末持股-流通市值` | float64 | 注意单位：元 |
| `公告日` | object | - |
| `股东类型` | str | - |

**取数范围/限制**：单次返回指定参数的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:571](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L571)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_holding_statistics_em"></a>

#### `stock_gdfx_holding_statistics_em`

**功能**：东方财富网-数据中心-股东分析-股东持股统计-十大股东

**调用签名**：`ak.stock_gdfx_holding_statistics_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20210930"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `统计次数` | int64 | - |
| `公告日后涨幅统计-10个交易日-平均涨幅` | float64 | - |
| `公告日后涨幅统计-10个交易日-最大涨幅` | float64 | - |
| `公告日后涨幅统计-10个交易日-最小涨幅` | float64 | - |
| `公告日后涨幅统计-30个交易日-平均涨幅` | float64 | - |
| `公告日后涨幅统计-30个交易日-最大涨幅` | float64 | - |
| `公告日后涨幅统计-30个交易日-最小涨幅` | float64 | - |
| `公告日后涨幅统计-60个交易日-平均涨幅` | float64 | - |
| `公告日后涨幅统计-60个交易日-最大涨幅` | float64 | - |
| `公告日后涨幅统计-60个交易日-最小涨幅` | float64 | - |
| `持有个股` | str | - |

**取数范围/限制**：单次返回指定 date 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:118](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L118)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_holding_teamwork_em"></a>

#### `stock_gdfx_holding_teamwork_em`

**功能**：东方财富网-数据中心-股东分析-股东协同-十大股东

**调用签名**：`ak.stock_gdfx_holding_teamwork_em(symbol: str='社保')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="社保"; choice of {"全部", "个人", "基金", "QFII", "社保", "券商", "信托"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股东名称` | str | - |
| `股东类型` | str | - |
| `协同股东名称` | str | - |
| `协同股东类型` | str | - |
| `协同次数` | int64 | - |
| `个股详情` | str | - |

**取数范围/限制**：单次返回所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:927](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L927)；[官方登记的源站页面](https://data.eastmoney.com/gdfx/HoldingAnalyse.html)。

<a id="stock_gdfx_top_10_em"></a>

#### `stock_gdfx_top_10_em`

**功能**：东方财富网-个股-十大股东

**调用签名**：`ak.stock_gdfx_top_10_em(symbol: str='sh688686', date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="sh688686"；带市场标识的股票代码 |
| `date` | str | date="20210630"；财报发布季度最后日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `名次` | int64 | - |
| `股东名称` | str | - |
| `股份类型` | str | - |
| `持股数` | int64 | 注意单位：股 |
| `占总股本持股比例` | float64 | 注意单位：% |
| `增减` | str | 注意单位：股 |
| `变动比率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 date 的所有数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdfx_em.py:431](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdfx_em.py#L431)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/Index?type=web&code=SH688686#sdltgd-0)。

<a id="stock_ggcg_em"></a>

#### `stock_ggcg_em`

**功能**：东方财富网-数据中心-特色数据-高管持股

**调用签名**：`ak.stock_ggcg_em(symbol: str='全部')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="全部"; choice of {"全部", "股东增持", "股东减持"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `股东名称` | str | - |
| `持股变动信息-增减` | float64 | - |
| `持股变动信息-变动数量` | float64 | 注意单位：万股 |
| `持股变动信息-占总股本比例` | float64 | 注意单位：% |
| `持股变动信息-占流通股比例` | float64 | 注意单位：% |
| `变动后持股情况-持股总数` | float64 | 注意单位：万股 |
| `变动后持股情况-占总股本比例` | float64 | 注意单位：% |
| `变动后持股情况-持流通股数` | float64 | 注意单位：万股 |
| `变动后持股情况-占流通股比例` | float64 | 注意单位：% |
| `变动开始日` | object | - |
| `变动截止日` | object | - |
| `公告日` | object | - |

**取数范围/限制**：单次获取所有高管持股数据数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdzjc_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdzjc_em.py#L15)；[官方登记的源站页面](http://data.eastmoney.com/executive/gdzjc.html)。

<a id="stock_gpzy_distribute_statistics_bank_em"></a>

#### `stock_gpzy_distribute_statistics_bank_em`

**功能**：东方财富网-数据中心-特色数据-股权质押-质押机构分布统计-银行

**调用签名**：`ak.stock_gpzy_distribute_statistics_bank_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `质押机构` | str | - |
| `质押公司数量` | int64 | - |
| `质押笔数` | int64 | - |
| `质押数量` | float64 | 注意单位：股 |
| `未达预警线比例` | float64 | 注意单位：% |
| `达到预警线未达平仓线比例` | float64 | 注意单位：% |
| `达到平仓线比例` | float64 | 注意单位：% |

**取数范围/限制**：单次返回当前时点所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gpzy_em.py:368](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gpzy_em.py#L368)；[官方登记的源站页面](https://data.eastmoney.com/gpzy/distributeStatistics.aspx)。

<a id="stock_gpzy_distribute_statistics_company_em"></a>

#### `stock_gpzy_distribute_statistics_company_em`

**功能**：东方财富网-数据中心-特色数据-股权质押-质押机构分布统计-证券公司

**调用签名**：`ak.stock_gpzy_distribute_statistics_company_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `质押机构` | str | - |
| `质押公司数量` | int64 | - |
| `质押笔数` | int64 | - |
| `质押数量` | float64 | 注意单位：股 |
| `未达预警线比例` | float64 | 注意单位：% |
| `达到预警线未达平仓线比例` | float64 | 注意单位：% |
| `达到平仓线比例` | float64 | 注意单位：% |

**取数范围/限制**：单次返回当前时点所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gpzy_em.py:303](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gpzy_em.py#L303)；[官方登记的源站页面](https://data.eastmoney.com/gpzy/distributeStatistics.aspx)。

<a id="stock_gpzy_individual_pledge_ratio_detail_em"></a>

#### `stock_gpzy_individual_pledge_ratio_detail_em`

**功能**：东方财富网-数据中心-股权质押-个股

**调用签名**：`ak.stock_gpzy_individual_pledge_ratio_detail_em(symbol: str)`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="603132" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `股东名称` | str | - |
| `质押股份数量` | float64 | 注意单位：股 |
| `占所持股份比例` | float64 | 注意单位：% |
| `占总股本比例` | float64 | 注意单位：% |
| `质押机构` | str | - |
| `最新价` | float64 | 注意单位：元 |
| `质押日收盘价` | float64 | 注意单位：元 |
| `预估平仓线` | float64 | 注意单位：元 |
| `公告日期` | object | - |
| `质押开始日期` | object | - |
| `质押结束日期` | object | - |
| `状态` | str | - |

**取数范围/限制**：单次所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gpzy_em.py:291](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gpzy_em.py#L291)；[官方登记的源站页面](https://data.eastmoney.com/gpzy/detail/{symbol}.html)。

<a id="stock_gpzy_industry_data_em"></a>

#### `stock_gpzy_industry_data_em`

**功能**：东方财富网-数据中心-特色数据-股权质押-上市公司质押比例-行业数据

**调用签名**：`ak.stock_gpzy_industry_data_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `行业` | str | - |
| `平均质押比例` | float64 | 注意单位：% |
| `公司家数` | float64 | - |
| `质押总笔数` | float64 | - |
| `质押总股本` | float64 | - |
| `最新质押市值` | float64 | - |
| `统计时间` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gpzy_em.py:433](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gpzy_em.py#L433)；[官方登记的源站页面](https://data.eastmoney.com/gpzy/industryData.aspx)。

<a id="stock_gpzy_pledge_ratio_detail_em"></a>

#### `stock_gpzy_pledge_ratio_detail_em`

**功能**：东方财富网-数据中心-特色数据-股权质押-重要股东股权质押明细

**调用签名**：`ak.stock_gpzy_pledge_ratio_detail_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `股东名称` | str | - |
| `质押股份数量` | float64 | 注意单位：股 |
| `占所持股份比例` | float64 | 注意单位：% |
| `占总股本比例` | float64 | 注意单位：% |
| `质押机构` | str | - |
| `最新价` | float64 | 注意单位：元 |
| `质押日收盘价` | float64 | 注意单位：元 |
| `预估平仓线` | float64 | 注意单位：元 |
| `公告日期` | object | - |
| `质押开始日期` | object | - |
| `质押结束日期` | object | - |
| `状态` | str | - |

**取数范围/限制**：单次所有历史数据，由于数据量比较大需要等待一定时间

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gpzy_em.py:281](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gpzy_em.py#L281)；[官方登记的源站页面](https://data.eastmoney.com/gpzy/pledgeDetail.aspx)。

<a id="stock_gpzy_pledge_ratio_em"></a>

#### `stock_gpzy_pledge_ratio_em`

**功能**：东方财富网-数据中心-特色数据-股权质押-上市公司质押比例

**调用签名**：`ak.stock_gpzy_pledge_ratio_em(date: str='20240906')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20240906"；请访问 http://data.eastmoney.com/gpzy/pledgeRatio.aspx 查询具体交易日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `交易日期` | object | - |
| `所属行业` | str | - |
| `质押比例` | float64 | 注意单位：% |
| `质押股数` | float64 | 注意单位：万股 |
| `质押市值` | float64 | 注意单位：万元 |
| `质押笔数` | float64 | - |
| `无限售股质押数` | float64 | 注意单位：万股 |
| `限售股质押数` | float64 | 注意单位：万股 |
| `近一年涨跌幅` | float64 | 注意单位：% |
| `所属行业代码` | str | - |

**取数范围/限制**：单次返回指定交易日的所有历史数据；其中的交易日需要根据网站提供的为准；请访问 http://data.eastmoney.com/gpzy/pledgeRatio.aspx 查询具体交易日

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gpzy_em.py:90](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gpzy_em.py#L90)；[官方登记的源站页面](https://data.eastmoney.com/gpzy/pledgeRatio.aspx)。

<a id="stock_gpzy_profile_em"></a>

#### `stock_gpzy_profile_em`

**功能**：东方财富网-数据中心-特色数据-股权质押-股权质押市场概况

**调用签名**：`ak.stock_gpzy_profile_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `交易日期` | object | - |
| `A股质押总比例` | float64 | 注意单位：% |
| `质押公司数量` | float64 | - |
| `质押笔数` | float64 | 注意单位：笔 |
| `质押总股数` | float64 | 注意单位：股 |
| `质押总市值` | float64 | 注意单位：元 |
| `沪深300指数` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次所有历史数据，由于数据量比较大需要等待一定时间

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gpzy_em.py:21](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gpzy_em.py#L21)；[官方登记的源站页面](https://data.eastmoney.com/gpzy/marketProfile.aspx)。

<a id="stock_jgdy_detail_em"></a>

#### `stock_jgdy_detail_em`

**功能**：东方财富网-数据中心-特色数据-机构调研-机构调研详细

**调用签名**：`ak.stock_jgdy_detail_em(date: str='20261118')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20261118"；开始查询的时间，返回调研日期在此之后的数据；date 之后没有数据（如今天或未来的日期）时抛出 InvalidParameterError；日期越早数据量越大（一个月约 6 万条），建议只查询近期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `调研机构` | str | - |
| `机构类型` | str | - |
| `调研人员` | str | - |
| `接待方式` | str | - |
| `接待人员` | str | - |
| `接待地点` | str | - |
| `调研日期` | object | - |
| `公告日期` | object | - |

**补充说明**：总页数大于 2000（约 10 万条）时抛出 InvalidParameterError；大于 40 页时自动按调研日期逐天查询，最新发布建议只查询最近一个月。

**取数范围/限制**：单次返回 date 以来的所有数据，每页 50 条逐页获取，总页数超过 2000 页（约 10 万条，相当于约两个月以上的数据）时不再请求，直接抛出 InvalidParameterError；date 距今越久耗时越长；超过 40 页（约一周多的数据）时自动改为按调研日期逐天查询，以避开上游对靠后页码的拒绝

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_jgdy_em.py:164](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_jgdy_em.py#L164)；[官方登记的源站页面](http://data.eastmoney.com/jgdy/xx.html)。

<a id="stock_jgdy_tj_em"></a>

#### `stock_jgdy_tj_em`

**功能**：东方财富网-数据中心-特色数据-机构调研-机构调研统计

**调用签名**：`ak.stock_jgdy_tj_em(date: str='20261101')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20261101"；开始查询的时间，返回公告日期在此之后的数据；date 之后没有数据（如今天或未来的日期）时抛出 InvalidParameterError |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `接待机构数量` | int64 | - |
| `接待方式` | str | - |
| `接待人员` | str | - |
| `接待地点` | str | - |
| `接待日期` | object | - |
| `公告日期` | object | - |

**取数范围/限制**：单次返回 date 之后公告的所有数据；上游只保留最近一年的数据（约 2 万条，每页 500 条，共 40 多页），date 早于一年前时返回的就是这一年的全部数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_jgdy_em.py:70](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_jgdy_em.py#L70)；[官方登记的源站页面](http://data.eastmoney.com/jgdy/tj.html)。

<a id="stock_report_fund_hold"></a>

#### `stock_report_fund_hold`

**功能**：东方财富网-数据中心-主力数据-基金持仓，返回指定财报期的股票代码、股票简称和持仓变动等数据

**调用签名**：`ak.stock_report_fund_hold(symbol: str='基金持仓', date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="基金持仓"; choice of {"基金持仓", "QFII持仓", "社保持仓", "券商持仓", "保险持仓", "信托持仓"} |
| `date` | str | date="20200630"；财报发布日期，xxxx-03-31, xxxx-06-30, xxxx-09-30, xxxx-12-31 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `持有基金家数` | int64 | 注意单位：家 |
| `持股总数` | int64 | 注意单位：股 |
| `持股市值` | float64 | 注意单位：元 |
| `持股变化` | str | - |
| `持股变动数值` | int64 | 注意单位：股 |
| `持股变动比例` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 date 的所有历史数据

**源码调用链内的东方财富服务域名**：`data.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_fund_hold.py:36](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_fund_hold.py#L36)；[官方登记的源站页面](http://data.eastmoney.com/zlsj/2020-06-30-1-2.html)。

<a id="stock_report_fund_hold_detail"></a>

#### `stock_report_fund_hold_detail`

**功能**：东方财富网-数据中心-主力数据-基金持仓-基金持仓明细表

**调用签名**：`ak.stock_report_fund_hold_detail(symbol: str='008286', date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="005827"；基金代码 |
| `date` | str | date="20200630"；财报发布日期，xxxx-03-31, xxxx-06-30, xxxx-09-30, xxxx-12-31 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `持股数` | int64 | 注意单位：股 |
| `持股市值` | float64 | 注意单位：元 |
| `占总股本比例` | float64 | 注意单位：% |
| `占流通股本比例` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 和 date 的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_fund_hold.py:110](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_fund_hold.py#L110)；[官方登记的源站页面](http://data.eastmoney.com/zlsj/ccjj/2020-12-31-008286.html)。

<a id="stock_yzxdr_em"></a>

#### `stock_yzxdr_em`

**功能**：东方财富网-数据中心-特色数据-一致行动人

**调用签名**：`ak.stock_yzxdr_em(date: str='20240930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20200930"；每年的季度末时间点 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `一致行动人` | str | - |
| `股东排名` | str | - |
| `持股数量` | int64 | - |
| `持股比例` | float64 | - |
| `持股数量变动` | float64 | 注意单位：% |
| `行业` | str | - |
| `公告日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_yzxdr_em.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_yzxdr_em.py#L16)；[官方登记的源站页面](http://data.eastmoney.com/yzxdr/)。

<a id="stock_zh_a_gdhs"></a>

#### `stock_zh_a_gdhs`

**功能**：东方财富网-数据中心-特色数据-股东户数数据

**调用签名**：`ak.stock_zh_a_gdhs(symbol: str='20230930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="20230930"; choice of {"最新"，每个季度末}，其中 每个季度末需要写成 `20230930` 格式 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：元 |
| `涨跌幅` | float64 | 注意单位：% |
| `股东户数-本次` | int64 | - |
| `股东户数-上次` | int64 | - |
| `股东户数-增减` | int64 | - |
| `股东户数-增减比例` | float64 | 注意单位：% |
| `区间涨跌幅` | float64 | 注意单位：% |
| `股东户数统计截止日-本次` | object | - |
| `股东户数统计截止日-上次` | object | - |
| `户均持股市值` | float64 | - |
| `户均持股数量` | float64 | - |
| `总市值` | float64 | - |
| `总股本` | float64 | - |
| `公告日期` | object | - |

**取数范围/限制**：单次获取返回所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdhs.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdhs.py#L15)；[官方登记的源站页面](http://data.eastmoney.com/gdhs/)。

<a id="stock_zh_a_gdhs_detail_em"></a>

#### `stock_zh_a_gdhs_detail_em`

**功能**：东方财富网-数据中心-特色数据-股东户数详情

**调用签名**：`ak.stock_zh_a_gdhs_detail_em(symbol: str='000001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；股票代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `股东户数统计截止日` | object | - |
| `区间涨跌幅` | float64 | 注意单位：% |
| `股东户数-本次` | int64 | - |
| `股东户数-上次` | int64 | - |
| `股东户数-增减` | int64 | - |
| `股东户数-增减比例` | float64 | 注意单位：% |
| `户均持股市值` | float64 | - |
| `户均持股数量` | float64 | - |
| `总市值` | float64 | - |
| `总股本` | int64 | - |
| `股本变动` | int64 | - |
| `股本变动原因` | str | - |
| `股东户数公告日期` | object | - |
| `代码` | str | - |
| `名称` | object | - |

**取数范围/限制**：单次获取指定 symbol 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/holder/stock_gdhs.py:130](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/holder/stock_gdhs.py#L130)；[官方登记的源站页面](https://data.eastmoney.com/gdhs/detail/000002.html)。

### 股票-行情数据

<a id="stock_bid_ask_em"></a>

#### `stock_bid_ask_em`

**功能**：单只股票五档买卖盘口及最新价、均价、涨跌、成交、换手等报价指标

**调用签名**：`ak.stock_bid_ask_em(symbol: str='000001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；股票代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `item` | str | - |
| `value` | float64 | - |

**`item` 项目**：`sell_5`、`sell_5_vol`、`sell_4`、`sell_4_vol`、`sell_3`、`sell_3_vol`、`sell_2`、`sell_2_vol`、`sell_1`、`sell_1_vol`、`buy_1`、`buy_1_vol`、`buy_2`、`buy_2_vol`、`buy_3`、`buy_3_vol`、`buy_4`、`buy_4_vol`、`buy_5`、`buy_5_vol`、`最新`、`均价`、`涨幅`、`涨跌`、`总手`、`金额`、`换手`、`量比`、`最高`、`最低`、`今开`、`昨收`、`涨停`、`跌停`、`外盘`、`内盘`。

**补充说明**：盘口是买一至买五、卖一至卖五，不是逐笔委托队列；源码把各档挂单量乘以 100。

**取数范围/限制**：单次返回指定股票的行情报价数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_ask_bid_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_ask_bid_em.py#L14)；[官方登记的源站页面](https://quote.eastmoney.com/sz000001.html)。

<a id="stock_bj_a_spot_em"></a>

#### `stock_bj_a_spot_em`

**功能**：东方财富网-京 A 股-实时行情数据

**调用签名**：`ak.stock_bj_a_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有京 A 股上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`82.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:340](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L340)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#bj_a_board)。

<a id="stock_cy_a_spot_em"></a>

#### `stock_cy_a_spot_em`

**功能**：东方财富网-创业板-实时行情

**调用签名**：`ak.stock_cy_a_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有创业板的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`7.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:561](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L561)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#gem_board)。

<a id="stock_hk_company_profile_em"></a>

#### `stock_hk_company_profile_em`

**功能**：东方财富-港股-公司资料

**调用签名**：`ak.stock_hk_company_profile_em(symbol: str='03900')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="03900" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `公司名称` | str | - |
| `英文名称` | str | - |
| `注册地` | str | - |
| `注册地址` | str | - |
| `公司成立日期` | str | - |
| `所属行业` | str | - |
| `董事长` | str | - |
| `公司秘书` | str | - |
| `员工人数` | int64 | - |
| `办公地址` | str | - |
| `公司网址` | str | - |
| `E-MAIL` | str | - |
| `年结日` | str | - |
| `联系电话` | str | - |
| `核数师` | str | - |
| `传真` | str | - |
| `公司介绍` | str | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_profile_em.py:80](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_profile_em.py#L80)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/CompanyProfile)。

<a id="stock_hk_dividend_payout_em"></a>

#### `stock_hk_dividend_payout_em`

**功能**：东方财富-港股-核心必读-分红派息

**调用签名**：`ak.stock_hk_dividend_payout_em(symbol: str='03900')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="03900" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `最新公告日期` | object | - |
| `财政年度` | str | - |
| `分红方案` | str | - |
| `分配类型` | str | - |
| `除净日` | object | - |
| `截至过户日` | str | - |
| `发放日` | object | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_profile_em.py:238](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_profile_em.py#L238)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/CoreReading)。

<a id="stock_hk_famous_spot_em"></a>

#### `stock_hk_famous_spot_em`

**功能**：东方财富网-行情中心-港股市场-知名港股实时行情数据

**调用签名**：`ak.stock_hk_famous_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：港元 |
| `涨跌额` | float64 | 注意单位：港元 |
| `涨跌幅` | float64 | 注意单位：% |
| `今开` | float64 | 注意单位：港元 |
| `最高` | float64 | 注意单位：港元 |
| `最低` | float64 | 注意单位：港元 |
| `昨收` | float64 | 注意单位：港元 |
| `成交量` | float64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：港元 |

**取数范围/限制**：单次返回全部行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`69.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hk_famous.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hk_famous.py#L14)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#hk_wellknown)。

<a id="stock_hk_financial_indicator_em"></a>

#### `stock_hk_financial_indicator_em`

**功能**：东方财富-港股-核心必读-最新指标

**调用签名**：`ak.stock_hk_financial_indicator_em(symbol: str='03900')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="03900" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基本每股收益(元)` | str | - |
| `每股净资产(元)` | str | - |
| `法定股本(股)` | str | - |
| `每手股` | str | - |
| `每股股息TTM(港元)` | object | - |
| `派息比率(%)` | object | - |
| `已发行股本(股)` | str | - |
| `已发行股本-H股(股)` | int64 | - |
| `每股经营现金流(元)` | str | - |
| `股息率TTM(%)` | object | - |
| `总市值(港元)` | str | - |
| `港股市值(港元)` | str | - |
| `营业总收入` | int64 | - |
| `营业总收入滚动环比增长(%)` | float64 | - |
| `销售净利率(%)` | float64 | - |
| `净利润` | int64 | - |
| `净利润滚动环比增长(%)` | float64 | - |
| `股东权益回报率(%)` | float64 | - |
| `市盈率` | float64 | - |
| `市净率` | float64 | - |
| `总资产回报率(%)` | float64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_profile_em.py:154](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_profile_em.py#L154)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/CoreReading)。

<a id="stock_hk_growth_comparison_em"></a>

#### `stock_hk_growth_comparison_em`

**功能**：东方财富-港股-行业对比-成长性对比

**调用签名**：`ak.stock_hk_growth_comparison_em(symbol: str='03900')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="03900" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `基本每股收益同比增长率` | float64 | - |
| `基本每股收益同比增长率排名` | int64 | - |
| `营业收入同比增长率` | float64 | - |
| `营业收入同比增长率排名` | int64 | - |
| `营业利润率同比增长率` | float64 | - |
| `营业利润率同比增长率排名` | int64 | - |
| `基本每股收总资产同比增长率益同比增长率` | float64 | - |
| `总资产同比增长率排名` | int64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hk_comparison_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hk_comparison_em.py#L14)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/IndustryComparison)。

<a id="stock_hk_hist_em"></a>

#### `stock_hk_hist_em`

**功能**：港股-历史行情数据，可以选择返回复权后数据，更新频率为日频

**调用签名**：`ak.stock_hk_hist_em(symbol: str='00593', period: str='daily', start_date: str='19700101', end_date: str='22220101', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="00593"；港股代码，可以通过 **ak.stock_hk_spot_em()** 函数返回所有港股代码 |
| `period` | str | period='daily'; choice of {'daily', 'weekly', 'monthly'} |
| `start_date` | str | start_date="19700101"；开始日期 |
| `end_date` | str | end_date="22220101"；结束日期 |
| `adjust` | str | adjust="": 返回未复权的数据，默认；qfq: 返回前复权数据；hfq: 返回后复权数据； |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `开盘` | float64 | 注意单位：港元 |
| `收盘` | float64 | 注意单位：港元 |
| `最高` | float64 | 注意单位：港元 |
| `最低` | float64 | 注意单位：港元 |
| `成交量` | int64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：港元 |
| `振幅` | float64 | 注意单位：% |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | 注意单位：港元 |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定上市公司的历史行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`33.push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1392](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1392)；[官方登记的源站页面](https://quote.eastmoney.com/hk/08367.html)。

<a id="stock_hk_hist_min_em"></a>

#### `stock_hk_hist_min_em`

**功能**：东方财富网-行情首页-港股-每日分时行情

**调用签名**：`ak.stock_hk_hist_min_em(symbol: str='01611', period: str='1', adjust: str='', start_date: str='1979-09-01 09:32:00', end_date: str='2222-01-01 09:32:00')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="01611"；港股代码可以通过 **ak.stock_hk_spot_em()** 函数返回所有的 pandas.DataFrame 里面的 `代码` 字段获取 |
| `period` | str | period='5'; choice of {'1', '5', '15', '30', '60'}；其中 1 分钟数据返回近 5 个交易日数据且不复权 |
| `adjust` | str | adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权，'qfq': 前复权，'hfq': 后复权，其中 1 分钟数据返回近 5 个交易日数据且不复权 |
| `start_date` | str | start_date="1979-09-01 09:32:00"；日期时间；默认返回所有数据 |
| `end_date` | str | end_date="2222-01-01 09:32:00"；日期时间；默认返回所有数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | 注意单位：港元 |
| `收盘` | float64 | 注意单位：港元 |
| `最高` | float64 | 注意单位：港元 |
| `最低` | float64 | 注意单位：港元 |
| `成交量` | float64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：港元 |
| `最新价` | float64 | 注意单位：港元 |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | 注意单位：港元 |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定上市公司最近 5 个交易日分钟数据，注意港股有延时

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1464](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1464)；[官方登记的源站页面](http://quote.eastmoney.com/hk/00948.html)。

<a id="stock_hk_main_board_spot_em"></a>

#### `stock_hk_main_board_spot_em`

**功能**：港股主板的实时行情数据；该数据有 15 分钟延时

**调用签名**：`ak.stock_hk_main_board_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：港元 |
| `涨跌额` | float64 | 注意单位：港元 |
| `涨跌幅` | float64 | 注意单位：% |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |
| `成交量` | float64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：港元 |

**取数范围/限制**：单次返回港股主板的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`81.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1307](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1307)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#hk_mainboard)。

<a id="stock_hk_scale_comparison_em"></a>

#### `stock_hk_scale_comparison_em`

**功能**：东方财富-港股-行业对比-规模对比

**调用签名**：`ak.stock_hk_scale_comparison_em(symbol: str='03900')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="03900" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `总市值` | float64 | - |
| `总市值排名` | int64 | - |
| `流通市值` | float64 | - |
| `流通市值排名` | int64 | - |
| `营业总收入` | int64 | - |
| `营业总收入排名` | int64 | - |
| `净利润` | int64 | - |
| `净利润排名` | int64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hk_comparison_em.py:119](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hk_comparison_em.py#L119)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/IndustryComparison)。

<a id="stock_hk_security_profile_em"></a>

#### `stock_hk_security_profile_em`

**功能**：东方财富-港股-证券资料

**调用签名**：`ak.stock_hk_security_profile_em(symbol: str='03900')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="03900" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `证券代码` | str | - |
| `证券简称` | str | - |
| `上市日期` | str | - |
| `证券类型` | str | - |
| `发行价` | float64 | - |
| `发行量(股)` | int64 | - |
| `每手股数` | int64 | - |
| `每股面值` | str | - |
| `交易所` | str | - |
| `板块` | str | - |
| `年结日` | str | - |
| `ISIN（国际证券识别编码）` | str | - |
| `是否沪港通标的` | str | - |
| `是否深港通标的` | str | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_profile_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_profile_em.py#L14)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/CompanyProfile)。

<a id="stock_hk_spot_em"></a>

#### `stock_hk_spot_em`

**功能**：所有港股的实时行情数据；该数据有 15 分钟延时

**调用签名**：`ak.stock_hk_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：港元 |
| `涨跌额` | float64 | 注意单位：港元 |
| `涨跌幅` | float64 | 注意单位：% |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |
| `成交量` | float64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：港元 |

**取数范围/限制**：单次返回最近交易日的所有港股的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`72.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1222](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1222)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#hk_stocks)。

<a id="stock_hk_valuation_comparison_em"></a>

#### `stock_hk_valuation_comparison_em`

**功能**：东方财富-港股-行业对比-估值对比

**调用签名**：`ak.stock_hk_valuation_comparison_em(symbol: str='03900')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="03900" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `市盈率-TTM` | float64 | - |
| `市盈率-TTM排名` | int64 | - |
| `市盈率-LYR` | float64 | - |
| `市盈率-LYR排名` | int64 | - |
| `市净率-MRQ` | float64 | - |
| `市净率-MRQ排名` | int64 | - |
| `市净率-LYR` | float64 | - |
| `市净率-LYR排名` | int64 | - |
| `市销率-TTM` | float64 | - |
| `市销率-TTM排名` | int64 | - |
| `市销率-LYR` | float64 | - |
| `市销率-LYR排名` | int64 | - |
| `市现率-TTM` | float64 | - |
| `市现率-TTM排名` | int64 | - |
| `市现率-LYR` | float64 | - |
| `市现率-LYR排名` | int64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hk_comparison_em.py:62](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hk_comparison_em.py#L62)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/pages/home/index.html?code=03900&type=web&color=w#/IndustryComparison)。

<a id="stock_hsgt_sh_hk_spot_em"></a>

#### `stock_hsgt_sh_hk_spot_em`

**功能**：东方财富网-行情中心-沪深港通-港股通（沪>港）-股票；按股票代码排序

**调用签名**：`ak.stock_hsgt_sh_hk_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：HKD |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |
| `成交量` | float64 | 注意单位：亿股 |
| `成交额` | float64 | 注意单位：亿港元 |

**取数范围/限制**：单次获取所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hsgt_spot_em.py:75](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hsgt_spot_em.py#L75)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#hk_sh_stocks)。

<a id="stock_individual_info_em"></a>

#### `stock_individual_info_em`

**功能**：单只股票的代码、简称、行业、股本、市值、上市时间和最新价

**调用签名**：`ak.stock_individual_info_em(symbol: str='603777')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="603777"；股票代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `item` | str | - |
| `value` | str | - |

**`item` 项目**：`股票代码`、`股票简称`、`总股本`、`流通股`、`行业`、`总市值`、`流通市值`、`上市时间`、`最新`。

**补充说明**：item/value 为纵向指标表；value 实际可能含数字和文字，不应仅凭文档中的 str 假定全部为字符串。

**取数范围/限制**：单次返回指定 symbol 的个股信息

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_info_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_info_em.py#L14)；[官方登记的源站页面](http://quote.eastmoney.com/concept/sh603777.html?from=classic)。

<a id="stock_intraday_em"></a>

#### `stock_intraday_em`

**功能**：东方财富-分时数据

**调用签名**：`ak.stock_intraday_em(symbol: str='000001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；股票代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `成交价` | float64 | - |
| `手数` | int64 | - |
| `买卖盘性质` | str | - |

**取数范围/限制**：单次返回指定股票最近一个交易日的分时数据，包含盘前数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`70.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_intraday_em.py:30](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_intraday_em.py#L30)；[官方登记的源站页面](https://quote.eastmoney.com/f1.html?newcode=0.000001)。

<a id="stock_kc_a_spot_em"></a>

#### `stock_kc_a_spot_em`

**功能**：东方财富网-科创板-实时行情

**调用签名**：`ak.stock_kc_a_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有科创板的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`7.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:670](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L670)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#kcb_board)。

<a id="stock_new_a_spot_em"></a>

#### `stock_new_a_spot_em`

**功能**：东方财富网-新股-实时行情数据

**调用签名**：`ak.stock_new_a_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `上市时间` | str | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有新股上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`82.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:448](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L448)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#newshares)。

<a id="stock_sh_a_spot_em"></a>

#### `stock_sh_a_spot_em`

**功能**：东方财富网-沪 A 股-实时行情数据

**调用签名**：`ak.stock_sh_a_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有沪 A 股上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`82.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:124](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L124)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#sh_a_board)。

<a id="stock_sz_a_spot_em"></a>

#### `stock_sz_a_spot_em`

**功能**：东方财富网-深 A 股-实时行情数据

**调用签名**：`ak.stock_sz_a_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有深 A 股上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`82.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:232](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L232)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#sz_a_board)。

<a id="stock_us_famous_spot_em"></a>

#### `stock_us_famous_spot_em`

**功能**：美股-知名美股的实时行情数据

**调用签名**：`ak.stock_us_famous_spot_em(symbol: str='科技类')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="科技类"; choice of {'科技类', '金融类', '医药食品类', '媒体类', '汽车能源类', '制造零售类'} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：美元 |
| `涨跌额` | float64 | 注意单位：美元 |
| `涨跌幅` | float64 | 注意单位：% |
| `开盘价` | float64 | 注意单位：美元 |
| `最高价` | float64 | 注意单位：美元 |
| `最低价` | float64 | 注意单位：美元 |
| `昨收价` | float64 | 注意单位：美元 |
| `总市值` | float64 | 注意单位：美元 |
| `市盈率` | float64 | - |
| `代码` | str | 注意：用来获取历史数据的代码 |

**取数范围/限制**：单次返回指定 symbol 的行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`69.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_us_famous.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_us_famous.py#L14)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#us_wellknown)。

<a id="stock_us_hist_em"></a>

#### `stock_us_hist_em`

**功能**：东方财富网-行情-美股-每日行情

**调用签名**：`ak.stock_us_hist_em(symbol: str='105.MSFT', period: str='daily', start_date: str='19700101', end_date: str='22220101', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | 美股代码，可以通过 **ak.stock_us_spot_em()** 函数返回所有的 pandas.DataFrame 里面的 `代码` 字段获取 |
| `period` | str | period='daily'; choice of {'daily', 'weekly', 'monthly'} |
| `start_date` | str | start_date="20210101" |
| `end_date` | str | end_date="20210601" |
| `adjust` | str | 默认 adjust=""，则返回未复权的数据；adjust="qfq" 则返回前复权的数据，adjust="hfq" 则返回后复权的数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `开盘` | float64 | 注意单位：美元 |
| `收盘` | float64 | 注意单位：美元 |
| `最高` | float64 | 注意单位：美元 |
| `最低` | float64 | 注意单位：美元 |
| `成交量` | int32 | 注意单位：股 |
| `成交额` | float64 | 注意单位：美元 |
| `振幅` | float64 | 注意单位：% |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | 注意单位：美元 |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定上市公司的指定 adjust 后的所有历史行情数据；注意其中复权参数是否生效！

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`63.push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1685](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1685)；[官方登记的源站页面](https://quote.eastmoney.com/us/ENTX.html#fullScreenChart)。

<a id="stock_us_hist_min_em"></a>

#### `stock_us_hist_min_em`

**功能**：东方财富网-行情首页-美股-每日分时行情

**调用签名**：`ak.stock_us_hist_min_em(symbol: str='105.ATER', start_date: str='1979-09-01 09:32:00', end_date: str='2222-01-01 09:32:00')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="105.ATER"；美股代码可以通过 **ak.stock_us_spot_em()** 函数返回所有的 pandas.DataFrame 里面的 `代码` 字段获取 |
| `start_date` | str | start_date="1979-09-01 09:32:00"；日期时间；默认返回所有数据 |
| `end_date` | str | end_date="2222-01-01 09:32:00"；日期时间；默认返回所有数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | 注意单位：美元 |
| `收盘` | float64 | 注意单位：美元 |
| `最高` | float64 | 注意单位：美元 |
| `最低` | float64 | 注意单位：美元 |
| `成交量` | float64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：美元 |
| `最新价` | float64 | 注意单位：美元 |

**取数范围/限制**：单次返回指定上市公司最近 5 个交易日分钟数据，注意美股数据更新有延时

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1755](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1755)；[官方登记的源站页面](https://quote.eastmoney.com/us/ATER.html)。

<a id="stock_us_pink_spot_em"></a>

#### `stock_us_pink_spot_em`

**功能**：美股粉单市场的实时行情数据

**调用签名**：`ak.stock_us_pink_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：美元 |
| `涨跌额` | float64 | 注意单位：美元 |
| `涨跌幅` | float64 | 注意单位：% |
| `开盘价` | float64 | 注意单位：美元 |
| `最高价` | float64 | 注意单位：美元 |
| `最低价` | float64 | 注意单位：美元 |
| `昨收价` | float64 | 注意单位：美元 |
| `总市值` | float64 | 注意单位：美元 |
| `市盈率` | float64 | - |
| `代码` | str | 注意：用来获取历史数据的代码 |

**取数范围/限制**：单次返回指定所有粉单市场的行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`23.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_us_pink.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_us_pink.py#L15)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#us_pinksheet)。

<a id="stock_us_spot_em"></a>

#### `stock_us_spot_em`

**功能**：东方财富网-美股-实时行情

**调用签名**：`ak.stock_us_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：美元 |
| `涨跌额` | float64 | 注意单位：美元 |
| `涨跌幅` | float64 | 注意单位：% |
| `开盘价` | float64 | 注意单位：美元 |
| `最高价` | float64 | 注意单位：美元 |
| `最低价` | float64 | 注意单位：美元 |
| `昨收价` | float64 | 注意单位：美元 |
| `总市值` | float64 | 注意单位：美元 |
| `市盈率` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | 注意单位：美元 |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |
| `代码` | str | 注意：用来获取历史数据的代码 |

**取数范围/限制**：单次返回美股所有上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`72.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1590](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1590)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#us_stocks)。

<a id="stock_zh_a_hist_em"></a>

#### `stock_zh_a_hist_em`

**功能**：东方财富-沪深京 A 股日频率数据；历史行情数据按日频率更新，当日收盘价请在收盘后获取

**调用签名**：`ak.stock_zh_a_hist_em(symbol: str='000001', period: str='daily', start_date: str='19700101', end_date: str='20500101', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='603777'；股票代码可以在 **ak.stock_zh_a_spot_em()** 中获取 |
| `period` | str | period='daily'; choice of {'daily', 'weekly', 'monthly'} |
| `start_date` | str | start_date='20210301'；开始查询的日期 |
| `end_date` | str | end_date='20210616'；结束查询的日期 |
| `adjust` | str | 默认返回不复权的数据；qfq: 返回前复权后的数据；hfq: 返回后复权后的数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 交易日 |
| `股票代码` | str | 不带市场标识的股票代码 |
| `开盘` | float64 | 开盘价 |
| `收盘` | float64 | 收盘价 |
| `最高` | float64 | 最高价 |
| `最低` | float64 | 最低价 |
| `成交量` | int64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | 注意单位：元 |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定沪深京 A 股上市公司、指定周期和指定日期间的历史行情日频率数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:952](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L952)；[官方登记的源站页面](https://quote.eastmoney.com/concept/sh603777.html?from=classic(示例))。

<a id="stock_zh_a_hist_min_em"></a>

#### `stock_zh_a_hist_min_em`

**功能**：东方财富网-行情首页-沪深京 A 股-每日分时行情；该接口只能获取近期的分时数据，注意时间周期的设置

**调用签名**：`ak.stock_zh_a_hist_min_em(symbol: str='000001', start_date: str='1979-09-01 09:32:00', end_date: str='2222-01-01 09:32:00', period: str='5', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='000300'；股票代码 |
| `start_date` | str | start_date="1979-09-01 09:32:00"；日期时间；默认返回所有数据 |
| `end_date` | str | end_date="2222-01-01 09:32:00"；日期时间；默认返回所有数据 |
| `period` | str | period='5'; choice of {'1', '5', '15', '30', '60'}；其中 1 分钟数据返回近 5 个交易日数据且不复权 |
| `adjust` | str | adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权，'qfq': 前复权，'hfq': 后复权，其中 1 分钟数据返回近 5 个交易日数据且不复权 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | - |
| `均价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定股票、频率、复权调整和时间区间的分时数据，其中 1 分钟数据只返回近 5 个交易日数据且不复权

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1039](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1039)；[官方登记的源站页面](https://quote.eastmoney.com/concept/sh603777.html)。

<a id="stock_zh_a_hist_pre_min_em"></a>

#### `stock_zh_a_hist_pre_min_em`

**功能**：东方财富-股票行情-盘前数据

**调用签名**：`ak.stock_zh_a_hist_pre_min_em(symbol: str='000001', start_time: str='09:00:00', end_time: str='15:50:00')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；股票代码 |
| `start_time` | str | start_time="09:00:00"；时间；默认返回所有数据 |
| `end_time` | str | end_time="15:40:00"；时间；默认返回所有数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | - |
| `最新价` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 的最近一个交易日的股票分钟数据，包含盘前分钟数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:1167](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L1167)；[官方登记的源站页面](https://quote.eastmoney.com/concept/sh603777.html)。

<a id="stock_zh_a_new_em"></a>

#### `stock_zh_a_new_em`

**功能**：东方财富网-行情中心-沪深个股-新股

**调用签名**：`ak.stock_zh_a_new_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |

**取数范围/限制**：单次返回当前交易日新股板块的所有股票的行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`40.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_a_special.py:110](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_a_special.py#L110)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#newshares)。

<a id="stock_zh_a_spot_em"></a>

#### `stock_zh_a_spot_em`

**功能**：东方财富网-沪深京 A 股-实时行情数据

**调用签名**：`ak.stock_zh_a_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有沪深京 A 股上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`82.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L15)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#hs_a_board)。

<a id="stock_zh_a_st_em"></a>

#### `stock_zh_a_st_em`

**功能**：东方财富网-行情中心-沪深个股-风险警示板

**调用签名**：`ak.stock_zh_a_st_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |

**取数范围/限制**：单次返回当前交易日风险警示板的所有股票的行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`40.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_a_special.py:20](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_a_special.py#L20)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#st_board)。

<a id="stock_zh_a_stop_em"></a>

#### `stock_zh_a_stop_em`

**功能**：东方财富网-行情中心-沪深个股-两网及退市

**调用签名**：`ak.stock_zh_a_stop_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |

**取数范围/限制**：单次返回当前交易日两网及退市的所有股票的行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`40.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_a_special.py:200](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_a_special.py#L200)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#staq_net_board)。

<a id="stock_zh_ab_comparison_em"></a>

#### `stock_zh_ab_comparison_em`

**功能**：东方财富网-行情中心-沪深京个股-AB股比价-全部AB股比价

**调用签名**：`ak.stock_zh_ab_comparison_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `B股代码` | str | - |
| `B股名称` | str | - |
| `最新价B` | float64 | - |
| `涨跌幅B` | float64 | - |
| `A股代码` | str | - |
| `A股名称` | str | - |
| `最新价A` | float64 | - |
| `涨跌幅A` | float64 | - |
| `比价` | float64 | - |

**取数范围/限制**：单次返回全部 AB 股比价的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:779](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L779)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#ab_comparison)。

<a id="stock_zh_ah_spot_em"></a>

#### `stock_zh_ah_spot_em`

**功能**：东方财富网-行情中心-沪深港通-AH股比价-实时行情，延迟 15 分钟更新

**调用签名**：`ak.stock_zh_ah_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `名称` | object | - |
| `H股代码` | str | - |
| `最新价-HKD` | float64 | 注意单位：HKD |
| `H股-涨跌幅` | float64 | 注意单位：% |
| `A股代码` | str | - |
| `最新价-RMB` | float64 | 注意单位：RMB |
| `A股-涨跌幅` | float64 | 注意单位：% |
| `比价` | float64 | - |
| `溢价` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有 A+H 上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hsgt_spot_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hsgt_spot_em.py#L14)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#ah_comparison)。

<a id="stock_zh_b_spot_em"></a>

#### `stock_zh_b_spot_em`

**功能**：沪深 B 股实时行情

**调用签名**：`ak.stock_zh_b_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `市盈率-动态` | float64 | - |
| `市净率` | float64 | - |
| `总市值` | float64 | 注意单位：元 |
| `流通市值` | float64 | 注意单位：元 |
| `涨速` | float64 | - |
| `5分钟涨跌` | float64 | 注意单位：% |
| `60日涨跌幅` | float64 | 注意单位：% |
| `年初至今涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有 B 股上市公司的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`28.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_hist_em.py:844](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_hist_em.py#L844)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#hs_b_board)。

<a id="stock_zh_dupont_comparison_em"></a>

#### `stock_zh_dupont_comparison_em`

**功能**：东方财富-行情中心-同行比较-杜邦分析比较

**调用签名**：`ak.stock_zh_dupont_comparison_em(symbol: str='SZ000895')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000895" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `ROE-3年平均` | float64 | - |
| `ROE-22A` | float64 | - |
| `ROE-23A` | float64 | - |
| `ROE-24A` | float64 | - |
| `净利率-3年平均` | float64 | - |
| `净利率-22A` | float64 | - |
| `净利率-23A` | float64 | - |
| `净利率-24A` | float64 | - |
| `总资产周转率-3年平均` | float64 | - |
| `总资产周转率-22A` | float64 | - |
| `总资产周转率-23A` | float64 | - |
| `总资产周转率-24A` | float64 | - |
| `权益乘数-3年平均` | float64 | - |
| `权益乘数-22A` | float64 | - |
| `权益乘数-23A` | float64 | - |
| `权益乘数-24A` | float64 | - |
| `ROE-3年平均排名` | float64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_comparison_em.py:163](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_comparison_em.py#L163)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=000895&color=b#/thbj/dbfxbj)。

<a id="stock_zh_growth_comparison_em"></a>

#### `stock_zh_growth_comparison_em`

**功能**：东方财富-行情中心-同行比较-成长性比较

**调用签名**：`ak.stock_zh_growth_comparison_em(symbol: str='SZ000895')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000895" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `基本每股收益增长率-3年复合` | float64 | - |
| `基本每股收益增长率-24A` | float64 | - |
| `基本每股收益增长率-TTM` | float64 | - |
| `基本每股收益增长率-25E` | float64 | - |
| `基本每股收益增长率-26E` | float64 | - |
| `基本每股收益增长率-27E` | float64 | - |
| `营业收入增长率-3年复合` | float64 | - |
| `营业收入增长率-24A` | float64 | - |
| `营业收入增长率-TTM` | float64 | - |
| `营业收入增长率-25E` | float64 | - |
| `营业收入增长率-26E` | float64 | - |
| `营业收入增长率-27E` | float64 | - |
| `净利润增长率-3年复合` | float64 | - |
| `净利润增长率-24A` | float64 | - |
| `净利润增长率-TTM` | float64 | - |
| `净利润增长率-25E` | float64 | - |
| `净利润增长率-26E` | float64 | - |
| `净利润增长率-27E` | float64 | - |
| `基本每股收益增长率-3年复合排名` | float64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_comparison_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_comparison_em.py#L14)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=000895&color=b#/thbj/czxbj)。

<a id="stock_zh_kcb_report_em"></a>

#### `stock_zh_kcb_report_em`

**功能**：东方财富-科创板报告数据

**调用签名**：`ak.stock_zh_kcb_report_em(start_page: int=1, end_page: int=100)`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_page` | int | start_page=1；始获取的页码 |
| `end_page` | int | end_page=100；结束获取的页码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `公告标题` | str | - |
| `公告类型` | str | - |
| `公告日期` | object | - |
| `公告代码` | str | 本代码可以用来获取公告详情：http://data.eastmoney.com/notices/detail/688595/{替换到此处}.html |

**取数范围/限制**：单次返回所有科创板上市公司的报告数据

**源码调用链内的东方财富服务域名**：`np-anotice-stock.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_kcb_report.py:40](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_kcb_report.py#L40)；[官方登记的源站页面](https://data.eastmoney.com/notices/kcb.html)。

<a id="stock_zh_scale_comparison_em"></a>

#### `stock_zh_scale_comparison_em`

**功能**：东方财富-行情中心-同行比较-公司规模

**调用签名**：`ak.stock_zh_scale_comparison_em(symbol: str='SZ000895')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000895" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `总市值` | float64 | - |
| `总市值排名` | int64 | - |
| `流通市值` | float64 | - |
| `流通市值排名` | int64 | - |
| `营业收入` | float64 | - |
| `营业收入排名` | int64 | - |
| `净利润` | float64 | - |
| `净利润排名` | int64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_comparison_em.py:220](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_comparison_em.py#L220)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=000895&color=b#/thbj/gsgm)。

<a id="stock_zh_valuation_comparison_em"></a>

#### `stock_zh_valuation_comparison_em`

**功能**：东方财富-行情中心-同行比较-估值比较

**调用签名**：`ak.stock_zh_valuation_comparison_em(symbol: str='SZ000895')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000895" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `排名` | str | - |
| `代码` | str | - |
| `简称` | str | - |
| `PEG` | float64 | - |
| `市盈率-24A` | float64 | - |
| `市盈率-TTM` | float64 | - |
| `市盈率-25E` | float64 | - |
| `市盈率-26E` | float64 | - |
| `市盈率-27E` | float64 | - |
| `市销率-24A` | float64 | - |
| `市销率-TTM` | float64 | - |
| `市销率-25E` | float64 | - |
| `市销率-26E` | float64 | - |
| `市销率-27E` | float64 | - |
| `市净率-24A` | float64 | - |
| `市净率-MRQ` | float64 | - |
| `市现率1-24A` | float64 | - |
| `市现率1-TTM` | float64 | - |
| `市现率2-24A` | float64 | - |
| `市现率2-TTM` | float64 | - |
| `EV/EBITDA-24A` | float64 | - |

**取数范围/限制**：单次返回全部数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_zh_comparison_em.py:73](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_zh_comparison_em.py#L73)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=000895&color=b#/thbj/gzbj)。

<a id="stock_zt_pool_dtgc_em"></a>

#### `stock_zt_pool_dtgc_em`

**功能**：东方财富网-行情中心-涨停板行情-跌停股池

**调用签名**：`ak.stock_zt_pool_dtgc_em(date: str='20241011')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20241011' |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `涨跌幅` | float64 | 注意单位：% |
| `最新价` | float64 | - |
| `成交额` | int64 | - |
| `流通市值` | float64 | - |
| `总市值` | float64 | - |
| `动态市盈率` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `封单资金` | int64 | - |
| `最后封板时间` | str | 注意格式：09:25:00 |
| `板上成交额` | int64 | - |
| `连续跌停` | int64 | - |
| `开板次数` | int64 | - |
| `所属行业` | str | - |

**取数范围/限制**：单次返回指定 date 的跌停股池数据；该接口只能获取近期的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_ztb_em.py:440](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_ztb_em.py#L440)；[官方登记的源站页面](https://quote.eastmoney.com/ztb/detail#type=zbgc)。

<a id="stock_zt_pool_em"></a>

#### `stock_zt_pool_em`

**功能**：东方财富网-行情中心-涨停板行情-涨停股池

**调用签名**：`ak.stock_zt_pool_em(date: str='20241008')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20241008' |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `涨跌幅` | float64 | 注意单位：% |
| `最新价` | float64 | - |
| `成交额` | int64 | - |
| `流通市值` | float64 | - |
| `总市值` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `封板资金` | int64 | - |
| `首次封板时间` | str | 注意格式：09:25:00 |
| `最后封板时间` | str | 注意格式：09:25:00 |
| `炸板次数` | int64 | - |
| `涨停统计` | str | - |
| `连板数` | int64 | 注意格式：1 为首板 |
| `所属行业` | str | - |

**取数范围/限制**：单次返回指定 date 的涨停股池数据；该接口只能获取近期的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_ztb_em.py:25](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_ztb_em.py#L25)；[官方登记的源站页面](https://quote.eastmoney.com/ztb/detail#type=ztgc)。

<a id="stock_zt_pool_previous_em"></a>

#### `stock_zt_pool_previous_em`

**功能**：东方财富网-行情中心-涨停板行情-昨日涨停股池

**调用签名**：`ak.stock_zt_pool_previous_em(date: str='20240415')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20240415' |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `代码` | str | - |
| `名称` | object | - |
| `涨跌幅` | float64 | 注意单位：% |
| `最新价` | int64 | - |
| `涨停价` | int64 | - |
| `成交额` | int64 | - |
| `流通市值` | float64 | - |
| `总市值` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `涨速` | float64 | 注意单位：% |
| `振幅` | float64 | 注意单位：% |
| `昨日封板时间` | int64 | 注意格式：09:25:00 |
| `昨日连板数` | int64 | 注意格式：1 为首板 |
| `涨停统计` | str | - |
| `所属行业` | str | - |

**取数范围/限制**：单次返回指定 date 的昨日涨停股池数据；该接口只能获取近期的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_ztb_em.py:111](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_ztb_em.py#L111)；[官方登记的源站页面](https://quote.eastmoney.com/ztb/detail#type=zrzt)。

<a id="stock_zt_pool_strong_em"></a>

#### `stock_zt_pool_strong_em`

**功能**：东方财富网-行情中心-涨停板行情-强势股池

**调用签名**：`ak.stock_zt_pool_strong_em(date: str='20241231')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20241009' |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `涨跌幅` | float64 | 注意单位：% |
| `最新价` | float64 | - |
| `涨停价` | float64 | - |
| `成交额` | int64 | - |
| `流通市值` | float64 | - |
| `总市值` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `涨速` | float64 | 注意单位：% |
| `是否新高` | str | - |
| `量比` | float64 | - |
| `涨停统计` | str | - |
| `入选理由` | str | - |
| `所属行业` | str | - |

**取数范围/限制**：单次返回指定 date 的强势股池数据；该接口只能获取近期的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_ztb_em.py:188](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_ztb_em.py#L188)；[官方登记的源站页面](https://quote.eastmoney.com/ztb/detail#type=qsgc)。

<a id="stock_zt_pool_sub_new_em"></a>

#### `stock_zt_pool_sub_new_em`

**功能**：东方财富网-行情中心-涨停板行情-次新股池

**调用签名**：`ak.stock_zt_pool_sub_new_em(date: str='20241231')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20241231' |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `代码` | str | - |
| `名称` | object | - |
| `涨跌幅` | float64 | 注意单位：% |
| `最新价` | float64 | - |
| `涨停价` | float64 | - |
| `成交额` | int64 | - |
| `流通市值` | float64 | - |
| `总市值` | float64 | - |
| `转手率` | float64 | 注意单位：% |
| `开板几日` | int64 | - |
| `开板日期` | int64 | - |
| `上市日期` | int64 | - |
| `是否新高` | int64 | - |
| `涨停统计` | str | - |
| `所属行业` | str | - |

**取数范围/限制**：单次返回指定 date 的次新股池数据；该接口只能获取近期的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_ztb_em.py:277](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_ztb_em.py#L277)；[官方登记的源站页面](https://quote.eastmoney.com/ztb/detail#type=cxgc)。

<a id="stock_zt_pool_zbgc_em"></a>

#### `stock_zt_pool_zbgc_em`

**功能**：东方财富网-行情中心-涨停板行情-炸板股池

**调用签名**：`ak.stock_zt_pool_zbgc_em(date: str='20241011')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20241011' |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `代码` | str | - |
| `名称` | object | - |
| `涨跌幅` | float64 | 注意单位：% |
| `最新价` | float64 | - |
| `涨停价` | float64 | - |
| `成交额` | int64 | - |
| `流通市值` | float64 | - |
| `总市值` | float64 | - |
| `换手率` | float64 | 注意单位：% |
| `涨速` | int64 | - |
| `首次封板时间` | str | 注意格式：09:25:00 |
| `炸板次数` | int64 | - |
| `涨停统计` | int64 | - |
| `振幅` | str | - |
| `所属行业` | str | - |

**取数范围/限制**：单次返回指定 date 的炸板股池数据；该接口只能获取近期的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2ex.eastmoney.com`。

**依据**：[函数源码：akshare/stock/quote/stock_ztb_em.py:358](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/quote/stock_ztb_em.py#L358)；[官方登记的源站页面](https://quote.eastmoney.com/ztb/detail#type=zbgc)。

### 股票-财务与主营

<a id="stock_balance_sheet_by_report_delisted_em"></a>

#### `stock_balance_sheet_by_report_delisted_em`

**功能**：东方财富-股票-财务分析-资产负债表-已退市股票-按报告期

**调用签名**：`ak.stock_balance_sheet_by_report_delisted_em(symbol: str='SZ000013')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000013"；带市场标识的已退市股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：资产负债表原始项目：资产、负债及所有者权益等。官方文档只标注约 319 项、未逐项枚举；源码直接拼接上游 data，没有固定输出列清单，具体字段随公司类型、报表和上游变化。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 319项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的资产负债表-按报告期数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:474](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L474)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SZ000013#/cwfx/zcfzb)。

<a id="stock_balance_sheet_by_report_em"></a>

#### `stock_balance_sheet_by_report_em`

**功能**：东方财富-股票-财务分析-资产负债表-按报告期

**调用签名**：`ak.stock_balance_sheet_by_report_em(symbol: str='SH600519')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：资产负债表原始项目：资产、负债及所有者权益等。官方文档只标注约 319 项、未逐项枚举；源码直接拼接上游 data，没有固定输出列清单，具体字段随公司类型、报表和上游变化。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 319 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的资产负债表-按报告期数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:35](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L35)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_balance_sheet_by_yearly_em"></a>

#### `stock_balance_sheet_by_yearly_em`

**功能**：东方财富-股票-财务分析-资产负债表-按年度

**调用签名**：`ak.stock_balance_sheet_by_yearly_em(symbol: str='SH600036')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：资产负债表原始项目：资产、负债及所有者权益等。官方文档只标注约 319 项、未逐项枚举；源码直接拼接上游 data，没有固定输出列清单，具体字段随公司类型、报表和上游变化。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 319 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的资产负债表-按年度数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:84](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L84)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_cash_flow_sheet_by_quarterly_em"></a>

#### `stock_cash_flow_sheet_by_quarterly_em`

**功能**：东方财富-股票-财务分析-现金流量表-按单季度

**调用签名**：`ak.stock_cash_flow_sheet_by_quarterly_em(symbol: str='SH600519')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：现金流量表原始项目：经营、投资、筹资活动现金流等。官方文档只标注约 252～315 项、未逐项枚举；源码透传上游 data，具体字段随报表口径及上游变化。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 315 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的现金流量表-按单季度数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:393](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L393)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_cash_flow_sheet_by_report_delisted_em"></a>

#### `stock_cash_flow_sheet_by_report_delisted_em`

**功能**：东方财富-股票-财务分析-现金流量表-已退市股票-按报告期

**调用签名**：`ak.stock_cash_flow_sheet_by_report_delisted_em(symbol: str='SZ000013')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000013"；带市场标识的已退市股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：现金流量表原始项目：经营、投资、筹资活动现金流等。官方文档只标注约 252～315 项、未逐项枚举；源码透传上游 data，具体字段随报表口径及上游变化。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 252 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的现金流量表-按报告期数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:540](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L540)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SZ000013#/cwfx/xjllb)。

<a id="stock_cash_flow_sheet_by_report_em"></a>

#### `stock_cash_flow_sheet_by_report_em`

**功能**：东方财富-股票-财务分析-现金流量表-按报告期

**调用签名**：`ak.stock_cash_flow_sheet_by_report_em(symbol: str='SH600519')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：现金流量表原始项目：经营、投资、筹资活动现金流等。官方文档只标注约 252～315 项、未逐项枚举；源码透传上游 data，具体字段随报表口径及上游变化。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 252 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的现金流量表-按报告期数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:291](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L291)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_cash_flow_sheet_by_yearly_em"></a>

#### `stock_cash_flow_sheet_by_yearly_em`

**功能**：东方财富-股票-财务分析-现金流量表-按年度

**调用签名**：`ak.stock_cash_flow_sheet_by_yearly_em(symbol: str='SH600519')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：现金流量表原始项目：经营、投资、筹资活动现金流等。官方文档只标注约 252～315 项、未逐项枚举；源码透传上游 data，具体字段随报表口径及上游变化。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 314 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的现金流量表-按年度数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:342](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L342)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_financial_hk_analysis_indicator_em"></a>

#### `stock_financial_hk_analysis_indicator_em`

**功能**：东方财富-港股-财务分析-主要指标

**调用签名**：`ak.stock_financial_hk_analysis_indicator_em(symbol: str='00853', indicator: str='年度')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="00700"；股票代码 |
| `indicator` | str | indicator="年度"; choice of {"年度", "报告期"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `SECUCODE` | str | 股票代码（带HK后缀） |
| `SECURITY_CODE` | str | 股票代码（不带HK后缀） |
| `SECURITY_NAME_ABBR` | str | 股票名称 |
| `ORG_CODE` | str | ORG_CODE |
| `REPORT_DATE` | str | 报告日期 |
| `DATE_TYPE_CODE` | str | 报告日期类型 |
| `PER_NETCASH_OPERATE` | float64 | 每股经营现金流（元） |
| `PER_OI` | float64 | 每股营业收入（元） |
| `BPS` | float64 | 每股净资产（元） |
| `BASIC_EPS` | float64 | 基本每股收益（元） |
| `DILUTED_EPS` | float64 | 稀释每股收益（元） |
| `OPERATE_INCOME` | int64 | 营业总收入（元） |
| `OPERATE_INCOME_YOY` | float64 | 营业总收入同比增长(%) |
| `GROSS_PROFIT` | int64 | 毛利润（元） |
| `GROSS_PROFIT_YOY` | float64 | 毛利润同比增长(%) |
| `HOLDER_PROFIT` | int64 | 归母净利润（元） |
| `HOLDER_PROFIT_YOY` | float64 | 归母净利润同比增长(%) |
| `GROSS_PROFIT_RATIO` | float64 | 毛利率(%) |
| `EPS_TTM` | float64 | TTM每股收益（元） |
| `OPERATE_INCOME_QOQ` | float64 | 营业总收入滚动环比增长(%) |
| `NET_PROFIT_RATIO` | float64 | 净利率(%) |
| `ROE_AVG` | float64 | 平均净资产收益率(%) |
| `GROSS_PROFIT_QOQ` | float64 | 毛利润滚动环比增长(%) |
| `ROA` | float64 | 总资产净利率(%) |
| `HOLDER_PROFIT_QOQ` | float64 | 归母净利润滚动环比增长(%) |
| `ROE_YEARLY` | float64 | 年化净资产收益率(%) |
| `ROIC_YEARLY` | float64 | 年化投资回报率(%) |
| `TAX_EBT` | float64 | 所得税/利润总额(%) |
| `OCF_SALES` | float64 | 经营现金流/营业收入(%) |
| `DEBT_ASSET_RATIO` | float64 | 资产负债率(%) |
| `CURRENT_RATIO` | float64 | 流动比率（倍） |
| `CURRENTDEBT_DEBT` | float64 | 流动负债/总负债(%) |
| `START_DATE` | str | START_DATE |
| `FISCAL_YEAR` | str | 年结日 |
| `CURRENCY` | str | 币种代码（按同报告期摘要数据回填） |
| `IS_CNY_CODE` | int64 | IS_CNY_CODE |

**取数范围/限制**：单次获取财务指标所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_finance_hk_em.py:204](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_finance_hk_em.py#L204)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/NewFinancialAnalysis/index?type=web&code=00700)。

<a id="stock_financial_hk_report_em"></a>

#### `stock_financial_hk_report_em`

**功能**：东方财富-港股-财务报表-三大报表

**调用签名**：`ak.stock_financial_hk_report_em(symbol: str='00700', indicator: str='资产负债表', period: str='年度')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="00700"；股票代码 |
| `indicator` | str | indicator="现金流量表"; choice of {"资产负债表", "利润表", "现金流量表"} |
| `period` | str | period="年度"; choice of {"年度", "报告期"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `证券代码` | str | 带 .HK 后缀 |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `机构代码` | str | - |
| `报告期` | str | - |
| `报告期类型代码` | str | - |
| `财年截止日` | str | - |
| `项目代码` | str | - |
| `项目名称` | str | - |
| `金额` | float64 | 注意单位：元 |
| `标准报告期` | str | - |

**取数范围/限制**：单次获取指定股票、指定报告且指定报告期的数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_finance_hk_em.py:70](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_finance_hk_em.py#L70)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HKF10/FinancialAnalysis/index?type=web&code=00700)。

<a id="stock_financial_us_analysis_indicator_em"></a>

#### `stock_financial_us_analysis_indicator_em`

**功能**：东方财富-美股-财务分析-主要指标

**调用签名**：`ak.stock_financial_us_analysis_indicator_em(symbol: str='TSLA', indicator: str='年报')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="TSLA"；股票代码 |
| `indicator` | str | indicator="年报"; choice of {"年报", "单季报", "累计季报"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `SECUCODE` | str | - |
| `SECURITY_CODE` | str | - |
| `SECURITY_NAME_ABBR` | str | - |
| `ORG_CODE` | str | - |
| `SECURITY_INNER_CODE` | str | - |
| `ACCOUNTING_STANDARDS` | str | - |
| `NOTICE_DATE` | str | - |
| `START_DATE` | str | - |
| `REPORT_DATE` | str | - |
| `FINANCIAL_DATE` | str | - |
| `STD_REPORT_DATE` | str | - |
| `CURRENCY` | str | - |
| `DATE_TYPE` | str | - |
| `DATE_TYPE_CODE` | str | - |
| `REPORT_TYPE` | str | - |
| `REPORT_DATA_TYPE` | str | - |
| `ORGTYPE` | str | - |
| `OPERATE_INCOME` | float64 | - |
| `OPERATE_INCOME_YOY` | float64 | - |
| `GROSS_PROFIT` | float64 | - |
| `GROSS_PROFIT_YOY` | float64 | - |
| `PARENT_HOLDER_NETPROFIT` | int64 | - |
| `PARENT_HOLDER_NETPROFIT_YOY` | float64 | - |
| `BASIC_EPS` | float64 | - |
| `DILUTED_EPS` | float64 | - |
| `GROSS_PROFIT_RATIO` | float64 | - |
| `NET_PROFIT_RATIO` | float64 | - |
| `ACCOUNTS_RECE_TR` | float64 | - |
| `INVENTORY_TR` | float64 | - |
| `TOTAL_ASSETS_TR` | float64 | - |
| `ACCOUNTS_RECE_TDAYS` | float64 | - |
| `INVENTORY_TDAYS` | float64 | - |
| `TOTAL_ASSETS_TDAYS` | float64 | - |
| `ROE_AVG` | float64 | - |
| `ROA` | float64 | - |
| `CURRENT_RATIO` | float64 | - |
| `SPEED_RATIO` | float64 | - |
| `OCF_LIQDEBT` | float64 | - |
| `DEBT_ASSET_RATIO` | float64 | - |
| `EQUITY_RATIO` | float64 | - |
| `BASIC_EPS_YOY` | float64 | - |
| `GROSS_PROFIT_RATIO_YOY` | float64 | - |
| `NET_PROFIT_RATIO_YOY` | float64 | - |
| `ROE_AVG_YOY` | float64 | - |
| `ROA_YOY` | float64 | - |
| `DEBT_ASSET_RATIO_YOY` | float64 | - |
| `CURRENT_RATIO_YOY` | float64 | - |
| `SPEED_RATIO_YOY` | float64 | - |
| `CURRENCY_ABBR` | str | - |

**取数范围/限制**：单次获取指定股票的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_finance_us_em.py:178](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_finance_us_em.py#L178)；[官方登记的源站页面](https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx/zyzb)。

<a id="stock_financial_us_report_em"></a>

#### `stock_financial_us_report_em`

**功能**：东方财富-美股-财务分析-三大报表

**调用签名**：`ak.stock_financial_us_report_em(symbol: str='TSLA', indicator: str='资产负债表', period: str='年报')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="TSLA"；股票代码，比如 BRK.A 需修改为 BRK_A 再获取 |
| `indicator` | str | indicator="资产负债表"; choice of {"资产负债表", "综合损益表", "现金流量表"} |
| `period` | str | period="年报"; choice of {"年报", "单季报", "累计季报"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `证券代码` | str | 带交易所后缀 |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `报告期` | str | - |
| `报告类型` | str | - |
| `报告期名称` | str | - |
| `项目代码` | str | - |
| `金额` | float64 | 注意单位：美元 |
| `项目名称` | str | - |

**取数范围/限制**：单次获取指定股票、指定报告且指定报告期的数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_finance_us_em.py:111](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_finance_us_em.py#L111)；[官方登记的源站页面](https://emweb.eastmoney.com/PC_USF10/pages/index.html?code=TSLA&type=web&color=w#/cwfx/zyzb)。

<a id="stock_lrb_em"></a>

#### `stock_lrb_em`

**功能**：东方财富-数据中心-年报季报-业绩快报-利润表

**调用签名**：`ak.stock_lrb_em(date: str='20240331')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20240331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20120331 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `净利润` | float64 | 注意单位：元 |
| `净利润同比` | float64 | 注意单位：% |
| `营业总收入` | float64 | 注意单位：元 |
| `营业总收入同比` | float64 | 注意单位：% |
| `营业总支出-营业支出` | float64 | 注意单位：元 |
| `营业总支出-销售费用` | float64 | 注意单位：元 |
| `营业总支出-管理费用` | float64 | 注意单位：元 |
| `营业总支出-财务费用` | float64 | 注意单位：元 |
| `营业总支出-营业总支出` | float64 | 注意单位：元 |
| `营业利润` | float64 | 注意单位：元 |
| `利润总额` | float64 | 注意单位：元 |
| `公告日期` | object | - |

**取数范围/限制**：单次获取指定 date 的利润表数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_report_em.py:220](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_report_em.py#L220)；[官方登记的源站页面](http://data.eastmoney.com/bbsj/202003/lrb.html)。

<a id="stock_profit_sheet_by_quarterly_em"></a>

#### `stock_profit_sheet_by_quarterly_em`

**功能**：东方财富-股票-财务分析-利润表-按单季度

**调用签名**：`ak.stock_profit_sheet_by_quarterly_em(symbol: str='SH600519')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：利润表原始项目：收入、成本、费用与利润等。官方文档只标注约 203/204 项、未逐项枚举；源码透传上游 data，不能据此提供经过实测保证的固定列清单。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 204 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的利润表-按单季度数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:240](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L240)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_profit_sheet_by_report_delisted_em"></a>

#### `stock_profit_sheet_by_report_delisted_em`

**功能**：东方财富-股票-财务分析-利润表-已退市股票-按报告期

**调用签名**：`ak.stock_profit_sheet_by_report_delisted_em(symbol: str='SZ000013')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SZ000013"；带市场标识的已退市股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：利润表原始项目：收入、成本、费用与利润等。官方文档只标注约 203/204 项、未逐项枚举；源码透传上游 data，不能据此提供经过实测保证的固定列清单。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 203 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的利润表-按报告期数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:507](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L507)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html?type=web&code=SZ000013#/cwfx/lrb)。

<a id="stock_profit_sheet_by_report_em"></a>

#### `stock_profit_sheet_by_report_em`

**功能**：东方财富-股票-财务分析-利润表-报告期

**调用签名**：`ak.stock_profit_sheet_by_report_em(symbol: str='SH600519')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：利润表原始项目：收入、成本、费用与利润等。官方文档只标注约 203/204 项、未逐项枚举；源码透传上游 data，不能据此提供经过实测保证的固定列清单。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 203 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的利润表-报告期数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:142](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L142)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_profit_sheet_by_yearly_em"></a>

#### `stock_profit_sheet_by_yearly_em`

**功能**：东方财富-股票-财务分析-利润表-按年度

**调用签名**：`ak.stock_profit_sheet_by_yearly_em(symbol: str='SH600519')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH600519"；股票代码 |

**返回数据**：`pandas.DataFrame`。

**字段说明**：利润表原始项目：收入、成本、费用与利润等。官方文档只标注约 203/204 项、未逐项枚举；源码透传上游 data，不能据此提供经过实测保证的固定列清单。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `-` | - | 203 项，不逐一列出 |

**取数范围/限制**：单次获取指定 symbol 的利润表-按年度数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_three_report_em.py:191](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_three_report_em.py#L191)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/Index?type=web&code=sh600519#lrb-0)。

<a id="stock_sy_em"></a>

#### `stock_sy_em`

**功能**：东方财富网-数据中心-特色数据-商誉-个股商誉明细

**调用签名**：`ak.stock_sy_em(date: str='20251231')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20251231"；报告期，参见网页选项 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `商誉` | float64 | 注意单位：元 |
| `商誉占净资产比例` | float64 | — |
| `净利润` | float64 | 注意单位：元 |
| `净利润同比` | float64 | — |
| `上年商誉` | float64 | 注意单位：元 |
| `公告日期` | object | - |
| `交易市场` | str | - |

**取数范围/限制**：单次返回指定报告期的所有数据；东方财富只保留近几期，更早的报告期会抛出 InvalidParameterError

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_sy_em.py:310](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_sy_em.py#L310)；[官方登记的源站页面](https://data.eastmoney.com/sy/list.html)。

<a id="stock_sy_hy_em"></a>

#### `stock_sy_hy_em`

**功能**：东方财富网-数据中心-特色数据-商誉-行业商誉

**调用签名**：`ak.stock_sy_hy_em(date: str='20251231')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20251231"；报告期，参见网页选项 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `行业名称` | str | - |
| `公司家数` | int64 | - |
| `商誉规模` | float64 | - |
| `净资产` | float64 | - |
| `商誉规模占净资产规模比例` | float64 | - |
| `净利润规模` | float64 | - |

**取数范围/限制**：单次返回指定报告期的所有数据；东方财富只保留近几期，更早的报告期会抛出 InvalidParameterError

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_sy_em.py:402](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_sy_em.py#L402)；[官方登记的源站页面](https://data.eastmoney.com/sy/hylist.html)。

<a id="stock_sy_jz_em"></a>

#### `stock_sy_jz_em`

**功能**：东方财富网-数据中心-特色数据-商誉-个股商誉减值明细

**调用签名**：`ak.stock_sy_jz_em(date: str='20251231')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20251231"；报告期，参见网页选项 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `商誉` | float64 | 注意单位：元 |
| `商誉减值` | float64 | 注意单位：元 |
| `商誉占净资产比例` | float64 | - |
| `商誉减值占净资产比例` | float64 | - |
| `净利润` | float64 | 注意单位：元 |
| `商誉减值占净利润比例` | float64 | - |
| `公告日期` | object | - |
| `交易市场` | str | - |

**取数范围/限制**：单次返回指定报告期的所有数据；东方财富只保留近几期，更早的报告期会抛出 InvalidParameterError

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_sy_em.py:209](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_sy_em.py#L209)；[官方登记的源站页面](https://data.eastmoney.com/sy/jzlist.html)。

<a id="stock_sy_profile_em"></a>

#### `stock_sy_profile_em`

**功能**：东方财富网-数据中心-特色数据-商誉-A股商誉市场概况

**调用签名**：`ak.stock_sy_profile_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `报告期` | object | - |
| `商誉` | float64 | 注意单位：元 |
| `商誉减值` | float64 | 注意单位：元 |
| `净资产` | float64 | 注意单位：元 |
| `商誉占净资产比例` | float64 | - |
| `商誉减值占净资产比例` | float64 | - |
| `净利润规模` | float64 | 注意单位：元 |
| `商誉减值占净利润比例` | float64 | - |

**取数范围/限制**：单次所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_sy_em.py:35](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_sy_em.py#L35)；[官方登记的源站页面](https://data.eastmoney.com/sy/scgk.html)。

<a id="stock_sy_yq_em"></a>

#### `stock_sy_yq_em`

**功能**：东方财富网-数据中心-特色数据-商誉-商誉减值预期明细

**调用签名**：`ak.stock_sy_yq_em(date: str='20251231')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20251231"；报告期，参见网页选项 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `业绩变动原因` | str | - |
| `最新商誉报告期` | object | - |
| `最新一期商誉` | float64 | 主要单位：元 |
| `上年商誉` | float64 | 主要单位：元 |
| `预计净利润-下限` | int64 | 主要单位：元 |
| `预计净利润-上限` | int64 | 主要单位：元 |
| `业绩变动幅度-下限` | float64 | 主要单位：% |
| `业绩变动幅度-上限` | float64 | 主要单位：% |
| `上年度同期净利润` | float64 | 主要单位：元 |
| `公告日期` | object | - |
| `交易市场` | str | - |

**取数范围/限制**：单次返回指定报告期的所有数据；东方财富只保留近几期，更早的报告期会抛出 InvalidParameterError

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_sy_em.py:100](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_sy_em.py#L100)；[官方登记的源站页面](https://data.eastmoney.com/sy/yqlist.html)。

<a id="stock_xjll_em"></a>

#### `stock_xjll_em`

**功能**：东方财富-数据中心-年报季报-业绩快报-现金流量表

**调用签名**：`ak.stock_xjll_em(date: str='20240331')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20081231 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `净现金流-净现金流` | float64 | 注意单位：元 |
| `净现金流-同比增长` | float64 | 注意单位：% |
| `经营性现金流-现金流量净额` | float64 | 注意单位：元 |
| `经营性现金流-净现金流占比` | float64 | 注意单位：% |
| `投资性现金流-现金流量净额` | float64 | 注意单位：元 |
| `投资性现金流-净现金流占比` | float64 | 注意单位：% |
| `融资性现金流-现金流量净额` | float64 | 注意单位：元 |
| `融资性现金流-净现金流占比` | float64 | 注意单位：% |
| `公告日期` | object | - |

**取数范围/限制**：单次获取指定 date 的现金流量表数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_report_em.py:326](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_report_em.py#L326)；[官方登记的源站页面](http://data.eastmoney.com/bbsj/202003/xjll.html)。

<a id="stock_yjbb_em"></a>

#### `stock_yjbb_em`

**功能**：东方财富-数据中心-年报季报-业绩报表

**调用签名**：`ak.stock_yjbb_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20100331 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `每股收益` | float64 | 注意单位：元 |
| `营业总收入-营业总收入` | float64 | 注意单位：元 |
| `营业总收入-同比增长` | float64 | 注意单位：% |
| `营业总收入-季度环比增长` | float64 | 注意单位：% |
| `净利润-净利润` | float64 | 注意单位：元 |
| `净利润-同比增长` | float64 | 注意单位：% |
| `净利润-季度环比增长` | float64 | 注意单位：% |
| `每股净资产` | float64 | 注意单位：元 |
| `净资产收益率` | float64 | 注意单位：% |
| `每股经营现金流量` | float64 | 注意单位：元 |
| `销售毛利率` | float64 | 注意单位：% |
| `所处行业` | str | - |
| `最新公告日期` | object | - |

**取数范围/限制**：单次获取指定 date 的业绩报告数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_yjbb_em.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_yjbb_em.py#L16)；[官方登记的源站页面](http://data.eastmoney.com/bbsj/202003/yjbb.html)。

<a id="stock_yjkb_em"></a>

#### `stock_yjkb_em`

**功能**：东方财富-数据中心-年报季报-业绩快报

**调用签名**：`ak.stock_yjkb_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20100331 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `每股收益` | float64 | - |
| `营业收入-营业收入` | float64 | - |
| `营业收入-去年同期` | float64 | - |
| `营业收入-同比增长` | str | - |
| `营业收入-季度环比增长` | float64 | - |
| `净利润-净利润` | float64 | - |
| `净利润-去年同期` | float64 | - |
| `净利润-同比增长` | str | - |
| `净利润-季度环比增长` | float64 | - |
| `每股净资产` | float64 | - |
| `净资产收益率` | float64 | - |
| `所处行业` | str | - |
| `公告日期` | object | - |

**取数范围/限制**：单次获取指定 date 的业绩快报数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_yjyg_em.py:18](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_yjyg_em.py#L18)；[官方登记的源站页面](https://data.eastmoney.com/bbsj/202003/yjkb.html)。

<a id="stock_yjyg_em"></a>

#### `stock_yjyg_em`

**功能**：东方财富-数据中心-年报季报-业绩预告

**调用签名**：`ak.stock_yjyg_em(date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20081231 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `预测指标` | float64 | - |
| `业绩变动` | float64 | - |
| `预测数值` | float64 | 注意单位：元 |
| `业绩变动幅度` | float64 | 注意单位：% |
| `业绩变动原因` | float64 | - |
| `预告类型` | float64 | - |
| `上年同期值` | float64 | 注意单位：元 |
| `公告日期` | float64 | - |

**取数范围/限制**：单次获取指定 date 的业绩预告数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_yjyg_em.py:136](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_yjyg_em.py#L136)；[官方登记的源站页面](https://data.eastmoney.com/bbsj/202003/yjyg.html)。

<a id="stock_yysj_em"></a>

#### `stock_yysj_em`

**功能**：东方财富-数据中心-年报季报-预约披露时间

**调用签名**：`ak.stock_yysj_em(symbol: str='沪深A股', date: str='20260930')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="沪深A股"; choice of {'沪深A股', '沪市A股', '科创板', '深市A股', '创业板', '京市A股', 'ST板'} |
| `date` | str | date="20200331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20081231 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `首次预约时间` | object | - |
| `一次变更日期` | object | - |
| `二次变更日期` | object | - |
| `三次变更日期` | object | - |
| `实际披露时间` | object | - |

**取数范围/限制**：单次获取指定 symbol 和 date 的预约披露时间数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_yjyg_em.py:224](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_yjyg_em.py#L224)；[官方登记的源站页面](https://data.eastmoney.com/bbsj/202003/yysj.html)。

<a id="stock_zcfz_bj_em"></a>

#### `stock_zcfz_bj_em`

**功能**：东方财富-数据中心-年报季报-业绩快报-资产负债表

**调用签名**：`ak.stock_zcfz_bj_em(date: str='20240331')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20240331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20081231 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `资产-货币资金` | float64 | 注意单位：元 |
| `资产-应收账款` | float64 | 注意单位：元 |
| `资产-存货` | float64 | 注意单位：元 |
| `资产-总资产` | float64 | 注意单位：元 |
| `资产-总资产同比` | float64 | 注意单位：% |
| `负债-应付账款` | float64 | 注意单位：元 |
| `负债-总负债` | float64 | 注意单位：元 |
| `负债-预收账款` | float64 | 注意单位：元 |
| `负债-总负债同比` | float64 | 注意单位：% |
| `资产负债率` | float64 | 注意单位：% |
| `股东权益合计` | float64 | 注意单位：元 |
| `公告日期` | object | - |

**取数范围/限制**：单次获取指定 date 的资产负债表数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_report_em.py:120](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_report_em.py#L120)；[官方登记的源站页面](https://data.eastmoney.com/bbsj/202003/zcfz.html)。

<a id="stock_zcfz_em"></a>

#### `stock_zcfz_em`

**功能**：东方财富-数据中心-年报季报-业绩快报-资产负债表

**调用签名**：`ak.stock_zcfz_em(date: str='20240331')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20240331"; choice of {"XXXX0331", "XXXX0630", "XXXX0930", "XXXX1231"}；从 20081231 开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `资产-货币资金` | float64 | 注意单位：元 |
| `资产-应收账款` | float64 | 注意单位：元 |
| `资产-存货` | float64 | 注意单位：元 |
| `资产-总资产` | float64 | 注意单位：元 |
| `资产-总资产同比` | float64 | 注意单位：% |
| `负债-应付账款` | float64 | 注意单位：元 |
| `负债-总负债` | float64 | 注意单位：元 |
| `负债-预收账款` | float64 | 注意单位：元 |
| `负债-总负债同比` | float64 | 注意单位：% |
| `资产负债率` | float64 | 注意单位：% |
| `股东权益合计` | float64 | 注意单位：元 |
| `公告日期` | object | - |

**取数范围/限制**：单次获取指定 date 的资产负债表数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_report_em.py:20](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_report_em.py#L20)；[官方登记的源站页面](https://data.eastmoney.com/bbsj/202003/zcfz.html)。

<a id="stock_zh_a_gbjg_em"></a>

#### `stock_zh_a_gbjg_em`

**功能**：东方财富-A股数据-股本结构

**调用签名**：`ak.stock_zh_a_gbjg_em(symbol: str='603392.SH')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="603392.SH"；也支持传入 "603392" 这类 6 位代码，接口会自动补全市场后缀 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `变更日期` | object | - |
| `总股本` | int64 | - |
| `流通受限股份` | float64 | - |
| `其他内资持股(受限)` | float64 | - |
| `境内法人持股(受限)` | float64 | - |
| `境内自然人持股(受限)` | float64 | - |
| `已流通股份` | float64 | - |
| `已上市流通A股` | int64 | - |
| `变动原因` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_gbjg_em.py:63](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_gbjg_em.py#L63)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/pc_hsf10/pages/index.html#/gbjg)。

<a id="stock_zygc_em"></a>

#### `stock_zygc_em`

**功能**：东方财富网-个股-主营构成

**调用签名**：`ak.stock_zygc_em(symbol: str='SH688041')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="SH688041" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `股票代码` | str | - |
| `报告日期` | object | - |
| `分类类型` | str | - |
| `主营构成` | int64 | - |
| `主营收入` | float64 | 注意单位：元 |
| `收入比例` | float64 | - |
| `主营成本` | float64 | 注意单位：元 |
| `成本比例` | float64 | - |
| `主营利润` | float64 | 注意单位：元 |
| `利润比例` | float64 | - |
| `毛利率` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`emweb.securities.eastmoney.com`。

**依据**：[函数源码：akshare/stock/finance/stock_zygc.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/finance/stock_zygc.py#L14)；[官方登记的源站页面](https://emweb.securities.eastmoney.com/PC_HSF10/BusinessAnalysis/Index?type=web&code=SH688041#)。

### 股票-资金与交易

<a id="stock_account_statistics_em"></a>

#### `stock_account_statistics_em`

**功能**：东方财富网-数据中心-特色数据-股票账户统计

**调用签名**：`ak.stock_account_statistics_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `数据日期` | str | - |
| `新增投资者-数量` | float64 | 注意单位：万户 |
| `新增投资者-环比` | float64 | - |
| `新增投资者-同比` | float64 | - |
| `期末投资者-总量` | float64 | 注意单位：万户 |
| `期末投资者-A股账户` | float64 | 注意单位：万户 |
| `期末投资者-B股账户` | float64 | 注意单位：万户 |
| `沪深总市值` | float64 | - |
| `沪深户均市值` | float64 | 注意单位：万 |
| `上证指数-收盘` | float64 | - |
| `上证指数-涨跌幅` | float64 | - |

**取数范围/限制**：单次返回从 201504 开始 202308 的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_account_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_account_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/gpkhsj.html)。

<a id="stock_cyq_em"></a>

#### `stock_cyq_em`

**功能**：东方财富网-概念板-行情中心-日K-筹码分布

**调用签名**：`ak.stock_cyq_em(symbol: str='000001', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；股票代码 |
| `adjust` | str | adjust=""; choice of {"qfq": "前复权", "hfq": "后复权", "": "不复权"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `获利比例` | float64 | - |
| `平均成本` | float64 | - |
| `90成本-低` | float64 | - |
| `90成本-高` | float64 | - |
| `90集中度` | float64 | - |
| `70成本-低` | float64 | - |
| `70成本-高` | float64 | - |
| `70集中度` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 和 adjust 的近 90 个交易日数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_cyq_em.py:17](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_cyq_em.py#L17)；[官方登记的源站页面](https://quote.eastmoney.com/concept/sz000001.html)。

<a id="stock_dzjy_hygtj"></a>

#### `stock_dzjy_hygtj`

**功能**：东方财富网-数据中心-大宗交易-活跃 A 股统计

**调用签名**：`ak.stock_dzjy_hygtj(symbol: str='近三月')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='近三月'; choice of {'近一月', '近三月', '近六月', '近一年'} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `证券代码` | str | - |
| `证券简称` | str | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `最近上榜日` | object | - |
| `上榜次数-总计` | int64 | - |
| `上榜次数-溢价` | int64 | - |
| `上榜次数-折价` | int64 | — |
| `总成交额` | float64 | 注意单位：万元 |
| `折溢率` | float64 | 注意单位：万元 |
| `成交总额/流通市值` | float64 | - |
| `上榜日后平均涨跌幅-1日` | float64 | 注意符号：% |
| `上榜日后平均涨跌幅-5日` | float64 | 注意符号：% |
| `上榜日后平均涨跌幅-10日` | float64 | 注意符号：% |
| `上榜日后平均涨跌幅-20日` | float64 | 注意符号：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_dzjy_em.py:328](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_dzjy_em.py#L328)；[官方登记的源站页面](https://data.eastmoney.com/dzjy/dzjy_hygtj.html)。

<a id="stock_dzjy_hyyybtj"></a>

#### `stock_dzjy_hyyybtj`

**功能**：东方财富网-数据中心-大宗交易-活跃营业部统计

**调用签名**：`ak.stock_dzjy_hyyybtj(symbol: str='近3日')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='近3日'; choice of {'当前交易日', '近3日', '近5日', '近10日', '近30日'} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `营业部名称` | str | - |
| `最近上榜日` | object | - |
| `次数总计-买入` | float64 | - |
| `次数总计-卖出` | float64 | 注意单位：% |
| `成交金额统计-买入` | float64 | 注意单位：万元 |
| `成交金额统计-卖出` | float64 | 注意单位：万元 |
| `成交金额统计-净买入额` | float64 | 注意单位：万元 |
| `买入的股票` | str | — |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_dzjy_em.py:435](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_dzjy_em.py#L435)；[官方登记的源站页面](https://data.eastmoney.com/dzjy/dzjy_hyyybtj.html)。

<a id="stock_dzjy_mrmx"></a>

#### `stock_dzjy_mrmx`

**功能**：东方财富网-数据中心-大宗交易-每日明细

**调用签名**：`ak.stock_dzjy_mrmx(symbol: str='基金', start_date: str='20261113', end_date: str='20261113')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='债券'; choice of {'A股', 'B股', '基金', '债券'} |
| `start_date` | str | start_date='20201123'；开始日期 |
| `end_date` | sr | end_date='20201204'；结束日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `交易日期` | object | - |
| `证券代码` | str | - |
| `证券简称` | str | - |
| `涨跌幅` | float64 | 注意单位：% |
| `收盘价` | float64 | - |
| `成交价` | float64 | - |
| `折溢率` | float64 | - |
| `成交量` | float64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：元 |
| `成交额/流通市值` | float64 | 注意单位：% |
| `买方营业部` | str | - |
| `卖方营业部` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_dzjy_em.py:88](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_dzjy_em.py#L88)；[官方登记的源站页面](https://data.eastmoney.com/dzjy/dzjy_mrmx.html)。

<a id="stock_dzjy_mrtj"></a>

#### `stock_dzjy_mrtj`

**功能**：东方财富网-数据中心-大宗交易-每日统计

**调用签名**：`ak.stock_dzjy_mrtj(start_date: str='20261113', end_date: str='20261113')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_date` | str | start_date='20220105'；开始日期 |
| `end_date` | sr | end_date='20220105'；结束日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `交易日期` | object | - |
| `证券代码` | str | - |
| `证券简称` | str | - |
| `涨跌幅` | float64 | 注意单位：% |
| `收盘价` | float64 | - |
| `成交价` | float64 | - |
| `折溢率` | float64 | - |
| `成交笔数` | int64 | — |
| `成交总量` | float64 | 注意单位：万股 |
| `成交总额` | float64 | 注意单位：万元 |
| `成交总额/流通市值` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_dzjy_em.py:233](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_dzjy_em.py#L233)；[官方登记的源站页面](https://data.eastmoney.com/dzjy/dzjy_mrtj.html)。

<a id="stock_dzjy_sctj"></a>

#### `stock_dzjy_sctj`

**功能**：东方财富网-数据中心-大宗交易-市场统计

**调用签名**：`ak.stock_dzjy_sctj()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `交易日期` | object | - |
| `上证指数` | float64 | - |
| `上证指数涨跌幅` | float64 | 注意单位：% |
| `大宗交易成交总额` | float64 | 注意单位：元 |
| `溢价成交总额` | float64 | 注意单位：元 |
| `溢价成交总额占比` | float64 | 注意单位：% |
| `折价成交总额` | float64 | 注意单位：元 |
| `折价成交总额占比` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_dzjy_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_dzjy_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/dzjy/dzjy_sctj.html)。

<a id="stock_dzjy_yybph"></a>

#### `stock_dzjy_yybph`

**功能**：东方财富网-数据中心-大宗交易-营业部排行

**调用签名**：`ak.stock_dzjy_yybph(symbol: str='近三月')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='近三月'; choice of {'近一月', '近三月', '近六月', '近一年'} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `营业部名称` | str | - |
| `上榜后1天-买入次数` | float64 | - |
| `上榜后1天-平均涨幅` | float64 | 注意单位：% |
| `上榜后1天-上涨概率` | float64 | - |
| `上榜后5天-买入次数` | float64 | - |
| `上榜后5天-平均涨幅` | float64 | 注意单位：% |
| `上榜后5天-上涨概率` | float64 | - |
| `上榜后10天-买入次数` | float64 | - |
| `上榜后10天-平均涨幅` | float64 | 注意单位：% |
| `上榜后10天-上涨概率` | float64 | — |
| `上榜后20天-买入次数` | float64 | - |
| `上榜后20天-平均涨幅` | float64 | 注意单位：% |
| `上榜后20天-上涨概率` | float64 | — |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_dzjy_em.py:517](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_dzjy_em.py#L517)；[官方登记的源站页面](https://data.eastmoney.com/dzjy/dzjy_yybph.html)。

<a id="stock_fund_flow_concept_hist_em"></a>

#### `stock_fund_flow_concept_hist_em`

**功能**：东方财富网-数据中心-资金流向-概念资金流-概念历史资金流

**调用签名**：`ak.stock_fund_flow_concept_hist_em(symbol: str='数据要素')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="数据要素" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 注意单位：% |
| `主力净流入-净额` | float64 | - |
| `主力净流入-净占比` | float64 | 注意单位：% |
| `超大单净流入-净额` | float64 | - |
| `超大单净流入-净占比` | float64 | 注意单位：% |
| `大单净流入-净额` | float64 | - |
| `大单净流入-净占比` | float64 | 注意单位：% |
| `中单净流入-净额` | float64 | - |
| `中单净流入-净占比` | float64 | 注意单位：% |
| `小单净流入-净额` | float64 | - |
| `小单净流入-净占比` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定 symbol 的近期概念历史资金流数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:1133](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L1133)；[官方登记的源站页面](https://data.eastmoney.com/bkzj/BK0574.html)。

<a id="stock_fund_flow_individual_hist_em"></a>

#### `stock_fund_flow_individual_hist_em`

**功能**：东方财富网-数据中心-个股资金流向

**调用签名**：`ak.stock_fund_flow_individual_hist_em(symbol: str='600094', market: str='sh')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000425"；股票代码 |
| `market` | str | market="sh"；上海证券交易所：sh，深圳证券交易所：sz，北京证券交易所：bj |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `收盘价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `主力净流入-净额` | float64 | - |
| `主力净流入-净占比` | float64 | 注意单位：% |
| `超大单净流入-净额` | float64 | - |
| `超大单净流入-净占比` | float64 | 注意单位：% |
| `大单净流入-净额` | float64 | - |
| `大单净流入-净占比` | float64 | 注意单位：% |
| `中单净流入-净额` | float64 | - |
| `中单净流入-净占比` | float64 | 注意单位：% |
| `小单净流入-净额` | float64 | - |
| `小单净流入-净占比` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定市场和股票的近 100 个交易日的资金流数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:20](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L20)；[官方登记的源站页面](https://data.eastmoney.com/zjlx/detail.html)。

<a id="stock_fund_flow_individual_rank_em"></a>

#### `stock_fund_flow_individual_rank_em`

**功能**：东方财富网-数据中心-资金流向-排名

**调用签名**：`ak.stock_fund_flow_individual_rank_em(indicator: str='5日')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `indicator` | str | indicator="今日"; choice {"今日", "3日", "5日", "10日"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `今日涨跌幅` | float64 | 注意单位：% |
| `今日主力净流入-净额` | float64 | - |
| `今日主力净流入-净占比` | float64 | 注意单位：% |
| `今日超大单净流入-净额` | float64 | - |
| `今日超大单净流入-净占比` | float64 | 注意单位：% |
| `今日大单净流入-净额` | float64 | - |
| `今日大单净流入-净占比` | float64 | 注意单位：% |
| `今日中单净流入-净额` | float64 | - |
| `今日中单净流入-净占比` | float64 | 注意单位：% |
| `今日小单净流入-净额` | float64 | - |
| `今日小单净流入-净占比` | float64 | 注意单位：% |
| `3日涨跌幅` | float64 | 注意单位：% |
| `3日主力净流入-净额` | float64 | - |
| `3日主力净流入-净占比` | float64 | 注意单位：% |
| `3日超大单净流入-净额` | float64 | - |
| `3日超大单净流入-净占比` | float64 | 注意单位：% |
| `3日大单净流入-净额` | float64 | - |
| `3日大单净流入-净占比` | float64 | 注意单位：% |
| `3日中单净流入-净额` | float64 | - |
| `3日中单净流入-净占比` | float64 | 注意单位：% |
| `3日小单净流入-净额` | float64 | - |
| `3日小单净流入-净占比` | float64 | 注意单位：% |
| `5日涨跌幅` | float64 | 注意单位：% |
| `5日主力净流入-净额` | float64 | - |
| `5日主力净流入-净占比` | float64 | 注意单位：% |
| `5日超大单净流入-净额` | float64 | - |
| `5日超大单净流入-净占比` | float64 | 注意单位：% |
| `5日大单净流入-净额` | float64 | - |
| `5日大单净流入-净占比` | float64 | 注意单位：% |
| `5日中单净流入-净额` | float64 | - |
| `5日中单净流入-净占比` | float64 | 注意单位：% |
| `5日小单净流入-净额` | float64 | - |
| `5日小单净流入-净占比` | float64 | 注意单位：% |
| `10日涨跌幅` | float64 | 注意单位：% |
| `10日主力净流入-净额` | float64 | - |
| `10日主力净流入-净占比` | float64 | 注意单位：% |
| `10日超大单净流入-净额` | float64 | - |
| `10日超大单净流入-净占比` | float64 | 注意单位：% |
| `10日大单净流入-净额` | float64 | - |
| `10日大单净流入-净占比` | float64 | 注意单位：% |
| `10日中单净流入-净额` | float64 | - |
| `10日中单净流入-净占比` | float64 | 注意单位：% |
| `10日小单净流入-净额` | float64 | - |
| `10日小单净流入-净占比` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定类型的个股资金流排名数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:122](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L122)；[官方登记的源站页面](http://data.eastmoney.com/zjlx/detail.html)。

<a id="stock_fund_flow_main_em"></a>

#### `stock_fund_flow_main_em`

**功能**：东方财富网-数据中心-资金流向-主力净流入排名

**调用签名**：`ak.stock_fund_flow_main_em(symbol: str='全部股票')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="全部股票"；choice of {"全部股票", "沪深A股", "沪市A股", "科创板", "深市A股", "创业板", "沪市B股", "深市B股"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `今日排行榜-主力净占比` | float64 | 注意单位：% |
| `今日排行榜-今日排名` | float64 | - |
| `今日排行榜-今日涨跌` | float64 | 注意单位：% |
| `5日排行榜-主力净占比` | float64 | 注意单位：% |
| `5日排行榜-5日排名` | int64 | - |
| `5日排行榜-5日涨跌` | float64 | 注意单位：% |
| `10日排行榜-主力净占比` | float64 | 注意单位：% |
| `10日排行榜-10日排名` | int64 | - |
| `10日排行榜-10日涨跌` | float64 | 注意单位：% |
| `所属板块` | str | - |

**取数范围/限制**：单次获取指定 symbol 的主力净流入排名数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:1220](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L1220)；[官方登记的源站页面](https://data.eastmoney.com/zjlx/list.html)。

<a id="stock_fund_flow_market_em"></a>

#### `stock_fund_flow_market_em`

**功能**：东方财富网-数据中心-资金流向-大盘

**调用签名**：`ak.stock_fund_flow_market_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `上证-收盘价` | float64 | - |
| `上证-涨跌幅` | float64 | 注意单位：% |
| `深证-收盘价` | float64 | - |
| `深证-涨跌幅` | float64 | 注意单位：% |
| `主力净流入-净额` | float64 | - |
| `主力净流入-净占比` | float64 | 注意单位：% |
| `超大单净流入-净额` | float64 | - |
| `超大单净流入-净占比` | float64 | 注意单位：% |
| `大单净流入-净额` | float64 | - |
| `大单净流入-净占比` | float64 | 注意单位：% |
| `中单净流入-净额` | float64 | - |
| `中单净流入-净占比` | float64 | 注意单位：% |
| `小单净流入-净额` | float64 | - |
| `小单净流入-净占比` | float64 | 注意单位：% |

**取数范围/限制**：单次获取大盘资金流向历史数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:347](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L347)；[官方登记的源站页面](https://data.eastmoney.com/zjlx/dpzjlx.html)。

<a id="stock_fund_flow_sector_hist_em"></a>

#### `stock_fund_flow_sector_hist_em`

**功能**：东方财富网-数据中心-资金流向-行业资金流-行业历史资金流

**调用签名**：`ak.stock_fund_flow_sector_hist_em(symbol: str='汽车服务')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="汽车服务" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 注意单位：% |
| `主力净流入-净额` | float64 | - |
| `主力净流入-净占比` | float64 | 注意单位：% |
| `超大单净流入-净额` | float64 | - |
| `超大单净流入-净占比` | float64 | 注意单位：% |
| `大单净流入-净额` | float64 | - |
| `大单净流入-净占比` | float64 | 注意单位：% |
| `中单净流入-净额` | float64 | - |
| `中单净流入-净占比` | float64 | 注意单位：% |
| `小单净流入-净额` | float64 | - |
| `小单净流入-净占比` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定行业的行业历史资金流数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:1021](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L1021)；[官方登记的源站页面](https://data.eastmoney.com/bkzj/BK1034.html)。

<a id="stock_fund_flow_sector_rank_em"></a>

#### `stock_fund_flow_sector_rank_em`

**功能**：东方财富网-数据中心-资金流向-板块资金流-排名

**调用签名**：`ak.stock_fund_flow_sector_rank_em(indicator: str='今日', sector_type: str='行业资金流')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `indicator` | str | indicator="今日"; choice of {"今日", "5日", "10日"} |
| `sector_type` | str | sector_type="行业资金流"; choice of {"行业资金流", "概念资金流", "地域资金流"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `名称` | object | - |
| `今日涨跌幅` | float64 | 注意单位：% |
| `主力净流入-净额` | float64 | - |
| `主力净流入-净占比` | float64 | 注意单位：% |
| `超大单净流入-净额` | float64 | - |
| `超大单净流入-净占比` | float64 | 注意单位：% |
| `大单净流入-净额` | float64 | - |
| `大单净流入-净占比` | float64 | 注意单位：% |
| `中单净流入-净额` | float64 | - |
| `中单净流入-净占比` | float64 | 注意单位：% |
| `小单净流入-净额` | float64 | - |
| `小单净流入-净占比` | float64 | 注意单位：% |
| `主力净流入最大股` | str | - |

**取数范围/限制**：单次获取指定板块的指定期限的资金流排名数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:447](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L447)；[官方登记的源站页面](https://data.eastmoney.com/bkzj/hy.html)。

<a id="stock_fund_flow_sector_summary_em"></a>

#### `stock_fund_flow_sector_summary_em`

**功能**：东方财富网-数据中心-资金流向-行业资金流-xx行业个股资金流

**调用签名**：`ak.stock_fund_flow_sector_summary_em(symbol: str='电源设备', indicator: str='今日')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="电源设备" |
| `indicator` | str | indicator="今日"; choice of {"今日", "5日", "10日"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `今日涨跌幅` | float64 | 注意单位：% |
| `今日主力净流入-净额` | float64 | - |
| `今日主力净流入-净占比` | float64 | 注意单位：% |
| `今日超大单净流入-净额` | float64 | - |
| `今日超大单净流入-净占比` | float64 | 注意单位：% |
| `今日大单净流入-净额` | float64 | - |
| `今日大单净流入-净占比` | float64 | 注意单位：% |
| `今日中单净流入-净额` | float64 | - |
| `今日中单净流入-净占比` | float64 | 注意单位：% |
| `今日小单净流入-净额` | float64 | - |
| `今日小单净流入-净占比` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定 symbol 的个股资金流

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_fund_em.py:738](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_fund_em.py#L738)；[官方登记的源站页面](https://data.eastmoney.com/bkzj/BK1034.html)。

<a id="stock_hk_ggt_components_em"></a>

#### `stock_hk_ggt_components_em`

**功能**：东方财富网-行情中心-港股市场-港股通成份股

**调用签名**：`ak.stock_hk_ggt_components_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | 注意单位：HKD |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | - |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |
| `成交量` | float64 | 注意单位：股 |
| `成交额` | float64 | 注意单位：港元 |

**取数范围/限制**：单次获取所有港股通成份股数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`33.push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_em.py:118](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_em.py#L118)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#hk_components)。

<a id="stock_hsgt_fund_flow_summary_em"></a>

#### `stock_hsgt_fund_flow_summary_em`

**功能**：东方财富网-数据中心-资金流向-沪深港通资金流向

**调用签名**：`ak.stock_hsgt_fund_flow_summary_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `交易日` | object | - |
| `类型` | str | - |
| `板块` | str | - |
| `资金方向` | str | - |
| `交易状态` | int64 | 3 为收盘 |
| `成交净买额` | float64 | 注意单位：亿元 |
| `资金净流入` | float64 | 注意单位：亿元 |
| `当日资金余额` | float64 | 注意单位：亿元 |
| `上涨数` | int64 | - |
| `持平数` | int64 | - |
| `下跌数` | int64 | - |
| `相关指数` | str | - |
| `指数涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次获取沪深港通资金流向数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_em.py:42](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_em.py#L42)；[官方登记的源站页面](https://data.eastmoney.com/hsgt/index.html#lssj)。

<a id="stock_hsgt_fund_min_em"></a>

#### `stock_hsgt_fund_min_em`

**功能**：东方财富-数据中心-沪深港通-市场概括-分时数据

**调用签名**：`ak.stock_hsgt_fund_min_em(symbol: str='北向资金')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="北向资金"; choice of {"北向资金", "南向资金"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 日期 |
| `时间` | str | 时间 |
| `沪股通` | float64 | 注意单位：万元 |
| `深股通` | float64 | 注意单位：万元 |
| `北向资金` | float64 | 注意单位：万元 |
| `港股通（沪）` | float64 | 注意单位：万元 |
| `港股通（深）` | float64 | 注意单位：万元 |
| `南向资金` | float64 | 注意单位：万元 |

**取数范围/限制**：单次返回指定 symbol 的所有数据；20240513起数据源不再提供数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_min_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_min_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/hsgt/hsgtDetail/scgk.html)。

<a id="stock_hsgt_hist_em"></a>

#### `stock_hsgt_hist_em`

**功能**：东方财富网-数据中心-资金流向-沪深港通资金流向-沪深港通历史数据

**调用签名**：`ak.stock_hsgt_hist_em(symbol: str='北向资金')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="北向资金"; choice of {"北向资金", "沪股通", "深股通", "南向资金", "港股通沪", "港股通深"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `当日成交净买额` | float64 | 注意单位：亿元 |
| `买入成交额` | float64 | 注意单位：亿元 |
| `卖出成交额` | float64 | 注意单位：亿元 |
| `历史累计净买额` | float64 | 注意单位：万亿元 |
| `当日资金流入` | float64 | 注意单位：亿元 |
| `当日余额` | float64 | 注意单位：亿元 |
| `持股市值` | float64 | 注意单位：元 |
| `领涨股` | str | - |
| `领涨股-涨跌幅` | float64 | 注意单位：% |
| `沪深300` | float64 | - |
| `沪深300-涨跌幅` | float64 | 注意单位：% |
| `领涨股-代码` | str | - |
| `恒生指数` | float64 | - |
| `恒生指数-涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次获取指定 symbol 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_em.py:957](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_em.py#L957)；[官方登记的源站页面](https://data.eastmoney.com/hsgt/index.html)。

<a id="stock_hsgt_individual_detail_em"></a>

#### `stock_hsgt_individual_detail_em`

**功能**：东方财富网-数据中心-沪深港通-沪深港通持股-具体股票-个股详情

**调用签名**：`ak.stock_hsgt_individual_detail_em(symbol: str='002008', start_date: str='20240801', end_date: str='20240816')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="002008" |
| `start_date` | str | start_date="20240801"；需在上游保留的日期范围内 |
| `end_date` | str | end_date="20240816"；需在上游保留的日期范围内 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `持股日期` | object | - |
| `当日收盘价` | float64 | 注意单位：元 |
| `当日涨跌幅` | float64 | 注意单位：% |
| `机构名称` | str | - |
| `持股数量` | int64 | 注意单位：股 |
| `持股市值` | float64 | 注意单位：元 |
| `持股数量占A股百分比` | float64 | 注意单位：% |
| `持股市值变化-1日` | float64 | 注意单位：元 |
| `持股市值变化-5日` | float64 | 注意单位：元 |
| `持股市值变化-10日` | float64 | 注意单位：元 |

**补充说明**：部分北向持股明细仅有历史数据；官方更新日志说明相关明细数据止于 2024-09-30，不能理解为仍在每日更新。

**取数范围/限制**：单次获取指定 symbol 在 start_date 和 end_date 之间的所有数据；上游只保留一段时间内的数据，A 股标的的北向持股明细止于 2024-09-30，超出范围时报错

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_em.py:1271](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_em.py#L1271)；[官方登记的源站页面](http://data.eastmoney.com/hsgtcg/StockHdStatistics/002008.html(示例))。

<a id="stock_hsgt_individual_em"></a>

#### `stock_hsgt_individual_em`

**功能**：东方财富网-数据中心-沪深港通-沪深港通持股-具体股票

**调用签名**：`ak.stock_hsgt_individual_em(symbol: str='002008')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="002008"；支持港股和A股 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `持股日期` | str | - |
| `当日收盘价` | float64 | 注意单位：元 |
| `当日涨跌幅` | float64 | 注意单位：% |
| `持股数量` | int64 | 注意单位：股 |
| `持股市值` | float64 | 注意单位：元 |
| `持股数量占A股百分比` | float64 | 注意单位：% |
| `今日增持股数` | float64 | 注意单位：股 |
| `今日增持资金` | float64 | 注意单位：元 |
| `今日持股市值变化` | float64 | 注意单位：元 |
| `持股市值变化-1日` | float64 | 注意单位：港元 |
| `持股市值变化-5日` | float64 | 注意单位：港元 |
| `持股市值变化-10日` | float64 | 注意单位：港元 |

**取数范围/限制**：单次获取指定 symbol 的截至 20240816 的数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_em.py:1256](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_em.py#L1256)；[官方登记的源站页面](https://data.eastmoney.com/hsgt/StockHdDetail/002008.html)。

<a id="stock_hsgt_institution_statistics_em"></a>

#### `stock_hsgt_institution_statistics_em`

**功能**：东方财富网-数据中心-沪深港通-沪深港通持股-机构排行

**调用签名**：`ak.stock_hsgt_institution_statistics_em(market: str='北向持股', start_date: str='20240812', end_date: str='20240816')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `market` | str | market="北向持股"; choice of {"北向持股", "沪股通持股", "深股通持股", "南向持股"} |
| `start_date` | str | start_date="20240812"；需在上游保留的日期范围内 |
| `end_date` | str | end_date="20240816"；需在上游保留的日期范围内 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `持股日期` | object | - |
| `机构名称` | str | - |
| `持股只数` | float64 | 注意单位：只 |
| `持股市值` | float64 | 注意单位：元；南向持股单位为：港元 |
| `持股市值变化-1日` | float64 | 注意单位：元；南向持股单位为：港元 |
| `持股市值变化-5日` | float64 | 注意单位：元；南向持股单位为：港元 |
| `持股市值变化-10日` | float64 | 注意单位：元；南向持股单位为：港元 |

**补充说明**：查询区间超过上游保留范围可能报 APIError；北向持股相关明细不应视为仍在每日更新的数据源。

**取数范围/限制**：单次获取指定 market 在 start_date 和 end_date 之间的所有数据；上游只保留一段时间内的数据，北向持股（含沪股通、深股通）自 2024-08-19 起不再每日披露，数据止于 2024-09-30，超出范围时报错

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_em.py:661](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_em.py#L661)；[官方登记的源站页面](http://data.eastmoney.com/hsgtcg/InstitutionStatistics.aspx)。

<a id="stock_hsgt_stock_statistics_em"></a>

#### `stock_hsgt_stock_statistics_em`

**功能**：东方财富网-数据中心-沪深港通-沪深港通持股-每日个股统计

**调用签名**：`ak.stock_hsgt_stock_statistics_em(symbol: str='南向持股', start_date: str='20240110', end_date: str='20240110')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="南向持股"; choice of {"南向持股", "北向持股", "沪股通持股", "深股通持股"} |
| `start_date` | str | start_date="20261112"；此处指定近期交易日 |
| `end_date` | str | end_date="20261112"；此处指定近期交易日 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `持股日期` | object | - |
| `股票代码` | str | - |
| `股票简称` | str | - |
| `当日收盘价` | float64 | 注意单位：元；南向持股单位为：港元 |
| `当日涨跌幅` | float64 | 注意单位：% |
| `持股数量` | float64 | 注意单位：万股 |
| `持股市值` | float64 | 注意单位：万元 |
| `持股数量占发行股百分比` | float64 | 注意单位：% |
| `持股市值变化-1日` | float64 | 注意单位：元 |
| `持股市值变化-5日` | float64 | 注意单位：元 |
| `持股市值变化-10日` | float64 | 注意单位：元 |

**取数范围/限制**：单次获取指定 market 的 start_date 和 end_date 之间的所有数据，该接口只能获取近期的数据；北向资金自 2024-08-19 起不再披露每日持股，北向、沪股通、深股通的报表已停止服务，调用时抛出 APIError，目前只有南向持股可用

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_hsgt_em.py:195](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_hsgt_em.py#L195)；[官方登记的源站页面](http://data.eastmoney.com/hsgtcg/StockStatistics.aspx)。

<a id="stock_lhb_detail_em"></a>

#### `stock_lhb_detail_em`

**功能**：东方财富网-数据中心-龙虎榜单-龙虎榜详情

**调用签名**：`ak.stock_lhb_detail_em(start_date: str='20230403', end_date: str='20230417')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_date` | str | start_date="20220314" |
| `end_date` | str | end_date="20220315" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `上榜日` | object | - |
| `解读` | str | - |
| `收盘价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `龙虎榜净买额` | float64 | 注意单位：元 |
| `龙虎榜买入额` | float64 | 注意单位：元 |
| `龙虎榜卖出额` | float64 | 注意单位：元 |
| `龙虎榜成交额` | float64 | 注意单位：元 |
| `市场总成交额` | int64 | 注意单位：元 |
| `净买额占总成交比` | float64 | 注意单位：% |
| `成交额占总成交比` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |
| `流通市值` | float64 | 注意单位：元 |
| `上榜原因` | str | - |
| `上榜后1日` | float64 | 注意单位：% |
| `上榜后2日` | float64 | 注意单位：% |
| `上榜后5日` | float64 | 注意单位：% |
| `上榜后10日` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/stock/tradedetail.html)。

<a id="stock_lhb_hyyyb_em"></a>

#### `stock_lhb_hyyyb_em`

**功能**：东方财富网-数据中心-龙虎榜单-每日活跃营业部

**调用签名**：`ak.stock_lhb_hyyyb_em(start_date: str='20261113', end_date: str='20261113')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_date` | str | start_date="20220311" |
| `end_date` | str | end_date="20220315" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `营业部名称` | str | - |
| `上榜日` | object | - |
| `买入个股数` | float64 | - |
| `卖出个股数` | float64 | - |
| `买入总金额` | float64 | 注意单位：元 |
| `卖出总金额` | float64 | 注意单位：元 |
| `总买卖净额` | float64 | 注意单位：元 |
| `买入股票` | str | - |
| `营业部代码` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:420](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L420)；[官方登记的源站页面](https://data.eastmoney.com/stock/hyyyb.html)。

<a id="stock_lhb_jgmmtj_em"></a>

#### `stock_lhb_jgmmtj_em`

**功能**：东方财富网-数据中心-龙虎榜单-机构买卖每日统计

**调用签名**：`ak.stock_lhb_jgmmtj_em(start_date: str='20240417', end_date: str='20240430')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_date` | str | start_date="20240417" |
| `end_date` | str | end_date="20240430" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `收盘价` | float64 | - |
| `涨跌幅` | float64 | - |
| `买方机构数` | float64 | - |
| `卖方机构数` | float64 | - |
| `机构买入总额` | float64 | 注意单位：元 |
| `机构卖出总额` | float64 | 注意单位：元 |
| `机构买入净额` | float64 | 注意单位：元 |
| `市场总成交额` | float64 | 注意单位：元 |
| `机构净买额占总成交额比` | float64 | - |
| `换手率` | float64 | - |
| `流通市值` | float64 | 注意单位：亿元 |
| `上榜原因` | str | - |
| `上榜日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:222](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L222)；[官方登记的源站页面](https://data.eastmoney.com/stock/jgmmtj.html)。

<a id="stock_lhb_jgstatistic_em"></a>

#### `stock_lhb_jgstatistic_em`

**功能**：东方财富网-数据中心-龙虎榜单-机构席位追踪

**调用签名**：`ak.stock_lhb_jgstatistic_em(symbol: str='近一月')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `收盘价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `龙虎榜成交金额` | float64 | 注意单位：元 |
| `上榜次数` | int64 | - |
| `机构买入额` | float64 | 注意单位：元 |
| `机构买入次数` | int64 | - |
| `机构卖出额` | float64 | 注意单位：元 |
| `机构卖出次数` | int64 | - |
| `机构净买额` | float64 | 注意单位：元 |
| `近1个月涨跌幅` | float64 | 注意单位：% |
| `近3个月涨跌幅` | float64 | 注意单位：% |
| `近6个月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:323](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L323)；[官方登记的源站页面](https://data.eastmoney.com/stock/jgstatistic.html)。

<a id="stock_lhb_stock_detail_date_em"></a>

#### `stock_lhb_stock_detail_date_em`

**功能**：东方财富网-数据中心-龙虎榜单-指定股票历次登上龙虎榜的日期，可作为 stock_lhb_stock_detail_em 的 date 参数

**调用签名**：`ak.stock_lhb_stock_detail_date_em(symbol: str='600077')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600077"；股票代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `交易日` | object | - |

**取数范围/限制**：单次返回指定股票的全部上榜日期

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:707](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L707)；[官方登记的源站页面](https://data.eastmoney.com/stock/tradedetail.html)。

<a id="stock_lhb_stock_detail_em"></a>

#### `stock_lhb_stock_detail_em`

**功能**：东方财富网-数据中心-龙虎榜单-个股龙虎榜详情

**调用签名**：`ak.stock_lhb_stock_detail_em(symbol: str='000788', date: str='20220315', flag: str='卖出')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="600077"; |
| `date` | str | date="20220310"；需要通过 ak.stock_lhb_stock_detail_date_em(symbol="600077") 接口获取相应股票的有龙虎榜详情数据的日期 |
| `flag` | str | flag="卖出"; choice of {"买入", "卖出"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `交易营业部名称` | str | - |
| `买入金额` | float64 | - |
| `买入金额-占总成交比例` | float64 | - |
| `卖出金额` | float64 | - |
| `卖出金额-占总成交比例` | float64 | - |
| `净额` | float64 | - |
| `类型` | str | 该字段主要处理多种龙虎榜标准问题 |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:747](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L747)；[官方登记的源站页面](https://data.eastmoney.com/stock/lhb/600077.html)。

<a id="stock_lhb_stock_statistic_em"></a>

#### `stock_lhb_stock_statistic_em`

**功能**：东方财富网-数据中心-龙虎榜单-个股上榜统计

**调用签名**：`ak.stock_lhb_stock_statistic_em(symbol: str='近一月')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最近上榜日` | object | - |
| `收盘价` | float64 | - |
| `涨跌幅` | float64 | - |
| `上榜次数` | int64 | - |
| `龙虎榜净买额` | float64 | - |
| `龙虎榜买入额` | float64 | - |
| `龙虎榜卖出额` | float64 | - |
| `龙虎榜总成交额` | float64 | - |
| `买方机构次数` | int64 | - |
| `卖方机构次数` | int64 | - |
| `机构买入净额` | float64 | - |
| `机构买入总额` | float64 | - |
| `机构卖出总额` | float64 | - |
| `近1个月涨跌幅` | float64 | - |
| `近3个月涨跌幅` | float64 | - |
| `近6个月涨跌幅` | float64 | - |
| `近1年涨跌幅` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:136](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L136)；[官方登记的源站页面](https://data.eastmoney.com/stock/tradedetail.html)。

<a id="stock_lhb_traderstatistic_em"></a>

#### `stock_lhb_traderstatistic_em`

**功能**：东方财富网-数据中心-龙虎榜单-营业部统计

**调用签名**：`ak.stock_lhb_traderstatistic_em(symbol: str='近一月')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `营业部名称` | str | - |
| `龙虎榜成交金额` | float64 | - |
| `上榜次数` | int64 | - |
| `买入额` | float64 | 注意单位：元 |
| `买入次数` | int64 | - |
| `卖出额` | float64 | 注意单位：元 |
| `卖出次数` | int64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:633](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L633)；[官方登记的源站页面](https://data.eastmoney.com/stock/traderstatistic.html)。

<a id="stock_lhb_yyb_detail_em"></a>

#### `stock_lhb_yyb_detail_em`

**功能**：东方财富网-数据中心-龙虎榜单-营业部历史交易明细-营业部交易明细

**调用签名**：`ak.stock_lhb_yyb_detail_em(symbol: str='10188715')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="10026729"；营业部代码，通过 ak.stock_lhb_hyyyb_em() 接口获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `营业部代码` | str | - |
| `营业部名称` | str | - |
| `营业部简称` | str | - |
| `交易日期` | object | - |
| `股票代码` | str | - |
| `股票名称` | str | - |
| `涨跌幅` | float64 | 注意单位：% |
| `买入金额` | float64 | 注意单位：元 |
| `卖出金额` | float64 | 注意单位：元 |
| `净额` | float64 | 注意单位：元 |
| `上榜原因` | str | - |
| `1日后涨跌幅` | float64 | 注意单位：% |
| `2日后涨跌幅` | float64 | 注意单位：% |
| `3日后涨跌幅` | float64 | 注意单位：% |
| `5日后涨跌幅` | float64 | 注意单位：% |
| `10日后涨跌幅` | float64 | 注意单位：% |
| `20日后涨跌幅` | float64 | 注意单位：% |
| `30日后涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定营业部的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:874](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L874)；[官方登记的源站页面](https://data.eastmoney.com/stock/lhb/yyb/10188715.html)。

<a id="stock_lhb_yybph_em"></a>

#### `stock_lhb_yybph_em`

**功能**：东方财富网-数据中心-龙虎榜单-营业部排行

**调用签名**：`ak.stock_lhb_yybph_em(symbol: str='近一月')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="近一月"; choice of {"近一月", "近三月", "近六月", "近一年"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `营业部名称` | str | - |
| `上榜后1天-买入次数` | int64 | - |
| `上榜后1天-平均涨幅` | float64 | 注意单位：% |
| `上榜后1天-上涨概率` | float64 | 注意单位：% |
| `上榜后2天-买入次数` | int64 | - |
| `上榜后2天-平均涨幅` | float64 | 注意单位：% |
| `上榜后2天-上涨概率` | float64 | 注意单位：% |
| `上榜后3天-买入次数` | int64 | - |
| `上榜后3天-平均涨幅` | float64 | 注意单位：% |
| `上榜后3天-上涨概率` | float64 | 注意单位：% |
| `上榜后5天-买入次数` | int64 | - |
| `上榜后5天-平均涨幅` | float64 | 注意单位：% |
| `上榜后5天-上涨概率` | float64 | 注意单位：% |
| `上榜后10天-买入次数` | int64 | - |
| `上榜后10天-平均涨幅` | float64 | 注意单位：% |
| `上榜后10天-上涨概率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_lhb_em.py:498](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_lhb_em.py#L498)；[官方登记的源站页面](https://data.eastmoney.com/stock/yybph.html)。

<a id="stock_margin_account_info"></a>

#### `stock_margin_account_info`

**功能**：东方财富网-数据中心-融资融券-融资融券账户统计-两融账户信息

**调用签名**：`ak.stock_margin_account_info()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `融资余额` | float64 | 注意单位：亿 |
| `融券余额` | float64 | 注意单位：亿 |
| `融资买入额` | float64 | 注意单位：亿 |
| `融券卖出额` | float64 | 注意单位：亿 |
| `证券公司数量` | float64 | 注意单位：家 |
| `营业部数量` | float64 | 注意单位：家 |
| `个人投资者数量` | float64 | 注意单位：万名 |
| `机构投资者数量` | float64 | 注意单位：家 |
| `参与交易的投资者数量` | float64 | 注意单位：名 |
| `有融资融券负债的投资者数量` | float64 | 注意单位：名 |
| `担保物总价值` | float64 | 注意单位：亿 |
| `平均维持担保比例` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/stock/flow/stock_margin_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/stock/flow/stock_margin_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/rzrq/zhtjday.html)。

<a id="category-macro"></a>

## 宏观经济：103 个

<a id="macro_australia_bank_rate"></a>

### `macro_australia_bank_rate`

**功能**：东方财富-经济数据-澳大利亚-央行公布利率决议

**调用签名**：`ak.macro_australia_bank_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_australia.py:309](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_australia.py#L309)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_5_6.html)。

<a id="macro_australia_cpi_qoq"></a>

### `macro_australia_cpi_qoq`

**功能**：东方财富-经济数据-澳大利亚-消费者物价指数季率

**调用签名**：`ak.macro_australia_cpi_qoq()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_australia.py:211](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_australia.py#L211)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_5_4.html)。

<a id="macro_australia_cpi_yoy"></a>

### `macro_australia_cpi_yoy`

**功能**：东方财富-经济数据-澳大利亚-消费者物价指数年率

**调用签名**：`ak.macro_australia_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_australia.py:260](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_australia.py#L260)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_5_5.html)。

<a id="macro_australia_ppi_qoq"></a>

### `macro_australia_ppi_qoq`

**功能**：东方财富-经济数据-澳大利亚-生产者物价指数季率

**调用签名**：`ak.macro_australia_ppi_qoq()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_australia.py:162](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_australia.py#L162)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_5_3.html)。

<a id="macro_australia_retail_sales_mom"></a>

### `macro_australia_retail_sales_mom`

**功能**：东方财富-经济数据-澳大利亚-零售销售月率

**调用签名**：`ak.macro_australia_retail_sales_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_australia.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_australia.py#L15)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_5_0.html)。

<a id="macro_australia_trade"></a>

### `macro_australia_trade`

**功能**：东方财富-经济数据-澳大利亚-贸易帐

**调用签名**：`ak.macro_australia_trade()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：亿澳元 |
| `现值` | float64 | 注意单位：亿澳元 |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_australia.py:64](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_australia.py#L64)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_5_1.html)。

<a id="macro_australia_unemployment_rate"></a>

### `macro_australia_unemployment_rate`

**功能**：东方财富-经济数据-澳大利亚-失业率

**调用签名**：`ak.macro_australia_unemployment_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_australia.py:113](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_australia.py#L113)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_5_2.html)。

<a id="macro_canada_bank_rate"></a>

### `macro_canada_bank_rate`

**功能**：东方财富-经济数据-加拿大-央行公布利率决议

**调用签名**：`ak.macro_canada_bank_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:207](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L207)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_4.html)。

<a id="macro_canada_core_cpi_mom"></a>

### `macro_canada_core_cpi_mom`

**功能**：东方财富-经济数据-加拿大-核心消费者物价指数月率

**调用签名**：`ak.macro_canada_core_cpi_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:303](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L303)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_6.html)。

<a id="macro_canada_core_cpi_yoy"></a>

### `macro_canada_core_cpi_yoy`

**功能**：东方财富-经济数据-加拿大-核心消费者物价指数年率

**调用签名**：`ak.macro_canada_core_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:255](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L255)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_5.html)。

<a id="macro_canada_cpi_mom"></a>

### `macro_canada_cpi_mom`

**功能**：东方财富-经济数据-加拿大-消费者物价指数月率

**调用签名**：`ak.macro_canada_cpi_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:399](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L399)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_8.html)。

<a id="macro_canada_cpi_yoy"></a>

### `macro_canada_cpi_yoy`

**功能**：东方财富-经济数据-加拿大-消费者物价指数年率

**调用签名**：`ak.macro_canada_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:351](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L351)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_7.html)。

<a id="macro_canada_gdp_mom"></a>

### `macro_canada_gdp_mom`

**功能**：东方财富-经济数据-加拿大-GDP 月率

**调用签名**：`ak.macro_canada_gdp_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:447](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L447)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_9.html)。

<a id="macro_canada_house_starts"></a>

### `macro_canada_house_starts`

**功能**：东方财富-经济数据-加拿大-新屋开工

**调用签名**：`ak.macro_canada_house_starts()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：万 |
| `现值` | float64 | 注意单位：万 |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L15)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_0.html)。

<a id="macro_canada_retail_sales_mom"></a>

### `macro_canada_retail_sales_mom`

**功能**：东方财富-经济数据-加拿大-零售销售月率

**调用签名**：`ak.macro_canada_retail_sales_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:159](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L159)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_3.html)。

<a id="macro_canada_trade"></a>

### `macro_canada_trade`

**功能**：东方财富-经济数据-加拿大-贸易帐

**调用签名**：`ak.macro_canada_trade()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：亿加元 |
| `现值` | float64 | 注意单位：亿加元 |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:111](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L111)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_2.html)。

<a id="macro_canada_unemployment_rate"></a>

### `macro_canada_unemployment_rate`

**功能**：东方财富-经济数据-加拿大-失业率

**调用签名**：`ak.macro_canada_unemployment_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_canada.py:63](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_canada.py#L63)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_7_1.html)。

<a id="macro_china_agricultural_index"></a>

### `macro_china_agricultural_index`

**功能**：农副指数数据，数据区间从 20111205-至今

**调用签名**：`ak.macro_china_agricultural_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:824](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L824)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00662543.html)。

<a id="macro_china_agricultural_product"></a>

### `macro_china_agricultural_product`

**功能**：农产品批发价格总指数，数据区间从 20050927-至今

**调用签名**：`ak.macro_china_agricultural_product()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:755](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L755)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00009274.html)。

<a id="macro_china_bank_financing"></a>

### `macro_china_bank_financing`

**功能**：银行理财产品发行数量，数据区间从 2000 一月-至今

**调用签名**：`ak.macro_china_bank_financing()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:505](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L505)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI01516267.html)。

<a id="macro_china_bdti_index"></a>

### `macro_china_bdti_index`

**功能**：原油运输指数数据，数据区间从 20011227-至今

**调用签名**：`ak.macro_china_bdti_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1310](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1310)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00107668.html)。

<a id="macro_china_bsi_index"></a>

### `macro_china_bsi_index`

**功能**：超灵便型船运价指数数据，数据区间从 20060103-至今

**调用签名**：`ak.macro_china_bsi_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1379](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1379)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00107667.html)。

<a id="macro_china_cgpi"></a>

### `macro_china_cgpi`

**功能**：东方财富-经济数据一览-中国-企业商品价格指数，数据区间从 20050101-至今

**调用签名**：`ak.macro_china_cgpi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `总指数-指数值` | float64 | - |
| `总指数-同比增长` | float64 | 注意单位：% |
| `总指数-环比增长` | float64 | 注意单位：% |
| `农产品-指数值` | float64 | - |
| `农产品-同比增长` | float64 | 注意单位：% |
| `农产品-环比增长` | float64 | 注意单位：% |
| `矿产品-指数值` | float64 | - |
| `矿产品-同比增长` | float64 | 注意单位：% |
| `矿产品-环比增长` | float64 | 注意单位：% |
| `煤油电-指数值` | float64 | - |
| `煤油电-同比增长` | float64 | 注意单位：% |
| `煤油电-环比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:39](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L39)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/qyspjg.html)。

<a id="macro_china_commodity_price_index"></a>

### `macro_china_commodity_price_index`

**功能**：大宗商品价格数据，数据区间从 20111205-至今

**调用签名**：`ak.macro_china_commodity_price_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:962](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L962)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00662535.html)。

<a id="macro_china_construction_index"></a>

### `macro_china_construction_index`

**功能**：建材指数数据，数据区间从 20111205-至今

**调用签名**：`ak.macro_china_construction_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1100](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1100)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00662541.html)。

<a id="macro_china_construction_price_index"></a>

### `macro_china_construction_price_index`

**功能**：建材价格指数数据，数据区间从 20100615-至今

**调用签名**：`ak.macro_china_construction_price_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1172](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1172)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00237146.html)。

<a id="macro_china_consumer_confidence"></a>

### `macro_china_consumer_confidence`

**功能**：东方财富网-消费者信心指数

**调用签名**：`ak.macro_china_consumer_confidence()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `消费者信心指数-指数值` | float64 | - |
| `消费者信心指数-同比增长` | float64 | 注意单位：% |
| `消费者信心指数-环比增长` | float64 | 注意单位：% |
| `消费者满意指数-指数值` | float64 | - |
| `消费者满意指数-同比增长` | float64 | 注意单位：% |
| `消费者满意指数-环比增长` | float64 | 注意单位：% |
| `消费者预期指数-指数值` | float64 | - |
| `消费者预期指数-同比增长` | float64 | 注意单位：% |
| `消费者预期指数-环比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2396](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2396)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/xfzxx.html)。

<a id="macro_china_consumer_goods_retail"></a>

### `macro_china_consumer_goods_retail`

**功能**：东方财富-经济数据-社会消费品零售总额

**调用签名**：`ak.macro_china_consumer_goods_retail()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | float64 | 注意单位：亿元 |
| `同比增长` | float64 | 注意单位：% |
| `环比增长` | float64 | 注意单位：% |
| `累计` | float64 | 注意单位：亿元 |
| `累计-同比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2614](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2614)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/xfp.html)。

<a id="macro_china_cpi"></a>

### `macro_china_cpi`

**功能**：中国居民消费价格指数，数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_cpi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `全国-当月` | float64 | - |
| `全国-同比增长` | float64 | 注意单位：% |
| `全国-环比增长` | float64 | 注意单位：% |
| `全国-累计` | float64 | - |
| `城市-当月` | float64 | - |
| `城市-同比增长` | float64 | 注意单位：% |
| `城市-环比增长` | float64 | 注意单位：% |
| `城市-累计` | float64 | - |
| `农村-当月` | float64 | - |
| `农村-同比增长` | float64 | 注意单位：% |
| `农村-环比增长` | float64 | 注意单位：% |
| `农村-累计` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1848](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1848)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/cpi.html)。

<a id="macro_china_customs_trade"></a>

### `macro_china_customs_trade`

**功能**：中国海关进出口增减情况一览表，数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_customs_trade()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月出口额-金额` | float64 | 注意单位：亿美元 |
| `当月出口额-同比增长` | float64 | 注意单位：% |
| `当月出口额-环比增长` | float64 | 注意单位：% |
| `当月进口额-金额` | float64 | 注意单位：亿美元 |
| `当月进口额-同比增长` | float64 | 注意单位：% |
| `当月进口额-环比增长` | float64 | 注意单位：% |
| `累计出口额-金额` | float64 | 注意单位：亿美元 |
| `累计出口额-同比增长` | float64 | 注意单位：% |
| `累计进口额-金额` | float64 | 注意单位：亿美元 |
| `累计进口额-同比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2151](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2151)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hgjck.html)。

<a id="macro_china_deposit"></a>

### `macro_china_deposit`

**功能**：本外币存款，数据区间从 200802 至今，月度数据

**调用签名**：`ak.macro_china_deposit()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | float64 | 注意单位：亿元 |
| `同比增长` | float64 | 注意单位：% |
| `环比增长` | float64 | 注意单位：% |
| `累计` | float64 | 注意单位：亿元 |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2346](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2346)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/wbck.html)。

<a id="macro_china_energy_index"></a>

### `macro_china_energy_index`

**功能**：能源指数数据，数据区间从 20111205-至今

**调用签名**：`ak.macro_china_energy_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:893](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L893)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00662539.html)。

<a id="macro_china_enterprise_boom_index"></a>

### `macro_china_enterprise_boom_index`

**功能**：中国企业景气及企业家信心指数数据，数据区间从 2005 一季度-至今

**调用签名**：`ak.macro_china_enterprise_boom_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `季度` | str | 日期 |
| `企业景气指数-指数` | float64 | - |
| `企业景气指数-同比` | float64 | 注意单位：% |
| `企业景气指数-环比` | float64 | 注意单位：% |
| `企业家信心指数-指数` | float64 | - |
| `企业家信心指数-同比` | float64 | 注意单位：% |
| `企业家信心指数-环比` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:394](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L394)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/qyjqzs.html)。

<a id="macro_china_fdi"></a>

### `macro_china_fdi`

**功能**：东方财富-经济数据一览-中国-外商直接投资数据，数据区间从 200801-202307

**调用签名**：`ak.macro_china_fdi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | int64 | - |
| `当月-同比增长` | float64 | 注意单位：美元 |
| `当月-环比增长` | float64 | 注意单位：% |
| `累计` | float64 | 注意单位：美元 |
| `累计-同比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:133](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L133)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/fdi.html)。

<a id="macro_china_fiscal_revenue"></a>

### `macro_china_fiscal_revenue`

**功能**：中国财政收入，数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_fiscal_revenue()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | float64 | 注意单位：亿元 |
| `当月-同比增长` | float64 | 注意单位：% |
| `当月-环比增长` | float64 | 注意单位：% |
| `累计` | float64 | 注意单位：亿元 |
| `累计-同比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2241](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2241)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/czsr.html)。

<a id="macro_china_fixed_asset_investment"></a>

### `macro_china_fixed_asset_investment`

**功能**：中国城镇固定资产投资，数据区间从 200802 至今，月度数据

**调用签名**：`ak.macro_china_fixed_asset_investment()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | float64 | 注意单位：亿元 |
| `同比增长` | float64 | 注意单位：% |
| `环比增长` | float64 | 注意单位：% |
| `自年初累计` | float64 | 注意单位：亿元 |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2101](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2101)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/gdzctz.html)。

<a id="macro_china_fx_gold_em"></a>

### `macro_china_fx_gold_em`

**功能**：中国外汇和黄金储备，数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_fx_gold_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | 年度和月份 |
| `黄金储备-数值` | float64 | 注意单位：万盎司 |
| `黄金储备-同比` | float64 | 注意单位：万盎司 |
| `黄金储备-环比` | float64 | 注意单位：万盎司 |
| `国家外汇储备-数值` | float64 | 注意单位：亿美元 |
| `国家外汇储备-同比` | float64 | 注意单位：亿美元 |
| `国家外汇储备-环比` | float64 | 注意单位：亿美元 |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1610](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1610)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/hjwh.html)。

<a id="macro_china_fx_loan"></a>

### `macro_china_fx_loan`

**功能**：外汇贷款数据，数据区间从 200802 至今，月度数据

**调用签名**：`ak.macro_china_fx_loan()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | float64 | 注意单位：亿美元 |
| `同比增长` | float64 | 注意单位：% |
| `环比增长` | float64 | 注意单位：% |
| `累计` | float64 | 注意单位：亿美元 |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2295](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2295)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/whxd.html)。

<a id="macro_china_gdp"></a>

### `macro_china_gdp`

**功能**：中国 GDP 及第一、第二、第三产业的绝对值与同比增长，按季度返回

**调用签名**：`ak.macro_china_gdp()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `季度` | str | - |
| `国内生产总值-绝对值` | float64 | 注意单位：亿元 |
| `国内生产总值-同比增长` | float64 | 注意单位：% |
| `第一产业-绝对值` | float64 | 注意单位：亿元 |
| `第一产业-同比增长` | float64 | 注意单位：% |
| `第二产业-绝对值` | float64 | 注意单位：亿元 |
| `第二产业-同比增长` | float64 | 注意单位：% |
| `第三产业-绝对值` | float64 | 注意单位：亿元 |
| `第三产业-同比增长` | float64 | 注意单位：% |

**补充说明**：注册表用途说明沿用“月度数据”的旧表述；源码输出第一列是“季度”，本报告据此更正描述。

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1924](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1924)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/gdp.html)。

<a id="macro_china_hk_building_amount"></a>

### `macro_china_hk_building_amount`

**功能**：东方财富-经济数据一览-中国香港-香港楼宇买卖合约成交金额

**调用签名**：`ak.macro_china_hk_building_amount()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：亿港元 |
| `现值` | float64 | 注意单位：亿港元 |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:135](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L135)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_6.html)。

<a id="macro_china_hk_building_volume"></a>

### `macro_china_hk_building_volume`

**功能**：东方财富-经济数据一览-中国香港-香港楼宇买卖合约数量

**调用签名**：`ak.macro_china_hk_building_volume()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:124](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L124)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_5.html)。

<a id="macro_china_hk_cpi"></a>

### `macro_china_hk_cpi`

**功能**：东方财富-经济数据一览-中国香港-消费者物价指数

**调用签名**：`ak.macro_china_hk_cpi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:69](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L69)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_0.html)。

<a id="macro_china_hk_cpi_yoy"></a>

### `macro_china_hk_cpi_yoy`

**功能**：东方财富-经济数据一览-中国香港-消费者物价指数年率

**调用签名**：`ak.macro_china_hk_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:80](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L80)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_1.html)。

<a id="macro_china_hk_gdp"></a>

### `macro_china_hk_gdp`

**功能**：东方财富-经济数据一览-中国香港-香港 GDP

**调用签名**：`ak.macro_china_hk_gdp()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：亿港元 |
| `现值` | float64 | 注意单位：亿港元 |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:102](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L102)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_3.html)。

<a id="macro_china_hk_gdp_yoy"></a>

### `macro_china_hk_gdp_yoy`

**功能**：东方财富-经济数据一览-中国香港-香港 GDP 同比

**调用签名**：`ak.macro_china_hk_gdp_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:113](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L113)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_4.html)。

<a id="macro_china_hk_ppi_yoy"></a>

### `macro_china_hk_ppi_yoy`

**功能**：东方财富-经济数据一览-中国香港-香港制造业PPI年率

**调用签名**：`ak.macro_china_hk_ppi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:157](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L157)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_8.html)。

<a id="macro_china_hk_trade_balance_yoy"></a>

### `macro_china_hk_trade_balance_yoy`

**功能**：东方财富-经济数据一览-中国香港-香港商品贸易差额年率

**调用签名**：`ak.macro_china_hk_trade_balance_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:146](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L146)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_7.html)。

<a id="macro_china_hk_unemployment_rate"></a>

### `macro_china_hk_unemployment_rate`

**功能**：东方财富-经济数据一览-中国香港-失业率

**调用签名**：`ak.macro_china_hk_unemployment_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china_hk.py:91](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china_hk.py#L91)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_8_2.html)。

<a id="macro_china_industrial_value_added"></a>

### `macro_china_industrial_value_added`

**功能**：东方财富-中国工业增加值增长，数据区间从 2008 - 至今

**调用签名**：`ak.macro_china_industrial_value_added()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `同比增长` | float64 | 注意单位：% |
| `累计增长` | float64 | 注意单位：% |
| `发布时间` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2482](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2482)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/gyzjz.html)。

<a id="macro_china_insurance_income"></a>

### `macro_china_insurance_income`

**功能**：原保险保费收入，数据区间从 200407-至今

**调用签名**：`ak.macro_china_insurance_income()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:565](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L565)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMM00088870.html)。

<a id="macro_china_lpi_index"></a>

### `macro_china_lpi_index`

**功能**：物流景气指数数据，数据区间从 20130701-至今

**调用签名**：`ak.macro_china_lpi_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1241](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1241)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00352262.html)。

<a id="macro_china_mobile_number"></a>

### `macro_china_mobile_number`

**功能**：手机出货量，数据区间从 201201-至今

**调用签名**：`ak.macro_china_mobile_number()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:625](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L625)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00225823.html)。

<a id="macro_china_money_supply_em"></a>

### `macro_china_money_supply_em`

**功能**：东方财富-经济数据-中国宏观-中国货币供应量；数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_money_supply_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | 年度和月份 |
| `货币和准货币(M2)-数量(亿元)` | float64 | - |
| `货币和准货币(M2)-同比增长` | float64 | - |
| `货币和准货币(M2)-环比增长` | float64 | - |
| `货币(M1)-数量(亿元)` | float64 | - |
| `货币(M1)-同比增长` | float64 | - |
| `货币(M1)-环比增长` | float64 | - |
| `流通中的现金(M0)-数量(亿元)` | float64 | - |
| `流通中的现金(M0)-同比增长` | float64 | - |
| `流通中的现金(M0)-环比增长` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1764](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1764)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/hbgyl.html)。

<a id="macro_china_national_tax_receipts"></a>

### `macro_china_national_tax_receipts`

**功能**：中国全国税收收入数据，数据区间从 2005 一季度-至今

**调用签名**：`ak.macro_china_national_tax_receipts()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `季度` | str | 日期 |
| `税收收入合计` | float64 | 注意单位：亿元 |
| `较上年同期` | float64 | 注意单位：% |
| `季度环比` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:463](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L463)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/nationaltaxreceipts.aspx)。

<a id="macro_china_new_financial_credit"></a>

### `macro_china_new_financial_credit`

**功能**：中国新增信贷数据数据，数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_new_financial_credit()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | float64 | 注意单位：亿元 |
| `当月-同比增长` | float64 | 注意单位：% |
| `当月-环比增长` | float64 | 注意单位：% |
| `累计` | float64 | 注意单位：亿元 |
| `累计-同比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1561](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1561)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/xzxd.html)。

<a id="macro_china_new_house_price"></a>

### `macro_china_new_house_price`

**功能**：中国新房价指数月度数据，数据区间从 201101-至今

**调用签名**：`ak.macro_china_new_house_price(city_first: str='北京', city_second: str='上海')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `city_first` | str | city_first="北京"；城市列表见目标网站 |
| `city_second` | str | city_second="上海"；城市列表见目标网站 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 日期 |
| `城市` | str | - |
| `新建商品住宅价格指数-环比` | float64 | - |
| `新建商品住宅价格指数-同比` | float64 | - |
| `新建商品住宅价格指数-定基` | float64 | - |
| `二手住宅价格指数-环比` | float64 | - |
| `二手住宅价格指数-同比` | float64 | - |
| `二手住宅价格指数-定基` | float64 | - |

**取数范围/限制**：单次返回指定城市的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:314](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L314)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/newhouse.html)。

<a id="macro_china_pmi"></a>

### `macro_china_pmi`

**功能**：采购经理人指数，数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_pmi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `制造业-指数` | float64 | - |
| `制造业-同比增长` | float64 | 注意单位：% |
| `非制造业-指数` | float64 | - |
| `非制造业-同比增长` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2048](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2048)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/pmi.html)。

<a id="macro_china_ppi"></a>

### `macro_china_ppi`

**功能**：工业品出厂价格指数，数据区间从 200601 至今，月度数据

**调用签名**：`ak.macro_china_ppi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `月份` | str | - |
| `当月` | float64 | - |
| `当月同比增长` | float64 | 注意单位：% |
| `累计` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2002](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2002)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/ppi.html)。

<a id="macro_china_real_estate"></a>

### `macro_china_real_estate`

**功能**：国家统计局-国房景气指数

**调用签名**：`ak.macro_china_real_estate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | float64 | - |
| `涨跌幅` | float64 | - |
| `近3月涨跌幅` | float64 | - |
| `近6月涨跌幅` | float64 | - |
| `近1年涨跌幅` | float64 | - |
| `近2年涨跌幅` | float64 | - |
| `近3年涨跌幅` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:3112](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L3112)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/hyzs_list_EMM00121987.html)。

<a id="macro_china_reserve_requirement_ratio"></a>

### `macro_china_reserve_requirement_ratio`

**功能**：国家统计局-存款准备金率

**调用签名**：`ak.macro_china_reserve_requirement_ratio()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `公布时间` | str | XXXX年X月 |
| `生效时间` | str | XXXX年X月 |
| `大型金融机构-调整前` | float64 | 注意单位：% |
| `大型金融机构-调整后` | float64 | 注意单位：% |
| `大型金融机构-调整幅度` | float64 | 注意单位：% |
| `中小金融机构-调整前` | float64 | 注意单位：% |
| `中小金融机构-调整后` | float64 | 注意单位：% |
| `中小金融机构-调整幅度` | float64 | 注意单位：% |
| `消息公布次日指数涨跌-上证` | float64 | 注意单位：% |
| `消息公布次日指数涨跌-深证` | float64 | 注意单位：% |
| `备注` | str | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:2529](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L2529)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/ckzbj.html)。

<a id="macro_china_stock_market_cap"></a>

### `macro_china_stock_market_cap`

**功能**：全国股票交易统计表，数据区间从 200801 至今，月度数据

**调用签名**：`ak.macro_china_stock_market_cap()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `数据日期` | str | 年度和月份 |
| `发行总股本-上海` | float64 | 注意单位：亿元 |
| `发行总股本-深圳` | float64 | 注意单位：亿元 |
| `市价总值-上海` | float64 | 注意单位：亿元 |
| `市价总值-深圳` | float64 | 注意单位：亿元 |
| `成交金额-上海` | float64 | 注意单位：亿元 |
| `成交金额-深圳` | float64 | 注意单位：亿元 |
| `成交量-上海` | float64 | - |
| `成交量-深圳` | float64 | - |
| `A股最高综合股价指数-上海` | float64 | - |
| `A股最高综合股价指数-深圳` | float64 | - |
| `A股最低综合股价指数-上海` | float64 | - |
| `A股最低综合股价指数-深圳` | float64 | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1677](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1677)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/gpjytj.html)。

<a id="macro_china_vegetable_basket"></a>

### `macro_china_vegetable_basket`

**功能**：菜篮子产品批发价格指数，数据区间从 20050927-至今

**调用签名**：`ak.macro_china_vegetable_basket()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:686](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L686)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00009275.html)。

<a id="macro_china_yw_electronic_index"></a>

### `macro_china_yw_electronic_index`

**功能**：义乌小商品指数-电子元器件数据，数据区间从 20060911-至今

**调用签名**：`ak.macro_china_yw_electronic_index()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1031](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1031)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00055551.html)。

<a id="macro_germany_cpi_mom"></a>

### `macro_germany_cpi_mom`

**功能**：东方财富-数据中心-经济数据一览-德国-消费者物价指数月率终值

**调用签名**：`ak.macro_germany_cpi_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:81](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L81)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_1.html)。

<a id="macro_germany_cpi_yoy"></a>

### `macro_germany_cpi_yoy`

**功能**：东方财富-数据中心-经济数据一览-德国-消费者物价指数年率终值

**调用签名**：`ak.macro_germany_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:93](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L93)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_2.html)。

<a id="macro_germany_gdp"></a>

### `macro_germany_gdp`

**功能**：东方财富-数据中心-经济数据一览-德国-GDP

**调用签名**：`ak.macro_germany_gdp()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:117](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L117)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_4.html)。

<a id="macro_germany_ifo"></a>

### `macro_germany_ifo`

**功能**：东方财富-数据中心-经济数据一览-IFO商业景气指数

**调用签名**：`ak.macro_germany_ifo()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:69](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L69)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_0.html)。

<a id="macro_germany_retail_sales_mom"></a>

### `macro_germany_retail_sales_mom`

**功能**：东方财富-数据中心-经济数据一览-德国-实际零售销售月率

**调用签名**：`ak.macro_germany_retail_sales_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:129](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L129)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_5.html)。

<a id="macro_germany_retail_sales_yoy"></a>

### `macro_germany_retail_sales_yoy`

**功能**：东方财富-数据中心-经济数据一览-德国-实际零售销售年率

**调用签名**：`ak.macro_germany_retail_sales_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:141](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L141)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_6.html)。

<a id="macro_germany_trade_adjusted"></a>

### `macro_germany_trade_adjusted`

**功能**：东方财富-数据中心-经济数据一览-德国-贸易帐（季调后）

**调用签名**：`ak.macro_germany_trade_adjusted()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:105](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L105)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_3.html)。

<a id="macro_germany_zew"></a>

### `macro_germany_zew`

**功能**：东方财富-数据中心-经济数据一览-德国-ZEW 经济景气指数

**调用签名**：`ak.macro_germany_zew()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_germany.py:153](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_germany.py#L153)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_1_7.html)。

<a id="macro_japan_bank_rate"></a>

### `macro_japan_bank_rate`

**功能**：东方财富-经济数据-日本-央行公布利率决议

**调用签名**：`ak.macro_japan_bank_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_japan.py:70](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_japan.py#L70)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_3_0.html)。

<a id="macro_japan_core_cpi_yoy"></a>

### `macro_japan_core_cpi_yoy`

**功能**：东方财富-经济数据-日本-全国核心消费者物价指数年率

**调用签名**：`ak.macro_japan_core_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_japan.py:94](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_japan.py#L94)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_2.html)。

<a id="macro_japan_cpi_yoy"></a>

### `macro_japan_cpi_yoy`

**功能**：东方财富-经济数据-日本-全国消费者物价指数年率

**调用签名**：`ak.macro_japan_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_japan.py:82](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_japan.py#L82)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_3_1.html)。

<a id="macro_japan_leading_indicator"></a>

### `macro_japan_leading_indicator`

**功能**：东方财富-经济数据-日本-领先指标终值

**调用签名**：`ak.macro_japan_leading_indicator()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_japan.py:118](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_japan.py#L118)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_3_4.html)。

<a id="macro_japan_unemployment_rate"></a>

### `macro_japan_unemployment_rate`

**功能**：东方财富-经济数据-日本-失业率

**调用签名**：`ak.macro_japan_unemployment_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_japan.py:106](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_japan.py#L106)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_3.html)。

<a id="macro_shipping_bci"></a>

### `macro_shipping_bci`

**功能**：海岬型运费指数，数据区间从 19990430-至今

**调用签名**：`ak.macro_shipping_bci()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1517](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1517)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00107666.html)。

<a id="macro_shipping_bcti"></a>

### `macro_shipping_bcti`

**功能**：成品油运输指数，数据区间从 20011217-至今

**调用签名**：`ak.macro_shipping_bcti()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1550](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1550)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00107669.html)。

<a id="macro_shipping_bdi"></a>

### `macro_shipping_bdi`

**功能**：波罗的海干散货指数，数据区间从 19881019-至今

**调用签名**：`ak.macro_shipping_bdi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1528](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1528)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00107664.html)。

<a id="macro_shipping_bpi"></a>

### `macro_shipping_bpi`

**功能**：巴拿马型运费指数，数据区间从 19981231-至今

**调用签名**：`ak.macro_shipping_bpi()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_china.py:1539](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_china.py#L1539)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00107665.html)。

<a id="macro_swiss_bank_rate"></a>

### `macro_swiss_bank_rate`

**功能**：东方财富-经济数据-瑞士-央行公布利率决议

**调用签名**：`ak.macro_swiss_bank_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_swiss.py:130](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_swiss.py#L130)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_5.html)。

<a id="macro_swiss_cpi_yoy"></a>

### `macro_swiss_cpi_yoy`

**功能**：东方财富-经济数据-瑞士-消费者物价指数年率

**调用签名**：`ak.macro_swiss_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_swiss.py:94](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_swiss.py#L94)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_2.html)。

<a id="macro_swiss_gdp_qoq"></a>

### `macro_swiss_gdp_qoq`

**功能**：东方财富-经济数据-瑞士-GDP 季率

**调用签名**：`ak.macro_swiss_gdp_qoq()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_swiss.py:106](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_swiss.py#L106)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_3.html)。

<a id="macro_swiss_gdp_yoy"></a>

### `macro_swiss_gdp_yoy`

**功能**：东方财富-经济数据-瑞士-GDP 年率

**调用签名**：`ak.macro_swiss_gdp_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_swiss.py:118](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_swiss.py#L118)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_4.html)。

<a id="macro_swiss_svme"></a>

### `macro_swiss_svme`

**功能**：东方财富-经济数据-瑞士-SVME采购经理人指数

**调用签名**：`ak.macro_swiss_svme()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_swiss.py:70](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_swiss.py#L70)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_0.html)。

<a id="macro_swiss_trade"></a>

### `macro_swiss_trade`

**功能**：东方财富-经济数据-瑞士-贸易帐

**调用签名**：`ak.macro_swiss_trade()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_swiss.py:82](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_swiss.py#L82)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_2_1.html)。

<a id="macro_uk_bank_rate"></a>

### `macro_uk_bank_rate`

**功能**：东方财富-经济数据-英国-央行公布利率决议

**调用签名**：`ak.macro_uk_bank_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:106](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L106)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_3.html)。

<a id="macro_uk_core_cpi_mom"></a>

### `macro_uk_core_cpi_mom`

**功能**：东方财富-经济数据-英国-核心消费者物价指数月率

**调用签名**：`ak.macro_uk_core_cpi_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:130](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L130)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_7.html)。

<a id="macro_uk_core_cpi_yoy"></a>

### `macro_uk_core_cpi_yoy`

**功能**：东方财富-经济数据-英国-核心消费者物价指数年率

**调用签名**：`ak.macro_uk_core_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:118](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L118)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_4.html)。

<a id="macro_uk_cpi_mom"></a>

### `macro_uk_cpi_mom`

**功能**：东方财富-经济数据-英国-消费者物价指数月率

**调用签名**：`ak.macro_uk_cpi_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:154](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L154)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_7.html)。

<a id="macro_uk_cpi_yoy"></a>

### `macro_uk_cpi_yoy`

**功能**：东方财富-经济数据-英国-消费者物价指数年率

**调用签名**：`ak.macro_uk_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:142](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L142)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_6.html)。

<a id="macro_uk_gdp_qoq"></a>

### `macro_uk_gdp_qoq`

**功能**：东方财富-经济数据-英国-GDP 季率初值

**调用签名**：`ak.macro_uk_gdp_qoq()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:214](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L214)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_12.html)。

<a id="macro_uk_gdp_yoy"></a>

### `macro_uk_gdp_yoy`

**功能**：东方财富-经济数据-英国-GDP 年率初值

**调用签名**：`ak.macro_uk_gdp_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:226](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L226)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_13.html)。

<a id="macro_uk_halifax_mom"></a>

### `macro_uk_halifax_mom`

**功能**：东方财富-经济数据-英国-Halifax 房价指数月率

**调用签名**：`ak.macro_uk_halifax_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:70](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L70)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_0.html)。

<a id="macro_uk_halifax_yoy"></a>

### `macro_uk_halifax_yoy`

**功能**：东方财富-经济数据-英国-Halifax 房价指数年率

**调用签名**：`ak.macro_uk_halifax_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:82](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L82)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_1.html)。

<a id="macro_uk_retail_sales_mom"></a>

### `macro_uk_retail_sales_mom`

**功能**：东方财富-经济数据-英国-零售销售月率

**调用签名**：`ak.macro_uk_retail_sales_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:166](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L166)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_8.html)。

<a id="macro_uk_retail_sales_yoy"></a>

### `macro_uk_retail_sales_yoy`

**功能**：东方财富-经济数据-英国-零售销售年率

**调用签名**：`ak.macro_uk_retail_sales_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:178](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L178)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_9.html)。

<a id="macro_uk_rightmove_mom"></a>

### `macro_uk_rightmove_mom`

**功能**：东方财富-经济数据-英国-Rightmove 房价指数月率

**调用签名**：`ak.macro_uk_rightmove_mom()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:202](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L202)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_11.html)。

<a id="macro_uk_rightmove_yoy"></a>

### `macro_uk_rightmove_yoy`

**功能**：东方财富-经济数据-英国-Rightmove 房价指数年率

**调用签名**：`ak.macro_uk_rightmove_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:190](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L190)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_10.html)。

<a id="macro_uk_trade"></a>

### `macro_uk_trade`

**功能**：东方财富-经济数据-英国-贸易帐

**调用签名**：`ak.macro_uk_trade()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:94](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L94)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_2.html)。

<a id="macro_uk_unemployment_rate"></a>

### `macro_uk_unemployment_rate`

**功能**：东方财富-经济数据-英国-失业率

**调用签名**：`ak.macro_uk_unemployment_rate()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | - |
| `现值` | float64 | - |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_uk.py:238](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_uk.py#L238)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_4_14.html)。

<a id="macro_usa_cpi_yoy"></a>

### `macro_usa_cpi_yoy`

**功能**：东方财富-经济数据一览-美国-CPI年率，数据区间从2008-至今

**调用签名**：`ak.macro_usa_cpi_yoy()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `发布日期` | object | - |
| `现值` | float64 | 注意单位：% |
| `前值` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_usa.py:65](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_usa.py#L65)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/foreign_0_12.html)。

<a id="macro_usa_pending_home_sales_em"></a>

### `macro_usa_pending_home_sales_em`

**功能**：东方财富-经济数据一览-美国-未决房屋销售月率，数据区间从 20080201-至今

**调用签名**：`ak.macro_usa_pending_home_sales_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `前值` | float64 | 注意单位：% |
| `现值` | float64 | 注意单位：% |
| `发布日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/macro/macro_usa.py:17](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/macro/macro_usa.py#L17)；[官方登记的源站页面](http://data.eastmoney.com/cjsj/foreign_0_5.html)。

<a id="category-fund"></a>

## 基金与天天基金：49 个

<a id="fund_announcement_dividend_em"></a>

### `fund_announcement_dividend_em`

**功能**：东方财富网站-天天基金网-基金档案-基金公告-分红配送

**调用签名**：`ak.fund_announcement_dividend_em(symbol: str='000001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | 基金代码，可以通过调用 ak.fund_name_em() 接口获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | 基金代码 |
| `公告标题` | str | - |
| `基金名称` | str | 基金名称 |
| `公告日期` | object | 公告的发布日期 |
| `报告ID` | str | 获取报告详情的依据；拼接后可以获取公告地址 |

**取数范围/限制**：返回所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_announcement_em.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_announcement_em.py#L16)；[官方登记的源站页面](https://fundf10.eastmoney.com/jjgg_000001_2.html)。

<a id="fund_announcement_personnel_em"></a>

### `fund_announcement_personnel_em`

**功能**：东方财富网站-天天基金网-基金档案-基金公告-人事调整

**调用签名**：`ak.fund_announcement_personnel_em(symbol: str='000001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | 基金代码，可以通过调用 ak.fund_name_em() 接口获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | 基金代码 |
| `公告标题` | str | - |
| `基金名称` | str | 基金名称 |
| `公告日期` | object | 公告的发布日期 |
| `报告ID` | str | 获取报告详情的依据；拼接后可以获取公告地址 |

**取数范围/限制**：返回所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_announcement_em.py:98](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_announcement_em.py#L98)；[官方登记的源站页面](http://fundf10.eastmoney.com/jjgg_000001_4.html)。

<a id="fund_announcement_report_em"></a>

### `fund_announcement_report_em`

**功能**：东方财富网站-天天基金网-基金档案-基金公告-定期报告

**调用签名**：`ak.fund_announcement_report_em(symbol: str='000001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | 基金代码，可以通过调用 ak.fund_name_em() 接口获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | 基金代码 |
| `公告标题` | str | - |
| `基金名称` | str | 基金名称 |
| `公告日期` | object | 公告的发布日期 |
| `报告ID` | str | 获取报告详情的依据；拼接后可以获取公告地址 |

**取数范围/限制**：返回所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_announcement_em.py:57](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_announcement_em.py#L57)；[官方登记的源站页面](https://fundf10.eastmoney.com/jjgg_000001_3.html)。

<a id="fund_aum_em"></a>

### `fund_aum_em`

**功能**：天天基金网-基金数据-基金规模

**调用签名**：`ak.fund_aum_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金公司` | str | - |
| `成立时间` | object | - |
| `全部管理规模` | float64 | 注意单位：亿元 |
| `全部基金数` | int64 | - |
| `全部经理数` | int64 | - |
| `更新日期` | str | - |

**取数范围/限制**：单次返回所有基金规模数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_aum_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_aum_em.py#L15)；[官方登记的源站页面](https://fund.eastmoney.com/Company/lsgm.html)。

<a id="fund_aum_hist_em"></a>

### `fund_aum_hist_em`

**功能**：天天基金网-基金数据-基金公司历年管理规模排行列表

**调用签名**：`ak.fund_aum_hist_em(year: str='2023')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `year` | str | year="2023"；从 2001 年开始 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金公司` | str | - |
| `总规模` | float64 | - |
| `股票型` | float64 | - |
| `混合型` | float64 | - |
| `债券型` | float64 | - |
| `指数型` | float64 | - |
| `QDII` | float64 | - |
| `货币型` | float64 | - |

**取数范围/限制**：单次返回所有基金公司历年管理规模排行列表数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_aum_em.py:65](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_aum_em.py#L65)；[官方登记的源站页面](http://fund.eastmoney.com/Company/lsgm.html)。

<a id="fund_aum_trend_em"></a>

### `fund_aum_trend_em`

**功能**：天天基金网-基金数据-市场全部基金规模走势

**调用签名**：`ak.fund_aum_trend_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `date` | object | - |
| `value` | float64 | - |

**取数范围/限制**：单次返回所有市场全部基金规模走势数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_aum_em.py:46](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_aum_em.py#L46)；[官方登记的源站页面](http://fund.eastmoney.com/Company/default.html)。

<a id="fund_cf_em"></a>

### `fund_cf_em`

**功能**：天天基金网-基金数据-分红送配-基金拆分

**调用签名**：`ak.fund_cf_em(year: str='2025', fund_type: str='', rank: str='FSRQ', sort: str='desc', page: int=-1)`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `year` | str | year="2025"；最早支持 2005 年 |
| `fund_type` | str | fund_type=""；空串表示全部；choice of {"", "指数型-其他", "指数型-海外股票", "指数型-固收", "指数型-股票", "债券型-中短债", "债券型-长债", "债券型-可转债", "债券型-混合债", "债券型-混合一级", "债券型-混合二级", "商品（不含QDII）", "货币型", "混合型-平衡", "混合型-偏债", "混合型-偏股", "混合型-灵活", "股票型", "QDII", "FOF"} |
| `rank` | str | rank="FSRQ"；排序字段；choice of {"BZDM", "ABBNAME", "FSRQ", "FHFCZ"}; "BZDM": 基金代码，"ABBNAME": 基金简称，"FSRQ": 拆分折算日，"FHFCZ": 拆分折算（每份） |
| `sort` | str | sort="desc"; choice of {"asc", "desc"} |
| `page` | int | page=-1；请求第page页数据；-1 表示全部页面 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `拆分折算日` | object | - |
| `拆分类型` | str | - |
| `拆分折算` | float64 | 注意单位：每份 |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_fhsp_em.py:112](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_fhsp_em.py#L112)；[官方登记的源站页面](http://fund.eastmoney.com/data/fundchaifen.html)。

<a id="fund_etf_hist_em"></a>

### `fund_etf_hist_em`

**功能**：东方财富-ETF 行情；历史数据按日频率更新，当日收盘价请在收盘后获取

**调用签名**：`ak.fund_etf_hist_em(symbol: str='159707', period: str='daily', start_date: str='19700101', end_date: str='20500101', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='159707'; ETF 代码可以在 **ak.fund_etf_spot_em()** 中获取或查看东财主页 |
| `period` | str | period='daily'; choice of {'daily', 'weekly', 'monthly'} |
| `start_date` | str | start_date='20000101'；开始查询的日期 |
| `end_date` | str | end_date='20230104'；结束查询的日期 |
| `adjust` | str | 默认返回不复权的数据；qfq: 返回前复权后的数据；hfq: 返回后复权后的数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | - |
| `涨跌幅` | float64 | - |
| `涨跌额` | float64 | - |
| `换手率` | float64 | - |

**取数范围/限制**：单次返回指定 ETF、指定周期和指定日期间的历史行情日频率数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_etf_em.py:236](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_etf_em.py#L236)；[官方登记的源站页面](http://quote.eastmoney.com/sz159707.html)。

<a id="fund_etf_hist_min_em"></a>

### `fund_etf_hist_min_em`

**功能**：东方财富-ETF 分时行情；该接口只能获取近期的分时数据，注意时间周期的设置

**调用签名**：`ak.fund_etf_hist_min_em(symbol: str='159707', start_date: str='1979-09-01 09:32:00', end_date: str='2222-01-01 09:32:00', period: str='5', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='513500'; ETF 代码可以在 **ak.fund_etf_spot_em()** 中获取 |
| `start_date` | str | start_date="1979-09-01 09:32:00"；日期时间；默认返回所有数据 |
| `end_date` | str | end_date="2222-01-01 09:32:00"；日期时间；默认返回所有数据 |
| `period` | str | period='5'; choice of {'1', '5', '15', '30', '60'}；其中 1 分钟数据返回近 5 个交易日数据且不复权 |
| `adjust` | str | adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权，'qfq': 前复权，'hfq': 后复权，其中 1 分钟数据返回近 5 个交易日数据且不复权 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `均价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 ETF、频率、复权调整和时间区间的分时数据，其中 1 分钟数据只返回近 5 个交易日数据且不复权

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_etf_em.py:319](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_etf_em.py#L319)；[官方登记的源站页面](https://quote.eastmoney.com/sz159707.html)。

<a id="fund_etf_spot_em"></a>

### `fund_etf_spot_em`

**功能**：东方财富-ETF 实时行情

**调用签名**：`ak.fund_etf_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `IOPV实时估值` | float64 | - |
| `基金折价率` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `开盘价` | float64 | - |
| `最高价` | float64 | - |
| `最低价` | float64 | - |
| `昨收` | float64 | - |
| `换手率` | float64 | - |
| `量比` | float64 | - |
| `委比` | float64 | - |
| `外盘` | float64 | - |
| `内盘` | float64 | - |
| `主力净流入-净额` | float64 | - |
| `主力净流入-净占比` | float64 | - |
| `超大单净流入-净额` | float64 | - |
| `超大单净流入-净占比` | float64 | - |
| `大单净流入-净额` | float64 | - |
| `大单净流入-净占比` | float64 | - |
| `中单净流入-净额` | float64 | - |
| `中单净流入-净占比` | float64 | - |
| `小单净流入-净额` | float64 | - |
| `小单净流入-净占比` | float64 | - |
| `现手` | float64 | - |
| `买一` | float64 | - |
| `卖一` | float64 | - |
| `最新份额` | float64 | - |
| `流通市值` | int64 | - |
| `总市值` | int64 | - |
| `数据日期` | object | - |
| `更新时间` | object | - |

**取数范围/限制**：单次返回所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2delay.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_etf_em.py:44](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_etf_em.py#L44)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#fund_etf)。

<a id="fund_exchange_nav_em"></a>

### `fund_exchange_nav_em`

**功能**：天天基金网-场内交易基金当日净值，交易日 16:00～23:00 更新

**调用签名**：`ak.fund_exchange_nav_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `类型` | float64 | - |
| `当前交易日-单位净值` | float64 | 会返回具体的日期值作为字段 |
| `当前交易日-累计净值` | float64 | 会返回具体的日期值作为字段 |
| `前一个交易日-单位净值` | float64 | 会返回具体的日期值作为字段 |
| `前一个交易日-累计净值` | float64 | 会返回具体的日期值作为字段 |
| `增长值` | float64 | - |
| `增长率` | str | - |
| `市价` | str | - |
| `折价率` | str | - |

**取数范围/限制**：单次返回当前时刻所有数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:911](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L911)；[官方登记的源站页面](http://fund.eastmoney.com/cnjy_dwjz.html)。

<a id="fund_exchange_nav_hist_em"></a>

### `fund_exchange_nav_hist_em`

**功能**：东方财富网站-天天基金网-基金数据-场内交易基金-历史净值数据

**调用签名**：`ak.fund_exchange_nav_hist_em(fund: str='511280', start_date: str='20000101', end_date: str='20500101')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `fund` | str | fund="511280"；基金代码，可以通过调用 **ak.fund_exchange_nav_em()** 获取 |
| `start_date` | str | start_date="20000101"；开始时间 |
| `end_date` | str | end_date="20500101"；结束时间 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `净值日期` | object | - |
| `单位净值` | float64 | - |
| `累计净值` | float64 | - |
| `日增长率` | float64 | 注意单位：% |
| `申购状态` | str | - |
| `赎回状态` | str | - |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:944](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L944)；[官方登记的源站页面](http://fundf10.eastmoney.com/jjjz_004186.html)。

<a id="fund_exchange_rank_em"></a>

### `fund_exchange_rank_em`

**功能**：东方财富网-数据中心-场内交易基金排行榜

**调用签名**：`ak.fund_exchange_rank_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `类型` | str | - |
| `日期` | object | - |
| `单位净值` | float64 | - |
| `累计净值` | float64 | - |
| `近1周` | float64 | 注意单位：% |
| `近1月` | float64 | 注意单位：% |
| `近3月` | float64 | 注意单位：% |
| `近6月` | float64 | 注意单位：% |
| `近1年` | float64 | 注意单位：% |
| `近2年` | float64 | 注意单位：% |
| `近3年` | float64 | 注意单位：% |
| `今年来` | float64 | 注意单位：% |
| `成立来` | float64 | 注意单位：% |
| `成立日期` | object | - |

**取数范围/限制**：单次返回当前时刻所有数据，每个交易日 17 点后更新

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_rank_em.py:151](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rank_em.py#L151)；[官方登记的源站页面](https://fund.eastmoney.com/data/fbsfundranking.html)。

<a id="fund_fee_em"></a>

### `fund_fee_em`

**功能**：天天基金-基金档案-购买信息

**调用签名**：`ak.fund_fee_em(symbol: str='015641', indicator: str='认购费率')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="015641"；基金代码 |
| `indicator` | str | indicator="认购费率"；各基金公布的栏目不同（如有的是“申购费率”，有的分为“申购费率（前端）”“申购费率（后端）”），名称须与网页一致，不存在时抛出 InvalidParameterError 并列出该基金可选的栏目；常见的有 {"交易状态", "申购与赎回金额", "交易确认日", "运作费用", "认购费率（前端）", "认购费率（后端）","申购费率（前端）", "赎回费率"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `费用类型` | str | - |
| `条件或名称` | str | - |
| `费用` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 的 indicator 数据

**源码调用链内的东方财富服务域名**：`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_fee_em.py:20](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_fee_em.py#L20)；[官方登记的源站页面](https://fundf10.eastmoney.com/jjfl_015641.html)。

<a id="fund_fh_em"></a>

### `fund_fh_em`

**功能**：天天基金网-基金数据-分红送配-基金分红

**调用签名**：`ak.fund_fh_em(year: str='2025', fund_type: str='', rank: str='BZDM', sort: str='asc', page: int=-1)`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `year` | str | year="2025"；最早支持 1999 年 |
| `fund_type` | str | fund_type=""；空串表示全部；choice of {"指数型-其他", "指数型-海外股票", "指数型-固收", "指数型-股票", "债券型-中短债", "债券型-长债", "债券型-理财", "债券型-混合债", "债券型-混合一级", "债券型-混合二级", "货币型-普通货币", "货币型-浮动净值", "混合型-平衡", "混合型-偏债", "混合型-偏股", "混合型-灵活", "混合型-绝对收益", "股票型", "REITs", "Reits", "QDII-商品", "QDII-普通股票", "QDII-混合债", "QDII-混合偏股", "QDII-纯债", "QDII-REITs", "FOF"} |
| `rank` | str | rank="BZDM"；排序字段；choice of {"BZDM", "ABBNAME", "DJR", "FSRQ", "FHFCZ", "FFR"}; "BZDM": 基金代码，"ABBNAME": 基金简称，"DJR": 权益登记日，"FSRQ": 除息日期，"FHFCZ": 分红（元/份），"FFR": 分红发放日 |
| `sort` | str | sort="asc"；排序方式；choice of {"asc", "desc"} |
| `page` | int | page=-1；请求第page页数据；-1 表示全部页面 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `权益登记日` | object | - |
| `除息日期` | object | - |
| `分红` | float64 | 注意单位：元/份 |
| `分红发放日` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_fhsp_em.py:18](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_fhsp_em.py#L18)；[官方登记的源站页面](http://fund.eastmoney.com/data/fundfenhong.html)。

<a id="fund_fh_rank_em"></a>

### `fund_fh_rank_em`

**功能**：天天基金网-基金数据-分红送配-基金分红排行

**调用签名**：`ak.fund_fh_rank_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `累计分红` | float64 | 注意单位：元/份 |
| `累计次数` | int64 | - |
| `成立日期` | object | - |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_fhsp_em.py:202](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_fhsp_em.py#L202)；[官方登记的源站页面](http://fund.eastmoney.com/data/fundleijifenhong.html)。

<a id="fund_financial_nav_hist_em"></a>

### `fund_financial_nav_hist_em`

**功能**：东方财富网站-天天基金网-基金数据-理财型基金收益-历史净值明细

**调用签名**：`ak.fund_financial_nav_hist_em(symbol: str='000134')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000134"；基金代码，可以通过调用 **ak.fund_name_em()** 获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `净值日期` | object | - |
| `单位净值` | float64 | - |
| `累计净值` | float64 | - |
| `日增长率` | float64 | - |
| `申购状态` | str | - |
| `赎回状态` | str | - |
| `分红送配` | str | 注意单位：% |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:790](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L790)；[官方登记的源站页面](http://fundf10.eastmoney.com/jjjz_000791.html)。

<a id="fund_graded_nav_hist_em"></a>

### `fund_graded_nav_hist_em`

**功能**：东方财富网站-天天基金网-基金数据-分级基金-历史数据

**调用签名**：`ak.fund_graded_nav_hist_em(symbol: str='150232')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="150232"；分级基金代码。分级基金已全部清退，本接口只能查询历史净值 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `净值日期` | str | - |
| `单位净值` | float64 | - |
| `累计净值` | float64 | - |
| `日增长率` | float64 | 注意单位：%；日增长率为空原因如下：1. 非交易日净值不参与日增长率计算（灰色数据行）. 2. 上一交易日净值未披露，日增长率无法计算。 |
| `申购状态` | str | - |
| `赎回状态` | str | - |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:855](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L855)；[官方登记的源站页面](http://fundf10.eastmoney.com/jjjz_004186.html)。

<a id="fund_hk_fund_hist_em"></a>

### `fund_hk_fund_hist_em`

**功能**：东方财富网站-天天基金网-基金数据-香港基金-历史净值明细

**调用签名**：`ak.fund_hk_fund_hist_em(symbol: str='1002200683', indicator: str='历史净值明细')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="1002200683"；香港基金代码，可以通过调用 **ak.fund_hk_rank_em()** 获取 |
| `indicator` | str | indicator="历史净值明细"; choice of {"历史净值明细", "分红送配详情"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `净值日期` | str | - |
| `单位净值` | float64 | - |
| `日增长值` | float64 | - |
| `日增长率` | float64 | 注意单位：% |
| `单位` | str | - |
| `年份` | str | - |
| `权益登记日` | str | - |
| `除息日` | str | - |
| `分红发放日` | str | - |
| `分红金额` | float64 | - |

**取数范围/限制**：单次返回指定 code 和 symbol 所有历史数据

**源码调用链内的东方财富服务域名**：`overseas.1234567.com.cn`。

**依据**：[函数源码：akshare/fund/fund_em.py:1107](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L1107)；[官方登记的源站页面](http://overseas.1234567.com.cn/f10/FundJz/968092#FHPS)。

<a id="fund_hk_rank_em"></a>

### `fund_hk_rank_em`

**功能**：东方财富网-数据中心-基金排行-香港基金排行

**调用签名**：`ak.fund_hk_rank_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `币种` | str | - |
| `日期` | object | - |
| `单位净值` | float64 | - |
| `日增长率` | float64 | 注意单位：% |
| `近1周` | float64 | 注意单位：% |
| `近1月` | float64 | 注意单位：% |
| `近3月` | float64 | 注意单位：% |
| `近6月` | float64 | 注意单位：% |
| `近1年` | float64 | 注意单位：% |
| `近2年` | float64 | 注意单位：% |
| `近3年` | float64 | 注意单位：% |
| `今年来` | float64 | 注意单位：% |
| `成立来` | float64 | 注意单位：% |
| `可购买` | str | - |
| `香港基金代码` | str | 用于查询历史净值数据，通过该字段查询相关的数据 |

**取数范围/限制**：单次返回当前时刻所有数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`、`overseas.1234567.com.cn`。

**依据**：[函数源码：akshare/fund/fund_rank_em.py:338](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rank_em.py#L338)；[官方登记的源站页面](https://overseas.1234567.com.cn/FundList)。

<a id="fund_hold_structure_em"></a>

### `fund_hold_structure_em`

**功能**：天天基金网-基金数据-规模份额-持有人结构

**调用签名**：`ak.fund_hold_structure_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `截止日期` | object | - |
| `基金家数` | int64 | - |
| `机构持有比列` | float64 | 注意单位：% |
| `个人持有比列` | float64 | 注意单位：% |
| `内部持有比列` | float64 | 注意单位：% |
| `总份额` | float64 | 注意单位：亿份 |

**取数范围/限制**：返回所有持有人结构数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_scale_em.py:71](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_scale_em.py#L71)；[官方登记的源站页面](https://fund.eastmoney.com/data/cyrjglist.html)。

<a id="fund_info_index_em"></a>

### `fund_info_index_em`

**功能**：东方财富网-天天基金网-基金数据-基金基本信息-指数型

**调用签名**：`ak.fund_info_index_em(symbol: str='沪深指数', indicator: str='被动指数型')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="全部"; choice of {"全部", "沪深指数", "行业主题", "大盘指数", "中盘指数", "小盘指数", "股票指数", "债券指数"} |
| `indicator` | str | indicator="全部"; choice of {"全部", "被动指数型", "增强指数型"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | - |
| `基金名称` | str | - |
| `单位净值` | float64 | - |
| `日期` | str | - |
| `日增长率` | float64 | 注意单位：% |
| `近1周` | float64 | 注意单位：% |
| `近1月` | float64 | 注意单位：% |
| `近3月` | float64 | 注意单位：% |
| `近6月` | float64 | 注意单位：% |
| `近1年` | float64 | 注意单位：% |
| `近2年` | float64 | 注意单位：% |
| `近3年` | float64 | 注意单位：% |
| `今年来` | float64 | 注意单位：% |
| `成立来` | float64 | 注意单位：% |
| `手续费` | float64 | 注意单位：% |
| `起购金额` | str | - |
| `跟踪标的` | str | - |
| `跟踪方式` | str | - |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:235](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L235)；[官方登记的源站页面](http://fund.eastmoney.com/trade/zs.html)。

<a id="fund_lof_hist_em"></a>

### `fund_lof_hist_em`

**功能**：东方财富-LOF 行情；历史数据按日频率更新，当日收盘价请在收盘后获取

**调用签名**：`ak.fund_lof_hist_em(symbol: str='166009', period: str='daily', start_date: str='19700101', end_date: str='20500101', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='166009'; LOF 代码可以在 **ak.fund_lof_spot_em()** 中获取 |
| `period` | str | period='daily'; choice of {'daily', 'weekly', 'monthly'} |
| `start_date` | str | start_date='20000101'；开始查询的日期 |
| `end_date` | str | end_date='20230104'；结束查询的日期 |
| `adjust` | str | 默认返回不复权的数据；qfq: 返回前复权后的数据；hfq: 返回后复权后的数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | - |
| `涨跌幅` | float64 | - |
| `涨跌额` | float64 | - |
| `换手率` | float64 | - |

**取数范围/限制**：单次返回指定 LOF、指定周期和指定日期间的历史行情日频率数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`2.push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_lof_em.py:119](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_lof_em.py#L119)；[官方登记的源站页面](https://quote.eastmoney.com/sz166009.html)。

<a id="fund_lof_hist_min_em"></a>

### `fund_lof_hist_min_em`

**功能**：东方财富-LOF 分时行情；该接口只能获取近期的分时数据，注意时间周期的设置

**调用签名**：`ak.fund_lof_hist_min_em(symbol: str='166009', start_date: str='1979-09-01 09:32:00', end_date: str='2222-01-01 09:32:00', period: str='5', adjust: str='')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='166009'; LOF 代码可以在 **ak.fund_lof_spot_em()** 中获取 |
| `start_date` | str | start_date="1979-09-01 09:32:00"；日期时间；默认返回所有数据 |
| `end_date` | str | end_date="2222-01-01 09:32:00"；日期时间；默认返回所有数据 |
| `period` | str | period='5'; choice of {'1', '5', '15', '30', '60'}；其中 1 分钟数据返回近 5 个交易日数据且不复权 |
| `adjust` | str | adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权，'qfq': 前复权，'hfq': 后复权，其中 1 分钟数据返回近 5 个交易日数据且不复权 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `均价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 LOF、频率、复权调整和时间区间的分时数据，其中 1 分钟数据只返回近 5 个交易日数据且不复权

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`2.push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_lof_em.py:189](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_lof_em.py#L189)；[官方登记的源站页面](https://quote.eastmoney.com/sz166009.html)。

<a id="fund_lof_spot_em"></a>

### `fund_lof_spot_em`

**功能**：东方财富-LOF 实时行情

**调用签名**：`ak.fund_lof_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `开盘价` | float64 | - |
| `最高价` | float64 | - |
| `最低价` | float64 | - |
| `昨收` | float64 | - |
| `换手率` | float64 | - |
| `流通市值` | int64 | - |
| `总市值` | int64 | - |

**取数范围/限制**：单次返回所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`88.push2.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_lof_em.py:45](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_lof_em.py#L45)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#fund_lof)。

<a id="fund_manager_em"></a>

### `fund_manager_em`

**功能**：天天基金网-基金数据-基金经理大全

**调用签名**：`ak.fund_manager_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `姓名` | str | - |
| `所属公司` | str | - |
| `现任基金代码` | str | - |
| `现任基金` | str | - |
| `累计从业时间` | int64 | 注意单位：天 |
| `现任基金资产总规模` | float64 | 注意单位：亿元 |
| `现任基金最佳回报` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有基金经理数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_manager.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_manager.py#L16)；[官方登记的源站页面](https://fund.eastmoney.com/manager/default.html)。

<a id="fund_money_rank_em"></a>

### `fund_money_rank_em`

**功能**：东方财富网-数据中心-货币型基金排行

**调用签名**：`ak.fund_money_rank_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `日期` | object | - |
| `万份收益` | float64 | 注意单位：% |
| `年化收益率7日` | float64 | 注意单位：% |
| `年化收益率14日` | float64 | 注意单位：% |
| `年化收益率28日` | float64 | 注意单位：% |
| `近1月` | float64 | 注意单位：% |
| `近3月` | float64 | 注意单位：% |
| `近6月` | float64 | 注意单位：% |
| `近1年` | float64 | 注意单位：% |
| `近2年` | float64 | 注意单位：% |
| `近3年` | float64 | 注意单位：% |
| `近5年` | float64 | 注意单位：% |
| `今年来` | float64 | 注意单位：% |
| `成立来` | float64 | 注意单位：% |
| `手续费` | str | - |

**取数范围/限制**：单次返回当前时刻所有数据，每个交易日 17 点后更新，货币基金的单位净值均为 1.0000 元，最新一年期定存利率：1.50%

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_rank_em.py:246](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rank_em.py#L246)；[官方登记的源站页面](https://fund.eastmoney.com/data/hbxfundranking.html)。

<a id="fund_money_yield_em"></a>

### `fund_money_yield_em`

**功能**：天天基金网-货币型基金当日收益数据，交易日 16:00～23:00 更新

**调用签名**：`ak.fund_money_yield_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `当前交易日-万份收益` | float64 | - |
| `当前交易日-7日年化%` | float64 | - |
| `当前交易日-单位净值` | float64 | - |
| `前一交易日-万份收益` | float64 | - |
| `前一交易日-7日年化%` | float64 | - |
| `前一交易日-单位净值` | float64 | - |
| `日涨幅` | str | - |
| `成立日期` | str | - |
| `基金经理` | str | - |
| `手续费` | str | - |
| `可购全部` | str | - |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:703](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L703)；[官方登记的源站页面](http://fund.eastmoney.com/HBJJ_pjsyl.html)。

<a id="fund_money_yield_hist_em"></a>

### `fund_money_yield_hist_em`

**功能**：东方财富网-天天基金网-基金数据-货币型基金-历史净值

**调用签名**：`ak.fund_money_yield_hist_em(symbol: str='000009')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000009"；需要基金代码，可以通过调用 **ak.fund_money_yield_em()** 获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `净值日期` | object | - |
| `每万份收益` | float64 | - |
| `7日年化收益率` | float64 | - |
| `申购状态` | str | - |
| `赎回状态` | str | - |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:737](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L737)；[官方登记的源站页面](https://fundf10.eastmoney.com/jjjz_000009.html)。

<a id="fund_name_em"></a>

### `fund_name_em`

**功能**：东方财富网-天天基金网-基金数据-所有基金的基本信息数据

**调用签名**：`ak.fund_name_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | - |
| `拼音缩写` | str | - |
| `基金简称` | str | - |
| `基金类型` | str | - |
| `拼音全称` | str | - |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:219](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L219)；[官方登记的源站页面](http://fund.eastmoney.com/fund.html)。

<a id="fund_new_found_em"></a>

### `fund_new_found_em`

**功能**：天天基金网-基金数据-新发基金-新成立基金

**调用签名**：`ak.fund_new_found_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `发行公司` | str | - |
| `基金类型` | str | - |
| `集中认购期` | str | - |
| `募集份额` | float64 | 注意单位：亿份 |
| `成立日期` | object | - |
| `成立来涨幅` | float64 | 注意单位：% |
| `基金经理` | str | - |
| `申购状态` | str | - |
| `优惠费率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有新发基金数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_init_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_init_em.py#L15)；[官方登记的源站页面](https://fund.eastmoney.com/data/xinfound.html)。

<a id="fund_open_fund_info_em"></a>

### `fund_open_fund_info_em`

**功能**：东方财富网-天天基金网-基金数据-具体基金信息

**调用签名**：`ak.fund_open_fund_info_em(symbol: str='710001', indicator: str='单位净值走势', period: str='成立来')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="710001"；需要基金代码，可以通过调用 **ak.fund_open_nav_em()** 获取 |
| `indicator` | str | indicator="单位净值走势"；参见 **fund_open_fund_info_em** 参数一览表 |
| `period` | str | period="成立来"；该参数只对 `累计收益率走势` 有效，choice of {"1月", "3月", "6月", "1年", "3年", "5年", "今年来", "成立来"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `净值日期` | object | - |
| `单位净值` | float64 | - |
| `日增长率` | float64 | 注意单位：% |
| `累计净值` | float64 | - |
| `日期` | object | - |
| `累计收益率` | float64 | 注意单位：% |
| `报告日期` | object | - |
| `同类型排名-每日近三月排名` | float64 | - |
| `总排名-每日近三月排名` | float64 | - |
| `同类型排名-每日近3月收益排名百分比` | float64 | - |
| `年份` | str | - |
| `权益登记日` | str | - |
| `除息日` | str | - |
| `每份分红` | str | - |
| `分红发放日` | str | - |
| `拆分折算日` | str | - |
| `拆分类型` | str | - |
| `拆分折算比例` | str | - |

**补充说明**：indicator 决定净值、累计收益、排名、分红或拆分等不同结果；表中的字段是文档按多种返回分支合并列出，不会在每次调用时同时出现。

**取数范围/限制**：单次返回当前时刻所有历史数据，在查询基金数据的时候注意基金前后端问题

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:453](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L453)；[官方登记的源站页面](http://fund.eastmoney.com/pingzhongdata/710001.js)。

<a id="fund_open_fund_rank_em"></a>

### `fund_open_fund_rank_em`

**功能**：东方财富网-数据中心-开放式基金排行

**调用签名**：`ak.fund_open_fund_rank_em(symbol: str='全部')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="全部"; choice of {"全部", "股票型", "混合型", "债券型", "指数型", "QDII", "FOF"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `日期` | object | - |
| `单位净值` | float64 | - |
| `累计净值` | float64 | - |
| `日增长率` | float64 | 注意单位：% |
| `近1周` | float64 | 注意单位：% |
| `近1月` | float64 | 注意单位：% |
| `近3月` | float64 | 注意单位：% |
| `近6月` | float64 | 注意单位：% |
| `近1年` | float64 | 注意单位：% |
| `近2年` | float64 | 注意单位：% |
| `近3年` | float64 | 注意单位：% |
| `今年来` | float64 | 注意单位：% |
| `成立来` | float64 | 注意单位：% |
| `自定义` | float64 | 注意单位：% |
| `手续费` | str | - |

**取数范围/限制**：单次返回当前时刻所有数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_rank_em.py:33](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rank_em.py#L33)；[官方登记的源站页面](https://fund.eastmoney.com/data/fundranking.html)。

<a id="fund_open_nav_em"></a>

### `fund_open_nav_em`

**功能**：东方财富网-天天基金网-基金数据，此接口在每个交易日 **16:00-23:00** 更新当日的最新开放式基金净值数据

**调用签名**：`ak.fund_open_nav_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `单位净值` | float64 | 随时间变动 |
| `累计净值` | float64 | 随时间变动 |
| `前交易日-单位净值` | float64 | 随时间变动 |
| `前交易日-累计净值` | float64 | 随时间变动 |
| `日增长值` | float64 | - |
| `日增长率` | float64 | - |
| `申购状态` | str | - |
| `赎回状态` | str | - |
| `手续费` | str | 注意单位：% |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:387](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L387)；[官方登记的源站页面](http://fund.eastmoney.com/fund.html#os_0;isall_0;ft_;pt_1)。

<a id="fund_overview_em"></a>

### `fund_overview_em`

**功能**：天天基金-基金档案-基本概况

**调用签名**：`ak.fund_overview_em(symbol: str='015641')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="015641"；基金代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `基金全称` | str | - |
| `基金简称` | str | - |
| `基金代码` | str | - |
| `基金类型` | str | - |
| `发行日期` | str | - |
| `成立日期/规模` | str | - |
| `净资产规模` | str | - |
| `份额规模` | str | - |
| `基金管理人` | str | - |
| `基金托管人` | str | - |
| `基金经理人` | str | - |
| `成立来分红` | str | - |
| `管理费率` | str | - |
| `托管费率` | str | - |
| `销售服务费率` | str | - |
| `最高认购费率` | str | - |
| `业绩比较基准` | str | - |
| `跟踪标的` | str | - |

**取数范围/限制**：单次返回指定 symbol 的数据

**源码调用链内的东方财富服务域名**：`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_overview_em.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_overview_em.py#L16)；[官方登记的源站页面](https://fundf10.eastmoney.com/jbgk_015641.html)。

<a id="fund_portfolio_bond_hold_em"></a>

### `fund_portfolio_bond_hold_em`

**功能**：天天基金网-基金档案-投资组合-债券持仓

**调用签名**：`ak.fund_portfolio_bond_hold_em(symbol: str='000001', date: str='2023')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；基金代码，可以通过调用 **ak.fund_name_em()** 接口获取 |
| `date` | str | date="2023"；指定年份 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `债券代码` | str | - |
| `债券名称` | str | - |
| `占净值比例` | float64 | 注意单位：% |
| `持仓市值` | float64 | 注意单位：万元 |
| `季度` | str | - |

**取数范围/限制**：单次返回指定 symbol 和 date 的所有持仓数据

**源码调用链内的东方财富服务域名**：`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_portfolio_em.py:162](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_portfolio_em.py#L162)；[官方登记的源站页面](https://fundf10.eastmoney.com/ccmx1_000001.html)。

<a id="fund_portfolio_change_em"></a>

### `fund_portfolio_change_em`

**功能**：天天基金网-基金档案-投资组合-重大变动

**调用签名**：`ak.fund_portfolio_change_em(symbol: str='003567', indicator: str='累计买入', date: str='2023')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="003567"；基金代码，可以通过调用 **ak.fund_name_em()** 接口获取 |
| `indicator` | str | indicator="累计买入"; choice of {"累计买入", "累计卖出"} |
| `date` | str | date="2023"；指定年份 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票名称` | str | - |
| `本期累计买入金额` | float64 | 注意单位：万元 |
| `占期初基金资产净值比例` | float64 | 注意单位：% |
| `季度` | str | - |

**取数范围/限制**：单次返回指定 symbol、indicator 和 date 的所有重大变动数据

**源码调用链内的东方财富服务域名**：`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_portfolio_em.py:286](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_portfolio_em.py#L286)；[官方登记的源站页面](https://fundf10.eastmoney.com/ccbd_000001.html)。

<a id="fund_portfolio_hold_em"></a>

### `fund_portfolio_hold_em`

**功能**：天天基金网-基金档案-投资组合-基金持仓

**调用签名**：`ak.fund_portfolio_hold_em(symbol: str='000001', date: str='2024')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；基金代码，可以通过调用 **ak.fund_name_em()** 接口获取 |
| `date` | str | date="2024"；指定年份，传入空字符串 `""` 时返回最新可用年份数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `股票代码` | str | - |
| `股票名称` | str | - |
| `占净值比例` | float64 | 注意单位：% |
| `持股数` | float64 | 注意单位：万股 |
| `持仓市值` | float64 | 注意单位：万元 |
| `季度` | str | - |

**取数范围/限制**：单次返回指定 symbol 和 date 的所有持仓数据

**源码调用链内的东方财富服务域名**：`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_portfolio_em.py:84](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_portfolio_em.py#L84)；[官方登记的源站页面](https://fundf10.eastmoney.com/ccmx_000001.html)。

<a id="fund_portfolio_industry_allocation_em"></a>

### `fund_portfolio_industry_allocation_em`

**功能**：天天基金网-基金档案-投资组合-行业配置

**调用签名**：`ak.fund_portfolio_industry_allocation_em(symbol: str='000001', date: str='2023')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；基金代码，可以通过调用 **ak.fund_name_em()** 接口获取 |
| `date` | str | date="2023"；指定年份 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `行业类别` | str | - |
| `占净值比例` | float64 | 注意单位：% |
| `市值` | float64 | 注意单位：万元 |
| `截止时间` | str | - |

**取数范围/限制**：单次返回指定 symbol 和 date 的所有持仓数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fundf10.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_portfolio_em.py:213](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_portfolio_em.py#L213)；[官方登记的源站页面](https://fundf10.eastmoney.com/hytz_000001.html)。

<a id="fund_purchase_em"></a>

### `fund_purchase_em`

**功能**：东方财富网站-天天基金网-基金数据-基金申购状态

**调用签名**：`ak.fund_purchase_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `基金代码` | str | - |
| `基金简称` | str | - |
| `基金类型` | str | - |
| `最新净值/万份收益` | float64 | - |
| `最新净值/万份收益-报告时间` | str | - |
| `申购状态` | str | - |
| `赎回状态` | str | - |
| `下一开放日` | object | - |
| `购买起点` | float64 | - |
| `日累计限定金额` | float64 | - |
| `手续费` | float64 | 注意单位：% |

**取数范围/限制**：单次返回当前时刻所有历史数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:152](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L152)；[官方登记的源站页面](http://fund.eastmoney.com/Fund_sgzt_bzdm.html#fcode,asc_1)。

<a id="fund_rating_all"></a>

### `fund_rating_all`

**功能**：天天基金网-基金评级-基金评级总汇

**调用签名**：`ak.fund_rating_all()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `基金经理` | str | - |
| `基金公司` | str | - |
| `5星评级家数` | int64 | - |
| `上海证券` | float64 | - |
| `招商证券` | float64 | - |
| `济安金信` | float64 | - |
| `晨星评级` | float64 | - |
| `手续费` | float64 | - |
| `类型` | str | - |

**取数范围/限制**：单次返回所有基金评级数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_rating.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rating.py#L15)；[官方登记的源站页面](https://fund.eastmoney.com/data/fundrating.html)。

<a id="fund_rating_ja"></a>

### `fund_rating_ja`

**功能**：天天基金网-基金评级-济安金信评级

**调用签名**：`ak.fund_rating_ja(date: str='20230331')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20200930'; https://fund.eastmoney.com/data/fundrating_4.html 获取查询日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `基金经理` | str | - |
| `基金公司` | str | - |
| `3年期评级-3年评级` | int64 | - |
| `3年期评级-较上期` | float64 | - |
| `单位净值` | float64 | - |
| `日期` | object | - |
| `日增长率` | float64 | 注意单位：% |
| `近1年涨幅` | float64 | 注意单位：% |
| `近3年涨幅` | float64 | 注意单位：% |
| `近5年涨幅` | float64 | 注意单位：% |
| `手续费` | str | - |
| `类型` | str | - |

**取数范围/限制**：单次返回指定交易日的所有基金评级数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_rating.py:277](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rating.py#L277)；[官方登记的源站页面](https://fund.eastmoney.com/data/fundrating_4.html)。

<a id="fund_rating_sh"></a>

### `fund_rating_sh`

**功能**：天天基金网-基金评级-上海证券评级

**调用签名**：`ak.fund_rating_sh(date: str='20230630')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20230630'; https://fund.eastmoney.com/data/fundrating_3.html 获取查询日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `基金经理` | str | - |
| `基金公司` | str | - |
| `3年期评级-3年评级` | int64 | - |
| `3年期评级-较上期` | float64 | - |
| `5年期评级-5年评级` | float64 | - |
| `5年期评级-较上期` | float64 | - |
| `单位净值` | float64 | - |
| `日期` | object | - |
| `日增长率` | float64 | 注意单位：% |
| `近1年涨幅` | float64 | 注意单位：% |
| `近3年涨幅` | float64 | 注意单位：% |
| `近5年涨幅` | float64 | 注意单位：% |
| `手续费` | str | - |
| `类型` | str | - |

**取数范围/限制**：单次返回指定交易日的所有基金评级数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_rating.py:92](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rating.py#L92)；[官方登记的源站页面](https://fund.eastmoney.com/data/fundrating_3.html)。

<a id="fund_rating_zs"></a>

### `fund_rating_zs`

**功能**：天天基金网-基金评级-招商证券评级

**调用签名**：`ak.fund_rating_zs(date: str='20230331')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date='20230331'; https://fund.eastmoney.com/data/fundrating_2.html 获取查询日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `简称` | str | - |
| `基金经理` | str | - |
| `基金公司` | str | - |
| `3年期评级-3年评级` | int64 | - |
| `3年期评级-较上期` | float64 | - |
| `单位净值` | float64 | - |
| `日期` | object | - |
| `日增长率` | float64 | 注意单位：% |
| `近1年涨幅` | float64 | 注意单位：% |
| `近3年涨幅` | float64 | 注意单位：% |
| `近5年涨幅` | float64 | 注意单位：% |
| `手续费` | str | - |

**取数范围/限制**：单次返回指定交易日的所有基金评级数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_rating.py:190](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_rating.py#L190)；[官方登记的源站页面](http://fund.eastmoney.com/data/fundrating_2.html)。

<a id="fund_reits_hist_em"></a>

### `fund_reits_hist_em`

**功能**：东方财富网-行情中心-REITs-沪深 REITs-历史行情

**调用签名**：`ak.fund_reits_hist_em(symbol: str='508097')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="508097"; REITs 代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `最新价` | float64 | - |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定 symbol 的历史行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`95.push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_reits.py:116](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_reits.py#L116)；[官方登记的源站页面](https://quote.eastmoney.com/sh508097.html)。

<a id="fund_reits_hist_min_em"></a>

### `fund_reits_hist_min_em`

**功能**：东方财富网-行情中心-REITs-沪深 REITs-分时行情；该接口请求东方财富的行情服务器，短时间内多次调用会被临时限流

**调用签名**：`ak.fund_reits_hist_min_em(symbol: str='508097')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="508097"；REITs 代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | str | - |
| `最新价` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `昨收` | str | - |

**取数范围/限制**：单次返回指定 REITs 最近一个交易日的 1 分钟行情

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`95.push2.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_reits.py:173](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_reits.py#L173)；[官方登记的源站页面](https://quote.eastmoney.com/sh508097.html)。

<a id="fund_reits_spot_em"></a>

### `fund_reits_spot_em`

**功能**：东方财富网-行情中心-REITs-沪深 REITs-实时行情

**调用签名**：`ak.fund_reits_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `成交量` | int64 | - |
| `成交额` | float64 | - |
| `开盘价` | float64 | - |
| `最高价` | float64 | - |
| `最低价` | float64 | - |
| `昨收` | float64 | - |

**取数范围/限制**：单次返回所有 REITs 的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`95.push2.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_reits.py:46](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_reits.py#L46)；[官方登记的源站页面](http://quote.eastmoney.com/center/gridlist.html#fund_reits_all)。

<a id="fund_scale_change_em"></a>

### `fund_scale_change_em`

**功能**：天天基金网-基金数据-规模份额-规模变动

**调用签名**：`ak.fund_scale_change_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `截止日期` | object | - |
| `基金家数` | int64 | - |
| `期间申购` | float64 | 注意单位：亿份 |
| `期间赎回` | float64 | 注意单位：亿份 |
| `期末总份额` | float64 | 注意单位：亿份 |
| `期末净资产` | float64 | 注意单位：亿份 |

**取数范围/限制**：返回所有规模变动数据

**源码调用链内的东方财富服务域名**：`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_scale_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_scale_em.py#L15)；[官方登记的源站页面](https://fund.eastmoney.com/data/gmbdlist.html)。

<a id="fund_value_estimation_em"></a>

### `fund_value_estimation_em`

**功能**：东方财富网-数据中心-净值估算

**调用签名**：`ak.fund_value_estimation_em(symbol: str='全部')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='全部'; choice of {'全部', '股票型', '混合型', '债券型', '指数型', 'QDII', 'ETF联接', 'LOF', '场内交易基金'} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | str | - |
| `基金代码` | str | - |
| `基金名称` | str | - |
| `交易日-估算数据-估算值` | float64 | - |
| `交易日-估算数据-估算增长率` | str | - |
| `交易日-公布数据-单位净值` | float64 | - |
| `交易日-公布数据-日增长率` | str | - |
| `估算偏差` | str | - |
| `交易日-单位净值` | str | - |

**取数范围/限制**：单次返回当前交易日指定 symbol 的所有数据

**源码调用链内的东方财富服务域名**：`api.fund.eastmoney.com`、`fund.eastmoney.com`。

**依据**：[函数源码：akshare/fund/fund_em.py:1008](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fund/fund_em.py#L1008)；[官方登记的源站页面](https://fund.eastmoney.com/lof_fundguzhi1.html)。

<a id="category-bond"></a>

## 债券：10 个

<a id="bond_cb_comparison_em"></a>

### `bond_cb_comparison_em`

**功能**：东方财富网-行情中心-债券市场-可转债比价表

**调用签名**：`ak.bond_cb_comparison_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int32 | - |
| `转债代码` | str | - |
| `转债名称` | str | - |
| `转债最新价` | str | - |
| `转债涨跌幅` | str | 注意单位：% |
| `正股代码` | str | - |
| `正股名称` | str | - |
| `正股最新价` | str | - |
| `正股涨跌幅` | str | 注意单位：% |
| `转股价` | str | - |
| `转股价值` | str | - |
| `转股溢价率` | str | 注意单位：% |
| `纯债溢价率` | str | 注意单位：% |
| `回售触发价` | str | - |
| `强赎触发价` | str | - |
| `到期赎回价` | str | - |
| `纯债价值` | float64 | - |
| `开始转股日` | str | - |
| `上市日期` | str | - |
| `申购日期` | str | - |

**取数范围/限制**：单次返回当前交易时刻的所有可转债比价数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`16.push2.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_zh_cov.py:465](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_zh_cov.py#L465)；[官方登记的源站页面](https://quote.eastmoney.com/center/fullscreenlist.html#convertible_comparison)。

<a id="bond_cb_hist_min_em"></a>

### `bond_cb_hist_min_em`

**功能**：东方财富网-可转债-分时行情

**调用签名**：`ak.bond_cb_hist_min_em(symbol: str='sz128039', period: str='15', adjust: str='', start_date: str='1979-09-01 09:32:00', end_date: str='2222-01-01 09:32:00')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol='sz123106'；转债代码 |
| `period` | str | period='5'; choice of {'1', '5', '15', '30', '60'}；其中 1 分钟数据返回近 1 个交易日数据且不复权 |
| `adjust` | str | adjust=''; choice of {'', 'qfq', 'hfq'}; '': 不复权，'qfq': 前复权，'hfq': 后复权，其中 1 分钟数据返回近 1 个交易日数据且不复权 |
| `start_date` | str | start_date="1979-09-01 09:32:00"；日期时间；默认返回所有数据 |
| `end_date` | str | end_date="2222-01-01 09:32:00"；日期时间；默认返回所有数据 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定可转债、指定频率、复权调整和时间区间的分时数据，其中 1 分钟数据只返回近 1 个交易日数据且不复权；其余 period 只能获取近期的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_zh_cov.py:131](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_zh_cov.py#L131)；[官方登记的源站页面](https://quote.eastmoney.com/concept/sz128039.html)。

<a id="bond_cb_info_em"></a>

### `bond_cb_info_em`

**功能**：东方财富网-数据中心-新股数据-可转债详情

**调用签名**：`ak.bond_cb_info_em(symbol: str='123121', indicator: str='基本信息')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="123121"；可转债代码 |
| `indicator` | str | indicator="基本信息"; choice of {"基本信息", "中签号", "筹资用途", "重要日期"}，其中 "可转债重要条款" 在 "基本信息中" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `债券代码` | str | 返回 67 个字段 |

**取数范围/限制**：单次返回指定 symbol 的可转债详情数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_zh_cov.py:542](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_zh_cov.py#L542)；[官方登记的源站页面](https://data.eastmoney.com/kzz/detail/123121.html)。

<a id="bond_cb_list_em"></a>

### `bond_cb_list_em`

**功能**：东方财富网-数据中心-新股数据-可转债数据一览表

**调用签名**：`ak.bond_cb_list_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `债券代码` | str | - |
| `债券简称` | str | - |
| `申购日期` | object | - |
| `申购代码` | str | - |
| `申购上限` | float64 | 注意单位：万元 |
| `正股代码` | str | - |
| `正股简称` | str | - |
| `正股价` | float64 | - |
| `转股价` | float64 | - |
| `转股价值` | float64 | - |
| `债现价` | float64 | - |
| `转股溢价率` | float64 | 注意单位：% |
| `原股东配售-股权登记日` | float64 | - |
| `原股东配售-每股配售额` | float64 | - |
| `发行规模` | float64 | 注意单位：亿元 |
| `中签号发布日` | object | - |
| `中签率` | float64 | 注意单位：% |
| `上市时间` | object | - |
| `信用评级` | str | - |

**取数范围/限制**：单次返回当前交易时刻的所有可转债数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_zh_cov.py:309](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_zh_cov.py#L309)；[官方登记的源站页面](https://data.eastmoney.com/kzz/default.html)。

<a id="bond_cb_pre_min_em"></a>

### `bond_cb_pre_min_em`

**功能**：东方财富网-可转债-分时行情-盘前分时

**调用签名**：`ak.bond_cb_pre_min_em(symbol: str='sh113570')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="sh113570"；转债代码，需带交易所前缀 sh 或 sz |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | - |
| `最新价` | float64 | - |

**取数范围/限制**：单次返回指定可转债在最近一个交易日的盘前分时数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_zh_cov.py:264](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_zh_cov.py#L264)；[官方登记的源站页面](https://quote.eastmoney.com/concept/sz128039.html)。

<a id="bond_cb_value_analysis_em"></a>

### `bond_cb_value_analysis_em`

**功能**：东方财富网-行情中心-新股数据-可转债数据-可转债价值分析

**调用签名**：`ak.bond_cb_value_analysis_em(symbol: str='113527')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="113527"；可转债代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `收盘价` | float64 | 注意单位：元 |
| `纯债价值` | float64 | 注意单位：元 |
| `转股价值` | float64 | 注意单位：元 |
| `纯债溢价率` | float64 | 注意单位：% |
| `转股溢价率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有可转债价值分析数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_zh_cov.py:627](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_zh_cov.py#L627)；[官方登记的源站页面](https://data.eastmoney.com/kzz/detail/113527.html)。

<a id="bond_repo_hist_em"></a>

### `bond_repo_hist_em`

**功能**：东方财富网-行情中心-债券市场-质押式回购-历史数据

**调用签名**：`ak.bond_repo_hist_em(symbol: str='204001')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="204001"；质押式回购代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | int64 | - |
| `开盘` | float64 | - |
| `收盘` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |

**取数范围/限制**：单次返回所有历史行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_buy_back_em.py:156](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_buy_back_em.py#L156)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#bond_sh_buyback)。

<a id="bond_repo_sh_em"></a>

### `bond_repo_sh_em`

**功能**：东方财富网-行情中心-债券市场-上证质押式回购

**调用签名**：`ak.bond_repo_sh_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | - |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |

**取数范围/限制**：单次返回所有行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_buy_back_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_buy_back_em.py#L14)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#bond_sh_buyback)。

<a id="bond_repo_sz_em"></a>

### `bond_repo_sz_em`

**功能**：东方财富网-行情中心-债券市场-深证质押式回购

**调用签名**：`ak.bond_repo_sz_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | - |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | - |

**取数范围/限制**：单次返回所有行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_buy_back_em.py:85](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_buy_back_em.py#L85)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#bond_sz_buyback)。

<a id="bond_zh_us_yield_em"></a>

### `bond_zh_us_yield_em`

**功能**：东方财富网-数据中心-经济数据-中美国债收益率历史数据

**调用签名**：`ak.bond_zh_us_yield_em(start_date: str='19901219')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `start_date` | str | start_date="19901219" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `中国国债收益率2年` | float64 | - |
| `中国国债收益率5年` | float64 | - |
| `中国国债收益率10年` | float64 | - |
| `中国国债收益率30年` | float64 | - |
| `中国国债收益率10年-2年` | float64 | - |
| `中国GDP年增率` | float64 | - |
| `美国国债收益率2年` | float64 | - |
| `美国国债收益率5年` | float64 | - |
| `美国国债收益率10年` | float64 | - |
| `美国国债收益率30年` | float64 | - |
| `美国国债收益率10年-2年` | float64 | - |
| `美国GDP年增率` | float64 | - |

**取数范围/限制**：返回 start_date 开始后的所有交易日的数据；数据从 19901219 开始

**源码调用链内的东方财富服务域名**：`datacenter.eastmoney.com`。

**依据**：[函数源码：akshare/bond/bond_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/bond/bond_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/zmgzsyl.html)。

<a id="category-index"></a>

## 指数：10 个

<a id="index_code_id_map_em"></a>

### `index_code_id_map_em`

**功能**：东方财富-沪深京 A 股的股票代码与市场代码的对照，返回以股票代码为键、市场代码（1 为上海，0 为深圳和北京）为值的字典；该接口请求东方财富的行情服务器，短时间内多次调用会被临时限流

**调用签名**：`ak.index_code_id_map_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | object | 股票代码 |
| `市场代码` | int64 | 1: 上海；0: 深圳与北京 |

**取数范围/限制**：单次返回全部 A 股，需翻页获取，耗时较长；数据示例为示意

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`80.push2.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_zh_em.py:42](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_zh_em.py#L42)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#hs_a_board)。

<a id="index_global_hist_em"></a>

### `index_global_hist_em`

**功能**：东方财富网-行情中心-全球指数-历史行情数据

**调用签名**：`ak.index_global_hist_em(symbol: str='美元指数')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="美元指数"；可以通过 ak.index_global_spot_em() 获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `代码` | str | - |
| `名称` | object | - |
| `今开` | float64 | - |
| `最新价` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `振幅` | float64 | 主要单位：% |

**取数范围/限制**：官方注册表未单独说明。

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_global_em.py:94](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_global_em.py#L94)；[官方登记的源站页面](https://quote.eastmoney.com/gb/zsUDI.html)。

<a id="index_global_spot_em"></a>

### `index_global_spot_em`

**功能**：东方财富网-行情中心-全球指数-实时行情数据

**调用签名**：`ak.index_global_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | str | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | - |
| `开盘价` | float64 | - |
| `最高价` | float64 | - |
| `最低价` | float64 | - |
| `昨收价` | float64 | - |
| `振幅` | float64 | - |
| `最新行情时间` | object | 注意是指数所在地的时间 |

**取数范围/限制**：官方注册表未单独说明。

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_global_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_global_em.py#L15)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#global_qtzs)。

<a id="index_hk_daily_em"></a>

### `index_hk_daily_em`

**功能**：东方财富网-港股-股票指数数据

**调用签名**：`ak.index_hk_daily_em(symbol: str='HSTECF2L')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="HSTECF2L"；可以通过 ak.index_hk_spot_em() 获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `date` | str | - |
| `open` | float64 | - |
| `high` | float64 | - |
| `low` | float64 | - |
| `latest` | float64 | 最新价 |

**取数范围/限制**：单次返回指定 symbol 的所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`15.push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_stock_hk.py:234](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_stock_hk.py#L234)；[官方登记的源站页面](https://quote.eastmoney.com/gb/zsHSTECF2L.html)。

<a id="index_hk_spot_em"></a>

### `index_hk_spot_em`

**功能**：东方财富网-行情中心-港股-指数实时行情

**调用签名**：`ak.index_hk_spot_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `内部编号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |
| `成交量` | float64 | - |
| `成交额` | float64 | 注意单位：港元 |

**取数范围/限制**：单次返回所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`15.push2.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_stock_hk.py:148](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_stock_hk.py#L148)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#hk_index)。

<a id="index_us_sox_em"></a>

### `index_us_sox_em`

**功能**：费城半导体指数数据，数据区间从 19940504-至今

**调用签名**：`ak.index_us_sox_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `最新值` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `近3月涨跌幅` | float64 | 注意单位：% |
| `近6月涨跌幅` | float64 | 注意单位：% |
| `近1年涨跌幅` | float64 | 注意单位：% |
| `近2年涨跌幅` | float64 | 注意单位：% |
| `近3年涨跌幅` | float64 | 注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_sox_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_sox_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/hyzs_list_EMI00055562.html)。

<a id="index_zh_daily_em"></a>

### `index_zh_daily_em`

**功能**：东方财富股票指数数据，历史数据按日频率更新

**调用签名**：`ak.index_zh_daily_em(symbol: str='csi931151', start_date: str='19900101', end_date: str='20500101')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="sz399552"；支持 sz: 深交所，sh: 上交所，bj: 北交所，csi: 中证指数 + id(000905) |
| `start_date` | str | start_date="19900101" |
| `end_date` | str | end_date="20500101" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `date` | str | 东方财富的数据开始时间，不是证券上市时间 |
| `open` | float64 | - |
| `close` | float64 | - |
| `high` | float64 | - |
| `low` | float64 | - |
| `volume` | int64 | - |
| `amount` | float64 | - |

**取数范围/限制**：单次返回具体指数的所有历史行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_stock_zh.py:506](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_stock_zh.py#L506)；[官方登记的源站页面](http://quote.eastmoney.com/center/hszs.html)。

<a id="index_zh_hist_em"></a>

### `index_zh_hist_em`

**功能**：东方财富网-中国股票指数-行情数据

**调用签名**：`ak.index_zh_hist_em(symbol: str='000859', period: str='daily', start_date: str='19700101', end_date: str='22220101')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="399282"；指数代码，此处不用市场标识 |
| `period` | str | period="daily"; choice of {'daily', 'weekly', 'monthly'} |
| `start_date` | str | start_date="19700101"；开始日期 |
| `end_date` | str | end_date="22220101"；结束时间 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 交易日 |
| `开盘` | float64 | 开盘价 |
| `收盘` | float64 | 收盘价 |
| `最高` | float64 | 最高价 |
| `最低` | float64 | 最低价 |
| `成交量` | int32 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `振幅` | float64 | 注意单位：% |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | 注意单位：元 |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回具体指数指定 period 从 start_date 到 end_date 的之间的近期数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`80.push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_zh_em.py:55](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_zh_em.py#L55)；[官方登记的源站页面](http://quote.eastmoney.com/center/hszs.html)。

<a id="index_zh_hist_min_em"></a>

### `index_zh_hist_min_em`

**功能**：东方财富网-指数数据-分时行情

**调用签名**：`ak.index_zh_hist_min_em(symbol: str='399006', period: str='1', start_date: str='1979-09-01 09:32:00', end_date: str='2222-01-01 09:32:00')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="399006"；指数代码，此处不用市场标识 |
| `period` | str | period="1"; choice of {'1', '5', '15', '30', '60'}，其中 1 分钟数据只能返回当前的，其余只能返回近期的数据 |
| `start_date` | str | start_date="1979-09-01 09:32:00"；开始日期时间 |
| `end_date` | str | end_date="2222-01-01 09:32:00"；结束时间时间 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | 交易日 |
| `开盘` | float64 | 开盘价 |
| `收盘` | float64 | 收盘价 |
| `最高` | float64 | 最高价 |
| `最低` | float64 | 最低价 |
| `成交量` | int64 | 注意单位：手 |
| `成交额` | float64 | 注意单位：元 |
| `均价` | float64 | - |

**取数范围/限制**：单次返回具体指数指定 period 从 start_date 到 end_date 的之间的近期数据，该接口不能返回所有历史数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`80.push2.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_zh_em.py:191](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_zh_em.py#L191)；[官方登记的源站页面](https://quote.eastmoney.com/center/hszs.html)。

<a id="index_zh_spot_em"></a>

### `index_zh_spot_em`

**功能**：东方财富网-行情中心-沪深京指数

**调用签名**：`ak.index_zh_spot_em(symbol: str='上证系列指数')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="上证系列指数"；choice of {"沪深重要指数", "上证系列指数", "深证系列指数", "指数成份", "中证系列指数"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `今开` | float64 | - |
| `昨收` | float64 | - |
| `量比` | float64 | - |

**取数范围/限制**：单次返回所有指数的实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`33.push2.eastmoney.com`、`48.push2.eastmoney.com`。

**依据**：[函数源码：akshare/index/index_stock_zh.py:208](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/index/index_stock_zh.py#L208)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#index_sz)。

<a id="category-futures"></a>

## 期货：8 个

<a id="futures_comex_inventory"></a>

### `futures_comex_inventory`

**功能**：东方财富网-数据中心-期货期权-COMEX 库存数据

**调用签名**：`ak.futures_comex_inventory(symbol: str='黄金')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="黄金"; choice of {"黄金", "白银"} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `日期` | object | - |
| `COMEX{symbol}库存量-吨` | float64 | 注意单位：盎司 |
| `COMEX{symbol}库存量-盎司` | float64 | 注意单位：吨 |

**取数范围/限制**：单次返回指定 symbol 的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_comex_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_comex_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/pmetal/comex/by.html)。

<a id="futures_contract_detail_em"></a>

### `futures_contract_detail_em`

**功能**：东方财富-期货-期货合约详情数据

**调用签名**：`ak.futures_contract_detail_em(symbol: str='v2701F')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="v2701F"；请参考东方财富的期货品种标识：https://quote.eastmoney.com/center/futures.html |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `item` | str | 合约具体的项目 |
| `value` | str | 合约具体的项目值 |

**`item` 项目**：`交易品种`、`交易代码`、`交易单位`、`报价单位`、`上市交易所`、`最小变动价格`、`跌涨停板幅度`、`合约交割月份`、`交易时间`、`最后交易日`、`最后交割日`、`交割品级`、`最初交易保证金`、`交割方式`。

**取数范围/限制**：单次返回指定 symbol 的合约详情数据

**源码调用链内的东方财富服务域名**：`futsse-static.eastmoney.com`、`quote.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_contract_detail.py:42](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_contract_detail.py#L42)；[官方登记的源站页面](https://quote.eastmoney.com/qihuo/v2602F.html)。

<a id="futures_global_hist_em"></a>

### `futures_global_hist_em`

**功能**：东方财富网-行情中心-期货市场-国际期货-历史行情数据

**调用签名**：`ak.futures_global_hist_em(symbol: str='HG00Y')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="HG00Y"；品种代码；可以通过 ak.futures_global_realtime_em() 来获取所有可获取历史行情数据的品种代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `代码` | str | - |
| `名称` | object | - |
| `开盘` | float64 | - |
| `最新价` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `总量` | int64 | - |
| `涨幅` | float64 | 注意单位：% |
| `持仓` | str | - |
| `日增` | int64 | - |

**取数范围/限制**：单次返回指定品种的历史数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_hf_em.py:170](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_hf_em.py#L170)；[官方登记的源站页面](https://quote.eastmoney.com/globalfuture/HG25J.html)。

<a id="futures_global_realtime_em"></a>

### `futures_global_realtime_em`

**功能**：东方财富网-行情中心-期货市场-国际期货-实时行情数据

**调用签名**：`ak.futures_global_realtime_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨结` | float64 | - |
| `成交量` | int64 | - |
| `买盘` | int64 | - |
| `卖盘` | int64 | - |
| `持仓量` | int64 | - |

**取数范围/限制**：单次返回所有期货品种的实时行情数据

**源码调用链内的东方财富服务域名**：`futsseapi.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_hf_em.py:87](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_hf_em.py#L87)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#futures_global)。

<a id="futures_hist_em"></a>

### `futures_hist_em`

**功能**：东方财富网-期货行情-行情数据；其中 weekly, monthly 获取的成交额和持仓量未经验证

**调用签名**：`ak.futures_hist_em(symbol: str='热卷主连', period: str='daily', start_date: str='19900101', end_date: str='20500101')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="热卷主连"；具体合约可以通过 ak.futures_hist_table_em() 获取所有当期能获取数据的合约表 |
| `period` | str | period="daily"; choice of {"daily", "weekly", "monthly"} |
| `start_date` | str | start_date="19900101"; |
| `end_date` | str | end_date="20500101"; |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `时间` | object | - |
| `开盘` | int64 | - |
| `最高` | int64 | - |
| `最低` | int64 | - |
| `收盘` | int64 | - |
| `涨跌` | int64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `成交量` | int64 | - |
| `成交额` | int64 | - |
| `持仓量` | int64 | - |

**取数范围/限制**：单次返回指定 symbol 的所有数据；只能获取当期合约；

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`futsse-static.eastmoney.com`、`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_hist_em.py:92](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_hist_em.py#L92)；[官方登记的源站页面](https://qhweb.eastmoney.com/quote)。

<a id="futures_hist_table_em"></a>

### `futures_hist_table_em`

**功能**：东方财富网-期货行情-交易所品种对照表，用于查询 futures_hist_em 可用的品种与合约代码

**调用签名**：`ak.futures_hist_table_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `市场简称` | str | - |
| `合约中文代码` | str | - |
| `合约代码` | str | - |

**取数范围/限制**：单次返回所有交易所的品种对照表

**源码调用链内的东方财富服务域名**：`futsse-static.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_hist_em.py:78](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_hist_em.py#L78)；[官方登记的源站页面](https://quote.eastmoney.com/qihuo/al2505.html)。

<a id="futures_inventory_em"></a>

### `futures_inventory_em`

**功能**：东方财富网-期货数据-库存数据；近 60 个交易日的期货库存日频率数据

**调用签名**：`ak.futures_inventory_em(symbol: str='A')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="A"；支持品种代码（不区分大小写）和中文名称，中文名称参见：https://data.eastmoney.com/ifdata/kcsj.html |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 日期 |
| `库存` | int64 | 库存数据 |
| `增减` | float64 | 相对前一个交易日的增减 |

**取数范围/限制**：返回指定交易所指定品种的期货库存数据，仓单日报数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_inventory_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_inventory_em.py#L14)；[官方登记的源站页面](http://data.eastmoney.com/ifdata/kcsj.html)。

<a id="futures_spot_stock"></a>

### `futures_spot_stock`

**功能**：东方财富网-数据中心-现货与股票

**调用签名**：`ak.futures_spot_stock(symbol: str='能源')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="能源"; choice of {'能源', '化工', '塑料', '纺织', '有色', '钢铁', '建材', '农副'} |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `商品名称` | str | - |
| `近5月` | float64 | 注意：具体的日期 |
| `近4月` | float64 | 注意：具体的日期 |
| `近3月` | float64 | 注意：具体的日期 |
| `近2月` | float64 | 注意：具体的日期 |
| `近1月` | float64 | 注意：具体的日期 |
| `最新价` | float64 | - |
| `近半年涨跌幅` | float64 | 注意单位：% |
| `生产商` | str | 注意：字符串组成 |
| `下游用户` | str | 注意：字符串组成 |

**取数范围/限制**：单次返回指定 indicator 的所有数据

**源码调用链内的东方财富服务域名**：`data.eastmoney.com`。

**依据**：[函数源码：akshare/futures/futures_spot_stock_em.py:15](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_spot_stock_em.py#L15)；[官方登记的源站页面](https://data.eastmoney.com/ifdata/xhgp.html)。

<a id="category-option"></a>

## 期权：6 个

<a id="option_lhb_em"></a>

### `option_lhb_em`

**功能**：东方财富网-数据中心-期货期权-期权龙虎榜单-金融期权

**调用签名**：`ak.option_lhb_em(symbol: str='510050', indicator: str='期权交易情况-认沽交易量', date: str='20220121')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="510050"; choice of {"510050", "510300", "159919"} |
| `indicator` | str | indicator="期权交易情况-认沽交易量"; choice of {"期权交易情况-认沽交易量","期权持仓情况-认沽持仓量", "期权交易情况-认购交易量", "期权持仓情况-认购持仓量"} |
| `date` | str | date="20220121" |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `交易类型` | str | - |
| `交易日期` | object | - |
| `证券代码` | str | - |
| `标的名称` | str | - |
| `名次` | float64 | - |
| `机构` | str | - |
| `XX量` | float64 | 注意：根据 indicator 而变化 |
| `增减` | float64 | - |
| `净XX量` | float64 | 注意：根据 indicator 而变化 |
| `占总交易量比例` | float64 | - |

**取数范围/限制**：单次返回指定 symbol, indicator 和 trade_date 的所有数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/option/option_lhb_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/option/option_lhb_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/other/qqlhb.html)。

<a id="option_min_em"></a>

### `option_min_em`

**功能**：东方财富网-行情中心-期权市场-分时行情

**调用签名**：`ak.option_min_em(symbol: str='MO2404-P-4450')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="MO2402-C-5400"；通过 **ak.option_realtime_em()** 获取 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `time` | str | - |
| `close` | int64 | - |
| `high` | int64 | - |
| `low` | int64 | - |
| `volume` | int64 | 注意单位：手 |
| `amount` | int64 | - |

**取数范围/限制**：单次返回指定 symbol 的分时行情数据；只能获取近期合约的数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`23.push2.eastmoney.com`、`futsseapi.eastmoney.com`、`push2.eastmoney.com`。

**依据**：[函数源码：akshare/option/option_finance_sina.py:867](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/option/option_finance_sina.py#L867)；[官方登记的源站页面](https://wap.eastmoney.com/quote/stock/151.cu2404P61000.html)。

<a id="option_premium_analysis_em"></a>

### `option_premium_analysis_em`

**功能**：东方财富网-数据中心-特色数据-期权折溢价

**调用签名**：`ak.option_premium_analysis_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `期权代码` | str | - |
| `期权名称` | str | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：%; |
| `行权价` | float64 | - |
| `折溢价率` | float64 | 注意：折溢价反映的是投资者以现价买入某期权并持有至到期时，标的需要上升或下跌多少才能使这笔投资保本。 |
| `标的名称` | str | - |
| `标的最新价` | float64 | - |
| `标的涨跌幅` | float64 | - |
| `盈亏平衡价` | float64 | 注意：指期权投资者实现投资收益为零时标的证券的价格。 |
| `到期日` | object | - |

**取数范围/限制**：单次返回所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/option/option_premium_analysis_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/option/option_premium_analysis_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/other/premium.html)。

<a id="option_realtime_em"></a>

### `option_realtime_em`

**功能**：东方财富网-行情中心-期权市场

**调用签名**：`ak.option_realtime_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `成交量` | float64 | - |
| `成交额` | float64 | - |
| `持仓量` | float64 | - |
| `行权价` | float64 | - |
| `剩余日` | float64 | - |
| `日增` | float64 | - |
| `昨结` | float64 | - |
| `今开` | float64 | - |
| `市场标识` | int64 | - |

**取数范围/限制**：单次返回全部合约的实时行情

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`23.push2.eastmoney.com`、`futsseapi.eastmoney.com`。

**依据**：[函数源码：akshare/option/option_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/option/option_em.py#L14)；[官方登记的源站页面](https://quote.eastmoney.com/center/qqsc.html)。

<a id="option_risk_analysis_em"></a>

### `option_risk_analysis_em`

**功能**：东方财富网-数据中心-特色数据-期权风险分析

**调用签名**：`ak.option_risk_analysis_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `期权代码` | str | - |
| `期权名称` | str | - |
| `最新价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：%; |
| `杠杆比率` | float64 | 注意：杠杆比率=标价价格÷期权价格，杠杆反映投资标的相对投资期权的成本比例。 |
| `实际杠杆比率` | float64 | 注意：实际杠杆比率=对冲值×杠杆比率，透过实际杠杆比率，投资者可知道当标的涨跌1%时，期权的理论价格会变动多少个百分点。 |
| `Delta` | float64 | 注意：指期权标的股票价格变化对期权价格的影响程度。Delta=期权价格变化/期权标的股票价格变化。股票价格与认购期权价值为正相关关系，与认沽期权价值为负相关关系。 |
| `Gamma` | float64 | 注意：指期权标的股票价格变化对Delta值的影响程度。Gamma=Delta的变化／期权标的股票价格变化。 |
| `Vega` | float64 | 注意：指合约标的证券价格波动率变化对期权价值的影响程度。Vega=期权价值变化/波动率的变化。波动率与认购、认沽期权价值均为正相关关系。 |
| `Rho` | float64 | 注意：指无风险利率变化对期权价格的影响程度。Rho=期权价格的变化／无风险利率的变化。市场无风险利率与认购期权价值为正相关，与认沽期权为负相关。 |
| `Theta` | float64 | 注意：指到期时间变化对期权价值的影响程度。Theta=期权价值变化/到期时间变化。到期期限与认购、认沽期权价值均为正相关关系。 |
| `到期日` | object | - |

**取数范围/限制**：单次返回所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/option/option_risk_analysis_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/option/option_risk_analysis_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/other/riskanal.html)。

<a id="option_value_analysis_em"></a>

### `option_value_analysis_em`

**功能**：东方财富网-数据中心-特色数据-期权价值分析

**调用签名**：`ak.option_value_analysis_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `期权代码` | str | - |
| `期权名称` | str | - |
| `最新价` | float64 | - |
| `时间价值` | float64 | 注意：指在期权剩余有效期内，合约标的价格变动有利于期权权利方的可能性。时间价值和内在价值共同构成期权的总价值。 |
| `内在价值` | float64 | 注意：指假如期权立即履行时该期权的价值，只能为正数或者为零。内在价值与时间价值共同构成期权的总价值。 |
| `隐含波动率` | float64 | 注意：指期权市场投资者在进行期权交易时对未来波动率的认识，且该认识已反映在期权的定价过程中。 |
| `理论价格` | float64 | 注意：采用 Black-Scholes 期权定价模型，推导出的期权理论价格。 |
| `标的名称` | str | - |
| `标的最新价` | float64 | - |
| `标的近一年波动率` | float64 | 注意：指一种衡量股票价格变化剧烈程度的指标，一般用百分数表示。股价波动率与认购期权、认沽期权价值均为正相关关系。 |
| `到期日` | object | - |

**取数范围/限制**：单次返回所有数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/option/option_value_analysis_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/option/option_value_analysis_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/other/valueAnal.html)。

<a id="category-energy"></a>

## 能源：2 个

<a id="energy_oil_detail"></a>

### `energy_oil_detail`

**功能**：东方财富-数据中心-中国油价-地区油价

**调用签名**：`ak.energy_oil_detail(date: str='20261113')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `date` | str | date="20200319"；此日期为调价日期，通过调用 ak.energy_oil_hist() 可以获取历史调价日期 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | 价格调整的日期 |
| `地区` | str | - |
| `0号柴油` | float64 | 注意单位：元/升 |
| `92号汽油` | float64 | 注意单位：元/升 |
| `95号汽油` | float64 | 注意单位：元/升 |
| `89号汽油` | float64 | 注意单位：元/升 |
| `0号柴油涨跌` | float64 | 注意单位：元/升 |
| `92号汽油涨跌` | float64 | 注意单位：元/升 |
| `95号汽油涨跌` | float64 | 注意单位：元/升 |
| `89号汽油涨跌` | float64 | 注意单位：元/升 |
| `0号柴油调整前价格` | float64 | 注意单位：元/升；上一次调整时的价格 |
| `92号汽油调整前价格` | float64 | 注意单位：元/升；上一次调整时的价格 |
| `95号汽油调整前价格` | float64 | 注意单位：元/升；上一次调整时的价格 |
| `89号汽油调整前价格` | float64 | 注意单位：元/升；上一次调整时的价格 |

**取数范围/限制**：返回指定调价日的全国各地区的油价的历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/energy/energy_oil_em.py:49](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/energy/energy_oil_em.py#L49)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/oil_default.html)。

<a id="energy_oil_hist"></a>

### `energy_oil_hist`

**功能**：东方财富-数据中心-中国油价-汽柴油历史调价信息

**调用签名**：`ak.energy_oil_hist()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `调整日期` | object | 价格调整的日期 |
| `汽油价格` | int64 | 注意单位：元/吨 |
| `柴油价格` | int64 | 注意单位：元/吨 |
| `汽油涨跌` | float64 | 注意单位：元/吨 |
| `柴油涨跌` | float64 | 注意单位：元/吨 |

**取数范围/限制**：单次返回中国油价的所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/energy/energy_oil_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/energy/energy_oil_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/oil_default.html)。

<a id="category-fx"></a>

## 外汇：2 个

<a id="fx_hist_em"></a>

### `fx_hist_em`

**功能**：东方财富网-行情中心-外汇市场-所有汇率-历史行情数据

**调用签名**：`ak.fx_hist_em(symbol: str='USDCNH')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="USDCNH"；品种代码；可以通过 ak.fx_realtime_em() 来获取所有可获取历史行情数据的品种代码 |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | - |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |

**取数范围/限制**：单次返回指定 symbol 的历史行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/fx/fx_forex_em.py:76](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fx/fx_forex_em.py#L76)；[官方登记的源站页面](https://quote.eastmoney.com/cnyrate/EURCNYC.html)。

<a id="fx_realtime_em"></a>

### `fx_realtime_em`

**功能**：东方财富网-行情中心-外汇市场-所有汇率-实时行情数据

**调用签名**：`ak.fx_realtime_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `序号` | int64 | - |
| `代码` | str | - |
| `名称` | object | - |
| `最新价` | float64 | - |
| `涨跌额` | float64 | - |
| `涨跌幅` | float64 | - |
| `今开` | float64 | - |
| `最高` | float64 | - |
| `最低` | float64 | - |
| `昨收` | float64 | - |

**取数范围/限制**：单次返回所有实时行情数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2.eastmoney.com`。

**依据**：[函数源码：akshare/fx/fx_forex_em.py:16](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/fx/fx_forex_em.py#L16)；[官方登记的源站页面](https://quote.eastmoney.com/center/gridlist.html#forex_all)。

<a id="category-interest_rate"></a>

## 利率：2 个

<a id="interest_rate_interbank_em"></a>

### `interest_rate_interbank_em`

**功能**：东方财富-拆借利率一览-具体市场的具体品种的具体指标的拆借利率数据

**调用签名**：`ak.interest_rate_interbank_em(market: str='上海银行同业拆借市场', symbol: str='Shibor人民币', indicator: str='隔夜')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `market` | str | market="上海银行同业拆借市场"；参见 **市场-品种-指标一览表** |
| `symbol` | str | symbol="Shibor人民币"；参见 **市场-品种-指标一览表** |
| `indicator` | str | indicator="隔夜"；参见 **市场-品种-指标一览表** |

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `报告日` | str | - |
| `利率` | float64 | 注意单位：% |
| `涨跌` | float64 | 注意单位：BP |

**取数范围/限制**：返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/interest_rate/interest_rate_interbank_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/interest_rate/interest_rate_interbank_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/shibor/shibor.aspx?m=sg&t=88&d=99333&cu=sgd&type=009065&p=79)。

<a id="interest_rate_lpr_em"></a>

### `interest_rate_lpr_em`

**功能**：中国 LPR 品种数据，数据区间从 19910421-至今

**调用签名**：`ak.interest_rate_lpr_em()`

**参数**：无公开输入参数。

**返回数据**：`pandas.DataFrame`。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `日期` | object | - |
| `1年期LPR` | float64 | 注意单位：% |
| `5年期以上LPR` | float64 | 注意单位：% |
| `短期贷款利率` | float64 | 6 个月至 1 年（含）；注意单位：% |
| `中长期贷款利率` | float64 | 5 年以上；注意单位：% |

**取数范围/限制**：单次返回所有历史数据

**源码调用链内的东方财富服务域名**：`datacenter-web.eastmoney.com`。

**依据**：[函数源码：akshare/interest_rate/interest_rate_lpr_em.py:14](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/interest_rate/interest_rate_lpr_em.py#L14)；[官方登记的源站页面](https://data.eastmoney.com/cjsj/globalRateLPR.html)。

<a id="category-research"></a>

## 研究用行情整理：1 个

<a id="research_rv_input_stock_em"></a>

### `research_rv_input_stock_em`

**功能**：从东方财富获取股票的分钟行情，并整理成 research_yz_rv 计算已实现波动率所需的格式：以时间为索引，开盘、最高、最低、收盘改名为 Open、High、Low、Close，其余列与 stock_zh_a_hist_min_em 相同；该接口请求东方财富的行情服务器，短时间内多次调用会被临时限流

**调用签名**：`ak.research_rv_input_stock_em(symbol='000001', start_date='2021-10-20 09:30:00', end_date='2024-11-01 15:00:00', period='1', adjust='hfq')`

**参数**：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `symbol` | str | symbol="000001"；股票代码，如"000001" |
| `start_date` | str | start_date="2026-11-12 09:30:00"；开始日期时间，格式"YYYY-MM-DD HH:MM:SS" |
| `end_date` | str | end_date="2026-11-13 15:00:00"；结束日期时间，格式"YYYY-MM-DD HH:MM:SS" |
| `period` | str | period="1"；时间周期，可选{'1','5','15','30','60'}分钟 |
| `adjust` | str | adjust="hfq"；复权方式，可选{'','qfq'(前复权),'hfq'(后复权)} |

**返回数据**：`pandas.DataFrame`。

**字段说明**：源码调用 stock_zh_a_hist_min_em，把时间设为 Date 索引，把 OHLC 列重命名；成交量、成交额及其他列原样保留。下表按依赖接口文档列合并推导，具体列取决于 period；不是只返回四个价格列。

| 字段/索引 | 文档类型 | 含义或单位 |
| --- | --- | --- |
| `Date（索引）` | DatetimeIndex | 由“时间”转换得到，不是普通数据列 |
| `Open` | float64 | - |
| `Close` | float64 | - |
| `High` | float64 | - |
| `Low` | float64 | - |
| `成交量` | float64 | 注意单位：手 |
| `成交额` | float64 | - |
| `均价` | float64 | - |
| `涨跌幅` | float64 | 注意单位：% |
| `涨跌额` | float64 | - |
| `振幅` | float64 | 注意单位：% |
| `换手率` | float64 | 注意单位：% |

**取数范围/限制**：单次返回指定股票指定时间段的分钟数据

**限流标记**：`eastmoney_push2`（注册表声明；不代表固定可用 QPS）。

**源码调用链内的东方财富服务域名**：`push2his.eastmoney.com`。

**依据**：[函数源码：akshare/research/research_rv.py:13](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/research/research_rv.py#L13)；[官方登记的源站页面](https://quote.eastmoney.com/concept/sh603777.html?from=classic)。

## 附录：主数据不来自东方财富，但调用依赖东方财富的接口

`futures_settlement_price_sgx(date=...)`：主体结果是新加坡交易所发布的指定交易日期货结算价格表。源码先由内部函数 `__fetch_ftse_index_futu` 请求东方财富 `push2his.eastmoney.com` 的 `100.STI` 指数日线，推算新交所下载文件编号，再从 `links.sgx.com` 下载 `FUTURE.zip` 并读取表格。

因此它不属于前述 400 个东方财富主来源或行情派生接口，但如果问题是“哪些公开接口会访问东方财富”，应将它计入，总数为 401。

[依赖计算及下载逻辑源码](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/futures/futures_settlement_price_sgx.py#L20)。

## 来源与复核记录

- [公开导出清单 __all__](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/__init__.py)
- [官方接口注册表：功能、参数、输出字段、范围、限流标记](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/data/interfaces.json)
- [官方改名与移除记录](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/akshare/data/renames.json)
- [当前更新日志](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/docs/changelog.md)
- [统计源码快照](https://github.com/akfamily/akshare/tree/4b9270c778d5c88a046dd33aaaf2eed866bd5c04)

已核验 400 个名称全部属于当前公共导出、每个都有对应函数定义；分类合计 400，无重复。
已核对官方源站域名与请求实现，并检查不属于主来源集合但仍依赖东方财富的调用链；研究包装函数的函数体内导入另行确认。
CSV 与本文使用同一批 400 条记录；主清单不含上述新交所边界条目，也不含当前未导出的历史旧名。

上游资料采用 MIT License，Copyright (c) 2019-2026 AKFamily。
[上游许可证](https://github.com/akfamily/akshare/blob/4b9270c778d5c88a046dd33aaaf2eed866bd5c04/LICENSE)。
