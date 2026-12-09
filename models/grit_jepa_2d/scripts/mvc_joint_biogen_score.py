#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Score the completed GRIT-JEPA-2D joint MVC biogen panel (6 endpoints x
25 folds) with the study protocol: per-endpoint Tukey HSD over fold-level
R^2, winner-set = best + statistically-equivalent (bio-study convention,
summary.csv tukey_group). Emits the W/T/L triple for the arm row.

Joint-only: the GRIT-bio MVC panel is incomplete and stays out of the
final table (Jackson decision 2026-12-09, campaign stopped early)."""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd

S = os.path.expanduser("~/src/model-validation-central/studies/grit2dbio")
ENDPOINTS = ["LOG_SOL", "LOG_HLM", "LOG_RLM", "LOG_MDR1_ER", "LOG_HPPB",
             "LOG_RPPB"]
GRIT = "grit2d_st"


def fold_r2(csv):
    df = pd.read_csv(csv)
    df = df.dropna(subset=["y_true", "y_pred"])
    y, yp = df.y_true.values, df.y_pred.values
    if len(y) < 3 or np.std(y) == 0:
        return np.nan
    ss_res = np.sum((y - yp) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    return 1.0 - ss_res / ss_tot


# gather fold-level r2 per (method, endpoint): reference arms come from the
# imported predictions; GRIT from its own sweep.
data = {}
for ds in ["biogen"]:
    for method in os.listdir(f"{S}/predictions/{ds}"):
        d = f"{S}/predictions/{ds}/{method}"
        for unit in ENDPOINTS:
            vals = []
            for f in sorted(os.listdir(d)):
                if not f.startswith(unit + "_r") or not f.endswith(".csv"):
                    continue
                v = fold_r2(os.path.join(d, f))
                if not np.isnan(v):
                    vals.append(v)
            if len(vals) == 25:
                data.setdefault(unit, {})[method] = np.array(vals)

wtl = {m: [0, 0, 0] for m in data[ENDPOINTS[0]]}
summary_rows = []
for unit, arms in data.items():
    methods = sorted(arms)
    means = {m: arms[m].mean() for m in methods}
    best = max(means, key=lambda m: means[m])
    stacked = np.concatenate([arms[m] for m in methods])
    labels = np.repeat(methods, [len(arms[m]) for m in methods])
    t = pairwise_tukeyhsd(stacked, labels)
    td = pd.DataFrame([[str(c) for c in row] for row in t.summary()[1:]],
                      columns=[str(c) for c in t.summary()[0]])
    # winner set = best + every method statistically tied with best
    winner = {best}
    for _, row in td.iterrows():
        g1, g2, rej = row["group1"], row["group2"], str(row["reject"])
        if g1 == best and rej == "False":
            winner.add(g2)
        if g2 == best and rej == "False":
            winner.add(g1)
    for m in methods:
        if m == best:
            wtl[m][0] += 1
            grp = "best"
        elif m in winner:
            wtl[m][1] += 1
            grp = "equivalent"
        else:
            wtl[m][2] += 1
            grp = "worse"
        summary_rows.append({"endpoint": unit, "metric": "r2", "method": m,
                             "mean": means[m], "sd": arms[m].std(ddof=1),
                             "tukey_group": grp, "n_folds": 25})

out = pd.DataFrame(summary_rows).sort_values(["endpoint", "method"])
os.makedirs(f"{S}/results/biogen/tables", exist_ok=True)
out.to_csv(f"{S}/results/biogen/tables/summary_grit_joint.csv", index=False)
print("wrote summary_grit_joint.csv")
for m, (w, t_, l) in sorted(wtl.items(), key=lambda kv: -(kv[1][0] + kv[1][1])):
    star = "  <-- GRIT-JEPA-2D joint" if m == GRIT else ""
    print(f"{m:22s} W/T/L {w}/{t_}/{l}  winner-set {w+t_}/6{star}")
