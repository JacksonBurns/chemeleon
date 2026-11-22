#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Three-way comparison: single-stage LARGE sweep vs two-stage (2s) sweep.

Reads results_<set>_single.json (large dir) + results_<set>_two-stage.json
(2s dir), identifies each benchmark's main metric from the per-seed JSONs
(verify_sweep method), and prints a markdown table per benchmark:
main metric | single mean±std | 2s mean±std | delta | 2s win? |
2s shuffled-stage2 control | mean-const baseline (reg) | RF-Morgan | CheMeleon.

Also prints win/tie/loss counts (cls, reg, total) and control-pass counts.

Usage: python scripts/compare_2s_vs_single.py polaris \
           output/benchmark_polaris_large output/benchmark_polaris_2s
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]     # models/graph_tsetlin_machine
REPO = HERE.parents[1]                          # repo root (chemeleon-working)
sys.path.insert(0, str(HERE / "scripts"))
from summarize_benchmarks import ANALYSIS, parse_baseline_md, canon  # noqa: E402

LOWER_BETTER = {"mae", "mean_absolute_error", "rmse", "mean_squared_error",
                "root_mean_squared_error"}


def main_metric_of(dir_: Path, setname: str, impl: str) -> dict[str, str]:
    agg = json.loads((dir_ / f"results_{setname}_{impl}.json").read_text())
    out = {}
    for f in sorted((dir_ / "per_seed").glob("*.json")):
        d = json.loads(f.read_text())
        if d.get("mode", "eval") != "eval":
            continue
        b, s = d["benchmark"], str(d["seed"])
        v = agg["results"].get(b, {}).get(s)
        if v is None:
            continue
        for k, mv in d["metrics"].items():
            if isinstance(mv, (int, float)) and (
                    (v == v and mv == mv and abs(float(mv) - float(v)) < 1e-9)
                    or (v != v and mv != mv)):
                out[b] = k
                break
    return out


def seedvals(agg: dict, b: str) -> list[float]:
    return [x for x in agg["results"].get(b, {}).values()
            if isinstance(x, (int, float)) and x == x]


def ctrl_mean(dir_: Path, setname: str, impl: str, mode: str) -> dict[str, float]:
    p = dir_ / f"results_{setname}_{impl}_{mode}.json"
    if not p.exists():
        return {}
    agg = json.loads(p.read_text())
    out = {}
    for b, seeds in agg["results"].items():
        vs = [v for v in seeds.values() if v == v]
        if vs:
            out[b] = float(np.mean(vs))
    return out


def per_seed_metric(dir_: Path, impl: str, metric: str) -> dict[str, list[float]]:
    """benchmark -> per-seed values of a named metric (from per-seed JSONs)."""
    out: dict[str, list[float]] = {}
    import glob
    for f in glob.glob(str(dir_ / "per_seed" / "*.json")):
        d = json.loads(Path(f).read_text())
        if d.get("mode", "eval") != "eval":
            continue
        v = d["metrics"].get(metric)
        if isinstance(v, (int, float)):
            out.setdefault(d["benchmark"], []).append(float(v))
    return out


