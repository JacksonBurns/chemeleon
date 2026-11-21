#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GraphTM hyperparameter optimization (random search on internal splits).

Selection protocol
------------------
Proxy tasks per family (polaris hidden test sets are NEVER touched here):

  polaris-cls : tdcommons/dili, tdcommons/bbb-martins, tdcommons/herg
  polaris-reg : tdcommons/lipophilicity-astrazeneca, polaris/adme-fang-solu-1
  moleculeace : CHEMBL1862_Ki, CHEMBL4005_Ki, CHEMBL234_Ki

For each proxy we take the benchmark's TRAIN split only, carve an internal
80/20 train/val split (fixed seed, stratified for classification), fit the
GraphTM on the 80%, and rank by val metric: ROC-AUC (cls) / MAE (reg).

Search space (random search, seeded per trial):
  features   : preset spec strings (see molecule_graph.PRESETS)
  n_clauses  : 200 | 500 | 1000        (<=1000: IMA risk above, SETUP_REPORT 4.7)
  depth      : 2 | 3
  T          : 200 | 500 | 1000
  s          : 1.0 | 2.0 | 5.0         (grid {0.2,1.0,5.0} requested; 0.2 is
                                        structurally invalid: the kernel
                                        requires 1/s <= 1, s>=1.0 asserted)
  s_norm     : 0.2 | 1.0 | 5.0         (NOTE: compiled into #define S_NORM but
                                        unreferenced in the kernels -> no-op
                                        dim; kept in the grid, its marginal
                                        effect comes out as pure noise)
  max_included_literals : 4 | 6 | 8 | 16
  hypervector_size      : 128 | 256     (symbol vocab of the full preset union
                                        is 84; collision sanity in tests)
  epochs     : 15 | 25 | 40
  reg only   : n_thresholds 10 | 16 | 24 (reg_mode fixed 'rtm')

Modes
-----
  --proxy P --trials N --start I   run N trials of proxy P (append jsonl)
  --default P                      evaluate the aeb6da1-era global default
  --all [--trials-per-proxy N]     driver: subprocess-per-chunk (crash
                                   isolation), then aggregate + dump
                                   hpopt_best.yaml / hpopt_trials.json

Every trial is recorded in result_ledger with source="hpopt".

Single-GPU discipline: strictly sequential; one CUDA process at a time.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent      # models/graph_tsetlin_machine
sys.path.insert(0, str(HERE))

OUT_DIR = HERE / "output" / "hpopt"
TRIALS_JSONL = OUT_DIR / "trials.jsonl"

FAMILIES = {
    "polaris-cls": ["tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg"],
    "polaris-reg": ["tdcommons/lipophilicity-astrazeneca",
                    "polaris/adme-fang-solu-1"],
    "moleculeace-reg": ["CHEMBL1862_Ki", "CHEMBL4005_Ki", "CHEMBL234_Ki"],
}
PROXY_FAMILY = {p: f for f, ps in FAMILIES.items() for p in ps}

# aeb6da1-era global default (the config the pre-hpopt full sweep used)
GLOBAL_DEFAULT = {
    "features": "rich", "clauses": 1000, "depth": 2, "T": 1000, "s": 1.0,
    "s_norm": 1.0, "max_included_literals": 8, "hypervector_size": 128,
    "epochs": 25, "n_thresholds": 16,
}

FEATURE_GRID = [
    "basic",
    "rich",
    "rich,xtra1",
    "rich,xtra2",
    "rich,bondx",
    "rich,xtra1,xtra2",
    "rich,xtra1,bondx",
    "rich,xtra1,xtra2,bondx",
    "rich,xtra2,bondx",
    "basic,xtra1,xtra2,ringsz,bondx",
    "rich,ringsz",
]
CLAUSES = [200, 500, 1000]
DEPTHS = [2, 3]
TS = [200, 500, 1000]
SS = [1.0, 2.0, 5.0]           # see docstring: s=0.2 invalid (1/s > 1)
S_NORMS = [0.2, 1.0, 5.0]      # no-op dim (kernel never reads S_NORM)
MILS = [4, 6, 8, 16]
HVS = [128, 256]
EPOCHS = [15, 25, 40]
N_THRESHOLDS = [10, 16, 24]


