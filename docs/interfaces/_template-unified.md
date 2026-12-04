# <统一查询接口中文名>

> 渠道：[eastmoney](../eastmoney.md) ｜ 源码：`<填写实际源码路径>`

## 接口名称

`<name>_em` / `df_<name>_em`：<一句话说明>

## 目标地址

- <https://quote.eastmoney.com/sz000001.html#fullScreenChart>

优先填写东方财富对应页面；找不到明确页面时，到 [akshare 仓库](https://github.com/akfamily/akshare) 搜索接口名，填具体文档链接，不要填仓库首页。

## 描述

<说明用 dataset 选择报表；统一返回页结构、自动翻页、错误处理与已知上游限制。必须显式写“对应 akshare `xxx`”，没有对应时写“无 akshare 对应”。>

描述里用反引号点名的代码事实会被 `pytest tests/guards` 校验：`fNN` 字段、`RPT_*` 报表、主机名、`*_em` 接口名、异常类、`klt=` / `fqt=` / `rc=` 与上游错误码必须能在 config、接口源码、catalog 或 `em.core.errors` 中找到锚点。`## dataset 与条件` 的 dataset 集合必须与 `DATASETS` 一致。

## dataset 与条件

| dataset | 数据集 | 主要条件 |
| --- | --- | --- |
| `<dataset>` | <数据集> | <可用参数> |

## 参数规则

<日期规则、代码校验、默认值、单位、排序、查无数据行为等。>

## 输入参数 `<Query>`

| 名称 | 类型 | 必填 | 默认值 | 描述 |
| --- | --- | --- | --- | --- |
| `<param>` | `<type>` | 否 | `<default>` | <说明> |

## 输出参数 `<Page>`

| 名称 | 类型 | 描述 |
| --- | --- | --- |
| `fields` | `tuple[str, ...]` | 当前 dataset 的领域字段顺序 |
| `total` | `int` | 上游总数 |
| `items` | `<item type>` | 全部记录 |

## 字段映射

### `<dataset>`

报表：`<RPT_NAME>`。

| 领域字段 | 上游列 | 单位 | 含义 |
| --- | --- | --- | --- |
| `<field>` | `<COLUMN>` | <单位或 —> | <含义> |

## DataFrame 列

`df_<name>_em` 默认使用上述领域字段；`columns={"code": "代码"}` 可改名，空结果仍保留列。

## 接口示例（领域模型）

```python
from em import <name>_em
from em.domain.queries import <Query>

page = <name>_em(<Query>())
print(page.fields, page.total)
```

## 数据示例（领域模型）

```text
<真实返回片段>
```

## 接口示例（DataFrame）

```python
from em import df_<name>_em
from em.domain.queries import <Query>

df = df_<name>_em(<Query>())
```

## 数据示例（DataFrame）

```text
<真实 DataFrame 片段>
```
