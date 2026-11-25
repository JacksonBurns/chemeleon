#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Phase E: win/tie/loss of Atom-JEPA-2D vs CheMeleon and vs Chemprop.

Reads a summarized sweep dir (output/sweep_joint_full) per_seed JSONs
(mode=eval) and the published baseline tables analysis/{polaris,
moleculeace}_results/{CheMeleon,Chemprop}.md via
scripts/summarize_benchmarks.parse_baseline_md (never fabricated; the md
path is cited per benchmark). Comparison is on the benchmark's MAIN metric,
direction-aware: metrics in LOWER_BETTER win when strictly smaller (lower
value = better); everything else (roc_auc, pr_auc, pearsonr, spearmanr,
accuracy, mcc, f1, r2, ...) wins when strictly larger. Tie = exactly equal
values. Mean over seeds; per-benchmark one comparison.

Prints a JSON summary: per-set + overall W/T/L for CheMeleon and Chemprop,
the benchmark-level table, and the key-proxy rows for the report.

Usage: python scripts/winloss_vs_baselines.py output/sweep_joint_full
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
from summarize_benchmarks import (LOWER_BETTER, REPO,  # noqa: E402
                                  parse_baseline_md, collect)

BASELINES = {"CheMeleon": "analysis/polaris_results/CheMeleon.md",
             "Chemprop": "analysis/polaris_results/Chemprop.md"}
BASELINES_MACE = {"CheMeleon": "analysis/moleculeace_results/CheMeleon.md",
                  "Chemprop": "analysis/moleculeace_results/Chemprop.md"}


def main() -> int:
    d = Path(sys.argv[1])
    evals = collect(d / "per_seed", "eval")

    def lower_better(mm: str) -> bool:
        return mm.strip().lower() in LOWER_BETTER

    out: dict = {"dir": str(d), "benchmarks": {}, "missing_baseline": []}
    tally = {name: {"polaris": [0, 0, 0], "moleculeace": [0, 0, 0]}
             for name in BASELINES}
    for b in sorted(evals):
        runs = evals[b]
        vals = [r["metrics"].get("main_value") for r in runs]
        vals = [float(v) for v in vals if v is not None and np.isfinite(v)]
        if not vals:
            continue
        mm = runs[0]["metrics"].get("main_metric", "?")
        is_pol = b.startswith(("polaris/", "tdcommons/"))
        tables = {name: parse_baseline_md(REPO / (p if is_pol else p.replace("polaris", "moleculeace")))
                  for name, p in (BASELINES if is_pol else BASELINES_MACE).items()}
        mean = float(np.mean(vals))
        row = {"main_metric": mm, "n_seeds": len(vals),
               "atomjepa2d_mean": round(mean, 6),
               "atomjepa2d_std": round(float(np.std(vals, ddof=0)), 6),
               "set": "polaris" if is_pol else "moleculeace"}
        for name, tab in tables.items():
            bv = tab.get(b, {}).get(mm.strip().lower())
            if bv is None:
                # metric-name normalization: 'mean absolute error' -> mean_absolute_error
                key2 = mm.strip().lower().replace(" ", "_")
                bv = tab.get(b, {}).get(key2)
            if bv is None:
                out["missing_baseline"].append({"benchmark": b, "baseline": name,
                                                "metric": mm})
                row[name] = {"value": None, "verdict": "n/a"}
                continue
            if lower_better(mm):
                verdict = "win" if mean < bv else ("loss" if mean > bv else "tie")
            else:
                verdict = "win" if mean > bv else ("loss" if mean < bv else "tie")
            i = {"win": 0, "tie": 1, "loss": 2}[verdict]
            tally[name]["polaris" if is_pol else "moleculeace"][i] += 1
            row[name] = {"value": round(float(bv), 6), "verdict": verdict}
        out["benchmarks"][b] = row

    summary = {}
    for name in BASELINES:
        p, m = tally[name]["polaris"], tally[name]["moleculeace"]
        tot = [p[k] + m[k] for k in range(3)]
        summary[name] = {
            "polaris": {"win": p[0], "tie": p[1], "loss": p[2], "n": sum(p)},
            "moleculeace": {"win": m[0], "tie": m[1], "loss": m[2], "n": sum(m)},
            "overall": {"win": tot[0], "tie": tot[1], "loss": tot[2], "n": sum(tot)},
        }
    out["tally"] = summary
    (d / "winloss.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({"tally": summary,
                      "n_benchmarks": len(out["benchmarks"]),
                      "missing_baseline": out["missing_baseline"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
