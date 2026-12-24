# A股因子自动挖掘流水线（mining）

> 发布位置：<https://github.com/Hanming-C/factor-catalog/tree/main/mining>（挖掘代码属于 factor-catalog 这个项目）。
> 本地改完后跑 `python3 scripts/publish_mining.py` 同步，没变化不会产生提交。

目标：把「发现文献 → 取原文 → 抽因子 → 核验 → 去重 → 入库」变成无人值守的流水线，
**A 股口径固定、原文证据强制、去重不合并歧义项**。

```
discover ──▶ queue.sqlite ──→ fetch ──→ extract（AI）──→ gates ──→ dedup ──→ ingest ──→ 站点
 (渠道)        (任务池)         (PDF)      (候选 JSON)      (合规)     (L0/L1/疑似)   (候选表)
```

## 命令

```bash
cd ~/Desktop/agentmatrix-research

# 1 发现（arXiv / OpenAlex / 本地已存档 PDF）
python3 -m mining.discover --channels arxiv,openalex --days 60 --limit 60
python3 -m mining.discover --channels archive          # 历史重挖：把已存档 PDF 直接入队

# 2 下载原文（成败都留痕，失败会自动重试）
python3 -m mining.fetch --limit 10

# 3 抽取：由 AI 读 PDF，按 schema 写 payload（见下节），每篇一个 JSON
#    python3 -m mining.gates --article <id> --payload payload.json

# 4 门禁（字段 + 引文逐字 + 指标数值 + sha256）
python3 -m mining.gates --article <id> --payload payload.json
python3 -m mining.gates --self-test            # 自检闸门本身

# 5 去重（L0 结构 / L1 数值 / likely_dup 疑似）
python3 -m mining.dedup --rebuild-index
python3 -m mining.dedup --article <id>

# 6 入库（只入 dedup=new 的；候选表列会被完整保留）
python3 scripts/add_dict_factors.py --in data/mining/ingest_<slug>.json --dry-run
python3 scripts/add_dict_factors.py --in data/mining/ingest_<slug>.json
python3 scripts/build_dictionary_all.sh   # 或逐条：build_factor_dictionary → snapshot → page → bundle
python3 scripts/audit_library.py          # 19 项体检，必须全绿再发布

# 7 看池子
python3 -m mining.queue status

# 两个渠道各自的第二部分（同一条产线，只有 --channel / --src-type 不同）
#   学界：--channel arxiv,openalex,university,archive --src-type 高校论文
#   业界：--channel broker,sina                      --src-type 券商研报
python3 -m mining.queue add --url "<研报或论文链接>" --title "<标题>" --channel broker
python3 -m mining.fetch --channel broker --limit 10
python3 -m mining.batch prepare --channel broker --limit 10

# 省钱两件套（推荐每天都跑）
python3 -m mining.batch prepare --limit 10   # 给已下载文献生成「取页包」+ 任务清单
python3 -m mining.locate --article <id>      # 单篇：只取含 IC/因子定义/表格的那几页
```

## 任务池状态机

`discovered → fetched → parsed → extracted → gated → ingested`，另有 `skipped`（非因子/非 A 股）、`failed`（重试 3 次后停下，原因写 `last_error`）。
一篇文章失败不影响其它文章；断点续跑从 `status` 继续。

## 抽取 payload 约定（AI 必须按这个交）

```json
{"candidates": [{
  "name_cn": "三个月反转（REVERSE_3M）",
  "formula": "(-1)*ts_return(close,60)",
  "category": "量价/反转",
  "source": "东方证券 2024-03-03《…》",
  "link": "https://…pdf",
  "evidence": "图4 沪深300：三个月反转（反向）一周 0.87%…",
  "evidence_type": "分层/多空",            // 或 "IC"
  "ic_value": "0.87%",                     // evidence_type=IC 时必填
  "definition_quote": "原文逐字原句",       // 必须能在 PDF 指定页里找到
  "definition_page": 5,
  "result_quote": "原文逐字原句",           // 分层/多空 或 IC 的那一行
  "result_page": 6,
  "market": "沪深300",
  "sha256": "<任务池里的 sha256>",
  "verified": true
}]}
```

门禁会拦下：字段缺、引文对不上页、IC 数值不在引文里、数值越界、sha256 不符、verified 不是 true。

## 成本控制（把钱花在「抽取」上）

| 手段 | 做什么 | 实测 |
|---|---|---|
| `resolve.py` | OA 落地页 → citation_pdf_url / 页内 PDF 链接 / Unpaywall / Semantic Scholar / arXiv 逐级回落 | 下载成功 1/6 → 5/14（失败的多是出版社 403 与 Zenodo 数据集 DOI） |
| `locate.py` | 确定性「取页」：按 IC/多空/因子定义/表格/样本期打分，只把前几页送模型 | 单篇压缩 **69%–94%** |
| `batch.py` | 一次给 N 篇生成取页包与任务清单（`data/mining/extract_tasks.json`） | 5 篇：181,764 → 28,800 字符，**省 84.2%** |

换算成钱：整篇平均约 3.6 万字符/篇，取页包约 5.8 千字符/篇，模型这部分的 token 直接降八成。

## 用量与费用（每轮简报必须给）

```bash
python3 -m mining.cost record --article <id> --in 3600 --out 1200   # 抽取完记一笔
python3 -m mining.cost estimate --article <id>                       # 读之前先估
python3 -m mining.cost report --days 7                               # 汇总：tokens / 估算费用 / 单因子成本
```

单价不写死在逻辑里，用环境变量改：`MINING_PRICE_IN`（默认 2.0 元/百万输入）、`MINING_PRICE_OUT`（默认 8.0 元/百万输出）。
**报表里必须注明「按当前单价估算，非账单」**——真实账单以平台为准。

估算口径：`token ≈ 字符 / 1.5`（中英混排保守值），输出按每篇 1.2k tokens 估。

实测（一篇 37,282 字符的论文）：

| 读法 | 送入字符 | 估算输入 tokens | 估算费用 |
|---|---:|---:|---:|
| 整篇读 | 37,282 | 24,854 | ¥0.0593 |
| 取页包（1/6/7 页） | 5,400 | 3,600 | **¥0.0168** |

周频 10 篇的量级：约 3.6 万输入 tokens + 1.2 万输出 ≈ **¥0.17/周**（按默认单价）。

## 去重三层

| 层 | 依据 | 命中后 |
|---|---|---|
| L0 | 规范化表达式（`$` 去掉、别名统一、交换律排序、窗口保留） | `same_formula` |
| L1 | 我们的算子引擎在合成面板上算一遍，4 位小数数值指纹 | `same_value` |
| 疑似 | 名称二元组相似度 + 核心词 + 窗口 | `likely_dup`（**不自动合并**，等人工确认） |

索引缓存在 `data/mining/dedup_index.json`（1,125 条公式 → L1 可算 632 条）。

## 已经踩过的坑（都修了）

1. `add_dict_factors.py` 按 20 列写回，会把候选表后来加的 `factor_set / link_status / link_note` **整列删掉** → 改为按现有表头写。
2. OpenAlex 的 `search` 相关度很松，会把医学/教育论文当因子文献 → 加 `primary_topic.field.id:fields/20` + 「中国 + 因子词」双关键词闸。
3. arXiv 的 `all:"A-share" OR cat:*` 优先级会把无关论文带进来 → 改成 `(abs:… ) AND (cat:…)` + 事后相关性闸。
4. 新浪研报页存在「路径写错=空壳页」的情况（9 字）→ 门禁要求引文能在 PDF 逐字找到，空壳页会直接失败。
