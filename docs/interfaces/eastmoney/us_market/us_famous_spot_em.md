# 知名美股行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/us_market/us_famous_spot/us_famous_spot_em.py`

## 接口名称

`us_famous_spot_em` / `df_us_famous_spot_em`：知名美股六类行情：科技/金融/医药食品/媒体/汽车能源/制造零售，代码 f13.f12、美元

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#us_wellknown>

## 描述

东方财富知名美股六类实时行情。`category` 支持 `tech` 科技类 / `finance` 金融类 / `medical_food` 医药食品类 / `media` 媒体类 / `auto_energy` 汽车能源类 / `manufacturing_retail` 制造零售类，亦接受对应六类中文名；非法类别显式报错。上游 `diff` 为以索引为键的 dict，映射时按数字索引顺序展开并保留全部记录。代码由 `f13.f12` 组成（如 `105.GRPN`），可直接查询 K 线；`fltt=2` 返回原值，价格、涨跌额、开高低收与总市值单位为美元，涨跌幅为百分数，市盈率为倍。六类实测总数分别为 29/20/15/4/17/19 只，单页最多 500 条，页面总数与 `total` 不一致时抛 `IncompleteSnapshotError`。

## 限量 / 参数规则

上游单页返回一类（单页上限 500 只、np=2、fltt=2）；无自动翻页。`category` 接受英文键或六类中文名，非法值在本地报错；空数据返回空页并保留 12 列字段定义。列表不输出成交量/成交额等未核实列；`"-"` 或缺字段映射为 `None`。

## 输入参数 `UsFamousSpotQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `category` | `str` | 否 | `"tech"` | tech/finance/medical_food/media/auto_energy/manufacturing_retail 或六类中文名 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `fields` | `tuple[str, ...]` | — | 当前 dataset 的领域字段顺序 |
| `total` | `int` | — | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | — | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

12 列完整中文列：序号、名称、最新价（美元）、涨跌额（美元）、涨跌幅（%）、开盘价（美元）、最高价（美元）、最低价（美元）、昨收价（美元）、总市值（美元）、市盈率（倍）、代码（secid）；空结果保留全部列头，传 `columns={"code": "代码"}` 可按领域字段覆盖列名。

## 接口示例（领域模型）

```python
from em import us_famous_spot_em
from em.domain.queries import UsFamousSpotQuery

page = us_famous_spot_em(UsFamousSpotQuery(category="tech"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）

> 来源：东方财富 clist（69.push2），采集于 2026-12-13；六类目录全量响应，共 29/20/15/4/17/19 只。[原始请求与响应](../../../../tests/fixtures/eastmoney/us_famous_spot_live.json)。

```text
知名美股-科技类（tech）
total: 29
{'sequence': 1, 'name': 'Groupon Inc-A', 'price': 11.85, 'change': 1.31, 'change_pct': 12.43, 'open': 10.7, 'high': 11.93, 'low': 10.41, 'pre_close': 10.54, 'total_market_cap': 474073565.0, 'pe': -56.73, 'code': '105.GRPN'}
{'sequence': 2, 'name': '易趣', 'price': 105.62, 'change': 4.2, 'change_pct': 4.14, 'open': 104.435, 'high': 106.0, 'low': 102.74, 'pre_close': 101.42, 'total_market_cap': 46367180000.0, 'pe': 22.09, 'code': '105.EBAY'}

知名美股-金融类（finance）
total: 20
{'sequence': 1, 'name': '高盛', 'price': 792.53, 'change': 1.89, 'change_pct': 0.24, 'open': 788.0, 'high': 804.87, 'low': 785.79, 'pre_close': 790.64, 'total_market_cap': 228593060065.0, 'pe': 10.31, 'code': '106.GS'}
{'sequence': 2, 'name': '美国银行', 'price': 45.33, 'change': 0.01, 'change_pct': 0.02, 'open': 45.08, 'high': 45.935, 'low': 45.028, 'pre_close': 45.32, 'total_market_cap': 312786474242.0, 'pe': 9.7, 'code': '106.BAC'}

知名美股-医药食品类（medical_food）
total: 15
{'sequence': 1, 'name': '百特国际', 'price': 25.59, 'change': 0.48, 'change_pct': 1.91, 'open': 25.2, 'high': 26.08, 'low': 25.2, 'pre_close': 25.11, 'total_market_cap': 13238940131.0, 'pe': -18.31, 'code': '106.BAX'}
{'sequence': 2, 'name': '美敦力', 'price': 91.3, 'change': 1.44, 'change_pct': 1.6, 'open': 89.64, 'high': 93.555, 'low': 89.64, 'pre_close': 89.86, 'total_market_cap': 111969895455.0, 'pe': 16.81, 'code': '106.MDT'}