def sample_config(rng, task: str) -> dict:
    cfg = {
        "features": FEATURE_GRID[rng.integers(len(FEATURE_GRID))],
        "clauses": CLAUSES[rng.integers(len(CLAUSES))],
        "depth": DEPTHS[rng.integers(len(DEPTHS))],
        "T": TS[rng.integers(len(TS))],
        "s": SS[rng.integers(len(SS))],
        "s_norm": S_NORMS[rng.integers(len(S_NORMS))],
        "max_included_literals": MILS[rng.integers(len(MILS))],
        "hypervector_size": HVS[rng.integers(len(HVS))],
        "epochs": EPOCHS[rng.integers(len(EPOCHS))],
    }
    if task == "regression":
        cfg["n_thresholds"] = N_THRESHOLDS[rng.integers(len(N_THRESHOLDS))]
    return cfg


def cfg_key(cfg: dict) -> str:
    return json.dumps({k: cfg[k] for k in sorted(cfg)}, sort_keys=True)


# ---------------------------------------------------------------- data loading

def load_proxy(proxy: str):
    """Return (family, task, train_smiles, y_train) for a proxy's TRAIN split.

    polaris: official train split (hidden test never loaded).
    moleculeace: official 'train' rows of the public benchmark CSV.
    """
    import numpy as np
    import pandas as pd
    if proxy.startswith("polaris/") or proxy.startswith("tdcommons/"):
        import polaris as po
        from polaris.utils.types import TargetType
        b = po.load_benchmark(proxy)
        tc = list(b.target_cols)[0]
        task = ("classification"
                if b.target_types[tc] == TargetType.CLASSIFICATION
                else "regression")
        train, _test = b.get_train_test_split()
        df = train.as_dataframe()
        smiles_col = list(b.input_cols)[0]
        return proxy_family(proxy), task, df[smiles_col].to_numpy(), \
            df[tc].to_numpy()
    df = pd.read_csv(
        "https://raw.githubusercontent.com/molML/MoleculeACE/7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/benchmark_data/"
        f"{proxy}.csv")
    tr = df[df["split"] == "train"]
    return proxy_family(proxy), "regression", tr["smiles"].to_numpy(), \
        tr["y"].to_numpy()


def proxy_family(proxy: str) -> str:
    for f, ps in FAMILIES.items():
        if proxy in ps:
            return f
    raise KeyError(proxy)


def internal_split(smiles, y, task, seed: int = 12345):
    from sklearn.model_selection import train_test_split
    strat = y.astype(int) if task == "classification" else None
    tr_s, va_s, tr_y, va_y = train_test_split(
        smiles, y, test_size=0.2, random_state=seed, stratify=strat)
    return tr_s, tr_y, va_s, va_y


# ---------------------------------------------------------------- trial runner

