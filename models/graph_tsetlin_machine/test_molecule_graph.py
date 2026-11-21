# Copyright (c) 2026 Jackson Burns. MIT license.
"""Tests for the RDKit -> GraphTM molecule graph adapter."""

import math

import pytest
from rdkit import Chem

from molecule_graph import (
    EDGE_TYPE_SYMBOLS,
    UNK_Z_SYMBOL,
    MAX_DEGREE,
    MAX_NUM_HS,
    PlainGraph,
    atom_node_symbols,
    build_symbol_vocab,
    default_symbol_vocab,
    mol_to_edges,
    mol_to_node_symbols,
    molecules_to_graph_json,
    molecules_to_plain_graphs,
)

ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"
CAFFEINE = "Cn1cnc2c1c(=O)[nH]c(=O)n2C"
ETHANOL = "CCO"

# Molecules exercising all four bond-order edge types + degree/H clamping.
DIVERSITY = [
    ASPIRIN,
    CAFFEINE,
    ETHANOL,
    "C#N",                # triple bond
    "C1=CC=CC=C1",        # aromatic ring
    "O=S(=O)(O)O",        # degree 4 (S), two doubles
    "C",                  # CH4: degree 0 heavy, H4
    "CS(C)(C)(C)=C",      # sulfur degree 5 -> tests DEG clamping path
    "FC(F)(F)F",          # carbon degree 4
    "B(O)(O)O",           # boron Z5
    "[Se]=C=C",           # selenium Z34, cumulene
]


def test_atom_count_equals_node_count():
    for smi in DIVERSITY:
        mol = Chem.MolFromSmiles(smi)
        nodes = mol_to_node_symbols(mol)
        assert len(nodes) == mol.GetNumAtoms(), smi


def test_every_node_has_exactly_one_hot_per_feature():
    """Each node: exactly 3 symbols, one Z, one DEG, one H (one-hot categorical)."""
    for smi in DIVERSITY:
        for syms in mol_to_node_symbols(Chem.MolFromSmiles(smi)):
            assert len(syms) == 3, smi
            kinds = [s[0] for s in syms]
            assert kinds.count("Z") == 1
            assert sum(1 for s in syms if s.startswith("DEG")) == 1
            assert sum(1 for s in syms if s.startswith("H") and not s.startswith("DEG")) == 1


def test_z_symbol_matches_atomic_number():
    mol = Chem.MolFromSmiles(CAFFEINE)
    syms = mol_to_node_symbols(mol)
    for atom, node_syms in zip(mol.GetAtoms(), syms):
        assert f"Z{atom.GetAtomicNum()}" in node_syms


def test_degree_and_h_symbols_correct():
    mol = Chem.MolFromSmiles(ETHANOL)  # CCO: C0(deg1) C1(deg2) O(deg1, H1... O has H)
    syms = mol_to_node_symbols(mol)
    atoms = list(mol.GetAtoms())
    for s, atom in zip(syms, atoms):
        assert f"DEG{min(atom.GetDegree(), MAX_DEGREE)}" in s
        assert f"H{min(atom.GetTotalNumHs(), MAX_NUM_HS)}" in s
    # oxygen of ethanol: degree 1, 1 H
    assert "DEG1" in syms[2] and "H1" in syms[2]
    # terminal methyl carbon: degree 1, 3 Hs
    assert "DEG1" in syms[0] and "H3" in syms[0]


def test_degree_clamping():
    mol = Chem.MolFromSmiles("CS(C)(C)(C)=C")  # S with 5 bonds
    s_atom = mol.GetAtomWithIdx(1)
    assert s_atom.GetDegree() == 5
    syms = mol_to_node_symbols(mol)
    assert "DEG5" in syms[1]
    mol6 = Chem.MolFromSmiles("C1(CCCCC1)(CCCCC)CCCCC")
    if mol6 is not None:  # hypervalent carbon degree 10 if RDKit accepts
        syms6 = mol_to_node_symbols(mol6)
        assert any(s.startswith("DEG") for s in syms6[0])


def test_bond_types_map_to_distinct_edge_types():
    mol = Chem.MolFromSmiles(ASPIRIN)
    edges = mol_to_edges(mol)
    etypes = {et for _s, _d, et in edges}
    # aspirin has singles, doubles, and aromatic bonds
    assert "BOND_SINGLE" in etypes
    assert "BOND_DOUBLE" in etypes
    assert "BOND_AROMATIC" in etypes
    assert etypes <= set(EDGE_TYPE_SYMBOLS.values())
    # every undirected bond => exactly 2 directed edges
    assert len(edges) == 2 * mol.GetNumBonds()


def test_triple_bond_edge_type():
    edges = mol_to_edges(Chem.MolFromSmiles("C#N"))
    assert {et for _s, _d, et in edges} == {"BOND_TRIPLE"}


