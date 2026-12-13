# 公司动态、重大合同与券商业绩月报

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_company_events/stock_company_event/stock_company_event_em.py`

## 接口名称

`stock_company_event_em` / `df_stock_company_event_em`：公司动态、重大合同与券商业绩月报；由 dataset 选择报表，日期留空时取最新可用日期或最近一年

`StockCompanyEventQuery.dataset` 选择报表，返回 `DataRecordPage`。`fields` 是当前 dataset 的稳定领域字段顺序。

## 目标地址

- <https://data.eastmoney.com/gsrl/gsdt.html>
- <https://data.eastmoney.com/zdht/mx.html>
- <https://data.eastmoney.com/other/qsjy.html>

## 描述

查询公司动态（股市日历）、重大合同明细与券商业绩月报。数据来自东方财富数据中心，分别对应 `RPT_ORGOP_ALL`、`RPTA_WEB_ZDHT_LIST`、`RPT_PERFORMANCE` 报表；返回动态字段 `DataRecordPage`，自动翻完全部页。

`calendar` 必须落到一个交易日；未给 `date` 时先取上游最新 `TRADE_DATE`，再过滤该日。`major_contract` 两端留空取最近一年，签署日与公告日分列。`broker_monthly` 未给 `date` 时先取上游最新 `END_DATE`，当前上游只覆盖 2010-06 至 2020-07。

## dataset 与条件

| dataset | 数据集 | 可用条件 |
| --- | --- | --- |
| `calendar` | 公司动态 | `date` 可选；留空取最新可用交易日 |
| `major_contract` | 重大合同 | `start_date` / `end_date`；两端留空取最近一年 |
| `broker_monthly` | 券商业绩月报 | `date` 可选；留空取最新可用月份 |

## 限量 / 参数规则

数据中心单页最多 500 条，自动翻完全部页。`calendar` 未给日期时先做一次最新日期查询，再把范围落到该日；`major_contract` 默认为最近 365 个自然日，只给起始取到北京时间今天，只给结束只取那一天。日期均为 `YYYYMMDD`，非法日期在本地报错。券商业绩月报的净利润、营收、净资产为万元，同比/环比为百分数；重大合同金额为元。重大合同的 `is_abolished`、`remark`、`last_year_revenue`、`amount_to_revenue_pct` 在近一年 50 行抽样中上游均为空；字段保留以兼容上游后续回填，不代表映射丢失。

## 输入参数 `StockCompanyEventQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"calendar"` | calendar 公司动态 / major_contract 重大合同 / broker_monthly 券商业绩月报 |
| `date` | `str \| None` | 否 | `None` | calendar 与 broker_monthly 的日期 YYYYMMDD；留空取上游最新可用日期 |
| `start_date` | `str \| None` | 否 | `None` | major_contract 起始日期 YYYYMMDD；两端留空取最近一年，只给起始取到今天 |
| `end_date` | `str \| None` | 否 | `None` | major_contract 结束日期 YYYYMMDD；只给结束只取那一天 |

## 输出参数 `DataRecordPage`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

`df_stock_company_event_em` 默认使用中文列名，可通过 `columns={"code": "股票代码"}` 覆盖；空结果也保留列。日期输出 `YYYY-MM-DD`；缺失值与 `-` 保留为 `None`，不转换为零。

## 字段映射

<!-- 字段表由 `tools/gen_interface_doc.py --sync` 从 DATASETS 生成 -->

### calendar

报表：`RPT_ORGOP_ALL`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `trade_date` | `TRADE_DATE` | — | 交易日 |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 股票简称 |
| `event_type` | `EVENT_TYPE` | — | 事件类型 |
| `event_code` | `EVENT_CODE` | — | 事件代码 |
| `content` | `EVENT_CONTENT` | — | 事件内容 |

### major_contract

报表：`RPTA_WEB_ZDHT_LIST`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITYCODE` | — | 股票代码 |
| `name` | `SECURITYSHORTNAME` | — | 股票简称 |
| `contract_name` | `CONTRACTNAME` | — | 合同名称 |
| `contract_type` | `CONTRACTTYPENAME` | — | 合同类型 |
| `counterparty` | `COUNTERPARTY` | — | 合同对方 |
| `counterparty_relation` | `COUNTERPARTYRELNAME` | — | 对方关联关系 |
| `signatory` | `SIGNATORY` | — | 签署方 |
| `signatory_relation` | `SIGNATORYRELNAME` | — | 签署方关联关系 |
| `amount` | `AMOUNTS` | 元 | 合同金额 |
| `year` | `YEAR` | — | 年份 |
| `sign_date` | `SIGNDATE` | — | 签署日期，可空 |
| `notice_date` | `DIM_RDATE` | — | 公告日期 |
| `update_date` | `UPDATEDATE` | — | 更新日期 |
| `content` | `CONTENTS` | — | 合同内容 |
| `effect` | `SIGNEFFECT` | — | 合同影响 |
| `is_abolished` | `ISABOLISHED` | — | 是否废止上游原值 |
| `remark` | `REMARK` | — | 备注 |
| `recent_1d_change_pct` | `RCHANGE1DC` | % | 公告后 1 日涨跌幅 |
| `recent_20d_change_pct` | `RCHANGE20DC` | % | 公告后 20 日涨跌幅 |
| `last_year_revenue` | `SNDYYSR` | 元 | 最近一年营业收入 |
| `operating_revenue` | `OPERATEREVE` | 元 | 营业收入 |
| `amount_to_revenue_pct` | `ZSNDYYSRBL` | % | 合同金额占最近一年营收比例 |

