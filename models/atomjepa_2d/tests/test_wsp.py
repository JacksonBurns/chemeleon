# Copyright (c) 2026 Jackson Burns. MIT license.
"""WSP phase-I diagnostics tests (CPU). No GPU, no proxy evals.

Covers scripts/wsp_diagnostics.py:
  * D1 tensor stats: keys, shapes, sane ranges (entropy effective rank).
  * D2 feature-column indexing on a MOCK state dict with a known atom-block
    layout (cols 0:52 = x_v side of cat(x_v, m_v)).
  * D3 probe pipeline on a 500-molecule synthetic corpus (small encoder):
    encode_pool -> npz cache -> ridge_probes returns finite R^2 per prop;
    plus a linear-target recovery sanity probe.
  * strict-load identity of the archived encoder ckpt (skip if absent).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import torch

MODELS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODELS))

import scripts.wsp_diagnostics as wd  # noqa: E402

# --------------------------------------------------------------------------- #
# D1 — tensor stats
# --------------------------------------------------------------------------- #
def test_tensor_stats_keys_and_ranges():
    rng = np.random.default_rng(0)
    W = rng.normal(0, 0.05, size=(128, 64))
    s = wd.tensor_stats(W, "W_test")
    assert s["shape"] == [128, 64]
    for k in ("frobenius", "spectral", "effective_rank", "condition_number",
              "row_norm_mean", "row_norm_median", "col_norm_mean",
              "n_dead_rows", "n_dead_cols"):
        assert k in s
    # entropy effective rank is in [1, min(rows, cols)]
    assert 1.0 <= s["effective_rank"] <= 64.0
    assert s["spectral"] >= 0 and s["condition_number"] >= 1.0
    assert s["row_norm_median"] > 0
    # identity matrix -> full effective rank, condition number 1
    sI = wd.tensor_stats(np.eye(16), "I")
    assert abs(sI["effective_rank"] - 16.0) < 1e-6
    assert sI["condition_number"] == pytest.approx(1.0)


def test_d1_on_encoder_shapes():
    from chemprop.nn import BondMessagePassing
    torch.manual_seed(0)
    ref = BondMessagePassing(d_v=wd.D_V, d_e=wd.D_E, d_h=wd.D_H,
                             depth=wd.DEPTH, bias=False)
    stats = wd.run_d1(ref.state_dict())
    assert set(stats) == {"W_i", "W_h", "W_o"}
    assert stats["W_i"]["shape"] == [wd.D_H, wd.D_V + wd.D_E]
    assert stats["W_h"]["shape"] == [wd.D_H, wd.D_H]
    assert stats["W_o"]["shape"] == [wd.D_H, wd.D_V + wd.D_H]
    for t in stats.values():
        assert 1.0 <= t["effective_rank"] <= min(t["shape"]) + 1e-6
        assert t["condition_number"] >= 1.0


# --------------------------------------------------------------------------- #
# D2 — feature-column indexing on a mock state dict
# --------------------------------------------------------------------------- #
def test_atom_feature_columns_mock_state_dict():
    """Mock W_o: atom cols (0:52) zero / hidden ones -> ratio 0; atom=2 /
    hidden=1 -> ratio 2 (the indexing convention cat(x_v, m_v) is the point)."""
    Wo = np.zeros((wd.D_H, wd.D_V + wd.D_H))
    Wo[:, wd.D_V:] = 1.0
    d2 = wd.atom_feature_columns(Wo)
    assert d2["mean_abs_atom"] == pytest.approx(0.0)
    assert d2["mean_abs_hidden"] == pytest.approx(1.0)
    assert d2["global_ratio"] == pytest.approx(0.0)
    assert d2["n_rows_ratio_lt_0p1"] == wd.D_H
    assert d2["atom_cols"] == "0:52" and d2["hidden_cols"] == "52:2100"

    Wo2 = np.zeros((wd.D_H, wd.D_V + wd.D_H))
    Wo2[:, :wd.D_V] = 2.0
    Wo2[:, wd.D_V:] = 1.0
    d2b = wd.atom_feature_columns(Wo2)
    assert d2b["global_ratio"] == pytest.approx(2.0)
    assert d2b["per_row_ratio_mean"] == pytest.approx(2.0)
    assert d2b["n_rows_ratio_lt_0p1"] == 0


def test_literal_slice_columns_on_mock():
    Wo = np.zeros((wd.D_H, wd.D_V + wd.D_H))
    Wo[:, 2048:2100] = 3.0   # the task-literal last-52-of-the-2100 block
    Wo[:, :2048] = 1.0
    lit = wd.literal_slice_columns(Wo)
    assert lit["mean_a"] == pytest.approx(3.0)
    assert lit["mean_b"] == pytest.approx(1.0)
    assert lit["global_ratio"] == pytest.approx(3.0)


# --------------------------------------------------------------------------- #
# D3 — probe pipeline on a 500-molecule synthetic fixture
# --------------------------------------------------------------------------- #
SMALL = ["CCO", "c1ccccc1", "CC(=O)O", "CCNCC", "c1ccc2ccccc2c1", "CCCO",
         "CC(C)C", "C1CCCCC1", "c1ccncc1", "CC(=O)OC", "ClCCl", "FC(F)F",
         "C(C(=O)O)N", "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "OCCO", "CCBr",
         "CCCl", "c1ccc(O)ccO", "Nc1ccccc1", "CC(=O)Nc1ccc(O)cc1"]


def _synthetic_corpus_file(tmp_path, n=500):
    """Deterministic 500-SMILES corpus: random bases + methyl tails so MW /
    ring / HBD-HBA / halogen counts vary."""
    rng = np.random.default_rng(7)
    smis = []
    for _ in range(n):
        base = SMALL[int(rng.integers(0, len(SMALL)))]
        tail = "C" * int(rng.integers(0, 5))
        smis.append(base + tail)
    p = tmp_path / "synthetic.smiles"
    p.write_text("\n".join(smis) + "\n")
    return p


def test_probe_pipeline_end_to_end(tmp_path):
    """encode_pool (RIGR featurizer, small frozen encoder, batched) -> npz
    cache with row-aligned descriptors -> ridge_probes finite R^2 per prop."""
    from chemprop.nn import BondMessagePassing
    torch.manual_seed(3)
    enc = BondMessagePassing(d_v=wd.D_V, d_e=wd.D_E, d_h=64, depth=2,
                             bias=False)
    enc.eval()
    corpus = _synthetic_corpus_file(tmp_path, 500)

    orig_load = wd.load_encoder
    wd.load_encoder = lambda path=None: enc
    try:
        cache = tmp_path / "emb.npz"
        meta = wd.encode_pool(cache, tmp_path / "fake.pt", n_mols=500,
                              batch=32, seed=1, corpus=str(corpus))
    finally:
        wd.load_encoder = orig_load

    assert meta["n_final"] >= 350
    z = np.load(cache)
    X = z["X"]
    assert X.shape == (meta["n_final"], 64)
    assert X.dtype == np.float32
    props = {k: z[k] for k in wd.PROPS}
    assert all(v.shape == (meta["n_final"],) for v in props.values())
    r2 = wd.ridge_probes(X, props, n_test=min(100, meta["n_final"] // 5))
    assert set(r2) == set(wd.PROPS)
    for v in r2.values():
        assert np.isfinite(v["r2_test"])
        assert wd.ALPHAS[0] <= v["alpha"] <= wd.ALPHAS[-1]
    # cache reuse path
    meta2 = wd.encode_pool(cache, tmp_path / "fake.pt", n_mols=500,
                           batch=32, seed=1, corpus=str(corpus))
    assert meta2["n_final"] == meta["n_final"]


def test_ridge_recovers_linear_target():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, 32))
    w = rng.normal(size=32)
    y = X @ w + 0.01 * rng.normal(size=600)
    out = wd.ridge_probes(X, {"lin": y}, n_test=120)
    assert out["lin"]["r2_test"] > 0.99


def test_descriptors_shapes_and_halogen():
    from rdkit import Chem
    mols = [Chem.MolFromSmiles(s) for s in ("CCl", "CF", "c1ccccc1")]
    mols.append(None)                       # unparseable entries are skipped
    props, keep = wd.descriptors(mols)
    assert keep == [0, 1, 2]
    assert props["NumHalogenAtoms"].tolist() == [1.0, 1.0, 0.0]
    assert props["ExactMolWt"].shape == (3,)
    for v in props.values():
        assert np.isfinite(v).all()


def test_sample_smiles_reservoir():
    p = Path("/tmp/_wsp_test_corpus.smiles")
    lines = [f"C{'C' * (i % 7)}O" for i in range(2000)]
    p.write_text("\n".join(lines) + "\n")
    try:
        got = wd.sample_smiles(str(p), 100, seed=5)
        assert len(got) == 100
        assert set(got) <= set(lines)
        got2 = wd.sample_smiles(str(p), 100, seed=5)
        assert got == got2                     # deterministic
        assert wd.sample_smiles(str(p), 100, seed=6) != got
    finally:
        p.unlink(missing_ok=True)


# --------------------------------------------------------------------------- #
# ckpt strict-load identity (skip cleanly if the archive is absent)
# --------------------------------------------------------------------------- #
def test_archived_encoder_strict_loads():
    if not wd.CKPT.exists():
        pytest.skip("archived encoder ckpt not on disk")
    enc = wd.load_encoder()
    sd = enc.state_dict()
    assert set(sd) == {"W_i.weight", "W_h.weight", "W_o.weight", "W_o.bias"}
    assert sd["W_i.weight"].shape == (wd.D_H, wd.D_V + wd.D_E)
    assert sd["W_h.weight"].shape == (wd.D_H, wd.D_H)
    assert sd["W_o.weight"].shape == (wd.D_H, wd.D_V + wd.D_H)


def test_d4_tabulates_benchmarks():
    if not (wd.SWEEP / "winloss.json").exists():
        pytest.skip("sweep_joint_full not on disk")
    d4 = wd.run_d4()
    assert set(d4) == set(wd.D4_BENCH)
    for b, e in d4.items():
        assert len(e["ego_per_seed"]) == 5
        assert "CheMeleon" in e and "Chemprop" in e
        assert np.isfinite(e["ego_mean"])
