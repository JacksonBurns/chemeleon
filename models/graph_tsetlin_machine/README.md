# Graph Tsetlin Machine (GraphTM) baseline

Implements the graph Tsetlin machine of **arXiv:2507.14874** (Granmo et al.,
"A Tsetlin Machine for Logical Learning and Reasoning With Graphs") as a
CheMeleon benchmark baseline on GPU (CUDA via pycuda JIT, env `graph-tm`).

## Files

| file | role |
|---|---|
| `graph_tm_single.py` | **Self-contained CUDA GraphTM** (`GraphTM` class): the reference kernels (cair/GraphTsetlinMachine c6129e1, MIT) are embedded as source strings and compiled with `pycuda.compiler.SourceModule` — no dependency on the installed package. Adds a configurable **regression head**: `reg_mode='mean'` (RegressionTsetlinMachine-style clamped vote-sum + linear inverse map), `'bins'` (K quantile-bin multi-output classifier → CDF mean), `'median'` (rank-calibrated vote sum). Graph inputs: SMILES, `PlainGraph`, graph dicts, or native reference `Graphs`. |
| `molecule_graph.py` | RDKit → directed labeled multigraph adapter (atoms = one-hot Z/DEG/H symbol nodes; bonds = 2 typed directed edges). |
| `evaluate.py` | BENCHMARK_SET driver (`polaris` \| `moleculeace`), `--impl single` (default) \| `--impl reference` (legacy upstream TM, classification only). Regression enabled with `--impl single`. `--shuffle-labels` runs the shuffled-label control. Every run appends to the ledger. |
| `result_ledger.py` | JSONL ledger of all runs (`output/ledger/runs.jsonl`). |
| `scripts/validate_graph_tm_single.py` | GPU toy validation (NoisyXOR + MolWt), records to ledger. |
| `test_graph_tm_single.py` | CPU-safe API-shape tests + GPU-marked tests (`pytest -m "not gpu"` skips GPU; `reference/` clone is gitignored). |
| `reference/` | upstream clones + `SETUP_REPORT.md` (feasibility, timings, stability data). |

## API

```python
from graph_tm_single import GraphTM

tm = GraphTM(n_clauses=500, T=1000, s=1.0, s_norm=1.0, depth=2, epochs=25,
             hypervector_size=128, hypervector_bits=2, one_hot=False,
             message_size=256, message_bits=2, max_included_literals=8,
             task="classification",  # or "regression"
             reg_mode="mean",        # "mean" | "median" | "bins" (n_bins=10)
             seed=42)
tm.fit(train_smiles, y_train, vocab=vocab)   # graphs by molecule_graph.py
tm.predict(test_smiles)                       # classes | continuous values
```

## Stability constraints (from SETUP_REPORT.md §4)

* keep `n_clauses <= 1000` (intermittent illegal-memory-access at ~2000 clauses × 2000 graphs);
* one GPU job at a time (fit loop is sample-by-sample, ~8 kernel launches/graph);
* `s >= 1.0` enforced (Type I feedback probability `1/(s*s_norm) <= 1`).

## Pilot results (2026-11-20, Quadro RTX 6000; full history in `output/ledger/runs.jsonl`)

Toy validation (scripts/validate_graph_tm_single.py):
NoisyXOR graphs 100 clauses: **test acc 1.000** (train 0.990).
MolWt regression (mean head): MAE **40.73 < mean baseline 46.10**, corr 0.72.

Real benchmarks (500–1000 clauses, depth 2, 25 epochs, seed 42):

| benchmark | task | result | control |
|---|---|---|---|
| polaris `tdcommons/dili` (379 mols) | cls, single impl | ROC-AUC 0.807 / 0.816 / 0.611 (seeds 42/117/709) | shuffled labels: 0.481 (real ≫ control) |
| polaris `tdcommons/dili` | cls, reference impl | ROC-AUC 0.637 (seed 42) | — (path works) |
| polaris `tdcommons/lipophilicity-astrazeneca` (3360) | reg, mean head | MAE 0.977 | shuffled: 0.968; mean baseline (train MAD): 0.975 → **mean-collapse: no real gain** |
| polaris `tdcommons/lipophilicity-astrazeneca` | reg, bins head (1000 clauses) | MAE 1.56 | worse than mean head here (bins head overfits margins; slow: 340 s) |
| moleculeace `CHEMBL1862_Ki` (633) | reg, mean head | MAE **1.100** < baseline 1.246, rmse 1.318 | shuffled: 1.230 (**real < shuffled: gain verified**) |
| moleculeace `CHEMBL4005_Ki` (767) | reg, mean head | MAE 0.959 | shuffled 0.958; baseline 0.873 → no real gain |

Honest summary: classification head works (dili AUC ~0.61–0.82, beats shuffled
control by a wide margin). The regression head is task-dependent: beats the
mean predictor on CHEMBL1862_Ki with a clean shuffled control; on
lipophilicity-astrazeneca and CHEMBL4005_Ki it is at/near mean-collapse and
does NOT beat its shuffled control — future work (deeper clauses, T/s tuning,
weighted-clause variants).

## Runs

```bash
# classification (polaris set)
BENCHMARK_SET=polaris conda run -n graph-tm python evaluate.py output/final \
    --impl single --clauses 500 --epochs 25 --seeds 42 117 709 1701 9001
# regression (single impl only)
BENCHMARK_SET=polaris conda run -n graph-tm python evaluate.py output/reg \
    --impl single --reg-mode mean --benchmarks tdcommons/lipophilicity-astrazeneca
# tests (CPU-only subset)
conda run -n graph-tm python -m pytest models/graph_tsetlin_machine -q -m "not gpu"
```
