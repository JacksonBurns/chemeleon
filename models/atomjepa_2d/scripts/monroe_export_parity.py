#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Export Monroe-baselines leaderboard rows (Polaris-28, MACE-30) into the
campaign pool schema + parity-check the repo's CheMeleon arm against our
committed source_data (validates protocol/metric alignment before we
inject).

Sources: ~/src/monroe/results/{polaris,moleculeace}/*.json
  polaris:   {seed: {benchmark: {metric: value}}} - r2, mae, mse,
             spearmanr, pearsonr (main metric per benchmark from the
             hub label cache /tmp/polaris_labels.json)
  moleculeace: {seed: {benchmark: {overall/cliff/noncliff_test_rmse}}}
             pool protocol = per-seed mean(cliff, noncliff), lower better.

Writes analysis/monroe/monroe_rows.csv (model, benchmark, seed, score)
+ prints the CheMeleon parity report.
"""
import json
import os

import numpy as np
import pandas as pd

MR = os.path.expanduser("~/src/monroe/results")
W = "/media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio"
OUT = os.path.expanduser(
    "~/chemeleon-working/models/atomjepa_2d/output/packets/"
    "bio_suite_complete_2026-12-04/monroe_rows.csv")

labels = json.load(open("/tmp/polaris_labels.json"))
rows = []
for f, suite in [(f"{MR}/polaris/monroe.json", "polaris"),
                 (f"{MR}/moleculeace/monroe.json", "molace")]:
    d = json.load(open(f))
    for seed, per in d.items():
        for b, mets in per.items():
            if suite == "polaris":
                lab = labels[b]
                rows.append((b, int(seed), float(mets[lab])))
            else:
                v = (mets["cliff_test_rmse"] + mets["noncliff_test_rmse"]) / 2
                rows.append((b, int(seed), float(v)))
df = pd.DataFrame(rows, columns=["benchmark", "seed", "score"])
df.insert(0, "model", "monroe")
df.to_csv(OUT, index=False)
print(f"wrote {OUT}: {len(df)} rows, {df.benchmark.nunique()} benchmarks")

# ---- parity: repo chemeleon.json vs our committed pool rows ----
print("\n=== CheMeleon parity (monroe repo vs committed source_data) ===")
pol = pd.read_csv(f"{W}/analysis/hsd/source_data.csv")
ours = pol[pol.model == "chemeleon"].groupby("benchmark")["score"].mean()
mac = pd.read_csv(f"{W}/analysis/cliffs/source_data.csv")
mac["seed"] = mac.groupby(["model", "benchmark", "subtask"]).cumcount()
mac_avg = (mac[mac.model == "chemeleon"]
           .groupby(["benchmark", "seed"])["score"].mean()
           .groupby("benchmark").mean())

for f, ours_s, name in [(f"{MR}/polaris/chemeleon.json", ours, "polaris"),
                        (f"{MR}/moleculeace/chemeleon.json", mac_avg, "molace")]:
    d = json.load(open(f))
    vals = {}
    for seed, per in d.items():
        for b, mets in per.items():
            if name == "polaris":
                vals.setdefault(b, []).append(mets[labels[b]])
            else:
                vals.setdefault(b, []).append(
                    (mets["cliff_test_rmse"] + mets["noncliff_test_rmse"]) / 2)
    theirs = pd.Series({b: np.mean(v) for b, v in vals.items()})
    common = theirs.index.intersection(ours_s.index)
    a, b2 = ours_s[common], theirs[common]
    r = np.corrcoef(a, b2)[0, 1]
    mad = float(np.abs(a - b2).mean())
    rel = float((np.abs(a - b2) / (np.abs(a) + 1e-9)).mean())
    print(f"{name}: n={len(common)} pearson={r:.4f} mean|diff|={mad:.4f} "
          f"mean rel={rel:.3%}")
    npar = int((np.abs(a - b2) < 0.01).sum())
    print(f"  within 0.01 abs: {npar}/{len(common)}")
