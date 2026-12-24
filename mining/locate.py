"""确定性「取页」：把整篇 PDF 压成几段「高价值片段」，只把这些交给模型，省 token。

不调用模型，规则打分：
  +6 出现 IC / ICIR / Rank IC / 信息系数
  +4 出现 多空 / 分层 / 分组 / 分位 / long-short / decile
  +4 出现 因子 + (计算方式|定义|构造|公式|说明)
  +3 出现 表/图 编号 + 因子名（表格页）
  +2 出现 样本区间（20xx年x月—20xx年x月 / 19xx-20xx / sample period）
  -3 参考文献 / 附录 / 免责声明 页
  +3 摘要页（第 1 页固定看）

输出 data/mining/pack_<id>.json：
    {"pages": [{"page": 5, "score": 16, "text": "…前 1800 字…"}], "stats": {...}}

用法
    python3 -m mining.locate --article <id> [--pages 4] [--chars 1800]
    python3 -m mining.locate --article <id> --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

from . import queue as pool

RULES = [
    (6, re.compile(r"\bIC\b|ICIR|IC_IR|Rank\s*IC|信息系数", re.I)),
    (4, re.compile(r"多空|分层|分组|分位|long[- ]short|decile|quintile", re.I)),
    (4, re.compile(r"(因子|信号).{0,12}(计算方式|定义|构造|公式|说明|口径)", re.S)),
    (3, re.compile(r"(表|图)\s*\d+.{0,30}(因子|IC|收益)", re.S)),
    (2, re.compile(r"20\d{2}\s*年\s*\d{1,2}\s*月.{0,12}20\d{2}\s*年|sample period|19\d{2}\s*[-–]\s*20\d{2}", re.I)),
]
NEG = re.compile(r"参考文献|references|免责声明|disclosure|附录\s*[A-Z]?\s*$", re.I)


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKC", t or "")
    return re.sub(r"[ \t\u00a0]+", " ", t)


def score_page(text: str, page_no: int) -> int:
    s = 0
    for w, pat in RULES:
        if pat.search(text):
            s += w
    if page_no == 1:
        s += 3
    if NEG.search(text[:400]):
        s -= 3
    return s


def build_pack(pdf: Path, top_k: int = 4, chars: int = 1800) -> dict:
    import pymupdf
    with pymupdf.open(pdf) as doc:
        pages = [norm(p.get_text()) for p in doc]
    scored = [(score_page(t, i + 1), i + 1, t) for i, t in enumerate(pages)]
    scored.sort(key=lambda x: (-x[0], x[1]))
    keep = [x for x in scored[:top_k] if x[0] > 0]
    picked = []
    for sc, no, t in sorted(keep, key=lambda x: x[1]):
        # 片段优先取含 IC/因子 的窗口，而不是从头截
        m = RULES[0][1].search(t) or RULES[2][1].search(t)
        start = max(0, (m.start() if m else 0) - 300)
        picked.append({"page": no, "score": sc, "text": t[start:start + chars]})
    full = sum(len(t) for t in pages)
    sent = sum(len(p["text"]) for p in picked)
    return {
        "pages": picked,
        "stats": {
            "总页数": len(pages), "选中页": [p["page"] for p in picked],
            "全文字符": full, "送入字符": sent,
            "压缩比": round(1 - sent / full, 3) if full else 0,
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="确定性取页（省 token）")
    ap.add_argument("--article", required=True)
    ap.add_argument("--pages", type=int, default=4)
    ap.add_argument("--chars", type=int, default=1800)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    db = pool.connect()
    art = db.execute("SELECT * FROM articles WHERE id=?", (args.article,)).fetchone()
    if not art or not art["file"]:
        raise SystemExit("找不到该文章或它还没有本地 PDF")
    pack = build_pack(Path(art["file"]), args.pages, args.chars)
    pack["article"] = {"id": art["id"], "title": art["title"], "sha256": art["sha256"]}
    print(json.dumps(pack["stats"], ensure_ascii=False))
    if not args.dry_run:
        out = pool.DATA / f"pack_{args.article}.json"
        out.write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"→ {out}")


if __name__ == "__main__":
    main()
