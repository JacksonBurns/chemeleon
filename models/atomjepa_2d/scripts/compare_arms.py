#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Phase G: generic arm-vs-arm comparison for Atom-JEPA 2D sweeps.

Generalized from scripts/compare_shuffle_vs_joint.py (phase F) so any two
sweep dirs run under the IDENTICAL frozen fine-tune protocol
(atomjepa2d_sweep_config.yaml, 50 epochs, patience 10, seeds
42/117/709/1701/9001, 28 polaris + 30 MoleculeACE) can be compared:
phase F used it for joint-vs-shuffle-targets (rigor control); phase G uses
it for patchb (recipe-B views) vs joint (recipe-A ego views) — the
full-scale test of the mini shoot-out (minib mean rank 1.60 vs mini_jointA
3.20).

A-side = A_dir (the arm under test, e.g. patchb_full); B-side = B_dir (the
reference arm, e.g. joint_full). Per benchmark:

  * delta = A - B in QUALITY direction (positive = A better);
  * per-seed paired deltas: mean +/- population std and sign counts;
  * per-arm mean rank over the benchmarks (rank 1 = better arm);
  * direction-aware win/tie/loss of EACH arm vs the published Chemprop and
    CheMeleon baselines, read from each dir's winloss.json
    (scripts/winloss_vs_baselines.py) — never re-derived from raw md here;
  * key-proxy table (9 phase-E/G proxies), MACE aggregate overall /
    cliff / noncliff for BOTH arms (cliff & noncliff means from the
    per-seed JSONs under <dir>/per_seed/, which carry
    cliff_test_rmse/noncliff_test_rmse; results_moleculeace_pretrained.json
    carries the overall main value per seed), plus the published
    CheMeleon/Chemprop aggregate rows from the moleculeace md tables.

Writes <A_dir>/{tagA}_vs_{tagB}.md and .json (defaults:
patchb_vs_ego.{md,json} naming via --out-name).

Usage:
  python scripts/compare_arms.py output/sweep_patchb_full \
      output/sweep_joint_full --tag-a patchb --tag-b ego --out-name patchb_vs_ego
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
from summarize_benchmarks import (LOWER_BETTER, REPO,  # noqa: E402
                                  collect, parse_baseline_md)

SEEDS = (42, 117, 709, 1701, 9001)

# phase-E key proxies + the phase-G addition (kit-reg = pretraining NEGATIVE)
KEY_PROXIES = {
    "dili": "tdcommons/dili",
    "bbb": "tdcommons/bbb-martins",
    "herg": "tdcommons/herg",
    "lipo": "tdcommons/lipophilicity-astrazeneca",
    "solu-1": "polaris/adme-fang-solu-1",
    "pkis2-ret-wt-reg": "polaris/pkis2-ret-wt-reg-v2",
    "pkis2-kit-wt-reg": "polaris/pkis2-kit-wt-reg-v2",
    "pgp": "tdcommons/pgp-broccatelli",
    "ames": "tdcommons/ames",
}

BASELINES_MACE = {"CheMeleon": "analysis/moleculeace_results/CheMeleon.md",
                  "Chemprop": "analysis/moleculeace_results/Chemprop.md"}


def load_arm(sweep_dir: Path, impl: str = "pretrained") -> dict:
    """benchmark -> {metric, seeds: {seed: value}} from per_seed JSONs."""
    out: dict[str, dict] = {}
    for b, runs in collect(sweep_dir / "per_seed", "eval").items():
        vals = {}
        metric = None
        for r in runs:
            m = r.get("metrics", {})
            v = m.get("main_value")
            if v is None:
                continue
            metric = m.get("main_metric", metric)
            vals[int(r["seed"])] = float(v)
        if metric is None:
            continue
        out[b] = {"metric": metric, "seeds": vals}
    return out


def qsign(metric: str) -> float:
    """+1 if higher metric value is better, -1 if lower is better."""
    return -1.0 if metric.strip().lower() in LOWER_BETTER else 1.0


def strata_mean(sweep_dir: Path, field: str) -> float | None:
    """Mean of `field` over benchmarks of mean-over-seeds values (MACE
    cliff/noncliff strata; per-seed JSONs only)."""
    vals = defaultdict(list)
    for f in sorted((sweep_dir / "per_seed").glob("*.json")):
        d = json.loads(f.read_text())
        if d.get("mode", "eval") != "eval":
            continue
        v = d.get("metrics", {}).get(field)
        if v is not None and np.isfinite(v):
            vals[d["benchmark"]].append(float(v))
    if not vals:
        return None
    return round(float(np.mean([np.mean(v) for v in vals.values()])), 6)


