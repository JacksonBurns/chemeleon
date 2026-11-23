# Copyright (c) 2026 Jackson Burns. MIT license.
"""Task 3: RIGR featurization gate on a random 10k sample of train_canonical.smiles.

Gate (must ALL pass, else STOP — no silent fallback):
  * success rate              >= 99.5%
  * V dim (atom features)     == 52
  * E dim (bond features)     == 2
  * throughput                >= 2000 mol/s/core  (single process, batch=256)

On failure, per-molecule exception classes (element/valence/bond modes) are
written to audit.json under "rigr_failures".

Usage:
    conda run -n chemeleon --no-capture-output python scripts/rigr_audit.py [--sample 10000]

Progress: models/atomjepa_2d/output/rigr_audit.log (flushed).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

TRAIN = Path("/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles")
AUDIT = Path("/media/jackson/pciedisk/unimol/unimol_2d/audit.json")
LOG_PATH = Path(__file__).resolve().parent.parent / "output" / "rigr_audit.log"
RESULT_PATH = Path(__file__).resolve().parent.parent / "output" / "rigr_gate_result.json"

BATCH = 256


def log(msg: str, fh=None) -> None:
    line = f"[rigr {time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if fh:
        fh.write(line + "\n")
        fh.flush()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=20261122)
    ap.add_argument("--reps", type=int, default=3, help="throughput repetitions")
    args = ap.parse_args()

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    fh = open(LOG_PATH, "a")
    log(f"=== rigr_audit sample={args.sample} batch={BATCH} reps={args.reps} ===", fh)

    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    from chemprop import featurizers as F

    # reservoir sample of train file
    rng = random.Random(args.seed)
    sample: list[str] = []
    n_seen = 0
    with open(TRAIN) as f:
        for line in f:
            n_seen += 1
            if len(sample) < args.sample:
                sample.append(line.rstrip("\n"))
            else:
                j = rng.randrange(n_seen)
                if j < args.sample:
                    sample[j] = line.rstrip("\n")
    log(f"reservoir sample: {len(sample)} of {n_seen:,} train lines", fh)

    feat = F.CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")
    log(f"featurizer: atom_fdim={feat.atom_fdim} bond_fdim={feat.bond_fdim}", fh)

    # --- correctness pass: batch=256, record per-batch success --------------
    ok_batches = 0
    fail_batches = 0
    ok_mols = 0
    Vd = set()
    Ed = set()
    Gs = []
    Ns = []
    failures: list[tuple[str, str]] = []  # (smiles, repr)
    for i in range(0, len(sample), BATCH):
        batch = sample[i:i + BATCH]
        try:
            bg = feat(batch)
            Vd.add(tuple(bg.V.shape))
            Ed.add(tuple(bg.E.shape))
            Gs.append(int(bg.batch.max().item()) + 1)
            Ns.append(int(bg.V.shape[0]))
            ok_batches += 1
            ok_mols += len(batch)
        except Exception as e:  # noqa: BLE001
            fail_batches += 1
            failures.append((f"BATCH@{i}", repr(e)))
            # isolate per-molecule (slow path, only on failure)
            for smi in batch:
                try:
                    feat([smi])
                except Exception as e2:  # noqa: BLE001
                    failures.append((smi, repr(e2)))
        if (i // BATCH) % 10 == 0:
            log(f"  batch {i//BATCH}/{(len(sample)+BATCH-1)//BATCH} "
                f"ok={ok_batches} fail={fail_batches}", fh)

    success_frac = ok_mols / max(1, len(sample))
    log(f"batches ok={ok_batches} fail={fail_batches}; "
        f"mols ok frac={success_frac:.4%} ({ok_mols}/{len(sample)})", fh)

    # --- per-molecule failure classification (for the audit report) ---------
    fails_on_mol = 0
    mol_checked = 0
    exc_types: Counter[str] = Counter()
    if failures:
        # count molecules that fail individually across sample
        for smi in sample[:2000]:
            mol_checked += 1
            try:
                feat([smi])
            except Exception as e:  # noqa: BLE001
                fails_on_mol += 1
                exc_types[type(e).__name__ + ": " + str(e)[:120]] += 1

    # --- throughput ----------------------------------------------------------
    best_rate = 0.0
    for rep in range(args.reps):
        t0 = time.time()
        nb = 0
        for i in range(0, len(sample), BATCH):
            b = sample[i:i + BATCH]
            try:
                feat(b)
            except Exception:  # noqa: BLE001
                pass
            nb += 1
            if nb % 10 == 0:
                el = time.time() - t0
                log(f"  thruput rep {rep}: {nb*BATCH} mols in {el:.1f}s "
                    f"= {nb*BATCH/el:.0f} mol/s", fh)
        el = time.time() - t0
        rate = len(sample) / el
        best_rate = max(best_rate, rate)
        log(f"rep {rep}: {len(sample)} mols / {el:.2f}s = {rate:.0f} mol/s (1 core)", fh)

    v_dim = Vd and max(s[1] for s in Vd)
    e_dim = Ed and max(s[1] for s in Ed)
    n_core = 1  # single-process measurement == mol/s/core
    result = {
        "sample_n": len(sample),
        "batches_ok": ok_batches,
        "batches_fail": fail_batches,
        "success_frac": round(success_frac, 6),
        "V_shape_dims_seen": sorted(Vd),
        "E_shape_dims_seen": sorted(Ed),
        "d_v": v_dim,
        "d_e": e_dim,
        "mol_per_s_per_core": round(best_rate, 1),
        "reps": args.reps,
        "per_mol_failures_in_2000": fails_on_mol,
        "per_mol_exc_types": dict(exc_types.most_common(20)),
        "gate": {
            "success_ge_99.5pct": success_frac >= 0.995,
            "d_v_eq_52": v_dim == 52,
            "d_e_eq_2": e_dim == 2,
            "throughput_ge_2000_per_core": best_rate / n_core >= 2000,
        },
    }
    result["gate"]["ALL"] = all(result["gate"].values())
    log(f"RESULT {json.dumps(result)}", fh)
    fh.close()

    # write to audit.json
    if AUDIT.exists():
        audit = json.loads(AUDIT.read_text())
    else:
        audit = {}
    audit["rigr_gate"] = result
    audit["rigr_sample_seed"] = args.seed
    if not result["gate"]["ALL"]:
        audit["rigr_failures"] = {
            "batch_failures": failures[:50],
            "per_mol_exc_types": dict(exc_types.most_common(50)),
            "elements_in_failing": sorted({
                el for smi, _ in failures[:200] if smi != "BATCH"
                for el in [a.GetSymbol() for a in (Chem.MolFromSmiles(smi).GetAtoms()
                         if Chem.MolFromSmiles(smi) else [])]
            }),
        }
    AUDIT.write_text(json.dumps(audit, indent=2))
    RESULT_PATH.write_text(json.dumps(result, indent=2))

    return 0 if result["gate"]["ALL"] else 1


if __name__ == "__main__":
    sys.exit(main())
