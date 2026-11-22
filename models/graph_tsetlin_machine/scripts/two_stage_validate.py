#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Two-stage GraphTM dev-proxy validation grid (hpopt protocol).

Protocol: for each of the 8 dev proxies take the benchmark TRAIN split,
carve the SAME internal 80/20 train/val split hpopt used (seed 12345;
reproduces hpopt_best_large per_proxy_best metrics exactly), and evaluate:

  stage 1: feature preset from the hpopt_best_large family best (gnode
           appended when on), clauses 2000, depth {2,4} x gnode {on,off};
  single-stage val of that exact fit (direct one-vs-two comparison);
  stage 2 heads: tm2 (classic CPU pyTsetlinMachine), ridge (sklearn Ridge)
           / logistic (LogisticRegression) x encoding
           {counts-thermometer, full-binary} x head_features
           {counts, all}; scored by val AUC (cls, signed-weight margin) /
           val MAE (reg).

Stage-1 firing matrices + weights + the single-stage val are cached to
output/twostage/firing_<proxy>_d<depth>_<features>_s<seed>.npz, so the CPU
head grid re-runs (and control passes) never touch the GPU again.

Shuffled-label control: --controls runs stage-2 label shuffling on the
winning cell per proxy (stage 1 keeps real labels) -> mode='shuffled_stage2'.

Cells append to output/twostage/cells.jsonl (resumable). Strictly
sequential; one GPU job at a time. Usage:

  python scripts/two_stage_validate.py --proxy tdcommons/dili
  python scripts/two_stage_validate.py --all
  python scripts/two_stage_validate.py --proxy P --controls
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

# hpopt_best_large family bests (per-proxy configs; BASELINE_VAL = the
# per_proxy_best metric = the single-stage val on this exact internal split)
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
CLS_PROXIES = ("tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg")
PROXIES = list(FAMILY_BEST)


def proxy_task(proxy: str) -> str:
    return "classification" if proxy in CLS_PROXIES else "regression"


# stage-1 grid per the task spec: depth {2,4} x gnode {on,off}, 2000 clauses
STAGE1_GRID = [
    dict(depth=2, gnode=False),
    dict(depth=2, gnode=True),
    dict(depth=4, gnode=False),
    dict(depth=4, gnode=True),
]
ENCODINGS = ["counts-thermometer", "full-binary"]
# TM2 row cap (timing-probed: ~275-610 rows/s at 2k cols -> full-binary TM2
# only for proxies with a small train set; counts prefix is cheap)
TM2_MAX_ROWS = 4000
TM2_EPOCHS = 50
TM2_FULL_BINARY_MAX_TRAIN = 800


def cls_auc(y_true, scores):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(np.asarray(y_true).astype(int),
                               np.asarray(scores, dtype=float)))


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
    feats = [x for x in str(base["features"]).split(",") if x != "gnode"]
    if gnode:
        feats.append("gnode")
    base["features"] = ",".join(feats)
    return cfg_finish(base)


def cfg_finish(cfg: dict) -> dict:
    return cfg


def cache_path(proxy: str, cfg: dict, seed: int) -> Path:
    tag = cfg["features"].replace(",", "_").replace("/", "_")
    return OUT_DIR / f"firing_{proxy.replace('/', '_')}_d{cfg['depth']}_{tag}_s{seed}.npz"


def get_stage1(proxy: str, task: str, cfg: dict, tr_s, tr_y, va_s, va_y,
               seed: int, force: bool = False):
    """Stage-1 fit + firing extraction (cached to npz: int8 matrices,
    clause weights, single-stage val). Returns dict."""
    ck = cache_path(proxy, cfg, seed)
    if ck.exists() and not force:
        z = np.load(ck, allow_pickle=True)
        return dict(firing_tr=z["firing_tr"], firing_va=z["firing_va"],
                    weights=z["weights"], ss_val=float(z["ss_val"]),
                    ss_name=str(z["ss_name"]), n_outputs=int(z["n_outputs"]),
                    cpb=(int(z["cpb"]) if z["cpb"] >= 0 else None),
                    reg_mode=str(z["reg_mode"]), cached=True)
    import molecule_graph as mg
    from graph_tm_single import GraphTM
    vocab = mg.build_symbol_vocab(list(tr_s), features=cfg["features"])
    t0 = time.time()
    kw = {}
    if task == "regression":
        kw = dict(reg_mode="rtm", n_thresholds=cfg["n_thresholds"])
    s1 = GraphTM(n_clauses=cfg["clauses"], T=cfg["T"], s=cfg["s"],
                 s_norm=cfg["s_norm"], depth=cfg["depth"],
                 epochs=cfg["epochs"],
                 hypervector_size=cfg["hypervector_size"],
                 max_included_literals=cfg["max_included_literals"],
                 task=task, features=cfg["features"], seed=seed,
                 verbose=False, **kw)
    s1.fit(list(tr_s), tr_y.astype(int) if task == "classification"
           else tr_y.astype(float), vocab=vocab)
    fit_s = time.time() - t0
    if task == "classification":
        sc = s1.score(list(va_s))
        ss_val = cls_auc(va_y, sc[:, 1] - sc[:, 0])
        ss_name = "val_auc"
    else:
        pred = np.asarray(s1.predict_value(list(va_s)), dtype=float)
        ss_val = float(np.abs(pred - va_y.astype(float)).mean())
        ss_name = "val_mae"
    t1 = time.time()
    firing_tr = s1.transform_clauses(list(tr_s))
    firing_va = s1.transform_clauses(list(va_s))
    ext_s = time.time() - t1
    out = dict(firing_tr=firing_tr, firing_va=firing_va,
               weights=s1.get_weights(), ss_val=ss_val, ss_name=ss_name,
               n_outputs=int(s1.number_of_outputs),
               cpb=(int(s1._rtm_cpb) if s1.reg_mode == "rtm" else -1),
               reg_mode=s1.reg_mode, cached=False,
               fit_s=round(fit_s, 1), ext_s=round(ext_s, 1))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(ck, firing_tr=firing_tr, firing_va=firing_va,
                        weights=out["weights"], ss_val=ss_val,
                        ss_name=ss_name, n_outputs=out["n_outputs"],
                        cpb=out["cpb"], reg_mode=out["reg_mode"])
    del s1
    import gc
    gc.collect()
    return out


