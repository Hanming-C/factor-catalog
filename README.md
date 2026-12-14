# A股中低频因子库 — 交付目录

> **约定：一份文档持续更新。** 更新只改原文件本身，不新建 v1/v2/日期副本；历史由 git 保存（`git log` / `git diff`），旧文件统一放 `_archive/`。
>
> 本目录同时是 **GitHub Pages 站点 `factor-catalog` 的源**：站点入口 `index.html` 在发布根目录，其余文件按下面四个目录归类。

## 目录结构

| 目录 | 放什么 |
|---|---|
| `factor-library/` | **因子库主表与验证产物**：`A股中低频因子库.csv`（唯一主文档）、`.xlsx` 彩色视图、`因子字典.{csv,md,pdf}`、`因子字典_打印版.md`、`validation_summary.{csv,md,json}`、`factor_library_classification.csv`、`MOM_12_1_公式与验证说明.{md,pdf}` |
| `digests/` | 每日/每周扫描日报（券商研报、高校论文、因子库更新），按日期归档，md + 同名 pdf |
| `skills/` | 三个 skill 的正文（`university-paper-discovery_SKILL.md`、`securities-factor-direction_SKILL.md`、`因子文献筛选与可信度加权_独立skill.md`）与两份使用说明 PDF |
| `docs/` | 工作说明、规范与报告：`2026-12-11-工作说明_因子目录与文献库.{md,pdf}`、`因子文献筛选与可信度加权规范.md`、`Notion可直接复制_表格模板.md`、`因子库三色方案AB对照.pdf`、`2026-12-14-实习生培训_因子库与目录站.md`（讲稿）、`实习生培训_流程报告_框架.md`（可填框架） |
| `site/` | 站点构建：`因子目录.html`（模板源，含内嵌数据）、`pages_site/`（同名副本） |
| `_archive/` | 历史版本与旧报告。**只读，不再更新。** |

发布包由 `~/Desktop/agentmatrix-research/scripts/prepare_pages_bundle.py` 生成：
它把上面的目录整树复制到 `~/Desktop/factor-catalog/`，把 `index.html` 里内嵌的文档清单改写成
带目录前缀的路径（`factor-library/…`、`digests/…`、`skills/…`、`docs/…`），并自检**清单里每个路径都存在**才结束。

## 主文档（原地更新，文件名不变）

| 文件 | 内容 | 谁生成 |
|---|---|---|
| **`factor-library/A股中低频因子库.csv`** | **因子库主表**（因子ID、类别、定义、来源、优先级、ICIR_实测_日频、复现状态、状态色…） | 人工/脚本维护，**唯一主文档** |
| `factor-library/A股中低频因子库.xlsx` | 主表的彩色视图（真实单元格底色），供阅读/打印 | `scripts/apply_status_colors.py` 原地重生成 |
| `factor-library/因子字典.csv` / `.md` / `.pdf` | 全部因子概念按 ICIR 三层排名（A 实测 / B 原文披露 / C 无 ICIR） | `scripts/build_factor_dictionary.py` + `render_factor_dictionary_print.py` |
| `factor-library/因子字典_打印版.md` | 窄栏打印版（供渲染 PDF） | `scripts/render_factor_dictionary_print.py` |
| `factor-library/validation_summary.csv` / `.md` / `.json` | 验证器 8 门逐因子结果汇总 | `scripts/generate_validation_summary.py` |
| `factor-library/factor_library_classification.csv` | 因子分类表（类别/用途/调仓频率/验证状态） | `scripts/sync_validation_to_lifecycle.py` |
| `factor-library/MOM_12_1_公式与验证说明.md` / `.pdf` | 唯一通过因子的公式、方向、8 门证据、分年度 IC、目录字段映射 | 手工整理（数据取自 validation_result.json） |
| `docs/因子库三色方案AB对照.pdf` | 三色方案 A/B 两版对照说明（含 48 因子 A/B 全量对照） | `scripts/render_ab_scheme_pdf.py` |
| `site/因子目录.html` | **可按因子/来源检索的目录页**（63 条、含原文出处链接、支持搜索筛选）；发布时复制为根目录 `index.html` | `scripts/build_factor_catalog_html.py` |

## 三色状态灯（统一口径）

| 颜色 | 含义 | 判定规则 |
|---|---|---|
| 🟢 绿 | **通过** | 验证器 8 门全部通过，可进入组合/跟踪 |
| 🟡 黄 | **需要复查** | 待开发复现：缺数据源或概念未实现；补齐数据后必须重跑 8 门验证 |
| 🔴 红 | **拒绝** | 已复现未通过：验证器明确判定未通过（IC 不显著／成本后为负／风格暴露过高等） |

- **A 版（严格）**：任何一门未过即判红。数量 绿1 / 黄28 / 红19。
- **B 版（当前采用）**：唯一未过的门是成本门的因子改判黄（可改造）。数量 绿1 / 黄31 / 红16。

刷新：`python3 scripts/apply_status_colors.py`（CSV+XLSX，`--mode A|B`）、`python3 scripts/build_factor_dictionary.py`（字典）、`python3 scripts/render_ab_scheme_pdf.py`（A/B 对照）。

## 每日更新流程（原地更新，不产生新文件）

```bash
cd ~/Desktop/agentmatrix-research

# 1) 新因子写入主表（自动去重、原子写入）
python3 scripts/append_digest_factors_to_library.py

# 2) 跑验证器（新因子）
bash scripts/run_digest_validations.sh

# 3) 重生成汇总 / 字典 / 分类（覆盖同名文件）
python3 scripts/generate_validation_summary.py
python3 scripts/build_factor_dictionary.py
python3 scripts/render_factor_dictionary_print.py
python3 scripts/sync_validation_to_lifecycle.py

# 4) 重建发布包（因子目录.html → index.html，带目录前缀 + 自检）
python3 scripts/prepare_pages_bundle.py

# 5) 提交历史（代替 v2/bak 副本）
cd ~/Desktop/quant_research && git add -A && git commit -m "因子库更新 $(date +%F)"
```

## 扫描频率

两个定时任务已由**每日**改为**每周一**执行（北京时间 09:00 高校论文 / 09:30 券商研报），日报按日期归档在 `digests/`。

## 数据来源与口径

- **真实 A 股数据**：新浪财经（akshare），沪深300 成分股 300 只，2020-01-02 ~ 2026-08-31，qfq 复权。
- **验证器**：`research_core.factor_lab.cli validate`，8 门（coverage/rank_ic/oos_seal/style_r2/residual_ic/cost_adjusted_return/dd_vol_ratio/parameter_perturbation）。
- **⚠️ 口径提醒**：合成面板的 `turnover_20d`（ICIR 3.19）是注入信号，**已排除**，不参与任何排名。
- **⚠️ 范围提醒**：A 层 ICIR 只代表沪深300 大盘池，小盘 alpha（如 KPLUS）在此池天然测不到。
