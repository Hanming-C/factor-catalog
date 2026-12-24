#!/usr/bin/env python3
"""挖掘任务池：文献队列 + 因子候选 + 运行记录（SQLite）。

设计原则
  · 只记「进度与去向」，不存正文；原文留在 data/mining/pdf/ 与 factor-lit/。
  · 状态机固定，任何阶段失败都留在池里，下一次从断点继续：
      discovered → fetched → parsed → extracted → gated → ingested
                            ↘ skipped（非因子/非 A 股） ↘ failed（重试 N 次后）
  · 一篇文章的失败不影响其它文章。

用法
    python3 -m mining.queue add --url ... --title ... --channel arxiv
    python3 -m mining.queue next --status discovered --limit 5
    python3 -m mining.queue set <id> --status fetched --file xxx.pdf
    python3 -m mining.queue status
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import time
from pathlib import Path

from .config import DATA, PDF, WORK

DB = DATA / "queue.sqlite"

STATUSES = ("discovered", "fetched", "parsed", "extracted", "gated", "ingested", "skipped", "failed")

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
  id TEXT PRIMARY KEY,              -- sha1(url)
  url TEXT NOT NULL,
  pdf_url TEXT,
  title TEXT,
  institution TEXT,
  pub_date TEXT,
  channel TEXT,                     -- arxiv / openalex / sina / broker / archive
  region TEXT DEFAULT 'cn',         -- cn / overseas
  status TEXT NOT NULL DEFAULT 'discovered',
  file TEXT,                        -- 本地 PDF 相对路径（data/mining/pdf/...）
  sha256 TEXT,
  pages INTEGER,
  attempts INTEGER DEFAULT 0,
  last_error TEXT,
  n_candidates INTEGER DEFAULT 0,
  n_accepted INTEGER DEFAULT 0,
  n_duplicate INTEGER DEFAULT 0,
  tokens INTEGER DEFAULT 0,
  discovered_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_articles_status ON articles(status);

CREATE TABLE IF NOT EXISTS candidates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  article_id TEXT NOT NULL,
  name_cn TEXT NOT NULL,
  formula TEXT,
  payload TEXT,                     -- 抽取出的完整字段（JSON）
  gate TEXT,                        -- pass / blocked
  gate_reason TEXT,
  dedup TEXT,                       -- new / same_name / same_formula / same_value
  factor_id TEXT,                   -- 入库后的因子 ID
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_candidates_article ON candidates(article_id);

CREATE TABLE IF NOT EXISTS usage (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  article_id TEXT,
  stage TEXT NOT NULL,              -- extract / gate / other
  tokens_in INTEGER DEFAULT 0,
  tokens_out INTEGER DEFAULT 0,
  note TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  stats TEXT
);
"""


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def connect() -> sqlite3.Connection:
    DATA.mkdir(parents=True, exist_ok=True)
    PDF.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def article_id(url: str) -> str:
    return hashlib.sha1(url.strip().encode()).hexdigest()[:16]


def add(db, *, url, title="", institution="", pub_date="", channel="", pdf_url="", region="cn") -> tuple[str, bool]:
    """插入一篇文章；按 URL 去重。返回 (id, 是否新增)。"""
    aid = article_id(url)
    if db.execute("SELECT 1 FROM articles WHERE id=?", (aid,)).fetchone():
        return aid, False
    db.execute(
        "INSERT INTO articles(id,url,pdf_url,title,institution,pub_date,channel,region,discovered_at,updated_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?)",
        (aid, url, pdf_url, title, institution, pub_date, channel, region, now(), now()),
    )
    return aid, True


def set_status(db, aid, status, **fields) -> None:
    assert status in STATUSES, status
    cols = ["status=?", "updated_at=?"]
    vals = [status, now()]
    for k, v in fields.items():
        if k not in ("file", "sha256", "pages", "last_error", "n_candidates", "n_accepted",
                     "n_duplicate", "tokens", "pdf_url", "title", "institution", "pub_date", "region"):
            raise KeyError(k)
        cols.append(f"{k}=?")
        vals.append(v)
    vals.append(aid)
    db.execute(f"UPDATE articles SET {', '.join(cols)} WHERE id=?", vals)


def next_batch(db, status: str = "discovered", limit: int = 5) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT * FROM articles WHERE status=? ORDER BY discovered_at LIMIT ?", (status, limit)
    ).fetchall()


def counts(db) -> dict:
    rows = db.execute("SELECT status, COUNT(*) n FROM articles GROUP BY status").fetchall()
    by = {r["status"]: r["n"] for r in rows}
    total = db.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    cand = db.execute("SELECT gate, COUNT(*) n FROM candidates GROUP BY gate").fetchall()
    return {
        "文献": by,
        "文献合计": total,
        "候选因子": {r["gate"] or "未判定": r["n"] for r in cand},
        "已入库因子": db.execute("SELECT COUNT(*) FROM candidates WHERE factor_id IS NOT NULL AND factor_id<>''").fetchone()[0],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="挖掘任务池")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--url", required=True)
    a.add_argument("--title", default="")
    a.add_argument("--institution", default="")
    a.add_argument("--pub-date", default="")
    a.add_argument("--channel", default="")
    a.add_argument("--pdf-url", default="")
    a.add_argument("--region", default="cn")

    n = sub.add_parser("next")
    n.add_argument("--status", default="discovered", choices=STATUSES)
    n.add_argument("--limit", type=int, default=5)

    s = sub.add_parser("set")
    s.add_argument("id")
    s.add_argument("--status", required=True, choices=STATUSES)
    s.add_argument("--file")
    s.add_argument("--sha256")
    s.add_argument("--pages", type=int)
    s.add_argument("--error", dest="last_error")
    s.add_argument("--candidates", type=int, dest="n_candidates")
    s.add_argument("--accepted", type=int, dest="n_accepted")
    s.add_argument("--duplicate", type=int, dest="n_duplicate")
    s.add_argument("--tokens", type=int)

    sub.add_parser("status")
    args = ap.parse_args()
    db = connect()
    if args.cmd == "add":
        aid, new = add(db, url=args.url, title=args.title, institution=args.institution,
                       pub_date=args.pub_date, channel=args.channel, pdf_url=args.pdf_url,
                       region=args.region)
        db.commit()
        print(json.dumps({"id": aid, "新增": new}, ensure_ascii=False))
    elif args.cmd == "next":
        for r in next_batch(db, args.status, args.limit):
            print(json.dumps(dict(r), ensure_ascii=False))
    elif args.cmd == "set":
        fields = {k: v for k, v in vars(args).items()
                  if k in ("file", "sha256", "pages", "last_error", "n_candidates",
                           "n_accepted", "n_duplicate", "tokens") and v is not None}
        set_status(db, args.id, args.status, **fields)
        db.commit()
        print("ok")
    else:
        print(json.dumps(counts(db), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
