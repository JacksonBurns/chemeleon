# Copyright (c) 2026 Jackson Burns. MIT license.
"""Stress probe for the intermittent illegal-memory-access.

One fit run per process invocation (run N times sequentially by the shell):
2000 clauses x full lipo train graphs x 25 epochs, rich features, depth 2.
Exit 0 = clean, nonzero = crash. Prints throughput.
"""
import sys, time, json
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import polaris as po
from rdkit import Chem
import molecule_graph as mg
from graph_tm_single import GraphTM

clauses = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
epochs = int(sys.argv[2]) if len(sys.argv) > 2 else 25
depth = int(sys.argv[3]) if len(sys.argv) > 3 else 2
features = sys.argv[4] if len(sys.argv) > 4 else "rich"
task = sys.argv[5] if len(sys.argv) > 5 else "cls"
seed = int(sys.argv[6]) if len(sys.argv) > 6 else 42

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, _ = bm.get_train_test_split()
tdf = train.as_dataframe()
scol, tcol = list(bm.input_cols)[0], list(bm.target_cols)[0]
ok = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
X = tdf[scol].to_numpy()[ok]
y = tdf[tcol].to_numpy()[ok]
print(f"graphs={len(X)}", flush=True)

t0 = time.time()
vocab = mg.build_symbol_vocab(X, features=features)
enc_s = time.time() - t0

if task == "cls":
    ycls = (y > np.median(y)).astype(np.int32)
    tm = GraphTM(n_clauses=clauses, task="classification", depth=depth,
                 epochs=epochs, features=features, seed=seed)
    t1 = time.time()
    tm.fit(list(X), ycls, vocab=vocab)
    fit_s = time.time() - t1
    pred = tm.predict(list(X[:200]))
    acc = float((pred == ycls[:200]).mean())
else:
    tm = GraphTM(n_clauses=clauses, task="regression", reg_mode="rtm",
                 depth=depth, epochs=epochs, features=features, seed=seed)
    t1 = time.time()
    tm.fit(list(X), y, vocab=vocab)
    fit_s = time.time() - t1
    pred = np.asarray(tm.predict(list(X[:200])))
    acc = float(np.abs(pred - y[:200]).mean())

print(json.dumps(dict(clauses=clauses, epochs=epochs, depth=depth,
                      features=features, task=task, seed=seed,
                      n_graphs=int(len(X)), encode_s=round(enc_s, 1),
                      fit_s=round(fit_s, 1),
                      graphs_per_s=round(len(X) * epochs / fit_s, 1),
                      metric=round(acc, 4))), flush=True)
