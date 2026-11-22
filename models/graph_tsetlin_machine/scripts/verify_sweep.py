#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Sanity-check the GraphTM benchmark sweep before publishing results.md.

1. Recompute the main-metric mean over seeds from the per-seed JSONs and
   compare against results_<set>_single.json (must match to 1e-9).
2. Confirm every benchmark x seed cell has a ledger row
   (source evaluate_single:<tag>).
3. Cross-check one ledger row's metrics against its per-seed JSON.

Usage: python scripts/verify_sweep.py output/benchmark_polaris polaris polaris_eval [impl]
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
    impl = sys.argv[4] if len(sys.argv) > 4 else "single"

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
        main_key = None
        for r in runs:
            key = str(r["seed"])
            if key not in agg_seeds:
                print(f"MISMATCH {b} seed={r['seed']}: absent from aggregate")
                ok1 = False
                continue
            target = float(agg_seeds[key])
            m = r["metrics"]
            # the aggregate stores the benchmark's MAIN metric: the per-seed
            # metric whose value equals it (NaN-aware: polaris main metric
            # differs per benchmark, roc_auc/pr_auc/mae/spearmanr)
            if np.isnan(target):
                match = [k for k, v in m.items()
                         if isinstance(v, (int, float)) and np.isnan(float(v))]
            else:
                match = [k for k, v in m.items()
                         if isinstance(v, (int, float))
                         and abs(float(v) - target) < 1e-9]
            if not match:
                print(f"MISMATCH {b} seed={r['seed']}: aggregate {target} "
                      f"not in per-seed metrics {sorted(m)}")
                ok1 = False
                continue
            if main_key is None:
                main_key = match[0]
        vals = [float(agg_seeds[str(r["seed"])]) for r in runs
                if str(r["seed"]) in agg_seeds]
        finite = [v for v in vals if np.isfinite(v)]
        mean = float(np.mean(finite))
        print(f"{b:45s} main={main_key} n_seeds={len(vals)} "
              f"n_finite={len(finite)} mean={mean:.4f} std={np.std(finite):.4f}")
        if main_key is not None:
            vals2 = [float(r["metrics"][main_key]) for r in runs
                     if main_key in r["metrics"]]
            finite2 = [v for v in vals2 if np.isfinite(v)]
            if len(finite2) == len(finite) and abs(np.mean(finite2) - mean) > 1e-9:
                print(f"  RECOMPUTE MISMATCH via {main_key}: "
                      f"{np.mean(finite2)} vs {mean}")
                ok1 = False
            elif len(finite2) != len(finite):
                print(f"  RECOMPUTE MISMATCH via {main_key}: finite-count "
                      f"{len(finite2)} != {len(finite)}")
                ok1 = False
            else:
                print(f"  recomputed mean from per-seed JSON ({main_key}): "
                      f"{np.mean(finite2):.6f} == aggregate {mean:.6f}")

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
