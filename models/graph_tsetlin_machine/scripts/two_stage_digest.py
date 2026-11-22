#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Aggregate output/twostage/cells.jsonl -> the proxy comparison tables.

Prints, per proxy:
  * single-stage baseline (hpopt_best_large family best val,
    BASELINE_VAL) and the live single-stage val of each stage-1 config;
  * the best two-stage cell per (head) and overall;
  * the shuffled-stage2 control of the winner;
  * win/loss verdict vs the baseline (AUC: higher better; MAE: lower).

Writes markdown to output/twostage/table.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))

from two_stage_validate import (BASELINE_VAL, FAMILY_BEST,  # noqa: E402
                                proxy_task)


def load():
    p = HERE / "output" / "twostage" / "cells.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def fmt(v):
    return "  --  " if v is None else f"{v:.4f}"


def main():
    rows = load()
    lines = ["# Two-stage GraphTM dev-proxy validation (hpopt 80/20 protocol)", ""]
    wins = 0
    n_proxy = 0
    for proxy in FAMILY_BEST:
        task = proxy_task(proxy)
        lower = task == "regression"
        metric = "val_mae" if lower else "val_auc"
        base = BASELINE_VAL[proxy]
        prows = [r for r in rows if r.get("proxy") == proxy and "error" not in r]
        ss = {(r["stage1"]["depth"], "gnode" in r["stage1"]["features"]):
              r["val"] for r in prows if r["head"] == "single-stage"}
        twos = [r for r in prows if r["head"] != "single-stage"
                and r["mode"] == "eval"]
        ctrl = [r for r in prows if r["mode"] == "shuffled_stage2"]
        if not twos:
            lines.append(f"## {proxy} ({task}) — no cells yet\n")
            continue
        best = min(twos, key=lambda r: r["val"]) if lower \
            else max(twos, key=lambda r: r["val"])
        n_proxy += 1
        beat = (best["val"] < base) if lower else (best["val"] > base)
        wins += int(beat)
        lines.append(f"## {proxy} ({task}) — baseline {metric} {fmt(base)}")
        lines.append("")
        lines.append(f"- stage-1 single-stage val: " + ", ".join(
            f"d{d}/g{int(g)}={fmt(v)}" for (d, g), v in sorted(ss.items())))
        lines.append(f"- **best two-stage: {best['head']}/"
                     f"{best['encoding']}/{best['head_features']} "
                     f"d{best['stage1']['depth']}"
                     f"/g{int('gnode' in best['stage1']['features'])} "
                     f"-> {fmt(best['val'])}  ({'WIN' if beat else 'LOSS'} "
                     f"vs {fmt(base)})  feats={best.get('n_features')} "
                     f"wall={best.get('wall_s')}s")
        for head in ("tm2", "ridge", "logistic"):
            hc = [r for r in twos if r["head"] == head]
            if not hc:
                continue
            hb = min(hc, key=lambda r: r["val"]) if lower \
                else max(hc, key=lambda r: r["val"])
            lines.append(f"  - best {head}: {hb['encoding']}/"
                         f"{hb['head_features']} d{hb['stage1']['depth']}"
                         f"/g{int('gnode' in hb['stage1']['features'])} "
                         f"= {fmt(hb['val'])}")
        for c in ctrl:
            dv = (c["val"] - best["val"]) if lower else (best["val"] - c["val"])
            lines.append(f"  - SHUFFLED-STAGE2 control ({c['head']}/"
                         f"{c['encoding']}/{c['head_features']}): "
                         f"{fmt(c['val'])} — margin over control: "
                         f"{dv:+.4f} ({'PASS' if dv > 0 else 'FAIL'})")
        lines.append("")
    lines.append(f"**Win count: {wins}/{n_proxy} proxies beat the single-stage "
                 f"family-best baseline.**")
    md = "\n".join(lines)
    out = HERE / "output" / "twostage" / "table.md"
    out.write_text(md + "\n")
    print(md)


if __name__ == "__main__":
    main()
