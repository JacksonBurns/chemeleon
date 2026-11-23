#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GCTM proxy digest: cells.jsonl -> markdown table vs the frozen two-stage
configs, per-proxy win counts, shuffled controls, and the DECISION GATE
(>=4/8 proxies beaten at BOTH seeds by the best GCTM variant, controls
passing).

Writes output/gctm/table.md. Usage: python scripts/gctm_digest.py
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

from gctm_validate import (  # noqa: E402
    ALL_PROXIES, CELLS, CLS_PROXIES, TWOSTAGE_BASELINE, proxy_task,
)

VARIANTS = ("direct", "readout_binary", "readout_counts", "readout_all")


def load_cells():
    if not CELLS.exists():
        return []
    return [json.loads(l) for l in CELLS.read_text().splitlines() if l.strip()]


def main() -> int:
    rows = load_cells()
    by = defaultdict(dict)   # (proxy, seed) -> {mode: {variant: val}}
    for r in rows:
        by[(r["proxy"], r["seed"])].setdefault(r["mode"], {})[r["variant"]] = \
            (r["val"], r.get("n_features"), r.get("wall_s"))
    out = ["# GCTM dev-proxy validation (hpopt 80/20, seeds 42+117)",
           "",
           "Baselines = the FROZEN two-stage configs (dev val at the same",
           "seed, output/twostage/freeze_table.md) and the hpopt single-stage",
           "family best (BASELINE_VAL). Metric: val AUC (cls, higher=better)",
           "/ val MAE (reg, lower=better). Best GCTM variant per proxy bolded.",
           ""]
    wins = defaultdict(int)
    ctrl = {}
    gridinfo = {}
    for proxy in ALL_PROXIES:
        task = proxy_task(proxy)
        metric = "val_auc" if task == "classification" else "val_mae"
        better = (lambda a, b: a > b) if task == "classification" \
            else (lambda a, b: a < b)
        out.append(f"## `{proxy}` ({task}) — metric {metric}")
        out.append("")
        hdr = ("| seed | " + " | ".join(VARIANTS)
               + " | 2s base s42/s117 | hp base | verdict |")
        out.append(hdr)
        out.append("|" + "---|" * (len(VARIANTS) + 4))
        for seed in (42, 117):
            cells = by.get((proxy, seed), {})
            ev = cells.get("eval", {})
            vals = {}
            for v in VARIANTS:
                vals[v] = ev.get(v, (None,))[0]
            b2s = TWOSTAGE_BASELINE.get(proxy)
            base2s = (b2s[0] if seed == 42 else b2s[1]) if b2s else None
            hp = next((r.get("hp_base") for r in rows
                       if r["proxy"] == proxy and r["seed"] == seed), None)
            comp = base2s if base2s is not None else hp
            best_v = None
            for v in VARIANTS:
                if vals[v] is None:
                    continue
                if best_v is None or better(vals[v], vals[best_v]):
                    best_v = v
            verdict = "-"
            if best_v is not None and comp is not None:
                w = better(vals[best_v], comp)
                verdict = f"**WIN** ({best_v})" if w else f"loss ({best_v})"
                if w:
                    wins[seed] += 1
            row = [f"| {seed} "]
            for v in VARIANTS:
                x = vals[v]
                s = f"{x:.4f}" if x is not None else "-"
                if v == best_v and x is not None:
                    s = f"**{s}**"
                row.append(f"| {s} ")
            bstr = f"{base2s:.4f}" if base2s is not None else "-"
            row.append(f"| {bstr} | {hp if hp else '-'} | {verdict} |")
            out.append("".join(row))
            g = [r for r in rows if r["proxy"] == proxy and r["seed"] == seed
                 and r.get("grid_S")]
            if g:
                gridinfo[proxy] = g[0]["grid_S"]
        sh = by.get((proxy, 42), {}).get(
            "shuffled" if task == "regression" else "shuffled_stage2", {})
        if sh:
            ev = by[(proxy, 42)]["eval"]
            ctrl_name = ("shuffled-label" if task == "regression"
                         else "shuffled-stage2")
            worst = None
            for v in VARIANTS:
                if v in sh and v in ev:
                    worst = v
            s_val = sh.get(worst, (None,))[0]
            e_val = ev.get(worst, (None,))[0]
            p = better(e_val, s_val) if s_val is not None else False
            ctrl[proxy] = (worst, e_val, s_val, p)
            out.append("")
            out.append(f"- {ctrl_name} control (seed 42, variant "
                       f"`{worst}`): eval {e_val:.4f} vs control {s_val:.4f} "
                       f"-> **{'PASS' if p else 'FAIL'}**")
        out.append("")
    out.append("## Decision gate")
    out.append("")
    out.append("Controls: reg proxies = full shuffled-LABEL pipeline (train "
               "labels permuted before the ConvTM fit); cls proxies = "
               "shuffled-STAGE2 (readout sees permuted labels, ConvTM "
               "real). PASS = eval beats control on the same variant.")
    out.append("")
    out.append(f"Proxy wins vs the frozen 2s config: seed42 {wins[42]}/8, "
               f"seed117 {wins[117]}/8 (need >=4/8 at both, controls PASS).")
    out.append("")
    both = min(wins[42], wins[117])
    allctrl = all(c[3] for c in ctrl.values()) if ctrl else False
    gate = both >= 4 and allctrl
    out.append(f"**GATE: {'PASS' if gate else 'FAIL'}** "
               f"(paired min wins {both}/8, controls "
               f"{'all PASS' if allctrl else 'incomplete/FAIL'})")
    out.append("")
    out.append("Grid geometry (S, node cap): " + ", ".join(
        f"`{p}` S={s}" for p, s in gridinfo.items()))
    out.append("")
    out.append("## Fit costs (wall s, max per proxy incl. readout scoring)")
    out.append("")
    wall = defaultdict(float)
    for r in rows:
        if r["mode"] == "eval":
            wall[r["proxy"]] = max(wall[r["proxy"]], float(
                r.get("fit_wall_s") or r.get("wall_s") or 0))
    for p, w in sorted(wall.items(), key=lambda kv: -kv[1]):
        out.append(f"- `{p}`: {w:.0f}s")
    OUT = HERE / "output" / "gctm" / "table.md"
    OUT.write_text("\n".join(out))
    print("\n".join(out), flush=True)
    print(f"[digest] wrote {OUT}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
