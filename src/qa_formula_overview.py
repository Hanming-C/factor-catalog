#!/usr/bin/env python3
"""QA：把所有公式渲成一张总览页（构建期 MathJax），用于整体目检排版是否规范。"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

QR = Path.home() / "Desktop/quant_research/site/factor-db"
AMR = Path.home() / "Desktop/agentmatrix-research"
NODE = shutil.which("node") or "/Users/hanmingcui/.hermes/tools/node-26.12.1-darwin-arm64/bin/node"
TEX2SVG = AMR / "tools" / "mathjax" / "tex2svg.cjs"

formulas = json.loads((QR / "data/formulas.json").read_text(encoding="utf-8"))
pairs = {k: v["latex"] for k, v in formulas.items() if not k.startswith("_") and v.get("latex")}
tmp = Path(tempfile.mkdtemp())
(tmp / "in.json").write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
subprocess.run([NODE, str(TEX2SVG), str(tmp / "in.json"), str(tmp / "out.json")], check=True,
               cwd=str(TEX2SVG.parent), capture_output=True)
svgs = json.loads((tmp / "out.json").read_text(encoding="utf-8"))

rows = []
for fid, latex in pairs.items():
    svg = svgs.get(fid, "")
    impl = formulas[fid].get("impl", "")
    rows.append(f"""<div class="row"><div class="id">{fid}</div>
  <div class="math">{svg}</div><div class="impl">{impl}</div></div>""")

html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{background:#0b1220;color:#e9eefb;font:13px/1.5 -apple-system,"PingFang SC",sans-serif;margin:0;padding:16px}
h1{font-size:16px;margin:0 0 10px}
.row{display:grid;grid-template-columns:210px 1fr;gap:10px 18px;align-items:center;
 border-bottom:1px solid #233252;padding:9px 4px}
.id{color:#93a4c3;font-family:ui-monospace,Menlo,monospace;font-size:12px}
.impl{grid-column:2;color:#93a4c3;font-size:12px}
.math svg{font-size:20px;max-width:100%;height:auto}
</style></head><body><h1>公式总览（__N__ 条 · MathJax 显示样式）</h1>__ROWS__</body></html>""".replace("__N__", str(len(rows))).replace("__ROWS__", "".join(rows))

out = Path("/tmp/formula_overview.html")
out.write_text(html, encoding="utf-8")
print(json.dumps({"页面": str(out), "公式数": len(rows), "kb": round(out.stat().st_size/1024)}, ensure_ascii=False))
