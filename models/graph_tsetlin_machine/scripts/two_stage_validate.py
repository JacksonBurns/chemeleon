#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Two-stage GraphTM dev-proxy validation grid (hpopt protocol).

Protocol: for each of the 8 dev proxies take the benchmark TRAIN split,
carve the SAME internal 80/20 train/val split hpopt used (seed 12345),
and evaluate:

  stage 1: feature preset from hpopt_best_large family best (gnode
           appended), clauses 2000, depth {2,4} x gnode {on,off};
  stage 2: head {tm2, ridge, logistic} x encoding {counts-thermometer,
           full-binary} (full-binary x tm2 skipped for big proxies via
           head_features='all' budget rules), scored by val AUC (cls,
           margin scores) / val MAE (reg).

Baseline column: the family-best single-stage val on the same split
(hpopt_best_large per_proxy_best metric) + the model's own single-stage
head val (computed live from the same stage-1 fit = the direct
two-stage-vs-one comparison).

Shuffled-label control: shuffle y for the winning head x encoding per
proxy (stage 1 keeps real labels).

Cells append to output/twostage/cells.jsonl (resumable). Strictly
sequential; one GPU job at a time. Usage:

  python scripts/two_stage_validate.py --proxy tdcommons/dili
  python scripts/two_stage_validate.py --all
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

import hpopt  # noqa: E402  (load_proxy, internal_split, PROXY_FAMILY)

OUT_DIR = HERE / "output" / "twostage"
CELLS = OUT_DIR / "cells.jsonl"

# hpopt_best_large family bests (per-proxy configs; the single-stage val
# numbers in BASELINE_VAL are exactly these per_proxy_best metrics)
FAMILY_BEST = {
    "tdcommons/dili": dict(features="rich,xtra1,bondx", clauses=2000, depth=2,
                           T=200, s=2.0, s_norm=1.0, max_included_literals=8,
                           hypervector_size=256, epochs=15),
    "tdcommons/bbb-martins": dict(features="rich", clauses=1000, depth=2,
                                  T=1000, s=1.0, s_norm=1.0,
                                  max_included_literals=8,
                                  hypervector_size=128, epochs=25),
    "tdcommons/herg": dict(features="rich", clauses=2000, depth=3, T=200,
                           s=1.0, s_norm=0.2, max_included_literals=4,
                           hypervector_size=256, epochs=25),
    "tdcommons/lipophilicity-astrazeneca": dict(features="rich,xtra1",
                                                clauses=2000, depth=3, T=200,
                                                s=1.0, s_norm=0.2,
                                                max_included_literals=8,
                                                hypervector_size=256,
                                                epochs=25, n_thresholds=24),
    "polaris/adme-fang-solu-1": dict(features="rich,xtra1,bondx", clauses=2000,
                                     depth=3, T=200, s=1.0, s_norm=1.0,
                                     max_included_literals=4,
                                     hypervector_size=256, epochs=25,
                                     n_thresholds=16),
    "CHEMBL1862_Ki": dict(features="rich", clauses=1000, depth=2, T=1000,
                          s=1.0, s_norm=1.0, max_included_literals=8,
                          hypervector_size=128, epochs=25, n_thresholds=16),
    "CHEMBL4005_Ki": dict(features="rich", clauses=8000, depth=3, T=500,
                          s=1.0, s_norm=5.0, max_included_literals=6,
                          hypervector_size=128, epochs=25, n_thresholds=16),
    "CHEMBL234_Ki": dict(features="rich,xtra2", clauses=2000, depth=3, T=1000,
                         s=1.0, s_norm=5.0, max_included_literals=6,
                         hypervector_size=128, epochs=15, n_thresholds=10),
}
BASELINE_VAL = {
    "tdcommons/dili": 0.7422037422037422,
    "tdcommons/bbb-martins": 0.8360714285714286,
    "tdcommons/herg": 0.8069594034797017,
    "tdcommons/lipophilicity-astrazeneca": 0.9352525324036682,
    "polaris/adme-fang-solu-1": 0.39893123408900555,
    "CHEMBL1862_Ki": 0.8235772980378206,
    "CHEMBL4005_Ki": 0.7075787071315058,
    "CHEMBL234_Ki": 0.8396049974893997,
}
TASK = {p: hpopt.PROXY_FAMILY[p] and ("classification"
                                      if p in ("tdcommons/dili",
                                               "tdcommons/bbb-martins",
                                               "tdcommons/herg")
                                      else "regression")
        for p in FAMILY_BEST}

