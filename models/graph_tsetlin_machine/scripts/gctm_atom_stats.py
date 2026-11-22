#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GCTM design probe: per-proxy atom/bond counts (heavy-atom + all-atom) and
feature-vocab sizes, to set the grid width (node cap) and feature-row count.

Writes output/gctm/atom_stats.json + prints a table.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

from rdkit import Chem  # noqa: E402

from hpopt import load_proxy  # noqa: E402

PROXIES = [
    "tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg",
    "tdcommons/lipophilicity-astrazeneca", "polaris/adme-fang-solu-1",
    "CHEMBL1862_Ki", "CHEMBL4005_Ki", "CHEMBL234_Ki",
    "tdcommons/ames", "tdcommons/ld50-zhu",
]

Z_HEAVY = set(range(6, 110))  # C.. (non H/He/Li/Na...)


def main() -> None:
    out = {}
    for p in PROXIES:
        try:
            fam, task, smiles, y = load_proxy(p)
        except Exception as e:  # noqa: BLE001
            print(f"[stats] SKIP {p}: {type(e).__name__}: {e}", flush=True)
            continue
        nat, nheavy, nbond, ntypes = [], [], [], Counter()
        for s in smiles:
            m = Chem.MolFromSmiles(str(s))
            if m is None:
                continue
            nat.append(m.GetNumAtoms())
            nheavy.append(sum(1 for a in m.GetAtoms()
                              if a.GetAtomicNum() in Z_HEAVY))
            nbond.append(m.GetNumBonds())
            for a in m.GetAtoms():
                ntypes[a.GetSymbol()] += 1
        row = dict(
            n=len(nat), family=fam, task=task,
            atoms_mean=float(np.mean(nat)), atoms_p50=float(np.percentile(nat, 50)),
            atoms_p90=float(np.percentile(nat, 90)),
            atoms_p99=float(np.percentile(nat, 99)), atoms_max=int(np.max(nat)),
            heavy_mean=float(np.mean(nheavy)), heavy_p90=float(np.percentile(nheavy, 90)),
            heavy_max=int(np.max(nheavy)),
            bonds_max=int(np.max(nbond)),
            n_z_types=len(ntypes), top_z=ntypes.most_common(12),
        )
        out[p] = row
        print(f"[stats] {p}: " + json.dumps(row), flush=True)
    Path("output/gctm").mkdir(parents=True, exist_ok=True)
    with open("output/gctm/atom_stats.json", "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
