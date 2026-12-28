# src/ — 站点构建源码

线上「因子字典」单页（<https://hanming-c.github.io/factor-catalog/>）的生成源码备份。GitHub 上只放页面成品；桌面丢了也能照这里重建。

| 步骤 | 脚本 | 产出 |
|---|---|---|
| 1. 读主表 + 候选表 + 文献库，统一分类与频率判定 | `build_factor_db_snapshot.py` | `factor-db/data/{factors.json,dictionary.csv,dictionary.json,definitions.json,calc_exprs.json,formulas.json}` |
| 2. 生成单页（数据内嵌 + 公式渲 SVG） | `build_factor_dict_page.py` | `factor-db/index.html`，发布时复制为仓库根 `index.html` |
| 3. 分布统计（大类 / 子类 / 因子集 / 来源） | `build_factor_distributions.py` | `factor-db/data/distributions.json` |
| 4. 打包 + 自检 | `prepare_pages_bundle.py` | `~/Desktop/factor-catalog/`（含 `digests/ skills/ factor-library/ docs/ src/`） |

## 重建步骤

```bash
cd ~/Desktop/agentmatrix-research

# 依赖：构建期把 LaTeX 渲成 SVG 需要 node + mathjax-full（只装一次）
#   cd tools/mathjax && npm install mathjax-full

python3 scripts/build_factor_db_snapshot.py
python3 scripts/build_factor_dict_page.py
python3 scripts/build_factor_distributions.py
python3 scripts/prepare_pages_bundle.py        # 自检：清单里每个路径都必须存在

# 发布（SSH，不用 token）
git clone --depth 1 git@github.com:Hanming-C/factor-catalog.git /tmp/fc && cd /tmp/fc
find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -R ~/Desktop/factor-catalog/. . && git add -A && git commit -m "publish" && git push origin main
```

## 分类与频率判定

- 8 大类 / 40 子类 + 13 个因子集，全部由 `scripts/factor_taxonomy.py` 的规则计算：
  **公式语义优先**（算子与输入字段）→ 名称关键词兜底 → 极少数落「其他」。
- 改分类只需改规则文件后重跑快照，不动数据。
- 中低频判定：`freq_class` / `freq_reason` 写进每条记录；需分钟/逐笔数据的标记为高频，保留但不计入中低频。

## 字段口径

- 命名空间 `HM:<因子ID>`；字段对齐通用因子库结构：`factor_id`、`name_cn`、`category/subcategory`、`factor_set`、`freq_class`、`definition`、`formula_expr/formula_latex`、`calc_logic`、`data_source`、`frequency`、`coverage`、`history_start`、`metrics`、`source_refs/source_links`、`trust_evidence`。
- `history_start` = **原文样本起点**（不是我们的验证面板起点 2020-01-02），两者不可混用。
- `metrics` 里原文披露值与复现值分列，不互相覆盖；Rank IC 与 ICIR 不同字段，不折算。
- 没有原文 IC 的条目 `metrics` 留空，标「公开定义（无原文 IC）」，不编造数值。

## 口径提醒

本库只收录、不做通过 / 拒绝判定，**不接验证器、不打灯号**。早期基于回测结果的分级产物已移入 `_archive/`，只读存档；现行标准以仓库根 `README.md` 为准。
