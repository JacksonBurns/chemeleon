#!/usr/bin/env python
"""Phase-4 digest stats: 58-benchmark pooled avg rank + W/T/L + shuffle verdict.

Reads the analysis md files (hsd/cliffs parsers, verified PASS) for every
model in the pool, plus the Bio sweep's eval and shuffled-42 per-seed JSONs.
CPU only, no GPU, no network. Numbers are printed for BIO_RESULTS.md.
"""
import ast
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]  # repo root
sys.path.insert(0, str(REPO / "models" / "atomjepa_2d" / "scripts"))
from verify_analysis_md import extract_dicts_brace  # noqa: E402

LOWER_BETTER_POL = {"mean_squared_error", "mean_absolute_error"}

# main metric per polaris benchmark, from the bio results json
SWEEP = Path.home() / "chemeleon-working/models/atomjepa_2d/output/finetune_bio/leaderboard_pretrained"


def load_md(d: Path):
    rows = []
    for f in sorted(d.glob("*.md")):
        name = f.stem
        for dct in extract_dicts_brace(f.read_text()):
            for bench, score in dct.items():
                if isinstance(score, dict):
                    for sub, v in score.items():
                        rows.append((name, bench, sub, v))
                else:
                    rows.append((name, bench, "main", score))
    return pd.DataFrame(rows, columns=["model", "benchmark", "sub", "score"])


def main():
    # ---- polaris: per-benchmark main metric; direction-normalize ----
    pj = json.loads((SWEEP / "results_polaris_pretrained.json").read_text())
    mainm = {b: m["main_metric"] for b, m in pj["meta"].items()}
    pol = load_md(REPO / "analysis" / "polaris_results")
    # hsd pool: models with all 28 benchmarks
    cnt = pol.groupby("model").benchmark.nunique()
    pool = [m for m in cnt.index if cnt[m] == 28]
    piv = pol.pivot_table(index="benchmark", columns="model", values="score", aggfunc="mean")
    piv = piv[[m for m in pool]]
    norm = piv.copy()
    for b in piv.index:
        col = piv.loc[b].dropna()
        if len(col) < 2:
            continue
        if mainm.get(b, "") in LOWER_BETTER_POL:
            norm.loc[b] = (col.max() - piv.loc[b]) / (col.max() - col.min())
        # higher-is-better: keep raw
    ranks_p = norm.apply(lambda r: r.rank(ascending=False, method="average"), axis=1)

    # ---- moleculeace: per benchmark combined RMSE (mean of cliff/noncliff
    # over seeds; equal-weight per subtask like cliffs cell 19 without sizes) ----
    mol = load_md(REPO / "analysis" / "moleculeace_results")
    cntm = mol.groupby("model").benchmark.nunique()
    poolm = [m for m in cntm.index if cntm[m] == 30]
    sub = mol.pivot_table(index=["benchmark", "sub"], columns="model", values="score", aggfunc="mean")
    comb = sub.groupby("benchmark").mean()  # cliff+noncliff average
    comb = comb[[m for m in poolm]]
    ranks_m = comb.apply(lambda r: r.rank(ascending=True, method="average"), axis=1)  # rmse: low=1

    # ---- pooled 58 ----
    both = [m for m in pool if m in poolm]
    allr = pd.concat([ranks_p[both], ranks_m[both]], axis=0)
    avg = allr.mean().sort_values()
    print("== pooled avg rank over 58 benchmarks (polaris 28 + MACE 30), n models =", len(both))
    print(avg.round(2).to_string())

    # ---- W/T/L of Bio vs named opponents on 58 benchmark means ----
    def wtl(a, b):
        w = t = l = 0
        for df_, lower_b in ((norm, False), (comb, True)):
            for bench in df_.index:
                if bench in df_.columns.values if False else True:
                    pass
            # handled below
        return w, t, l

    def wtl2(a, b):
        w = l = t = 0
        for bench in ranks_p.index:
            # norm: MSE/MAE rows are min-max scaled so HIGHER = BETTER
            va, vb = norm.loc[bench, a], norm.loc[bench, b]
            if pd.isna(va) or pd.isna(vb):
                continue
            if abs(va - vb) < 1e-12:
                t += 1
            elif va > vb:
                w += 1
            else:
                l += 1
        for bench in ranks_m.index:
            va, vb = comb.loc[bench, a], comb.loc[bench, b]
            if pd.isna(va) or pd.isna(vb):
                continue
            if abs(va - vb) < 1e-12:
                t += 1
            elif va < vb:
                w += 1
            else:
                l += 1
        return w, t, l

    for opp in ["CheMeleon", "Chemprop", "AtomJEPA_2D", "RF_Morgan", "minimol", "fastprop"]:
        w, t, l = wtl2("Bio_AtomJEPA_2D", opp)
        print(f"Bio vs {opp:12s}: {w}W / {t}T / {l}L")

    # ---- shuffle verdict: eval vs shuffled-42 per benchmark ----
    pj_s = json.loads((SWEEP / "results_polaris_pretrained_shuffled.json").read_text())
    mj = json.loads((SWEEP / "results_moleculeace_pretrained.json").read_text())
    mj_s = json.loads((SWEEP / "results_moleculeace_pretrained_shuffled.json").read_text())
    nwin = 0
    tot = 0
    for b, seeds in pj["results"].items():
        ev = np.mean(list(seeds.values()))
        sh = np.mean(list(pj_s["results"][b].values()))
        lb = mainm.get(b, "") in LOWER_BETTER_POL
        better = (ev < sh) if lb else (ev > sh)
        tot += 1
        nwin += 1 if better else 0
    for b, seeds in mj["results"].items():
        ev = np.mean(list(seeds.values()))
        sh = np.mean(list(mj_s["results"][b].values()))
        tot += 1
        nwin += 1 if ev < sh else 0
    print(f"== shuffle-42 control: eval beats shuffled on {nwin}/{tot} benchmarks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
