# Copyright (c) 2026 Jackson Burns. MIT license.
"""Task 1: dump the Uni-Mol official validation SMILES from valid.lmdb.

valid.lmdb (subdir=False) stores pickled dicts {atoms, coordinates, smi}.
The `smi` fields ARE the official 100k validation split.

Output: /media/jackson/pciedisk/unimol/unimol_valid_100k.smiles (plain text,
one raw SMILES per line, in LMDB key order).

Usage:
    conda run -n chemeleon --no-capture-output python scripts/extract_valid_lmdb.py
"""
from __future__ import annotations

import pickle
import sys
import time
from pathlib import Path

import lmdb

LMDB_PATH = "/media/jackson/pciedisk/unimol/valid.lmdb"
OUT_PATH = Path("/media/jackson/pciedisk/unimol/unimol_valid_100k.smiles")
LOG_PATH = Path(__file__).resolve().parent.parent / "output" / "extract_valid.log"


def main() -> int:
    t0 = time.time()
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    log = open(LOG_PATH, "a")

    def p(msg: str) -> None:
        line = f"[extract_valid {time.strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    env = lmdb.open(LMDB_PATH, subdir=False, readonly=True, lock=False,
                    readahead=False, meminit=False, max_readers=64)
    n_entries = env.stat()["entries"]
    p(f"lmdb entries: {n_entries}")

    smis: list[str] = []
    n_no_smi = 0
    with env.begin() as txn:
        for i, (key, val) in enumerate(txn.cursor()):
            try:
                rec = pickle.loads(val)
            except Exception as e:  # noqa: BLE001
                n_no_smi += 1
                p(f"pickle fail key={key!r}: {e}")
                continue
            smi = rec.get("smi")
            if smi is None:
                n_no_smi += 1
                continue
            if isinstance(smi, bytes):
                smi = smi.decode("utf-8")
            smis.append(str(smi).strip())
            if (i + 1) % 20000 == 0:
                p(f"iter {i+1}/{n_entries} ({time.time()-t0:.0f}s)")
    env.close()

    OUT_PATH.write_text("\n".join(smis) + "\n")
    p(f"WROTE {len(smis)} SMILES ({n_no_smi} records without smi) "
      f"in {time.time()-t0:.1f}s -> {OUT_PATH}")
    log.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
