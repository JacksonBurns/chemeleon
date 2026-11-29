# Copyright (c) 2026 Jackson Burns. MIT license.
"""Post-build sanity for the bio2d PCBA corpus (CPU, read-only).

1. 1000-row stratified sample: MONROE shard row -> canonical SMILES ->
   train.smiles/val.smiles line index -> labels_*.npy row must match the
   parquet label row (1.0/0.0/NaN) exactly.
2. STRICT assertions: train ∩ benchmark-test = 0 (canonical); val ∪ train
   covers every benchmark test mol that exists in PCBA (report coverage %).
3. Structural: labels shape == (len(smiles), 1089), dtype float32, values ⊆
   {1, 0, NaN}, canonical-smiles files sorted+unique.
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BIO2D = Path("/media/jackson/pciedisk/pcba/bio2d")
MONROE = Path("/media/jackson/pciedisk/pcba/monroe")
BENCH = BIO2D / "benchmarks"
WORK = BIO2D / "work"

ok = True


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        ok = False


def main() -> int:
    assay_cols = json.loads((BIO2D / "assay_ids.json").read_text())
    A = len(assay_cols)
    check(A == 1089, f"assay count == 1089 (got {A})")

    lines = {}
    for split in ("train", "val"):
        smi = (BIO2D / f"{split}.smiles").read_text().splitlines()
        lab = np.load(BIO2D / f"labels_{split}.npy", mmap_mode="r")
        check(lab.shape == (len(smi), A),
              f"{split}: labels shape {lab.shape} == (n={len(smi)}, A={A})")
        check(lab.dtype == np.float32, f"{split}: labels dtype float32")
        check(smi == sorted(smi), f"{split}: smiles sorted")
        check(len(set(smi)) == len(smi), f"{split}: smiles unique")
        check(all(l in (1.0, 0.0) or np.isnan(l)
                  for l in np.array(lab[:50]).ravel()),
              f"{split}: values in {{1,0,NaN}} (sampled first 50 rows)")
        idx = {s: i for i, s in enumerate(smi)}
        lines[split] = (smi, lab, idx)

    # ------------------------------------------------ 1000-row round-trip ---
    rng = np.random.RandomState(20261129)
    n_checked = 0
    for split in ("train", "val"):
        files = sorted(glob.glob(str(MONROE / split / "shards" / "pcba_shard_*.parquet")))
        # reservoir-ish: sample shards uniformly
        picked = rng.choice(len(files), size=min(len(files), 10), replace=False)
        smi, lab, idx = lines[split]
        for fi in picked:
            df = pd.read_parquet(files[fi], columns=["SMILES", *assay_cols])
            rows = rng.choice(len(df), size=min(100, len(df)), replace=False)
            for r in rows:
                s = str(df["SMILES"].iloc[r])
                # canonicalize single row
                from pcba_strict_exclude import canon_smiles
                kind, can, n = canon_smiles(s)
                if kind != "ok":
                    continue
                i = idx.get(can)
                if i is None:
                    continue  # deduped away (duplicate canonical) — fine
                got = np.asarray(lab[i])
                want = df[assay_cols].iloc[r].to_numpy(dtype=np.float32)
                assert np.array_equal(got, want, equal_nan=True), (
                    f"{split} row {can}: label mismatch")
                n_checked += 1
                if n_checked >= 1000:
                    break
            if n_checked >= 1000:
                break
        if n_checked >= 1000:
            break
    check(n_checked >= 1000, f"round-trip: {n_checked} rows parquet->canonical->label exact")

    # ------------------------------------------- strict-mode asserts -------
    test_can = set(l for l in (WORK / "benchmark_test_canonical.txt").read_text()
                   .splitlines() if l.strip())
    train_set = set(lines["train"][0])
    val_set = set(lines["val"][0])
    check(len(test_can & train_set) == 0,
          f"STRICT: train ∩ benchmark-test = 0 (got {len(test_can & train_set)})")
    in_pcba = test_can & (train_set | val_set)
    in_val = test_can & val_set
    cov = 100.0 * len(in_pcba) / max(len(test_can), 1)
    check(len(in_pcba & train_set) == 0,
          "STRICT: every test mol present in PCBA is NOT in train")
    print(f"INFO benchmark test canonical mols: {len(test_can):,}; "
          f"found in PCBA: {len(in_pcba):,} ({cov:.2f}%); in val: {len(in_val):,}",
          flush=True)
    check(in_pcba == in_val, "all benchmark test mols present in PCBA are in VAL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
