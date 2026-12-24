#!/usr/bin/env python3
"""多渠道发现：把候选文献写进任务池（不下载、不抽取）。

渠道：
  arxiv       arXiv API，按 A 股/量化因子关键词检索（新论文）
  openalex    OpenAlex，OA 全文优先（高校/期刊）
  archive     本地已存档 PDF（factor-lit/pdf、raw/external）→ 直接进「已解析」状态，用于历史重挖

用法
    python3 -m mining.discover --channels arxiv,openalex --days 30 --limit 40
    python3 -m mining.discover --channels archive
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from . import queue as pool

CATS = "(cat:q-fin.PM OR cat:q-fin.ST OR cat:q-fin.GN OR cat:q-fin.TR OR cat:econ.EM OR cat:cs.LG)"
ARXIV_QUERIES = [
    f'(abs:"A-share" OR abs:"A share") AND {CATS}',
    f'abs:"Chinese stock" AND (abs:factor OR abs:alpha) AND {CATS}',
    f'abs:"cross-section of stock returns" AND abs:China AND {CATS}',
    f'(abs:"A-share" OR abs:"CSI 300") AND (abs:momentum OR abs:reversal OR abs:liquidity) AND {CATS}',
    f'abs:"equity factors" AND abs:China AND {CATS}',
]
OPENALEX_QUERIES = [
    "China A-share factor",
    "Chinese stock market cross-section anomaly",
    "A-share momentum reversal factor",
    "China quantitative stock selection",
]
FACTORISH = re.compile(r"factor|alpha|anomaly|momentum|reversal|liquidity|cross[- ]section|stock return|equity return|选股|因子", re.I)
CN_HINT = re.compile(r"a-?share|china|chinese|csi\s?\d{3}|shanghai|shenzhen|沪深|A股", re.I)
ATOM = {"a": "http://www.w3.org/2005/Atom"}


def _get(url: str, timeout: int = 40) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "FactorMiner/1.0 (research)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def discover_arxiv(db, limit: int, days: int) -> tuple[int, int]:
    """返回 (新增, 命中)。"""
    added = seen = 0
    cutoff = time.time() - days * 86400
    for q in ARXIV_QUERIES:
        url = ("http://export.arxiv.org/api/query?search_query="
               + urllib.parse.quote(q)
               + f"&sortBy=submittedDate&sortOrder=descending&max_results={max(10, limit // len(ARXIV_QUERIES))}")
        try:
            root = ET.fromstring(_get(url))
        except Exception as e:  # noqa: BLE001
            print(f"  arXiv 查询失败: {e}", file=sys.stderr)
            continue
        for e in root.findall("a:entry", ATOM):
            seen += 1
            eid = (e.findtext("a:id", default="", namespaces=ATOM) or "").strip()
            title = re.sub(r"\s+", " ", e.findtext("a:title", default="", namespaces=ATOM) or "").strip()
            pub = (e.findtext("a:published", default="", namespaces=ATOM) or "")[:10]
            if not eid:
                continue
            try:
                ts = time.mktime(time.strptime(pub, "%Y-%m-%d"))
                if ts < cutoff:
                    continue
            except Exception:
                pass
            summary = e.findtext("a:summary", default="", namespaces=ATOM) or ""
            blob = title + " " + summary
            # 相关度闸：必须同时出现「中国/ A 股/ CSI」与「因子/收益/异象」类词
            if not (CN_HINT.search(blob) and FACTORISH.search(blob)):
                continue
            region = "cn"
            pdf = eid.replace("/abs/", "/pdf/")
            aid, new = pool.add(db, url=eid, pdf_url=pdf, title=title, channel="arxiv",
                                pub_date=pub, region=region)
            added += int(new)
        time.sleep(3)  # arXiv 限速要求
    return added, seen


def discover_openalex(db, limit: int, days: int) -> tuple[int, int]:
    added = seen = 0
    since = time.strftime("%Y-%m-%d", time.localtime(time.time() - days * 86400))
    for q in OPENALEX_QUERIES:
        url = ("https://api.openalex.org/works?"
               + urllib.parse.urlencode({
                   "search": q,
                   "filter": f"from_publication_date:{since},is_oa:true,"
                             "primary_topic.field.id:fields/20",   # 20 = Economics, Econometrics and Finance
                   "per_page": max(10, limit // len(OPENALEX_QUERIES)),
                   "sort": "relevance_score:desc",
               })
               + "&mailto=research@example.com")
        try:
            import json as _json
            data = _json.loads(_get(url))
        except Exception as e:  # noqa: BLE001
            print(f"  OpenAlex 查询失败: {e}", file=sys.stderr)
            continue
        for w in data.get("results", []):
            seen += 1
            title = (w.get("title") or "").strip()
            doi = w.get("doi") or ""
            loc = (w.get("primary_location") or {}) or {}
            pdf = (w.get("open_access") or {}).get("oa_url") or (loc.get("pdf_url") or "")
            insts = [i.get("display_name") for i in (w.get("institutions") or []) if i.get("display_name")]
            inst = "；".join(insts[:2])
            pub = (w.get("publication_date") or "")[:10]
            region = "cn" if (CN_HINT.search(title) or any("China" in (i or "") for i in insts)) else "overseas"
            blob = title + " " + (w.get("abstract_inverted_index") and " ".join(w["abstract_inverted_index"].keys()) or "")
            # 相关性闸：必须同时出现「中国/ A 股」与「因子/收益/异象」类词，否则不进池（OpenAlex 的相关度排序很松）
            if not (CN_HINT.search(blob) and FACTORISH.search(blob)):
                continue
            if not (doi or title):
                continue
            aid, new = pool.add(db, url=doi or f"openalex:{w.get('id')}", pdf_url=pdf, title=title,
                                institution=inst, pub_date=pub, channel="openalex", region=region)
            added += int(new)
        time.sleep(1)
    return added, seen


def seed_archive(db) -> tuple[int, int]:
    """把已存档 PDF 直接放进「已解析」状态，供历史重挖（不再下载）。"""
    import hashlib
    from .config import LIT_DIR
    roots = [(LIT_DIR / sub, "archive") for sub in ("pdf", "raw/external", "raw")]
    added = seen = 0
    for root, channel in roots:
        if not root.is_dir():
            continue
        for p in sorted(root.glob("*.pdf")):
            seen += 1
            url = f"file://{p}"
            aid, new = pool.add(db, url=url, title=p.stem, channel=channel, region="cn")
            if new:
                sha = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
                pool.set_status(db, aid, "parsed", file=str(p), sha256=sha)
                added += 1
    return added, seen


def main() -> None:
    ap = argparse.ArgumentParser(description="多渠道文献发现")
    ap.add_argument("--channels", default="arxiv,openalex")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--limit", type=int, default=60)
    args = ap.parse_args()
    db = pool.connect()
    stats = {}
    for ch in [c.strip() for c in args.channels.split(",") if c.strip()]:
        fn = {"arxiv": discover_arxiv, "openalex": discover_openalex}.get(ch)
        if ch == "archive":
            a, s = seed_archive(db)
        elif fn:
            a, s = fn(db, args.limit, args.days)
        else:
            print(f"未知渠道 {ch}", file=sys.stderr)
            continue
        stats[ch] = {"新增": a, "命中": s}
    db.commit()
    import json
    print(json.dumps({"本次发现": stats, "池子": pool.counts(db)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