def main() -> int:
    setname = sys.argv[1]
    single_dir = Path(sys.argv[2])
    twodir = Path(sys.argv[3])
    b0 = json.loads((single_dir / f"results_{setname}_single.json").read_text())
    b1 = json.loads((twodir / f"results_{setname}_two-stage.json").read_text())
    mm = main_metric_of(twodir, setname, "two-stage")
    mm0 = main_metric_of(single_dir, setname, "single")
    types = json.loads((twodir / f"benchmark_types_{setname}_full.json")
                       .read_text())
    shuf2 = ctrl_mean(twodir, setname, "two-stage", "shuffled_stage2")
    base = ctrl_mean(twodir, setname, "two-stage", "mean_baseline")
    baselines = {m: parse_baseline_md(REPO / rel)
                 for m, rel in ANALYSIS[setname].items()}

    common = sorted(set(b0["results"]) & set(b1["results"]))

    def fmtv(mv):
        return f"{np.mean(mv):.3f}" if mv else "-"

    print(f"| benchmark | type | metric | single (large) | two-stage | delta | "
          f"2s>ctrl | RF-Morgan | CheMeleon |")
    print("|---|---|---|---|---|---|---|---|---|")
    wins = {"cls": [0, 0, 0], "reg": [0, 0, 0]}  # win/tie/loss vs single
    ctrl_pass = 0
    ctrl_n = 0
    movers = []
    for b in common:
        metric = mm.get(b, mm0.get(b, "?"))
        v0, v1 = seedvals(b0, b), seedvals(b1, b)
        if not v0 or not v1:
            continue
        m0, m1 = float(np.mean(v0)), float(np.mean(v1))
        s0 = float(np.std(v0)) if len(v0) > 1 else 0.0
        s1 = float(np.std(v1)) if len(v1) > 1 else 0.0
        lower = metric in LOWER_BETTER
        d = m1 - m0
        rel = abs(d) / max(abs(m0), 1e-9)
        better = (d < 0) if lower else (d > 0)
        tie = abs(d) < 0.005 * max(abs(m0), 1e-9)
        t = types.get(b, "cls")
        wins[t][2 if not (better or tie) else (0 if better else 1)] += 1
        cp = "-"
        if b in shuf2:
            ctrl_n += 1
            ok = (shuf2[b] > m1) if lower else (shuf2[b] < m1)
            cp = f"{shuf2[b]:.3f} {'PASS' if ok else 'FAIL'}"
            ctrl_pass += int(ok)
        key = canon(metric)
        rfm = baselines["RF-Morgan"].get(b, {})
        che = baselines["CheMeleon"].get(b, {})
        # (fmtv defined at top of main)
        mark = "*" if better else ("~" if tie else "")
        print(f"| `{b}` | {t} | {metric} | {m0:.3f} ± {s0:.3f} | "
              f"{m1:.3f} ± {s1:.3f} | {d:+.3f}{mark} | {cp} | "
              f"{fmtv(rfm.get(key, []))} | {fmtv(che.get(key, []))} |")
        movers.append((rel, b, m0, m1, better))
    n = len(common)
    tw = sum(wins["cls"][0] + wins["reg"][0] for _ in [0])
    print(f"\nTOTAL {n}: two-stage beats single on "
          f"{wins['cls'][0] + wins['reg'][0]} ({wins['cls'][0]} cls / "
          f"{wins['reg'][0]} reg), ties {wins['cls'][1] + wins['reg'][1]}, "
          f"losses {wins['cls'][2] + wins['reg'][2]}")
    print(f"shuffled-stage2 control: two-stage beats control on "
          f"{ctrl_pass}/{ctrl_n} scored benchmarks")
    movers.sort(reverse=True)
    print("\nTop movers (relative |delta|):")
    for rel, b, m0, m1, better in movers[:8]:
        print(f"  {b:45s} {m0:.3f} -> {m1:.3f} ({'WIN' if better else 'LOSS'} "
              f"{rel*100:.1f}%)")
    # supplementary: overall RMSE (MoleculeACE suite convention, paper metric)
    if setname == "moleculeace":
        r0 = per_seed_metric(single_dir, "single", "rmse")
        r1 = per_seed_metric(twodir, "two-stage", "rmse")
        print("\n## Overall RMSE (MoleculeACE suite metric), mean ± std / 5 seeds\n")
        print("| benchmark | single RMSE | two-stage RMSE | delta | RF-Morgan RMSE | CheMeleon RMSE |")
        print("|---|---|---|---|---|---|")
        rwins = 0
        for b in sorted(set(r0) & set(r1)):
            a0, a1 = [x for x in r0[b] if x == x], [x for x in r1[b] if x == x]
            m0, m1 = float(np.mean(a0)), float(np.mean(a1))
            d = m1 - m0
            rwins += int(d < 0)
            print(f"| `{b}` | {m0:.3f} ± {np.std(a0):.3f} | {m1:.3f} ± {np.std(a1):.3f} | "
                  f"{d:+.3f}{' *' if d < 0 else ''} | "
                  f"{fmtv(baselines['RF-Morgan'].get(b, {}).get('rmse', []))} | "
                  f"{fmtv(baselines['CheMeleon'].get(b, {}).get('rmse', []))} |")
        print(f"\ntwo-stage beats single on {rwins}/{len(set(r0) & set(r1))} RMSE benchmarks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
