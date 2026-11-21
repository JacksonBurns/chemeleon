# Copyright (c) 2026 Jackson Burns. MIT license.
"""Measure fit+score time per epoch-count for one benchmark at one clause
scale, for the sweep budget cap (each cell <= 10 min).

Usage: python scripts/dev_time_probe.py <benchmark> <cls|reg> <clauses> [depth]
Prints one json line: estimated full-run seconds for 25 epochs (fit+score)
on that benchmark's official train/test sizes.
"""
import sys, time, json
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rdkit import Chem
import molecule_graph as mg
from graph_tm_single import GraphTM

bname, task, clauses = sys.argv[1], sys.argv[2], int(sys.argv[3])
depth = int(sys.argv[4]) if len(sys.argv) > 4 else 2

if bname.startswith(("polaris/", "tdcommons/")):
    import polaris as po
    bm = po.load_benchmark(bname)
    train, test = bm.get_train_test_split()
    tr, te = train.as_dataframe(), test.as_dataframe()
    scol = list(bm.input_cols)[0]
    tcol = list(bm.target_cols)[0]
    Xtr, ytr = tr[scol].to_numpy(), tr[tcol].to_numpy()
    Xte, yte = te[scol].to_numpy(), te[tcol].to_numpy()
else:
    import pandas as pd
    df = pd.read_csv(
        "https://raw.githubusercontent.com/molML/MoleculeACE/7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/benchmark_data/"
        f"{bname}.csv")
    trd = df[df["split"] == "train"]
    ted = df[df["split"] == "test"]
    Xtr, ytr = trd["smiles"].to_numpy(), trd["y"].to_numpy()
    Xte, yte = ted["smiles"].to_numpy(), ted["y"].to_numpy()

pm = lambda a: np.array([Chem.MolFromSmiles(s) is not None for s in a])
Xtr, ytr = Xtr[pm(Xtr)], ytr[pm(Xtr)]
Xte = Xte[pm(Xte)]

# 2-epoch calibration (JIT amortized by a warmup tiny model? keep simple:
# 2 epochs, subtract fixed JIT ~15s? -> measure 1 vs 2 epochs and difference)
def run(ep):
    kw = dict(n_clauses=clauses, T=1000, s=1.0, depth=depth, epochs=ep,
              max_included_literals=8, hypervector_size=128,
              features="rich", seed=42)
    if task == "cls":
        tm = GraphTM(task="classification", **kw)
        y = (np.asarray(ytr) > 0).astype(np.int32) if ytr.dtype == float else ytr.astype(int)
        t0 = time.time(); tm.fit(list(Xtr), y, vocab=mg.build_symbol_vocab(list(Xtr), features="rich")); fit = time.time()-t0
        t0 = time.time(); tm.score(list(Xte)); sc = time.time()-t0
    else:
        tm = GraphTM(task="regression", reg_mode="rtm", n_thresholds=16, **kw)
        t0 = time.time(); tm.fit(list(Xtr), ytr.astype(float), vocab=mg.build_symbol_vocab(list(Xtr), features="rich")); fit = time.time()-t0
        t0 = time.time(); tm.predict_value(list(Xte)); sc = time.time()-t0
    return fit, sc

f1, s1 = run(1)
f2, s2 = run(2)
per_epoch_fit = f2 - f1
per_epoch_sc = s2 - s1
est25 = 25 * (per_epoch_fit + per_epoch_sc) + (f1 - per_epoch_fit) + (s1 - per_epoch_sc)
print(json.dumps(dict(benchmark=bname, task=task, clauses=clauses, depth=depth,
                      n_train=int(len(Xtr)), n_test=int(len(Xte)),
                      fit_per_epoch_s=round(per_epoch_fit, 3),
                      score_per_epoch_s=round(per_epoch_sc, 3),
                      est_25epoch_s=round(est25, 1))), flush=True)