# stage-1 grid per the task spec: depth {2,4} x gnode {on,off}, 2000 clauses
STAGE1_GRID = [
    dict(depth=2, gnode=False),
    dict(depth=2, gnode=True),
    dict(depth=4, gnode=False),
    dict(depth=4, gnode=True),
]
HEADS = ["tm2", "ridge", "logistic"]
ENCODINGS = ["counts-thermometer", "full-binary"]
# TM2 row cap (timing-verified on the smallest proxy first)
TM2_MAX_ROWS = 4000
TM2_EPOCHS_BIG = 50


def load_cells():
    if not CELLS.exists():
        return []
    rows = []
    for line in CELLS.read_text().splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return rows


def cell_key(p, stage1, head, enc, hf, mode):
    return json.dumps([p, stage1["depth"], stage1["features"], head, enc, hf,
                       mode], sort_keys=True)


def append_cell(row):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(CELLS, "a") as f:
        f.write(json.dumps(row) + "\n")
        f.flush()
        os.fsync(f.fileno())


def stage1_cfg(proxy: str, depth: int, gnode: bool) -> dict:
    base = dict(FAMILY_BEST[proxy])
    base["depth"] = depth
    base["clauses"] = 2000
    feats = [x for x in base["features"].split(",") if x != "gnode"]
    if gnode:
        feats.append("gnode")
    base["features"] = ",".join(feats)
    return base


def cls_auc(y_true, scores):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(np.asarray(y_true).astype(int),
                               np.asarray(scores, dtype=float)))


