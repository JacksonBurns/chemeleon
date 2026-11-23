#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GCTM dev-proxy validation grid (hpopt 80/20 protocol — identical split
to two_stage_validate / twostage_config_freeze, so the numbers compare
directly against the two-stage freeze table).

For each of the 8 proxies: internal 80/20 split of TRAIN (seed 12345),
encode graphs to GCTM grids ONCE per proxy (encoder frozen on TRAIN, cached
to output/gctm/grids_<proxy>.npz with the encoder state), fit the ConvTM
bank(s) ONCE per (proxy, seed, mode) (cached to
output/gctm/firing_<proxy>_s<seed>_<mode>.npz), then score every head
variant POST-HOC from the cached clause-firing matrices:

  cls: direct (ConvTM class-vote margin) | readout logistic x
       head_features {binary, counts, all}
  reg: direct (hinge-bank margin, isotonic-calibrated on TRAIN) |
       readout ridge x head_features {binary, counts, all}

Metrics: val AUC (cls) / val MAE (reg). Cells append to
output/gctm/cells.jsonl (resumable, keyed by (proxy, seed, mode)); every
run also records to the result_ledger with source="gctm".

Controls (--controls, seed 42): reg proxies = full shuffled-LABEL pipeline
(labels permuted before the ConvTM fit — task rule for reg wins); cls
proxies = shuffled-stage2 (readout sees permuted labels, ConvTM real).

CPU only (pyTsetlinMachine C lib, single-threaded per process). The GPU is
untouched. Jobs dispatch through a spawn Pool (default 3 workers; the task
box has 12 cores). Strictly sequential with --workers 1.

Usage:
  python scripts/gctm_validate.py --proxy tdcommons/dili --seeds 42 117
  python scripts/gctm_validate.py --all --seeds 42 117
  python scripts/gctm_validate.py --all --controls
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
from hpopt import internal_split, load_proxy, proxy_family  # noqa: E402

OUT_DIR = HERE / "output" / "gctm"
CELLS = OUT_DIR / "cells.jsonl"

CLS_PROXIES = ("tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg")
REG_PROXIES = ("tdcommons/lipophilicity-astrazeneca", "polaris/adme-fang-solu-1",
               "CHEMBL1862_Ki", "CHEMBL4005_Ki", "CHEMBL234_Ki")
ALL_PROXIES = CLS_PROXIES + REG_PROXIES

# 2s frozen-config dev baselines, seeds 42/117 (output/twostage/
# freeze_table.md); HP = hpopt single-stage family-best val (BASELINE_VAL).
# solu-1 has NO seed-117 freeze cell (not a frozen polaris-reg proxy) ->
# None: the digest falls back to the hp single-stage baseline for it.
TWOSTAGE_BASELINE = {
    "tdcommons/dili": (0.7235, 0.7665),
    "tdcommons/bbb-martins": (0.8386, 0.8746),
    "tdcommons/herg": (0.8235, 0.8225),
    "tdcommons/lipophilicity-astrazeneca": (0.8645, 0.8684),
    "polaris/adme-fang-solu-1": (0.4609, None),
    "CHEMBL1862_Ki": (0.8401, 0.8288),
    "CHEMBL4005_Ki": (0.6760, 0.7077),
    "CHEMBL234_Ki": (0.7886, 0.7699),
}
try:
    from two_stage_validate import BASELINE_VAL as HP_BASELINE
except Exception:  # pragma: no cover
    HP_BASELINE = {}

# ---------------------------------------------------------------- configs
# Per-proxy GCTM configs, budgeted to the CPU box (probe calibration:
# fit cost ~ _PROBE_K x n x S^3 x (clauses/500) x epochs x banks,
# S = cap + F + B ~ cap + 39; output/gctm/time_probe.json). The task
# timing gate is <= ~20 min per fit: on the 3.3k-row reg datasets the
# grid cost forces small caps (W=16-24 nodes, documented prune: p90 of
# druglike atom counts is ~36, so the cap bites on the tail) + few hinge
# banks. fit_budget_s=1e12 disables the auto-shrink: caps are explicit.
CFG_DEFAULT = dict(n_clauses=500, T=200, s=2.0, epochs=25,
                   max_included_literals=8, patch_dim=(2, 2),
                   max_nodes=64, gnode=False, fit_budget_s=1e12)
