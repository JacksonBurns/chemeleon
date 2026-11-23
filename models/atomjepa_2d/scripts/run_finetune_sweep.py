#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Sequential, crash-resilient Atom-JEPA 2D fine-tune benchmark sweep driver.

Adapted from models/graph_tsetlin_machine/scripts/run_benchmark_sweep.py.
Runs ONE (benchmark, seed) at a time as a fresh ``evaluate.py`` subprocess
(one cell per child: a CUDA OOM / featurizer crash kills only that cell,
recorded in <out_dir>/failures.jsonl, then skipped). Strictly sequential,
one GPU child at a time (GPU is shared with the pretraining run — keep <=1
concurrent, and the driver checks nvidia-sim-free memory headroom before
each launch via nvidia-smi).

Priority order: classification first, then regression (interrupted sweeps
leave the committable half done). Resumable: cells present in the per_seed
dir / aggregate results json are skipped.

Usage (models/atomjepa_2d):
    python scripts/run_finetune_sweep.py --benchmark-set polaris \
        --out-dir output/finetune/main_pretrained \
        --ckpt output/pretrain_joint/encoder_step684000.pt \
        --seeds 42 117 709 1701 9001 --impl pretrained \
        --params-yaml atomjepa2d_sweep_config.yaml --mode eval \
        --tag main_pretrain
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent            # models/atomjepa_2d
PY = os.getenv("AJ_PY", "/home/jackson/miniforge3/envs/chemeleon/bin/python")

PROBE = r"""
import json, sys
from polaris.utils.types import TargetType
import polaris as po
names = sys.argv[1].split(",")
out = {}
for n in names:
    if n.startswith("polaris/") or n.startswith("tdcommons/"):
        b = po.load_benchmark(n)
        tc = list(b.target_cols)[0]
        out[n] = "cls" if b.target_types[tc] == TargetType.CLASSIFICATION else "reg"
    else:
        out[n] = "molace-reg"   # MoleculeACE: fixed-split regression
print(json.dumps(out))
"""


def log(logfile: Path, msg: str) -> None:
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    text = f"[{stamp}] {msg}"
    print(text, flush=True)
    with open(logfile, "a") as f:
        f.write(text + "\n")
        f.flush()
        os.fsync(f.fileno())


def gpu_used_mib() -> int:
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used",
                            "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=20)
        return int(r.stdout.strip().splitlines()[0])
    except Exception:
        return 0


def benchmark_lists() -> tuple[tuple, tuple]:
    ev = (HERE / "evaluate.py").read_text()
    m1 = re.search(r"POLARIS_BENCHMARKS\s*=\s*\(([^)]*)\)", ev, re.S)
    m2 = re.search(r"MOLECULEACE_BENCHMARKS\s*=\s*\(([^)]*)\)", ev, re.S)
    return (re.findall(r'"([^"]+)"', m1.group(1)),
            re.findall(r'"([^"]+)"', m2.group(1)))


def done_cells(out_dir: Path, mode: str) -> set[tuple[str, str]]:
    ps = out_dir / "per_seed"
    done: set[tuple[str, str]] = set()
    if not ps.exists():
        return done
    for f in ps.glob("*.json"):
        try:
            d = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        if d.get("mode", "eval") == mode:
            done.add((d["benchmark"], str(d["seed"])))
    return done


