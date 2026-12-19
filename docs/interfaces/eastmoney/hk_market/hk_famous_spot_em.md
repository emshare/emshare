# 知名港股行情接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/hk_market/hk_famous_spot/hk_famous_spot_em.py`

## 接口名称

`hk_famous_spot_em` / `df_hk_famous_spot_em`：知名港股实时行情快照（价格与成交额港元、成交量股，单页上限 100 条自动翻完）

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#hk_wellknown>

## 描述

查询东方财富行情中心知名港股实时行情列表，对应上游板块 `b:DLMK0106`。走 push2 子域的 clist 接口，按上游单页上限翻完两页（实测 111 只），并校验总数、页长与代码唯一；返回 `HkStockListPage`，items 为 `HkQuote`。价格按上游 3 位小数位还原，价格与成交额单位为港元，成交量单位为股；停牌或无成交时上游返回 `"-"`，映射为 `None`。上游响应含额外字段，公开模型只保留已核对的 11 项行情字段。

## 限量 / 参数规则

上游单页上限 100 条，实测 total=111（第 1 页 100 条、第 2 页 11 条），应用层自动翻完并校验代码唯一，条数或身份不一致时抛 `IncompleteSnapshotError`。接口无业务筛选参数，仅保留 `query` 与 `settings`。字段按 key 映射，不按位置套用上游列；上游裸主机直连受限时由项目 `HttpClient` 代理/主机策略访问。

## 输入参数 `HkFamousSpotQuery`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `query` | `HkFamousSpotQuery \| None` | 否 | `None` | 无业务筛选参数，仅用于统一查询签名 |
| `settings` | `Settings \| None` | 否 | `None` | 留空从环境变量读取 |

## 输出参数

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `total` | `int` | — | 该范围港股总数 |
| `items` | `tuple[HkQuote, ...]` | — | 本页港股 |

`HkQuote` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 港股代码（5 位） |
| `name` | `str` | — | 证券简称 |
| `price` | `float \| None` | 港元 | 最新价 |
| `change_pct` | `float \| None` | % | 涨跌幅 |
| `change` | `float \| None` | 港元 | 涨跌额 |
| `open` | `float \| None` | 港元 | 今开 |
| `high` | `float \| None` | 港元 | 最高 |
| `low` | `float \| None` | 港元 | 最低 |
| `pre_close` | `float \| None` | 港元 | 昨收 |
| `volume` | `float \| None` | 股 | 成交量（单位股，不是手） |
| `turnover` | `float \| None` | 港元 | 成交额 |

## DataFrame 列

复用港股列表的 11 列中文名：代码、名称、最新价、涨跌额、涨跌幅、今开、最高、最低、昨收、成交量、成交额；价格与成交额为港元，成交量为股，空结果保留列头。`columns={"price": "最新价（港元）"}` 可按领域字段覆盖列名。

## 字段映射

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `f12` | — | 港股代码（5 位） |
| `name` | `f14` | — | 证券简称 |
| `price` | `f2` | 港元 | 最新价 |
| `change_pct` | `f3` | % | 涨跌幅 |
| `change` | `f4` | 港元 | 涨跌额 |
| `open` | `f17` | 港元 | 今开 |
| `high` | `f15` | 港元 | 最高 |
| `low` | `f16` | 港元 | 最低 |
| `pre_close` | `f18` | 港元 | 昨收 |
| `volume` | `f5` | 股 | 成交量 |
| `turnover` | `f6` | 港元 | 成交额 |

## 接口示例（领域模型）

```python
from em import hk_famous_spot_em
from em.domain.queries import HkFamousSpotQuery

page = hk_famous_spot_em(HkFamousSpotQuery())
print(page.total, len(page.items))
for q in page.items[:3]:
    print(q.code, q.name, q.price, q.change_pct)
```

## 数据示例（领域模型）

> 来源：东方财富行情中心，采集于 2026-12-18。[原始请求与响应](../../../../tests/fixtures/eastmoney/hk_famous_spot_live.json)。

```text
知名港股（famous）
total: 111
HkQuote(code='02513', name='智谱', price=502.5, change_pct=5.61, change=26.7, open=487.0, high=508.0, low=480.0, pre_close=475.8, volume=4350484.0, turnover=2153984448.0)
HkQuote(code='00100', name='MINIMAX-W', price=225.8, change_pct=4.93, change=10.6, open=222.2, high=230.0, low=218.8, pre_close=215.2, volume=8033488.0, turnover=1811702352.0)
```

## 接口示例（DataFrame）

```python
from em import df_hk_famous_spot_em
from em.domain.queries import HkFamousSpotQuery

df = df_hk_famous_spot_em(HkFamousSpotQuery())
```

## 数据示例（DataFrame）

```text
知名港股（famous）
      代码         名称    最新价   涨跌额   涨跌幅     今开     最高     最低     昨收        成交量           成交额
0  02513         智谱  502.5  26.7  5.61  487.0  508.0  480.0  475.8  4350484.0  2.153984e+09
1  00100  MINIMAX-W  225.8  10.6  4.93  222.2  230.0  218.8  215.2  8033488.0  1.811702e+09
```

> 黄金样本：`tests/fixtures/eastmoney/hk_famous_spot_live.json` ｜ 最近人工校验：2026-12-18
