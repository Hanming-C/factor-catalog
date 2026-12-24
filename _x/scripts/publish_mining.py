#!/usr/bin/env python3
"""把本地 scripts/mining 同步到发布仓库 Hanming-C/factor-catalog/mining（幂等）。

挖掘代码是 factor-catalog 这个项目的一部分：本地改完跑一次这个脚本即可，
没有变化就不提交（不产生空 commit）。

用法
    python3 scripts/publish_mining.py            # 同步并推送
    python3 scripts/publish_mining.py --dry-run  # 只看差异
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WORK = Path(__file__).resolve().parents[1]
SRC = WORK / "scripts" / "mining"
REPO = "git@github.com:Hanming-C/factor-catalog.git"
ENV = {"GIT_SSH_COMMAND": "ssh -o BatchMode=yes"}
KEEP = ("*.py", "README.md")


def run(args, cwd=None, check=True):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       env={**__import__("os").environ, **ENV})
    if check and p.returncode != 0:
        raise RuntimeError((p.stdout or "") + (p.stderr or ""))
    return p


def main():
    ap = argparse.ArgumentParser(description="同步 mining 到 factor-catalog")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not SRC.is_dir():
        sys.exit(f"找不到 {SRC}")
    tmp = Path(tempfile.mkdtemp()) / "cat"
    run(["git", "clone", "-q", "--depth", "1", REPO, str(tmp)])
    dst = tmp / "mining"
    dst.mkdir(exist_ok=True)
    copied = []
    for pat in KEEP:
        for f in SRC.glob(pat):
            if f.name.startswith("__pycache__"):
                continue
            shutil.copy2(f, dst / f.name)
            copied.append(f.name)
    run(["git", "add", "-A"], cwd=tmp)
    st = run(["git", "status", "--porcelain"], cwd=tmp).stdout.strip()
    if not st:
        print(json.dumps({"结果": "无变化", "文件": len(copied)}, ensure_ascii=False))
        shutil.rmtree(tmp.parent, ignore_errors=True)
        return
    if args.dry_run:
        print(json.dumps({"结果": "dry-run（有差异，未推送）", "差异": st.splitlines()[:10]}, ensure_ascii=False, indent=1))
        shutil.rmtree(tmp.parent, ignore_errors=True)
        return
    run(["git", "-c", "user.name=Hanming-C", "-c", "user.email=hanmingcui@users.noreply.github.com",
         "commit", "-q", "-m", "mining: 同步本地流水线代码"], cwd=tmp)
    run(["git", "push", "-q", "origin", "main"], cwd=tmp)
    sha = run(["git", "rev-parse", "--short", "HEAD"], cwd=tmp).stdout.strip()
    print(json.dumps({"结果": "已推送", "提交": sha, "文件数": len(copied)}, ensure_ascii=False))
    shutil.rmtree(tmp.parent, ignore_errors=True)


if __name__ == "__main__":
    main()
