#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Phase F rigor control: compare the SHUFFLED-PRETRAIN sweep vs the JOINT sweep.

Adapted from models/graph_tsetlin_machine/scripts/compare_sweeps.py to the
Atom-JEPA-2D arm structure. Both arms ran the identical frozen fine-tune
config (atomjepa2d_sweep_config.yaml, 50 epochs, patience 10) over the same
58 benchmarks x 5 seeds (42/117/709/1701/9001); the only difference is the
pretrained encoder: joint (output/pretrain_joint/encoder_step684000.pt,
real targets) vs shuffle (output/pretrain_shuffle/encoder_step684000.pt,
target features permuted across molecules within each batch — the arm has
no label signal by construction).

Per benchmark: delta = joint - shuffle in QUALITY direction (positive = the
real pretraining signal helped). Mean over seeds carries the headline
delta; per-seed paired deltas give mean +/- population std and the
sign count (joint beats shuffle on k of 5 seeds).

Headline (Jackson rule: pooled gains that the shuffle arm reproduces are
inflation, not pretraining signal):
  * win-rate of joint over shuffle out of 58 benchmarks;
  * cross-reference the joint arm's win/loss table vs published baselines
    (winloss.json from scripts/winloss_vs_baselines.py): of the benchmarks
    where joint beats Chemprop, how many does shuffle ALSO beat Chemprop
    on — those leaderboard gains do not require real pretraining signal.

Writes <shuffle_dir>/shuffle_vs_joint.md and .json.

Usage: python scripts/compare_shuffle_vs_joint.py \
           output/sweep_joint_full output/sweep_shuffle_full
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
from summarize_benchmarks import LOWER_BETTER, collect  # noqa: E402

SEEDS = (42, 117, 709, 1701, 9001)