CFG_BY_PROXY = {
    # cls (500 clauses, 25 epochs, 1 bank). dili n=303 cap 64 ~8 min;
    # bbb n=1299 cap 32 ~11 min (S^3 cost; p90=35 so ~15% pruned);
    # herg n=418 cap 58 (=dataset max, no prune) ~10 min.
    "tdcommons/dili": dict(max_nodes=64),
    "tdcommons/bbb-martins": dict(max_nodes=32),
    "tdcommons/herg": dict(max_nodes=58),
    # reg: hinge banks x epochs x clauses scale the cost; 150-300
    # clauses, 10-15 epochs, 2-3 banks keep every fit <= ~11 min.
    "tdcommons/lipophilicity-astrazeneca": dict(n_clauses=150, epochs=10,
                                                n_thresholds=2,
                                                max_nodes=36),
    "polaris/adme-fang-solu-1": dict(n_clauses=300, epochs=15,
                                     n_thresholds=3, max_nodes=32),
    "CHEMBL1862_Ki": dict(n_clauses=300, epochs=15, n_thresholds=3,
                          max_nodes=48),
    "CHEMBL4005_Ki": dict(n_clauses=300, epochs=15, n_thresholds=3,
                          max_nodes=46),
    "CHEMBL234_Ki": dict(n_clauses=150, epochs=10, n_thresholds=2,
                         max_nodes=36),
}
CFG_REG_DEFAULT = dict(n_clauses=300, epochs=15, n_thresholds=3,
                       max_nodes=24)


def cfg_for(proxy: str, task: str) -> dict:
    cfg = dict(CFG_DEFAULT)
    if task == "regression":
        cfg.update(CFG_REG_DEFAULT)
    cfg.update(CFG_BY_PROXY.get(proxy, {}))
    if task == "classification":
        cfg.pop("n_thresholds", None)
    return cfg


def proxy_task(proxy: str) -> str:
    return "classification" if proxy in CLS_PROXIES else "regression"


# ---------------------------------------------------------------- data

def load_split(proxy: str):
    fam, task, smiles, y = load_proxy(proxy)
    tr_s, tr_y, va_s, va_y = internal_split(smiles, y, task)
    from rdkit import Chem
    k1 = np.array([Chem.MolFromSmiles(s) is not None for s in tr_s])
    tr_s, tr_y = np.asarray(tr_s)[k1], np.asarray(tr_y)[k1]
    k2 = np.array([Chem.MolFromSmiles(s) is not None for s in va_s])
    va_s, va_y = np.asarray(va_s)[k2], np.asarray(va_y)[k2]
    return task, tr_s, tr_y, va_s, va_y


def grids_path(proxy: str) -> Path:
    return OUT_DIR / f"grids_{proxy.replace('/', '_')}.npz"


def ensure_grids(proxy: str, tr_s, tr_y, va_s, va_y, cfg: dict):
    """Encode train+val grids with the encoder frozen on TRAIN; cached.
    Cache key: cap/banks/clauses/gnode geometry + row counts."""
    gp = grids_path(proxy)
    n_banks = max(1, cfg.get("n_thresholds") or 1)
    import gctm as _g
    enc_sig = dict(max_nodes=int(cfg["max_nodes"]), n_banks=n_banks,
                   n_clauses=int(cfg["n_clauses"]),
                   gnode=bool(cfg["gnode"]),
                   fit_budget_s=float(cfg["fit_budget_s"]))
    if gp.exists():
        z = np.load(gp, allow_pickle=True)
        st = json.loads(str(z["encoder_state"]))
        if all(st.get(k) == v for k, v in enc_sig.items()) \
                and z["y_tr"].shape[0] == len(tr_s) \
                and z["y_va"].shape[0] == len(va_s):
            return (z["X_tr"].astype(np.uint8), np.asarray(z["y_tr"]),
                    z["X_va"].astype(np.uint8), np.asarray(z["y_va"]), st)
    enc = _g.GridEncoder(**enc_sig)
    enc.fit(list(tr_s))
    X_tr, keep_tr = enc.encode_all(list(tr_s))
    X_va, keep_va = enc.encode_all(list(va_s))
    y_tr = np.asarray(tr_y)[keep_tr]
    y_va = np.asarray(va_y)[keep_va]
    # cap-prune report: how many graphs were atom-capped (heavy atoms > W)
    from rdkit import Chem
    pruned = 0
    for s in list(tr_s) + list(va_s):
        m = Chem.MolFromSmiles(s)
        if m is not None and m.GetNumAtoms() > enc.cap:
            pruned += 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(gp, X_tr=X_tr, y_tr=y_tr, X_va=X_va, y_va=y_va,
                        encoder_state=json.dumps(dict(enc.get_state(),
                                                      n_pruned=pruned,
                                                      n_rows=len(tr_s)
                                                      + len(va_s))))
    print(f"[gctm] grids {proxy}: S={enc.S} cap={enc.cap} "
          f"pruned {pruned}/{len(tr_s) + len(va_s)} graphs", flush=True)
    return X_tr, y_tr, X_va, y_va, enc.get_state()


