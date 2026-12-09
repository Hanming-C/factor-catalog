# A股中低频因子库验证汇总（48因子）

- 数据：真实A股（新浪源 qfq 复权），沪深300成分股 300 只，2020-01-02 ~ 2026-08-31
- 验证器：`research_core.factor_lab.cli validate`（8门：coverage/rank_ic/oos_seal/style_r2/residual_ic/cost_adjusted_return/dd_vol_ratio/parameter_perturbation）
- 可计算因子：20 个（纯行情类）；其余 28 个需财务/分析师/分红/持仓数据，当前不可验证
- 结果：通过 1 / 被拒 19 / 未验证 28

## 验证结果

| 因子ID | 一级类别 | 二级类别 | 验证状态 | 失败门 | rank_ic(10d) | t | 净年化 | 回撤/波动 |
|---|---|---|---|---|---|---|---|---|
| SIZE_FLOAT | 规模 | 市值 | ❌ 被拒 | style_r2, residual_ic, cost_adjusted_return, parameter_perturbation | -0.02273 | -3.63 | -0.0250 | 1.70 |
| BP | 估值 | 账面价值 | 未验证（缺数据源） |  |  |  |  |  |
| EP_TTM | 估值 | 盈利收益率 | 未验证（缺数据源） |  |  |  |  |  |
| SP_TTM | 估值 | 销售收益率 | 未验证（缺数据源） |  |  |  |  |  |
| CFP_TTM | 估值 | 现金流收益率 | 未验证（缺数据源） |  |  |  |  |  |
| DIVYIELD | 红利 | 股息率 | 未验证（缺数据源） |  |  |  |  |  |
| ROE_TTM | 盈利质量 | 资本回报 | 未验证（缺数据源） |  |  |  |  |  |
| ROA_TTM | 盈利质量 | 资产回报 | 未验证（缺数据源） |  |  |  |  |  |
| GPOA | 盈利质量 | 毛利资产比 | 未验证（缺数据源） |  |  |  |  |  |
| CFO_NI | 盈利质量 | 现金流质量 | 未验证（缺数据源） |  |  |  |  |  |
| ACCRUALS | 盈利质量 | 应计 | 未验证（缺数据源） |  |  |  |  |  |
| LEV | 风险 | 杠杆 | 未验证（缺数据源） |  |  |  |  |  |
| REV_YOY | 成长 | 营收成长 | 未验证（缺数据源） |  |  |  |  |  |
| NP_YOY | 成长 | 利润成长 | 未验证（缺数据源） |  |  |  |  |  |
| ROE_DELTA_YOY | 成长 | 盈利改善 | 未验证（缺数据源） |  |  |  |  |  |
| GROSSPROFIT_YOY | 成长 | 毛利改善 | 未验证（缺数据源） |  |  |  |  |  |
| NP_ACCEL | 成长 | 盈利加速度 | 未验证（缺数据源） |  |  |  |  |  |
| SUE | 预期 | 盈余惊喜 | 未验证（缺数据源） |  |  |  |  |  |
| EPS_REV_3M | 预期 | 盈利预测修正 | 未验证（缺数据源） |  |  |  |  |  |
| ANALYST_UPDOWN_3M | 预期 | 上调扩散度 | 未验证（缺数据源） |  |  |  |  |  |
| EST_DISPERSION | 预期 | 预测分歧 | 未验证（缺数据源） |  |  |  |  |  |
| TARGET_RETURN | 预期 | 目标价空间 | 未验证（缺数据源） |  |  |  |  |  |
| MOM_12_1 | 动量 | 中期价格动量 | ✅ 通过 |  | 0.02901 | 3.40 | 0.0834 | 1.47 |
| MOM_6_1 | 动量 | 中期价格动量 | ❌ 被拒 | rank_ic, cost_adjusted_return | -0.00184 | -0.23 | -0.0203 | 1.60 |
| INDUSTRY_MOM_12_1 | 动量 | 行业相对动量 | 未验证（缺数据源） |  |  |  |  |  |
| REV_1M | 反转 | 短期反转 | ❌ 被拒 | cost_adjusted_return | 0.01391 | 1.92 | -0.0591 | 1.79 |
| REV_3M | 反转 | 中期反转 | ❌ 被拒 | residual_ic, cost_adjusted_return | 0.02365 | 2.95 | -0.0807 | 1.87 |
| VOL_20 | 风险 | 短期波动 | ❌ 被拒 | residual_ic, cost_adjusted_return | -0.06238 | -6.80 | -0.0461 | 1.81 |
| VOL_60 | 风险 | 中期波动 | ❌ 被拒 | style_r2, cost_adjusted_return | 0.06815 | 6.76 | -0.0116 | 1.81 |
| BETA_252 | 风险 | 市场敏感度 | ❌ 被拒 | residual_ic, cost_adjusted_return | 0.04133 | 3.71 | -0.1114 | 2.03 |
| IVOL_60 | 风险 | 特质风险 | 未验证（缺数据源） |  |  |  |  |  |
| MAXRET_20 | 风险 | 彩票型偏好 | ❌ 被拒 | residual_ic, cost_adjusted_return | -0.05668 | -7.34 | -0.0491 | 1.86 |
| TURNOVER_20 | 流动性 | 换手 | ❌ 被拒 | residual_ic, cost_adjusted_return | 0.04932 | 5.31 | -0.0883 | 2.16 |
| TURNOVER_CHANGE | 流动性 | 换手变化 | ❌ 被拒 | residual_ic | 0.03412 | 7.01 | 0.0056 | 1.82 |
| AMIHUD_20 | 流动性 | 非流动性 | ❌ 被拒 | cost_adjusted_return | -0.01225 | -2.57 | -0.0561 | 2.35 |
| TURNOVER_VOL_60 | 流动性 | 活跃度稳定性 | ❌ 被拒 | residual_ic, cost_adjusted_return | 0.02063 | 3.91 | -0.0398 | 1.74 |
| DIV_STABILITY | 红利 | 分红持续性 | 未验证（缺数据源） |  |  |  |  |  |
| FUND_HOLD_DELTA | 机构持仓 | 机构持仓变化 | 未验证（缺数据源） |  |  |  |  |  |
| PLEDGE_RATIO | 公司治理 | 股权质押 | 未验证（缺数据源） |  |  |  |  |  |
| PEAD_21 | 事件驱动 | 公告后漂移 | 未验证（缺数据源） |  |  |  |  |  |
| SHARECOUNT_CHANGE | 股东行为 | 股东户数变化 | 未验证（缺数据源） |  |  |  |  |  |
| KPLUS_20 | 技术 | K线微结构 | ❌ 被拒 | rank_ic, cost_adjusted_return, parameter_perturbation | -0.00370 | -0.63 | -0.1119 | 2.75 |
| PLUS_20 | 技术 | K线微结构 | ❌ 被拒 | rank_ic, residual_ic, cost_adjusted_return, parameter_perturbation | 0.00123 | 0.18 | -0.0519 | 1.55 |
| NRET_20 | 动量 | 隔夜收益 | ❌ 被拒 | residual_ic, cost_adjusted_return, dd_vol_ratio | -0.01100 | -2.43 | -0.1091 | 3.42 |
| INTRADAY_REV_20 | 反转 | 日内反转 | ❌ 被拒 | cost_adjusted_return | 0.01701 | 2.50 | -0.0986 | 2.09 |
| AMPLITUDE_20 | 波动率 | 振幅 | ❌ 被拒 | residual_ic, cost_adjusted_return | 0.07393 | 7.99 | -0.0367 | 1.91 |
| SHADOW_RATIO_20 | 技术 | 收盘位置 | ❌ 被拒 | residual_ic, cost_adjusted_return | 0.01295 | 1.91 | -0.0101 | 1.54 |
| IVOL_60_MKT | 波动率 | 特质波动率 | ❌ 被拒 | style_r2, residual_ic | 0.07052 | 8.42 | 0.0364 | 1.66 |

