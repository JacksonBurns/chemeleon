#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Master graphical table: rows = models (per suite pool), cols = the four
benchmark suites, cells = winner-set count (W+T: outright best + Tukey-tied
with best) out of the suite size. '-' = model not in that suite's pool.

Source: wtl_summary_tables.json (exact notebook parity)."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "/home/jackson/chemeleon-working/models/atomjepa_2d/output/packets/bio_suite_complete_2026-12-04"
d = json.load(open(f"{OUT}/wtl_summary_tables.json"))

SUITES = [("polaris28", "Polaris-28", 28),
          ("mace30", "MoleculeACE-30", 30),
          ("mvc_biogen", "MVC Biogen-6", 6),
          ("mvc_expansion", "MVC Expansion-9", 9)]

NAME = {
    "Bio_AtomJEPA_2D": "Bio_AtomJEPA-2D",
    "AtomJEPA_2D": "AtomJEPA-2D (ego)",
    "chemeleon": "CheMeleon",
    "chemprop": "Chemprop MT",
    "chemprop_st": "Chemprop ST",
    "monroe": "Monroe + TabPFN 3",
    "lgbm": "LightGBM + Morgan",
    "bio2d_st": "Bio-2D single-task",
    "bio2d_mt": "Bio-2D multi-task",
    "atomjepa2d_st": "ego ATOM-2D single-task",
    "atomjepa2d_mt": "ego ATOM-2D multi-task",
    "Chemprop": "Chemprop MT",
    "Chemprop_Mordred": "Chemprop+Mordred",
    "RF_Morgan_Physchem": "RF-Morgan-Physchem",
    "MLP_PLR_Pretrained": "MLP-PLR-Pretrain",
    "PCA_MLP_Prefitted": "PCA-MLP-Prefit",
}

# rows: display name -> {suite: W+T}; MVC-only arms tagged [MVC]
rows: dict[str, dict] = {}
for m, suites in d.items():
    disp = str(NAME.get(m, m))
    label = disp + ("  [MVC]" if all(k.startswith("mvc") for k in suites) else "")
    rows[label] = {s: (v[0] + v[1]) for s, v in suites.items()}

order = sorted(rows, key=lambda k: -sum(rows[k].values()))

nrow = len(order)
fig, ax = plt.subplots(figsize=(9.6, 0.46 * nrow + 2.4))
ax.axis("off")
hdr = ["Model"] + [f"{lab}\n(of {n})" for _, lab, n in SUITES]
X0, CW = 2.15, 1.35
for j, h in enumerate(hdr):
    x = 0 if j == 0 else X0 + (j - 1) * CW
    w = X0 - 0.1 if j == 0 else CW - 0.05
    ax.add_patch(plt.Rectangle((x, nrow - 0.85), w, 0.85,
                               facecolor="#2f4858", edgecolor="white"))
    ax.text(x + w / 2, nrow - 0.42, h, ha="center", va="center",
            color="white", fontsize=9.5, fontweight="bold")
for i, m in enumerate(order):
    y = nrow - 1.35 - i * 0.46
    r = rows[m]
    top = i == 0
    bg_row = "#f6e2b0" if top else ("#f4f4f4" if i % 2 else "white")
    ax.add_patch(plt.Rectangle((0, y - 0.23), X0 - 0.1, 0.46,
                               facecolor=bg_row, edgecolor="#cccccc", lw=0.5))
    ax.text(0.08, y, m, ha="left", va="center", fontsize=9,
            fontweight="bold" if top else "normal")
    for j, (skey, _, nmax) in enumerate(SUITES):
        v = r.get(skey)
        x = X0 + j * CW
        if v is None:
            bg, txt, tc = ("#fafafa" if i % 2 else "#ffffff"), "-", "#bbbbbb"
        else:
            frac = v / nmax
            bg = ("#2e7d32" if frac == 1.0 else "#8bc34a" if frac >= 0.85
                  else "#dcedc8" if frac >= 0.6 else "#fff9c4" if frac >= 0.35
                  else "#ffcdd2" if frac > 0.05 else "#ef9a9a")
            txt, tc = f"{v}", ("white" if frac == 1.0 else "black")
        ax.add_patch(plt.Rectangle((x, y - 0.23), CW - 0.05, 0.46,
                                   facecolor=bg, edgecolor="#cccccc", lw=0.5))
        ax.text(x + (CW - 0.05) / 2, y, txt, ha="center", va="center",
                fontsize=10.5 if top else 10, color=tc,
                fontweight="bold" if (top and v is not None) else "normal")
ax.set_xlim(-0.05, X0 + len(SUITES) * CW + 0.05)
ax.set_ylim(-0.75, nrow + 0.35)
ax.text(0, nrow + 0.1,
        "Winner-set count per suite  —  W + T (outright best + Tukey-tied with best);  '-' = not in that suite's pool",
        fontsize=11, fontweight="bold")
ax.text(0, -0.55,
        "Polaris/MACE: executed hsd/cliffs notebooks, Dec 4 (Bio in pool), seed-level Tukey HSD.  "
        "MVC: studies/atomjepa2dbio per-endpoint Tukey over 25 folds, suite complete Dec 4.  Sorted by total W+T.",
        fontsize=7.5, color="#555555")
fig.savefig(f"{OUT}/wtl_master_table.png", dpi=200, bbox_inches="tight")
print("wrote", f"{OUT}/wtl_master_table.png")
for m in order:
    print(f"{m:32s}", rows[m], "total", sum(rows[m].values()))
