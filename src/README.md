# src/ — 站点生成源码（两版页面的重建入口）

本目录是线上两个页面的**生成源码**，GitHub 上只有页面成品，源码在这里备份，桌面丢了也能重建。

| 页面 | 线上地址 | 生成物 | 生成脚本 |
|---|---|---|---|
| 因子目录（之前那版）· IC/ICIR 排名 + 文档中心 | https://hanming-c.github.io/factor-catalog/ | `index.html` | `prepare_pages_bundle.py` |
| 因子库目录（新做那版）· 信任分级 S/A/B/C/D + 左列表右详情 | https://hanming-c.github.io/factor-catalog/factor-db/ | `factor-db/index.html`、`factor-db/data/*` | `build_factor_db_snapshot.py` → `build_factor_db_site.py`（公式由 `tex2svg.cjs` 用 MathJax 渲成显示样式 SVG） |

## 重建步骤

```bash
# 0) 一次性依赖：构建期公式渲染器（MathJax，node 直跑，不联网渲染页面）
#    cd ../agentmatrix-research/tools/mathjax && npm install mathjax-full   # 只需装一次
# 1) 因子库目录：数据快照（读 factor-library/ 里的因子字典、主表、验证汇总）
python3 src/build_factor_db_snapshot.py     # → site/factor-db/data/{factors.json,dictionary.csv,dictionary.json}
# 2) 因子库目录：单文件页面（数据内嵌，file:// 可直开）
python3 src/build_factor_db_site.py         # → site/factor-db/index.html
# 3) 打包：两版页面 + digests/ skills/ factor-library/ docs/ 一并写入发布目录
python3 src/prepare_pages_bundle.py         # → ~/Desktop/factor-catalog/（含 factor-db/、src/）
# 4) 发布（SSH，无需 token）
git clone --depth 1 git@github.com:Hanming-C/factor-catalog.git /tmp/fc && cd /tmp/fc
find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} + && cp -R ~/Desktop/factor-catalog/. . && git add -A
git -c user.name="Hanming-C" -c user.email="hanmingcui@users.noreply.github.com" commit -m "publish" && git push origin main
```

## 因子库目录的字段与分级口径

- **字段**对齐 AgentMatrixLab 因子库（`factor-db-dashboard`）：`factor_id`（本库命名空间 `HM:<因子ID>`）、`name_cn`、`category/subcategory`、`data_source`、`frequency`、`coverage`、`history_start`、`definition`、`formula_expr/formula_latex`、`logic_notes`、`application`、`cautions`、`trust_tier`、`trust_evidence`，另保留本库口径列 `icir_tier`（字典三层）、`priority`、`status_color`、`metrics`、`source_refs`、`blockers`。
- **信任分级（照其定义，不许虚标）**：`S` 官方真值 CSV 逐因子比对通过 → **本库 0**；`A` 九道验真闸门（G2 闸门4—12）全过 → **本库 0**（只有 8 门验证器，缺多重检验校正 DSR/FDR、市场分段、可执行性逐项、冗余去重）；`B` 真实数据已接入；`C` 未在真实数据上产出；`D` 验证未通过/淘汰。
- 本库仅为自有因子快照，**未向 AgentMatrixLab 因子库提交任何数据**。
