#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT-JEPA 2D benchmark driver (P5 harness): chemprop fine-tune over the
canonical CheMeleon suites — port of models/atomjepa_2d/evaluate.py.

Canonical lists mirror models/rf_fingerprint/evaluate.py EXACTLY (28 polaris
incl. the pkis2 reg variants, 30 MoleculeACE) — kept in sync with the D-MPNN
evaluate.py by test_finetune_g (mirror test). Single-task fine-tune per
benchmark via ``train_finetune_g.py`` (frozen H.1.4 recipe); polaris hidden
test scored ONLY through ``benchmark.evaluate()``; MoleculeACE scored
locally (overall/noncliff/cliff RMSE).

Every fit appends to the GRIT result ledger (section="finetune",
extra.arch="grit").

Usage (whole list):
    python evaluate_g.py --impl pretrained \
        --ckpt .../encoder_step300000.pt \
        --benchmarks polaris --seeds 42 117 709 1701 9001 \
        --out output/finetune_g/main_pretrain

Per-cell (subprocess sweep; run scripts/run_finetune_sweep_g.py instead):
    python evaluate_g.py --impl pretrained --benchmarks tdcommons/dili \
        --seeds 42 --out output/finetune_g/proxy

Flags --max-epochs/--patience/etc override the frozen recipe for the proxy
protocol (fast pass = max_epochs 20). Prints one SWEEP_SUMMARY json line.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent            # models/grit_jepa_2d
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(MODELS_DIR.parent / "atomjepa_2d"))

import train_finetune_g as tf                           # noqa: E402

# canonical lists — mirror models/rf_fingerprint/evaluate.py:40-101 EXACTLY
POLARIS_BENCHMARKS = (
    "polaris/pkis2-ret-wt-cls-v2",
    "polaris/pkis2-ret-wt-reg-v2",
    "polaris/pkis2-kit-wt-cls-v2",
    "polaris/pkis2-kit-wt-reg-v2",
    "polaris/pkis2-egfr-wt-reg-v2",
    "polaris/adme-fang-solu-1",
    "polaris/adme-fang-rppb-1",
    "polaris/adme-fang-hppb-1",
    "polaris/adme-fang-perm-1",
    "polaris/adme-fang-rclint-1",
    "polaris/adme-fang-hclint-1",
    "tdcommons/lipophilicity-astrazeneca",
    "tdcommons/ppbr-az",
    "tdcommons/clearance-hepatocyte-az",
    "tdcommons/cyp2d6-substrate-carbonmangels",
    "tdcommons/half-life-obach",
    "tdcommons/cyp2c9-substrate-carbonmangels",
    "tdcommons/clearance-microsome-az",
    "tdcommons/dili",
    "tdcommons/bioavailability-ma",
    "tdcommons/vdss-lombardo",
    "tdcommons/cyp3a4-substrate-carbonmangels",
    "tdcommons/pgp-broccatelli",
    "tdcommons/caco2-wang",
    "tdcommons/herg",
    "tdcommons/bbb-martins",
    "tdcommons/ames",
    "tdcommons/ld50-zhu",
)
MOLECULEACE_BENCHMARKS = (
    "CHEMBL1862_Ki",
    "CHEMBL1871_Ki",
    "CHEMBL2034_Ki",
    "CHEMBL2047_EC50",
    "CHEMBL204_Ki",
    "CHEMBL2147_Ki",
    "CHEMBL214_Ki",
    "CHEMBL218_EC50",
    "CHEMBL219_Ki",
    "CHEMBL228_Ki",
    "CHEMBL231_Ki",
    "CHEMBL233_Ki",
    "CHEMBL234_Ki",
    "CHEMBL235_EC50",
    "CHEMBL236_Ki",
    "CHEMBL237_EC50",
    "CHEMBL237_Ki",
    "CHEMBL238_Ki",
    "CHEMBL239_EC50",
    "CHEMBL244_Ki",
    "CHEMBL262_Ki",
    "CHEMBL264_Ki",
    "CHEMBL2835_Ki",
    "CHEMBL287_Ki",
    "CHEMBL2971_Ki",
    "CHEMBL3979_EC50",
    "CHEMBL4005_Ki",
    "CHEMBL4203_Ki",
    "CHEMBL4616_EC50",
    "CHEMBL4792_Ki",
)


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--impl", choices=("scratch", "pretrained"),
                    default="pretrained")
    ap.add_argument("--ckpt", default=None,
                    help="GRIT pretraining encoder_step<N>.pt (required "
                         "for --impl pretrained)")
    ap.add_argument("--benchmarks", default="all", nargs="+",
                    help="'polaris' | 'molace'|'moleculeace' | 'all' | "
                         "explicit benchmark names (subset)")
    ap.add_argument("--seeds", type=int, nargs="+",
                    default=[42, 117, 709, 1701, 9001])
    ap.add_argument("--shuffle-labels", action="store_true",
                    help="shuffled-label control on the TRAIN labels")
    ap.add_argument("--mode", choices=("eval", "shuffled"), default=None,
                    help="sweep-harness alias: 'shuffled' sets --shuffle-labels")
    ap.add_argument("--out", default=None,
                    help="run dir (default output/finetune_g/<utc ts>)")
    ap.add_argument("--run-name", default=None)
    ap.add_argument("--sweep-tag", default=None)
    # recipe overrides (defaults = frozen H.1.4 config in train_finetune_g)
    ap.add_argument("--encoder-lr", type=float, default=5e-5)
    ap.add_argument("--head-lr-mult", type=float, default=10.0)
    ap.add_argument("--weight-decay", type=float, default=0.0)
    ap.add_argument("--warmup-epochs", type=int, default=10)
    ap.add_argument("--frozen-encoder-epochs", type=int, default=10)
    ap.add_argument("--max-epochs", type=int, default=50)
    ap.add_argument("--patience", type=int, default=10)
    ap.add_argument("--min-delta", type=float, default=0.0)
    ap.add_argument("--grad-clip", type=float, default=10.0)
    ap.add_argument("--dropout", type=float, default=0.1)
    ap.add_argument("--ema-decay", type=float, default=0.99)
    ap.add_argument("--hidden-dim", type=int, default=256)
    ap.add_argument("--n-layers", type=int, default=1)
    ap.add_argument("--huber-delta", type=float, default=1.0)
    # GRIT spec knobs forwarded to train_finetune_g (CPU smoke only)
    ap.add_argument("--d-h", type=int, default=None)
    ap.add_argument("--depth", type=int, default=None)
    ap.add_argument("--heads", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--num-workers", type=int,
                    default=int(os.getenv("GJ_NUM_WORKERS", "2")))
    ap.add_argument("--val-frac", type=float, default=0.10)
    ap.add_argument("--keep-ckpt", action="store_true")
    return ap.parse_args(argv)