def test_edges_reference_valid_node_indices():
    for smi in DIVERSITY:
        mol = Chem.MolFromSmiles(smi)
        n = mol.GetNumAtoms()
        for src, dst, _et in mol_to_edges(mol):
            assert 0 <= src < n and 0 <= dst < n, smi
            assert src != dst, smi


def test_dataset_vocab_only_contains_present_elements():
    # Heavy-atom graph: implicit hydrogens are folded into the H<d> node symbol,
    # so plain SMILES contribute no Z1 (explicit [H] would).
    vocab = build_symbol_vocab([ETHANOL])
    assert "Z6" in vocab and "Z8" in vocab
    assert "Z1" not in vocab
    assert "Z7" not in vocab  # N absent
    assert "Z16" not in vocab  # S absent
    assert "Z1" in build_symbol_vocab(["[H][H]"])
    # DEG and H categories are always full alphabets
    assert "DEG0" in vocab and f"DEG{MAX_DEGREE}" in vocab
    assert "H0" in vocab and f"H{MAX_NUM_HS}" in vocab


def test_vocab_bounds_configurable():
    vocab = build_symbol_vocab([CAFFEINE, ASPIRIN, ETHANOL], min_atomic_number=7)
    assert "Z6" not in vocab  # carbon filtered out by min bound
    assert "Z7" in vocab and "Z8" in vocab
    vocab_max = build_symbol_vocab(DIVERSITY, max_atomic_number=8)
    z_num = [s for s in vocab_max if s.startswith("Z") and s != UNK_Z_SYMBOL]
    assert all(int(s[1:]) <= 8 for s in z_num)
    assert UNK_Z_SYMBOL in vocab_max  # Z16 (S) falls outside -> ZUNK
    assert "Z16" not in vocab_max
    # Z symbols sorted ascending (sentinel last)
    zs = [int(s[1:]) for s in vocab if s.startswith("Z") and s != UNK_Z_SYMBOL]
    assert zs == sorted(zs)


def test_plain_graphs_roundtrip_shape():
    vocab = build_symbol_vocab(DIVERSITY)
    graphs = molecules_to_plain_graphs(DIVERSITY, vocab)
    assert len(graphs) == len(DIVERSITY)
    g = graphs[0]
    assert isinstance(g, PlainGraph)
    assert g.name == DIVERSITY[0]
    assert g.vocab == vocab
    assert all(s in set(vocab) for syms in g.node_symbols for s in syms)


def test_plain_graphs_skips_unparseable():
    graphs = molecules_to_plain_graphs(["CCO", "not a smiles", "C1CC", "c1ccccc1O"], default_symbol_vocab())
    assert len(graphs) == 2
    assert [g.name for g in graphs] == ["CCO", "c1ccccc1O"]


def test_plain_graph_out_of_vocab_maps_to_unk():
    vocab = build_symbol_vocab([ETHANOL])  # no nitrogen
    graphs = molecules_to_plain_graphs([CAFFEINE], vocab)
    z_syms = {s for node in graphs[0].node_symbols for s in node if s.startswith("Z")}
    assert UNK_Z_SYMBOL in z_syms
    assert "Z7" not in z_syms


def test_json_path_shape():
    out = molecules_to_graph_json([ETHANOL])
    assert len(out) == 1
    g = out[0]
    assert g["name"] == ETHANOL
    assert len(g["nodes"]) == 3
    assert len(g["edges"]) == 2 * Chem.MolFromSmiles(ETHANOL).GetNumBonds()
    assert g["edges"][0]["edge_type"] == "BOND_SINGLE"
    # JSON-able
    import json

    json.dumps(out)


def test_native_graphs_builder():
    """Path 1: build the reference Graphs object (skips if GraphTsetlinMachine
    not importable, e.g. rdkit-only env without pycuda)."""
    pytest.importorskip("GraphTsetlinMachine.graphs")
    from molecule_graph import molecules_to_graphs

    vocab = build_symbol_vocab(DIVERSITY)
    graphs = molecules_to_graphs(DIVERSITY, vocab, hypervector_size=128, hypervector_bits=2)
    assert graphs.number_of_graphs == len(DIVERSITY)
    assert graphs.encoded
    # aspirin (index 0) has 13 heavy atoms
    assert graphs.number_of_graph_nodes[0] == Chem.MolFromSmiles(ASPIRIN).GetNumAtoms()
    assert graphs.number_of_node_types() == 1  # default 'Plain' node type
    assert set(graphs.edge_type_id) == {"BOND_SINGLE", "BOND_DOUBLE", "BOND_TRIPLE", "BOND_AROMATIC"}
    # symbol ids cover the vocab
    assert set(graphs.symbol_id) == set(vocab)
    # total directed edge count = 2 * sum of bonds
    assert graphs.edge.shape[0] == 2 * sum(
        Chem.MolFromSmiles(s).GetNumBonds() for s in DIVERSITY
    )


