# AkShare 东方财富 400 个接口联网实测报告

**覆盖：400/400 个公开接口均已实际调用。** 逐项执行的是接口清单中的同一批名称，每个至少选取一组代表性参数；没有穷举全部参数组合。

实际调用时间：**2026-12-03T02:42:31+00:00 至 2026-12-04T00:43:30+00:00**（UTC）。

代码版本：AkShare **1.20.73**，Git 提交 `4b9270c778d5c88a046dd33aaaf2eed866bd5c04`；原始源码未修补。

共执行 **401 次函数调用尝试**，记录 **3367 次 HTTP 调用观测**。同一接口如经参数修正或预算放宽后成功，则按“至少一组参数成功返回”计入成功；原失败尝试未删除。

## 判定汇总

| 本次结果 | 接口数 |
| --- | ---: |
| 成功返回非空数据 | 306 |
| 连接被中断，库判定疑似 push2 限流 | 64 |
| 网络或连接错误 | 15 |
| 取数未完成：执行或请求预算 | 7 |
| 数据解析、返回结构或运行时错误 | 5 |
| 空数据，不能据此判定失效 | 2 |
| 上游业务返回失败 | 1 |
| **合计** | **400** |

## 分类结果

| 类别 | 总数 | 成功非空 | 空数据 | 其他报错或受限 | 预算未完成 |
| --- | ---: | ---: | ---: | ---: | ---: |
| bond | 10 | 4 | 0 | 6 | 0 |
| energy | 2 | 2 | 0 | 0 | 0 |
| fund | 49 | 33 | 1 | 13 | 2 |
| futures | 8 | 5 | 0 | 1 | 2 |
| fx | 2 | 1 | 0 | 1 | 0 |
| index | 10 | 2 | 0 | 8 | 0 |
| interest_rate | 2 | 2 | 0 | 0 | 0 |
| macro | 103 | 103 | 0 | 0 | 0 |
| option | 6 | 0 | 0 | 6 | 0 |
| research | 1 | 0 | 0 | 1 | 0 |
| stock | 207 | 154 | 1 | 49 | 3 |

## 测试条件与证据边界

- 网络为本机直连，无代理、未使用 IP 轮换，TLS 校验开启。接口串行执行，普通请求至少间隔 0.5 秒、push2 请求至少间隔 2 秒；SDK 自身可能附加分页等待或重试。
- 行情优先使用最近完整工作日和常见有效标的；仅保留历史披露的接口按官方历史范围测试。实际参数逐次保存在原始结果与 CSV 中。
- “成功返回非空数据”指真实调用正常返回 DataFrame，至少一行且存在非空单元格；不代表所有字段、全市场覆盖、全部参数分支、数据新鲜度或财务准确性都已验证。
- 空表、参数范围不匹配、超时和限流均不等同于接口永久或全球失效。Push2RateLimitError 是 SDK 基于连接中断作出的判断，不是已取得 HTTP 429 的证明。
- 对部分失败样本做参数或预算复测；成功记录和首次失败记录均保留，可在原始 attempts 与 network 目录逐项核对。
- HTTP 计数为观测到并落盘的 SDK 请求调用，不保证包含底层重定向或被硬截止中断、尚未落盘的请求。没有截取首个分页作为整个接口成功，也没有伪造或替换上游响应。
- 日期列范围为原始字符串的最小/最大值；季度等非 ISO 文本不保证按时间顺序排列，不用于判定“最新日期”。两行数据样本仅用于证明返回形态，未导出全部行情或财报数据。
- 运行环境：Python 3.12.3；{"pandas": "3.1.2", "numpy": "2.5.5", "requests": "2.34.2", "curl_cffi": "0.17.0"}。依赖 wheel 已按 PyPI 公布的 SHA-256 校验，版本清单见原始目录。

没有完成可观测 HTTP 请求的接口数：**1**。 名称：`stock_intraday_em`

## 400 个接口逐项结果