### broker_monthly

报表：`RPT_PERFORMANCE`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `SECURITY_CODE` | — | 股票代码 |
| `name` | `SECURITY_NAME_ABBR` | — | 券商简称 |
| `end_date` | `END_DATE` | — | 统计月份末 |
| `net_profit` | `NETPROFIT` | 万元 | 当月净利润 |
| `net_profit_yoy` | `NP_YOY` | % | 净利润同比 |
| `net_profit_qoq` | `NP_QOQ` | % | 净利润环比 |
| `accum_net_profit` | `ACCUMPROFIT` | 万元 | 累计净利润 |
| `accum_net_profit_yoy` | `ACCUMPROFIT_YOY` | % | 累计净利润同比 |
| `operating_income` | `OPERATE_INCOME` | 万元 | 当月营业收入 |
| `operating_income_yoy` | `OI_YOY` | % | 营业收入同比 |
| `operating_income_qoq` | `OI_QOQ` | % | 营业收入环比 |
| `accum_operating_income` | `ACCUMOI` | 万元 | 累计营业收入 |
| `accum_operating_income_yoy` | `ACCUMOI_YOY` | % | 累计营业收入同比 |
| `net_assets` | `NET_ASSETS` | 万元 | 净资产 |
| `net_assets_yoy` | `NA_YOY` | % | 净资产同比 |

## 接口示例（领域模型）

```python
from em import stock_company_event_em
from em.domain.queries import StockCompanyEventQuery

print("公司动态（calendar）")
page = stock_company_event_em(StockCompanyEventQuery(dataset="calendar", date="20261210"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("重大合同（major_contract）")
page = stock_company_event_em(
    StockCompanyEventQuery(dataset="major_contract", start_date="20261201", end_date="20261211")
)
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())

print()
print("券商业绩月报（broker_monthly）")
page = stock_company_event_em(StockCompanyEventQuery(dataset="broker_monthly", date="20200731"))
print(f"total: {page.total}")
for item in page.items:
    print(item.as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富，采集于 2026-12-13。[原始请求与响应](../../../../tests/fixtures/eastmoney/stock_issuance_events.json)。

以下取真实响应前两条，不足两条按实际展示；`total` 是采集时的总数。DataFrame 使用接口默认中文列，宽表按列分栏显示全部字段。

```text
公司动态（calendar）
total: 125
{'trade_date': '2026-12-10', 'code': '000032', 'name': '深桑达A', 'event_type': '资产重组', 'event_code': '01', 'content': '为深入贯彻国务院国资委关于推动央企专业化整合的要求,坚定落实中国电子信息产业集团有限公司“1355”发展战略,公司计划实施专业化整合,以内部增资及内部协议转让相结合的方式整合内部资源,打造专业化子公司。本次专业化整合不涉及公司合并财务报表范围的变更,不涉及对外投资。本次专业化整合涉及洁净系统产品、水处理、智能工厂、海外业务四个方向,共包含八项事项。桑达国际工程(深圳)有限公司(曾用名:深圳中电桑飞智能照明科技有限公司,以下简称“桑达国际(深圳)”)为公司全资子公司,主要从事智能照明系统研发与系统集成、合同能源管理、节能技术评估与推广、智慧城市应用系统解决方案及相关产品的研发与销售、运营服务等。近年来已无增量业务,经营持续亏损。为盘活低效无效资产,优化业务布局,公司拟以非公开协议方式向桑达国际转让所持桑达国际(深圳)100%股权,转让价格7,135.06万元。'}
{'trade_date': '2026-12-10', 'code': '000032', 'name': '深桑达A', 'event_type': '资产重组', 'event_code': '01', 'content': '为深入贯彻国务院国资委关于推动央企专业化整合的要求,坚定落实中国电子信息产业集团有限公司“1355”发展战略,公司计划实施专业化整合,以内部增资及内部协议转让相结合的方式整合内部资源,打造专业化子公司。本次专业化整合不涉及公司合并财务报表范围的变更,不涉及对外投资。本次专业化整合涉及洁净系统产品、水处理、智能工厂、海外业务四个方向,共包含八项事项。桑达国际有限公司为公司全资子公司,是公司国际业务统一运营平台。为加快海外市场拓展,建立合规、专业、高效的海外业务管理体系,加强风险管控并提升国际品牌影响力,公司拟以自有或自筹资金现金出资5,400万元人民币,对桑达国际进行增资。增资完成后,桑达国际的注册资本将从720万港币增至约7,080万港币(按实际出资配发新股时汇率折算,最终以香港公司注册处登记为准)。'}

