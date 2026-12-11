#!/usr/bin/env python3
"""生成「A股因子库目录 · 因子字典」单页（替代原「因子目录站」+「因子库目录页」两页）。

规范（2026-12-11 与老师沟通后定）：
- **多多益善**收录：不走验证器，因此**不出现红/黄/绿三色**，也不出现门禁/失败门字段；
- **格式照老师的 A股因子库目录**（字段口径 + 左侧列表 + 右侧详情 + 数据字典下载）；
- **分类按「因子变化周期」**（源自主表更新频率，不推断），同时保留老师式「大类 / 子类」；
- 每个因子四块口径：定义（文字）· 公式（LaTeX 渲染）· 实现表达式 · 计算表达式（函数式）。

输入：site/factor-db/data/{factors.json,distributions.json} + tools/mathjax/tex2svg.cjs
输出：site/factor-db/index.html（由 prepare_pages_bundle.py 发布为仓库根 index.html）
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
AMR = Path(os.path.expanduser("~/Desktop/agentmatrix-research"))
DATA = SITE / "data" / "factors.json"
DIST = SITE / "data" / "distributions.json"
NODE = shutil.which("node") or "/Users/hanmingcui/.hermes/tools/node-26.12.1-darwin-arm64/bin/node"
TEX2SVG = AMR / "tools" / "mathjax" / "tex2svg.cjs"


def render_math_batch(pairs: dict[str, str]) -> tuple[dict[str, str], list[dict]]:
    """MathJax（node）批量渲 LaTeX → SVG：显示样式、路径内联、自带 currentColor。"""
    if not pairs:
        return {}, []
    tmp = Path(tempfile.mkdtemp(prefix="mj-"))
    inp, outp = tmp / "in.json", tmp / "out.json"
    inp.write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([NODE, str(TEX2SVG), str(inp), str(outp)],
                          cwd=str(TEX2SVG.parent), capture_output=True, text=True, timeout=600)
    if proc.returncode != 0 or not outp.exists():
        raise RuntimeError(f"MathJax 渲染失败: {proc.stderr[-400:] or proc.stdout[-400:]}")
    raw = json.loads(outp.read_text(encoding="utf-8"))
    math, bad = {}, []
    for fid, svg in raw.items():
        if not isinstance(svg, str) or not svg.startswith("<svg"):
            bad.append({"factor": fid, "error": str(svg)[:200]})
            continue
        svg = re.sub(r'\sstyle="vertical-align:[^"]*"', "", svg, count=1)
        math[fid] = svg.replace("<svg ", '<svg class="math" ', 1)
    return math, bad


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A股因子库目录 · 因子字典</title>
<style>
:root{--bg:#0a1020;--bg-soft:#0d1526;--card:#111c31;--card-soft:#16223a;--line:#233252;
 --fg:#e9eefb;--mut:#93a4c3;--acc:#4f8cff;--acc2:#22d3ee;--math:#0b1628;--hover:#16233d;
 --shadow:0 10px 30px rgba(0,0,0,.38);--ring:rgba(79,140,255,.35)}
html[data-theme="light"]{--bg:#f5f7fb;--bg-soft:#eef2f9;--card:#fff;--card-soft:#f8fafc;--line:#e3e9f3;
 --fg:#0f172a;--mut:#64748b;--acc:#2563eb;--acc2:#0891b2;--math:#f8fafc;--hover:#f1f5fd;
 --shadow:0 8px 24px rgba(15,23,42,.07);--ring:rgba(37,99,235,.3)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
 font:14.5px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
 -webkit-font-smoothing:antialiased;transition:background .25s,color .25s}
a{color:var(--acc);text-decoration:none}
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
#list{overflow:auto;scrollbar-width:thin}
#list::-webkit-scrollbar{width:9px}
#list::-webkit-scrollbar-thumb{background:var(--line);border-radius:9px}
.grp{padding:6px 13px;background:var(--card-soft);border-bottom:1px solid var(--line);font-size:11.5px;
 color:var(--mut);letter-spacing:.3px;position:sticky;top:0}
.item{padding:10px 13px;border-bottom:1px solid var(--line);cursor:pointer;transition:.14s;position:relative}
.item:hover{background:var(--hover)}
.item.active{background:var(--hover)}
.item.active::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(var(--acc),var(--acc2))}
.nm{font-weight:650;font-size:13.5px}
.meta{color:var(--mut);font-size:11.5px;margin-top:1px}
section.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;margin-bottom:16px;box-shadow:var(--shadow)}
h2{font-size:14.5px;margin:0 0 13px;display:flex;align-items:center;gap:9px}
h2::before{content:"";width:3px;height:15px;border-radius:2px;background:linear-gradient(var(--acc),var(--acc2))}
h2 span{font-weight:400;color:var(--mut);font-size:12px}
.hero h1{font-size:19px;margin:0 0 3px}
.kv{display:grid;grid-template-columns:112px 1fr;gap:8px 14px;font-size:13.5px}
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
.metric b{display:block;font-size:15.5px;font-variant-numeric:tabular-nums}
.metric span{color:var(--mut);font-size:11.5px}
.chart{margin-top:12px;background:var(--math);border:1px solid var(--line);border-radius:13px;padding:10px 12px 6px}
.ev{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.tag{display:inline-block;background:var(--card-soft);border:1px solid var(--line);border-radius:8px;padding:3px 9px;font-size:12px;color:var(--mut)}
.empty{color:var(--mut);padding:6px 0;font-size:13px}
.docs{columns:2;column-gap:26px;font-size:12.5px}
.docs a{display:block;padding:2px 0;break-inside:avoid}
footer{padding:0 22px 46px;color:var(--mut);font-size:12px;max-width:1180px;line-height:1.75}
footer b{color:var(--fg)}
@media(max-width:960px){main{grid-template-columns:1fr}aside{position:static;max-height:60vh}.docs{columns:1}}
</style>
</head>
<body>
<header>
  <div class="htop">
    <div class="logo">Σ</div>
    <div>
      <h1>A股因子库目录 · 因子字典</h1>
      <div class="sub">格式与字段口径照老师因子库目录 · <b>多多益善收录（不走验证器）</b> · 分类按因子变化周期</div>
    </div>
    <div class="actions">
      <button class="btn" id="themeBtn">☀ 浅色</button>
      <a class="btn ghost" href="factor-db/data/dictionary.csv" download>数据字典 CSV</a>
      <a class="btn ghost" href="factor-db/data/dictionary.json" download>数据字典 JSON</a>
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
      <select id="fCycle"></select>
      <select id="fCat"></select>
      <select id="fSrc"></select>
    </div>
    <div id="list"></div>
  </aside>
  <div id="detail"><section class="card"><div class="empty">从左侧选择一个因子，查看定义、公式、计算表达式、因子分布与来源证据。</div></section></div>
</main>
<footer>
  <div id="docsCenter"></div>
  <div id="foot"></div>
</footer>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const FACTORS = D.factors, MATH = D.math || {}, DIST = D.dist || {}, LEGEND = D.calc_legend || {};
const esc = s => (s==null?'':String(s)).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const uniq = a => [...new Set(a.filter(Boolean))];
const fmt = v => { if(v==null||v===''||isNaN(v)) return '—'; const a=Math.abs(v);
  if(a===0) return '0'; if(a>=1e5||a<1e-3) return Number(v).toExponential(3);
  return a>=100 ? Number(v).toFixed(2) : Number(v).toFixed(4); };
const fidOf = f => f.factor_id.split(':')[1];
const CYCLE_ORDER = D.cycle_order || [];

function setTheme(mode){
  document.documentElement.setAttribute('data-theme', mode);
  document.getElementById('themeBtn').textContent = mode==='dark' ? '☀ 浅色' : '☾ 深色';
  try{ localStorage.setItem('factordict-theme', mode); }catch(e){}
}

function initCounts(){
  const st = D.stats;
  document.getElementById('counts').innerHTML =
    `<span class="kpi"><b>${st.total_factors}</b>个因子</span>` +
    `<span class="kpi"><b>${Object.keys(st.by_category).length}</b>个大类</span>` +
    (D.cycle_counts ? Object.entries(D.cycle_counts).map(([k,v])=>`<span class="kpi">${esc(k)} <b>${v}</b></span>`).join('') : '') +
    `<span class="kpi">显示 <b id="cnt">0</b> 个</span>`;
  const pool = D.dist_pool || {};
  document.getElementById('foot').innerHTML =
    `<br><b>收录口径</b>　本字典<b>多多益善</b>：只要文献/研报能给出<b>因子定义 + IC / IR 值</b>（同华泰多因子11 那种测试表），即可直接收录；<b>不走验证器</b>，因此页面上<b>不出现红/黄/绿三色</b>，也不用作入库门槛。` +
    `<br><b>分类</b>　列表按<b>因子变化周期</b>分组（源自主表的更新频率，未推断；源文未写更新周期的标"未标注"），同时保留老师式的「大类 / 子类」筛选。` +
    `<br><b>字段</b>　与老师因子库目录对齐：因子 ID（命名空间 <span class="mono">HM:</span>）· 名称 · 大类 / 子类 · 数据来源 · 频率 / 覆盖 · 样本起始 · 定义 · 公式 · 逻辑说明 · 应用 · 注意 · 来源证据。` +
    `<br><b>因子分布</b>　来自本地真实验证面板 ${esc(pool.source||'')}（${pool.stocks||0} 只 · ${esc(pool.date_start||'')} 至 ${esc(pool.date_end||'')}）；横轴裁到 P1–P99 便于显示，统计量为全量非空样本。` +
    `<br>生成时间 ${esc(D.generated_at)}。`;
  const docs = D.docs_center || {};
  const block = (title, arr) => arr && arr.length
    ? `<div style="margin-bottom:12px"><b style="font-size:13px">${esc(title)}</b><div class="docs">` +
      arr.map(([n,p])=>`<a href="${esc(p)}">${esc(n)}</a>`).join('') + `</div></div>` : '';
  const links = D.ext_links && D.ext_links.length
    ? `<div style="margin-bottom:12px"><b style="font-size:13px">相关站点</b><div class="docs">` +
      D.ext_links.map(([n,p])=>`<a href="${esc(p)}">${esc(n)}</a>`).join('') + `</div></div>` : '';
  document.getElementById('docsCenter').innerHTML =
    links + block('核心文档', docs.core) + block('每日扫描日报', docs.digests);
}

function initFilters(){
  const fill=(el,label,vals)=>{el.innerHTML=`<option value="">${label}（全部）</option>`+vals.map(v=>`<option>${esc(v)}</option>`).join('')};
  document.getElementById('fCycle').innerHTML = `<option value="">因子变化周期（全部）</option>` +
    CYCLE_ORDER.filter(c=>FACTORS.some(f=>f.cycle_bucket===c))
      .map(c=>`<option value="${esc(c)}">${esc(c)}（${FACTORS.filter(f=>f.cycle_bucket===c).length}）</option>`).join('');
  fill(document.getElementById('fCat'),'大类', uniq(FACTORS.map(f=>f.category)).sort());
  fill(document.getElementById('fSrc'),'来源', uniq(FACTORS.map(f=>f.src_type)).sort());
  ['q','fCycle','fCat','fSrc'].forEach(id=>{
    const el=document.getElementById(id);
    el.addEventListener(id==='q'?'input':'change', render);
  });
}

function matches(f){
  const q=document.getElementById('q').value.trim().toLowerCase();
  const cyc=document.getElementById('fCycle').value, cat=document.getElementById('fCat').value, src=document.getElementById('fSrc').value;
  if(cyc&&f.cycle_bucket!==cyc) return false;
  if(cat&&f.category!==cat) return false;
  if(src&&f.src_type!==src) return false;
  if(!q) return true;
  return [f.factor_id,f.name_cn,f.definition,f.formula_expr,f.calc_expr,f.category,f.subcategory,f.application,f.data_source]
    .some(x=>(x||'').toLowerCase().includes(q));
}

let selected=null;
function render(){
  const rows = FACTORS.filter(matches);
  const list=document.getElementById('list');
  if(!rows.length){list.innerHTML='<div class="empty" style="padding:16px">没有匹配的因子</div>';}
  else{
    const order = CYCLE_ORDER.concat(uniq(rows.map(f=>f.cycle_bucket)).filter(c=>!CYCLE_ORDER.includes(c)));
    const grouped = new Map();
    rows.forEach(f=>{ const k=f.cycle_bucket||'未标注'; if(!grouped.has(k)) grouped.set(k,[]); grouped.get(k).push(f); });
    let html='';
    order.filter(k=>grouped.has(k)).forEach(k=>{
      html += `<div class="grp">${esc(k)} · ${grouped.get(k).length} 个</div>`;
      grouped.get(k).sort((a,b)=>(a.category||'').localeCompare(b.category||'')||(a.factor_id).localeCompare(b.factor_id))
        .forEach(f=>{ html += `<div class="item${selected===f.factor_id?' active':''}" data-id="${esc(f.factor_id)}">
          <div class="nm">${esc(f.name_cn||f.factor_id)}</div>
          <div class="meta">${esc(f.factor_id)} · ${esc(f.category||'未分类')}${f.subcategory?' / '+esc(f.subcategory):''} · ${esc(f.src_type||'')}</div></div>`; });
    });
    list.innerHTML = html;
    list.querySelectorAll('.item').forEach(el=>el.onclick=()=>{selected=el.dataset.id; render(); show(selected);});
    if(!selected || !rows.some(f=>f.factor_id===selected)){
      selected=rows[0].factor_id; show(selected);
      list.querySelector('.item')?.classList.add('active');
    }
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
    <div class="empty" style="padding:6px 0">未产出：该因子没有落地真实因子值，故无分布可画（不影响入字典）。</div></section>`;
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
    ['大类 / 子类',esc(f.category)+' / '+esc(f.subcategory)],
    ['因子变化周期',`<span class="tag">${esc(f.cycle_bucket||'未标注')}</span> <span class="tag">${esc(f.cycle||'')}</span>`],
    ['更新/调仓频率',esc(f.frequency_raw)||esc(f.frequency)||'—'],
    ['数据来源',esc(f.data_source)],['覆盖 / 样本起始',esc(f.coverage)+' · '+(esc(f.history_start)||'—')],
    ['优先级',esc(f.priority||'—')],['来源类型',esc(f.src_type||'—')]];
  const ev = [['IC',m.ic],['ICIR',m.icir],['t 值',m.t],['年化净收益',m.net_annualized],
    ['rank_ic_10d',m.rank_ic_10d],['t_stat',m.t_stat],['dd/vol',m.dd_vol_ratio]].filter(([,v])=>v!=null&&v!=='');
  const math = MATH[fidOf(f)];
  const fsec = `<section class="card"><h2>公式<span>LaTeX · MathJax 显示样式</span></h2>
    ${math ? `<div class="formula">${math}</div>` : `<div class="nomath">无闭式公式：${esc(f.formula_note||'模型/流程型因子，方法见定义与计算逻辑。')}</div>`}
    ${f.formula_impl?`<div class="impl"><b>实现表达式</b><span class="mono">${esc(f.formula_impl)}</span></div>`:''}
    ${f.calc_expr?`<div class="calcexpr">
      <div class="ce-head"><span>计算表达式 · 函数式口径（可直接交给 agent 重算）</span>
        <button class="copybtn" data-copy="${encodeURIComponent(fidOf(f)+' = '+f.calc_expr)}">复制</button></div>
      <pre class="code">${esc(fidOf(f)+' = '+f.calc_expr)}</pre></div>`:''}
    ${Object.keys(LEGEND).length?`<details class="legend"><summary>记号说明（变量 / 函数 / 说明）</summary>
      ${Object.entries(LEGEND).map(([k,v])=>`<div class="row"><b>${esc(k)}</b>${esc(v)}</div>`).join('')}</details>`:''}</section>`;
  document.getElementById('detail').innerHTML = `
  <section class="card hero">
    <h1>${esc(f.name_cn||f.factor_id)}</h1>
    <div class="sub">${esc(f.factor_id)} · ${esc(f.category||'未分类')}${f.subcategory?' / '+esc(f.subcategory):''} · 变化周期 <b>${esc(f.cycle_bucket||'未标注')}</b></div>
    <div class="ev">${(f.trust_evidence||[]).map(e=>`<span class="tag">${esc(e)}</span>`).join('')}
      ${(f.source_refs||[]).slice(0,4).map(r=>`<span class="tag">${esc(r)}</span>`).join('')}</div>
  </section>
  ${f.definition?`<section class="card"><h2>定义</h2><div>${esc(f.definition)}</div></section>`:''}
  ${fsec}
  ${distSection(f)}
  ${f.logic_notes?`<section class="card"><h2>逻辑与口径说明<span>点时可用性 / ICIR 口径</span></h2><div>${esc(f.logic_notes)}</div></section>`:''}
  <section class="card"><h2>字段信息<span>对齐老师因子库目录</span></h2><dl class="kv">${kv.map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl></section>
  ${ev.length||m.evidence?`<section class="card"><h2>来源证据<span>原文披露 / 本库实测</span></h2>
    ${ev.length?`<div class="metrics">${ev.map(([k,v])=>`<div class="metric"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join('')}</div>`:''}
    ${m.icir_basis?`<div class="sub" style="margin-top:8px;color:var(--mut)">ICIR 口径：${esc(m.icir_basis)}</div>`:''}
    ${m.evidence?`<div class="sub" style="margin-top:6px;color:var(--mut)">${esc(m.evidence)}</div>`:''}</section>`:''}
  ${f.application?`<section class="card"><h2>应用场景</h2><div>${esc(f.application)}</div></section>`:''}
  ${f.cautions?`<section class="card"><h2>注意事项<span>A 股实施</span></h2><div>${esc(f.cautions)}</div></section>`:''}
  ${(f.source_refs||[]).length?`<section class="card"><h2>来源</h2><div class="ev">${f.source_refs.map(r=>`<span class="tag">${esc(r)}</span>`).join('')}</div></section>`:''}
  ${f.next_step?`<section class="card"><h2>下一步</h2><div>${esc(f.next_step)}</div></section>`:''}`;
  document.getElementById('detail').querySelectorAll('.copybtn').forEach(b=>b.onclick=()=>{
    const t=decodeURIComponent(b.dataset.copy||'');
    if(navigator.clipboard) navigator.clipboard.writeText(t);
    b.textContent='已复制'; setTimeout(()=>{b.textContent='复制';},1200);
  });
}

document.getElementById('themeBtn').onclick=()=>setTheme(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark');
let saved=null; try{ saved=localStorage.getItem('factordict-theme'); }catch(e){}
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
    math, bad = render_math_batch(pairs)

    snap["math"] = math
    snap["dist"] = dist.get("factors", {})
    snap["dist_pool"] = dist.get("pool", {})
    snap["cycle_order"] = ["快变（日频）", "中变（月频）", "慢变（季频）", "慢变（年度）", "事件驱动", "未标注"]
    snap["cycle_counts"] = {c: sum(1 for f in snap["factors"] if f.get("cycle_bucket") == c)
                            for c in snap["cycle_order"] if any(f.get("cycle_bucket") == c for f in snap["factors"])}
    # 文档中心由 prepare_pages_bundle.py 注入
    snap.setdefault("docs_center", {"core": [], "digests": []})
    snap.setdefault("ext_links", [])
    html = HTML.replace("__DATA__", json.dumps(snap, ensure_ascii=False))
    (SITE / "index.html").write_text(html, encoding="utf-8")
    print(json.dumps({
        "page": str(SITE / "index.html"), "kb": round((SITE / "index.html").stat().st_size / 1024),
        "factors": len(snap["factors"]), "公式 SVG": len(math), "渲染失败": bad,
        "周期分布": snap["cycle_counts"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
