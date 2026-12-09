# A股中低频因子库 — 交付目录

> **约定：一个文档，持续更新。** 每天更新只改下面这几个文件本身，不新建 v1/v2/日期副本。
> 历史版本由 git 保存（`git log` / `git diff` 可查），旧文件统一放在 `_archive/`。

## 主文档（每日原地更新，文件名永不变）

| 文件 | 内容 | 谁生成 |
|---|---|---|
| **`A股中低频因子库.csv`** | **因子库主表**（因子ID、类别、定义、来源、优先级、ICIR_实测_日频、复现状态、状态色…） | 人工/脚本维护，**唯一主文档** |
| `A股中低频因子库.xlsx` | 主表的彩色视图（真实单元格底色），供人阅读/打印；每次更新由 `scripts/apply_status_colors.py` 原地重生成 | 脚本生成 |
| `因子字典.csv` / `.md` / `.pdf` | 全部因子概念按 ICIR 三层排名（A 实测 / B 原文披露 / C 无 ICIR） | `scripts/build_factor_dictionary.py` + `render_factor_dictionary_print.py` |
| `validation_summary.csv` / `.md` / `.json` | 验证器 8 门逐因子结果汇总 | `scripts/generate_validation_summary.py` |
| `factor_library_classification.csv` | 因子分类表（类别/用途/调仓频率/验证状态） | `scripts/sync_validation_to_lifecycle.py` |
| `因子字典_打印版.md` | 窄栏打印版（供渲染 PDF） | `scripts/render_factor_dictionary_print.py` |
| `因子库三色方案AB对照.pdf` | 三色方案 A/B 两版对照说明（含 48 因子 A/B 全量对照） | `scripts/render_ab_scheme_pdf.py` |
| `MOM_12_1_公式与验证说明.md` / `.pdf` | 唯一通过因子的公式、方向、8 门证据、分年度 IC、目录字段映射 | 手工整理（数据取自 validation_result.json） |

## 三色状态灯（统一口径）

| 颜色 | 含义 | 判定规则 |
|---|---|---|
| 🟢 绿 | **通过** | 验证器 8 门全部通过，可进入组合/跟踪 |
| 🟡 黄 | **需要复查** | 待开发复现：缺数据源或概念未实现；补齐数据后必须重跑 8 门验证 |
| 🔴 红 | **拒绝** | 已复现未通过：验证器明确判定未通过（IC 不显著／成本后为负／风格暴露过高等） |

生成/刷新：`python3 scripts/apply_status_colors.py`（因子库 CSV+XLSX，`--mode A|B`）、`python3 scripts/build_factor_dictionary.py`（因子字典）、`python3 scripts/render_ab_scheme_pdf.py`（A/B 对照 PDF）。

- **A 版（严格）**：任何一门未过即判红。数量 绿1 / 黄28 / 红19。
- **B 版（当前采用）**：唯一未过的门是成本门的因子改判黄（可改造）。数量 绿1 / 黄31 / 红16。

| `因子目录.html` | **可按因子/来源检索的目录页**（63 条，含原文出处链接，支持搜索与筛选）；`pages_site/index.html` 为可直接发布的同名副本 | `scripts/build_factor_catalog_html.py` |

## 子目录

- `digests/` — 每日扫描日报（券商研报、高校论文、因子库更新），按日期归档，属于日志、不合并。
- `Skills/` — 两个 skill 的说明文档。
- `_archive/` — 历史版本与旧报告（v1/v2/bak、41因子报告、原始 scan JSON）。**只读，不再更新。**

## 每日更新流程（原地更新，不产生新文件）

```bash
cd ~/Desktop/agentmatrix-research

# 1) 新因子写入主表（自动去重、原地原子写入）
python3 scripts/append_digest_factors_to_library.py

# 2) 跑验证器（新因子）
bash scripts/run_digest_validations.sh

# 3) 重生成汇总 / 字典 / 分类（覆盖同名文件）
python3 scripts/generate_validation_summary.py
python3 scripts/build_factor_dictionary.py
python3 scripts/render_factor_dictionary_print.py
python3 scripts/sync_validation_to_lifecycle.py

# 4) 提交历史（代替 v2/bak 副本）
cd ~/Desktop/quant_research && git add -A && git commit -m "因子库更新 $(date +%F)"
```

## 扫描频率

两个定时任务已由**每日**改为**每周一**执行（北京时间 09:00 高校论文 / 09:30 券商研报），
日报仍按日期归档在 `digests/`。

## 数据来源与口径

- **真实 A 股数据**：新浪财经（akshare），沪深300 成分股 300 只，2020-01-02 ~ 2026-08-31，qfq 复权。
- **验证器**：`research_core.factor_lab.cli validate`，8 门（coverage/rank_ic/oos_seal/style_r2/residual_ic/cost_adjusted_return/dd_vol_ratio/parameter_perturbation）。
- **⚠️ 口径提醒**：合成面板的 `turnover_20d`（ICIR 3.19）是注入信号，**已排除**，不参与任何排名。
- **⚠️ 范围提醒**：A 层 ICIR 只代表沪深300 大盘池，小盘 alpha（如 KPLUS）在此池天然测不到。