def run_proxy(proxy: str, seed: int = 42, skip_existing=True):
    import molecule_graph as mg
    from graph_tm_single import GraphTM
    from two_stage import TwoStageGraphTM

    task = TASK[proxy]
    fam, _t, smiles, y = hpopt.load_proxy(proxy)
    tr_s, tr_y, va_s, va_y = hpopt.internal_split(smiles, y, task)
    from rdkit import Chem
    k1 = np.array([Chem.MolFromSmiles(s) is not None for s in tr_s])
    tr_s, tr_y = np.asarray(tr_s)[k1], np.asarray(tr_y)[k1]
    k2 = np.array([Chem.MolFromSmiles(s) is not None for s in va_s])
    va_s, va_y = np.asarray(va_s)[k2], np.asarray(va_y)[k2]
    print(f"[2s] {proxy} task={task} train={len(tr_s)} val={len(va_s)}",
          flush=True)

    have = {json.dumps(r.get("cell_key"), sort_keys=True) for r in load_cells()
            if r.get("proxy") == proxy}

    for g in STAGE1_GRID:
        cfg = stage1_cfg(proxy, g["depth"], g["gnode"])
        vocab = mg.build_symbol_vocab(list(tr_s), features=cfg["features"])
        t0 = time.time()
        s1 = GraphTM(n_clauses=cfg["clauses"], T=cfg["T"], s=cfg["s"],
                     s_norm=cfg["s_norm"], depth=cfg["depth"],
                     epochs=cfg["epochs"],
                     hypervector_size=cfg["hypervector_size"],
                     max_included_literals=cfg["max_included_literals"],
                     task=task,
                     **({"reg_mode": "rtm",
                         "n_thresholds": cfg["n_thresholds"]}
                        if task == "regression" else {}),
                     features=cfg["features"], seed=seed, verbose=False)
        s1.fit(list(tr_s), tr_y.astype(int) if task == "classification"
               else tr_y.astype(float), vocab=vocab)
        fit_s = time.time() - t0
        # single-stage val with THIS stage-1 fit (direct comparison)
        if task == "classification":
            sc = s1.score(list(va_s))
            margin = sc[:, 1] - sc[:, 0]
            ss_val = cls_auc(va_y, margin)
            ss_name = "val_auc"
        else:
            pred = np.asarray(s1.predict_value(list(va_s)), dtype=float)
            ss_val = float(np.abs(pred - va_y.astype(float)).mean())
            ss_name = "val_mae"
        row = dict(proxy=proxy, cell_key=[proxy, cfg["depth"],
                                          cfg["features"], "single-stage",
                                          None, None, "eval"],
                   stage1=cfg, head="single-stage", encoding=None,
                   head_features=None, mode="eval", val=ss_val,
                   metric=ss_name, fit_s=round(fit_s, 1))
        append_cell(row)
        print(f"[2s] {proxy} d{cfg['depth']} g{int(g['gnode'])} "
              f"SINGLE {ss_name}={ss_val:.4f} ({fit_s:.0f}s)", flush=True)

        t1 = time.time()
        firing_tr = s1.transform_clauses(list(tr_s))
        firing_va = s1.transform_clauses(list(va_s))
        ext_s = time.time() - t1
        print(f"[2s] {proxy} d{cfg['depth']} g{int(g['gnode'])} extract "
              f"{ext_s:.0f}s firing{firing_tr.shape} "
              f"meanfire={firing_tr.mean():.3f}", flush=True)

        weights = s1.get_weights()
        heads = (["tm2", "logistic"] if task == "classification"
                 else ["tm2", "ridge"])  # ridge==Ridge reg; logistic==cls ablation
        n_tr = len(tr_s)
        for head in heads:
            for enc in ENCODINGS:
                if head == "tm2":
                    # counts-thermometer prefix is small everywhere; the
                    # full-binary 2000-8000-col TM2 fits cost ~1-3 min per
                    # 1000 rows (275-610 rows/s) -> only run them for
                    # proxies whose train set fits the wall budget.
                    hfs = ["counts"]
                    if n_tr <= 800:
                        hfs.append("all")
                else:
                    hfs = (["counts", "all"] if enc == "counts-thermometer"
                           else ["all"])
                for hf in hfs:
                    ck = [proxy, cfg["depth"], cfg["features"], head, enc, hf,
                          "eval"]
                    if skip_existing and json.dumps(ck, sort_keys=True) in have:
                        continue
                    t2 = time.time()
                    try:
                        m = TwoStageGraphTM(cfg, encoding=enc, head=head,
                                            task=task, seed=seed,
                                            head_features=hf,
                                            bits_per_count=64,
                                            tm2_kwargs=dict(
                                                n_clauses=2000, T=600, s=2.0,
                                                epochs=TM2_EPOCHS_BIG,
                                                max_rows=TM2_MAX_ROWS))
                        m.weights_ = weights
                        m.train_graphs_ = s1._train_graphs
                        m.stage1 = s1
                        m.firing_train_ = firing_tr
                        m._encoder_ = m._fit_encoder(firing_tr)
                        Xtr, Xva = m._features(m._encoder_, firing_tr,
                                               firing_va)
                        m._fit_head(Xtr, tr_y)
                        if task == "classification":
                            sc2 = np.asarray(m.head.scores(Xva), dtype=float)
                            val = cls_auc(va_y, sc2)
                            metric = "val_auc"
                        else:
                            sc2 = np.asarray(m.head.scores(Xva), dtype=float)
                            val = float(np.abs(sc2 - va_y.astype(float)).mean())
                            metric = "val_mae"
                        row = dict(proxy=proxy, cell_key=ck, stage1=cfg,
                                   head=head, encoding=enc, head_features=hf,
                                   mode="eval", val=round(float(val), 6),
                                   metric=metric, n_features=int(Xtr.shape[1]),
                                   wall_s=round(time.time() - t2, 2))
                        append_cell(row)
                        print(f"[2s] {proxy} d{cfg['depth']} g{int(g['gnode'])} "
                              f"{head}/{enc}/{hf} {metric}={val:.4f} "
                              f"(feat {Xtr.shape[1]}) "
                              f"{time.time()-t2:.1f}s", flush=True)
                    except Exception as e:  # noqa: BLE001
                        row = dict(proxy=proxy, cell_key=ck, stage1=cfg,
                                   head=head, encoding=enc, head_features=hf,
                                   mode="eval",
                                   error=f"{type(e).__name__}: {e}",
                                   wall_s=round(time.time() - t2, 2))
                        append_cell(row)
                        print(f"[2s] {proxy} FAIL {head}/{enc}/{hf}: "
                              f"{type(e).__name__}: {e}", flush=True)
        del s1
        import gc
        gc.collect()


