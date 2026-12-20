"""查询句柄：渠道无关的检索意图，把渠道参数挡在领域边界之外。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class BoardQuery:
    """板块成分股（可按资金流周期排序）。"""

    board: str = "BK0438"
    period: str = "10d"  # day / 5d / 10d
    page: int = 1
    size: int = 8


@dataclass(frozen=True)
class BoardSpotQuery:
    """单板块完整实时指标（push2 stock/get）。

    ``code`` 必须是 ``BK`` 开头的板块代码，如 ``BK0438``。
    """

    code: str = "BK0438"


@dataclass(frozen=True)
class BoardConstituentFullQuery:
    """板块成分股完整行情（clist，fltt=2）。

    ``board`` 必须是 ``BK`` 开头板块代码；``sort`` 为上游 ``f*`` 排序字段。
    默认每页 20 条，单页上限 100；单页取数，不自动翻页。
    """

    board: str = "BK0438"
    sort: str = "f3"
    page: int = 1
    size: int = 20


@dataclass(frozen=True)
class MarketQuery:
    """沪深京 A 股全市场列表（可按市场 / 板块范围筛选）。"""

    sort: str = "f3"
    page: int = 1
    size: int = 20
    scope: str = "all"  # all / sh / sz / bj / kc 科创板 / cy 创业板 / new 新股 / st 风险警示


@dataclass(frozen=True)
class KlineQuery:
    """历史 K 线（日 / 周 / 月，前 / 后 / 不复权）。

    ``market="hk"`` 时价格单位为港元、成交量单位为股（不是手）。
    """

    code: str = "000001"
    market: str = "sz"  # sz 深市 / sh 沪市 / bj 北交所 / csi 中证指数 / hk 港股
    period: str = "day"  # day / week / month / 5m / 15m / 30m / 60m
    adjust: str = "qfq"  # qfq 前复权 / hfq 后复权 / none 不复权
    beg: str = "0"  # 起始日期 YYYYMMDD，0 表示不限
    end: str = "20500101"  # 结束日期 YYYYMMDD


@dataclass(frozen=True)
class UsKlineQuery:
    """美股历史 K 线查询（显式 secid，日/周/月，前/后/不复权）。

    ``secid`` 必须是 ``f13.f12`` 形式（如 ``105.NVDA``）；美元计价、成交量为股。
    """

    secid: str = "105.NVDA"
    period: str = "day"  # day / week / month
    adjust: str = "none"  # none / qfq / hfq
    beg: str = "19700101"
    end: str = "22220101"


@dataclass(frozen=True)
class UsMinuteQuery:
    """美股最近窗口分钟查询（secid 形如 ``105.TSLA``，仅最近 5 个交易日）。

    ``start_date`` / ``end_date`` 只对返回的最近窗口做本地筛选，不扩大窗口。
    """

    secid: str = "105.TSLA"
    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class UsStockSpotQuery:
    """美股全市场实时行情查询（当前仅 all 一个数据集）。"""

    dataset: str = "all"


@dataclass(frozen=True)
class UsPinkSpotQuery:
    """美股粉单市场行情查询（当前仅 all 一个数据集）。"""

    dataset: str = "all"


@dataclass(frozen=True)
class UsFamousSpotQuery:
    """知名美股类别查询（六类：tech/finance/medical_food/media/auto_energy/manufacturing_retail）。"""

    category: str = "tech"


@dataclass(frozen=True)
class UsFinancialIndicatorQuery:
    """美股历史主要指标查询（年报 / 单季报 / 累计季报，按 ticker 解析 SECUCODE）。"""

    code: str = "TSLA"
    dataset: str = "annual"  # annual / single / cumulative


@dataclass(frozen=True)
class UsFinancialReportQuery:
    """美股三表查询（资产负债表/综合损益表/现金流量表 × 年报/单季报/累计季报）。"""

    code: str = "TSLA"
    dataset: str = "balance_annual"


@dataclass(frozen=True)
class TrendQuery:
    """分时行情（trends2，ndays 日分时）。"""

    code: str = "000001"
    market: str = "sz"  # sz 深市 / sh 沪市 / bj 北交所 / bk 板块 / hk 港股
    ndays: int = 1  # 分时天数，1 当日 / 5 五日
    iscr: int = 0  # 是否含前收盘
    iscca: int = 0  # 是否含成交额累计


@dataclass(frozen=True)
class PreMinTrendQuery:
    """含盘前集合竞价分钟（09:15–09:25）的当日分时行情（trends2，iscr=1）。"""

    code: str = "000001"
    market: str = "sz"  # sz / sh / bj


@dataclass(frozen=True)
class IntradayQuery:
    """当日逐笔成交（details，一次返回采集时点前的当日全部逐笔）。"""

    code: str = "000001"
    market: str = "sz"  # sz / sh / bj


@dataclass(frozen=True)
class ChipDistributionQuery:
    """个股筹码分布（由最近 210 根日 K 在本地按上游算法计算）。"""

    code: str = "000001"
    market: str = "sz"  # sz / sh / bj
    adjust: str = "none"  # qfq 前复权 / hfq 后复权 / none 不复权


@dataclass(frozen=True)
class HsgtFundMinQuery:
    """沪深港通资金分时（kamtbs.rtmin）；``market`` 为 north 北向 / south 南向。"""

    market: str = "south"


@dataclass(frozen=True)
class HsgtHkSpotQuery:
    """港股通标的行情快照。

    ``market``：``sh`` 沪港通（默认，保留既有行为）/ ``sz`` 深港通 / ``all`` 合并。
    """

    market: str = "sh"


@dataclass(frozen=True)
class HkFamousSpotQuery:
    """知名港股实时行情快照；无业务筛选参数，保留查询句柄以统一签名。"""


@dataclass(frozen=True)
class FundFlowQuery:
    """个股历史资金流（fflow/daykline，日线）。"""

    code: str = "000001"
    market: str = "sz"  # sz 深市 / sh 沪市 / bj 北交所


@dataclass(frozen=True)
class BoardFundFlowQuery:
    """板块（行业 / 概念 / 地域）历史资金流（fflow/daykline，日线）。"""

    board: str = "BK0438"  # 板块代码，如 BK0438


@dataclass(frozen=True)
class StockFundFlowRankQuery:
    """个股资金流排行；默认取今日，全量模式自动翻完全部页。"""

    indicator: str = "今日"  # 今日 / 3日 / 5日 / 10日
    page: int | None = None  # None 自动翻页；指定正整数时只取一页
    size: int = 100


@dataclass(frozen=True)
class StockMainFundFlowQuery:
    """主力净流入排名；默认查询上游的全部股票范围。"""

    symbol: str = "全部股票"
    page: int | None = None
    size: int = 100


@dataclass(frozen=True)
class BoardFundFlowRankQuery:
    """行业 / 概念 / 地域板块资金流排行。"""

    indicator: str = "今日"  # 今日 / 5日 / 10日
    sector_type: str = "行业资金流"  # 行业资金流 / 概念资金流 / 地域资金流
    page: int | None = None
    size: int = 100


@dataclass(frozen=True)
class BoardFundFlowComponentQuery:
    """板块成分股资金流；symbol 使用东方财富板块代码。"""

    symbol: str = "BK1034"
    indicator: str = "今日"  # 今日 / 5日 / 10日
    page: int | None = None
    size: int = 100


@dataclass(frozen=True)
class IndexFundFlowQuery:
    """沪深大盘历史资金流；limit=0 表示取上游可返回的全部交易日。"""

    period: str = "daily"
    limit: int = 0
    indices: tuple[str, str] = ("1.000001", "0.399001")


@dataclass(frozen=True)
class BoardKlineQuery:
    """板块（行业 / 概念 / 地域）历史 K 线（push2his，日 / 周 / 月 / 分钟）。

    板块是指数，复权对其无意义（实测 ``fqt=0`` 与 ``fqt=1`` 返回完全一致），故不设 ``adjust``。
    """

    board: str = "BK0438"  # 板块代码，如 BK0438
    period: str = "day"  # day / week / month / 5m / 15m / 30m / 60m
    beg: str = "0"  # 起始日期 YYYYMMDD，0 表示不限
    end: str = "20500101"  # 结束日期 YYYYMMDD


@dataclass(frozen=True)
class BoardListQuery:
    """板块列表（行业 / 概念 / 地域，clist 游客接口）。

    ``board_type`` 为 ``industry`` 时 ``level`` 控制行业分级（1/2/3 级）；
    为 ``concept`` / ``region`` 时 ``level`` 被忽略（概念 / 地域无分级）。
    """

    board_type: str = "industry"  # industry / concept / region
    level: str = "1"  # 1 / 2 / 3 / all（仅 industry 有效，未知回退 1）
    sort: str = "f3"  # 排序字段（上游 f* 字段名）
    page: int = 1
    size: int = 20


@dataclass(frozen=True)
class IndexListQuery:
    """指数列表（clist 游客接口），按指数系列筛选。"""

    series: str = "main"  # main 沪深重要指数 / sh 上证系列 / sz 深证系列 / csi 中证系列
    sort: str = "f3"  # 排序字段（上游 f* 字段名）
    page: int = 1
    size: int = 20


@dataclass(frozen=True)
class HkStockListQuery:
    """港股列表（clist 游客接口），按板块范围筛选。"""

    scope: str = "all"  # all 主板 + 创业板 / main 主板 / gem 创业板
    sort: str = "f3"  # 排序字段（上游 f* 字段名）
    page: int = 1
    size: int = 20


@dataclass(frozen=True)
class StockListFullQuery:
    """A 股全字段实时列表（clist fltt=2）。

    ``scope``：all / sh / sz / bj / kc / cy / new / st，未知回退 all；
    ``sort`` 为上游 ``f*`` 排序字段（默认 ``f12``；新股上游默认 ``f26``）。
    """

    scope: str = "all"
    sort: str = "f12"
    page: int = 1
    size: int = 20


@dataclass(frozen=True)
class HkStockListFullQuery:
    """港股全字段实时列表（clist fltt=2）。

    ``scope``：all 全部（主板 + 创业板 + ETF/基金 + 债券）/ main 主板 / gem 创业板；
    未知回退 all。``sort`` 默认 ``f12``。
    """

    scope: str = "all"
    sort: str = "f12"
    page: int = 1
    size: int = 20


@dataclass(frozen=True)
class FundListQuery:
    """场内基金列表（clist 游客接口），按基金类型筛选。"""

    fund_type: str = "etf"  # etf / lof / all（ETF + LOF）
    sort: str = "f3"  # 排序字段（上游 f* 字段名）
    page: int = 1
    size: int = 20


@dataclass(frozen=True)
class StockFinancialIndicatorQuery:
    """单只 A 股主要财务指标；按报告期累计值或单季度口径查询。"""

    code: str = "301389"
    market: str = "sz"  # sz / sh / bj
    dataset: str = "report"  # report 按报告期 / quarterly 按单季度
    start_date: str | None = None  # 报告期范围 YYYYMMDD；两端留空取全部历史
    end_date: str | None = None


@dataclass(frozen=True)
class StockProfitForecastQuery:
    """东方财富分析师盈利预测；默认自动翻完所有页，不代表公司业绩预告。"""

    industry: str | None = None  # 行业板块名称；None 查询全市场
    page: int | None = None  # None 自动翻完全部页；指定正整数时只取该页
    size: int = 500  # 上游最大可用页长，默认为 500


@dataclass(frozen=True)
class StockResearchReportQuery:
    """指定 A 股的个股研报；默认自动翻完所有页，从 2000 年起查询。"""

    code: str = "000001"
    page: int | None = None  # None 自动翻完全部页；指定正整数时只取该页
    size: int = 100  # 上游实际页长上限为 100


@dataclass(frozen=True)
class StockValuationQuery:
    """单只 A 股的历史市值与估值数据。"""

    code: str = "300766"
    start_date: str | None = None  # 交易日期范围 YYYYMMDD；两端留空取全部历史
    end_date: str | None = None


@dataclass(frozen=True)
class StockDividendQuery:
    """A 股分红配送预案与个股历史分红。"""

    dataset: str = "report"  # report / detail
    report_date: str | None = None  # report 报告期 YYYYMMDD，留空取最近半年末或年末
    code: str | None = None  # detail 必填


@dataclass(frozen=True)
class StockRepurchaseQuery:
    """A 股回购计划与实施进度；日期按最新公告日筛选。"""

    code: str | None = None
    start_date: str | None = None  # 最新公告日期范围 YYYYMMDD
    end_date: str | None = None
    progress: str | None = None  # 001～006 或对应中文进度；留空不限制


@dataclass(frozen=True)
class StockRestrictedReleaseQuery:
    """A 股限售股解禁日历、个股批次与股东明细；汇总 / 明细默认取不晚于今天的最近解禁日。"""

    dataset: str = "summary"  # summary / detail / queue / stockholders
    market: str = "全部股票"  # summary：全部股票 / 沪市A股 / 科创板 / 深市A股 / 创业板 / 京市A股
    start_date: str | None = None  # summary / detail，YYYYMMDD
    end_date: str | None = None
    code: str | None = None  # queue / stockholders 必填
    free_date: str | None = None  # stockholders 解禁日期 YYYYMMDD


@dataclass(frozen=True)
class StockSuspensionQuery:
    """A 股停复牌记录。"""

    date: str | None = None  # YYYYMMDD；留空取北京时间今天，返回当日关联的停复牌事件


@dataclass(frozen=True)
class LimitPoolQuery:
    """涨跌停股池（push2ex），一次返回某个交易日的整池。

    ``date`` 为 ``YYYYMMDD``；留空取北京时间今天，上游会返回最近交易日的数据。
    上游只保留最近约 15 个交易日，更早或过去的非交易日返回空池。
    """

    pool_type: str = "limit_up"  # limit_up / prev_limit_up / strong / sub_new / broken / limit_down
    date: str | None = None


@dataclass(frozen=True)
class StockInfoQuery:
    """个股基本信息（push2 stock/get）。"""

    code: str = "000001"
    market: str = "sz"  # sz 深市 / sh 沪市 / bj 北交所


@dataclass(frozen=True)
class StockBidAskQuery:
    """个股五档盘口（push2 stock/get 默认字段集）。"""

    code: str = "000001"
    market: str = "sz"  # sz 深市 / sh 沪市 / bj 北交所


@dataclass(frozen=True)
class StockChangesQuery:
    """盘口异动（push2ex），一次返回最近一个交易日某一类异动的全部记录。

    上游只有最近一个交易日的数据，不接受日期参数。``change_type`` 共 22 种，见 stock_changes_em 文档。
    """

    change_type: str = "big_buy"  # 大笔买入；未知回退 big_buy


@dataclass(frozen=True)
class BoardChangesQuery:
    """板块异动（push2ex），一次返回最近一个交易日全部有异动的板块。上游无可选参数。"""


@dataclass(frozen=True)
class BillboardDetailQuery:
    """龙虎榜详情（数据中心），按上榜日期区间取全部上榜记录。

    日期为 ``YYYYMMDD``：都留空取最近一个有龙虎榜的交易日；只给 ``start_date`` 时取到今天
    （北京时间）；只给 ``end_date`` 时只取那一天。
    """

    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class BillboardStockStatsQuery:
    """个股上榜统计（数据中心）。``period`` 统计周期：1mo / 3mo / 6mo / 1y，未知回退 1mo。"""

    period: str = "1mo"


@dataclass(frozen=True)
class BillboardInstitutionQuery:
    """机构买卖每日统计（数据中心），按上榜日期区间。日期规则同 ``BillboardDetailQuery``。"""

    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class BillboardInstitutionStatsQuery:
    """机构席位追踪（数据中心）。``period`` 统计周期：1mo / 3mo / 6mo / 1y，未知回退 1mo。"""

    period: str = "1mo"


@dataclass(frozen=True)
class BillboardBranchActiveQuery:
    """每日活跃营业部（数据中心），按上榜日期区间。日期规则同 ``BillboardDetailQuery``。"""

    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class BillboardBranchRankQuery:
    """营业部排行（数据中心）。``period`` 统计周期：1mo / 3mo / 6mo / 1y，未知回退 1mo。"""

    period: str = "1mo"


@dataclass(frozen=True)
class BillboardBranchStatsQuery:
    """营业部统计（数据中心）。``period`` 统计周期：1mo / 3mo / 6mo / 1y，未知回退 1mo。"""

    period: str = "1mo"


@dataclass(frozen=True)
class BillboardBranchTradesQuery:
    """营业部详情（数据中心）：一家营业部的全部上榜买卖记录。

    ``branch_code`` 是营业部代码（见活跃营业部 / 营业部排行 / 营业部统计的 ``branch_code``）。
    日期为 ``YYYYMMDD``：都留空取全部历史（活跃营业部有上万条）；只给 ``start_date`` 时取到今天
    （北京时间）；只给 ``end_date`` 时只取那一天。
    """

    branch_code: str
    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class BillboardStockDatesQuery:
    """个股上榜日期（数据中心）：一只股票历次上榜的日期。"""

    code: str


@dataclass(frozen=True)
class BillboardStockQuery:
    """个股龙虎榜详情（数据中心）：一只股票某个上榜日的买入或卖出席位。

    ``date`` 为 ``YYYYMMDD``，留空取该股最近一个上榜日；``side``：buy 买入金额最大的前 5 名 /
    sell 卖出金额最大的前 5 名，未知回退 buy。
    """

    code: str
    date: str | None = None
    side: str = "buy"


@dataclass(frozen=True)
class BlockTradeMarketDailyQuery:
    """大宗交易市场统计（数据中心），按交易日期区间，一个交易日一行。

    日期为 ``YYYYMMDD``：都留空取全部历史（2000-08-29 起）；只给 ``start_date`` 时取到今天
    （北京时间）；只给 ``end_date`` 时只取那一天。
    """

    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class BlockTradeDetailQuery:
    """大宗交易明细（数据中心），按证券类型、代码和交易日期区间取全部成交。

    日期为 ``YYYYMMDD``：无代码时都留空取最近一个有这类证券大宗交易的交易日；有代码时都留空取该股全部历史；
    只给 ``start_date`` 时取到今天（北京时间）；只给 ``end_date`` 时只取那一天。``security_type``：ashare A 股 /
    bshare B 股 / fund 基金 / bond 债券，未知回退 ashare。
    """

    start_date: str | None = None
    end_date: str | None = None
    security_type: str = "ashare"
    code: str | None = None  # 6 位证券代码需与 security_type 匹配；留空查市场明细


@dataclass(frozen=True)
class BlockTradeStockDailyQuery:
    """大宗交易每日统计（数据中心），按交易日期区间，只有 A 股。

    日期为 ``YYYYMMDD``：都留空取最近一个有大宗交易的交易日；只给 ``start_date`` 时取到今天
    （北京时间）；只给 ``end_date`` 时只取那一天。
    """

    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class BlockTradeStockStatsQuery:
    """大宗交易活跃 A 股统计（数据中心）。``period`` 统计周期（自然月）：1mo / 3mo / 6mo / 1y，未知回退 1mo。"""

    period: str = "1mo"


@dataclass(frozen=True)
class BlockTradeBranchActiveQuery:
    """大宗交易活跃营业部统计（数据中心）。``period`` 最近 N 个交易日：1d / 3d / 5d / 10d / 30d，未知回退 1d。"""

    period: str = "1d"


@dataclass(frozen=True)
class BlockTradeBranchRankQuery:
    """大宗交易营业部排行（数据中心）。``period`` 最近 N 个交易日：30d / 90d / 180d / 360d，未知回退 30d。"""

    period: str = "30d"


@dataclass(frozen=True)
class EarningsReportQuery:
    """业绩报告（数据中心），按报告期取。

    ``report_date`` 为 ``YYYYMMDD`` 且必须是季末（0331 / 0630 / 0930 / 1231），留空取今天（北京时间）
    之前最近的季末。``scope``：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all。
    """

    report_date: str | None = None
    scope: str = "all"


@dataclass(frozen=True)
class EarningsExpressQuery:
    """业绩快报（数据中心），按报告期取。

    ``report_date`` 为 ``YYYYMMDD`` 且必须是季末（0331 / 0630 / 0930 / 1231），留空取今天（北京时间）
    之前最近的季末。``scope``：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all。
    """

    report_date: str | None = None
    scope: str = "all"


@dataclass(frozen=True)
class EarningsForecastQuery:
    """业绩预告（数据中心），按报告期取。

    ``report_date`` 为 ``YYYYMMDD`` 且必须是季末（0331 / 0630 / 0930 / 1231），留空取今天（北京时间）
    之前最近的季末。``scope``：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all。
    """

    report_date: str | None = None
    scope: str = "all"


@dataclass(frozen=True)
class EarningsScheduleQuery:
    """预约披露时间（数据中心），按报告期取。

    ``report_date`` 为 ``YYYYMMDD`` 且必须是季末（0331 / 0630 / 0930 / 1231），留空取今天（北京时间）
    之前最近的季末。``scope``：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all。
    """

    report_date: str | None = None
    scope: str = "all"


@dataclass(frozen=True)
class BalanceSheetQuery:
    """资产负债表（数据中心），按报告期取。

    ``report_date`` 为 ``YYYYMMDD`` 且必须是季末（0331 / 0630 / 0930 / 1231），留空取今天（北京时间）
    之前最近的季末。``scope``：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all。
    """

    report_date: str | None = None
    scope: str = "all"


@dataclass(frozen=True)
class IncomeStatementQuery:
    """利润表（数据中心），按报告期取。

    ``report_date`` 为 ``YYYYMMDD`` 且必须是季末（0331 / 0630 / 0930 / 1231），留空取今天（北京时间）
    之前最近的季末。``scope``：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all。
    """

    report_date: str | None = None
    scope: str = "all"


@dataclass(frozen=True)
class CashFlowStatementQuery:
    """现金流量表（数据中心），按报告期取。

    ``report_date`` 为 ``YYYYMMDD`` 且必须是季末（0331 / 0630 / 0930 / 1231），留空取今天（北京时间）
    之前最近的季末。``scope``：all / sh / sz / bj / kc 科创板 / cy 创业板 / st 风险警示，未知回退 all。
    """

    report_date: str | None = None
    scope: str = "all"


@dataclass(frozen=True)
class ShareholderQuery:
    """股东持股与股东户数查询（数据中心）。

    ``dataset``：``count`` 股东户数 / ``count_history`` 个股股东户数全历史 / ``holdings`` 十大股东明细 /
    ``free_holdings`` 十大流通股东明细 / ``holder_change`` 股东变动明细 / ``holder_statistics`` 股东统计 /
    ``holder_analysis`` 持股分析 / ``holder_teamwork`` 股东协同。报告期为 ``YYYYMMDD``；持股报表一般使用季末，户数支持其他统计日。
    留空时 ``count`` 取各股最新数据；``holdings`` / ``free_holdings`` / ``holder_analysis`` 给了 ``code`` 时取该股最新报告期，未给 ``code`` 时与其他有报告期的报表一样取最近季末；``holder_teamwork`` 不使用报告期、没有股票过滤，可能返回大量记录。
    ``count_history`` 必须给 6 位 ``code``，返回该股全部历史 23 列，忽略 ``report_date``。
    ``code`` 仅用于 ``count`` / ``count_history`` / ``holdings`` / ``free_holdings`` / ``holder_analysis``。
    ``holder_type`` 传“其它”会按上游写法“其他”归一。
    ``limit`` 为最多返回条数：``None`` 时 ``holdings`` / ``free_holdings`` / ``holder_change`` /
    ``holder_analysis`` / ``holder_statistics`` 默认取 10000 条、``holder_teamwork`` 默认取 5000 条，
    其他数据集不限制；``0`` 表示不限制。
    """

    dataset: str = "holdings"
    report_date: str | None = None
    code: str | None = None
    holder_type: str = "个人"
    change_type: str = "新进"
    limit: int | None = None


@dataclass(frozen=True)
class ShareholderTop10Query:
    """F10 单股十大股东 / 十大流通股东查询。

    ``dataset``：``holding`` 十大股东 / ``free_holding`` 十大流通股东。
    ``code`` 必须是 6 位 A 股代码（自动补 SH / SZ / BJ 市场前缀）。
    ``report_date`` 为季末 YYYYMMDD（0331 / 0630 / 0930 / 1231），留空取最近已结束季末。
    """

    dataset: str = "holding"
    code: str = "600519"
    report_date: str | None = None


@dataclass(frozen=True)
class StockAccountQuery:
    """市场账户统计查询（数据中心）。

    ``dataset``：``stock_account`` 股票账户统计（月度，上游止于 2023-08）/
    ``margin_account`` 两融账户统计（日度）。两者都是全市场历史序列，无筛选参数。
    """

    dataset: str = "stock_account"


@dataclass(frozen=True)
class StockCommentQuery:
    """千股千评查询（数据中心）。

    ``dataset``：``market`` 市场横截面 / ``desire`` 参与意愿 / ``focus`` 关注指数 /
    ``score`` 历史评分 / ``institution`` 机构参与度。除 ``market`` 外必须提供 6 位 A 股代码。
    """

    dataset: str = "market"
    code: str | None = None


@dataclass(frozen=True)
class StockHotRankQuery:
    """个股人气榜查询。

    ``dataset``：``rank`` 人气榜 / ``up`` 飙升榜 / ``history`` 历史趋势 /
    ``profile`` 粉丝特征 / ``realtime`` 实时变动 / ``latest`` 最新排名 /
    ``relate`` 相关股票 / ``keyword`` 热门关键词。除 ``rank``/``up`` 外必须提供
    ``SZ`` / ``SH`` / ``BJ`` 前缀加 6 位代码。
    """

    dataset: str = "rank"
    code: str = "SZ000665"


@dataclass(frozen=True)
class HkHotRankQuery:
    """港股个股人气榜查询。

    ``dataset``：``rank`` 人气榜前 100 名 / ``history`` 历史趋势 /
    ``realtime`` 实时变动 / ``latest`` 最新排名。除 ``rank`` 外必须提供
    5 位港股代码（保留前导零）。
    """

    dataset: str = "rank"
    code: str = "00700"


@dataclass(frozen=True)
class HkProfileQuery:
    """港股资料与最新指标查询。

    ``dataset``：``security`` 证券资料 / ``company`` 公司资料 / ``dividend`` 分红派息 /
    ``indicator`` 最新指标。必须提供 5 位港股代码（保留前导零）。
    """

    dataset: str = "security"
    code: str = "03900"


@dataclass(frozen=True)
class HkComparisonQuery:
    """港股同行比较查询。

    ``dataset``：``growth`` 成长性比较 / ``valuation`` 估值比较 / ``scale`` 规模比较。
    必须提供 5 位港股代码（保留前导零）。
    """

    dataset: str = "growth"
    code: str = "03900"


@dataclass(frozen=True)
class HkFinancialIndicatorQuery:
    """港股历史主要指标查询。

    ``dataset``：``annual`` 年度（DATE_TYPE_CODE=001）/ ``period`` 全部报告期。
    必须提供 5 位港股代码（保留前导零）。
    """

    dataset: str = "annual"
    code: str = "00700"


@dataclass(frozen=True)
class HkFinancialReportQuery:
    """港股三表查询。

    ``dataset``：``balance`` 资产负债表 / ``income`` 利润表 / ``cashflow`` 现金流量表，
    后缀 ``_annual`` 年度（DATE_TYPE_CODE=001）或 ``_period`` 全部报告期。
    必须提供 5 位港股代码（保留前导零）。
    """

    dataset: str = "balance_annual"
    code: str = "00700"


@dataclass(frozen=True)
class StockAbComparisonQuery:
    """AB 股比价快照查询（全部 AB 股比价，当前仅 all 一个数据集）。"""

    dataset: str = "all"


@dataclass(frozen=True)
class StockAhSpotQuery:
    """AH 股比价实时行情查询（全部 A+H，延迟约 15 分钟，当前仅 all 一个数据集）。"""

    dataset: str = "all"


@dataclass(frozen=True)
class StockBSpotQuery:
    """沪深 B 股实时行情查询（当前仅 all 一个数据集）。"""

    dataset: str = "all"


@dataclass(frozen=True)
class StockAStopQuery:
    """两网及退市当前板块行情查询（非全部历史退市名录，当前仅 all 一个数据集）。"""

    dataset: str = "all"


@dataclass(frozen=True)
class StockNewsQuery:
    """东方财富资讯查询。

    ``dataset``：``breakfast`` 财经早餐 / ``global`` 全球财经快讯 /
    ``stock`` 个股新闻。``stock`` 必须提供 ``keyword``。
    """

    dataset: str = "breakfast"
    keyword: str | None = None


@dataclass(frozen=True)
class StockAnalystQuery:
    """东方财富分析师查询。

    ``dataset``：``rank`` 年度排行 / ``latest`` 最新跟踪成分股 /
    ``history`` 历史跟踪成分股 / ``index`` 历史指数。
    """

    dataset: str = "rank"
    year: str = "2024"
    analyst_id: str = "11000200926"


@dataclass(frozen=True)
class PledgeQuery:
    """股权质押数据查询。

    ``dataset``：``profile`` 市场概况 / ``ratio`` 公司质押比例 / ``details`` 质押明细 /
    ``industry`` 行业统计 / ``institutions`` 机构分布。``institution_type`` 为 ``bank`` / ``securities``。
    ``date`` 为 ``ratio`` 的交易日 YYYYMMDD，留空取最近交易日；``code`` 用于 ``ratio`` / ``details``，
    ``details`` 未给 ``code`` 时取最近公告日。
    比例统一为 %；机构风险比例从上游 0～1 比例乘 100，股数和金额保留各报表上游单位，见接口字段表。
    """

    dataset: str = "ratio"
    date: str | None = None
    code: str | None = None
    institution_type: str = "securities"


@dataclass(frozen=True)
class StockConnectQuery:
    """沪深港通资金流与持股查询（数据中心）。

    ``dataset``：``flow_history`` 历史资金流 / ``flow_summary`` 当日资金流快照 /
    ``daily_holdings`` 每日个股持股 / ``institution_statistics`` 每日机构统计 /
    ``individual_history`` 个股持股历史 / ``individual_detail`` 个股持股明细。
    ``market``：``north`` / ``south`` / ``sh`` / ``sz``，分别表示北向、南向、沪股通、深股通。
    ``flow_history`` 另支持 ``hk_sh`` / ``hk_sz``（港股通沪 / 港股通深）。
    日期 YYYYMMDD：两端留空时 ``daily_holdings`` 取最近披露交易日，其他 dataset 不限制日期；
    只给起始取到北京时间今天，只给结束取当天。
    ``flow_summary`` 始终返回全市场当日快照，忽略 market、code 和日期范围。
    北向每日持股当前上游返回 9701，接口抛 ``UpstreamBusyError``，不会把该错误当作空结果。
    北向个股持股与机构统计的上游最新披露日分别约为 2024-08-16 / 2024-09-30，南向仍更新。
    """

    dataset: str = "flow_history"
    market: str = "north"
    code: str | None = None
    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class StockNoticeQuery:
    """A 股公告查询。``code`` 留空查市场公告；日期均为 ``YYYYMMDD``。

    两端留空取最近一天；只给起始取到北京时间今天，只给结束取当天；范围包含起止日期。
    ``ann_type`` 为 ``A`` 全部 A 股 / ``KCB`` 科创板；科创板 `total_hits` 上游截断为 50000。
    """

    code: str | None = None
    notice_type: str = "全部"
    start_date: str | None = None
    end_date: str | None = None
    ann_type: str = "A"


@dataclass(frozen=True)
class InstitutionResearchQuery:
    """机构调研查询。

    ``dataset`` selects detailed visits or the summary report. ``date`` is the
    exclusive lower bound: visit date for ``detail`` and announcement date for
    ``statistics``. If omitted, the channel uses a recent rolling window.
    """

    dataset: str = "detail"  # detail / statistics
    date: str | None = None  # YYYYMMDD，开区间下界
    limit: int | None = None  # 最大条数；None 或 0 表示不设上限


@dataclass(frozen=True)
class FundHoldingsQuery:
    """机构投资者/基金持仓查询。

    ``market`` summarizes holdings by stock for an investor category;
    ``fund_detail`` returns each stock position held by one fund. ``report_date``
    is the financial reporting period (quarter end), not a publication date.
    """

    dataset: str = "market"  # market / fund_detail
    report_date: str | None = None  # 季末 YYYYMMDD；留空取最近已结束季度
    code: str | None = None  # 基金代码；fund_detail 必填
    investor_type: str = "基金持仓"  # 仅 market 使用
    limit: int | None = None  # 最大条数；None 或 0 表示不设上限


@dataclass(frozen=True)
class ShareholderBehaviorQuery:
    """股东行为及董监高持股变动查询。"""

    dataset: str = "free_analysis"  # 可选值见 shareholder_behavior_em 的 dataset
    report_date: str | None = None  # 报表类 dataset 的季末 YYYYMMDD
    code: str | None = None  # 仅 management_person 使用
    holder_type: str = "社保"  # freeholder change / statistics / teamwork
    direction: str = "全部"  # executive_change：全部 / 股东增持 / 股东减持
    person_name: str | None = None  # 仅 management_person 使用
    limit: int | None = None  # 最大条数；None 或 0 表示不设上限


@dataclass(frozen=True)
class StockBalanceSheetQuery:
    """A 股完整资产负债表（F10 全部科目）查询。

    ``dataset``：``report`` 全部报告期 / ``yearly`` 仅年报；退市股票使用 ``report``。
    ``company_type``：``auto`` 由主要财务指标的 ``ORG_TYPE`` 自动判断，也可显式指定
    ``general`` / ``bank`` / ``securities`` / ``insurance``。
    日期为报告期 ``YYYYMMDD``，两端留空取全部历史。
    """

    code: str = "600519"
    market: str = "sh"
    dataset: str = "report"
    company_type: str = "auto"
    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class StockIncomeStatementQuery:
    """A 股完整利润表（F10 全部科目）查询。

    ``dataset``：``report`` 全部报告期 / ``yearly`` 仅年报 / ``quarterly`` 单季度。
    其余字段含义同 ``StockBalanceSheetQuery``。
    """

    code: str = "600519"
    market: str = "sh"
    dataset: str = "report"
    company_type: str = "auto"
    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class StockCashFlowStatementQuery:
    """A 股完整现金流量表（F10 全部科目）查询。

    ``dataset``：``report`` 全部报告期 / ``yearly`` 仅年报 / ``quarterly`` 单季度。
    其余字段含义同 ``StockBalanceSheetQuery``。
    """

    code: str = "600519"
    market: str = "sh"
    dataset: str = "report"
    company_type: str = "auto"
    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class StockShareStructureQuery:
    """A 股股本结构查询；``market`` 为 sh / sz / bj。"""

    code: str = "603392"
    market: str = "sh"


@dataclass(frozen=True)
class StockBusinessCompositionQuery:
    """A 股主营构成查询；按产品分类、产品、地区等口径披露收入、成本与毛利率。"""

    code: str = "600519"
    market: str = "sh"


@dataclass(frozen=True)
class StockIssuanceQuery:
    """A 股发行与 IPO 审核数据查询。

    ``dataset``：``apply`` 新股申购与打新收益率 / ``declare`` 首发申报 /
    ``review`` 上会信息 / ``tutor`` IPO 辅导 / ``register`` IPO 审核信息 /
    ``qualified`` 注册制达标企业 / ``allotment`` 配股 / ``seasoned_issue`` 增发。
    ``market`` 仅用于 ``apply`` 与 ``register``：all / sh / sz / bj / kcb / cy，
    未知值回退 all；``apply.sh`` 含科创板，``register.sh`` 仅沪主板。
    """

    dataset: str = "apply"
    market: str = "all"


@dataclass(frozen=True)
class StockCompanyEventQuery:
    """公司动态、重大合同与券商业绩月报查询。

    ``dataset``：``calendar`` 公司动态 / ``major_contract`` 重大合同 /
    ``broker_monthly`` 券商业绩月报。
    ``date`` 用于 ``calendar`` 与 ``broker_monthly``，留空取上游最新可用日期；
    ``start_date`` / ``end_date`` 用于 ``major_contract``，两端留空取最近一年。
    日期均为 ``YYYYMMDD``。
    """

    dataset: str = "calendar"
    date: str | None = None
    start_date: str | None = None
    end_date: str | None = None


@dataclass(frozen=True)
class StockGoodwillQuery:
    """A 股商誉专题查询。

    ``dataset``：``detail`` 个股明细 / ``industry`` 行业 / ``market`` 市场概况 /
    ``forecast`` 减值预期。``report_date`` 为 ``YYYYMMDD`` 报告期，留空取最新报告期；
    ``market`` 不使用报告期。
    """

    dataset: str = "detail"
    report_date: str | None = None


@dataclass(frozen=True)
class StockPeerComparisonQuery:
    """A 股同行比较查询；``dataset`` 为 ``dupont`` / ``growth`` / ``scale`` / ``valuation``。"""

    dataset: str = "dupont"
    code: str = "000895"
    market: str = "sz"
