#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Aggregate GraphTM benchmark sweep dirs into results.md summary tables.

Reads, for one BENCHMARK_SET sweep dir:
  results_<set>_single.json      main-metric per (benchmark, seed)
  per_seed/<b>__seed<n>.json     full metric dict per run (mode=eval/shuffled/mean_baseline)
  failures.jsonl                 honest SKIP list

and writes <dir>/results.md: per-benchmark mean ± std over the repo's 5 seeds
(42/117/709/1701/9001, convention from models/rf_fingerprint/evaluate.py) plus
constant-baseline and shuffled-control columns, and comparison against the
published baselines in analysis/<set>_results/{RF_Morgan,RF_Mordred,CheMeleon}.md
(parsed, not fabricated; '-' when a benchmark is absent from a baseline file).

Usage:
    python scripts/summarize_benchmarks.py output/benchmark_polaris --benchmark-set polaris
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

METRIC_LABELS = {
    # polaris table labels
    "roc_auc", "pr_auc", "mcc", "accuracy", "f1", "cohen_kappa",
    "mean_absolute_error", "mean_squared_error", "root_mean_squared_error",
    "r2", "spearmanr", "pearsonr", "explained_var",
    # moleculeace table labels
    "overall test rmse", "cliff test rmse", "noncliff test rmse",
    # graph-tm per-seed metric names
    "mae", "rmse", "spearman",
}
BASELINE_NAME_MAP = {
    # baseline md metric label -> canonical column
    "roc_auc": "roc_auc", "pr_auc": "pr_auc",
    "mean_absolute_error": "mae", "mae": "mae",
    "root_mean_squared_error": "rmse", "mean_squared_error": "rmse2",
    "overall test rmse": "rmse",
    "spearmanr": "spearman", "spearman": "spearman",
}
ANALYSIS = {
    "polaris": {
        "RF-Morgan": "analysis/polaris_results/RF_Morgan.md",
        "RF-Mordred": "analysis/polaris_results/RF_Mordred.md",
        "CheMeleon": "analysis/polaris_results/CheMeleon.md",
    },
    "moleculeace": {
        "RF-Morgan": "analysis/moleculeace_results/RF_Morgan.md",
        "RF-Mordred": "analysis/moleculeace_results/RF_Mordred.md",
        "CheMeleon": "analysis/moleculeace_results/CheMeleon.md",
    },
}


def load_json(p: Path):
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except json.JSONDecodeError:
        return None


def collect_runs(per_seed_dir: Path, mode: str = "eval") -> dict[str, list[dict]]:
    by_bench: dict[str, list[dict]] = defaultdict(list)
    if not per_seed_dir.exists():
        return by_bench
    for f in sorted(per_seed_dir.glob("*.json")):
        d = load_json(f)
        if d is None or d.get("mode") != mode:
            continue
        by_bench[d["benchmark"]].append(d)
    return by_bench


def fmt(vals, digits=3):
    vals = [v for v in vals if v is not None and np.isfinite(v)]
    if not vals:
        return "-"
    m = float(np.mean(vals))
    if len(vals) == 1:
        return f"{m:.{digits}f}"
    return f"{m:.{digits}f} ± {float(np.std(vals, ddof=0)):.{digits}f}"


def parse_baseline_md(path: Path) -> dict[str, dict[str, list[float]]]:
    """Baseline markdown ('## Random Seed N' blocks, '### `bench`' tables)
    -> {bench: {canonical_metric: [scores across all seeds]}}."""
    out: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    if not path.exists():
        return {}
    bench = None
    for line in path.read_text().splitlines():
        m = re.match(r"###\s*`([^`]+)`", line)
        if m:
            bench = m.group(1)
            continue
        if line.startswith("##"):
            continue
        if bench is None or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        try:
            score = float(cells[-1])
        except ValueError:
            continue
        label = next((c for c in cells if c in METRIC_LABELS), None)
        if label is None:
            continue
        out[bench][BASELINE_NAME_MAP.get(label, label)].append(score)
    return out


