#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GCTM CPU timing table: cells.jsonl fit_wall_s per proxy vs the
configured (n, S, clauses, filter, banks, epochs) — honest timing report
for the task spec's 'report the timing table' requirement."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "scripts"))
from gctm_validate import ALL_PROXIES, cfg_for, proxy_task  # noqa: E402

CELLS = HERE / "output" / "gctm" / "cells.jsonl"


def main() -> int:
    rows = [json.loads(l) for l in CELLS.read_text().splitlines() if l.strip()] \
        if CELLS.exists() else []
    fits = {}
    for r in rows:
        if r["mode"] == "eval":
            key = (r["proxy"], r["seed"])
            fits[key] = r.get("fit_wall_s", r.get("wall_s"))
    print("| proxy | task | n_train | cap W | S | clauses | filter | banks | epochs | est min | fit s (s42) | fit s (s117) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    from gctm import _PROBE_K, GridEncoder
    from gctm_validate import load_split
    for p in ALL_PROXIES:
        t = proxy_task(p)
        cfg = cfg_for(p, t)
        nb = max(1, cfg.get("n_thresholds") or 1)
        _t, tr_s, tr_y, va_s, va_y = load_split(p)
        enc = GridEncoder(max_nodes=cfg["max_nodes"], n_banks=nb,
                          gnode=cfg["gnode"], n_clauses=cfg["n_clauses"],
                          epochs=cfg["epochs"],
                          fit_budget_s=cfg["fit_budget_s"]).fit(list(tr_s))
        est = (_PROBE_K * len(tr_s) * enc.S ** 3
               * max(1.0, cfg["n_clauses"] / 500.0) * cfg["epochs"] * nb) / 60
        w42 = fits.get((p, 42))
        w117 = fits.get((p, 117))
        print(f"| `{p}` | {t[:3]} | {len(tr_s)} | {enc.cap} | {enc.S} | "
              f"{cfg['n_clauses']} | {cfg['patch_dim'][0]}x{cfg['patch_dim'][1]} | "
              f"{nb} | {cfg['epochs']} | {est:.1f} | "
              f"{w42 if w42 is None else round(w42)} | "
              f"{w117 if w117 is None else round(w117)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
