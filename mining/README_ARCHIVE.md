# 自动挖掘产线（归档记录）

**状态：已停用（2026-12-24）。** 当前工作流不使用这套脚本——因子发现与入库仍走
`university-paper-discovery` / `securities-factor-direction` 两个 skill 的原有步骤（周一 09:00 / 09:30）。
本目录仅为记录：当时写过的任务池、下载回落、取页、门禁、去重、入库、成本台账。

实测留下的两个数字，供以后参考：
- OA 落地页 → PDF 的回落链（citation_pdf_url / Unpaywall / Semantic Scholar / arXiv）把下载成功从 1/6 提到 5/14；
- 先取页再读（按 IC/多空/因子定义打分，只送前几页）把单篇送入字符压掉 69%–94%。

本地完整数据（160 篇队列、PDF、取页包）在 `~/Desktop/quant_research/_archive/mining-2026-12-24/`。
