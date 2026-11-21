#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""hpopt2: hyperparameter optimization at LARGE clause counts.

Same machinery/protocol as scripts/hpopt.py (internal 80/20 train split of
the proxy TRAIN data; polaris hidden test untouched; rank by val AUC (cls) /
val MAE (reg); gain = improvement over the global-default config evaluated
on the same split), with the search grid opened to the paper-scale regime
the CUDA IMA cap previously forbade:

  n_clauses  : 2000 | 4000 | 8000 | 10000
  depth      : 2 | 3
  T          : 200 | 500 | 1000 | 2000
  epochs     : 15 | 25 | 40
  features   : preset strings incl. the full 84-symbol union
  (s, s_norm, max_included_literals, hypervector_size, n_thresholds as before)

Trials append to output/hpopt2/trials.jsonl; ledger source = "hpopt2".
Aggregation dumps hpopt_best_large.yaml (structure identical to
hpopt_best.yaml).

Usage (repo root models/graph_tsetlin_machine):
  python scripts/hpopt2.py --all --trials-per-proxy 12   # driver, resumable
  python scripts/hpopt2.py --proxy P --trials N --start I
  python scripts/hpopt2.py --default P
  python scripts/hpopt2.py --finalize
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # models/graph_tsetlin_machine
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

import hpopt  # noqa: E402

# --- large-scale grid overrides --------------------------------------------
hpopt.CLAUSES = [2000, 4000, 8000, 10000]
hpopt.DEPTHS = [2, 3]
hpopt.TS = [200, 500, 1000, 2000]
hpopt.EPOCHS = [15, 25]   # budget: 40-epoch trials at 10k clauses on 5.8k-graph
                          # proxies exceed the 2h sweep window; 15/25 suffices
hpopt.OUT_DIR = HERE / "output" / "hpopt2"
hpopt.TRIALS_JSONL = hpopt.OUT_DIR / "trials.jsonl"

# ledger source tag: patch result_ledger.record so hpopt.run_trial logs hpopt2
import result_ledger  # noqa: E402
_orig_record = result_ledger.record


def _record_hpopt2(*args, **kwargs):
    if kwargs.get("source") == "hpopt":
        kwargs["source"] = "hpopt2"
    return _orig_record(*args, **kwargs)


result_ledger.record = _record_hpopt2

NOTES = [
    "hpopt2: clause grid opened to 2000-10000 after the CUDA IMA fix "
    "(curand state-pool OOB guard + grid clamp + 64-bit offset casts; see "
    "models/graph_tsetlin_machine/CAPACITY_REPORT.md). The pre-fix hpopt "
    "cap of <=1000 clauses is lifted.",
    "s grid {1.0, 2.0, 5.0}: s=0.2 is structurally invalid (Type-I feedback "
    "probability 1/s requires s>=1.0, asserted).",
    "s_norm compiles to #define S_NORM but kernels never reference it: NO-OP "
    "dimension; its marginal spread is seed noise.",
    "features grid includes the full union 'basic,rich,xtra1,xtra2,ringsz,"
    "bondx' (84 symbols); hypervector_size 128 is collision-safe (2-of-128).",
    "clauses x T: at T>=2x the reachable vote sum the vote saturates; large "
    "clause banks multiply per-graph fit cost (sample-by-sample loop, ~1.5-2k "
    "graphs/s at 2000-10000 clauses on the RTX 6000).",
]


def load_trials():
    return hpopt.load_trials()


