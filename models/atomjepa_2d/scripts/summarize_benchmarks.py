#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Aggregate Atom-JEPA 2D finetune sweep dirs into results.md tables.

Adapted from models/graph_tsetlin_machine/scripts/summarize_benchmarks.py:
reads <dir>/per_seed/*.json (mode=eval plus controls) and
<dir>/results_<set>_<impl>.json, writes <dir>/results.md: per-benchmark
mean ± std of the MAIN metric over the repo's 5 seeds, shuffled-label
control column, and comparison against published baselines parsed from
analysis/{polaris,moleculeace}_results/{RF_Morgan,RF_Mordred,CheMeleon,Chemprop}.md.

Usage: python scripts/summarize_benchmarks.py output/finetune/main_pretrained \
           --benchmark-set polaris
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]  # chemeleon-working root

LOWER_BETTER = {"mae", "mean_absolute_error", "rmse", "root_mean_squared_error",
                "mean_squared_error", "overall_test_rmse", "cliff_test_rmse",
                "noncliff_test_rmse"}

ANALYSIS = {
    "polaris": {
        "RF-Morgan": "analysis/polaris_results/RF_Morgan.md",
        "RF-Mordred": "analysis/polaris_results/RF_Mordred.md",
        "CheMeleon": "analysis/polaris_results/CheMeleon.md",
        "Chemprop": "analysis/polaris_results/Chemprop.md",
        "fastprop": "analysis/polaris_results/fastprop.md",
        "GraphTM": "analysis/polaris_results/GraphTM.md",
        "Chemprop-Mordred": "analysis/polaris_results/Chemprop_Mordred.md",
        "minimol": "analysis/polaris_results/minimol.md",
        "MolCLR": "analysis/polaris_results/MolCLR.md",
        "MoLFormer": "analysis/polaris_results/MoLFormer.md",
    },
    "moleculeace": {
        "RF-Morgan": "analysis/moleculeace_results/RF_Morgan.md",
        "RF-Mordred": "analysis/moleculeace_results/RF_Mordred.md",
        "CheMeleon": "analysis/moleculeace_results/CheMeleon.md",
        "Chemprop": "analysis/moleculeace_results/Chemprop.md",
        "fastprop": "analysis/moleculeace_results/fastprop.md",
        "GraphTM": "analysis/moleculeace_results/GraphTM.md",
        "Chemprop-Mordred": "analysis/moleculeace_results/Chemprop_Mordred.md",
        "minimol": "analysis/moleculeace_results/minimol.md",
        "MolCLR": "analysis/moleculeace_results/MolCLR.md",
        "MoLFormer": "analysis/moleculeace_results/MoLFormer.md",
    },
}


def fmt(vals, digits=3):
    vals = [v for v in vals if v is not None and np.isfinite(v)]
    if not vals:
        return "-"
    m = float(np.mean(vals))
    if len(vals) == 1:
        return f"{m:.{digits}f}"
    return f"{m:.{digits}f} ± {float(np.std(vals, ddof=0)):.{digits}f}"


def collect(per_seed_dir: Path, mode: str) -> dict[str, list[dict]]:
    by_bench: dict[str, list[dict]] = defaultdict(list)
    if not per_seed_dir.exists():
        return by_bench
    for f in sorted(per_seed_dir.glob("*.json")):
        try:
            d = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        if d.get("mode", "eval") != mode:
            continue
        by_bench[d["benchmark"]].append(d)
    return by_bench


def parse_baseline_md(path: Path) -> dict[str, dict[str, float]]:
    """Parse '### `benchmark`' sections' evaluate() tables into
    {benchmark: {metric: score}}. Baseline md files (analysis/*_results/*.md)
    follow the rf_fingerprint layout: rows '| i | test | TARGET | metric | score |'.
    """
    out: dict[str, dict[str, float]] = {}
    if not path.exists():
        return out
    text = path.read_text()
    for m in re.finditer(r"###\s+`([^`]+)`(.*?)(?=\n###|\Z)", text, re.S):
        name, body = m.group(1), m.group(2)
        rows = re.findall(
            r"\|\s*\d+\s*\|[^|]*\|[^|]*\|\s*([A-Za-z_][A-Za-z_0-9 ]*?)\s*\|\s*(-?[0-9]+(?:\.[0-9]+)?)\s*\|",
            body)
        vals = {k.strip(): float(v) for k, v in rows}
        if not vals:
            # moleculeace layout: '| metric | value |' two-column rows
            for mm in re.finditer(r"\|\s*(overall test rmse|cliff test rmse|noncliff test rmse)\s*\|\s*(-?[0-9.]+)\s*\|", body):
                vals[mm.group(1).replace(" ", "_")] = float(mm.group(2))
        if vals:
            out[name] = vals
    return out


def collect_meta(per_seed_dir: Path) -> dict[str, str]:
    """benchmark -> main metric label (from eval per-seed JSONs)."""
    meta: dict[str, str] = {}
    for f in sorted((per_seed_dir).glob("*.json")):
        try:
            d = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        if d.get("mode", "eval") == "eval" and d.get("metrics", {}).get("main_metric"):
            meta[d["benchmark"]] = d["metrics"]["main_metric"]
    return meta


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("sweep_dir")
    ap.add_argument("--benchmark-set", default="polaris",
                    choices=("polaris", "moleculeace"))
    ap.add_argument("--impl", default="pretrained")
    args = ap.parse_args()

    d = Path(args.sweep_dir)
    is_polaris = args.benchmark_set == "polaris"

    def in_set(name: str) -> bool:
        return name.startswith(("polaris/", "tdcommons/")) == is_polaris

    evals = {b: runs for b, runs in collect(d / "per_seed", "eval").items()
             if in_set(b)}
    shufs = {b: runs for b, runs in collect(d / "per_seed", "shuffled").items()
             if in_set(b)}
    baselines = {k: parse_baseline_md(REPO / v)
                 for k, v in ANALYSIS[args.benchmark_set].items()}
    main_metric = collect_meta(d / "per_seed")

    lines = [f"# Atom-JEPA 2D finetune — {args.benchmark_set} ({args.impl})",
             "",
             "| benchmark | main metric | n seeds | value (mean ± std) | shuffled ctrl |"]
    for b in sorted(evals):
        runs = evals[b]
        mm = runs[0]["metrics"].get("main_metric", "?")
        vals = [r["metrics"].get("main_value") for r in runs]
        sh = [r["metrics"].get("main_value") for r in shufs.get(b, [])]
        lines.append(f"| {b} | {mm} | {len(vals)} | {fmt(vals)} | {fmt(sh)} |")
    md = "\n".join(lines) + "\n"

    # baseline comparison table (main-metric matched, parsed not fabricated)
    header_cols = list(baselines)
    md += ("\n## Main metric vs published baselines\n\n"
           "| benchmark | metric | Atom-JEPA-2D | "
           + " | ".join(header_cols) + " |\n")
    md += "|" + "---|" * (3 + len(header_cols)) + "\n"
    for b in sorted(evals):
        mm = main_metric.get(b, "?")
        vals = [r["metrics"].get("main_value") for r in evals[b]]
        cells = [b, mm, fmt(vals)]
        for name in header_cols:
            bv = baselines[name].get(b, {}).get(mm)
            cells.append(f"{bv:.4f}" if isinstance(bv, (int, float)) else "-")
        md += "| " + " | ".join(cells) + " |\n"

    (d / "results.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
