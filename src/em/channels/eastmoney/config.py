"""东财渠道配置：域名、请求头、公共参数与字段集。"""

CLIST_PATH = "/api/qt/clist/get"
ULIST_PATH = "/api/qt/ulist.np/get"
KLINE_PATH = "/api/qt/stock/kline/get"
TRENDS_PATH = "/api/qt/stock/trends2/get"
FFLOW_PATH = "/api/qt/stock/fflow/daykline/get"
# 当日逐笔成交快照（非 SSE）：一次返回采集时点前的当日全部逐笔
INTRADAY_PATH = "/api/qt/stock/details/get"
INTRADAY_FIELDS1 = "f1,f2,f3,f4"
INTRADAY_FIELDS2 = "f51,f52,f53,f54,f55"
INTRADAY_UT = "bd1d9ddb04089700cf9c27f6f7426281"
# 沪深港通资金分时（kamtbs.rtmin）：s2n 北向 / n2s 南向
HSGT_FUND_MIN_PATH = "/api/qt/kamtbs.rtmin/get"
HSGT_FUND_MIN_FIELDS1 = "f1,f2,f3,f4"
HSGT_FUND_MIN_FIELDS2 = "f51,f54,f52,f58,f53,f62,f56,f57,f60,f61"
HSGT_FUND_MIN_UT = "b2884a393a59ad64002292a3e90d46a5"
# 港股通标的行情：clist 游客接口，100 条/页；沪/深/合并范围
HSGT_HK_SPOT_FS = "b:DLMK0144"
HSGT_HK_SPOT_MARKETS = {
    "sh": "b:DLMK0144",
    "sz": "b:DLMK0146",
    "all": "b:DLMK0146,b:DLMK0144",
}
# 与上游港股通成分相同的扩展字段集（响应额外带回 f140/f141）
HSGT_HK_SPOT_FIELDS = (
    "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f19,f20,f21,"
    "f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152"
)
HSGT_HK_SPOT_PAGE_SIZE = 100
# 港股通行情使用 33.push2 子域与 fltt=2（价格已是港元原值，不走 fltt=1 缩放）
HK_GGT_SPOT_HOST = "https://33.push2.eastmoney.com"
CLIST_GUEST_UT = "bd1d9ddb04089700cf9c27f6f7426281"
HSGT_HK_SPOT_UT = CLIST_GUEST_UT

# AB/AH 比价、B 股与两网及退市行情（clist 快照；每页 100 条自动翻完）
PUSH2_DELAY_HOST = "https://push2delay.eastmoney.com"
B_SPOT_HOST = "https://28.push2.eastmoney.com"
A_STOP_HOST = "https://40.push2.eastmoney.com"
STOCK_AB_COMPARISON_FS = "m:1+b:BK0498,m:0+b:BK0498"
STOCK_AB_COMPARISON_FIELDS = "f201,f202,f203,f196,f200,f197,f152,f12,f13,f14,f1,f2,f4,f3,f199"
STOCK_AB_COMPARISON_FID = "f199"
STOCK_AH_SPOT_FS = "b:DLMK0101"
STOCK_AH_SPOT_FIELDS = "f193,f191,f192,f12,f13,f14,f1,f2,f4,f3,f152,f186,f190,f187,f189,f188"
STOCK_AH_SPOT_FID = "f3"
STOCK_B_SPOT_FS = "m:0 t:7,m:1 t:3"
STOCK_B_SPOT_FIELDS = (
    "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,"
    "f24,f25,f22,f11,f62,f128,f136,f115,f152"
)
STOCK_B_SPOT_FID = "f12"
STOCK_A_STOP_FS = "m:0 s:3"
STOCK_A_STOP_FIELDS = (
    "f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,"
    "f25,f22,f11,f62,f128,f136,f115,f152"
)
STOCK_A_STOP_FID = "f3"
STOCK_LIST_PAGE_SIZE = 100

