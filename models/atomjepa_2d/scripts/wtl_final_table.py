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
import sys
from pathlib import Path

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
BIOV2 = "Bio_AtomJEPA-2D-v2 + TabPFN 2.0"   # global-JEPA swing (Dec 12)
TRAINED = ["Bio_AtomJEPA-2D", "CheMeleon", "AtomJEPA-2D", "Chemprop"]
DISPLAY_ORDER = [BIOV2, BIOP, MON] + TRAINED   # panel A rows
TABPFN_ROWS = {MON, BIOP, BIOV2}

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
    BIOV2: [("ST", "bio2d_v2")],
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


def mvc_counts(ds, arms_map, return_wins=False):
    """Per endpoint: ONE pool of every arm that regresses it — all ST
    arms + every multitask model's prediction for that endpoint. A
    backbone with both modes competes twice (by design); the winner
    set credits each winning ARM, and the table cell reports the two
    mode counts of its row separately."""
    counts = {}
    wins = {}
    evaluated = set()   # (disp, mode) arms with >=1 full 25-fold endpoint
    for unit in MVC_ENDPOINTS[ds]:
        pool = {}
        for disp, meths in arms_map.items():
            for mo, meth in meths:
                vals = _arm_vals(ds, meth, unit)
                if len(vals) == 25:
                    pool[(disp, mo)] = np.array(vals)
        if len(pool) < 2:
            continue
        evaluated |= set(pool)
        # seed every evaluated arm to 0 BEFORE increments: a real 0
        # (in pool, no winner-set credits) must render as "0 (mode)",
        # never as the not-evaluated dash.
        for disp, mo in pool:
            counts.setdefault(disp, {}).setdefault(mo, 0)
        keys = sorted(pool)
        stacked = np.concatenate([pool[k] for k in keys])
        labels = np.repeat([f"{d}||{m}" for d, m in keys],
                           [len(pool[k]) for k in keys])  # arm-level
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
            counts[disp][mo] += 1
        wins[unit] = (win, pool, means)
    del evaluated
    if return_wins:
        return counts, wins
    return counts


