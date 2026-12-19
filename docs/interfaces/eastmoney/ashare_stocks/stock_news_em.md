# 东方财富资讯接口

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`src/em/channels/eastmoney/ashare_stocks/stock_news/stock_news_em.py`

## 接口名称

`stock_news_em` / `df_stock_news_em`：东方财富资讯：财经早餐、全球财经快讯与个股新闻搜索；由 dataset 和 keyword 选择来源

## 目标地址

- <https://finance.eastmoney.com/>

## 描述

数据来自东方财富资讯接口：财经早餐按 200 条/页从第 1 页翻到不足 200 条的末页，全球快讯固定取最近 200 条，个股新闻按关键词搜索最多 100 条。标题、摘要和正文中的 `<em>` 高亮标签会被清理，空结果保留固定中文列。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `breakfast` | 财经早餐 | 200 条/页，自动翻到末页（实测 722 条） |
| `global` | 全球财经快讯 | 最近 200 条 |
| `stock` | 个股新闻 | 必须提供 `keyword`，最多 100 条搜索命中 |

## 限量 / 参数规则

财经早餐按 200 条/页翻到末页；全球快讯取最近 200 条；个股新闻按关键词搜索，最多 100 条。标题和正文中的 `<em>` 高亮标签已清理；空结果保留全部列头。

## 输入参数

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `dataset` | `str` | 否 | `"breakfast"` | breakfast 财经早餐 / global 全球财经快讯 / stock 个股新闻 |
| `keyword` | `str \| None` | 否 | `None` | 个股新闻关键词；stock dataset 必填 |

## 输出参数

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游记录总数 |
| `items` | `tuple[DataRecord, ...]` | 翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取 |

## DataFrame 列

按 `dataset` 输出完整中文列：breakfast 6 列、global 5 列、stock 6 列，顺序与 `fields` 一致。

## 字段映射

字段表由 `application.dataset_fields.DATASETS` 的正式映射生成；资讯时间为上游原始时间字符串。

### breakfast

上游：公开资讯接口。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `code` | — | 资讯代码 |
| `published_at` | `showTime` | — | 发布时间 |
| `title` | `title` | — | 标题（已清理高亮标签） |
| `summary` | `summary` | — | 摘要（已清理高亮标签） |
| `media_name` | `mediaName` | — | 媒体名称 |
| `url` | `url` | — | 原文链接 |

### global

上游：公开资讯接口。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `code` | — | 资讯代码 |
| `published_at` | `showTime` | — | 发布时间 |
| `title` | `title` | — | 标题 |
| `summary` | `summary` | — | 摘要 |
| `stock_list` | `stockList` | — | 关联证券，逗号分隔 |

### stock

上游：公开资讯接口。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `code` | `code` | — | 资讯代码 |
| `published_at` | `date` | — | 发布时间 |
| `title` | `title` | — | 标题（已清理高亮标签） |
| `content` | `content` | — | 正文（已清理高亮标签） |
| `media_name` | `mediaName` | — | 媒体名称 |
| `url` | `url` | — | 原文链接 |

## 接口示例（领域模型）

```python
from em import stock_news_em
from em.domain.queries import StockNewsQuery

page = stock_news_em(StockNewsQuery(dataset="breakfast"))
print(page.fields, page.total)
print(page.items[0].as_dict())
```

## 数据示例（领域模型）


```text
财经早餐（breakfast）
total: 722
{'code': '202612133954365522', 'published_at': '2026-12-14 06:00:11', 'title': '东方财富财经早餐 12月14日周一', 'summary': '【东方财富财经早餐 12月14日周一】1、二十国集团主要经济体领导人在迈阿密举行年度峰会。2、华为徐直军：华为2026年营收有望破万亿，昇腾五年或增十倍。3、多个指数编制方案迎修订，今日起实施。', 'media_name': '东方财富Choice数据', 'url': 'https://finance.eastmoney.com/news/1353,202612133954365522.html'}
{'code': '202612103952674688', 'published_at': '2026-12-11 06:00:05', 'title': '东方财富财经早餐 12月11日周五', 'summary': '【东方财富财经早餐 12月11日周五】1、中央经济工作会议在北京举行。2、知情人士：DeepSeek计划在明年2月初前提交IPO文件。3、美国11月CPI同比增长3.7%，符合市场预期。', 'media_name': '东方财富Choice数据', 'url': 'https://finance.eastmoney.com/news/1344,202612103952674688.html'}

全球财经快讯（global）
total: 200
{'code': '202612143954440459', 'published_at': '2026-12-14 08:10:52', 'title': '日经225指数上涨2.1%', 'summary': '日经225指数上涨2.1%，至58,752.82点。', 'stock_list': ''}
{'code': '202612143954433484', 'published_at': '2026-12-14 08:10:09', 'title': '全球网安风险警报不断 AI+网安产业有望进入加速布局阶段', 'summary': '【全球网安风险警报不断 AI+网安产业有望进入加速布局阶段】上周早些时候，英国头部零售理财平台HargreavesLansdown披露，数百万客户个人信息遭未授权第三方窃取；雀巢公司周四证实，黑客获取部分员工与客户资料，相关调查正在推进。上月末，英国就业与养老金部遭到黑客攻击，通用福利金、个人独立补助等线上服务临时下线。', 'stock_list': '0.300369,0.300386'}

个股新闻（stock）
total: 59
{'code': '202612103952411853', 'published_at': '2026-12-10 17:47:00', 'title': '白酒概念上涨3.18%，6股主力资金净流入超亿元', 'content': '7.22 000995 皇台酒业 1.56 23.92 352.49 0.49 000596 古井贡酒 3.68 1.69 339.41 0.41 600155 华创云信 0.84 1.21 238.91 1.87 603779 威龙股份 4.50 3.52 224.46 3.09 603777', 'media_name': '证券时报网', 'url': 'https://finance.eastmoney.com/a/202612103952411853.html'}
{'code': '202612113953326196', 'published_at': '2026-12-11 11:32:30', 'title': '门店越开越像的新鲜零食赛道：分化藏在产品背后', 'content': '来伊份（603777.SH）方面对财联社记者表示，口味并非研发端闭门敲定，而是由消费者参与共创：门店店员收集一线反馈，结合会员试吃、内部盲测反复调校。“像牙签牛肉，最初设定八分辣，经过多轮试吃调整至六分，更贴合本地口味，复购表现更好。”', 'media_name': '财联社', 'url': 'https://finance.eastmoney.com/a/202612113953326196.html'}
```

