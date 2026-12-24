#!/usr/bin/env python3
"""门禁：字段合规 + 原文引文级核验（引文必须逐字落在声明的页上）。

一个候选要过门禁，必须同时满足：
  1 字段齐：name_cn / formula / source / link / evidence（ic/icir 或分层·多空结果）
  2 公式能解析：我们的算子引擎认得出，或至少含变量与窗口
  3 引文核验：definition / result 逐字出现在声明的 PDF 页（NFKC + 去空白后比对）
  4 指标与数值：result 引文里出现 IC/RankIC/ICIR 标签与对应数值
  5 数值合法：|IC|≤1（不带 %）或 ≤100（带 %）
  6 文件指纹：payload.sha256 == 任务池里该文献的 sha256
  7 verified 显式为 true

用法
    python3 -m mining.gates --article <id> --payload candidates.json
    python3 -m mining.gates --self-test
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

from . import queue as pool

REQUIRED = ("name_cn", "formula", "source", "link", "evidence")
METRIC = re.compile(r"\bIC\b|Rank\s*IC|ICIR|IC_IR|信息系数", re.I)
NUM = re.compile(r"[-+]?\d+(?:\.\d+)?\s*%?")


def norm(s: str) -> str:
    """NFKC + 去全部空白 + 统一负号，用于逐字比对。"""
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("\u2212", "-").replace("\u2013", "-")
    return re.sub(r"\s+", "", s)


def page_texts(pdf: Path) -> list[str]:
    import pymupdf
    with pymupdf.open(pdf) as doc:
        return [norm(p.get_text()) for p in doc]


def check_fields(c: dict) -> list[str]:
    errs = [f"缺字段 {k}" for k in REQUIRED if not str(c.get(k) or "").strip()]
    if not re.search(r"[<>=()+\-*/]|\b(mean|std|rank|corr|sum|max|min|ts_\w+)\b", str(c.get("formula") or "")):
        errs.append("formula 不像可计算的构造（没有变量/窗口/算子）")
    if c.get("verified") is not True:
        errs.append("verified 不是 true")
    return errs


def check_quotes(c: dict, pages: list[str]) -> list[str]:
    errs = []
    dq, rq = norm(c.get("definition_quote")), norm(c.get("result_quote"))
    dp, rp = c.get("definition_page"), c.get("result_page")
    if not dq or not isinstance(dp, int):
        errs.append("缺 definition_quote/definition_page")
    elif not (1 <= dp <= len(pages)) or dq not in pages[dp - 1]:
        errs.append(f"definition_quote 未逐字出现在第 {dp} 页")
    if not rq or not isinstance(rp, int):
        errs.append("缺 result_quote/result_page")
    elif not (1 <= rp <= len(pages)) or rq not in pages[rp - 1]:
        errs.append(f"result_quote 未逐字出现在第 {rp} 页")
    etype = (c.get("evidence_type") or "IC").strip()
    if rq and etype.upper().startswith("IC"):
        if not METRIC.search(c.get("result_quote") or ""):
            errs.append("result_quote 里没有 IC/RankIC/ICIR 标签")
        val = str(c.get("ic_value") or "").strip()
        if not val:
            errs.append("缺 ic_value")
        else:
            num = re.search(r"[-+]?\d+(?:\.\d+)?", val)
            if not num or num.group(0) not in NUM.findall(c.get("result_quote") or ""):
                if num and num.group(0).lstrip("+") not in (c.get("result_quote") or ""):
                    errs.append(f"ic_value {val} 未出现在 result_quote 里")
            try:
                f = float(num.group(0)) if num else None
                pct = "%" in val
                if f is not None and abs(f) > (100 if pct else 1):
                    errs.append(f"ic_value {val} 越界")
            except Exception:
                errs.append(f"ic_value {val} 不是数字")
    elif rq:   # 分层 / 多空证据：要求引文里出现分层类词与百分数
        if not re.search(r"多空|分层|分组|分位|超额|反向|正向|long[- ]short|decile|quintile", c.get("result_quote") or "", re.I):
            errs.append("result_quote 里没有分层/多空类表述")
        if not re.search(r"\d+(?:\.\d+)?\s?%", c.get("result_quote") or ""):
            errs.append("result_quote 里没有数值（%）")
    return errs


def gate(c: dict, *, pages: list[str] | None, sha_expected: str | None) -> tuple[bool, str]:
    errs = check_fields(c)
    if sha_expected and (c.get("sha256") or "") != sha_expected:
        errs.append("sha256 与任务池记录不一致（可能换稿/串稿）")
    if pages:
        errs += check_quotes(c, pages)
    else:
        errs.append("原文缺失：无法做引文级核验")
    return (not errs), "；".join(errs)


def main() -> None:
    ap = argparse.ArgumentParser(description="候选因子门禁")
    ap.add_argument("--article")
    ap.add_argument("--payload", help="候选 JSON（list[dict] 或 {candidates:[...]}）")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    db = pool.connect()

    if args.self_test:
        pages = [norm("因子定义：三个月反转 = 过去60个交易日涨跌幅。"), norm("表4：三个月反转 IC 均值 0.87%")]
        ok_case = dict(name_cn="三个月反转", formula="(-1)*ts_return(close,60)", source="某研报 2026",
                       link="https://example.com/a.pdf", evidence="IC 0.87%",
                       definition_quote="三个月反转 = 过去60个交易日涨跌幅", definition_page=1,
                       result_quote="三个月反转 IC 均值 0.87%", result_page=2, ic_value="0.87%",
                       verified=True)
        bad_case = dict(ok_case, result_page=5, ic_value="9.9")
        for name, case in (("合规样本", ok_case), ("坏样本", bad_case)):
            ok, why = gate(case, pages=pages, sha_expected=None)
            print(f"{name}: {'通过' if ok else '拦截'} {why}")
        return

    art = db.execute("SELECT * FROM articles WHERE id=?", (args.article,)).fetchone()
    if not art:
        sys.exit("找不到该文章")
    pdf = Path(art["file"]) if art["file"] else None
    pages = page_texts(pdf) if pdf and pdf.exists() else None
    data = json.loads(Path(args.payload).read_text(encoding="utf-8"))
    cands = data.get("candidates", data) if isinstance(data, dict) else data
    passed = blocked = 0
    for c in cands:
        ok, why = gate(c, pages=pages, sha_expected=art["sha256"])
        db.execute(
            "INSERT INTO candidates(article_id,name_cn,formula,payload,gate,gate_reason,created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (args.article, c.get("name_cn", ""), c.get("formula", ""), json.dumps(c, ensure_ascii=False),
             "pass" if ok else "blocked", why, pool.now()))
        passed += int(ok)
        blocked += int(not ok)
        print(f"  {'✓' if ok else '×'} {c.get('name_cn','')[:28]:28s} {'' if ok else why[:110]}")
    pool.set_status(db, args.article, "gated",
                     n_candidates=len(cands), n_accepted=passed)
    db.commit()
    print(json.dumps({"通过": passed, "拦截": blocked, "池子": pool.counts(db)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
