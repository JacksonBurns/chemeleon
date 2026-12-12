#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""FINAL campaign tables — two panels, all four suites.

STATS POOL = THE ROWS DISPLAYED (Dec 11, Jackson): winner/loser status is
decided ONLY among models shown in each panel.
  Panel A: 6 rows — 4 fine-tuned (Bio, CheMeleon, AtomJEPA-2D, Chemprop)
           + Monroe x TabPFN 2.0 + Bio_AtomJEPA-2D x TabPFN 2.0
  Panel B: the 4 fine-tuned rows only (TabPFN methods out of pool+display).

Protocols: committed machinery (wtl_from_tukey): Polaris-28 seed-level
Tukey (MSE/MAE min-max rescaled, higher better); MACE-30 per-seed
(cliff+noncliff)/2 RMSE lower better; MVC per-endpoint fold-R2 with
ST-vs-ST and MT-vs-MT arms pools, one credit per row per pool.
Total column splits SINGLE-TASK (leaderboards + MVC ST) vs MULTI-TASK
(MVC MT) credits. Shade = credits / column max (top of column = green).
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
TRAINED = ["Bio_AtomJEPA-2D", "CheMeleon", "AtomJEPA-2D", "Chemprop"]
DISPLAY_ORDER = [BIOP, MON] + TRAINED          # panel A rows
TABPFN_ROWS = {MON, BIOP}

POOL4 = {"Bio_AtomJEPA_2D": "Bio_AtomJEPA-2D", "AtomJEPA_2D": "AtomJEPA-2D",
         "chemeleon": "CheMeleon", "chemprop": "Chemprop"}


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
    return pd.DataFrame(res)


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
    den = ((y - y.mean()) ** 2).sum()
    if den == 0:
        return np.nan
    ss = 1 - ((y - yp) ** 2).sum() / den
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
        sub = df[df.endpoint == unit].dropna(subset=["y_true", "y_pred"])
        if len(sub) < 5 or sub.y_true.nunique() < 2:
            continue
        y, yp = sub.y_true.values, sub.y_pred.values
        d2 = ((y - y.mean()) ** 2).sum()
        if d2 == 0:
            continue
        ss = 1 - ((y - yp) ** 2).sum() / d2
        if np.isfinite(ss):
            vals.append(ss)
    return vals


def mvc_counts(ds, arms_map):
    """Per endpoint, ST-vs-ST / MT-vs-MT pools among displayed arms."""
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
            labels = np.repeat([f"{d}||{m}" for d, m in keys],
                               [len(pool[k]) for k in keys])
            res = pairwise_tukeyhsd(stacked, labels, alpha=0.05)
            sd = res.summary()
            td = pd.DataFrame([[str(c) for c in row] for row in sd[1:]],
                              columns=[str(c) for c in sd[0]])
            td["reject"] = td["reject"].isin(["True", "true", True])
            means = {k: pool[k].mean() for k in keys}
            best = max(means, key=means.get)
            bestlab = f"{best[0]}||{best[1]}"
            win = {best}
            for _, row in td.iterrows():
                g1, g2 = str(row["group1"]), str(row["group2"])
                if str(row["reject"]) == "True":
                    continue
                if g1 == bestlab:
                    win.add(tuple(g2.rsplit("||", 1)))
                elif g2 == bestlab:
                    win.add(tuple(g1.rsplit("||", 1)))
            for disp, mo in win:
                counts.setdefault(disp, {}).setdefault(mo, 0)
                counts[disp][mo] += 1
    return counts


def cell_text(val):
    if isinstance(val, dict):
        order = {"ST": 0, "MT": 1}
        txt = ", ".join(f"{v} ({k})" for k, v in
                        sorted(val.items(), key=lambda kv: order.get(kv[0], 9))
                        if v)
        return txt or "0"
    return str(val)


def cell_num(v):
    return sum(v.values()) if isinstance(v, dict) else (v or 0)


def cell_mode(v, mode):
    return v.get(mode, 0) if isinstance(v, dict) else 0


SUITES = ["Polaris", "MoleculeACE", "MVC Biogen", "MVC Expansion"]
DEN = {"Polaris": 28, "MoleculeACE": 30, "MVC Biogen": 6,
       "MVC Expansion": 9}


