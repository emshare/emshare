"""F10 完整三表的共享请求构造：按公司类型选择报表、数据集过滤与宽字段映射。

上游函数按“资产负债表 / 利润表 / 现金流量表 × 报告期 / 年度 / 单季 / 退市”拆分，
本模块把同一张报表的多个口径收敛为一套请求构造，供三个公开接口复用。
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from em.channels.eastmoney import config
from em.channels.eastmoney.ashare_financial_statements.f10_statement_fields import (
    FIELD_LABELS,
    TABLE_FIELDS,
)
from em.channels.eastmoney.datacenter import (
    between,
    date_span,
    day,
    number,
    required_text,
    safe_value,
    text,
    validate_text_query,
)
from em.channels.eastmoney.request import DatacenterRequest
from em.core.errors import InvalidContentError
from em.domain.models import DataRecord

COMPANY_TYPE_CODES = {
    "general": "G",
    "bank": "B",
    "securities": "S",
    "insurance": "I",
}
ORG_TYPE_NAMES = {
    "通用": "general",
    "银行": "bank",
    "证券": "securities",
    "保险": "insurance",
}
STATEMENT_CODES = {"balance": "BALANCE", "income": "INCOME", "cashflow": "CASHFLOW"}
STATEMENT_DATASETS = {
    "balance": ("report", "yearly"),
    "income": ("report", "yearly", "quarterly"),
    "cashflow": ("report", "yearly", "quarterly"),
}
DATASET_FIELDS = {
    ("balance", "report"): "balance",
    ("balance", "yearly"): "balance",
    ("income", "report"): "income",
    ("income", "yearly"): "income",
    ("income", "quarterly"): "income_quarterly",
    ("cashflow", "report"): "cashflow",
    ("cashflow", "yearly"): "cashflow",
    ("cashflow", "quarterly"): "cashflow_quarterly",
}

# 完整报表名按公司类型显式列出，便于溯源检查；单季现金流走旧版接口，不在此表
F10_STATEMENT_REPORTS: dict[tuple[str, str], dict[str, str]] = {
    ("balance", "report"): {
        "general": "RPT_F10_FINANCE_GBALANCE",
        "bank": "RPT_F10_FINANCE_BBALANCE",
        "securities": "RPT_F10_FINANCE_SBALANCE",
        "insurance": "RPT_F10_FINANCE_IBALANCE",
    },
    ("balance", "yearly"): {
        "general": "RPT_F10_FINANCE_GBALANCE",
        "bank": "RPT_F10_FINANCE_BBALANCE",
        "securities": "RPT_F10_FINANCE_SBALANCE",
        "insurance": "RPT_F10_FINANCE_IBALANCE",
    },
    ("income", "report"): {
        "general": "RPT_F10_FINANCE_GINCOME",
        "bank": "RPT_F10_FINANCE_BINCOME",
        "securities": "RPT_F10_FINANCE_SINCOME",
        "insurance": "RPT_F10_FINANCE_IINCOME",
    },
    ("income", "yearly"): {
        "general": "RPT_F10_FINANCE_GINCOME",
        "bank": "RPT_F10_FINANCE_BINCOME",
        "securities": "RPT_F10_FINANCE_SINCOME",
        "insurance": "RPT_F10_FINANCE_IINCOME",
    },
    ("income", "quarterly"): {
        "general": "RPT_F10_FINANCE_GINCOMEQC",
        "bank": "RPT_F10_FINANCE_BINCOMEQC",
        "securities": "RPT_F10_FINANCE_SINCOMEQC",
        "insurance": "RPT_F10_FINANCE_IINCOMEQC",
    },
    ("cashflow", "report"): {
        "general": "RPT_F10_FINANCE_GCASHFLOW",
        "bank": "RPT_F10_FINANCE_BCASHFLOW",
        "securities": "RPT_F10_FINANCE_SCASHFLOW",
        "insurance": "RPT_F10_FINANCE_ICASHFLOW",
    },
    ("cashflow", "yearly"): {
        "general": "RPT_F10_FINANCE_GCASHFLOW",
        "bank": "RPT_F10_FINANCE_BCASHFLOW",
        "securities": "RPT_F10_FINANCE_SCASHFLOW",
        "insurance": "RPT_F10_FINANCE_ICASHFLOW",
    },
    ("cashflow", "quarterly"): {
        "general": "RPT_F10_FINANCE_GCASHFLOWQC",
        "bank": "RPT_F10_FINANCE_BCASHFLOWQC",
        "securities": "RPT_F10_FINANCE_SCASHFLOWQC",
        "insurance": "RPT_F10_FINANCE_ICASHFLOWQC",
    },
}

_TEXT_FIELDS = frozenset(
    {
        "SECUCODE",
        "SECURITY_CODE",
        "SECURITY_NAME_ABBR",
        "ORG_CODE",
        "ORG_TYPE",
        "REPORT_TYPE",
        "REPORT_DATE_NAME",
        "SECURITY_TYPE_CODE",
        "CURRENCY",
        "LISTING_STATE",
        "OPINION_TYPE",
        "OSOPINION_TYPE",
        "OSOOPINION_TYPE",
    }
)
_DAY_FIELDS = frozenset({"REPORT_DATE", "NOTICE_DATE", "UPDATE_DATE"})

# 旧版 F10 单季接口：数据中心 QC 报表不可用时，现金流量表单季走这里
LEGACY_COMPANY_TYPES = {"general": "4", "bank": "3", "securities": "1", "insurance": "2"}
LEGACY_CASHFLOW_DATE_PATH = "/PC_HSF10/NewFinanceAnalysis/xjllbDateAjaxNew"
LEGACY_CASHFLOW_DATA_PATH = "/PC_HSF10/NewFinanceAnalysis/xjllbAjaxNew"

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class LegacyF10Request:
    """旧版 F10 接口的单次请求：路径与有序参数。"""

    path: str
    params: tuple[tuple[str, str], ...]
    host: str = config.EMWEB_HOST

    def url(self) -> str:
        return f"{self.host}{self.path}"

    def params_dict(self) -> dict[str, str]:
        return dict(self.params)


def legacy_cashflow_date_request(code: str, market: str, company_type: str) -> LegacyF10Request:
    """取单季现金流量表的全部报告期列表。"""
    stock_code_filter(code, market)
    if company_type not in LEGACY_COMPANY_TYPES:
        raise ValueError(f"company_type 不支持：{company_type!r}")
    return LegacyF10Request(
        LEGACY_CASHFLOW_DATE_PATH,
        (
            ("companyType", LEGACY_COMPANY_TYPES[company_type]),
            ("reportDateType", "2"),
            ("code", f"{market.upper()}{code}"),
        ),
    )


def legacy_cashflow_data_request(
    code: str, market: str, company_type: str, dates: tuple[str, ...]
) -> LegacyF10Request:
    """按最多 5 个报告期一批取单季现金流量表明细。"""
    stock_code_filter(code, market)
    if company_type not in LEGACY_COMPANY_TYPES:
        raise ValueError(f"company_type 不支持：{company_type!r}")
    if not dates or len(dates) > 5:
        raise ValueError("单批报告期必须是 1 到 5 个")
    return LegacyF10Request(
        LEGACY_CASHFLOW_DATA_PATH,
        (
            ("companyType", LEGACY_COMPANY_TYPES[company_type]),
            ("reportDateType", "0"),
            ("reportType", "2"),
            ("dates", ",".join(dates)),
            ("code", f"{market.upper()}{code}"),
        ),
    )


def stock_code_filter(code: str, market: str) -> str:
    """单只 A 股的 ``SECUCODE`` 过滤条件；代码与市场在本地校验。"""
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        raise ValueError(f"code 必须是 6 位 A 股代码，收到 {code!r}")
    if market not in ("sh", "sz", "bj"):
        raise ValueError(f"market 必须是 sh / sz / bj，收到 {market!r}")
    return f'(SECUCODE="{safe_value(code, "code")}.{market.upper()}")'


def _company_type(row: dict[str, Any]) -> str:
    org_type = text(row.get("ORG_TYPE"))
    return ORG_TYPE_NAMES.get(org_type, "general") if org_type else "general"


def company_type_request(code: str, market: str) -> DatacenterRequest[str]:
    """探测公司类型：取主要财务指标最新一条的 ``ORG_TYPE``，映射为报表前缀。"""
    return DatacenterRequest(
        report="RPT_F10_FINANCE_MAINFINADATA",
        columns=("ORG_TYPE",),
        mapper=_company_type,
        filter=stock_code_filter(code, market),
        sort_columns=("REPORT_DATE",),
        sort_types=(-1,),
        page_size=1,
        max_items=1,
    )


def _convert(field: str, value: Any) -> Any:
    if field in _DAY_FIELDS:
        return day(value)
    if field in _TEXT_FIELDS:
        return (
            required_text(value)
            if field in ("SECURITY_CODE", "SECURITY_NAME_ABBR")
            else text(value)
        )
    return number(value)


def statement_mapper(fieldset: str) -> Callable[[dict[str, Any]], DataRecord]:
    """按字段目录映射一行。

    其他报表已登记的字段视为映射错表并显式失败；完全未登记的新字段只告警并忽略，
    避免上游扩列导致三个接口整体不可用；缺少记录身份列时显式失败。
    """
    fields = TABLE_FIELDS[fieldset]
    known = frozenset(fields)
    all_known = frozenset(FIELD_LABELS)
    warned = False

    def map_row(row: dict[str, Any]) -> DataRecord:
        nonlocal warned
        unknown = [column for column in row if column not in known]
        foreign = [column for column in unknown if column in all_known]
        if foreign:
            raise InvalidContentError(
                f"报表响应出现其他报表字段：{', '.join(foreign)}；请核对请求报表与字段目录"
            )
        if unknown and not warned:
            warned = True
            log.warning(
                "F10 %s 响应出现未登记字段，已忽略：%s；如需输出请更新 f10_statement_fields",
                fieldset,
                ", ".join(unknown),
            )
        missing = [column for column in ("SECUCODE", "REPORT_DATE") if column not in row]
        if missing:
            raise InvalidContentError(f"报表响应缺少记录身份列：{', '.join(missing)}")
        return DataRecord(fields, tuple(_convert(field, row.get(field)) for field in fields))

    return map_row


def statement_request(
    statement: str,
    dataset: str,
    code: str,
    market: str,
    company_type: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> DatacenterRequest[DataRecord]:
    """构造完整三表请求；``dataset`` 为 report / yearly / quarterly。"""
    if statement not in STATEMENT_CODES:
        raise ValueError(f"statement 必须是 balance / income / cashflow，收到 {statement!r}")
    if dataset not in STATEMENT_DATASETS[statement]:
        raise ValueError(
            f"{statement} 的 dataset 必须是 {' / '.join(STATEMENT_DATASETS[statement])}，收到 {dataset!r}"
        )
    if company_type not in COMPANY_TYPE_CODES:
        raise ValueError(
            f"company_type 必须是 auto / {' / '.join(COMPANY_TYPE_CODES)}，收到 {company_type!r}"
        )
    for value, name in ((start_date, "start_date"), (end_date, "end_date")):
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{name} 必须是字符串或 None，收到 {value!r}")
    prefix = "general" if company_type == "auto" else company_type
    report = F10_STATEMENT_REPORTS[(statement, dataset)][prefix]
    filters = stock_code_filter(code, market)
    if dataset == "yearly":
        filters += '(REPORT_TYPE="年报")'
    span = date_span(start_date, end_date)
    if span:
        filters += between("REPORT_DATE", *span)
    fieldset = DATASET_FIELDS[(statement, dataset)]
    return DatacenterRequest(
        report=report,
        columns=("ALL",),
        mapper=statement_mapper(fieldset),
        filter=filters,
        sort_columns=("REPORT_DATE",),
        sort_types=(-1,),
        result_fields=TABLE_FIELDS[fieldset],
        page_size=config.DATACENTER_PAGE_SIZE,
        identity_columns=("SECUCODE", "REPORT_DATE"),
    )


def validate_statement_query(query: Any) -> None:
    """公开查询的统一文本字段校验，避免 0 / False 被误认成未传。"""
    validate_text_query(query)
    if query.company_type not in ("auto", *COMPANY_TYPE_CODES):
        raise ValueError(
            f"company_type 必须是 auto / {' / '.join(COMPANY_TYPE_CODES)}，"
            f"收到 {query.company_type!r}"
        )


__all__ = [
    "COMPANY_TYPE_CODES",
    "DATASET_FIELDS",
    "F10_STATEMENT_REPORTS",
    "FIELD_LABELS",
    "LEGACY_COMPANY_TYPES",
    "ORG_TYPE_NAMES",
    "STATEMENT_CODES",
    "STATEMENT_DATASETS",
    "LegacyF10Request",
    "company_type_request",
    "legacy_cashflow_data_request",
    "legacy_cashflow_date_request",
    "statement_mapper",
    "statement_request",
    "stock_code_filter",
    "validate_statement_query",
]