# 美股列表（clist；现货/粉单/知名类，代码统一输出 f13.f12）
US_SPOT_HOST = "https://72.push2.eastmoney.com"
US_SPOT_FS = "m:105,m:106,m:107"
US_SPOT_FID = "f12"
US_SPOT_PAGE_SIZE = 100
US_PINK_HOST = "https://23.push2.eastmoney.com"
US_PINK_FS = "m:153"
US_PINK_FID = "f3"
US_FAMOUS_HOST = "https://69.push2.eastmoney.com"
US_FAMOUS_PAGE_SIZE = 500
US_LIST_FIELDS = (
    "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,"
    "f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152"
)
US_FAMOUS_CATEGORIES = {
    "tech": ("科技类", "0216"),
    "finance": ("金融类", "0217"),
    "medical_food": ("医药食品类", "0218"),
    "media": ("媒体类", "0220"),
    "auto_energy": ("汽车能源类", "0219"),
    "manufacturing_retail": ("制造零售类", "0221"),
}
US_FAMOUS_ALIASES = {
    "科技类": "tech",
    "金融类": "finance",
    "医药食品类": "medical_food",
    "媒体类": "media",
    "汽车能源类": "auto_energy",
    "制造零售类": "manufacturing_retail",
}

# 美股 K 线（push2his 子域；美元计价、成交量为股）
US_KLINE_HOST = "https://63.push2his.eastmoney.com"
US_KLINE_FIELDS1 = "f1,f2,f3,f4,f5,f6"
US_KLINE_FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
US_KLINE_LMT = "1000000"
# 美股分钟（trends2，仅最近 5 个交易日；时间戳为北京时间）
US_MIN_HOST = "https://push2his.eastmoney.com"
US_MIN_FIELDS1 = "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13"
US_MIN_FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58"
US_MIN_NDAYS = 5
# 知名港股行情（push2 子域，单页上限 100）
HK_QUOTE_HOST = "https://69.push2.eastmoney.com"
HK_FAMOUS_HOST = HK_QUOTE_HOST
HK_FAMOUS_FS = "b:DLMK0106"
HK_FAMOUS_FIELDS = HSGT_HK_SPOT_FIELDS
HK_FAMOUS_PAGE_SIZE = 100

# 个股人气榜（股吧）与榜单补充行情
EMAPPDATA_HOST = "https://emappdata.eastmoney.com"
STOCK_RANK_ALL_CURRENT_PATH = "/stockrank/getAllCurrentList"
STOCK_RANK_ALL_HIS_RC_PATH = "/stockrank/getAllHisRcList"
STOCK_RANK_HISTORY_PATH = "/stockrank/getHisList"
STOCK_RANK_HISTORY_PROFILE_PATH = "/stockrank/getHisProfileList"
STOCK_RANK_CURRENT_PATH = "/stockrank/getCurrentList"
STOCK_RANK_CURRENT_LATEST_PATH = "/stockrank/getCurrentLatest"
STOCK_RANK_FOLLOW_PATH = "/stockrank/getFollowStockRankList"
STOCK_RANK_KEYWORD_PATH = "/stockrank/getHotStockRankList"
STOCK_RANK_APP_ID = "appId01"
STOCK_RANK_GLOBAL_ID = "786e4c21-70dc-435a-93bb-38"

# 港股人气榜（股吧）与榜单行情补充
HK_STOCK_RANK_MARKET_TYPE = "000003"
STOCK_HK_RANK_ALL_CURRENT_PATH = "/stockrank/getAllCurrHkUsList"
STOCK_HK_RANK_HISTORY_PATH = "/stockrank/getHisHkUsList"
STOCK_HK_RANK_CURRENT_PATH = "/stockrank/getCurrentHkUsList"
STOCK_HK_RANK_CURRENT_LATEST_PATH = "/stockrank/getCurrentHkUsLatest"
# 港股在 push2 行情接口的 secid 市场前缀
HK_MARKET_ID = "116"

# 资讯接口：财经早餐、全球快讯、个股新闻搜索
NEWS_LIST_HOST = "https://np-listapi.eastmoney.com"
NEWS_LIST_PATH = "/comm/web/getNewsByColumns"
NEWS_GLOBAL_HOST = "https://np-weblist.eastmoney.com"
NEWS_GLOBAL_PATH = "/comm/web/getFastNewsList"
NEWS_SEARCH_HOST = "https://search-api-web.eastmoney.com"
NEWS_SEARCH_PATH = "/search/jsonp"

