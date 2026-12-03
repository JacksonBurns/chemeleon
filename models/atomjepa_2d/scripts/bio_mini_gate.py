#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""BIO mini gate arithmetic (pre-registered in train2.py; frozen).

bio-mini (output/pretrain_bio_mini/encoder_step5000.pt) vs the ego-684k
baseline on the 6-proxy family, identical protocol (seed 42, max-epochs 20,
driver defaults — scripts/finetune_proxy.sh). PASS iff bio-mini beats ego
on >= 2 of the 6 by MORE THAN 2x the per-proxy seed-noise sigma.

Reads the proxy sweep JSONs written by evaluate.py --out dirs (one JSON per
benchmark with the val metric) — cls: val_auroc (higher-better);
reg: val_mae (lower-better).

Usage:
  ~/miniforge3/envs/chemeleon/bin/python scripts/bio_mini_gate.py \
      --mini output/finetune/proxies_bio_mini \
      --ego  output/finetune/proxies_ego684k
Prints the per-proxy table + PASS/FAIL; exit 0 = PASS, 1 = FAIL.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# frozen thresholds (train2.py docstring): proxy -> (sigma, direction)
SIGMA = {
    "tdcommons/herg": (0.0220, "cls"),
    "tdcommons/ames": (0.0055, "cls"),   # ames is classification (val_auroc)
    "CHEMBL1862_Ki": (0.0217, "reg"),
    "CHEMBL4005_Ki": (0.0321, "reg"),
    "polaris/pkis2-ret-wt-cls-v2": (0.0860, "cls"),
    "tdcommons/pgp-broccatelli": (0.0300, "cls"),  # pgp is classification (val_auroc)
}
METRIC = {"cls": "val_auroc", "reg": "val_mae"}


def read_best(out_dir: Path, bench: str, kind: str) -> float | None:
    """Best metric over evaluate.py per_seed JSON rows for one benchmark
    (row = {"benchmark", "seed", "metrics": {"val_auroc"|"val_mae", ...}});
    cls -> max val_auroc, reg -> min val_mae."""
    metric = METRIC[kind]
    best = None
    files = ((out_dir / "per_seed").glob("*.json")
             if (out_dir / "per_seed").is_dir() else out_dir.glob("*.json"))
    for p in sorted(files):
        try:
            d = json.loads(p.read_text())
        except json.JSONDecodeError:
            continue
        rows = d if isinstance(d, list) else [d]
        for r in rows:
            if r.get("benchmark", r.get("name", "")) != bench:
                continue
            m = r.get("metrics", r)
            v = m.get(metric)
            if not isinstance(v, (int, float)):
                continue
            v = float(v)
            if best is None:
                best = v
            elif kind == "cls":
                best = max(best, v)
            else:
                best = min(best, v)
    return best


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mini", default="output/finetune/proxies_bio_mini")
    ap.add_argument("--ego", default="output/finetune/proxies_ego684k")
    ap.add_argument("--need", type=int, default=2,
                    help="wins required over 2-sigma (pre-registered: 2 of 6)")
    args = ap.parse_args()
    mini, ego = Path(args.mini), Path(args.ego)
    if not mini.is_dir() or not ego.is_dir():
        print(f"missing proxy out dir: {mini} / {ego}", file=sys.stderr)
        return 2

    wins = 0
    print(f"{'proxy':34s} {'ego':>10s} {'mini':>10s} {'delta':>10s} "
          f"{'2sigma':>8s}  win")
    for bench, (sigma, kind) in SIGMA.items():
        metric = METRIC[kind]
        av, bv = read_best(ego, bench, kind), read_best(mini, bench, kind)
        if av is None or bv is None:
            print(f"{bench:34s} {'MISSING' if av is None else av:>10} "
                  f"{'MISSING' if bv is None else bv:>10} "
                  f"{'-':>10} {2*sigma:8.4f}  ?")
            continue
        delta = (bv - av) if kind == "cls" else (av - bv)  # improvement >= 0
        won = delta > 2 * sigma
        wins += int(won)
        print(f"{bench:34s} {av:10.4f} {bv:10.4f} {delta:+10.4f} "
              f"{2*sigma:8.4f}  {'YES' if won else 'no'}")
    verdict = "PASS" if wins >= args.need else "FAIL"
    print(f"wins>{'2-sigma'}: {wins}/6 (need >= {args.need}) -> {verdict}")
    print("On PASS: launch FULL per BIO_RUNBOOK.md. On FAIL: do NOT launch.")
    return 0 if wins >= args.need else 1


if __name__ == "__main__":
    sys.exit(main())