def cfg_sig(cfg: dict) -> str:
    return "c{clauses}_e{epochs}_b{banks}_w{nodes}_g{gnode}".format(
        clauses=cfg["n_clauses"], epochs=cfg["epochs"],
        banks=max(1, cfg.get("n_thresholds") or 1),
        nodes=cfg["max_nodes"], gnode=int(cfg["gnode"]))


def firing_path(proxy: str, seed: int, mode: str, cfg: dict) -> Path:
    return (OUT_DIR / f"firing_{proxy.replace('/', '_')}"
            f"_{cfg_sig(cfg)}_s{seed}_{mode}.npz")


# ---------------------------------------------------------------- fit

def fit_convtm(proxy: str, seed: int, mode: str, cfg: dict,
               X_tr, y_tr, X_va, y_va, est):
    """Fit the ConvTM bank(s) on the train grids (mode: '' | shuffled).
    Returns (firing_tr, firing_va, weights, ncls, wall_s, ystats) cached."""
    fp = firing_path(proxy, seed, mode, cfg)
    task = proxy_task(proxy)
    if fp.exists():
        z = np.load(fp, allow_pickle=True)
        weights = np.asarray(z["weights"])
        ncls = int(z["ncls"])
        if weights.ndim == 2:       # legacy cache: [ncls, C] -> [1, ncls, C]
            weights = weights[None, :, :]
        return (z["firing_tr"], z["firing_va"], weights,
                ncls, float(z["wall"]),
                json.loads(str(z["ystats"])))
    from gctm import GCTM
    kw = dict(n_clauses=cfg["n_clauses"], T=cfg["T"], s=cfg["s"],
              epochs=cfg["epochs"], max_included_literals=cfg[
                  "max_included_literals"],
              patch_dim=cfg["patch_dim"], max_nodes=cfg["max_nodes"],
              gnode=cfg["gnode"], fit_budget_s=cfg["fit_budget_s"],
              head="direct", seed=seed, task=task, verbose=True,
              shuffle_labels=(mode == "shuffled"))
    if task == "regression":
        kw["n_thresholds"] = cfg["n_thresholds"]
    g = GCTM(**kw)
    t0 = time.time()
    g.fit_grids(X_tr, y_tr, est)
    wall = time.time() - t0
    firing_tr = g.firing(X_tr)
    firing_va = g.firing(X_va)
    ncls = g.models[0].number_of_classes
    weights = np.stack([np.stack([np.asarray(g.models[b].get_state()[c][0])
                                  for c in range(ncls)])
                        for b in range(len(g.models))])  # [banks, ncls, C]
    ystats = dict(y_min=g._y_min, y_max=g._y_max, y_mean=g._y_mean,
                  n_banks=len(g.models), ncls=ncls,
                  thresholds=[float(t) for t in
                              (g.thresholds_ if g.thresholds_ is not None
                               else [])],
                  grid_S=g.encoder.S, cap=g.encoder.cap)
    np.savez_compressed(fp, firing_tr=firing_tr, firing_va=firing_va,
                        weights=weights, ncls=ncls, wall=wall,
                        ystats=json.dumps(ystats))
    return firing_tr, firing_va, weights, ncls, wall, ystats


# ---------------------------------------------------------------- scoring

def margins_from_firing(firing, weights, ncls, n_clauses, T):
    """ConvTM class-vote margins per bank [n, n_banks] (parity-signed
    weighted firing sums, clipped +-T; == sum_up_class_votes)."""
    n, total = firing.shape
    banks = total // (ncls * n_clauses)
    parity = np.where(np.arange(n_clauses) % 2 == 0, 1.0, -1.0)
    out = np.zeros((n, banks))
    for b in range(banks):
        f = firing[:, (b * ncls * n_clauses):
                   ((b + 1) * ncls * n_clauses)].reshape(n, ncls, n_clauses)
        votes = np.clip((f.astype(np.float64)
                         * (weights[b] * parity)[None, :, :]).sum(axis=2),
                        -T, T)
        out[:, b] = (votes[:, 1] - votes[:, 0]) if ncls > 1 else votes[:, 0]
    return out


