"""数据中心统一查询的 dataset 字段元数据。

本文件由接口文档的字段映射表迁移而来；除可查询 dataset 外，也记录同一 dataset
按代码分支的字段表（``kind="branch"``）。tests/guards/test_dataset_fields.py 保证
元数据与文档、interface_info 暴露保持一致。新增 dataset 时先更新代码映射与文档，
再把字段补进这里。
"""

from dataclasses import dataclass
from typing import Literal

from em.application.registry import FINANCIAL_INDICATOR_SCHEMAS
from em.channels.eastmoney.ashare_company_analysis.stock_goodwill.stock_goodwill_em import (
    DETAIL_FIELDS,
    FORECAST_FIELDS,
    INDUSTRY_FIELDS,
    MARKET_FIELDS,
)
from em.channels.eastmoney.ashare_company_analysis.stock_peer_comparison.stock_peer_comparison_em import (
    DUPONT_FIELDS,
    GROWTH_FIELDS,
    SCALE_FIELDS,
    VALUATION_FIELDS,
)
from em.channels.eastmoney.ashare_company_events.stock_company_event.stock_company_event_em import (
    BROKER_MONTHLY_FIELDS,
    CALENDAR_FIELDS,
    CONTRACT_FIELDS,
)
from em.channels.eastmoney.ashare_financial_statements.f10_statement_fields import (
    FIELD_LABELS as _F10_LABELS,
)
from em.channels.eastmoney.ashare_financial_statements.f10_statement_fields import (
    IDENTITY_FIELDS as _F10_IDENTITY_FIELDS,
)
from em.channels.eastmoney.ashare_financial_statements.f10_statement_fields import (
    TABLE_FIELDS as _F10_TABLE_FIELDS,
)
from em.channels.eastmoney.ashare_issuance.stock_issuance.stock_issuance_em import (
    ALLOTMENT_FIELDS,
    APPLY_DOC_FIELDS,
    DECLARE_FIELDS,
    QUALIFIED_FIELDS,
    REGISTER_FIELDS,
    REVIEW_FIELDS,
    SEASONED_ISSUE_FIELDS,
    TUTOR_FIELDS,
)
from em.channels.eastmoney.ashare_research.institution_research.institution_research_em import (
    _DETAIL_FIELDS as _INSTITUTION_DETAIL_FIELDS,
)
from em.channels.eastmoney.ashare_research.institution_research.institution_research_em import (
    _STATISTICS_FIELDS as _INSTITUTION_STATISTICS_FIELDS,
)
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    _ACTION_IN_CONCERT_FIELDS,
    _EXECUTIVE_CHANGE_FIELDS,
    _FREE_ANALYSIS_FIELDS,
    _FREE_CHANGE_FIELDS,
    _FREE_STATISTICS_FIELDS,
    _FREE_TEAMWORK_FIELDS,
    _MANAGEMENT_FIELDS,
    _MEETING_FIELDS,
)
from em.channels.eastmoney.ashare_stocks.stock_comment.stock_comment_em import (
    _DESIRE_FIELDS as _COMMENT_DESIRE_FIELDS,
)
from em.channels.eastmoney.ashare_stocks.stock_comment.stock_comment_em import (
    _FOCUS_FIELDS as _COMMENT_FOCUS_FIELDS,
)
from em.channels.eastmoney.ashare_stocks.stock_comment.stock_comment_em import (
    _INSTITUTION_FIELDS as _COMMENT_INSTITUTION_FIELDS,
)
from em.channels.eastmoney.ashare_stocks.stock_comment.stock_comment_em import (
    _MARKET_FIELDS as _COMMENT_MARKET_FIELDS,
)
from em.channels.eastmoney.ashare_stocks.stock_comment.stock_comment_em import (
    _SCORE_FIELDS as _COMMENT_SCORE_FIELDS,
)
from em.channels.eastmoney.datacenter import Column
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    _FUND_DETAIL_FIELDS as _FUND_DETAIL_HOLDING_FIELDS,
)
from em.channels.eastmoney.fund_market.fund_holdings.fund_holdings_em import (
    _INDEX_FUND_FLOW_FIELDS as _FUND_INDEX_FUND_FLOW_FIELDS,
)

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


def _reviewed_fields(
    columns: tuple[Column, ...],
    facts: dict[str, tuple[str, str]],
) -> tuple[DatasetField, ...]:
    """按请求的字段映射与已复核的单位 / 含义生成完整输出顺序。

    复合来源（例如按市场换单位的 ``SECURITY_CODE + ONLINE_VA_SHARES``）在文档里用
    ``+`` 列出全部上游列，单位与含义仍按最终输出值填写。
    """
    result: list[DatasetField] = []
    for column in columns:
        if isinstance(column.source, tuple):
            source = " + ".join(column.source)
        else:
            source = column.source
        unit, description = facts[column.field]
        result.append(DatasetField(column.field, source, unit, description))
    if set(facts) != {column.field for column in columns}:
        raise ValueError("字段说明与正式请求列不一致")
    return tuple(result)


_COMMENT_MARKET_FACTS = {
    "security_inner_code": ("—", "内部代码"),
    "code": ("—", "代码"),
    "secucode": ("—", "证券代码"),
    "trade_date": ("—", "交易日"),
    "name": ("—", "名称"),
    "superdeal_inflow": ("元", "超大单流入额"),
    "superdeal_outflow": ("元", "超大单流出额"),
    "prime_inflow": ("元", "主力净流入额"),
    "close": ("元", "最新价"),
    "change_pct": ("%", "涨跌幅"),
    "trade_market_code": ("—", "交易市场代码"),
    "turnover_rate": ("%", "换手率"),
    "prime_cost": ("元", "主力成本"),
    "pe_dynamic": ("倍", "动态市盈率"),
    "prime_cost_20d": ("元", "20 日主力成本"),
    "prime_cost_60d": ("元", "60 日主力成本"),
    "institution_participation_pct": ("%", "东财专题机构参与度"),
    "participation_type": ("—", "参与类型"),
    "bigdeal_inflow": ("元", "大单流入额"),
    "bigdeal_outflow": ("元", "大单流出额"),
    "buy_superdeal_ratio": ("—", "买入超大单占比"),
    "buy_bigdeal_ratio": ("—", "买入大单占比"),
    "ratio": ("—", "主买占比"),
    "ratio_3d": ("—", "3 日主买占比"),
    "ratio_50d": ("—", "50 日主买占比"),
    "total_score": ("分", "综合得分"),
    "rank_change": ("名", "排名较昨日变动"),
    "rank": ("名", "目前排名"),
    "focus": ("分", "关注指数"),
    "security_type_code": ("—", "证券类型代码"),
    "listing_state": ("—", "上市状态"),
}

_COMMENT_INSTITUTION_FACTS = {
    key: value for key, value in _COMMENT_MARKET_FACTS.items() if key != "listing_state"
}
_COMMENT_INSTITUTION_FACTS["participation_type_cn"] = ("—", "参与类型中文")

_COMMENT_DESIRE_FACTS = {
    "security_inner_code": ("—", "内部代码"),
    "code": ("—", "代码"),
    "trade_date": ("—", "交易日"),
    "participation_wish": ("%", "参与意愿"),
    "participation_wish_5d": ("%", "5 日平均参与意愿"),
    "participation_wish_change": ("百分点", "参与意愿变化"),
    "participation_wish_5d_change": ("百分点", "5 日平均变化"),
}

_COMMENT_FOCUS_FACTS = {
    "secucode": ("—", "证券代码"),
    "code": ("—", "代码"),
    "name": ("—", "名称"),
    "trade_date": ("—", "交易日"),
    "market_focus": ("分", "关注指数"),
    "market_focus_rank": ("名", "关注指数排名"),
    "total_market": ("只", "全市场股票数"),
    "market_focus_change": ("名", "排名变化"),
    "close": ("元", "最新价"),
}

_COMMENT_SCORE_FACTS = {
    "secucode": ("—", "证券代码"),
    "code": ("—", "代码"),
    "name": ("—", "名称"),
    "diagnose_date": ("—", "诊断日期"),
    "close": ("元", "收盘价"),
    "total_score": ("分", "评分"),
}

