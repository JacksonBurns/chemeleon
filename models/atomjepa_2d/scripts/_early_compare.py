#!/usr/bin/env python3
"""Early progress check: patchb_full cells so far vs joint_full (quality dir)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from summarize_benchmarks import LOWER_BETTER, collect
import numpy as np

A = collect(Path(sys.argv[1] if len(sys.argv) > 1
                else "output/sweep_patchb_full") / "per_seed", "eval")
B = collect(Path(sys.argv[2] if len(sys.argv) > 2
                else "output/sweep_joint_full") / "per_seed", "eval")
n = 0
wins = 0
for b in sorted(set(A) & set(B)):
    sa = [r["metrics"].get("main_value") for r in A[b]]
    sb = [r["metrics"].get("main_value") for r in B[b]]
    sa = [float(v) for v in sa if v is not None and np.isfinite(v)]
    sb = [float(v) for v in sb if v is not None and np.isfinite(v)]
    if not sa or not sb:
        continue
    mm = A[b][0]["metrics"].get("main_metric", "?")
    sgn = -1.0 if mm.strip().lower() in LOWER_BETTER else 1.0
    ma, mb = np.mean(sa), np.mean(sb)
    d = sgn * (ma - mb)
    n += 1
    wins += d > 0
    print(f"{b:45s} {mm:22s} patchb={ma:.4f} ego={mb:.4f} dq={d:+.4f} {'P' if d>0 else 'E'}")
print(f"\nearly tally: patchb wins {wins}/{n}")