重大合同（major_contract）
total: 12
{'code': '688297', 'name': '中无人机', 'contract_name': '产品销售合同', 'contract_type': '销售合同', 'counterparty': '中航技进出口有限责任公司', 'counterparty_relation': '参股股东', 'signatory': '中航(成都)无人机系统股份有限公司', 'signatory_relation': '公司本身', 'amount': 3700000000.0, 'year': '2026', 'sign_date': None, 'notice_date': '2026-12-10', 'update_date': '2026-12-10', 'content': '(一)合同金额:约37亿元人民币(含税)\r\n(二)履行期限:按照合同约定履行\r\n(三)合同生效条件:经双方盖章及授权代表签字并经公司股东会审议通过后生效\r\n(四)其他条款:对技术状态、交付验收要求、支付方式及支付进度安排、违约责任、合同纠纷的处理等条款做了明确的规定', 'effect': '(一)本次交易属于公司日常经营活动相关合同,是基于公司正常生产、经营活动所必要的,对公司长远发展有着积极的影响,不会对公司持续经营能力、盈利能力及资产独立性等产生不利影响。(二)本次签订的合同金额约37亿元人民币(含税),约占公司最近一个会计年度经审计的营业收入的108.57%。若本销售合同顺利履行,将对合同履行年度的公司经营业绩产生积极影响,具体情况将根据合同履行情况以及企业会计准则、公司会计政策相关规定确认。', 'is_abolished': None, 'remark': None, 'recent_1d_change_pct': 1.347, 'recent_20d_change_pct': None, 'last_year_revenue': None, 'operating_revenue': None, 'amount_to_revenue_pct': None}
{'code': '000590', 'name': '古汉医药', 'contract_name': '合作销售协议', 'contract_type': '合作协议', 'counterparty': '湖南恒昌医药集团股份有限公司,恒昌医药(重庆)有限公司,恒昌医药(郑州)有限公司,天津和治恒昌医药有限公司', 'counterparty_relation': '其它关联关系', 'signatory': '古汉中药有限公司', 'signatory_relation': '全资子公司', 'amount': None, 'year': '2026', 'sign_date': None, 'notice_date': '2026-12-09', 'update_date': '2026-12-09', 'content': '(一)协议主体\r\n甲方(供应方):古汉中药有限公司\r\n乙方1(销售方):湖南恒昌医药集团股份有限公司\r\n乙方2(销售方):恒昌医药(重庆)有限公司\r\n乙方3(销售方):恒昌医药(郑州)有限公司\r\n乙方4(销售方):天津和治恒昌医药有限公司\r\n乙方1、乙方2、乙方3、乙方4,以下合称“乙方”。\r\n(二)交易内容\r\n中药公司根据日常生产经营需要,向乙方销售特定品规的合作产品。\r\n(三)合作产品、规格、含税结算价格、定价原则、销售区域及协议年度计算方式\r\n1、乙方经销甲方产品规格、含税及运费结算价格在协议中已确定(包含古汉养生精口服液和片剂、乌丹降脂颗粒、健肾壮腰丸、锁精丸等14个产品规格,下简称“合作产品”)。本协议中的甲方合作产品遵循市场导向定价原则,通过充分协商确定的供货价格,其中:省内销售特定品规的古汉养生精口服液的价格,甲方按成本加成法并参照给予其他经销商同等的结算价格和销售政策执行;省外销售特定品规的古汉养生精口服液及特定渠道品规的价格,甲方以实际成本(生产、运营成本)为基础,加上合理的推广利润(匹配新市场风险与行业水平)确定价格。重塑价格体系是为了拓展新市场创造条件,助力甲方产品打开全国市场,充分发挥双方的优势资源,实现双方的合作共赢。\r\n2、乙方独家代理甲方协议合作产品(特定规格)经销区域为:全国市场(不含线上市场),乙方对协议合作产品(特定规格)享有专营权。非独家代理部分产品以协议约定经销区域为准。\r\n3、本协议有效期从2027年1月1日至2029年12月31日止。协议中已列明首个合作年度内每一个独立品规的任务量。自第二个合作年度起,双方于上年度10月31日前,完成合作机制评估协商,并书面确认下一年度各品规年度任务量。双方就合作机制或年度任务量未能达成一致意见的,双方均有权解除本协议。\r\n4、促销及价格调整机制:因销售政策发生变化,或基于市场推广、渠道拓展等经营安排,甲方可依据其母公司关联交易管理制度等相关规定,单独履行内部审议程序;审议通过后甲方可就本协议项下产品开展相关活动。具体方案以双方另行签署的补充协议为准。\r\n5、结算方式:乙方支付100%预付款后甲方发货。\r\n(四)交易总金额\r\n双方根据生产经营实际需求约定了合作产品预计供货量,未来年度交易金额根据市场销售情况协商确定。', 'effect': '恒昌医药作为国内医药流通领域的优秀企业,与优质的中小连锁药店、单体药店及基层医疗卫生机构形成了深入的合作关系,并建立了覆盖全国市场的营销网络。恒昌医药在院外医药零售渠道市场的覆盖广度与密度、终端配送效率、医药健康产品的销售能力与公司以湖南省为主要销售区域的营销网络结构形成互补,很好的弥补公司在销售渠道领域的短板,为双方后续的业务协同奠定良好基础,助力公司打开全国市场,提升公司营收规模。本次所审议的日常关联交易为公司的正常经营活动所需,在后续业务合作过程中,遵循平等、公允、自愿的市场原则,协议内容明确,不存在损害公司及股东特别是中小股东利益的情形', 'is_abolished': None, 'remark': None, 'recent_1d_change_pct': 2.071, 'recent_20d_change_pct': None, 'last_year_revenue': None, 'operating_revenue': None, 'amount_to_revenue_pct': None}

