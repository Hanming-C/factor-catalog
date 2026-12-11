#!/usr/bin/env python3
"""生成"因子库目录"页面（对齐老师 factor-db-dashboard 的产品形态）：
左侧因子列表 + 筛选（大类/来源/信任分级）+ 右侧详情（定义/真公式/口径/应用/注意/因子分布/指标/证据）
+ 信任分级图例 + 数据字典下载（CSV/JSON）。单文件自包含 HTML：数据内嵌、公式离线渲成 SVG（不依赖 CDN）。

公式统一：LaTeX 以固定字号渲染后换算成 em 尺寸（1em = 字号），页面用 font-size 统一控制大小——
所有公式字号一致，只有包围盒随内容变化（分式更高），不再各公式大小不一。
配色：默认深色（对齐老师面板），右上可切浅色，选择记在 localStorage。

输入：~/Desktop/quant_research/site/factor-db/data/{factors.json,distributions.json}
输出：~/Desktop/quant_research/site/factor-db/index.html
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

SITE = Path(os.path.expanduser("~/Desktop/quant_research/site/factor-db"))
DATA = SITE / "data" / "factors.json"
DIST = SITE / "data" / "distributions.json"
# 构建期用 MathJax（node）渲公式：支持完整 LaTeX 子集与**显示样式**（∑ 上下限、分式、\uparrow 等），
# 输出尺寸单位是 ex（随 CSS font-size 缩放），路径内联（无 <use>/id，不串字形）。
NODE = shutil.which("node") or "/Users/hanmingcui/.hermes/tools/node-26.12.1-darwin-arm64/bin/node"
MATHJAX_DIR = Path(__file__).resolve().parent.parent / "tools" / "mathjax"
TEX2SVG = MATHJAX_DIR / "tex2svg.cjs"


def render_math_batch(pairs: dict[str, str]) -> tuple[dict[str, str], list[dict]]:
    """批量 LaTeX → SVG（一条 node 调用）。返回 ({因子ID: svg}, 失败清单)。"""
    if not pairs:
        return {}, []
    tmp = Path(tempfile.mkdtemp(prefix="mj-"))
    inp, outp = tmp / "in.json", tmp / "out.json"
    inp.write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([NODE, str(TEX2SVG), str(inp), str(outp)],
                          cwd=str(MATHJAX_DIR), capture_output=True, text=True, timeout=600)
    if proc.returncode != 0 or not outp.exists():
        raise RuntimeError(f"MathJax 渲染失败: {proc.stderr[-400:] or proc.stdout[-400:]}")
    raw = json.loads(outp.read_text(encoding="utf-8"))
    math, bad = {}, []
    for fid, svg in raw.items():
        if not isinstance(svg, str) or not svg.startswith("<svg"):
            bad.append({"factor": fid, "error": str(svg)[:200]})
            continue
        svg = re.sub(r'\sstyle="vertical-align:[^"]*"', "", svg, count=1)   # 块级展示不需要行内对齐
        math[fid] = svg.replace("<svg ", '<svg class="math" ', 1)
    return math, bad


HTML = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A股因子库目录 · 自有因子 | Factor DB</title>
<style>
:root{
 --bg:#0a1020;--bg-soft:#0d1526;--card:#111c31;--card-soft:#16223a;--line:#233252;
 --fg:#e9eefb;--mut:#93a4c3;--acc:#4f8cff;--acc2:#22d3ee;
 --math:#0b1628;--hover:#16233d;--shadow:0 10px 30px rgba(0,0,0,.38);--ring:rgba(79,140,255,.35);
 --s:#a78bfa;--a:#34d399;--b:#60a5fa;--c:#fbbf24;--d:#f87171;
}
html[data-theme="light"]{
 --bg:#f5f7fb;--bg-soft:#eef2f9;--card:#ffffff;--card-soft:#f8fafc;--line:#e3e9f3;
 --fg:#0f172a;--mut:#64748b;--acc:#2563eb;--acc2:#0891b2;
 --math:#f8fafc;--hover:#f1f5fd;--shadow:0 8px 24px rgba(15,23,42,.07);--ring:rgba(37,99,235,.3);
 --s:#7c3aed;--a:#059669;--b:#2563eb;--c:#d97706;--d:#dc2626;
}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--fg);
 font:14.5px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
 -webkit-font-smoothing:antialiased;transition:background .25s,color .25s}
a{color:var(--acc);text-decoration:none}
::selection{background:var(--ring)}
header{position:sticky;top:0;z-index:9;background:linear-gradient(180deg,var(--bg) 0%,var(--bg-soft) 100%);
 border-bottom:1px solid var(--line);padding:14px 22px 12px}
.htop{display:flex;align-items:center;gap:13px;flex-wrap:wrap}
.logo{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;font-weight:800;color:#fff;
 background:linear-gradient(135deg,var(--acc),var(--acc2));box-shadow:0 4px 14px var(--ring)}
h1{font-size:17.5px;margin:0;letter-spacing:.2px}
.sub{color:var(--mut);font-size:12.5px;margin-top:1px}
.actions{margin-left:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.btn{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:9px;padding:7px 12px;
 font:inherit;font-size:13px;cursor:pointer;transition:.16s;white-space:nowrap}
.btn:hover{background:var(--hover);border-color:var(--acc);transform:translateY(-1px)}
.btn.ghost{background:transparent}
.counts{display:flex;gap:8px;flex-wrap:wrap;margin-top:11px;align-items:center}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:5px 11px;font-size:12.5px;color:var(--mut)}
.kpi b{color:var(--fg);font-size:13.5px;margin-right:3px}
.tierchip{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);background:var(--card);
 border-radius:999px;padding:4px 11px;cursor:pointer;font-size:12.5px;font-weight:600;transition:.16s;color:var(--fg)}
.tierchip:hover{border-color:var(--acc)}
.tierchip[aria-pressed="true"]{box-shadow:0 0 0 2px var(--ring);border-color:var(--acc)}
.tierchip b{opacity:.85}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block}
main{display:grid;grid-template-columns:344px 1fr;gap:18px;padding:18px 22px 40px;align-items:start;max-width:1560px}
aside{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;
 position:sticky;top:126px;max-height:calc(100vh - 150px);display:flex;flex-direction:column;box-shadow:var(--shadow)}
.filters{padding:12px;border-bottom:1px solid var(--line);display:grid;gap:9px;background:var(--card-soft)}
.searchwrap{position:relative}
.searchwrap>svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);opacity:.5}
input,select{width:100%;padding:9px 11px;border:1px solid var(--line);border-radius:10px;font:inherit;font-size:13.5px;
 background:var(--card);color:var(--fg);transition:.16s}
.searchwrap input{padding-left:34px}
input:focus,select:focus{outline:none;border-color:var(--acc);box-shadow:0 0 0 3px var(--ring)}
select{cursor:pointer}
#list{overflow:auto;scrollbar-width:thin}
#list::-webkit-scrollbar{width:9px}
#list::-webkit-scrollbar-thumb{background:var(--line);border-radius:9px}
.item{padding:10px 13px;border-bottom:1px solid var(--line);cursor:pointer;display:grid;
 grid-template-columns:26px 1fr;gap:10px;transition:.14s;position:relative}
.item:hover{background:var(--hover)}
.item.active{background:var(--hover)}
.item.active::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(var(--acc),var(--acc2))}
.badge{width:26px;height:26px;border-radius:8px;font-weight:800;font-size:12px;display:grid;place-items:center;background:var(--card-soft)}
.nm{font-weight:650;font-size:13.5px;letter-spacing:.1px}
.meta{color:var(--mut);font-size:11.5px;margin-top:1px}
section.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;margin-bottom:16px;
 box-shadow:var(--shadow)}
h2{font-size:14.5px;margin:0 0 13px;display:flex;align-items:center;gap:9px;letter-spacing:.2px}
h2::before{content:"";width:3px;height:15px;border-radius:2px;background:linear-gradient(var(--acc),var(--acc2))}
h2 span{font-weight:400;color:var(--mut);font-size:12px}
.hero{display:flex;gap:14px;align-items:flex-start}
.hero .badge{width:34px;height:34px;border-radius:11px;font-size:15px}
.hero h1{font-size:19px;margin:0 0 3px}
.kv{display:grid;grid-template-columns:104px 1fr;gap:8px 14px;font-size:13.5px}
.kv dt{color:var(--mut)}
.kv dd{margin:0;word-break:break-word}
.mono,code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px}
.mono{background:var(--card-soft);border:1px solid var(--line);padding:2px 7px;border-radius:6px;display:inline-block}
.formula{display:flex;justify-content:center;align-items:center;padding:12px 4px 14px;overflow-x:auto}
.formula svg.math{font-size:20px;max-width:100%;height:auto;flex:0 0 auto}
.impl{margin-top:2px;font-size:12.5px;color:var(--mut);line-height:1.75}
.impl b{color:var(--fg);font-weight:600;margin-right:7px}
.impl .mono{background:none;border:none;padding:0;color:var(--mut)}
.nomath{color:var(--mut);font-size:13px;padding:2px 0}
.calcexpr{margin-top:13px;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--card-soft)}
.ce-head{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:7px 12px;
 border-bottom:1px solid var(--line);font-size:12.5px;color:var(--mut)}
.copybtn{border:1px solid var(--line);background:var(--card);color:var(--mut);border-radius:7px;
 padding:3px 10px;font:inherit;font-size:12px;cursor:pointer;transition:.16s}
.copybtn:hover{border-color:var(--acc);color:var(--fg)}
pre.code{margin:0;padding:12px 14px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;
 line-height:1.7;white-space:pre-wrap;word-break:break-word;color:var(--fg)}
.legend{margin-top:13px;font-size:12px;color:var(--mut)}
.legend summary{cursor:pointer;color:var(--acc);font-size:12.5px}
.legend .row{margin-top:7px;line-height:1.75}
.legend b{color:var(--fg);font-weight:600;margin-right:6px}
.metrics,.dist{display:grid;grid-template-columns:repeat(auto-fill,minmax(122px,1fr));gap:9px}
.metric{background:var(--card-soft);border:1px solid var(--line);border-radius:11px;padding:9px 11px;transition:.16s}
.metric:hover{border-color:var(--acc);transform:translateY(-1px)}
.metric b{display:block;font-size:15.5px;letter-spacing:.2px;font-variant-numeric:tabular-nums}
.metric span{color:var(--mut);font-size:11.5px}
.chart{margin-top:12px;background:var(--math);border:1px solid var(--line);border-radius:13px;padding:10px 12px 6px}
.ev{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.tag{display:inline-block;background:var(--card-soft);border:1px solid var(--line);border-radius:8px;padding:3px 9px;font-size:12px;color:var(--mut)}
ul{margin:6px 0;padding-left:20px}
.empty{color:var(--mut);padding:6px 0;font-size:13px}
footer{padding:0 22px 46px;color:var(--mut);font-size:12px;max-width:1180px;line-height:1.75}
footer b{color:var(--fg)}
@media(max-width:960px){main{grid-template-columns:1fr}aside{position:static;max-height:60vh}}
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
    <div class="actions">
      <button class="btn" id="themeBtn" title="切换深色/浅色">☀ 浅色</button>
      <button class="btn ghost" id="dlCsv">数据字典 CSV</button>
      <button class="btn ghost" id="dlJson">数据字典 JSON</button>
      <a class="btn ghost" href="../index.html">← 因子目录</a>
    </div>
  </div>
  <div class="counts" id="counts"></div>
</header>
<main>
  <aside>
    <div class="filters">
      <div class="searchwrap">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
        <input id="q" placeholder="搜索：名称 / 因子ID / 定义 / 公式…">
      </div>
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
const FACTORS = D.factors, MATH = D.math || {}, DIST = D.dist || {}, LEGEND = D.calc_legend || {};
const esc = s => (s==null?'':String(s)).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const uniq = a => [...new Set(a.filter(Boolean))];
const fmt = v => { if(v==null||v===''||isNaN(v)) return '—'; const a=Math.abs(v);
  if(a===0) return '0'; if(a>=1e5||a<1e-3) return Number(v).toExponential(3);
  return a>=100 ? Number(v).toFixed(2) : Number(v).toFixed(4); };
const fidOf = f => f.factor_id.split(':')[1];
const tint = (c,a) => { const n=parseInt(String(c||'#888888').slice(1),16);
  return `rgba(${(n>>16)&255},${(n>>8)&255},${n&255},${a})`; };
const badge = t => `<span class="badge" style="color:${(TD[t]||{}).color};background:${tint((TD[t]||{}).color,.16)}">${t}</span>`;

function setTheme(mode){
  document.documentElement.setAttribute('data-theme', mode);
  document.getElementById('themeBtn').textContent = mode==='dark' ? '☀ 浅色' : '☾ 深色';
  try{ localStorage.setItem('factordb-theme', mode); }catch(e){}
}

function initCounts(){
  const st = D.stats;
  document.getElementById('counts').innerHTML =
    `<span class="kpi"><b>${st.total_factors}</b>个因子</span>` +
    `<span class="kpi"><b>${Object.keys(st.by_category).length}</b>个大类</span>` +
    `<span class="kpi"><b>${Object.keys(MATH).length}</b>条真公式</span>` +
    `<span class="kpi"><b>${Object.keys(DIST).length}</b>条因子分布</span>` +
    TIERS.map(t=>`<span class="tierchip" data-tier="${t}" aria-pressed="false"><i class="dot" style="background:${TD[t].color}"></i>${t} · ${TD[t].label} <b>${TC[t]}</b></span>`).join('') +
    `<span class="kpi">显示 <b id="cnt">0</b> 个</span>`;
  document.querySelectorAll('.tierchip').forEach(el=>el.onclick=()=>{
    const t = el.dataset.tier, cur = el.getAttribute('aria-pressed')==='true';
    document.getElementById('fTier').value = cur ? '' : t; render();
  });
  const pool = D.dist_pool || {};
  document.getElementById('foot').innerHTML =
    `<b>口径说明</b>　信任分级照 AgentMatrixLab 因子库的 S/A/B/C/D 定义——S 真值对照通过、A 九道验真全过、B 真实数据已接入、C 未在真实数据上产出、D 验证未通过。` +
    `我们<b>目前 S=0、A=0</b>：没有官方真值 CSV 可比对，且验证器是 8 门、未做多重检验校正（DSR/FDR）、市场分段与冗余去重。缺口：${esc((D.missing_gates||[]).join('、'))}。` +
    `<br><b>公式</b>　真公式（LaTeX 离线渲染，字号统一）；实现表达式另列，不当作公式；模型/流程型因子无闭式公式，据实标注。` +
    `<br><b>因子分布</b>　来自本地真实验证面板 ${esc(pool.source||'')}（${pool.stocks||0} 只 · ${esc(pool.date_start||'')} 至 ${esc(pool.date_end||'')} · ${Number(pool.rows||0).toLocaleString()} 行）；横轴裁到 P1–P99 便于显示，统计量为全量非空样本。` +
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
  document.querySelectorAll('.tierchip').forEach(el=>
    el.setAttribute('aria-pressed', String(document.getElementById('fTier').value===el.dataset.tier)));
  const list=document.getElementById('list');
  if(!rows.length){list.innerHTML='<div class="empty" style="padding:16px">没有匹配的因子</div>';}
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
  const W=680,H=196,PL=14,PR=14,PT=20,PB=28;
  const bins=d.hist, edges=d.edges, max=Math.max(...bins), iw=W-PL-PR, ih=H-PT-PB, bw=iw/bins.length;
  const bars=bins.map((c,i)=>{const h=ih*(c/max), x=PL+i*bw;
    return `<rect x="${x.toFixed(1)}" y="${(PT+ih-h).toFixed(1)}" width="${(bw-0.8).toFixed(1)}" height="${Math.max(h,0.6).toFixed(1)}" fill="url(#hg)" rx="1"/>`;}).join('');
  const grid=[0.25,0.5,0.75,1].map(g=>{const y=PT+ih-ih*g;
    return `<line x1="${PL}" y1="${y.toFixed(1)}" x2="${W-PR}" y2="${y.toFixed(1)}" stroke="currentColor" opacity="0.10"/>`
      + `<text x="${W-PR}" y="${(y-3).toFixed(1)}" font-size="9.5" fill="currentColor" opacity="0.45" text-anchor="end">${Math.round(max*g).toLocaleString()}</text>`;}).join('');
  const lo=edges[0], hi=edges[edges.length-1];
  const ticks=[0,0.5,1].map(t=>{const x=PL+t*iw, v=lo+(hi-lo)*t;
    return `<text x="${x.toFixed(1)}" y="${H-9}" font-size="10" fill="currentColor" opacity="0.6" text-anchor="${t===0?'start':t===1?'end':'middle'}">${fmt(v)}</text>`;}).join('');
  let med='';
  if(d.median>=lo && d.median<=hi){const mx=PL+iw*(d.median-lo)/(hi-lo);
    med=`<line x1="${mx.toFixed(1)}" y1="${PT}" x2="${mx.toFixed(1)}" y2="${PT+ih}" stroke="currentColor" opacity="0.55" stroke-dasharray="4 3"/>`
      + `<text x="${(mx+5).toFixed(1)}" y="${(PT+11).toFixed(1)}" font-size="10" fill="currentColor" opacity="0.7">中位数</text>`;}
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="因子分布直方图">
    <defs><linearGradient id="hg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4f8cff" stop-opacity="0.95"/><stop offset="100%" stop-color="#22d3ee" stop-opacity="0.35"/>
    </linearGradient></defs>${grid}${bars}
    <line x1="${PL}" y1="${PT+ih}" x2="${W-PR}" y2="${PT+ih}" stroke="currentColor" opacity="0.3"/>${ticks}${med}</svg>`;
}

function distSection(f){
  const d = DIST[fidOf(f)];
  if(!d) return `<section class="card"><h2>因子分布<span>横截面因子值分布</span></h2>
    <div class="nomath">未产出：该因子没有落地真实因子值（缺数据源 / 未实现），故无分布可画。</div></section>`;
  const cells=[['样本数',Number(d.n).toLocaleString()],['均值',fmt(d.mean)],['标准差',fmt(d.std)],['最小',fmt(d.min)],
    ['P25',fmt(d.p25)],['中位数',fmt(d.median)],['P75',fmt(d.p75)],['最大',fmt(d.max)]];
  return `<section class="card"><h2>因子分布<span>真实面板 · ${esc(d.date_start)} 至 ${esc(d.date_end)}</span></h2>
    <div class="dist">${cells.map(([k,v])=>`<div class="metric"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join('')}</div>
    <div class="chart">${histSvg(d)}</div>
    <div class="sub" style="margin-top:8px;color:var(--mut);font-size:12px">横轴已裁到 P1–P99 便于显示；统计量为全量非空样本。</div></section>`;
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
  const fsec = `<section class="card"><h2>公式<span>LaTeX · MathJax 显示样式排版</span></h2>
    ${math ? `<div class="formula">${math}</div>` : `<div class="nomath">无闭式公式：${esc(f.formula_note||'模型/流程型因子，方法见定义与计算逻辑。')}</div>`}
    ${f.formula_impl?`<div class="impl"><b>实现表达式</b><span class="mono">${esc(f.formula_impl)}</span></div>`:''}
    ${f.formula_note&&math?`<div class="impl"><b>说明</b><span>${esc(f.formula_note)}</span></div>`:''}
    ${f.calc_expr?`<div class="calcexpr">
      <div class="ce-head"><span>计算表达式 · 函数式口径（可直接交给 agent 重算）</span>
        <button class="copybtn" data-copy="${encodeURIComponent(fidOf(f)+' = '+f.calc_expr)}">复制</button></div>
      <pre class="code">${esc(fidOf(f)+' = '+f.calc_expr)}</pre></div>`:''}
    ${Object.keys(LEGEND).length?`<details class="legend"><summary>记号说明（变量 / 函数 / 说明）</summary>
      ${Object.entries(LEGEND).map(([k,v])=>`<div class="row"><b>${esc(k)}</b>${esc(v)}</div>`).join('')}</details>`:''}</section>`;
  document.getElementById('detail').innerHTML = `
  <section class="card"><div class="hero">
    <div>${badge(f.trust_tier)}</div>
    <div style="flex:1">
      <h1>${esc(f.name_cn||f.factor_id)}</h1>
      <div class="sub">${esc(f.factor_id)} · 信任分级 <b style="color:${(TD[f.trust_tier]||{}).color}">${esc(f.trust_tier)}</b>（${esc((TD[f.trust_tier]||{}).label||'')}）</div>
      <div class="ev">${(f.trust_evidence||[]).map(e=>`<span class="tag">${esc(e)}</span>`).join('')}</div>
    </div>
  </div></section>
  ${f.definition?`<section class="card"><h2>定义</h2><div>${esc(f.definition)}</div></section>`:''}
  ${fsec}
  ${distSection(f)}
  ${f.logic_notes?`<section class="card"><h2>口径说明<span>点时可用性 / ICIR 口径</span></h2><div>${esc(f.logic_notes)}</div></section>`:''}
  <section class="card"><h2>字段信息</h2><dl class="kv">${kv.map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl></section>
  ${met.length||(m.failed_gates||[]).length?`<section class="card"><h2>验证指标<span>真实 A 股实测</span></h2>
    <div class="metrics">${met.map(([k,v])=>`<div class="metric"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join('')}</div>
    ${(m.failed_gates||[]).length?`<div style="margin-top:11px"><b>未过的门：</b>${m.failed_gates.map(g=>`<span class="tag">${esc(g)}</span>`).join('')}</div>`:''}
    ${m.note?`<div class="sub" style="margin-top:7px;color:var(--mut)">${esc(m.note)}</div>`:''}</section>`:''}
  ${f.application?`<section class="card"><h2>应用场景</h2><div>${esc(f.application)}</div></section>`:''}
  ${f.cautions?`<section class="card"><h2>注意事项<span>A 股实施</span></h2><div>${esc(f.cautions)}</div></section>`:''}
  ${(f.source_refs||[]).length?`<section class="card"><h2>来源</h2><div class="ev">${f.source_refs.map(r=>`<span class="tag">${esc(r)}</span>`).join('')}</div></section>`:''}
  ${f.next_step?`<section class="card"><h2>下一步</h2><div>${esc(f.next_step)}</div></section>`:''}`;
  document.getElementById('detail').querySelectorAll('.copybtn').forEach(b=>b.onclick=()=>{
    const t=decodeURIComponent(b.dataset.copy||'');
    if(navigator.clipboard) navigator.clipboard.writeText(t);
    b.textContent='已复制'; setTimeout(()=>{b.textContent='复制';},1200);
  });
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
document.getElementById('themeBtn').onclick=()=>setTheme(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark');
document.getElementById('dlCsv').onclick=()=>download('factor_db_dictionary.csv', toCsv(D.dictionary), 'text/csv;charset=utf-8');
document.getElementById('dlJson').onclick=()=>download('factor_db_dictionary.json', JSON.stringify(D.dictionary,null,1), 'application/json');
let saved=null; try{ saved=localStorage.getItem('factordb-theme'); }catch(e){}
if(saved) setTheme(saved);
initCounts(); initFilters(); render();
</script>
</body>
</html>
"""


def main() -> None:
    snap = json.loads(DATA.read_text(encoding="utf-8"))
    dist = json.loads(DIST.read_text(encoding="utf-8")) if DIST.exists() else {"pool": {}, "factors": {}}

    pairs = {f["factor_id"].split(":", 1)[1]: (f.get("formula_latex") or "").strip()
             for f in snap["factors"] if (f.get("formula_latex") or "").strip()}
    math, missing = render_math_batch(pairs)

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
