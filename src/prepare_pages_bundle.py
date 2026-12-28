#!/usr/bin/env python3
"""Build the GitHub Pages bundle for factor-catalog **with a directory structure**.

Layout produced in ~/Desktop/factor-catalog (== what gets pushed to the repo):

    index.html          # GitHub Pages entry (must stay at the repo root)
    .nojekyll
    README.md
    digests/            # 每日扫描日报（md + 同名 pdf）
    skills/             # skill 正文 + 使用说明 pdf
    factor-library/     # 因子库主表 / 因子字典 / 验证与分类
    docs/               # 工作说明、规范、模板、报告

Why structured (was flat before): the earlier flat bundle existed only because GitHub's
*web upload* flattens dragged folders. Publishing now goes through git (SSH push), which
keeps folders — so real folders are safe and the repo stays readable. index.html must stay
at the root for Pages; every other file lives in a folder and the embedded doc lists are
rewritten with their folder prefixes (the page's JS encodes each path segment itself).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# 「因子 → AgentMatrix 标准格式」对照视图由 factor-ops 的渲染器生成（缺工具就跳过，不阻断发布）
VIEW_TOOL = Path(os.path.expanduser("~/Desktop/factor-ops/tools/render_agentmatrix_view.py"))
VIEW_BUNDLES = Path(os.path.expanduser("~/Desktop/factor-ops/build/agentmatrix_bundles"))

QR = Path(os.path.expanduser("~/Desktop/quant_research"))
PUB = Path(os.path.expanduser("~/Desktop/factor-catalog"))

# 站点"核心文档"导航：(显示名, 发布路径)
CORE = [
    ("因子库 CSV", "factor-library/A股中低频因子库.csv"),
    ("因子库 Excel", "factor-library/A股中低频因子库.xlsx"),
    ("因子字典 PDF", "factor-library/因子字典.pdf"),
    ("因子字典 CSV", "factor-library/因子字典.csv"),
    ("验证汇总 MD", "factor-library/validation_summary.md"),
    ("验证汇总 CSV", "factor-library/validation_summary.csv"),
    ("因子分类表 CSV", "factor-library/factor_library_classification.csv"),
    ("MOM_12_1 公式说明 PDF", "factor-library/MOM_12_1_公式与验证说明.pdf"),
    ("三色方案 A/B 对照 PDF", "docs/因子库三色方案AB对照.pdf"),
    ("Skill 正文：高校论文发现", "skills/university-paper-discovery_SKILL.md"),
    ("Skill 正文：券商因子方向", "skills/securities-factor-direction_SKILL.md"),
    ("Skill 正文：文献筛选与可信度加权", "skills/因子文献筛选与可信度加权_独立skill.md"),
    ("Skill 使用说明 PDF（高校论文）", "skills/高校论文发现Skill_使用说明.pdf"),
    ("Skill 使用说明 PDF（券商方向）", "skills/证券公司因子方向Skill_使用说明.pdf"),
    ("使用说明 README", "README.md"),
]

# 直接整目录复制的部分（源目录 → 发布目录，同名）
DIRS = ("digests", "skills", "factor-library", "docs")
# 站点源码里需要打进发布包的子目录：本地下级目录 → 发布路径
# 只把数据目录打进 /factor-db/data/（页面本身现在发布为仓库根 index.html）
SITE_DIRS = {"site/factor-db/data": "factor-db/data", "site/src": "src"}
# 一并入包的生成脚本（GitHub 上备份源码，桌面丢了也能重建页面）
SRC_SCRIPTS = ("build_factor_db_snapshot.py", "build_factor_dict_page.py",
               "build_factor_distributions.py", "qa_formula_overview.py",
               "prepare_pages_bundle.py")
# 发布的目录（保留在仓库根的文件）
ROOT_FILES = ("README.md",)


def main() -> None:
    if PUB.exists():
        shutil.rmtree(PUB)
    PUB.mkdir(parents=True)

    copied: list[str] = []
    for name in ROOT_FILES:
        src = QR / name
        if src.exists():
            shutil.copy2(src, PUB / name)
            copied.append(name)

    for d in DIRS:
        src_dir = QR / d
        if not src_dir.is_dir():
            print(f"  ! 缺少目录：{d}")
            continue
        dst_dir = PUB / d
        dst_dir.mkdir(parents=True, exist_ok=True)
        for f in sorted(src_dir.iterdir()):
            if f.is_file() and f.name != ".DS_Store":
                shutil.copy2(f, dst_dir / f.name)
                copied.append(f"{d}/{f.name}")

    for src_rel, dst_rel in SITE_DIRS.items():
        src_dir = QR / src_rel
        if not src_dir.is_dir():
            print(f"  ! 缺少站点目录：{src_rel}（先跑 scripts/build_factor_db_snapshot.py && build_factor_dict_page.py）")
            continue
        dst_dir = PUB / dst_rel
        shutil.copytree(src_dir, dst_dir, dirs_exist_ok=True)
        for f in sorted(dst_dir.rglob("*")):
            if f.is_file():
                copied.append(str(f.relative_to(PUB)))

    # 构建期公式渲染器（node + mathjax-full，见 src/README.md 的依赖说明）
    tex2svg = Path(__file__).resolve().parent.parent / "tools" / "mathjax" / "tex2svg.cjs"
    if tex2svg.is_file():
        (PUB / "src").mkdir(parents=True, exist_ok=True)
        shutil.copy2(tex2svg, PUB / "src" / "tex2svg.cjs")
        copied.append("src/tex2svg.cjs")

    scripts_dir = Path(__file__).resolve().parent
    for name in SRC_SCRIPTS:
        s = scripts_dir / name
        if s.is_file():
            (PUB / "src").mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, PUB / "src" / name)
            copied.append(f"src/{name}")
        else:
            print(f"  ! 缺少生成脚本：{name}")

    # ---- 仓库根 index.html = 「A股因子库目录 · 因子字典」单页（原两页已合并）----
    html = (QR / "site" / "factor-db" / "index.html").read_text(encoding="utf-8")
    m = re.search(r'(<script id="data" type="application/json">)(.*?)(</script>)', html, re.S)
    if m is None:
        raise SystemExit("因子目录.html 里找不到 <script id=\"data\">，模板结构变了")
    data = json.loads(m.group(2))
    digest_dir = QR / "digests"
    names = sorted(f.name for f in digest_dir.iterdir()
                   if f.is_file() and f.name != ".DS_Store") if digest_dir.is_dir() else []
    # 文档中心与相关站点（注入到单页的 JSON 里，由页面 footer 渲染）
    data["docs_center"] = {
        "core": CORE,
        "digests": ([[n, f"digests/{n}"] for n in names if n.endswith(".md")] +
                    [[n, f"digests/{n}"] for n in names if n.endswith(".pdf")]),
    }
    data["ext_links"] = [
        ["因子 → AgentMatrix 标准格式对照（原先写法 → 标准三文件）", "agentmatrix/"],
        ["因子文献库（69 篇 · 61 份 PDF）", "https://hanming-c.github.io/factor-lit/"],
        ["算子字典（算子的定义、公式、源码与测试）", "operators/index.html"],
    ]
    html = html[:m.start(2)] + json.dumps(data, ensure_ascii=False) + html[m.end(2):]
    operator_page = QR / 'site' / 'operators' / 'index.html'
    if operator_page.is_file():
        (PUB / 'operators').mkdir(parents=True, exist_ok=True)
        shutil.copy2(operator_page, PUB / 'operators' / 'index.html')
        copied.append('operators/index.html')
        if 'href="operators/index.html"' not in html:
            html = html.replace('<button class="btn" id="themeBtn">', '<a class="btn" href="operators/index.html" style="text-decoration:none;white-space:nowrap">算子字典 ↗</a><button class="btn" id="themeBtn">', 1)
    (PUB / "index.html").write_text(html, encoding="utf-8")
    (PUB / ".nojekyll").write_text("", encoding="utf-8")

    # ---- /factor-db/ 保留为跳转页（旧链接不 404），数据文件仍在 /factor-db/data/ ----
    (PUB / "factor-db").mkdir(parents=True, exist_ok=True)
    (PUB / "factor-db" / "index.html").write_text(
        """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>已合并到 A股因子库目录 · 因子字典</title>
