#!/usr/bin/env python3
"""入库：把通过门禁且去重为 new 的候选写进「因子字典」候选表，并回写状态。

只入 dedup='new' 的：
  · likely_dup / same_* 一律不进（疑似重复等人工确认）
  · gate 必须是 pass

用法
    python3 -m mining.ingest --article <id> --dry-run
    python3 -m mining.ingest --article <id>
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

from . import queue as pool

from .config import ADD_SCRIPT as ADD, DICT_CSV as DICT, WORK


def id_by_name() -> dict:
    if not DICT.exists():
        return {}
    with DICT.open(encoding="utf-8-sig") as fh:
        return {(r.get("zh_name") or "").strip(): r.get("factor", "") for r in csv.DictReader(fh)}


def main() -> None:
    ap = argparse.ArgumentParser(description="合格候选入库")
    ap.add_argument("--article", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--src-type", default="券商研报")
    args = ap.parse_args()
    db = pool.connect()
    art = db.execute("SELECT * FROM articles WHERE id=?", (args.article,)).fetchone()
    if not art:
        sys.exit("找不到该文章")
    rows = db.execute(
        "SELECT * FROM candidates WHERE article_id=? AND gate='pass' AND dedup='new'", (args.article,)
    ).fetchall()
    if not rows:
        print(json.dumps({"结果": "没有可入库的候选（需 gate=pass 且 dedup=new）"}, ensure_ascii=False))
        return
    factors = []
    for r in rows:
        p = json.loads(r["payload"])
        factors.append({
            "name": p.get("name_cn"), "formula": p.get("formula"), "category": p.get("category", ""),
            "source": p.get("source") or art["title"], "link": p.get("link") or art["url"],
            "data": p.get("data", ""), "market": p.get("market", ""), "evidence": p.get("evidence", ""),
            "status": p.get("status", ""), "prio": p.get("prio", ""), "note": p.get("note", ""),
            "article_ok": p.get("article_ok") or f"原文第 {p.get('definition_page')}/{p.get('result_page')} 页",
            "ic_source": p.get("ic_source") or art["title"],
            "ic": p.get("ic_value") if (p.get("evidence_type") or "IC").upper().startswith("IC") else "",
            "icir": p.get("icir", ""), "icir_basis": p.get("icir_basis", ""),
            "sample_start": p.get("sample_start", ""), "sample_end": p.get("sample_end", ""),
            "factor_set": p.get("factor_set", "本库自动挖掘"),
            "src_type": p.get("src_type", "万分之"),  # 占位，下面统一覆盖
        })
    for f in factors:
        f["src_type"] = args.src_type
    payload = {"source": art["title"], "link": art["url"], "article_ok": "流水线自动抽取（已过引文级门禁）",
               "factors": factors}
    tmp = pool.DATA / f"ingest_{args.article}.json"
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    cmd = [sys.executable, str(ADD), "--in", str(tmp)]
    if args.dry_run:
        cmd.append("--dry-run")
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(p.stdout[-1200:] or p.stderr[-800:])
    if p.returncode not in (0, 2) or args.dry_run:
        return
    names = id_by_name()
    for r in rows:
        nm = (json.loads(r["payload"]).get("name_cn") or "").strip()
        fid = names.get(nm, "")
        if fid:
            db.execute("UPDATE candidates SET factor_id=? WHERE id=?", (fid, r["id"]))
    pool.set_status(db, args.article, "ingested", n_accepted=len(rows))
    db.commit()
    print(json.dumps({"已入库": len(rows), "池子": pool.counts(db)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
