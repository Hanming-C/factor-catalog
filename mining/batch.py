"""批量准备抽取包：给所有已下载的文献生成「取页包」，一次把 N 篇交给模型，省 token。

为什么省钱：整篇 PDF 动辄 3–6 万字符，取页包只送 1–7 千字符（实测压缩 69%–94%），
模型只读「含 IC/因子定义/表格」的那几页，其余页不付费。

用法
    python3 -m mining.batch prepare --limit 10     # 给 fetched 的文章建 pack + 任务清单
    python3 -m mining.batch status                 # 看已准备/已抽取/待处理
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from . import queue as pool
from .locate import build_pack

INSTRUCTIONS = (
    "只从 pack 里的原文片段抄：因子名、构造（变量+窗口）、页码、结果那一行原文（IC 或分层/多空，含数值）。"
    "原文没写就留空，禁止补公式、补 IC、补样本区间。按 payload 约定输出 JSON（definition_quote/result_quote 必须逐字取自片段）。"
)


def prepare(limit: int, channel: str = "", status: str = "fetched,parsed") -> dict:
    db = pool.connect()
    sts = [s.strip() for s in status.split(",") if s.strip()]
    chans = [c.strip() for c in channel.split(",") if c.strip()]
    q = (f"SELECT * FROM articles WHERE status IN ({','.join('?' * len(sts))})"
         + (f" AND channel IN ({','.join('?' * len(chans))})" if chans else "")
         + " ORDER BY pages DESC LIMIT ?")
    rows = db.execute(q, (*sts, *chans, limit)).fetchall()
    tasks = []
    full = sent = 0
    for r in rows:
        pack_path = pool.DATA / f"pack_{r['id']}.json"
        if not pack_path.exists():
            if not r["file"] or not Path(r["file"]).exists():
                continue
            pack = build_pack(Path(r["file"]))
            pack["article"] = {"id": r["id"], "title": r["title"], "sha256": r["sha256"]}
            pack_path.write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")
        else:
            pack = json.loads(pack_path.read_text(encoding="utf-8"))
        st = pack["stats"]
        full += st["全文字符"]
        sent += st["送入字符"]
        tasks.append({"article_id": r["id"], "title": r["title"], "pack": str(pack_path),
                      "pages": st["选中页"], "chars": st["送入字符"], "sha256": r["sha256"]})
    tag = "all" if not chans else "-".join(chans)
    out = pool.DATA / f"extract_tasks_{tag}.json"
    out.write_text(json.dumps({"instructions": INSTRUCTIONS, "tasks": tasks}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    return {"任务": len(tasks), "全文合计字符": full, "送入合计字符": sent,
            "省下比例": round(1 - sent / full, 3) if full else 0, "清单": str(out)}


def status() -> dict:
    db = pool.connect()
    q = dict(db.execute("SELECT status, COUNT(*) FROM articles GROUP BY status").fetchall())
    packs = len(list(pool.DATA.glob("pack_*.json")))
    return {"文献状态": q, "已生成取页包": packs}


def main() -> None:
    ap = argparse.ArgumentParser(description="批量抽取准备")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--channel", default="", help="只取这些渠道（业界=broker,sina；学界=arxiv,openalex,archive）")
    p.add_argument("--status", default="fetched,parsed")
    sub.add_parser("status")
    args = ap.parse_args()
    if args.cmd == "prepare":
        print(json.dumps(prepare(args.limit, args.channel, args.status), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(status(), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
