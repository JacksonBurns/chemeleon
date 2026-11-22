#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Digest stats for GraphTM from the executed notebooks' source_data.csv.

Reproduces the per-benchmark Tukey HSD winner-set semantics of
analysis/hsd.ipynb (cells 7-8) and analysis/cliffs.ipynb (cells 12-14):
for each benchmark, run pairwise_tukeyhsd over per-seed rows (polaris:
main-metric score with MSE/MAE min-max scaled per benchmark so higher =
better; moleculeace: cliff+noncliff rows grouped by (model, benchmark) mean
over seeds, n-weighted RMSE like cliffs cell 9 -> pairwise per benchmark),
then the winner set = every model not significantly below the best mean.

GraphTM headline tables:
  - avg rank + significant-better-than count (Nemenyi CD, from
    {hsd,cliffs}/nemenyi_ranks.csv)
  - W/T/L per named baseline model over benchmarks
  - key metric means (dili AUC, lipo MAE, molace RMSE) vs baselines

Usage: python scripts/digest_stats.py
Prints markdown-ready lines; safe to append into the digest by hand.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multicomp import pairwise_tukeyhsd

REPO = Path(__file__).resolve().parents[3]
AN = REPO / "analysis"
HERE = Path(__file__).resolve().parents[1]     # models/graph_tsetlin_machine

LOWER_BETTER = {"mean_squared_error", "mean_absolute_error"}


def polaris_winner_sets(agg_dir: Path) -> tuple[dict, pd.DataFrame]:
    df = pd.read_csv(AN / "hsd" / "source_data.csv")
    # metric label per benchmark: match the aggregate main-metric value
    # against the per-seed metric dict (verify_sweep method - offline, no
    # po.load_benchmark). MSE/MAE scaled min-max per benchmark so higher =
    # better, exactly as hsd.ipynb cells 7/11.
    # main aggregate json: single-stage name, else any results_polaris_*.json
    p = agg_dir / "results_polaris_single.json"
    if not p.exists():
        cands = sorted(agg_dir.glob("results_polaris_*.json"))
        cands = [c for c in cands
                 if "mean_baseline" not in c.name and "shuffled" not in c.name]
        p = cands[0]
    agg = json.loads(p.read_text())
    mlab_by_b = {}
    for f in sorted((agg_dir / "per_seed").glob("*.json")):
        d = json.loads(f.read_text())
        if d.get("mode", "eval") != "eval":
            continue
        b, s = d["benchmark"], str(d["seed"])
        v = agg["results"].get(b, {}).get(s)
        if v is None:
            continue
        for k, mv in d["metrics"].items():
            if isinstance(mv, (int, float)) and abs(float(mv) - float(v)) < 1e-9:
                mlab_by_b[b] = k
                break
    wins: dict[str, dict] = {}
    for b, g in df.groupby("benchmark"):
        gg = g.copy()
        mlab = mlab_by_b.get(b, "")
        if mlab in LOWER_BETTER:
            rng = gg["score"].max() - gg["score"].min()
            gg["score"] = (gg["score"].max() - gg["score"]) / rng if rng > 0 else 0.0
        t = pairwise_tukeyhsd(gg["score"], gg["model"].astype(str))
        means = gg.groupby("model")["score"].mean()
        best = means.idxmax()
        s = t.summary()
        body = pd.DataFrame(s[1:], columns=[str(i) for i in s[0]])
        # winner set: models not significantly below the best (harness'
        # "win count" semantics: best + every model with reject==False vs best)
        loser = set()
        for _, row in body.iterrows():
            g1, g2 = str(row["group1"]), str(row["group2"])
            md, rej = float(str(row["meandiff"])), str(row["reject"]).strip() == "True"
            if rej:
                if g1 == best and md < 0:
                    loser.add(g2)
                elif g2 == best and md > 0:
                    loser.add(g1)
        winner = {m for m in means.index if m not in loser}
        wins[b] = winner
    return wins, df


def mace_sizes() -> dict:
    import time as _t
    import pandas as pd
    df = pd.read_csv(AN / "cliffs" / "source_data.csv")
    sizes = {}
    for b in df["benchmark"].unique():
        url = ("https://raw.githubusercontent.com/molML/MoleculeACE/7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/benchmark_data/"
               f"CHEMBL{b}.csv")
        for attempt in range(4):
            try:
                bench_df = pd.read_csv(url)
                break
            except Exception as e:
                if attempt == 3:
                    print(f"  size fetch FAILED {b}: {e} (uniform weights)")
                    bench_df = None
                _t.sleep(2 * (attempt + 1))
        if bench_df is None:
            sizes["CHEMBL" + b] = {"cliff": 1, "noncliff": 1}
            continue
        test_df = bench_df[bench_df["split"] == "test"]
        sizes["CHEMBL" + b] = dict(
            cliff=int((test_df["cliff_mol"] == 1).sum()),
            noncliff=int((test_df["cliff_mol"] == 0).sum()))
    return sizes


