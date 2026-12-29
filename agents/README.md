# 多 agent 分工：来源发现员 + 来源审查员

> 目的：**让「找新来源」和「判能不能用」由两个 agent 分开做**，一个只许扩边界、一个只许守边界，标准仍然只有一份。
>
> 运行环境：团队工作区 Multica（本机 Hermes 运行时）。本文档解释模式；两份 instructions 全文就在同目录。

---

## 一、一句话说清这个模式

我们现在固定扫描的来源（arXiv / SSRN / NBER / 期刊会议 / 新浪研报 / 东方财富 / 慧博 …）已经用惯了。
要想再往上加，需要有人去找「第 11、12 条链接」，并且有人独立判断它到底能不能用。

| | 来源发现员 | 来源审查员 |
|---|---|---|
| 一句话 | 在**已有清单之外**找新来源，只登记 | 按**我们自己的标准**判它能不能用 |
| 输出 | 候选来源卡片（建 issue） | ✅通过 / ❌退回 / ⚠️待人工（同 thread 回帖） |
| 边界 | **只登记，不判定、不入库** | **只判定，不改库、不放宽标准** |
| 依据 | 已有清单（来源库 + 因子字典 link 列 + 两份渠道 skill 的平台清单） | `skills/因子收取标准_独立skill.md`（唯一权威） |
| instructions | [`source-discovery.md`](source-discovery.md) | [`source-review.md`](source-review.md) |

**为什么必须拆开**：一个 agent 又找又判，就会自己给自己盖章——先看中某个来源，再去找理由证明它好。
拆开以后还加了一条硬规矩：**审查员不读发现员的推荐理由**，只看链接、自己重新打开核一遍。

---

## 二、交接方式：用 issue 当队列

```
来源发现员  ──建 issue──▶  「来源候选：<域名>（<页面类型>）」
                                  │
来源审查员  ──同 thread 回帖──▶  ## 审查结论：✅通过 / ❌退回 / ⚠️待人工
                                  │
人        ──最后点头──▶  采纳：写进来源库、记一条来源发现记录
```

人只做最后一步（点头）。中间动手的、判定的，都是 agent，而且每一步都留在 Multica 的 issue 里，谁提的、谁判的、判据是什么，随时可翻。

模板见 [`examples/来源候选_示例.md`](examples/来源候选_示例.md) 与 [`examples/审查结论_示例.md`](examples/审查结论_示例.md)。

---

## 三、三条纪律（不做就退化成自我确认）

1. **审查员不读推荐理由**
   只看候选链接，自己打开、自己核页数、自己找 IC 在哪一页。理由：读了推荐语就容易变成“替他找证据”，两个人一起错。
2. **每轮限量：最多 3 个新域名**
   宁少不凑数。发现员提交时要在同一份卡片里写清：本轮试了几个、交了几个、放弃几个（及为什么）。
3. **看通过率，而且只调发现端**
   审查员每轮给一句总结：通过率 = 通过数 / 收到数。
   - 通过率 **> 80%** → 提示“可能偏宽松，建议抽查两条已通过的”；
   - 通过率 **< 10%** → 提示“发现员在凑数，让它换方向”，**而不是放宽标准**。

---

## 四、权限与成本（都是为“只跑在你自己机器上”设的）

| 项 | 设置 | 原因 |
|---|---|---|
| 权限 | `private`（只有自己能看到、能派活） | 不想让别人派的任务在这台笔记本上跑、吃本机额度 |
| 并发 | `max-concurrent-tasks = 1` | 一次只跑一个，避免两个 agent 撞车 |
| 运行时 | 本机 Hermes 运行时 | 能直接读本地文件（标准、来源库、因子字典），不用再上传一份副本 |
| 触发 | **手动派活，不建定时任务** | 只有想扩来源面的时候才跑，不产生固定开销 |

---

## 五、怎么复现（换台机器 / 换工作区时照这个）

