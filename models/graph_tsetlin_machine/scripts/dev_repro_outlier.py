# Copyright (c) 2026 Jackson Burns. MIT license.
"""Targeted repro for the predict-path IMA (fix 2): train on graphs capped at
a small max-node count, predict on a test set containing a large outlier
graph. select_clause_node's clause_true_node[MAX_NODES] (train max) overflows
when a clause fires on more nodes than MAX_NODES -> stack smash -> IMA.

Run under compute-sanitizer; prints 'PREDICT OK' if clean."""
import sys, time
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import molecule_graph as mg
from graph_tm_single import GraphTM

# small molecules for train (<= 12 atoms), one big outlier for test
train_smi = [
    "CCO", "CCCO", "CC(=O)O", "c1ccccc1", "CCNCC", "CC=O", "CC(C)C",
    "CCOCC", "OCCO", "CC(N)C(=O)O", "C1CCCCC1", "CC(=O)Oc1ccccc1",
] * 8
big = ("C" * 60)  # 60-carbon chain: 60 nodes >> train max (12)
test_smi = train_smi[:16] + [big]

vocab = mg.build_symbol_vocab(train_smi, features="basic")
tm = GraphTM(n_clauses=300, task="classification", depth=2, epochs=3,
             features="basic", seed=42)
y = (np.arange(len(train_smi)) % 2).astype(np.int32)
t0 = time.time()
tm.fit(train_smi, y, vocab=vocab)
pred = tm.predict(test_smi)
print("PREDICT OK", pred.shape, round(time.time() - t0, 1), flush=True)