券商业绩月报（broker_monthly）
total: 38
{'code': '000166', 'name': '申万宏源', 'end_date': '2020-07-31', 'net_profit': 83400.0, 'net_profit_yoy': 174.640234465, 'net_profit_qoq': -11.039051083212, 'accum_net_profit': 602126.0, 'accum_net_profit_yoy': 87.9494078648, 'operating_income': 184727.0, 'operating_income_yoy': 133.3383859436, 'operating_income_qoq': -0.414027332273, 'accum_operating_income': 1124689.0, 'accum_operating_income_yoy': 47.0993149162, 'net_assets': 8117332.0, 'net_assets_yoy': 5.5633800436}
{'code': '000686', 'name': '东北证券', 'end_date': '2020-07-31', 'net_profit': 20442.21, 'net_profit_yoy': 289.9785954657, 'net_profit_qoq': 50.119076206569, 'accum_net_profit': 92388.63, 'accum_net_profit_yoy': 54.009182344, 'operating_income': 57457.74, 'operating_income_yoy': 149.2400828172, 'operating_income_qoq': 32.640800770113, 'accum_operating_income': 246496.24, 'accum_operating_income_yoy': 30.0074682914, 'net_assets': 1630243.92, 'net_assets_yoy': 6.2625421555}
```

## 接口示例（DataFrame）

```python
from em import df_stock_company_event_em
from em.domain.queries import StockCompanyEventQuery

print("公司动态（calendar）")
df = df_stock_company_event_em(StockCompanyEventQuery(dataset="calendar", date="20261210"))
print(df.to_string(na_rep="None"))

