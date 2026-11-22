#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Aggregate the FROZEN per-family config proxy validation (seeds 42+117,
cells in output/twostage/cells.jsonl mode=*_freeze) into a verdict table ->
output/twostage/freeze_table.md.

Two win criteria are reported per proxy:
  * vs the fixed hpopt family-best baseline (BASELINE_VAL, a seed-42
    reference number), and
  * vs the single-stage val of the SAME stage-1 fit at that seed (the paired
    apples-to-apples criterion: identical representation, head swapped —
    representation quality varies by seed, e.g. herg's single-stage val
    swings 0.7438@42 -> 0.6690@117).
The freeze rule uses the PAIRED criterion: cls must win >=2/3 cls proxies at
both seeds; polaris-reg must win lipo at both; moleculeace-reg must win
>=2/3 of 1862/4005/234 at both.

Control = shuffled-stage2 at seed 42 (PASS = eval beats control).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
from two_stage_validate import BASELINE_VAL, proxy_task  # noqa: E402

ROWS = [json.loads(l) for l in
        (HERE / "output" / "twostage" / "cells.jsonl").read_text().splitlines()
        if l.strip()]
FRZ = [r for r in ROWS if r.get("mode", "").endswith("_freeze")]

FAMS = {
    "cls": (["tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg"], 2),
    "polaris-reg": (["tdcommons/lipophilicity-astrazeneca"], 1),
    "moleculeace-reg": (["CHEMBL1862_Ki", "CHEMBL4005_Ki", "CHEMBL234_Ki"], 2),
}
SEEDS = (42, 117)


def cell(proxy, seed, mode, enc="full-binary"):
    for r in FRZ:
        if (r["proxy"] == proxy and r.get("seed") == seed
                and r["mode"] == mode and r["encoding"] == enc):
            return r["val"]
    return None


def ssfit(proxy, seed):
    for r in FRZ:
        if r["proxy"] == proxy and r.get("seed") == seed:
            return r.get("ss_val")
    return None


def main() -> int:
    L = ["# Frozen per-family two-stage configs — proxy validation",
         "",
         "Dev 80/20 internal split of TRAIN (hpopt protocol), seeds 42+117.",
         "`base` = single-stage family-best val from hpopt (BASELINE_VAL,",
         "seed-42 reference); `ss_fit` = single-stage val of the SAME stage-1",
         "fit at that seed (paired criterion, used for the freeze rule).",
         "`ctrl` = shuffled-stage2 at seed 42 (PASS = eval beats control).",
         "Runner: scripts/twostage_config_freeze.py; cells in",
         "output/twostage/cells.jsonl (mode *_freeze).", ""]
    L.append("| family | proxy | metric | s42 | s117 | base | ss_fit s42 | ss_fit s117 | ctrl s42 | wins@base 42/117 | wins@paired 42/117 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    all_ok = True
    for fam, (proxies, need) in FAMS.items():
        lower = proxy_task(proxies[0]) == "regression"
        met = "val_mae" if lower else "val_auc"
        wpar = {s: 0 for s in SEEDS}
        wbase = {s: 0 for s in SEEDS}
        for p in proxies:
            base = BASELINE_VAL[p]
            v = {s: cell(p, s, "eval_freeze") for s in SEEDS}
            ss = {s: ssfit(p, s) for s in SEEDS}
            c42 = cell(p, 42, "shuffled_stage2_freeze")
            wp = {s: ((v[s] < ss[s]) if lower else (v[s] > ss[s]))
                  for s in SEEDS}
            wb = {s: ((v[s] < base) if lower else (v[s] > base))
                  for s in SEEDS}
            for s in SEEDS:
                wpar[s] += int(wp[s])
                wbase[s] += int(wb[s])
            cp = (c42 > v[42]) if lower else (c42 < v[42])
            L.append(f"| {fam} | `{p}` | {met} | {v[42]:.4f} | {v[117]:.4f} | "
                     f"{base:.4f} | {ss[42]:.4f} | {ss[117]:.4f} | "
                     f"{c42:.4f} ({'PASS' if cp else 'FAIL'}) | "
                     f"{int(wb[42])}/{int(wb[117])} | {int(wp[42])}/{int(wp[117])} |")
            if fam == "moleculeace-reg":
                cta = cell(p, 42, "eval_freeze", "counts-thermometer")
                ctb = cell(p, 117, "eval_freeze", "counts-thermometer")
                wa = (cta < ss[42]) if lower else (cta > ss[42])
                wbb = (ctb < ss[117]) if lower else (ctb > ss[117])
                L.append(f"| (alt counts-thermo) | `{p}` | {met} | {cta:.4f} | {ctb:.4f} | "
                         f"{base:.4f} | {ss[42]:.4f} | {ss[117]:.4f} | - | "
                         f"- | {int(wa)}/{int(wbb)} |")
        ok = all(wpar[s] >= need for s in SEEDS)
        all_ok &= ok
        L.append(f"\n**{fam}: PAIRED wins {wpar[42]}/{len(proxies)} @s42, "
                 f"{wpar[117]}/{len(proxies)} @s117 (need >= {need} at both): "
                 f"{'PASS' if ok else 'FAIL'}** — vs fixed hpopt base: "
                 f"{wbase[42]}/{len(proxies)} @s42, {wbase[117]}/{len(proxies)} @s117")
        L.append("")
    npass = ntot = 0
    for fam, (proxies, _n) in FAMS.items():
        lower = proxy_task(proxies[0]) == "regression"
        for p in proxies:
            v, c = cell(p, 42, "eval_freeze"), cell(p, 42, "shuffled_stage2_freeze")
            if v is None or c is None:
                continue
            ntot += 1
            npass += int((c > v) if lower else (c < v))
    L.append(f"Shuffled-stage2 control PASS on {npass}/{ntot} proxies "
             "(the stage-2 readout reads real label structure).")
    L.append("")
    L.append(f"**Overall freeze verdict (paired rule): {'PASS' if all_ok else 'FAIL'}**")
    md = "\n".join(L) + "\n"
    out = HERE / "output" / "twostage" / "freeze_table.md"
    out.write_text(md)
    print(md)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
