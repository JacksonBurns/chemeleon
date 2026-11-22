#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Sequential, crash-resilient GraphTM benchmark sweep driver.

Runs ONE (benchmark, seed) at a time as a fresh ``evaluate.py`` subprocess so
a CUDA kernel crash (intermittent illegal-memory-access above ~1000 clauses x
~2000 graphs, SETUP_REPORT.md 4.7) can only ever kill one cell of the sweep,
never the whole thing. A crashed cell is retried once at --retry-clauses, then
recorded in ``<out_dir>/failures.jsonl`` and skipped (honest SKIP list).

Single-GPU discipline: strictly sequential, one child process at a time.

Priority order: classification benchmarks first, then regression (so an
interrupted sweep leaves the committable half done).

Resumable: cells already present in ``results_<set>_<impl>.json`` are skipped.

Usage (repo root models/graph_tsetlin_machine):
    python scripts/run_benchmark_sweep.py --benchmark-set polaris \
        --out-dir output/benchmark_polaris --seeds 42 117 709 1701 9001 \
        --impl single --clauses 1000 --depth 2 --epochs 25 --features rich \
        --reg-mode rtm --tag sweep_polaris
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # models/graph_tsetlin_machine
PROBE = r"""
import json, sys, os
import polaris as po
from polaris.utils.types import TargetType
names = sys.argv[1].split(",")
out = {}
for n in names:
    if n.startswith("polaris/") or n.startswith("tdcommons/"):
        b = po.load_benchmark(n)
        tc = list(b.target_cols)[0]
        out[n] = "cls" if b.target_types[tc] == TargetType.CLASSIFICATION else "reg"
    else:
        out[n] = "reg"   # MoleculeACE is a regression benchmark suite
print(json.dumps(out))
"""


def log(lines, path: Path, msg: str) -> None:
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    text = f"[{stamp}] {msg}"
    print(text, flush=True)
    with open(path, "a") as f:
        f.write(text + "\n")
        f.flush()
        os.fsync(f.fileno())


def result_json_path(out_dir: Path, bset: str, impl: str, mode: str = "eval") -> Path:
    suffix = "" if mode == "eval" else (
        "_mean_baseline" if mode == "mean-baseline"
        else "_shuffled_stage2" if mode == "shuffled-stage2"
        else "_shuffled")
    return out_dir / f"results_{bset}_{impl}{suffix}.json"


def done_cells(out_dir: Path, bset: str, impl: str, mode: str) -> set[tuple[str, str]]:
    p = result_json_path(out_dir, bset, impl, mode)
    if not p.exists():
        return set()
    try:
        d = json.loads(p.read_text())
    except json.JSONDecodeError:
        return set()
    return {(b, str(s)) for b, seeds in d.get("results", {}).items() for s in seeds}