def mvc_strips(ds, arms_map, out_png):
    """Per-endpoint Tukey HSD on the UNIFIED candidate pool: every ST
    arm + every MT arm's per-endpoint predictions (dual-mode backbones
    compete twice). Committed study style via model_comparison.
    make_tukey_plot: blue = best, grey = indistinguishable from best,
    red = significantly worse (simultaneous CIs)."""
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(Path.home() / "src/model-validation-central/"
                           "studies/grit2dbio"))
    from model_comparison import make_tukey_plot

    SHORT = {"Bio_AtomJEPA-2D": "Bio2D",
             "Bio_AtomJEPA-2D + TabPFN 2.0": "Bio2D+PFN",
             "Monroe + TabPFN 2.0": "Monroe+PFN",
             "CheMeleon": "CheMeleon", "AtomJEPA-2D": "AtomJEPA",
             "Chemprop": "Chemprop"}

    def arms_for(unit):
        out = []
        for d, mm in arms_map.items():
            for mo, meth in mm:
                vals = _arm_vals(ds, meth, unit)
                if len(vals) == 25:
                    out.append((f"{SHORT.get(d, d)} ({mo})", vals))
        return out

    eps = [u for u in MVC_ENDPOINTS[ds] if len(arms_for(u)) >= 2]
    ncol = 2
    nrow = int(np.ceil(len(eps) / ncol))
    fig, axes = plt.subplots(nrow, ncol,
                             figsize=(7.4 * ncol, 6.6 * nrow),
                             squeeze=False)
    for i, unit in enumerate(eps):
        ax = axes[i // ncol][i % ncol]
        arms = arms_for(unit)
        df = pd.concat([pd.DataFrame({"method": nm, "r2": v})
                        for nm, v in arms], ignore_index=True)
        make_tukey_plot(df, "r2", higher_is_better=True, ax=ax,
                        title=f"{unit}   ({len(arms)} candidate arms)")
        ax.tick_params(labelsize=10.5)
        for lab in ax.get_yticklabels():
            lab.set_fontsize(10)
        ax.set_xlabel("mean difference vs best (fold R$^2$)", fontsize=10)
        ax.title.set_fontsize(11.5)
    for j in range(len(eps), nrow * ncol):
        axes[j // ncol][j % ncol].axis("off")
    fig.suptitle(
        f"MVC {ds} \u2014 Tukey HSD per endpoint, ONE unified pool: all ST "
        "arms + every MT arm\u2019s endpoint predictions (a dual-mode "
        "backbone competes twice).  blue = best \u00b7 grey = "
        "indistinguishable \u00b7 red = significantly worse",
        fontsize=13)
    # statsmodels plot_simultaneous (inside make_tukey_plot) RESETS the
    # parent figure to 10x6 on every call -- re-impose AFTER drawing:
    fig.set_size_inches(7.4 * ncol, 6.9 * nrow, forward=True)
    fig.tight_layout(rect=[0, 0.006, 1, 0.952], h_pad=4.5, w_pad=3.5)
    fig.savefig(out_png, dpi=170, facecolor="white")
    plt.close(fig)
    print("wrote", out_png)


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
    pref = {MON: "results_monroe_v2", BIOP: "results_biopfn2",
            BIOV2: "results_biov2"}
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


def render_panel_plottable(ax, rows, order, title, subtitle):
    """Typeset table via plottable: header on top, solid cell borders,
    no color grading. Total = credits split ST/MT; un-evaluated mode = -."""
    from plottable import ColumnDefinition, Table

    def mvc_cell(m, suite):
        v = rows[m][suite]
        if not isinstance(v, dict) or not v:
            return "\u2013"
        return ", ".join(f"{v[k]} ({k})" for k in ("ST", "MT") if k in v)

    def lb_cell(m):
        return str(rows[m]["Polaris"] + rows[m]["MoleculeACE"])

    df = pd.DataFrame({
        "Model": order,
        "Polaris\n(of 28)": [str(rows[m]["Polaris"]) for m in order],
        "MACE\n(of 30)": [str(rows[m]["MoleculeACE"]) for m in order],
        "Leaderboard\n(of 58)": [lb_cell(m) for m in order],
        "MVC Biogen\n(of 6)": [mvc_cell(m, "MVC Biogen") for m in order],
        "MVC Expansion\n(of 9)": [mvc_cell(m, "MVC Expansion")
                                   for m in order],
    })
    cols = list(df.columns)
    t = Table(
        df, ax=ax,
        columns=cols,
        column_definitions=[
            ColumnDefinition(c, width=w)
            for c, w in zip(cols, [2.55, 0.95, 0.95, 1.05, 1.15, 1.25])
        ],
        textprops={"fontsize": 9.0, "ha": "center", "va": "center"},
        cell_kw={"edgecolor": "#8f959c", "linewidth": 0.8,
                 "facecolor": "white"},
        col_label_cell_kw={"facecolor": "#2b2b2b", "edgecolor": "#8f959c",
                           "linewidth": 0.8},
        row_dividers=True,
        col_label_divider=True,
        col_label_divider_kw={"linewidth": 1.4, "color": "#2b2b2b"},
        row_divider_kw={"linewidth": 0.8, "color": "#8f959c"},
        column_border_kw={"linewidth": 0.8, "edgecolor": "#8f959c"},
    )
    # header labels: white bold on dark bar; model column left-aligned;
    # leader row + names bold
    for c in t.col_label_row.cells:
        c.text.set_color("white")
        c.text.set_fontweight("bold")
        c.text.set_fontsize(8.2)
    for cname in t.columns:
        col = t.get_column(cname)
        for i, cell in enumerate(col.cells):
            if col.index == 0:
                cell.text.set_ha("left")
            cell.text.set_fontweight("bold" if (i == 0 or col.index == 0)
                                     else "normal")
    ax.set_title(title, fontsize=11, fontweight="bold", pad=16,
                 loc="left")
    ax.text(0.0, -1.15, subtitle, fontsize=7.2, color="#666666",
            transform=ax.transData)
    ax.axis("off")


def main():
    rowsA = score_panel(DISPLAY_ORDER)
    rowsB = score_panel(TRAINED)

    def lbkey(rows):
        return lambda m: -(rows[m]["Polaris"] + rows[m]["MoleculeACE"])

    orderA = sorted(DISPLAY_ORDER, key=lbkey(rowsA))
    orderB = sorted(TRAINED, key=lbkey(rowsB))

    fig = plt.figure(figsize=(11.0, 6.6))
    axA = fig.add_axes([0.03, 0.50, 0.94, 0.40])
    axB = fig.add_axes([0.03, 0.10, 0.94, 0.30])
    render_panel_plottable(
        axA, rowsA, orderA,
        "A \u00b7 ABSOLUTE BEST \u2014 ranked by leaderboard winner-set "
        "credits (Polaris+MACE, of 58)",
        "W+T winner-set per benchmark (Tukey HSD \u03b1=0.05), computed ONLY "
        "among the six rows displayed. MVC: all arms competing per endpoint "
        "share ONE pool (ST arms + each MT model's endpoint predictions); "
        "(ST)/(MT) credits attribute to the winning arm, \u2013 = not "
        "evaluated that way. MVC excluded from the ranking: separate unit "
        "(fold-level R\u00b2).")
    render_panel_plottable(
        axB, rowsB, orderB,
        "B \u00b7 BEST REPRESENTATION \u2014 fine-tuned encoders only "
        "(TabPFN methods out of pool and display)",
        "same protocol; pool = the four rows displayed. (ST)/(MT) = fitting "
        "mode of the shared backbone; \u2013 = not evaluated. Ranking axis: "
        "leaderboard credits only.")
    fig.text(0.02, 0.012,
             "Polaris: min-max rescaled MSE/MAE, seed-level Tukey (frozen "
             "rows 5 seeds; fine-tuned rows published seed detail). "
             "MACE: (cliff+noncliff)/2 RMSE per seed, lower better. MVC: "
             "fold-level R^2, 25 folds; unified per-endpoint pool (all ST "
             "arms + MT endpoint arms; dual-mode backbones compete twice); "
             "ties give multiple credits per endpoint (W+T semantics). Leaderboard "
             "and MVC rows are scored in their own pools and units; totals "
             "are not summed across them.",
             fontsize=6.6, color="#555555", va="bottom")
    fig.savefig(f"{OUT}/wtl_final_two_tables.png", dpi=150,
                bbox_inches="tight", facecolor="white")
    armsA = {k: v for k, v in MVC_ARMS.items() if k in set(DISPLAY_ORDER)}
    for ds in ("biogen", "expansion"):
        mvc_strips(ds, armsA, f"{OUT}/wtl_tukey_grids_mvc_{ds}.png")
    json.dump({"panel_A": rowsA, "panel_B": rowsB},
              open(f"{OUT}/wtl_final_two_tables.json", "w"), indent=1,
              default=str)
    for tag, rows, order in (("A", rowsA, orderA), ("B", rowsB, orderB)):
        print(f"--- panel {tag} ---")
        for m in order:
            tv = totals_split(rows[m])
            print(f"{m:30s}", {s: cell_text(rows[m][s]) for s in SUITES},
                  f"Leaderboard = {rows[m]['Polaris'] + rows[m]['MoleculeACE']}"
                  f"/58 (Total ST/MT audit only: {tv['ST']}/{tv['MT']})")
    print("wrote", f"{OUT}/wtl_final_two_tables.png")


if __name__ == "__main__":
    main()
