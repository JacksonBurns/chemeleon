#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Graphical W/T/L tables per benchmark for the campaign model pool.

Protocol EXACTLY as the executed hsd.ipynb (cell7) / cliffs.ipynb (cell17):
  per benchmark: pairwise_tukeyhsd over seed-level rows (MSE/MAE metrics
  rescaled first so higher = better); comparison = groupby(model).mean()
  .idxmax(); a model "wins" (winner set) iff it is the comparison model
  (W = outright best) or reject==False vs it (T = statistically tied with
  best); reject==True = L. Notebook win-count = W+T (matches the committed
  26/28, 18/28 tables).

Sources (executed notebooks, 2026-12-04, Bio in pool):
  polaris : analysis/hsd/source_data.csv   (17 models x 5 seeds x 28)
  mace30  : analysis/cliffs/source_data.csv (16 x 5 seeds x 30 x cliff/noncliff;
            per-seed avg = the notebook's df_2)
  mvc biogen/expansion: studies/atomjepa2dbio summary.csv tukey_group.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle
from statsmodels.stats.multicomp import pairwise_tukeyhsd

W = "/media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio"
OUT = os.path.expanduser("~/chemeleon-working/models/atomjepa_2d/output/packets/bio_suite_complete_2026-12-04")
# GRIT-joint leaderboard JSONs (rsynced from Estes; run:
#  scp estes:.../leaderboard_joint/ckpt_step684000/results_*.json  <GRIT_LB>/)
GRIT_LB = os.path.expanduser(
    "~/chemeleon-working/models/grit_jepa_2d/output/leaderboard_joint/ckpt_step684000")
os.makedirs(OUT, exist_ok=True)

COLORS = {"W": "#c9a227", "T": "#79b85c", "L": "#d9d9d9", "-": "#ffffff"}
NAME_FIX = {
    "Bio_AtomJEPA_2D": "Bio_AtomJEPA-2D",
    "AtomJEPA_2D": "AtomJEPA-2D (ego)",
    "GRIT_JEPA_2D": "GRIT-JEPA-2D (joint)",
    "Chemprop": "Chemprop MT",
    "Chemprop_Mordred": "Chemprop+Mordred",
    "MLP_PLR_Pretrained": "MLP-PLR-Pretrain",
    "PCA_MLP_Prefitted": "PCA-MLP-Prefit",
    "RF_Morgan_Physchem": "RF-Morgan-Physchem",
    "monroe": "Monroe+TabPFN3",
    "chemeleon": "CheMeleon",
    "chemprop": "Chemprop MT",
    "chemprop_st": "Chemprop ST",
    "lgbm": "LightGBM+Morgan",
    "bio2d_st": "Bio-2D ST",
    "bio2d_mt": "Bio-2D MT",
    "atomjepa2d_st": "AtomJEPA-2D ST (ego)",
    "atomjepa2d_mt": "AtomJEPA-2D MT (ego)",
}
# polaris main-metric labels (resolved via po.load_benchmark on 2026-12-05,
# cached /tmp/polaris_labels.json): MSE/MAE targets get the notebook's
# (max-x)/(max-min) rescale; everything else is already higher=better.
MSE_BECH = {"polaris/pkis2-egfr-wt-reg-v2", "polaris/pkis2-kit-wt-reg-v2",
            "polaris/pkis2-ret-wt-reg-v2"}
MAE_BECH = {"tdcommons/caco2-wang", "tdcommons/ld50-zhu",
            "tdcommons/lipophilicity-astrazeneca", "tdcommons/ppbr-az"}


def wtl_from_tukey(df, val_col, higher_better, model_col="model", bench_col="benchmark"):
    res = {}
    for b, g in df.groupby(bench_col, sort=False):
        if g[model_col].nunique() < 2:
            continue
        means = g.groupby(model_col)[val_col].mean()
        best = means.idxmax() if higher_better else means.idxmin()
        t = pairwise_tukeyhsd(g[val_col], g[model_col])
        s = t.summary()
        td = pd.DataFrame([[str(c) for c in row] for row in s[1:]],
                          columns=[str(c) for c in s[0]])
        td["reject"] = td["reject"].isin(["True", "true", True])
        row = {}
        for m in means.index:
            if m == best:
                row[m] = "W"
                continue
            sel = td[((td.group1 == best) & (td.group2 == m)) |
                     ((td.group1 == m) & (td.group2 == best))]
            row[m] = "T" if (len(sel) and not bool(sel["reject"].iloc[0])) else "L"
        res[b] = row
    return pd.DataFrame(res)  # index=model, columns=benchmark


def render(mat, title, path, subtitle=None):
    score = mat.apply(lambda r: (r.eq("W").sum(), r.eq("T").sum()), axis=1)
    mat = mat.loc[score.sort_values(ascending=False).index]
    nb = mat.shape[1]
    fig_w = max(9.0, 0.42 * nb + 3.4)
    fig_h = 0.42 * mat.shape[0] + 2.6
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    for i, (m, row) in enumerate(mat.iterrows()):
        for j, b in enumerate(mat.columns):
            v = row[b]
            ax.add_patch(Rectangle((j, len(mat) - 1 - i), 1, 1,
                                   facecolor=COLORS.get(v, "#ffffff"),
                                   edgecolor="white", linewidth=1.2))
            if v in ("W", "T"):
                ax.text(j + 0.5, len(mat) - 1 - i + 0.5, v, ha="center",
                        va="center", fontsize=7.5, color="black",
                        fontweight="bold" if v == "W" else "normal")
    totals = mat.apply(lambda r: f"{r.eq('W').sum()}/{r.eq('T').sum()}/{r.eq('L').sum()}", axis=1)
    mx = max(int(str(t).split("/")[0]) + int(str(t).split("/")[1]) for t in totals)
    for i, (m, t) in enumerate(totals.items()):
        top = (int(t.split("/")[0]) + int(t.split("/")[1])) == mx
        ax.text(nb + 0.25, len(mat) - 1 - i + 0.5, t, ha="left", va="center",
                fontsize=8, fontweight="bold" if top else "normal")
    ax.set_xlim(0, nb + 3.2)
    ax.set_ylim(0, len(mat))
    ax.set_xticks(np.arange(nb) + 0.5)
    ax.set_xticklabels([c.replace("tdcommons/", "td.").replace("polaris/", "po.").replace("_", " ")
                        for c in mat.columns], rotation=90, fontsize=7)
    ax.set_yticks(np.arange(len(mat)) + 0.5)
    ax.set_yticklabels([NAME_FIX.get(m, m) for m in mat.index[::-1]], fontsize=8)
    ax.text(nb + 0.25, len(mat) - 0.35, "W/T/L", fontsize=8, fontweight="bold")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title + (f"   —   {subtitle}" if subtitle else ""),
                 fontsize=11, fontweight="bold", loc="left", pad=12)
    leg = [Rectangle((0, 0), 1, 1, facecolor=COLORS[k]) for k in ("W", "T", "L")]
    ax.legend(leg, ["W = outright best on benchmark",
                    "T = Tukey HSD tied with best (winner set)",
                    "L = significantly worse"],
              loc="upper left", bbox_to_anchor=(0.0, -0.04),
              ncol=3, fontsize=8, frameon=False)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