print()
print("重大合同（major_contract）")
df = df_stock_company_event_em(
    StockCompanyEventQuery(dataset="major_contract", start_date="20261201", end_date="20261211")
)
print(df.to_string(na_rep="None"))

print()
print("券商业绩月报（broker_monthly）")
df = df_stock_company_event_em(StockCompanyEventQuery(dataset="broker_monthly", date="20200731"))
print(df.to_string(na_rep="None"))
```

## 数据示例（DataFrame）

```text
公司动态（calendar）
          交易日      代码    简称  事件类型 事件代码                                                                                                                                                                                                                                                                                                                                                                                                内容
0  2026-12-10  000032  深桑达A  资产重组   01  为深入贯彻国务院国资委关于推动央企专业化整合的要求,坚定落实中国电子信息产业集团有限公司“1355”发展战略,公司计划实施专业化整合,以内部增资及内部协议转让相结合的方式整合内部资源,打造专业化子公司。本次专业化整合不涉及公司合并财务报表范围的变更,不涉及对外投资。本次专业化整合涉及洁净系统产品、水处理、智能工厂、海外业务四个方向,共包含八项事项。桑达国际工程(深圳)有限公司(曾用名:深圳中电桑飞智能照明科技有限公司,以下简称“桑达国际(深圳)”)为公司全资子公司,主要从事智能照明系统研发与系统集成、合同能源管理、节能技术评估与推广、智慧城市应用系统解决方案及相关产品的研发与销售、运营服务等。近年来已无增量业务,经营持续亏损。为盘活低效无效资产,优化业务布局,公司拟以非公开协议方式向桑达国际转让所持桑达国际(深圳)100%股权,转让价格7,135.06万元。
1  2026-12-10  000032  深桑达A  资产重组   01                               为深入贯彻国务院国资委关于推动央企专业化整合的要求,坚定落实中国电子信息产业集团有限公司“1355”发展战略,公司计划实施专业化整合,以内部增资及内部协议转让相结合的方式整合内部资源,打造专业化子公司。本次专业化整合不涉及公司合并财务报表范围的变更,不涉及对外投资。本次专业化整合涉及洁净系统产品、水处理、智能工厂、海外业务四个方向,共包含八项事项。桑达国际有限公司为公司全资子公司,是公司国际业务统一运营平台。为加快海外市场拓展,建立合规、专业、高效的海外业务管理体系,加强风险管控并提升国际品牌影响力,公司拟以自有或自筹资金现金出资5,400万元人民币,对桑达国际进行增资。增资完成后,桑达国际的注册资本将从720万港币增至约7,080万港币(按实际出资配发新股时汇率折算,最终以香港公司注册处登记为准)。

重大合同（major_contract）
       代码    简称    合同名称  合同类型                                                   合同对方  对方关联关系                签署方 签署方关联关系          合同金额    年份  签署日期        公告日期        更新日期                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   内容                                                                                                                                                                                                                                                                                 合同影响  是否废止    备注  公告后 1 日涨跌幅 公告后 20 日涨跌幅 最近一年营业收入  营业收入 合同金额占营收比例
