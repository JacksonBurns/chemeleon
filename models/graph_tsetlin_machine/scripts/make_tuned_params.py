#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Build the per-benchmark hyperparameter YAML for the tuned sweep.

Maps hpopt_best.yaml per-family bests onto EVERY benchmark of the task
family (the hpopt proxies are only selection vehicles):
  classification polaris benchmarks -> polaris-cls best
  polaris regression benchmarks     -> polaris-reg best
  moleculeace (all regression)      -> moleculeace-reg best
plus a documented global fallback (aeb6da1-era default) under '__default__'.
Writes a `cls`/`reg` family map consumed by run_benchmark_sweep.py
--params-yaml, embedding the full provenance (which hpopt proxy, gain).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import evaluate as ev  # canonical benchmark lists

import yaml

BEST_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else (HERE / "hpopt_best.yaml")
BEST = yaml.safe_load(BEST_PATH.read_text())
FAM = BEST["per_family_best"]
DET = BEST.get("per_family_best_detail", {})
BASE = BEST["global_default_aeb6da1"]

PARAM_KEYS = ("features", "clauses", "depth", "T", "s", "s_norm",
              "max_included_literals", "hypervector_size", "epochs")
REG_KEYS = PARAM_KEYS + ("n_thresholds", "reg_mode")


def clean(cfg: dict, reg: bool) -> dict:
    cfg = cfg or {}
    keys = REG_KEYS if reg else PARAM_KEYS
    out = {k: cfg[k] for k in keys if cfg.get(k) is not None}
    if reg:
        out.setdefault("reg_mode", "rtm")
        out.setdefault("n_thresholds", 16)
    return out


def main() -> int:
    doc = {
        "provenance": (f"per-task-family hpopt bests from {BEST_PATH.name} "
                       "(internal 80/20 val on proxies); family assignment: "
                       "polaris cls -> polaris-cls, polaris reg -> "
                       "polaris-reg, moleculeace -> moleculeace-reg; "
                       "__default__ = aeb6da1-era global config"),
        "__default__": clean(BASE, reg=True),
        "cls": clean(FAM["polaris-cls"], reg=False),
        "reg": clean(FAM["polaris-reg"], reg=True),
    }
    # moleculeace set: its own family map (the runner uses one yaml per set)
    doc_molace = {
        "provenance": doc["provenance"],
        "__default__": clean(BASE, reg=True),
        "reg": clean(FAM["moleculeace-reg"], reg=True),
        "cls": clean(FAM["moleculeace-reg"], reg=True),  # molace is all-reg
    }
    out = (Path(sys.argv[2]) if len(sys.argv) > 2
           else HERE / "output" / "tuned_params.yaml")
    out_m = (Path(sys.argv[3]) if len(sys.argv) > 3
             else HERE / "output" / "tuned_params_moleculeace.yaml")
    out.write_text(yaml.dump(doc, sort_keys=False))
    out_m.write_text(yaml.dump(doc_molace, sort_keys=False))
    print(f"wrote {out}\n  cls params: {doc['cls']}\n  reg params: {doc['reg']}")
    print(f"wrote {out_m}\n  molace reg params: {doc_molace['reg']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