# 三个上游主机：push2（板块/个股）、pushguest（游客全市场）、push2his（历史 K 线 / 分时 / 资金流）
QUOTE_HOST = "https://push2.eastmoney.com"
GUEST_HOST = "https://pushguest.eastmoney.com"
KLINE_HOST = "https://push2his.eastmoney.com"
PUSH2EX_HOST = "https://push2ex.eastmoney.com"  # 涨跌停股池 / 盘口异动 / 板块异动
# 分析师排行与 F10 详情
ANALYST_RANK_HOST = "https://data.eastmoney.com"
ANALYST_RANK_PATH = "/dataapi/invest/list"
ANALYST_DETAIL_HOST = "https://datacenter.eastmoney.com"
ANALYST_DETAIL_PATH = "/special/api/data/v1/get"

# 研报接口（reportapi）与 data.eastmoney.com 的 dataapi：个股研报分页、机构投资者持仓汇总
REPORT_API_HOST = "https://reportapi.eastmoney.com"
REPORT_LIST_PATH = "/report/list"
REPORT_PDF_URL = "https://pdf.dfcfw.com/pdf/H3_{info_code}_1.pdf"
DATA_HOST = "https://data.eastmoney.com"
FUND_HOLDINGS_PATH = "/dataapi/zlsj/list"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://quote.eastmoney.com/center/gridlist.html",
    "Accept": "*/*",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

UT = "fa5fd1943c7b386f172d6893dbfba10b"  # 东财公开 ut 常量

# 资金流排行周期 -> 排序字段 fid
FUND_FLOW_FIELDS = {"day": "f62", "5d": "f164", "10d": "f174"}

