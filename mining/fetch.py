#!/usr/bin/env python3
"""下载与解析：把任务池里 discovered 的文献取成本地 PDF，记 sha256 / 页数。

用法
    python3 -m mining.fetch --limit 5            # 取 5 篇
    python3 -m mining.fetch --limit 20 --retry-failed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request

from . import queue as pool
from .resolve import resolve_pdf

AGENT = "FactorMiner/1.0 (research; contact: local)"


def download(url: str, dest) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if not data.startswith(b"%PDF"):
        raise ValueError(f"不是 PDF（{len(data)} 字节，头部 {data[:4]!r}）")
    dest.write_bytes(data)
    return len(data)


def main() -> None:
    ap = argparse.ArgumentParser(description="下载原文")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--channel", default="", help="只处理这些渠道，逗号分隔（如 broker,sina）")
    args = ap.parse_args()
    db = pool.connect()
    chans = [c.strip() for c in (args.channel or "").split(",") if c.strip()]
    q = "SELECT * FROM articles WHERE status='discovered'"
    params = []
    if chans:
        q += " AND channel IN (%s)" % ",".join("?" * len(chans))
        params += chans
    q += " ORDER BY discovered_at LIMIT ?"
    todo = list(db.execute(q, (*params, args.limit)))
    if args.retry_failed:
        q2 = "SELECT * FROM articles WHERE status='failed' AND attempts<3"
        p2 = []
        if chans:
            q2 += " AND channel IN (" + ",".join("?" * len(chans)) + ")"
            p2 += chans
        q2 += " ORDER BY updated_at LIMIT ?"
        todo += [r for r in db.execute(q2, (*p2, args.limit))]
    ok = fail = skip = 0
    for r in todo:
        raw = (r["pdf_url"] or r["url"] or "").strip()
        if not raw:
            pool.set_status(db, r["id"], "skipped", last_error="无地址")
            skip += 1
            continue
        doi = ""
        m = __import__("re").search(r"10\.\d{4,}/[^\s?&]+", r["url"] or "")
        if m:
            doi = m.group(0)
        url, how = resolve_pdf(raw, doi)
        if not url:
            pool.set_status(db, r["id"], "failed",
                            last_error=f"解析不到 PDF（{how}）：{raw[:160]}")
            db.execute("UPDATE articles SET attempts=attempts+1 WHERE id=?", (r["id"],))
            fail += 1
            print(f"  × {r['title'][:52]:52s} {how}")
            continue
        dest = pool.PDF / f"{r['id']}.pdf"
        try:
            size = download(url, dest)
            import pymupdf
            with pymupdf.open(dest) as doc:
                pages = doc.page_count
            sha = hashlib.sha256(dest.read_bytes()).hexdigest()[:16]
            pool.set_status(db, r["id"], "fetched", file=str(dest), sha256=sha, pages=pages,
                            last_error=None)
            ok += 1
            print(f"  ✓ {r['title'][:52]:52s} {pages:3d} 页 {size/1024:6.0f} KB  [{how}]")
        except Exception as e:  # noqa: BLE001
            pool.set_status(db, r["id"], "failed", last_error=f"{type(e).__name__}: {e}"[:300])
            db.execute("UPDATE articles SET attempts=attempts+1 WHERE id=?", (r["id"],))
            fail += 1
            print(f"  × {r['title'][:52]:52s} {type(e).__name__}: {str(e)[:80]}")
        time.sleep(1.5)
    db.commit()
    print(json.dumps({"成功": ok, "失败": fail, "跳过": skip, "池子": pool.counts(db)},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
