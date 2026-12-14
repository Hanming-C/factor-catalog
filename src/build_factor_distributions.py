#!/usr/bin/env python3
"""从本地真实因子值（沪深300 验证面板）算每个因子的分布统计与直方图，供站点"因子分布"面板使用。

输入：~/Desktop/agentmatrix-research/data/factor_lab/factor_values/*.parquet
      （长表 date, code, factor_name, value）
输出：~/Desktop/quant_research/site/factor-db/data/distributions.json
      {"pool": {...}, "factors": {因子ID: {n, mean, std, min, p1, p25, median, p75, p99, max,
                                        hist: [40 个计数], edges: [41 个边界]}}}

只取**基础口径因子**（排除 `|window=` 参数扰动变体），并如实记下池子与时间范围。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

VALUES_DIR = Path(os.path.expanduser("~/Desktop/agentmatrix-research/data/factor_lab/factor_values"))
OUT = Path(os.path.expanduser("~/Desktop/quant_research/site/factor-db/data/distributions.json"))
BINS = 40

FILES = ("ashare_csi300_factor_values.parquet", "ashare_csi300_digest_20261209.parquet")


def main() -> None:
    frames = []
    for name in FILES:
        p = VALUES_DIR / name
        if not p.exists():
            print(f"  ! 缺少 {name}")
            continue
        frames.append(pd.read_parquet(p, columns=["date", "code", "factor_name", "value"]))
    if not frames:
        raise SystemExit("没有可读的因子值文件")
    df = pd.concat(frames, ignore_index=True)
    df = df[~df["factor_name"].str.contains(r"\|window=", regex=True)]        # 排除参数扰动变体
    df = df[np.isfinite(df["value"].astype(float))]                            # 去 NaN / inf

    pool = {
        "source": "本地验证面板 ashare_csi300（新浪财经/akshare 日行情）",
        "stocks": int(df["code"].nunique()),
        "date_start": str(df["date"].min().date()),
        "date_end": str(df["date"].max().date()),
        "rows": int(len(df)),
        "note": "统计量与直方图均基于该池真实因子值；横轴裁到 P1–P99 便于显示（统计量为全量）。",
    }
    out = {"pool": pool, "factors": {}}
    for fid, g in df.groupby("factor_name", sort=True):
        v = g["value"].astype(float).to_numpy()
        p1, p99 = np.percentile(v, [1, 99])
        lo, hi = (p1, p99) if p1 < p99 else (v.min(), v.max())
        hist, edges = np.histogram(v, bins=BINS, range=(lo, hi))
        out["factors"][str(fid)] = {
            "n": int(v.size),
            "mean": float(v.mean()), "std": float(v.std(ddof=1)),
            "min": float(v.min()), "p1": float(p1), "p25": float(np.percentile(v, 25)),
            "median": float(np.median(v)), "p75": float(np.percentile(v, 75)),
            "p99": float(p99), "max": float(v.max()),
            "hist": [int(x) for x in hist], "edges": [float(x) for x in edges],
            "date_start": str(g["date"].min().date()), "date_end": str(g["date"].max().date()),
        }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"池子": pool, "有分布的因子数": len(out["factors"]),
                      "因子": sorted(out["factors"])}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
