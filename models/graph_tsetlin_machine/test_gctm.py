# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU-safe GCTM tests: grid encoding (shape/determinism/pad), thermometer
node features, kernel-exact window encoding, transform/pooling shapes,
toy API roundtrip (cls + reg), shuffled-label plumbing, interpretability.

All tiny (max_nodes<=14, few clauses) — the whole file runs in seconds.
"""
from __future__ import annotations

import numpy as np
import pytest

from gctm import (
    DONT_CARE,
    GCTM,
    GridEncoder,
    GridFeatureVocab,
    cap_nodes,
    clause_fire_windows,
    encode_packed,
)
from pyTsetlinMachine.tm import MultiClassConvolutionalTsetlinMachine2D

SMALL = ["CCO", "c1ccccc1C(=O)O", "CC(=O)Oc1ccccc1C(=O)O",
         "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "CCN(CC)CC", "O=S(=O)(O)O"]


def _enc(max_nodes=16):
    return GridEncoder(max_nodes=max_nodes, fit_budget_s=1e12).fit(SMALL)


# ---------------------------------------------------------------------------
# grid encoding
# ---------------------------------------------------------------------------

def test_grid_shape_square_and_values():
    """Grids are square uint8, values subset {0,1,2}, adjacency block first."""
    enc = _enc()
    X, keep = enc.encode_all(SMALL)
    assert keep.all()
    n, H, W = X.shape
    assert H == W == enc.S
    assert X.dtype == np.uint8
    assert set(np.unique(X)).issubset({0, 1, 2})
    # S = W_nodes + F + B (rows stack, square stride)
    F = enc.vocab.n_rows
    assert enc.S == enc.n_nodes + F + len(enc.bond_list)


def test_grid_determinism_and_pad():
    """Same molecule -> same grid; columns beyond the node count of a small
    graph are DON'T_CARE pads; adjacency is the bond matrix permuted to the
    canonical node order (symmetric, zero diagonal)."""
    from rdkit import Chem
    enc = _enc()
    a = enc.encode_one("CCO")
    b = enc.encode_one("CCO")
    assert np.array_equal(a, b)
    # 3 atoms kept -> cols [3:] are pad (2) in the node-block row band
    n, W = 3, enc.n_nodes
    assert np.all(a[:n, n:W] == DONT_CARE)
    adj = a[:n, :n]
    assert np.array_equal(adj, adj.T)
    assert np.all(np.diag(adj) == 0)
    # adjacency == bond matrix restricted to the kept node order
    mol = Chem.MolFromSmiles("CCO")
    idx = cap_nodes(mol, enc.cap)
    pos = {k: i for i, k in enumerate(idx)}
    expect = np.zeros((3, 3), dtype=np.uint8)
    for bd in mol.GetBonds():
        u, v = pos[bd.GetBeginAtomIdx()], pos[bd.GetEndAtomIdx()]
        expect[u, v] = expect[v, u] = 1
    assert np.array_equal(adj, expect)
    # feature block: the O column has the Z8 row set
    names = enc.vocab.row_names()
    ocol = [i for i, k in enumerate(idx)
            if mol.GetAtomWithIdx(k).GetSymbol() == "O"][0]
    zrow = names.index("Z8")
    assert a[W + zrow, ocol] == 1


def test_canonical_order_cap_deterministic():
    """cap_nodes: sorted by canonical rank, capped subgraph, deterministic."""
    from rdkit import Chem
    from rdkit.Chem.rdmolfiles import CanonicalRankAtoms
    m = Chem.MolFromSmiles("CCCCCCCCCCCCCCCCCCCC")  # 20 carbons
    sel = cap_nodes(m, 8)
    assert len(sel) == 8
    assert sel == cap_nodes(m, 8)                      # deterministic
    ranks = CanonicalRankAtoms(m, breakTies=True)
    assert [ranks[i] for i in sel] == sorted(ranks[i] for i in sel)
    # under cap: everything, in canonical rank order
    m2 = Chem.MolFromSmiles("CCO")
    sel2 = cap_nodes(m2, 8)
    r2 = CanonicalRankAtoms(m2, breakTies=True)
    assert sorted(sel2) == [0, 1, 2]
    assert [r2[i] for i in sel2] == sorted(r2)
    # disconnected graphs: largest component kept
    m3 = Chem.MolFromSmiles("CCCCC.CCC")
    sel3 = cap_nodes(m3, 8)
    assert sorted(sel3) == [0, 1, 2, 3, 4]             # 5-atom chain wins


def test_thermometer_node_features():
    """Degree/H/ring ladders monotone and correct on known atoms."""
    from rdkit import Chem
    v = GridFeatureVocab().fit(["CCO", "c1ccccc1"])
    names = dict(zip(v.row_names(), range(len(v.row_names()))))
    mol = Chem.MolFromSmiles("CC(C)O")
    ri = mol.GetRingInfo()
    c_center = mol.GetAtomWithIdx(1)                    # degree 3, 1 H
    bits = v.node_vector(c_center, ri)
    assert bits[names["DEG>=2"]] == 1 and bits[names["DEG>=3"]] == 1
    assert bits[names["DEG>=4"]] == 0
    assert bits[names["H>=1"]] == 1 and bits[names["H>=2"]] == 0
    # aromatic carbon: RIN6P (benzene = ring of 6)
    m2 = Chem.MolFromSmiles("c1ccccc1")
    bits2 = v.node_vector(m2.GetAtomWithIdx(0), m2.GetRingInfo())
    assert bits2[names["AROM"]] == 1
    assert bits2[names["RIN6P"]] == 1 and bits2[names["RIN3"]] == 0
    # Z one-hot row for oxygen present in vocab
    mo = Chem.MolFromSmiles("CO")
    bits3 = v.node_vector(mo.GetAtomWithIdx(1), mo.GetRingInfo())
    assert bits3[names["Z8"]] == 1
    assert sum(bits3[names[f"Z{z}"]] for z in v.z_list) == 1


def test_grid_feature_block_matches_rows():
    """The feature rows written into the grid equal vocab.node_vector per node."""
    enc = _enc()
    from rdkit import Chem
    mol = Chem.MolFromSmiles("CC(=O)Oc1ccccc1C(=O)O")
    grid = enc.encode_mol_grid(mol)
    idx = cap_nodes(mol, enc.cap)
    ri = mol.GetRingInfo()
    for k, atom_idx in enumerate(idx):
        expect = enc.vocab.node_vector(mol.GetAtomWithIdx(atom_idx), ri)
        got = grid[enc.n_nodes:enc.n_nodes + expect.size, k]
        assert np.array_equal(got, expect), f"feature col {k} mismatch"
    # bond rows: BOND_DOUBLE set for the carbonyl carbon
    names = enc.bond_list
    r0 = enc.n_nodes + enc.vocab.n_rows
    carbonyl = [i for i, a in enumerate(mol.GetAtoms())
                if a.GetSymbol() == "C"
                and any(b.GetBondTypeAsDouble() == 2.0 for b in a.GetBonds())]
    kpos = [pos_of for pos_of, a in enumerate(idx) if a in carbonyl]
    row = grid[r0 + names.index("BOND_DOUBLE"), :len(idx)]
    assert row[kpos[0]] == 1


# ---------------------------------------------------------------------------
# kernel contract
# ---------------------------------------------------------------------------

def test_encode_packed_bit_exact_vs_c_kernel():
    """numpy encode_packed == the C tm_encode output (encoded_X) bit-exact."""
    enc = _enc()
    X, _ = enc.encode_all(SMALL)
    ph = 2
    tm = MultiClassConvolutionalTsetlinMachine2D(16, 100, 2.0, (ph, ph),
                                                 weighted_clauses=True,
                                                 max_included_literals=8)
    Y = np.array([i % 2 for i in range(X.shape[0])], dtype=np.int32)
    tm.fit(X, Y, epochs=1)
    mine = encode_packed(X, (ph, ph))
    theirs = tm.encoded_X.reshape(X.shape[0], tm.number_of_patches,
                                  tm.number_of_ta_chunks)
    assert mine.shape == theirs.shape
    assert np.array_equal(mine, theirs)


def test_transform_pooling_shapes():
    """GCTM.firing: [n, n_banks*n_classes*n_clauses] binary int8;
    head_features 'all' = thermometer counts prefix + firing."""
    smi = ["C" * (3 + i % 5) + ("O" if i % 2 else "") for i in range(24)]
    y = np.array([i % 2 for i in range(24)])
    m = GCTM(task="classification", n_clauses=8, epochs=5, head="readout",
             max_nodes=10, fit_budget_s=1e12, seed=42)
    m.fit(smi, y)
    X, _ = m.encode(smi)
    F = m.firing(X)
    ncls = m.models[0].number_of_classes
    assert F.shape == (24, 1 * ncls * 8)
    assert set(np.unique(F)) <= {0, 1}
    Xall = m.head_features_matrix(X)
    assert Xall.shape[0] == 24
    fw = F.shape[1]
    counts = m.counts_from_firing(F)
    assert counts.shape == (24, 2 * ncls)
    # 'all': counts-thermometer prefix (>= n group columns) then firing
    assert Xall.shape[1] >= fw
    assert np.array_equal(Xall[:, -fw:], F)


# ---------------------------------------------------------------------------
# API roundtrip + controls
# ---------------------------------------------------------------------------

def _toy_cls(n=120, seed=7):
    rng = np.random.default_rng(seed)
    smi, y = [], []
    for _ in range(n):
        k = int(rng.integers(3, 8))
        lab = int(rng.integers(0, 2))
        smi.append("C" * k + ("O" if lab else ""))
        y.append(lab)
    return smi, np.array(y)


def test_toy_api_roundtrip_cls_learns():
    """Toy classification: direct head separates the O-motif perfectly."""
    smi, y = _toy_cls()
    m = GCTM(task="classification", n_clauses=32, epochs=20, head="direct",
             max_nodes=12, fit_budget_s=1e12, seed=42)
    m.fit(smi[:90], y[:90])
    sc_tr, sc_te = m.scores(smi[:90]), m.scores(smi[90:])
    assert ((sc_tr > 0).astype(int) == y[:90]).mean() == 1.0
    assert ((sc_te > 0).astype(int) == y[90:]).mean() == 1.0
    assert m.predict(smi[90:]).shape == (30,)
    assert m.score(smi[90:]).shape == (30, 2)     # driver alias columns


def test_toy_api_roundtrip_reg_molwt_like():
    """MolWt-style toy regression: readout beats the mean baseline."""
    smi, _ = _toy_cls(60, seed=11)
    y = np.array([12.011 * s.count("C") + 15.999 * s.count("O") for s in smi])
    m = GCTM(task="regression", n_clauses=16, epochs=15, head="readout",
             max_nodes=12, fit_budget_s=1e12, n_thresholds=4, seed=42)
    m.fit(smi[:45], y[:45])
    pred = m.predict_value(smi[45:])
    mae = float(np.abs(pred - y[45:]).mean())
    base = float(np.abs(y[:45].mean() - y[45:]).mean())
    assert mae < base                              # learns the mass structure
    assert m.score(smi[45:]).shape == (15, 1)


def test_shuffle_label_control_plumbing():
    """Shuffled labels: direct-head margin must NOT separate the signal
    (toy with O-labelling: labels permuted -> train acc ~ chance)."""
    smi, y = _toy_cls(120, seed=7)
    clean = GCTM(task="classification", n_clauses=32, epochs=20,
                 head="direct", max_nodes=12, fit_budget_s=1e12, seed=42)
    clean.fit(smi[:90], y[:90])
    shuf = GCTM(task="classification", n_clauses=32, epochs=20,
                head="direct", max_nodes=12, fit_budget_s=1e12, seed=42,
                shuffle_labels=True)
    shuf.fit(smi[:90], y[:90])
    acc_c = ((clean.scores(smi[:90]) > 0).astype(int) == y[:90]).mean()
    # shuffled control: stage 2 (readout) sees permuted labels
    ro_c = GCTM(task="classification", n_clauses=32, epochs=20,
                head="readout", max_nodes=12, fit_budget_s=1e12, seed=42)
    ro_c.fit(smi[:90], y[:90])
    ro_s = GCTM(task="classification", n_clauses=32, epochs=20,
                head="readout", max_nodes=12, fit_budget_s=1e12, seed=42,
                shuffle_stage2=True)
    ro_s.fit(smi[:90], y[:90])
    p_c = (ro_c.scores(smi[:90]) > 0.5).astype(int) == y[:90]
    p_s = (ro_s.scores(smi[:90]) > 0.5).astype(int) == y[:90]
    assert acc_c == 1.0
    assert p_c.mean() == 1.0
    assert p_s.mean() < 0.9                        # control degrades
    assert shuf.n_clauses == 32                    # constructor plumbed


def test_unparseable_rows_dropped_and_scored_rows_aligned():
    """Unparseable SMILES drop out of encode(); scores() returns rows
    aligned to the PARSEABLE inputs (the evaluate.py driver pads the rest
    via its keep mask)."""
    smi, y = _toy_cls(40, seed=3)
    m = GCTM(task="classification", n_clauses=8, epochs=5, head="readout",
             max_nodes=10, fit_budget_s=1e12, seed=42)
    m.fit(smi[:30], y[:30])
    X, keep = m.encode(smi[:5] + ["not a molecule!!"])
    assert keep.tolist() == [True, True, True, True, True, False]
    assert X.shape[0] == 5
    out = m.scores(smi[:5] + ["not a molecule!!"])
    assert out.shape == (5,)


def test_explain_clause_motifs():
    """Interpretability: top clauses render as readable literal lists."""
    smi, y = _toy_cls(120, seed=7)
    m = GCTM(task="classification", n_clauses=32, epochs=20, head="direct",
             max_nodes=12, fit_budget_s=1e12, seed=42)
    m.fit(smi[:90], y[:90])
    top = m.explain(n=3, cls=1)
    assert len(top) == 3
    w, sign, lits = top[0]
    assert sign in ("POS", "NEG")
    assert len(lits) >= 1
    assert all(isinstance(s, str) for s in lits)
    # firing-window mirror agrees with the C transform per clause
    X, _ = m.encode(smi[:10])
    ci = int(np.argmax(np.asarray(m.models[0].get_state()[1][0])))
    fw = clause_fire_windows(m, X, clause=ci, cls=1, bank=0)
    F = m.firing(X)[:, 32:64]           # class-1 slice
    assert fw.shape[0] == 10
    assert np.array_equal(fw.any(axis=1), F[:, ci].astype(bool))


def test_encoder_state_roundtrip():
    """get_state/from_state reproduces identical grids (cache contract)."""
    enc = _enc()
    st = enc.get_state()
    enc2 = GridEncoder.from_state(st)
    a, _ = enc.encode_all(SMALL)
    b, _ = enc2.encode_all(SMALL)
    assert np.array_equal(a, b)
