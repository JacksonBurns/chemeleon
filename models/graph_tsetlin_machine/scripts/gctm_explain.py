#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GCTM interpretability spot-check: fit the dili (or --proxy) ConvTM on the
cached dev grids and dump the top clause motifs (human-readable literals)
+ one firing window rendered as an adjacency snippet.

Usage: python scripts/gctm_explain.py [--proxy tdcommons/dili] [--seed 42]
Writes output/gctm/explain_<proxy>_s<seed>.md
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

from gctm_validate import (  # noqa: E402
    cfg_for, load_split, proxy_task, ensure_grids, firing_path,
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy", default="tdcommons/dili")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=5)
    a = ap.parse_args()
    task = proxy_task(a.proxy)
    cfg = cfg_for(a.proxy, task)
    _t, tr_s, tr_y, va_s, va_y = load_split(a.proxy)
    X_tr, y_tr, X_va, y_va, est = ensure_grids(a.proxy, tr_s, tr_y, va_s,
                                               va_y, cfg)
    from gctm import GCTM, clause_fire_windows
    kw = dict(n_clauses=cfg["n_clauses"], T=cfg["T"], s=cfg["s"],
              epochs=cfg["epochs"],
              max_included_literals=cfg["max_included_literals"],
              patch_dim=cfg["patch_dim"], max_nodes=cfg["max_nodes"],
              gnode=cfg["gnode"], fit_budget_s=cfg["fit_budget_s"],
              head="direct", seed=a.seed, task=task, verbose=True,
              shuffle_labels=False)
    if task == "regression":
        kw["n_thresholds"] = cfg["n_thresholds"]
    g = GCTM(**kw)
    t0 = time.time()
    g.fit_grids(X_tr, y_tr, est)
    print(f"[explain] fit {time.time() - t0:.0f}s", flush=True)

    lines = [f"# GCTM clause motifs — `{a.proxy}` seed {a.seed}", "",
             f"Grid S={g.encoder.S}, cap W={g.encoder.cap}, "
             f"clauses={cfg['n_clauses']}, filter={cfg['patch_dim']}, "
             f"banks={len(g.models)}", "",
             "Literal grammar (window-relative): a 2x2 filter window slides "
             "over the S x S grid; 'bond motif (+py,+px)' = the adjacency "
             "cell (anchor+py, anchor+px) is a bond; 'feature <F> of node "
             "(+py,+px)' = node-feature row F on that grid cell; 'NOT ...' = "
             "the negated literal. Clause parity: POS clauses ADD their "
             "weight to the class vote, NEG subtract. Coord literals "
             "(anchor row>/col>) localize the motif on the grid.", ""]
    for bank in range(len(g.models)):
        for cls in (1, 0):
            top = g.explain(n=a.n, cls=cls, bank=bank)
            lines.append(f"## bank {bank} class {cls} — top {a.n} clauses")
            lines.append("")
            for w, sign, lits in top:
                lines.append(f"- **w={w} {sign}**: " + " AND ".join(lits))
            lines.append("")
    # firing-window spot check: top clause of class 1, first graph it fires
    w1 = np.asarray(g.models[0].get_state()[1][0])
    ci = int(np.argmax(w1))
    fw = clause_fire_windows(g, X_tr[:64], clause=ci, cls=1, bank=0)
    hits = np.nonzero(fw.any(axis=1))[0]
    lines.append(f"## spot check: clause {ci} (w={int(w1[ci])}) windows")
    lines.append("")
    if len(hits):
        i = int(hits[0])
        wi = int(np.argmax(fw[i]))
        ph = g.patch_dim[0]
        S = g.encoder.S
        y0, x0 = divmod(wi, S - ph + 1)
        grid = X_tr[i]
        lines.append(f"- fires on graph #{i} `{tr_s[i]}` at window "
                     f"(row {y0}, col {x0}):")
        lines.append("```")
        for r in range(y0, y0 + ph):
            lines.append(" ".join(str(int(grid[r, c]))
                                  for c in range(x0, x0 + ph)))
        lines.append("```")
    out = Path("output/gctm") / f"explain_{a.proxy.replace('/', '_')}_s{a.seed}.md"
    out.write_text("\n".join(lines))
    print("\n".join(lines), flush=True)
    print(f"[explain] wrote {out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
