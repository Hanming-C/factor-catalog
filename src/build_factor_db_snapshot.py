#!/usr/bin/env python3
"""生成「A股因子库目录 · 因子字典」的数据快照 `factors.json` + 数据字典。

收录口径（2026-12-11 定）：**多多益善**——文献/研报只要给出因子定义与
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
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_taxonomy import classify as _classify, freq_class as _freq_class, cycle_of as _cycle_of


def _taxonomy(name_cn: str, formula: str, old_cat: str, old_sub: str, data_source: str) -> dict:
    """统一分类（8 大类 / 子类）+ 中低频判定，供快照使用。"""
    cat, sub = _classify(name_cn or "", formula or "", old_cat or "", old_sub or "")
    fc, why = _freq_class(name_cn or "", formula or "", data_source or "")
    return {"category": cat, "subcategory": sub, "freq_class": fc, "freq_reason": why}

QR = Path(os.path.expanduser("~/Desktop/quant_research"))
LIB = QR / "factor-library"
OUT = QR / "site" / "factor-db" / "data"
FORMULAS = OUT / "formulas.json"          # 真公式（LaTeX）+ 实现表达式 + 无闭式说明
DEFINITIONS = OUT / "definitions.json"    # 简短文字定义（定义栏只显示这段，不含公式）
CALC = OUT / "calc_exprs.json"            # 计算表达式（函数式，供 AI agent 直接照着重算）+ 记号说明
NS = "HM"                      # 因子 ID 命名空间：HM:<因子ID>
LIT = Path(os.path.expanduser("~/Desktop/factor-lit/literature.json"))   # 文献库（取已存档原文 PDF）
CAND = LIB / "因子字典_候选.csv"          # 入库候选表（带 added_at 入库日期 → 页面打「新增」标）
LIT_SITE = "https://hanming-c.github.io/factor-lit"
LIB_CSV_URL = "https://hanming-c.github.io/factor-catalog/factor-library/核心因子清单.csv"


def _norm(s: str) -> str:
    return re.sub(r"[\s\-—·:：,，。()（）《》【】]", "", (s or "").lower())


def load_added_at() -> dict:
    """候选表里每条的入库日期（按因子名归一化对齐）。"""
    if not CAND.exists():
        return {}
    out = {}
    with CAND.open(encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            n, d = (r.get("name") or "").strip(), (r.get("added_at") or "").strip()
            if n:
                out[_norm(n)] = d
    return out


def load_sample() -> dict:
    """候选表里每条原文的样本区间（按因子名归一化对齐）→ (sample_start, sample_end)。"""
    if not CAND.exists():
        return {}
    out = {}
    with CAND.open(encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            n = (r.get("name") or "").strip()
            if n:
                out[_norm(n)] = ((r.get("sample_start") or "").strip(), (r.get("sample_end") or "").strip())
    return out


def load_factor_set() -> dict:
    """候选表里每条所属「因子集」（如 WorldQuant 101 / 国泰君安 191 / Qlib Alpha360），按名称归一化对齐。"""
    if not CAND.exists():
        return {}
    out = {}
    with CAND.open(encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            n = (r.get("name") or "").strip()
            if n:
                out[_norm(n)] = (r.get("factor_set") or "").strip()
    return out


# 主表 48 条「本库复现」条目用编号引用文献；编号→文献库存档 PDF
REF_URL = {
    "2": "https://hanming-c.github.io/factor-lit/pdf/[2]王熙-A股市场的时变多因子模型.pdf",
    "5": "https://hanming-c.github.io/factor-lit/pdf/[5]申万宏源-中美股市风格共振.pdf",
    "6": "https://hanming-c.github.io/factor-lit/pdf/[6]FamaFrench2015-FiveFactor.pdf",
    "7": "https://hanming-c.github.io/factor-lit/pdf/[7]HouXueZhang-NBERw18435.pdf",
    "8": "https://hanming-c.github.io/factor-lit/pdf/[8]东方证券-高波动风格强势.pdf",
    "9": "https://hanming-c.github.io/factor-lit/pdf/[9]海通证券-选股因子系列98.pdf",
}
# 文本引用里能定位到原文的几类
TEXT_URL = (
    ("东吴", "https://hanming-c.github.io/factor-lit/pdf/券商研报_东吴证券_技术分析拥抱选股因子十七_PLUS的新K线_20261203.pdf"),
    ("方正", "https://finance.sina.com.cn/roll/2026-12-01/doc-inkarnqf2924307.shtml"),
    ("Detzel", "https://doi.org/10.2139/ssrn.7731819"),
)


def ref_links(text: str) -> list[dict]:
    """从「文献/报告来源」里把编号 [n] 与可定位的文本引用展开成可点链接。"""
    out, seen = [], set()
    for n in re.findall(r"\[(\d+)\]", text or ""):
        u = REF_URL.get(n)
        if u and u not in seen:
            seen.add(u)
            out.append({"kind": "原文", "label": f"原始文献 [{n}]", "url": u})
    for kw, u in TEXT_URL:
        if kw in (text or "") and u not in seen:
            seen.add(u)
            out.append({"kind": "原文", "label": f"原始文献（{kw}）", "url": u})
    return out


def load_link_status() -> dict:
    """候选表里的链接校验结果（状态、说明），按名称归一化对齐。"""
    if not CAND.exists():
        return {}
    out = {}
    with CAND.open(encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            n = (r.get("name") or "").strip()
            if n:
                out[_norm(n)] = ((r.get("link_status") or "").strip(), (r.get("link_note") or "").strip())
    return out


def load_lit_entries() -> list[dict]:
    if not LIT.exists():
        return []
    try:
        return json.loads(LIT.read_text(encoding="utf-8")).get("entries", [])
    except Exception:
        return []


def match_archive(src_text: str, entries: list[dict]):
    """按报告名 / arXiv·SSRN 编号，在文献库里找已存档的原文 PDF。"""
    titles = re.findall(r"《([^》]+)》", src_text or "")
    ax = re.findall(r"arXiv:(\d+\.\d+)", src_text or "")
    ssrn = re.findall(r"SSRN\s*(\d+)", src_text or "")
    names = re.findall(r"([A-Z][a-z]+ [A-Z][a-z]+)", src_text or "")
    best = None
    for e in entries:
        blob = _norm(" ".join([e.get("title", ""), e.get("series", ""), e.get("institution", ""),
                               e.get("id", ""), (e.get("summary") or "")[:400]]))
        fblob = _norm(e.get("file") or "")
        sc = 0
        for t in titles:
            if len(t) >= 4 and _norm(t)[:12] in blob:
                sc += 3
            if len(t) >= 4 and _norm(t)[:10] in fblob:
                sc += 3
        for a in ax:
            if a in blob:
                sc += 4
        for s in ssrn:
            if s in blob:
                sc += 4
        for n in names:
            if n and n in (e.get("authors") or ""):
                sc += 4
        if sc >= 3 and (best is None or sc > best[0]):
            best = (sc, e)
    return best[1] if best else None


def num_pdf_map(entries: list[dict]) -> dict:
    """文献库里带编号的原文 PDF：[n] → 文件名（用编号对上"原始文献编号"）。"""
    out = {}
    for e in entries:
        f = os.path.basename(e.get("file_published") or "")
        m = re.match(r"\[(\d+)\]", f)
        if m:
            out[m.group(1)] = f
    return out


def resolve_links(src_text: str, src_url: str, entries: list[dict], num_pdf: dict) -> list[dict]:
    """每个因子的可点来源：原文外链 / 编号对应原文 PDF / 文献库存档 PDF。没有原文就返回空。"""
    out: list[dict] = []
    if src_url:
        out.append({"kind": "原文", "label": "原文链接", "url": src_url})
    # 「库内既有」因子的原始文献编号 [n] → 直接对上文献库里的编号原文 PDF
    nums = sorted({int(x) for x in re.findall(r"\[(\d+)\]", src_text or "")})
    for n in nums:
        f = num_pdf.get(str(n))
        if f:
            short = re.sub(r"^\[\d+\]", "", f[:-4])[:34]
            out.append({"kind": "原文", "label": "原始文献 [" + str(n) + "] · " + short,
                        "url": LIT_SITE + "/pdf/" + f})
        else:
            out.append({"kind": "缺", "label": "原始文献 [" + str(n) + "] 原文尚未入库", "url": ""})
    e = match_archive(src_text, entries) if entries else None
    if e and e.get("file_published"):
        label = e.get("series") or e.get("title") or e.get("id")
        out.append({"kind": "存档", "label": "文献库存档 PDF · " + str(label),
                    "url": LIT_SITE + "/" + str(e["file_published"])})
    return out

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
    # 证据口径以候选表 status 为准（复现进度写在生命周期看板里，两者是不同维度）
    cand_status_map = {_norm(r.get("name")): (r.get("status") or "").strip()
                       for r in load(LIB / "因子字典_候选.csv")}
    lib = {r["因子ID"]: r for r in load(LIB / "核心因子清单.csv")}
    _vp = LIB / "validation_summary.csv"
    val = {r["ID"] if "ID" in r else r.get("因子ID", ""): r for r in load(_vp)} if _vp.exists() else {}
    val.pop("", None)
    lit_entries = load_lit_entries()
    added_map = load_added_at()
    sample_map = load_sample()
    set_map = load_factor_set()
    link_map = load_link_status()
    today = datetime.now(timezone(timedelta(hours=8))).date()
    num_pdf = num_pdf_map(lit_entries)

    factors, dictionary = [], []
    for d in dic:
        fid = (d.get("factor") or "").strip()
        m = lib.get(fid, {})
        v = val.get(fid, {})
        inputs = (m.get("原始数据字段") or "").strip()          # 主表口径（我们自己复现的因子才有）
        src_data = (d.get("data") or "").strip()                 # 研报/论文条目自述的数据来源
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
        # 只有"本库真的跑过"才算实测：原文披露的 ICIR 也会写在 icir 列里，不能用"字段非空"当实测
        measured = bool("实测" in ((d.get("icir_basis") or "") + (d.get("evidence") or ""))
                        or v.get("rank_ic_10d"))
        src_text = (d.get("source") or "").strip()
        links = resolve_links(src_text, (d.get("link") or "").strip(), lit_entries, num_pdf)
        lstat, lnote = link_map.get(_norm((m.get("中文名称") or d.get("zh_name") or fid)), ("", ""))
        # 一个字段里混了两套口径：来源证据（原文披露/未登记/公开定义/待开发）与复现进度（已验证/未通过/待开发复现）。
        # 下面按前缀把复现型状态挑出来，落到独立字段，避免页面把「复现状态」当成「证据强度」。
        _raw_status = (d.get("status") or "").strip()
        _cand_status = cand_status_map.get(_norm((m.get("中文名称") or d.get("zh_name") or fid)), "")
        # 只有"复现进度"三态才算复现状态；「待观察（时间序列择时，不是选股因子）」是因子性质，留在证据栏
        _is_repro = _raw_status.startswith(("已复现", "待开发复现", "已验证"))
        if not any(l.get("url") for l in links):
            extra = ref_links(f'{d.get("source") or ""} {m.get("文献/报告来源") or ""}')
            if extra:
                links = extra + links
        if any(l.get("url") for l in links) and (not lstat or "无公开原文" in lstat or "本库自建" in lstat or "未存档" in lstat):
            lstat, lnote = "可打开（文献库存档）", "来源编号已对应文献库 PDF"
        if not lstat:
            src_refs = f'{d.get("source") or ""} {m.get("文献/报告来源") or ""}'
            if any(l.get("url") for l in links):
                lstat, lnote = "可打开（文献库存档）", "来源编号已对应文献库存档"
            elif re.findall(r"\[(\d+)\]", src_refs):
                lstat, lnote = "来源仅编号，未存档", "原文只有编号引用，文献库暂无对应 PDF"
            elif re.search(r"证券|研报|报告|SSRN|NBER", src_refs):
                lstat, lnote = "来源未存档（有引用无原件）", "已登记原文出处，但文献库暂无对应 PDF"
            else:
                lstat = "本库自建（无外部原文）"
        if lstat:
            for l in links:
                if l.get("kind") == "原文" and l.get("url"):
                    l["label"] = f'{l["label"]} · {lstat}'
                    break
        if not any(l["url"] for l in links) and (d.get("src_type") or "").strip() in ("券商研报", "高校论文"):
            links.append({"kind": "缺", "label": "尚未取到该报告的原文链接", "url": ""})

        # 变化周期：主表直接读「推荐更新/调仓频率」；候选表（无该列）按 category/formula/data 关键词推定
        _raw = (m.get("推荐更新/调仓频率") or "").strip() if m else ""
        if _raw:
            _cycle = CYCLE_MAP.get(_raw, "未标注")
            _freq_raw = _raw
        else:
            _cycle, _freq_raw = _cycle_of(
                (m.get("中文名称") if m else "") or d.get("zh_name") or fid,
                d.get("formula") or "", d.get("data") or "",
                f"{d.get('category') or ''}/{d.get('subcategory') or ''}")
        _bucket = CYCLE_BUCKET.get(_cycle, "未标注")

        rec = {
            "factor_id": f"{NS}:{fid}",
            "name_cn": (m.get("中文名称") or d.get("zh_name") or fid).strip(),
            "name_en": "",
            **_taxonomy(name_cn=(m.get("中文名称") or d.get("zh_name") or fid),
                        formula=formula,
                        old_cat=(m.get("一级类别") or (d.get("category") or "").split("/")[0]),
                        old_sub=(m.get("二级类别") or (d.get("category") or "").split("/")[-1]),
                        data_source=(f"真实A股行情/财务（新浪财经 akshare）· 输入：{inputs}" if inputs else (src_data or ""))),
            "data_source": (f"真实A股行情/财务（新浪财经 akshare）· 输入：{inputs}" if inputs
                            else (src_data or "未登记")),
            "frequency": (m.get("推荐更新/调仓频率") or "").strip(),
            "coverage": market + ("（本库实测池：沪深300 成分 300 只）" if measured else "（未实测）"),
            # 股票池 / 样本：原文口径（研报/论文写法各异，如「A股全市场」「美股 1963-2025」「中信一级行业」）
            "market": market,
            # 原文样本起点优先；没有时才退回"我方验证面板起点"（2020-01-02），避免把两者混为一谈
            "history_start": (sample_map.get(_norm(fid), ("", ""))[0]
                              or ("2020-01-02" if measured else "")),
            # 历史起始到底是哪来的：原文样本区间 / 本库面板起点，页面必须能分辨
            "history_basis": ("原文样本区间" if sample_map.get(_norm(fid), ("", ""))[0]
                              else ("本库面板起点（原文未给区间）" if measured else "")),
            # 证据状态与复现状态是两个维度，不能混进一个字段：
            #   证据状态 = 来源给了什么（原文披露 IC/ICIR / 原文未登记 / 公开定义 / 待开发-需数据）
            #   复现状态 = 我们自己跑到哪一步（已验证通过 / 已复现未通过 / 待开发复现），只对跑过复现的条目有值
            "evidence_status": (_cand_status
                                or ("本库实测（按原文口径）" if measured
                                    else ("原文披露 IC/ICIR" if (d.get("ic") or d.get("icir"))
                                          else ("本库复现（原文口径，暂无实测数值）" if _is_repro else _raw_status)))),
            "repro_status": (_raw_status if _is_repro else ""),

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
            # 因子字典 = 多多益善收录，不走验证器：不输出灯号、门禁、复现状态
            "cycle": _cycle,
            "cycle_bucket": _bucket,
            "frequency_raw": _freq_raw,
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
            "source_links": links,
            "added_at": added_map.get(_norm((m.get("中文名称") or d.get("zh_name") or fid)), ""),
            "src_type": (d.get("src_type") or "").strip(),
            "link_status": lstat,
            "link_note": lnote,
            "factor_set": ("本库复现（按文献口径）" if (m and not set_map.get(_norm(fid)) and not set_map.get(_norm((m.get("中文名称") or ""))))
                           else "") or (set_map.get(_norm(fid)) or set_map.get(_norm((m.get("中文名称") or "")))
                           or ("本库自有复现" if "自有复现" in (d.get("src_type") or "") else "单篇研报/论文")),
        }
        factors.append(rec)
        dictionary.append({k: rec[k] for k in (
            "factor_id", "name_cn", "name_en", "category", "subcategory", "data_source", "frequency",
            "coverage", "history_start", "history_basis", "market",
            "evidence_status", "repro_status",
            "definition", "formula_expr", "formula_latex", "formula_impl", "calc_expr",
            "application", "cautions", "cycle", "cycle_bucket", "frequency_raw",
            "trust_tier", "priority", "freq_class", "freq_reason", "factor_set", "link_status")})
        by_kind: dict[str, list[str]] = {}
        for l in links:
            by_kind.setdefault(l["kind"], []).append(l["url"])
        dictionary[-1].update({"link_original": " ; ".join(by_kind.get("原文", [])),
                               "link_archive": " ; ".join(by_kind.get("存档", []))})

    by_source: dict[str, int] = {}
    for r in factors:
        by_source[r["src_type"] or "未标注"] = by_source.get(r["src_type"] or "未标注", 0) + 1
    cat = {}
    for r in factors:
        cat[r["category"] or "未分类"] = cat.get(r["category"] or "未分类", 0) + 1

    # 近 7 天入库的因子打「新增」标（构建期算好，页面直接显示）
    for r in factors:
        ad = (r.get("added_at") or "").strip()
        try:
            r["is_new"] = bool(ad) and (today - datetime.strptime(ad, "%Y-%m-%d").date()).days <= 7
        except ValueError:
            r["is_new"] = False

    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    snap = {
        "generated_at": now,
        "mode": "static-snapshot",
        "note": ("自有因子字典快照：收录口径为「多多益善」，只要文献/研报给出因子定义与 IC / IR 值即可入库，"
                 "不走验证器，因此不输出三色/门禁/分级字段；字段为自有一套（因子 ID / 名称 / 大类·子类 / 数据来源 / "
                 "频率·覆盖 / 样本起始 / 定义 / 公式 / 逻辑 / 应用 / 注意 / 来源与原文链接），分类按因子变化周期。"),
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