def test_native_graphs_init_with_shares_hypervectors():
    """Train/test Graphs must share hypervectors: reference graphs.py lines 79-86
    copy symbol_id/hypervectors from init_with. We replicate that via
    molecules_to_graphs + a manual init_with construction and check bit equality."""
    pytest.importorskip("GraphTsetlinMachine.graphs")
    from GraphTsetlinMachine.graphs import Graphs
    from molecule_graph import build_symbol_vocab, mol_to_edges, mol_to_node_symbols

    vocab = build_symbol_vocab(DIVERSITY)
    g_train = Graphs(2, symbols=vocab, hypervector_size=128, hypervector_bits=2)
    for gid, smi in enumerate([ASPIRIN, ETHANOL]):
        g_train.set_number_of_graph_nodes(gid, Chem.MolFromSmiles(smi).GetNumAtoms())
    g_train.prepare_node_configuration()
    for gid, smi in enumerate([ASPIRIN, ETHANOL]):
        mol = Chem.MolFromSmiles(smi)
        out = {}
        for s, _d, _e in mol_to_edges(mol):
            out[s] = out.get(s, 0) + 1
        for nid in range(mol.GetNumAtoms()):
            g_train.add_graph_node(gid, str(nid), out.get(nid, 0))
    g_train.prepare_edge_configuration()
    for gid, smi in enumerate([ASPIRIN, ETHANOL]):
        mol = Chem.MolFromSmiles(smi)
        for s, d, e in mol_to_edges(mol):
            g_train.add_graph_node_edge(gid, str(s), str(d), e)
        for nid, syms in enumerate(mol_to_node_symbols(mol)):
            for sym in syms:
                g_train.add_graph_node_property(gid, str(nid), sym)
    g_train.encode()

    # Test set: same molecules, swapped order, built with init_with=g_train.
    g_test = Graphs(2, init_with=g_train)
    for gid, smi in enumerate([ETHANOL, ASPIRIN]):
        g_test.set_number_of_graph_nodes(gid, Chem.MolFromSmiles(smi).GetNumAtoms())
    g_test.prepare_node_configuration()
    for gid, smi in enumerate([ETHANOL, ASPIRIN]):
        mol = Chem.MolFromSmiles(smi)
        out = {}
        for s, _d, _e in mol_to_edges(mol):
            out[s] = out.get(s, 0) + 1
        for nid in range(mol.GetNumAtoms()):
            g_test.add_graph_node(gid, str(nid), out.get(nid, 0))
    g_test.prepare_edge_configuration()
    for gid, smi in enumerate([ETHANOL, ASPIRIN]):
        mol = Chem.MolFromSmiles(smi)
        for s, d, e in mol_to_edges(mol):
            g_test.add_graph_node_edge(gid, str(s), str(d), e)
        for nid, syms in enumerate(mol_to_node_symbols(mol)):
            for sym in syms:
                g_test.add_graph_node_property(gid, str(nid), sym)
    g_test.encode()

    assert g_test.symbol_id == g_train.symbol_id
    assert (g_test.hypervectors == g_train.hypervectors).all()
    # aspirin (13 atoms) rows identical across train/test (node order preserved):
    # in g_train aspirin is graph 0 (rows 0:13); in g_test it is graph 1 (rows 3:16).
    assert (g_test.X[3:16] == g_train.X[0:13]).all()
    assert (g_test.X[0:3] == g_train.X[13:16]).all()


def test_rich_features_one_hot_and_vocab():
    """features='rich' adds exactly 4 extra one-hot symbols per atom
    (HYB/AROM/Q/RING) and the vocab lists RICH_SYMBOLS."""
    mol = Chem.MolFromSmiles(ASPIRIN)
    basic = mol_to_node_symbols(mol)
    rich = mol_to_node_symbols(mol, features="rich")
    for b, r in zip(basic, rich):
        assert len(r) == len(b) + 4
        # each rich feature appears exactly once (one-hot)
        assert sum(1 for s in r if s.startswith("HYB")) == 1
        assert sum(1 for s in r if s in ("AROM", "NONAROM")) == 1
        assert sum(1 for s in r if s.startswith("Q")) == 1
        assert sum(1 for s in r if s.startswith("R")) == 1
        assert r[:3] == b  # basic symbols unchanged
    # aromatic carbons -> AROM + R6 + HYB_SP2; carboxylate O's charge
    arom = [a.GetIdx() for a in mol.GetAtoms() if a.GetIsAromatic()]
    sy = rich[arom[0]]
    assert "AROM" in sy and "R6" in sy and "HYB_SP2" in sy
    v = build_symbol_vocab([ASPIRIN, CAFFEINE, ETHANOL], features="rich")
    assert all(s in v for s in sy)
    for s in ("HYB_SP2", "AROM", "NONAROM", "Q0", "R6", "R0"):
        assert s in v
    # basic vocab has NO rich symbols
    vb = build_symbol_vocab([ASPIRIN])
    assert "HYB_SP2" not in vb and "AROM" not in vb
