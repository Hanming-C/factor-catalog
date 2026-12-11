#!/usr/bin/env python3
"""按"老师因子库"的字段口径，把我们的因子生成为同构快照 `factors.json` + 数据字典。

输出（站点源目录，随后由 prepare_pages_bundle.py 复制进发布包）：
    ~/Desktop/quant_research/site/factor-db/data/factors.json
    ~/Desktop/quant_research/site/factor-db/data/dictionary.csv
    ~/Desktop/quant_research/site/factor-db/data/dictionary.json

字段口径对齐 `agentmatrixlab.github.io/agentmatrix-research/factor-db-dashboard`：
    factor_id / name_cn / name_en / category / subcategory / data_source / frequency /
    coverage / history_start / definition / calc_logic / formula_expr / formula_latex /
    logic_notes / application / cautions / trust_tier / trust_evidence
额外保留我们自己的口径列：icir_tier（字典三层）、priority、status_color、status、
next_step、metrics、source_refs、blockers。

**信任分级 S/A/B/C/D 严格按老师定义，不许虚标**：
    S = 官方真值 CSV 逐因子比对通过（我们没有 ⇒ 必须 0）
    A = 九道验真闸门（G2 闸门4—12）全过（我们只跑 8 门 ⇒ 必须 0）
    B = 真实数据已接入（有真实 A 股实测值），未完成九道验真
    C = 未在真实数据上产出（缺数据源/仅概念登记）；老师此档原义是 mock 验证，
        我们无 mock 数据，故在此档据实标注 "未实现/缺数据源"
    D = 验证失败 / 缺陷 / 淘汰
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

# 与老师 factor_db/trust.py 对齐的分级定义（照抄口径，颜色沿用）
TIER_DEFS = {
    "S": {"label": "真值对照通过", "color": "#8b5cf6",
          "desc": "官方真值 CSV 逐因子比对通过（max_abs_diff≈0）。我们目前没有官方真值表，故为 0。"},
    "A": {"label": "九道验真通过", "color": "#10b981",
          "desc": "G2 闸门4—12 全过（数据质量 / 可执行性 / IC 稳定性 bootstrap / 多重检验校正 DSR·FDR / OOS 留存≥70% / 成本韧性 / 风格中性 / 市场分段 / 冗余去重）。我们的验证器只有 8 门，未做多重检验校正与冗余去重，故暂不给 A。"},
    "B": {"label": "真实数据已接入", "color": "#3b82f6",
          "desc": "因子值已在真实 A 股数据（沪深300 池 2020–2026）上产出并经 8 门验证器检验；尚未完成九道验真，可作研究输入、不构成投产依据。"},
    "C": {"label": "未在真实数据上产出", "color": "#f59e0b",
          "desc": "仅有概念定义、缺数据源或未实现；老师此档原义为 mock 数据验证，我们无 mock 数据，故此档据实表示「未验证」。"},
    "D": {"label": "验证未通过 / 淘汰", "color": "#ef4444",
          "desc": "已在真实数据上复现但未通过验证（IC 不显著 / 成本后为负 / 风格暴露过高等），保留记录用于反馈。"},
}
TIER_ORDER = ["S", "A", "B", "C", "D"]

# 我们的验证器 8 门 ↔ 老师九道闸门（G2 闸门4—12）的对照，用于如实说明差距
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

GATE_MAP = {
    "coverage": "数据质量",
    "rank_ic": "IC 稳定性（我们未用 bootstrap）",
    "oos_seal": "OOS 留存≥70%",
    "style_r2": "风格中性",
    "residual_ic": "冗余去重（近似）",
    "cost_adjusted_return": "成本韧性",
    "dd_vol_ratio": "风险调整（老师口径无直接对应）",
    "parameter_perturbation": "可执行性/稳健性（近似）",
}
MISSING_GATES = ["多重检验校正（DSR / FDR）", "市场分段（牛熊/分段检验）", "可执行性（涨跌停/停牌/ST/流动性逐项）"]


def load(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def trust_of(status_color: str, repro: str) -> tuple[str, list[str]]:
    """三色/复现状态 → 老师 S/A/B/C/D（诚实映射，见模块 docstring）。"""
    sc = (status_color or "").strip()
    if "通过" in sc:
        return "B", ["real_data: 沪深300 真实A股 2020–2026 实测，8 门验证器全过（未做九道验真 ⇒ 不给 A）"]
    if "仅卡成本" in sc:
        return "B", ["real_data: 真实A股实测已产出", "blocker: cost_adjusted_return 门未过（净收益为负）"]
    if "缺数据" in sc:
        return "C", ["concept_only: 缺数据源未实现，未在真实数据上产出"]
    if "拒绝" in sc:
        return "D", ["gate_failed: 真实数据上复现但未通过验证"]
    if "未验证" in (repro or ""):
        return "C", ["concept_only: 未验证"]
    return "C", ["未分类：按 C 保守处理"]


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
        status_color = (m.get("状态色") or d.get("状态色") or "").strip()
        repro = (m.get("复现状态") or d.get("status") or "").strip()
        tier, evidence = trust_of(status_color, repro)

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
        failed = [x.strip() for x in (v.get("失败门") or "").split(",") if x.strip()]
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
            "icir_tier": (d.get("tier") or "").strip(),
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
            "trust_tier", "icir_tier", "priority")})

    by_source: dict[str, int] = {}
    for r in factors:
        by_source[r["src_type"] or "未标注"] = by_source.get(r["src_type"] or "未标注", 0) + 1
    tier_counts = {t: sum(1 for r in factors if r["trust_tier"] == t) for t in TIER_ORDER}
    cat = {}
    for r in factors:
        cat[r["category"] or "未分类"] = cat.get(r["category"] or "未分类", 0) + 1

    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    snap = {
        "generated_at": now,
        "mode": "static-snapshot",
        "note": ("按老师因子库（factor-db-dashboard）字段口径生成的自有因子快照；"
                 "分级严格照其 S/A/B/C/D 定义，S/A 为 0 是如实反映（未做官方真值比对与九道验真）。"
                 "我们未向老师库提交任何数据。"),
        "stats": {"total_factors": len(factors), "with_live_data": sum(1 for r in factors if r["trust_tier"] == "B"),
                  "by_source": by_source, "by_category": cat},
        "trust": {"tier_definitions": TIER_DEFS, "tier_order": TIER_ORDER, "tier_counts": tier_counts,
                  "by_source": {}, "note": ("口径与老师 factor_db/trust.py 对齐；我们的验证器为 8 门，"
                                            "与九道闸门（G2 闸门4—12）的缺口见 gate_map/missing_gates。")},
        "gate_map": GATE_MAP, "missing_gates": MISSING_GATES,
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
        "总因子": len(factors), "信任分级": tier_counts, "来源分布": by_source,
        "大类数": len(cat), "输出": str(OUT),
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