def counts_from_firing(firing, ncls, n_clauses):
    banks = firing.shape[1] // (ncls * n_clauses)
    parts = []
    for b in range(banks):
        f = firing[:, (b * ncls * n_clauses):
                   ((b + 1) * ncls * n_clauses)].reshape(-1, ncls, n_clauses)
        ev = f[:, :, 0::2].sum(axis=2)
        od = f[:, :, 1::2].sum(axis=2)
        parts.append(np.concatenate([ev, od], axis=1))
    return np.concatenate(parts, axis=1).astype(np.int32)


def direct_reg_pred(firing_tr, firing_va, weights, ncls, cfg, y_tr,
                    ystats):
    """Direct reg head: mean margin -> squash u -> isotonic (train u -> y)
    quantile map (monotone, no test access)."""
    T = cfg["T"]
    m_tr = margins_from_firing(firing_tr, weights, ncls, cfg["n_clauses"], T)
    m_va = margins_from_firing(firing_va, weights, ncls, cfg["n_clauses"], T)
    sq = lambda m: 1.0 / (1.0 + np.exp(-m.mean(axis=1) / (T / 4.0)))
    u_tr, u_va = sq(m_tr), sq(m_va)
    order = np.argsort(u_tr)
    pred = np.interp(u_va, u_tr[order], np.asarray(y_tr, dtype=float)[order])
    return np.clip(pred, ystats["y_min"], ystats["y_max"])


def score_variants(proxy, task, cfg, firing_tr, y_tr, firing_va, y_va,
                   weights, ncls, ystats, mode="eval", seed=42):
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.metrics import roc_auc_score
    from two_stage import ThermometerEncoder
    if mode == "shuffled_stage2":
        # control: the readout head sees permuted labels (ConvTM real)
        y_tr = np.random.RandomState(seed).permutation(np.asarray(y_tr))
    elif mode == "shuffled":
        # full shuffled-label pipeline: GCTM.fit permutes with this exact
        # rule, so the readout scoring must use the same permuted y.
        y_tr = np.random.RandomState(seed).permutation(np.asarray(y_tr))
    n_clauses = cfg["n_clauses"]
    Ftr = firing_tr.astype(np.float64)
    Fva = firing_va.astype(np.float64)
    rows = []
    m = margins_from_firing(firing_va, weights, ncls, n_clauses, cfg["T"])
    if mode != "shuffled_stage2":   # direct head ignores stage-2 labels
        if task == "classification":
            auc = float(roc_auc_score(np.asarray(y_va).astype(int), m[:, 0]))
            rows.append(dict(variant="direct", metric="val_auc", val=auc,
                             n_features=n_clauses))
        else:
            pred = direct_reg_pred(firing_tr, firing_va, weights, ncls, cfg,
                                   y_tr, ystats)
            mae = float(np.abs(pred - np.asarray(y_va, dtype=float)).mean())
            rows.append(dict(variant="direct", metric="val_mae", val=mae,
                             n_features=n_clauses))
    counts_tr = counts_from_firing(firing_tr, ncls, n_clauses)
    counts_va = counts_from_firing(firing_va, ncls, n_clauses)
    therm = ThermometerEncoder(32).fit(counts_tr)
    Ctr = therm.transform(counts_tr).astype(np.float64)
    Cva = therm.transform(counts_va).astype(np.float64)
    combos = (("readout_binary", Ftr, Fva),
              ("readout_counts", Ctr, Cva),
              ("readout_all", np.concatenate([Ctr, Ftr], axis=1),
               np.concatenate([Cva, Fva], axis=1)))
    for name, Xtr, Xva in combos:
        if task == "classification":
            h = LogisticRegression(C=1.0, max_iter=5000, solver="liblinear")
            h.fit(Xtr, np.asarray(y_tr).astype(int))
            sc = h.predict_proba(Xva)
            sc = sc[:, 1] if sc.shape[1] == 2 else sc
            val = float(roc_auc_score(np.asarray(y_va).astype(int), sc))
            metric = "val_auc"
        else:
            h = Ridge(alpha=1.0)
            h.fit(Xtr, np.asarray(y_tr, dtype=float))
            sc = np.clip(h.predict(Xva), ystats["y_min"], ystats["y_max"])
            val = float(np.abs(sc - np.asarray(y_va, dtype=float)).mean())
            metric = "val_mae"
        rows.append(dict(variant=name, metric=metric, val=val,
                         n_features=int(Xtr.shape[1])))
    return rows


