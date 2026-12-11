// 构建期把 LaTeX 渲成 SVG（MathJax v3 + liteAdaptor，node 直跑，无浏览器）
// 用法: node tex2svg.cjs <in.json> <out.json>
//   in.json  : [{"id":"MOM_12_1","latex":"..."}] 或 {"MOM_12_1":"...", ...}
//   out.json : {"MOM_12_1":"<svg …>", ...}  （失败为 {"error": "..."}）
const fs = require('fs');
const {mathjax} = require('mathjax-full/js/mathjax.js');
const {TeX} = require('mathjax-full/js/input/tex.js');
const {SVG} = require('mathjax-full/js/output/svg.js');
const {liteAdaptor} = require('mathjax-full/js/adaptors/liteAdaptor.js');
const {RegisterHTMLHandler} = require('mathjax-full/js/handlers/html.js');
const {AllPackages} = require('mathjax-full/js/input/tex/AllPackages.js');

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const tex = new TeX({packages: AllPackages});
const svg = new SVG({fontCache: 'none'});           // 路径内联，不用 <use>，避免多张 SVG 的 id 冲突
const doc = mathjax.document('', {InputJax: tex, OutputJax: svg});

const raw = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const items = Array.isArray(raw) ? raw : Object.entries(raw).map(([id, latex]) => ({id, latex}));

const out = {};
for (const it of items) {
  try {
    const node = doc.convert(it.latex, {display: true, em: 16, ex: 8, containerWidth: 1200});
    let html = adaptor.outerHTML(node);
    const i = html.indexOf('<svg');
    if (i < 0) throw new Error('未产出 svg');
    out[it.id] = html.slice(i, html.indexOf('</svg>') + 6);
  } catch (e) {
    out[it.id] = {error: String(e.message || e)};
  }
}
fs.writeFileSync(process.argv[3], JSON.stringify(out));
console.log(JSON.stringify({渲染: items.length, 失败: Object.values(out).filter(v => v.error).length}));
