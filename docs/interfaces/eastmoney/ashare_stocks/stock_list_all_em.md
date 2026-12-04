# 沪深京 A 股全市场快照接口（全量翻页）

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/application/market_data.py`（`stock_list_all_em`）

## 接口名称

`stock_list_all_em` / `df_stock_list_all_em`：沪深京 A 股**全市场快照**——单次调用返回全部约 5580 只，无需调用方翻页。

## 目标地址

- <https://quote.eastmoney.com/center/gridlist.html#hs_a_board>

## 描述

在 `stock_list_em` 单页能力之上的应用层组合（无单一下游 akshare 对应）：首页确定 `total` 后按 5 线程并发翻页拉取全部约 56 页，去重合并。内置多项可靠性机制：

- **固定按代码（f12）排序**：行情字段（f3 等）盘中实时跳动，按其排序会使并发分页跨页大面积重复；代码序几乎不变，1:1 无重复。需要特定行情顺序请取完后在本地排序。
- **定向补漏**：东财多后端节点分页快照不一致表现为"替换型漂移"（相邻页码集合重叠、非末页短页），按可疑页精准重抓，不做整轮全量重试；可疑页清零仍缺码时才做一次全量兜底轮（至多 `max_rounds` 轮）。
- **旧快照定点淘汰**：某页"满页零新增"视为代理节点旧快照，淘汰该出口 IP 后重试，避免同节点反复返回旧数据。
- **输出按代码升序**：并发抓取的合并结果按 `code` 排序，保证调用方拿到稳定顺序。
- **耗时统计日志**：结束时输出直连/代理分桶请求次数与耗时、代理获取等待、失败尝试数（INFO 级，logger `em.application.market_data`）。

链路层能力（动态代理路由、最少在飞 IP 分发、P95 动态读超时、换 IP 重试）见 [overview](../overview.md) 与 `.env` 模板（`emshare --init-env` 生成）里的配置说明。

## 限量

- 上游单页 `pz` 上限 100，本接口内部按 100 翻页，调用方无需关心分页。
- 结果以证券代码去重；极端情况下（代理资源枯竭）仍可能缺码，此时输出 WARNING 日志且 `len(items) < total`，调用方可据此校验。
- `workers` 过高易触发代理源限频与上游封禁，默认 5 已实测均衡。

## 输入参数

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `query` | `MarketQuery \| None` | 否 | `None` | 只有 scope 生效（范围同 stock_list_em，默认 all）；sort 被忽略（内部固定 f12），page/size 由内部接管 |
| `settings` | `Settings \| None` | 否 | `None` | 留空从环境变量读取 |
| `max_rounds` | `int` | 否 | `5` | 补漏轮上限（定向重抓轮数） |
| `workers` | `int` | 否 | `5` | 翻页并发线程数（≥1） |

## 输出参数 `QuotePage`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `total` | `int` | — | 上游快照总数 |
| `items` | `tuple[Quote, ...]` | — | 全市场并集，按 code 升序 |

`Quote` 字段：

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `code` | `str` | — | 证券代码 |
| `name` | `str` | — | 证券简称 |
| `price` | `float \| None` | 元 | 最新价 |
| `change_pct` | `float \| None` | % | 涨跌幅 |
| `change` | `float \| None` | 元 | 涨跌额 |
| `main_net_inflow` | `float \| None` | 元 | 主力净流入（全市场接口不返回，恒为 None） |
| `turnover` | `float \| None` | 元 | 成交额 |
| `turnover_rate` | `float \| None` | % | 换手率 |

## 接口示例（领域模型 `QuotePage`）

```python
from em import stock_list_all_em
from em.domain.queries import MarketQuery

page = stock_list_all_em()  # 默认 5 并发、至多 5 轮补漏
kc = stock_list_all_em(MarketQuery(scope="kc"))  # 只拉科创板全量
print(page.total, len(page.items))  # 5580 5580
assert [q.code for q in page.items] == sorted(q.code for q in page.items)
```

补漏后仍缺数据时（多为代理出口不足或上游限流）抛 `IncompleteSnapshotError`，不把残缺结果当作完整快照返回；已取到的部分在异常的 `partial` 属性里（`QuotePage`，`df_` 版本同样是 `QuotePage`）：

```python
from em.core.errors import IncompleteSnapshotError

try:
    page = stock_list_all_em()
except IncompleteSnapshotError as exc:
    print(exc.fetched, exc.total)  # 已取条数 / 上游总量
    partial = exc.partial  # 需要时可明确选择使用这份不完整的数据
```

## 数据示例（领域模型）

以下为 fixture 片段（2 行）；实际调用返回全市场约 5500+ 行，按代码升序。

```
total: 2
Quote(code='600887', name='伊利股份', price=27.3, change_pct=0.22, change=0.06, main_net_inflow=None, turnover=411668717.8, turnover_rate=2.96)
Quote(code='600059', name='古越龙山', price=12.27, change_pct=10.04, change=1.12, main_net_inflow=None, turnover=1093331572.0, turnover_rate=9.87)
```

## 接口示例（`DataFrame`，主力净流入列恒为 `None`）

```python
from em import df_stock_list_all_em

df = df_stock_list_all_em()
```

## 数据示例（`DataFrame`）

```
       代码    名称    最新价    涨跌幅   涨跌额 主力净流入           成交额   换手率
0  600887  伊利股份  27.30   0.22  0.06  None  4.116687e+08  2.96
1  600059  古越龙山  12.27  10.04  1.12  None  1.093332e+09  9.87
```

## 命令行

```bash
python -m em --preset market-all            # 默认展示末 20 条
python -m em --preset market-all --head 10  # 前 10 条
python -m em --preset market-all --head 5 --tail 5  # 前 5 + 末 5
```

## 实测参考

代理正常时全量拉取约 4~5 秒；代理源质量差的时段约 25~40 秒（失败重试成本），`timing_stats` 与结束日志可定位耗时构成。
