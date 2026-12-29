# Notion 可直接复制表格模板（两个 skill 汇总）

> 用法：复制每个代码块里的内容 → 在 Notion 页面 `Cmd+V` 粘贴 → 自动生成表格。
> 每行用 Tab 分隔，Notion 识别后弹出"创建表格"提示，确认即可。
> 示例行可删除，只留表头就是空模板。

---

## 1. university-paper-discovery — Search-log 模板

```
searched_at	source/platform	query	filters/time window	hits screened	eligible IDs	result/failure
2026-12-08	arXiv API	"equity factor" AND "China"	近7天	12	3	完成
2026-12-08	Crossref	title:"momentum"	2020-2026	8	2	完成
2026-12-08	CNKI	"动量" AND "A股"	近7天	—	—	超时，未查询
```

## 2. university-paper-discovery — QS 优先级分级

```
优先级	QS WUR 范围	含义
QS-1	1–100	最高优先，深入评审
QS-2	101–300	高优先
QS-3	301–500	常规优先
QS-4	501+ 或确认未上榜	较低优先；研究直接相关或论文强时仍纳入
Pending	排名未核实	不猜测、不分配；仅当独立相关时纳入，再补核排名
```

## 3. university-paper-discovery — 相关性分类

```
分类	定义
核心	直接检验股票因子、收益可预测性、资产定价模型或中国/A股市场效应
相关	方法/数据可能迁移到因子研究，但本身不是直接检验
排除	与股票市场/因子无实质关联；仅在解释边界决策时记录
```

## 4. university-paper-discovery — 运行状态行（非表格，直接复制文本）

```
完成/部分完成｜窗口｜新增数｜失败来源
```

示例：`完成｜2026-12-01~12-08｜3｜无`

---

## 5. securities-factor-direction — Search-log 模板

```
scanned_at	source/platform	query	filters/window	hits screened	eligible IDs	result/failure
2026-12-08	华泰金工官网	"因子拥挤"	近30天	5	2	完成
2026-12-08	慧博投研	"低波因子" AND "A股"	2026年	15	4	部分完成（登录墙）
```

## 6. securities-factor-direction — 三维打分表

```
维度	评分（1-5）	一句理由
证据强度	4	3篇独立报告+1篇论文支持，样本5年，OOS一致
A股适配	3	需点时财务数据，公告日可得；T+1/涨跌停已考虑
实现成本	2	数据需付费供应商，月调仓换手高
```

## 7. securities-factor-direction — 方向优先级

```
优先级	含义
高	证据强、A股可实施、成本可控，建议下一步研究
中	有支持证据但需进一步验证或成本偏高
低	仅监控，暂不行动
```

## 8. securities-factor-direction — 报告类型

```
报告类型	含义
深度报告	系统性深挖，含完整回测
专题报告	聚焦单一主题
定期跟踪	按周期更新
点评	事件/数据快评
行业/策略报告	行业或大盘策略视角
```

## 9. securities-factor-direction — 因子家族清单（单列表格）

```
因子家族
估值
盈利质量
成长
动量/反转
低波
流动性
红利
规模
预期/分析师
事件驱动
机构持仓
公司治理
股东行为
另类数据
```

---

## 10. 通用 — 报告结构清单（两个 skill 共用）

```
报告要素	说明
搜索日期与范围	本次扫描的时间窗口、来源层级、假设
新增条目	标题/来源/验证状态/证据等级/规范链接
候选方向或因子更新	结构化评审队列，不静默改目录
覆盖日志	查询过的平台、查询族、访问失败、未获取全文
引用与链接	每条结论挂可验证来源
```