# ---- GRIT-JEPA-2D rows: joint (Dec 7) + bio (Dec 8-10, in progress) ----
# 2026-12-07: MSE/MAE benchmarks use the notebook MIN-MAX RESCALE
# (max-x)/(max-min), NOT a sign flip: pool-composition dependent, and the
# official transform Tukey's CIs with. GRIT seeds land at
# leaderboard_joint/ckpt_step684000/results_{polaris,moleculeace}_pretrained.json
# 2026-12-09: bio leaderboard mirrored at leaderboard_bio_g/ckpt_step52238/.
# NOTE: bio MACE lands incrementally (20/30 as of Dec 9) — partial-suite
# cells are annotated with per-model denominators ("denoms" in JSON).
GBIO = GRIT_LB.replace("leaderboard_joint/ckpt_step684000",
                       "leaderboard_bio_g/ckpt_step52238")


def _grit_rows(setname, path, model="GRIT_JEPA_2D"):
    d = json.load(open(path))
    return [{"model": model, "benchmark": b, "seed": int(s),
             "score": float(v)}
            for b, per in d["results"].items() for s, v in per.items()]


def _grit_frame(setname):
    """Joint rows always. Bio rows gated OFF (campaign stopped 2026-12-09:
    GRIT-bio MVC/leaderboard panels incomplete -> excluded; set GRIT_BIO=1
    to re-include once its panels close)."""
    frames = []
    pj = f"{GRIT_LB}/results_{setname}_pretrained.json"
    if os.path.exists(pj):
        frames.append(pd.DataFrame(_grit_rows(setname, pj)))
    if os.environ.get("GRIT_BIO") == "1":
        pb = f"{GBIO}/results_{setname}_pretrained.json"
        if os.path.exists(pb):
            frames.append(pd.DataFrame(
                _grit_rows(setname, pb, "GRIT_JEPA_BIO")))
    return pd.concat(frames, ignore_index=True) if frames else None


