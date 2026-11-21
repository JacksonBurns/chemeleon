# Copyright (c) 2026 Jackson Burns. MIT license.
"""Sweep the RTM regression head on tdcommons/lipophilicity-astrazeneca.

Scores through polaris benchmark.evaluate (hidden test). One process, one
GPU context, sequential fits (constraint: never two GPU jobs at once).
"""
import sys, time, itertools, json
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import polaris as po
from polaris.utils.types import TargetType
import molecule_graph as mg
from graph_tm_single import GraphTM
import result_ledger

OUT = Path("output/regfix/sweep_lipo.jsonl")
logf = open("output/regfix/sweep_lipo.log", "w")

def w(*a):
    print(*a, file=logf, flush=True)
    print(*a, flush=True)

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, test = bm.get_train_test_split()
tdf, edf = train.as_dataframe(), test.as_dataframe()
smiles_col = list(bm.input_cols)[0]
tcol = list(bm.target_cols)[0]
from rdkit import Chem
keep_tr = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[smiles_col]])
xtr = tdf[smiles_col].to_numpy()[keep_tr]
ytr = tdf[tcol].to_numpy()[keep_tr]
keep_te = np.array([Chem.MolFromSmiles(s) is not None for s in edf[smiles_col]])
xte = edf[smiles_col].to_numpy()[keep_te]
vocab = mg.build_symbol_vocab(xtr)
w(f"train={len(xtr)} test={len(xte)} y range {ytr.min():.2f}..{ytr.max():.2f}")

GRID = json.loads(sys.argv[1]) if len(sys.argv) > 1 else [
    dict(K=16, T=1000, s=1.0, depth=2, clauses=500, epochs=25, maxlit=8, seed=42),
    dict(K=16, T=1000, s=1.0, depth=2, clauses=500, epochs=25, maxlit=3, seed=42),
    dict(K=16, T=2000, s=1.0, depth=2, clauses=500, epochs=25, maxlit=3, seed=42),
    dict(K=8,  T=1000, s=1.0, depth=2, clauses=500, epochs=25, maxlit=3, seed=42),
    dict(K=32, T=2000, s=1.0, depth=2, clauses=1000, epochs=25, maxlit=3, seed=42),
    dict(K=16, T=1000, s=2.0, depth=2, clauses=500, epochs=25, maxlit=3, seed=42),
    dict(K=16, T=1000, s=1.0, depth=3, clauses=500, epochs=25, maxlit=3, seed=42),
    dict(K=16, T=1000, s=1.0, depth=2, clauses=1000, epochs=50, maxlit=3, seed=42),
]
for cfg in GRID:
    t0 = time.time()
    tm = GraphTM(n_clauses=cfg["clauses"], T=cfg["T"], s=cfg["s"],
                 depth=cfg["depth"], epochs=cfg["epochs"],
                 max_included_literals=cfg["maxlit"], task="regression",
                 reg_mode="rtm", n_thresholds=cfg["K"], seed=cfg["seed"])
    tm.fit(xtr, ytr, vocab=vocab)
    pred = np.asarray(tm.predict(xte))
    res = bm.evaluate(pred).results
    mae = float(res.query(f"Metric == '{bm.main_metric.label}'")["Score"].values[0])
    spread = float(np.std(pred))
    row = dict(cfg=cfg, mae=mae, pred_std=spread, wall=round(time.time()-t0,1))
    w(json.dumps(row))
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")
    result_ledger.record(source="regfix_sweep", benchmark="tdcommons/lipophilicity-astrazeneca",
                         seed=cfg["seed"],
                         params=dict(clauses=cfg["clauses"], T=cfg["T"], s=cfg["s"],
                                     depth=cfg["depth"], epochs=cfg["epochs"],
                                     max_included_literals=cfg["maxlit"],
                                     reg_mode="rtm", n_thresholds=cfg["K"], task="regression"),
                         metrics=dict(mean_absolute_error=mae, pred_std=spread,
                                      wall_s=round(time.time()-t0,1), n_train=len(xtr)),
                         extra={"sweep": True})
w("done")
