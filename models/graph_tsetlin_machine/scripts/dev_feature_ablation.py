# Copyright (c) 2026 Jackson Burns. MIT license.
"""Feature ablation gate: new atom/bond channels must not regress learning.

Toys (fast, GPU):
  1. NoisyXOR-like binary classification over CN/CC/NN/CH pairs (240 graphs)
     - accuracy must stay > 0.9 for 'basic' and for the full extended spec.
  2. MolWt CHNO-chain regression (240 graphs, RTM head) - MAE must beat the
     constant-mean baseline for both feature sets.
Writes a flushed log to the given output file. Record: ledger source="dev".

Run: conda run -n graph-tm python scripts/dev_feature_ablation.py [outfile]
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

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "output/dev_feature_ablation.log")
OUT.parent.mkdir(parents=True, exist_ok=True)
logf = open(OUT, "w")


def w(*a):
    print(*a, file=logf, flush=True)
    print(*a, flush=True)


SPECS = {
    "basic": "basic",
    "rich": "rich",
    "full": "basic,rich,xtra1,xtra2,ringsz,bondx",
}


def xor_toy(seed=5, n=240):
    rng = np.random.default_rng(seed)
    smi, y = [], []
    for _ in range(n):
        x1 = "C" if rng.random() < 0.5 else "N"
        x2 = "C" if rng.random() < 0.5 else "N"
        smi.append(x1 + x2)
        y.append(0 if x1 == x2 else 1)
    return np.array(smi), np.array(y)


def molwt_toy(seed=3):
    pool = []
    for c in range(1, 12):
        for n in range(0, 5):
            for o in range(0, 5):
                smi = "C" * c + "N" * n + "O" * o
                m = Chem.MolFromSmiles(smi)
                if m is not None and m.GetNumAtoms() == c + n + o:
                    pool.append(Chem.MolToSmiles(m))
    pool = sorted(set(pool))
    rng = np.random.default_rng(seed)
    rng.shuffle(pool)
    tr, te = pool[:180], pool[180:240]
    ytr = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in tr])
    yte = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in te])
    return np.array(tr), ytr, np.array(te), yte


def run_cls(spec, seed=42):
    smi, y = xor_toy()
    tr, te = slice(0, 200), slice(200, 240)
    vocab = mg.build_symbol_vocab(list(smi[tr]), features=spec)
    tm = GraphTM(n_clauses=100, T=200, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="classification",
                 features=spec, seed=seed)
    t0 = time.time()
    tm.fit(smi[tr], y[tr], vocab=vocab)
    pred = tm.predict(smi[te])
    acc = float((pred == y[te]).mean())
    secs = time.time() - t0
    result_ledger.record(
        source="dev:feature_ablation", benchmark="toy:noisyxor-cls", seed=seed,
        params={"clauses": 100, "T": 200, "s": 1.0, "depth": 2, "epochs": 25,
                "max_included_literals": 8, "task": "classification",
                "features": spec},
        metrics={"accuracy": acc, "wall_s": round(secs, 2)},
        extra={"spec_name": spec})
    return acc, secs


def run_reg(spec, seed=42):
    tr, ytr, te, yte = molwt_toy()
    vocab = mg.build_symbol_vocab(list(tr), features=spec)
    tm = GraphTM(n_clauses=500, T=1000, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="regression", reg_mode="rtm",
                 n_thresholds=16, features=spec, seed=seed)
    t0 = time.time()
    tm.fit(tr, ytr, vocab=vocab)
    pred = tm.predict(te)
    mae = float(np.abs(pred - yte).mean())
    base = float(np.abs(ytr.mean() - yte).mean())
    span = float(np.ptp(pred)) / float(np.ptp(yte))
    secs = time.time() - t0
    result_ledger.record(
        source="dev:feature_ablation", benchmark="toy:molwt-reg", seed=seed,
        params={"clauses": 500, "T": 1000, "s": 1.0, "depth": 2, "epochs": 25,
                "max_included_literals": 8, "task": "regression",
                "reg_mode": "rtm", "features": spec},
        metrics={"mae": mae, "baseline_mae": base, "span": span,
                 "wall_s": round(secs, 2)},
        extra={"spec_name": spec})
    return mae, base, span, secs


def main():
    w("# feature ablation: NoisyXOR-cls + MolWt-reg across feature presets")
    w("# gate: median over 3 seeds; cls acc > 0.9; reg mae < constant-mean")
    w("# baseline AND prediction span > 0.35 of the label range (anti-collapse)")
    seeds = (42, 117, 709)
    ok = True
    for name, spec in SPECS.items():
        accs = []
        for s in seeds:
            acc, _ = run_cls(spec, seed=s)
            accs.append(acc)
        w(f"cls[{name:5s}] acc median={np.median(accs):.3f} all="
          f"{[round(a, 3) for a in accs]}  spec={spec}")
        ok &= float(np.median(accs)) > 0.9
        rows = []
        for s in seeds:
            mae, base, span, secs = run_reg(spec, seed=s)
            rows.append((mae, base, span))
        mae_m = float(np.median([r[0] for r in rows]))
        base_m = float(np.median([r[1] for r in rows]))
        span_m = float(np.median([r[2] for r in rows]))
        w(f"reg[{name:5s}] mae med={mae_m:.1f} base={base_m:.1f} "
          f"span med={span_m:.2f} all_mae={[round(r[0], 1) for r in rows]}")
        ok &= (mae_m < base_m) and (span_m > 0.35)
    w("ABLATION GATE:", "PASS" if ok else "FAIL")
    logf.close()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