```bash
# 1) 看本机运行时 id
multica runtime list

# 2) 建两个 agent（把 <runtime-id> 换成上面查到的本机 Hermes 运行时）
multica agent create --name "来源发现" --runtime-id <runtime-id> \
  --permission-mode private --max-concurrent-tasks 1 \
  --description "在现有来源清单之外发现新的文献/研报来源（第 11、12 条）；只登记候选，不判定、不入库。" \
  --instructions-file agents/source-discovery.md

multica agent create --name "来源审查" --runtime-id <runtime-id> \
  --permission-mode private --max-concurrent-tasks 1 \
  --description "按因子收取标准独立审查候选来源能否使用；只出结论与证据，不改库、不放宽标准。" \
  --instructions-file agents/source-review.md
```

> agent id 是**工作区内**的编号，换工作区就会变，所以这里只记创建命令，不记 id。
> 本仓库的两次创建记录：来源发现 `b37881ad-4735-40fb-a2f8-bc2b71fe5200`，来源审查 `26d69892-10bf-46a6-a9ff-257728298693`（factorlab 工作区，2026-12-29）。

---

## 六、改了 instructions 之后要做什么

instructions 有**两处副本**，改完必须都同步，否则会出现“仓库里是新版、线上跑的是旧版”：

| 位置 | 怎么同步 |
|---|---|
| 本机源文件 `~/Desktop/quant_research/multica/agent_source_*.md` | 改这里（唯一源） |
| 本仓库 `agents/source-*.md` | 跑 `scripts/publish_agents.py`（幂等，无变化不提交） |
| Multica 线上 agent | `multica agent update <agent-id> --instructions-file agents/source-discovery.md` |

---

## 七、本机路径 ↔ 仓库路径对照

instructions 里写的是本机路径（因为 agent 就在这台机器上跑），在仓库里对应：

| instructions 里的路径 | 仓库中的位置 |
|---|---|
| `~/.hermes/skills/research/factor-intake-standard/SKILL.md` | [`skills/因子收取标准_独立skill.md`](../skills/因子收取标准_独立skill.md) |
| `~/.hermes/skills/university-paper-discovery/SKILL.md` | [`skills/university-paper-discovery_SKILL.md`](../skills/university-paper-discovery_SKILL.md) |
| `~/.hermes/skills/research/securities-factor-direction/SKILL.md` | [`skills/securities-factor-direction_SKILL.md`](../skills/securities-factor-direction_SKILL.md) |
| `~/Desktop/quant_research/factor-library/因子字典.csv` | [`factor-library/因子字典.csv`](../factor-library/因子字典.csv) |
| `~/Desktop/quant_research/factor-library/因子字典_候选.csv` | [`factor-library/因子字典_候选.csv`](../factor-library/因子字典_候选.csv) |
| `~/Desktop/factor-lit/literature.json` | 文献库仓库（另一个仓库，见 <https://hanming-c.github.io/factor-lit/>） |
| `~/Desktop/quant_research/multica/agent_source_*.md` | 本目录的 [`source-discovery.md`](source-discovery.md)、[`source-review.md`](source-review.md) |

---

## 八、这套东西的现状与边界

- **阶段**：角色、标准、交接都定好了；**还没有实跑过一轮**（截至 2026-12-29）。
- **不动库**：两个 agent 都不许写 `factor-library/`、`factor-lit`；采纳来源由人点头后另走一条入库动作。
- **不放宽**：标准只有 `skills/因子收取标准_独立skill.md` 一份，审查员引用它、不复制它；改标准只改那一份。

---

## 相关文档

- 收取标准全文：[`skills/因子收取标准_独立skill.md`](../skills/因子收取标准_独立skill.md)
- 两个渠道 skill：[`skills/`](../skills/) 目录
- 分享稿（skills 与自动化怎么搭的）：[`docs/因子库搭建分享_skills与自动化.pdf`](../docs/因子库搭建分享_skills与自动化.pdf)
