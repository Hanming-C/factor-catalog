#!/usr/bin/env python3
"""路径与外部依赖的解析（默认值可被环境变量覆盖，便于在别人的机器上跑）。

环境变量
    MINING_WORK        本仓库根（默认：本文件上两级）
    QUANT_RESEARCH     因子字典/主表/站点所在的目录（默认 ~/Desktop/quant_research）
    FACTOR_OPS_SRC     算子引擎源码目录（默认 ~/Desktop/factor-ops/src）
    FACTOR_LIT         来源库目录（默认 ~/Desktop/factor-lit）
"""
from __future__ import annotations

import os
from pathlib import Path

WORK = Path(os.environ.get("MINING_WORK") or Path(__file__).resolve().parents[2])
DATA = WORK / "data" / "mining"
PDF = DATA / "pdf"

QUANT = Path(os.environ.get("QUANT_RESEARCH") or (Path.home() / "Desktop" / "quant_research"))
FACTORS_JSON = QUANT / "site/factor-db/data/factors.json"
DICT_CSV = QUANT / "factor-library/因子字典.csv"
CAND_CSV = QUANT / "factor-library/因子字典_候选.csv"
ADD_SCRIPT = WORK / "scripts" / "add_dict_factors.py"

ENGINE_SRC = Path(os.environ.get("FACTOR_OPS_SRC") or (Path.home() / "Desktop" / "factor-ops" / "src"))
LIT_DIR = Path(os.environ.get("FACTOR_LIT") or (Path.home() / "Desktop" / "factor-lit"))
