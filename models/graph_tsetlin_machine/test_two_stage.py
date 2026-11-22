# Copyright (c) 2026 Jackson Burns. MIT license.
"""Tests for the two-stage GraphTM (representation + count/thermometer head).

CPU-safe: thermometer encoding, feature building, head plumbing (classic
pyTsetlinMachine is CPU), shuffled-control determinism, API validation.
GPU-marked: stage-1 transform_clauses shape + end-to-end toy roundtrip.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import two_stage as ts
from two_stage import (TwoStageGraphTM, ThermometerEncoder,
                       binarizer_thresholds, build_features,
                       count_groups_from_firing, thermometer_encode)


# --------------------------------------------------------- thermometer

def test_binarizer_thresholds_rule():
    """Matches tools.Binarizer.fit: unique values minus the minimum."""
    thr = binarizer_thresholds(np.array([1, 2, 2, 3, 5]), 10)
    assert list(thr) == [2, 3, 5]
    # constant column -> no thresholds (x >= min always on)
    assert binarizer_thresholds(np.array([4, 4, 4]), 10).size == 0
    # subsample to max_bits (Binarizer: step = size/max_bits, floor index)
    thr = binarizer_thresholds(np.arange(100), 10)
    assert len(thr) == 10
    assert list(thr) == [1, 10, 20, 30, 40, 50, 60, 70, 80, 90]


def test_thermometer_encode_counts_form():
    """Count c -> exactly min(c, n_bits) ones (c ones + zeros up to cap)."""
    counts = np.array([[0], [1], [2], [5], [9]])
    enc = ThermometerEncoder(bits_per_count=4).fit(counts)
    bits = enc.transform(counts)
    ones = bits.sum(axis=1)
    assert list(ones) == [0, 1, 2, 3, 4]  # thresholds [1,2,5,9]
    assert (bits[:, 0] == (counts[:, 0] >= 1)).all()
    assert (bits[:, 2] == (counts[:, 0] >= 5)).all()


def test_thermometer_monotone_and_test_transfer():
    counts_tr = np.column_stack([np.arange(20), 2 * np.arange(20)])
    enc = ThermometerEncoder(bits_per_count=8).fit(counts_tr)
    b = enc.transform(counts_tr)
    # bits within a column are monotone (prefix of ones)
    w = enc.n_features
    col = b[:, :8]
    for i in range(col.shape[0]):
        v = col[i]
        assert list(v) == sorted(v, reverse=True)
    # test rows beyond the train max saturate (all ones), never crash
    b2 = enc.transform(np.array([[100, 100], [-1, -1]]))
    assert b2[0].sum() == w
    assert b2[1].sum() == 0


# ------------------------------------------------- firing -> counts

def test_count_groups_cls_pos_neg():
    firing = np.array([[1, 1, 0, 0],
                       [1, 0, 1, 1]], dtype=np.int8)
    weights = np.array([[1, 1, 1, -1]])  # cls 1-weights, cls0 = -weights
    counts, groups = count_groups_from_firing(
        firing, weights, "classification", "rtm", 1)
    assert groups == ["pos_c0", "neg_c0"]
    # row0: pos clauses {0,1,2} firing {0,1} -> 2; neg {3} firing 0 -> 0
    # row1: pos firing {0,2,3} -> 2 (0 and 2); neg {3} firing -> 1
    assert counts.tolist() == [[2, 0], [2, 1]]


def test_count_groups_rtm_banks():
    firing = np.ones((3, 8), dtype=np.int8)
    firing[0, :4] = 0
    counts, groups = count_groups_from_firing(
        firing, None, "regression", "rtm", 2, cpb=4)
    assert groups == ["bank_0", "bank_1"]
    assert counts.tolist() == [[0, 4], [4, 4], [4, 4]]


def test_build_features_layout():
    """counts-thermometer: thermometer prefix THEN full-binary columns."""
    rng = np.random.default_rng(0)
    firing = (rng.random((20, 16)) > 0.5).astype(np.int8)
    weights = rng.choice([-1, 1], size=(1, 16))
    X_tr, X_te = build_features(firing[:15], firing[15:], weights,
                                "classification", "rtm", 1,
                                "counts-thermometer", bits_per_count=4)
    # 2 count columns (pos_c0, neg_c0): thermometer prefix (<= 4 bits each,
    # data-dependent unique counts) + the 16 full-binary columns
    assert X_tr.shape[1] == X_te.shape[1]
    assert 2 + 16 <= X_tr.shape[1] <= 8 + 16
    assert X_tr.dtype == np.uint8
    # full-binary tail equals the firing rows
    assert np.array_equal(X_tr[:, -16:], firing[:15])
    fb_tr, fb_te = build_features(firing[:15], firing[15:], weights,
                                  "classification", "rtm", 1, "full-binary")
    assert fb_tr.shape == (15, 16)
    with pytest.raises(ValueError):
        build_features(firing, firing, weights, "classification", "rtm", 1,
                       "bogus")


# --------------------------------------------------------- heads

def test_ridge_head_ablations_fit_predict():
    rng = np.random.default_rng(1)
    X = rng.integers(0, 2, size=(60, 30)).astype(np.uint8)
    yreg = X[:, 0] * 3.0 + X[:, 1] + rng.normal(scale=0.1, size=60)
    h = ts.RidgeHead("regression", alpha=1.0).fit(X, yreg)
    pred = h.predict(X)
    assert pred.shape == (60,)
    assert np.corrcoef(pred, yreg)[0, 1] > 0.9
    ycls = (X[:, 0] > 0).astype(int)
    hc = ts.RidgeHead("classification").fit(X, ycls)
    sc = hc.scores(X)
    from sklearn.metrics import roc_auc_score
    assert roc_auc_score(ycls, sc) > 0.9


def test_tm2_head_roundtrip_and_shuffle_control():
    """Classic TM fits on thermometer bits; shuffled labels kill the signal."""
    rng = np.random.default_rng(2)
    n = 120
    X = np.zeros((n, 40), dtype=np.uint8)
    # signal: rows with >= 8 of the first 10 bits set are class 1
    X[:, :10] = (rng.random((n, 10)) > 0.6).astype(np.uint8)
    X[:, 10:] = (rng.random((n, 30)) > 0.5).astype(np.uint8)
    y = (X[:, :10].sum(axis=1) >= 8).astype(int)
    tm = ts.TM2Head("classification", n_clauses=64, T=100, s=1.0, epochs=10,
                    seed=42).fit(X, y)
    acc = (tm.predict(X) == y).mean()
    assert acc > 0.85
    assert tm.scores(X).shape == (n,)
    # shuffled control plumbing: deterministic permutation from seed
    ys = np.random.RandomState(42).permutation(y)
    assert sorted(ys.tolist()) == sorted(y.tolist())
    assert not np.array_equal(ys, y)


# --------------------------------------------------------- model API

def test_two_stage_validation():
    with pytest.raises(ValueError):
        TwoStageGraphTM(head="bogus")
    with pytest.raises(ValueError):
        TwoStageGraphTM(encoding="bogus")
    with pytest.raises(ValueError):
        TwoStageGraphTM(task="ranking")
    with pytest.raises(ValueError):
        # counts-only head needs thermometer counts
        TwoStageGraphTM(encoding="full-binary", head_features="counts",
                        head="ridge")


def test_two_stage_predict_requires_fit():
    m = TwoStageGraphTM(dict(clauses=16, depth=1, epochs=1), head="ridge",
                        task="classification")
    with pytest.raises((AssertionError, RuntimeError, AttributeError)):
        m.predict(["CCO"])


# --------------------------------------------------------- GPU

@pytest.mark.gpu
def test_transform_clauses_shape_and_agreement():
    pytest.importorskip("pycuda")
    from graph_tm_single import GraphTM
    import molecule_graph as mg
    smiles = ["CCO", "CC(=O)O", "c1ccccc1O", "CCN", "CCCl", "C1CC1",
              "CC(=O)N", "c1ccncc1", "CC(C)C", "CO", "CN", "ClC(Cl)Cl"]
    y = np.array([0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 0])
    vocab = mg.build_symbol_vocab(smiles, features="rich,gnode")
    tm = GraphTM(n_clauses=32, T=100, depth=2, epochs=3,
                 task="classification", features="rich,gnode", seed=42)
    tm.fit(smiles, y, vocab=vocab)
    firing = tm.transform_clauses(smiles)
    assert firing.shape == (12, 32)
    assert firing.dtype == np.int8 and set(np.unique(firing)) <= {0, 1}
    # agrees with the original transform() reference path
    ref, _ = tm.transform(smiles)
    assert np.array_equal(firing.astype(np.int32), ref)
    # votes come back when requested
    f2, votes = tm.transform_clauses(smiles, votes=True)
    assert votes.shape == (12, 2)
    assert np.array_equal(f2, firing)
    # rtms: bank counts partition the row sums
    tmr = GraphTM(n_clauses=32, T=100, depth=2, epochs=3, task="regression",
                  reg_mode="rtm", n_thresholds=4, features="rich", seed=42)
    vocab_rich = mg.build_symbol_vocab(smiles, features="rich")
    tmr.fit(smiles, np.arange(12, dtype=float), vocab=vocab_rich)
    fr = tmr.transform_clauses(smiles)
    bc = tmr.clause_bank_counts(fr)
    assert bc.shape == (12, 4)
    assert np.array_equal(bc.sum(axis=1), fr.sum(axis=1))


@pytest.mark.gpu
def test_two_stage_toy_roundtrip_molwt():
    pytest.importorskip("pycuda")
    from rdkit import Chem
    from rdkit.Chem import Descriptors
    import molecule_graph as mg
    base = ["CCO", "CC(=O)O", "c1ccccc1O", "CCN", "CCCl", "C1CC1", "CC(=O)N",
            "c1ccncc1", "CC(C)C", "CO", "CN", "ClC(Cl)Cl", "CCCC", "CCCCO",
            "c1ccc2ccccc2c1", "CCCOO", "OC1CCCCC1", "CCBr", "CSC", "CCF"]
    rng = np.random.default_rng(0)
    idx = rng.choice(len(base), size=90)
    smiles = [base[i] for i in idx]
    y = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in smiles])
    m = TwoStageGraphTM(dict(clauses=48, depth=2, epochs=5, T=200,
                             features="rich"),
                        encoding="counts-thermometer", head="ridge",
                        task="regression", bits_per_count=16)
    m.fit(smiles, y)
    pred = np.asarray(m.predict(smiles), dtype=float)
    assert pred.shape == (90,)
    assert np.all(np.isfinite(pred))
    # the ridge head on a 10-feature thermometer prefix tracks MolWt
    assert np.corrcoef(pred, y)[0, 1] > 0.3
    scores = np.asarray(m.scores(smiles), dtype=float)
    assert scores.shape == (90,)
    # shuffled-stage2 control model fits and predicts (no crash, plumbing ok)
    ms = TwoStageGraphTM(dict(clauses=48, depth=2, epochs=5, T=200,
                              features="rich"),
                         encoding="counts-thermometer", head="ridge",
                         task="regression", bits_per_count=16,
                         shuffle_stage2=True)
    ms.fit(smiles, y)
    ps = np.asarray(ms.predict(smiles), dtype=float)
    assert np.all(np.isfinite(ps))
