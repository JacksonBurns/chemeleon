#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""VRAM + throughput probe per clause scale (one fit each, nvidia-smi sampled
in a thread DURING the run). Complements stress_gate.sh whose peak() sample
lands post-exit. Writes json lines to output/stress/vram_probe.jsonl."""
import json, subprocess, sys, threading, time
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import polaris as po
from rdkit import Chem
import molecule_graph as mg
from graph_tm_single import GraphTM

SIZES = [(1000, 2, "cls"), (2000, 2, "cls"), (4000, 2, "cls"), (8000, 2, "cls"),
         (10000, 2, "cls"), (10000, 3, "cls"), (2000, 2, "reg"), (10000, 2, "reg")]
EPOCHS = int(sys.argv[1]) if len(sys.argv) > 1 else 5

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, _ = bm.get_train_test_split()
tdf = train.as_dataframe()
scol, tcol = list(bm.input_cols)[0], list(bm.target_cols)[0]
ok = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
X = list(tdf[scol].to_numpy()[ok])
y = tdf[tcol].to_numpy()[ok]
ycls = (y > np.median(y)).astype(np.int32)
vocab = mg.build_symbol_vocab(X, features="rich")
print(f"graphs={len(X)}", flush=True)

peak = [0]
def sampler():
    while not stop.is_set():
        try:
            v = subprocess.run(["nvidia-smi", "--query-gpu=memory.used",
                                "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=10)
            peak[0] = max(peak[0], int(v.stdout.strip()))
        except Exception:
            pass
        stop.wait(1.0)
stop = threading.Event()

out = HERE / "output" / "stress" / "vram_probe.jsonl"
out.parent.mkdir(parents=True, exist_ok=True)
for clauses, depth, task in SIZES:
    t = threading.Thread(target=sampler, daemon=True)
    stop.clear(); peak[0] = 0; t.start()
    t0 = time.time()
    if task == "cls":
        tm = GraphTM(n_clauses=clauses, task="classification", depth=depth,
                     epochs=EPOCHS, features="rich", seed=42)
        tm.fit(X, ycls, vocab=vocab)
    else:
        tm = GraphTM(n_clauses=clauses, task="regression", reg_mode="rtm",
                     depth=depth, epochs=EPOCHS, features="rich", seed=42)
        tm.fit(X, y, vocab=vocab)
    dt = time.time() - t0
    stop.set(); t.join(timeout=3)
    row = dict(clauses=clauses, depth=depth, task=task, epochs=EPOCHS,
               fit_s=round(dt, 1), graphs_per_s=round(len(X) * EPOCHS / dt, 1),
               vram_peak_mib=peak[0])
    print(json.dumps(row), flush=True)
    with open(out, "a") as f:
        f.write(json.dumps(row) + "\n")
print("DONE", flush=True)