def finalize():
    import numpy as np
    trials = load_trials()
    trials, base = hpopt.normalize(trials)
    best = hpopt.best_per_proxy(trials, base)
    fam = hpopt.family_best(trials)
    marg = hpopt.marginal_means(trials, base)
    n = len([t for t in trials if "error" not in t])
    hpopt.OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(hpopt.OUT_DIR / "hpopt_trials.json", "w") as f:
        json.dump(trials, f, indent=2)
    hpopt.dump_yaml(HERE / "hpopt_best_large.yaml", best, fam, marg, base, n)
    # append hpopt2-specific notes (dump_yaml embeds hpopt's cap notes)
    import yaml
    doc = yaml.safe_load((HERE / "hpopt_best_large.yaml").read_text())
    doc["grid"] = {
        "clauses": hpopt.CLAUSES, "depth": hpopt.DEPTHS, "T": hpopt.TS,
        "epochs": hpopt.EPOCHS, "s": hpopt.SS,
        "features": hpopt.FEATURE_GRID,
    }
    doc["notes"] = NOTES + doc.get("notes", [])
    doc["generator"] = "scripts/hpopt2.py"
    with open(HERE / "hpopt_best_large.yaml", "w") as f:
        yaml.dump(doc, f, default_flow_style=False, sort_keys=False, width=100)
    print(f"[hpopt2] aggregated n_trials={n} -> hpopt_best_large.yaml", flush=True)
    for p, e in best.items():
        print(f"  best {p:45s} gain={e['gain']:+.4f} {e['metric_name']}="
              f"{e['metric']:.4f} base={e['baseline']} cfg={e['config']}",
              flush=True)
    for f_, e in fam.items():
        if e:
            print(f"  FAMILY {f_:16s} mean_gain={np.mean(e['gains']):+.4f} "
                  f"cfg={e['config']}", flush=True)


def run_all(n_trials_per_proxy: int, chunk: int, gpu_timeout: int):
    hpopt.OUT_DIR.mkdir(parents=True, exist_ok=True)
    log = open(hpopt.OUT_DIR / "hpopt2.log", "a")

    def lw(msg):
        print(msg, flush=True)
        print(time.strftime("[%Y-%m-%d %H:%M:%S] ") + msg, file=log, flush=True)

    done_default = {t["proxy"] for t in load_trials()
                    if t.get("config") == hpopt.GLOBAL_DEFAULT
                    and "error" not in t}
    for p in hpopt.PROXY_FAMILY:
        if p in done_default:
            continue
        r = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--default", p],
            cwd=str(HERE), capture_output=True, text=True, timeout=gpu_timeout)
        lw(f"default {p} rc={r.returncode}")
        if r.returncode != 0:
            lw(f"  stderr tail: {r.stderr[-500:]}")

    for p in hpopt.PROXY_FAMILY:
        have = sum(1 for t in load_trials() if t.get("proxy") == p
                   and "error" not in t
                   and t.get("config") != hpopt.GLOBAL_DEFAULT)
        n_todo = max(0, n_trials_per_proxy - have)
        lw(f"plan {p}: have={have} todo={n_todo}")
        start = have
        i = 0
        while i < n_todo:
            n = min(chunk, n_todo - i)
            r = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()),
                 "--proxy", p, "--trials", str(n), "--start", str(start + i)],
                cwd=str(HERE), capture_output=True, text=True,
                timeout=gpu_timeout * n)
            lw(f"chunk {p} start={start + i} n={n} rc={r.returncode}")
            if r.returncode != 0:
                lw(f"  stderr tail: {r.stderr[-800:]}")
            landed = sum(1 for t in load_trials()
                         if t.get("proxy") == p and "error" not in t
                         and t.get("config") != hpopt.GLOBAL_DEFAULT)
            step = max(landed - (start + i), 1)
            i += step
    finalize()


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--proxy")
    ap.add_argument("--trials", type=int, default=12)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--default", metavar="PROXY")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--trials-per-proxy", type=int, default=12)
    ap.add_argument("--chunk", type=int, default=4)
    ap.add_argument("--gpu-timeout", type=int, default=1800)
    ap.add_argument("--finalize", action="store_true")
    a = ap.parse_args()
    if a.all:
        run_all(a.trials_per_proxy, a.chunk, a.gpu_timeout)
    elif a.finalize:
        finalize()
    elif a.default:
        hpopt.run_default(a.default)
    elif a.proxy:
        hpopt.run_chunk(a.proxy, a.trials, a.start)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