def score_panel(rows_display):
    """ALL stats computed ONLY among rows_display (self-contained pool)."""
    sset = set(rows_display)
    pol = pd.read_csv(f"{W}/analysis/hsd/source_data.csv")
    pol = pol[["model", "benchmark", "score"]].copy()
    pol["model"] = pol["model"].map(lambda z: POOL4.get(z, z))
    mac = pd.read_csv(f"{W}/analysis/cliffs/source_data.csv")
    mac = mac.sort_values(["model", "benchmark", "subtask"]).copy()
    mac["seed"] = mac.groupby(["model", "benchmark", "subtask"]).cumcount()
    mac_avg = (mac.groupby(["model", "benchmark", "seed"])["score"]
                  .mean().reset_index().rename(columns={"score": "s"}))
    mac_avg["model"] = mac_avg["model"].map(lambda z: POOL4.get(z, z))
    pref = {MON: "results_monroe_v2", BIOP: "results_biopfn2"}
    px, mx = [], []
    for disp in rows_display:
        if disp in pref:
            px += _json_rows(pref[disp], "polaris", disp)
            mx += [{"model": disp, "benchmark": r["benchmark"],
                    "seed": r["seed"], "s": r["score"]}
                   for r in _json_rows(pref[disp], "molace", disp)]
    pol = pd.concat([pol, pd.DataFrame(px)], ignore_index=True)
    pol = pol[pol.model.isin(sset)].dropna(subset=["score"])
    pol["s"] = pol["score"]
    for _b in (MSE_BECH | MAE_BECH):
        _m = pol.benchmark == _b
        _v = pol.loc[_m, "s"]
        if _m.any() and _v.max() > _v.min():
            pol.loc[_m, "s"] = (_v.max() - _v) / (_v.max() - _v.min())
    mac_all = pd.concat([mac_avg, pd.DataFrame(mx)], ignore_index=True)
    mac_all = mac_all[mac_all.model.isin(sset)].dropna(subset=["s"])
    c_pol = ws_counts(wtl_from_tukey(pol, "s", True))
    c_mac = ws_counts(wtl_from_tukey(mac_all, "s", False))
    arms = {k: v for k, v in MVC_ARMS.items() if k in sset}
    bio_c = mvc_counts("biogen", arms)
    exp_c = mvc_counts("expansion", arms)
    rows = {}
    for m in rows_display:
        rows[m] = {"Polaris": c_pol.get(m, 0), "MoleculeACE": c_mac.get(m, 0),
                   "MVC Biogen": bio_c.get(m, {}),
                   "MVC Expansion": exp_c.get(m, {})}
    return rows


def totals_split(r):
    st = cell_num(r["Polaris"]) + cell_num(r["MoleculeACE"])
    st += cell_mode(r["MVC Biogen"], "ST") + cell_mode(r["MVC Expansion"],
                                                       "ST")
    mt = cell_mode(r["MVC Biogen"], "MT") + cell_mode(r["MVC Expansion"],
                                                      "MT")
    return {"ST": st, "MT": mt}


GREEN, GOLD, CGRAY = "#1a7a2e", "#d4a017", "#333333"


def shade(rank):
    """rank 0 = column leader -> green; 1 -> gold; 2 -> light green;
    3 -> light amber; else light red."""
    return [GREEN, GOLD, "#d9ead3", "#fff3cd", "#f8d7da", "#f8d7da"][
        min(rank, 5)]