| 接口 | 类别 | 结果 | 返回行×列 | 尝试数 | 本次耗时（秒） | 错误或说明 |
| --- | --- | --- | --- | ---: | ---: | --- |
| `bond_cb_info_em` | bond | 成功返回非空数据 | 1×72 | 1 | 0.234 |  |
| `bond_cb_list_em` | bond | 成功返回非空数据 | 1068×19 | 1 | 3.992 |  |
| `bond_cb_value_analysis_em` | bond | 成功返回非空数据 | 1172×6 | 1 | 0.728 |  |
| `bond_zh_us_yield_em` | bond | 成功返回非空数据 | 23×13 | 1 | 0.69 |  |
| `bond_cb_comparison_em` | bond | 网络或连接错误 | × | 1 | 4.346 | HTTPSConnectionPool(host='16.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f243&fs=b%3AMK0354&fields=f1%2Cf152%2Cf2%2Cf3%2Cf12%2 |
| `energy_oil_detail` | energy | 成功返回非空数据 | 31×14 | 1 | 0.2 |  |
| `energy_oil_hist` | energy | 成功返回非空数据 | 333×5 | 1 | 0.229 |  |
| `fund_announcement_dividend_em` | fund | 成功返回非空数据 | 15×5 | 1 | 0.111 |  |
| `fund_announcement_personnel_em` | fund | 成功返回非空数据 | 14×5 | 1 | 0.106 |  |
| `bond_cb_hist_min_em` | bond | 网络或连接错误 | × | 1 | 0.009 | HTTPSConnectionPool(host='push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/stock/trends2/get?secid=0.123121&fields1=f1%2Cf2%2Cf3%2Cf4%2Cf5%2Cf6%2Cf7%2Cf8%2Cf9%2Cf10%2Cf11%2Cf12%2Cf13&fields2=f51%2Cf52%2Cf53%2Cf54%2Cf5 |
| `fund_announcement_report_em` | fund | 成功返回非空数据 | 100×5 | 1 | 0.118 |  |
| `fund_aum_em` | fund | 成功返回非空数据 | 215×7 | 1 | 1.225 |  |
| `fund_aum_hist_em` | fund | 成功返回非空数据 | 202×9 | 1 | 0.748 |  |
| `fund_aum_trend_em` | fund | 成功返回非空数据 | 21×2 | 1 | 0.349 |  |
| `bond_cb_pre_min_em` | bond | 网络或连接错误 | × | 1 | 0.006 | HTTPSConnectionPool(host='push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/stock/trends2/get?fields1=f1%2Cf2%2Cf3%2Cf4%2Cf5%2Cf6%2Cf7%2Cf8%2Cf9%2Cf10%2Cf11%2Cf12%2Cf13&fields2=f51%2Cf52%2Cf53%2Cf54%2Cf55%2Cf56%2Cf57%2 |
| `fund_cf_em` | fund | 成功返回非空数据 | 96×6 | 1 | 0.549 |  |
| `fund_exchange_nav_em` | fund | 成功返回非空数据 | 1717×11 | 1 | 1.064 |  |
| `fund_exchange_nav_hist_em` | fund | 数据解析、返回结构或运行时错误 | × | 1 | 0.28 | No objects to concatenate |
| `fund_exchange_rank_em` | fund | 成功返回非空数据 | 1718×17 | 1 | 1.497 |  |
| `bond_repo_hist_em` | bond | 网络或连接错误 | × | 1 | 0.007 | HTTPSConnectionPool(host='push2his.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/stock/kline/get?secid=1.204001&klt=101&fqt=1&lmt=10000&end=20500000&iscca=1&fields1=f1%2Cf2%2Cf3%2Cf4%2Cf5%2Cf6%2Cf7%2Cf8&fields2=f51%2Cf52 |
| `fund_fee_em` | fund | 成功返回非空数据 | 4×2 | 1 | 0.512 |  |
| `fund_fh_em` | fund | 成功返回非空数据 | 7500×7 | 1 | 39.978 |  |
| `fund_fh_rank_em` | fund | 取数未完成：执行或请求预算 | × | 1 | 75.01 | Execution exceeded 75s |
| `fund_financial_nav_hist_em` | fund | 成功返回非空数据 | 1566×7 | 1 | 39.793 |  |
| `bond_repo_sh_em` | bond | 网络或连接错误 | × | 1 | 0.007 | HTTPSConnectionPool(host='push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?np=1&fltt=1&invt=2&fs=m%3A1%2Bb%3AMK0356&fields=f12%2Cf13%2Cf14%2Cf1%2Cf2%2Cf4%2Cf3%2Cf152%2Cf17%2Cf18%2Cf15%2Cf16%2Cf5%2Cf6&fid=f6& |
| `fund_graded_nav_hist_em` | fund | 成功返回非空数据 | 1343×6 | 1 | 34.191 |  |
| `fund_hk_fund_hist_em` | fund | 成功返回非空数据 | 1000×5 | 1 | 0.414 |  |
| `fund_hk_rank_em` | fund | 成功返回非空数据 | 193×18 | 1 | 0.304 |  |
| `fund_hold_structure_em` | fund | 成功返回非空数据 | 45×7 | 1 | 0.762 |  |
| `bond_repo_sz_em` | bond | 网络或连接错误 | × | 1 | 0.007 | HTTPSConnectionPool(host='push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?np=1&fltt=1&invt=2&fs=m%3A0%2Bb%3AMK0356&fields=f12%2Cf13%2Cf14%2Cf1%2Cf2%2Cf4%2Cf3%2Cf152%2Cf17%2Cf18%2Cf15%2Cf16%2Cf5%2Cf6&fid=f6& |
| `fund_info_index_em` | fund | 成功返回非空数据 | 943×18 | 1 | 0.655 |  |
| `fund_manager_em` | fund | 成功返回非空数据 | 39924×8 | 1 | 17.204 |  |
| `fund_money_rank_em` | fund | 成功返回非空数据 | 549×18 | 1 | 1.029 |  |
| `fund_money_yield_em` | fund | 成功返回非空数据 | 549×13 | 1 | 0.606 |  |
| `fund_etf_hist_em` | fund | 网络或连接错误 | × | 1 | 0.007 | HTTPSConnectionPool(host='push2his.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/stock/kline/get?fields1=f1%2Cf2%2Cf3%2Cf4%2Cf5%2Cf6&fields2=f51%2Cf52%2Cf53%2Cf54%2Cf55%2Cf56%2Cf57%2Cf58%2Cf59%2Cf60%2Cf61%2Cf116&ut=7eea3 |
| `fund_money_yield_hist_em` | fund | 取数未完成：执行或请求预算 | × | 1 | 39.692 | Per-interface request budget 80 reached |
| `fund_name_em` | fund | 成功返回非空数据 | 30683×5 | 1 | 1.04 |  |
| `fund_new_found_em` | fund | 成功返回非空数据 | 7324×11 | 1 | 1.838 |  |
| `fund_open_fund_info_em` | fund | 成功返回非空数据 | 3686×3 | 1 | 0.54 |  |
| `fund_etf_hist_min_em` | fund | 网络或连接错误 | × | 1 | 0.008 | HTTPSConnectionPool(host='push2his.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/stock/trends2/get?fields1=f1%2Cf2%2Cf3%2Cf4%2Cf5%2Cf6%2Cf7%2Cf8%2Cf9%2Cf10%2Cf11%2Cf12%2Cf13&fields2=f51%2Cf52%2Cf53%2Cf54%2Cf55%2Cf56%2Cf5 |
| `fund_open_fund_rank_em` | fund | 成功返回非空数据 | 20848×18 | 1 | 2.035 |  |
| `fund_open_nav_em` | fund | 成功返回非空数据 | 25379×11 | 1 | 5.454 |  |
| `fund_overview_em` | fund | 成功返回非空数据 | 1×18 | 1 | 0.366 |  |
| `fund_portfolio_bond_hold_em` | fund | 成功返回非空数据 | 104×6 | 1 | 0.338 |  |
| `fund_etf_spot_em` | fund | 网络或连接错误 | × | 1 | 4.709 | HTTPSConnectionPool(host='push2delay.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&wbp2u=%7C0%7C0%7C0%7Cweb&fid=f12&fs=b%3AMK0021%2Cb%3AMK |
| `fund_portfolio_change_em` | fund | 成功返回非空数据 | 21×6 | 1 | 0.213 |  |
| `fund_portfolio_hold_em` | fund | 成功返回非空数据 | 97×7 | 1 | 0.59 |  |
| `fund_portfolio_industry_allocation_em` | fund | 成功返回非空数据 | 15×5 | 1 | 0.267 |  |
| `fund_purchase_em` | fund | 成功返回非空数据 | 30000×12 | 1 | 5.252 |  |
| `fund_lof_hist_em` | fund | 网络或连接错误 | × | 1 | 4.169 | HTTPSConnectionPool(host='2.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&wbp2u=%7C0%7C0%7C0%7Cweb&fid=f12&fs=b%3AMK0404%2Cb%3AMK040 |
| `fund_rating_all` | fund | 成功返回非空数据 | 18526×11 | 1 | 2.023 |  |
| `fund_rating_ja` | fund | 数据解析、返回结构或运行时错误 | × | 1 | 2.81 | exceptions must derive from BaseException |
| `fund_rating_sh` | fund | 数据解析、返回结构或运行时错误 | × | 1 | 0.375 | exceptions must derive from BaseException |
| `fund_rating_zs` | fund | 数据解析、返回结构或运行时错误 | × | 1 | 3.642 | 'NoneType' object has no attribute 'split' |
| `fund_lof_hist_min_em` | fund | 网络或连接错误 | × | 1 | 4.449 | HTTPSConnectionPool(host='2.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&wbp2u=%7C0%7C0%7C0%7Cweb&fid=f12&fs=b%3AMK0404%2Cb%3AMK040 |
| `fund_scale_change_em` | fund | 成功返回非空数据 | 114×7 | 1 | 1.778 |  |
| `fund_value_estimation_em` | fund | 空数据，不能据此判定失效 | 0×9 | 1 | 0.197 |  |
| `futures_comex_inventory` | futures | 成功返回非空数据 | 1236×4 | 1 | 1.999 |  |
| `futures_contract_detail_em` | futures | 成功返回非空数据 | 15×2 | 1 | 0.675 |  |
| `fund_lof_spot_em` | fund | 网络或连接错误 | × | 1 | 4.441 | HTTPSConnectionPool(host='88.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&wbp2u=%7C0%7C0%7C0%7Cweb&fid=f3&fs=b%3AMK0404%2Cb%3AMK040 |
| `futures_global_realtime_em` | futures | 成功返回非空数据 | 620×14 | 1 | 15.724 |  |
| `futures_hist_table_em` | futures | 取数未完成：执行或请求预算 | × | 1 | 39.671 | Per-interface request budget 80 reached |
| `futures_inventory_em` | futures | 成功返回非空数据 | 67×3 | 1 | 0.717 |  |
| `futures_spot_stock` | futures | 成功返回非空数据 | 5×10 | 1 | 0.3 |  |
| `fund_reits_hist_em` | fund | 网络或连接错误 | × | 1 | 0.007 | HTTPSConnectionPool(host='95.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&fs=m%3A1+t%3A9+e%3A97%2Cm%3A0+t%3A10+e%3A97&fields |
| `index_us_sox_em` | index | 成功返回非空数据 | 8135×8 | 1 | 16.901 |  |
| `interest_rate_interbank_em` | interest_rate | 成功返回非空数据 | 5033×3 | 1 | 5.803 |  |
| `interest_rate_lpr_em` | interest_rate | 成功返回非空数据 | 1578×5 | 1 | 2.205 |  |
| `macro_australia_bank_rate` | macro | 成功返回非空数据 | 194×4 | 1 | 0.273 |  |
| `fund_reits_hist_min_em` | fund | 网络或连接错误 | × | 1 | 0.008 | HTTPSConnectionPool(host='95.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&fs=m%3A1+t%3A9+e%3A97%2Cm%3A0+t%3A10+e%3A97&fields |
| `macro_australia_cpi_qoq` | macro | 成功返回非空数据 | 76×4 | 1 | 0.223 |  |
| `macro_australia_cpi_yoy` | macro | 成功返回非空数据 | 76×4 | 1 | 0.318 |  |
| `macro_australia_ppi_qoq` | macro | 成功返回非空数据 | 76×4 | 1 | 0.441 |  |
| `macro_australia_retail_sales_mom` | macro | 成功返回非空数据 | 210×4 | 1 | 0.269 |  |
| `fund_reits_spot_em` | fund | 网络或连接错误 | × | 1 | 0.009 | HTTPSConnectionPool(host='95.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&fs=m%3A1+t%3A9+e%3A97%2Cm%3A0+t%3A10+e%3A97&fields |
| `macro_australia_trade` | macro | 成功返回非空数据 | 188×4 | 1 | 0.273 |  |
| `macro_australia_unemployment_rate` | macro | 成功返回非空数据 | 227×4 | 1 | 0.595 |  |
| `macro_canada_bank_rate` | macro | 成功返回非空数据 | 180×4 | 1 | 0.289 |  |
| `macro_canada_core_cpi_mom` | macro | 成功返回非空数据 | 226×4 | 1 | 0.266 |  |
| `futures_global_hist_em` | futures | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.162 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_canada_core_cpi_yoy` | macro | 成功返回非空数据 | 226×4 | 1 | 0.31 |  |
| `macro_canada_cpi_mom` | macro | 成功返回非空数据 | 225×4 | 1 | 0.415 |  |
| `macro_canada_cpi_yoy` | macro | 成功返回非空数据 | 227×4 | 1 | 0.259 |  |
| `macro_canada_gdp_mom` | macro | 成功返回非空数据 | 225×4 | 1 | 0.272 |  |
| `futures_hist_em` | futures | 取数未完成：执行或请求预算 | × | 1 | 40.011 | Per-interface request budget 80 reached |
| `macro_canada_house_starts` | macro | 成功返回非空数据 | 227×4 | 1 | 0.691 |  |
| `macro_canada_retail_sales_mom` | macro | 成功返回非空数据 | 73×4 | 1 | 0.346 |  |
| `macro_canada_trade` | macro | 成功返回非空数据 | 226×4 | 1 | 0.313 |  |
| `macro_canada_unemployment_rate` | macro | 成功返回非空数据 | 227×4 | 1 | 0.28 |  |
| `fx_hist_em` | fx | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.154 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_agricultural_index` | macro | 成功返回非空数据 | 4678×8 | 1 | 5.265 |  |
| `macro_china_agricultural_product` | macro | 成功返回非空数据 | 5877×8 | 1 | 6.791 |  |
| `macro_china_bank_financing` | macro | 成功返回非空数据 | 275×8 | 1 | 0.27 |  |
| `macro_china_bdti_index` | macro | 成功返回非空数据 | 6072×8 | 1 | 6.962 |  |
| `fx_realtime_em` | fx | 成功返回非空数据 | 190×10 | 1 | 2.158 |  |
| `macro_china_bsi_index` | macro | 成功返回非空数据 | 5138×8 | 1 | 5.879 |  |
| `macro_china_cgpi` | macro | 成功返回非空数据 | 262×13 | 1 | 0.279 |  |
| `macro_china_commodity_price_index` | macro | 成功返回非空数据 | 4679×8 | 1 | 5.322 |  |
| `macro_china_construction_index` | macro | 成功返回非空数据 | 4156×8 | 1 | 4.875 |  |
| `index_code_id_map_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.146 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_construction_price_index` | macro | 成功返回非空数据 | 4732×8 | 1 | 5.315 |  |
| `macro_china_consumer_confidence` | macro | 成功返回非空数据 | 238×10 | 1 | 0.6 |  |
| `macro_china_consumer_goods_retail` | macro | 成功返回非空数据 | 211×6 | 1 | 0.288 |  |
| `macro_china_cpi` | macro | 成功返回非空数据 | 226×13 | 1 | 0.336 |  |
| `index_global_hist_em` | index | 成功返回非空数据 | 10486×8 | 1 | 0.603 |  |
| `macro_china_customs_trade` | macro | 成功返回非空数据 | 226×11 | 1 | 0.313 |  |
| `macro_china_deposit` | macro | 成功返回非空数据 | 226×5 | 1 | 0.256 |  |
| `macro_china_energy_index` | macro | 成功返回非空数据 | 4678×8 | 1 | 5.386 |  |
| `macro_china_enterprise_boom_index` | macro | 成功返回非空数据 | 87×7 | 1 | 0.205 |  |
| `index_global_spot_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.128 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_fdi` | macro | 成功返回非空数据 | 185×6 | 1 | 0.282 |  |
| `macro_china_fiscal_revenue` | macro | 成功返回非空数据 | 218×6 | 1 | 0.244 |  |
| `macro_china_fixed_asset_investment` | macro | 成功返回非空数据 | 163×5 | 1 | 0.464 |  |
| `macro_china_fx_gold_em` | macro | 成功返回非空数据 | 226×7 | 1 | 0.239 |  |
| `index_hk_daily_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.168 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_fx_loan` | macro | 成功返回非空数据 | 226×5 | 1 | 0.215 |  |
| `macro_china_gdp` | macro | 成功返回非空数据 | 83×9 | 1 | 0.186 |  |
| `macro_china_hk_building_amount` | macro | 成功返回非空数据 | 228×4 | 1 | 0.439 |  |
| `macro_china_hk_building_volume` | macro | 成功返回非空数据 | 228×4 | 1 | 0.342 |  |
| `index_hk_spot_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.11 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_hk_cpi` | macro | 成功返回非空数据 | 172×4 | 1 | 0.223 |  |
| `macro_china_hk_cpi_yoy` | macro | 成功返回非空数据 | 172×4 | 1 | 0.291 |  |
| `macro_china_hk_gdp` | macro | 成功返回非空数据 | 75×4 | 1 | 0.276 |  |
| `macro_china_hk_gdp_yoy` | macro | 成功返回非空数据 | 75×4 | 1 | 0.22 |  |
| `index_zh_daily_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.185 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_hk_ppi_yoy` | macro | 成功返回非空数据 | 75×4 | 1 | 0.384 |  |
| `macro_china_hk_trade_balance_yoy` | macro | 成功返回非空数据 | 226×4 | 1 | 0.293 |  |
| `macro_china_hk_unemployment_rate` | macro | 成功返回非空数据 | 227×4 | 1 | 0.367 |  |
| `macro_china_industrial_value_added` | macro | 成功返回非空数据 | 207×4 | 1 | 0.243 |  |
| `index_zh_hist_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.131 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_insurance_income` | macro | 成功返回非空数据 | 267×8 | 1 | 0.332 |  |
| `macro_china_lpi_index` | macro | 成功返回非空数据 | 158×8 | 1 | 0.863 |  |
| `macro_china_mobile_number` | macro | 成功返回非空数据 | 175×8 | 1 | 0.297 |  |
| `macro_china_money_supply_em` | macro | 成功返回非空数据 | 226×10 | 1 | 0.345 |  |
| `index_zh_hist_min_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.128 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_national_tax_receipts` | macro | 成功返回非空数据 | 85×4 | 1 | 0.351 |  |
| `macro_china_new_financial_credit` | macro | 成功返回非空数据 | 226×6 | 1 | 0.249 |  |
| `macro_china_new_house_price` | macro | 成功返回非空数据 | 380×8 | 1 | 0.261 |  |
| `macro_china_pmi` | macro | 成功返回非空数据 | 227×5 | 1 | 0.278 |  |
| `index_zh_spot_em` | index | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.14 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_ppi` | macro | 成功返回非空数据 | 250×4 | 1 | 0.233 |  |
| `macro_china_real_estate` | macro | 成功返回非空数据 | 326×8 | 1 | 1.211 |  |
| `macro_china_reserve_requirement_ratio` | macro | 成功返回非空数据 | 58×11 | 1 | 0.196 |  |
| `macro_china_stock_market_cap` | macro | 成功返回非空数据 | 228×13 | 1 | 0.305 |  |
| `option_min_em` | option | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.179 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_china_vegetable_basket` | macro | 成功返回非空数据 | 5877×8 | 1 | 6.322 |  |
| `macro_china_yw_electronic_index` | macro | 成功返回非空数据 | 862×8 | 1 | 2.313 |  |
| `macro_germany_cpi_mom` | macro | 成功返回非空数据 | 226×4 | 1 | 0.599 |  |
| `macro_germany_cpi_yoy` | macro | 成功返回非空数据 | 227×4 | 1 | 0.466 |  |
| `option_premium_analysis_em` | option | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.155 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_germany_gdp` | macro | 成功返回非空数据 | 75×4 | 1 | 0.205 |  |
| `macro_germany_ifo` | macro | 成功返回非空数据 | 228×4 | 1 | 0.37 |  |
| `macro_germany_retail_sales_mom` | macro | 成功返回非空数据 | 227×4 | 1 | 0.279 |  |
| `macro_germany_retail_sales_yoy` | macro | 成功返回非空数据 | 19×4 | 1 | 0.201 |  |
| `option_realtime_em` | option | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.172 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_germany_trade_adjusted` | macro | 成功返回非空数据 | 226×4 | 1 | 0.43 |  |
| `macro_germany_zew` | macro | 成功返回非空数据 | 228×4 | 1 | 0.227 |  |
| `macro_japan_bank_rate` | macro | 成功返回非空数据 | 202×4 | 1 | 0.241 |  |
| `macro_japan_core_cpi_yoy` | macro | 成功返回非空数据 | 227×4 | 1 | 0.331 |  |
| `option_risk_analysis_em` | option | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.163 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_japan_cpi_yoy` | macro | 成功返回非空数据 | 227×4 | 1 | 0.324 |  |
| `macro_japan_leading_indicator` | macro | 成功返回非空数据 | 226×4 | 1 | 0.425 |  |
| `macro_japan_unemployment_rate` | macro | 成功返回非空数据 | 227×4 | 1 | 0.425 |  |
| `macro_shipping_bci` | macro | 成功返回非空数据 | 6924×8 | 1 | 7.323 |  |
| `option_value_analysis_em` | option | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.171 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_shipping_bcti` | macro | 成功返回非空数据 | 6075×8 | 1 | 6.746 |  |
| `macro_shipping_bdi` | macro | 成功返回非空数据 | 9604×8 | 1 | 10.283 |  |
| `macro_shipping_bpi` | macro | 成功返回非空数据 | 6887×8 | 1 | 7.475 |  |
| `macro_swiss_bank_rate` | macro | 成功返回非空数据 | 76×4 | 1 | 0.344 |  |
| `research_rv_input_stock_em` | research | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.153 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_swiss_cpi_yoy` | macro | 成功返回非空数据 | 20×4 | 1 | 0.213 |  |
| `macro_swiss_gdp_qoq` | macro | 成功返回非空数据 | 77×4 | 1 | 0.64 |  |
| `macro_swiss_gdp_yoy` | macro | 成功返回非空数据 | 62×4 | 1 | 0.327 |  |
| `macro_swiss_svme` | macro | 成功返回非空数据 | 229×4 | 1 | 0.273 |  |
| `stock_bid_ask_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.443 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_swiss_trade` | macro | 成功返回非空数据 | 76×4 | 1 | 0.233 |  |
| `macro_uk_bank_rate` | macro | 成功返回非空数据 | 189×4 | 1 | 0.267 |  |
| `macro_uk_core_cpi_mom` | macro | 成功返回非空数据 | 227×4 | 1 | 0.336 |  |
| `macro_uk_core_cpi_yoy` | macro | 成功返回非空数据 | 227×4 | 1 | 0.453 |  |
| `stock_bj_a_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.261 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_uk_cpi_mom` | macro | 成功返回非空数据 | 227×4 | 1 | 0.256 |  |
| `macro_uk_cpi_yoy` | macro | 成功返回非空数据 | 227×4 | 1 | 0.233 |  |
| `macro_uk_gdp_qoq` | macro | 成功返回非空数据 | 75×4 | 1 | 0.245 |  |
| `macro_uk_gdp_yoy` | macro | 成功返回非空数据 | 17×4 | 1 | 0.182 |  |
| `stock_board_change_em` | stock | 成功返回非空数据 | 1060×8 | 1 | 0.258 |  |
| `macro_uk_halifax_mom` | macro | 成功返回非空数据 | 227×4 | 1 | 0.25 |  |
| `macro_uk_halifax_yoy` | macro | 成功返回非空数据 | 227×4 | 1 | 0.296 |  |
| `macro_uk_retail_sales_mom` | macro | 成功返回非空数据 | 227×4 | 1 | 0.37 |  |
| `macro_uk_retail_sales_yoy` | macro | 成功返回非空数据 | 223×4 | 1 | 0.677 |  |
| `stock_board_concept_cons_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 6.128 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_uk_rightmove_mom` | macro | 成功返回非空数据 | 205×4 | 1 | 0.261 |  |
| `macro_uk_rightmove_yoy` | macro | 成功返回非空数据 | 205×4 | 1 | 0.347 |  |
| `macro_uk_trade` | macro | 成功返回非空数据 | 226×4 | 1 | 0.252 |  |
| `macro_uk_unemployment_rate` | macro | 成功返回非空数据 | 226×4 | 1 | 0.299 |  |
| `stock_board_concept_hist_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 4.111 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `macro_usa_cpi_yoy` | macro | 成功返回非空数据 | 225×4 | 1 | 0.309 |  |
| `macro_usa_pending_home_sales_em` | macro | 成功返回非空数据 | 220×4 | 1 | 0.258 |  |
| `option_lhb_em` | option | 数据解析、返回结构或运行时错误 | × | 1 | 0.383 | Length mismatch: Expected axis has 20 elements, new values have 25 elements |
| `stock_account_statistics_em` | stock | 成功返回非空数据 | 101×11 | 1 | 0.253 |  |
| `stock_board_concept_hist_min_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 4.135 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_analyst_detail_em` | stock | 成功返回非空数据 | 1×9 | 1 | 0.448 |  |
| `stock_analyst_rank_em` | stock | 成功返回非空数据 | 100×16 | 1 | 1.507 |  |
| `stock_balance_sheet_by_report_delisted_em` | stock | 成功返回非空数据 | 38×319 | 1 | 1.012 |  |
| `stock_balance_sheet_by_report_em` | stock | 成功返回非空数据 | 104×319 | 1 | 11.957 |  |
| `stock_board_concept_name_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 4.118 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_balance_sheet_by_yearly_em` | stock | 成功返回非空数据 | 28×319 | 1 | 4.696 |  |
| `stock_cash_flow_sheet_by_quarterly_em` | stock | 成功返回非空数据 | 95×253 | 1 | 11.536 |  |
| `stock_cash_flow_sheet_by_report_delisted_em` | stock | 成功返回非空数据 | 21×254 | 1 | 0.707 |  |
| `stock_cash_flow_sheet_by_report_em` | stock | 成功返回非空数据 | 100×254 | 1 | 11.818 |  |
| `stock_board_concept_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 4.115 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_cash_flow_sheet_by_yearly_em` | stock | 成功返回非空数据 | 26×254 | 1 | 3.975 |  |
| `stock_comment_detail_scrd_desire_em` | stock | 成功返回非空数据 | 5×6 | 1 | 0.202 |  |
| `stock_comment_detail_scrd_focus_em` | stock | 成功返回非空数据 | 30×2 | 1 | 0.21 |  |
| `stock_comment_detail_zhpj_lspf_em` | stock | 成功返回非空数据 | 30×2 | 1 | 0.228 |  |
| `stock_board_industry_cons_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.117 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_comment_detail_zlkp_jgcyd_em` | stock | 成功返回非空数据 | 40×2 | 1 | 0.238 |  |
| `stock_comment_em` | stock | 成功返回非空数据 | 5210×14 | 1 | 6.768 |  |
| `stock_dxsyl_em` | stock | 成功返回非空数据 | 3677×17 | 1 | 9.4 |  |
| `stock_dzjy_hygtj` | stock | 成功返回非空数据 | 912×16 | 1 | 1.386 |  |
| `stock_board_industry_hist_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.125 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_dzjy_hyyybtj` | stock | 成功返回非空数据 | 156×9 | 1 | 0.823 |  |
| `stock_dzjy_mrmx` | stock | 成功返回非空数据 | 402×13 | 1 | 0.389 |  |
| `stock_dzjy_mrtj` | stock | 成功返回非空数据 | 264×12 | 1 | 0.425 |  |
| `stock_dzjy_sctj` | stock | 成功返回非空数据 | 4691×9 | 1 | 5.287 |  |
| `stock_board_industry_hist_min_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.131 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_dzjy_yybph` | stock | 成功返回非空数据 | 883×14 | 1 | 1.506 |  |
| `stock_fhps_detail_em` | stock | 成功返回非空数据 | 12×19 | 1 | 0.893 |  |
| `stock_fhps_em` | stock | 成功返回非空数据 | 3650×18 | 1 | 5.192 |  |
| `stock_financial_analysis_indicator_em` | stock | 成功返回非空数据 | 26×141 | 1 | 0.224 |  |
| `stock_board_industry_name_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.15 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_financial_hk_analysis_indicator_em` | stock | 成功返回非空数据 | 9×36 | 1 | 0.658 |  |
| `stock_financial_hk_report_em` | stock | 成功返回非空数据 | 1124×11 | 1 | 0.91 |  |
| `stock_financial_us_analysis_indicator_em` | stock | 成功返回非空数据 | 20×49 | 1 | 0.633 |  |
| `stock_financial_us_report_em` | stock | 成功返回非空数据 | 639×9 | 1 | 1.666 |  |
| `stock_board_industry_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.146 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_gddh_em` | stock | 成功返回非空数据 | 3692×12 | 1 | 4.539 |  |
| `stock_gdfx_free_holding_analyse_em` | stock | 成功返回非空数据 | 56559×15 | 1 | 148.862 |  |
| `stock_gdfx_free_holding_change_em` | stock | 成功返回非空数据 | 35176×10 | 1 | 43.456 |  |
| `stock_gdfx_free_holding_detail_em` | stock | 成功返回非空数据 | 56559×12 | 1 | 54.009 |  |
| `stock_changes_em` | stock | 成功返回非空数据 | 1540×5 | 1 | 0.205 |  |
| `stock_gdfx_free_holding_statistics_em` | stock | 成功返回非空数据 | 35178×14 | 1 | 56.929 |  |
| `stock_gdfx_free_holding_teamwork_em` | stock | 成功返回非空数据 | 21959×7 | 1 | 25.866 |  |
| `stock_gdfx_free_top_10_em` | stock | 成功返回非空数据 | 10×8 | 1 | 0.315 |  |
| `stock_gdfx_holding_analyse_em` | stock | 成功返回非空数据 | 67335×15 | 1 | 173.368 |  |
| `stock_cy_a_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.143 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_gdfx_holding_change_em` | stock | 成功返回非空数据 | 36750×10 | 1 | 42.878 |  |
| `stock_gdfx_holding_detail_em` | stock | 成功返回非空数据 | 5123×13 | 1 | 52.556 |  |
| `stock_gdfx_holding_statistics_em` | stock | 成功返回非空数据 | 36964×14 | 1 | 38.451 |  |
| `stock_gdfx_holding_teamwork_em` | stock | 成功返回非空数据 | 19732×7 | 1 | 21.984 |  |
| `stock_cyq_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.197 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_gdfx_top_10_em` | stock | 成功返回非空数据 | 10×7 | 1 | 0.173 |  |
| `stock_ggcg_em` | stock | 成功返回非空数据 | 147696×16 | 1 | 155.524 |  |
| `stock_gpzy_distribute_statistics_bank_em` | stock | 成功返回非空数据 | 42×8 | 1 | 0.384 |  |
| `stock_gpzy_distribute_statistics_company_em` | stock | 成功返回非空数据 | 39×8 | 1 | 0.217 |  |
| `stock_fund_flow_concept_hist_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.13 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_gpzy_individual_pledge_ratio_detail_em` | stock | 成功返回非空数据 | 35×15 | 1 | 0.723 |  |
| `stock_gpzy_industry_data_em` | stock | 成功返回非空数据 | 128×8 | 1 | 0.299 |  |
| `stock_gpzy_pledge_ratio_detail_em` | stock | 成功返回非空数据 | 127943×15 | 1 | 154.389 |  |
| `stock_gpzy_pledge_ratio_em` | stock | 成功返回非空数据 | 2266×13 | 1 | 2.761 |  |
| `stock_fund_flow_individual_hist_em` | stock | 成功返回非空数据 | 120×13 | 1 | 0.148 |  |
| `stock_gpzy_profile_em` | stock | 成功返回非空数据 | 650×8 | 1 | 1.241 |  |
| `stock_gsrl_gsdt_em` | stock | 成功返回非空数据 | 122×6 | 1 | 0.353 |  |
| `stock_hk_company_profile_em` | stock | 成功返回非空数据 | 1×17 | 1 | 0.138 |  |
| `stock_hk_dividend_payout_em` | stock | 成功返回非空数据 | 19×7 | 1 | 0.133 |  |
| `stock_fund_flow_individual_rank_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.144 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_hk_financial_indicator_em` | stock | 成功返回非空数据 | 1×21 | 1 | 0.157 |  |
| `stock_hk_growth_comparison_em` | stock | 成功返回非空数据 | 1×10 | 1 | 0.127 |  |
| `stock_hk_hot_rank_detail_em` | stock | 成功返回非空数据 | 120×3 | 1 | 0.136 |  |
| `stock_hk_hot_rank_detail_realtime_em` | stock | 成功返回非空数据 | 68×2 | 1 | 0.141 |  |
| `stock_fund_flow_main_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.213 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_hk_hot_rank_latest_em` | stock | 成功返回非空数据 | 10×2 | 1 | 0.122 |  |
| `stock_hk_scale_comparison_em` | stock | 成功返回非空数据 | 1×10 | 1 | 0.144 |  |
| `stock_hk_security_profile_em` | stock | 成功返回非空数据 | 1×14 | 1 | 0.121 |  |
| `stock_hk_valuation_comparison_em` | stock | 成功返回非空数据 | 1×18 | 1 | 0.123 |  |
| `stock_fund_flow_market_em` | stock | 成功返回非空数据 | 120×15 | 1 | 0.136 |  |
| `stock_hold_management_detail_em` | stock | 取数未完成：执行或请求预算 | × | 1 | 161.96 | Per-interface request budget 300 reached |
| `stock_hold_management_person_em` | stock | 成功返回非空数据 | 1×16 | 1 | 0.169 |  |
| `stock_hot_keyword_em` | stock | 成功返回非空数据 | 7×5 | 1 | 0.132 |  |
| `stock_hot_rank_detail_em` | stock | 成功返回非空数据 | 366×5 | 1 | 0.663 |  |
| `stock_fund_flow_sector_hist_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.218 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_hot_rank_detail_realtime_em` | stock | 成功返回非空数据 | 68×2 | 1 | 0.157 |  |
| `stock_hot_rank_latest_em` | stock | 成功返回非空数据 | 10×2 | 1 | 0.154 |  |
| `stock_hot_rank_relate_em` | stock | 成功返回非空数据 | 10×4 | 1 | 0.114 |  |
| `stock_hsgt_fund_flow_summary_em` | stock | 成功返回非空数据 | 4×13 | 1 | 0.233 |  |
| `stock_fund_flow_sector_rank_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.2 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_hsgt_hist_em` | stock | 成功返回非空数据 | 2802×13 | 1 | 2.176 |  |
| `stock_hsgt_individual_detail_em` | stock | 成功返回非空数据 | 640×10 | 1 | 1.477 |  |
| `stock_hsgt_individual_em` | stock | 成功返回非空数据 | 1672×9 | 1 | 2.264 |  |
| `stock_hsgt_institution_statistics_em` | stock | 成功返回非空数据 | 743×7 | 1 | 1.381 |  |
| `stock_fund_flow_sector_summary_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.181 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_hsgt_stock_statistics_em` | stock | 成功返回非空数据 | 667×11 | 1 | 1.392 |  |
| `stock_individual_notice_report` | stock | 成功返回非空数据 | 69×6 | 2 | 1.427 |  |
| `stock_ipo_declare_em` | stock | 成功返回非空数据 | 3915×10 | 1 | 4.437 |  |
| `stock_ipo_review_em` | stock | 成功返回非空数据 | 5235×13 | 1 | 5.933 |  |
| `stock_hk_famous_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.186 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_ipo_tutor_em` | stock | 成功返回非空数据 | 5405×8 | 1 | 6.017 |  |
| `stock_jgdy_detail_em` | stock | 成功返回非空数据 | 1894×13 | 1 | 19.173 |  |
| `stock_jgdy_tj_em` | stock | 成功返回非空数据 | 557×11 | 1 | 1.392 |  |
| `stock_lhb_detail_em` | stock | 成功返回非空数据 | 543×21 | 1 | 1.561 |  |
| `stock_hk_ggt_components_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.189 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_lhb_hyyyb_em` | stock | 成功返回非空数据 | 1422×10 | 1 | 1.82 |  |
| `stock_lhb_jgmmtj_em` | stock | 成功返回非空数据 | 291×16 | 1 | 0.973 |  |
| `stock_lhb_jgstatistic_em` | stock | 成功返回非空数据 | 449×16 | 1 | 0.813 |  |
| `stock_lhb_stock_detail_date_em` | stock | 成功返回非空数据 | 66×3 | 1 | 0.25 |  |
| `stock_hk_hist_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.145 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_lhb_stock_detail_em` | stock | 成功返回非空数据 | 10×8 | 1 | 0.242 |  |
| `stock_lhb_stock_statistic_em` | stock | 成功返回非空数据 | 626×20 | 1 | 0.583 |  |
| `stock_lhb_traderstatistic_em` | stock | 成功返回非空数据 | 1006×8 | 1 | 1.773 |  |
| `stock_lhb_yyb_detail_em` | stock | 成功返回非空数据 | 105×19 | 1 | 1.454 |  |
| `stock_hk_hist_min_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.127 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_lhb_yybph_em` | stock | 成功返回非空数据 | 1003×17 | 1 | 2.078 |  |
| `stock_lrb_em` | stock | 成功返回非空数据 | 5228×15 | 1 | 6.998 |  |
| `stock_margin_account_info` | stock | 成功返回非空数据 | 3440×13 | 1 | 3.88 |  |
| `stock_news_cjzc_em` | stock | 成功返回非空数据 | 400×4 | 1 | 0.751 |  |
| `stock_hk_hot_rank_em` | stock | 成功返回非空数据 | 100×5 | 1 | 2.189 |  |
| `stock_news_em` | stock | 成功返回非空数据 | 10×6 | 1 | 0.114 |  |
| `stock_news_global_em` | stock | 成功返回非空数据 | 200×4 | 1 | 0.243 |  |
| `stock_notice_report` | stock | 成功返回非空数据 | 24×6 | 1 | 0.646 |  |
| `stock_pg_em` | stock | 成功返回非空数据 | 982×13 | 1 | 1.543 |  |
| `stock_hk_main_board_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.182 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_profit_forecast_em` | stock | 上游业务返回失败 | × | 1 | 0.282 | 'NoneType' object is not subscriptable |
| `stock_profit_sheet_by_quarterly_em` | stock | 成功返回非空数据 | 99×204 | 1 | 10.783 |  |
| `stock_profit_sheet_by_report_delisted_em` | stock | 成功返回非空数据 | 39×203 | 1 | 0.774 |  |
| `stock_profit_sheet_by_report_em` | stock | 成功返回非空数据 | 104×203 | 1 | 11.496 |  |
| `stock_hk_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.245 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_profit_sheet_by_yearly_em` | stock | 成功返回非空数据 | 28×203 | 1 | 3.726 |  |
| `stock_qbzf_em` | stock | 成功返回非空数据 | 5954×11 | 1 | 8.357 |  |
| `stock_qsjy_em` | stock | 成功返回非空数据 | 38×14 | 1 | 0.294 |  |
| `stock_register_all_em` | stock | 成功返回非空数据 | 4405×12 | 1 | 5.253 |  |
| `stock_hot_rank_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 2.22 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_register_bj` | stock | 成功返回非空数据 | 861×12 | 1 | 1.286 |  |
| `stock_register_cyb` | stock | 成功返回非空数据 | 1189×12 | 1 | 1.807 |  |
| `stock_register_db` | stock | 成功返回非空数据 | 210×14 | 1 | 0.84 |  |
| `stock_register_kcb` | stock | 成功返回非空数据 | 944×12 | 1 | 1.358 |  |
| `stock_hot_up_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 2.135 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_register_sh` | stock | 成功返回非空数据 | 889×12 | 1 | 1.322 |  |
| `stock_register_sz` | stock | 成功返回非空数据 | 522×12 | 1 | 1.187 |  |
| `stock_report_fund_hold` | stock | 成功返回非空数据 | 3863×9 | 1 | 4.273 |  |
| `stock_report_fund_hold_detail` | stock | 成功返回非空数据 | 8×7 | 1 | 0.197 |  |
| `stock_hsgt_fund_min_em` | stock | 成功返回非空数据 | 241×5 | 1 | 0.138 |  |
| `stock_repurchase_em` | stock | 成功返回非空数据 | 5998×18 | 1 | 10.128 |  |
| `stock_research_report_em` | stock | 成功返回非空数据 | 227×16 | 1 | 1.635 |  |
| `stock_restricted_release_detail_em` | stock | 成功返回非空数据 | 35×12 | 1 | 0.722 |  |
| `stock_restricted_release_queue_em` | stock | 成功返回非空数据 | 4×13 | 1 | 0.173 |  |
| `stock_hsgt_sh_hk_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.125 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_restricted_release_stockholder_em` | stock | 成功返回非空数据 | 2×9 | 1 | 0.359 |  |
| `stock_restricted_release_summary_em` | stock | 成功返回非空数据 | 6×8 | 1 | 0.181 |  |
| `stock_sy_em` | stock | 成功返回非空数据 | 2688×10 | 1 | 3.446 |  |
| `stock_sy_hy_em` | stock | 成功返回非空数据 | 127×6 | 1 | 0.717 |  |
| `stock_individual_info_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.123 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_sy_jz_em` | stock | 成功返回非空数据 | 2688×11 | 1 | 3.372 |  |
| `stock_sy_profile_em` | stock | 成功返回非空数据 | 18×8 | 1 | 0.173 |  |
| `stock_sy_yq_em` | stock | 成功返回非空数据 | 2439×14 | 1 | 4.598 |  |
| `stock_tfp_em` | stock | 成功返回非空数据 | 11×9 | 1 | 0.69 |  |
| `stock_intraday_em` | stock | 取数未完成：执行或请求预算 | × | 1 | 75.025 | Execution exceeded 75s |
| `stock_value_em` | stock | 成功返回非空数据 | 1867×13 | 1 | 0.996 |  |
| `stock_xgsglb_em` | stock | 成功返回非空数据 | 4041×24 | 1 | 3.232 |  |
| `stock_xjll_em` | stock | 成功返回非空数据 | 5228×12 | 1 | 7.548 |  |
| `stock_yjbb_em` | stock | 成功返回非空数据 | 5833×16 | 1 | 7.003 |  |
| `stock_kc_a_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.209 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_yjkb_em` | stock | 成功返回非空数据 | 12×16 | 1 | 0.637 |  |
| `stock_yjyg_em` | stock | 成功返回非空数据 | 546×11 | 1 | 1.151 |  |
| `stock_yysj_em` | stock | 成功返回非空数据 | 5222×8 | 1 | 5.961 |  |
| `stock_yzxdr_em` | stock | 成功返回非空数据 | 4732×10 | 1 | 5.154 |  |
| `stock_new_a_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.144 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zcfz_bj_em` | stock | 成功返回非空数据 | 358×15 | 1 | 1.019 |  |
| `stock_zcfz_em` | stock | 成功返回非空数据 | 5228×15 | 1 | 6.653 |  |
| `stock_zdhtmx_em` | stock | 成功返回非空数据 | 25×15 | 1 | 0.756 |  |
| `stock_zh_a_gbjg_em` | stock | 成功返回非空数据 | 13×9 | 1 | 0.209 |  |
| `stock_sh_a_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.139 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_a_gdhs` | stock | 成功返回非空数据 | 5414×16 | 1 | 6.09 |  |
| `stock_zh_a_gdhs_detail_em` | stock | 成功返回非空数据 | 69×15 | 1 | 0.719 |  |
| `stock_zh_dupont_comparison_em` | stock | 成功返回非空数据 | 8×19 | 1 | 0.158 |  |
| `stock_zh_growth_comparison_em` | stock | 成功返回非空数据 | 8×21 | 1 | 0.179 |  |
| `stock_sz_a_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.133 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_kcb_report_em` | stock | 取数未完成：执行或请求预算 | × | 1 | 39.673 | Per-interface request budget 80 reached |
| `stock_zh_scale_comparison_em` | stock | 成功返回非空数据 | 1×10 | 1 | 0.155 |  |
| `stock_zh_valuation_comparison_em` | stock | 成功返回非空数据 | 8×20 | 1 | 0.138 |  |
| `stock_zygc_em` | stock | 成功返回非空数据 | 83×11 | 1 | 0.444 |  |
| `stock_us_famous_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.14 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_us_hist_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.142 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_us_hist_min_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.174 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_us_pink_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.162 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_us_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.179 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_a_hist_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.166 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_a_hist_min_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.203 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_a_hist_pre_min_em` | stock | 成功返回非空数据 | 256×8 | 1 | 0.15 |  |
| `stock_zh_a_new_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.162 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_a_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.131 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_a_st_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.175 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_a_stop_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.176 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_ab_comparison_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.138 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_ah_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.123 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zh_b_spot_em` | stock | 连接被中断，库判定疑似 push2 限流 | × | 1 | 0.143 | 东方财富 push2 行情服务器断开了连接，通常是短时间内请求过多，当前 IP 被临时限流。首次限流一般约 5 分钟后恢复，反复触发后可能需要 40 分钟以上；等待期间不要重复调用东方财富的行情接口，否则会延长限流。 |
| `stock_zt_pool_dtgc_em` | stock | 空数据，不能据此判定失效 | 0×0 | 1 | 0.247 |  |
| `stock_zt_pool_em` | stock | 成功返回非空数据 | 85×16 | 1 | 0.218 |  |
| `stock_zt_pool_previous_em` | stock | 成功返回非空数据 | 65×16 | 1 | 0.233 |  |
| `stock_zt_pool_strong_em` | stock | 成功返回非空数据 | 226×16 | 1 | 0.28 |  |
| `stock_zt_pool_sub_new_em` | stock | 成功返回非空数据 | 156×16 | 1 | 0.194 |  |
| `stock_zt_pool_zbgc_em` | stock | 成功返回非空数据 | 29×16 | 1 | 0.199 |  |

## 文件与复现

- 逐接口 CSV：`docs/akshare-eastmoney-livecheck.csv`，400 条，每条带实际参数、行列数、错误和证据路径。
- 初始接口功能与字段说明：`docs/akshare-eastmoney-interfaces.md`。
- 测试脚本、固定参数、依赖哈希清单、按次原始结果、最多两行真实样本和 HTTP 日志：`.arts/akshare-eastmoney-livecheck-20261203/`。
- `results.jsonl` 为追加式逐次记录；`attempts/接口名.尝试号.json` 为单次结果；`network/接口名.尝试号.jsonl` 为该次网络观测。
- 本报告没有更改 AkShare 生产源码或 emshare 业务实现。
