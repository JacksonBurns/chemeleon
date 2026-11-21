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


# ------------------------------------------------------- preset feature specs

def test_features_accepts_preset_specs():
    """GraphTM(features=...) accepts preset spec strings (validated +
    normalized through molecule_graph.resolve_features); the encoder path
    handles the enlarged vocab and composed edge types without CUDA."""
    spec = "basic,rich,xtra1,xtra2,ringsz,bondx"
    tm = GraphTM(n_clauses=16, epochs=1, features=spec)
    assert tm.features == spec
    with pytest.raises(ValueError):
        GraphTM(features="basic,bogus")
    smiles = ["CC(=O)Oc1ccccc1C(=O)O", "C/C=C/C[C@H](C)O", "c1ccc2ccccc2c1"]
    vocab = mg.build_symbol_vocab(smiles, features=spec)
    assert len(vocab) > len(mg.build_symbol_vocab(smiles, features="rich"))
    g = _coerce_graphs(smiles, vocab=vocab, features=spec,
                       hypervector_size=256, hypervector_bits=2)
    assert set(vocab) <= set(g.symbol_id)
    assert g.hypervector_size == 256
    assert len(g.edge_type_id) >= 2  # bondx composes multiple edge types
    assert all(et.startswith("BD_") for et in g.edge_type_id)
    # init_with reuses train symbol ids (train/test consistency)
    g2 = _coerce_graphs(["CCO"], init_with=g, features=spec)
    assert g2.symbol_id == g.symbol_id


def test_features_legacy_values_still_work():
    """Legacy plain strings 'basic'/'rich' remain valid GraphTM features."""
    for f in ("basic", "rich"):
        tm = GraphTM(features=f)
        assert tm.features == f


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


@pytest.mark.gpu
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


# ------------------------------------------------------- CPU: RTM semantics

def test_rtm_threshold_grid_construction():
    """G6: tau_0 = 0, grid strictly increasing, spacing T/K, tau_K-1 < T."""
    taus = gts.build_threshold_grid(1000, 16)
    assert taus.shape == (16,) and taus.dtype == np.int32
    assert taus[0] == 0
    assert np.all(np.diff(taus) > 0)
    assert taus[-1] < 1000
    np.testing.assert_allclose(np.diff(taus), 1000 / 16.0, atol=1)
    with pytest.raises(AssertionError):
        gts.build_threshold_grid(1000, 0)
    # K=1 degenerates to the single-output plain target
    assert list(gts.build_threshold_grid(500, 1)) == [0]


def test_rtm_hinge_targets():
    """G6: target_ij == max(y_i - tau_j, 0), monotone decreasing in j."""
    taus = gts.build_threshold_grid(100, 5)          # [0, 20, 40, 60, 80]
    ys = np.array([0, 15, 50, 100])
    Y = gts.build_hinge_targets(ys, taus)
    assert Y.shape == (4, 5)
    for i, yv in enumerate(ys):
        for j, tau in enumerate(taus):
            assert Y[i, j] == max(int(yv) - int(tau), 0), (i, j)
    assert np.all(np.diff(Y, axis=1) <= 0)  # decreasing in tau


def test_rtm_clip_bounds_and_composite():
    """G6: per-output clip = T - tau_j (= target bound (y-tau_j)^+ <= T-tau_j);
    the composite of perfect hinge scores equals g(y) = mean_j (y-tau_j)^+
    and rtm_inverse recovers the label; over-votes saturate at g(T)."""
    T, K = 1000, 16
    taus = gts.build_threshold_grid(T, K)
    clips = T - taus
    assert clips[0] == T and clips[-1] == T - taus[-1] > 0
    y_scaled = 640
    perfect = np.maximum(y_scaled - taus, 0).astype(np.float64)[None, :]
    comp = gts.rtm_composite(perfect, taus, clips)
    g_expected = np.mean(np.maximum(y_scaled - taus, 0))
    assert abs(float(comp[0]) - g_expected) < 1e-9
    inv = gts.rtm_inverse(comp, T, taus)
    assert abs(float(inv[0]) - y_scaled) < 2.0, inv
    # over-votes clip at T - tau_j: composite saturates at g(T); inverse caps
    over = (clips.astype(np.float64) + 5000.0)[None, :]
    comp = gts.rtm_composite(over, taus, clips)
    assert abs(float(comp[0]) - gts.rtm_g_curve(T, taus)[1][-1]) < 1e-9
    assert abs(float(gts.rtm_inverse(comp, T, taus)[0]) - T) < 1.0
    # under-votes clip at 0 -> composite 0 -> inverse y = 0
    comp = gts.rtm_composite(np.full((1, K), -500.0), taus, clips)
    assert float(comp[0]) == 0.0
    assert float(gts.rtm_inverse(comp, T, taus)[0]) == 0.0
    # monotone: g is strictly increasing in y
    ys, g = gts.rtm_g_curve(T, taus)
    assert np.all(np.diff(g) > 0)