# 字段集：板块成分股（含当日/5日/10日资金流）与全市场
BOARD_FIELDS = "f12,f14,f2,f3,f4,f62,f164,f174,f6,f8"
# 板块成分股完整行情（clist，fltt=2 原值）：代码/名称/最新/涨跌幅/涨跌额/成交量/成交额/振幅/换手率/市盈率动态/最高/最低/今开/昨收/市净率/主力净流入
BOARD_CONSTITUENT_FULL_FIELDS = "f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f15,f16,f17,f18,f23,f62"
MARKET_FIELDS = "f12,f14,f2,f3,f4,f6,f8"
# A 股全字段实时列表（clist，fltt=2，顺序对齐上游同类接口输出）
STOCK_LIST_FULL_FIELDS = (
    "f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f14,f15,f16,f17,f18,f20,f21,f22,f23,f24,f25"
)
# 港股全字段实时列表（clist，fltt=2，上游 stock_hk_spot_em 12 列）
HK_STOCK_LIST_FULL_FIELDS = "f2,f3,f4,f5,f6,f12,f14,f15,f16,f17,f18"
# K 线周期 -> klt、复权 -> fqt
KLT_PERIODS = {
    "day": 101,
    "week": 102,
    "month": 103,
    "5m": 5,
    "15m": 15,
    "30m": 30,
    "60m": 60,
}
# 上游常用周期别名；项目内部统一使用 KLT_PERIODS 的短名
KLT_PERIOD_ALIASES = {
    "daily": "day",
    "weekly": "week",
    "monthly": "month",
    "日k": "day",
    "周k": "week",
    "月k": "month",
}
FQT_ADJUSTS = {"qfq": 1, "hfq": 2, "none": 0}
# 上游不复权参数常传空字符串；内部统一映射为 none
FQT_ADJUST_ALIASES = {"": "none"}
# K 线字段集：fields1 取证券元信息，fields2 逐条返回
KLINE_FIELDS1 = "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13"
KLINE_FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
# K 线一次返回全量序列（实测 8502 行）：响应体远大于 clist 的 100 行，全局 3s 读预算
# 会在首轮就判超时（实测 3 次请求 2 次失败、15.1s）。该接口是单请求、无分页，
# 放宽读预算不会放大失败成本
KLINE_READ_TIMEOUT_SEC = 8.0
# 分时字段集：fields1 取证券元信息，fields2 逐分钟返回
TRENDS_FIELDS1 = "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13,f17"
TRENDS_FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58"
# 资金流字段集：fields1 取证券元信息，fields2 逐日返回（f64/f65 语义未确认，映射层忽略）
FFLOW_FIELDS1 = "f1,f2,f3,f7"
FFLOW_FIELDS2 = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"
FFLOW_UT = "b2884a393a59ad64002292a3e90d46a5"  # 资金流接口专用 ut
# 板块（行业 / 概念 / 地域）secid 前缀，统一为 90
BOARD_MARKET_ID = "90"
# 沪深京市场代码 -> 东财 secid 前缀（0 深市 / 1 沪市；北交所亦为 0）
MARKET_IDS = {"sz": "0", "sh": "1", "bj": "0"}
# K 线额外支持的市场：csi 中证指数（2）/ hk 港股（116）。只用于 K 线，
# 分时额外支持 bk 板块 / hk 港股（见 TREND_MARKET_IDS），资金流仍用 MARKET_IDS
KLINE_MARKET_IDS = {**MARKET_IDS, "csi": "2", "hk": "116"}
# 分时（trends2）支持的市场：沪深京 + 板块（90）+ 港股（116）
TREND_MARKET_IDS = {**MARKET_IDS, "bk": "90", "hk": "116"}
# 板块列表字段集（行业 / 概念 / 地域通用，对齐上游同类接口）
# f12 代码 / f14 名称 / f2 指数点位 / f3 涨跌幅 / f4 涨跌额 / f8 换手率 / f20 成交额
# f104 上涨家数 / f105 下跌家数 / f128 领涨股名称 / f140 领涨股代码 / f136 领涨股涨跌幅
# f207 领跌股名称 / f208 领跌股代码 / f222 领跌股涨跌幅
BOARD_LIST_FIELDS = "f12,f14,f2,f3,f4,f8,f20,f104,f105,f128,f140,f136,f207,f208,f222"
# 板块列表完整上游列（clist，fltt=2）：代码/名称/最新/涨跌额/涨跌幅/总市值/换手率/涨跌家数/领涨股
BOARD_LIST_FULL_FIELDS = "f12,f14,f2,f3,f4,f8,f20,f104,f105,f128,f136,f140"
# 单板块实时指标（stock/get）：最新/最高/最低/开盘/成交量/成交额/涨跌幅/振幅/换手率/涨跌额 + 代码/名称
BOARD_SPOT_FIELDS = "f43,f44,f45,f46,f47,f48,f168,f169,f170,f171,f57,f58"
# 行业板块分级 level -> fs 中的 s 值（s:2 一级 / s:4 二级 / s:8 三级）
BOARD_INDUSTRY_LEVEL_S = {"1": "2", "2": "4", "3": "8"}
# 行业板块全级别总列表（t:2，含一/二/三级共 496 个）
BOARD_INDUSTRY_ALL_FS = "m:90+t:2+f:!50"
# 板块类型 -> fs 模板（industry 用 s 分级或 t:2 全量，concept / region 用 t 固定值）
BOARD_CONCEPT_FS = "m:90+t:3+f:!50"
BOARD_REGION_FS = "m:90+t:1+f:!50"
# 指数列表字段集（对齐上游同类接口 输出列）
# f12 代码 / f13 市场前缀 / f14 名称 / f2 最新点位 / f3 涨跌幅 / f4 涨跌额 / f5 成交量
# f6 成交额 / f7 振幅 / f10 量比 / f15 最高 / f16 最低 / f17 今开 / f18 昨收
INDEX_LIST_FIELDS = "f12,f13,f14,f2,f3,f4,f5,f6,f7,f10,f15,f16,f17,f18"
# 指数 f13（secid 市场前缀）-> 领域市场；北证指数也挂在 0 前缀下，按代码段另行区分
INDEX_MARKETS = {0: "sz", 1: "sh", 2: "csi"}
BJ_INDEX_CODE_PREFIX = "899"
# 港股列表字段集（对齐上游同类接口 输出列）
# f1 价格小数位 / f12 代码 / f14 名称 / f2 最新价 / f3 涨跌幅 / f4 涨跌额 / f5 成交量（股）
# f6 成交额 / f15 最高 / f16 最低 / f17 今开 / f18 昨收
HK_STOCK_LIST_FIELDS = "f1,f12,f14,f2,f3,f4,f5,f6,f15,f16,f17,f18"
# fltt=1 时价格放大 10**f1 倍；A 股与指数 f1=2，港股 f1=3。缺 f1 时按 A 股口径
DEFAULT_PRICE_DECIMALS = 2
# 场内基金列表字段集（对齐上游同类接口 的共有列 + IOPV / 折价率）
# f1 价格小数位 / f12 代码 / f13 市场前缀 / f14 名称 / f2 最新价 / f3 涨跌幅 / f4 涨跌额
# f5 成交量（手） / f6 成交额 / f8 换手率 / f15 最高 / f16 最低 / f17 开盘 / f18 昨收
# f20 总市值 / f21 流通市值 / f402 折价率 / f441 IOPV（原值，fltt=1 时也不放大）
FUND_LIST_FIELDS = "f1,f12,f13,f14,f2,f3,f4,f5,f6,f8,f15,f16,f17,f18,f20,f21,f402,f441"
# 基金 f13（secid 市场前缀）-> 领域市场
FUND_MARKETS = {0: "sz", 1: "sh"}
# push2ex 公开 ut 常量（涨跌停股池 / 盘口异动 / 板块异动共用）
PUSH2EX_UT = "7eea3edcaed734bea9cbfc24409ed989"
# 股池一次取整池：实测单日最多一两百只，上游 pagesize 取 10000 即不分页（对齐上游）
LIMIT_POOL_PAGE_SIZE = 10000
# push2ex 价格（p / ztp）固定放大 1000 倍，与 clist 的 f1 无关
PUSH2EX_PRICE_FACTOR = 1000.0
# 北交所新股首日不设涨停价，上游 ztp 用此哨兵值，映射为 None
NO_LIMIT_PRICE_SENTINEL = 1000000000
# push2ex 个股 m（secid 市场前缀）-> 领域市场（股池 / 盘口异动 / 板块异动最频繁个股）；
# 北交所也挂在 0 前缀下，按代码段区分
PUSH2EX_MARKETS = {0: "sz", 1: "sh"}
BJ_STOCK_CODE_PREFIXES = ("4", "8", "92")
# 强势股池入选理由（上游 cc，对齐上游同类接口）
STRONG_POOL_REASONS = {1: "60日新高", 2: "近期多次涨停", 3: "60日新高且近期多次涨停"}
# 单只证券快照（个股信息 / 五档盘口）
STOCK_GET_PATH = "/api/qt/stock/get"
# 个股信息字段集（对齐上游同类接口 的 9 项）：
# f57 代码 / f58 简称 / f59 价格小数位 / f43 最新价 / f84 总股本 / f85 流通股
# f116 总市值 / f117 流通市值 / f127 行业 / f189 上市日期
STOCK_INFO_FIELDS = "f57,f58,f59,f43,f84,f85,f116,f117,f127,f189"
# stock/get 查无此券时的 rc（实测：不存在的代码 100，含非数字的代码 102），data 为 null
STOCK_NOT_FOUND_RCS = (100, 102)
# 盘口异动 / 板块异动（push2ex），上游只有最近一个交易日的数据，不接受日期参数
STOCK_CHANGES_PATH = "/getAllStockChanges"
BOARD_CHANGES_PATH = "/getAllBKChanges"
# 一次取全量：实测 11-06 单类型最多 2576 条（快速反弹）、板块 1052 个；上游不限 pagesize
# （50000 也一次返回全部），取 50000 留足余量。上游 用 5000，超过时只拿到前 5000 条
CHANGES_PAGE_SIZE = 50000
# 响应体与全量 K 线同量级（板块异动 435KB、快速反弹 243KB，K 线 650KB），读预算同 K 线
CHANGES_READ_TIMEOUT_SEC = KLINE_READ_TIMEOUT_SEC
# 盘口异动类型：英文 change_type -> 上游 type，顺序同东财页面与上游（前 11 个偏多，后 11 个偏空）。
# 上游另有 8217–8222 六种类型，东财页面与上游 都没有名字，本工程不纳入
CHANGE_TYPE_CODES = {
    "rocket_launch": 8201,  # 火箭发射
    "quick_rebound": 8202,  # 快速反弹
    "big_buy": 8193,  # 大笔买入
    "limit_up_sealed": 4,  # 封涨停板
    "limit_down_opened": 32,  # 打开跌停板
    "big_bid": 64,  # 有大买盘
    "auction_up": 8207,  # 竞价上涨
    "open_above_ma5": 8209,  # 高开5日线
    "gap_up": 8211,  # 向上缺口
    "new_high_60d": 8213,  # 60日新高
    "big_rise_60d": 8215,  # 60日大幅上涨
    "accelerated_drop": 8204,  # 加速下跌
    "high_dive": 8203,  # 高台跳水
    "big_sell": 8194,  # 大笔卖出
    "limit_down_sealed": 8,  # 封跌停板
    "limit_up_opened": 16,  # 打开涨停板
    "big_ask": 128,  # 有大卖盘
    "auction_down": 8208,  # 竞价下跌
    "open_below_ma5": 8210,  # 低开5日线
    "gap_down": 8212,  # 向下缺口
    "new_low_60d": 8214,  # 60日新低
    "big_drop_60d": 8216,  # 60日大幅下跌
}
# 公告接口（np-anotice-stock）与公告详情页
NOTICE_HOST = "https://np-anotice-stock.eastmoney.com"
# 旧版 F10 财务分析（单季现金流量表）
EMWEB_HOST = "https://emweb.securities.eastmoney.com"
SHAREHOLDER_F10_PAGE_PATH = "/PC_HSF10/ShareholderResearch"
NOTICE_PATH = "/api/security/ann"
NOTICE_DETAIL_URL = "https://data.eastmoney.com/notices/detail/{code}/{art_code}.html"
# 公告板块：A 股 / 科创板（ann_type 参数）
NOTICE_ANN_TYPES = ("A", "KCB")
# 公告类型 -> 上游 f_node
NOTICE_TYPE_CODES = {
    "全部": "0",
    "财务报告": "1",
    "融资公告": "2",
    "风险提示": "3",
    "信息变更": "4",
    "重大事项": "5",
    "资产重组": "6",
    "持股变动": "7",
}

