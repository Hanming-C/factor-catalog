#!/usr/bin/env python3
"""生成「A股因子库目录 · 因子字典」的数据快照 `factors.json` + 数据字典。

收录口径（2026-12-11 与老师沟通后定）：**多多益善**——文献/研报只要给出因子定义与
IC / IR 值即可入库，**不走验证器**；因此**不输出三色、门禁、失败门、复现状态**，
trust_tier 一律「未评级」。分类按**因子变化周期**（源自主表更新频率，不推断）。

输出（站点源目录，随后由 prepare_pages_bundle.py 复制进发布包）：
    ~/Desktop/quant_research/site/factor-db/data/factors.json
    ~/Desktop/quant_research/site/factor-db/data/dictionary.csv
    ~/Desktop/quant_research/site/factor-db/data/dictionary.json

字段口径对齐 `agentmatrixlab.github.io/agentmatrix-research/factor-db-dashboard`：
    factor_id / name_cn / name_en / category / subcategory / data_source / frequency /
    coverage / history_start / definition / calc_logic / formula_expr / formula_latex /
    logic_notes / application / cautions / trust_tier / trust_evidence
额外保留我们自己的口径列：cycle / cycle_bucket / frequency_raw（因子变化周期）、
priority、next_step、metrics、source_refs。
"""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

QR = Path(os.path.expanduser("~/Desktop/quant_research"))
LIB = QR / "factor-library"
OUT = QR / "site" / "factor-db" / "data"
FORMULAS = OUT / "formulas.json"          # 真公式（LaTeX）+ 实现表达式 + 无闭式说明
DEFINITIONS = OUT / "definitions.json"    # 简短文字定义（定义栏只显示这段，不含公式）
CALC = OUT / "calc_exprs.json"            # 计算表达式（函数式，供 AI agent 直接照着重算）+ 记号说明
NS = "HM"                      # 因子 ID 命名空间：HM:<因子ID>

# 因子变化周期：从主表「推荐更新/调仓频率」抽出"更新/计算频率"部分归类（不做推断，原文没写的记「未标注」）
CYCLE_MAP = {
    "日计算；月/周调仓": "日频", "日/周更新；月调仓": "日频", "日计算；周/月调仓": "日频",
    "日计算；月调仓": "日频", "日更新；周/月调仓": "日频", "日更新；月调仓": "日频",
    "日/月更新；月调仓": "日频",
    "月计算；月调仓": "月频",
    "季报更新；月调仓": "季频", "季/半年更新；月调仓": "季频",
    "年度/事件更新；月调仓": "年度",
    "事件更新；月调仓": "事件驱动", "事件更新；周/月调仓": "事件驱动", "事件驱动；周/月汇总": "事件驱动",
}
CYCLE_BUCKET = {"日频": "快变（日频）", "月频": "中变（月频）", "季频": "慢变（季频）",
                "年度": "慢变（年度）", "事件驱动": "事件驱动", "未标注": "未标注"}
CYCLE_ORDER = ["快变（日频）", "中变（月频）", "慢变（季频）", "慢变（年度）", "事件驱动", "未标注"]

