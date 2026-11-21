# Copyright (c) 2026 Jackson Burns. MIT license.
"""RDKit -> Graph Tsetlin Machine (GraphTM) molecular graph adapter.

Encodes molecules as directed labeled multigraphs consumable by the GraphTM
reference implementation (cair/GraphTsetlinMachine, CUDA + pycuda) and by a
generic plain-python representation for local reimplementation.

Method basis
------------
* GraphTM paper: "A Tsetlin Machine for Logical Learning and Reasoning With
  Graphs", Granmo et al., arXiv:2507.14874. Atoms are nodes carrying symbolic
  properties, bonds are directed edges whose *edge type* is the bond order
  (single / double / triple / aromatic -> distinct edge-type symbols).
* Reference code: https://github.com/cair/GraphTsetlinMachine
  (Graphs builder: models/graph_tsetlin_machine/reference/GraphTsetlinMachine/GraphTsetlinMachine/graphs.py)
  and https://github.com/cair/pyTsetlinMachine (classic row-based TMs, incl.
  RegressionTsetlinMachine).

Node features (one-hot categorical symbols, per user spec)
----------------------------------------------------------
Each atom node receives exactly three symbols, one per categorical feature:

* ``Z<d>``   - atomic number, one-hot over the elements PRESENT in the dataset
  (vocabulary built from a list of SMILES; see :func:`build_symbol_vocab`).
  Default atomic-number bounds: ``min_atomic_number=1`` (H) ..
  ``max_atomic_number=118`` filtered to elements that actually occur in the
  training SMILES (the vocab, not the bounds, defines the symbol alphabet).
  Elements unseen at vocab-build time (e.g. test-set metals) map to the
  shared ``ZUNK`` symbol so graphs always encode without crashing.
* ``DEG<d>`` - graph degree (number of explicitly-bonded neighbors), one-hot
  over 0..6 (degrees beyond 6 are clamped to ``DEG6``; 6 covers hypervalent
  S/P which dominate drug-like space).
* ``H<d>``   - total number of hydrogens on the atom (implicit + explicit,
  ``Atom.GetTotalNumHs()``), one-hot over 0..4 (clamped to ``H4``).

Bond order -> edge type symbol:
``BOND_SINGLE``, ``BOND_DOUBLE``, ``BOND_TRIPLE``, ``BOND_AROMATIC``.
Each RDKit bond becomes TWO directed GraphTM edges (src->dst and dst->src)
because message passing only travels along outgoing edges (the NoisyXOR demo
adds both directions: examples/NoisyXORDemo.py lines 60-63).

Two output paths
----------------
1. :func:`molecules_to_graphs` -> a native ``GraphTsetlinMachine.graphs.Graphs``
   object (requires the reference package importable; CUDA TM consumes it via
   ``tm.fit(graphs, Y)`` / ``tm.predict(graphs)``).
2. :func:`molecules_to_plain_graphs` -> list of :class:`PlainGraph`
   (nodes = list of symbol-name lists, edges = (src, dst, edge_type),
   symbol vocab) for a pure-python reimplementation.

Usage::

    smiles = [...]  # training set SMILES
    vocab = build_symbol_vocab(smiles)
    graphs = molecules_to_graphs(["CC(=O)Oc1ccccc1C(=O)O"], vocab)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Sequence

from rdkit import Chem

__all__ = [
    "EDGE_TYPE_SYMBOLS",
    "MAX_DEGREE",
    "MAX_NUM_HS",
    "PlainGraph",
    "UNK_Z_SYMBOL",
    "build_symbol_vocab",
    "default_symbol_vocab",
    "mol_to_node_symbols",
    "molecules_to_plain_graphs",
    "molecules_to_graphs",
    "molecules_to_graph_json",
]

# Bond order -> GraphTM edge-type symbol. Aromatic bonds are their own edge
# type (distinct symbol alphabet entry) so clauses can single out rings.
EDGE_TYPE_SYMBOLS = {
    Chem.BondType.SINGLE: "BOND_SINGLE",
    Chem.BondType.DOUBLE: "BOND_DOUBLE",
    Chem.BondType.TRIPLE: "BOND_TRIPLE",
    Chem.BondType.AROMATIC: "BOND_AROMATIC",
}

MAX_DEGREE = 6   # DEG0..DEG6, clamped above
MAX_NUM_HS = 4   # H0..H4, clamped above
UNK_Z_SYMBOL = "ZUNK"  # fallback for atomic numbers outside the dataset vocab

_Z_PREFIX = "Z"
_DEG_PREFIX = "DEG"
_H_PREFIX = "H"

# "Rich" per-atom categorical symbols (opt-in features="rich"): the basic
# Z/DEG/H alphabet cannot express fragment chemistry (aromatic rings,
# hybridization, formal charge, ring size) that dominates lipophilicity /
# solubility targets. These are one-hot per feature, like the basic ones.
_RICH_FEATURE_SETS = {
    "HYB": ["HYB_UNSPECIFIED", "HYB_S", "HYB_SP", "HYB_SP2", "HYB_SP3",
            "HYB_SP3D", "HYB_SP3D2"],
    "AROM": ["AROM", "NONAROM"],
    "CHARGE": ["Q2N", "Q1N", "Q0", "Q1P", "Q2P"],
    "RING": ["R0", "R3", "R4", "R5", "R6", "R7", "R8", "R9P"],
}
RICH_SYMBOLS = [s for v in _RICH_FEATURE_SETS.values() for s in v]

_HYB_NAMES = {
    Chem.HybridizationType.S: "HYB_S",
    Chem.HybridizationType.SP: "HYB_SP",
    Chem.HybridizationType.SP2: "HYB_SP2",
    Chem.HybridizationType.SP3: "HYB_SP3",
    Chem.HybridizationType.SP3D: "HYB_SP3D",
    Chem.HybridizationType.SP3D2: "HYB_SP3D2",
    Chem.HybridizationType.UNSPECIFIED: "HYB_UNSPECIFIED",
}


def rich_atom_symbols(atom: Chem.Atom, ri) -> list[str]:
    """Extra one-hot symbols for one atom: hybridization, aromaticity,
    formal charge (clamped to +-2), smallest-ring-size (R0 = acyclic)."""
    syms = [_HYB_NAMES.get(atom.GetHybridization(), "HYB_UNSPECIFIED"),
            "AROM" if atom.GetIsAromatic() else "NONAROM"]
    q = max(-2, min(2, atom.GetFormalCharge()))
    syms.append(f"Q{abs(q)}{'N' if q < 0 else 'P'}" if q else "Q0")
    rs = 0
    if atom.IsInRing():
        rs = min(9, ri.MinAtomRingSize(atom.GetIdx()))
    syms.append("R9P" if rs >= 9 else f"R{rs}")
    return syms


def _z_symbol(z: int, vocab_set: set[str] | None = None) -> str:
    """Atomic-number symbol, mapped to UNK_Z_SYMBOL if outside the vocab."""
    sym = f"{_Z_PREFIX}{z}"
    if vocab_set is not None and sym not in vocab_set:
        return UNK_Z_SYMBOL
    return sym


def atom_node_symbols(atom: Chem.Atom, vocab_set: set[str] | None = None,
                      rich_ri=None, rich_idx: int | None = None) -> list[str]:
    """The one-hot categorical symbols for one RDKit atom.

    One-hot semantics: for each feature (atomic number, degree, total Hs) the
    atom carries EXACTLY ONE symbol of that feature's category - the category
    it belongs to. GraphTM hypervectors OR symbol bit-sets together, so a node
    property set of {Z8, DEG2, H0} is a disjunction of matched literals, i.e.
    the categorical encoding is naturally one-hot per feature.

    With ``rich_ri`` (a molecule's RingInfo) + ``rich_idx``, appends the four
    extra one-hot features of ``features="rich"`` (hybridization, aromaticity,
    formal charge, smallest ring size).
    """
    z = atom.GetAtomicNum()
    deg = atom.GetDegree()
    nH = atom.GetTotalNumHs()
    syms = [
        _z_symbol(z, vocab_set),
        f"{_DEG_PREFIX}{min(deg, MAX_DEGREE)}",
        f"{_H_PREFIX}{min(nH, MAX_NUM_HS)}",
    ]
    if rich_ri is not None:
        syms += rich_atom_symbols(atom, rich_ri)
    return syms


def mol_to_node_symbols(mol: Chem.Mol, vocab_set: set[str] | None = None,
                        features: str = "basic") -> list[list[str]]:
    """Per-atom symbol lists for a molecule (node order == RDKit atom order).

    ``features``: ``'basic'`` = Z/DEG/H (default, backward compatible);
    ``'rich'`` adds HYB/AROM/Q/RING one-hot symbols (fragment chemistry for
    lipophilicity-class targets).
    """
    ri = mol.GetRingInfo() if features == "rich" else None
    return [atom_node_symbols(atom, vocab_set, ri, atom.GetIdx())
            for atom in mol.GetAtoms()]


def mol_to_edges(mol: Chem.Mol) -> list[tuple[int, int, str]]:
    """Directed edge list (src, dst, edge_type); each bond appears twice.

    A bond with an unspecified/zero order (rare; e.g. some dummies) is skipped
    with the edge type falling back to BOND_SINGLE.
    """
    edges: list[tuple[int, int, str]] = []
    for bond in mol.GetBonds():
        etype = EDGE_TYPE_SYMBOLS.get(bond.GetBondType())
        if etype is None:
            continue
        a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        edges.append((a, b, etype))
        edges.append((b, a, etype))
    return edges


def build_symbol_vocab(
    smiles: Sequence[str],
    min_atomic_number: int = 1,
    max_atomic_number: int = 118,
    features: str = "basic",
) -> list[str]:
    """Collect the symbol alphabet over a dataset of SMILES.

    Atomic-number symbols cover only elements PRESENT in ``smiles`` and within
    ``[min_atomic_number, max_atomic_number]`` (inclusive). Degree and H
    categories are the full fixed alphabets (DEG0..DEG6, H0..H4). Edge types
    are NOT node symbols; GraphTM registers them separately (edge_type_id), so
    they are excluded from this vocab (see :data:`EDGE_TYPE_SYMBOLS`).
    ``features="rich"`` appends the HYB/AROM/Q/RING alphabet (see
    :data:`RICH_SYMBOLS`).
    """
    zs: set[int] = set()
    for smi in smiles:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            continue
        for atom in mol.GetAtoms():
            z = atom.GetAtomicNum()
            if min_atomic_number <= z <= max_atomic_number:
                zs.add(z)
    symbols = [f"{_Z_PREFIX}{z}" for z in sorted(zs)]
    symbols.append(UNK_Z_SYMBOL)
    symbols += [f"{_DEG_PREFIX}{d}" for d in range(MAX_DEGREE + 1)]
    symbols += [f"{_H_PREFIX}{h}" for h in range(MAX_NUM_HS + 1)]
    if features == "rich":
        symbols += list(RICH_SYMBOLS)
    return symbols


def default_symbol_vocab() -> list[str]:
    """Vocab for CHONSP + common halogens/boron/selenium (Z in 1..34 subset)."""
    common_z = [1, 5, 6, 7, 8, 9, 11, 12, 14, 15, 16, 17, 34, 35, 53]
    symbols = [f"{_Z_PREFIX}{z}" for z in common_z]
    symbols.append(UNK_Z_SYMBOL)
    symbols += [f"{_DEG_PREFIX}{d}" for d in range(MAX_DEGREE + 1)]
    symbols += [f"{_H_PREFIX}{h}" for h in range(MAX_NUM_HS + 1)]
    return symbols


@dataclass
class PlainGraph:
    """Framework-free graph representation for a local (pure-python) TM.

    Attributes:
        node_symbols: list (per node) of symbol-name lists (one-hot categories).
        edges: list of (src_node_idx, dst_node_idx, edge_type_symbol).
        vocab: the symbol alphabet this graph's node symbols draw from.
        name: optional identifier (SMILES by default).
    """

    node_symbols: list[list[str]]
    edges: list[tuple[int, int, str]]
    vocab: list[str]
    name: str = ""
    extras: dict = field(default_factory=dict)


def molecules_to_plain_graphs(
    smiles: Iterable[str],
    vocab: Sequence[str] | None = None,
    features: str = "basic",
) -> list[PlainGraph]:
    """Path 2: generic plain-python graphs (nodes with symbol sets, directed
    edges (src, dst, etype), symbol vocab). Unparseable SMILES are skipped."""
    if vocab is None:
        vocab = default_symbol_vocab()
    vocab = list(vocab)
    vocab_set = set(vocab)
    graphs: list[PlainGraph] = []
    for smi in smiles:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            continue
        nodes = mol_to_node_symbols(mol, vocab_set, features=features)
        graphs.append(PlainGraph(node_symbols=nodes, edges=mol_to_edges(mol), vocab=vocab, name=smi))
    return graphs


def molecules_to_graphs(
    smiles: Iterable[str],
    vocab: Sequence[str] | None = None,
    hypervector_size: int = 128,
    hypervector_bits: int = 2,
    one_hot_encoding: bool = False,
    init_with=None,
):
    """Path 1: native ``GraphTsetlinMachine.graphs.Graphs`` object.

    Mirrors the reference builder API exactly
    (reference/GraphTsetlinMachine/GraphTsetlinMachine/graphs.py):
    ``set_number_of_graph_nodes`` -> ``prepare_node_configuration`` ->
    ``add_graph_node(id, name, n_outgoing_edges)`` ->
    ``prepare_edge_configuration`` -> ``add_graph_node_edge(src, dst, etype)``
    -> ``add_graph_node_property(symbol)`` -> ``encode()``.
    Node names are integer strings ("0", "1", ...); the number of outgoing
    edges per node must be declared before ``add_graph_node``.

    For TEST graphs pass ``init_with=<train Graphs>`` (reference pattern,
    examples/NoisyXORDemo.py line 88) so hypervectors/symbol ids are shared;
    ``vocab`` is then ignored.
    """
    from GraphTsetlinMachine.graphs import Graphs  # lazy: CUDA env only

    smi_list = [smi for smi in smiles if Chem.MolFromSmiles(smi) is not None]
    if init_with is not None:
        graphs = Graphs(len(smi_list), init_with=init_with)
        vocab_set = set(graphs.symbol_id.keys())
    else:
        if vocab is None:
            vocab = default_symbol_vocab()
        graphs = Graphs(
            len(smi_list),
            symbols=list(vocab),
            hypervector_size=hypervector_size,
            hypervector_bits=hypervector_bits,
            one_hot_encoding=one_hot_encoding,
        )
        vocab_set = set(vocab)
    per_mol = []
    for smi in smi_list:
        mol = Chem.MolFromSmiles(smi)
        per_mol.append((mol_to_node_symbols(mol, vocab_set), mol_to_edges(mol)))
    for graph_id, (nodes, edges) in enumerate(per_mol):
        graphs.set_number_of_graph_nodes(graph_id, len(nodes))
    graphs.prepare_node_configuration()
    for graph_id, (nodes, edges) in enumerate(per_mol):
        out_counts: dict[int, int] = {}
        for src, _dst, _et in edges:
            out_counts[src] = out_counts.get(src, 0) + 1
        for node_id in range(len(nodes)):
            graphs.add_graph_node(graph_id, str(node_id), out_counts.get(node_id, 0))
    graphs.prepare_edge_configuration()
    for graph_id, (nodes, edges) in enumerate(per_mol):
        for src, dst, etype in edges:
            graphs.add_graph_node_edge(graph_id, str(src), str(dst), etype)
    for graph_id, (nodes, _edges) in enumerate(per_mol):
        for node_id, syms in enumerate(nodes):
            for s in syms:
                graphs.add_graph_node_property(graph_id, str(node_id), s)
    graphs.encode()
    return graphs


def molecules_to_graph_json(smiles: Iterable[str], vocab: Sequence[str] | None = None) -> list[dict]:
    """Path-1-adjacent serialisation: JSON-able dicts (nodes with literal
    symbol lists, edges as {src, dst, edge_type}). The reference Graphs builder
    has no JSON loader (its API is method-based, graphs.py lines 88-162), so
    this dict form is the interchange format for the native pipeline; feed it
    to :func:`molecules_to_graphs` to obtain the real Graphs object."""
    plain = molecules_to_plain_graphs(smiles, vocab)
    out = []
    for g in plain:
        out.append(
            {
                "name": g.name,
                "nodes": [{"id": i, "symbols": syms} for i, syms in enumerate(g.node_symbols)],
                "edges": [{"src": s, "dst": d, "edge_type": et} for s, d, et in g.edges],
                "vocab": list(g.vocab),
            }
        )
    return out


if __name__ == "__main__":
    demos = ["CC(=O)Oc1ccccc1C(=O)O",  # aspirin
             "Cn1cnc2c1c(=O)[nH]c(=O)n2C",  # caffeine
             "CCO"]  # ethanol
    vocab = build_symbol_vocab(demos)
    print("dataset vocab:", vocab)
    for smi in demos:
        mol = Chem.MolFromSmiles(smi)
        print(f"\n=== {smi} ===")
        nodes = mol_to_node_symbols(mol)
        edges = mol_to_edges(mol)
        print(f"atoms={mol.GetNumAtoms()} nodes={len(nodes)}  "
              f"bond_records(directed)={len(edges)} (undirected={mol.GetNumBonds()})")
        for i, syms in enumerate(nodes):
            print(f"  node {i}: {syms}")
        etypes = sorted({et for _s, _d, et in edges})
        print(f"  edge types used: {etypes}")
        pg = molecules_to_plain_graphs([smi], vocab)[0]
        assert len(pg.node_symbols) == mol.GetNumAtoms()
    print("\nOK: adapter self-test complete.")