# 数据中心（datacenter-web）报表接口：龙虎榜 / 大宗交易 / 业绩与财报等，按 reportName 区分报表
DATACENTER_HOST = "https://datacenter-web.eastmoney.com"
SECURITIES_DATACENTER_HOST = "https://datacenter.eastmoney.com"
SECURITIES_DATACENTER_PATH = "/securities/api/data/v1/get"
F10_DATACENTER_VERSION = "04748497219912483"
US_F10_DATACENTER_VERSION = "09583551779242467"
DATACENTER_PATH = "/api/data/v1/get"
# 一致行动人兼容接口：旧 datacenter 主机与 /api/data/get 路径
DATACENTER_LEGACY_HOST = "https://datacenter.eastmoney.com"
DATACENTER_LEGACY_PATH = "/api/data/get"
# 单页上限：pageSize 传 5000 / 50000 也只返回 500 条（实测），全量要翻页。上限因报表而异：龙虎榜详情、
# 大宗交易市场统计是 500；大宗交易每日明细、每日统计实测 2026-11-13 传 5000 能一页取回 5000 条。
# 默认每页 500；RPT_DMSK_HOLDERS 实测 pageSize=51 即返回 9701，单独按 50 翻页
DATACENTER_PAGE_SIZE = 500
# RPT_DMSK_HOLDERS 实测 pageSize=51 即返回 9701，股东持股明细单独按 50 翻页
SHAREHOLDER_HOLDINGS_PAGE_SIZE = 50
# 全市场股东报表数据量可能很大：未显式指定 limit 时只取前 N 条，0 表示不限制
SHAREHOLDER_DEFAULT_LIMITS = {
    "holdings": 10000,
    "free_holdings": 10000,
    "holder_analysis": 10000,
    "holder_change": 10000,
    "holder_statistics": 10000,
    "holder_teamwork": 5000,
}
# 返回码（实测）：0 成功；9201 查无数据（过滤后为空、页号越界）。查询写错的两种：9501（报表 / 列名 /
# 排序列不存在、日期格式不对）、200（参数类型不对，如页码不是整数；这种 code 是字符串 "200"）——
# 换 IP 也一样，不重试。9701 服务器繁忙单独归为上游繁忙：不归咎出口，无备用出口时快速失败
DATACENTER_OK = 0
DATACENTER_EMPTY = 9201
DATACENTER_QUERY_ERRORS = (9501, 200)
DATACENTER_BUSY = 9701
# 单页 500 行，响应体实测几十到几百 KB（龙虎榜详情 22 列 347KB、全部列 572KB），与全量 K 线同量级，读预算同 K 线
DATACENTER_READ_TIMEOUT_SEC = KLINE_READ_TIMEOUT_SEC
# 市场范围 -> TRADE_MARKET_CODE 过滤（取值同 stock_list_em 的 scope；实测 2026-09-30 资产负债表
# all 5578 = sh 2318 + sz 2905 + bj 355，kc 616 / cy 1372 / st 181）
DATACENTER_SCOPE_FILTERS = {
    "all": "",
    "sh": '(TRADE_MARKET_CODE in ("069001001001","069001001003","069001001006"))',
    "sz": '(TRADE_MARKET_CODE in ("069001002001","069001002002","069001002003","069001002005"))',
    "bj": '(TRADE_MARKET_CODE="069001017")',
    "kc": '(TRADE_MARKET_CODE="069001001006")',
    "cy": '(TRADE_MARKET_CODE="069001002002")',
    "st": '(TRADE_MARKET_CODE in ("069001001003","069001002005"))',
}
# 业绩与财报类报表只取 A 股与存托凭证（上游同表里还有 B 股、新三板：实测 2026 三季报业绩报告
# 5797 行里 B 股 77、三板股 140）
DATACENTER_A_SHARE_FILTER = '(SECURITY_TYPE_CODE in ("058001001","058001008"))'
# 统计周期 -> 上游取值（用户定 1mo / 3mo / 6mo / 1y，避免与 K 线分钟周期 5m 混淆）
# 龙虎榜个股统计 / 机构席位追踪 / 营业部排行与统计（STATISTICS_CYCLE / STATISTICSCYCLE）
BILLBOARD_PERIODS = {"1mo": "01", "3mo": "02", "6mo": "03", "1y": "04"}
# 大宗交易（block_trade_*）的枚举参数 -> 上游取值
# 证券类型 -> SECURITY_TYPE_WEB（实测 2026-11-13 明细总条数：A 股 337441 / B 股 1661 / 基金 12589 /
# 债券 333728；另有取值 5 的 2 条 2004 年回购记录，不开放）
BLOCK_TRADE_SECURITY_TYPES = {"ashare": "1", "bshare": "2", "fund": "3", "bond": "4"}
# 活跃 A 股统计的周期 -> DATE_TYPE_CODE：自然月，从 N 个月前同一天的次日算起（实测与明细逐只一致）
BLOCK_TRADE_STOCK_PERIODS = {"1mo": "1", "3mo": "3", "6mo": "6", "1y": "12"}
# 活跃营业部统计的周期 -> N_DATE：最近 N 个交易日；0 是上游的“最新”，即最近一个交易日
# （上游的“当前交易日”传 -1，实测查不到任何行）
BLOCK_TRADE_ACTIVE_PERIODS = {"1d": "0", "3d": "-3", "5d": "-5", "10d": "-10", "30d": "-30"}
# 营业部排行的周期 -> N_DATE：最近 N 个交易日。东财页面与上游 叫近一月 / 三月 / 六月 / 一年，
# 实测是 30 / 90 / 180 / 360 个交易日（360 个交易日约一年半），所以取值按“日”命名
BLOCK_TRADE_RANK_PERIODS = {"30d": "-30", "90d": "-90", "180d": "-180", "360d": "-360"}