def _atomic_write_json(path: Path, obj) -> None:
    """temp + os.replace (MVC driver hardening): a watchdog kill mid-write
    never leaves a truncated per_seed JSON the resume logic would read."""
    import os
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(obj, indent=2))
    os.replace(tmp, path)


def resolve_benchmarks(specs):
    if not specs:
        specs = ["all"]
    out: list[str] = []
    for s in specs:
        if s in ("polaris",):
            out += list(POLARIS_BENCHMARKS)
        elif s in ("molace", "moleculeace"):
            out += list(MOLECULEACE_BENCHMARKS)
        elif s == "all":
            out += list(POLARIS_BENCHMARKS) + list(MOLECULEACE_BENCHMARKS)
        else:
            out.append(s)
    # de-dup, keep order
    seen = set()
    return [b for b in out if not (b in seen or seen.add(b))]


def aggregate(out_dir: Path, impl: str, mode: str, bset: str | None = None) -> dict:
    """Merge per_seed JSONs into results_<set>_<impl>[__mode].json
    (graph_tsetlin_machine layout: results[benchmark][seed] = main metric)."""
    agg: dict = {"benchmark_set": bset or "finetune_g", "impl": impl,
                 "mode": mode, "arch": "grit",
                 "results": {}, "meta": {}}
    ps = out_dir / "per_seed"
    if not ps.exists():
        return agg
    for f in sorted(ps.glob("*.json")):
        d = json.loads(f.read_text())
        if d.get("mode", "eval") != mode:
            continue
        if bset and d.get("benchmark_set") and d["benchmark_set"] != bset:
            continue
        b, s = d["benchmark"], str(d["seed"])
        agg["results"].setdefault(b, {})[s] = d["metrics"].get("main_value")
        agg["meta"][b] = {"task": d["task"],
                          "main_metric": d["metrics"].get("main_metric"),
                          "params": d["params"]}
    return agg


