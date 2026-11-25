#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Phase E: summarize the mini-arm view/objective shoot-out (5 proxies x 4 arms).

At the MATCHED mini budget (100k-corpus pretrain, encoder_step20000.pt, seed
42, max_epochs 20, frozen phase-C family config) the four arms isolate the
two design choices:

  * recipe A (ego views) vs recipe B (random-patch views): mini_jointA vs minib
  * joint (L_atom + L_sub) vs single objective: mini_jointA vs
    mini_atomonly (atom only) vs mini_subonly (substructure only)

Reads output/finetune/mini_shootout_<arm>/per_seed/<bench>__seed<seed>.json.
Metric convention = phase C/D smoke table (internal comparison): cls =
metrics.val_auroc (higher better); reg = metrics.val_mae on the seeded 10%
train-fold carve, raw units (lower better). Test main metrics are reported
for reference only.

Writes output/finetune/mini_shootout_summary.md (+ .json). Every number is
read from disk; crashes are listed (no silent drops).

Usage: python scripts/summarize_mini_shootout.py [--seed 42]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent            # models/atomjepa_2d
PROXIES = (
    "tdcommons/dili",
    "tdcommons/bbb-martins",
    "tdcommons/herg",
    "tdcommons/lipophilicity-astrazeneca",
    "polaris/adme-fang-solu-1",
)
ARMS = ("mini_jointA", "minib", "mini_atomonly", "mini_subonly")
METRIC = {"cls": "val_auroc", "reg": "val_mae"}
CLS = {"tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg"}


def load_cell(out_dir: Path, bench: str, seed: int) -> dict | None:
    f = out_dir / "per_seed" / f"{bench.replace('/', '_')}__seed{seed}.json"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text())
    except json.JSONDecodeError:
        return None