def run_shuffled_control(proxy: str, seed: int = 42):
    """Stage-2 shuffled labels on the WINNING (best real) cell for proxy."""
    import gc
    from two_stage import TwoStageGraphTM
    import molecule_graph as mg
    from graph_tm_single import GraphTM

    rows = [r for r in load_cells() if r.get("proxy") == proxy
            and "error" not in r and r.get("mode") == "eval"
            and r["head"] != "single-stage"]
    if not rows:
        print(f"[2s] {proxy}: no cells yet, skip control", flush=True)
        return
    task = TASK[proxy]
    lower_better = task == "regression"
    best = min(rows, key=lambda r: r["val"]) if lower_better \
        else max(rows, key=lambda r: r["val"])
    cfg = best["stage1"]
    print(f"[2s] {proxy} winner: d{cfg['depth']} f={cfg['features']} "
          f"{best['head']}/{best['encoding']}/{best['head_features']} "
          f"val={best['val']}", flush=True)
    ck = [proxy, cfg["depth"], cfg["features"], best["head"],
          best["encoding"], best["head_features"], "shuffled_stage2"]
    if any(json.dumps(r.get("cell_key"), sort_keys=True) == json.dumps(ck, sort_keys=True)
           for r in load_cells()):
        return
    fam, _t, smiles, y = hpopt.load_proxy(proxy)
    tr_s, tr_y, va_s, va_y = hpopt.internal_split(smiles, y, task)
    from rdkit import Chem
    k1 = np.array([Chem.MolFromSmiles(s) is not None for s in tr_s])
    tr_s, tr_y = np.asarray(tr_s)[k1], np.asarray(tr_y)[k1]
    k2 = np.array([Chem.MolFromSmiles(s) is not None for s in va_s])
    va_s, va_y = np.asarray(va_s)[k2], np.asarray(va_y)[k2]
    vocab = mg.build_symbol_vocab(list(tr_s), features=cfg["features"])
    s1 = GraphTM(n_clauses=cfg["clauses"], T=cfg["T"], s=cfg["s"],
                 s_norm=cfg["s_norm"], depth=cfg["depth"],
                 epochs=cfg["epochs"],
                 hypervector_size=cfg["hypervector_size"],
                 max_included_literals=cfg["max_included_literals"],
                 task=task,
                 **({"reg_mode": "rtm", "n_thresholds": cfg["n_thresholds"]}
                    if task == "regression" else {}),
                 features=cfg["features"], seed=seed)
    s1.fit(list(tr_s), tr_y.astype(int) if task == "classification"
           else tr_y.astype(float), vocab=vocab)
    firing_tr = s1.transform_clauses(list(tr_s))
    firing_va = s1.transform_clauses(list(va_s))
    t0 = time.time()
    m = TwoStageGraphTM(cfg, encoding=best["encoding"], head=best["head"],
                        task=task, seed=seed,
                        head_features=best["head_features"],
                        bits_per_count=64, shuffle_stage2=True,
                        tm2_kwargs=dict(n_clauses=2000, T=600, s=2.0,
                                        epochs=TM2_EPOCHS_BIG,
                                        max_rows=TM2_MAX_ROWS))
    m.weights_ = s1.get_weights()
    m.train_graphs_ = s1._train_graphs
    m.stage1 = s1
    m.firing_train_ = firing_tr
    m._encoder_ = m._fit_encoder(firing_tr)
    Xtr, Xva = m._features(m._encoder_, firing_tr, firing_va)
    m._fit_head(Xtr, tr_y)
    sc2 = np.asarray(m.head.scores(Xva), dtype=float)
    if task == "classification":
        val = cls_auc(va_y, sc2)
        metric = "val_auc"
    else:
        val = float(np.abs(sc2 - va_y.astype(float)).mean())
        metric = "val_mae"
    append_cell(dict(proxy=proxy, cell_key=ck, stage1=cfg,
                     head=best["head"], encoding=best["encoding"],
                     head_features=best["head_features"],
                     mode="shuffled_stage2", val=round(float(val), 6),
                     metric=metric, wall_s=round(time.time() - t0, 2)))
    print(f"[2s] {proxy} SHUFFLED-CONTROL {metric}={val:.4f} (winner "
          f"real={best['val']:.4f})", flush=True)
    del s1, m
    gc.collect()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    targets = list(FAMILY_BEST) if a.all else ([a.proxy] if a.proxy else [])
    for p in targets:
        if p not in FAMILY_BEST:
            raise SystemExit(f"unknown proxy {p}")
        if a.controls:
            run_shuffled_control(p, a.seed)
        else:
            run_proxy(p, a.seed)


if __name__ == "__main__":
    main()