# flags forwarded verbatim from evaluate_g -> train_finetune_g cell args
_CELL_FLAGS = ("encoder_lr", "head_lr_mult", "weight_decay", "warmup_epochs",
               "frozen_encoder_epochs", "max_epochs", "patience", "min_delta",
               "grad_clip", "dropout", "ema_decay", "hidden_dim", "n_layers",
               "huber_delta", "batch_size", "num_workers", "val_frac",
               "d_h", "depth", "heads")


def cell_args_for(args, b: str, seed: int, out_dir: Path):
    argv = ["--benchmark", b, "--seed", str(seed), "--impl", args.impl,
            "--out", str(out_dir)]
    for k in _CELL_FLAGS:
        v = getattr(args, k, None)
        if v is not None:
            argv += [f"--{k.replace('_', '-')}", str(v)]
    if args.shuffle_labels:
        argv += ["--shuffle-labels"]
    if args.sweep_tag:
        argv += ["--sweep-tag", args.sweep_tag]
    if args.ckpt:
        argv += ["--ckpt", str(args.ckpt)]
    if getattr(args, "keep_ckpt", False):
        argv += ["--keep-ckpt"]
    return tf.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if getattr(args, "mode", None) == "shuffled":
        args.shuffle_labels = True
    if args.impl == "pretrained" and not args.ckpt:
        print("ERROR: --ckpt required for --impl pretrained", flush=True)
        return 2
    run_name = args.run_name or datetime.now(timezone.utc).strftime(
        "run_%Y%m%dT%H%M%SZ")
    out_dir = (Path(args.out) if args.out
               else MODELS_DIR / "output" / "finetune_g" / run_name)
    out_dir.mkdir(parents=True, exist_ok=True)
    benchmarks = resolve_benchmarks(args.benchmarks)
    mode = "shuffled" if args.shuffle_labels else "eval"

    print(f"# GRIT-JEPA 2D finetune driver: impl={args.impl} ckpt={args.ckpt} "
          f"n_benchmarks={len(benchmarks)} seeds={args.seeds} out={out_dir}",
          flush=True)
    perf: dict = {}
    for seed in args.seeds:
        for b in benchmarks:
            cell_args = cell_args_for(args, b, seed, out_dir)
            try:
                metrics = tf.fit_one(cell_args)
            except Exception as e:  # cell-level resilience; sweep driver retries
                print(f"CELL FAIL {b} seed={seed}: {type(e).__name__}: {e}",
                      flush=True)
                continue
            slug = b.replace("/", "_")
            suffix = "" if mode == "eval" else f"__{mode}"
            row = {"benchmark": b, "seed": seed, "task": metrics["task"],
                   "mode": mode, "sweep_tag": args.sweep_tag,
                   "benchmark_set": metrics["benchmark_set"],
                   "params": vars(cell_args), "metrics": metrics}
            # strip non-serializable
            row["params"] = {k: v for k, v in row["params"].items()
                             if isinstance(v, (int, float, str, bool,
                                               type(None), list))}
            ps = out_dir / "per_seed"
            ps.mkdir(parents=True, exist_ok=True)
            _atomic_write_json(ps / f"{slug}__seed{seed}{suffix}.json", row)
            import result_ledger
            result_ledger.record_finetune(
                source=f"finetune_{args.impl}"
                + (f":{args.sweep_tag}" if args.sweep_tag else ""),
                benchmark=b, seed=seed, params=row["params"],
                metrics=metrics,
                extra={"benchmark_set": metrics["benchmark_set"],
                       "mode": mode, "ckpt": str(args.ckpt), "arch": "grit"})
            perf.setdefault(b, {})[str(seed)] = metrics.get("main_value")
            print(f"OK   {b} [{metrics['task']}] seed={seed} "
                  f"main={metrics.get('main_metric')}="
                  f"{metrics.get('main_value')} val={metrics.get('val_loss')} "
                  f"({metrics['wall_s']:.0f}s)", flush=True)

    bset = ("polaris" if all(b.startswith(("polaris/", "tdcommons/"))
                             for b in benchmarks)
            else "moleculeace" if all(
                not b.startswith(("polaris/", "tdcommons/"))
                for b in benchmarks) else "mixed")
    agg = aggregate(out_dir, args.impl, mode, bset)
    fname = (f"results_{bset}_{args.impl}"
             f"{'' if mode == 'eval' else '_shuffled'}.json")
    out_json = out_dir / fname
    out_json.write_text(json.dumps(agg, indent=2))
    print("SWEEP_SUMMARY " + json.dumps(
        {"out": str(out_dir), "results_json": str(out_json),
         "n_cells": sum(len(v) for v in perf.values()), "results": perf}),
        flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
