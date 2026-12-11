#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""FINAL campaign table — five rows, all four suites, one consistent
protocol. No GRIT (cut 2026-12-10, Jackson):

  Bio_AtomJEPA-2D   AtomJEPA-2D (ego)   CheMeleon   Chemprop   Monroe + TabPFN 3 (v2)

Suites:
  Polaris-28 / MoleculeACE-30 : committed pool source_data (4 models) +
      Monroe v2 leaderboard JSONs (results_monroe_v2_{polaris,molace}.json),
      seeds 42..46, notebook protocol (seed-level Tukey, MSE/MAE min-max
      rescale on Polaris; cliff+noncliff RMSE mean on MACE).
  MVC biogen / expansion      : study-protocol fold-level R^2, per-endpoint
      Tukey winner-set; arms scored from predictions/<ds>/<method>/.

W = outright best; T = Tukey-indistinguishable from best; winner-set = W+T.
Total sums winner-set across suites (all five rows have full coverage)."""
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.stats.multicomp import pairwise_tukeyhsd

W = "/media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio"
V2 = os.path.expanduser(
    "~/src/monroe/data/monroe_v2_full/results_monroe_v2_{}.json")
STUDY = os.path.expanduser(
    "~/src/model-validation-central/studies/grit2dbio")
OUT = os.path.expanduser(
    "~/chemeleon-working/models/atomjepa_2d/output/packets/final_2026-12-10")
os.makedirs(OUT, exist_ok=True)
PLABELS = json.load(open("/tmp/polaris_labels.json"))
MSE_BECH = {b for b, l in PLABELS.items() if l == "mean_squared_error"}
MAE_BECH = {b for b, l in PLABELS.items() if l == "mean_absolute_error"}

# display + source-name maps
POOL4 = {"Bio_AtomJEPA_2D": "Bio_AtomJEPA-2D",
         "AtomJEPA_2D": "AtomJEPA-2D (ego)",
         "chemeleon": "CheMeleon", "CheMeleon": "CheMeleon",
         "chemprop": "Chemprop", "Chemprop": "Chemprop"}
DISPLAY_ORDER = ["Bio_AtomJEPA-2D", "CheMeleon", "AtomJEPA-2D (ego)",
                 "Chemprop", "Monroe + TabPFN 3"]


def wtl_from_tukey(df, val_col, higher_better, mcol="model", bcol="benchmark"):
    """Per-benchmark seed-level Tukey -> (model x benchmark) W/T/L frame."""
    res = {}
    for b, g in df.groupby(bcol):
        if g[mcol].nunique() < 2:
            continue
        means = g.groupby(mcol)[val_col].mean()
        best = means.idxmax() if higher_better else means.idxmin()
        t = pairwise_tukeyhsd(g[val_col], g[mcol])
        td = pd.DataFrame([[str(c) for c in r] for r in t.summary()[1:]],
                          columns=[str(c) for c in t.summary()[0]])
        win = {best}
        for _, row in td.iterrows():
            g1, g2, rej = row["group1"], row["group2"], str(row["reject"])
            if g1 == best and rej == "False":
                win.add(g2)
            if g2 == best and rej == "False":
                win.add(g1)
        for m in means.index:
            res[(m, b)] = "W" if m == best else "T" if m in win else "L"
    ms = sorted({m for m, _ in res})
    bs = sorted({b for _, b in res})
    mat = pd.DataFrame(index=ms, columns=bs, dtype=object)
    for (m, b), v in res.items():
        mat.loc[m, b] = v
    return mat


def _v2_rows(setname):
    d = json.load(open(V2.format(setname)))
    rows = []
    for seed, per in d.items():
        for b, mets in per.items():
            if setname == "molace":
                if "cliff_test_rmse" not in mets:
                    continue
                v = (mets["cliff_test_rmse"] + mets["noncliff_test_rmse"]) / 2
            else:
                lab = PLABELS.get(b)
                if lab is None or lab not in mets:
                    continue
                v = mets[lab]
            rows.append({"model": "Monroe + TabPFN 3", "benchmark": b,
                         "seed": int(seed), "score": float(v)})
    return pd.DataFrame(rows)


# ---------- Polaris-28 ----------
pol = pd.read_csv(f"{W}/analysis/hsd/source_data.csv")
pol = pol[pol.model.isin(POOL4)].copy()
pol["model"] = pol["model"].map(POOL4)
pol = pd.concat([pol[["model", "benchmark", "score"]],
                 _v2_rows("polaris")], ignore_index=True)
pol["s"] = pol["score"]
for _b in (MSE_BECH | MAE_BECH):
    _m = pol.benchmark == _b
    _v = pol.loc[_m, "s"]
    if _v.max() > _v.min():
        pol.loc[_m, "s"] = (_v.max() - _v) / (_v.max() - _v.min())
m_pol = wtl_from_tukey(pol, "s", True)

# ---------- MoleculeACE-30 ----------
mac = pd.read_csv(f"{W}/analysis/cliffs/source_data.csv")
mac = mac[mac.model.isin(POOL4)].copy()
mac["model"] = mac["model"].map(POOL4)
mac = mac.sort_values(["model", "benchmark", "subtask"])
mac["seed"] = mac.groupby(["model", "benchmark", "subtask"]).cumcount()
mac_avg = (mac.groupby(["model", "benchmark", "seed"])["score"]
              .mean().reset_index().rename(columns={"score": "avg"}))
mac_avg = pd.concat([mac_avg[["model", "benchmark", "seed", "avg"]],
                     _v2_rows("molace").rename(
                         columns={"score": "avg"})[
                         ["model", "benchmark", "seed", "avg"]]],
                    ignore_index=True)
m_mac = wtl_from_tukey(mac_avg, "avg", False)


# ---------- MVC (fold-level R^2, per-endpoint Tukey) ----------
def fold_r2(csv):
    df = pd.read_csv(csv)
    df = df.dropna(subset=["y_true", "y_pred"])
    y, yp = df.y_true.values, df.y_pred.values
    if len(y) < 3 or np.std(y) == 0:
        return np.nan
    return 1.0 - np.sum((y - yp) ** 2) / np.sum((y - y.mean()) ** 2)


MVC_ARMS = {  # display -> prediction method dir (ST; MVC_ST list)
    "Bio_AtomJEPA-2D": "bio2d_st", "AtomJEPA-2D (ego)": "atomjepa2d_st",
    "CheMeleon": "chemeleon", "Chemprop": "chemprop_st",
    "Monroe + TabPFN 3": "monroe_v2",
}
MVC_ENDPOINTS = {
    "biogen": ["LOG_SOL", "LOG_HLM", "LOG_RLM", "LOG_MDR1_ER", "LOG_HPPB",
               "LOG_RPPB"],
    "expansion": ["LogD", "LogS", "LOG_HLM", "LOG_MLM", "LOG_Caco_AB",
                  "LOG_Caco_Efflux", "LOG_MPPB", "LOG_MBPB", "LOG_MGMB"],
}


def _arm_vals(ds, meth, unit):
    """Fold-level R2 values for one arm at one endpoint. ST arms: files
    named {unit}_r{rep}_f{fold}.csv (one endpoint per file). MT/family
    arms (e.g. chemeleon 'metabolism'): files {fam}_r*_f*.csv carry an
    `endpoint` COLUMN -> subset rows per unit (committed protocol)."""
    vals = []
    for f in sorted(glob.glob(f"{STUDY}/predictions/{ds}/{meth}/*.csv")):
        name = os.path.basename(f)
        if name.startswith(unit + "_r"):
            v = fold_r2(f)
            if not np.isnan(v):
                vals.append(v)
            continue
        if name.split("_r")[0] == unit:
            continue
        try:
            df = pd.read_csv(f)
        except Exception:
            continue
        if "endpoint" not in df.columns:
            continue
        sub = df[df.endpoint == unit]
        if len(sub) < 5:
            continue
        sub = sub.dropna(subset=["y_true", "y_pred"])
        if sub.y_true.nunique() < 2:
            continue
        y, yp = sub.y_true.values, sub.y_pred.values
        ss = 1 - ((y - yp) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        if np.isfinite(ss):
            vals.append(ss)
    return vals


def mvc_matrix(ds):
    data = {}
    for unit in MVC_ENDPOINTS[ds]:
        arms = {}
        for disp, meth in MVC_ARMS.items():
            vals = _arm_vals(ds, meth, unit)
            if len(vals) == 25:
                arms[disp] = np.array(vals)
        if len(arms) >= 3:
            data[unit] = arms
    eps = sorted(data)
    ms = [m for m in DISPLAY_ORDER if any(m in a for a in data.values())]
    mat = pd.DataFrame(index=ms, columns=eps, dtype=object)
    for unit, arms in data.items():
        means = {m: arms[m].mean() for m in arms}
        best = max(means, key=lambda m: means[m])
        stacked = np.concatenate([arms[m] for m in sorted(arms)])
        labels = np.repeat(sorted(arms), [len(arms[m]) for m in sorted(arms)])
        t = pairwise_tukeyhsd(stacked, labels)
        td = pd.DataFrame([[str(c) for c in r] for r in t.summary()[1:]],
                          columns=[str(c) for c in t.summary()[0]])
        win = {best}
        for _, row in td.iterrows():
            g1, g2, rej = row["group1"], row["group2"], str(row["reject"])
            if g1 == best and rej == "False":
                win.add(g2)
            if g2 == best and rej == "False":
                win.add(g1)
        for m in arms:
            mat.loc[m, unit] = ("W" if m == best
                                else "T" if m in win else "L")
    return mat, len(eps)


m_bio, n_bio = mvc_matrix("biogen")
m_exp, n_exp = mvc_matrix("expansion")

suites = {"Polaris": (m_pol, m_pol.shape[1]),
          "MoleculeACE": (m_mac, m_mac.shape[1]),
          "MVC Biogen": (m_bio, n_bio),
          "MVC Expansion": (m_exp, n_exp)}

# winner-set counts per model
counts = {}
for sname, (mat, n) in suites.items():
    for m in mat.index:
        row = mat.loc[m].dropna()
        ws = int((row == "W").sum() + (row == "T").sum())
        counts.setdefault(m, {})[sname] = (ws, len(row))

# ---------- render ----------
COLS = ["Polaris", "MoleculeACE", "MVC Biogen", "MVC Expansion", "Total"]
cell = {}
tot = {}
for m in DISPLAY_ORDER:
    cs = counts.get(m, {})
    vals = []
    tt = 0
    full = True
    for s in COLS[:-1]:
        if s in cs:
            ws, n = cs[s]
            vals.append(f"{ws}/{n}")
            tt += ws
            if n < suites[s][1]:
                full = False
        else:
            vals.append("-")
            full = False
    cell[m] = vals
    tot[m] = tt if full else None

fig, ax = plt.subplots(figsize=(10, 5.2))
ax.axis("off")
nrow = len(DISPLAY_ORDER)
CW = 1.55
ax.set_xlim(0, CW * len(COLS))
ax.set_ylim(-1.6, 1.3)
hdr = ["Model"] + COLS
for j, h in enumerate(hdr):
    ax.text(j * CW + CW / 2, 1.0, h, ha="center", va="center",
            fontsize=10.5, fontweight="bold")
ax.plot([0, CW * len(COLS)], [0.78, 0.78], color="black", lw=1.2)
for i, m in enumerate(DISPLAY_ORDER):
    y = 0.5 - i * 0.34
    gold = m == "Bio_AtomJEPA-2D"
    ax.text(0.08, y, m, ha="left", va="center",
            fontsize=9.6, fontweight="bold" if gold else "normal")
    for j, v in enumerate(cell[m]):
        ax.text((j + 1) * CW + CW / 2, y, str(v), ha="center", va="center",
                fontsize=9.6)
ax.plot([0, CW * len(COLS)], [-0.52, -0.52], color="black", lw=1.0)
ax.text(0, -0.72,
        "Winner-set (W+T: outright best + Tukey-tied) of each suite; "
        "Total sums suites at full coverage. Five-row final scope, no GRIT.",
        ha="left", fontsize=8, transform=ax.transData)
ax.text(0, -0.95,
        "Polaris/MACE: committed pool + Monroe TabPFN-v2 (seeds 42-46, "
        "720-dim, no PCA). MVC: 5x5-CV fold R^2, per-endpoint Tukey (ST).",
        ha="left", fontsize=8)
fig.savefig(f"{OUT}/wtl_final_table.png", dpi=200, bbox_inches="tight")
plt.close(fig)

# machine-readable
json.dump({m: {"cells": dict(zip(COLS[:-1], cell[m])), "total": tot[m]}
           for m in DISPLAY_ORDER},
          open(f"{OUT}/wtl_final_table.json", "w"), indent=1)

print(f"biogen endpoints scored: {n_bio}/6   expansion: {n_exp}/9")
for m in DISPLAY_ORDER:
    print(f"{m:20s} {cell[m]}  Total={tot[m]}")
print("wrote", f"{OUT}/wtl_final_table.png")