def head_matrix(task):
    """(tm2 grid budget) full-binary TM2 only for small train sets."""
    heads = (["tm2", "logistic"] if task == "classification"
             else ["tm2", "ridge"])
    return heads


def feature_rows(st, encoding, head_features, bits_per_count=64):
    """(X_tr, X_va) uint8 rows for one stage-1 cache + encoding."""
    sys.path.insert(0, str(HERE))
    from two_stage import (build_features, count_groups_from_firing,
                           ThermometerEncoder)
    X_tr, X_va = build_features(
        st["firing_tr"], st["firing_va"], st["weights"], st_task_cache[0],
        st["reg_mode"], st["n_outputs"], encoding, cpb=st["cpb"],
        bits_per_count=bits_per_count)
    if head_features == "counts" and encoding == "counts-thermometer":
        fw = st["firing_tr"].shape[1]
        width = X_tr.shape[1] - fw
        return X_tr[:, :width], X_va[:, :width]
    return X_tr, X_va


st_task_cache = [None]  # task of the current proxy (set by run_proxy)


def score_stage2(head, encoding, hf, st, task, tr_y, va_y, seed,
                 tm2_kwargs=None):
    from two_stage import make_head
    X_tr, X_va = feature_rows(st, encoding, hf)
    kw = dict(n_clauses=2000, T=600, s=2.0, epochs=TM2_EPOCHS,
              max_rows=TM2_MAX_ROWS)
    if tm2_kwargs:
        kw.update(tm2_kwargs)
    h = make_head(head, task,
                  **(dict(kw, seed=seed) if head == "tm2" else dict(seed=seed)))
    t0 = time.time()
    h.fit(X_tr, np.asarray(tr_y))
    sc = np.asarray(h.scores(X_va), dtype=float)
    if task == "classification":
        val = cls_auc(va_y, sc)
        metric = "val_auc"
    else:
        val = float(np.abs(sc - np.asarray(va_y, dtype=float)).mean())
        metric = "val_mae"
    return val, metric, int(X_tr.shape[1]), time.time() - t0


