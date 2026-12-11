#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""FINAL campaign tables — two panels, all four suites.

Panel A · ABSOLUTE BEST: everything competes — the committed leaderboard
pool (17 models) + Monroe + TabPFN 2.0 + Bio_AtomJEPA-2D + TabPFN 2.0;
displays the six campaign rows.
Panel B · BEST REPRESENTATION: TabPFN-based rows removed from the
statistical pool AND the display — winner-set re-decided among the four
fine-tuned encoders (pool = these four only).

Protocols identical to the committed machinery (wtl_graphical_tables.py):
  Polaris-28: model-mean frame + seed-level rows; MSE/MAE benchmarks
      min-max rescaled (max-x)/(max-min); wtl_from_tukey (higher better).
  MoleculeACE-30: (cliff+noncliff)/2 per seed; wtl_from_tukey (lower).
  MVC biogen/expansion: fold-level R^2 per endpoint; ST-vs-ST and
      MT-vs-MT Tukey pools; one credit per row per pool (mode-labeled,
      merged in the cell).
W = outright best, T = Tukey-tied with best; winner-set = W+T; Total
sums credits across all four suites.
"""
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
MR = os.path.expanduser("~/src/monroe/data/monroe_v2_full")
STUDY = os.path.expanduser(
    "~/src/model-validation-central/studies/grit2dbio")
OUT = f"{W}/models/atomjepa_2d/output/packets/final_2026-12-10"
os.makedirs(OUT, exist_ok=True)

PLABELS = json.load(open("/tmp/polaris_labels.json"))
MSE_BECH = {"polaris/pkis2-egfr-wt-reg-v2", "polaris/pkis2-kit-wt-reg-v2",
            "polaris/pkis2-ret-wt-reg-v2"}
MAE_BECH = {"tdcommons/caco2-wang", "tdcommons/ld50-zhu",
            "tdcommons/lipophilicity-astrazeneca", "tdcommons/ppbr-az"}

MON = "Monroe + TabPFN 2.0"
BIOP = "Bio_AtomJEPA-2D + TabPFN 2.0"
DISPLAY_ORDER = [MON, BIOP, "Bio_AtomJEPA-2D", "CheMeleon",
                 "AtomJEPA-2D", "Chemprop"]
TABPFN_ROWS = {MON, BIOP}
TRAINED = ["Bio_AtomJEPA-2D", "CheMeleon", "AtomJEPA-2D", "Chemprop"]

POOL4 = {"Bio_AtomJEPA_2D": "Bio_AtomJEPA-2D", "AtomJEPA_2D": "AtomJEPA-2D",
         "chemeleon": "CheMeleon",
         "chemprop": "Chemprop",
         # NOTE: Chemprop_Mordred / RF_* variants stay DISTINCT — merging
         # them collapses the 17-model pool to 16 and inflates winner
         # sets (Dec 11 audit: broke parity with the published 26/18/29).
         }


# ---- committed winner-set machinery (wtl_graphical_tables.py L68-89) ----
def wtl_from_tukey(df, val_col, higher_better, model_col="model",
                   bench_col="benchmark"):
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
            row[m] = "T" if (len(sel) and not bool(sel["reject"].iloc[0])) \
                else "L"
        res[b] = row
    return pd.DataFrame(res)  # index=model, columns=benchmark


def ws_counts(mat):
    out = {}
    for m in mat.index:
        row = mat.loc[m].dropna()
        out[m] = int((row == "W").sum() + (row == "T").sum())
    return out


def _json_rows(pref, setname, disp):
    p = f"{MR}/{pref}_{setname}.json"
    if not os.path.exists(p):
        return []
    d = json.load(open(p))
    rows = []
    for seed, per in d.items():
        for b, mets in per.items():
            if setname == "molace":
                if "cliff_test_rmse" not in mets:
                    continue
                v = (mets["cliff_test_rmse"] + mets["noncliff_test_rmse"]) / 2
            else:
                lab = PLABELS.get(b)
                if lab is None:
                    continue
                v = mets.get(lab)
            if v is None:
                continue
            rows.append({"model": disp, "benchmark": b, "seed": int(seed),
                         "score": float(v)})
    return rows


def _map_models(df, col="model"):
    df = df.copy()
    df[col] = df[col].map(lambda z: POOL4.get(z, z))
    return df


def pol_frame(pool_models):
    """Raw transformed Polaris frame (min-max rescaled MSE/MAE, mapped
    names). pool_models: None = committed 17 pool + TabPFN rows present."""
    pol = pd.read_csv(f"{W}/analysis/hsd/source_data.csv")
    pol = pol[["model", "benchmark", "score"]].copy()
    pol = _map_models(pol)
    extra = []
    for pref, disp in [("results_monroe_v2", MON),
                       ("results_biopfn2", BIOP)]:
        extra += _json_rows(pref, "polaris", disp)
    if extra:
        pol = pd.concat([pol, pd.DataFrame(extra)], ignore_index=True)
    if pool_models is not None:
        pol = pol[pol.model.isin(pool_models)]
    pol = pol.dropna(subset=["score"])
    pol["s"] = pol["score"]
    for _b in (MSE_BECH | MAE_BECH):
        _m = pol.benchmark == _b
        _v = pol.loc[_m, "s"]
        if _m.any() and _v.max() > _v.min():
            pol.loc[_m, "s"] = (_v.max() - _v) / (_v.max() - _v.min())
    return pol


def mac_frame(pool_models):
    mac = pd.read_csv(f"{W}/analysis/cliffs/source_data.csv")
    mac = mac.sort_values(["model", "benchmark", "subtask"]).copy()
    mac["seed"] = mac.groupby(["model", "benchmark", "subtask"]).cumcount()
    avg = (mac.groupby(["model", "benchmark", "seed"])["score"]
              .mean().reset_index().rename(columns={"score": "s"}))
    avg = _map_models(avg)
    extra = []
    for pref, disp in [("results_monroe_v2", MON),
                       ("results_biopfn2", BIOP)]:
        extra += [{"model": disp, "benchmark": r["benchmark"],
                   "seed": r["seed"], "s": r["score"]}
                  for r in _json_rows(pref, "molace", disp)]
    if extra:
        avg = pd.concat([avg[["model", "benchmark", "seed", "s"]],
                         pd.DataFrame(extra)], ignore_index=True)
    else:
        avg = avg[["model", "benchmark", "seed", "s"]]
    if pool_models is not None:
        avg = avg[avg.model.isin(pool_models)]
    avg = avg.dropna(subset=["s"])
    return avg


# ---------------- MVC ----------------
MVC_ENDPOINTS = {
    "biogen": ["LOG_SOL", "LOG_HLM", "LOG_RLM", "LOG_MDR1_ER", "LOG_HPPB",
               "LOG_RPPB"],
    "expansion": ["LogD", "LogS", "LOG_HLM", "LOG_MLM", "LOG_Caco_AB",
                  "LOG_Caco_Efflux", "LOG_MPPB", "LOG_MBPB", "LOG_MGMB"],
}
MVC_ARMS = {
    "Bio_AtomJEPA-2D": [("ST", "bio2d_st"), ("MT", "bio2d_mt")],
    "AtomJEPA-2D": [("ST", "atomjepa2d_st"), ("MT", "atomjepa2d_mt")],
    "CheMeleon": [("MT", "chemeleon")],
    "Chemprop": [("ST", "chemprop_st"), ("MT", "chemprop")],
    MON: [("ST", "monroe_v2")],
    BIOP: [("ST", "bio_pfn2")],
}


def fold_r2(path):
    try:
        d = pd.read_csv(path).dropna(subset=["y_true", "y_pred"])
    except Exception:
        return np.nan
    if len(d) < 5 or d.y_true.nunique() < 2:
        return np.nan
    y, yp = d.y_true.to_numpy(), d.y_pred.to_numpy()
    ss = 1 - ((y - yp) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return float(ss) if np.isfinite(ss) else np.nan


def _arm_vals(ds, meth, unit):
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
        den = ((y - y.mean()) ** 2).sum()
        if den == 0:
            continue
        ss = 1 - ((y - yp) ** 2).sum() / den
        if np.isfinite(ss):
            vals.append(ss)
    return vals


def mvc_counts(ds, arms_map):
    counts = {}
    for unit in MVC_ENDPOINTS[ds]:
        for mode in ("ST", "MT"):
            pool = {}
            for disp, meths in arms_map.items():
                for mo, meth in meths:
                    if mo != mode:
                        continue
                    vals = _arm_vals(ds, meth, unit)
                    if len(vals) == 25:
                        pool[(disp, mo)] = np.array(vals)
            if len(pool) < 2:
                continue
            keys = sorted(pool)
            stacked = np.concatenate([pool[k] for k in keys])
            labels = np.repeat([f"{d}|{m}" for d, m in keys],
                               [len(pool[k]) for k in keys])
            res = pairwise_tukeyhsd(stacked, labels, alpha=0.05)
            td = pd.DataFrame([[str(c) for c in row] for row in
                               res.summary().data[1:]],
                              columns=[str(c) for c in
                                       res.summary().data[0]])
            td["reject"] = td["reject"].isin(["True", "true", True])
            means = {k: pool[k].mean() for k in keys}
            best = max(means, key=means.get)
            bestlab = f"{best[0]}|{best[1]}"
            win = {best}
            for _, row in td.iterrows():
                g1, g2 = str(row["group1"]), str(row["group2"])
                rej = str(row["reject"]) == "True"
                if not rej and g1 == bestlab:
                    win.add(tuple(g2.rsplit("|", 1)))
                elif not rej and g2 == bestlab:
                    win.add(tuple(g1.rsplit("|", 1)))
            for disp, mo in win:
                cell = counts.setdefault(disp, {})
                cell[mo] = cell.get(mo, 0) + 1
    return counts


def cell_text(val):
    if isinstance(val, dict):
        order = {"ST": 0, "MT": 1}
        txt = ", ".join(f"{v} ({k})" for k, v in
                        sorted(val.items(), key=lambda kv: order[kv[0]]))
        return txt or "0"
    return str(val)


def cell_num(v):
    return sum(v.values()) if isinstance(v, dict) else v


SUITES = ["Polaris", "MoleculeACE", "MVC Biogen", "MVC Expansion"]
DEN = {"Polaris": 28, "MoleculeACE": 30, "MVC Biogen": 6,
       "MVC Expansion": 9}


def score_panel(display, panel):
    """panel 'A': full committed pools + TabPFN rows compete (display
    six rows). panel 'B': TabPFN rows excluded from pool AND display."""
    pool_excl = {MON, BIOP} if panel == "B" else set()
    pol = pol_frame(None)
    mac = mac_frame(None)
    pol = pol[~pol.model.isin(pool_excl)]
    mac = mac[~mac.model.isin(pool_excl)]
    m_pol = wtl_from_tukey(pol, "s", True)
    m_mac = wtl_from_tukey(mac, "s", False)
    c_pol, c_mac = ws_counts(m_pol), ws_counts(m_mac)
    arms = ({k: v for k, v in MVC_ARMS.items() if k not in TABPFN_ROWS}
            if panel == "B" else MVC_ARMS)
    bio_c = mvc_counts("biogen", arms)
    exp_c = mvc_counts("expansion", arms)
    rows = {}
    for m in display:
        rows[m] = {"Polaris": c_pol.get(m, 0), "MoleculeACE": c_mac.get(m, 0),
                   "MVC Biogen": bio_c.get(m, {}),
                   "MVC Expansion": exp_c.get(m, {})}
    return rows


def total(r):
    return sum(cell_num(r[s]) for s in SUITES)


GREEN, GOLD, CGRAY = "#1a7a2e", "#f0a500", "#333333"


def shade(frac):
    if frac >= 0.999:
        return GREEN
    if frac >= 0.62:
        return GOLD
    if frac >= 0.40:
        return "#d9ead3"
    if frac >= 0.20:
        return "#fff3cd"
    return "#f8d7da"


def render_panel(ax, rows, order, title, subtitle):
    ncol, nrow = 6, len(order)
    ax.set_xlim(0, 1.0)
    # INVERTED y: y=0 (header) renders at TOP, rows descend from there.
    # (set_ylim(0, X) put the header bar at the bottom — Dec 11 bug.)
    ax.set_ylim(nrow + 1.85, -0.5)
    ax.axis("off")
    widths = np.array([2.75, 1.0, 1.0, 1.15, 1.30, 0.80])
    xs = np.concatenate([[0], np.cumsum(widths / widths.sum())])

    def cx(i):
        return xs[i]

    ax.add_patch(plt.Rectangle((0, 0), 1, 1, color=CGRAY, zorder=0))
    heads = ["", "Polaris\n(of 28)", "MACE\n(of 30)", "MVC Biogen\n(of 6)",
             "MVC Expansion\n(of 9)", "Total"]
    ax.text(0.008, 0.55, title, fontsize=9, fontweight="bold",
            color="white", va="center")
    ax.text(0.008, -0.18, subtitle, fontsize=6.6, color="#666666",
            va="center", clip_on=False)
    for i, h in enumerate(heads[1:], start=1):
        ax.text((cx(i) + cx(i + 1)) / 2, 0.5, h, fontsize=7.5,
                fontweight="bold", color="white", ha="center", va="center")
    top = max(order, key=lambda m: total(rows[m]))
    for ri, m in enumerate(order):
        y = ri + 1.35
        is_top = m == top
        bg = "#e8f5e9" if is_top else ("#f7f7f7" if ri % 2 else "white")
        ax.add_patch(plt.Rectangle((0, y), 1, 1, color=bg, zorder=0))
        ax.text(0.008, y + 0.5, m, fontsize=8.6,
                fontweight="bold" if is_top else "normal", va="center",
                color="#1a4d1f" if is_top else "black")
        for ci, s in enumerate(SUITES, start=1):
            v = rows[m][s]
            n = cell_num(v)
            frac = n / DEN[s]
            ax.add_patch(plt.Rectangle((cx(ci), y), cx(ci + 1) - cx(ci), 1,
                                       color=shade(frac), zorder=1))
            tcol = "white" if frac >= 0.999 else (
                "#3d2b00" if frac >= 0.62 else "black")
            fs = 6.9 if isinstance(v, dict) else 9.5
            ax.text((cx(ci) + cx(ci + 1)) / 2, y + 0.5, cell_text(v),
                    fontsize=fs, ha="center", va="center", color=tcol,
                    fontweight="bold" if is_top else "normal")
        t = total(rows[m])
        ax.add_patch(plt.Rectangle((cx(5), y), cx(6) - cx(5), 1,
                                   color="#c8e6c9" if is_top else "#eeeeee",
                                   zorder=1))
        ax.text((cx(5) + cx(6)) / 2, y + 0.5, str(t), fontsize=10.5,
                ha="center", va="center", fontweight="bold",
                color="#1a4d1f" if is_top else "black")


def main():
    rowsA = score_panel(DISPLAY_ORDER, "A")
    orderA = sorted(DISPLAY_ORDER, key=lambda m: -total(rowsA[m]))
    rowsB = score_panel(TRAINED, "B")
    orderB = sorted(TRAINED, key=lambda m: -total(rowsB[m]))

    fig = plt.figure(figsize=(11.6, 5.6))
    axA = fig.add_axes([0.012, 0.50, 0.976, 0.46])
    axB = fig.add_axes([0.012, 0.075, 0.976, 0.335])
    render_panel(axA, rowsA, orderA,
                 "A · ABSOLUTE BEST — all methods in the pool "
                 "(committed 17-model leaderboard + Monroe/Bio × TabPFN 2.0)",
                 "winner-set = W+T per benchmark (Tukey HSD, alpha 0.05); "
                 "cells show MVC fitting mode; Total = credits over all "
                 "four suites")
    render_panel(axB, rowsB, orderB,
                 "B · BEST REPRESENTATION — TabPFN-based methods EXCLUDED "
                 "from pool and display (fine-tuned encoders only)",
                 "same winner-set rule re-decided in the 4-model trained "
                 "pool: which representation wins head-to-head")
    fig.text(0.012, 0.012,
             "Polaris: 5 seeds (frozen rows) + committed pool means, "
             "min-max rescaled MSE/MAE. MACE: cliff+noncliff RMSE per "
             "seed. MVC: fold-level R^2, ST-vs-ST & MT-vs-MT pools, 25 "
             "folds; one credit per row per pool. Frozen rows: encoder "
             "embeddings + TabPFN 2.0 (no fine-tuning). A answers 'best "
             "method overall', B answers 'best learned representation'.",
             fontsize=6.6, color="#555555", va="bottom")
    fig.savefig(f"{OUT}/wtl_final_two_tables.png", dpi=150,
                bbox_inches="tight", facecolor="white")
    json.dump({"panel_A": rowsA, "panel_B": rowsB},
              open(f"{OUT}/wtl_final_two_tables.json", "w"), indent=1,
              default=str)
    for tag, rows, order in (("A", rowsA, orderA), ("B", rowsB, orderB)):
        print(f"--- panel {tag} ---")
        for m in order:
            print(f"{m:32s}",
                  {s: cell_text(rows[m][s]) for s in SUITES},
                  "Total=", total(rows[m]))
    print("wrote", f"{OUT}/wtl_final_two_tables.png")


if __name__ == "__main__":
    main()
