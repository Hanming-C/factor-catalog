#!/usr/bin/env python3
"""生成"因子库目录"页面（对齐老师 factor-db-dashboard 的产品形态）：
左侧因子列表 + 筛选（大类/来源/信任分级）+ 右侧详情（定义/**真公式**/口径/应用/注意/**因子分布**/指标/证据）
+ 信任分级图例 + 数据字典下载（CSV/JSON）。单文件自包含 HTML，数据内嵌、公式离线渲成 SVG（不依赖 CDN）。

输入：~/Desktop/quant_research/site/factor-db/data/{factors.json,distributions.json}
输出：~/Desktop/quant_research/site/factor-db/index.html
"""
from __future__ import annotations

import io
import json
import os
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure  # noqa: E402

SITE = Path(os.path.expanduser("~/Desktop/quant_research/site/factor-db"))
DATA = SITE / "data" / "factors.json"
DIST = SITE / "data" / "distributions.json"
MATH_FONTSIZE = 12


def render_math(latex: str, idx: int) -> str:
    """把 LaTeX 渲成内联 SVG（matplotlib mathtext，离线）；id 加前缀避免多张 SVG 互相串字形。"""
    fig = Figure(figsize=(9, 0.9))
    fig.text(0.005, 0.35, f"${latex}$", fontsize=MATH_FONTSIZE, color="#0f172a")
    buf = io.BytesIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
    svg = buf.getvalue().decode("utf-8")
    svg = svg[svg.index("<svg"):]
    prefix = f"f{idx}"
    for ident in re.findall(r'id="([^"]+)"', svg):
        svg = (svg.replace(f'id="{ident}"', f'id="{prefix}-{ident}"')
                  .replace(f"url(#{ident})", f"url(#{prefix}-{ident})")
                  .replace(f'href="#{ident}"', f'href="#{prefix}-{ident}"'))
    return svg.replace("<svg ", '<svg style="max-width:100%;height:auto" ', 1)


HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A股因子库目录 · 自有因子 | Factor DB</title>
<style>
:root{--bg:#f7f8fa;--card:#fff;--fg:#111827;--mut:#6b7280;--line:#e5e7eb;--acc:#2563eb;
--s:#8b5cf6;--a:#10b981;--b:#3b82f6;--c:#f59e0b;--d:#ef4444}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.55 -apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif}
header{background:var(--card);border-bottom:1px solid var(--line);padding:14px 20px;position:sticky;top:0;z-index:5}
.htop{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.logo{width:30px;height:30px;border-radius:8px;background:var(--acc);color:#fff;display:grid;place-items:center;font-weight:700}
h1{font-size:17px;margin:0}
.sub{color:var(--mut);font-size:12.5px}
.counts{display:flex;gap:14px;flex-wrap:wrap;margin-top:8px;font-size:12.5px;color:var(--mut)}
.tierchip{display:inline-flex;align-items:center;gap:5px;border:1px solid var(--line);background:#fff;border-radius:999px;
padding:3px 10px;cursor:pointer;font-weight:600}
.tierchip[aria-pressed="true"]{outline:2px solid var(--acc);outline-offset:1px}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block}
main{display:grid;grid-template-columns:330px 1fr;gap:16px;padding:16px 20px;align-items:start}
aside{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden;position:sticky;top:104px;max-height:calc(100vh - 130px);display:flex;flex-direction:column}
.filters{padding:10px;border-bottom:1px solid var(--line);display:grid;gap:7px}
select,input{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:7px;font:inherit;background:#fff}
#list{overflow:auto}
.item{padding:9px 12px;border-bottom:1px solid #f1f2f4;cursor:pointer;display:grid;grid-template-columns:22px 1fr;gap:8px}
.item:hover{background:#f9fafb}
.item.active{background:#eff6ff;border-left:3px solid var(--acc)}
.badge{width:22px;height:22px;border-radius:6px;color:#fff;font-weight:700;font-size:11.5px;display:grid;place-items:center}
.nm{font-weight:600;font-size:13px}
.meta{color:var(--mut);font-size:11.5px}
section.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-bottom:14px}
h2{font-size:14px;margin:0 0 10px;color:#374151;letter-spacing:.02em}
h2 span{font-weight:400;color:var(--mut);font-size:12px;margin-left:6px}
.kv{display:grid;grid-template-columns:96px 1fr;gap:6px 12px;font-size:13.5px}
.kv dt{color:var(--mut)}
.kv dd{margin:0}
code,.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;background:#f3f4f6;padding:2px 6px;border-radius:5px;display:inline-block}
.mathbox{overflow-x:auto;padding:8px 2px;border-bottom:1px dashed var(--line)}
.impl{color:var(--mut);font-size:12.5px;margin-top:8px}
.impl b{color:#374151;font-weight:600}
ul{margin:6px 0;padding-left:18px}
.metrics{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px}
.dist{display:grid;grid-template-columns:repeat(auto-fill,minmax(116px,1fr));gap:8px;margin-bottom:10px}
.metric{background:#f9fafb;border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.metric b{display:block;font-size:15px}
.metric span{color:var(--mut);font-size:11.5px}
.ev{font-size:12.5px;color:#374151}
.tag{display:inline-block;background:#f3f4f6;border:1px solid var(--line);border-radius:6px;padding:2px 7px;margin:2px 4px 2px 0;font-size:12px}
.btn{display:inline-block;border:1px solid var(--line);background:#fff;border-radius:7px;padding:6px 11px;cursor:pointer;font:inherit;text-decoration:none;color:var(--fg)}
.btn:hover{background:#f9fafb}
.empty{color:var(--mut);padding:20px}
footer{padding:10px 20px 30px;color:var(--mut);font-size:12px;max-width:1100px}
@media(max-width:900px){main{grid-template-columns:1fr}aside{position:static;max-height:none}}
</style>
</head>
<body>
<header>
  <div class="htop">
    <div class="logo">Σ</div>
    <div>
      <h1>A股因子库目录 · 自有因子</h1>
      <div class="sub">字段与信任分级口径对齐 AgentMatrixLab 因子库 · 静态快照（未向老师库提交任何数据）</div>
    </div>
    <div style="margin-left:auto;display:flex;gap:8px">
      <button class="btn" id="dlCsv">下载数据字典 (CSV)</button>
      <button class="btn" id="dlJson">下载数据字典 (JSON)</button>
      <a class="btn" href="../index.html">← 因子目录（IC/ICIR 排名）</a>
    </div>
  </div>
  <div class="counts" id="counts"></div>
</header>
<main>
  <aside>
    <div class="filters">
      <input id="q" placeholder="搜索：名称 / 因子ID / 定义 / 公式…">
      <select id="fCat"></select>
      <select id="fSrc"></select>
      <select id="fTier"></select>
    </div>
    <div id="list"></div>
  </aside>
  <div id="detail"><section class="card"><div class="empty">从左侧选择一个因子，查看定义、真公式、应用场景、因子分布与验证证据。</div></section></div>
</main>
<footer id="foot"></footer>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const TIERS = D.trust.tier_order, TD = D.trust.tier_definitions, TC = D.trust.tier_counts;
const FACTORS = D.factors, MATH = D.math || {}, DIST = D.dist || {};
const esc = s => (s==null?'':String(s)).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const badge = t => `<span class="badge" style="background:${(TD[t]||{}).color||'#9ca3af'}">${t}</span>`;
const uniq = a => [...new Set(a.filter(Boolean))];
const fmt = v => { if(v==null||v===''||isNaN(v)) return '—'; const a=Math.abs(v);
  if(a===0) return '0'; if(a>=1e5||a<1e-3) return Number(v).toExponential(3);
  return a>=100 ? Number(v).toFixed(2) : Number(v).toFixed(4); };
const fidOf = f => f.factor_id.split(':')[1];

function initCounts(){
  const st = D.stats, src = Object.entries(st.by_source).map(([k,v])=>`${esc(k)} ${v}`).join(' · ');
  const nDist = Object.keys(DIST).length;
  document.getElementById('counts').innerHTML =
    `<span>共 <b>${st.total_factors}</b> 个因子</span><span>${Object.keys(st.by_category).length} 个大类</span>` +
    `<span>真公式 <b>${Object.keys(MATH).length}</b> 条</span><span>因子分布 <b>${nDist}</b> 条</span>` +
    `<span>来源：${src}</span>` +
    TIERS.map(t=>`<span class="tierchip" data-tier="${t}" aria-pressed="false"><i class="dot" style="background:${TD[t].color}"></i>${t} ${TD[t].label} <b>${TC[t]}</b></span>`).join('') +
    `<span style="color:#9ca3af">点击分级可过滤</span>`;
  document.querySelectorAll('.tierchip').forEach(el=>el.onclick=()=>{
    const t = el.dataset.tier, cur = el.getAttribute('aria-pressed')==='true';
    document.getElementById('fTier').value = cur ? '' : t; render();
  });
  const pool = D.dist_pool || {};
  document.getElementById('foot').innerHTML =
    `<b>口径说明</b>：信任分级照 AgentMatrixLab 因子库的 S/A/B/C/D 定义——S 真值对照通过、A 九道验真全过、B 真实数据已接入、C 未在真实数据上产出、D 验证未通过。` +
    `我们<b>目前 S=0、A=0</b>：没有官方真值 CSV 可比对，且验证器是 8 门、未做多重检验校正（DSR/FDR）、市场分段与冗余去重。缺口：${esc((D.missing_gates||[]).join('、'))}。` +
    `<br><b>公式</b>：真公式（LaTeX 离线渲染）；实现表达式另列，不当作公式；模型/流程型因子无闭式公式，据实标注。` +
    `<br><b>因子分布</b>：来自本地真实验证面板 ${esc(pool.source||'')}（${pool.stocks||0} 只 · ${esc(pool.date_start||'')} 至 ${esc(pool.date_end||'')} · ${(pool.rows||0).toLocaleString()} 行）；横轴裁到 P1–P99 便于显示，统计量为全量非空样本。` +
    `<br>本页仅为自有因子快照，<b>未提交进老师库</b>。生成时间 ${esc(D.generated_at)}。`;
}

function initFilters(){
  const fill=(el,label,vals)=>{el.innerHTML=`<option value="">${label}（全部）</option>`+vals.map(v=>`<option>${esc(v)}</option>`).join('')};
  fill(document.getElementById('fCat'),'大类', uniq(FACTORS.map(f=>f.category)).sort());
  fill(document.getElementById('fSrc'),'来源', uniq(FACTORS.map(f=>f.src_type)).sort());
  document.getElementById('fTier').innerHTML = `<option value="">信任分级（全部）</option>` +
    TIERS.filter(t=>TC[t]).map(t=>`<option value="${t}">${t} · ${TD[t].label}（${TC[t]}）</option>`).join('');
  ['q','fCat','fSrc','fTier'].forEach(id=>{
    const el=document.getElementById(id);
    el.addEventListener(id==='q'?'input':'change', render);
  });
}

function matches(f){
  const q=document.getElementById('q').value.trim().toLowerCase();
  const cat=document.getElementById('fCat').value, src=document.getElementById('fSrc').value, tier=document.getElementById('fTier').value;
  if(cat&&f.category!==cat) return false;
  if(src&&f.src_type!==src) return false;
  if(tier&&f.trust_tier!==tier) return false;
  if(!q) return true;
  return [f.factor_id,f.name_cn,f.name_en,f.definition,f.formula_expr,f.category,f.subcategory,f.application,f.data_source]
    .some(x=>(x||'').toLowerCase().includes(q));
}

let selected=null;
function render(){
  const rows = FACTORS.filter(matches);
  document.getElementById('counts').querySelectorAll('.tierchip').forEach(el=>
    el.setAttribute('aria-pressed', String(document.getElementById('fTier').value===el.dataset.tier)));
  const list=document.getElementById('list');
  if(!rows.length){list.innerHTML='<div class="empty">没有匹配的因子</div>';}
  else{
    const rank={S:0,A:1,B:2,C:3,D:4};
    rows.sort((a,b)=> (rank[a.trust_tier]-rank[b.trust_tier]) || a.factor_id.localeCompare(b.factor_id));
    list.innerHTML = rows.map(f=>`<div class="item${selected===f.factor_id?' active':''}" data-id="${esc(f.factor_id)}">
      <div>${badge(f.trust_tier)}</div>
      <div><div class="nm">${esc(f.name_cn||f.factor_id)}</div>
      <div class="meta">${esc(f.factor_id)} · ${esc(f.category||'未分类')}${f.src_type?' · '+esc(f.src_type):''}</div></div></div>`).join('');
    list.querySelectorAll('.item').forEach(el=>el.onclick=()=>{selected=el.dataset.id; render(); show(selected);});
    if(!selected || !rows.some(f=>f.factor_id===selected)){ selected=rows[0].factor_id; show(selected);
      list.querySelector('.item')?.classList.add('active'); }
  }
  document.getElementById('cnt').textContent = rows.length;
}

function histSvg(d){
  const W=660,H=186,PL=12,PR=12,PT=18,PB=26;
  const bins=d.hist, edges=d.edges, max=Math.max(...bins), iw=W-PL-PR, bw=iw/bins.length;
  const bars=bins.map((c,i)=>{const h=(H-PT-PB)*(c/max), x=PL+i*bw;
    return `<rect x="${x.toFixed(1)}" y="${(H-PB-h).toFixed(1)}" width="${(bw-0.7).toFixed(1)}" height="${Math.max(h,0.4).toFixed(1)}" fill="#93c5fd" stroke="#60a5fa" stroke-width="0.4"/>`;}).join('');
  const lo=edges[0], hi=edges[edges.length-1];
  const ticks=[0,0.5,1].map(t=>{const x=PL+t*iw, v=lo+(hi-lo)*t;
    return `<text x="${x.toFixed(1)}" y="${H-8}" font-size="10" fill="#6b7280" text-anchor="${t===0?'start':t===1?'end':'middle'}">${fmt(v)}</text>`;}).join('');
  const top=`<text x="${PL}" y="11" font-size="10" fill="#9ca3af">每格最大计数 ${max.toLocaleString()}</text>`;
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="因子分布直方图">${bars}
    <line x1="${PL}" y1="${H-PB}" x2="${W-PR}" y2="${H-PB}" stroke="#cbd5e1"/>${ticks}${top}</svg>`;
}

function distSection(f){
  const d = DIST[fidOf(f)];
  if(!d) return `<section class="card"><h2>因子分布<span>横截面因子值分布</span></h2>
    <div class="empty" style="padding:6px 0">未产出：该因子没有落地真实因子值（缺数据源 / 未实现），故无分布可画。</div></section>`;
  const cells=[['样本数',Number(d.n).toLocaleString()],['均值',fmt(d.mean)],['标准差',fmt(d.std)],['最小',fmt(d.min)],
    ['P25',fmt(d.p25)],['中位数',fmt(d.median)],['P75',fmt(d.p75)],['最大',fmt(d.max)]];
  return `<section class="card"><h2>因子分布<span>真实面板 · ${esc(d.date_start)} 至 ${esc(d.date_end)}</span></h2>
    <div class="dist">${cells.map(([k,v])=>`<div class="metric"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join('')}</div>
    ${histSvg(d)}
    <div class="sub" style="margin-top:6px">横轴已裁到 P1–P99 便于显示；统计量为全量非空样本。</div></section>`;
}

function show(id){
  const f = FACTORS.find(x=>x.factor_id===id); if(!f) return;
  const m = f.metrics||{};
  const kv = [['因子 ID',`<span class="mono">${esc(f.factor_id)}</span>`],['名称',esc(f.name_cn)],
    ['大类 / 子类',esc(f.category)+' / '+esc(f.subcategory)],['数据来源',esc(f.data_source)],
    ['频率 / 覆盖',esc(f.frequency)+' · '+esc(f.coverage)],['样本起始',esc(f.history_start)||'—'],
    ['ICIR 三层',f.icir_tier?`<span class="tag">${esc(f.icir_tier)} 层（字典口径）</span>`:'—'],
    ['优先级 / 状态',esc(f.priority||'—')+' · '+esc(f.status_color||f.status||'—')]];
  const met = [['ICIR',m.icir],['IC',m.ic],['t 值',m.t],['年化净收益',m.net_annualized],
    ['rank_ic_10d',m.rank_ic_10d],['t_stat',m.t_stat],['dd/vol',m.dd_vol_ratio]].filter(([,v])=>v!=null&&v!=='');
  const math = MATH[fidOf(f)];
  const fsec = `<section class="card"><h2>公式<span>真公式（LaTeX 渲染）</span></h2>
    ${math ? `<div class="mathbox">${math}</div>` : `<div class="empty" style="padding:4px 0">无闭式公式：${esc(f.formula_note||'模型/流程型因子，方法见定义与计算逻辑。')}</div>`}
    ${f.formula_impl?`<div class="impl"><b>实现表达式：</b><span class="mono">${esc(f.formula_impl)}</span></div>`:''}
    ${f.formula_note&&math?`<div class="impl"><b>说明：</b>${esc(f.formula_note)}</div>`:''}</section>`;
  document.getElementById('detail').innerHTML = `
  <section class="card" style="display:flex;gap:12px;align-items:flex-start">
    <div>${badge(f.trust_tier)}</div>
    <div style="flex:1">
      <h1 style="font-size:16px">${esc(f.name_cn||f.factor_id)}</h1>
      <div class="sub">${esc(f.factor_id)} · 信任分级 <b>${esc(f.trust_tier)}</b>（${esc((TD[f.trust_tier]||{}).label||'')}）</div>
      <div class="ev" style="margin-top:6px">${(f.trust_evidence||[]).map(e=>`<span class="tag">${esc(e)}</span>`).join('')}</div>
    </div>
  </section>
  ${f.definition?`<section class="card"><h2>定义</h2><div>${esc(f.definition)}</div></section>`:''}
  ${fsec}
  ${distSection(f)}
  ${f.logic_notes?`<section class="card"><h2>口径说明<span>点时可用性 / ICIR 口径</span></h2><div>${esc(f.logic_notes)}</div></section>`:''}
  <section class="card"><h2>字段信息</h2><dl class="kv">${kv.map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl></section>
  ${met.length||(m.failed_gates||[]).length?`<section class="card"><h2>验证指标<span>真实 A 股实测</span></h2>
    <div class="metrics">${met.map(([k,v])=>`<div class="metric"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join('')}</div>
    ${(m.failed_gates||[]).length?`<div style="margin-top:8px"><b>未过的门：</b>${m.failed_gates.map(g=>`<span class="tag">${esc(g)}</span>`).join('')}</div>`:''}
    ${m.note?`<div class="sub" style="margin-top:6px">${esc(m.note)}</div>`:''}</section>`:''}
  ${f.application?`<section class="card"><h2>应用场景</h2><div>${esc(f.application)}</div></section>`:''}
  ${f.cautions?`<section class="card"><h2>注意事项<span>A 股实施</span></h2><div>${esc(f.cautions)}</div></section>`:''}
  ${(f.source_refs||[]).length?`<section class="card"><h2>来源</h2><div>${f.source_refs.map(r=>`<span class="tag">${esc(r)}</span>`).join('')}</div></section>`:''}
  ${f.next_step?`<section class="card"><h2>下一步</h2><div>${esc(f.next_step)}</div></section>`:''}`;
  document.getElementById('detail').scrollIntoView({block:'nearest'});
}

function download(name, text, type){
  const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([text],{type})); a.download=name; a.click();
}
function toCsv(rows){
  if(!rows.length) return '';
  const cols=Object.keys(rows[0]);
  const NL=String.fromCharCode(10), Q=String.fromCharCode(34);
  const primary=v=>{const s=(v==null?'':String(v)); return s.indexOf(NL)>=0||s.indexOf(',')>=0||s.indexOf(Q)>=0;};
  const cell=v=>{const s=(v==null?'':String(v)); return primary(s)? Q+s.split(Q).join(Q+Q)+Q : s;};
  return cols.join(',')+NL+rows.map(r=>cols.map(c=>cell(r[c])).join(',')).join(NL);
}
document.getElementById('dlCsv').onclick=()=>download('factor_db_dictionary.csv', toCsv(D.dictionary), 'text/csv;charset=utf-8');
document.getElementById('dlJson').onclick=()=>download('factor_db_dictionary.json', JSON.stringify(D.dictionary,null,1), 'application/json');
initCounts(); initFilters();
document.querySelector('.counts').insertAdjacentHTML('beforeend','<span>显示 <b id="cnt"></b> 个</span>');
render();
</script>
</body>
</html>
"""


def main() -> None:
    snap = json.loads(DATA.read_text(encoding="utf-8"))
    dist = json.loads(DIST.read_text(encoding="utf-8")) if DIST.exists() else {"pool": {}, "factors": {}}

    math, missing = {}, []
    for i, f in enumerate(snap["factors"]):
        latex = (f.get("formula_latex") or "").strip()
        if not latex:
            continue
        try:
            math[f["factor_id"].split(":", 1)[1]] = render_math(latex, i)
        except Exception as e:                      # 渲染失败要报出来，不能静默留白
            missing.append({"factor": f["factor_id"], "error": f"{type(e).__name__}: {e}"})

    snap["math"] = math
    snap["dist"] = dist.get("factors", {})
    snap["dist_pool"] = dist.get("pool", {})
    html = HTML.replace("__DATA__", json.dumps(snap, ensure_ascii=False))
    (SITE / "index.html").write_text(html, encoding="utf-8")
    print(json.dumps({
        "page": str(SITE / "index.html"), "kb": round((SITE / "index.html").stat().st_size / 1024),
        "factors": len(snap["factors"]), "真公式 SVG": len(math), "分布接入": len(snap["dist"]),
        "渲染失败": missing, "tiers": snap["trust"]["tier_counts"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
