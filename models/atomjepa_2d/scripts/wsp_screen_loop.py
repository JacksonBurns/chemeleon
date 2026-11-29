#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""WSP phase II — iteration-1 screening loop (GPU serial, one fit at a time).

For each candidate: run the 3 cheapest core proxies (dili, herg, solu-1,
~40-80 s each). Prune if quality-signed WORSE than identity on all three;
otherwise run the remaining 4 (bbb, lipo, pkis2-ret-cls, CHEMBL1862_Ki) for
the full 7-proxy table. Every candidate gets a section="wsp" summary row.
Resumable: per-cell JSONs skip completed fits.

Run: /home/jackson/miniforge3/envs/chemeleon/bin/python scripts/wsp_screen_loop.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import scripts.wsp_search as ws  # noqa: E402

# slate (phase-I priors: E1 first, then E4/E3, E2 control); names match
# the materialized files in output/wsp/cand_<iter>_<name>.pt
SLATE = [
    (1, "e1wo64",   "cheap3"),
    (2, "e1wh64",   "cheap3"),
    (3, "e1wo16",   "cheap3"),
    (4, "e1wo256",  "cheap3"),
    (5, "e1both64", "cheap3"),
    (7, "e4b05",    "cheap3"),
    (8, "e4b10",    "cheap3"),
    (9, "e4b20",    "cheap3"),
    (10, "e3g05",   "cheap3"),
    (11, "e3g10",   "cheap3"),
    (12, "e3wo025", "cheap3"),
    (13, "e3wh05",  "cheap3"),
    (14, "e3g01",   "cheap3"),
    (6, "e2a2",     "all7"),      # control: one full eval, logged, no pruning
]

PROGRESS = ws.WSP / "screen_progress.jsonl"


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main() -> int:
    cal = json.loads((ws.WSP / "noise_calibration.json").read_text())
    ident = ws.read_eval(ws.EVALS / "cand_000_identity")
    n_evals = 7
    for it, name, mode in SLATE:
        dname = ws.cand_name(it, name)
        if not (ws.WSP / f"{dname}.pt").exists():
            log(f"{dname}: SKIP (no materialized ckpt)")
            continue
        vals = ws.read_eval(ws.EVALS / dname)
        have = {b: vals[b] for b in ws.CHEAP3 if b in vals}
        if len(have) < 3:
            log(f"{dname}: running cheap3 ...")
            vals = ws.run_eval(it, name, ws.CHEAP3)
            n_evals += len(ws.CHEAP3)
            have = {b: vals[b] for b in ws.CHEAP3 if b in vals}
        # quality-signed comparison on cheap3
        def better(b):
            m, v = vals[b]
            _, iv = ident[b]
            hb = cal[b]["higher_is_better"]
            return (v > iv) if hb else (v < iv)
        pruned = len(have) == 3 and not any(better(b) for b in ws.CHEAP3)
        if pruned:
            log(f"{dname}: PRUNED (worse than identity on all cheap3)")
            row = {"iter": it, "name": name, "status": "pruned",
                   "cheap3": {b: vals.get(b) for b in ws.CHEAP3},
                   "evals_total": n_evals}
            PROGRESS.open("a").write(json.dumps(row) + "\n")
            ws.build_report()
            continue
        if mode == "cheap3" and len([b for b in ws.ALL7 if b in vals]) < 7:
            rest = tuple(b for b in ws.ALL7 if b not in ws.CHEAP3)
            log(f"{dname}: cheap3 promising -> running rest4 ...")
            vals = ws.run_eval(it, name, rest)
            n_evals += len(rest)
        gv = ws.gate_verdict(cal, ident, vals)
        row = {"iter": it, "name": name, "status": "full",
               "vals": vals, "gate": {k: gv[k] for k in
                                      ("pass", "core_wins_gt_2noise",
                                       "core_regressions", "big_ok")},
               "evals_total": n_evals}
        PROGRESS.open("a").write(json.dumps(row) + "\n")
        log(f"{dname}: DONE wins={gv['core_wins_gt_2noise']} "
            f"regress={gv['core_regressions']} big_ok={gv['big_ok']} "
            f"evals_total={n_evals}")
        ws.build_report()
    log(f"slate complete; evals consumed ~{n_evals}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