def merge_overrides(params_map: dict, family: str, defaults: dict,
                    b: str) -> dict:
    """CLI defaults < __default__ < family key ('cls'/'reg'/'molace-reg') <
    exact benchmark. Same resolution rule as graph_tsetlin_machine."""
    merged = dict(defaults)
    for src in (params_map.get("__default__"), params_map.get(family),
                params_map.get(b)):
        if src:
            merged.update(src)
    return merged


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--benchmark-set", required=True,
                    choices=("polaris", "moleculeace", "all"))
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seeds", type=int, nargs="+",
                    default=[42, 117, 709, 1701, 9001])
    ap.add_argument("--impl", choices=("scratch", "pretrained"),
                    default="pretrained")
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--params-yaml",
                    default=str(HERE / "atomjepa2d_sweep_config.yaml"),
                    help="frozen per-family configs (ONE per family)")
    ap.add_argument("--mode", choices=("eval", "shuffled"), default="eval")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--benchmarks", nargs="+", default=None,
                    help="restrict to these benchmark names")
    ap.add_argument("--timeout", type=int, default=1800,
                    help="per-cell wall seconds (target <=10 min/cell)")
    ap.add_argument("--max-gpu-used-mib", type=int, default=20480,
                    help="wait for headroom: skip launch while GPU used > "
                         "this (shared 24 GB card with the pretraining job)")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--max-epochs", type=int, default=None,
                    help="override the frozen config (proxy fast pass = 20)")
    ap.add_argument("--patience", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    logfile = out_dir / "sweep.log"
    failures_path = out_dir / "failures.jsonl"

    pol, mol = benchmark_lists()
    if args.benchmark_set == "polaris":
        benchmarks = list(pol)
    elif args.benchmark_set == "moleculeace":
        benchmarks = list(mol)
    else:
        benchmarks = list(pol) + list(mol)
    if args.benchmarks:
        benchmarks = [b for b in benchmarks if b in args.benchmarks]

    params_map: dict = {}
    if args.params_yaml and Path(args.params_yaml).exists():
        import yaml
        raw = yaml.safe_load(Path(args.params_yaml).read_text())
        params_map = raw.get("families", raw)

    # task types (probe cached)
    types_path = out_dir / f"benchmark_types_{args.benchmark_set}.json"
    if types_path.exists():
        types = json.loads(types_path.read_text())
        if any(b not in types for b in benchmarks):
            types_path.unlink()
            types = None
    else:
        types = None
    if types is None:
        r = subprocess.run([PY, "-c", PROBE, ",".join(benchmarks)],
                           cwd=str(HERE), capture_output=True, text=True)
        if r.returncode != 0:
            print("PROBE FAILED:", r.stderr[-3000:], flush=True)
            return 2
        types = json.loads(r.stdout.strip().splitlines()[-1])
        types_path.write_text(json.dumps(types, indent=2))
    # classification first, then polaris reg, then molace reg
    order = {"cls": 0, "reg": 1, "molace-reg": 2}
    benchmarks.sort(key=lambda b: (order[types[b]], b))

    tag = args.tag or f"{args.benchmark_set}_{args.mode}_{args.impl}"
    base_cmd = [PY, str(HERE / "evaluate.py"),
                "--impl", args.impl, "--benchmarks"]
    common: list[str] = []
    if args.ckpt:
        common += ["--ckpt", str(args.ckpt)]
    if args.mode == "shuffled":
        common += ["--shuffle-labels"]
    common += ["--sweep-tag", tag]

    done = set() if args.no_resume else done_cells(out_dir, args.mode)
    n_total = len(benchmarks) * len(args.seeds)
    log(logfile, f"SWEEP START set={args.benchmark_set} mode={args.mode} "
        f"impl={args.impl} ckpt={args.ckpt} benchmarks={len(benchmarks)} "
        f"seeds={args.seeds} total_cells={n_total} resumed_done={len(done)} "
        f"tag={tag}")

    t_start = time.time()
    n_ok = n_fail = n_skip = 0
    for b in benchmarks:
        fam = types[b]
        merged = merge_overrides(params_map, fam, {}, b)
        for seed in args.seeds:
            if (b, str(seed)) in done:
                n_skip += 1
                continue
            cmd = list(base_cmd) + [b, "--seeds", str(seed),
                                    "--out", str(out_dir)]
            for k, v in merged.items():
                if k in ("provenance", "name", "notes"):
                    continue
                cmd += [f"--{k.replace('_', '-')}", str(v)]
            if args.max_epochs is not None:
                cmd += ["--max-epochs", str(args.max_epochs)]
            if args.patience is not None:
                cmd += ["--patience", str(args.patience)]
            cmd += common
            if args.dry_run:
                print("DRY:", " ".join(cmd), flush=True)
                continue
            # GPU headroom gate (shared card): wait for pretraining peaks to
            # leave room; our fits need <10 GB per task spec.
            waited = 0
            while gpu_used_mib() > args.max_gpu_used_mib and waited < 3600:
                time.sleep(60)
                waited += 60
            if waited:
                log(logfile, f"HEADROOM waited {waited}s for {b} seed={seed}")
            t0 = time.time()
            try:
                r = subprocess.run(cmd, cwd=str(HERE),
                                   capture_output=True, text=True,
                                   timeout=args.timeout)
            except subprocess.TimeoutExpired:
                r = None
            secs = time.time() - t0
            if r is not None and r.returncode == 0:
                cell = out_dir / "per_seed" / (
                    f"{b.replace('/', '_')}__seed{seed}"
                    + ("__shuffled" if args.mode == "shuffled" else "")
                    + ".json")
                val = ""
                if cell.exists():
                    m = json.loads(cell.read_text())["metrics"]
                    val = (f"main={m.get('main_metric')}={m.get('main_value')} "
                           f"val={m.get('val_loss')}")
                log(logfile, f"OK   {b} [{fam}] seed={seed} {secs:.0f}s {val}")
                n_ok += 1
            else:
                err_tail = ""
                if r is not None:
                    err_tail = ((r.stderr or "") + (r.stdout or "")).strip().splitlines()[-1:] or [""]
                (out_dir / "last_errors").mkdir(exist_ok=True)
                (out_dir / "last_errors" / f"{b.replace('/', '_')}_seed{seed}.txt").write_text(
                    ((r.stdout or "")[-4000:] + "\n---STDERR---\n" + (r.stderr or "")[-4000:])
                    if r is not None else "TIMEOUT")
                with open(failures_path, "a") as f:
                    f.write(json.dumps({"benchmark": b, "seed": seed,
                                        "mode": args.mode,
                                        "rc": None if r is None else r.returncode,
                                        "wall_s": round(secs, 1),
                                        "error_tail": err_tail[0] if err_tail else ""}) + "\n")
                log(logfile, f"SKIP {b} seed={seed} failed ({secs:.0f}s) -> failures.jsonl")
                n_fail += 1

    total = time.time() - t_start
    log(logfile, f"SWEEP DONE set={args.benchmark_set} mode={args.mode} "
        f"ok={n_ok} failed={n_fail} resumed_skip={n_skip} wall={total / 60:.1f} min")
    print(f"\nSUMMARY ok={n_ok} failed={n_fail} skipped_resume={n_skip} "
          f"wall={total / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
