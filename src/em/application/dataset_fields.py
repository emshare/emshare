"""数据中心统一查询的 dataset 字段元数据。

本文件由接口文档的字段映射表迁移而来；除可查询 dataset 外，也记录同一 dataset
按代码分支的字段表（``kind="branch"``）。tests/guards/test_dataset_fields.py 保证
元数据与文档、interface_info 暴露保持一致。新增 dataset 时先更新代码映射与文档，
再把字段补进这里。
"""

from dataclasses import dataclass
from typing import Literal

DatasetKind = Literal["dataset", "branch"]


@dataclass(frozen=True)
class DatasetField:
    name: str
    source: str
    unit: str
    description: str


@dataclass(frozen=True)
class Dataset:
    name: str
    report: str | None
    fields: tuple[DatasetField, ...]
    # dataset：可传给接口的 dataset 取值；branch：同一 dataset 下按代码分支的字段表
    kind: DatasetKind = "dataset"


DATASETS: dict[str, tuple[Dataset, ...]] = {
    "shareholder_data_em": (
        Dataset(
            "count",
            "RPT_HOLDERNUMLATEST / RPT_HOLDERNUM_DET",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("report_date", "END_DATE", "—", "本次统计日"),
                DatasetField("previous_report_date", "PRE_END_DATE", "—", "上次统计日"),
                DatasetField("notice_date", "HOLD_NOTICE_DATE", "—", "公告日"),
                DatasetField("holder_count", "HOLDER_NUM", "户", "股东户数"),
                DatasetField("previous_holder_count", "PRE_HOLDER_NUM", "户", "上期股东户数"),
                DatasetField("holder_count_change", "HOLDER_NUM_CHANGE", "户", "股东户数变化"),
                DatasetField(
                    "holder_count_change_pct", "HOLDER_NUM_RATIO", "%", "股东户数变化比例"
                ),
                DatasetField("interval_change_pct", "INTERVAL_CHRATE", "%", "区间涨跌幅"),
                DatasetField("average_market_value", "AVG_MARKET_CAP", "元 / 户", "户均市值"),
                DatasetField("average_shares", "AVG_HOLD_NUM", "股 / 户", "户均持股数"),
                DatasetField("total_market_value", "TOTAL_MARKET_CAP", "元", "总市值"),
                DatasetField("total_shares", "TOTAL_A_SHARES", "股", "总股本"),
            ),
        ),
        Dataset(
            "holdings",
            "RPT_DMSK_HOLDERS",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
                DatasetField("holder_type", "HOLDER_NEWTYPE", "—", "股东类型"),
                DatasetField("rank", "RANK", "—", "排名"),
                DatasetField("report_date", "END_DATE", "—", "报告期"),
                DatasetField("shares", "HOLD_NUM", "股", "持股数量"),
                DatasetField("shares_change", "HOLD_NUM_CHANGE", "股", "持股数量变化"),
                DatasetField("shares_change_pct", "HOLD_RATIO_CHANGE", "%", "持股比例变化"),
                DatasetField("change_type", "HOLDNUM_CHANGE_NAME", "—", "持股变动类型"),
                DatasetField("market_value", "HOLDER_MARKET_CAP", "元", "持股市值"),
                DatasetField("notice_date", "NOTICE_DATE", "—", "公告日"),
            ),
        ),
        Dataset(
            "free_holdings",
            "RPT_F10_EH_FREEHOLDERS",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
                DatasetField("holder_type", "HOLDER_TYPE", "—", "股东类型"),
                DatasetField("share_type", "SHARES_TYPE", "—", "股份类型"),
                DatasetField("rank", "HOLDER_RANK", "—", "排名"),
                DatasetField("report_date", "END_DATE", "—", "报告期"),
                DatasetField("shares", "HOLD_NUM", "股", "持股数量"),
                DatasetField("shares_change", "XZCHANGE", "股", "持股数量变化"),
                DatasetField("shares_change_pct", "CHANGE_RATIO", "%", "持股比例变化"),
                DatasetField("change_type", "HOLDNUM_CHANGE_NAME", "—", "持股变动类型"),
                DatasetField("market_value", "HOLDER_MARKET_CAP", "元", "持股市值"),
                DatasetField("notice_date", "UPDATE_DATE", "—", "公告日"),
            ),
        ),
        Dataset(
            "holder_change",
            "RPT_HOLDERS_BASIC_INFO",
            (
                DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
                DatasetField("holder_type", "HOLDER_TYPE", "—", "股东类型"),
                DatasetField("total_holdings", "HOLDER_NUM", "—", "持股只数"),
                DatasetField("new_holdings", "HOLDADD_NUM", "—", "新进只数"),
                DatasetField("increased_holdings", "HOLDUP_NUM", "—", "增持只数"),
                DatasetField("unchanged_holdings", "HOLDUNCHANGED_NUM", "—", "不变只数"),
                DatasetField("reduced_holdings", "HOLDDOWN_NUM", "—", "减持只数"),
                DatasetField("market_value", "HOLDER_MARKET_CAP", "元", "持股市值"),
                DatasetField("stocks", "SEAB_JOIN", "—", "上游股票列表文本"),
            ),
        ),
        Dataset(
            "holder_analysis",
            "RPT_CUSTOM_DMSK_HOLDERS_JOIN_HOLDER_SHAREANALYSIS",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
                DatasetField("holder_type", "HOLDER_TYPE_ORG", "—", "股东类型"),
                DatasetField("rank", "RANK", "—", "排名"),
                DatasetField("report_date", "END_DATE", "—", "报告期"),
                DatasetField("shares", "HOLD_NUM", "股", "持股数量"),
                DatasetField("shares_change", "HOLD_NUM_CHANGE", "股", "持股数量变化"),
                DatasetField("shares_change_pct", "HOLD_RATIO_CHANGE", "%", "持股比例变化"),
                DatasetField("change_type", "HOLDNUM_CHANGE_NAME", "—", "持股变动类型"),
                DatasetField("market_value", "HOLDER_MARKET_CAP", "元", "持股市值"),
                DatasetField("notice_date", "NOTICE_DATE", "—", "公告日"),
                DatasetField("change_after_10d", "D10_ADJCHRATE", "%", "公告后 10 交易日涨跌幅"),
                DatasetField("change_after_30d", "D30_ADJCHRATE", "%", "公告后 30 交易日涨跌幅"),
                DatasetField("change_after_60d", "D60_ADJCHRATE", "%", "公告后 60 交易日涨跌幅"),
            ),
        ),
        Dataset(
            "holder_statistics",
            "RPT_COOPHOLDERS_ANALYSIS",
            (
                DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
                DatasetField("holder_type", "HOLDER_TYPE", "—", "股东类型"),
                DatasetField("statistics_count", "STATISTICS_TIMES", "次", "统计次数"),
                DatasetField(
                    "avg_change_10d", "AVG_CHANGE_10TD", "—", "上游 10 日平均涨幅统计值，未缩放"
                ),
                DatasetField(
                    "max_change_10d", "MAX_CHANGE_10TD", "—", "上游 10 日最大涨幅统计值，未缩放"
                ),
                DatasetField(
                    "min_change_10d", "MIN_CHANGE_10TD", "—", "上游 10 日最小涨幅统计值，未缩放"
                ),
                DatasetField(
                    "avg_change_30d", "AVG_CHANGE_30TD", "—", "上游 30 日平均涨幅统计值，未缩放"
                ),
                DatasetField(
                    "max_change_30d", "MAX_CHANGE_30TD", "—", "上游 30 日最大涨幅统计值，未缩放"
                ),
                DatasetField(
                    "min_change_30d", "MIN_CHANGE_30TD", "—", "上游 30 日最小涨幅统计值，未缩放"
                ),
                DatasetField(
                    "avg_change_60d", "AVG_CHANGE_60TD", "—", "上游 60 日平均涨幅统计值，未缩放"
                ),
                DatasetField(
                    "max_change_60d", "MAX_CHANGE_60TD", "—", "上游 60 日最大涨幅统计值，未缩放"
                ),
                DatasetField(
                    "min_change_60d", "MIN_CHANGE_60TD", "—", "上游 60 日最小涨幅统计值，未缩放"
                ),
                DatasetField("stocks", "SEAB_JOIN", "—", "上游股票列表文本"),
            ),
        ),
        Dataset(
            "holder_teamwork",
            "RPT_TENHOLDERS_COOPHOLDERS",
            (
                DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
                DatasetField("holder_type", "HOLDER_TYPE", "—", "股东类型"),
                DatasetField("co_holder_name", "COOPERAT_HOLDER_NAME", "—", "协同股东名称"),
                DatasetField("co_holder_type", "COOPERAT_HOLDER_TYPE", "—", "协同股东类型"),
                DatasetField("cooperation_count", "COOPERAT_NUM", "次", "协同次数"),
                DatasetField("stocks", "PINGJIE", "—", "上游个股详情文本"),
            ),
        ),
    ),
    "pledge_data_em": (
        Dataset(
            "profile",
            "RPT_CSDC_STATISTICS",
            (
                DatasetField("trade_date", "TRADE_DATE", "—", "交易日"),
                DatasetField("pledge_ratio", "PM_RATIO", "%", "上游值 ÷ 100"),
                DatasetField("company_count", "PLEDGE_CO_NUM", "家", "公司家数"),
                DatasetField("deal_count", "DAILY_STATISTICS", "笔", "交易笔数"),
                DatasetField("pledged_shares", "TOTAL_PLEDGED_SHARES", "万股", "质押股数"),
                DatasetField("pledged_market_value", "PLEDGE_MARKET_VALUE", "万元", "质押市值"),
                DatasetField("csi_300", "CSI_300_INDEX", "点", "沪深 300 点位"),
                DatasetField("csi_300_change_pct", "CSI_300_CHG", "%", "沪深 300 涨跌幅"),
            ),
        ),
        Dataset(
            "ratio",
            "RPT_CSDC_LIST",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("trade_date", "TRADE_DATE", "—", "交易日"),
                DatasetField("industry", "INDUSTRY", "—", "所属行业"),
                DatasetField("pledge_ratio", "PLEDGE_RATIO", "%", "质押比例"),
                DatasetField("pledged_shares", "REPURCHASE_BALANCE", "万股", "质押股数"),
                DatasetField("pledged_market_value", "PLEDGE_MARKET_CAP", "万元", "质押市值"),
                DatasetField("deal_count", "PLEDGE_DEAL_NUM", "笔", "交易笔数"),
                DatasetField(
                    "unrestricted_pledged_shares",
                    "REPURCHASE_UNLIMITED_BALANCE",
                    "万股",
                    "无限售质押股数",
                ),
                DatasetField(
                    "restricted_pledged_shares",
                    "REPURCHASE_LIMITED_BALANCE",
                    "万股",
                    "有限售质押股数",
                ),
                DatasetField("one_year_change_pct", "Y1_CLOSE_ADJCHRATE", "%", "近一年涨跌幅"),
                DatasetField("industry_code", "INDUSTRY_CODE", "—", "行业代码"),
            ),
        ),
        Dataset(
            "details",
            "RPTA_APP_ACCUMDETAILS",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
                DatasetField("pledged_shares", "PF_NUM", "股", "质押股数"),
                DatasetField("holder_pledge_ratio", "PF_HOLD_RATIO", "%", "股东质押比例"),
                DatasetField("total_shares_pledge_ratio", "PF_TSR", "%", "质押股份占总股本比例"),
                DatasetField("institution", "PF_ORG", "—", "质押机构"),
                DatasetField("latest_price", "CLOSE_PRICE", "元", "最新价"),
                DatasetField("pledge_close_price", "CLOSE_FORWARD_ADJPRICE", "元", "质押收盘价"),
                DatasetField("estimated_closeout_price", "OPENLINE", "元", "预估平仓价"),
                DatasetField("start_date", "PF_START_DATE", "—", "质押开始日"),
                DatasetField("end_date", "ACTUAL_UNFREEZE_DATE", "—", "实际解除日，可空"),
                DatasetField("status", "UNFREEZE_STATE", "—", "状态"),
                DatasetField("notice_date", "NOTICE_DATE", "—", "公告日"),
            ),
        ),
        Dataset(
            "industry",
            "RPT_CSDC_INDUSTRY_STATISTICS",
            (
                DatasetField("industry_code", "INDUSTRY_CODE", "—", "行业代码"),
                DatasetField("industry", "INDUSTRY", "—", "行业名称"),
                DatasetField("trade_date", "TRADE_DATE", "—", "统计日"),
                DatasetField("average_pledge_ratio", "AVERAGE_PLEDGE_RATIO", "%", "平均质押比例"),
                DatasetField("company_count", "ORG_NUM", "家", "公司家数"),
                DatasetField("deal_count", "PLEDGE_TOTAL_NUM", "笔", "交易笔数"),
                DatasetField("pledged_shares", "TOTAL_PLEDGE_SHARES", "万股", "质押股数"),
                DatasetField("pledged_market_value", "PLEDGE_TOTAL_MARKETCAP", "万元", "质押市值"),
            ),
        ),
        Dataset(
            "institutions",
            "RPT_GDZY_ZYJG_SUM",
            (
                DatasetField("institution", "SECURITY_NAME_ABBR", "—", "质押机构"),
                DatasetField("company_count", "ORG_NUM", "家", "公司家数"),
                DatasetField("deal_count", "PLEDGE_DEAL_NUM", "笔", "交易笔数"),
                DatasetField("pledged_shares", "PLEDGE_NUM", "万股", "质押股数"),
                DatasetField("below_warning_ratio", "WARNING_STATE_1_RATE", "%", "上游值 × 100"),
                DatasetField("warning_ratio", "WARNING_STATE_2_RATE", "%", "上游值 × 100"),
                DatasetField("closeout_ratio", "WARNING_STATE_3_RATE", "%", "上游值 × 100"),
            ),
        ),
    ),
    "stock_connect_em": (
        Dataset(
            "flow_history",
            "RPT_MUTUAL_DEAL_HISTORY",
            (
                DatasetField("trade_date", "TRADE_DATE", "—", "交易日"),
                DatasetField("mutual_type", "MUTUAL_TYPE", "—", "通道编码"),
                DatasetField("net_buy", "NET_DEAL_AMT", "百万元", "净买入额"),
                DatasetField("fund_inflow", "FUND_INFLOW", "百万元", "资金流入额"),
                DatasetField("quota_balance", "QUOTA_BALANCE", "百万元", "额度余额"),
                DatasetField("accumulated_net_buy", "ACCUM_DEAL_AMT", "百万元", "累计净买入额"),
                DatasetField("buy_amount", "BUY_AMT", "百万元", "买入金额"),
                DatasetField("sell_amount", "SELL_AMT", "百万元", "卖出金额"),
                DatasetField("leader_code", "LEAD_STOCKS_CODE", "—", "领涨股代码"),
                DatasetField("leader_name", "LEAD_STOCKS_NAME", "—", "领涨股名称"),
                DatasetField("leader_change_pct", "LS_CHANGE_RATE", "%", "领涨股涨跌幅"),
                DatasetField("index_close", "INDEX_CLOSE_PRICE", "点", "指数收盘点位"),
                DatasetField("index_change_pct", "INDEX_CHANGE_RATE", "%", "指数涨跌幅"),
                DatasetField("holding_market_value", "HOLD_MARKET_CAP", "元", "持股市值"),
            ),
        ),
        Dataset(
            "flow_summary",
            "RPT_MUTUAL_QUOTA",
            (
                DatasetField("trade_date", "TRADE_DATE", "—", "交易日"),
                DatasetField("type_name", "MUTUAL_TYPE_NAME", "—", "通道名称"),
                DatasetField("board_type", "BOARD_TYPE", "—", "板块类型"),
                DatasetField("fund_direction", "FUNDS_DIRECTION", "—", "资金方向"),
                DatasetField("index_name", "INDEX_NAME", "—", "相关指数名称"),
                DatasetField("status", "status", "—", "交易状态，3 为收盘"),
                DatasetField("net_buy", "netBuyAmt", "万元", "净买入额"),
                DatasetField("fund_inflow", "dayNetAmtIn", "万元", "资金流入额"),
                DatasetField("quota_balance", "dayAmtRemain", "万元", "额度余额"),
                DatasetField("quota_threshold", "dayAmtThreshold", "万元", "额度阈值"),
                DatasetField("up_count", "f104", "—", "上涨只数"),
                DatasetField("down_count", "f105", "—", "下跌只数"),
                DatasetField("flat_count", "f106", "—", "持平只数"),
                DatasetField("index_change_pct", "INDEX_f3", "%", "由指数行情 f3 派生"),
            ),
        ),
        Dataset(
            "daily_holdings",
            "RPT_MUTUAL_STOCK_HOLDRANKS / RPT_MUTUAL_STOCK_NORTHSTA",
            (
                DatasetField("trade_date", "TRADE_DATE", "—", "持股日"),
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME", "—", "股票简称"),
                DatasetField("close", "CLOSE_PRICE", "元 / 港元", "收盘价"),
                DatasetField("change_pct", "CHANGE_RATE", "%", "涨跌幅"),
                DatasetField("shares", "HOLD_SHARES", "北向万股 / 南向股", "持股数量"),
                DatasetField("market_value", "HOLD_MARKET_CAP", "北向万元 / 南向港元", "持股市值"),
                DatasetField("shares_pct", "HOLD_SHARES_RATIO", "%", "持股比例"),
                DatasetField(
                    "market_value_change_1d",
                    "HOLD_MARKETCAP_CHG1",
                    "北向元 / 南向港元",
                    "持股市值 1 日变化",
                ),
                DatasetField(
                    "market_value_change_5d",
                    "HOLD_MARKETCAP_CHG5",
                    "北向元 / 南向港元",
                    "持股市值 5 日变化",
                ),
                DatasetField(
                    "market_value_change_10d",
                    "HOLD_MARKETCAP_CHG10",
                    "北向元 / 南向港元",
                    "持股市值 10 日变化",
                ),
            ),
        ),
        Dataset(
            "institution_statistics",
            None,
            (
                DatasetField("trade_date", "HOLD_DATE", "—", "持股日"),
                DatasetField("institution", "ORG_NAME", "—", "机构名称"),
                DatasetField("stock_count", "HOLD_NUM", "只", "持股只数"),
                DatasetField("market_value", "HOLD_MARKET_CAP", "元 / 港元", "持股市值"),
                DatasetField(
                    "market_value_change_1d", "HOLD_MARKET_CAPONE", "元 / 港元", "持股市值 1 日变化"
                ),
                DatasetField(
                    "market_value_change_5d",
                    "HOLD_MARKET_CAPFIVE",
                    "元 / 港元",
                    "持股市值 5 日变化",
                ),
                DatasetField(
                    "market_value_change_10d",
                    "HOLD_MARKET_CAPTEN",
                    "元 / 港元",
                    "持股市值 10 日变化",
                ),
            ),
        ),
        Dataset(
            "individual_history",
            None,
            (
                DatasetField("trade_date", "TRADE_DATE", "—", "持股日"),
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("close", "CLOSE_PRICE", "元", "收盘价"),
                DatasetField("change_pct", "CHANGE_RATE", "%", "涨跌幅"),
                DatasetField("shares", "HOLD_SHARES", "股", "持股数量"),
                DatasetField("market_value", "HOLD_MARKET_CAP", "元", "持股市值"),
                DatasetField("shares_pct", "HOLD_SHARES_RATIO", "%", "持股比例"),
                DatasetField("shares_change", "ADD_SHARES_REPAIR", "股", "持股数量变化"),
                DatasetField("shares_change_amount", "PREDICT_AMC", "元", "持股市值变化"),
                DatasetField("market_value_change", "HMC_CHANGE", "元", "持股市值变化"),
            ),
        ),
        Dataset(
            "individual_history_hk",
            None,
            (
                DatasetField("trade_date", "TRADE_DATE", "—", "持股日"),
                DatasetField("close", "CLOSE_PRICE", "港元", "收盘价"),
                DatasetField("change_pct", "CHANGE_RATE", "%", "涨跌幅"),
                DatasetField("shares", "HOLD_SHARES", "股", "持股数量"),
                DatasetField("market_value", "HOLD_MARKET_CAP", "港元", "持股市值"),
                DatasetField("shares_pct", "HOLD_SHARES_RATIO", "%", "持股比例"),
                DatasetField(
                    "market_value_change_1d", "HOLD_MARKETCAP_CHG1", "港元", "持股市值 1 日变化"
                ),
                DatasetField(
                    "market_value_change_5d", "HOLD_MARKETCAP_CHG5", "港元", "持股市值 5 日变化"
                ),
                DatasetField(
                    "market_value_change_10d", "HOLD_MARKETCAP_CHG10", "港元", "持股市值 10 日变化"
                ),
            ),
            kind="branch",
        ),
        Dataset(
            "individual_detail",
            "RPT_MUTUAL_HOLD_DET",
            (
                DatasetField("trade_date", "HOLD_DATE", "—", "持股日"),
                DatasetField("close", "CLOSE_PRICE", "元", "收盘价"),
                DatasetField("change_pct", "CHANGE_RATE", "%", "涨跌幅"),
                DatasetField("institution", "ORG_NAME", "—", "机构名称"),
                DatasetField("shares", "HOLD_NUM", "股", "持股数量"),
                DatasetField("market_value", "HOLD_MARKET_CAP", "元", "持股市值"),
                DatasetField("shares_pct", "HOLD_SHARES_RATIO", "%", "持股比例"),
                DatasetField(
                    "market_value_change_1d", "HOLD_MARKET_CAPONE", "元", "持股市值 1 日变化"
                ),
                DatasetField(
                    "market_value_change_5d", "HOLD_MARKET_CAPFIVE", "元", "持股市值 5 日变化"
                ),
                DatasetField(
                    "market_value_change_10d", "HOLD_MARKET_CAPTEN", "元", "持股市值 10 日变化"
                ),
            ),
        ),
    ),
    "stock_notices_em": (
        Dataset(
            "notices",
            None,
            (
                DatasetField("code", "codes[].stock_code", "—", "代码"),
                DatasetField("name", "codes[].short_name", "—", "名称"),
                DatasetField("title", "title", "—", "公告标题"),
                DatasetField("notice_type", "columns[0].column_name", "—", "公告类型"),
                DatasetField("notice_date", "notice_date", "—", "公告日期"),
                DatasetField("url", "art_code", "—", "网址，由证券代码与公告编码构造详情地址"),
            ),
        ),
    ),
    "stock_dividend_em": (
        Dataset(
            "report",
            "RPT_SHAREBONUS_DET",
            (
                DatasetField("code", "ALL[4]", "—", "股票代码"),
                DatasetField("name", "ALL[1]", "—", "股票简称"),
                DatasetField("total_bonus_ratio", "ALL[5]", "股 / 10 股", "送转总比例"),
                DatasetField("stock_bonus_ratio", "ALL[6]", "股 / 10 股", "送红股比例"),
                DatasetField("transfer_ratio", "ALL[7]", "股 / 10 股", "转增股比例"),
                DatasetField("cash_dividend_ratio", "ALL[8]", "元 / 10 股", "现金分红比例"),
                DatasetField("dividend_yield", "ALL[26]", "%", "股息率"),
                DatasetField("eps", "ALL[19]", "元", "每股收益"),
                DatasetField("bps", "ALL[20]", "元", "每股净资产"),
                DatasetField("reserve_per_share", "ALL[21]", "元", "每股公积金"),
                DatasetField("undistributed_profit_per_share", "ALL[22]", "元", "每股未分配利润"),
                DatasetField("net_profit_yoy", "ALL[23]", "%", "净利润同比增长"),
                DatasetField("total_shares", "ALL[24]", "股", "总股本"),
                DatasetField("plan_notice_date", "ALL[9]", "—", "预案公告日"),
                DatasetField("record_date", "ALL[10]", "—", "股权登记日"),
                DatasetField("ex_dividend_date", "ALL[11]", "—", "除权除息日"),
                DatasetField("progress", "ALL[13]", "—", "方案进度"),
                DatasetField("latest_notice_date", "ALL[15]", "—", "最新公告日期"),
            ),
        ),
        Dataset(
            "detail",
            "RPT_SHAREBONUS_DET",
            (
                DatasetField("report_date", "ALL[12]", "—", "报告期"),
                DatasetField("performance_notice_date", "ALL[25]", "—", "业绩披露日期"),
                DatasetField("total_bonus_ratio", "ALL[5]", "股 / 10 股", "送转总比例"),
                DatasetField("stock_bonus_ratio", "ALL[6]", "股 / 10 股", "送红股比例"),
                DatasetField("transfer_ratio", "ALL[7]", "股 / 10 股", "转增股比例"),
                DatasetField("cash_dividend_ratio", "ALL[8]", "元 / 10 股", "现金分红比例"),
                DatasetField("cash_dividend_desc", "ALL[14]", "—", "现金分红说明"),
                DatasetField("dividend_yield", "ALL[26]", "%", "股息率"),
                DatasetField("eps", "ALL[19]", "元", "每股收益"),
                DatasetField("bps", "ALL[20]", "元", "每股净资产"),
                DatasetField("reserve_per_share", "ALL[21]", "元", "每股公积金"),
                DatasetField("undistributed_profit_per_share", "ALL[22]", "元", "每股未分配利润"),
                DatasetField("net_profit_yoy", "ALL[23]", "%", "净利润同比增长"),
                DatasetField("total_shares", "ALL[24]", "股", "总股本"),
                DatasetField("plan_notice_date", "ALL[9]", "—", "预案公告日"),
                DatasetField("record_date", "ALL[10]", "—", "股权登记日"),
                DatasetField("ex_dividend_date", "ALL[11]", "—", "除权除息日"),
                DatasetField("progress", "ALL[13]", "—", "方案进度"),
                DatasetField("latest_notice_date", "ALL[15]", "—", "最新公告日期"),
            ),
        ),
    ),
    "stock_restricted_release_em": (
        Dataset(
            "summary",
            "RPT_LIFTDAY_STA",
            (
                DatasetField("free_date", "FREE_DATE", "—", "解禁日期"),
                DatasetField("company_count", "LIFT_ORG_NUM", "家", "当日解禁公司数"),
                DatasetField("planned_shares", "PLAN_LIFT_NUM", "股", "解禁数量"),
                DatasetField("actual_shares", "LIFT_NUM", "股", "实际解禁数量"),
                DatasetField("actual_market_value", "MARKET_CAP", "元", "实际解禁市值"),
                DatasetField("index_price", "f2", "点", "所选市场对应指数的当前点位"),
                DatasetField("index_change_pct", "f3", "%", "所选市场对应指数的当前涨跌幅"),
            ),
        ),
        Dataset(
            "detail",
            "RPT_LIFT_STAGE",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("free_date", "FREE_DATE", "—", "解禁日期"),
                DatasetField("category", "FREE_SHARES_TYPE", "—", "限售股类型"),
                DatasetField("planned_shares", "ABLE_FREE_SHARES", "股", "解禁数量"),
                DatasetField("actual_shares", "CURRENT_FREE_SHARES", "股", "实际解禁数量"),
                DatasetField("actual_market_value", "LIFT_MARKET_CAP", "元", "实际解禁市值"),
                DatasetField("float_market_cap_pct", "FREE_RATIO", "比例", "占解禁前流通市值比例"),
                DatasetField("pre_free_close", "NEW", "元", "解禁前一交易日收盘价"),
                DatasetField("change_before_20d", "B20_ADJCHRATE", "%", "解禁前 20 日涨跌幅"),
                DatasetField("change_after_20d", "A20_ADJCHRATE", "%", "解禁后 20 日涨跌幅"),
            ),
        ),
        Dataset(
            "queue",
            "RPT_LIFT_STAGE",
            (
                DatasetField("free_date", "FREE_DATE", "—", "解禁日期"),
                DatasetField("shareholder_count", "BATCH_HOLDER_NUM", "户", "解禁股东数"),
                DatasetField("planned_shares", "ABLE_FREE_SHARES", "股", "解禁数量"),
                DatasetField("actual_shares", "CURRENT_FREE_SHARES", "股", "实际解禁数量"),
                DatasetField("remaining_shares", "NON_FREE_SHARES", "股", "未解禁数量"),
                DatasetField("actual_market_value", "LIFT_MARKET_CAP", "元", "实际解禁市值"),
                DatasetField("total_market_cap_pct", "TOTAL_RATIO", "比例", "占总市值比例"),
                DatasetField("float_market_cap_pct", "FREE_RATIO", "比例", "占流通市值比例"),
                DatasetField("pre_free_close", "NEW", "元", "解禁前一交易日收盘价"),
                DatasetField("category", "FREE_SHARES_TYPE", "—", "限售股类型"),
                DatasetField("change_before_20d", "B20_ADJCHRATE", "%", "解禁前 20 日涨跌幅"),
                DatasetField("change_after_20d", "A20_ADJCHRATE", "%", "解禁后 20 日涨跌幅"),
            ),
        ),
        Dataset(
            "stockholders",
            "RPT_LIFT_GD",
            (
                DatasetField("holder_name", "LIMITED_HOLDER_NAME", "—", "股东名称"),
                DatasetField("planned_shares", "ADD_LISTING_SHARES", "股", "解禁数量"),
                DatasetField("actual_shares", "ACTUAL_LISTED_SHARES", "股", "实际解禁数量"),
                DatasetField("market_value", "ADD_LISTING_CAP", "元", "解禁市值"),
                DatasetField("lock_months", "LOCK_MONTH", "月", "锁定期"),
                DatasetField("remaining_shares", "RESIDUAL_LIMITED_SHARES", "股", "剩余未解禁数量"),
                DatasetField("category", "FREE_SHARES_TYPE", "—", "限售股类型"),
                DatasetField("progress", "PLAN_FEATURE", "—", "实施进度"),
            ),
        ),
    ),
}