def get(vals: dict[str, list[float]], key: str, digits=3) -> str:
    return fmt(vals.get(key, []), digits) if vals else "-"


def canon(metric: str) -> str:
    return BASELINE_NAME_MAP.get(metric, metric)


def collect_metric(runs: list[dict], key: str) -> list:
    """Values of canonical metric `key` across runs (polaris reports
    mean_absolute_error/spearmanr, moleculeace reports mae/spearman)."""
    out = []
    for r in runs:
        m = r["metrics"]
        v = m.get(key)
        if v is None:
            for k, c in BASELINE_NAME_MAP.items():
                if c == key and k in m:
                    v = m[k]
                    break
        # polaris reports MSE; derive RMSE
        if v is None and key == "rmse" and m.get("mean_squared_error") is not None:
            v = float(m["mean_squared_error"]) ** 0.5
        out.append(v if isinstance(v, (int, float)) else None)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sweep_dir")
    ap.add_argument("--benchmark-set", required=True,
                    choices=("polaris", "moleculeace"))
    ap.add_argument("--impl", default="single")
    ap.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[3]))
    args = ap.parse_args()

    d = Path(args.sweep_dir)
    setname = args.benchmark_set
    main_json = load_json(d / f"results_{setname}_{args.impl}.json")
    if main_json is None:
        print(f"ERROR: {d / f'results_{setname}_{args.impl}.json'} not found")
        return 1
    params = main_json.get("params", {})
    eval_runs = collect_runs(d / "per_seed", "eval")
    shuf_runs = collect_runs(d / "per_seed", "shuffled")
    shuf2_runs = collect_runs(d / "per_seed", "shuffled_stage2")
    if not shuf_runs and shuf2_runs:
        shuf_runs = shuf2_runs   # two-stage sweeps: stage-2 label shuffle control
    base_runs = collect_runs(d / "per_seed", "mean_baseline")

    failures: list[dict] = []
    fp = d / "failures.jsonl"
    if fp.exists():
        failures = [json.loads(l) for l in fp.read_text().splitlines() if l.strip()]

    baselines = {}
    for model, rel in ANALYSIS[setname].items():
        baselines[model] = parse_baseline_md(Path(args.repo_root) / rel)

    seeds = sorted({int(r["seed"]) for runs in eval_runs.values() for r in runs})
    # expected benchmark list: from the sweep's probe file, so fully-failed
    # benchmarks still appear in the SKIP section
    bt_path = d / "benchmark_types.json"
    expected = sorted(json.loads(bt_path.read_text()).keys()) if bt_path.exists() else []
    benchmarks = sorted(set(expected) | set(main_json.get("results", {})) | set(eval_runs))

    L = []
    L.append(f"# GraphTM ({args.impl} impl) benchmark summary — {setname}\n")
    L.append("Settings: " + " ".join(
        f"{k}={params[k]}" for k in
        ("clauses", "T", "s", "s_norm", "depth", "epochs", "features",
         "reg_mode", "n_thresholds", "hypervector_size", "hypervector_bits",
         "message_size", "message_bits", "max_included_literals", "ensemble")
        if k in params) + "\n")
    L.append(f"Seeds: {seeds} (repo 5-seed convention from "
             "models/rf_fingerprint/evaluate.py; mean ± population std). "
             "Control columns: shuffled-label control, constant mean/median-of-"
             "train baseline (regression). Baselines parsed from "
             "analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md "
             "('-' = benchmark absent from that file; polaris CheMeleon = "
             "ChemProp-style D-MPNN published run).\n")
    if setname == "polaris":
        L.append("Polaris test labels are hidden: scores go through "
                 "`benchmark.evaluate()` on the official fixed split, so "
                 "seed spread reflects TM randomness only.\n")
    else:
        L.append("MoleculeACE has a fixed official split (regression, log "
                 "activity); all 12 benchmarks use 5 seeds. The suite metric "
                 "is RMSE (paper convention); MAE/Spearman also reported.\n")

    for task, metric_cols in (("classification", CLS_COLS := ("roc_auc", "pr_auc")),
                              ("regression", REG_COLS := ("mae", "rmse", "spearman"))):
        runs_here = [b for b in benchmarks
                     if eval_runs.get(b) and eval_runs[b][0].get("task") == task]
        if not runs_here:
            continue
        L.append(f"\n## {task}\n")
        if task == "classification":
            L.append("| benchmark | n_train | seeds | ROC-AUC | PR-AUC | "
                     "shuffled ROC | RF-Morgan ROC | RF-Mordred ROC | CheMeleon ROC |")
            L.append("|---|---|---|---|---|---|---|---|---|")
        else:
            L.append("| benchmark | n_train | seeds | MAE | RMSE | Spearman | "
                     "mean-const MAE | median-const MAE | shuffled MAE | "
                     "RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |")
            L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for b in runs_here:
            runs = eval_runs[b]
            n_train = runs[0].get("metrics", {}).get("n_train", "-")
            n_seeds = len({r["seed"] for r in runs})
            m = {k: collect_metric(runs, k) for k in metric_cols}
            if task == "classification":
                shuf = fmt(collect_metric(shuf_runs.get(b, []), "roc_auc"))
                L.append(
                    f"| `{b}` | {n_train} | {n_seeds} | {fmt(m['roc_auc'])} | "
                    f"{fmt(m['pr_auc'])} | {shuf} | "
                    f"{get(baselines['RF-Morgan'].get(b, {}), 'roc_auc')} | "
                    f"{get(baselines['RF-Mordred'].get(b, {}), 'roc_auc')} | "
                    f"{get(baselines['CheMeleon'].get(b, {}), 'roc_auc')} |")
            else:
                shuf = fmt(collect_metric(shuf_runs.get(b, []), "mae"))
                base_rows = base_runs.get(b, [])
                mean_const = fmt(
                    collect_metric(base_rows, "mae")
                    or collect_metric(runs, "mae_mean_baseline"))
                med_const = fmt(collect_metric(base_rows, "mae_median_constant")
                                or collect_metric(runs, "mae_median_constant"))
                L.append(
                    f"| `{b}` | {n_train} | {n_seeds} | {fmt(m['mae'])} | "
                    f"{fmt(m['rmse'])} | {fmt(m['spearman'])} | {mean_const} | "
                    f"{med_const} | {shuf} | "
                    f"{get(baselines['RF-Morgan'].get(b, {}), 'rmse')} | "
                    f"{get(baselines['RF-Mordred'].get(b, {}), 'rmse')} | "
                    f"{get(baselines['CheMeleon'].get(b, {}), 'rmse')} |")

    L.append("\n## Skipped / failed runs\n")
    any_issue = False
    for f in failures:
        any_issue = True
        L.append(f"- `{f['benchmark']}` seed={f['seed']} mode={f.get('mode', 'eval')} "
                 f"failed (rc={f.get('rc')}, clauses "
                 f"{f.get('clauses_first')}/{f.get('clauses_retry')}): "
                 f"{f.get('error_tail', '')}")
    for b in benchmarks:
        if not eval_runs.get(b):
            any_issue = True
            L.append(f"- `{b}`: no successful eval run (full cell failure).")
            continue
        got = {int(r["seed"]) for r in eval_runs[b]}
        if seeds and not set(seeds) <= got:
            any_issue = True
            L.append(f"- `{b}`: seeds {sorted(set(seeds) - got)} missing "
                     f"(partial coverage; n_seeds={len(got)}).")
    if not any_issue:
        L.append("- none")

    L.append(f"\nRaw per-run JSONs: `{d}/per_seed/`; ledger "
             f"`output/ledger/runs.jsonl` (sources evaluate_{args.impl}:{setname}_eval, "
             f"regfix_baseline:{setname}_meanbase, evaluate_{args.impl}:{setname}_shuffled*).\n")
    out = d / "results.md"
    out.write_text("\n".join(L))
    print(f"wrote {out} ({len(benchmarks)} benchmarks, seeds {seeds})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