<meta http-equiv="refresh" content="0; url=../index.html">
<link rel="canonical" href="../index.html">
<style>body{font:14px/1.7 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;padding:40px;color:#334155}
a{color:#2563eb}</style></head><body>
<p><b>本页已合并。</b>「因子目录站」与「因子库目录页」现合为一页：
<a href="../index.html">A股因子库目录 · 因子字典</a>。</p>
<p>数据文件位置不变：<a href="data/dictionary.csv">data/dictionary.csv</a> ·
<a href="data/dictionary.json">data/dictionary.json</a> ·
<a href="data/factors.json">data/factors.json</a></p>
</body></html>""", encoding="utf-8")

    # ---- /agentmatrix/ ：编译结果对照视图（左：原式 · 中：编译器做了什么 · 右：对方读到的产物）----
    view_page = PUB / "agentmatrix" / "index.html"
    if VIEW_TOOL.is_file() and (QR / "site" / "factor-db" / "data" / "dictionary.csv").is_file():
        view_page.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            [sys.executable, str(VIEW_TOOL),
             "--dictionary", str(QR / "site" / "factor-db" / "data" / "dictionary.csv"),
             "--bundles", str(VIEW_BUNDLES),
             "--out", str(view_page), "--back-url", "../index.html"],
            capture_output=True, text=True,
        )
        if proc.returncode == 0:
            copied.append("agentmatrix/index.html")
        else:
            print("  ! 对照视图生成失败：", (proc.stderr or "").strip()[:200])
    else:
        print("  ! 跳过对照视图：找不到渲染器或字典（先跑 factor-ops 的 sync + render）")

    # ---- 自检：清单里的每个路径都必须存在 ----
    missing = [p for _, p in data["docs_center"]["core"] + data["docs_center"]["digests"] if not (PUB / p).exists()]
    out = {
        "bundle": str(PUB),
        "files": len(copied) + 2,
        "core_docs": len(data["docs_center"]["core"]),
        "digest_docs": len(data["docs_center"]["digests"]),
        "kb": round(sum(f.stat().st_size for f in PUB.rglob("*") if f.is_file()) / 1024),
        "missing_paths": missing,
        "agentmatrix_view": view_page.exists(),
    }
    if not view_page.exists():
        print("  ! 提示：本次发布包不含 /agentmatrix/ 对照页")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if missing:
        raise SystemExit("清单里有路径在发布目录中不存在，请检查上面的 missing_paths")


if __name__ == "__main__":
    main()