def load_failures(out_dir: Path, seed: int) -> dict[str, str]:
    fp = out_dir / "failures.jsonl"
    out: dict[str, str] = {}
    if not fp.exists():
        return out
    for line in fp.read_text().splitlines():
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if int(d.get("seed", -1)) == seed and d.get("mode", "eval") == "eval":
            out[d["benchmark"]] = (f"rc={d.get('rc')} "
                                   f"{d.get('error_tail', '')[:200]}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    ft = HERE / "output" / "finetune"

    fam = {b: ("cls" if b in CLS else "reg") for b in PROXIES}
    data: dict[str, dict[str, dict]] = {b: {} for b in PROXIES}
    crashes: list[dict] = []
    for arm in ARMS:
        out_dir = ft / f"mini_shootout_{arm}"
        fails = load_failures(out_dir, args.seed)
        for b in PROXIES:
            cell = load_cell(out_dir, b, args.seed)
            if cell is None:
                crashes.append({"benchmark": b, "arm": arm, "seed": args.seed,
                                "error": fails.get(b, "MISSING (no JSON, no "
                                "failure record — cell not completed)")})
                continue
            m = cell["metrics"]
            data[b][arm] = {
                "val_auroc": m.get("val_auroc"), "val_mae": m.get("val_mae"),
                "val_loss": m.get("val_loss"),
                "main_metric": m.get("main_metric"),
                "main_value": m.get("main_value"),
                "best_epoch": m.get("best_epoch"), "wall_s": m.get("wall_s"),
            }

    pivot = {b: {a: (data[b][a][METRIC[fam[b]]] if a in data[b] else None)
                 for a in ARMS} for b in PROXIES}

    def quality(b, a):
        v = pivot[b].get(a)
        if v is None:
            return None
        return v if fam[b] == "cls" else -v

    # per-proxy best arm
    per_proxy = {}
    for b in PROXIES:
        pts = {a: v for a, v in pivot[b].items() if v is not None}
        if not pts:
            per_proxy[b] = {"metric": METRIC[fam[b]], "best_arm": None}
            continue
        best = max(pts, key=lambda a: pts[a])
        per_proxy[b] = {"metric": METRIC[fam[b]],
                        "direction": "higher" if fam[b] == "cls" else "lower",
                        "best_arm": best, "best_value": pts[best],
                        "ranked": sorted(pts, key=lambda a: pts[a], reverse=True)}

    # mean rank per arm
    ranks: dict[str, list[float]] = {a: [] for a in ARMS}
    for b in PROXIES:
        order = per_proxy[b].get("ranked") or []
        for i, a in enumerate(order):
            ranks[a].append(i + 1.0)
    mean_rank = {a: (round(sum(v) / len(v), 3) if v else None)
                 for a, v in ranks.items()}

    n_ok = sum(len(v) for v in data.values())
    n_total = len(PROXIES) * len(ARMS)

    # head-to-heads on the quality axis (higher = better), per proxy
    def head2head(a, c):
        w = t = l = 0
        deltas = []
        for b in PROXIES:
            qa, qc = quality(b, a), quality(b, c)
            if qa is None or qc is None:
                continue
            d = qa - qc
            deltas.append(d)
            if abs(d) < 1e-12:
                t += 1
            elif d > 0:
                w += 1
            else:
                l += 1
        mu = sum(deltas) / len(deltas) if deltas else None
        return {"wins": w, "ties": t, "losses": l, "mean_quality_delta": mu}

    vsB = head2head("mini_jointA", "minib")          # ego vs patch (A>B wins)
    vsAtom = head2head("mini_jointA", "mini_atomonly")
    vsSub = head2head("mini_jointA", "mini_subonly")

    summary = {
        "phase": "E-mini", "purpose": "matched-budget view/objective shoot-out "
        "(recipe A ego vs recipe B patch; joint vs atom-only vs sub-only)",
        "date": "2026-11-25", "seed": args.seed, "max_epochs": 20,
        "budget": "mini: 100k-mol head corpus, 20k steps, encoder_step20000.pt",
        "config": "frozen phase-C family config (atomjepa2d_sweep_config.yaml)",
        "metric_convention": "phase C smoke table: cls = val_auroc (higher "
        "better), reg = val_mae raw units (lower better); test main metrics "
        "for reference only",
        "proxies": list(PROXIES), "arms": list(ARMS),
        "cells_ok": n_ok, "cells_total": n_total,
        "pivot": pivot, "cells": data, "per_proxy": per_proxy,
        "mean_rank_per_arm": mean_rank,
        "jointA_vs_minib": vsB, "jointA_vs_atomonly": vsAtom,
        "jointA_vs_subonly": vsSub, "crashes": crashes,
    }
    (ft / "mini_shootout_summary.json").write_text(json.dumps(summary, indent=2))

    def fmt(v):
        return "—" if v is None else f"{v:.4f}"

    L: list[str] = []
    L.append("# Atom-JEPA 2D — Phase E mini-arm view/objective shoot-out\n")
    L.append(f"Date: 2026-11-25 · branch `dev/atomjepa2d` · seed {args.seed} · "
             "max_epochs 20 · frozen phase-C family config · grid driver "
             "`scripts/mini_shootout_proxy.sh` (sweep_tag `mini_shootout_<arm>`).\n")
    L.append("All four arms pretrained at the **matched mini budget** (100k-mol "
             "head corpus, 20k steps, `encoder_step20000.pt`): "
             "`mini_jointA` = recipe A ego views + joint objective (paper-faithful "
             "control), `minib` = recipe B patch views + joint, `mini_atomonly` / "
             "`mini_subonly` = ego views + a single objective.\n")
    L.append(f"Grid coverage: **{n_ok}/{n_total}** cells complete; crashes: "
             f"**{len(crashes)}**.\n")
    L.append("Metric convention = phase C/D smoke table (**val metric** for "
             "internal comparison): cls = val AUROC (higher better), reg = val "
             "MAE on the seeded 10% train-fold carve, raw units (lower better). "
             "Test main metrics are reference only.\n")

    L.append("\n## Pivot — cls: val AUROC (higher better)\n")
    L.append("| proxy | " + " | ".join(ARMS) + " | best arm |")
    L.append("|" + "---|" * (len(ARMS) + 2))
    for b in PROXIES:
        if fam[b] != "cls":
            continue
        L.append(f"| {b.replace('tdcommons/', '')} | "
                 + " | ".join(fmt(pivot[b][a]) for a in ARMS)
                 + f" | {per_proxy[b].get('best_arm') or '—'} |")

    L.append("\n## Pivot — reg: val MAE (lower better)\n")
    L.append("| proxy | " + " | ".join(ARMS) + " | best arm |")
    L.append("|" + "---|" * (len(ARMS) + 2))
    for b in PROXIES:
        if fam[b] != "reg":
            continue
        L.append(f"| {b.replace('polaris/', '').replace('tdcommons/', '')} | "
                 + " | ".join(fmt(pivot[b][a]) for a in ARMS)
                 + f" | {per_proxy[b].get('best_arm') or '—'} |")

    L.append("\n## Test main metrics (reference; NOT the selection basis)\n")
    L.append("| proxy | main metric | " + " | ".join(ARMS) + " |")
    L.append("|" + "---|" * (len(ARMS) + 2))
    for b in PROXIES:
        cells = " | ".join(
            fmt(data[b][a]["main_value"]) if a in data[b]
            and data[b][a]["main_value"] is not None else "—" for a in ARMS)
        mm = next((data[b][a]["main_metric"] for a in ARMS if a in data[b]), "—")
        L.append(f"| {b.replace('tdcommons/', '').replace('polaris/', '')} "
                 f"| {mm} | {cells} |")

    L.append("\n## Mean rank per arm (rank 1 = best, averaged over proxies)\n")
    L.append("| arm | mean rank |\n|---|---|")
    def _mr(a):
        v = mean_rank.get(a)
        return v if v is not None else 99.0
    for a in sorted(ARMS, key=_mr):
        L.append(f"| {a} | {fmt(mean_rank[a])} |")

    L.append("\n## Head-to-heads (quality-signed val metric; ties = exact equality)\n")
    L.append("| comparison | W/T/L (proxy wins) | mean quality delta |")
    L.append("|---|---|---|")
    for name, hh in (("jointA (ego) vs minib (patch)", vsB),
                     ("jointA vs atom-only", vsAtom),
                     ("jointA vs sub-only", vsSub)):
        d = hh["mean_quality_delta"]
        L.append(f"| {name} | {hh['wins']}/{hh['ties']}/{hh['losses']} "
                 f"| {f'{d:+.4f}' if d is not None else '—'} |")

    if crashes:
        L.append("\n## Crashes / incomplete cells (no silent drops)\n")
        L.append("| proxy | arm | seed | status |\n|---|---|---|---|")
        for c in crashes:
            L.append(f"| {c['benchmark']} | {c['arm']} | {c['seed']} "
                     f"| {c['error'].replace('|', '/')} |")

    # verdict
    recipeB_wins = (mean_rank.get("minib") or 99) < (mean_rank.get("mini_jointA") or 99)
    singles_beat_joint = any(
        (mean_rank.get(a) or 99) < (mean_rank.get("mini_jointA") or 99)
        for a in ("mini_atomonly", "mini_subonly"))
    L.append("\n## Verdict\n")
    L.append(f"* **Recipe B (patch views) vs recipe A (ego, paper-faithful):** "
             f"mean rank minib {fmt(mean_rank.get('minib'))} vs mini_jointA "
             f"{fmt(mean_rank.get('mini_jointA'))}; proxy head-to-head "
             f"{vsB['wins']}/{vsB['ties']}/{vsB['losses']} (A wins/B wins), mean "
             f"quality delta {fmt(vsB['mean_quality_delta']) if vsB['mean_quality_delta'] is not None else '—'} "
             f"→ **{'RECIPE B BETTER' if recipeB_wins else 'RECIPE A (ego) better'}** at the mini budget.")
    L.append(f"* **Single objectives vs joint:** atom-only mean rank "
             f"{fmt(mean_rank.get('mini_atomonly'))}, sub-only "
             f"{fmt(mean_rank.get('mini_subonly'))}, joint "
             f"{fmt(mean_rank.get('mini_jointA'))} → "
             f"**{'a single objective beats joint' if singles_beat_joint else 'joint is at least as good as both single objectives'}** "
             f"(A-vs-atom {vsAtom['wins']}/{vsAtom['ties']}/{vsAtom['losses']}, "
             f"A-vs-sub {vsSub['wins']}/{vsSub['ties']}/{vsSub['losses']}).")
    L.append("* **Caveats:** seed 42 only, n=1 cell per arm×proxy, 20-epoch "
             "fast pass, val-only selection, mini budget — 20k steps on 100k "
             "mols (~50 epochs) is 34× under the full pretrain; ranking at the "
             "mini budget is a design-space probe, not a leaderboard claim. "
             "The full sweep keeps recipe-A joint encoder_step684000.pt "
             "(phase-D validated) — UNCHANGED per task spec.")
    out_md = ft / "mini_shootout_summary.md"
    out_md.write_text("\n".join(L))

    print(json.dumps({"cells_ok": n_ok, "crashes": len(crashes),
                      "mean_rank_per_arm": mean_rank,
                      "per_proxy_best": {b: per_proxy[b].get("best_arm")
                                         for b in PROXIES},
                      "jointA_vs_minib": vsB, "jointA_vs_atomonly": vsAtom,
                      "jointA_vs_subonly": vsSub,
                      "md": str(out_md)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