def test_rtm_param_plumbing_and_kernel_strings():
    """G6: n_thresholds/reg_mode='rtm' plumbing + kernel wiring."""
    tm = GraphTM(task="regression", reg_mode="rtm", n_thresholds=7,
                 n_clauses=500, T=350)
    assert tm.reg_mode == "rtm" and tm.n_thresholds == 7
    assert "regression_evaluate" in gts.code_evaluate
    assert "clauses_per_bank" in gts.code_evaluate
    assert "reg_clip" in gts.code_evaluate
    # clause bank + target indexing: bank = clause/cpb, target y[i*K + bank]
    assert "clause/clauses_per_bank" in gts.code_evaluate
    assert "y[example*CLASSES + bank]" in gts.code_evaluate
    # prepare_regression initializes weights = 1 for EVERY output
    assert "for (unsigned long long class_id = 0; class_id < CLASSES; ++class_id)" \
        in gts.code_prepare
    with pytest.raises(AssertionError):
        GraphTM(task="regression", reg_mode="hinge")


def test_rtm_scale_y():
    y = np.array([1.0, 2.5, 10.0])
    s = gts._scale_y(y, 1.0, 10.0, 1000)
    assert list(s) == [0, round(1.5 / 9 * 1000), 1000]
    assert list(gts._scale_y(y, 5.0, 5.0, 1000)) == [0, 0, 0]


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_full_feature_spec_trains():
    """End-to-end fit/predict with the full preset union (incl. bondx
    composed edge types + enlarged symbol vocab): must learn the XOR toy."""
    spec = "basic,rich,xtra1,xtra2,ringsz,bondx"
    rng = np.random.default_rng(5)
    smi, y = [], []
    for _ in range(240):
        x1 = "C" if rng.random() < 0.5 else "N"
        x2 = "C" if rng.random() < 0.5 else "N"
        smi.append(x1 + x2)
        y.append(0 if x1 == x2 else 1)
    y = np.array(y)
    tr, te = slice(0, 200), slice(200, 240)
    vocab = mg.build_symbol_vocab(list(smi[tr]), features=spec)
    tm = GraphTM(n_clauses=100, T=200, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="classification",
                 features=spec, seed=42)
    tm.fit(np.array(smi)[tr], y[tr], vocab=vocab)
    pred = tm.predict(np.array(smi)[te])
    assert (pred == y[te]).mean() > 0.9


@pytest.mark.gpu
@pytest.mark.skipif(not _gpu(), reason="no CUDA device/pycuda")
def test_gpu_regression_rtm_head_learns():
    """RTM threshold head on a CHNO-chain MolWt pool: predictions must span
    a wide fraction of the label range (no mean-collapse) and beat the
    constant-mean predictor on the test split."""
    pool = []
    for c in range(1, 12):
        for n in range(0, 5):
            for o in range(0, 5):
                smi = "C" * c + "N" * n + "O" * o
                m = Chem.MolFromSmiles(smi)
                if m is not None and m.GetNumAtoms() == c + n + o:
                    pool.append(Chem.MolToSmiles(m))
    pool = sorted(set(pool))
    rng = np.random.default_rng(3)
    rng.shuffle(pool)
    tr, te = np.array(pool[:180]), np.array(pool[180:240])
    ytr = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in tr])
    yte = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in te])
    tm = GraphTM(n_clauses=500, T=1000, s=1.0, depth=2, epochs=25,
                 max_included_literals=8, task="regression", reg_mode="rtm",
                 n_thresholds=16, seed=42)
    tm.fit(tr, ytr, vocab=mg.build_symbol_vocab(list(tr)))
    pred = tm.predict(te)
    mae = float(np.abs(pred - yte).mean())
    base = float(np.abs(ytr.mean() - yte).mean())
    span = float(np.ptp(pred)) / float(np.ptp(yte))
    assert span > 0.4, f"predictions collapsed: pred range {np.ptp(pred):.1f}"
    assert mae < base, f"mae {mae:.1f} vs baseline {base:.1f}"
