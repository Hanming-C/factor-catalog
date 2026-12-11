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
SITE_DIRS = {"site/factor-db": "factor-db", "site/src": "src"}
# 一并入包的生成脚本（GitHub 上备份源码，桌面丢了也能重建两版页面）
SRC_SCRIPTS = ("build_factor_db_snapshot.py", "build_factor_db_site.py",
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
            print(f"  ! 缺少站点目录：{src_rel}（先跑 scripts/build_factor_db_snapshot.py && build_factor_db_site.py）")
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

    # ---- index.html：把内嵌文档清单指向带目录的路径 ----
    html = (QR / "site" / "因子目录.html").read_text(encoding="utf-8")
    m = re.search(r'(<script id="data" type="application/json">)(.*?)(</script>)', html, re.S)
    if m is None:
        raise SystemExit("因子目录.html 里找不到 <script id=\"data\">，模板结构变了")
    data = json.loads(m.group(2))
    data["core_docs"] = CORE
    digest_dir = QR / "digests"
    names = sorted(f.name for f in digest_dir.iterdir()
                   if f.is_file() and f.name != ".DS_Store") if digest_dir.is_dir() else []
    data["digest_docs"] = ([[n, f"digests/{n}"] for n in names if n.endswith(".md")] +
                           [[n, f"digests/{n}"] for n in names if n.endswith(".pdf")])
    # 顶部"相关站点"：保留原有外链，补上自有因子库目录（信任分级版）
    data["ext_links"] = [l for l in (data.get("ext_links") or []) if "factor-db" not in l[1]] + \
        [["因子库目录 · 信任分级 S/A/B/C/D（自有因子 63）", "factor-db/index.html"]]
    html = html[:m.start(2)] + json.dumps(data, ensure_ascii=False) + html[m.end(2):]
    html = html.replace('<div class="counts" id="counts"></div>',
        '<div style="display:inline-block;background:#dcfce7;color:#166534;border:1px solid #86efac;'
        'border-radius:4px;padding:2px 8px;font-size:11.5px;margin-bottom:8px">'
        '发布版本 build-4 · 目录结构 + 因子库目录 · 2026-12-10</div>\n<div class="counts" id="counts"></div>', 1)
    (PUB / "index.html").write_text(html, encoding="utf-8")
    (PUB / ".nojekyll").write_text("", encoding="utf-8")

    # ---- 自检：清单里的每个路径都必须存在 ----
    missing = [p for _, p in data["core_docs"] + data["digest_docs"] if not (PUB / p).exists()]
    out = {
        "bundle": str(PUB),
        "files": len(copied) + 2,
        "core_docs": len(data["core_docs"]),
        "digest_docs": len(data["digest_docs"]),
        "kb": round(sum(f.stat().st_size for f in PUB.rglob("*") if f.is_file()) / 1024),
        "missing_paths": missing,
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if missing:
        raise SystemExit("清单里有路径在发布目录中不存在，请检查上面的 missing_paths")


if __name__ == "__main__":
    main()