# phase-E key proxies -> canonical benchmark names
KEY_PROXIES = {
    "dili": "tdcommons/dili",
    "bbb": "tdcommons/bbb-martins",
    "herg": "tdcommons/herg",
    "lipo": "tdcommons/lipophilicity-astrazeneca",
    "solu-1": "polaris/adme-fang-solu-1",
    "pkis2-ret-wt-reg": "polaris/pkis2-ret-wt-reg-v2",
    "pgp": "tdcommons/pgp-broccatelli",
    "ames": "tdcommons/ames",
}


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


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("joint_dir", nargs="?", default="output/sweep_joint_full")
    ap.add_argument("shuffle_dir", nargs="?", default="output/sweep_shuffle_full")
    args = ap.parse_args()
    jd, sd = Path(args.joint_dir), Path(args.shuffle_dir)

    joint = load_arm(jd)
    shuffle = load_arm(sd)
    common = sorted(set(joint) & set(shuffle))
    missing = sorted(set(joint) ^ set(shuffle))
    if missing:
        print(f"WARNING: benchmarks present in only one arm: {missing}",
              file=sys.stderr)

    rows = []
    for b in common:
        metric = joint[b]["metric"]
        sgn = qsign(metric)
        sj, ss = joint[b]["seeds"], shuffle[b]["seeds"]
        seeds = sorted(set(sj) & set(ss))
        # per-seed paired deltas, quality direction (positive = joint better)
        pd = [sgn * (sj[s] - ss[s]) for s in seeds]
        mj = float(np.mean([sj[s] for s in seeds]))
        ms = float(np.mean([ss[s] for s in seeds]))
        delta_q = sgn * (mj - ms)                     # headline: means, quality
        pd_mean = float(np.mean(pd)) if pd else 0.0
        pd_std = float(np.std(pd)) if len(pd) > 1 else 0.0  # population std
        wins = sum(1 for d in pd if d > 0)
        ties = sum(1 for d in pd if d == 0)
        rows.append({
            "benchmark": b, "metric": metric,
            "set": "polaris" if b.startswith(("polaris/", "tdcommons/"))
                   else "moleculeace",
            "n_seeds": len(seeds),
            "joint_mean": round(mj, 6),
            "joint_std": round(float(np.std([sj[s] for s in seeds])), 6),
            "shuffle_mean": round(ms, 6),
            "shuffle_std": round(float(np.std([ss[s] for s in seeds])), 6),
            "delta_quality": round(delta_q, 6),
            "per_seed_delta_mean": round(pd_mean, 6),
            "per_seed_delta_popstd": round(pd_std, 6),
            "seed_wins_joint": wins, "seed_ties": ties, "seed_wins_shuffle":
                len(pd) - wins - ties,
            "better": "joint" if delta_q > 0 else ("shuffle" if delta_q < 0
                                                   else "tie"),
        })

    # --- aggregate summary -------------------------------------------------
    ds = [r["delta_quality"] for r in rows]
    by_set = defaultdict(list)
    for r in rows:
        by_set[r["set"]].append(r["delta_quality"])
    n_bench = len(rows)
    n_joint_better = sum(1 for r in rows if r["delta_quality"] > 0)
    n_shuffle_better = sum(1 for r in rows if r["delta_quality"] < 0)
    n_tie = sum(1 for r in rows if r["delta_quality"] == 0)

    def agg(bench_names: list[str], field: str) -> float | None:
        vals = [r[field] for r in rows if r["benchmark"] in bench_names]
        return round(float(np.mean(vals)), 6) if vals else None

    molace = [r for r in rows if r["set"] == "moleculeace"]
    mace_names = {r["benchmark"] for r in molace}
    # MACE aggregate deltas: mean of per-benchmark main values per arm
    mace_joint = float(np.mean([r["joint_mean"] for r in molace]))
    mace_shuf = float(np.mean([r["shuffle_mean"] for r in molace]))
    # cliff / noncliff strata from the extra metrics in per-seed JSONs
    def strata_mean(sweep_dir: Path, field: str) -> float | None:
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

    cliff_j = strata_mean(jd, "cliff_test_rmse")
    cliff_s = strata_mean(sd, "cliff_test_rmse")
    noncliff_j = strata_mean(jd, "noncliff_test_rmse")
    noncliff_s = strata_mean(sd, "noncliff_test_rmse")

    # --- inflation cross-reference vs published baselines ------------------
    infl = {}
    wl_path = jd / "winloss.json"
    if wl_path.exists():
        wl = json.loads(wl_path.read_text())
        joint_better = {r["benchmark"] for r in rows if r["delta_quality"] > 0}
        for name in ("Chemprop", "CheMeleon"):
            bl = wl.get("benchmarks", {})
            wins_b = [b for b, row in bl.items()
                      if row.get(name, {}).get("verdict") == "win"]
            survive = [b for b in wins_b if b in joint_better]
            infl[name] = {
                "joint_wins": len(wins_b),
                "n_compared": wl["tally"][name]["overall"]["n"],
                "wins_gated_by_real_signal": len(survive),
                "wins_replicated_under_shuffle_inflation": len(wins_b) - len(survive),
                "survive_fraction": round(len(survive) / len(wins_b), 4)
                                    if wins_b else None,
            }

    summary = {
        "n_benchmarks_compared": n_bench,
        "mean_delta_quality_all": round(float(np.mean(ds)), 6) if ds else None,
        "mean_delta_quality_polaris": agg([r["benchmark"] for r in rows
                                           if r["set"] == "polaris"],
                                          "delta_quality"),
        "mean_delta_quality_moleculeace": agg(sorted(mace_names),
                                              "delta_quality"),
        "mace_overall_joint": round(mace_joint, 6),
        "mace_overall_shuffle": round(mace_shuf, 6),
        "mace_overall_delta_quality": round(mace_shuf - mace_joint, 6),
        "mace_cliff_joint": cliff_j, "mace_cliff_shuffle": cliff_s,
        "mace_cliff_delta_quality": (round(cliff_s - cliff_j, 6)
                                     if cliff_j and cliff_s else None),
        "mace_noncliff_joint": noncliff_j, "mace_noncliff_shuffle": noncliff_s,
        "mace_noncliff_delta_quality": (round(noncliff_s - noncliff_j, 6)
                                        if noncliff_j and noncliff_s else None),
        "paired_sign_count": {"joint_better": n_joint_better,
                              "tie": n_tie, "shuffle_better": n_shuffle_better},
        "winrate_joint_over_shuffle": round(n_joint_better / n_bench, 4)
                                      if n_bench else None,
        "key_proxies": {label: next((r for r in rows
                                     if r["benchmark"] == name), None)
                        for label, name in KEY_PROXIES.items()},
        "top5_by_delta": [
            {"benchmark": r["benchmark"], "metric": r["metric"],
             "delta_quality": r["delta_quality"],
             "seed_wins_joint": r["seed_wins_joint"]}
            for r in sorted(rows, key=lambda r: -r["delta_quality"])[:5]],
        "bottom5_by_delta": [
            {"benchmark": r["benchmark"], "metric": r["metric"],
             "delta_quality": r["delta_quality"],
             "seed_wins_joint": r["seed_wins_joint"]}
            for r in sorted(rows, key=lambda r: r["delta_quality"])[:5]],
        "inflation_vs_baselines": infl,
    }

    payload = {"joint_dir": str(jd), "shuffle_dir": str(sd),
               "convention": "delta = joint - shuffle in QUALITY direction "
                             "(positive = real pretraining signal helped)",
               "rows": rows, "summary": summary}
    sd.mkdir(parents=True, exist_ok=True)
    (sd / "shuffle_vs_joint.json").write_text(json.dumps(payload, indent=2))

    # --- markdown ------------------------------------------------------------
    md = ["# Atom-JEPA-2D Phase F — shuffled-pretrain control vs joint\n",
          f"Delta = joint - shuffle, quality direction (positive = pretraining "
          f"signal helped). Arms: `{jd}` (real targets) vs `{sd}` "
          f"(targets permuted within batch). {n_bench} benchmarks x 5 seeds, "
          "identical frozen fine-tune config.\n",
          "| benchmark | set | metric | joint mean ± std | shuffle mean ± std | "
          "Δ quality (mean) | per-seed Δ ± popstd | seeds J/S/T |",
          "|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r["delta_quality"]):
        md.append(
            f"| `{r['benchmark']}` | {r['set']} | {r['metric']} | "
            f"{r['joint_mean']:.4f} ± {r['joint_std']:.4f} | "
            f"{r['shuffle_mean']:.4f} ± {r['shuffle_std']:.4f} | "
            f"{r['delta_quality']:+.4f}{' *' if r['delta_quality'] > 0 else ''} | "
            f"{r['per_seed_delta_mean']:+.4f} ± {r['per_seed_delta_popstd']:.4f} | "
            f"{r['seed_wins_joint']}/{r['seed_wins_shuffle']}/{r['seed_ties']} |")
    md.append("")
    md.append(f"**Joint beats shuffle on {n_joint_better}/{n_bench} "
              f"benchmarks** ({n_shuffle_better} shuffle-better, {n_tie} ties); "
              f"mean Δ quality = {np.mean(ds):+.4f} (polaris "
              f"{summary['mean_delta_quality_polaris']:+.4f}, moleculeace "
              f"{summary['mean_delta_quality_moleculeace']:+.4f}).")
    md.append("")
    md.append(f"MACE aggregate (mean over 30 tasks, RMSE lower-better): "
              f"joint {mace_joint:.4f} vs shuffle {mace_shuf:.4f} → Δ quality "
              f"{mace_shuf - mace_joint:+.4f}; cliff {cliff_j:.4f} vs {cliff_s:.4f}; "
              f"noncliff {noncliff_j:.4f} vs {noncliff_s:.4f}.")
    md.append("")
    md.append("## Key proxies")
    for label, r in summary["key_proxies"].items():
        if r:
            md.append(f"- **{label}** ({r['metric']}): joint "
                      f"{r['joint_mean']:.4f} vs shuffle {r['shuffle_mean']:.4f}"
                      f" → Δ {r['delta_quality']:+.4f}, seeds "
                      f"{r['seed_wins_joint']}/{r['seed_wins_shuffle']}/"
                      f"{r['seed_ties']}")
    md.append("")
    md.append("## Top-5 / bottom-5 by Δ quality")
    md.append("Top: " + ", ".join(f"`{r['benchmark']}` ({r['delta_quality']:+.4f})"
                                  for r in summary["top5_by_delta"]))
    md.append("")
    md.append("Bottom: " + ", ".join(f"`{r['benchmark']}` ({r['delta_quality']:+.4f})"
                                     for r in summary["bottom5_by_delta"]))
    md.append("")
    if infl:
        md.append("## Inflation cross-reference (joint wins vs published baselines)")
        md.append("A joint-vs-baseline win is *real pretraining signal* only if joint "
                  "beats the shuffled arm on that benchmark; if the shuffled arm beats "
                  "the baseline too, the leaderboard gain is **inflation**.\n")
        for name, d in infl.items():
            md.append(f"- joint beats **{name}** on {d['joint_wins']}/{d['n_compared']} "
                      f"benchmarks; of those wins, {d['wins_gated_by_real_signal']} "
                      f"({d['survive_fraction']:.1%}) go to benchmarks where the joint "
                      f"arm also beats the shuffled arm → gated by real pretraining "
                      f"signal; {d['wins_replicated_under_shuffle_inflation']} are "
                      f"reproduced by the shuffled-target arm → **inflation**.")
    md.append("")
    (sd / "shuffle_vs_joint.md").write_text("\n".join(md))

    print(json.dumps(summary, indent=2))
    print(f"\nwrote {sd / 'shuffle_vs_joint.md'} and .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