# ---------------------------------------------------------------- cells io

def load_cells():
    if not CELLS.exists():
        return []
    return [json.loads(l) for l in CELLS.read_text().splitlines() if l.strip()]


def append_cell(row):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(CELLS, "a") as f:
        f.write(json.dumps(row) + "\n")
        f.flush()
        os.fsync(f.fileno())


def run_cell(proxy: str, seed: int, control: str = ""):
    task = proxy_task(proxy)
    mode = control or "eval"
    ck = (proxy, seed, mode)
    if ck in {(r["proxy"], r["seed"], r["mode"]) for r in load_cells()}:
        print(f"[gctm] skip (cached) {ck}", flush=True)
        return
    cfg = cfg_for(proxy, task)
    t0 = time.time()
    _t, tr_s, tr_y, va_s, va_y = load_split(proxy)
    X_tr, y_tr, X_va, y_va, est = ensure_grids(proxy, tr_s, tr_y, va_s,
                                               va_y, cfg)
    # stage-2 controls reuse the eval ConvTM fit (labels permuted at the
    # readout only) - identical firing matrices, no refit.
    fit_mode = "eval" if mode == "shuffled_stage2" else mode
    firing_tr, firing_va, weights, ncls, wall, ystats = fit_convtm(
        proxy, seed, fit_mode, cfg, X_tr, y_tr, X_va, y_va, est)
    rows = score_variants(proxy, task, cfg, firing_tr, y_tr, firing_va,
                          y_va, weights, ncls, ystats, mode=mode, seed=seed)
    b2s = TWOSTAGE_BASELINE.get(proxy)
    base2s = b2s[0] if b2s and seed == 42 else (b2s[1] if b2s else None)
    import result_ledger
    for r in rows:
        row = dict(proxy=proxy, family=proxy_family(proxy), task=task,
                   seed=seed, mode=mode, cell_key=list(ck),
                   cfg={k: v for k, v in cfg.items()},
                   grid_S=ystats.get("S", ystats.get("grid_S")),
                   baseline2s=base2s, hp_base=HP_BASELINE.get(proxy),
                   fit_wall_s=round(wall, 1), wall_s=round(time.time() - t0, 1),
                   n_train=int(len(y_tr)), n_val=int(len(y_va)), **r)
        append_cell(row)
        result_ledger.record(
            source="gctm", benchmark=proxy, seed=seed,
            params={k: cfg.get(k) for k in
                    ("n_clauses", "T", "s", "epochs", "max_nodes",
                     "max_included_literals")} | {"task": task,
                                                  "features": "gctm-grid",
                                                  "impl": "gctm",
                                                  "head": r["variant"]},
            metrics={r["metric"]: r["val"], "variant": r["variant"],
                     "mode": mode, "wall_s": row["wall_s"]},
            extra={"protocol": "internal 80/20 train/val (hpopt)",
                   "n_features": r.get("n_features"),
                   "grid_S": row["grid_S"]})
    print(f"[gctm] {proxy} s{seed} {mode}: fit {wall:.0f}s total "
          f"{time.time() - t0:.0f}s | " +
          " ".join(f"{r['variant']}={r['val']:.4f}" for r in rows),
          flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--seeds", type=int, nargs="+", default=[42, 117])
    ap.add_argument("--controls", action="store_true",
                    help="seed-42 shuffled controls: reg = shuffled full "
                    "pipeline (labels), cls = shuffled_stage2 (readout)")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    proxies = [a.proxy] if a.proxy else (list(ALL_PROXIES) if a.all else [])
    if not proxies:
        ap.error("need --proxy or --all")
    jobs = [(p, s, "") for p in proxies for s in a.seeds]
    if a.controls:
        jobs += [(p, 42, "shuffled" if proxy_task(p) == "regression"
                  else "shuffled_stage2") for p in proxies]
    if a.workers > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(a.workers) as pool:
            pool.starmap(run_cell, jobs)
    else:
        for j in jobs:
            run_cell(*j)
    return 0


if __name__ == "__main__":
    sys.exit(main())
