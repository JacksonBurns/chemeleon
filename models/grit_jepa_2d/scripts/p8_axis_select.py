#!/usr/bin/env python3
# Copyright (c) 2026 Jackson Burns. MIT license.
"""P4 checkpoint-axis selection: pick the GRIT pretrain ckpt with the best
mean proxy rank across the ckpt_axis grid. Stdlib-only (runs on the Estes
system python3).

Usage: p8_axis_select.py <axis_root>
Reads <axis_root>/ckpt_step<N>/per_seed/*.json (rows {benchmark, seed,
metrics{val_auroc|val_mae}}). cls proxies -> higher AUROC better; reg
proxies -> lower MAE better. Prints '<best_step>\\t<table>' where the
table is one line per ckpt: step, avg rank, per-proxy values.
"""
import json
import sys
from pathlib import Path

# axis proxies (run_ckpt_axis_g.sh header)
CLS = {"tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg"}
REG = {"tdcommons/lipophilicity-astrazeneca", "polaris/adme-fang-solu-1"}


def read_cells(d: Path):
    """-> {benchmark: best metric} over per_seed JSONs."""
    out = {}
    ps = d / "per_seed"
    files = sorted(ps.glob("*.json")) if ps.is_dir() else []
    for p in files:
        try:
            rows = json.loads(p.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(rows, dict):
            rows = [rows]
        for r in rows:
            b = r.get("benchmark", r.get("name", ""))
            m = r.get("metrics", r)
            if b in CLS and isinstance(m.get("val_auroc"), (int, float)):
                v = float(m["val_auroc"])
                out[b] = max(out.get(b, -1e9), v)
            elif b in REG and isinstance(m.get("val_mae"), (int, float)):
                v = float(m["val_mae"])
                out[b] = min(out.get(b, 1e9), v)
    return out


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    cands = []
    for d in sorted(root.glob("ckpt_step*")):
        cells = read_cells(d)
        if len(cells) >= 4:  # require most proxies present
            cands.append((d.name.replace("ckpt_step", ""), cells))
    if not cands:
        print("0\tNO_COMPLETE_AXIS_DIRS", file=sys.stderr)
        return 1
    benches = sorted({b for _, c in cands for b in c})
    # rank per proxy across ckpts (1 = best)
    ranks = {step: [] for step, _ in cands}
    for b in benches:
        vals = {s: c.get(b) for s, c in cands}
        present = [(s, v) for s, v in vals.items() if v is not None]
        key = (lambda x: -x[1]) if b in CLS else (lambda x: x[1])
        present.sort(key=key)
        for i, (s, _) in enumerate(present):
            ranks[s].append(i + 1)
    table = []
    for step, cells in cands:
        r = ranks[step]
        avg = sum(r) / len(r) if r else 99
        table.append((avg, step, cells))
    table.sort()
    best_avg, best_step, best_cells = table[0]
    body = "\n".join(
        f"{avg:.2f}\tstep{step}\t" +
        "\t".join(f"{b}={v}" for b, v in sorted(cells.items()))
        for avg, step, cells in table)
    print(f"{best_step}")
    print(body, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
