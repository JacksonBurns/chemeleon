#!/usr/bin/env python
"""Bio-D-MPNN average-rank + W/T/L table vs the published CheMeleon pool.

Reads the summarized bio sweep results_{polaris,moleculeace}_pretrained.json
(shape {benchmark: {seed: main_value}}), the main metric per benchmark from
per_seed JSONs (summarize_benchmarks.collect_meta), and published baselines
from analysis/{polaris,moleculeace}_results/*.md via parse_baseline_md
({bench: {metric: score}}). Ranks all models per benchmark on the MAIN metric
(direction-aware); averages ranks; prints win/tie/loss vs CheMeleon/Chemprop.

Usage: python scripts/bio_avg_rank.py [sweep_dir]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent   # models/atomjepa_2d
REPO = HERE.parents[1]                           # chemeleon-working root
sys.path.insert(0, str(HERE / "scripts"))
from summarize_benchmarks import (  # noqa: E402
    LOWER_BETTER, ANALYSIS, collect_meta, parse_baseline_md,
)

SWEEP = Path(sys.argv[1] if len(sys.argv) > 1
             else HERE / "output/finetune_bio/leaderboard_pretrained")

MAIN_FALLBACK = {"polaris": "roc_auc", "moleculeace": "overall_test_rmse"}


def load_sweep():
    """{bench: (mean_value, set_name)}"""
    out = {}
    for f in SWEEP.glob("results_*_pretrained.json"):
        setn = "polaris" if "polaris" in f.name else "moleculeace"
        d = json.loads(f.read_text())
        for b, seeds in d["results"].items():
            vals = [v for v in seeds.values() if isinstance(v, (int, float))]
            if vals:
                out[b] = (float(np.mean(vals)), setn)
    return out


def main() -> int:
    bio = load_sweep()
    meta = collect_meta(SWEEP / "per_seed")  # bench -> main metric label

    pools: dict[str, dict[str, tuple[float, str]]] = {}
    for setn, files in ANALYSIS.items():
        for model, rel in files.items():
            parsed = parse_baseline_md(REPO / rel)
            for b, metrics in parsed.items():
                mm = meta.get(b) or next(
                    (k for k in MAIN_FALLBACK if k in metrics), None)
                # prefer the sweep's main metric if present
                score = metrics.get(mm)
                if score is None:
                    for cand in ([MAIN_FALLBACK[setn]] if setn in MAIN_FALLBACK else []):
                        if cand in metrics:
                            mm, score = cand, metrics[cand]
                            break
                if score is None:
                    continue
                pools.setdefault(b, {})[model] = (float(score), mm)

    common = sorted(b for b in bio if b in pools)
    print(f"# benchmarks: bio={len(bio)} pool={len(pools)} common={len(common)}")

    models = sorted({m for v in pools.values() for m in v})
    ranks: dict[str, list[float]] = {m: [] for m in models}
    bio_r: list[float] = []
    wt = {"CheMeleon": [0, 0, 0], "Chemprop": [0, 0, 0]}

    for b in common:
        entries = pools[b]
        mm = next(iter(entries.values()))[1]
        lower = mm.lower() in LOWER_BETTER
        vals = [(m, v[0]) for m, v in entries.items()]
        vals.append(("Bio-AtomJEPA-2D", bio[b][0]))
        vals.sort(key=lambda x: x[1], reverse=not lower)
        for i, (m, _v) in enumerate(vals, start=1):
            if m == "Bio-AtomJEPA-2D":
                bio_r.append(i)
            elif m in ranks:
                ranks[m].append(i)
        for ref in ("CheMeleon", "Chemprop"):
            if ref in entries:
                rv = entries[ref][0]
                bv = bio[b][0]
                if bv == rv:
                    wt[ref][1] += 1
                elif (bv < rv) if lower else (bv > rv):
                    wt[ref][0] += 1
                else:
                    wt[ref][2] += 1

    tab = [(m, float(np.mean(v)), len(v)) for m, v in ranks.items() if v]
    if bio_r:
        tab.append(("Bio-AtomJEPA-2D (ours)", float(np.mean(bio_r)), len(bio_r)))
    tab.sort(key=lambda x: x[1])
    print(f"\n## average rank over {len(common)} benchmarks (1 = best)")
    for m, r, n in tab:
        print(f"  {r:6.2f}  (n={n:2d})  {m}")
    print("\n## win/tie/loss on main metric (common benchmarks)")
    for ref, (w, t, l) in wt.items():
        print(f"  vs {ref:10s}: {w}W / {t}T / {l}L  (n={w+t+l})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