## 通过因子（1/48）

### MOM_12_1 — 12-1月动量 ✅
- rank_ic(10d) = 0.0290，t = 3.40（显著）
- 风格中性后 IC 保留 56.2%（residual_ic 通过）
- 净年化 +8.3%，回撤/波动 1.47（cost_adjusted_return、dd_vol_ratio 通过）
- 参数扰动 ±20% 符号一致（parameter_perturbation 通过）
- 结论：**在沪深300真实数据上通过全部8门验证，可进入因子库**

## 被拒因子（19/48）— 失败原因分布

| 失败门 | 因子 |
|---|---|
| cost_adjusted_return | AMIHUD_20, AMPLITUDE_20, BETA_252, INTRADAY_REV_20, KPLUS_20, MAXRET_20, MOM_6_1, NRET_20, PLUS_20, REV_1M, REV_3M, SHADOW_RATIO_20, SIZE_FLOAT, TURNOVER_20, TURNOVER_VOL_60, VOL_20, VOL_60 |
| residual_ic | AMPLITUDE_20, BETA_252, IVOL_60_MKT, MAXRET_20, NRET_20, PLUS_20, REV_3M, SHADOW_RATIO_20, SIZE_FLOAT, TURNOVER_20, TURNOVER_CHANGE, TURNOVER_VOL_60, VOL_20 |
| rank_ic | KPLUS_20, MOM_6_1, PLUS_20 |
| style_r2 | IVOL_60_MKT, SIZE_FLOAT, VOL_60 |
| dd_vol_ratio | NRET_20 |
| parameter_perturbation | KPLUS_20, PLUS_20, SIZE_FLOAT |

