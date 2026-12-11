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


# ---------- MVC: full committed arm panel, per fitting mode ----------
# (ST and MT arms share one Tukey pool per endpoint, exactly as the
#  committed bio-suite studies; the five final rows report both modes.)
MVC_ARMS = {
    "Bio_AtomJEPA-2D": [("ST", "bio2d_st"), ("MT", "bio2d_mt")],
    "AtomJEPA-2D (ego)": [("ST", "atomjepa2d_st"), ("MT", "atomjepa2d_mt")],
    "CheMeleon": [("MT", "chemeleon")],
    "Chemprop": [("ST", "chemprop_st"), ("MT", "chemprop")],
    "Monroe + TabPFN 3": [("ST", "monroe"), ("ST", "monroe_v2")],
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
        for disp, meths in MVC_ARMS.items():
            seen = set()
            for mode, meth in meths:
                if meth in seen:
                    continue
                seen.add(meth)
                vals = _arm_vals(ds, meth, unit)
                if len(vals) != 25:
                    continue
                if meth == "monroe_v2":
                    lbl = f"{disp} (v2, ST)"
                elif meth == "monroe":
                    lbl = f"{disp} (pub, ST)"
                else:
                    lbl = f"{disp} ({mode})"
                arms[lbl] = np.array(vals)
        if len(arms) >= 3:
            data[unit] = arms
    eps = sorted(data)
    ms = sorted({m for a in data.values() for m in a})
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

suites_lb = {"Polaris": m_pol, "MoleculeACE": m_mac}
MVC_SUITES = {"MVC Biogen": (m_bio, n_bio), "MVC Expansion": (m_exp, n_exp)}

def ws_counts(mat):
    out = {}
    for m in mat.index:
        row = mat.loc[m].dropna()
        out[m] = (int((row == "W").sum() + (row == "T").sum()), len(row))
    return out


c_pol, c_mac = ws_counts(m_pol), ws_counts(m_mac)
c_bio, c_exp = ws_counts(m_bio), ws_counts(m_exp)


def parse_arm(lbl):
    """'Bio_AtomJEPA-2D (ST)' -> (display, 'ST'); '... (v2, ST)' -> (d,'ST','v2')."""
    for d in DISPLAY_ORDER:
        if lbl.startswith(d):
            suf = lbl[len(d):].strip(" ()")
            parts = [p.strip() for p in suf.split(",")]
            mode = parts[-1]
            kind = parts[0] if len(parts) > 1 else None
            return d, mode, kind
    return None, None, None


def mvc_cells(cnts):
    """arm-label counts -> {display: {mode: n}}; Monroe row uses v2 arms."""
    out = {}
    for lbl, (n, _) in cnts.items():
        d, mode, kind = parse_arm(lbl)
        if d is None:
            continue
        if d == "Monroe + TabPFN 3" and kind == "pub":
            continue
        out.setdefault(d, {})[mode] = n
    return out


mvc_bio_cells, mvc_exp_cells = mvc_cells(c_bio), mvc_cells(c_exp)

SUITES = [("Polaris", 28), ("MoleculeACE", 30),
          ("MVC Biogen", 6), ("MVC Expansion", 9)]
rows = {}
for d in DISPLAY_ORDER:
    r = {}
    for s, (cnt, nmax) in [("Polaris", (c_pol, 28)),
                           ("MoleculeACE", (c_mac, 30))]:
        if d in cnt:
            r[s] = cnt[d][0]
    for s, cells, nmax in [("MVC Biogen", mvc_bio_cells, 6),
                           ("MVC Expansion", mvc_exp_cells, 9)]:
        if d in cells:
            r[s] = cells[d]
    rows[d] = r


def cell_text(val):
    if isinstance(val, dict):
        return ", ".join(f"{v} ({k})" for k, v in sorted(val.items()))
    return str(val)


def row_total(r):
    if len(r) < len(SUITES):
        return None
    t = 0
    for v in r.values():
        t += sum(v.values()) if isinstance(v, dict) else v
    return t


order = sorted(rows, key=lambda k: (row_total(rows[k]) is None,
                                    -(row_total(rows[k]) or 0)))

# ---------- render: committed master-table visual language ----------
S = 0.52
HH = 0.8
X0, CW = 2.05, 1.5
nrow = len(order)
data_w = X0 + (len(SUITES) + 1) * CW
title_y = HH + 0.42
foot1_y = -(nrow - 1) * S - 0.52
foot2_y = -(nrow - 1) * S - 0.78
data_h = (nrow - 1) * S + S / 2 + HH + 1.95
fig_w = 10.4
fig_h = fig_w * data_h / data_w

fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.axis("off")
ax.set_xlim(-0.05, data_w)
ax.set_ylim(foot2_y - 0.22, title_y + 0.30)

hdr = ["Model"] + [f"{lab}\n(of {n})" for lab, n in SUITES] + ["Total"]
for j, h in enumerate(hdr):
    x = 0 if j == 0 else X0 + (j - 1) * CW
    w = X0 - 0.1 if j == 0 else CW - 0.05
    ax.add_patch(plt.Rectangle((x, 0), w, HH, facecolor="#2f4858",
                               edgecolor="white"))
    ax.text(x + w / 2, HH / 2, h, ha="center", va="center",
            color="white", fontsize=9.5, fontweight="bold")


def shade(frac):
    return ("#2e7d32" if frac == 1.0 else "#8bc34a" if frac >= 0.85
            else "#dcedc8" if frac >= 0.6 else "#fff9c4" if frac >= 0.35
            else "#ffcdd2" if frac > 0.05 else "#ef9a9a")


for i, m in enumerate(order):
    y = -(i) * S - S / 2
    r = rows[m]
    top = i == 0
    bg_row = "#f6e2b0" if top else ("#f4f4f4" if i % 2 else "white")
    ax.add_patch(plt.Rectangle((0, y - S / 2), X0 - 0.1, S,
                               facecolor=bg_row, edgecolor="#cccccc", lw=0.5))
    ax.text(0.08, y, m, ha="left", va="center", fontsize=8.8,
            fontweight="bold" if top else "normal")
    for j, (lab, nmax) in enumerate(SUITES):
        v = r.get(lab)
        x = X0 + j * CW
        if v is None:
            bg, txt, tc, fs = ("#fafafa" if i % 2 else "#ffffff"), "-", \
                "#bbbbbb", 9
        else:
            txt = cell_text(v)
            best = max(v.values()) if isinstance(v, dict) else v
            frac = best / nmax
            bg, tc = shade(frac), ("white" if frac == 1.0 else "black")
            fs = 7.8 if isinstance(v, dict) else 9.5
        ax.add_patch(plt.Rectangle((x, y - S / 2), CW - 0.05, S,
                                   facecolor=bg, edgecolor="#cccccc", lw=0.5))
        ax.text(x + (CW - 0.05) / 2, y, txt, ha="center", va="center",
                fontsize=fs, color=tc,
                fontweight="bold" if (top and v is not None) else "normal")
    tot = row_total(r)
    x = X0 + len(SUITES) * CW
    ax.add_patch(plt.Rectangle((x, y - S / 2), CW - 0.05, S,
                               facecolor="#f6e2b0" if top else "#e8eef7",
                               edgecolor="#cccccc", lw=0.5))
    ax.text(x + (CW - 0.05) / 2, y, str(tot) if tot is not None else "-",
            ha="center", va="center", fontsize=9.5,
            color="black" if tot is not None else "#999999",
            fontweight="bold" if top and tot is not None else "normal")

ax.text(0, title_y,
        "FINAL — winner-set count per suite  —  W + T (outright best + "
        "Tukey-tied with best)", fontsize=10.5, fontweight="bold", va="center")
ax.text(0, foot1_y,
        "MVC cells: (ST)/(MT) fitting arms in one row. Monroe MVC uses the "
        "TabPFN-v2 refit (Dec 11); published-v3 arm stays in the pool. "
        "Polaris/MACE: seed-level Tukey HSD, 5 seeds, min-max rescaled MSE/MAE.",
        fontsize=7.3, color="#555555", va="center")
ax.text(0, foot2_y,
        "MVC: per-endpoint Tukey over 25 fold R^2, committed study folds; "
        "CheMeleon MVC is MT-only. Five-row final scope (GRIT cut, Dec 10).",
        fontsize=7.3, color="#555555", va="center")
fig.savefig(f"{OUT}/wtl_final_table.png", dpi=200, bbox_inches="tight",
            pad_inches=0.15)
plt.close(fig)

# machine-readable
json.dump({m: {"cells": {s: (cell_text(v) if (v := rows[m].get(s)) is not None
                             else None) for s, _ in SUITES},
               "total": row_total(rows[m])}
           for m in order},
          open(f"{OUT}/wtl_final_table.json", "w"), indent=1)

print(f"biogen endpoints scored: {n_bio}/6   expansion: {n_exp}/9")
for m in order:
    print(f"{m:22s}", {s: cell_text(v) for s, v in rows[m].items()},
          "Total=", row_total(rows[m]))
print("wrote", f"{OUT}/wtl_final_table.png")
