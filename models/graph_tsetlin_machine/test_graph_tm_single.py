# Copyright (c) 2026 Jackson Burns. MIT license.
"""Tests for graph_tm_single (CPU-safe API-shape tests + GPU-marked tests).

Run: conda run -n graph-tm python -m pytest test_graph_tm_single.py -q
GPU tests auto-skip when no CUDA device is importable (mark: gpu).
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import graph_tm_single as gts
from graph_tm_single import GraphTM, _coerce_graphs

from rdkit import Chem
from rdkit.Chem import Descriptors

import molecule_graph as mg


def _toy_smiles(n=12):
    rng = np.random.default_rng(0)
    base = ["CCO", "CC(=O)O", "c1ccccc1O", "CCN", "CCCl", "C1CC1",
            "CC(=O)N", "c1ccncc1", "CC(C)C", "CO", "CN", "ClC(Cl)Cl"]
    return list(rng.choice(base, size=n))


# ---------------------------------------------------------------- CPU: API shape

def test_init_defaults_and_repr():
    tm = GraphTM()
    assert tm.number_of_clauses == 500
    assert tm.T == 1000
    assert tm.depth == 2
    assert tm.s == (1.0, 1.0)  # broadcast over depth
    assert tm.task == "classification"
    assert tm.initialized is False
    r = repr(tm)
    assert "GraphTM" in r and "classification" in r


def test_param_plumbing():
    tm = GraphTM(n_clauses=137, T=400, s=(2.0, 3.0, 4.0), s_norm=1.5, depth=3,
                 epochs=11, hypervector_size=64, hypervector_bits=3, bits=8,
                 one_hot=True, message_size=512, message_bits=2,
                 max_included_literals=5, task="regression", seed=99,
                 reg_mode="bins", n_bins=25)
    assert tm.number_of_clauses == 137 and tm.T == 400 and tm.depth == 3
    assert tm.s == (2.0, 3.0, 4.0) and tm.s_norm == 1.5
    assert tm.hypervector_size == 64 and tm.hypervector_bits == 3
    assert tm.one_hot is True and tm.message_size == 512
    assert tm.max_included_literals == 5
    assert tm.task == "regression" and tm.reg_mode == "bins" and tm.n_bins == 25
    assert tm.seed == 99
    with pytest.raises(AssertionError):
        GraphTM(task="ranking")
    with pytest.raises(AssertionError):
        GraphTM(n_clauses=0)
    with pytest.raises(AssertionError):
        GraphTM(depth=0)
    with pytest.raises(AssertionError):
        GraphTM(s=0.5)  # 1/s > 1 feedback probability
    with pytest.raises(AssertionError):
        GraphTM(s=(1.0, 2.0), depth=3)


def test_kernel_strings_embedded():
    for k in ("code_header", "code_update", "code_evaluate", "code_prepare",
              "code_transform", "code_clauses"):
        src = getattr(gts, k)
        assert isinstance(src, str) and len(src) > 100
    assert "regression_select_updates" in gts.code_evaluate
    assert "prepare_regression" in gts.code_prepare
    assert "__global__ void calculate_messages" in gts.code_evaluate
    assert "__global__ void update(" in gts.code_update


def test_coerce_graphs_dict_and_plain_format():
    vocab = mg.build_symbol_vocab(["CCO"])
    dicts = mg.molecules_to_graph_json(["CCO", "c1ccccc1O"], vocab)
    d0 = dicts[0]
    assert set(d0) >= {"name", "nodes", "edges", "vocab"}
    assert all({"id", "symbols"} <= set(n) for n in d0["nodes"])
    assert all({"src", "dst", "edge_type"} <= set(e) for e in d0["edges"])
    # dict and PlainGraph inputs coerce to the same node counts (native Graphs)
    plain = mg.molecules_to_plain_graphs(["CCO", "c1ccccc1O"], vocab)
    g1 = _coerce_graphs(dicts)
    g2 = _coerce_graphs(plain)
    assert list(g1.number_of_graph_nodes) == list(g2.number_of_graph_nodes) == [3, 7]
    assert g1.X.shape[0] == g2.X.shape[0]


def test_coerce_graphs_smiles_and_passthrough():
    vocab = mg.build_symbol_vocab(["CCO"])
    g1 = _coerce_graphs(["CCO"], vocab=vocab)
    assert _coerce_graphs(g1) is g1  # native objects pass through
    with pytest.raises(ValueError):
        _coerce_graphs([])
    with pytest.raises(TypeError):
        _coerce_graphs([12345])


def test_cuda_guard_without_fit():
    tm = GraphTM(n_clauses=8, epochs=1)
    if not gts.CUDA_OK:
        with pytest.raises(RuntimeError):
            tm.fit(["CCO"], [1], vocab=mg.build_symbol_vocab(["CCO"]))


# ---------------------------------------------------------------- GPU tests

def _gpu():
    return gts.CUDA_OK


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_classification_toy_learns():
    rng = np.random.default_rng(5)
    smi, y = [], []
    for _ in range(240):
        x1 = "C" if rng.random() < 0.5 else "N"
        x2 = "C" if rng.random() < 0.5 else "N"
        smi.append(x1 + x2)
        y.append(0 if x1 == x2 else 1)
    vocab = mg.build_symbol_vocab(smi)
    y = np.array(y)
    tr, te = slice(0, 200), slice(200, 240)
    tm = GraphTM(n_clauses=100, T=200, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="classification", seed=42)
    tm.fit(np.array(smi)[tr], y[tr], vocab=vocab)
    pred = tm.predict(np.array(smi)[te])
    assert (pred == y[te]).mean() > 0.9


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_regression_mean_beats_baseline():
    # deterministic CHNO chain pool: MolWt is a near-exact function of the
    # atom inventory the graph encodes; the 'mean' (RTM vote-sum) head must
    # beat a constant mean predictor.
    pool = []
    for c in range(1, 12):
        for n in range(0, 5):
            for o in range(0, 5):
                smi = "C" * c + "N" * n + "O" * o
                m = Chem.MolFromSmiles(smi)
                if m is not None and m.GetNumAtoms() == c + n + o:
                    pool.append(Chem.MolToSmiles(m))
    pool = sorted(set(pool))
    assert len(pool) >= 240, f"pool too small: {len(pool)}"
    rng = np.random.default_rng(3)
    rng.shuffle(pool)
    tr, te = np.array(pool[:180]), np.array(pool[180:240])
    ytr = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in tr])
    yte = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in te])
    tm = GraphTM(n_clauses=500, T=1000, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="regression", reg_mode="mean",
                 seed=42)
    tm.fit(tr, ytr, vocab=mg.build_symbol_vocab(list(tr)))
    pred = tm.predict(te)
    mae = float(np.abs(pred - yte).mean())
    base = float(np.abs(ytr.mean() - yte).mean())
    assert mae < base


@ pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_regression_bins_shapes():
    # bins head: shape + monotone-CDF plumbing (no quality claim; quality
    # sweeps live in the pilot logs).
    smi = np.array(_toy_smiles(120))
    y = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in smi])
    tm = GraphTM(n_clauses=100, T=500, s=1.0, depth=1, epochs=5,
                 max_included_literals=8, task="regression", reg_mode="bins",
                 n_bins=5, seed=1)
    tm.fit(smi, y, vocab=mg.build_symbol_vocab(list(smi)))
    pred = tm.predict(smi[:20])
    assert pred.shape == (20,)
    assert np.all(np.isfinite(pred))
    assert y.min() - 1 <= pred.min() and pred.max() <= y.max() + 1
