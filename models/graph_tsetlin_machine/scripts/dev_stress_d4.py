# Copyright (c) 2026 Jackson Burns. MIT license.
"""Depth-4 / virtual-global-node stress probe (one run per process).

Usage: python scripts/dev_stress_d4.py <clauses> <epochs> <depth> <features> [n_graphs]

Classification fit + transform_clauses extraction on lipo-train SMILES
(labeled by median split) at the requested config. Exit 0 = clean.
Designed to run under compute-sanitizer for the gnode/depth-4 gate.
"""
import sys, time, json, warnings
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import polaris as po
from rdkit import Chem
import molecule_graph as mg
from graph_tm_single import GraphTM

clauses = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
epochs = int(sys.argv[2]) if len(sys.argv) > 2 else 25
depth = int(sys.argv[3]) if len(sys.argv) > 3 else 4
features = sys.argv[4] if len(sys.argv) > 4 else "rich,gnode"
n_g = int(sys.argv[5]) if len(sys.argv) > 5 else 0

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, _ = bm.get_train_test_split()
tdf = train.as_dataframe()
scol, tcol = list(bm.input_cols)[0], list(bm.target_cols)[0]
ok = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
X = tdf[scol].to_numpy()[ok]
y = tdf[tcol].to_numpy()[ok]
if n_g:
    X, y = X[:n_g], y[:n_g]
print(f"graphs={len(X)}", flush=True)

t0 = time.time()
vocab = mg.build_symbol_vocab(list(X), features=features)
enc_s = time.time() - t0

yc = (y > np.median(y)).astype(np.int32)
t1 = time.time()
tm = GraphTM(n_clauses=clauses, T=200, s=2.0, task="classification", depth=depth,
             epochs=epochs, features=features, hypervector_size=256,
             max_included_literals=8, seed=42)
tm.fit(list(X), yc, vocab=vocab)
fit_s = time.time() - t1
t2 = time.time()
firing = tm.transform_clauses(list(X))
ext_s = time.time() - t2
print(json.dumps(dict(clauses=clauses, epochs=epochs, depth=depth,
                      features=features, n_graphs=int(len(X)),
                      encode_s=round(enc_s, 1), fit_s=round(fit_s, 1),
                      extract_s=round(ext_s, 1),
                      firing_shape=list(firing.shape),
                      mean_fire=round(float(firing.mean()), 4),
                      graphs_per_s=round(len(X) / fit_s, 1))), flush=True)
print("EXIT-OK", flush=True)
