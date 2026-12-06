# <接口中文名>

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`<填写实际源码路径>`

> 数据示例须遵循[维护规范](data-samples.md)，以 [stock_kline_em.md](eastmoney/ashare_stocks/stock_kline_em.md) 为主要排版参考：真实数据、简短调用、每条领域记录一行、完整中文表格。宽表可分栏但不删字段；来源在代码块外说明。模板占位内容不得进入正式文档。

## 接口名称

`<name>_em` / `df_<name>_em`：<一句话说明>

## 目标地址

- <https://quote.eastmoney.com/sz000001.html#fullScreenChart>

优先填写东方财富对应页面；找不到明确页面时，填写该接口的具体文档链接，不要填仓库首页。

## 描述

<数据来源、报表名、对应上游同类接口、返回模型、是否自动翻页，以及与上游的已知差异。>

描述里用反引号点名的代码事实会被 `pytest tests/guards` 校验：`fNN` 字段、`RPT_*` 报表、主机名、`*_em` 接口名、异常类、`klt=` / `fqt=` / `rc=` 与上游错误码必须能在 config、接口源码、catalog 或 `em.core.errors` 中找到锚点。

## 限量 / 参数规则

<分页上限、日期规则、代码校验、单位、排序、查无数据行为等。>

## 输入参数 `<Query>`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `<param>` | `<type>` | 否 | `<default>` | <说明> |

## 输出参数 `<Model / Page>`

| 名称 | 类型 | 单位 | 描述 |
| --- | --- | --- | --- |
| `<field>` | `<type>` | <单位或 —> | <说明（上游列）> |

## DataFrame 列

`df_<name>_em` 的中文列名与顺序：...

## 接口示例（领域模型）

```python
from em import <name>_em
from em.domain.queries import <Query>

page = <name>_em(<Query>())
print(page.total)
```

## 数据示例（领域模型）

```text
<两条真实领域记录，每条一行；只含业务输出，不放采集日志；不足两条如实展示>
```

## 接口示例（DataFrame）

```python
from em import df_<name>_em
from em.domain.queries import <Query>

df = df_<name>_em(<Query>())
```

## 数据示例（DataFrame）

```text
<两行真实 DataFrame，默认中文列与返回字段完整对应；宽表按列分栏，不删字段>
```