def load(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    formulas = json.loads(FORMULAS.read_text(encoding="utf-8")) if FORMULAS.exists() else {}
    defs = json.loads(DEFINITIONS.read_text(encoding="utf-8")) if DEFINITIONS.exists() else {}
    calc = json.loads(CALC.read_text(encoding="utf-8")) if CALC.exists() else {}
    dic = load(LIB / "因子字典.csv")
    lib = {r["因子ID"]: r for r in load(LIB / "A股中低频因子库.csv")}
    val = {r["因子ID"]: r for r in load(LIB / "validation_summary.csv")}

    factors, dictionary = [], []
    for d in dic:
        fid = (d.get("factor") or "").strip()
        m = lib.get(fid, {})
        v = val.get(fid, {})
        inputs = (m.get("原始数据字段") or d.get("data") or "").strip()
        market = (d.get("market") or "A股").strip()
        formula = (d.get("formula") or "").strip()
        definition = (m.get("标准计算定义（候选口径）") or "").strip()
        pit = (m.get("点时可用规则") or "").strip()
        icir_basis = (d.get("icir_basis") or "").strip()
        application = " · ".join(x for x in [(m.get("用途定位") or "").strip(),
                                             ((m.get("初始方向/用途假设") or "").strip() and
                                              "方向假设：" + m["初始方向/用途假设"].strip())] if x)
        refs = [x for x in [(m.get("文献/报告来源") or "").strip(), (d.get("source") or "").strip(),
                            (d.get("link") or "").strip()] if x]
        measured = bool(d.get("icir") or v.get("rank_ic_10d"))

        rec = {
            "factor_id": f"{NS}:{fid}",
            "name_cn": (m.get("中文名称") or d.get("zh_name") or fid).strip(),
            "name_en": "",
            "category": (m.get("一级类别") or (d.get("category") or "").split("/")[0]).strip(),
            "subcategory": (m.get("二级类别") or (d.get("category") or "").split("/")[-1]).strip(),
            "data_source": (f"真实A股行情/财务（新浪财经 akshare）· 输入：{inputs}" if inputs else "未登记"),
            "frequency": (m.get("推荐更新/调仓频率") or "").strip(),
            "coverage": market + ("（本库实测池：沪深300 成分 300 只）" if measured else "（未实测）"),
            "history_start": "2020-01-02" if measured else "",
            # 定义栏只放简短文字定义（公式一律留给 formula_* 字段）
            "definition": (defs.get(fid) or "").strip(),
            "calc_logic": formula,
            "formula_expr": formula,
            "formula_latex": (formulas.get(fid) or {}).get("latex", ""),
            "formula_impl": (formulas.get(fid) or {}).get("impl", formula),
            "calc_expr": (calc.get(fid) or "").strip(),
            "formula_note": (formulas.get(fid) or {}).get("note", ""),
            "logic_notes": " · ".join(x for x in [pit, (f"ICIR 口径：{icir_basis}" if icir_basis else "")] if x),
            "application": application,
            "cautions": (m.get("A股实施注意事项") or "").strip(),
            # 因子字典 = 多多益善收录，不走验证器：不再输出三色、门禁、复现状态
            "cycle": CYCLE_MAP.get((m.get("推荐更新/调仓频率") or "").strip(), "未标注"),
            "cycle_bucket": CYCLE_BUCKET.get(CYCLE_MAP.get((m.get("推荐更新/调仓频率") or "").strip(), "未标注"), "未标注"),
            "frequency_raw": (m.get("推荐更新/调仓频率") or "").strip(),
            "trust_tier": "未评级",
            "trust_evidence": ["多多益善收录（未走验证器）"],
            "priority": (m.get("优先级") or d.get("priority") or "").strip(),
            "next_step": (d.get("next_step") or "").strip(),
            "metrics": {k: v2 for k, v2 in {
                "icir": d.get("icir"), "icir_basis": icir_basis, "ic": d.get("ic"), "t": d.get("t"),
                "net_annualized": d.get("net") or v.get("net_annualized"),
                "rank_ic_10d": v.get("rank_ic_10d"), "t_stat": v.get("t_stat"),
                "dd_vol_ratio": v.get("dd_vol_ratio"),
                "evidence": d.get("evidence"),
            }.items() if v2 not in (None, "", [])},
            "source_refs": sorted(set(refs)),
            "src_type": (d.get("src_type") or "").strip(),
        }
        factors.append(rec)
        dictionary.append({k: rec[k] for k in (
            "factor_id", "name_cn", "name_en", "category", "subcategory", "data_source", "frequency",
            "coverage", "history_start",            "definition", "formula_expr", "formula_latex", "formula_impl", "calc_expr",
            "application", "cautions", "cycle", "cycle_bucket", "frequency_raw",
            "trust_tier", "priority")})

    by_source: dict[str, int] = {}
    for r in factors:
        by_source[r["src_type"] or "未标注"] = by_source.get(r["src_type"] or "未标注", 0) + 1
    cat = {}
    for r in factors:
        cat[r["category"] or "未分类"] = cat.get(r["category"] or "未分类", 0) + 1

    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    snap = {
        "generated_at": now,
        "mode": "static-snapshot",
        "note": ("自有因子字典快照：收录口径为「多多益善」，只要文献/研报给出因子定义与 IC / IR 值即可入库，"
                 "不走验证器，因此不输出三色/门禁/分级字段；字段与分类口径对齐老师的 A股因子库目录，"
                 "分类按因子变化周期。我们未向老师库提交任何数据。"),
        "stats": {"total_factors": len(factors), "by_source": by_source, "by_category": cat},
        "calc_legend": calc.get("_legend", {}),
        "factors": factors, "dictionary": dictionary,
    }
    (OUT / "factors.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
    with (OUT / "dictionary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dictionary[0].keys()))
        w.writeheader()
        w.writerows(dictionary)
    (OUT / "dictionary.json").write_text(json.dumps(dictionary, ensure_ascii=False, indent=1), encoding="utf-8")

    print(json.dumps({
        "总因子": len(factors), "来源分布": by_source,
        "大类数": len(cat), "输出": str(OUT),
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