DATASETS: dict[str, tuple[Dataset, ...]] = {
    "stock_financial_indicator_em": tuple(
        Dataset(
            name,
            "RPT_F10_FINANCE_MAINFINADATA" if name == "report" else "RPT_F10_QTR_MAINFINADATA",
            tuple(
                DatasetField(
                    field.field,
                    field.source,
                    field.unit,
                    field.description
                    if field.description and field.description.startswith(field.label)
                    else field.label + (f"；{field.description}" if field.description else ""),
                )
                for field in schema
            ),
        )
        for name, schema in FINANCIAL_INDICATOR_SCHEMAS.items()
    ),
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
            "count_history",
            "RPT_HOLDERNUM_DET",
            (
                DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("secucode", "SECUCODE", "—", "带市场后缀的证券代码"),
                DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                DatasetField("holder_count", "HOLDER_NUM", "户", "股东户数（历史）"),
                DatasetField("previous_holder_count", "PRE_HOLDER_NUM", "户", "上期股东户数"),
                DatasetField("holder_count_change", "HOLDER_NUM_CHANGE", "户", "股东户数变化"),
                DatasetField(
                    "holder_count_change_pct", "HOLDER_NUM_RATIO", "%", "股东户数变化比例"
                ),
                DatasetField("interval_change_pct", "INTERVAL_CHRATE", "%", "区间涨跌幅"),
                DatasetField("report_date", "END_DATE", "—", "本次统计日"),
                DatasetField("previous_report_date", "PRE_END_DATE", "—", "上次统计日"),
                DatasetField(
                    "previous_report_date_short", "PRE_E_DATE", "—", "上游上次统计日短文本"
                ),
                DatasetField("average_market_value", "AVG_MARKET_CAP", "元 / 户", "户均市值"),
                DatasetField("average_shares", "AVG_HOLD_NUM", "股 / 户", "户均持股数"),
                DatasetField("total_market_value", "TOTAL_MARKET_CAP", "元", "总市值"),
                DatasetField("total_shares", "TOTAL_A_SHARES", "股", "总股本"),
                DatasetField("notice_date", "HOLD_NOTICE_DATE", "—", "公告日"),
                DatasetField("notice_date_short", "HOLD_N_DATE", "—", "上游公告日短文本"),
                DatasetField("change_shares", "CHANGE_SHARES", "股", "股本变动数量"),
                DatasetField("change_reason", "CHANGE_REASON", "—", "股本变动原因"),
                DatasetField("close_price", "CLOSE_PRICE", "元", "统计日收盘价"),
                DatasetField("trade_market_code", "TRADE_MARKET_CODE", "—", "上游交易市场代码"),
                DatasetField("org_code", "ORG_CODE", "—", "上游机构代码"),
                DatasetField("report", "REPORT", "—", "上游报告标识"),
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
    "stock_account_em": (
        Dataset(
            "stock_account",
            "RPT_STOCK_OPEN_DATA",
            (
                DatasetField("statistics_month", "STATISTICS_DATE", "—", "统计月份 YYYY-MM"),
                DatasetField("new_investors", "ADD_INVESTOR", "户", "新增投资者数量（上游万户）"),
                DatasetField("new_investors_qoq_pct", "ADD_INVESTOR_QOQ", "%", "新增投资者环比"),
                DatasetField("new_investors_yoy_pct", "ADD_INVESTOR_YOY", "%", "新增投资者同比"),
                DatasetField("end_investors", "END_INVESTOR", "户", "期末投资者数量"),
                DatasetField("end_investors_a", "END_INVESTOR_A", "户", "期末 A 股账户数"),
                DatasetField("end_investors_b", "END_INVESTOR_B", "户", "期末 B 股账户数"),
                DatasetField("close_price", "CLOSE_PRICE", "点", "上证指数收盘"),
                DatasetField("change_pct", "CHANGE_RATE", "%", "上证指数涨跌幅"),
                DatasetField("total_market_cap", "TOTAL_MARKET_CAP", "元", "沪深总市值"),
                DatasetField("average_market_cap", "AVERAGE_MARKET_CAP", "元", "沪深户均市值"),
                DatasetField(
                    "statistics_month_text", "STATISTICS_DATE_NY", "—", "上游统计月份文本"
                ),
            ),
        ),
        Dataset(
            "margin_account",
            "RPTA_WEB_MARGIN_DAILYTRADE",
            (
                DatasetField("statistics_date", "STATISTICS_DATE", "—", "统计日期"),
                DatasetField("date_mark", "DATE_MARK", "—", "上游日期标记"),
                DatasetField("financing_balance", "FIN_BALANCE", "元", "融资余额"),
                DatasetField("securities_balance", "LOAN_BALANCE", "元", "融券余额"),
                DatasetField("margin_balance", "MARGIN_BALANCE", "元", "融资融券余额"),
                DatasetField("balance_ratio", "BALANCE_RATIO", "%", "融资融券余额占流通市值比例"),
                DatasetField("financing_buy_amount", "FIN_BUY_AMT", "元", "融资买入额"),
                DatasetField("securities_sell_amount", "LOAN_SELL_AMT", "元", "融券卖出额"),
                DatasetField("margin_trade_amount", "MARGIN_TRADE_AMT", "元", "融资融券交易额"),
                DatasetField("trade_amount_ratio", "TRADE_AMT_RATIO", "%", "融资融券交易额占比"),
                DatasetField("security_company_count", "SECURITY_ORG_NUM", "家", "证券公司数量"),
                DatasetField("business_department_count", "OPERATEDEPT_NUM", "家", "营业部数量"),
                DatasetField(
                    "individual_investor_count", "PERSONAL_INVESTOR_NUM", "户", "个人投资者数量"
                ),
                DatasetField(
                    "institution_investor_count", "ORG_INVESTOR_NUM", "户", "机构投资者数量"
                ),
                DatasetField(
                    "trading_investor_count", "INVESTOR_NUM", "户", "参与交易的投资者数量"
                ),
                DatasetField(
                    "margin_liability_investor_count",
                    "MARGINLIAB_INVESTOR_NUM",
                    "户",
                    "有融资融券负债的投资者数量",
                ),
                DatasetField("fund_market_cap", "FUND_MARKET_CAP", "元", "基金总市值"),
                DatasetField("total_guarantee", "TOTAL_GUARANTEE", "元", "担保物总价值"),
                DatasetField(
                    "average_guarantee_ratio", "AVG_GUARANTEE_RATIO", "%", "平均维持担保比例"
                ),
                DatasetField("sci_close_price", "SCI_CLOSE_PRICE", "点", "上证指数收盘"),
                DatasetField("sci_change_pct", "SCI_CHANGE_RATE", "%", "上证指数涨跌幅"),
                DatasetField("substitution_cap", "SUBSITUTION__CAP", "元", "补充担保物市值"),
            ),
        ),
    ),
    "stock_comment_em": (
        Dataset(
            "market",
            "RPT_DMSK_TS_STOCKNEW",
            _reviewed_fields(_COMMENT_MARKET_FIELDS, _COMMENT_MARKET_FACTS),
        ),
        Dataset(
            "desire",
            "RPT_STOCK_PARTICIPATION",
            _reviewed_fields(_COMMENT_DESIRE_FIELDS, _COMMENT_DESIRE_FACTS),
        ),
        Dataset(
            "focus",
            "RPT_STOCK_MARKETFOCUS",
            _reviewed_fields(_COMMENT_FOCUS_FIELDS, _COMMENT_FOCUS_FACTS),
        ),
        Dataset(
            "score",
            "RPT_STOCK_HISTORYMARK",
            _reviewed_fields(_COMMENT_SCORE_FIELDS, _COMMENT_SCORE_FACTS),
        ),
        Dataset(
            "institution",
            "RPT_DMSK_TS_STOCKEVALUATE",
            _reviewed_fields(_COMMENT_INSTITUTION_FIELDS, _COMMENT_INSTITUTION_FACTS),
        ),
    ),
    "stock_hot_rank_em": (
        Dataset(
            "rank",
            None,
            (
                DatasetField("rank", "rk", "名", "当前人气排名"),
                DatasetField("code", "sc", "—", "带市场前缀的证券代码"),
                DatasetField("name", "f14", "—", "股票名称（榜单补充行情）"),
                DatasetField("price", "f2", "元", "最新价（榜单补充行情）"),
                DatasetField("change_pct", "f3", "%", "涨跌幅"),
                DatasetField("change_amount", "f2 × f3", "元", "按最新价与涨跌幅换算"),
            ),
        ),
        Dataset(
            "up",
            None,
            (
                DatasetField("up_rank", "hrcrk", "名", "飙升榜排名"),
                DatasetField("rank", "rk", "名", "当前人气榜排名"),
                DatasetField("rank_change", "hrc", "名", "排名较昨日变动"),
                DatasetField("code", "sc", "—", "带市场前缀的证券代码"),
                DatasetField("name", "f14", "—", "股票名称（榜单补充行情）"),
                DatasetField("price", "f2", "元", "最新价（榜单补充行情）"),
                DatasetField("change_pct", "f3", "%", "涨跌幅"),
                DatasetField("change_amount", "f2 × f3", "元", "按最新价与涨跌幅换算"),
            ),
        ),
        Dataset(
            "history",
            None,
            (
                DatasetField("calc_date", "calcTime", "—", "计算日期"),
                DatasetField("rank", "rank", "名", "当日排名"),
                DatasetField("code", "srcSecurityCode", "—", "带市场前缀的证券代码"),
            ),
        ),
        Dataset(
            "profile",
            None,
            (
                DatasetField("calc_time", "calcTime", "—", "计算时间"),
                DatasetField("code", "srcSecurityCode", "—", "带市场前缀的证券代码"),
                DatasetField("fan_count", "uidCount", "户", "粉丝数"),
                DatasetField("new_fan_ratio_pct", "newUidRate", "%", "新晋粉丝占比"),
                DatasetField(
                    "new_fan_change_pct", "newUidChangeRank", "百分点", "新晋粉丝占比变化"
                ),
                DatasetField("loyal_fan_ratio_pct", "oldUidRate", "%", "铁杆粉丝占比"),
                DatasetField(
                    "loyal_fan_change_pct", "oldUidChangeRank", "百分点", "铁杆粉丝占比变化"
                ),
            ),
        ),
        Dataset(
            "realtime",
            None,
            (
                DatasetField("calc_time", "calcTime", "—", "计算时间"),
                DatasetField("rank", "rank", "名", "实时排名"),
            ),
        ),
        Dataset(
            "latest",
            None,
            (
                DatasetField("market_type", "marketType", "—", "市场类型"),
                DatasetField("market_all_count", "marketAllCount", "只", "全市场股票数"),
                DatasetField("calc_time", "calcTime", "—", "计算时间"),
                DatasetField("inner_code", "innerCode", "—", "内部代码"),
                DatasetField("code", "srcSecurityCode", "—", "带市场前缀的证券代码"),
                DatasetField("rank", "rank", "名", "当前排名"),
                DatasetField("rank_change", "rankChange", "名", "排名变化"),
                DatasetField("history_rank_change", "hisRankChange", "名", "历史排名变化"),
                DatasetField(
                    "history_rank_change_rank", "hisRankChange_rank", "名", "历史排名变化名次"
                ),
                DatasetField("flag", "flag", "—", "上游标记"),
            ),
        ),
        Dataset(
            "relate",
            None,
            (
                DatasetField("calc_time", "calcTime", "—", "计算时间"),
                DatasetField("code", "srcSecurityCode", "—", "带市场前缀的证券代码"),
                DatasetField("related_code", "followSrcSecurityCode", "—", "相关股票代码"),
                DatasetField("related_rate_pct", "rate", "%", "相关度（不是涨跌幅）"),
            ),
        ),
        Dataset(
            "keyword",
            None,
            (
                DatasetField("calc_time", "calcTime", "—", "计算时间"),
                DatasetField("code", "srcSecurityCode", "—", "带市场前缀的证券代码"),
                DatasetField("concept_name", "conceptName", "—", "概念名称"),
                DatasetField("concept_id", "conceptId", "—", "概念代码"),
                DatasetField("hit_count", "hitCount", "次", "热度/命中次数"),
            ),
        ),
    ),
    "stock_news_em": (
        Dataset(
            "breakfast",
            None,
            (
                DatasetField("code", "code", "—", "资讯代码"),
                DatasetField("published_at", "showTime", "—", "发布时间"),
                DatasetField("title", "title", "—", "标题（已清理高亮标签）"),
                DatasetField("summary", "summary", "—", "摘要（已清理高亮标签）"),
                DatasetField("media_name", "mediaName", "—", "媒体名称"),
                DatasetField("url", "url", "—", "原文链接"),
            ),
        ),
        Dataset(
            "global",
            None,
            (
                DatasetField("code", "code", "—", "资讯代码"),
                DatasetField("published_at", "showTime", "—", "发布时间"),
                DatasetField("title", "title", "—", "标题"),
                DatasetField("summary", "summary", "—", "摘要"),
                DatasetField("stock_list", "stockList", "—", "关联证券，逗号分隔"),
            ),
        ),
        Dataset(
            "stock",
            None,
            (
                DatasetField("code", "code", "—", "资讯代码"),
                DatasetField("published_at", "date", "—", "发布时间"),
                DatasetField("title", "title", "—", "标题（已清理高亮标签）"),
                DatasetField("content", "content", "—", "正文（已清理高亮标签）"),
                DatasetField("media_name", "mediaName", "—", "媒体名称"),
                DatasetField("url", "url", "—", "原文链接"),
            ),
        ),
    ),
    "stock_analyst_em": (
        Dataset(
            "rank",
            None,
            (
                DatasetField("analyst_id", "ANALYST_CODE", "—", "分析师 ID"),
                DatasetField("analyst_name", "ANALYST_NAME", "—", "分析师名称"),
                DatasetField("update_date", "TRADE_DATE", "—", "更新日期"),
                DatasetField("year", "YEAR", "—", "年度"),
                DatasetField("org_name", "ORG_NAME", "—", "机构名称"),
                DatasetField("org_code", "ORG_CODE", "—", "机构代码"),
                DatasetField("index_value", "INDEX_VALUE", "—", "指数值"),
                DatasetField("year_yield", "YEAR_YIELD", "%", "年度收益率"),
                DatasetField("yield_3m", "YIELD_3", "%", "3 月收益率"),
                DatasetField("yield_6m", "YIELD_6", "%", "6 月收益率"),
                DatasetField("yield_12m", "YIELD_12", "%", "12 月收益率"),
                DatasetField("stock_count", "SECURITY_COUNT", "只", "跟踪证券数量"),
                DatasetField("latest_stock_name", "SECURITY_NAME_ABBR", "—", "最新跟踪证券"),
                DatasetField("secucode", "SECUCODE", "—", "证券代码"),
                DatasetField("latest_stock_code", "SECURITY_CODE", "—", "最新证券代码"),
                DatasetField("newest_stock_rating", "NEWEST_STOCK_RATING", "—", "最新评级"),
                DatasetField("industry_code", "INDUSTRY_CODE", "—", "行业代码"),
                DatasetField("industry_name", "INDUSTRY_NAME", "—", "行业名称"),
            ),
        ),
        Dataset(
            "latest",
            "RPT_RESEARCHER_NTCSTOCK",
            (
                DatasetField("rating_date", "RATING_DATE", "—", "评级日期"),
                DatasetField("trade_market_code", "TRADE_MARKET_CODE", "—", "交易市场代码"),
                DatasetField("analyst_id", "ANALYST_CODE", "—", "分析师 ID"),
                DatasetField("analyst_name", "ANALYST_NAME", "—", "分析师名称"),
                DatasetField("trade_date", "TRADE_DATE", "—", "交易日"),
                DatasetField("stock_code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("secucode", "SECUCODE", "—", "证券代码"),
                DatasetField("stock_name", "SECURITY_NAME_ABBR", "—", "股票名称"),
                DatasetField("change_date", "CHANGE_DATE", "—", "变更日期"),
                DatasetField("rating_name", "RATING_NAME", "—", "评级名称"),
                DatasetField(
                    "close_forward_adjprice", "CLOSE_FORWARD_ADJPRICE", "元", "成交价格（前复权）"
                ),
                DatasetField("new_price", "NEW_PRICE", "元", "最新价格"),
                DatasetField("current_change_pct", "CURRENT_CHANGE", "%", "阶段涨跌幅"),
            ),
        ),
        Dataset(
            "history",
            "RPT_RESEARCHER_HISTORYSTOCK",
            (
                DatasetField("trade_market_code", "TRADE_MARKET_CODE", "—", "交易市场代码"),
                DatasetField("analyst_id", "ANALYST_CODE", "—", "分析师 ID"),
                DatasetField("analyst_name", "ANALYST_NAME", "—", "分析师名称"),
                DatasetField("stock_code", "SECURITY_CODE", "—", "股票代码"),
                DatasetField("secucode", "SECUCODE", "—", "证券代码"),
                DatasetField("stock_name", "SECURITY_NAME_ABBR", "—", "股票名称"),
                DatasetField("change_date", "CHANGE_DATE", "—", "变更日期"),
                DatasetField("bfchange_date", "BFCHANGE_DATE", "—", "变更前日期"),
                DatasetField("rating_name", "RATING_NAME", "—", "评级名称"),
                DatasetField("reason", "REASON", "—", "变更原因"),
                DatasetField("change_rate", "CHANGE_RATE", "%", "变更涨跌幅"),
            ),
        ),
        Dataset(
            "index",
            "RPT_RESEARCHER_DETAILS",
            (
                DatasetField("analyst_id", "ANALYST_CODE", "—", "分析师 ID"),
                DatasetField("analyst_name", "ANALYST_NAME", "—", "分析师名称"),
                DatasetField("org_code", "ORG_CODE", "—", "机构代码"),
                DatasetField("org_name", "ORG_NAME", "—", "机构名称"),
                DatasetField("index_pvalue", "INDEX_PVALUE", "—", "指数基准值"),
                DatasetField("index_value", "INDEX_VALUE", "—", "指数值"),
                DatasetField("trade_date", "TRADE_DATE", "—", "交易日"),
                DatasetField("update_date", "UPDATE_DATE", "—", "更新日期"),
                DatasetField("index_hvalue", "INDEX_HVALUE", "—", "指数高值"),
                DatasetField("index_change", "INDEX_CHANGE", "—", "指数变化"),
                DatasetField("index_change_pct", "INDEX_CHANGE_RATE", "%", "指数涨跌幅"),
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

_INSTITUTION_DETAIL_OUTPUT_FIELDS = (
    *_INSTITUTION_DETAIL_FIELDS[:2],
    Column("latest_price", "CLOSE_PRICE"),
    Column("change_pct", "CHANGE_RATE"),
    *_INSTITUTION_DETAIL_FIELDS[2:],
)
_INSTITUTION_STATISTICS_OUTPUT_FIELDS = (
    *_INSTITUTION_STATISTICS_FIELDS[:2],
    Column("latest_price", "CLOSE_PRICE"),
    Column("change_pct", "CHANGE_RATE"),
    *_INSTITUTION_STATISTICS_FIELDS[2:],
)

_INSTITUTION_DETAIL_META = {
    "code": ("—", "证券代码"),
    "name": ("—", "证券简称"),
    "latest_price": ("元", "查询时点最新价"),
    "change_pct": ("%", "查询时点涨跌幅"),
    "institution": ("—", "调研机构"),
    "institution_type": ("—", "机构类型"),
    "investigators": ("—", "调研人员"),
    "reception_method": ("—", "接待方式"),
    "receptionist": ("—", "接待人员"),
    "venue": ("—", "接待地点"),
    "research_date": ("—", "调研日期"),
    "notice_date": ("—", "公告日期"),
}
_INSTITUTION_STATISTICS_META = {
    "code": ("—", "证券代码"),
    "name": ("—", "证券简称"),
    "latest_price": ("元", "查询时点最新价"),
    "change_pct": ("%", "查询时点涨跌幅"),
    "institution_count": ("家", "接待机构数量"),
    "reception_method": ("—", "接待方式"),
    "receptionist": ("—", "接待人员"),
    "venue": ("—", "接待地点"),
    "research_date": ("—", "接待日期"),
    "notice_date": ("—", "公告日期"),
}
_FUND_MARKET_META = {
    "code": ("—", "股票代码"),
    "name": ("—", "股票简称"),
    "fund_count": ("家", "持有基金家数"),
    "shares": ("股", "持股总数"),
    "market_value": ("元", "持股市值"),
    "change_type": ("—", "持股变化类别"),
    "shares_change": ("股", "持股变动数值"),
    "shares_change_pct": ("%", "持股变动比例"),
}
_FUND_DETAIL_META = {
    "code": ("—", "股票代码"),
    "name": ("—", "股票简称"),
    "shares": ("股", "持股数"),
    "market_value": ("元", "持股市值"),
    "total_shares_pct": ("%", "占总股本比例"),
    "float_shares_pct": ("%", "占流通股本比例"),
}
_FREE_ANALYSIS_META = {
    "rank": ("—", "序号"),
    "holder_name": ("—", "股东名称"),
    "holder_type": ("—", "股东类型"),
    "code": ("—", "股票代码"),
    "name": ("—", "股票简称"),
    "report_date": ("—", "报告期"),
    "shares": ("股", "期末持股数量"),
    "shares_change": ("股", "期末持股数量变化"),
    "shares_change_pct": ("%", "期末持股数量变化比例"),
    "change_type": ("—", "期末持股变动类别"),
    "market_value": ("元", "期末流通市值"),
    "notice_date": ("—", "公告日"),
    "change_after_10d": ("%", "公告日后 10 个交易日涨跌幅"),
    "change_after_30d": ("%", "公告日后 30 个交易日涨跌幅"),
    "change_after_60d": ("%", "公告日后 60 个交易日涨跌幅"),
}
_FREE_CHANGE_META = {
    "holder_name": ("—", "股东名称"),
    "holder_type": ("—", "股东类型"),
    "total_holdings": ("只", "期末持股总数"),
    "new_holdings": ("只", "期末持股新进数"),
    "increased_holdings": ("只", "期末持股增加数"),
    "unchanged_holdings": ("只", "期末持股不变数"),
    "reduced_holdings": ("只", "期末持股减少数"),
    "market_value": ("元", "流通市值统计"),
    "stocks": ("—", "持有个股文本"),
}
_FREE_STATISTICS_META = {
    "holder_name": ("—", "股东名称"),
    "holder_type": ("—", "股东类型"),
    "statistics_count": ("次", "统计次数"),
    "avg_change_10d": ("比例", "公告后 10 个交易日平均涨幅原始比例值；0.0345 对应 3.45%"),
    "max_change_10d": ("比例", "公告后 10 个交易日最大涨幅原始比例值；0.0345 对应 3.45%"),
    "min_change_10d": ("比例", "公告后 10 个交易日最小涨幅原始比例值；0.0345 对应 3.45%"),
    "avg_change_30d": ("比例", "公告后 30 个交易日平均涨幅原始比例值；0.0345 对应 3.45%"),
    "max_change_30d": ("比例", "公告后 30 个交易日最大涨幅原始比例值；0.0345 对应 3.45%"),
    "min_change_30d": ("比例", "公告后 30 个交易日最小涨幅原始比例值；0.0345 对应 3.45%"),
    "avg_change_60d": ("比例", "公告后 60 个交易日平均涨幅原始比例值；0.0345 对应 3.45%"),
    "max_change_60d": ("比例", "公告后 60 个交易日最大涨幅原始比例值；0.0345 对应 3.45%"),
    "min_change_60d": ("比例", "公告后 60 个交易日最小涨幅原始比例值；0.0345 对应 3.45%"),
    "stocks": ("—", "持有个股文本"),
}
_FREE_TEAMWORK_META = {
    "holder_name": ("—", "股东名称"),
    "holder_type": ("—", "股东类型"),
    "co_holder_name": ("—", "协同股东名称"),
    "co_holder_type": ("—", "协同股东类型"),
    "cooperation_count": ("次", "协同次数"),
    "stocks": ("—", "协同持仓证券、报告期列表文本"),
}
_MEETING_META = {
    "code": ("—", "股票代码"),
    "name": ("—", "股票简称"),
    "meeting_title": ("—", "股东大会名称"),
    "start_date": ("—", "召开开始日"),
    "equity_record_date": ("—", "股权登记日"),
    "onsite_record_date": ("—", "现场登记日"),
    "decision_notice_date": ("—", "决议公告日"),
    "notice_date": ("—", "公告日"),
    "web_start_date": ("—", "网络投票开始日"),
    "web_end_date": ("—", "网络投票结束日"),
    "serial_number": ("—", "股东大会序列号"),
    "proposal": ("—", "提案"),
}
_EXECUTIVE_CHANGE_META = {
    "code": ("—", "股票代码"),
    "name": ("—", "股票简称"),
    "price": ("元", "查询时点最新价"),
    "change_pct": ("%", "查询时点涨跌幅"),
    "holder_name": ("—", "股东名称"),
    "change_direction": ("—", "持股变动方向"),
    "shares_change_wan": ("万股", "持股变动数量"),
    "shares_change_total_pct": ("%", "占总股本比例"),
    "shares_change_float_pct": ("%", "占流通股比例"),
    "shares_after_wan": ("万股", "变动后持股总数"),
    "shares_after_total_pct": ("%", "变动后占总股本比例"),
    "float_shares_after_wan": ("万股", "变动后持流通股数"),
    "float_shares_after_pct": ("%", "变动后占流通股比例"),
    "change_start_date": ("—", "变动开始日"),
    "change_end_date": ("—", "变动截止日"),
    "notice_date": ("—", "公告日"),
}
_ACTION_IN_CONCERT_META = {
    "code": ("—", "股票代码"),
    "name": ("—", "股票简称"),
    "acting_in_concert": ("—", "一致行动人"),
    "holder_ranks": ("—", "股东排名"),
    "shares": ("股", "持股数量"),
    "holding_pct": ("%", "持股比例"),
    "shares_change_pct": ("%", "持股数量变动上游值"),
    "industry": ("—", "行业"),
    "notice_date": ("—", "公告日期"),
}
_MANAGEMENT_META = {
    "date": ("—", "变动日期"),
    "code": ("—", "股票代码"),
    "name": ("—", "股票简称"),
    "person": ("—", "变动人"),
    "shares_change": ("股", "变动股数"),
    "average_price": ("元/股", "成交均价"),
    "amount": ("元", "变动金额"),
    "reason": ("—", "变动原因"),
    "change_pct": ("%", "变动比例"),
    "shares_after": ("股", "变动后持股数"),
    "share_type": ("—", "持股种类"),
    "executive_name": ("—", "董监高人员姓名"),
    "position": ("—", "职务"),
    "relationship": ("—", "变动人与董监高的关系"),
    "shares_before": ("股", "开始时持有"),
    "shares_end": ("股", "结束后持有"),
}

DATASETS.update(
    {
        "institution_research_em": (
            Dataset(
                "detail",
                "RPT_ORG_SURVEY",
                _reviewed_fields(_INSTITUTION_DETAIL_OUTPUT_FIELDS, _INSTITUTION_DETAIL_META),
            ),
            Dataset(
                "statistics",
                "RPT_ORG_SURVEYNEW",
                _reviewed_fields(
                    _INSTITUTION_STATISTICS_OUTPUT_FIELDS, _INSTITUTION_STATISTICS_META
                ),
            ),
        ),
        "fund_holdings_em": (
            Dataset(
                "market",
                "dataapi/zlsj/list",
                _reviewed_fields(_FUND_INDEX_FUND_FLOW_FIELDS, _FUND_MARKET_META),
            ),
            Dataset(
                "fund_detail",
                "RPT_MAINDATA_MAIN_POSITIONDETAILS",
                _reviewed_fields(_FUND_DETAIL_HOLDING_FIELDS, _FUND_DETAIL_META),
            ),
        ),
        "shareholder_behavior_em": (
            Dataset(
                "free_analysis",
                "RPT_CUSTOM_F10_EH_FREEHOLDERS_JOIN_FREEHOLDER_SHAREANALYSIS",
                _reviewed_fields(_FREE_ANALYSIS_FIELDS, _FREE_ANALYSIS_META),
            ),
            Dataset(
                "free_change",
                "RPT_FREEHOLDERS_BASIC_INFO",
                _reviewed_fields(_FREE_CHANGE_FIELDS, _FREE_CHANGE_META),
            ),
            Dataset(
                "free_statistics",
                "RPT_COOPFREEHOLDERS_ANALYSIS",
                _reviewed_fields(_FREE_STATISTICS_FIELDS, _FREE_STATISTICS_META),
            ),
            Dataset(
                "free_teamwork",
                "RPT_COOPFREEHOLDER",
                _reviewed_fields(_FREE_TEAMWORK_FIELDS, _FREE_TEAMWORK_META),
            ),
            Dataset(
                "meeting",
                "RPT_GENERALMEETING_DETAIL",
                _reviewed_fields(_MEETING_FIELDS, _MEETING_META),
            ),
            Dataset(
                "executive_change",
                "RPT_SHARE_HOLDER_INCREASE",
                _reviewed_fields(_EXECUTIVE_CHANGE_FIELDS, _EXECUTIVE_CHANGE_META),
            ),
            Dataset(
                "action_in_concert",
                "RPTA_WEB_YZXDRINDEX",
                _reviewed_fields(_ACTION_IN_CONCERT_FIELDS, _ACTION_IN_CONCERT_META),
            ),
            Dataset(
                "management_detail",
                "RPT_EXECUTIVE_HOLD_DETAILS",
                _reviewed_fields(_MANAGEMENT_FIELDS, _MANAGEMENT_META),
            ),
            Dataset(
                "management_person",
                "RPT_EXECUTIVE_HOLD_DETAILS",
                _reviewed_fields(_MANAGEMENT_FIELDS, _MANAGEMENT_META),
            ),
        ),
    }
)


_F10_TEXT_FIELDS = frozenset({"LISTING_STATE", "OPINION_TYPE", "OSOPINION_TYPE", "OSOOPINION_TYPE"})


def _f10_unit(field: str) -> str:
    if field.endswith(("_YOY", "_RATIO", "_QOQ")):
        return "%"
    if field in _F10_IDENTITY_FIELDS or field in _F10_TEXT_FIELDS:
        return "—"
    return "元"


def _f10_dataset(name: str, report: str, fieldset: str) -> Dataset:
    """完整三表的一个 dataset：字段名沿用上游列名，保留顺序与完整科目。"""
    return Dataset(
        name,
        report,
        tuple(
            DatasetField(field, field, _f10_unit(field), _F10_LABELS[field])
            for field in _F10_TABLE_FIELDS[fieldset]
        ),
    )


DATASETS.update(
    {
        "stock_balance_sheet_em": (
            _f10_dataset("report", "RPT_F10_FINANCE_{G/B/S/I}BALANCE", "balance"),
            _f10_dataset("yearly", "RPT_F10_FINANCE_{G/B/S/I}BALANCE", "balance"),
        ),
        "stock_income_statement_em": (
            _f10_dataset("report", "RPT_F10_FINANCE_{G/B/S/I}INCOME", "income"),
            _f10_dataset("yearly", "RPT_F10_FINANCE_{G/B/S/I}INCOME", "income"),
            _f10_dataset("quarterly", "RPT_F10_FINANCE_{G/B/S/I}INCOMEQC", "income_quarterly"),
        ),
        "stock_cash_flow_statement_em": (
            _f10_dataset("report", "RPT_F10_FINANCE_{G/B/S/I}CASHFLOW", "cashflow"),
            _f10_dataset("yearly", "RPT_F10_FINANCE_{G/B/S/I}CASHFLOW", "cashflow"),
            _f10_dataset("quarterly", "xjllbAjaxNew", "cashflow_quarterly"),
        ),
    }
)


DATASETS.update(
    {
        "stock_issuance_em": (
            Dataset(
                "apply",
                "RPTA_APP_IPOAPPLY",
                _reviewed_fields(
                    APPLY_DOC_FIELDS,
                    {
                        "code": ("—", "股票代码"),
                        "name": ("—", "股票简称"),
                        "market": ("—", "由代码前缀推断的市场"),
                        "apply_code": ("—", "申购代码"),
                        "apply_date": ("—", "申购日期"),
                        "result_date": ("—", "发行结果公告日（北交所；沪深为空）"),
                        "ballot_num_date": ("—", "中签号公布日"),
                        "ballot_pay_date": ("—", "中签缴款日期"),
                        "listing_date": ("—", "上市日期"),
                        "issue_price": ("元", "发行价"),
                        "issue_shares": ("股", "发行总数"),
                        "online_issue_shares": ("股", "网上发行数量"),
                        "online_apply_upper": ("股", "网上申购上限"),
                        "top_apply_market_cap": ("元", "顶格申购需配市值（沪深）"),
                        "latest_price": ("元", "最新价"),
                        "close_price": ("元", "收盘价"),
                        "issue_pe": ("倍", "发行市盈率"),
                        "industry_pe": ("倍", "行业市盈率"),
                        "online_lottery_rate": ("%", "网上中签率"),
                        "online_valid_shares": (
                            "股",
                            "网上有效申购股数（沪深为万股、北交所行为股，统一换算为股）",
                        ),
                        "online_valid_accounts": ("户", "网上有效申购户数"),
                        "online_oversubscribe": ("倍", "网上超额认购倍数"),
                        "offline_lottery_rate": ("%", "网下配售中签率（沪深）"),
                        "offline_valid_shares": ("股", "网下有效申购股数（沪深）"),
                        "offline_valid_accounts": ("户", "网下有效申购户数（沪深）"),
                        "offline_oversubscribe": ("倍", "网下配售认购倍数（沪深）"),
                        "inquiry_multiple": ("倍", "询价累计报价倍数"),
                        "offline_quote_count": ("家", "配售对象报价家数（沪深）"),
                        "first_day_open_premium_pct": ("%", "首日开盘溢价"),
                        "first_day_close_change_pct": ("%", "上市首日收盘涨跌幅"),
                        "first_day_high_change_pct": ("%", "首日最高涨幅（沪深）"),
                        "first_day_average_price": ("元", "首日成交均价"),
                        "profit_per_lot": (
                            "元",
                            "每中一签获利（沪深，首日均价与发行价之差 × 500）",
                        ),
                        "apply_fund_upper": ("元", "顶格申购所需资金（北交所）"),
                        "apply_fund_100": ("元", "稳获百股所需资金（北交所）"),
                        "profit_per_100_shares": (
                            "元",
                            "每百股获利（北交所，首日均价与发行价之差 × 100）",
                        ),
                        "annualized_return_pct": ("%", "约合年化收益（北交所）"),
                        "apply_fund": ("元", "参与申购资金（北交所）"),
                        "apply_account_count": ("户", "参与申购人数（北交所）"),
                        "fund_lock_days": ("天", "资金占用天数（北交所）"),
                        "turnover_rate": ("%", "换手率"),
                        "ipo_yield": ("%", "打新收益率（沪深）"),
                        "info_code": ("—", "招股说明书信息代码"),
                        "org_code": ("—", "机构代码"),
                        "raise_funds": ("元", "募集资金，上游亿元换算为元"),
                        "ballot_num": ("—", "中签号"),
                        "online_apply_lower": ("股", "网上申购下限"),
                        "recommend_org": ("—", "保荐机构"),
                        "industry_name": ("—", "所属行业"),
                        "industry_code": ("—", "行业代码"),
                        "open_price": ("元", "上市首日开盘价"),
                        "amplitude": ("%", "上市首日振幅"),
                    },
                ),
            ),
            Dataset(
                "declare",
                "RPT_IPO_DECORGNEWEST",
                _reviewed_fields(
                    DECLARE_FIELDS,
                    {
                        "code": ("—", "证券代码"),
                        "declare_org": ("—", "申报企业"),
                        "state": ("—", "审核状态"),
                        "market": ("—", "拟上市地点"),
                        "reg_address": ("—", "注册地"),
                        "recommend_org": ("—", "保荐机构"),
                        "law_firm": ("—", "律师事务所"),
                        "account_firm": ("—", "会计师事务所"),
                        "end_date": ("—", "更新日期"),
                        "info_code": ("—", "招股说明书信息代码"),
                        "org_code": ("—", "机构代码"),
                        "is_register": ("—", "是否注册制上游编码"),
                    },
                ),
            ),
            Dataset(
                "review",
                "RPT_IPO_REVIEW",
                _reviewed_fields(
                    REVIEW_FIELDS,
                    {
                        "code": ("—", "证券代码"),
                        "name": ("—", "证券简称"),
                        "market": ("—", "审核市场"),
                        "review_date": ("—", "上会日期"),
                        "review_state": ("—", "审核状态"),
                        "review_member": ("—", "参会委员"),
                        "notice_date": ("—", "公告日期"),
                        "listing_date": ("—", "上市日期，未上市可空"),
                        "issue_shares": ("股", "发行数量"),
                        "finance_amount": ("元", "拟融资额（北交所上游为万元，已换算为元）"),
                        "par_value": ("元", "每股面值"),
                        "shares_before": ("股", "发行前总股本"),
                        "total_shares_after": ("股", "发行后总股本"),
                        "issue_ratio_after": ("%", "发行后发行比例，上游比例×100"),
                        "lead_underwriter": ("—", "主承销商"),
                        "underwrite_way": ("—", "承销方式"),
                        "info_code": ("—", "招股说明书信息代码"),
                        "org_code": ("—", "机构代码"),
                    },
                ),
            ),
            Dataset(
                "tutor",
                "RPT_IPO_TUTRECORD",
                _reviewed_fields(
                    TUTOR_FIELDS,
                    {
                        "tutor_object": ("—", "辅导对象"),
                        "org_code": ("—", "辅导对象机构代码"),
                        "tutor_org_code": ("—", "辅导机构代码"),
                        "tutor_org": ("—", "辅导机构"),
                        "process_state": ("—", "辅导备案状态"),
                        "dispatch_org": ("—", "派出机构"),
                        "report_type": ("—", "报告类型"),
                        "report_title": ("—", "报告标题"),
                        "record_date": ("—", "备案日期"),
                    },
                ),
            ),
            Dataset(
                "register",
                "RPT_IPO_INFOALLNEW",
                _reviewed_fields(
                    REGISTER_FIELDS,
                    {
                        "code": ("—", "证券代码"),
                        "declare_org": ("—", "申报企业"),
                        "state": ("—", "最新审核状态"),
                        "market": ("—", "拟上市地点"),
                        "reg_address": ("—", "注册地"),
                        "industry": ("—", "所属行业"),
                        "accept_date": ("—", "受理日期"),
                        "update_date": ("—", "更新日期"),
                        "recommend_org": ("—", "保荐机构"),
                        "law_firm": ("—", "律师事务所"),
                        "account_firm": ("—", "会计师事务所"),
                        "is_registration": ("—", "是否注册制上游编码"),
                        "info_code": ("—", "招股说明书信息代码"),
                        "org_code": ("—", "机构代码"),
                    },
                ),
            ),
            Dataset(
                "qualified",
                "RPT_KCB_IPO",
                _reviewed_fields(
                    QUALIFIED_FIELDS,
                    {
                        "org_name": ("—", "企业名称"),
                        "code": ("—", "证券代码"),
                        "name": ("—", "证券简称"),
                        "org_type": ("—", "企业类型"),
                        "business_scope": ("—", "经营范围"),
                        "year_1y": ("—", "最近年度"),
                        "operate_income_1y": ("元", "最近一年营业收入"),
                        "net_profit_1y": ("元", "最近一年净利润"),
                        "accum_net_profit_2y": ("元", "最近两年累计净利润"),
                        "accum_operate_income_3y": ("元", "最近三年累计营业收入"),
                        "accum_research_3y": ("元", "最近三年累计研发投入"),
                        "research_ratio_3y": ("%", "最近三年研发投入占比"),
                        "accum_cashflow_3y": ("元", "最近三年累计经营现金流"),
                        "total_market_cap": ("元", "总市值"),
                        "listing_date": ("—", "挂牌日期"),
                        "review_date": ("—", "审核日期"),
                        "review_result": ("—", "审核结果"),
                        "found_date": ("—", "成立日期"),
                        "legal_person": ("—", "法定代表人"),
                        "chairman": ("—", "董事长"),
                        "area": ("—", "地区代码"),
                        "listing_state": ("—", "挂牌状态上游编码"),
                        "is_margin_target": ("—", "是否两融标的上游编码"),
                    },
                ),
            ),
            Dataset(
                "allotment",
                "RPT_IPO_ALLOTMENT",
                _reviewed_fields(
                    ALLOTMENT_FIELDS,
                    {
                        "code": ("—", "股票代码"),
                        "name": ("—", "股票简称"),
                        "allotment_code": ("—", "配股代码"),
                        "allotment_name": ("—", "配股简称"),
                        "allotment_ratio": ("股/10股", "每 10 股配股数"),
                        "issue_price": ("元", "配股价"),
                        "total_shares_before": ("股", "配股前总股本"),
                        "issue_shares": ("股", "配股数量"),
                        "total_shares_after": ("股", "配股后总股本"),
                        "equity_record_date": ("—", "股权登记日"),
                        "pay_start_date": ("—", "缴款起始日"),
                        "pay_end_date": ("—", "缴款截止日"),
                        "listing_date": ("—", "上市日期"),
                        "ex_dividend_date": ("—", "除权日"),
                        "raise_funds": ("元", "募集资金"),
                        "net_raise_funds": ("元", "募集净额"),
                        "underwrite_way": ("—", "承销方式"),
                        "first_notice_date": ("—", "首次公告日"),
                        "change_pct": ("%", "最新价相对配股价涨跌幅"),
                        "org_code": ("—", "机构代码"),
                    },
                ),
            ),
            Dataset(
                "seasoned_issue",
                "RPT_SEO_DETAIL",
                _reviewed_fields(
                    SEASONED_ISSUE_FIELDS,
                    {
                        "code": ("—", "股票代码"),
                        "name": ("—", "股票简称"),
                        "market": ("—", "上市市场"),
                        "issue_shares": ("股", "发行数量"),
                        "issue_way": ("—", "发行方式"),
                        "issue_price": ("元", "发行价"),
                        "placing_ratio": ("—", "配售比例上游原值"),
                        "shares_before": ("股", "发行前总股本"),
                        "shares_after": ("股", "发行后总股本"),
                        "seo_type": ("—", "增发类型上游编码"),
                        "raise_funds": ("元", "募集资金"),
                        "net_raise_funds": ("元", "募集净额"),
                        "issue_object": ("—", "发行对象"),
                        "issue_listing_date": ("—", "发行上市日"),
                        "equity_record_date": ("—", "股权登记日"),
                        "online_issue_shares": ("股", "网上发行数量"),
                        "offline_placing_shares": ("股", "网下配售数量"),
                        "frozen_capital": ("元", "冻结资金"),
                        "online_lottery_rate": ("%", "网上中签率"),
                        "bvps_before": ("元", "发行前每股净资产"),
                        "bvps_after": ("元", "发行后每股净资产"),
                        "price_principle": ("—", "定价原则"),
                        "ballot_num": ("—", "中签号码"),
                        "lead_underwriter": ("—", "主承销商"),
                        "issue_date": ("—", "发行日期"),
                        "lockin_period": ("—", "锁定期限文本，如 1年 / 3年"),
                    },
                ),
            ),
        ),
        "stock_company_event_em": (
            Dataset(
                "calendar",
                "RPT_ORGOP_ALL",
                _reviewed_fields(
                    CALENDAR_FIELDS,
                    {
                        "trade_date": ("—", "交易日"),
                        "code": ("—", "股票代码"),
                        "name": ("—", "股票简称"),
                        "event_type": ("—", "事件类型"),
                        "event_code": ("—", "事件代码"),
                        "content": ("—", "事件内容"),
                    },
                ),
            ),
            Dataset(
                "major_contract",
                "RPTA_WEB_ZDHT_LIST",
                _reviewed_fields(
                    CONTRACT_FIELDS,
                    {
                        "code": ("—", "股票代码"),
                        "name": ("—", "股票简称"),
                        "contract_name": ("—", "合同名称"),
                        "contract_type": ("—", "合同类型"),
                        "counterparty": ("—", "合同对方"),
                        "counterparty_relation": ("—", "对方关联关系"),
                        "signatory": ("—", "签署方"),
                        "signatory_relation": ("—", "签署方关联关系"),
                        "amount": ("元", "合同金额"),
                        "year": ("—", "年份"),
                        "sign_date": ("—", "签署日期，可空"),
                        "notice_date": ("—", "公告日期"),
                        "update_date": ("—", "更新日期"),
                        "content": ("—", "合同内容"),
                        "effect": ("—", "合同影响"),
                        "is_abolished": ("—", "是否废止上游原值"),
                        "remark": ("—", "备注"),
                        "recent_1d_change_pct": ("%", "公告后 1 日涨跌幅"),
                        "recent_20d_change_pct": ("%", "公告后 20 日涨跌幅"),
                        "last_year_revenue": ("元", "最近一年营业收入"),
                        "operating_revenue": ("元", "营业收入"),
                        "amount_to_revenue_pct": ("%", "合同金额占最近一年营收比例"),
                    },
                ),
            ),
            Dataset(
                "broker_monthly",
                "RPT_PERFORMANCE",
                _reviewed_fields(
                    BROKER_MONTHLY_FIELDS,
                    {
                        "code": ("—", "股票代码"),
                        "name": ("—", "券商简称"),
                        "end_date": ("—", "统计月份末"),
                        "net_profit": ("万元", "当月净利润"),
                        "net_profit_yoy": ("%", "净利润同比"),
                        "net_profit_qoq": ("%", "净利润环比"),
                        "accum_net_profit": ("万元", "累计净利润"),
                        "accum_net_profit_yoy": ("%", "累计净利润同比"),
                        "operating_income": ("万元", "当月营业收入"),
                        "operating_income_yoy": ("%", "营业收入同比"),
                        "operating_income_qoq": ("%", "营业收入环比"),
                        "accum_operating_income": ("万元", "累计营业收入"),
                        "accum_operating_income_yoy": ("%", "累计营业收入同比"),
                        "net_assets": ("万元", "净资产"),
                        "net_assets_yoy": ("%", "净资产同比"),
                    },
                ),
            ),
        ),
    }
)


DATASETS.update(
    {
        "stock_goodwill_em": (
            Dataset(
                "detail",
                "RPT_GOODWILL_STOCKDETAILS",
                _reviewed_fields(
                    DETAIL_FIELDS,
                    {
                        "code": ("—", "股票代码"),
                        "name": ("—", "股票简称"),
                        "market": ("—", "板块代码"),
                        "org_code": ("—", "机构代码"),
                        "listing_date": ("—", "上市日期"),
                        "industry": ("—", "所属行业"),
                        "industry_code": ("—", "行业代码"),
                        "report_date": ("—", "报告期"),
                        "notice_date": ("—", "公告日期"),
                        "goodwill": ("元", "商誉"),
                        "previous_goodwill": ("元", "上期商誉"),
                        "goodwill_change": ("元", "商誉变动"),
                        "net_assets": ("元", "净资产"),
                        "goodwill_ratio": ("%", "商誉占净资产比例，上游比例×100"),
                        "net_profit": ("元", "归母净利润"),
                        "net_profit_change_pct": ("%", "净利润变动比例，上游比例×100"),
                        "net_profit_yoy_pct": ("%", "净利润同比，上游比例×100"),
                    },
                ),
            ),
            Dataset(
                "industry",
                "RPT_GOODWILL_INDUSTATISTICS",
                _reviewed_fields(
                    INDUSTRY_FIELDS,
                    {
                        "report_date": ("—", "报告期"),
                        "industry_name": ("—", "行业名称"),
                        "industry_code": ("—", "行业代码"),
                        "company_count": ("家", "公司数"),
                        "goodwill": ("元", "商誉"),
                        "goodwill_change": ("元", "商誉变动"),
                        "net_assets": ("元", "净资产"),
                        "goodwill_ratio": ("%", "商誉占净资产比例"),
                        "net_profit": ("元", "归母净利润"),
                        "net_profit_change_pct": ("%", "净利润变动比例"),
                    },
                ),
            ),
            Dataset(
                "market",
                "RPT_GOODWILL_MARKETSTATISTICS",
                _reviewed_fields(
                    MARKET_FIELDS,
                    {
                        "market": ("—", "板块，all 表示全市场"),
                        "report_date": ("—", "报告期"),
                        "goodwill": ("元", "商誉"),
                        "goodwill_change": ("元", "商誉变动"),
                        "net_assets": ("元", "净资产"),
                        "goodwill_ratio": ("%", "商誉占净资产比例"),
                        "net_assets_change_pct": ("%", "净资产变动比例"),
                        "net_profit": ("元", "归母净利润"),
                        "net_profit_change_pct": ("%", "净利润变动比例"),
                        "goodwill_state": ("—", "商誉状态上游编码"),
                        "impairment_state": ("—", "减值状态上游编码"),
                    },
                ),
            ),
            Dataset(
                "forecast",
                "RPT_GOODWILL_STOCKPREDICT",
                _reviewed_fields(
                    FORECAST_FIELDS,
                    {
                        "code": ("—", "股票代码"),
                        "name": ("—", "股票简称"),
                        "org_code": ("—", "机构代码"),
                        "market": ("—", "板块代码"),
                        "industry": ("—", "所属行业"),
                        "industry_code": ("—", "行业代码"),
                        "notice_date": ("—", "公告日期"),
                        "report_date": ("—", "报告期"),
                        "predict_period": ("—", "预测期间上游编码"),
                        "forecast_report_date": ("—", "预测基准报告期"),
                        "newest_report_date": ("—", "最新报告期"),
                        "predict_net_profit_lower": ("元", "预测净利润下限"),
                        "predict_net_profit_upper": ("元", "预测净利润上限"),
                        "change_upper_pct": ("%", "变动上限"),
                        "change_lower_pct": ("%", "变动下限"),
                        "forecast_summary": ("—", "业绩预告摘要"),
                        "forecast_reason": ("—", "业绩预告原因"),
                        "forecast_type": ("—", "预告类型"),
                        "same_period_report_date": ("—", "上年同期报告期"),
                        "same_period_net_profit": ("元", "上年同期净利润"),
                        "net_profit": ("元", "净利润"),
                        "goodwill": ("元", "商誉"),
                        "newest_goodwill": ("元", "最新商誉"),
                    },
                ),
            ),
        ),
        "stock_peer_comparison_em": (
            Dataset(
                "dupont",
                "RPT_PCF10_INDUSTRY_DBFX",
                _reviewed_fields(
                    DUPONT_FIELDS,
                    {
                        "target_secucode": ("—", "目标证券代码"),
                        "target_code": ("—", "目标代码"),
                        "peer_code": ("—", "对比代码，含行业平均/中值"),
                        "peer_name": ("—", "对比名称"),
                        "roe_l3": ("%", "两年前 ROE"),
                        "roe_l2": ("%", "上一年 ROE"),
                        "roe_l1": ("%", "最近一年 ROE"),
                        "roe_avg": ("%", "三年平均 ROE"),
                        "net_margin_l3": ("%", "两年前净利率"),
                        "net_margin_l2": ("%", "上一年净利率"),
                        "net_margin_l1": ("%", "最近一年净利率"),
                        "net_margin_avg": ("%", "三年平均净利率"),
                        "asset_turnover_l3": ("%", "两年前总资产周转率"),
                        "asset_turnover_l2": ("%", "上一年总资产周转率"),
                        "asset_turnover_l1": ("%", "最近一年总资产周转率"),
                        "asset_turnover_avg": ("%", "三年平均总资产周转率"),
                        "equity_multiplier_l3": ("%", "两年前权益乘数"),
                        "equity_multiplier_l2": ("%", "上一年权益乘数"),
                        "equity_multiplier_l1": ("%", "最近一年权益乘数"),
                        "equity_multiplier_avg": ("%", "三年平均权益乘数"),
                        "ranking": ("名", "同行排名；行业平均/中值为空"),
                        "report_date": ("—", "报告期"),
                        "peer_count": ("家", "同行数量"),
                    },
                ),
            ),
            Dataset(
                "growth",
                "RPT_PCF10_INDUSTRY_GROWTH",
                _reviewed_fields(
                    GROWTH_FIELDS,
                    {
                        "target_secucode": ("—", "目标证券代码"),
                        "target_code": ("—", "目标代码"),
                        "peer_code": ("—", "对比代码，含行业平均/中值"),
                        "peer_name": ("—", "对比名称"),
                        "revenue_yoy": ("%", "营收同比"),
                        "eps_yoy": ("%", "每股收益同比"),
                        "net_profit_yoy": ("%", "净利润同比"),
                        "net_profit_3y": ("%", "净利润三年复合增速"),
                        "revenue_3y": ("%", "营收三年复合增速"),
                        "eps_3y": ("%", "每股收益三年复合增速"),
                        "revenue_ttm": ("%", "营收 TTM 增速"),
                        "eps_ttm": ("%", "每股收益 TTM 增速"),
                        "net_profit_ttm": ("%", "净利润 TTM 增速"),
                        "eps_forecast_1y": ("%", "每股收益预测 1 年"),
                        "eps_forecast_2y": ("%", "每股收益预测 2 年"),
                        "eps_forecast_3y": ("%", "每股收益预测 3 年"),
                        "net_profit_forecast_1y": ("%", "净利润预测 1 年"),
                        "net_profit_forecast_2y": ("%", "净利润预测 2 年"),
                        "net_profit_forecast_3y": ("%", "净利润预测 3 年"),
                        "revenue_forecast_1y": ("%", "营收预测 1 年"),
                        "revenue_forecast_2y": ("%", "营收预测 2 年"),
                        "revenue_forecast_3y": ("%", "营收预测 3 年"),
                        "ranking": ("名", "排名"),
                        "report_date": ("—", "报告期"),
                        "peer_count": ("家", "同行数量"),
                    },
                ),
            ),
            Dataset(
                "scale",
                "RPT_PCF10_INDUSTRY_MARKET",
                _reviewed_fields(
                    SCALE_FIELDS,
                    {
                        "target_secucode": ("—", "目标证券代码"),
                        "target_code": ("—", "目标代码"),
                        "target_name": ("—", "目标名称"),
                        "peer_secucode": ("—", "对比证券代码"),
                        "peer_code": ("—", "对比代码，含行业平均"),
                        "peer_name": ("—", "对比名称"),
                        "total_market_cap": ("元", "总市值"),
                        "free_market_cap": ("元", "流通市值，上游亿元换算为元"),
                        "operating_income": ("元", "营业收入"),
                        "net_profit": ("元", "净利润"),
                        "report_type": ("—", "报告期名称，如 2026年三季报"),
                        "total_market_cap_rank": ("名", "总市值排名"),
                        "free_market_cap_rank": ("名", "流通市值排名"),
                        "operating_income_rank": ("名", "营收排名"),
                        "net_profit_rank": ("名", "净利润排名"),
                    },
                ),
            ),
            Dataset(
                "valuation",
                "RPT_PCF10_INDUSTRY_CVALUE",
                _reviewed_fields(
                    VALUATION_FIELDS,
                    {
                        "target_secucode": ("—", "目标证券代码"),
                        "target_code": ("—", "目标代码"),
                        "peer_code": ("—", "对比代码，含行业平均/中值"),
                        "peer_name": ("—", "对比名称"),
                        "pe": ("倍", "PE（最近一个完整年度）"),
                        "pe_ttm": ("倍", "PE TTM"),
                        "pe_1y": ("倍", "预测第 1 年 PE"),
                        "pe_2y": ("倍", "预测第 2 年 PE"),
                        "pe_3y": ("倍", "预测第 3 年 PE"),
                        "ps": ("倍", "PS（最近一个完整年度）"),
                        "ps_ttm": ("倍", "PS TTM"),
                        "ps_1y": ("倍", "预测第 1 年 PS"),
                        "ps_2y": ("倍", "预测第 2 年 PS"),
                        "ps_3y": ("倍", "预测第 3 年 PS"),
                        "pb": ("倍", "PB（最近一个完整年度）"),
                        "pb_mrq": ("倍", "PB 最新报告期"),
                        "pce_ttm": ("倍", "市现率① TTM（PCE）"),
                        "pce": ("倍", "市现率①（PCE）"),
                        "pcf_ttm": ("倍", "市现率② TTM（PCF）"),
                        "pcf": ("倍", "市现率②（PCF）"),
                        "ev_ebitda": ("倍", "EV/EBITDA（企业价值倍数）"),
                        "peg": ("—", "PEG"),
                        "ranking": ("名", "同行排名；行业平均/中值为空"),
                        "report_date": ("—", "报告期"),
                        "peer_count": ("家", "同行数量"),
                    },
                ),
            ),
        ),
    }
)

DATASETS.update(
    {
        "hk_hot_rank_em": (
            Dataset(
                "rank",
                None,
                (
                    DatasetField("rank", "rk", "名", "当前港股人气排名"),
                    DatasetField("code", "sc", "—", "5 位港股代码（上游带 HK 前缀，已去除）"),
                    DatasetField("name", "f14", "—", "股票名称（榜单补充行情）"),
                    DatasetField("price", "f2", "港元", "最新价（榜单补充行情）"),
                    DatasetField("change_pct", "f3", "%", "涨跌幅"),
                    DatasetField("change_amount", "f2 × f3", "港元", "按最新价与涨跌幅换算"),
                ),
            ),
            Dataset(
                "history",
                None,
                (
                    DatasetField("calc_date", "calcTime", "—", "计算日期"),
                    DatasetField("rank", "rank", "名", "当日排名"),
                    DatasetField("code", "srcSecurityCode", "—", "5 位港股代码（请求参数）"),
                ),
            ),
            Dataset(
                "realtime",
                None,
                (
                    DatasetField("calc_time", "calcTime", "—", "计算时间"),
                    DatasetField("rank", "rank", "名", "实时排名"),
                ),
            ),
            Dataset(
                "latest",
                None,
                (
                    DatasetField("market_type", "marketType", "—", "市场类型"),
                    DatasetField("market_all_count", "marketAllCount", "只", "全市场股票数"),
                    DatasetField("calc_time", "calcTime", "—", "计算时间"),
                    DatasetField("inner_code", "innerCode", "—", "内部代码"),
                    DatasetField("code", "srcSecurityCode", "—", "5 位港股代码"),
                    DatasetField("rank", "rank", "名", "当前排名"),
                    DatasetField("rank_change", "rankChange", "名", "排名变化"),
                    DatasetField("history_rank_change", "hisRankChange", "名", "历史排名变化"),
                    DatasetField(
                        "history_rank_change_rank", "hisRankChange_rank", "名", "历史排名变化名次"
                    ),
                    DatasetField("flag", "flag", "—", "上游标记"),
                ),
            ),
        ),
    }
)

DATASETS.update(
    {
        "hk_profile_em": (
            Dataset(
                "security",
                "RPT_HKF10_INFO_SECURITYINFO",
                (
                    DatasetField("secucode", "SECUCODE", "—", "证券代码（带 .HK 后缀）"),
                    DatasetField("code", "SECURITY_CODE", "—", "5 位证券代码"),
                    DatasetField("name", "SECURITY_NAME_ABBR", "—", "证券简称"),
                    DatasetField(
                        "security_type", "SECURITY_TYPE", "—", "证券类型（如 H 股 / 非 H 股）"
                    ),
                    DatasetField("listing_date", "LISTING_DATE", "—", "上市日期"),
                    DatasetField("isin_code", "ISIN_CODE", "—", "ISIN（国际证券识别编码）"),
                    DatasetField("board", "BOARD", "—", "板块"),
                    DatasetField("trade_unit", "TRADE_UNIT", "股", "每手股数"),
                    DatasetField("trade_market", "TRADE_MARKET", "—", "交易所"),
                    DatasetField("sh_connect", "GANGGUTONGBIAODISHEN", "—", "是否沪港通标的"),
                    DatasetField("sz_connect", "GANGGUTONGBIAODIHU", "—", "是否深港通标的"),
                    DatasetField("par_value", "PAR_VALUE", "—", "每股面值（带币种字符串原值）"),
                    DatasetField("issue_price", "ISSUE_PRICE", "—", "发行价（上游未标注币种）"),
                    DatasetField("issue_num", "ISSUE_NUM", "股", "发行量"),
                    DatasetField("year_settle_day", "YEAR_SETTLE_DAY", "—", "年结日（MM-DD）"),
                ),
            ),
            Dataset(
                "company",
                "RPT_HKF10_INFO_ORGPROFILE",
                (
                    DatasetField("secucode", "SECUCODE", "—", "证券代码（带 .HK 后缀）"),
                    DatasetField("code", "SECURITY_CODE", "—", "5 位证券代码"),
                    DatasetField("org_name", "ORG_NAME", "—", "公司名称"),
                    DatasetField("org_en_abbr", "ORG_EN_ABBR", "—", "英文名称"),
                    DatasetField("belong_industry", "BELONG_INDUSTRY", "—", "所属行业"),
                    DatasetField("found_date", "FOUND_DATE", "—", "公司成立日期"),
                    DatasetField("chairman", "CHAIRMAN", "—", "董事长"),
                    DatasetField("secretary", "SECRETARY", "—", "公司秘书"),
                    DatasetField("account_firm", "ACCOUNT_FIRM", "—", "核数师"),
                    DatasetField("reg_address", "REG_ADDRESS", "—", "注册地址"),
                    DatasetField("address", "ADDRESS", "—", "办公地址"),
                    DatasetField("year_settle_day", "YEAR_SETTLE_DAY", "—", "年结日（MM-DD）"),
                    DatasetField("emp_num", "EMP_NUM", "人", "员工人数"),
                    DatasetField("org_tel", "ORG_TEL", "—", "联系电话"),
                    DatasetField("org_fax", "ORG_FAX", "—", "传真"),
                    DatasetField("org_email", "ORG_EMAIL", "—", "E-MAIL"),
                    DatasetField("org_web", "ORG_WEB", "—", "公司网址"),
                    DatasetField("org_profile", "ORG_PROFILE", "—", "公司介绍（上游长文本）"),
                    DatasetField("reg_place", "REG_PLACE", "—", "注册地"),
                ),
            ),
            Dataset(
                "dividend",
                "RPT_HKF10_MAIN_DIVBASIC",
                (
                    DatasetField("code", "SECURITY_CODE", "—", "5 位证券代码"),
                    DatasetField("update_date", "UPDATE_DATE", "—", "最新公告日期"),
                    DatasetField("report_type", "REPORT_TYPE", "—", "分配类型（如年度分配）"),
                    DatasetField("year", "YEAR", "—", "财政年度"),
                    DatasetField(
                        "plan_explain",
                        "PLAN_EXPLAIN",
                        "—",
                        "分红方案原文（文本，不按每 10 股解析）",
                    ),
                    DatasetField("ex_dividend_date", "EX_DIVIDEND_DATE", "—", "除净日"),
                    DatasetField(
                        "transfer_end_date",
                        "TRANSFER_END_DATE",
                        "—",
                        "截至过户日（区间文本，末端以 ~ 分隔）",
                    ),
                    DatasetField("dividend_date", "DIVIDEND_DATE", "—", "发放日"),
                ),
            ),
            Dataset(
                "indicator",
                "RPT_CUSTOM_HKF10_FN_MAININDICATORMAX",
                (
                    DatasetField("org_code", "ORG_CODE", "—", "机构代码"),
                    DatasetField("secucode", "SECUCODE", "—", "证券代码（带 .HK 后缀）"),
                    DatasetField("code", "SECURITY_CODE", "—", "5 位证券代码"),
                    DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
                    DatasetField("security_inner_code", "SECURITY_INNER_CODE", "—", "证券内部代码"),
                    DatasetField("report_date", "REPORT_DATE", "—", "报告期"),
                    DatasetField("basic_eps", "BASIC_EPS", "报告期币种/股", "基本每股收益"),
                    DatasetField(
                        "per_netcash_operate",
                        "PER_NETCASH_OPERATE",
                        "报告期币种/股",
                        "每股经营现金流",
                    ),
                    DatasetField("bps", "BPS", "报告期币种/股", "每股净资产"),
                    DatasetField(
                        "bps_nediluted", "BPS_NEDILUTED", "报告期币种/股", "每股净资产（摊薄）"
                    ),
                    DatasetField(
                        "authorized_shares", "COMMON_ACS", "股", "法定股本（上游列 COMMON_ACS）"
                    ),
                    DatasetField("per_shares", "PER_SHARES", "股", "每手股数（上游字符串转数值）"),
                    DatasetField(
                        "issued_common_shares", "ISSUED_COMMON_SHARES", "股", "已发行股本"
                    ),
                    DatasetField("hk_common_shares", "HK_COMMON_SHARES", "股", "已发行股本-H 股"),
                    DatasetField("total_market_cap", "TOTAL_MARKET_CAP", "港元", "总市值"),
                    DatasetField("hk_market_cap", "HKSK_MARKET_CAP", "港元", "港股市值"),
                    DatasetField(
                        "operate_income", "OPERATE_INCOME", "报告期币种", "营业总收入（财报币种）"
                    ),
                    DatasetField(
                        "operate_income_sq",
                        "OPERATE_INCOME_SQ",
                        "报告期币种",
                        "营业总收入单季值（上游 SQ）",
                    ),
                    DatasetField(
                        "operate_income_qoq", "OPERATE_INCOME_QOQ", "%", "营业总收入滚动环比增长"
                    ),
                    DatasetField(
                        "operate_income_qoq_sq",
                        "OPERATE_INCOME_QOQ_SQ",
                        "%",
                        "营业总收入单季滚动环比增长（上游 SQ）",
                    ),
                    DatasetField(
                        "holder_profit", "HOLDER_PROFIT", "报告期币种", "净利润（财报币种）"
                    ),
                    DatasetField(
                        "holder_profit_sq",
                        "HOLDER_PROFIT_SQ",
                        "报告期币种",
                        "净利润单季值（上游 SQ）",
                    ),
                    DatasetField(
                        "holder_profit_qoq", "HOLDER_PROFIT_QOQ", "%", "净利润滚动环比增长"
                    ),
                    DatasetField(
                        "holder_profit_qoq_sq",
                        "HOLDER_PROFIT_QOQ_SQ",
                        "%",
                        "净利润单季滚动环比增长（上游 SQ）",
                    ),
                    DatasetField("pe_ttm", "PE_TTM", "倍", "市盈率 TTM"),
                    DatasetField("pe_ttm_sq", "PE_TTM_SQ", "倍", "市盈率 TTM 单季值（上游 SQ）"),
                    DatasetField("pb_ttm", "PB_TTM", "倍", "市净率 TTM"),
                    DatasetField("pb_ttm_sq", "PB_TTM_SQ", "倍", "市净率 TTM 单季值（上游 SQ）"),
                    DatasetField(
                        "net_profit_ratio", "NET_PROFIT_RATIO", "%", "销售净利率（上游已是百分数）"
                    ),
                    DatasetField(
                        "net_profit_ratio_sq",
                        "NET_PROFIT_RATIO_SQ",
                        "%",
                        "销售净利率单季值（上游 SQ）",
                    ),
                    DatasetField("roe_avg", "ROE_AVG", "%", "股东权益回报率（上游已是百分数）"),
                    DatasetField(
                        "roe_avg_sq", "ROE_AVG_SQ", "%", "股东权益回报率单季值（上游 SQ）"
                    ),
                    DatasetField("roa", "ROA", "%", "总资产回报率（上游已是百分数）"),
                    DatasetField("roa_sq", "ROA_SQ", "%", "总资产回报率单季值（上游 SQ）"),
                    DatasetField("dividend_ttm", "DIVIDEND_TTM", "港元", "每股股息 TTM"),
                    DatasetField("dividend_lfy", "DIVIDEND_LFY", "港元", "每股股息 LFY"),
                    DatasetField("divi_ratio", "DIVI_RATIO", "%", "派息比率"),
                    DatasetField("dividend_rate", "DIVIDEND_RATE", "%", "股息率 TTM"),
                    DatasetField(
                        "is_cny_code", "IS_CNY_CODE", "—", "上游币种标记原值（不能作为币种）"
                    ),
                    DatasetField(
                        "currency",
                        "CURRENCY",
                        "—",
                        "同报告期财报摘要币种（覆盖主表冲突的 CURRENCY）",
                    ),
                ),
            ),
        ),
    }
)

DATASETS.update(
    {
        "hk_comparison_em": (
            Dataset(
                "growth",
                "RPT_PCF10_INDUSTRY_HKGROWTH",
                (
                    DatasetField("secucode", "SECUCODE", "—", "目标证券代码（带 .HK 后缀）"),
                    DatasetField("code", "SECURITY_CODE", "—", "目标 5 位代码"),
                    DatasetField("peer_code", "CORRE_SECURITY_CODE", "—", "同行对比代码"),
                    DatasetField(
                        "peer_secucode", "CORRE_SECUCODE", "—", "同行对比证券代码（部分行为空）"
                    ),
                    DatasetField(
                        "peer_name", "CORRE_SECURITY_NAME", "—", "同行对比名称（部分行为空）"
                    ),
                    DatasetField("report_date", "REPORT_DATE", "—", "报告期"),
                    DatasetField("type_id", "TYPE_ID", "—", "行业类型 ID"),
                    DatasetField("type_type", "TYPE_TYPE", "—", "行业类型代码"),
                    DatasetField("industry_name", "TYPE_NAME", "—", "行业名称"),
                    DatasetField("industry_name_en", "TYPE_NAME_EN", "—", "行业英文名"),
                    DatasetField("eps_yoy", "EPS_YOY", "%", "基本每股收益同比增长率"),
                    DatasetField(
                        "eps_yoy_rank", "EPS_YOY_RANK", "名", "基本每股收益同比增长率排名"
                    ),
                    DatasetField("revenue_yoy", "OPERATE_INCOME_YOY", "%", "营业收入同比增长率"),
                    DatasetField(
                        "revenue_yoy_rank", "OPINCOME_YOY_RANK", "名", "营业收入同比增长率排名"
                    ),
                    DatasetField(
                        "operating_profit_yoy",
                        "OPERATE_PROFIT_YOY",
                        "%",
                        "营业利润同比增长率（上游 OPERATE_PROFIT_YOY，不是利润率）",
                    ),
                    DatasetField(
                        "operating_profit_yoy_rank",
                        "OPROFIT_YOY_RANK",
                        "名",
                        "营业利润同比增长率排名",
                    ),
                    DatasetField("total_asset_yoy", "TOTAL_ASSET_YOY", "%", "总资产同比增长率"),
                    DatasetField(
                        "total_asset_yoy_rank", "TOASSET_YOY_RANK", "名", "总资产同比增长率排名"
                    ),
                ),
            ),
            Dataset(
                "valuation",
                "RPT_PCF10_INDUSTRY_HKCVALUE",
                (
                    DatasetField("secucode", "SECUCODE", "—", "目标证券代码（带 .HK 后缀）"),
                    DatasetField("code", "SECURITY_CODE", "—", "目标 5 位代码"),
                    DatasetField("peer_code", "CORRE_SECURITY_CODE", "—", "同行对比代码"),
                    DatasetField("peer_secucode", "CORRE_SECUCODE", "—", "同行对比证券代码"),
                    DatasetField("peer_name", "CORRE_SECURITY_NAME", "—", "同行对比名称"),
                    DatasetField("report_date", "REPORT_DATE", "—", "估值日期"),
                    DatasetField("type_id", "TYPE_ID", "—", "行业类型 ID"),
                    DatasetField("type_type", "TYPE_TYPE", "—", "行业类型代码"),
                    DatasetField("industry_name", "TYPE_NAME", "—", "行业名称"),
                    DatasetField("industry_name_en", "TYPE_NAME_EN", "—", "行业英文名"),
                    DatasetField("pe_ttm", "PE_TTM", "倍", "市盈率 TTM"),
                    DatasetField("pe_ttm_rank", "PE_TTM_RANK", "名", "市盈率 TTM 排名"),
                    DatasetField("pe_lyr", "PE_LYR", "倍", "市盈率 LYR"),
                    DatasetField("pe_lyr_rank", "PE_LYR_RANK", "名", "市盈率 LYR 排名"),
                    DatasetField("pb_mrq", "PB_MQR", "倍", "市净率 MRQ"),
                    DatasetField("pb_mrq_rank", "PB_MQR_RANK", "名", "市净率 MRQ 排名"),
                    DatasetField("pb_lyr", "PB_LYR", "倍", "市净率 LYR"),
                    DatasetField("pb_lyr_rank", "PB_LYR_RANK", "名", "市净率 LYR 排名"),
                    DatasetField("ps_ttm", "PS_TTM", "倍", "市销率 TTM"),
                    DatasetField("ps_ttm_rank", "PS_TTM_RANK", "名", "市销率 TTM 排名"),
                    DatasetField("ps_lyr", "PS_LYR", "倍", "市销率 LYR"),
                    DatasetField("ps_lyr_rank", "PS_LYR_RANK", "名", "市销率 LYR 排名"),
                    DatasetField("pce_ttm", "PCE_TTM", "倍", "市现率 TTM"),
                    DatasetField("pce_ttm_rank", "PCE_TTM_RANK", "名", "市现率 TTM 排名"),
                    DatasetField("pce_lyr", "PCE_LYR", "倍", "市现率 LYR"),
                    DatasetField("pce_lyr_rank", "PCE_LYR_RANK", "名", "市现率 LYR 排名"),
                ),
            ),
            Dataset(
                "scale",
                "RPT_PCF10_INDUSTRY_SCALE",
                (
                    DatasetField("secucode", "SECUCODE", "—", "目标证券代码（带 .HK 后缀）"),
                    DatasetField("code", "SECURITY_CODE", "—", "目标 5 位代码"),
                    DatasetField("peer_code", "CORRE_SECURITY_CODE", "—", "同行对比代码"),
                    DatasetField("peer_secucode", "CORRE_SECUCODE", "—", "同行对比证券代码"),
                    DatasetField("peer_name", "CORRE_SECURITY_NAME", "—", "同行对比名称"),
                    DatasetField("report_date", "MAXSTDREPORTDATE", "—", "最新标准报告期"),
                    DatasetField("type_id", "TYPE_ID", "—", "行业类型 ID"),
                    DatasetField("type_type", "TYPE_TYPE", "—", "行业类型代码"),
                    DatasetField("industry_name", "TYPE_NAME", "—", "行业名称"),
                    DatasetField("industry_name_en", "TYPE_NAME_EN", "—", "行业英文名"),
                    DatasetField(
                        "hk_market_value",
                        "HKSDQMV",
                        "—",
                        "港股口径市值（上游未标注币种；样本与总市值同值）",
                    ),
                    DatasetField("hk_market_value_rank", "HKSDQMV_RANK", "名", "港股口径市值排名"),
                    DatasetField(
                        "total_market_cap", "HKTOTAL_MARKET_CAP", "—", "总市值（上游未标注币种）"
                    ),
                    DatasetField("total_market_cap_rank", "HKTOTAL_CAP_RANK", "名", "总市值排名"),
                    DatasetField(
                        "operate_income", "OPERATE_INCOME", "—", "营业总收入（上游未标注币种）"
                    ),
                    DatasetField(
                        "operate_income_rank", "OPERATE_INCOME_RANK", "名", "营业总收入排名"
                    ),
                    DatasetField(
                        "net_profit",
                        "GROSS_PROFIT",
                        "—",
                        "净利润（上游列名 GROSS_PROFIT，与最新指标 HOLDER_PROFIT 一致）",
                    ),
                    DatasetField("net_profit_rank", "GROSS_PROFIT_RANK", "名", "净利润排名"),
                ),
            ),
        ),
    }
)

_HK_FINANCIAL_INDICATOR_FIELDS = (
    DatasetField("secucode", "SECUCODE", "—", "证券代码（带 .HK 后缀）"),
    DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
    DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
    DatasetField("org_code", "ORG_CODE", "—", "机构代码"),
    DatasetField("report_date", "REPORT_DATE", "—", "报告期"),
    DatasetField("date_type_code", "DATE_TYPE_CODE", "—", "报告期类型代码（001 年度）"),
    DatasetField(
        "per_netcash_operate",
        "PER_NETCASH_OPERATE",
        "报告期币种/股",
        "每股经营现金流",
    ),
    DatasetField("per_oi", "PER_OI", "报告期币种/股", "每股营业收入"),
    DatasetField("bps", "BPS", "报告期币种/股", "每股净资产"),
    DatasetField("basic_eps", "BASIC_EPS", "报告期币种/股", "基本每股收益"),
    DatasetField("diluted_eps", "DILUTED_EPS", "报告期币种/股", "稀释每股收益"),
    DatasetField("operate_income", "OPERATE_INCOME", "报告期币种", "营业总收入（财报币种）"),
    DatasetField("operate_income_yoy", "OPERATE_INCOME_YOY", "%", "营业总收入同比增长"),
    DatasetField("gross_profit", "GROSS_PROFIT", "报告期币种", "毛利润（财报币种）"),
    DatasetField("gross_profit_yoy", "GROSS_PROFIT_YOY", "%", "毛利润同比增长"),
    DatasetField("holder_profit", "HOLDER_PROFIT", "报告期币种", "归母净利润（财报币种）"),
    DatasetField("holder_profit_yoy", "HOLDER_PROFIT_YOY", "%", "归母净利润同比增长"),
    DatasetField("gross_profit_ratio", "GROSS_PROFIT_RATIO", "%", "毛利率"),
    DatasetField("eps_ttm", "EPS_TTM", "报告期币种/股", "TTM 每股收益"),
    DatasetField("operate_income_qoq", "OPERATE_INCOME_QOQ", "%", "营业总收入滚动环比增长"),
    DatasetField("net_profit_ratio", "NET_PROFIT_RATIO", "%", "销售净利率"),
    DatasetField("roe_avg", "ROE_AVG", "%", "平均净资产收益率"),
    DatasetField("gross_profit_qoq", "GROSS_PROFIT_QOQ", "%", "毛利润滚动环比增长"),
    DatasetField("roa", "ROA", "%", "总资产净利率"),
    DatasetField("holder_profit_qoq", "HOLDER_PROFIT_QOQ", "%", "归母净利润滚动环比增长"),
    DatasetField("roe_yearly", "ROE_YEARLY", "%", "年化净资产收益率"),
    DatasetField("roic_yearly", "ROIC_YEARLY", "%", "年化投资回报率"),
    DatasetField("tax_ebt", "TAX_EBT", "%", "所得税/利润总额"),
    DatasetField("ocf_sales", "OCF_SALES", "%", "经营现金流/营业收入"),
    DatasetField("debt_asset_ratio", "DEBT_ASSET_RATIO", "%", "资产负债率"),
    DatasetField("current_ratio", "CURRENT_RATIO", "倍", "流动比率"),
    DatasetField("currentdebt_debt", "CURRENTDEBT_DEBT", "%", "流动负债/总负债"),
    DatasetField("start_date", "START_DATE", "—", "报告开始日期"),
    DatasetField("fiscal_year", "FISCAL_YEAR", "—", "财年截止日（MM-DD）"),
    DatasetField("currency", "CURRENCY", "—", "同报告期财报摘要币种（覆盖主表 CURRENCY 冲突）"),
    DatasetField("is_cny_code", "IS_CNY_CODE", "—", "上游币种标记原值（不能作为币种）"),
)

_HK_BALANCE_FIELDS = (
    DatasetField("secucode", "SECUCODE", "—", "证券代码（带 .HK 后缀）"),
    DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
    DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
    DatasetField("org_code", "ORG_CODE", "—", "机构代码"),
    DatasetField("report_date", "REPORT_DATE", "—", "报告期"),
    DatasetField("date_type_code", "DATE_TYPE_CODE", "—", "报告期类型代码（001 年度）"),
    DatasetField("fiscal_year", "FISCAL_YEAR", "—", "财年截止日（MM-DD）"),
    DatasetField("std_item_code", "STD_ITEM_CODE", "—", "项目代码"),
    DatasetField("std_item_name", "STD_ITEM_NAME", "—", "项目名称"),
    DatasetField("amount", "AMOUNT", "报告期币种", "金额（按报告期财报币种）"),
    DatasetField("std_report_date", "STD_REPORT_DATE", "—", "标准报告期"),
)

_HK_FLOW_FIELDS = (
    DatasetField("secucode", "SECUCODE", "—", "证券代码（带 .HK 后缀）"),
    DatasetField("code", "SECURITY_CODE", "—", "股票代码"),
    DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
    DatasetField("org_code", "ORG_CODE", "—", "机构代码"),
    DatasetField("report_date", "REPORT_DATE", "—", "报告期"),
    DatasetField("date_type_code", "DATE_TYPE_CODE", "—", "报告期类型代码（001 年度）"),
    DatasetField("fiscal_year", "FISCAL_YEAR", "—", "财年截止日（MM-DD）"),
    DatasetField("start_date", "START_DATE", "—", "报告开始日期"),
    DatasetField("std_item_code", "STD_ITEM_CODE", "—", "项目代码"),
    DatasetField("std_item_name", "STD_ITEM_NAME", "—", "项目名称"),
    DatasetField("amount", "AMOUNT", "报告期币种", "金额（按报告期财报币种）"),
)

DATASETS.update(
    {
        "hk_financial_indicator_em": (
            Dataset("annual", "RPT_HKF10_FN_MAININDICATOR", _HK_FINANCIAL_INDICATOR_FIELDS),
            Dataset("period", "RPT_HKF10_FN_MAININDICATOR", _HK_FINANCIAL_INDICATOR_FIELDS),
        ),
        "hk_financial_report_em": (
            Dataset("balance_annual", "RPT_HKF10_FN_BALANCE_PC", _HK_BALANCE_FIELDS),
            Dataset("balance_period", "RPT_HKF10_FN_BALANCE_PC", _HK_BALANCE_FIELDS),
            Dataset("income_annual", "RPT_HKF10_FN_INCOME_PC", _HK_FLOW_FIELDS),
            Dataset("income_period", "RPT_HKF10_FN_INCOME_PC", _HK_FLOW_FIELDS),
            Dataset("cashflow_annual", "RPT_HKF10_FN_CASHFLOW_PC", _HK_FLOW_FIELDS),
            Dataset("cashflow_period", "RPT_HKF10_FN_CASHFLOW_PC", _HK_FLOW_FIELDS),
        ),
    }
)

_STOCK_AB_COMPARISON_FIELDS = (
    DatasetField("sequence", "index", "—", "按 f3 降序排序后的序号（1 起）"),
    DatasetField("b_code", "f201", "—", "B 股代码（沪 B 900xxx / 深 B 200xxx、201xxx）"),
    DatasetField("b_name", "f203", "—", "B 股名称"),
    DatasetField(
        "b_price",
        "f196",
        "依市场",
        "B 股最新价（深 B 200/201xxx 港元，沪 B 900xxx 美元）",
    ),
    DatasetField("b_change_pct", "f197", "%", "B 股涨跌幅"),
    DatasetField("a_code", "f12", "—", "A 股代码"),
    DatasetField("a_name", "f14", "—", "A 股名称"),
    DatasetField("a_price", "f2", "元", "A 股最新价（人民币）"),
    DatasetField("a_change_pct", "f3", "%", "A 股涨跌幅"),
    DatasetField("a_change", "f4", "元", "A 股涨跌额（人民币）"),
    DatasetField(
        "ratio",
        "f199",
        "—",
        "源站比价（已含汇率换算；不能用两边原价直接相除）",
    ),
)

_STOCK_AH_SPOT_FIELDS = (
    DatasetField("sequence", "index", "—", "按 f3 降序排序后的序号（1 起）"),
    DatasetField("h_name", "f14", "—", "H 股名称"),
    DatasetField("h_code", "f12", "—", "H 股代码（5 位）"),
    DatasetField("h_price_hkd", "f2", "港元", "H 股最新价（港元）"),
    DatasetField("h_change_pct", "f3", "%", "H 股涨跌幅"),
    DatasetField("h_change_hkd", "f4", "港元", "H 股涨跌额（港元）"),
    DatasetField("a_code", "f191", "—", "A 股代码（6 位）"),
    DatasetField("a_name", "f193", "—", "A 股名称"),
    DatasetField("a_price_rmb", "f186", "元", "A 股最新价（人民币）"),
    DatasetField("a_change_pct", "f187", "%", "A 股涨跌幅"),
    DatasetField("ratio", "f189", "—", "源站比价（A/H 换算口径，不用原价直接相除）"),
    DatasetField("premium_pct", "f188", "%", "源站 A 股溢价率（约 15 分钟延迟）"),
)

_STOCK_B_SPOT_FIELDS = (
    DatasetField("sequence", "index", "—", "按 f3 降序排序后的序号（1 起）"),
    DatasetField("code", "f12", "—", "B 股代码（900/200/201 开头）"),
    DatasetField("name", "f14", "—", "证券简称"),
    DatasetField("price", "f2", "依市场", "最新价（沪 B 900xxx 美元 / 深 B 200、201xxx 港元）"),
    DatasetField("change_pct", "f3", "%", "涨跌幅"),
    DatasetField("change", "f4", "依市场", "涨跌额（与最新价同币种）"),
    DatasetField("volume", "f5", "手", "成交量（1 手 = 100 股）"),
    DatasetField("turnover", "f6", "依市场", "成交额（沪 B 美元 / 深 B 港元）"),
    DatasetField("amplitude", "f7", "%", "振幅"),
    DatasetField("high", "f15", "依市场", "最高价（与最新价同币种）"),
    DatasetField("low", "f16", "依市场", "最低价（与最新价同币种）"),
    DatasetField("open", "f17", "依市场", "今开（与最新价同币种）"),
    DatasetField("pre_close", "f18", "依市场", "昨收（与最新价同币种）"),
    DatasetField("volume_ratio", "f10", "倍", "量比"),
    DatasetField("turnover_rate", "f8", "%", "换手率"),
    DatasetField("pe_dynamic", "f9", "倍", "市盈率-动态"),
    DatasetField("pb", "f23", "倍", "市净率"),
    DatasetField("total_market_cap", "f20", "依市场", "总市值（沪 B 美元 / 深 B 港元）"),
    DatasetField("float_market_cap", "f21", "依市场", "流通市值（沪 B 美元 / 深 B 港元）"),
    DatasetField("change_speed", "f22", "%", "涨速"),
    DatasetField("change_5m", "f11", "%", "5 分钟涨跌幅"),
    DatasetField("change_60d", "f24", "%", "60 日涨跌幅"),
    DatasetField("change_ytd", "f25", "%", "年初至今涨跌幅"),
)

_STOCK_A_STOP_FIELDS = (
    DatasetField("sequence", "index", "—", "按 f3 降序排序后的序号（1 起）"),
    DatasetField("code", "f12", "—", "证券代码（两网及退市当前板块）"),
    DatasetField("name", "f14", "—", "证券简称"),
    DatasetField("price", "f2", "元", "最新价（人民币）"),
    DatasetField("change_pct", "f3", "%", "涨跌幅"),
    DatasetField("change", "f4", "元", "涨跌额（人民币）"),
    DatasetField("volume", "f5", "手", "成交量（1 手 = 100 股）"),
    DatasetField("turnover", "f6", "元", "成交额（人民币）"),
    DatasetField("amplitude", "f7", "%", "振幅"),
    DatasetField("high", "f15", "元", "最高价（人民币）"),
    DatasetField("low", "f16", "元", "最低价（人民币）"),
    DatasetField("open", "f17", "元", "今开（人民币）"),
    DatasetField("pre_close", "f18", "元", "昨收（人民币）"),
    DatasetField("volume_ratio", "f10", "倍", "量比"),
    DatasetField("turnover_rate", "f8", "%", "换手率"),
    DatasetField("pe_dynamic", "f9", "倍", "市盈率-动态"),
    DatasetField("pb", "f23", "倍", "市净率"),
)

DATASETS.update(
    {
        "stock_ab_comparison_em": (Dataset("all", None, _STOCK_AB_COMPARISON_FIELDS),),
        "stock_ah_spot_em": (Dataset("all", None, _STOCK_AH_SPOT_FIELDS),),
        "stock_b_spot_em": (Dataset("all", None, _STOCK_B_SPOT_FIELDS),),
        "stock_a_stop_em": (Dataset("all", None, _STOCK_A_STOP_FIELDS),),
    }
)

_US_FINANCIAL_INDICATOR_FIELDS = (
    DatasetField("secucode", "SECUCODE", "—", "证券代码（含市场后缀，如 TSLA.O / BRK_A.N）"),
    DatasetField("code", "SECURITY_CODE", "—", "股票代码（ticker）"),
    DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
    DatasetField("org_code", "ORG_CODE", "—", "机构代码"),
    DatasetField("inner_code", "SECURITY_INNER_CODE", "—", "证券内部代码"),
    DatasetField(
        "accounting_standard",
        "ACCOUNTING_STANDARDS / ACCOUNT_STANDARD_NAME",
        "—",
        "会计准则名称（普通/下划线分支合并）",
    ),
    DatasetField(
        "accounting_standard_code",
        "ACCOUNT_STANDARD",
        "—",
        "会计准则代码（下划线 ticker 分支提供）",
    ),
    DatasetField("notice_date", "NOTICE_DATE", "—", "公告日期"),
    DatasetField("start_date", "START_DATE", "—", "报告起始日"),
    DatasetField("report_date", "REPORT_DATE", "—", "报告期截止日"),
    DatasetField("std_report_date", "STD_REPORT_DATE", "—", "标准报告期"),
    DatasetField(
        "fiscal_year",
        "FINANCIAL_DATE / FISCAL_YEAR",
        "—",
        "财年截止日（月-日，普通/下划线分支合并）",
    ),
    DatasetField(
        "currency",
        "CURRENCY / CURRENCY_NAME",
        "—",
        "报表币种中文名（普通/下划线分支合并）",
    ),
    DatasetField(
        "currency_code",
        "CURRENCY_ABBR / CURRENCY",
        "—",
        "币种代码（普通/下划线分支合并）",
    ),
    DatasetField("date_type", "DATE_TYPE", "—", "报告类型名称（年报/单季报/累计季报）"),
    DatasetField("date_type_code", "DATE_TYPE_CODE", "—", "报告类型代码"),
    DatasetField("report_type", "REPORT_TYPE", "—", "报告期标签（如 2025/FY）"),
    DatasetField("report_data_type", "REPORT_DATA_TYPE", "—", "报告期说明"),
    DatasetField("orgtype", "ORGTYPE", "—", "公司类型"),
    DatasetField("operate_income", "OPERATE_INCOME", "美元", "营业总收入（普通企业分支）"),
    DatasetField("operate_income_yoy", "OPERATE_INCOME_YOY", "%", "营业总收入同比"),
    DatasetField("gross_profit", "GROSS_PROFIT", "美元", "毛利润（普通企业分支）"),
    DatasetField("gross_profit_yoy", "GROSS_PROFIT_YOY", "%", "毛利润同比"),
    DatasetField("gross_profit_ratio", "GROSS_PROFIT_RATIO", "%", "毛利率（普通企业分支）"),
    DatasetField("net_profit_ratio", "NET_PROFIT_RATIO", "%", "净利率（普通企业分支）"),
    DatasetField("accounts_rece_tr", "ACCOUNTS_RECE_TR", "次", "应收账款周转率"),
    DatasetField("inventory_tr", "INVENTORY_TR", "次", "存货周转率"),
    DatasetField("total_assets_tr", "TOTAL_ASSETS_TR", "次", "总资产周转率"),
    DatasetField("accounts_rece_tdays", "ACCOUNTS_RECE_TDAYS", "天", "应收账款周转天数"),
    DatasetField("inventory_tdays", "INVENTORY_TDAYS", "天", "存货周转天数"),
    DatasetField("total_assets_tdays", "TOTAL_ASSETS_TDAYS", "天", "总资产周转天数"),
    DatasetField("roe_avg", "ROE_AVG", "%", "平均净资产收益率（普通企业分支）"),
    DatasetField("roe_avg_yoy", "ROE_AVG_YOY", "%", "平均净资产收益率同比"),
    DatasetField("current_ratio", "CURRENT_RATIO", "倍", "流动比率（普通企业分支）"),
    DatasetField("speed_ratio", "SPEED_RATIO", "倍", "速动比率（普通企业分支）"),
    DatasetField("ocf_liqdebt", "OCF_LIQDEBT", "倍", "经营现金流/流动负债"),
    DatasetField("debt_asset_ratio", "DEBT_ASSET_RATIO", "%", "资产负债率（普通企业分支）"),
    DatasetField("debt_asset_ratio_yoy", "DEBT_ASSET_RATIO_YOY", "%", "资产负债率同比"),
    DatasetField("current_ratio_yoy", "CURRENT_RATIO_YOY", "%", "流动比率同比"),
    DatasetField("speed_ratio_yoy", "SPEED_RATIO_YOY", "%", "速动比率同比"),
    DatasetField("gross_profit_ratio_yoy", "GROSS_PROFIT_RATIO_YOY", "%", "毛利率同比"),
    DatasetField("net_profit_ratio_yoy", "NET_PROFIT_RATIO_YOY", "%", "净利率同比"),
    DatasetField("total_income", "TOTAL_INCOME", "美元", "总收入（保险分支）"),
    DatasetField("total_income_yoy", "TOTAL_INCOME_YOY", "%", "总收入同比"),
    DatasetField("premium_income", "PREMIUM_INCOME", "美元", "保费收入（保险分支）"),
    DatasetField("premium_income_yoy", "PREMIUM_INCOME_YOY", "%", "保费收入同比"),
    DatasetField(
        "payout_ratio",
        "PAYOUT_RATIO",
        "上游原值",
        "PAYOUT_RATIO（保险口径，按上游原值保留，未单独页面核验）",
    ),
    DatasetField(
        "capital_ratio",
        "CAPITIAL_RATIO",
        "上游原值",
        "CAPITIAL_RATIO（保险口径，按上游原值保留，未单独页面核验）",
    ),
    DatasetField("roe", "ROE", "%", "净资产收益率（保险分支）"),
    DatasetField("roe_yoy", "ROE_YOY", "%", "净资产收益率同比（保险分支）"),
    DatasetField("debt_ratio", "DEBT_RATIO", "%", "负债率（保险分支）"),
    DatasetField("debt_ratio_yoy", "DEBT_RATIO_YOY", "%", "负债率同比（保险分支）"),
    DatasetField(
        "parent_holder_netprofit",
        "PARENT_HOLDER_NETPROFIT",
        "美元",
        "归属于母公司股东净利润",
    ),
    DatasetField(
        "parent_holder_netprofit_yoy",
        "PARENT_HOLDER_NETPROFIT_YOY",
        "%",
        "归母净利润同比",
    ),
    DatasetField("basic_eps", "BASIC_EPS / BASIC_EPS_CS", "美元/股", "基本每股收益"),
    DatasetField(
        "basic_eps_yoy",
        "BASIC_EPS_YOY / BASIC_EPS_CS_YOY",
        "%",
        "基本每股收益同比",
    ),
    DatasetField(
        "diluted_eps",
        "DILUTED_EPS / DILUTED_EPS_CS",
        "美元/股",
        "稀释每股收益",
    ),
    DatasetField("roa", "ROA", "%", "总资产收益率"),
    DatasetField("roa_yoy", "ROA_YOY", "%", "总资产收益率同比"),
    DatasetField("equity_ratio", "EQUITY_RATIO", "%", "股东权益比率"),
)

_US_FINANCIAL_REPORT_FIELDS = (
    DatasetField("secucode", "SECUCODE", "—", "证券代码（含市场后缀，如 TSLA.O）"),
    DatasetField("code", "SECURITY_CODE", "—", "股票代码（ticker）"),
    DatasetField("name", "SECURITY_NAME_ABBR", "—", "股票简称"),
    DatasetField("report_date", "REPORT_DATE", "—", "报告期截止日"),
    DatasetField("report_type", "REPORT_TYPE", "—", "报告类型（年报/单季报/累计季报）"),
    DatasetField("report", "REPORT", "—", "报告期标签（如 2025/FY、2026/Q3）"),
    DatasetField("std_item_code", "STD_ITEM_CODE", "—", "标准项目代码"),
    DatasetField(
        "amount",
        "AMOUNT",
        "报表币种",
        "金额（按报表币种，如 TSLA 为美元；该表上游不返币种列）",
    ),
    DatasetField("item_name", "ITEM_NAME", "—", "项目名称"),
)

DATASETS.update(
    {
        "us_financial_indicator_em": tuple(
            Dataset(dataset, None, _US_FINANCIAL_INDICATOR_FIELDS)
            for dataset in ("annual", "single", "cumulative")
        ),
        "us_financial_report_em": tuple(
            Dataset(dataset, None, _US_FINANCIAL_REPORT_FIELDS)
            for dataset in (
                "balance_annual",
                "balance_single",
                "balance_cumulative",
                "income_annual",
                "income_single",
                "income_cumulative",
                "cashflow_annual",
                "cashflow_single",
                "cashflow_cumulative",
            )
        ),
    }
)

_US_STOCK_SPOT_FIELDS = (
    DatasetField("sequence", "index", "—", "按上游逐页返回顺序编号（1 起）"),
    DatasetField("name", "f14", "—", "证券名称"),
    DatasetField("price", "f2", "美元", "最新价"),
    DatasetField("change", "f4", "美元", "涨跌额"),
    DatasetField("change_pct", "f3", "%", "涨跌幅"),
    DatasetField("open", "f17", "美元", "开盘价"),
    DatasetField("high", "f15", "美元", "最高价"),
    DatasetField("low", "f16", "美元", "最低价"),
    DatasetField("pre_close", "f18", "美元", "昨收价"),
    DatasetField("total_market_cap", "f20", "美元", "总市值"),
    DatasetField("pe", "f9", "倍", "市盈率"),
    DatasetField("volume", "f5", "股", "成交量（股）"),
    DatasetField("turnover", "f6", "美元", "成交额（美元）"),
    DatasetField("amplitude", "f7", "%", "振幅"),
    DatasetField("turnover_rate", "f8", "%", "换手率"),
    DatasetField(
        "code",
        "f13.f12",
        "—",
        "代码（市场号.证券代码，如 105.NVDA）",
    ),
)

_US_PINK_SPOT_FIELDS = (
    DatasetField("sequence", "index", "—", "按上游逐页返回顺序编号（1 起）"),
    DatasetField("name", "f14", "—", "证券名称"),
    DatasetField("price", "f2÷1000", "美元", "最新价（fltt=1 原值 ÷1000 还原）"),
    DatasetField("change", "f4÷1000", "美元", "涨跌额（fltt=1 原值 ÷1000 还原）"),
    DatasetField("change_pct", "f3÷100", "%", "涨跌幅（fltt=1 原值 ÷100 还原）"),
    DatasetField("open", "f17÷1000", "美元", "开盘价（fltt=1 原值 ÷1000 还原）"),
    DatasetField("high", "f15÷1000", "美元", "最高价（fltt=1 原值 ÷1000 还原）"),
    DatasetField("low", "f16÷1000", "美元", "最低价（fltt=1 原值 ÷1000 还原）"),
    DatasetField("pre_close", "f18÷1000", "美元", "昨收价（fltt=1 原值 ÷1000 还原）"),
    DatasetField("total_market_cap", "f20", "美元", "总市值（原值；大量 0/空值保留）"),
    DatasetField("pe", "f9", "倍", "市盈率（大量 0/空值保留）"),
    DatasetField(
        "code",
        "f13.f12",
        "—",
        "代码（市场号.证券代码，如 153.PITWF）",
    ),
)

DATASETS.update(
    {
        "us_stock_spot_em": (Dataset("all", None, _US_STOCK_SPOT_FIELDS),),
        "us_pink_spot_em": (Dataset("all", None, _US_PINK_SPOT_FIELDS),),
    }
)

_SHAREHOLDER_TOP10_BASE_FIELDS = (
    DatasetField("secucode", "SECUCODE", "—", "带市场后缀的证券代码"),
    DatasetField("code", "SECURITY_CODE", "—", "6 位股票代码"),
    DatasetField("report_date", "END_DATE", "—", "报告期"),
    DatasetField("rank", "HOLDER_RANK", "名", "股东名次"),
    DatasetField("holder_name", "HOLDER_NAME", "—", "股东名称"),
)

_SHAREHOLDER_TOP10_SHARED_FIELDS = (
    DatasetField("share_type", "SHARES_TYPE", "—", "股份类型"),
    DatasetField("shares", "HOLD_NUM", "股", "持股数量"),
)

_SHAREHOLDER_TOP10_TAIL_FIELDS = (
    DatasetField(
        "shares_change", "HOLD_NUM_CHANGE", "—", "增减（上游文本：不变 / 新进 / 数字字符串）"
    ),
    DatasetField("shares_change_pct", "CHANGE_RATIO", "%", "变动比率"),
)

DATASETS.update(
    {
        "shareholder_top10_em": (
            Dataset(
                "holding",
                "PageSDGD",
                (
                    *_SHAREHOLDER_TOP10_BASE_FIELDS,
                    *_SHAREHOLDER_TOP10_SHARED_FIELDS,
                    DatasetField("shares_ratio", "HOLD_NUM_RATIO", "%", "占总股本持股比例"),
                    *_SHAREHOLDER_TOP10_TAIL_FIELDS,
                ),
            ),
            Dataset(
                "free_holding",
                "PageSDLTGD",
                (
                    *_SHAREHOLDER_TOP10_BASE_FIELDS,
                    DatasetField("holder_type", "HOLDER_TYPE", "—", "股东性质"),
                    *_SHAREHOLDER_TOP10_SHARED_FIELDS,
                    DatasetField("shares_ratio", "FREE_HOLDNUM_RATIO", "%", "占总流通股本持股比例"),
                    *_SHAREHOLDER_TOP10_TAIL_FIELDS,
                ),
            ),
        ),
    }
)
