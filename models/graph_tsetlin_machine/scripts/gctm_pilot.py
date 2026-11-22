#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GCTM hidden-test pilots (evaluate.py protocol, seed 42).

Runs evaluate.py --impl gctm as a subprocess per benchmark with the
VALIDATED dev-proxy config for that benchmark (scripts/gctm_validate.cfg_for
— clauses/epochs/n_thresholds/max_nodes), sweep-tag 'gctm-pilot' (ledger
source 'evaluate_gctm:gctm-pilot'). Strictly sequential (CPU box); logs to
output/gctm/pilot_<benchmark>.log.

Gate: only run after the dev decision gate passes (output/gctm/table.md).

Usage:
  python scripts/gctm_pilot.py                    # dili bbb herg lipo 1862 4005
  python scripts/gctm_pilot.py --benchmarks tdcommons/dili CHEMBL1862_Ki
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

from gctm_validate import cfg_for, proxy_task  # noqa: E402

DEFAULT_BENCH = ("tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg",
                 "tdcommons/lipophilicity-astrazeneca",
                 "CHEMBL1862_Ki", "CHEMBL4005_Ki")


def bset_of(b: str) -> str:
    return "moleculeace" if b.startswith("CHEMBL") else "polaris"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmarks", nargs="+", default=list(DEFAULT_BENCH))
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    out_root = HERE / "output" / "gctm"
    out_root.mkdir(parents=True, exist_ok=True)
    log = out_root / "pilot.log"
    for b in a.benchmarks:
        cfg = cfg_for(b, proxy_task(b))
        env = dict(os.environ,
                   BENCHMARK_SET=bset_of(b),
                   TM_CLAUSES=str(cfg["n_clauses"]),
                   TM_T=str(cfg["T"]), TM_S=str(cfg["s"]),
                   TM_EPOCHS=str(cfg["epochs"]),
                   TM_NTHRESH=str(cfg.get("n_thresholds", 3)),
                   TM_GCTM_PATCH=str(cfg["patch_dim"][0]),
                   TM_GCTM_W=str(cfg["max_nodes"]),
                   TM_IMPL="gctm", TM_GCTM_HEAD="readout",
                   TM_FEATURES="gctm")
        cmd = [sys.executable, str(HERE / "evaluate.py"),
               str(out_root / f"pilot_{b.replace('/', '_')}"),
               "--impl", "gctm", "--benchmarks", b,
               "--seeds", str(a.seed),
               "--clauses", str(cfg["n_clauses"]),
               "--T", str(cfg["T"]), "--s", str(cfg["s"]),
               "--epochs", str(cfg["epochs"]),
               "--max-included-literals", str(cfg["max_included_literals"]),
               "--gctm-patch", str(cfg["patch_dim"][0]),
               "--gctm-max-nodes", str(cfg["max_nodes"]),
               "--n-thresholds", str(cfg.get("n_thresholds", 3)),
               "--gctm-head", "readout", "--head-features", "all",
               "--sweep-tag", "gctm-pilot"]
        with log.open("a") as lf:
            lf.write(f"=== pilot {b} cfg={ {k: cfg[k] for k in ('n_clauses', 'epochs', 'max_nodes')} } "
                     f"{__import__('datetime').datetime.now()} ===\n")
            lf.flush()
        r = subprocess.run(cmd, env=env, cwd=str(HERE),
                           stdout=(out_root / f"pilot_{b.replace('/', '_')}.log").open("w"),
                           stderr=subprocess.STDOUT)
        with log.open("a") as lf:
            lf.write(f"=== pilot {b} rc={r.returncode} "
                     f"{__import__('datetime').datetime.now()} ===\n")
            lf.flush()
        print(f"[pilot] {b} rc={r.returncode}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