pol = pd.read_csv(f"{W}/analysis/hsd/source_data.csv")
pol = pol[["model", "benchmark", "score"]]
grit_pol = _grit_frame("polaris")
if grit_pol is not None:
    pol = pd.concat([pol, grit_pol], ignore_index=True)
pol["s"] = pol["score"]
for _b in (MSE_BECH | MAE_BECH):
    _m = pol.benchmark == _b
    _v = pol.loc[_m, "s"]
    pol.loc[_m, "s"] = (_v.max() - _v) / (_v.max() - _v.min())
m_pol = wtl_from_tukey(pol, "s", higher_better=True)
_pool = f"{m_pol.shape[0]}-model pool" + (
    " incl GRIT joint+bio" if m_pol.shape[0] > 17 else "")
render(m_pol, "Polaris-28 leaderboard suite: W/T/L per benchmark",
       f"{OUT}/wtl_polaris28.png",
       f"seed-level Tukey HSD, MSE/MAE min-max rescaled, {_pool} "
       f"(joint Dec 7 + bio Dec 9)")

# ---- MACE-30 (per-seed avg of cliff+noncliff RMSE, lower better) ----
mac = pd.read_csv(f"{W}/analysis/cliffs/source_data.csv")
mac = mac.sort_values(["model", "benchmark", "subtask"])
mac["seed"] = mac.groupby(["model", "benchmark", "subtask"]).cumcount()
mac_avg = (mac.groupby(["model", "benchmark", "seed"])["score"]
              .mean().reset_index().rename(columns={"score": "avg"}))
grit_mac = _grit_frame("moleculeace")
if grit_mac is not None:
    mac_avg = pd.concat(
        [mac_avg, grit_mac.rename(columns={"score": "avg"})[
            ["model", "benchmark", "seed", "avg"]]], ignore_index=True)
m_mac = wtl_from_tukey(mac_avg, "avg", higher_better=False)
_pool30 = f"{m_mac.shape[0]}-model pool (bio MACE partial: 20/30 targets)"
render(m_mac, "MoleculeACE-30 (ChEMBL targets): W/T/L per target",
       f"{OUT}/wtl_mace30.png",
       f"cliff+noncliff RMSE per seed, Tukey vs best, {_pool30}")

# ---- MVC biogen + expansion (tukey_group columns) ----
S = os.path.expanduser("~/src/model-validation-central/studies/atomjepa2dbio/results")
mats = []
# joint GRIT biogen scored 2026-12-09 (full 6-endpoint panel; expansion
# stopped at 5/9 -> excluded per stop decision)
GRITBIOGEN = os.path.expanduser(
    "~/src/model-validation-central/studies/grit2dbio/results/biogen/tables/summary_grit_joint.csv")
for ds, label, fn in [("biogen", "MVC Biogen-ADME (6 endpoints, R^2, 5x5 CV)", "wtl_mvc_biogen.png"),
                      ("expansion", "MVC ExpansionRx (9 endpoints, R^2, 5x5 CV)", "wtl_mvc_expansion.png")]:
    df = pd.read_csv(f"{S}/{ds}/tables/summary.csv")
    if ds == "biogen" and os.path.exists(GRITBIOGEN):
        df = pd.concat([df, pd.read_csv(GRITBIOGEN)], ignore_index=True)
    r2 = df[df.metric == "r2"]
    mat = r2.pivot_table(index="method", columns="endpoint", values="tukey_group", aggfunc="first")
    mat = mat.replace({"best": "W", "equivalent": "T", "worse": "L"})
    render(mat, label, f"{OUT}/{fn}", "per-endpoint Tukey HSD over 25 folds, 9-arm panel")
    mats.append((f"mvc_{ds}", mat))
mats = [("polaris28", m_pol), ("mace30", m_mac)] + mats

# ---- machine-readable summary ----
summary = {}
for suite, mat in mats:
    for m, g in mat.iterrows():
        vc = g.value_counts()
        summary.setdefault(m, {})[suite] = [int(vc.get("W") or 0),
                                            int(vc.get("T") or 0),
                                            int(vc.get("L") or 0)]
with open(f"{OUT}/wtl_summary_tables.json", "w") as f:
    json.dump(summary, f, indent=1, default=str)
print("wrote wtl_summary_tables.json")