def render_panel(ax, rows, order, title, subtitle, ncols):
    nrow = len(order)
    widths = np.array([2.55, 0.95, 0.95, 1.05, 1.15, 1.35])
    xs = np.concatenate([[0], np.cumsum(widths / widths.sum())])
    ax.set_xlim(0, 1.0)
    ax.set_ylim(nrow + 1.6, -1.6)   # inverted: header at top
    ax.axis("off")

    # title + subtitle ABOVE the header bar (no overruns)
    ax.text(0.0, -1.45, title, fontsize=9.5, fontweight="bold",
            va="center", color="#222222")
    ax.text(0.0, -0.85, subtitle, fontsize=6.8, va="center",
            color="#666666")

    heads = ["", "Polaris\n(28)", "MACE\n(30)", "MVC\nBio (6)",
             "MVC\nExp (9)", "Total\n(ST / MT)"]
    ax.add_patch(plt.Rectangle((0, -0.55), 1.0, 1.0, color=CGRAY,
                               zorder=0))
    for i, h in enumerate(heads):
        if i == 0:
            continue
        ax.text((xs[i] + xs[i + 1]) / 2, -0.05, h, fontsize=8,
                fontweight="bold", color="white", ha="center",
                va="center")
    # column ranks for shading (by displayed credits)
    ranks = {}
    for s in SUITES:
        vals = sorted({cell_num(rows[m][s]) for m in order}, reverse=True)
        ranks[s] = {v: i for i, v in enumerate(vals)}
    totvals = sorted({sum(totals_split(rows[m]).values()) for m in order},
                     reverse=True)
    totrank = {v: i for i, v in enumerate(totvals)}
    top = max(order, key=lambda m: sum(totals_split(rows[m]).values()))

    for ri, m in enumerate(order):
        y = ri + 0.5
        is_top = m == top
        bg = "#e8f5e9" if is_top else ("#f7f7f7" if ri % 2 else "white")
        ax.add_patch(plt.Rectangle((0, y), 1.0, 1.0, color=bg, zorder=0))
        ax.text(0.006, y + 0.5, m, fontsize=8.8,
                fontweight="bold" if is_top else "normal",
                va="center", color="#1a4d1f" if is_top else "black")
        for ci, s in enumerate(SUITES, start=1):
            v = rows[m][s]
            n = cell_num(v)
            cbg = shade(ranks[s][n])
            ax.add_patch(plt.Rectangle((xs[ci], y), xs[ci + 1] - xs[ci],
                                       1.0, color=cbg, zorder=1))
            tcol = "white" if cbg == GREEN else (
                "#3d2b00" if cbg == GOLD else "black")
            fs = 7.2 if isinstance(v, dict) else 10
            ax.text((xs[ci] + xs[ci + 1]) / 2, y + 0.5, cell_text(v),
                    fontsize=fs, ha="center", va="center", color=tcol,
                    fontweight="bold" if is_top else "normal")
        tv = totals_split(rows[m])
        ttxt = f"{tv['ST']} / {tv['MT']}"
        tbg = shade(totrank[tv["ST"] + tv["MT"]])
        ax.add_patch(plt.Rectangle((xs[5], y), xs[6] - xs[5], 1.0,
                                   color=tbg, zorder=1))
        ax.text((xs[5] + xs[6]) / 2, y + 0.5, ttxt, fontsize=10,
                ha="center", va="center",
                color="white" if tbg == GREEN else "black",
                fontweight="bold" if is_top else "normal")


def main():
    rowsA = score_panel(DISPLAY_ORDER)
    orderA = sorted(DISPLAY_ORDER,
                    key=lambda m: -sum(totals_split(rowsA[m]).values()))
    rowsB = score_panel(TRAINED)
    orderB = sorted(TRAINED,
                    key=lambda m: -sum(totals_split(rowsB[m]).values()))

    fig = plt.figure(figsize=(11.4, 6.4))
    axA = fig.add_axes([0.02, 0.475, 0.96, 0.40])
    axB = fig.add_axes([0.02, 0.075, 0.96, 0.30])
    render_panel(
        axA, rowsA, orderA,
        "A · ABSOLUTE BEST — all methods shown compete in one pool",
        "W+T winner-set per benchmark, Tukey HSD alpha 0.05, computed ONLY "
        "among the six rows displayed; MVC cells show fitting mode; Total = "
        "single-task / multi-task credits", 6)
    render_panel(
        axB, rowsB, orderB,
        "B · BEST REPRESENTATION — fine-tuned encoders only "
        "(TabPFN methods out of pool and display)",
        "same protocol, pool = the four rows displayed; this is the "
        "representation head-to-head", 6)
    fig.text(0.02, 0.012,
             "Polaris: min-max rescaled MSE/MAE, seed-level Tukey (frozen "
             "rows 5 seeds; fine-tuned rows published seed detail). "
             "MACE: (cliff+noncliff)/2 RMSE per seed, lower better. MVC: "
             "fold-level R^2, ST-vs-ST & MT-vs-MT pools, 25 folds; ties "
             "give multiple credits per endpoint (W+T semantics). Shading: "
             "green=column leader, gold=2nd, light-green=3rd.",
             fontsize=6.6, color="#555555", va="bottom")
    fig.savefig(f"{OUT}/wtl_final_two_tables.png", dpi=150,
                bbox_inches="tight", facecolor="white")
    json.dump({"panel_A": rowsA, "panel_B": rowsB},
              open(f"{OUT}/wtl_final_two_tables.json", "w"), indent=1,
              default=str)
    for tag, rows, order in (("A", rowsA, orderA), ("B", rowsB, orderB)):
        print(f"--- panel {tag} ---")
        for m in order:
            tv = totals_split(rows[m])
            print(f"{m:30s}", {s: cell_text(rows[m][s]) for s in SUITES},
                  f"Total ST/MT = {tv['ST']}/{tv['MT']}")
    print("wrote", f"{OUT}/wtl_final_two_tables.png")


if __name__ == "__main__":
    main()
