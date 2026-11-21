# Copyright (c) 2026 Jackson Burns. MIT license.
"""Validation pilots for graph_tm_single (GPU).

Runs:
  1. NoisyXOR toy graph classification (accuracy must be high);
  2. toy graph regression (MolWt on generated CHNO chains; bins head must
     beat a mean predictor).
Every run is recorded in the result ledger (source="dev"). Incremental
output: prints with flush as it goes (buffered-stdout pitfall).

Run: conda run -n graph-tm python scripts/validate_graph_tm_single.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
from rdkit import Chem
from rdkit.Chem import Descriptors

import molecule_graph as mg
import result_ledger
from graph_tm_single import GraphTM

PARAM_KEYS = ("clauses", "T", "s", "depth", "epochs", "hypervector_size",
              "hypervector_bits", "one_hot", "message_size", "message_bits",
              "max_included_literals", "task")


def _params(tm) -> dict:
    return {
        "clauses": tm.number_of_clauses, "T": tm.T, "s": tm.s[0],
        "depth": tm.depth, "epochs": tm.epochs,
        "hypervector_size": tm.hypervector_size,
        "hypervector_bits": tm.hypervector_bits, "one_hot": tm.one_hot,
        "message_size": tm.message_size, "message_bits": tm.message_bits,
        "max_included_literals": tm.max_included_literals, "task": tm.task,
        "reg_mode": tm.reg_mode,
    }


def make_xor(n, noise, rng):
    smi, y = [], []
    for _ in range(n):
        x1 = "C" if rng.random() < 0.5 else "N"
        x2 = "C" if rng.random() < 0.5 else "N"
        s = x1 + x2
        if Chem.MolFromSmiles(s) is None:
            continue
        smi.append(s)
        lab = 0 if x1 == x2 else 1
        if rng.random() < noise:
            lab = 1 - lab
        y.append(lab)
    return np.array(smi), np.array(y)


def toy_classification():
    print("== toy NoisyXOR classification ==", flush=True)
    rng = np.random.default_rng(1)
    tr_s, ytr = make_xor(500, 0.01, rng)
    te_s, yte = make_xor(500, 0.0, rng)
    vocab = mg.build_symbol_vocab(tr_s)
    t0 = time.time()
    tm = GraphTM(n_clauses=100, T=200, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="classification", seed=42)
    tm.fit(tr_s, ytr, vocab=vocab)
    acc = float((tm.predict(te_s) == yte).mean())
    tracc = float((tm.predict(tr_s) == ytr).mean())
    secs = time.time() - t0
    print(f"train_acc={tracc:.3f} test_acc={acc:.3f} wall={secs:.1f}s", flush=True)
    result_ledger.record(source="dev", benchmark="toy:NoisyXOR", seed=42,
                         params={**_params(tm)},
                         metrics={"accuracy": acc, "train_accuracy": tracc,
                                  "wall_s": round(secs, 2), "n_train": len(tr_s)})
    assert acc > 0.9, f"toy accuracy {acc} below 0.9"
    return acc


def toy_regression():
    print("== toy MolWt regression (mean head, valid CHNO chains) ==", flush=True)
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")
    pool = set()
    for c in range(1, 12):
        for n in range(0, 5):
            for o in range(0, 5):
                smi = "C" * c
                if n:
                    smi += "N" * n
                if o:
                    smi += "O" * o
                m = Chem.MolFromSmiles(smi)
                if m is not None and m.GetNumAtoms() == c + n + o:
                    pool.add(Chem.MolToSmiles(m))
    pool = sorted(pool)
    rng = np.random.default_rng(3)
    rng.shuffle(pool)
    assert len(pool) >= 240, f"pool too small: {len(pool)}"
    tr_s, te_s = np.array(pool[:180]), np.array(pool[180:240])
    ytr = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in tr_s])
    yte = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in te_s])
    vocab = mg.build_symbol_vocab(list(tr_s))
    t0 = time.time()
    tm = GraphTM(n_clauses=500, T=1000, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="regression", reg_mode="mean",
                 seed=42)
    tm.fit(tr_s, ytr, vocab=vocab)
    pred = tm.predict(te_s)
    mae = float(np.abs(pred - yte).mean())
    base = float(np.abs(ytr.mean() - yte).mean())
    secs = time.time() - t0
    print(f"MAE={mae:.2f} mean_baseline={base:.2f} "
          f"corr={np.corrcoef(pred, yte)[0, 1]:.3f} wall={secs:.1f}s", flush=True)
    result_ledger.record(source="dev", benchmark="toy:MolWt", seed=42,
                         params={**_params(tm)},
                         metrics={"mae": mae, "mae_mean_baseline": base,
                                  "corr": float(np.corrcoef(pred, yte)[0, 1]),
                                  "wall_s": round(secs, 2), "n_train": len(tr_s)})
    assert mae < base, f"toy regression MAE {mae} not better than mean {base}"
    return mae, base


if __name__ == "__main__":
    a = toy_classification()
    m, b = toy_regression()
    print(f"VALIDATION OK: toy XOR acc={a:.3f}; toy reg MAE={m:.2f} < baseline {b:.2f}",
          flush=True)
