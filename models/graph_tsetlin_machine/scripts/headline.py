#!/usr/bin/env python
"""Headline metric extractor: mean±std over seeds from a sweep dir's
aggregate results json + baselines from analysis md files.

Usage: python scripts/headline.py [dir ...]
Prints per-dir: dili AUC, herg AUC, bbb AUC, ames AUC, lipo MAE,
ppbr MAE, caco2 MAE, half-life MAE, ld50 MAE, clearance-hep MAE (polaris);
moleculeACE mean RMSE over 30 benchmarks (overall test rmse).
"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent

KEYS_P = {
    "tdcommons/dili": "roc_auc", "tdcommons/herg": "roc_auc",
    "tdcommons/bbb-martins": "roc_auc", "tdcommons/ames": "roc_auc",
    "tdcommons/lipophilicity-astrazeneca": "mean_absolute_error",
    "tdcommons/ppbr-az": "mean_absolute_error",
    "tdcommons/caco2-wang": "mean_absolute_error",
    "tdcommons/half-life-obach": "mean_absolute_error",
    "tdcommons/ld50-zhu": "mean_absolute_error",
    "tdcommons/clearance-hepatocyte-az": "mean_absolute_error",
}

def main():
    dirs = sys.argv[1:] or ["output/benchmark_polaris_tuned",
                            "output/benchmark_moleculeace_tuned"]
    for d in dirs:
        p = Path(d)
        pj = p / "results_polaris_single.json"
        if pj.exists():
            agg = json.loads(pj.read_text())["results"]
            print(f"== {d} (polaris)")
            for b, m in KEYS_P.items():
                vals = [v for v in agg.get(b, {}).values()
                        if isinstance(v, (int, float)) and v == v]
                if vals:
                    print(f"  {b} [{m}]: {np.mean(vals):.4f} ± {np.std(vals):.4f}")
                else:
                    print(f"  {b} [{m}]: -")
        mj = p / "results_moleculeace_single.json"
        if mj.exists():
            agg = json.loads(mj.read_text())["results"]
            allv = []
            per = {}
            for b, seeds in agg.items():
                vals = [v for v in seeds.values()
                        if isinstance(v, (int, float)) and v == v]
                if vals:
                    per[b] = float(np.mean(vals))
                    allv.append(np.mean(vals))
            print(f"== {d} (moleculeace): mean over {len(per)} benchmarks "
                  f"of mean-over-seeds RMSE: {np.mean(allv):.4f}")
            ps = p / "per_seed"
            rmse = {}
            for f in sorted(ps.glob("*.json")):
                dd = json.loads(f.read_text())
                if dd.get("mode", "eval") != "eval":
                    continue
                v = dd["metrics"].get("overall test rmse")
                if isinstance(v, (int, float)) and v == v:
                    rmse.setdefault(dd["benchmark"], []).append(v)
            vals = [np.mean(v) for v in rmse.values()]
            if vals:
                print(f"  overall-test-RMSE grand mean: {np.mean(vals):.4f} "
                      f"({len(rmse)} benchmarks)")

if __name__ == "__main__":
    main()
