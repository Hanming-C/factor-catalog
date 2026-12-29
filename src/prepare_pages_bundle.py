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
from pathlib import Path

QR = Path(os.path.expanduser("~/Desktop/quant_research"))
PUB = Path(os.path.expanduser("~/Desktop/factor-catalog"))

# 站点"核心文档"导航：(显示名, 发布路径)
CORE = [
    ("因子库 CSV", "factor-library/核心因子清单.csv"),
    ("因子库 Excel", "factor-library/核心因子清单.xlsx"),
    ("因子字典 PDF", "factor-library/因子字典.pdf"),
    ("因子字典 CSV", "factor-library/因子字典.csv"),
    ("因子分类映射 CSV", "factor-library/因子字典_分类映射.csv"),
    ("中低频频率审计 CSV", "factor-library/因子字典_频率审计.csv"),
    ("因子来源地图 MD", "docs/因子来源地图.md"),
    ("因子来源地图 PDF", "docs/因子来源地图.pdf"),
    ("Skill 正文：高校论文发现", "skills/university-paper-discovery_SKILL.md"),
    ("Skill 正文：券商因子方向", "skills/securities-factor-direction_SKILL.md"),
    ("Skill 正文：文献筛选与可信度加权", "skills/因子文献筛选与可信度加权_独立skill.md"),
    ("Skill 使用说明 PDF（高校论文）", "skills/高校论文发现Skill_使用说明.pdf"),
    ("Skill 使用说明 PDF（券商方向）", "skills/证券公司因子方向Skill_使用说明.pdf"),
    ("使用说明 README", "README.md"),
]

# 直接整目录复制的部分（源目录 → 发布目录，同名）
DIRS = ("digests", "skills", "factor-library", "docs", "agents")
# 站点源码里需要打进发布包的子目录：本地下级目录 → 发布路径
# 只把数据目录打进 /factor-db/data/（页面本身现在发布为仓库根 index.html）
SITE_DIRS = {"site/factor-db/data": "factor-db/data", "site/src": "src"}
# 一并入包的生成脚本（GitHub 上备份源码，桌面丢了也能重建页面）
SRC_SCRIPTS = ("build_factor_db_snapshot.py", "build_factor_dict_page.py",
               "build_factor_distributions.py", "qa_formula_overview.py",
               "prepare_pages_bundle.py", "factor_taxonomy.py", "README.md")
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
            if not f.is_file() or f.name == ".DS_Store":
                continue
            # 日报只发 PDF（用户 2026-12-24 口径：digests 不留 md；md 只是渲染 PDF 的中间件）
            if d == "digests" and f.suffix.lower() == ".md":
                continue   # 日报只发 PDF，md 是渲染中间件
            shutil.copy2(f, dst_dir / f.name)
            copied.append(f"{d}/{f.name}")

        # 子目录整棵带上（例如 agents/examples/）
        for sub in sorted(p for p in src_dir.iterdir() if p.is_dir()):
            if sub.name.startswith((".", "_")) or sub.name == "__pycache__":
                continue   # _archive 这类历史目录不发（保持仓库精简）
            shutil.copytree(sub, dst_dir / sub.name, dirs_exist_ok=True)
            for f in sorted((dst_dir / sub.name).rglob("*")):
                if f.is_file():
                    copied.append(str(f.relative_to(PUB)))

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
        "digests": [[n, f"digests/{n}"] for n in names if n.endswith(".pdf")],
    }
    # 相关站点：条目数/PDF 数从来源库的 literature.json 实时读取，避免写死后过期
    lit_candidates = [Path(os.path.expanduser("~/Desktop/factor-lit/data/literature.json")),
                      Path(os.path.expanduser("~/Desktop/factor-lit/literature.json"))]
    lit_path = next((p for p in lit_candidates if p.exists()), lit_candidates[-1])
    lit_n = lit_pdf = 0
    try:
        lit_entries = json.loads(lit_path.read_text(encoding="utf-8")).get("entries", [])
        lit_n = len(lit_entries)
        lit_pdf = sum(1 for e in lit_entries if e.get("file_published"))
    except Exception:
        pass
    # 算子字典页：源在 quant_research/site/operators/（factor-ops 的 tools/operator_dictionary.py 生成）。
    # 必须打进发布包，否则 rsync --delete 会把线上已有的 /operators/ 删掉（2026-12-25 就是这么丢的）。
    operator_page = QR / "site" / "operators" / "index.html"
    if operator_page.is_file():
        (PUB / "operators").mkdir(parents=True, exist_ok=True)
        shutil.copy2(operator_page, PUB / "operators" / "index.html")
        copied.append("operators/index.html")
    else:
        print(f"  ! 缺少算子字典页：{operator_page}（先跑 factor-ops 的 tools/operator_dictionary.py）")
    data["ext_links"] = [
        [f"A股因子来源库（{lit_n} 条来源 · {lit_pdf} 份原文）", "https://hanming-c.github.io/factor-lit/"],
        ["算子字典（算子的定义、公式、源码与测试）", "operators/index.html"],
    ]
    html = html[:m.start(2)] + json.dumps(data, ensure_ascii=False) + html[m.end(2):]
    # 页头也放一个入口：footer 列表之外再给一个显眼按钮
    if operator_page.is_file() and "operators/index.html" not in html.split("</head>")[0]:
        if '<button class="btn" id="themeBtn">' in html:
            html = html.replace('<button class="btn" id="themeBtn">',
                '<a class="btn" href="operators/index.html" style="text-decoration:none;white-space:nowrap">算子字典 ↗</a>'
                '<button class="btn" id="themeBtn">', 1)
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

    # ---- 自检：清单里的每个路径都必须存在 ----
    missing = [p for _, p in data["docs_center"]["core"] + data["docs_center"]["digests"] if not (PUB / p).exists()]
    if operator_page.is_file() and not (PUB / "operators" / "index.html").is_file():
        print("  ! 算子字典页没有进发布包：rsync --delete 会删掉线上已有的 /operators/")
    if not operator_page.is_file():
        print("  ! 本次发布包不含 /operators/：线上算子字典链接会 404")
    out = {
        "bundle": str(PUB),
        "files": len(copied) + 2,
        "core_docs": len(data["docs_center"]["core"]),
        "digest_docs": len(data["docs_center"]["digests"]),
        "kb": round(sum(f.stat().st_size for f in PUB.rglob("*") if f.is_file()) / 1024),
        "missing_paths": missing,
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if missing:
        raise SystemExit("清单里有路径在发布目录中不存在，请检查上面的 missing_paths")


if __name__ == "__main__":
    main()