def mace_winner_sets() -> tuple[dict, pd.DataFrame]:
    df = pd.read_csv(AN / "cliffs" / "source_data.csv")
    # subtask cliff/noncliff rows are per-seed (5 rows each, seed-ordered,
    # no seed column); cliffs.ipynb runs Tukey per benchmark on per-seed
    # n-weighted (cliff, noncliff) combined RMSE -> 5 replicates per model.
    sizes = mace_sizes()
    recs = []
    for (m, b), g in df.groupby(["model", "benchmark"]):
        cl = g[g["subtask"] == "cliff"]["score"].values
        nc = g[g["subtask"] == "noncliff"]["score"].values
        n = min(len(cl), len(nc))
        if n == 0:
            continue
        sz = sizes.get("CHEMBL" + b, {})
        wc, wn = float(sz.get("cliff", 1)), float(sz.get("noncliff", 1))
        for i in range(n):
            recs.append({"model": m, "benchmark": b,
                         "rmse": (cl[i] * wc + nc[i] * wn) / (wc + wn)})
    comb = pd.DataFrame(recs)
    wins = {}
    for b, g in comb.groupby("benchmark"):
        best = g.loc[g["rmse"].idxmin(), "model"]
        t = pairwise_tukeyhsd(g["rmse"], g["model"].astype(str))
        s = t.summary()
        body = pd.DataFrame(s[1:], columns=[str(i) for i in s[0]])
        loser = set()
        for _, row in body.iterrows():
            g1, g2 = str(row["group1"]), str(row["group2"])
            md, rej = float(str(row["meandiff"])), str(row["reject"]).strip() == "True"
            if rej:
                if g1 == best and md > 0:
                    loser.add(g2)
                elif g2 == best and md < 0:
                    loser.add(g1)
        wins[b] = {m for m in g["model"] if m not in loser}
    return wins, comb


def wtl(wins: dict, me: str, others: list[str], n_total: int | None = None) -> None:
    nb = n_total or len(wins)
    for o in others:
        w = t = l = 0
        for b, ws in wins.items():
            if o not in ws and me not in ws:
                continue
            if me in ws and o not in ws:
                w += 1
            elif me in ws and o in ws:
                t += 1
            elif o in ws and me not in ws:
                l += 1
        print(f"| {o} | {w} | {t} | {l} |")
    print(f"\n{me} winner-set membership: "
          f"{sum(1 for ws in wins.values() if me in ws)}/{nb}")


def main() -> int:
    agg_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        HERE / "output" / "benchmark_polaris_large")
    print("== Polaris Tukey winner-set W/T/L ==")
    wins, df = polaris_winner_sets(agg_dir)
    wtls = ["CheMeleon", "RF_Morgan", "Chemprop", "RF", "minimol", "MolCLR"]
    print("| vs | W | T | L |")
    print("|---|---|---|---|")
    wt = {}
    for o in wtls:
        w = t = l = 0
        for b, ws in wins.items():
            if o not in ws and "GraphTM" not in ws:
                continue
            if "GraphTM" in ws and o not in ws:
                w += 1
            elif "GraphTM" in ws and o in ws:
                t += 1
            elif o in ws and "GraphTM" not in ws:
                l += 1
        wt[o] = (w, t, l)
        print(f"| {o} | {w} | {t} | {l} |")
    print(f"GraphTM winner membership: {sum(1 for ws in wins.values() if 'GraphTM' in ws)}/{len(wins)}")

    print("\n== MoleculeACE Tukey winner-set W/T/L (n-weighted RMSE) ==")
    mwins, comb = mace_winner_sets()
    print("| vs | W | T | L |")
    print("|---|---|---|---|")
    for o in ["CheMeleon", "RF_Morgan", "Chemprop", "minimol", "MolCLR", "fastprop"]:
        w = t = l = 0
        for b, ws in mwins.items():
            if o not in ws and "GraphTM" not in ws:
                continue
            if "GraphTM" in ws and o not in ws:
                w += 1
            elif "GraphTM" in ws and o in ws:
                t += 1
            elif o in ws and "GraphTM" not in ws:
                l += 1
        print(f"| {o} | {w} | {t} | {l} |")
    print(f"GraphTM winner membership: {sum(1 for ws in mwins.values() if 'GraphTM' in ws)}/{len(mwins)}")

    print("\n== Nemenyi ranks (from notebooks) ==")
    from scipy.stats import norm
    _pw = len(wins)
    _mw = len(mwins)
    for name, path, n_bench in (("polaris", AN / "hsd" / "nemenyi_ranks.csv", _pw),
                                ("moleculeace", AN / "cliffs" / "nemenyi_ranks.csv", _mw)):
        r = pd.read_csv(path)
        r = r.sort_values("avg rank")
        g = r[r["model"] == "GraphTM"].iloc[0]
        k = len(r)
        cd = norm.ppf(1 - 0.025) * np.sqrt(k * (k + 1) / (6.0 * n_bench))
        n_sig = int(((g["avg rank"] - r["avg rank"]).abs() > cd).sum() - 1)
        n_sig_worse = int(((r["avg rank"] - g["avg rank"]) > cd).sum())
        print(f"{name}: GraphTM avg rank {g['avg rank']:.2f} of {k} "
              f"(position {int((r['avg rank'] < g['avg rank']).sum()) + 1}); "
              f"CD={cd:.2f}; significantly worse than {n_sig_worse} models; "
              f"significantly better than {n_sig - n_sig_worse} models")
        print(r.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
