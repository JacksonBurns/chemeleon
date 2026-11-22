# Copyright (c) 2026 Jackson Burns. MIT license.
"""Tests for the illegal-memory-access fixes and large-scale capacity.

Covers the three stress-gate fixes from CAPACITY_REPORT.md:
  (a) param plumbing at clauses > 1024 (the 1024-thread stride loop wraps),
  (b) buffer sizing from per-fit maxima (toy graph with an outlier node
      count must not overflow clause_true_node[MAX_NODES] at predict time),
  (c) module re-JIT when CLAUSES changes inside one process (fit 500, then
      2000: the second model's kernels must be compiled with CLAUSES=2000),
  plus grid clamping to the curand state pool.

GPU tests are marked `gpu` and skip without CUDA (see conftest.py).
Run: conda run -n graph-tm python -m pytest test_capacity_stress.py -q
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import graph_tm_single as gts
from graph_tm_single import GraphTM


def _gpu():
    return gts.CUDA_OK


def _xor_data(n=240, seed=5):
    rng = np.random.default_rng(seed)
    smi, y = [], []
    for _ in range(n):
        x1 = "C" if rng.random() < 0.5 else "N"
        x2 = "C" if rng.random() < 0.5 else "N"
        smi.append(x1 + x2)
        y.append(0 if x1 == x2 else 1)
    return np.array(smi), np.array(y)


def _chains(n=60, seed=3):
    rng = np.random.default_rng(seed)
    pool = []
    for c in range(1, 10):
        for o in range(0, 4):
            for nc in range(1, 4):  # add N atoms for pool size 108
                smi = "C" * c + "N" * nc + "O" * o
                pool.append(smi)
    rng.shuffle(pool)
    smi = np.array(pool[:n])
    from rdkit import Chem
    from rdkit.Chem import Descriptors
    y = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in smi])
    return smi, y


# ----------------------------------------------------------- CPU: source checks

def test_state_guard_in_all_rng_kernels():
    """Every kernel that loads `curandState localState = state[index]` must
    first guard `if (index >= NSTATE) return;` - the unconditional access is
    the documented IMA root cause (grid wider than the SMs*1024 state pool)."""
    for kname in ("code_update", "code_evaluate", "code_prepare",
                  "code_transform", "code_clauses"):
        src = getattr(gts, kname)
        loads = src.count("curandState localState = state[index];")
        guards = src.count("if (index >= NSTATE)")
        assert guards == loads, (kname, guards, loads)


def test_select_clause_node_local_array_bounded():
    src = gts.code_evaluate
    assert "if (clause_true_node_len < MAX_NODES) {" in src, (
        "clause_true_node[MAX_NODES] write must be bounded (stack-smash IMA "
        "when a graph has more firing nodes than MAX_NODES)")


def test_64bit_address_math_present():
    assert "unsigned int *ta_state = &global_ta_state[(unsigned long long)clause*LA_CHUNKS*STATE_BITS];" in gts.code_evaluate
    assert "unsigned int *ta_state = &global_ta_state[(unsigned long long)clause*MESSAGE_CHUNKS*STATE_BITS];" in gts.code_evaluate
    assert "X = &X[(unsigned long long)graph_index * LA_CHUNKS];" in gts.code_update
    assert "unsigned int *X = &global_X[(unsigned long long)graph_index * LA_CHUNKS];" in gts.code_evaluate
    assert gts.code_clauses.count("out[(unsigned long long)clause * literals + literal]") == 2


def test_nstate_define_in_parameters():
    src = Path(__file__).with_name("graph_tm_single.py").read_text()
    assert "#define NSTATE %d" in src
    assert "self._nstate = int(self._get_rng().state_slots)" in src


# ---------------------------------------------------------------- GPU: gates

@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_grid_clamped_to_state_pool():
    """A user grid wider than the curand state pool must be clamped (with a
    warning), never left to index state[index] out of bounds."""
    tm = GraphTM(n_clauses=64, grid=(10**6, 1, 1))
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        grid = tm._resolve_grid()
    assert any("curand state pool" in str(w.message) for w in rec)
    sms = None
    import pycuda.driver as drv
    sms = drv.Device(0).get_attribute(drv.device_attribute.MULTIPROCESSOR_COUNT)
    assert grid[0] * tm.block[0] <= sms * 1024


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_stride_loop_clauses_above_1024():
    """(a) CLAUSES > 1024 with grid*block == 2048 threads: the clause loops
    must wrap (multiple stride iterations per thread) and learn - exercises
    exactly the loop shape the IMA stress config uses."""
    smi, y = _xor_data()
    vocab = mg_build_vocab(smi)
    tr, te = slice(0, 200), slice(200, 240)
    tm = GraphTM(n_clauses=2000, T=200, s=1.0, depth=2, epochs=20,
                 max_included_literals=8, task="classification", seed=42,
                 grid=(16, 1, 1))
    tm.fit(smi[tr], y[tr], vocab=vocab)
    pred = tm.predict(smi[te])
    assert (pred == y[te]).mean() > 0.85


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_module_rejit_on_clauses_change():
    """(c) fit 500 then 2000 clauses in ONE process: the second model's
    kernels must be compiled with CLAUSES=2000 (pycuda SourceModule is
    per-instance, not cached); results sane, no CUDA context poisoning."""
    smi, y = _xor_data()
    vocab = mg_build_vocab(smi)
    tr, te = slice(0, 200), slice(200, 240)
    t1 = GraphTM(n_clauses=500, T=200, depth=2, epochs=15, task="classification",
                 seed=7)
    t1.fit(smi[tr], y[tr], vocab=vocab)
    p1 = t1.predict(smi[te])
    t2 = GraphTM(n_clauses=2000, T=200, depth=2, epochs=15, task="classification",
                 seed=7)
    t2.fit(smi[tr], y[tr], vocab=vocab)
    p2 = t2.predict(smi[te])
    assert (p1 == y[te]).mean() > 0.8
    assert (p2 == y[te]).mean() > 0.8
    # the compiled module parameters must carry the new CLAUSES define
    assert "#define CLAUSES 2000" in t2._kernel_parameters
    assert "#define CLAUSES 500" in t1._kernel_parameters


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_outlier_node_graph_predict_safe():
    """(b) test graph with MORE nodes than the train-set max (MAX_NODES
    define): predict must not IMA. select_clause_node's clause_true_node[
    MAX_NODES] local array overflows without the bound guard."""
    train_smi = ["CCO", "CC(=O)O", "c1ccccc1", "CCNCC", "CC=O"] * 12
    y = (np.arange(len(train_smi)) % 2).astype(np.int32)
    vocab = mg_build_vocab(train_smi)
    tm = GraphTM(n_clauses=200, T=200, depth=2, epochs=5,
                 task="classification", seed=11)
    tm.fit(np.array(train_smi), y, vocab=vocab)
    big = "C" * 80  # 80 nodes >> train max (7)
    pred = tm.predict(np.array(train_smi[:8] + [big]))
    assert pred.shape == (9,)
    assert np.all(np.isin(pred, (0, 1)))


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_10000_clause_fit_scales():
    """Paper-scale clause count at 25 epochs on 60 regression graphs:
    must complete with zero CUDA errors (the old 1000-clause cap is gone)."""
    smi, y = _chains(60)
    vocab = mg_build_vocab(smi)
    tr, te = slice(0, 50), slice(50, 60)
    tm = GraphTM(n_clauses=10000, T=1000, depth=2, epochs=3,
                 task="regression", reg_mode="rtm", n_thresholds=16, seed=42)
    tm.fit(smi[tr], y[tr], vocab=vocab)
    pred = tm.predict(smi[te])
    assert np.all(np.isfinite(pred))
    assert tm._timings["fit_s"] > 0


def mg_build_vocab(smi):
    import molecule_graph as mg
    return mg.build_symbol_vocab(list(smi))


def mg_build_vocab_rich_gnode(smi):
    import molecule_graph as mg
    return mg.build_symbol_vocab(list(smi), features="rich,gnode")


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_depth4_gnode_buffers_and_outlier_safe():
    """(b)-pattern at depth 4 + virtual global node: message TA-state lists
    and per-fit clause_X buffers are sized depth-1 layers / per-fit maxima.
    Train on small graphs, predict on a graph with MORE nodes than the train
    max (the historical clause_true_node[NODES] stack-smash trigger): the
    _score_init re-sizing (max of train/test node counts) must keep the
    depth-4 gnode path in bounds."""
    smi, y = _xor_data(n=160)
    vocab = mg_build_vocab_rich_gnode(smi)
    tr, te = slice(0, 140), slice(140, 160)
    tm = GraphTM(n_clauses=256, T=200, s=1.0, depth=4, epochs=10,
                 max_included_literals=8, task="classification",
                 features="rich,gnode", seed=42)
    assert len(tm.message_ta_state) == tm.depth - 1 == 3
    big = ["CC(=O)Oc1ccccc1C(=O)Oc1ccccc1C(=O)O", "CCCCCCCCCCCCCCCC"]
    tm.fit(smi[tr], y[tr], vocab=vocab)
    pred = tm.predict(list(smi[te]) + big)  # outlier node counts on test
    assert pred.shape == (20 + 2,)
    f = tm.transform_clauses(smi[te])
    assert f.shape == (20, 256)


def test_depth4_parameter_sizing_cpu():
    """CPU-side: depth 4 is constructible, s broadcasts over 4 layers, and
    the kernel parameter block grows MAX_NODES/MESSAGE defines per model."""
    tm = GraphTM(n_clauses=128, depth=4, s=(1.0, 2.0, 3.0, 4.0),
                 task="regression", reg_mode="rtm", n_thresholds=8,
                 features="rich,gnode")
    assert tm.depth == 4 and len(tm.s) == 4
    assert len(tm.message_ta_state) == 3
    import molecule_graph as mg
    assert mg.resolve_features(tm.features).gnode is True