知名美股-媒体类（media）
total: 4
{'sequence': 1, 'name': '智利CCU', 'price': 9.48, 'change': 0.22, 'change_pct': 2.38, 'open': 9.46, 'high': 9.653, 'low': 9.43, 'pre_close': 9.26, 'total_market_cap': 1751443613.0, 'pe': 15.3, 'code': '106.CCU'}
{'sequence': 2, 'name': '康卡斯特', 'price': 26.38, 'change': 0.1, 'change_pct': 0.38, 'open': 26.23, 'high': 26.91, 'low': 26.13, 'pre_close': 26.28, 'total_market_cap': 93675547117.0, 'pe': 8.28, 'code': '105.CMCSA'}

知名美股-汽车能源类（auto_energy）
total: 17
{'sequence': 1, 'name': '福特汽车', 'price': 11.67, 'change': 0.26, 'change_pct': 2.28, 'open': 11.51, 'high': 11.89, 'low': 11.49, 'pre_close': 11.41, 'total_market_cap': 46600847828.0, 'pe': -5.98, 'code': '106.F'}
{'sequence': 2, 'name': '丰田汽车(ADR)', 'price': 209.44, 'change': 2.85, 'change_pct': 1.38, 'open': 209.2, 'high': 211.08, 'low': 208.97, 'pre_close': 206.59, 'total_market_cap': 246683611723.0, 'pe': 9.37, 'code': '106.TM'}

知名美股-制造零售类（manufacturing_retail）
total: 19
{'sequence': 1, 'name': 'GE航空航天', 'price': 346.19, 'change': 11.19, 'change_pct': 3.34, 'open': 341.0, 'high': 349.15, 'low': 340.005, 'pre_close': 335.0, 'total_market_cap': 357736101531.0, 'pe': 39.3, 'code': '106.GE'}
{'sequence': 2, 'name': '国际纸业', 'price': 30.31, 'change': 0.79, 'change_pct': 2.68, 'open': 30.03, 'high': 30.94, 'low': 29.915, 'pre_close': 29.52, 'total_market_cap': 16052252987.0, 'pe': -4.64, 'code': '106.IP'}
```

## 接口示例（DataFrame）

```python
from em import df_us_famous_spot_em
from em.domain.queries import UsFamousSpotQuery

df = df_us_famous_spot_em(UsFamousSpotQuery(category="tech"))
```

## 数据示例（DataFrame）

```text
知名美股-科技类（tech）
   序号             名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）       总市值（美元）  市盈率（倍） 代码（secid）
0   1  Groupon Inc-A    11.85     1.31   12.43   10.700    11.93    10.41    10.54  4.740736e+08  -56.73  105.GRPN
1   2             易趣   105.62     4.20    4.14  104.435   106.00   102.74   101.42  4.636718e+10   22.09  105.EBAY

知名美股-金融类（finance）
   序号    名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）       总市值（美元）  市盈率（倍） 代码（secid）
0   1    高盛   792.53     1.89    0.24   788.00  804.870  785.790   790.64  2.285931e+11   10.31    106.GS
1   2  美国银行    45.33     0.01    0.02    45.08   45.935   45.028    45.32  3.127865e+11    9.70   106.BAC

知名美股-医药食品类（medical_food）
   序号    名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）       总市值（美元）  市盈率（倍） 代码（secid）
0   1  百特国际    25.59     0.48    1.91    25.20   26.080    25.20    25.11  1.323894e+10  -18.31   106.BAX
1   2   美敦力    91.30     1.44    1.60    89.64   93.555    89.64    89.86  1.119699e+11   16.81   106.MDT

知名美股-媒体类（media）
   序号     名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）       总市值（美元）  市盈率（倍）  代码（secid）
0   1  智利CCU     9.48     0.22    2.38     9.46    9.653     9.43     9.26  1.751444e+09   15.30    106.CCU
1   2   康卡斯特    26.38     0.10    0.38    26.23   26.910    26.13    26.28  9.367555e+10    8.28  105.CMCSA

知名美股-汽车能源类（auto_energy）
   序号         名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）       总市值（美元）  市盈率（倍） 代码（secid）
0   1       福特汽车    11.67     0.26    2.28    11.51    11.89    11.49    11.41  4.660085e+10   -5.98     106.F
1   2  丰田汽车(ADR)   209.44     2.85    1.38   209.20   211.08   208.97   206.59  2.466836e+11    9.37    106.TM

知名美股-制造零售类（manufacturing_retail）
   序号      名称  最新价（美元）  涨跌额（美元）  涨跌幅（%）  开盘价（美元）  最高价（美元）  最低价（美元）  昨收价（美元）       总市值（美元）  市盈率（倍） 代码（secid）
0   1  GE航空航天   346.19    11.19    3.34   341.00   349.15  340.005   335.00  3.577361e+11   39.30    106.GE
1   2    国际纸业    30.31     0.79    2.68    30.03    30.94   29.915    29.52  1.605225e+10   -4.64    106.IP
```

> 黄金样本：`tests/fixtures/eastmoney/us_famous_spot_live.json` ｜ 最近人工校验：2026-12-18