## 接口示例（DataFrame）

```python
from em import df_stock_news_em
from em.domain.queries import StockNewsQuery

df = df_stock_news_em(StockNewsQuery(dataset="breakfast"))
```

## 数据示例（DataFrame）

```text
财经早餐（breakfast）
                 资讯代码                 发布时间                 标题                                                                                                 摘要          媒体名称                                                               链接
0  202612133954365522  2026-12-14 06:00:11  东方财富财经早餐 12月14日周一  【东方财富财经早餐 12月14日周一】1、二十国集团主要经济体领导人在迈阿密举行年度峰会。2、华为徐直军：华为2026年营收有望破万亿，昇腾五年或增十倍。3、多个指数编制方案迎修订，今日起实施。  东方财富Choice数据  https://finance.eastmoney.com/news/1353,202612133954365522.html
1  202612103952674688  2026-12-11 06:00:05  东方财富财经早餐 12月11日周五      【东方财富财经早餐 12月11日周五】1、中央经济工作会议在北京举行。2、知情人士：DeepSeek计划在明年2月初前提交IPO文件。3、美国11月CPI同比增长3.7%，符合市场预期。  东方财富Choice数据  https://finance.eastmoney.com/news/1344,202612103952674688.html

全球财经快讯（global）
                 资讯代码                 发布时间                            标题                                                                                                                                                                 摘要               关联证券
0  202612143954440459  2026-12-14 08:10:52                 日经225指数上涨2.1%                                                                                                                                         日经225指数上涨2.1%，至58,752.82点。
1  202612143954433484  2026-12-14 08:10:09  全球网安风险警报不断 AI+网安产业有望进入加速布局阶段  【全球网安风险警报不断 AI+网安产业有望进入加速布局阶段】上周早些时候，英国头部零售理财平台HargreavesLansdown披露，数百万客户个人信息遭未授权第三方窃取；雀巢公司周四证实，黑客获取部分员工与客户资料，相关调查正在推进。上月末，英国就业与养老金部遭到黑客攻击，通用福利金、个人独立补助等线上服务临时下线。  0.300369,0.300386

个股新闻（stock）
                 资讯代码                 发布时间                        标题                                                                                                                                                    正文   媒体名称                                                       链接
0  202612103952411853  2026-12-10 17:47:00  白酒概念上涨3.18%，6股主力资金净流入超亿元  7.22 000995 皇台酒业 1.56 23.92 352.49 0.49 000596 古井贡酒 3.68 1.69 339.41 0.41 600155 华创云信 0.84 1.21 238.91 1.87 603779 威龙股份 4.50 3.52 224.46 3.09 603777  证券时报网  https://finance.eastmoney.com/a/202612103952411853.html
1  202612113953326196  2026-12-11 11:32:30    门店越开越像的新鲜零食赛道：分化藏在产品背后                                来伊份（603777.SH）方面对财联社记者表示，口味并非研发端闭门敲定，而是由消费者参与共创：门店店员收集一线反馈，结合会员试吃、内部盲测反复调校。“像牙签牛肉，最初设定八分辣，经过多轮试吃调整至六分，更贴合本地口味，复购表现更好。”    财联社  https://finance.eastmoney.com/a/202612113953326196.html
```

> 黄金样本：`tests/fixtures/eastmoney/stock_news_live.json` ｜ 最近人工校验：2026-12-13
