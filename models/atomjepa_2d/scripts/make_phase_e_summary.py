#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Phase E: assemble output/sweep_joint_full/summary.md from the verified
sweep: per-benchmark mean ± popstd on the main metric (both sets), the
published-baseline comparison tables (summarize_benchmarks.parse_baseline_md,
citing the analysis/*_results/*.md files), and the direction-aware
win/tie/loss tally vs CheMeleon and Chemprop (winloss_vs_baselines.py).

Run AFTER verify_sweep.py PASSES:
    python scripts/run_finetune_sweep.py ...           # step 3
    python scripts/verify_sweep.py output/sweep_joint_full all pretrained joint_full
    python scripts/make_phase_e_summary.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
from summarize_benchmarks import (ANALYSIS, LOWER_BETTER, REPO,  # noqa: E402
                                  collect, fmt, parse_baseline_md)

DEFAULT_SWEEP = HERE / "output" / "sweep_joint_full"
SETS = ("polaris", "moleculeace")
BASE_NAMES = list(ANALYSIS["polaris"])  # RF-Morgan, RF-Mordred, CheMeleon, Chemprop, fastprop, GraphTM, +6 more


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--sweep", default=str(DEFAULT_SWEEP),
                    help="verified sweep dir (phase E: output/sweep_joint_full)")
    ap.add_argument("--title", default="Phase E full joint sweep (summary)")
    ap.add_argument("--header", default=None,
                    help="provenance paragraph override (ckpt/seeds/tag)")
    args = ap.parse_args()
    SWEEP = Path(args.sweep)
    # 1) per-set results.md via the frozen summarizer (also used standalone)
    for s in SETS:
        subprocess.run([sys.executable, str(HERE / "scripts" / "summarize_benchmarks.py"),
                        str(SWEEP), "--benchmark-set", s],
                       check=True, stdout=subprocess.DEVNULL)
        (SWEEP / f"results_{s}.md").write_text((SWEEP / "results.md").read_text())

    # 2) win/loss
    subprocess.run([sys.executable, str(HERE / "scripts" / "winloss_vs_baselines.py"),
                    str(SWEEP)], check=True, stdout=subprocess.DEVNULL)
    wl = json.loads((SWEEP / "winloss.json").read_text())

    evals = collect(SWEEP / "per_seed", "eval")
    main_metric = {b: runs[0]["metrics"].get("main_metric", "?")
                   for b, runs in evals.items()}

    L: list[str] = []
    L.append(f"# Atom-JEPA 2D — {args.title}\n")
    L.append(args.header if args.header else
             "Date: 2026-11-25 · branch `dev/atomjepa2d` · ckpt "
             "`output/pretrain_joint/encoder_step684000.pt` (frozen, phase D) · "
             "seeds 42/117/709/1701/9001 · 28 polaris + 30 MoleculeACE · "
             "frozen family config `atomjepa2d_sweep_config.yaml` "
             "(paper H.1.4 recipe: 50 epochs, early-stop patience 10, encoder "
             "lr 5e-5 / head ×10, 10-epoch frozen-encoder warmup, EMA 0.99, "
             "Huber reg / BCE cls) · driver `scripts/run_sweep_joint_full.sh` "
             "(sweep_tag `joint_full`).\n")
    n_cells = sum(len(v) for v in evals.values())
    n_bench = len(evals)
    L.append(f"Cells complete: **{n_cells}** over **{n_bench}** benchmarks "
             f"(target 290 = 58×5). Mean is over seeds; ± is population std "
             "(ddof=0).\n")

    # ---- main tables: ours vs all parsed baselines ----
    for s in SETS:
        is_pol = s == "polaris"
        ev = {b: runs for b, runs in evals.items()
              if b.startswith(("polaris/", "tdcommons/")) == is_pol}
        baselines = {k: parse_baseline_md(REPO / v)
                     for k, v in ANALYSIS[s].items()}
        L.append(f"\n## {s} — main metric vs published baselines\n")
        L.append("Baselines parsed from `analysis/" +
                 ("polaris_results" if is_pol else "moleculeace_results") +
                 "/*.md` (never fabricated; one cell = the md's published "
                 "value for that benchmark's main metric).\n")
        L.append("| benchmark | metric | Atom-JEPA-2D | " + " | ".join(BASE_NAMES) + " |")
        L.append("|" + "---|" * (3 + len(BASE_NAMES)))
        for b in sorted(ev):
            mm = main_metric[b]
            vals = [r["metrics"].get("main_value") for r in ev[b]]
            cells = [b, mm, fmt(vals)]
            for name in BASE_NAMES:
                bv = baselines[name].get(b, {}).get(mm.strip().lower())
                if bv is None:
                    bv = baselines[name].get(b, {}).get(mm.strip().lower().replace(" ", "_"))
                cells.append(f"{bv:.4f}" if isinstance(bv, (int, float)) else "—")
            L.append("| " + " | ".join(cells) + " |")

    # ---- win/tie/loss ----
    L.append("\n## Win / tie / loss vs CheMeleon and Chemprop (direction-aware, main metric, per benchmark)\n")
    L.append("Win = our seed-mean beats the published value (roc_auc/pr_auc/"
             "pearsonr/spearmanr/accuracy/f1/mcc/r2 higher better; "
             "MAE/RMSE/MSE lower better). Tie = exact equality.\n")
    L.append("| baseline | set | win | tie | loss | n |")
    L.append("|---|---|---|---|---|---|")
    for name in ("CheMeleon", "Chemprop"):
        t = wl["tally"][name]
        for s in SETS + ("overall",):
            d = t[s]
            L.append(f"| {name} | {s} | {d['win']} | {d['tie']} | {d['loss']} "
                     f"| {d['n']} |")

    # ---- key proxies table ----
    L.append("\n## Key proxies — Atom-JEPA-2D vs CheMeleon vs Chemprop\n")
    KEYS = ("polaris/pkis2-ret-wt-reg-v2", "polaris/adme-fang-solu-1",
            "tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg",
            "tdcommons/lipophilicity-astrazeneca", "tdcommons/pgp-broccatelli",
            "tdcommons/ames")
    L.append("| benchmark | metric | Atom-JEPA-2D (mean ± popstd) | CheMeleon | Chemprop |")
    L.append("|---|---|---|---|---|")
    polb = {k: parse_baseline_md(REPO / v) for k, v in ANALYSIS["polaris"].items()}
    for b in KEYS:
        if b not in evs_guard(evals):
            L.append(f"| {b} | — | (no cells) | — | — |")
            continue
        mm = main_metric[b]
        vals = [r["metrics"].get("main_value") for r in evals[b]]
        cv = polb["CheMeleon"].get(b, {}).get(mm)
        pv = polb["Chemprop"].get(b, {}).get(mm)
        L.append(f"| {b} | {mm} | {fmt(vals)} "
                 f"| {f'{cv:.4f}' if isinstance(cv,(int,float)) else '—'} "
                 f"| {f'{pv:.4f}' if isinstance(pv,(int,float)) else '—'} |")

    # MACE overall/cliff/noncliff means (aggregate across the 30 tasks)
    L.append("\n## MoleculeACE aggregate (mean over the 30 tasks)\n")
    mace_eval = {b: runs for b, runs in evals.items()
                 if not b.startswith(("polaris/", "tdcommons/"))}
    per_bench = defaultdict(dict)
    for b, runs in mace_eval.items():
        for k in ("overall_test_rmse", "cliff_test_rmse", "noncliff_test_rmse"):
            vs = [r["metrics"].get(k) for r in runs
                  if r["metrics"].get(k) is not None]
            per_bench[k][b] = float(np.mean(vs)) if vs else None
    L.append("| metric | Atom-JEPA-2D mean over tasks | CheMeleon | Chemprop | RF-Morgan |")
    L.append("|---|---|---|---|---|")
    mb = {k: parse_baseline_md(REPO / v) for k, v in ANALYSIS["moleculeace"].items()}
    for k in ("overall_test_rmse", "cliff_test_rmse", "noncliff_test_rmse"):
        vb = [v for v in per_bench[k].values() if v is not None]
        ours = f"{np.mean(vb):.4f} (n={len(vb)})" if vb else "—"
        cols = []
        for name in ("CheMeleon", "Chemprop", "RF-Morgan"):
            vs = [mb[name].get(b, {}).get(k) for b in mace_eval
                  if mb[name].get(b, {}).get(k) is not None]
            cols.append(f"{np.mean(vs):.4f} (n={len(vs)})" if vs else "—")
        L.append(f"| {k} | {ours} | " + " | ".join(cols) + " |")

    # crashes / incomplete
    fails = SWEEP / "failures.jsonl"
    crash_rows = []
    if fails.exists():
        for line in fails.read_text().splitlines():
            if line.strip():
                crash_rows.append(json.loads(line))
    L.append("\n## Crashes / retries\n")
    L.append(f"failures.jsonl entries across passes: **{len(crash_rows)}**.\n")
    done = {(r.get("benchmark"), r.get("seed")) for r in crash_rows}
    for (b, sd) in sorted(done, key=lambda x: (str(x[0]), str(x[1]))):
        L.append(f"* retried: {b} seed={sd}")
    L.append("\n---\n*Generated by `scripts/make_phase_e_summary.py` from the "
             "per-seed JSONs, `verify_sweep.py` PASS (see commit history), "
             "`winloss.json`, and the published baseline md files under "
             "`analysis/`.*\n")

    out = SWEEP / "summary.md"
    out.write_text("\n".join(L))
    print(json.dumps({"summary_md": str(out),
                      "cells": n_cells, "benchmarks": n_bench,
                      "winloss": wl["tally"]}, indent=2))
    return 0


def evs_guard(evals):
    return evals


if __name__ == "__main__":
    sys.exit(main())