def run_proxy(proxy: str, seed: int = 42, skip_existing=True):
    task = proxy_task(proxy)
    st_task_cache[0] = task
    fam, _t, smiles, y = hpopt.load_proxy(proxy)
    tr_s, tr_y, va_s, va_y = hpopt.internal_split(smiles, y, task)
    from rdkit import Chem
    k1 = np.array([Chem.MolFromSmiles(s) is not None for s in tr_s])
    tr_s, tr_y = np.asarray(tr_s)[k1], np.asarray(tr_y)[k1]
    k2 = np.array([Chem.MolFromSmiles(s) is not None for s in va_s])
    va_s, va_y = np.asarray(va_s)[k2], np.asarray(va_y)[k2]
    print(f"[2s] {proxy} task={task} train={len(tr_s)} val={len(va_s)}",
          flush=True)

    have = {tuple(r["cell_key"]) for r in load_cells()
            if r.get("proxy") == proxy and "error" not in r}

    for g in STAGE1_GRID:
        cfg = stage1_cfg(proxy, g["depth"], g["gnode"])
        st = get_stage1(proxy, task, cfg, tr_s, tr_y, va_s, va_y, seed)
        ck_ss = (proxy, cfg["depth"], cfg["features"], "single-stage",
                 None, None, "eval")
        if ck_ss not in have:
            append_cell(dict(proxy=proxy, cell_key=list(ck_ss), stage1=cfg,
                             head="single-stage", encoding=None,
                             head_features=None, mode="eval",
                             val=st["ss_val"], metric=st["ss_name"],
                             fit_s=st.get("fit_s"), cached=st["cached"]))
        print(f"[2s] {proxy} d{cfg['depth']} g{int(g['gnode'])} SINGLE "
              f"{st['ss_name']}={st['ss_val']:.4f} "
              f"(cache={st['cached']})", flush=True)

        for head in head_matrix(task):
            for enc in ENCODINGS:
                if enc == "full-binary":
                    hfs = ["all"]  # binary row is the whole firing matrix
                    if head == "tm2" and len(tr_s) > TM2_FULL_BINARY_MAX_TRAIN:
                        hfs = []  # CPU-TM budget: 275-610 rows/s at 2k+ cols
                elif head == "tm2":
                    hfs = ["counts"]
                else:
                    hfs = ["counts", "all"]
                for hf in hfs:
                    ck = (proxy, cfg["depth"], cfg["features"], head, enc,
                          hf, "eval")
                    if skip_existing and ck in have:
                        continue
                    try:
                        val, metric, nf, wall = score_stage2(
                            head, enc, hf, st, task, tr_y, va_y, seed)
                        append_cell(dict(proxy=proxy, cell_key=list(ck),
                                         stage1=cfg, head=head, encoding=enc,
                                         head_features=hf, mode="eval",
                                         val=round(float(val), 6),
                                         metric=metric, n_features=nf,
                                         wall_s=round(wall, 2)))
                        print(f"[2s] {proxy} d{cfg['depth']} "
                              f"g{int(g['gnode'])} {head}/{enc}/{hf} "
                              f"{metric}={val:.4f} (feat {nf}) "
                              f"{wall:.1f}s", flush=True)
                    except Exception as e:  # noqa: BLE001
                        append_cell(dict(proxy=proxy, cell_key=list(ck),
                                         stage1=cfg, head=head, encoding=enc,
                                         head_features=hf, mode="eval",
                                         error=f"{type(e).__name__}: {e}",
                                         wall_s=0.0))
                        print(f"[2s] {proxy} FAIL {head}/{enc}/{hf}: "
                              f"{type(e).__name__}: {e}", flush=True)


def run_shuffled_control(proxy: str, seed: int = 42):
    """Stage-2 label shuffle on the WINNING (best real) cell for proxy."""
    task = proxy_task(proxy)
    st_task_cache[0] = task
    rows = [r for r in load_cells() if r.get("proxy") == proxy
            and "error" not in r and r.get("mode") == "eval"
            and r["head"] != "single-stage"]
    if not rows:
        print(f"[2s] {proxy}: no cells yet, skip control", flush=True)
        return
    lower = task == "regression"
    best = (min(rows, key=lambda r: r["val"]) if lower
            else max(rows, key=lambda r: r["val"]))
    cfg = best["stage1"]
    print(f"[2s] {proxy} winner: d{cfg['depth']} f={cfg['features']} "
          f"{best['head']}/{best['encoding']}/{best['head_features']} "
          f"val={best['val']}", flush=True)
    ck = (proxy, cfg["depth"], cfg["features"], best["head"],
          best["encoding"], best["head_features"], "shuffled_stage2")
    if ck in {tuple(r["cell_key"]) for r in load_cells()}:
        return
    fam, _t, smiles, y = hpopt.load_proxy(proxy)
    tr_s, tr_y, va_s, va_y = hpopt.internal_split(smiles, y, task)
    from rdkit import Chem
    k1 = np.array([Chem.MolFromSmiles(s) is not None for s in tr_s])
    tr_s, tr_y = np.asarray(tr_s)[k1], np.asarray(tr_y)[k1]
    k2 = np.array([Chem.MolFromSmiles(s) is not None for s in va_s])
    va_s, va_y = np.asarray(va_s)[k2], np.asarray(va_y)[k2]
    st = get_stage1(proxy, task, cfg, tr_s, tr_y, va_s, va_y, seed)
    rng = np.random.RandomState(seed)
    y2 = rng.permutation(np.asarray(tr_y))
    val, metric, nf, wall = score_stage2(best["head"], best["encoding"],
                                         best["head_features"], st, task,
                                         y2, va_y, seed)
    append_cell(dict(proxy=proxy, cell_key=list(ck), stage1=cfg,
                     head=best["head"], encoding=best["encoding"],
                     head_features=best["head_features"],
                     mode="shuffled_stage2", val=round(float(val), 6),
                     metric=metric, n_features=nf,
                     wall_s=round(wall, 2)))
    print(f"[2s] {proxy} SHUFFLED-CONTROL {metric}={val:.4f} "
          f"(winner real={best['val']:.4f})", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="refit stage 1 even if the firing cache exists")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    targets = PROXIES if a.all else ([a.proxy] if a.proxy else [])
    for p in targets:
        if p not in FAMILY_BEST:
            raise SystemExit(f"unknown proxy {p}")
        if a.controls:
            run_shuffled_control(p, a.seed)
        else:
            run_proxy(p, a.seed)


if __name__ == "__main__":
    main()
