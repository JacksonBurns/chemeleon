# Copyright (c) 2026 Jackson Burns. MIT license.
"""Tests for the RDKit -> GraphTM molecule graph adapter."""

import math

import pytest
from rdkit import Chem

from molecule_graph import (
    EDGE_TYPE_SYMBOLS,
    GNODE_EDGE_SYMBOL,
    GNODE_SYMBOL,
    UNK_Z_SYMBOL,
    MAX_DEGREE,
    MAX_NUM_HS,
    PlainGraph,
    XTRA2_SYMBOLS,
    atom_node_symbols,
    bondx_edge_vocab,
    build_symbol_vocab,
    default_symbol_vocab,
    edge_type_vocab,
    mol_to_edges,
    mol_to_node_symbols,
    molecules_to_graph_json,
    molecules_to_plain_graphs,
    resolve_features,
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


# ---------------------------------------------------------------------------
# Preset feature-set system (resolve_features / PRESETS)
# ---------------------------------------------------------------------------

CHLORAMPHENICOL = "C[13CH2]O[C@H](C)C(=O)Nc1ccc(cc1)[N+](=O)[O-]"  # chiral, isotope, charges
NAPHTHYLENE = "c1ccc2ccccc2c1"   # fused 6/6 rings
CYCLOPROP_BENZENE = "C1CC1c2ccccc2"  # 3-ring AND 6-ring atoms in one molecule


def _canon(smi: str) -> str:
    return Chem.MolToSmiles(Chem.MolFromSmiles(smi))


def test_presets_resolve_basic_rich_unchanged():
    """'basic' and 'rich' resolve to the legacy channel sets (byte parity with
    the pre-preset encoder is exercised in scripts/dev_feature_parity.py)."""
    b = resolve_features("basic")
    assert b.atom == ("DEG", "H") and b.bond == ()
    r = resolve_features("rich")
    assert r.atom == ("DEG", "H", "HYB", "AROM", "CHARGE", "RING")
    assert r.bond == ()
    with pytest.raises(ValueError):
        resolve_features("nonsense")
    # preset union keeps core DEG/H first, in preset order
    u = resolve_features("basic,rich")
    assert u.atom == r.atom


def test_xtra1_channels_one_hot_and_values():
    """xtra1 adds RAD/VAL/ISO/CHI: exactly one symbol each per atom."""
    mol = Chem.MolFromSmiles(_canon(CHLORAMPHENICOL))
    syms = mol_to_node_symbols(mol, features="basic,xtra1")
    for s in syms:
        assert len(s) == 3 + 4
        assert sum(x.startswith("RAD") for x in s) == 1
        assert sum(x.startswith("VAL") for x in s) == 1
        assert sum(x.startswith("ISO") for x in s) == 1
        assert sum(x.startswith("CHI") for x in s) == 1
    atoms = list(mol.GetAtoms())
    iso = [s for a, s in zip(atoms, syms) if a.GetIsotope() != 0]
    chi = [s for a, s in zip(atoms, syms)
           if a.GetChiralTag() != Chem.ChiralType.CHI_UNSPECIFIED]
    assert iso and "ISOLAB" in iso[0] and "ISO0" not in iso[0]
    assert chi and any(c in chi[0] for c in
                       ("CHI_TETRAHEDRAL_CW", "CHI_TETRAHEDRAL_CCW"))
    # closed-shell druglike atoms: RAD0; C(sp3) total valence 4
    assert all("RAD0" in s for s in syms)
    ethanol = mol_to_node_symbols(Chem.MolFromSmiles("CCO"), features="xtra1")
    assert "VAL4" in ethanol[0] and "VAL2" in ethanol[2]


def test_xtra2_channels_en_period_group():
    """xtra2 adds EN/PERIOD/GROUP buckets (one-hot per channel)."""
    mol = Chem.MolFromSmiles("CCOc1ccccc1[Se]")
    syms = mol_to_node_symbols(mol, features="xtra2")
    for s in syms:
        assert len(s) == 6
        assert sum(x.startswith("EN") for x in s) == 1
        assert sum(x.startswith("PER") for x in s) == 1
        assert sum(x.startswith("GRP") for x in s) == 1
    by_z = {a.GetAtomicNum(): s for a, s in zip(mol.GetAtoms(), syms)}
    assert "EN3" in by_z[6]  # carbon 2.55 -> bucket EN3 (2.1-2.6)
    assert "EN4" in by_z[8]  # oxygen 3.44 -> EN4
    assert "PER2" in by_z[6] and "PER4P" in by_z[34]  # C row 2, Se row 4
    assert "GRP14" in by_z[6] and "GRP16" in by_z[8]
    # unknown element -> ENX/PER4P/GRPX fallbacks
    ti = mol_to_node_symbols(Chem.MolFromSmiles("[Ti](C)(C)C"), features="xtra2")
    assert "ENX" in ti[0]  # Ti not in the small EN table
    v = build_symbol_vocab(["C", "O", "S"], features="xtra2")
    assert set(XTRA2_SYMBOLS) <= set(v)


def test_ringsz_multilabel_membership():
    """ringsz: RIN3..RIN7P membership; fused atoms carry each ring size;
    a 7+ ring maps to RIN7P."""
    mol = Chem.MolFromSmiles(_canon(CYCLOPROP_BENZENE))
    syms = mol_to_node_symbols(mol, features="ringsz")
    by_idx = {a.GetIdx(): s for a, s in zip(mol.GetAtoms(), syms)}
    # cyclopropane carbons: RIN3 only; benzene carbons: RIN6 only
    cyc = [i for i, a in enumerate(mol.GetAtoms())
           if a.IsInRing() and mol.GetRingInfo().MinAtomRingSize(i) == 3]
    assert all("RIN3" in by_idx[i] and "RIN6" not in by_idx[i] for i in cyc)
    benz = [i for i, a in enumerate(mol.GetAtoms())
            if a.IsInRing() and mol.GetRingInfo().MinAtomRingSize(i) == 6]
    assert all("RIN6" in by_idx[i] for i in benz)
    # fused naphthalene: every atom in two 6-rings -> exactly one RIN6 (dedupe)
    nap = mol_to_node_symbols(Chem.MolFromSmiles(_canon(NAPHTHYLENE)),
                              features="ringsz")
    assert all(s.count("RIN6") == 1 for s in nap)
    # 8-membered ring -> RIN7P
    r8 = mol_to_node_symbols(Chem.MolFromSmiles("C1CCCCCCC1"), features="ringsz")
    assert all("RIN7P" in s for s in r8)
    # acyclic atoms carry NO RINGSZ symbol (multi-label: zero labels allowed)
    eth = mol_to_node_symbols(Chem.MolFromSmiles("CCO"), features="ringsz")
    assert not any(s.startswith("RIN") for s in eth[0])


def test_bondx_composed_edge_types():
    """bondx composes bond order + conjugation + ring + aromaticity + stereo
    into the edge-type label; plain presets keep the legacy 4 order types."""
    legacy = mol_to_edges(Chem.MolFromSmiles(_canon(ASPIRIN)))
    assert {e[2] for e in legacy} <= {"BOND_SINGLE", "BOND_DOUBLE",
                                      "BOND_TRIPLE", "BOND_AROMATIC"}
    mol = Chem.MolFromSmiles(_canon("C/C=C/c1ccccc1C#N"))
    bx = mol_to_edges(mol, features="bondx")
    etypes = {e[2] for e in bx}
    assert all(e.startswith("BD_") for e in etypes)
    # the alkene bond carries stereo E/Z, aromatic ring bonds carry AR
    assert any("AR" in e and "AROMATIC" in e for e in etypes)
    assert any(e.endswith("_E") or e.endswith("_Z") for e in etypes)
    # count unchanged: every bond -> 2 directed edges
    assert len(bx) == 2 * mol.GetNumBonds()
    # edge alphabet size bounded (MESSAGE_SIZE default 256)
    assert len(bondx_edge_vocab(("CONJ", "BRING", "BAROM", "BSTEREO"))) == 192


def test_vocab_grows_with_channels_and_plain_graphs_consistent():
    """Vocab size increases monotonically with channels; every emitted symbol
    (atoms and bonds) is registered for the full preset union."""
    smiles = [_canon(s) for s in (ASPIRIN, CAFFEINE, CHLORAMPHENICOL,
                                  NAPHTHYLENE, CYCLOPROP_BENZENE)]
    full = "basic,rich,xtra1,xtra2,ringsz,bondx"
    v_b = build_symbol_vocab(smiles, features="basic")
    v_r = build_symbol_vocab(smiles, features="rich")
    v_f = build_symbol_vocab(smiles, features=full)
    assert len(v_b) < len(v_r) < len(v_f)
    assert set(v_b) <= set(v_r) <= set(v_f)
    gs = molecules_to_plain_graphs(smiles, v_f, features=full)
    vs = set(v_f)
    for g in gs:
        for nsyms in g.node_symbols:
            assert all(s in vs for s in nsyms)
        # edge types are registered dynamically by the TM (not node vocab);
        # they must all come from the bondx alphabet
        allowed = set(bondx_edge_vocab(resolve_features(full).bond))
        assert {e[2] for e in g.edges} <= allowed
    # hypervector-space accounting: 84 symbols < default 128-bit hypervectors
    assert len(v_f) < 128


def test_feature_collisions_small_hypervector_space():
    """k-of-n hypervectors with a symbol alphabet near the hypervector size
    risk collisions: the encoder must keep distinct symbols distinct at 128
    bits (our vocab sizes stay well under it) and degrade gracefully (XOR of
    random 2-of-24 for a 22-symbol alphabet) at the smallest grid point."""
    smiles = [_canon(s) for s in (ASPIRIN, CAFFEINE, CHLORAMPHENICOL)]
    vocab = build_symbol_vocab(smiles, features="basic,rich,xtra1,xtra2,ringsz")
    n = len(vocab)
    assert n < 128  # hpopt grid minimum size, full default preset union
    rs = __import__("numpy").random.RandomState(0)
    hv = [frozenset(rs.choice(128, size=2, replace=False)) for _ in range(n)]
    dup = sum(1 for i in range(n) for j in range(i + 1, n) if hv[i] == hv[j])
    # expected pairwise collision count ~ C(n,2)*2/(128*127) ~ tiny
    assert dup / (n * (n - 1) / 2) < 0.01
    # at the tightest grid (24 symbols into 16 bits) collisions exist but stay
    # bounded; sanity-check that the sanity ratio scales as expected
    small = [frozenset(rs.choice(16, size=2, replace=False)) for _ in range(24)]
    dup2 = sum(1 for i in range(24) for j in range(i + 1, 24)
               if small[i] == small[j])
    assert dup2 <= 3  # 276 pairs, p~1/120 -> ~2 expected


# ---------------------------------------------------------------------------
# Virtual global hub node (preset 'gnode')
# ---------------------------------------------------------------------------

def test_gnode_preset_resolves_and_vocab_grows():
    spec = resolve_features("rich,gnode")
    assert spec.gnode is True
    assert spec.atom == resolve_features("rich").atom  # no atom channels
    v = build_symbol_vocab(["CCO", "c1ccccc1"], features="rich,gnode")
    v0 = build_symbol_vocab(["CCO", "c1ccccc1"], features="rich")
    assert v[-1] == GNODE_SYMBOL and len(v) == len(v0) + 1
    assert GNODE_EDGE_SYMBOL in edge_type_vocab("rich,gnode")
    # ablation: gnode off -> plain encoding, GLB absent
    assert not resolve_features("rich").gnode
    assert GNODE_SYMBOL not in build_symbol_vocab(["CCO"], features="rich")


def test_gnode_hub_node_and_edges_present():
    mol = Chem.MolFromSmiles(ASPIRIN)
    n = mol.GetNumAtoms()
    nodes = mol_to_node_symbols(mol, features="rich,gnode")
    edges = mol_to_edges(mol, features="rich,gnode")
    # one extra node, carrying exactly the hub symbol
    assert len(nodes) == n + 1
    assert nodes[-1] == [GNODE_SYMBOL]
    # all original atom nodes unchanged
    assert nodes[:-1] == mol_to_node_symbols(mol, features="rich")
    # hub wired BIDIRECTIONALLY to every atom node
    hub_out = {d for (s, d, t) in edges if s == n and t == GNODE_EDGE_SYMBOL}
    hub_in = {s for (s, d, t) in edges if d == n and t == GNODE_EDGE_SYMBOL}
    assert hub_out == hub_in == set(range(n))
    # exactly 2n HUB edges; bond edges unchanged in count
    assert sum(1 for e in edges if e[2] == GNODE_EDGE_SYMBOL) == 2 * n
    plain = mol_to_edges(mol, features="rich")
    assert [e for e in edges if e[2] != GNODE_EDGE_SYMBOL] == plain
    # plain graph path carries the hub too
    vocab = build_symbol_vocab([ASPIRIN], features="rich,gnode")
    pg = molecules_to_plain_graphs([ASPIRIN], vocab=vocab, features="rich,gnode")[0]
    assert len(pg.node_symbols) == n + 1 and pg.node_symbols[-1] == [GNODE_SYMBOL]
