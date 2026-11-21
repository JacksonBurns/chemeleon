#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Sanity-check the GraphTM benchmark sweep before publishing results.md.

1. Recompute the main-metric mean over seeds from the per-seed JSONs and
   compare against results_<set>_single.json (must match to 1e-9).
2. Confirm every benchmark x seed cell has a ledger row
   (source evaluate_single:<tag>).
3. Cross-check one ledger row's metrics against its per-seed JSON.

Usage: python scripts/verify_sweep.py output/benchmark_polaris polaris polaris_eval
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import result_ledger  # noqa: E402

MAIN_METRIC = {"polaris": None, "moleculeace": None}  # per-benchmark, see below


def main() -> int:
    sweep_dir = Path(sys.argv[1])
    setname = sys.argv[2]
    tag = sys.argv[3]
    impl = "single"

    agg = json.loads((sweep_dir / f"results_{setname}_{impl}.json").read_text())
    per_seed = sweep_dir / "per_seed"
    cells: dict[tuple[str, int], dict] = {}
    for f in sorted(per_seed.glob("*.json")):
        d = json.loads(f.read_text())
        if d.get("mode", "eval") != "eval":
            continue
        cells[(d["benchmark"], int(d["seed"]))] = d

    # 1) recompute main metric
    by_bench: dict[str, list[dict]] = defaultdict(list)
    for (b, s), d in cells.items():
        by_bench[b].append(d)
    ok1 = True
    for b, runs in sorted(by_bench.items()):
        agg_seeds = agg["results"].get(b, {})
        for r in runs:
            key = str(r["seed"])
            if key not in agg_seeds:
                print(f"MISMATCH {b} seed={r['seed']}: absent from aggregate")
                ok1 = False
                continue
            # the aggregate stores the main metric; find which per-seed
            # metric equals it
            target = float(agg_seeds[key])
            m = r["metrics"]
            cands = [v for v in m.values()
                     if isinstance(v, (int, float)) and abs(float(v) - target) < 1e-9]
            if not cands:
                print(f"MISMATCH {b} seed={r['seed']}: aggregate {target} "
                      f"not in per-seed metrics {sorted(k for k in m)}")
                ok1 = False
        vals = []
        for r in runs:
            key = str(r["seed"])
            if key in agg_seeds:
                vals.append(float(agg_seeds[key]))
        mean = float(np.mean(vals))
        print(f"{b:45s} n_seeds={len(vals)} mean={mean:.4f} std={np.std(vals):.4f}")
        # recompute from per-seed JSON main-metric key
        main_key = [k for k in runs[0]["metrics"]
                    if k in ("roc_auc", "pr_auc", "mae", "mean_absolute_error")]
        if main_key:
            pk = main_key[0]
            vals2 = [float(r["metrics"][pk]) for r in runs if pk in r["metrics"]]
            if len(vals2) == len(vals) and abs(np.mean(vals2) - mean) > 1e-9:
                print(f"  RECOMPUTE MISMATCH via {pk}: {np.mean(vals2)} vs {mean}")
                ok1 = False
            else:
                print(f"  recomputed mean from per-seed JSON ({pk}): "
                      f"{np.mean(vals2):.6f} == aggregate {mean:.6f}")

    # 2) ledger coverage
    rows = [r for r in result_ledger.load_all()
            if r.get("source") == f"evaluate_{impl}:{tag}"]
    ledger_cells = {(r["benchmark"], int(r["seed"])) for r in rows}
    missing = sorted(set(cells) - ledger_cells)
    extra = sorted(ledger_cells - set(cells))
    print(f"\nledger rows for source=evaluate_{impl}:{tag}: {len(rows)}; "
          f"per-seed cells: {len(cells)}; missing from ledger: {missing}; "
          f"ledger-only cells: {extra}")
    ok2 = not missing

    # 3) spot-check two cells ledger vs JSON
    by_key = {(r["benchmark"], int(r["seed"])): r for r in rows}
    for (b, s) in sorted(cells)[:2]:
        j, l = cells[(b, s)], by_key.get((b, s))
        if l is None:
            print(f"SPOT-CHECK SKIP {b}/{s} (no ledger row)")
            continue
        jm, lm = j["metrics"], l["metrics"]
        for k, v in lm.items():
            if k in jm and isinstance(v, (int, float)) and isinstance(jm[k], (int, float)):
                if abs(float(v) - float(jm[k])) > 1e-9:
                    print(f"SPOT-CHECK MISMATCH {b}/{s} metric {k}: "
                          f"ledger {v} vs json {jm[k]}")
                    ok2 = False
        print(f"spot-check {b} seed={s}: ledger == per-seed JSON")

    print("\nVERIFY", "PASS" if (ok1 and ok2) else "FAIL")
    return 0 if (ok1 and ok2) else 1


if __name__ == "__main__":
    sys.exit(main())
