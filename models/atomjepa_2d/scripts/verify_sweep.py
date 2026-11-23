#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Sanity-check an Atom-JEPA 2D finetune sweep dir before reporting.

Adapted from models/graph_tsetlin_machine/scripts/verify_sweep.py:
1. recompute the main-metric mean over seeds from per_seed JSONs and compare
   against results_<set>_<impl>.json (1e-9 tolerance);
2. every (benchmark, seed) cell must have a ledger row
   (source=finetune_<impl>:<tag>, extra.section="finetune");
3. spot-check two ledger rows' metrics against their per-seed JSON.

Usage: python scripts/verify_sweep.py output/finetune/main_pretrained polaris pretrained main_pretrain
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import result_ledger  # noqa: E402


def main() -> int:
    sweep_dir = Path(sys.argv[1])
    bset = sys.argv[2] if len(sys.argv) > 2 else "polaris"
    impl = sys.argv[3] if len(sys.argv) > 3 else "pretrained"
    tag = sys.argv[4] if len(sys.argv) > 4 else None

    agg_path = sweep_dir / f"results_{bset}_{impl}.json"
    agg = json.loads(agg_path.read_text())
    per_seed = sweep_dir / "per_seed"
    cells: dict[tuple[str, int], dict] = {}
    for f in sorted(per_seed.glob("*.json")):
        d = json.loads(f.read_text())
        if d.get("mode", "eval") != "eval":
            continue
        # mixed-set run dirs (proxies): only verify this set's cells
        dset = d.get("benchmark_set")
        if dset and dset != bset:
            continue
        cells[(d["benchmark"], int(d["seed"]))] = d

    # 1) aggregate vs per-seed
    ok1 = True
    by_bench: dict[str, list[dict]] = defaultdict(list)
    for (b, s), d in cells.items():
        by_bench[b].append(d)
    for b, runs in sorted(by_bench.items()):
        agg_seeds = agg["results"].get(b, {})
        vals = []
        for r in runs:
            key = str(r["seed"])
            target = agg_seeds.get(key)
            got = r["metrics"].get("main_value")
            if target is None or got is None:
                print(f"MISMATCH {b} seed={key}: aggregate={target} json={got}")
                ok1 = False
                continue
            if abs(float(target) - float(got)) > 1e-9:
                print(f"MISMATCH {b} seed={key}: {target} vs {got}")
                ok1 = False
            vals.append(float(got))
        finite = [v for v in vals if np.isfinite(v)]
        print(f"{b:45s} n_seeds={len(vals)} "
              f"mean={np.mean(finite):.4f} std={np.std(finite):.4f}")

    # 2) ledger coverage
    source = f"finetune_{impl}" + (f":{tag}" if tag else "")
    rows = [r for r in result_ledger.load_all()
            if r.get("source") == source]
    ledger_cells = {(r["benchmark"], int(r["seed"])) for r in rows}
    missing = sorted(set(cells) - ledger_cells)
    print(f"\nledger rows for source={source}: {len(rows)}; cells: {len(cells)}; "
          f"missing from ledger: {missing}")
    ok2 = not missing

    # 3) spot-check
    by_key = {(r["benchmark"], int(r["seed"])): r for r in rows}
    for (b, s) in sorted(cells)[:2]:
        j, l = cells[(b, s)], by_key.get((b, s))
        if l is None:
            continue
        for k, v in j["metrics"].items():
            if isinstance(v, (int, float)) and k in l["metrics"] \
                    and abs(float(v) - float(l["metrics"][k])) > 1e-9:
                print(f"SPOT-CHECK MISMATCH {b}/{s} {k}: json {v} vs ledger {l['metrics'][k]}")
                ok2 = False
        print(f"spot-check {b} seed={s}: ledger == per-seed JSON")

    print("\nVERIFY", "PASS" if (ok1 and ok2) else "FAIL")
    return 0 if (ok1 and ok2) else 1


if __name__ == "__main__":
    sys.exit(main())
