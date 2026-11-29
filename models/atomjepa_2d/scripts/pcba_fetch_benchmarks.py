#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Fetch the 58 canonical benchmark TEST SMILES (28 Polaris + 30 MoleculeACE).

STRICT-MODE GATE: every benchmark must load. If any Polaris benchmark fails to
fetch (network/auth), this exits non-zero with the full failure list — the
corpus build must not proceed on a partial benchmark set.

Polaris: public hub fetch, client-side test-split access ONLY (the pattern in
models/atomjepa_2d/evaluate.py / train_finetune.py:76-90: po.load_benchmark +
get_train_test_split, smiles from benchmark.input_cols[0] of the TEST split).
No `polaris login` — public benchmarks are anonymous-readable.

MoleculeACE: the local canonical CSVs pinned at the repo-wide commit
(train_finetune.py MACE_URL/MACE_CACHE, cache at ~/chemeleon-working/data/
moleculeace/), test rows = split == "test" (train_finetune.py:103-104).

Writes one CSV per benchmark (<id>__test.csv: smiles,benchmark) +
benchmarks.json summary {benchmark: {n_test_rows, n_unique, source}} and
test_smiles_union.txt (raw smiles, one per line, deduped). Idempotent: a
benchmark whose CSV exists is re-read from disk, not re-fetched.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]          # ~/chemeleon-working
MODELS_DIR = REPO / "models" / "atomjepa_2d"


def _load_canonical_lists():
    """Read POLARIS_BENCHMARKS / MOLECULEACE_BENCHMARKS out of evaluate.py by AST.

    Importing evaluate.py would drag in chemprop/torch (the fine-tune stack);
    the data-prep env is CPU-only (pcba-prep) and must stay dependency-light.
    AST-extraction keeps the lists canonical: they cannot drift from
    evaluate.py without this script failing loudly.
    """
    import ast
    src = (MODELS_DIR / "evaluate.py").read_text()
    out = {}
    for node in ast.walk(ast.parse(src)):
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in ("POLARIS_BENCHMARKS", "MOLECULEACE_BENCHMARKS")):
            out[node.targets[0].id] = tuple(ast.literal_eval(node.value))
    assert len(out.get("POLARIS_BENCHMARKS", ())) == 28, out
    assert len(out.get("MOLECULEACE_BENCHMARKS", ())) == 30, out
    return out


ev = _load_canonical_lists()


def fetch_polaris(out_dir: Path, names: list[str]) -> dict:
    import logging
    logging.getLogger("polaris").setLevel(logging.ERROR)
    import polaris as po

    results, fails = {}, []
    for name in names:
        slug = out_dir / f"{name.replace('/', '_')}__test.csv"
        rows = None
        if slug.exists():
            import pandas as pd
            rows = pd.read_csv(slug)["smiles"].astype(str).tolist()
            results[name] = {"n_test_rows": len(rows), "n_unique": len(set(rows)),
                             "source": "cache"}
            print(f"CACHED {name}: {len(rows)} test rows", flush=True)
            continue
        last = None
        for attempt in range(3):
            try:
                import pandas as pd
                b = po.load_benchmark(name)
                smiles_col = list(b.input_cols)[0]
                _, test = b.get_train_test_split()
                df = test.as_dataframe()
                smi = [str(s) for s in df[smiles_col]]
                assert len(smi) > 0, "empty test split"
                out_dir.mkdir(parents=True, exist_ok=True)
                pd.DataFrame({"smiles": smi, "benchmark": name}).to_csv(slug, index=False)
                results[name] = {"n_test_rows": len(smi), "n_unique": len(set(smi)),
                                 "source": "hub", "smiles_col": smiles_col}
                print(f"OK     {name}: {len(smi)} test rows", flush=True)
                last = None
                break
            except Exception as e:                       # retry w/ backoff
                last = e
                import time
                time.sleep(5 * 2 ** attempt)
        if last is not None:
            fails.append(f"{name}: {type(last).__name__}: {last}")
            print(f"FAIL   {name}: {type(last).__name__}: {last}", flush=True)
    return results, fails


def fetch_mace(out_dir: Path, names: list[str]) -> dict:
    import pandas as pd
    mace_dir = MODELS_DIR.parent.parent / "data" / "moleculeace"   # canonical local cache
    results, fails = {}, []
    for name in names:
        for src in (mace_dir / f"{name}.csv",):
            if not src.exists():
                fails.append(f"{name}: local CSV missing ({src})")
                print(f"FAIL   {name}: no local CSV", flush=True)
                break
            df = pd.read_csv(src)
            te = df[df["split"] == "test"]
            smi = [str(s) for s in te["smiles"]]
            assert len(smi) > 0, "empty test split"
            out_dir.mkdir(parents=True, exist_ok=True)
            pd.DataFrame({"smiles": smi, "benchmark": name}).to_csv(
                out_dir / f"{name}__test.csv", index=False)
            results[name] = {"n_test_rows": len(smi), "n_unique": len(set(smi)),
                             "source": "local_csv"}
            print(f"OK     {name}: {len(smi)} test rows", flush=True)
            break
    return results, fails


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", default="/media/jackson/pciedisk/pcba/bio2d/benchmarks")
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    pol, pol_fails = fetch_polaris(out_dir, list(ev["POLARIS_BENCHMARKS"]))
    mace, mace_fails = fetch_mace(out_dir, list(ev["MOLECULEACE_BENCHMARKS"]))

    summary = {"n_polaris_ok": len(pol), "n_polaris_total": len(ev["POLARIS_BENCHMARKS"]),
               "n_mace_ok": len(mace), "n_mace_total": len(ev["MOLECULEACE_BENCHMARKS"]),
               "polaris_failures": pol_fails, "moleculeace_failures": mace_fails,
               "results": {**pol, **mace}}
    (out_dir / "benchmarks.json").write_text(json.dumps(summary, indent=2))

    # union of raw test smiles across all 58
    union: set[str] = set()
    import csv
    for f in sorted(out_dir.glob("*__test.csv")):
        with open(f) as fh:
            r = csv.DictReader(fh)
            for row in r:
                union.add(row["smiles"])
    (out_dir / "test_smiles_union.txt").write_text("\n".join(sorted(union)) + "\n")

    print(f"\nunion of raw test SMILES: {len(union):,}", flush=True)
    if pol_fails or mace_fails:
        print(f"STRICT GATE FAIL — {len(pol_fails) + len(mace_fails)} benchmark(s) "
              f"did not load:", flush=True)
        for m in pol_fails + mace_fails:
            print("  " + m, flush=True)
        return 1
    print(f"ALL {len(pol) + len(mace)} benchmarks fetched (polaris {len(pol)}/28, "
          f"mace {len(mace)}/30)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
