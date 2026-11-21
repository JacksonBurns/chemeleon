#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Compare a tuned sweep dir against the untuned sweep dir per benchmark.

Reads results_<set>_single.json of both dirs (aggregate main-metric values
per seed) + analysis baseline md (RF-Morgan / CheMeleon) and prints a
markdown table: mean±std untuned -> tuned, delta, control columns.

Usage: python scripts/compare_sweeps.py output/benchmark_polaris \
           output/benchmark_polaris_tuned polaris
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from summarize_benchmarks import ANALYSIS, parse_baseline_md  # noqa: E402

LOWER_BETTER = {"mae", "mean_absolute_error", "rmse", "mean_squared_error",
                "root_mean_squared_error"}


def main() -> int:
    base_dir, tuned_dir = Path(sys.argv[1]), Path(sys.argv[2])
    setname = sys.argv[3] if len(sys.argv) > 3 else "polaris"
    b0 = json.loads((base_dir / f"results_{setname}_single.json").read_text())
    b1 = json.loads((tuned_dir / f"results_{setname}_single.json").read_text())

    # main-metric identity: from per-seed JSON metric dicts (verify_sweep
    # method): the metric equal to the aggregate value
    def main_metric_of(tuned_dir_, agg):
        out = {}
        for f in sorted((tuned_dir_ / "per_seed").glob("*.json")):
            d = json.loads(f.read_text())
            if d.get("mode", "eval") != "eval":
                continue
            b, s = d["benchmark"], str(d["seed"])
            v = agg["results"].get(b, {}).get(s)
            if v is None:
                continue
            for k, mv in d["metrics"].items():
                if isinstance(mv, (int, float)) and (
                        (v == v and mv == mv and abs(float(mv) - float(v)) < 1e-9)
                        or (v != v and mv != mv)):
                    out[b] = k
                    break
        return out

    mm = main_metric_of(tuned_dir, b1)
    baselines = {m: parse_baseline_md(REPO / rel)
                 for m, rel in ANALYSIS[setname].items()}

    common = sorted(set(b0["results"]) & set(b1["results"]))
    print(f"| benchmark | metric | untuned | tuned | delta | RF-Morgan | CheMeleon |")
    print("|---|---|---|---|---|---|---|")
    wins = 0
    for b in common:
        metric = mm.get(b, "?")
        v0 = [x for x in b0["results"][b].values() if x == x]
        v1 = [x for x in b1["results"][b].values() if x == x]
        if not v0 or not v1:
            continue
        m0, m1 = float(np.mean(v0)), float(np.mean(v1))
        s0 = float(np.std(v0)) if len(v0) > 1 else 0.0
        s1 = float(np.std(v1)) if len(v1) > 1 else 0.0
        d = m1 - m0
        better = (d < 0) if metric in LOWER_BETTER else (d > 0)
        wins += int(better)
        key = "mae" if metric in ("mean_absolute_error", "mae") else (
            "rmse" if metric in ("mean_squared_error", "rmse",
                                 "root_mean_squared_error") else
            ("roc_auc" if metric in ("roc_auc",) else
             "pr_auc" if metric == "pr_auc" else metric))
        rfm = baselines["RF-Morgan"].get(b, {})
        che = baselines["CheMeleon"].get(b, {})

        def fmtv(mv):
            return f"{np.mean(mv):.4f}" if mv else "-"
        print(f"| `{b}` | {metric} | {m0:.3f} ± {s0:.3f} | "
              f"{m1:.3f} ± {s1:.3f} | {d:+.3f}{' *' if better else ''} | "
              f"{fmtv(rfm.get(key, []))} | {fmtv(che.get(key, []))} |")
    print(f"\ntuned beats untuned on {wins}/{len(common)} common benchmarks")
    only_tuned = sorted(set(b1["results"]) - set(b0["results"]))
    if only_tuned:
        print(f"tuned-only (new canonical) benchmarks: {only_tuned}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
