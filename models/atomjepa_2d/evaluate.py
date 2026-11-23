#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Atom-JEPA 2D benchmark driver (phase C): chemprop fine-tune over the
canonical CheMeleon suites.

Style-matched to models/graph_tsetlin_machine/evaluate.py and
models/rf_fingerprint/evaluate.py (canonical lists mirrored EXACTLY from
rf_fingerprint:40-101: 28 polaris incl. the pkis2 reg variants, 30
MoleculeACE). Single-task fine-tune per benchmark via ``train_finetune.py``
(paper H.1.4 recipe); polaris hidden test scored ONLY through
``benchmark.evaluate()`` (reg: inverse-standardized preds via ``y_pred=``;
cls: sigmoid probs via ``y_prob=``; smiles col from ``meta["smiles_col"]``);
MoleculeACE: fixed official split, overall/noncliff/cliff RMSE exactly as
rf_fingerprint/evaluate.py:266-294.

Every fit appends to the result ledger (section="finetune").

Usage (whole list):
    BENCHMARK_SET=polaris python evaluate.py --impl pretrained \
        --ckpt output/pretrain_joint/encoder_step684000.pt \
        --benchmarks polaris --seeds 42 117 709 1701 9001 \
        --out output/finetune/main_pretrain

Per-cell (subprocess sweep; run scripts/run_finetune_sweep.py instead):
    python evaluate.py --impl pretrained --benchmarks tdcommons/dili \
        --seeds 42 --out output/finetune/proxy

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

MODELS_DIR = Path(__file__).resolve().parent            # models/atomjepa_2d
sys.path.insert(0, str(MODELS_DIR))

import train_finetune as tf                             # noqa: E402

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
                    help="pretraining encoder_step<N>.pt (required for "
                         "--impl pretrained)")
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
                    help="run dir (default output/finetune/<utc ts>)")
    ap.add_argument("--run-name", default=None)
    ap.add_argument("--sweep-tag", default=None)
    # recipe overrides (defaults = frozen H.1.4 config in train_finetune)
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
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--num-workers", type=int, default=int(os.getenv("AJ_NUM_WORKERS", "2")))
    ap.add_argument("--val-frac", type=float, default=0.10)
    return ap.parse_args(argv)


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
    agg: dict = {"benchmark_set": bset or "finetune", "impl": impl, "mode": mode,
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
        agg["meta"][b] = {"task": d["task"], "main_metric": d["metrics"].get("main_metric"),
                          "params": d["params"]}
    return agg


def main(argv=None) -> int:
    args = parse_args(argv)
    if getattr(args, "mode", None) == "shuffled":
        args.shuffle_labels = True
    if args.impl == "pretrained" and not args.ckpt:
        print("ERROR: --ckpt required for --impl pretrained", flush=True)
        return 2
    run_name = args.run_name or datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    out_dir = Path(args.out) if args.out else MODELS_DIR / "output" / "finetune" / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    benchmarks = resolve_benchmarks(args.benchmarks)
    mode = "shuffled" if args.shuffle_labels else "eval"

    print(f"# Atom-JEPA 2D finetune driver: impl={args.impl} ckpt={args.ckpt} "
          f"n_benchmarks={len(benchmarks)} seeds={args.seeds} out={out_dir}",
          flush=True)
    perf: dict = {}
    for seed in args.seeds:
        for b in benchmarks:
            cell_args = tf.parse_args([
                "--benchmark", b, "--seed", str(seed),
                "--impl", args.impl, "--out", str(out_dir),
                "--encoder-lr", str(args.encoder_lr),
                "--head-lr-mult", str(args.head_lr_mult),
                "--weight-decay", str(args.weight_decay),
                "--warmup-epochs", str(args.warmup_epochs),
                "--frozen-encoder-epochs", str(args.frozen_encoder_epochs),
                "--max-epochs", str(args.max_epochs),
                "--patience", str(args.patience),
                "--min-delta", str(args.min_delta),
                "--grad-clip", str(args.grad_clip),
                "--dropout", str(args.dropout),
                "--ema-decay", str(args.ema_decay),
                "--hidden-dim", str(args.hidden_dim),
                "--n-layers", str(args.n_layers),
                "--huber-delta", str(args.huber_delta),
                "--batch-size", str(args.batch_size),
                "--num-workers", str(args.num_workers),
                "--val-frac", str(args.val_frac),
                *(["--shuffle-labels"] if args.shuffle_labels else []),
                *(["--sweep-tag", args.sweep_tag] if args.sweep_tag else []),
                *(["--ckpt", str(args.ckpt)] if args.ckpt else []),
            ])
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
                             if isinstance(v, (int, float, str, bool, type(None), list))}
            ps = out_dir / "per_seed"
            ps.mkdir(parents=True, exist_ok=True)
            (ps / f"{slug}__seed{seed}{suffix}.json").write_text(
                json.dumps(row, indent=2))
            import result_ledger
            result_ledger.record_finetune(
                source=f"finetune_{args.impl}"
                + (f":{args.sweep_tag}" if args.sweep_tag else ""),
                benchmark=b, seed=seed, params=row["params"],
                metrics=metrics,
                extra={"benchmark_set": metrics["benchmark_set"],
                       "mode": mode, "ckpt": str(args.ckpt)})
            perf.setdefault(b, {})[str(seed)] = metrics.get("main_value")
            print(f"OK   {b} [{metrics['task']}] seed={seed} "
                  f"main={metrics.get('main_metric')}="
                  f"{metrics.get('main_value')} val={metrics.get('val_loss')} "
                  f"({metrics['wall_s']:.0f}s)", flush=True)

    bset = ("polaris" if all(b.startswith(("polaris/", "tdcommons/"))
                             for b in benchmarks)
            else "moleculeace" if all(not b.startswith(("polaris/", "tdcommons/"))
                                      for b in benchmarks) else "mixed")
    agg = aggregate(out_dir, args.impl, mode, bset)
    fname = f"results_{bset}_{args.impl}{'' if mode == 'eval' else '_shuffled'}.json"
    out_json = out_dir / fname
    out_json.write_text(json.dumps(agg, indent=2))
    print("SWEEP_SUMMARY " + json.dumps(
        {"out": str(out_dir), "results_json": str(out_json),
         "n_cells": sum(len(v) for v in perf.values()), "results": perf}),
        flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
