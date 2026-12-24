"""token 用量与费用估算（只记账，不调模型）。

单价不写死在代码逻辑里，用环境变量改：
    MINING_PRICE_IN   每百万输入 token 的人民币单价（默认 2.0）
    MINING_PRICE_OUT  每百万输出 token 的单价（默认 8.0）
默认值只是估算用的参考价，**报表里必须写明「按 ¥x/M 输入、¥y/M 输出估算」**。

预算 token（不调模型时也能给出量级）：
    est_tokens = 字符数 / 1.5   （中英混排的保守经验值）

用法
    python3 -m mining.cost record --article <id> --in 5200 --out 900      # 抽取完记一笔
    python3 -m mining.cost estimate --article <id>                        # 按取页包预估
    python3 -m mining.cost report [--days 30]                             # 汇总 + 单因子成本
"""
from __future__ import annotations

import argparse
import json
import os
import time

from . import queue as pool

PRICE_IN = float(os.environ.get("MINING_PRICE_IN", "2.0"))
PRICE_OUT = float(os.environ.get("MINING_PRICE_OUT", "8.0"))
CHARS_PER_TOKEN = 1.5


def est_tokens(chars: int) -> int:
    return int(chars / CHARS_PER_TOKEN)


def money(tin: int, tout: int) -> float:
    return round(tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT, 4)


def record(article_id: str, tin: int, tout: int, stage: str = "extract", note: str = "") -> dict:
    db = pool.connect()
    db.execute("INSERT INTO usage(article_id,stage,tokens_in,tokens_out,note,created_at) VALUES(?,?,?,?,?,?)",
               (article_id, stage, tin, tout, note, pool.now()))
    db.execute("UPDATE articles SET tokens=COALESCE(tokens,0)+? WHERE id=?", (tin + tout, article_id))
    db.commit()
    return {"记入": article_id, "输入": tin, "输出": tout, "费用元": money(tin, tout)}


def estimate(article_id: str) -> dict:
    pack = pool.DATA / f"pack_{article_id}.json"
    if not pack.exists():
        return {"错误": "没有取页包，先跑 mining.batch prepare"}
    st = json.loads(pack.read_text(encoding="utf-8"))["stats"]
    tin = est_tokens(st["送入字符"])
    out = 1200  # 一篇的抽取输出按 1.2k tokens 上限估
    return {"选中页": st["选中页"], "送入字符": st["送入字符"], "全文字符": st["全文字符"],
            "估算输入 tokens": tin, "假设输出 tokens": out,
            "按单价": f"¥{PRICE_IN}/M 输入, ¥{PRICE_OUT}/M 输出",
            "估算费用元": money(tin, out),
            "若读全文的估算费用元": money(est_tokens(st["全文字符"]), out)}


def report(days: int = 30) -> dict:
    db = pool.connect()
    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - days * 86400))
    tin, tout, n = db.execute(
        "SELECT COALESCE(SUM(tokens_in),0), COALESCE(SUM(tokens_out),0), COUNT(*) FROM usage WHERE created_at>=?",
        (since,)).fetchone()
    arts = db.execute("SELECT COUNT(DISTINCT article_id) FROM usage WHERE created_at>=?", (since,)).fetchone()[0]
    accepted = db.execute("SELECT COUNT(*) FROM candidates WHERE factor_id IS NOT NULL AND factor_id<>''").fetchone()[0]
    total = money(tin, tout)
    return {
        "统计窗口": f"最近 {days} 天",
        "记账笔数": n, "涉及文献": arts,
        "输入 tokens": tin, "输出 tokens": tout,
        "按单价": f"¥{PRICE_IN}/M 输入, ¥{PRICE_OUT}/M 输出",
        "估算费用元": total,
        "单因子成本元": round(total / accepted, 3) if accepted else None,
        "已入库因子": accepted,
        "池子": pool.counts(db)["文献"],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="token 用量与费用估算")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--article", required=True)
    r.add_argument("--in", dest="tin", type=int, default=0)
    r.add_argument("--out", dest="tout", type=int, default=0)
    r.add_argument("--stage", default="extract")
    r.add_argument("--note", default="")
    e = sub.add_parser("estimate")
    e.add_argument("--article", required=True)
    p = sub.add_parser("report")
    p.add_argument("--days", type=int, default=30)
    args = ap.parse_args()
    if args.cmd == "record":
        print(json.dumps(record(args.article, args.tin, args.tout, args.stage, args.note), ensure_ascii=False))
    elif args.cmd == "estimate":
        print(json.dumps(estimate(args.article), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(report(args.days), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
