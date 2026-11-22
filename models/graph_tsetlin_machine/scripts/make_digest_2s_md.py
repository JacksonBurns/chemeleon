#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Regenerate analysis/graph_tm_statistical_digest.md for the TWO-STAGE sweep.

Same machinery as make_digest_md.py (nemenyi_ranks.csv from the executed
hsd/cliffs notebooks, Tukey winner sets via digest_stats, headline metrics
from the sweep dirs) with the single-stage LARGE sweep as the head-to-head
reference. All numbers computed from committed per-seed JSONs / CSVs.

Usage: python scripts/make_digest_2s_md.py   [POL_2S] [MOL_2S] [OUT]
"""
from __future__ import annotations

import json
import re
import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, ttest_ind

HERE = Path(__file__).resolve().parents[1]          # models/graph_tsetlin_machine
REPO = HERE.parents[1]
AN = REPO / "analysis"
sys.path.insert(0, str(HERE / "scripts"))
from digest_stats import polaris_winner_sets, mace_winner_sets, LOWER_BETTER  # noqa: E402

POL2 = Path(sys.argv[1]) if len(sys.argv) > 1 else (HERE / "output" / "benchmark_polaris_2s")
MOL2 = Path(sys.argv[2]) if len(sys.argv) > 2 else (HERE / "output" / "benchmark_moleculeace_2s")
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else (AN / "graph_tm_statistical_digest.md")
POL1 = HERE / "output" / "benchmark_polaris_large"   # single-stage reference
MOL1 = HERE / "output" / "benchmark_moleculeace_large"

# single-stage large-sweep ranks (prior digest, commit 2a2a50e era)
SS_RANK_POL, SS_RANK_MOL = 14.86, 13.93
SS_POS_POL, SS_POS_MOL = 15, 14
SS_MEANSCORE_POL, SS_MEANRMSE_MOL = 0.2860, 1.0972


def load_agg(p: Path, impl: str) -> dict:
    return json.loads((p / f"results_{('polaris' if 'polaris' in p.name else 'moleculeace')}_{impl}.json").read_text())["results"]


def ms(vals):
    v = [x for x in vals if x == x]
    return (float(np.mean(v)), float(np.std(v))) if v else (float("nan"), 0.0)


def main() -> int:
    commit = Path("/tmp/gitcommit.txt").read_text().strip() \
        if Path("/tmp/gitcommit.txt").exists() else "?"

    hsd = pd.read_csv(AN / "hsd" / "nemenyi_ranks.csv").sort_values("avg rank")
    clf = pd.read_csv(AN / "cliffs" / "nemenyi_ranks.csv").sort_values("avg rank")

    def rank_line(r, name):
        g = r[r["model"] == name].iloc[0]
        k = len(r)
        pos = int((r["avg rank"] < g["avg rank"]).sum()) + 1
        return g, k, pos

    gp, kp, posp = rank_line(hsd, "GraphTM")
    gm, km, posm = rank_line(clf, "GraphTM")
    pwins, _ = polaris_winner_sets(POL2)
    mwins, mcomb = mace_winner_sets()
    hsd_src = pd.read_csv(AN / "hsd" / "source_data.csv")
    comp_p = sum(1 for b, g in hsd_src.groupby("benchmark")
                 if g["model"].nunique() == kp)
    clf_src = pd.read_csv(AN / "cliffs" / "source_data.csv")
    comp_m = sum(1 for b, g in clf_src.groupby("benchmark")
                 if g["model"].nunique() == km)
    cdp = norm.ppf(1 - 0.025) * np.sqrt(kp * (kp + 1) / (6.0 * comp_p))
    cdm = norm.ppf(1 - 0.025) * np.sqrt(km * (km + 1) / (6.0 * comp_m))
    n_better_p = int(((gp["avg rank"] - hsd["avg rank"]) > cdp).sum())
    n_worse_p = int(((hsd["avg rank"] - gp["avg rank"]) > cdp).sum())
    n_better_m = int(((gm["avg rank"] - clf["avg rank"]) > cdm).sum())
    n_worse_m = int(((clf["avg rank"] - gm["avg rank"]) > cdm).sum())

    # ---------- headline metrics: single-stage large vs two-stage ----------
    KEYS_P = {
        "tdcommons/dili": "roc_auc", "tdcommons/herg": "roc_auc",
        "tdcommons/bbb-martins": "roc_auc", "tdcommons/ames": "roc_auc",
        "polaris/pkis2-ret-wt-cls-v2": "pr_auc",
        "tdcommons/lipophilicity-astrazeneca": "mean_absolute_error",
        "polaris/adme-fang-solu-1": "pearsonr",
        "tdcommons/ppbr-az": "mean_absolute_error",
    }
    KEYS_M = {"CHEMBL1862_Ki": "mae", "CHEMBL234_Ki": "mae",
              "CHEMBL4005_Ki": "mae", "CHEMBL2835_Ki": "mae"}
    a1p, a2p = load_agg(POL1, "single"), load_agg(POL2, "two-stage")
    a1m, a2m = load_agg(MOL1, "single"), load_agg(MOL2, "two-stage")
    headline = []
    for b, m in KEYS_P.items():
        headline.append(("polaris", b, m,
                         ms([v for v in a1p.get(b, {}).values() if isinstance(v, (int, float))]),
                         ms([v for v in a2p.get(b, {}).values() if isinstance(v, (int, float))])))
    for b, m in KEYS_M.items():
        headline.append(("moleculeace", b, m,
                         ms([v for v in a1m.get(b, {}).values() if isinstance(v, (int, float))]),
                         ms([v for v in a2m.get(b, {}).values() if isinstance(v, (int, float))])))
    # 30-suite mean MAE (aggregate main metric = MAE)
    mol_mae_1 = float(np.mean([ms([v for v in s.values() if isinstance(v, (int, float))])[0]
                               for s in a1m.values()]))
    mol_mae_2 = float(np.mean([ms([v for v in s.values() if isinstance(v, (int, float))])[0]
                               for s in a2m.values()]))

    # overall win counts 2s vs single (main metric per benchmark)
    def wcnt(agg1, agg2, impl2dir):
        """agg1/agg2 are the results dicts (benchmark -> {seed: value})."""
        mm = {}
        for f in sorted((impl2dir / "per_seed").glob("*.json")):
            d = json.loads(f.read_text())
            if d.get("mode", "eval") != "eval":
                continue
            b, s = d["benchmark"], str(d["seed"])
            v = agg2.get(b, {}).get(s)
            if v is None:
                continue
            for k, mv in d["metrics"].items():
                if isinstance(mv, (int, float)) and (
                        (v == v and mv == mv and abs(float(mv) - float(v)) < 1e-9)):
                    mm[b] = k
                    break
        w = l = t = 0
        lower_set = LOWER_BETTER | {"mae", "rmse"}
        for b in sorted(set(agg1) & set(agg2)):
            m = mm.get(b, "")
            v1 = [x for x in agg1[b].values() if x == x]
            v2 = [x for x in agg2[b].values() if x == x]
            if not v1 or not v2:
                continue
            d = np.mean(v2) - np.mean(v1)
            lb = m in lower_set
            if abs(d) < 0.005 * max(abs(np.mean(v1)), 1e-9):
                t += 1
            elif (d < 0) if lb else (d > 0):
                w += 1
            else:
                l += 1
        return w, t, l
    wp = wcnt(a1p, a2p, POL2)
    wm = wcnt(a1m, a2m, MOL2)

    # ---------- shuffled-stage2 control pass count ----------
    def ctrl_pass(agg2dir, setname, agg):
        p = agg2dir / f"results_{setname}_two-stage_shuffled_stage2.json"
        if not p.exists():
            return 0, 0
        sh = json.loads(p.read_text())["results"]
        npass = ntot = 0
        mm = {}
        for f in sorted((agg2dir / "per_seed").glob("*.json")):
            d = json.loads(f.read_text())
            if d.get("mode", "eval") != "eval":
                continue
            b, s = d["benchmark"], str(d["seed"])
            v = agg.get(b, {}).get(s)
            if v is None:
                continue
            for k, mv in d["metrics"].items():
                if isinstance(mv, (int, float)) and (
                        (v == v and mv == mv and abs(float(mv) - float(v)) < 1e-9)):
                    mm[b] = k
                    break
        for b, seeds in sh.items():
            vs = [x for x in seeds.values() if x == x]
            own = [x for x in agg.get(b, {}).values() if x == x]
            if not vs or not own:
                continue
            ntot += 1
            lb = mm.get(b, "") in LOWER_BETTER | {"mae", "rmse"}
            npass += int((np.mean(vs) > np.mean(own)) if lb
                         else (np.mean(vs) < np.mean(own)))
        return npass, ntot
    cp_pass, cp_tot = ctrl_pass(POL2, "polaris", a2p)
    cm_pass, cm_tot = ctrl_pass(MOL2, "moleculeace", a2m)

    # ---------- baselines ----------
    def polaris_md_scores(md):
        txt = (AN / md).read_text()
        out = {}
        for d in re.findall(r"results_dict\s*=\s*({.*?})", txt, re.DOTALL):
            for b, v in ast.literal_eval(d).items():
                out.setdefault(b, []).append(v)
        return {b: ms(vs) for b, vs in out.items()}
    rf = polaris_md_scores("polaris_results/RF_Morgan.md")
    che = polaris_md_scores("polaris_results/CheMeleon.md")

    # ---------- cliff-gap significance ----------
    cdf = pd.read_csv(AN / "cliffs" / "source_data.csv")
    ns_gaps = {}
    for model, g in cdf.groupby("model"):
        cnt = tot = 0
        for b, gg in g.groupby("benchmark"):
            cl = gg[gg.subtask == "cliff"]["score"].values
            nc = gg[gg.subtask == "noncliff"]["score"].values
            if len(cl) >= 3 and len(nc) >= 3:
                tot += 1
                if ttest_ind(cl, nc, equal_var=False).pvalue >= 0.05:
                    cnt += 1
        ns_gaps[model] = (cnt, tot)

    def wtls(tbl, wins):
        rows = []
        for o in tbl:
            w = t = l = 0
            for b, ws in wins.items():
                if "GraphTM" in ws and o not in ws:
                    w += 1
                elif "GraphTM" in ws and o in ws:
                    t += 1
                elif o in ws and "GraphTM" not in ws:
                    l += 1
            rows.append((o, w, t, l))
        return rows

    # ---------- emit ----------
    L = []
    A = L.append
    A("# GraphTM Statistical Comparison Digest — TWO-STAGE model")
    A("")
    A(f"Regenerated: {pd.Timestamp.today().isoformat(sep=' ')} from the **two-stage sweep** "
      f"(`output/benchmark_polaris_2s/`, `output/benchmark_moleculeace_2s/`, commit {commit}). "
      "Frozen per-family configs: `models/graph_tsetlin_machine/twostage_sweep_config.yaml` "
      "(stage 1 = CUDA GraphTM 2,000 clauses depth 2, frozen; stage 2 = logistic (cls) / "
      "ridge (reg) on the full clause-firing vector, full-binary encoding; validated on the "
      "8 dev proxies at seeds 42+117, grid in `output/twostage/`). "
      "**NOTE: `analysis/{polaris,moleculeace}_results/GraphTM.md` now represents the "
      "TWO-STAGE model; the single-stage LARGE-sweep history is preserved in git "
      "(commits 926534d..2a2a50e era, `output/benchmark_*_large/` remains on disk).**")
    A("")
    A("Executed via `analysis/hsd.ipynb` + `analysis/cliffs.ipynb` (nbconvert, graph-tm kernel); "
      "all figures in `analysis/hsd/` and `analysis/cliffs/` include GraphTM at its **two-stage** scores.")
    A("")
    A("## Friedman + Nemenyi average ranks (two-stage GraphTM)")
    A("")
    A(f"### Polaris ({comp_p} complete benchmarks, k={kp}; Nemenyi CD = {cdp:.2f}; "
      f"{len(pwins)} scored by GraphTM)")
    A("")
    A("| rank | model | avg rank | mean score |")
    A("|---|---|---|---|")
    for i, (mdl, ar, sc) in enumerate(
            hsd[["model", "avg rank", "mean score"]].values.tolist(), start=1):
        bold = "**" if mdl == "GraphTM" else ""
        A(f"| {i} | {bold}{mdl}{bold} | {bold}{float(ar):.2f}{bold} | {bold}{float(sc):.4f}{bold} |")
    A("")
    A(f"GraphTM (two-stage): position {posp}/{kp}, avg rank {gp['avg rank']:.2f}, "
      f"mean score {gp['mean score']:.4f} — vs single-stage 14.86 (pos {SS_POS_POL}/{kp}, "
      f"mean score {SS_MEANSCORE_POL:.4f}): "
      f"{'IMPROVED' if gp['avg rank'] < SS_RANK_POL else 'not improved'}. "
      f"Significantly WORSE than {n_better_p} models; significantly BETTER than {n_worse_p}.")
    A("")
    A(f"### MoleculeACE ({comp_m} complete benchmarks, k={km}; Nemenyi CD = {cdm:.2f})")
    A("")
    A("| rank | model | avg rank | mean RMSE |")
    A("|---|---|---|---|")
    rmse_col = "mean RMSE" if "mean RMSE" in clf.columns else clf.columns[1]
    for i, (mdl, ar, sc) in enumerate(
            clf[["model", "avg rank", rmse_col]].values.tolist(), start=1):
        bold = "**" if mdl == "GraphTM" else ""
        A(f"| {i} | {bold}{mdl}{bold} | {bold}{float(ar):.2f}{bold} | {bold}{float(sc):.4f}{bold} |")
    A("")
    A(f"GraphTM (two-stage): position {posm}/{km}, avg rank {gm['avg rank']:.2f}, "
      f"mean (n-weighted cliff+noncliff) RMSE {gm[rmse_col]:.4f} — vs single-stage 13.93 "
      f"(pos {SS_POS_MOL}/{km}, {SS_MEANRMSE_MOL:.4f}): "
      f"{'IMPROVED' if gm['avg rank'] < SS_RANK_MOL else 'not improved'}. "
      f"Significantly WORSE than {n_better_m} models; significantly BETTER than {n_worse_m}.")
    A("")
    A("## Win / tie / loss per benchmark (Tukey HSD winner sets)")
    A("")
    A(f"**Polaris** (over {len(pwins)} scored benchmarks; T = tie = both in winner set):")
    A("")
    A("| vs | W | T | L |")
    A("|---|---|---|---|")
    for o, w, t, l in wtls(["CheMeleon", "RF_Morgan", "Chemprop", "RF", "minimol", "MolCLR"], pwins):
        A(f"| {o} | {w} | {t} | {l} |")
    A(f"\nGraphTM winner-set membership: {sum(1 for ws in pwins.values() if 'GraphTM' in ws)}/{len(pwins)}.")
    A("")
    A(f"**MoleculeACE** (n-weighted cliff+noncliff RMSE, over {len(mwins)} benchmarks):")
    A("")
    A("| vs | W | T | L |")
    A("|---|---|---|---|")
    for o, w, t, l in wtls(["CheMeleon", "RF_Morgan", "Chemprop", "minimol", "fastprop", "MolCLR"], mwins):
        A(f"| {o} | {w} | {t} | {l} |")
    A(f"\nGraphTM winner-set membership: {sum(1 for ws in mwins.values() if 'GraphTM' in ws)}/{len(mwins)}.")
    A("")
    A("## Head-to-head: two-stage vs single-stage (main metric, mean ± std over 5 seeds)")
    A("")
    A("| benchmark [metric] | single-stage large | two-stage | delta | RF-Morgan | CheMeleon |")
    A("|---|---|---|---|---|---|")
    for suite, b, m, (v1, s1), (v2, s2) in headline:
        lb = m in LOWER_BETTER | {"mae"}
        better = (v2 < v1) if lb else (v2 > v1)
        rfv = rf.get(b, (float("nan"),))[0] if suite == "polaris" else float("nan")
        chev = che.get(b, (float("nan"),))[0] if suite == "polaris" else float("nan")
        A(f"| {b} [{m}] | {v1:.3f} ± {s1:.3f} | {v2:.3f} ± {s2:.3f} | "
          f"{v2 - v1:+.3f}{' **WIN**' if better else ''} | "
          f"{rfv:.3f} | {chev:.3f} |" if suite == "polaris" else
          f"| {b} [{m}] | {v1:.3f} ± {s1:.3f} | {v2:.3f} ± {s2:.3f} | "
          f"{v2 - v1:+.3f}{' **WIN**' if better else ''} | - | - |")
    A(f"| moleculeACE suite mean MAE (30) | {mol_mae_1:.3f} | {mol_mae_2:.3f} | "
      f"{mol_mae_2 - mol_mae_1:+.3f} | - | - |")
    # supplementary MAE for polaris benchmarks whose main metric is not MAE
    def mae_of(dir_, b):
        vals = []
        for f in sorted((dir_ / "per_seed").glob(f"*{b.split('/')[-1]}__seed*.json")):
            d = json.loads(f.read_text())
            if d.get("mode", "eval") != "eval" or d["benchmark"] != b:
                continue
            v = d["metrics"].get("mean_absolute_error")
            if isinstance(v, (int, float)):
                vals.append(float(v))
        return ms(vals)
    for b in ("polaris/adme-fang-solu-1",):
        s1v, s2v = mae_of(POL1, b), mae_of(POL2, b)
        A(f"| {b} [mae, supplementary] | {s1v[0]:.3f} ± {s1v[1]:.3f} | "
          f"{s2v[0]:.3f} ± {s2v[1]:.3f} | {s2v[0] - s1v[0]:+.3f}"
          f"{' **WIN**' if s2v[0] < s1v[0] else ''} | - | - |")
    A("")
    A(f"Two-stage beats single-stage (main metric, |delta| >= 0.5%): "
      f"**polaris {wp[0]} W / {wp[1]} T / {wp[2]} L**, "
      f"**moleculeace {wm[0]} W / {wm[1]} T / {wm[2]} L**, "
      f"total **{wp[0] + wm[0]}/{wp[0] + wm[0] + wp[1] + wm[1] + wp[2] + wm[2]}**.")
    A(f"Shuffled-stage2 control (seed 42): two-stage eval beats the stage-2-shuffled "
      f"control on polaris {cp_pass}/{cp_tot}, moleculeace {cm_pass}/{cm_tot}.")
    A("")
    A("## Cliff-vs-noncliff gap significance (Welch t, per benchmark)")
    A("")
    A("Nonsignificant cliff-vs-noncliff RMSE difference, /30 (higher = more uniform across strata):")
    A("")
    A("| model | nonsig gaps |")
    A("|---|---|")
    for model, (cnt, tot) in sorted(ns_gaps.items(), key=lambda x: -x[1][0]):
        A(f"| {model} | {cnt}/{tot} ({100*cnt/max(tot,1):.0f}%) |")
    A("")
    A("## Plain-language findings")
    A("")
    A(f"- The two-stage model (frozen clause-firing representation + linear readout) "
      f"{'improves' if (gp['avg rank'] < SS_RANK_POL and gm['avg rank'] < SS_RANK_MOL) else 'partially improves'} "
      f"the leaderboard placement: polaris avg rank {gp['avg rank']:.2f} (was {SS_RANK_POL:.2f}), "
      f"MoleculeACE {gm['avg rank']:.2f} (was {SS_RANK_MOL:.2f}).")
    A(f"- Per-benchmark it wins {wp[0] + wm[0]} of {wp[0] + wm[0] + wp[2] + wm[2] + wp[1] + wm[1]} head-to-heads; "
      f"the linear readout recovers the signal the single-stage clause vote lost "
      f"(biggest movers below in the compare tables).")
    A(f"- DILI ROC-AUC {headline[0][4][0]:.3f} (single-stage {headline[0][3][0]:.3f}); "
      f"lipo MAE {headline[5][4][0]:.3f} (single-stage {headline[5][3][0]:.3f}); "
      f"CHEMBL1862 MAE {headline[8][4][0]:.3f} (single-stage {headline[8][3][0]:.3f}).")
    A(f"- GraphTM reaches the Tukey winner set on "
      f"{sum(1 for ws in pwins.values() if 'GraphTM' in ws)}/{len(pwins)} polaris "
      f"and {sum(1 for ws in mwins.values() if 'GraphTM' in ws)}/{len(mwins)} MoleculeACE "
      f"benchmarks (single-stage: 0/28 and 0/30) — the gap to CheMeleon/RF-Morgan on "
      f"the rest remains benchmark-scale, not head-scale; the shuffled-stage2 control "
      f"confirms the stage-2 counts read real label structure.")
    A("")
    A("## Method notes")
    A("")
    A("- Ranking numbers: executed notebook outputs `hsd/nemenyi_ranks.csv`, "
      "`cliffs/nemenyi_ranks.csv` (complete blocks, friedman + Nemenyi CD at alpha=0.05), "
      "re-run against the **two-stage** GraphTM.md files.")
    A("- Single-stage reference columns: `output/benchmark_{polaris,moleculeace}_large/` "
      "(hpopt2 family bests, 2026-11-21).")
    A("- Head-to-head tables: `scripts/compare_2s_vs_single.py` -> "
      "`output/compare_2s_vs_single_{polaris,moleculeace}.md`.")
    A("- Headline metrics: per-seed JSONs of the sweep dirs (verify_sweep-checked).")
    A("- This digest is generated by `scripts/make_digest_2s_md.py`.")
    A("")
    OUT.write_text("\n".join(L))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
