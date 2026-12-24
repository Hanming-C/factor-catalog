#!/usr/bin/env python3
"""去重：L0 结构等价（规范表达式哈希）+ L1 数值等价（同一面板上算一遍比数值）。

L0  canonical(expr)：去 $、统一别名、按交换律排序（a+b / a*b / corr(a,b) / max/min 的参数），
     窗口与顺序保留 —— 窗口不同不算重复，方向不同不算重复。
L1  fingerprint(expr)：用我们的算子引擎在合成面板上求值，取 4 位小数的数值指纹；
     表达式算不出来（缺算子/缺字段）就没有 L1，只做 L0。

比对对象：现有因子字典 1,125 条的 formula_expr（索引缓存在 data/mining/dedup_index.json）。

用法
    python3 -m mining.dedup --rebuild-index
    python3 -m mining.dedup --formula "mean(close,5)" --formula "mean(volume,5)/mean(close,5)"
    python3 -m mining.dedup --article <id>      # 给该文章已入库的候选打 dedup 标记
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

from . import queue as pool

from .config import ENGINE_SRC as ENGINE, FACTORS_JSON as FACTORS

WORK = pool.WORK
INDEX = pool.DATA / "dedup_index.json"
COMMUTATIVE = {"corr", "cov", "max", "min", "add", "mul"}


def _load_engine():
    if str(ENGINE) not in sys.path:
        sys.path.insert(0, str(ENGINE))
    try:
        import ashare_ops  # noqa: F401
        return ashare_ops
    except Exception:
        return None


A = _load_engine()


def _prep(expr: str) -> str:
    s = unicodedata.normalize("NFKC", expr or "")
    s = s.replace("$", "").replace("×", "*").replace("÷", "/").replace("−", "-")
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"\bTS_", "ts_", s, flags=re.I)
    return s


def canonical(expr: str) -> str:
    """结构规范式：交换律排序 + 别名统一；解析失败则退回规范化原文。"""
    s = _prep(expr)
    if not s:
        return ""
    if A is not None:
        s = A.canonical(s)
    try:
        tree = ast.parse(s, mode="eval")
    except SyntaxError:
        return s

    class T(ast.NodeTransformer):
        def visit_BinOp(self, node):
            self.generic_visit(node)
            if isinstance(node.op, (ast.Add, ast.Mult)):
                parts = [node.left, node.right]
                parts.sort(key=lambda n: ast.dump(n))
                return ast.BinOp(left=parts[0], op=node.op, right=parts[1])
            return node

        def visit_Call(self, node):
            self.generic_visit(node)
            name = getattr(node.func, "id", "")
            if name in COMMUTATIVE and len(node.args) >= 2:
                head, rest = node.args[:2], node.args[2:]
                if name in ("corr", "cov"):
                    head = sorted(head, key=lambda n: ast.dump(n))
                else:
                    head = sorted(head, key=lambda n: ast.dump(n))
                node.args = head + rest
            return node

    tree = T().visit(tree)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree).replace(" ", "")


PANEL = None


def _panel():
    """合成面板：8 只股票 × 260 天，字段与算子库要求一致（date/code/open/high/low/close/volume/amount）。"""
    global PANEL
    if PANEL is not None:
        return PANEL
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(20261222)
    n_days, n_code = 260, 8
    dates = pd.bdate_range("2023-01-02", periods=n_days)
    rows = []
    for c in range(n_code):
        px = 10 + np.cumsum(rng.normal(0, .2, n_days))
        vol = rng.integers(1_000_000, 9_000_000, n_days).astype(float)
        for i, d in enumerate(dates):
            rows.append({"date": d, "code": f"S{c:02d}", "open": px[i] * .995, "high": px[i] * 1.01,
                         "low": px[i] * .99, "close": px[i], "volume": vol[i],
                         "amount": px[i] * vol[i], "market_cap": 1e9 + c * 1e7})
    PANEL = pd.DataFrame(rows)
    return PANEL


def fingerprint(expr: str) -> str | None:
    if A is None:
        return None
    try:
        out = A.compute(_panel(), _prep(expr))
    except Exception:
        return None
    try:
        vals = out.round(4).to_numpy().ravel()
    except Exception:
        return None
    return hashlib.sha1(vals.tobytes()).hexdigest()[:16]


STOP = re.compile(r"因子|信号|指标|（.*?）|\(.*?\)|策略|模型")
CORE = ["反转", "动量", "波动", "换手", "流动性", "规模", "价值", "质量", "成长", "情绪",
        "特异", "偏度", "峰度", "振幅", "乖离", "均线", "成交额", "振幅", "beta", "corr"]


def _bigrams(s: str) -> set[str]:
    s = re.sub(r"[^0-9a-z\u4e00-\u9fa5]", "", s.lower())
    return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


def _window(s: str) -> str:
    m = re.findall(r"(\d+)\s*(?:日|天|月|年|d|m|y)?", s)
    return "|".join(sorted(set(m)))


def likely_duplicate(name: str, formula: str, idx: dict) -> str:
    """名字/窗口层面的「疑似重复」——不做自动合并，只标出来等人工确认。"""
    a = _bigrams(STOP.sub("", name or ""))
    aw = _window((name or "") + " " + (formula or ""))
    for ref_name, ref_id in idx.get("names", {}).items():
        b = _bigrams(STOP.sub("", ref_name))
        if not a or not b:
            continue
        jac = len(a & b) / len(a | b)
        core_hit = any(c in (name or "").lower() and c in ref_name.lower() for c in CORE)
        bw = _window(ref_name)
        if jac >= 0.5 or (core_hit and aw and bw and (aw in bw or bw in aw)):
            return ref_id
    return ""


def build_index() -> dict:
    data = json.loads(FACTORS.read_text(encoding="utf-8"))["factors"]
    idx = {"l0": {}, "l1": {}, "n": 0,
           "names": {f.get("name_cn") or "": f["factor_id"] for f in data if f.get("name_cn")}}
    for f in data:
        expr = f.get("formula_expr") or f.get("calc_logic") or ""
        if not expr:
            continue
        k0 = canonical(expr)
        if not k0:
            continue
        idx["n"] += 1
        idx["l0"].setdefault(k0, []).append(f["factor_id"])
        k1 = fingerprint(expr)
        if k1:
            idx["l1"].setdefault(k1, []).append(f["factor_id"])
    INDEX.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    return idx


def load_index(rebuild: bool = False) -> dict:
    if rebuild or not INDEX.exists():
        return build_index()
    return json.loads(INDEX.read_text(encoding="utf-8"))


def classify(name_cn: str, formula: str, idx: dict, *, names: dict | None = None) -> tuple[str, str]:
    """返回 (结论, 说明)。结论：new / same_name / same_formula / same_value。"""
    if names and re.sub(r"[^0-9a-z\u4e00-\u9fa5]", "", (name_cn or "").lower()) in names:
        return "same_name", names[re.sub(r"[^0-9a-z\u4e00-\u9fa5]", "", (name_cn or "").lower())]
    k0 = canonical(formula or "")
    if k0 and k0 in idx["l0"]:
        return "same_formula", idx["l0"][k0][0]
    k1 = fingerprint(formula or "")
    if k1 and k1 in idx["l1"]:
        return "same_value", idx["l1"][k1][0]
    dup = likely_duplicate(name_cn, formula, idx)
    if dup:
        return "likely_dup", dup
    return "new", ""


def existing_names() -> dict:
    data = json.loads(FACTORS.read_text(encoding="utf-8"))["factors"]
    return {re.sub(r"[^0-9a-z\u4e00-\u9fa5]", "", (f.get("name_cn") or "").lower()): f["factor_id"]
            for f in data}


def main() -> None:
    ap = argparse.ArgumentParser(description="因子去重（L0 结构 + L1 数值）")
    ap.add_argument("--rebuild-index", action="store_true")
    ap.add_argument("--formula", action="append", default=[])
    ap.add_argument("--article")
    args = ap.parse_args()
    if args.rebuild_index:
        idx = build_index()
        print(json.dumps({"索引": "已重建", "公式数": idx["n"],
                          "L0 组数": len(idx["l0"]), "L1 指纹数": len(idx["l1"])}, ensure_ascii=False))
        return
    idx = load_index()
    if args.formula:
        names = existing_names()
        for f in args.formula:
            verdict, ref = classify("", f, idx, names=names)
            print(json.dumps({"formula": f, "canonical": canonical(f), "结论": verdict, "命中": ref},
                             ensure_ascii=False))
        return
    if args.article:
        db = pool.connect()
        rows = db.execute("SELECT id,name_cn,formula FROM candidates WHERE article_id=? AND gate='pass'",
                          (args.article,)).fetchall()
        names = existing_names()
        stat = {"new": 0, "same_name": 0, "same_formula": 0, "same_value": 0, "likely_dup": 0}
        for r in rows:
            verdict, ref = classify(r["name_cn"], r["formula"], idx, names=names)
            stat[verdict] += 1
            db.execute("UPDATE candidates SET dedup=?, gate_reason=? WHERE id=?",
                       (verdict, (f"重复于 {ref}" if ref else None), r["id"]))
        db.commit()
        print(json.dumps(stat, ensure_ascii=False))


if __name__ == "__main__":
    main()
