#!/usr/bin/env python3
"""生成「因子字典」单页（自有 A股中低频因子库目录）—— 深色数据平台版式。

设计要点：
- 顶栏：logo + 标题/副题 + 右侧一行统计（不再用一排 KPI 芯片）；
- 左侧栏：搜索 + **分组筛选芯片**（因子变化周期 / 大类 / 来源，各带计数）+ 计数行 + **卡片式列表**（名称 / 因子ID / 小芯片）；
- 右侧详情：标题行 + 属性卡网格（4 列）+ 「信任分级」徽标行 + 极简分区（小竖条 + 标题，无重卡片）
  + 公式框（数学公式 / 实现表达式 / 计算表达式 三行带左侧标签）+ 因子分布（平滑面积图 + 一行统计）；
- 底部状态条：左边生成信息，右边数据字典下载 + 相关站点。

规范：多多益善收录、不走验证器（**无红/黄/绿**）、分类按因子变化周期、每个因子给出可点来源链接。
输入 site/factor-db/data/{factors.json,distributions.json}；输出 site/factor-db/index.html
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
        math[fid] = re.sub(r'\sstyle="vertical-align:[^"]*"', "", svg, count=1).replace("<svg ", '<svg class="math" ', 1)
    return math, bad


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>因子字典 · 自有 A股中低频因子库</title>
<style>
:root{--bg:#0a1220;--panel:#0c1728;--card:#101b2f;--card2:#132036;--line:#1e2b47;--line2:#26365a;
 --fg:#e7edf9;--mut:#8b9cb8;--acc:#3b82f6;--acc2:#22d3ee;--chip:#16233d;--hover:#152741;
 --ring:rgba(59,130,246,.28);--shadow:0 8px 26px rgba(0,0,0,.35)}
html[data-theme="light"]{--bg:#f4f7fc;--panel:#fff;--card:#fff;--card2:#f8fafc;--line:#e2e8f2;--line2:#d7e0ee;
 --fg:#0f172a;--mut:#64748b;--acc:#2563eb;--acc2:#0891b2;--chip:#f1f5fd;--hover:#eef4ff;
 --ring:rgba(37,99,235,.22);--shadow:0 6px 20px rgba(15,23,42,.06)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
 font:13.5px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
 -webkit-font-smoothing:antialiased}
a{color:var(--acc);text-decoration:none}
/* ---------- 顶栏 ---------- */
header{display:flex;align-items:center;gap:13px;padding:13px 20px;border-bottom:1px solid var(--line);
 background:var(--panel);position:sticky;top:0;z-index:20;flex-wrap:wrap}
.logo{width:36px;height:36px;border-radius:11px;display:grid;place-items:center;color:#fff;font-weight:800;font-size:17px;
 background:linear-gradient(140deg,var(--acc),#7c3aed)}
.htitle{font-size:19px;font-weight:700;letter-spacing:.2px;line-height:1.25}
.hsub{color:var(--mut);font-size:12px;margin-top:1px}
.hstats{margin-left:auto;color:var(--mut);font-size:12.2px;text-align:right;line-height:1.7}
.hstats b{color:var(--fg);font-weight:600}
.hbtns{display:flex;gap:8px;align-items:center;margin-left:14px}
/* ---------- 布局 ---------- */
main{display:grid;grid-template-columns:348px 1fr;gap:18px;padding:16px 20px 30px;align-items:start;max-width:1640px}
aside{background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden;
 position:sticky;top:74px;max-height:calc(100vh - 96px);display:flex;flex-direction:column}
.filters{padding:13px 13px 11px;border-bottom:1px solid var(--line);flex:0 0 auto;max-height:46vh;overflow:auto}
.filters::-webkit-scrollbar{width:8px}.filters::-webkit-scrollbar-thumb{background:var(--line2);border-radius:8px}
.searchwrap{position:relative;margin-bottom:12px}
.searchwrap>svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);opacity:.45}
input.search{width:100%;padding:9px 11px 9px 33px;border:1px solid var(--line);border-radius:9px;font:inherit;font-size:13px;
 background:var(--card);color:var(--fg)}
input.search:focus{outline:none;border-color:var(--acc);box-shadow:0 0 0 3px var(--ring)}
.grp{margin-bottom:12px}
.glabel{font-size:12px;color:var(--mut);margin:0 0 7px}
.chips{display:flex;flex-wrap:wrap;gap:7px}
.chip{border:1px solid var(--line);background:var(--chip);color:var(--fg);border-radius:999px;padding:4.5px 11px;
 font-size:12.4px;cursor:pointer;transition:.14s;white-space:nowrap}
.chip.more{color:var(--mut);border-style:dashed}
.chip:hover{border-color:var(--acc)}
.chip.on{background:var(--acc);border-color:var(--acc);color:#fff}
.chip i{font-style:normal;opacity:.75;margin-left:4px}
.countline{padding:7px 13px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);
 font-size:12px;color:var(--mut);background:var(--card2);flex:0 0 auto}
#list{flex:1 1 auto;min-height:150px;overflow:auto;padding:4px 0 8px}
#list::-webkit-scrollbar{width:9px}#list::-webkit-scrollbar-thumb{background:var(--line2);border-radius:9px}
.grphead{padding:8px 13px 4px;font-size:11.5px;color:var(--mut);letter-spacing:.3px}
.item{display:flex;gap:9px;align-items:flex-start;border:1px solid var(--line);border-radius:10px;
 margin:6px 9px;padding:8px 10px;background:var(--card);cursor:pointer;transition:.15s}
.item:hover{border-color:var(--line2);background:var(--hover)}
.item.on{border-color:var(--acc);box-shadow:0 0 0 2px var(--ring)}
.item .itxt{flex:1;min-width:0}
.item .nm{font-size:13.2px;font-weight:650;line-height:1.35;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.item .meta2{color:var(--mut);font-size:11.2px;margin-top:3px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.item .meta2 .fid{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.item .meta2 .dot{opacity:.45;margin:0 5px}
.mini{border:1px solid var(--line);border-radius:6px;padding:1.5px 7px;font-size:10.8px;color:var(--mut);
 background:var(--card2);white-space:nowrap;flex:0 0 auto;margin-top:2px}
.mini.new{color:var(--acc);border-color:var(--acc);background:rgba(59,130,246,.14);font-weight:650}
/* ---------- 详情 ---------- */
.dhead{display:flex;align-items:flex-start;gap:14px;flex-wrap:wrap}
.dhead h1{font-size:22px;margin:0;letter-spacing:.2px}
.dsub{color:var(--mut);font-size:12.5px;margin-top:3px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.dbtns{margin-left:auto;display:flex;gap:8px}
.btn{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:9px;padding:6px 12px;
 font:inherit;font-size:12.5px;cursor:pointer;transition:.15s;white-space:nowrap;text-decoration:none;display:inline-block}
.btn:hover{border-color:var(--acc)}
.btn.primary{background:var(--acc);border-color:var(--acc);color:#fff}
.props{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:16px 0 4px}
.prop{background:var(--card);border:1px solid var(--line);border-radius:11px;padding:9px 12px}
.prop .k{font-size:11.5px;color:var(--mut);margin-bottom:4px}
.prop .v{font-size:13.3px;font-weight:600;word-break:break-word}
.sec{margin-top:24px}
.sec>h3{font-size:14px;margin:0 0 9px;display:flex;align-items:center;gap:8px;font-weight:650;letter-spacing:.2px}
.sec>h3::before{content:"";width:3px;height:14px;border-radius:2px;background:var(--acc)}
.sec>h3 .hint{font-weight:400;color:var(--mut);font-size:11.8px}
.txt{font-size:13.5px;color:var(--fg);line-height:1.75}
.tierline{display:flex;gap:12px;align-items:flex-start}
.tierbadge{flex:0 0 auto;min-height:38px;border-radius:10px;border:1px solid var(--acc);background:rgba(59,130,246,.12);
 color:var(--acc);display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:13px;
 padding:6px 12px;white-space:nowrap;line-height:1.2}
.tierhead{font-weight:650;font-size:13.5px}
.tiersub{color:var(--mut);font-size:12.5px;margin-top:4px}
.fbox{border:1px solid var(--line);border-radius:12px;background:var(--card);overflow:hidden}
.frow{display:grid;grid-template-columns:168px 1fr;gap:14px;padding:12px 16px;align-items:center;border-bottom:1px solid var(--line)}
.frow:last-child{border-bottom:0}
.frow .k{font-size:12px;color:var(--mut)}
.frow .v{min-width:0}
.formula{display:flex;justify-content:center;align-items:center;padding:4px 0;overflow-x:auto}
.formula svg.math{font-size:20px;max-width:100%;height:auto}
.mono,code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.mono{font-size:12.3px;background:var(--card2);border:1px solid var(--line);padding:2px 7px;border-radius:6px;display:inline-block}
pre.code{margin:0;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.4px;line-height:1.7;
 white-space:pre-wrap;word-break:break-word;color:var(--fg)}
.copybtn{border:1px solid var(--line);background:var(--card2);color:var(--mut);border-radius:7px;padding:2px 9px;
 font:inherit;font-size:11.5px;cursor:pointer}
.copybtn:hover{border-color:var(--acc);color:var(--fg)}
.legend{margin-top:10px;font-size:12px;color:var(--mut)}
.legend summary{cursor:pointer;color:var(--acc)}
.legend .row{margin-top:6px;line-height:1.7}
.legend b{color:var(--fg);font-weight:600;margin-right:6px}
.chartbox{border:1px solid var(--line);border-radius:12px;background:var(--card);padding:12px 14px 8px}
.stats{display:flex;gap:20px;flex-wrap:wrap;margin-top:10px;padding-top:10px;border-top:1px solid var(--line);
 font-size:12.3px;color:var(--mut)}
.stats b{color:var(--fg);font-weight:650;font-variant-numeric:tabular-nums}
.tag{display:inline-block;background:var(--card2);border:1px solid var(--line);border-radius:7px;
 padding:2px 8px;font-size:11.8px;color:var(--mut);margin:0 4px 4px 0}
.empty{color:var(--mut);font-size:13px;padding:4px 0}
.linklist{display:flex;flex-direction:column;gap:8px}
.linklist a{display:flex;align-items:center;gap:10px;border:1px solid var(--line);border-radius:10px;
 padding:9px 12px;background:var(--card);color:var(--fg);transition:.15s}
.linklist a:hover{border-color:var(--acc);background:var(--hover)}
.linklist a b{font-size:11.5px;color:var(--acc);border:1px solid var(--line);border-radius:6px;padding:1px 7px;
 background:var(--card2);flex:0 0 auto;font-weight:600}
.linklist a span{font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.linklist a i{font-style:normal;color:var(--mut);font-size:11.5px;margin-left:auto;flex:0 0 auto}
.linklist .miss{display:flex;align-items:center;gap:10px;border:1px dashed var(--line);border-radius:10px;
 padding:8px 12px;color:var(--mut);font-size:12.5px}
.linklist .miss b{font-size:11.5px;border:1px dashed var(--line);border-radius:6px;padding:1px 7px;font-weight:600}
/* ---------- 底栏 ---------- */
footer{margin:0 20px;border-top:1px solid var(--line);padding:12px 0 40px;color:var(--mut);font-size:12px;max-width:1320px}
.fbar{display:flex;gap:14px;flex-wrap:wrap;align-items:center}
.fbar .right{margin-left:auto;display:flex;gap:12px;flex-wrap:wrap}
.docs{margin-top:12px;columns:3;column-gap:26px;font-size:12.2px}
.docs a{display:block;padding:2px 0;break-inside:avoid;color:var(--mut)}
.docs a:hover{color:var(--acc)}
.docs b{display:block;color:var(--fg);font-size:12.5px;margin:8px 0 3px}
.notes{margin-top:14px;line-height:1.8}
.notes b{color:var(--fg)}
@media(max-width:1080px){.props{grid-template-columns:repeat(2,minmax(0,1fr))}.docs{columns:1}}
@media(max-width:900px){main{grid-template-columns:1fr}aside{position:static;max-height:64vh}
 #list{display:grid;grid-template-columns:repeat(auto-fill,minmax(288px,1fr));gap:0;padding:8px 8px 10px}
 #list .item{margin:0}
 #list .grphead{grid-column:1/-1;padding:8px 5px 4px}
 .frow{grid-template-columns:1fr;gap:6px}.hstats{text-align:left;margin-left:0}}
</style>
</head>
<body>
<header>
  <div class="logo">Σ</div>
  <div>
    <div class="htitle">因子字典</div>
    <div class="hsub">自有 A股中低频因子 · 多多益善收录（有定义 + IC/IR 即收录）· 按因子变化周期分类</div>
  </div>
  <div class="hstats" id="hstats"></div>
  <div class="hbtns">
    <button class="btn" id="themeBtn">☀ 浅色</button>
  </div>
</header>
<main>
  <aside>
    <div class="filters">
      <div class="searchwrap">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
        <input class="search" id="q" placeholder="搜索因子：名称 / 定义 / 公式 / 计算表达式…">
      </div>
      <div id="filters"></div>
    </div>
    <div class="countline" id="countline"></div>
    <div id="list"></div>
  </aside>
  <div id="detail"></div>
</main>
<footer>
  <div class="fbar" id="fbar"></div>
  <div class="docs" id="docsCenter"></div>
  <div class="notes" id="foot"></div>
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
const host = u => { try { return new URL(u).host.replace(/^www\./,''); } catch(e) { return ''; } };
const CYCLE_ORDER = D.cycle_order || [];
const state = {cycle:'', cat:'', src:'', new:''};

function setTheme(mode){
  document.documentElement.setAttribute('data-theme', mode);
  document.getElementById('themeBtn').textContent = mode==='dark' ? '☀ 浅色' : '☾ 深色';
  try{ localStorage.setItem('factordict-theme', mode); }catch(e){}
}

const RECENT='近 7 天新增', WEEK='本周扫描新增';
function shanghaiDay(now=Date.now()){
  return new Date(now+8*3600000).toISOString().slice(0,10);
}
let today=shanghaiDay();
function weekStart(day){
  const date=new Date(day+'T00:00:00Z');
  date.setUTCDate(date.getUTCDate()-(date.getUTCDay()+6)%7);
  return date.toISOString().slice(0,10);
}
let monday=weekStart(today);
function inPeriod(f,period){
  if(period===WEEK) return ['高校论文','券商研报'].includes(f.src_type) && !!f.added_at && f.added_at>=monday && f.added_at<=today;
  return !!f.is_new;
}
function initHeader(){
  const st = D.stats, c = D.cycle_counts || {};
  const SHORT = {'快变（日频）':'日频','中变（月频）':'月频','慢变（季频）':'季频','慢变（年度）':'年度','事件驱动':'事件','未标注':'未标注'};
  document.getElementById('hstats').innerHTML =
    `共 <b>${st.total_factors}</b> 个因子　·　${Object.keys(st.by_category).length} 个大类　·　变化周期：` +
    Object.entries(c).map(([k,v])=>`${esc(SHORT[k]||k)} <b>${v}</b>`).join(' · ') +
    `　·　<b style="color:var(--acc);white-space:nowrap" title="快照生成日与入库日相差不超过 7 天，包含第 7 天">${RECENT} ${FACTORS.filter(f=>inPeriod(f,RECENT)).length}</b>` +
    `　·　<b style="color:var(--acc);white-space:nowrap" title="北京时间 ${monday} 至 ${today} 入库的高校论文和券商研报因子，已包含在同期新增中，不重复相加">${WEEK} ${FACTORS.filter(f=>inPeriod(f,WEEK)).length}</b>`;
  const pool = D.dist_pool || {};
  document.getElementById('fbar').innerHTML =
    `<span>静态快照 · 生成于 ${esc(D.generated_at)} · 因子分布来自本地真实面板（${pool.stocks||0} 只 · ${esc(pool.date_start||'')} 至 ${esc(pool.date_end||'')}）</span>` +
    `<span class="right">
       <a href="factor-db/data/dictionary.csv" download>下载数据字典 (CSV)</a>
       <a href="factor-db/data/dictionary.json" download>下载数据字典 (JSON)</a>
       <a href="factor-db/data/factors.json" download>全字段快照 (JSON)</a></span>`;
  const docs = D.docs_center || {};
  const blk = (t, arr) => arr && arr.length ? `<b>${esc(t)}</b>` + arr.map(([n,p])=>`<a href="${esc(p)}">${esc(n)}</a>`).join('') : '';
  document.getElementById('docsCenter').innerHTML =
    (D.ext_links && D.ext_links.length ? `<b>相关站点</b>` + D.ext_links.map(([n,p])=>`<a href="${esc(p)}">${esc(n)}</a>`).join('') : '') +
    blk('核心文档', docs.core) + blk('每日扫描日报', docs.digests);
  document.getElementById('foot').innerHTML =
    `<b>收录口径</b>　本字典<b>多多益善</b>：文献/研报只要给出<b>因子定义 + IC / IR 值</b>即可直接收录，<b>不走验证器</b>，故页面上不出现红/黄/绿三色。` +
    `<br><b>分类</b>　按<b>因子变化周期</b>分组（源自主表更新频率，不推断；原文未写的标"未标注"），同时保留「大类 / 子类」维度。` +
    `<br><b>字段</b>　因子 ID（<span class="mono">HM:</span> 命名空间）· 名称 · 大类/子类 · 数据来源 · 频率/覆盖 · 样本起始 · 定义 · 公式 · 逻辑说明 · 应用 · 注意 · 来源与原文链接。` +
    `<br><b>来源</b>　每个因子的「来源与原文」区给出可点链接：原文外链（arXiv / SSRN / 研报页）· 原始文献编号对应的存档原文 PDF · 文献库存档 PDF；自有复现因子没有外部原文，会如实标注。`;
}

const LIMIT = 8;          // 每个筛选组默认先展示这么多，其余折叠
const expanded = {};      // 各组的展开状态
function initFilters(){
  const cnt = fn => FACTORS.filter(fn).length;

  const groups = [
    ['因子变化周期', 'cycle', CYCLE_ORDER.filter(c=>FACTORS.some(f=>f.cycle_bucket===c))],
    ['大类', 'cat', uniq(FACTORS.map(f=>f.category)).sort()],
    ['因子集', 'set', uniq(FACTORS.map(f=>f.factor_set)).sort()],
    ['来源', 'src', uniq(FACTORS.map(f=>f.src_type)).sort()],
  ];
  groups.unshift(['入库时间', 'new', [RECENT,WEEK]]);
  const valOf = {cycle:f=>f.cycle_bucket, cat:f=>f.category, set:f=>f.factor_set, src:f=>f.src_type};
  let html = '';
  groups.forEach(([label, key, vals])=>{
    const open = expanded[key] || vals.length <= LIMIT;
    let shown = open ? vals : vals.slice(0, LIMIT);
    if(!open && state[key] && vals.includes(state[key]) && !shown.includes(state[key])) shown = shown.concat([state[key]]);
    html += `<div class="grp"><div class="glabel">${esc(label)}</div><div class="chips">` +
      `<span class="chip${state[key]===''?' on':''}" data-k="${key}|">全部<i>${FACTORS.length}</i></span>` +
      shown.map(v=>`<span class="chip${state[key]===v?' on':''}" data-k="${key}|${esc(v)}">${esc(v)}<i>${cnt(f=>key==='new'?inPeriod(f,v):valOf[key](f)===v)}</i></span>`).join('') +
      (vals.length > LIMIT ? (open ? `<span class="chip more" data-fold="${key}|0">收起 ▴</span>`
                                   : `<span class="chip more" data-fold="${key}|1">更多 ${vals.length-LIMIT} ▾</span>`) : '') +
      `</div></div>`;
  });
  document.getElementById('filters').innerHTML = html;
  document.querySelectorAll('#filters .chip').forEach(el=>el.onclick=()=>{
    if(el.dataset.fold){ const [k,v] = el.dataset.fold.split('|'); expanded[k] = (v==='1'); initFilters(); return; }
    const [k,v] = el.dataset.k.split('|');
    state[k] = (state[k]===v) ? '' : v;
    initFilters(); render();
  });
}

function matches(f){
  const q = document.getElementById('q').value.trim().toLowerCase();
  if(state.cycle && f.cycle_bucket!==state.cycle) return false;
  if(state.cat && f.category!==state.cat) return false;
  if(state.set && f.factor_set!==state.set) return false;
  if(state.src && f.src_type!==state.src) return false;
  if(state.new && !inPeriod(f,state.new)) return false;
  if(!q) return true;
  return [f.factor_id,f.name_cn,f.definition,f.formula_expr,f.calc_expr,f.category,f.subcategory,f.factor_set,
          f.application,f.data_source,f.market,f.evidence_status,f.repro_status,f.coverage,f.link_status,
          (f.source_refs||[]).join(' '),(f.source_links||[]).map(l=>l.url+' '+l.label).join(' ')]
    .some(x=>(x||'').toLowerCase().includes(q));
}

let selected=null;
function render(){
  const rows = FACTORS.filter(matches);
  const list = document.getElementById('list');
  const grouped = new Map();
  rows.forEach(f=>{ const k=f.cycle_bucket||'未标注'; if(!grouped.has(k)) grouped.set(k,[]); grouped.get(k).push(f); });
  let html='';
  CYCLE_ORDER.concat(uniq(rows.map(f=>f.cycle_bucket)).filter(c=>!CYCLE_ORDER.includes(c)))
    .filter(k=>grouped.has(k)).forEach(k=>{
      html += `<div class="grphead">${esc(k)} · ${grouped.get(k).length}</div>`;
      grouped.get(k).sort((a,b)=>(a.category||'').localeCompare(b.category||'')||a.factor_id.localeCompare(b.factor_id))
        .forEach(f=>{
          html += `<div class="item${selected===f.factor_id?' on':''}" data-id="${esc(f.factor_id)}">
            <div class="itxt">
              <div class="nm">${esc(f.name_cn||f.factor_id)}</div>
              <div class="meta2"><span class="fid">${esc(f.factor_id)}</span><span class="dot">·</span>${esc([f.category,f.subcategory].filter(Boolean).join(' / ')||'未分类')}${f.src_type?`<span class="dot">·</span>${esc(f.src_type)}`:''}</div>
            </div>
            ${f.is_new?`<span class="mini new">新增</span>`:''}
            <span class="mini">${esc(f.cycle||'未标注')}</span></div>`;
        });
    });
  list.innerHTML = html || '<div class="empty" style="padding:14px">没有匹配的因子</div>';
  list.querySelectorAll('.item').forEach(el=>el.onclick=()=>{selected=el.dataset.id; render(); show(selected);});
  document.getElementById('countline').innerHTML = `显示 <b style="color:var(--fg)">${rows.length}</b> / ${FACTORS.length} 个因子`;
  if(!rows.length){ document.getElementById('detail').innerHTML='<div class="empty">没有匹配的因子</div>'; return; }
  if(!selected || !rows.some(f=>f.factor_id===selected)){
    selected = rows[0].factor_id; show(selected);
    list.querySelector('.item')?.classList.add('on');
  }
}

function densitySvg(d){
  const W=720,H=210,PL=16,PR=16,PT=18,PB=30;
  const bins=d.hist, edges=d.edges, iw=W-PL-PR, ih=H-PT-PB, bw=iw/bins.length;
  // 三点滑动平均 → 平滑密度曲线
  const sm = bins.map((c,i)=>{ const a=bins[i-1]??c, b=bins[i+1]??c; return (a+2*c+b)/4; });
  const smax = Math.max(...sm, 1);
  const pts = sm.map((c,i)=>[PL+i*bw+bw/2, PT+ih-ih*(c/smax)]);
  const line = pts.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+' '+p[1].toFixed(1)).join(' ');
  const area = `M${PL} ${PT+ih} ` + pts.map(p=>`L${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ') + ` L${W-PR} ${PT+ih} Z`;
  const grid=[0.25,0.5,0.75,1].map(g=>{const y=PT+ih-ih*g;
    return `<line x1="${PL}" y1="${y.toFixed(1)}" x2="${W-PR}" y2="${y.toFixed(1)}" stroke="currentColor" opacity="0.08"/>`;}).join('');
  const lo=edges[0], hi=edges[edges.length-1];
  const ticks=[0,0.25,0.5,0.75,1].map(t=>{const x=PL+t*iw, v=lo+(hi-lo)*t;
    return `<text x="${x.toFixed(1)}" y="${H-10}" font-size="10" fill="currentColor" opacity="0.55"
      text-anchor="${t===0?'start':t===1?'end':'middle'}">${fmt(v)}</text>`;}).join('');
  let med='';
  if(d.median>=lo && d.median<=hi){ const mx=PL+iw*(d.median-lo)/(hi-lo);
    med = `<line x1="${mx.toFixed(1)}" y1="${PT}" x2="${mx.toFixed(1)}" y2="${PT+ih}" stroke="currentColor"
      opacity="0.45" stroke-dasharray="4 3"/>`; }
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="因子分布">
    <defs><linearGradient id="dg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#3b82f6" stop-opacity="0.55"/><stop offset="100%" stop-color="#22d3ee" stop-opacity="0.06"/>
    </linearGradient></defs>${grid}
    <path d="${area}" fill="url(#dg)"/>
    <path d="${line}" fill="none" stroke="#60a5fa" stroke-width="1.6"/>
    <line x1="${PL}" y1="${PT+ih}" x2="${W-PR}" y2="${PT+ih}" stroke="currentColor" opacity="0.25"/>${ticks}${med}</svg>`;
}

function show(id){
  const f = FACTORS.find(x=>x.factor_id===id); if(!f) return;
  const m = f.metrics||{};
  const math = MATH[fidOf(f)];
  const props = [
    ['大类', f.category], ['子类', f.subcategory], ['因子集', f.factor_set||'—'],
    ['数据来源', f.data_source], ['数据频率（变化周期）', `${f.cycle||'未标注'}${f.frequency_raw?`　·　${f.frequency_raw}`:''}`],
    ['覆盖范围', f.coverage], ['股票池 / 样本', f.market||'—'],
    ['历史起始', `${f.history_start||'—'}${f.history_basis?`　·　${f.history_basis}`:''}`],
    ['优先级', f.priority||'—'], ['来源类型', f.src_type||'—'],
  ];
  const d = DIST[fidOf(f)];
  const evTags = (f.source_refs||[]);
  const srclinks = (f.source_links||[]);
  document.getElementById('detail').innerHTML = `
  <div class="dhead">
    <div>
      <h1>${esc(f.name_cn||f.factor_id)}</h1>
      <div class="dsub">${esc(f.factor_id)}${f.is_new?`　·　<span style="color:var(--acc);font-weight:600">近 7 天新增入库</span>`:''}${f.added_at?`　·　入库于 ${esc(f.added_at)}`:''}</div>
    </div>
    <div class="dbtns">
      ${srclinks.filter(l=>l.kind==='原文'&&l.url).slice(0,1).map(l=>`<a class="btn primary" href="${esc(l.url)}" target="_blank" rel="noopener">查看原文 ↗</a>`).join('')}
      <button class="btn" id="dlMeta">导出元数据 CSV</button>
      ${f.calc_expr?`<button class="btn" id="copyExpr">复制计算表达式</button>`:''}
    </div>
  </div>
  <div class="props">${props.map(([k,v])=>`<div class="prop"><div class="k">${esc(k)}</div><div class="v">${esc(v)||'—'}</div></div>`).join('')}</div>

  <div class="sec"><h3>信任分级<span class="hint">凭什么可信</span></h3>
    <div class="tierline">
      <div class="tierbadge">未评级</div>
      <div>
        <div class="tierhead">${esc(f.trust_tier||'未评级')}　·　多多益善收录（未走验证器）</div>
        <div class="tiersub">本字典按"多多益善"收录：文献/研报给出因子定义与 IC / IR 值即可入库，<b>不以验证器结果作为入库门槛</b>；可信度评级留给下游按需进行。</div>
        <div class="tiersub">证据状态：${f.evidence_status?esc(f.evidence_status):'未标注'}${f.repro_status?`　·　复现状态：${esc(f.repro_status)}`:''}${f.link_status?`　·　链接：${esc(f.link_status)}`:''}</div>
        <div class="tiersub">来源：${f.src_type?esc(f.src_type):'—'}${evTags.length?'　·　'+evTags.slice(0,3).map(esc).join('　·　'):''}</div>
      </div>
    </div>
  </div>

  ${f.definition?`<div class="sec"><h3>因子定义</h3><div class="txt">${esc(f.definition)}</div></div>`:''}
  ${f.logic_notes?`<div class="sec"><h3>计算逻辑<span class="hint">点时可用性 / 口径</span></h3><div class="txt">${esc(f.logic_notes)}</div></div>`:''}

  <div class="sec"><h3>因子公式<span class="hint">数学式 · 实现表达式 · 计算表达式</span></h3>
    <div class="fbox">
      <div class="frow"><div class="k">数学公式（LaTeX）</div>
        <div class="v">${math ? `<div class="formula">${math}</div>` : `<span class="empty">无闭式公式：${esc(f.formula_note||'模型/流程型因子，方法见计算逻辑')}</span>`}</div></div>
      ${f.formula_impl?`<div class="frow"><div class="k">实现表达式</div><div class="v"><span class="mono">${esc(f.formula_impl)}</span></div></div>`:''}
      ${f.calc_expr?`<div class="frow"><div class="k">计算表达式（函数式）</div>
        <div class="v"><pre class="code">${esc(fidOf(f)+' = '+f.calc_expr)}</pre></div></div>`:''}
      ${f.formula_note&&math?`<div class="frow"><div class="k">说明</div><div class="v">${esc(f.formula_note)}</div></div>`:''}
    </div>
    ${Object.keys(LEGEND).length?`<details class="legend"><summary>记号说明（变量 / 函数 / 说明）</summary>
      ${Object.entries(LEGEND).map(([k,v])=>`<div class="row"><b>${esc(k)}</b>${esc(v)}</div>`).join('')}</details>`:''}
  </div>

  <div class="sec"><h3>因子分布<span class="hint">${d?`真实面板 · ${esc(d.date_start)} 至 ${esc(d.date_end)}`:'未产出'}</span></h3>
    ${d ? `<div class="chartbox">${densitySvg(d)}
      <div class="stats">
        <span>共 <b>${Number(d.n).toLocaleString()}</b> 样本</span>
        <span>均值 <b>${fmt(d.mean)}</b></span><span>标准差 <b>${fmt(d.std)}</b></span>
        <span>最小 <b>${fmt(d.min)}</b></span><span>P25 <b>${fmt(d.p25)}</b></span>
        <span>中位数 <b>${fmt(d.median)}</b></span><span>P75 <b>${fmt(d.p75)}</b></span><span>最大 <b>${fmt(d.max)}</b></span>
      </div></div>` : `<div class="empty">该因子尚未落地真实因子值，暂无分布（不影响入字典）。</div>`}
  </div>

  ${f.application?`<div class="sec"><h3>应用场景</h3><div class="txt">${esc(f.application)}</div></div>`:''}
  ${f.cautions?`<div class="sec"><h3>A股实施注意事项</h3><div class="txt">${esc(f.cautions)}</div></div>`:''}
  ${(evTags.length||Object.keys(m).length||srclinks.length)?`<div class="sec"><h3>来源与原文<span class="hint">点击直达</span></h3>
    ${srclinks.length?`<div class="linklist">${
        srclinks.map(l=>l.url
          ? `<a href="${esc(l.url)}" target="_blank" rel="noopener"><b>${esc(l.kind)}</b><span>${esc(l.label)}</span><i>${esc(host(l.url))} ↗</i></a>`
          : `<div class="miss"><b>${esc(l.kind)}</b><span>${esc(l.label)}</span></div>`).join('')}</div>`
      :(f.src_type==='自有复现（真实A股）'
         ? `<div class="empty"><b>自有复现因子</b>——本库用真实 A 股面板（2020–2026）实测产出，<b>没有外部原文</b>；构造口径见上方「因子公式 / 计算逻辑」。</div>`
         : `<div class="empty">暂无原文链接（来源：${esc(evTags.join(' · ')||'—')}）</div>`)}
    <div class="txt" style="margin-top:10px">${(m.icir||m.ic)?`ICIR ${esc(m.icir||'—')}　IC ${esc(m.ic||'—')}${m.icir_basis?`　（ICIR 口径：${esc(m.icir_basis)}）`:''}<br>`:''}${m.evidence?esc(m.evidence):''}</div>
    ${evTags.length?`<div style="margin-top:8px">${evTags.map(r=>`<span class="tag">${esc(r)}</span>`).join('')}</div>`:''}
  </div>`:''}
  ${f.next_step?`<div class="sec"><h3>下一步</h3><div class="txt">${esc(f.next_step)}</div></div>`:''}`;

  document.getElementById('copyExpr').onclick = () => {
    const t = `${fidOf(f)} = ${f.calc_expr}`;
    if(navigator.clipboard) navigator.clipboard.writeText(t);
    const b=document.getElementById('copyExpr'); b.textContent='已复制'; setTimeout(()=>{b.textContent='复制计算表达式';},1200);
  };
  document.getElementById('dlMeta').onclick = () => {
    const d2 = (D.dictionary||[]).find(x=>x.factor_id===f.factor_id) || {};
    const NL=String.fromCharCode(10), Q=String.fromCharCode(34);
    const cols=Object.keys(d2);
    const cell=v=>{const s=(v==null?'':String(v)); return (s.indexOf(NL)>=0||s.indexOf(',')>=0||s.indexOf(Q)>=0) ? Q+s.split(Q).join(Q+Q)+Q : s;};
    const csv = cols.join(',')+NL+cols.map(c=>cell(d2[c])).join(',')+NL;
    const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
    a.download = `${fidOf(f)}_metadata.csv`; a.click();
  };
}

document.getElementById('themeBtn').onclick=()=>setTheme(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark');
document.getElementById('q').addEventListener('input', render);
let saved=null; try{ saved=localStorage.getItem('factordict-theme'); }catch(e){}
if(saved) setTheme(saved);
function refreshWeek(){
  const now=shanghaiDay();
  if(now===today) return;
  today=now; monday=weekStart(today);
  initHeader(); initFilters(); render();
}
initHeader(); initFilters(); render();
setInterval(refreshWeek,60000);
document.addEventListener('visibilitychange',refreshWeek);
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
    snap.setdefault("docs_center", {"core": [], "digests": []})
    snap.setdefault("ext_links", [])
    html = HTML.replace("__DATA__", json.dumps(snap, ensure_ascii=False))
    (SITE / "index.html").write_text(html, encoding="utf-8")
    print(json.dumps({"page": str(SITE / "index.html"), "kb": round((SITE / "index.html").stat().st_size / 1024),
                      "factors": len(snap["factors"]), "公式 SVG": len(math), "渲染失败": bad}, ensure_ascii=False))


if __name__ == "__main__":
    main()
