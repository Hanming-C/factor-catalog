# mining —— A股因子自动挖掘流水线（代码）

从公开文献（arXiv / OpenAlex / 券商研报 / 本地已存档 PDF）自动发现 → 取原文 → 抽因子 → 引文级核验 → 去重 → 入库 → 站点更新的流水线。
**只收中国 A 股中低频因子；只有「抽取」一步调用模型，其余全是确定性代码。**

完整说明见 [`mining/README.md`](mining/README.md)。这里是代码副本，运行时依赖三个目录（可用环境变量覆盖）：

| 环境变量 | 默认值 | 用途 |
|---|---|---|
| `QUANT_RESEARCH` | `~/Desktop/quant_research` | 因子字典 CSV / 主表 / 站点数据 |
| `FACTOR_OPS_SRC` | `~/Desktop/factor-ops/src` | 算子引擎（L1 数值指纹） |
| `FACTOR_LIT` | `~/Desktop/factor-lit` | 文献来源库与已存档 PDF |

```bash
cd mining
python3 -m mining.discover --channels arxiv,openalex --days 30 --limit 60
python3 -m mining.fetch --limit 4
#   抽取：读 PDF 写 data/mining/payload_<id>.json（唯一模型环节）
python3 -m mining.gates  --article <id> --payload ../data/mining/payload_<id>.json
python3 -m mining.dedup  --article <id>
python3 -m mining.ingest --article <id> --dry-run
python3 -m mining.queue status
```

## 模块

| 文件 | 作用 |
|---|---|
| `queue.py` | SQLite 任务池与状态机（discovered→fetched→parsed→extracted→gated→ingested，另有 skipped/failed） |
| `discover.py` | arXiv / OpenAlex / 本地存档 三渠道发现，带相关性闸 |
| `fetch.py` | 下载原文、sha256、页数；非 PDF 判失败并留原因 |
| `gates.py` | 七条门禁：字段齐、构造可解析、引文逐字落在声明页、IC/分层数值在引文里、数值不越界、sha256 一致、verified 显式为 true |
| `dedup.py` | L0 结构哈希 / L1 数值指纹 / likely_dup 疑似（不自动合并） |
| `ingest.py` | 只入 `dedup=new`，回写 factor_id 与文章状态 |
| `config.py` | 路径解析（上面三个环境变量） |

## 设计约束（改代码前先读）

1. 模型只负责「从原文抄」，抄不全就留空，不许补公式、补 IC、补样本区间。
2. `likely_dup` 绝不自动合并；`gate` 不过的候选不入库；因子库体检 19 项不全绿不发布。
3. 去重索引随因子库增长重建（`--rebuild-index`）；现有 1,126 条公式中约 632 条能被算子引擎求值，其余是中文散文式写法，所以 L0/L1 之外必须有疑似层兜底。
4. 抽取值按「每天 4 篇」起步，先跑准再提并发。