def merge_overrides(params_map: dict, task_type: str, defaults: dict,
                    b: str) -> dict:
    """Per-cell parameter resolution: CLI defaults < __default__ < family
    key ('cls'/'reg') < exact benchmark name. Pure function (tested in
    test_sweep_params.py)."""
    merged = dict(defaults)
    for src in (params_map.get("__default__"), params_map.get(task_type),
                params_map.get(b)):
        if src:
            merged.update(src)
    return merged


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--benchmark-set", required=True, choices=("polaris", "moleculeace"))
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[42, 117, 709, 1701, 9001])
    ap.add_argument("--impl", default="single")
    ap.add_argument("--clauses", type=int, default=1000)
    ap.add_argument("--retry-clauses", type=int, default=500,
                    help="clauses used for the single retry after a crash")
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--features", default="rich")
    ap.add_argument("--reg-mode", default="rtm")
    ap.add_argument("--T", type=int, default=1000)
    ap.add_argument("--s", type=float, default=1.0)
    ap.add_argument("--s-norm", type=float, default=1.0)
    ap.add_argument("--n-thresholds", type=int, default=16)
    ap.add_argument("--hypervector-size", type=int, default=None)
    ap.add_argument("--max-included-literals", type=int, default=None)
    ap.add_argument("--head", default=None,
                    help="two-stage: stage-2 head (tm2|ridge|logistic); "
                         "overridable per benchmark via --params-yaml key 'head'")
    ap.add_argument("--encoding", default=None,
                    help="two-stage: counts-thermometer|full-binary; "
                         "params-yaml key 'encoding'")
    ap.add_argument("--head-features", default=None,
                    help="two-stage: counts|all; params-yaml key 'head_features'")
    ap.add_argument("--bits-per-count", type=int, default=None,
                    help="two-stage: thermometer bits cap per count column; "
                         "params-yaml key 'bits_per_count'")
    ap.add_argument("--params-yaml", default=None,
                    help="YAML map benchmark_name -> param overrides (features,"
                         " clauses, depth, T, s, s_norm, epochs, n_thresholds,"
                         " hypervector_size, max_included_literals, reg_mode),"
                         " applied per cell on top of the CLI defaults; "
                         "'__default__' key + family keys ('cls','reg') "
                         "supported. The hpopt tuned sweep uses this.")
    ap.add_argument("--mode", choices=("eval", "mean-baseline", "shuffled",
                                       "shuffled-stage2"),
                    default="eval",
                    help="mean-baseline: constant mean-of-train predictor (reg). "
                         "shuffled: shuffled-label control (all benchmarks). "
                         "shuffled-stage2: two-stage control — stage 1 trains "
                         "on real labels, only stage 2 sees permuted labels.")
    ap.add_argument("--tag", default=None, help="ledger sweep tag (source suffix)")
    ap.add_argument("--benchmarks", nargs="+", default=None,
                    help="restrict to these benchmark names")
    ap.add_argument("--env", default="graph-tm")
    ap.add_argument("--timeout", type=int, default=1800, help="per-run wall seconds")
    ap.add_argument("--no-resume", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    logfile = out_dir / "sweep.log"
    failures_path = out_dir / "failures.jsonl"

    # ---- benchmark list -------------------------------------------------
    sys.path.insert(0, str(HERE))
    os.environ.setdefault("BENCHMARK_SET", args.benchmark_set)
    ev = (HERE / "evaluate.py").read_text()
    import re
    var = ("POLARIS_BENCHMARKS" if args.benchmark_set == "polaris"
           else "MOLECULEACE_BENCHMARKS")
    m = re.search(var + r"\s*=\s*\(([^)]*)\)", ev, re.S)
    benchmarks = re.findall(r'"([^"]+)"', m.group(1))
    if args.benchmarks:
        benchmarks = [b for b in benchmarks if b in args.benchmarks]

    # ---- per-benchmark param overrides (hpopt tuned sweep) --------------
    params_map: dict = {}
    if args.params_yaml:
        import yaml
        params_map = yaml.safe_load(Path(args.params_yaml).read_text())
        # tolerate nesting under a top-level key (hpopt_best.yaml shape)
        if set(params_map) <= {"per_benchmark", "families", "mapping"}:
            params_map = (params_map.get("per_benchmark")
                          or params_map.get("mapping")
                          or params_map.get("families") or {})

    # ---- task types (classification first, then regression) -------------
    # Cache is keyed on the FULL benchmark list of this set: a partial run
    # (e.g. --benchmarks subset for baselines) must not poison later phases.
    types_path = out_dir / f"benchmark_types_{args.benchmark_set}_full.json" \
        if not args.benchmarks else out_dir / "benchmark_types.json"
    types = None
    if types_path.exists():
        types = json.loads(types_path.read_text())
        missing = [b for b in benchmarks if b not in types]
        if missing:
            types_path.unlink()
            types = None
    if types is None:
        r = subprocess.run(
            ["conda", "run", "-n", args.env, "python", "-c", PROBE,
             ",".join(benchmarks)],
            cwd=str(HERE), capture_output=True, text=True,
        )
        if r.returncode != 0:
            print("PROBE FAILED:", r.stderr[-3000:])
            return 2
        types = json.loads(r.stdout.strip().splitlines()[-1])
        types_path.write_text(json.dumps(types, indent=2))
    benchmarks.sort(key=lambda b: (types[b] == "reg", b))

    # ---- build the shared evaluate.py command ---------------------------
    base_cmd = ["conda", "run", "-n", args.env, "python",
                str(HERE / "evaluate.py"), str(out_dir)]
    # non-param flags (param flags are emitted per-cell by cell_cmd so
    # --params-yaml overrides are not clobbered by argparse last-wins)
    common = ["--impl", args.impl]
    if args.mode == "mean-baseline":
        common.append("--mean-baseline")
    if args.mode == "shuffled":
        common.append("--shuffle-labels")
    if args.mode == "shuffled-stage2":
        common.append("--shuffle-stage2")
    tag = args.tag or f"{args.benchmark_set}_{args.mode}"
    env = {**os.environ, "BENCHMARK_SET": args.benchmark_set,
           "PYTHONUNBUFFERED": "1"}

    done = set() if args.no_resume else done_cells(
        out_dir, args.benchmark_set, args.impl, args.mode)
    n_total = len(benchmarks) * len(args.seeds)
    log([], logfile, f"SWEEP START set={args.benchmark_set} mode={args.mode} "
        f"benchmarks={len(benchmarks)} seeds={args.seeds} clauses={args.clauses} "
        f"depth={args.depth} epochs={args.epochs} features={args.features} "
        f"reg-mode={args.reg_mode} total_cells={n_total} resumed_done={len(done)} "
        f"tag={tag}")

    def cell_cmd(b: str, seed: int, clauses: int) -> list[str]:
        """evaluate.py command for one cell, applying per-benchmark overrides."""
        merged = merge_overrides(params_map, types[b], {
            "clauses": clauses, "depth": args.depth, "epochs": args.epochs,
            "features": args.features, "reg_mode": args.reg_mode,
            "T": args.T, "s": args.s, "s_norm": args.s_norm,
            "n_thresholds": args.n_thresholds,
            "hypervector_size": args.hypervector_size,
            "max_included_literals": args.max_included_literals,
            "head": args.head, "encoding": args.encoding,
            "head_features": args.head_features,
            "bits_per_count": args.bits_per_count,
        }, b)
        cmd = base_cmd + [
            "--depth", str(merged["depth"]),
            "--epochs", str(merged["epochs"]),
            "--features", str(merged["features"]),
            "--reg-mode", str(merged["reg_mode"]),
            "--T", str(merged["T"]), "--s", str(merged["s"]),
            "--s-norm", str(merged["s_norm"]),
            "--n-thresholds", str(merged["n_thresholds"]),
            "--clauses", str(merged["clauses"]),
        ]
        if merged.get("hypervector_size") is not None:
            cmd += ["--hypervector-size", str(merged["hypervector_size"])]
        if merged.get("max_included_literals") is not None:
            cmd += ["--max-included-literals", str(merged["max_included_literals"])]
        for key, flag in (("head", "--head"), ("encoding", "--encoding"),
                          ("head_features", "--head-features")):
            if merged.get(key) is not None:
                cmd += [flag, str(merged[key])]
        if merged.get("bits_per_count") is not None:
            cmd += ["--bits-per-count", str(merged["bits_per_count"])]
        cmd += common
        return cmd + ["--benchmarks", b,
                      "--seeds", str(seed),
                      "--moleculeace-seeds", str(seed),
                      "--sweep-tag", tag]

    t_start = time.time()
    n_ok = n_fail = n_skip = 0
    for b in benchmarks:
        for seed in args.seeds:
            if (b, str(seed)) in done:
                n_skip += 1
                continue
            cmd = cell_cmd(b, seed, args.clauses)
            t0 = time.time()
            r = subprocess.run(cmd, cwd=str(HERE), env=env,
                               capture_output=True, text=True,
                               timeout=args.timeout)
            secs = time.time() - t0
            if r.returncode != 0:
                # one retry, at the safer clause count
                retry_cmd = list(cmd)
                retry_cmd[retry_cmd.index("--clauses") + 1] = str(args.retry_clauses)
                log([], logfile, f"FAIL  {b} seed={seed} rc={r.returncode} "
                    f"({secs:.0f}s); retry clauses={args.retry_clauses}")
                t0 = time.time()
                try:
                    r2 = subprocess.run(retry_cmd, cwd=str(HERE), env=env,
                                        capture_output=True, text=True,
                                        timeout=args.timeout)
                except subprocess.TimeoutExpired:
                    r2 = r
                if r2.returncode == 0:
                    log([], logfile, f"OK   (retry) {b} seed={seed} "
                        f"({time.time() - t0:.0f}s)")
                    n_ok += 1
                    continue
                fail_log = failures_path
                (fail_log.parent / "last_errors" /
                 f"{b.replace('/', '_')}_seed{seed}.txt").parent.mkdir(
                    exist_ok=True, parents=True)
                (fail_log.parent / "last_errors" /
                 f"{b.replace('/', '_')}_seed{seed}.txt").write_text(
                    (r2.stdout or "")[-4000:] + "\n---STDERR---\n"
                    + (r2.stderr or "")[-4000:])
                tail = ((r2.stderr or "") + (r2.stdout or "")).strip().splitlines()
                with open(fail_log, "a") as f:
                    f.write(json.dumps({
                        "benchmark": b, "seed": seed, "mode": args.mode,
                        "rc": r2.returncode,
                        "clauses_first": args.clauses,
                        "clauses_retry": args.retry_clauses,
                        "wall_s": round(time.time() - t0, 1),
                        "error_tail": tail[-1] if tail else "",
                    }) + "\n")
                log([], logfile, f"SKIP {b} seed={seed} failed twice "
                    f"({time.time() - t0:.0f}s) -> failures.jsonl")
                n_fail += 1
                continue
            metrics = {}
            try:
                d = json.loads(result_json_path(
                    out_dir, args.benchmark_set, args.impl, args.mode).read_text())
                metrics = d.get("results", {}).get(b, {}).get(str(seed))
            except Exception:
                pass
            log([], logfile, f"OK   {b} [{types[b]}] seed={seed} "
                f"{secs:.0f}s value={metrics}")
            n_ok += 1

    total = time.time() - t_start
    log([], logfile, f"SWEEP DONE set={args.benchmark_set} mode={args.mode} "
        f"ok={n_ok} failed={n_fail} resumed_skip={n_skip} "
        f"wall={total / 60:.1f} min")
    print(f"\nSUMMARY ok={n_ok} failed={n_fail} skipped_resume={n_skip} "
          f"wall={total / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
