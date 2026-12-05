#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Master graphical table: rows = models, cols = benchmark suites,
cells = winner-set count (W+T: outright best + Tukey-tied with best).
MVC panels have separate single-task (ST) and multi-task (MT) fitting
arms; models with both show them in one cell as 'a (ST), b (MT)'.
Total column sums the row. '-' = not in that suite's pool.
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

# display name per source key
NAME = {
    "Bio_AtomJEPA_2D": "Bio_AtomJEPA-2D",
    "AtomJEPA_2D": "AtomJEPA-2D (ego)",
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
# MVC arm kinds: single-task vs multi-task fit
MVC_KIND = {"bio2d_st": "ST", "bio2d_mt": "MT",
            "atomjepa2d_st": "ST", "atomjepa2d_mt": "MT",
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
# resolve cells: MVC dicts with a single kind collapse to plain int
for r in rows.values():
    for skey, v in list(r.items()):
        if isinstance(v, dict) and len(v) == 1:
            r[skey] = next(iter(v.values()))
def cell_text(val):
    if isinstance(val, dict):
        parts = [f"{v} ({k})" for k, v in sorted(val.items())]
        return ", ".join(parts)
    return str(val)

def row_total(r):
    t = 0
    for v in r.values():
        if isinstance(v, dict):
            t += sum(v.values())
        else:
            t += v
    return t

order = sorted(rows, key=lambda k: -row_total(rows[k]))

nrow = len(order)
fig, ax = plt.subplots(figsize=(10.2, 0.46 * nrow + 2.5))
ax.axis("off")
hdr = ["Model"] + [f"{lab}\n(of {n})" for _, lab, n in SUITES] + ["Total"]
X0, CW = 2.05, 1.5
for j, h in enumerate(hdr):
    x = 0 if j == 0 else X0 + (j - 1) * CW
    w = X0 - 0.1 if j == 0 else (CW - 0.05 if j < len(hdr) - 1 else CW * 1.1)
    ax.add_patch(plt.Rectangle((x, nrow - 0.85), w, 0.85,
                               facecolor="#2f4858", edgecolor="white"))
    ax.text(x + w / 2, nrow - 0.42, h, ha="center", va="center",
            color="white", fontsize=9.5, fontweight="bold")

def shade(frac):
    return ("#2e7d32" if frac == 1.0 else "#8bc34a" if frac >= 0.85
            else "#dcedc8" if frac >= 0.6 else "#fff9c4" if frac >= 0.35
            else "#ffcdd2" if frac > 0.05 else "#ef9a9a")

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
            fs = 10
        else:
            txt = cell_text(v)
            best = max(v.values()) if isinstance(v, dict) else v
            frac = best / nmax
            bg = shade(frac)
            tc = "white" if frac == 1.0 else "black"
            fs = 8.5 if isinstance(v, dict) else 10
        ax.add_patch(plt.Rectangle((x, y - 0.23), CW - 0.05, 0.46,
                                   facecolor=bg, edgecolor="#cccccc", lw=0.5))
        ax.text(x + (CW - 0.05) / 2, y, txt, ha="center", va="center",
                fontsize=fs, color=tc,
                fontweight="bold" if (top and v is not None) else "normal")
    tot = row_total(r)
    x = X0 + len(SUITES) * CW
    ax.add_patch(plt.Rectangle((x, y - 0.23), CW * 1.1, 0.46,
                               facecolor="#e8eef7" if not top else "#f6e2b0",
                               edgecolor="#cccccc", lw=0.5))
    ax.text(x + CW * 0.55, y, str(tot), ha="center", va="center",
            fontsize=10.5, fontweight="bold" if top else "normal")
ax.set_xlim(-0.05, X0 + (len(SUITES) + 1) * CW * 1.05)
ax.set_ylim(-0.95, nrow + 0.35)
ax.text(0, nrow + 0.1,
        "Winner-set count per suite  —  W + T (outright best + Tukey-tied with best);  '-' = not in that suite's pool",
        fontsize=11, fontweight="bold")
ax.text(0, -0.8,
        "MVC cells show single-task (ST) and multi-task (MT) fitting arms in one row.  "
        "Polaris/MoleculeACE: executed hsd/cliffs notebooks, Dec 4 (Bio in pool), seed-level Tukey HSD.  "
        "MVC: studies/atomjepa2dbio per-endpoint Tukey over 25 folds, suite complete Dec 4.",
        fontsize=7.5, color="#555555")
ax.text(0, -0.5,
        "Total = row sum over all four suites (both MVC arms counted). Sorted by Total.",
        fontsize=7.5, color="#555555")
fig.savefig(f"{OUT}/wtl_master_table.png", dpi=200, bbox_inches="tight")
print("wrote", f"{OUT}/wtl_master_table.png")
for m in order:
    print(f"{m:26s}", {s: cell_text(v) for s, v in rows[m].items()}, "total", row_total(rows[m]))
