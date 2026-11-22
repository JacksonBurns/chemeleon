#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Validate the FROZEN per-family two-stage sweep configs on the dev proxies.

Protocol (same internal 80/20 train/val split of TRAIN as two_stage_validate
/ hpopt — the polaris hidden test is never touched): for each proxy of a
family, fit stage 1 at the frozen family stage-1 config (cached to
output/twostage/firing_*.npz), score the frozen head/encoding cell, its
shuffled-stage2 control, and the single-stage val of the same fit, at seeds
42 and 117.

Validation rules (task spec):
  cls family: must win (val AUC > single-stage family-best baseline
      BASELINE_VAL) on >=2/3 of dili/bbb/herg at BOTH seeds;
  polaris-reg: must win lipo (val MAE < baseline) at both seeds;
  moleculeace-reg: must win >=2/3 of 1862/4005/234 at both seeds (the
      candidate head/encoding is the one with more proxy wins).

Cells append to output/twostage/freeze.jsonl (resumable). Strictly
sequential; one GPU job at a time.

Usage:
  python scripts/twostage_config_freeze.py            # all families, 2 seeds
  python scripts/twostage_config_freeze.py --family cls --seed 42
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent      # models/graph_tsetlin_machine
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

import hpopt  # noqa: E402
from two_stage_validate import (  # noqa: E402
    BASELINE_VAL, CLS_PROXIES, append_cell, load_cells, proxy_task,
    get_stage1, score_stage2, cls_auc,
)

OUT_DIR = HERE / "output" / "twostage"
FREEZE_YAML = HERE / "twostage_sweep_config.yaml"

# ---- frozen family configs (see twostage_sweep_config.yaml provenance) ----
FROZEN = {
    "cls": dict(
        proxies=("tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg"),
        stage1=dict(features="rich,xtra1", clauses=2000, depth=2, T=200,
                    s=2.0, s_norm=1.0, max_included_literals=8,
                    hypervector_size=256, epochs=25),
        head="logistic", encoding="full-binary", head_features="all",
    ),
    "polaris-reg": dict(
        proxies=("tdcommons/lipophilicity-astrazeneca",),
        stage1=dict(features="rich,xtra1,gnode", clauses=2000, depth=2, T=200,
                    s=1.0, s_norm=0.2, max_included_literals=8,
                    hypervector_size=256, epochs=25, n_thresholds=24),
        head="ridge", encoding="full-binary", head_features="all",
    ),
    "moleculeace-reg": dict(
        proxies=("CHEMBL1862_Ki", "CHEMBL4005_Ki", "CHEMBL234_Ki"),
        stage1=dict(features="rich", clauses=2000, depth=2, T=1000,
                    s=1.0, s_norm=1.0, max_included_literals=8,
                    hypervector_size=128, epochs=25, n_thresholds=16),
        # two candidate encodings: full-binary wins 4005/234, counts wins 1862
        head="ridge",
        encodings=(("full-binary", "all"), ("counts-thermometer", "counts")),
    ),
}
SEEDS = (42, 117)


def stage1_cfg_for(proxy: str, fam: str) -> dict:
    cfg = dict(FROZEN[fam]["stage1"])
    if proxy_task(proxy) == "classification":
        cfg.pop("n_thresholds", None)
    return cfg


def run_cell(proxy: str, fam: str, head: str, encoding: str, hf: str,
             seed: int, control: bool = False):
    task = proxy_task(proxy)
    import two_stage_validate as tsv
    tsv.st_task_cache[0] = task
    cfg = stage1_cfg_for(proxy, fam)
    fam_key, _t, smiles, y = hpopt.load_proxy(proxy)
    tr_s, tr_y, va_s, va_y = hpopt.internal_split(smiles, y, task)
    from rdkit import Chem
    k1 = np.array([Chem.MolFromSmiles(s) is not None for s in tr_s])
    tr_s, tr_y = np.asarray(tr_s)[k1], np.asarray(tr_y)[k1]
    k2 = np.array([Chem.MolFromSmiles(s) is not None for s in va_s])
    va_s, va_y = np.asarray(va_s)[k2], np.asarray(va_y)[k2]
    st = get_stage1(proxy, task, cfg, tr_s, tr_y, va_s, va_y, seed)
    mode = "shuffled_stage2" if control else "eval"
    y_tr = (np.random.RandomState(seed).permutation(np.asarray(tr_y))
            if control else tr_y)
    ck = (proxy, cfg["depth"], cfg["features"], head, encoding, hf,
          f"{mode}:s{seed}")
    if ck in {tuple(r["cell_key"]) for r in load_cells() if "cell_key" in r}:
        return
    val, metric, nf, wall = score_stage2(head, encoding, hf, st, task,
                                         y_tr, va_y, seed)
    append_cell(dict(proxy=proxy, family=fam, cell_key=list(ck), stage1=cfg,
                     head=head, encoding=encoding, head_features=hf,
                     mode=f"{mode}_freeze", seed=seed,
                     val=round(float(val), 6), metric=metric, n_features=nf,
                     wall_s=round(wall, 2), ss_val=st["ss_val"],
                     baseline_val=BASELINE_VAL[proxy]))
    print(f"[freeze] {proxy} s{seed} {mode} {head}/{encoding}/{hf} "
          f"{metric}={val:.4f} (ss={st['ss_val']:.4f} "
          f"base={BASELINE_VAL[proxy]:.4f}) {wall:.1f}s", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", default="all",
                    choices=("all", "cls", "polaris-reg", "moleculeace-reg"))
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    fams = list(FROZEN) if a.family == "all" else [a.family]
    seeds = list(SEEDS) if a.seed is None else [a.seed]
    t0 = time.time()
    for fam in fams:
        spec = FROZEN[fam]
        encs = spec.get("encodings") or [(spec["encoding"], spec["head_features"])]
        for proxy in spec["proxies"]:
            for seed in seeds:
                for enc, hf in encs:
                    run_cell(proxy, fam, spec["head"], enc, hf, seed)
                # shuffled-stage2 control: primary config only, seed 42
                if seed == 42:
                    enc, hf = encs[0]
                    run_cell(proxy, fam, spec["head"], enc, hf, seed,
                             control=True)
    print(f"[freeze] done in {(time.time()-t0)/60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