def arm_winloss(sweep_dir: Path) -> dict:
    """Per-arm W/T/L vs CheMeleon/Chemprop from winloss.json (written by
    scripts/winloss_vs_baselines.py on this dir). Empty dict if absent."""
    p = sweep_dir / "winloss.json"
    if not p.exists():
        return {}
    wl = json.loads(p.read_text())
    out = {}
    for name, t in (wl.get("tally") or {}).items():
        out[name] = {k: {kk: vv for kk, vv in v.items()}
                     for k, v in t.items()}
    return out


def _fmt_signed(x) -> str:
    return f"{x:+.4f}" if x is not None else "n/a"


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("a_dir", nargs="?", default="output/sweep_patchb_full")
    ap.add_argument("b_dir", nargs="?", default="output/sweep_joint_full")
    ap.add_argument("--tag-a", default="patchb",
                    help="arm label for a_dir (default patchb)")
    ap.add_argument("--tag-b", default="ego",
                    help="arm label for b_dir (default ego/joint)")
    ap.add_argument("--impl", default="pretrained")
    ap.add_argument("--out-name", default=None,
                    help="base name of the .md/.json (default <tagA>_vs_<tagB>)")
    args = ap.parse_args()
    ad, bd = Path(args.a_dir), Path(args.b_dir)
    ta, tb = args.tag_a, args.tag_b
    out_name = args.out_name or f"{ta}_vs_{tb}"

    A = load_arm(ad, args.impl)
    B = load_arm(bd, args.impl)
    common = sorted(set(A) & set(B))
    missing = sorted(set(A) ^ set(B))
    if missing:
        print(f"WARNING: benchmarks present in only one arm: {missing}",
              file=sys.stderr)

    rows = []
    for b in common:
        metric = A[b]["metric"]
        assert metric == B[b]["metric"], (b, metric, B[b]["metric"])
        sgn = qsign(metric)
        sa, sb = A[b]["seeds"], B[b]["seeds"]
        seeds = sorted(set(sa) & set(sb))
        pd = [sgn * (sa[s] - sb[s]) for s in seeds]
        ma = float(np.mean([sa[s] for s in seeds]))
        mb = float(np.mean([sb[s] for s in seeds]))
        delta_q = sgn * (ma - mb)
        rows.append({
            "benchmark": b, "metric": metric,
            "set": "polaris" if b.startswith(("polaris/", "tdcommons/"))
                   else "moleculeace",
            "n_seeds": len(seeds),
            f"{ta}_mean": round(ma, 6),
            f"{ta}_std": round(float(np.std([sa[s] for s in seeds])), 6),
            f"{tb}_mean": round(mb, 6),
            f"{tb}_std": round(float(np.std([sb[s] for s in seeds])), 6),
            "delta_quality": round(delta_q, 6),
            "per_seed_delta_mean": round(float(np.mean(pd)), 6) if pd else 0.0,
            "per_seed_delta_popstd": round(float(np.std(pd)), 6) if len(pd) > 1 else 0.0,
            "seed_wins_a": sum(1 for d in pd if d > 0),
            "seed_ties": sum(1 for d in pd if d == 0),
            "seed_wins_b": sum(1 for d in pd if d < 0),
            "better": ta if delta_q > 0 else (tb if delta_q < 0 else "tie"),
        })

    # --- per-arm mean rank over the benchmarks (rank 1 = better) ----------
    rank_a = sum(1.0 if r["delta_quality"] > 0 else (
        1.5 if r["delta_quality"] == 0 else 2.0) for r in rows) / len(rows)
    rank_b = sum(1.0 if r["delta_quality"] < 0 else (
        1.5 if r["delta_quality"] == 0 else 2.0) for r in rows) / len(rows)

    ds = [r["delta_quality"] for r in rows]
    by_set = defaultdict(list)
    for r in rows:
        by_set[r["set"]].append(r["delta_quality"])

    def agg(names_set: str) -> float | None:
        v = by_set.get(names_set, [])
        return round(float(np.mean(v)), 6) if v else None

    n_a_better = sum(1 for r in rows if r["delta_quality"] > 0)
    n_b_better = sum(1 for r in rows if r["delta_quality"] < 0)
    n_tie = sum(1 for r in rows if r["delta_quality"] == 0)

    # --- MACE aggregate: overall / cliff / noncliff, BOTH arms ------------
    molace = [r for r in rows if r["set"] == "moleculeace"]
    mace_names = {r["benchmark"] for r in molace}
    mace_a = round(float(np.mean([r[f"{ta}_mean"] for r in molace])), 6)
    mace_b = round(float(np.mean([r[f"{tb}_mean"] for r in molace])), 6)
    cliff_a = strata_mean(ad, "cliff_test_rmse")
    cliff_b = strata_mean(bd, "cliff_test_rmse")
    noncliff_a = strata_mean(ad, "noncliff_test_rmse")
    noncliff_b = strata_mean(bd, "noncliff_test_rmse")
    # published MACE aggregate (overall rmse mean over the 30 tasks)
    mace_pub = {}
    for name, p in BASELINES_MACE.items():
        tab = parse_baseline_md(REPO / p)
        vals = [tab.get(b, {}).get("overall_test_rmse") for b in mace_names]
        vals = [float(v) for v in vals if v is not None]
        mace_pub[name] = {"overall": round(float(np.mean(vals)), 6)
                          if vals else None, "n": len(vals)}

    # --- per-arm win/loss vs published baselines (from winloss.json) ------
    wl_a = arm_winloss(ad)
    wl_b = arm_winloss(bd)

    def key_proxy_rows(label: str):
        return {lbl: next((r for r in rows if r["benchmark"] == name), None)
                for lbl, name in KEY_PROXIES.items()}

    summary = {
        "n_benchmarks_compared": len(rows),
        "mean_delta_quality_all": round(float(np.mean(ds)), 6) if ds else None,
        "mean_delta_quality_polaris": agg("polaris"),
        "mean_delta_quality_moleculeace": agg("moleculeace"),
        f"mean_rank_{ta}": round(rank_a, 4),
        f"mean_rank_{tb}": round(rank_b, 4),
        f"mace_overall_{ta}": mace_a, f"mace_overall_{tb}": mace_b,
        "mace_overall_delta_quality": round(mace_b - mace_a, 6),
        f"mace_cliff_{ta}": cliff_a, f"mace_cliff_{tb}": cliff_b,
        "mace_cliff_delta_quality": (round(cliff_b - cliff_a, 6)
                                     if cliff_a and cliff_b else None),
        f"mace_noncliff_{ta}": noncliff_a, f"mace_noncliff_{tb}": noncliff_b,
        "mace_noncliff_delta_quality": (round(noncliff_b - noncliff_a, 6)
                                        if noncliff_a and noncliff_b else None),
        "mace_published_baselines": mace_pub,
        "paired_sign_count": {f"{ta}_better": n_a_better, "tie": n_tie,
                              f"{tb}_better": n_b_better},
        "winrate_a_over_b": round(n_a_better / len(rows), 4) if rows else None,
        "winloss_vs_baselines": {ta: wl_a, tb: wl_b},
        f"key_proxies_{ta}": key_proxy_rows(ta),
        "top5_by_delta": [
            {"benchmark": r["benchmark"], "metric": r["metric"],
             "delta_quality": r["delta_quality"],
             "seed_wins_a": r["seed_wins_a"]}
            for r in sorted(rows, key=lambda r: -r["delta_quality"])[:5]],
        "bottom5_by_delta": [
            {"benchmark": r["benchmark"], "metric": r["metric"],
             "delta_quality": r["delta_quality"],
             "seed_wins_a": r["seed_wins_a"]}
            for r in sorted(rows, key=lambda r: r["delta_quality"])[:5]],
    }

    payload = {"a_dir": str(ad), "b_dir": str(bd), "tag_a": ta, "tag_b": tb,
               "convention": f"delta = {ta} - {tb} in QUALITY direction "
                             f"(positive = {ta} better)",
               "rows": rows, "summary": summary}
    ad.mkdir(parents=True, exist_ok=True)
    (ad / f"{out_name}.json").write_text(json.dumps(payload, indent=2))

    # --- markdown ----------------------------------------------------------
    md = [f"# Atom-JEPA 2D Phase G — {ta} arm vs {tb} arm\n",
          f"Delta = {ta} - {tb}, quality direction (positive = {ta} better). "
          f"Arms: `{ad}` ({ta}: recipe-B patch views) vs `{bd}` ({tb}: "
          "recipe-A ego views, phase-E leaderboard arm). "
          f"{len(rows)} benchmarks x {SEEDS.__len__()} seeds, identical frozen "
          "fine-tune config (`atomjepa2d_sweep_config.yaml`, 50 epochs, "
          "patience 10).\n",
          f"| benchmark | set | metric | {ta} mean ± std | {tb} mean ± std | "
          "Δ quality | per-seed Δ ± popstd | seeds A/B/T |",
          "|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r["delta_quality"]):
        md.append(
            f"| `{r['benchmark']}` | {r['set']} | {r['metric']} | "
            f"{r[f'{ta}_mean']:.4f} ± {r[f'{ta}_std']:.4f} | "
            f"{r[f'{tb}_mean']:.4f} ± {r[f'{tb}_std']:.4f} | "
            f"{r['delta_quality']:+.4f}{' *' if r['delta_quality'] > 0 else ''} | "
            f"{r['per_seed_delta_mean']:+.4f} ± {r['per_seed_delta_popstd']:.4f} | "
            f"{r['seed_wins_a']}/{r['seed_wins_b']}/{r['seed_ties']} |")
    md.append("")
    md.append(f"**{ta} beats {tb} on {n_a_better}/{len(rows)} benchmarks** "
              f"({n_b_better} {tb}-better, {n_tie} ties); mean Δ quality = "
              f"{np.mean(ds):+.4f} (polaris {_fmt_signed(agg('polaris'))}, "
              f"moleculeace {_fmt_signed(agg('moleculeace'))}); mean rank "
              f"{ta} {rank_a:.3f} vs {tb} {rank_b:.3f}.")
    md.append("")
    def _f(x):
        return f"{x:.4f}" if x is not None else "n/a"
    md.append(f"MACE aggregate (mean over {len(molace)} tasks, RMSE "
              f"lower-better): {ta} **{_f(mace_a)}** vs {tb} **{_f(mace_b)}** "
              f"→ Δ quality {_f(mace_b - mace_a) if mace_a is not None and mace_b is not None else 'n/a'}; cliff {_f(cliff_a)} vs "
              f"{_f(cliff_b)} ({_f(cliff_b - cliff_a) if cliff_a is not None and cliff_b is not None else 'n/a'}); noncliff "
              f"{_f(noncliff_a)} vs {_f(noncliff_b)} "
              f"({_f(noncliff_b - noncliff_a) if noncliff_a is not None and noncliff_b is not None else 'n/a'}). Published: CheMeleon "
              f"{_f(mace_pub['CheMeleon']['overall'])}, Chemprop "
              f"{_f(mace_pub['Chemprop']['overall'])}.")
    md.append("")
    md.append(f"## Win/tie/loss vs published baselines ({ta} arm)")
    md.append("| baseline | set | win | tie | loss | n |")
    md.append("|---|---|---|---|---|---|")
    for name, t in (wl_a or {}).items():
        for setk in ("polaris", "moleculeace", "overall"):
            d = t.get(setk)
            if d:
                md.append(f"| {name} | {setk} | {d['win']} | {d['tie']} | "
                          f"{d['loss']} | {d['n']} |")
    md.append("")
    md.append(f"## Win/tie/loss vs published baselines ({tb} arm, reference)")
    md.append("| baseline | set | win | tie | loss | n |")
    md.append("|---|---|---|---|---|---|")
    for name, t in (wl_b or {}).items():
        for setk in ("polaris", "moleculeace", "overall"):
            d = t.get(setk)
            if d:
                md.append(f"| {name} | {setk} | {d['win']} | {d['tie']} | "
                          f"{d['loss']} | {d['n']} |")
    md.append("")
    md.append("## Key proxies")
    md.append(f"| proxy | metric | {ta} | {tb} | Δ quality | seeds A/B/T |")
    md.append("|---|---|---|---|---|---|")
    for label, r in key_proxy_rows(ta).items():
        if r:
            md.append(f"| {label} (`{r['benchmark']}`) | {r['metric']} | "
                      f"{r[f'{ta}_mean']:.4f} | {r[f'{tb}_mean']:.4f} | "
                      f"{r['delta_quality']:+.4f} | "
                      f"{r['seed_wins_a']}/{r['seed_wins_b']}/{r['seed_ties']} |")
    md.append("")
    md.append("## Top-5 / bottom-5 by Δ quality")
    md.append("Top: " + ", ".join(f"`{r['benchmark']}` ({r['delta_quality']:+.4f})"
                                  for r in summary["top5_by_delta"]))
    md.append("")
    md.append("Bottom: " + ", ".join(f"`{r['benchmark']}` ({r['delta_quality']:+.4f})"
                                     for r in summary["bottom5_by_delta"]))
    md.append("")
    (ad / f"{out_name}.md").write_text("\n".join(md))

    print(json.dumps(summary, indent=2))
    print(f"\nwrote {ad / f'{out_name}.md'} and .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