> 注：多数因子 IC 本身显著，但成本调整后净收益为负——A股换手成本（单边0.3%）对中高频因子侵蚀明显。这是真实数据结论，不是实现缺陷。

## 2026-12-09 券商/论文扫描新增批次（7因子）

| 因子 | 来源 | IC(10d) | t | 净年化 | 失败门 |
|---|---|---|---|---|---|
| KPLUS_20 | 东吴《PLUS的新K线》2026-12-03 | -0.0037 | -0.63 | -11.2% | rank_ic, cost, perturbation |
| PLUS_20 | 东吴（影线差分解对照） | +0.0012 | +0.18 | -5.2% | rank_ic, residual_ic, cost, perturbation |
| NRET_20 | 东吴（隔夜收益动量） | -0.0110 | -2.43 | -10.9% | residual_ic, cost, dd_vol |
| INTRADAY_REV_20 | 天风因子双周报 2026-12-08 | +0.0170 | +2.50 | -9.9% | cost_adjusted_return |
| AMPLITUDE_20 | 方正综合量价 2026-11-29 | +0.0739 | +7.99 | -3.7% | residual_ic, cost |
| SHADOW_RATIO_20 | 东吴（收盘位置） | +0.0130 | +1.91 | -1.0% | residual_ic, cost |
| IVOL_60_MKT | Detzel 2026-11-30 SSRN 7731819 | +0.0705 | +8.42 | +3.6% | style_r2, residual_ic |

要点：KPLUS 在沪深300上远弱于原文全体A股（原文IC -0.049）；AMPLITUDE/IVOL 原始IC很强但本质是波动率暴露（style R² 0.77/0.91），风格中性后保留不足；INTRADAY_REV 唯一只卡成本（IC 0.017、t=2.5，换手过高）。

## 未验证因子（28/48）

需财务/分析师/分红/持仓/股东数据，当前行情面板不可计算：
BP, EP_TTM, SP_TTM, CFP_TTM, DIVYIELD, ROE_TTM, ROA_TTM, GPOA, CFO_NI, ACCRUALS, LEV, REV_YOY, NP_YOY, ROE_DELTA_YOY, GROSSPROFIT_YOY, NP_ACCEL, SUE, EPS_REV_3M, ANALYST_UPDOWN_3M, EST_DISPERSION, TARGET_RETURN, INDUSTRY_MOM_12_1, IVOL_60, DIV_STABILITY, FUND_HOLD_DELTA, PLEDGE_RATIO, PEAD_21, SHARECOUNT_CHANGE

## 数据与复现

- 面板：`data/factor_lab/validation_panel/ashare_csi300_validation_panel.parquet`（真实数据，sidecar 含 sha256）
- OHLC 面板（K线因子用）：`data/factor_lab/panel_ohlc/csi300_ohlc.parquet`（2019-2026，300只，真实数据）
- 因子值：`data/factor_lab/factor_values/ashare_csi300_factor_values.parquet`（13因子×3参数化）；`ashare_csi300_digest_20261209.parquet`（新增7因子×3参数化）
- 复现脚本：`scripts/build_ashare_validation_panel.py`、`scripts/compute_ashare_factor_values.py`、`scripts/build_ashare_ohlc_panel.py`、`scripts/compute_digest_factors_20261209.py`
- 逐因子结果：`data/factor_lab/validation_runs/<因子ID>/`（validation_result.json + report + manifest）