def run_trial(proxy: str, task: str, data, cfg: dict, seed: int = 42):
    import numpy as np
    import molecule_graph as mg
    from graph_tm_single import GraphTM
    import result_ledger

    tr_s, tr_y, va_s, va_y = data
    keep_tr = np.array([__import__("rdkit").Chem.MolFromSmiles(s) is not None
                        for s in tr_s])
    tr_s, tr_y = np.asarray(tr_s)[keep_tr], np.asarray(tr_y)[keep_tr]
    keep_va = np.array([__import__("rdkit").Chem.MolFromSmiles(s) is not None
                        for s in va_s])
    va_s, va_y = np.asarray(va_s)[keep_va], np.asarray(va_y)[keep_va]

    vocab = mg.build_symbol_vocab(list(tr_s), features=cfg["features"])
    t0 = time.time()
    if task == "classification":
        tm = GraphTM(
            n_clauses=cfg["clauses"], T=cfg["T"], s=cfg["s"],
            s_norm=cfg["s_norm"], depth=cfg["depth"], epochs=cfg["epochs"],
            hypervector_size=cfg["hypervector_size"],
            max_included_literals=cfg["max_included_literals"],
            task="classification", features=cfg["features"], seed=seed,
        )
        tm.fit(tr_s, tr_y.astype(int), vocab=vocab)
        scores = tm.score(va_s)
        margin = scores[:, 1] - scores[:, 0]
        probs = 1.0 / (1.0 + np.exp(-margin / 8.0))
        from sklearn.metrics import roc_auc_score
        metric = float(roc_auc_score(va_y.astype(int), probs))
        metric_name = "val_auc"
    else:
        tm = GraphTM(
            n_clauses=cfg["clauses"], T=cfg["T"], s=cfg["s"],
            s_norm=cfg["s_norm"], depth=cfg["depth"], epochs=cfg["epochs"],
            hypervector_size=cfg["hypervector_size"],
            max_included_literals=cfg["max_included_literals"],
            task="regression", reg_mode="rtm",
            n_thresholds=cfg["n_thresholds"],
            features=cfg["features"], seed=seed,
        )
        tm.fit(tr_s, tr_y.astype(float), vocab=vocab)
        pred = np.asarray(tm.predict_value(va_s), dtype=float)
        metric = float(np.abs(pred - va_y.astype(float)).mean())
        metric_name = "val_mae"
    secs = time.time() - t0
    row = {
        "proxy": proxy, "family": proxy_family(proxy), "task": task,
        "seed": seed, "config": cfg, "cfg_key": cfg_key(cfg),
        metric_name: metric, "wall_s": round(secs, 2),
        "n_train": int(len(tr_s)), "n_val": int(len(va_s)),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(TRIALS_JSONL, "a") as f:
        f.write(json.dumps(row) + "\n")
        f.flush()
        os.fsync(f.fileno())
    result_ledger.record(
        source="hpopt", benchmark=proxy, seed=seed,
        params={**cfg, "task": task, "reg_mode": ("rtm" if task == "regression" else None)},
        metrics={metric_name: metric, "wall_s": round(secs, 2),
                 "n_train": int(len(tr_s))},
        extra={"family": proxy_family(proxy), "protocol": "internal 80/20 train/val"},
    )
    print(json.dumps(row), flush=True)
    return row


# ---------------------------------------------------------------- chunk mode

def run_chunk(proxy: str, n_trials: int, start: int):
    _family, task, smiles, y = load_proxy(proxy)
    data = internal_split(smiles, y, task)
    print(f"[hpopt] {proxy} task={task} train={len(data[0])} val={len(data[2])}",
          flush=True)
    import numpy as np
    fam_idx = list(PROXY_FAMILY).index(proxy)
    for i in range(n_trials):
        idx = start + i
        rng = np.random.default_rng(20261121 + idx * 7919 + fam_idx * 131)
        cfg = sample_config(rng, task)
        t0 = time.time()
        try:
            run_trial(proxy, task, data, cfg)
        except Exception as e:  # noqa: BLE001 - log and continue
            print(f"[hpopt] TRIAL-FAIL {proxy} #{idx}: {type(e).__name__}: {e}",
                  flush=True)
            with open(TRIALS_JSONL, "a") as f:
                f.write(json.dumps({"proxy": proxy, "trial": idx, "config": cfg,
                                    "error": f"{type(e).__name__}: {e}",
                                    "wall_s": round(time.time() - t0, 2)}) + "\n")
    print(f"[hpopt] chunk done {proxy} trials {start}..{start + n_trials - 1}",
          flush=True)


def run_default(proxy: str):
    _family, task, smiles, y = load_proxy(proxy)
    data = internal_split(smiles, y, task)
    row = run_trial(proxy, task, data, dict(GLOBAL_DEFAULT))
    print(f"[hpopt] DEFAULT {proxy}: {row}", flush=True)


# ---------------------------------------------------------------- aggregation

def load_trials() -> list[dict]:
    if not TRIALS_JSONL.exists():
        return []
    out = []
    for line in TRIALS_JSONL.read_text().splitlines():
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def normalize(trials: list[dict]):
    """Attach 'gain' = improvement over the per-proxy baseline (positive =
    better): AUC: auc - base; MAE: base - mae (scaled by base)."""
    base = {}
    for t in trials:
        if t.get("config") == GLOBAL_DEFAULT:
            m = t.get("val_auc", t.get("val_mae"))
            base[t["proxy"]] = (m, "auc" if "val_auc" in t else "mae")
    for t in trials:
        if "error" in t:
            t["gain"] = None
            continue
        p = t["proxy"]
        if p in base:
            b, kind = base[p]
            m = t.get("val_auc", t.get("val_mae"))
            t["gain"] = float((m - b) if kind == "auc" else (b - m) / max(b, 1e-9))
            t["baseline"] = b
        else:
            t["gain"] = None
    return trials, base


def best_per_proxy(trials, base):
    best = {}
    for p in PROXY_FAMILY:
        cand = [t for t in trials if t["proxy"] == p and t.get("gain") is not None]
        if not cand:
            continue
        top = max(cand, key=lambda t: t["gain"])
        best[p] = {
            "config": top["config"], "family": top["family"], "task": top["task"],
            "metric_name": "val_auc" if "val_auc" in top else "val_mae",
            "metric": top.get("val_auc", top.get("val_mae")),
            "baseline": top.get("baseline"), "gain": top["gain"],
            "n_trials": len(cand),
        }
    return best


def marginal_means(trials, base):
    """Mean gain per value of each dimension, per family (which dims matter)."""
    dims = ["features", "clauses", "depth", "T", "s", "s_norm",
            "max_included_literals", "hypervector_size", "epochs",
            "n_thresholds"]
    out = {}
    for fam in FAMILIES:
        rows = [t for t in trials
                if t["family"] == fam and t.get("gain") is not None]
        acc: dict = {}
        for d in dims:
            for t in rows:
                v = t["config"].get(d)
                if v is None:
                    continue
                acc.setdefault(d, {}).setdefault(str(v), []).append(t["gain"])
        out[fam] = {d: {v: [round(float(np.mean(g)), 4), len(g)]
                        for v, g in vals.items() if len(g) >= 2}
                    for d, vals in acc.items()}
    return out


import numpy as np  # noqa: E402  (used in marginal_means)


def family_best(trials):
    """Aggregated best config per family: among the union of per-proxy top-5
    configs of that family, the one with the best mean gain (deduped by
    cfg_key); ties -> config seen on more proxies."""
    out = {}
    for fam, proxies in FAMILIES.items():
        pool: dict[str, dict] = {}
        for p in proxies:
            cand = sorted(
                [t for t in trials
                 if t["proxy"] == p and t.get("gain") is not None],
                key=lambda t: -t["gain"])[:5]
            for t in cand:
                e = pool.setdefault(t["cfg_key"],
                                    {"config": t["config"], "gains": [],
                                     "n_proxy": 0, "family": fam})
                e["gains"].append(t["gain"])
                e["n_proxy"] += 1
        ranked = sorted(pool.values(),
                        key=lambda e: (-(np.mean(e["gains"])),
                                       -e["n_proxy"]))
        out[fam] = ranked[0] if ranked else None
    return out


def dump_yaml(path: Path, best_by_proxy, fam_best, marginals, base, n_trials):
    import yaml
    doc = {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "n_trials": int(n_trials),
        "protocol": ("internal 80/20 train/val split of the benchmark TRAIN "
                     "split only (polaris hidden test untouched); rank by "
                     "val AUC (cls) / val MAE (reg); gain = improvement over "
                     "the aeb6da1-era global default evaluated on the same "
                     "split (AUC: auc-base; MAE: (base-mae)/base)"),
        "global_default_aeb6da1": GLOBAL_DEFAULT,
        "baseline_on_internal_split": {p: m for p, (m, k) in base.items()},
        "per_proxy_best": best_by_proxy,
        "per_family_best": {f: (e["config"] if e else None)
                            for f, e in fam_best.items()},
        "per_family_best_detail": {
            f: ({"mean_gain": round(float(np.mean(e["gains"])), 4),
                 "n_top5_entries": e["n_proxy"]} if e else None)
            for f, e in fam_best.items()},
        "marginal_gain_by_dim": marginals,
        "notes": [
            "s grid {0.2,1.0,5.0} requested; 0.2 is structurally invalid "
            "(kernel asserts s>=1.0 since Type-I feedback prob = 1/s), so "
            "the grid is {1.0,2.0,5.0}.",
            "s_norm is compiled to #define S_NORM but the CUDA kernels never "
            "reference it: it is a NO-OP dimension; its marginal spread is "
            "pure seed noise (verify in marginal_gain_by_dim).",
            "bondx features enlarge the edge-type alphabet (192 max, <= "
            "message_size 256), NOT the node hypervector symbol space; atom "
            "presets add one-hot symbols (vocab 84 at full union), so "
            "hypervector_size 128 stays collision-safe (2-of-128).",
            "clauses kept <= 1000 (intermittent CUDA IMA above ~2000 clauses "
            "x 2000 graphs, reference/SETUP_REPORT.md 4.7).",
            "Per-family bests are applied to every benchmark of that task "
            "family in the tuned full sweep (mapping documented in "
            "hpopt_best.yaml + sweep README).",
            "Negative family transfer (observed in the tuned full sweep): the "
            "polaris-cls best (selected on dili/bbb-martins/herg, ROC-AUC "
            "main) LOSES to the untuned 1000-clause config on the PR-AUC-main "
            "pkis2 random-split benchmarks (ret 0.457->0.299, kit "
            "0.381->0.359). Proxy AUC gains do not transfer to PR-AUC on "
            "heavy-tailed random splits; consider a per-main-metric family "
            "split (cls-roc vs cls-pr) in a future hpopt.",
            "Non-finite main metrics (spearmanr NaN from constant collapse: "
            "adme-fang-rppb-1 all seeds, tdcommons/vdss-lombardo seeds "
            "709/9001) are omitted from analysis results_dict files "
            "(ast.literal_eval cannot encode NaN); see make_analysis_md WARN "
            "lines.",
        ],
    }
    def _plain(o):
        """Recursively de-alias + cast numpy scalars so yaml stays numeric
        and anchor-free (human-inspectable)."""
        if isinstance(o, dict):
            return {k: _plain(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [_plain(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return float(o)
        if isinstance(o, (np.integer, int)):
            return int(o)
        return o
    with open(path, "w") as f:
        yaml.dump(_plain(doc), f, default_flow_style=False, sort_keys=False,
                  width=100)


def run_all(n_trials_per_proxy: int, chunk: int, gpu_timeout: int):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log = open(OUT_DIR / "hpopt.log", "a")
    def lw(msg):
        print(msg, flush=True)
        print(time.strftime("[%Y-%m-%d %H:%M:%S] ") + msg, file=log, flush=True)

    # 1) baselines: global default on every proxy
    done_default = {t["proxy"] for t in load_trials()
                    if t.get("config") == GLOBAL_DEFAULT and "error" not in t}
    for p in PROXY_FAMILY:
        if p in done_default:
            continue
        r = subprocess.run(
            [sys.executable, __file__, "--default", p],
            cwd=str(HERE), capture_output=True, text=True, timeout=gpu_timeout)
        lw(f"default {p} rc={r.returncode}")
        if r.returncode != 0:
            lw(f"  stderr tail: {r.stderr[-500:]}")

    # 2) trials per proxy, in chunks (crash-isolated; resumable via jsonl counts)
    for p in PROXY_FAMILY:
        have = sum(1 for t in load_trials() if t.get("proxy") == p
                   and "error" not in t and t.get("config") != GLOBAL_DEFAULT)
        n_todo = max(0, n_trials_per_proxy - have)
        lw(f"plan {p}: have={have} todo={n_todo}")
        start = have
        i = 0
        while i < n_todo:
            n = min(chunk, n_todo - i)
            r = subprocess.run(
                [sys.executable, __file__, "--proxy", p,
                 "--trials", str(n), "--start", str(start + i)],
                cwd=str(HERE), capture_output=True, text=True,
                timeout=gpu_timeout * n)
            lw(f"chunk {p} start={start + i} n={n} rc={r.returncode}")
            if r.returncode != 0:
                lw(f"  stderr tail: {r.stderr[-800:]}")
            # count what actually landed (crash -> fewer rows than n)
            landed = sum(1 for t in load_trials()
                         if t.get("proxy") == p and "error" not in t
                         and t.get("config") != GLOBAL_DEFAULT)
            step = max(landed - (start + i), 1)
            i += step
    # 3) aggregate
    finalize()


def finalize():
    trials = load_trials()
    trials, base = normalize(trials)
    best = best_per_proxy(trials, base)
    fam = family_best(trials)
    marg = marginal_means(trials, base)
    n = len([t for t in trials if "error" not in t])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "hpopt_trials.json", "w") as f:
        json.dump(trials, f, indent=2)
    import yaml  # noqa: F811
    dump_yaml(HERE / "hpopt_best.yaml", best, fam, marg, base, n)
    with open(OUT_DIR / "hpopt_trials.json", "w") as f:
        json.dump(trials, f, indent=2)
    print(f"[hpopt] aggregated n_trials={n} -> hpopt_best.yaml", flush=True)
    for p, e in best.items():
        print(f"  best {p:45s} gain={e['gain']:+.4f} {e['metric_name']}="
              f"{e['metric']:.4f} base={e['baseline']} cfg={e['config']}",
              flush=True)
    for f_, e in fam.items():
        if e:
            print(f"  FAMILY {f_:16s} mean_gain={np.mean(e['gains']):+.4f} "
                  f"cfg={e['config']}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--proxy", help="run chunk mode on this proxy")
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--default", metavar="PROXY",
                    help="evaluate the global default config on PROXY")
    ap.add_argument("--all", action="store_true", help="driver mode")
    ap.add_argument("--trials-per-proxy", type=int, default=24)
    ap.add_argument("--chunk", type=int, default=6,
                    help="trials per subprocess chunk (crash isolation)")
    ap.add_argument("--gpu-timeout", type=int, default=900,
                    help="per-trial wall cap in driver mode")
    ap.add_argument("--finalize", action="store_true",
                    help="aggregate existing trials.jsonl only")
    a = ap.parse_args()
    if a.all:
        run_all(a.trials_per_proxy, a.chunk, a.gpu_timeout)
    elif a.finalize:
        finalize()
    elif a.default:
        run_default(a.default)
    elif a.proxy:
        run_chunk(a.proxy, a.trials, a.start)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
