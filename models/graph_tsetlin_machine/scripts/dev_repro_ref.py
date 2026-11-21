# Copyright (c) 2026 Jackson Burns. MIT license.
"""Reference-impl minimal repro (2000 clauses, small epoch count) for
compute-sanitizer: confirms RNG-state grid OOB (grid=832 blocks x128 =
106496 threads > 72SM x 1024 = 73728 curand state slots)."""
import sys, time
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import polaris as po
from rdkit import Chem
import molecule_graph as mg
from GraphTsetlinMachine.tm import MultiClassGraphTsetlinMachine

clauses = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
epochs = int(sys.argv[2]) if len(sys.argv) > 2 else 2
ngraph = int(sys.argv[3]) if len(sys.argv) > 3 else 2000

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, _ = bm.get_train_test_split()
tdf = train.as_dataframe()
scol, tcol = list(bm.input_cols)[0], list(bm.target_cols)[0]
ok = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
X = tdf[scol].to_numpy()[ok][:ngraph]
y = tdf[tcol].to_numpy()[ok][:ngraph]
print(f"graphs={len(X)} clauses={clauses} epochs={epochs}", flush=True)
vocab = mg.build_symbol_vocab(X, features="rich")
g = mg.molecules_to_graphs(X, vocab=vocab, features="rich")
ycls = (y > np.median(y)).astype(np.int32)
np.random.seed(42)
tm = MultiClassGraphTsetlinMachine(number_of_clauses=clauses, T=1000, s=1.0,
                                   max_included_literals=8, depth=2,
                                   message_size=256, message_bits=2)
print("grid =", tm.grid, "block =", tm.block, flush=True)
t1 = time.time()
tm.fit(g, ycls, epochs=epochs, incremental=False)
print("fit ok", round(time.time()-t1, 1), flush=True)
test = mg.molecules_to_graphs(X[:200], init_with=g)
pred = tm.predict(test)
print("REF RESULT acc", round(float((pred == ycls[:200]).mean()), 3), flush=True)
