#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Master graphical table: rows = models, cols = benchmark suites,
cells = winner-set count (W+T: outright best + Tukey-tied with best).
MVC panels have separate single-task (ST) and multi-task (MT) fitting
arms; models with both show them in one cell as 'a (ST), b (MT)'.
Total column sums the row ONLY for models present in all four suites
(partial coverage -> '-' : row sums are not comparable). '-' in a cell
= not in that suite's pool.
Source: wtl_summary_tables.json (exact notebook parity)."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "/home/jackson/chemeleon-working/models/atomjepa_2d/output/packets/bio_suite_complete_2026-12-04"
d = json.load(open(f"{OUT}/wtl_summary_tables.json"))

SUITES = [("polaris28", "Polaris", 28),
          ("mace30", "MoleculeACE", 30),
          ("mvc_biogen", "MVC Biogen", 6),
          ("mvc_expansion", "MVC Expansion", 9)]

NAME = {
    "Bio_AtomJEPA_2D": "Bio_AtomJEPA-2D",
    "AtomJEPA_2D": "AtomJEPA-2D (ego)",
    "GRIT_JEPA_2D": "GRIT-JEPA-2D (joint)",
    "GRIT_JEPA_BIO": "GRIT-JEPA-2D (bio)",
    "grit2d_st": "GRIT-JEPA-2D (joint)",
    "chemeleon": "CheMeleon",
    "chemprop": "Chemprop",
    "chemprop_st": "Chemprop",
    "monroe": "Monroe + TabPFN 3",
    "lgbm": "LightGBM + Morgan",
    "bio2d_st": "Bio_AtomJEPA-2D",
    "bio2d_mt": "Bio_AtomJEPA-2D",
    "atomjepa2d_st": "AtomJEPA-2D (ego)",
    "atomjepa2d_mt": "AtomJEPA-2D (ego)",
    "Chemprop_Mordred": "Chemprop+Mordred",
    "RF_Morgan_Physchem": "RF-Morgan-Physchem",
    "MLP_PLR_Pretrained": "MLP-PLR-Pretrain",
    "PCA_MLP_Prefitted": "PCA-MLP-Prefit",
}
MVC_KIND = {"bio2d_st": "ST", "bio2d_mt": "MT",
            "atomjepa2d_st": "ST", "atomjepa2d_mt": "MT",
            "grit2d_st": "ST",
            "chemeleon": "MT", "chemprop": "MT", "chemprop_st": "ST",
            "monroe": "ST", "lgbm": "ST"}

# rows[name][suite] = int (leaderboards) OR {kind: int} (MVC arms)
rows: dict[str, dict] = {}
for m, suites in d.items():
    disp = str(NAME.get(m, m))
    for skey, v in suites.items():
        n = v[0] + v[1]
        if skey.startswith("mvc") and m in MVC_KIND:
            cell = rows.setdefault(disp, {}).setdefault(skey, {})
            cell[MVC_KIND[m]] = n
        else:
            rows.setdefault(disp, {})[skey] = n
for r in rows.values():
    for skey, v in list(r.items()):
        if isinstance(v, dict) and len(v) == 1:
            r[skey] = next(iter(v.values()))


def cell_text(val):
    if isinstance(val, dict):
        return ", ".join(f"{v} ({k})" for k, v in sorted(val.items()))
    return str(val)


def row_total(r):
    """Sum of winner-set counts; None if any suite is missing (partial
    coverage across pools makes totals non-comparable)."""
    if any(r.get(skey) is None for skey, _, _ in SUITES):
        return None
    t = 0
    for v in r.values():
        t += sum(v.values()) if isinstance(v, dict) else v
    return t


# sort: comparable totals first (desc), then partial rows by max single-suite
# winner-set count
order = sorted(
    rows,
    key=lambda k: (row_total(rows[k]) is None,
                   -(row_total(rows[k]) or 0),
                   -max((sum(v.values()) if isinstance(v, dict) else v)
                        for v in rows[k].values())),
)

# ---------- layout ----------
S = 0.52            # row spacing
HH = 0.8            # header bar height
X0, CW = 2.05, 1.5  # model-col width, cell width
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

hdr = ["Model"] + [f"{lab}\n(of {n})" for _, lab, n in SUITES] + ["Total"]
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
    for j, (skey, _, nmax) in enumerate(SUITES):
        v = r.get(skey)
        x = X0 + j * CW
        if v is None:
            bg, txt, tc, fs = ("#fafafa" if i % 2 else "#ffffff"), "-", "#bbbbbb", 9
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
                               facecolor="#e8eef7" if not top else "#f6e2b0",
                               edgecolor="#cccccc", lw=0.5))
    ax.text(x + (CW - 0.05) / 2, y, str(tot) if tot is not None else "-",
            ha="center", va="center", fontsize=9.5,
            color="black" if tot is not None else "#999999",
            fontweight="bold" if top and tot is not None else "normal")

ax.text(0, title_y,
        "Winner-set count per suite  —  W + T (outright best + Tukey-tied with best);  '-' = not in that suite's pool",
        fontsize=10.5, fontweight="bold", va="center")
ax.text(0, foot1_y,
        "MVC cells: single-task (ST) and multi-task (MT) fitting arms in one row.  "
        "Polaris/MoleculeACE: hsd/cliffs notebooks (Dec 4, Bio in pool), seed-level Tukey HSD.  "
        "MVC: studies/atomjepa2dbio per-endpoint Tukey, 25 folds.",
        fontsize=7.3, color="#555555", va="center")
ax.text(0, foot2_y,
        "Total counts ONLY rows present in all four suites; rows with '-' cells are pool-fragments and are sorted below (by best single suite).",
        fontsize=7.3, color="#555555", va="center")
fig.savefig(f"{OUT}/wtl_master_table.png", dpi=200, bbox_inches="tight",
            pad_inches=0.15)
print("wrote", f"{OUT}/wtl_master_table.png")
for m in order:
    print(f"{m:26s}", {s: cell_text(v) for s, v in rows[m].items()},
          "total", row_total(rows[m]))
