# Copyright (c) 2026 Jackson Burns. MIT license.
"""Self-contained Graph Tsetlin Machine (GraphTM) - CUDA, single file.

Implements the graph Tsetlin machine of arXiv:2507.14874 ("A Tsetlin Machine
for Logical Learning and Reasoning With Graphs", Granmo et al.) as ONE
dependency-light module: the CUDA kernels below are embedded verbatim/adapted
from cair/GraphTsetlinMachine (c6129e1, (c) 2024-2025 Ole-Christoffer Granmo,
MIT) and compiled at runtime with ``pycuda.compiler.SourceModule`` (JIT).
There is NO import of the installed ``GraphTsetlinMachine`` package for the
TM core - only the CPU graph *encoder* semantics are reused, and those are
re-implemented here via ``molecule_graph.molecules_to_graphs``.

Two heads share the same deep-clause message-passing core:

* ``task='classification'`` - per-class clause weights, vote sums per class
  (reference ``MultiClassGraphTsetlinMachine`` semantics, tm.py:943-959).
* ``task='regression'``     - a single set of positive clause weights summed
  into one vote sum, clamped to T, and scaled back to label space
  ``y = min_y + (T_y/(max_y-min_y)) * T``. Update rule adapted from
  pyTsetlinMachine ``RegressionTsetlinMachine`` (ConvolutionalTsetlinMachine.c
  ``tm_update_regression``/``sum_up_class_votes_regression``): clauses with a
  positive prediction error receive Type II feedback (decrement weight, Type
  II clause TA feedback), clauses with a negative error receive Type I
  feedback (increment weight, Type I clause TA feedback on the selected true
  node), each clause sampled with probability (error/T)**2.

Graph inputs to ``fit``/``predict`` may be given as (any mix):
  * native ``GraphTsetlinMachine.graphs.Graphs`` objects (reference format),
  * lists of :class:`molecule_graph.PlainGraph`,
  * lists of JSON-able graph dicts (``molecules_to_graph_json`` format),
  * lists of SMILES strings (encoded with ``molecule_graph``).

Stability notes (see models/graph_tsetlin_machine/CAPACITY_REPORT.md): the
intermittent CUDA illegal-memory-access of reference/SETUP_REPORT.md 4.7 is
FIXED (curand state-pool guard + grid clamp + bounded select_clause_node
local array + 64-bit offset casts). Clause counts scale to >= 10,000
(20/20 + 5/5 + 5/5 stress gates, compute-sanitizer clean). The fit loop
launches ~8 kernels per graph (sample-by-sample, as upstream) and is NOT
parallel across graphs - run exactly one GPU job at a time.

Usage::

    from graph_tm_single import GraphTM
    tm = GraphTM(n_clauses=500, T=1000, s=1.0, depth=2, epochs=25, task='classification', seed=42)
    tm.fit(train_smiles, y_train, vocab=vocab)      # or graphs built by molecule_graph.py
    tm.predict(test_smiles)                          # class labels (init_with train vocab)

Kernel sources in this file:
"""

import sys
import time
import pickle
import warnings
from pathlib import Path

import numpy as np

_MOD_DIR = str(Path(__file__).resolve().parent)
if _MOD_DIR not in sys.path:  # `import molecule_graph` works from any cwd
    sys.path.insert(0, _MOD_DIR)

# Import of this module must work on machines without a GPU: pycuda.autoinit
# (which grabs a CUDA context) is imported lazily inside _require_cuda().
try:  # pragma: no cover - exercised only where CUDA exists
    import pycuda.driver as _cuda_probe
    import pycuda.autoinit  # noqa: F401  (initialises the device context)
    import pycuda.curandom as curandom
    from pycuda.gpuarray import to_gpu as _to_gpu
    CUDA_OK = True
except Exception as _e:  # ImportError, LogicError (no device), ...
    CUDA_OK = False
    _CUDA_IMPORT_ERROR = _e


def _require_cuda():
    if not CUDA_OK:
        raise RuntimeError(
            "graph_tm_single needs CUDA (pycuda + a GPU). Import failed: "
            f"{type(_CUDA_IMPORT_ERROR).__name__}: {_CUDA_IMPORT_ERROR}"
        )


def _gpusafe_repr(self):
    cls = type(self).__name__
    return (f"<{cls} n_clauses={self.number_of_clauses} T={self.T} s={self.s} "
            f"depth={self.depth} task={self.task!r} epochs={self.epochs} "
            f"trained={getattr(self, 'initialized', False)}>")


# GPU RNG: per-thread curand states. Seeded via numpy RandomState (the same
# mechanism as upstream's module-level `curandom.XORWOWRandomNumberGenerator()`).
def _make_curand_state(seed):
    _require_cuda()

    def seed_getter(n):
        rs = np.random.RandomState(seed & 0x7FFFFFFF)
        return _to_gpu(rs.randint(-(2**31), 2**31 - 1, size=n).astype(np.int32))

    rng = curandom.XORWOWRandomNumberGenerator(seed_getter=seed_getter)
    # Number of curandState slots in the pool (block_count x
    # generators_per_block = SM_count x 1024). Kernels must never launch
    # more threads than this: state[index] is indexed unconditionally.
    rng.state_slots = int(rng.block_count * rng.generators_per_block)
    return rng