0  688297  中无人机  产品销售合同  销售合同                                           中航技进出口有限责任公司    参股股东  中航(成都)无人机系统股份有限公司    公司本身  3.700000e+09  2026  None  2026-12-10  2026-12-10                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          (一)合同金额:约37亿元人民币(含税)\r\n(二)履行期限:按照合同约定履行\r\n(三)合同生效条件:经双方盖章及授权代表签字并经公司股东会审议通过后生效\r\n(四)其他条款:对技术状态、交付验收要求、支付方式及支付进度安排、违约责任、合同纠纷的处理等条款做了明确的规定                                                                     (一)本次交易属于公司日常经营活动相关合同,是基于公司正常生产、经营活动所必要的,对公司长远发展有着积极的影响,不会对公司持续经营能力、盈利能力及资产独立性等产生不利影响。(二)本次签订的合同金额约37亿元人民币(含税),约占公司最近一个会计年度经审计的营业收入的108.57%。若本销售合同顺利履行,将对合同履行年度的公司经营业绩产生积极影响,具体情况将根据合同履行情况以及企业会计准则、公司会计政策相关规定确认。  None  None       1.347        None     None  None      None
1  000590  古汉医药  合作销售协议  合作协议  湖南恒昌医药集团股份有限公司,恒昌医药(重庆)有限公司,恒昌医药(郑州)有限公司,天津和治恒昌医药有限公司  其它关联关系           古汉中药有限公司   全资子公司          None  2026  None  2026-12-09  2026-12-09  (一)协议主体\r\n甲方(供应方):古汉中药有限公司\r\n乙方1(销售方):湖南恒昌医药集团股份有限公司\r\n乙方2(销售方):恒昌医药(重庆)有限公司\r\n乙方3(销售方):恒昌医药(郑州)有限公司\r\n乙方4(销售方):天津和治恒昌医药有限公司\r\n乙方1、乙方2、乙方3、乙方4,以下合称“乙方”。\r\n(二)交易内容\r\n中药公司根据日常生产经营需要,向乙方销售特定品规的合作产品。\r\n(三)合作产品、规格、含税结算价格、定价原则、销售区域及协议年度计算方式\r\n1、乙方经销甲方产品规格、含税及运费结算价格在协议中已确定(包含古汉养生精口服液和片剂、乌丹降脂颗粒、健肾壮腰丸、锁精丸等14个产品规格,下简称“合作产品”)。本协议中的甲方合作产品遵循市场导向定价原则,通过充分协商确定的供货价格,其中:省内销售特定品规的古汉养生精口服液的价格,甲方按成本加成法并参照给予其他经销商同等的结算价格和销售政策执行;省外销售特定品规的古汉养生精口服液及特定渠道品规的价格,甲方以实际成本(生产、运营成本)为基础,加上合理的推广利润(匹配新市场风险与行业水平)确定价格。重塑价格体系是为了拓展新市场创造条件,助力甲方产品打开全国市场,充分发挥双方的优势资源,实现双方的合作共赢。\r\n2、乙方独家代理甲方协议合作产品(特定规格)经销区域为:全国市场(不含线上市场),乙方对协议合作产品(特定规格)享有专营权。非独家代理部分产品以协议约定经销区域为准。\r\n3、本协议有效期从2027年1月1日至2029年12月31日止。协议中已列明首个合作年度内每一个独立品规的任务量。自第二个合作年度起,双方于上年度10月31日前,完成合作机制评估协商,并书面确认下一年度各品规年度任务量。双方就合作机制或年度任务量未能达成一致意见的,双方均有权解除本协议。\r\n4、促销及价格调整机制:因销售政策发生变化,或基于市场推广、渠道拓展等经营安排,甲方可依据其母公司关联交易管理制度等相关规定,单独履行内部审议程序;审议通过后甲方可就本协议项下产品开展相关活动。具体方案以双方另行签署的补充协议为准。\r\n5、结算方式:乙方支付100%预付款后甲方发货。\r\n(四)交易总金额\r\n双方根据生产经营实际需求约定了合作产品预计供货量,未来年度交易金额根据市场销售情况协商确定。  恒昌医药作为国内医药流通领域的优秀企业,与优质的中小连锁药店、单体药店及基层医疗卫生机构形成了深入的合作关系,并建立了覆盖全国市场的营销网络。恒昌医药在院外医药零售渠道市场的覆盖广度与密度、终端配送效率、医药健康产品的销售能力与公司以湖南省为主要销售区域的营销网络结构形成互补,很好的弥补公司在销售渠道领域的短板,为双方后续的业务协同奠定良好基础,助力公司打开全国市场,提升公司营收规模。本次所审议的日常关联交易为公司的正常经营活动所需,在后续业务合作过程中,遵循平等、公允、自愿的市场原则,协议内容明确,不存在损害公司及股东特别是中小股东利益的情形  None  None       2.071        None     None  None      None

券商业绩月报（broker_monthly）
       代码    简称       统计月份末     当月净利润       净利润同比      净利润环比      累计净利润    累计净利润同比     当月营业收入      营业收入同比     营业收入环比      累计营业收入   累计营业收入同比         净资产     净资产同比
0  000166  申万宏源  2020-07-31  83400.00  174.640234 -11.039051  602126.00  87.949408  184727.00  133.338386  -0.414027  1124689.00  47.099315  8117332.00  5.563380
1  000686  东北证券  2020-07-31  20442.21  289.978595  50.119076   92388.63  54.009182   57457.74  149.240083  32.640801   246496.24  30.007468  1630243.92  6.262542
```
