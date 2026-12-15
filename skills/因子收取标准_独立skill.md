---
name: factor-intake-standard
description: "Use when deciding if a factor may enter the dictionary."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [factors, intake, dictionary, screening, gate]
    category: research
    related_skills: [factor-literature-screening, factor-literature-library, factor-lab-validation, university-paper-discovery, securities-factor-direction]
---

# 因子收取标准（「因子字典」入库口径）

## When to Use

要把某条从文献/研报里提取的因子收进「因子字典」时；要判断一条已入库的条目该不该留（自查/复核）；要回答“这条因子为什么能收 / 为什么被拒”时。

## 0. 一句话

**合格文章/研报里的因子 → 直接进「因子字典」**；但它必须是**真因子**（有具体构造）且**看得到原文**。
字典是「多多益善」的全集目录，**不跑验证器、不打红黄绿、不分 S/A/B/C/D、不等复现**——「待复现/未验证」**不是**拒收理由。

> 分工：本 skill 只管「这个因子能不能收进字典」；怎么找文章看 `university-paper-discovery`（高校）/ `securities-factor-direction`（券商）；文献本身怎么打分看 `factor-literature-screening`；入库后的上线链看 `factor-lab-validation`。

---

## 1. 收取的四个必要条件（缺一不可）

| # | 条件 | 说明 |
|---|---|---|
| ① | **相关性** | 与股票截面收益 / 因子研究直接相关（A 股中低频优先；海外证据可收但要在备注里标市场） |
| ② | **具体构造 formula** | 说得清「怎么算」：变量 + 窗口/回看期 + 频率 + 数据字段。写成一句话口号、或只写「用 XX 模型预测」而不给特征与训练口径，**不算构造** |
| ③ | **可核对的结果证据** | 原文的 **IC / ICIR 数值**，或**分层 / 多空收益**等可复核测试结果——**至少其一**（文章级 `article_ok` / `ic_source`，或该因子自己的 `ic` / `icir`） |
| ④ | **可点开的原文出处 link** | 原文链接（arXiv / SSRN / doi / 期刊页 / 研报页 / PDF）**或**我们文献库里已存档的原文 PDF。**看不到原文不收**——不要拿搜索结果页、聚合页导航、本库 CSV 兜底 |

同时：**同名重复不收**（候选表 / `因子字典.csv` / 主表里已有的不再重复入库）。

---

## 2. 直接拒收：这些「不是因子」

- **方法论 / 框架 / 复现筛选口径**——名字带「（框架）」「筛选口径」、category 写「方法论」的都属于这类
- **择时 / 因子轮动 / 组合构建思路**（在没有 IC/ICIR 数值时）
- 只罗列因子名称的、只给定性结论的、只有行情观点的 → 可在日报里作边界记录，但**不作为正文条目入库**
- 同名重复条目

**例外**：上述类型若给出**可核对的 IC/ICIR 数值**，就按因子正常收。

### 反例（2026-12-14 实际移出，4 条）

| 条目 | 不合格原因 |
|---|---|
| 中国异象复现筛选口径（469 变量） | 方法论/复现口径；无 IC/ICIR；**无原文链接** |
| 中国因子动物园的贝叶斯筛选（框架） | 筛选框架，无 IC/ICIR 数值 |
| 动态主题选择 + 两阶段多空组合（框架） | 框架，无 IC/ICIR |
| 因子状态切换/因子轮动 | 备注自述「方法论，非单因子」，无 IC/ICIR |

（同时：`长期动量 MOM_24_1` 当初只是「链接没取到」，补齐原文链接后保留——**缺链接要去找，不是直接删**。）

---

## 3. 必填字段（写进候选表）

| 字段 | 必填 | 说明 |
|---|---|---|
| `name` | ✅ | 因子名（中文名优先，附英文/代号） |
| `formula` | ✅ | 构造（原文口径；能落成变量 + 窗口就落成变量 + 窗口） |
| `source` | ✅ | 来源（机构 + 日期 + 文章标题） |
| `link` | ✅ | **可点开的原文链接**（文献/研报来源必填；自有复现除外） |
| `article_ok` 或 `ic` / `icir` | ✅（至少其一） | 结果证据：文章级位置说明，或该因子数值 |
| `src_type` | ✅ | `高校论文` / `券商研报` / `自有复现（真实A股）` / `库内既有` |
| `category` `data` `market` `evidence` `note` `prio` | 可选 | 类别 / 数据与样本 / 市场 / 证据级别（摘要·全文）/ 备注 / 优先级 |

---

## 4. 入库流程（唯一入口）

```bash
cd ~/Desktop/agentmatrix-research
python3 scripts/add_dict_factors.py --in new_factors.json --dry-run --src-type 高校论文   # 先看拒绝明细
python3 scripts/add_dict_factors.py --audit                                              # 候选表自查：不合规应为 0
python3 scripts/add_dict_factors.py --in new_factors.json --src-type 高校论文             # 正式入库（只写候选表）
# 上线链（顺序不能换）：
python3 scripts/build_factor_dictionary.py && python3 scripts/render_factor_dictionary_print.py \
 && python3 scripts/build_factor_db_snapshot.py && python3 scripts/build_factor_dict_page.py \
 && python3 scripts/prepare_pages_bundle.py     # 再把发布包推到 Hanming-C/factor-catalog
```

- **只写 `factor-library/因子字典_候选.csv`**：`因子字典.csv` 是生成物，直改会被下次重建冲掉；因子**不要硬编码进生成脚本**。
- **`--src-type` 必带**（`高校论文` / `券商研报`）：漏了该因子在站点「来源」筛选里落空（脚本兜底值「未标注」只是补救）。
- 入库前先查自家资料：`factor-lit/literature.json`（有存档全文就按全文判定）、`factor-library/因子字典*.csv`（已在字典标「已在字典」，不重复入库）。

---

## 5. 移出机制（留痕，不丢资料）

已入库但不符合标准的条目，从**候选表**移出并写一行到 `factor-library/因子字典_移出记录.csv`：
`移出日期 / 因子名 / 来源 / 原文出处 / 移出理由 / 原公式字段`。
移出理由要能落到本标准的具体条件（如「方法论/框架类，无 IC/ICIR 证据、无原文链接」）。**不要直接改 `因子字典.csv`**（生成物）。

---

## 6. 发布前自查清单

- [ ] 每条新增都能点开原文（链接实测可访问，不是搜索页/聚合页）
- [ ] 每条都能回答「怎么算」（有变量/窗口，不是口号）
- [ ] 每条都有 IC/ICIR 或分层·多空结果；确实原文未披露的，在备注里写明「原文未披露 IC/ICIR」
- [ ] 方法论 / 框架 / 复现口径 / 择时轮动类**一条都没进**
- [ ] `--audit` 输出「不合规条数: 0」
- [ ] 站点「来源」筛选里没有落空（`未标注`）条目
