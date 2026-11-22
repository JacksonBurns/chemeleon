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
Each atom node receives one symbol per ENABLED categorical feature. The
enabled set is a comma-separated preset spec string (see :data:`PRESETS`
and :func:`resolve_features`), e.g. ``'basic,rich,xtra1,bondx'``:

* ``basic``  - ``Z<d>`` atomic number (vocab from dataset SMILES, unseen ->
  ``ZUNK``), ``DEG<d>`` degree (0..6 clamped), ``H<d>`` total Hs (0..4).
* ``rich``   - one-hot ``HYB_*`` hybridization, ``AROM``/``NONAROM``,
  ``Q*`` formal charge (clamped +-2), ``R*`` smallest ring size.
* ``xtra1``  - one-hot ``RAD*`` radical electrons, ``VAL*`` total valence,
  ``ISO*`` isotope label, ``CHI_*`` chiral tag.
* ``xtra2``  - one-hot quantized continuous props: ``EN*`` electronegativity
  bucket, ``PER*`` periodic row, ``GRP*`` group bucket.
* ``ringsz`` - ``RIN3..RIN7P`` ring-size MEMBERSHIP (multi-label: a fused
  atom in a 3-ring and a 6-ring carries both).
Bond channels (``bondx``) compose the EDGE-TYPE label (order x conjugation x
in-ring x aromaticity x stereo, ``BD_*``) - they grow the message alphabet,
not the node hypervector symbol space.

Legacy single-word specs keep their exact historical behaviour:
``'basic'`` = Z/DEG/H, ``'rich'`` = basic + HYB/AROM/Q/RING.

Bond order -> edge type symbol (no bond channels):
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
from rdkit.Chem import GetPeriodicTable

_PT = GetPeriodicTable()

__all__ = [
    "ATOM_CHANNELS",
    "EDGE_TYPE_SYMBOLS",
    "FeatureSpec",
    "GNODE_EDGE_SYMBOL",
    "GNODE_SYMBOL",
    "MAX_DEGREE",
    "MAX_NUM_HS",
    "PRESETS",
    "PRESET_NAMES",
    "PlainGraph",
    "RICH_SYMBOLS",
    "UNK_Z_SYMBOL",
    "bond_edge_type",
    "build_symbol_vocab",
    "default_symbol_vocab",
    "edge_type_vocab",
    "mol_to_node_symbols",
    "molecules_to_plain_graphs",
    "molecules_to_graphs",
    "molecules_to_graph_json",
    "resolve_features",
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

# ---------------------------------------------------------------------------
# Extended opt-in channels (features spec strings, see PRESETS below).
#
# NOTE on overlaps with 'rich' (do NOT duplicate): rich already encodes
# is_aromatic (AROM/NONAROM), formal charge (CHARGE: Q2N..Q2P), and *smallest*
# ring size (RING: R0 = acyclic, R3..R9P) — the latter is a function of
# ring-size membership, so a plain in_ring channel is redundant (RING!=R0
# implies in_ring) and ring-size MEMBERSHIP (an atom can sit in a 3-ring and a
# 6-ring at once) is added as the multi-label RINGSZ channel below.
# ---------------------------------------------------------------------------
_XTRA1_FEATURE_SETS = {
    # number of radical electrons (0 for closed-shell druglike atoms)
    "RAD": ["RAD0", "RAD1", "RAD2P"],
    # total valence incl. implicit H (RDKit GetTotalValence), clamped at 6
    "VAL": ["VAL0", "VAL1", "VAL2", "VAL3", "VAL4", "VAL5", "VAL6P"],
    # stable isotope label: 0 (natural abundance) vs nonzero (e.g. 13C/2H)
    "ISO": ["ISO0", "ISOLAB"],
    # tetrahedral stereo perception tag
    "CHI": ["CHI_UNSPECIFIED", "CHI_TETRAHEDRAL_CW", "CHI_TETRAHEDRAL_CCW",
            "CHI_TETRAHEDRAL", "CHI_OTHER", "CHI_ALLENE", "CHI_SQUAREPLANAR"],
}
XTRA1_SYMBOLS = [s for v in _XTRA1_FEATURE_SETS.values() for s in v]

_XTRA2_FEATURE_SETS = {
    # Pauling electronegativity bucketed into 4 quantile-ish bands
    # (<1.6 metal/metalloid, 1.6-2.1 C/Si, 2.1-2.6 N/S, 2.6+ O/F/halogen).
    "EN": ["EN1", "EN2", "EN3", "EN4", "ENX"],
    # periodic row: 1, 2, 3, 4+ (drives shell size -> lipophilicity trends)
    "PERIOD": ["PER1", "PER2", "PER3", "PER4P"],
    # main-group family bucket (1-2 metals, 13-14, 15, 16, 17, 18/other)
    "GROUP": ["GRP12", "GRP13", "GRP14", "GRP15", "GRP16", "GRP17", "GRP18",
              "GRPTRANS", "GRPX"],
}
XTRA2_SYMBOLS = [s for v in _XTRA2_FEATURE_SETS.values() for s in v]

# Ring-size MEMBERSHIP (multi-label: an atom in a 3-ring fused to a 6-ring
# carries both RIN3 and RIN6). Complement of rich's single RING channel.
_RINGSZ_FEATURE_SETS = {
    "RINGSZ": ["RIN3", "RIN4", "RIN5", "RIN6", "RIN7P"],
}
RINGSZ_SYMBOLS = list(_RINGSZ_FEATURE_SETS["RINGSZ"])

# Bond channels: encoded as COMPOSED EDGE-TYPE symbols (GraphTM's bond label
# alphabet), NOT node hypervector symbols, so they cost no hypervector-space
# bits — only distinct edge_type ids (bounded by MESSAGE_SIZE, default 256).
_BOND_FEATURE_SETS = {
    "CONJ": ["CONJ", "NONCONJ"],
    "BRING": ["BRIN", "BOUT"],
    "BAROM": ["BAROM", "BNONAROM"],
    "BSTEREO": ["BSTNONE", "BSTANY", "BSTE", "BSTZ", "BSTRANS", "BSTCIS"],
}

# Every atom channel: name -> (alphabet, emitter needs RingInfo?)
ATOM_CHANNELS: dict[str, list[str]] = {
    "DEG": [f"DEG{d}" for d in range(MAX_DEGREE + 1)],
    "H": [f"H{h}" for h in range(MAX_NUM_HS + 1)],
    **_RICH_FEATURE_SETS,
    **_XTRA1_FEATURE_SETS,
    **_XTRA2_FEATURE_SETS,
    **_RINGSZ_FEATURE_SETS,
}

# Feature-set presets: preset name -> atom channels (Z is always on) + bond
# channels (bond order is always the leading edge-type component). Selecting a
# spec like "basic,rich,bondx" = union of the presets' channels.
PRESETS: dict[str, dict] = {
    "basic": {"atom": ("DEG", "H"), "bond": ()},
    "rich": {"atom": ("HYB", "AROM", "CHARGE", "RING"), "bond": ()},
    "xtra1": {"atom": ("RAD", "VAL", "ISO", "CHI"), "bond": ()},
    "xtra2": {"atom": ("EN", "PERIOD", "GROUP"), "bond": ()},
    "ringsz": {"atom": ("RINGSZ",), "bond": ()},
    "bondx": {"atom": (), "bond": ("CONJ", "BRING", "BAROM", "BSTEREO")},
    # Virtual global hub node: no atom channels; handled by the gnode flag
    # (see GNODE_SYMBOL / GNODE_EDGE_SYMBOL and resolve_features).
    "gnode": {"atom": (), "bond": (), "gnode": True},
}
PRESET_NAMES = tuple(PRESETS)

# Virtual global node (preset ``gnode``): one extra hub node per graph with
# this single symbol, wired bidirectionally to EVERY atom node over edge
# type GNODE_EDGE_SYMBOL. Lets depth>=4 message passing reach the whole
# molecule through the hub and gives clauses a molecule-level locus.
GNODE_SYMBOL = "GLB"
GNODE_EDGE_SYMBOL = "HUB"

# Cheap continuous-quantized atomic props (small tables, no Descriptors calls).
_EN_TABLE = {
    1: 2.20, 5: 2.04, 6: 2.55, 7: 3.04, 8: 3.44, 9: 3.98, 11: 0.93,
    12: 1.31, 13: 1.61, 14: 1.90, 15: 2.19, 16: 2.58, 17: 3.16, 20: 1.00,
    26: 1.83, 29: 1.90, 30: 1.65, 34: 2.55, 35: 2.96, 53: 2.66, 56: 0.89,
}
_EN_BUCKETS = ((1.6, "EN1"), (2.1, "EN2"), (2.6, "EN3"), (99.0, "EN4"))
_PERIOD_ROW = {1: "PER1", 2: "PER2", 3: "PER3"}
# z -> group number for common organic/drug elements (main-group + Cr/Mn/Fe/Co/Ni/Cu/Zn)
_GROUP_TABLE = {
    1: 1, 3: 1, 4: 2, 5: 13, 6: 14, 7: 15, 8: 16, 9: 17,
    11: 1, 12: 2, 13: 13, 14: 14, 15: 15, 16: 16, 17: 17,
    19: 1, 20: 2, 24: "T", 25: "T", 26: "T", 27: "T", 28: "T",
    29: "T", 30: "T", 34: 16, 35: 17, 53: 17, 55: 1, 56: 2,
}
_GROUP_BUCKETS = {
    1: "GRP12", 2: "GRP12", 13: "GRP13", 14: "GRP14", 15: "GRP15",
    16: "GRP16", 17: "GRP17", 18: "GRP18", "T": "GRPTRANS",
}

_CHI_NAMES = {
    Chem.ChiralType.CHI_UNSPECIFIED: "CHI_UNSPECIFIED",
    Chem.ChiralType.CHI_TETRAHEDRAL_CW: "CHI_TETRAHEDRAL_CW",
    Chem.ChiralType.CHI_TETRAHEDRAL_CCW: "CHI_TETRAHEDRAL_CCW",
    Chem.ChiralType.CHI_TETRAHEDRAL: "CHI_TETRAHEDRAL",
    Chem.ChiralType.CHI_OTHER: "CHI_OTHER",
    Chem.ChiralType.CHI_ALLENE: "CHI_ALLENE",
    Chem.ChiralType.CHI_SQUAREPLANAR: "CHI_SQUAREPLANAR",
    Chem.ChiralType.CHI_TRIGONALBIPYRAMIDAL: "CHI_OTHER",
    Chem.ChiralType.CHI_OCTAHEDRAL: "CHI_OTHER",
}
_BSTEREO_NAMES = {
    Chem.BondStereo.STEREONONE: "BSTNONE",
    Chem.BondStereo.STEREOANY: "BSTANY",
    Chem.BondStereo.STEREOE: "BSTE",
    Chem.BondStereo.STEREOZ: "BSTZ",
    Chem.BondStereo.STEREOCIS: "BSTCIS",
    Chem.BondStereo.STEREOTRANS: "BSTRANS",
    Chem.BondStereo.STEREOATROPCW: "BSTANY",
    Chem.BondStereo.STEREOATROPCCW: "BSTANY",
}


@dataclass(frozen=True)
class FeatureSpec:
    """Resolved feature-set spec: which atom/bond channels are enabled."""

    atom: tuple[str, ...] = ("DEG", "H")
    bond: tuple[str, ...] = ()
    raw: str = "basic"
    gnode: bool = False  # virtual global hub node (see GNODE_* constants)

    @property
    def needs_ringinfo(self) -> bool:
        return any(c in self.atom for c in ("RING", "RINGSZ"))

    def has(self, channel: str) -> bool:
        return channel in self.atom


def resolve_features(spec: str | FeatureSpec) -> FeatureSpec:
    """Parse a preset spec string like ``'basic'`` / ``'basic,rich,bondx'``.

    Preset names (see :data:`PRESETS`):
      * ``basic``  - atom DEG/H (Z always on); bond order edge types (legacy).
      * ``rich``   - + atom HYB/AROM/CHARGE/RING (legacy 'rich' exactly).
      * ``xtra1``  - atom RAD (radical electrons) / VAL (total valence) /
        ISO (isotope labelled) / CHI (chiral tag).
      * ``xtra2``  - atom EN (electronegativity bucket) / PERIOD / GROUP.
      * ``ringsz`` - atom ring-size MEMBERSHIP multi-label RIN3..RIN7P.
      * ``bondx``  - bond edge-type composition: order + conjugation +
        in-ring + aromatic + stereo.
      * ``gnode``  - VIRTUAL GLOBAL HUB NODE: one extra node per graph
        (symbol ``GLB``, ``GNODE_SYMBOL``) wired bidirectionally to every
        atom node with edge type ``HUB`` (``GNODE_EDGE_SYMBOL``). At
        depth >= 4 the hub lets message passing traverse the WHOLE molecule
        (hub -> atom -> ... -> hub) and gives clauses a molecule-level
        locus (molecule-size / hub-scope literals). Opt-in so it can be
        ablated; it grows the node-symbol vocab by 1 and the edge-type
        alphabet by 1.
    Plain names ``'basic'`` and ``'rich'`` keep their historical meaning
    (byte-identical symbol lists to the pre-preset adapter).
    """
    if isinstance(spec, FeatureSpec):
        return spec
    atoms: list[str] = ["DEG", "H"]  # core channels: always on (legacy 'basic')
    bonds: list[str] = []
    gnode = False
    for part in [p.strip() for p in str(spec).split(",") if p.strip()]:
        if part not in PRESETS:
            raise ValueError(
                f"unknown feature preset {part!r}; choose from {PRESET_NAMES}")
        if PRESETS[part].get("gnode"):
            gnode = True
            continue
        for c in PRESETS[part]["atom"]:
            if c not in atoms:
                atoms.append(c)
        for c in PRESETS[part]["bond"]:
            if c not in bonds:
                bonds.append(c)
    return FeatureSpec(atom=tuple(atoms), bond=tuple(bonds), raw=str(spec),
                       gnode=gnode)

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


# Channel -> emitter. Each takes (atom, ctx) where ctx = (ring_info, spec)
# and returns a list of symbols. One-hot channels return exactly 1 symbol;
# RINGSZ is multi-label (0..5 symbols) — a per-categorical design choice so
# fused-ring atoms express all their rings.
def _emit_val(atom: Chem.Atom, ctx) -> list[str]:
    v = atom.GetTotalValence()
    return [f"VAL{min(v, 6)}" if v < 6 else "VAL6P"]


def _emit_rad(atom: Chem.Atom, ctx) -> list[str]:
    r = atom.GetNumRadicalElectrons()
    return ["RAD0"] if r == 0 else (["RAD1"] if r == 1 else ["RAD2P"])


def _emit_iso(atom: Chem.Atom, ctx) -> list[str]:
    return ["ISO0"] if atom.GetIsotope() == 0 else ["ISOLAB"]


def _emit_chi(atom: Chem.Atom, ctx) -> list[str]:
    return [_CHI_NAMES.get(atom.GetChiralTag(), "CHI_OTHER")]


def _emit_en(atom: Chem.Atom, ctx) -> list[str]:
    en = _EN_TABLE.get(atom.GetAtomicNum())
    if en is None:
        return ["ENX"]
    for hi, name in _EN_BUCKETS:
        if en < hi:
            return [name]
    return ["EN4"]


def _emit_period(atom: Chem.Atom, ctx) -> list[str]:
    try:
        row = int(_PT.GetRow(atom.GetAtomicNum()))
    except Exception:
        row = 0
    return [_PERIOD_ROW.get(row, "PER4P")]


def _emit_group(atom: Chem.Atom, ctx) -> list[str]:
    z = atom.GetAtomicNum()
    g = _GROUP_TABLE.get(z)
    if g is None:
        try:
            row = int(_PT.GetRow(z))
            nouter = int(_PT.GetNOuterElecs(z))
        except Exception:
            row, nouter = 0, 0
        if z == 2:
            g = 18
        elif row <= 3:
            g = nouter + (10 if nouter >= 3 else 0)
        elif (21 <= z <= 30) or (39 <= z <= 48) or (57 <= z <= 80) or z >= 104:
            g = "T"  # d/f-block
        elif 87 <= z <= 103:
            g = "T"  # actinides
        else:
            g = nouter + 10  # p-block rows 4-7
    return [_GROUP_BUCKETS.get(g, "GRPX")]


def _emit_ringsz(atom: Chem.Atom, ctx) -> list[str]:
    ri = ctx[0]
    if ri is None:
        return []
    out = []
    for size in ri.AtomRings():
        if atom.GetIdx() in size:
            s = min(7, len(size))
            sym = "RIN7P" if s >= 7 else f"RIN{s}"
            if sym not in out:
                out.append(sym)
    return out


ATOM_EMITTERS = {
    "DEG": lambda a, ctx: [f"{_DEG_PREFIX}{min(a.GetDegree(), MAX_DEGREE)}"],
    "H": lambda a, ctx: [f"{_H_PREFIX}{min(a.GetTotalNumHs(), MAX_NUM_HS)}"],
    "HYB": lambda a, ctx: [_HYB_NAMES.get(a.GetHybridization(), "HYB_UNSPECIFIED")],
    "AROM": lambda a, ctx: ["AROM" if a.GetIsAromatic() else "NONAROM"],
    "CHARGE": lambda a, ctx: [
        (lambda q: f"Q{abs(q)}{'N' if q < 0 else 'P'}" if q else "Q0")(
            max(-2, min(2, a.GetFormalCharge())))],
    "RING": lambda a, ctx: [
        (lambda rs: "R9P" if rs >= 9 else f"R{rs}")(
            min(9, ctx[0].MinAtomRingSize(a.GetIdx())) if (
                ctx[0] is not None and a.IsInRing()) else 0)],
    "VAL": _emit_val,
    "RAD": _emit_rad,
    "ISO": _emit_iso,
    "CHI": _emit_chi,
    "EN": _emit_en,
    "PERIOD": _emit_period,
    "GROUP": _emit_group,
    "RINGSZ": _emit_ringsz,
}


def _resolve_spec(features) -> FeatureSpec:
    """Accept legacy 'basic'/'rich' strings, preset spec strings, FeatureSpec."""
    if isinstance(features, FeatureSpec):
        return features
    return resolve_features(features)


def _z_symbol(z: int, vocab_set: set[str] | None = None) -> str:
    """Atomic-number symbol, mapped to UNK_Z_SYMBOL if outside the vocab."""
    sym = f"{_Z_PREFIX}{z}"
    if vocab_set is not None and sym not in vocab_set:
        return UNK_Z_SYMBOL
    return sym


def atom_node_symbols(atom: Chem.Atom, vocab_set: set[str] | None = None,
                      rich_ri=None, rich_idx: int | None = None,
                      spec: FeatureSpec | None = None) -> list[str]:
    """The one-hot categorical symbols for one RDKit atom.

    One-hot semantics: for each enabled feature (atomic number, degree,
    total Hs, + channels of the resolved :class:`FeatureSpec`) the atom
    carries EXACTLY ONE symbol of that feature's category - the category it
    belongs to (RINGSZ is the one multi-label channel: ring-size membership).
    GraphTM hypervectors OR symbol bit-sets together, so a node property set
    of {Z8, DEG2, H0} is a disjunction of matched literals, i.e. the
    categorical encoding is naturally one-hot per feature.

    Back-compat: with ``spec=None`` the legacy ``rich_ri`` argument (a
    molecule's RingInfo) enables the four ``features='rich'`` channels
    (hybridization, aromaticity, formal charge, smallest ring size).
    """
    z = atom.GetAtomicNum()
    syms = [_z_symbol(z, vocab_set)]
    if spec is None:
        syms += [
            f"{_DEG_PREFIX}{min(atom.GetDegree(), MAX_DEGREE)}",
            f"{_H_PREFIX}{min(atom.GetTotalNumHs(), MAX_NUM_HS)}",
        ]
        if rich_ri is not None:
            syms += rich_atom_symbols(atom, rich_ri)
        return syms
    ctx = (rich_ri, spec)
    for channel in spec.atom:
        syms += ATOM_EMITTERS[channel](atom, ctx)
    return syms


def mol_to_node_symbols(mol: Chem.Mol, vocab_set: set[str] | None = None,
                        features: str | FeatureSpec = "basic") -> list[list[str]]:
    """Per-atom symbol lists for a molecule (node order == RDKit atom order).

    ``features``: legacy ``'basic'`` = Z/DEG/H (default, backward compatible)
    and ``'rich'`` = + HYB/AROM/Q/RING; any preset spec string
    (``'basic,rich,xtra1,bondx'`` etc., see :data:`PRESETS`) is accepted.
    With the ``gnode`` preset the list gains a trailing VIRTUAL GLOBAL node
    (index == mol.GetNumAtoms()) carrying only :data:`GNODE_SYMBOL` — see
    :func:`mol_to_edges` for its bidirectional ``HUB`` edges.
    """
    spec = _resolve_spec(features)
    ri = mol.GetRingInfo() if spec.needs_ringinfo else None
    nodes = [atom_node_symbols(atom, vocab_set, ri, atom.GetIdx(), spec=spec)
             for atom in mol.GetAtoms()]
    if spec.gnode:
        nodes.append([GNODE_SYMBOL])
    return nodes


# Legacy bond-order edge types (basic): order -> single symbol.
_ORDER_COMP = {Chem.BondType.SINGLE: "BOND_SINGLE",
               Chem.BondType.DOUBLE: "BOND_DOUBLE",
               Chem.BondType.TRIPLE: "BOND_TRIPLE",
               Chem.BondType.AROMATIC: "BOND_AROMATIC"}

# bondx: composed edge-type alphabet (order x conjugation x ring x aromaticity
# x stereo). 4 x 2 x 2 x 2 x 6 = 192 <= default MESSAGE_SIZE (256); GraphTM
# registers edge types dynamically, so only USED combinations consume slots.
_BONDX_TYPES = [
    f"BD_{bt.name}_{cj}_{rg}_{ar}_{st}"
    for bt in (Chem.BondType.SINGLE, Chem.BondType.DOUBLE,
               Chem.BondType.TRIPLE, Chem.BondType.AROMATIC)
    for cj in ("CJ", "NC")
    for rg in ("IN", "OUT")
    for ar in ("AR", "NA")
    for st in ("NONE", "ANY", "E", "Z", "TRANS", "CIS")
]


def bond_edge_type(bond: Chem.Bond, bond_channels: tuple[str, ...] = ()) -> str | None:
    """Edge-type symbol for one bond: bond order, optionally composed with
    the enabled bond channels (conjugation, in-ring, aromatic, stereo)."""
    order = _ORDER_COMP.get(bond.GetBondType())
    if order is None:
        return None
    if not bond_channels:
        return order
    parts = [bond.GetBondType().name]
    if "CONJ" in bond_channels:
        parts.append("CJ" if bond.GetIsConjugated() else "NC")
    if "BRING" in bond_channels:
        parts.append("IN" if bond.IsInRing() else "OUT")
    if "BAROM" in bond_channels:
        parts.append("AR" if bond.GetIsAromatic() else "NA")
    if "BSTEREO" in bond_channels:
        parts.append(_BST_SHORT.get(bond.GetStereo(), "NONE"))
    return "BD_" + "_".join(parts)


_BST_SHORT = {
    Chem.BondStereo.STEREONONE: "NONE",
    Chem.BondStereo.STEREOANY: "ANY",
    Chem.BondStereo.STEREOE: "E",
    Chem.BondStereo.STEREOZ: "Z",
    Chem.BondStereo.STEREOCIS: "CIS",
    Chem.BondStereo.STEREOTRANS: "TRANS",
    Chem.BondStereo.STEREOATROPCW: "ANY",
    Chem.BondStereo.STEREOATROPCCW: "ANY",
}


def bondx_edge_vocab(bond_channels: tuple[str, ...] = ()) -> list[str]:
    """All edge-type symbols a bond-channel set can emit (for vocab accounting)."""
    if not bond_channels:
        return list(EDGE_TYPE_SYMBOLS.values())
    return list(_BONDX_TYPES)


def mol_to_edges(mol: Chem.Mol,
                 features: str | FeatureSpec = "basic") -> list[tuple[int, int, str]]:
    """Directed edge list (src, dst, edge_type); each bond appears twice.

    ``features`` selects the edge-type alphabet: legacy (no bond channels) =
    bond order only; ``bondx`` presets compose order + conjugation + in-ring
    + aromaticity + stereo into the edge-type label. Bonds with an
    unspecified/zero order (rare; e.g. some dummies) are skipped.
    With the ``gnode`` preset, the trailing VIRTUAL GLOBAL node (index
    ``mol.GetNumAtoms()``, see :func:`mol_to_node_symbols`) is connected
    bidirectionally (atom -> hub and hub -> atom) to every atom node over
    edge type :data:`GNODE_EDGE_SYMBOL`.
    """
    spec = _resolve_spec(features)
    edges: list[tuple[int, int, str]] = []
    for bond in mol.GetBonds():
        etype = bond_edge_type(bond, spec.bond)
        if etype is None:
            continue
        a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        edges.append((a, b, etype))
        edges.append((b, a, etype))
    if spec.gnode:
        hub = mol.GetNumAtoms()
        for i in range(hub):
            edges.append((i, hub, GNODE_EDGE_SYMBOL))
            edges.append((hub, i, GNODE_EDGE_SYMBOL))
    return edges


def build_symbol_vocab(
    smiles: Sequence[str],
    min_atomic_number: int = 1,
    max_atomic_number: int = 118,
    features: str | FeatureSpec = "basic",
) -> list[str]:
    """Collect the symbol alphabet over a dataset of SMILES.

    Atomic-number symbols cover only elements PRESENT in ``smiles`` and within
    ``[min_atomic_number, max_atomic_number]`` (inclusive). Degree and H
    categories are the full fixed alphabets (DEG0..DEG6, H0..H4). Edge types
    are NOT node symbols; GraphTM registers them separately (edge_type_id), so
    they are excluded from this vocab (see :data:`EDGE_TYPE_SYMBOLS`).
    ``features`` is a preset spec string (see :func:`resolve_features`): every
    enabled atom channel contributes its full fixed alphabet; plain 'basic'
    and 'rich' reproduce the pre-preset vocab exactly.
    """
    spec = _resolve_spec(features)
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
    for channel in spec.atom:
        symbols += ATOM_CHANNELS[channel]
    if spec.gnode:
        symbols.append(GNODE_SYMBOL)
    return symbols


def edge_type_vocab(features: str | FeatureSpec = "basic") -> list[str]:
    """Edge-type (bond label) alphabet a feature spec can emit.

    For hypervector-space accounting: composed bond channels enlarge the
    GraphTM edge-type alphabet (message alphabet), not the node symbol
    alphabet. The ``gnode`` preset adds the ``HUB`` edge type."""
    vocab = bondx_edge_vocab(_resolve_spec(features).bond)
    if _resolve_spec(features).gnode:
        vocab = vocab + [GNODE_EDGE_SYMBOL]
    return vocab


def default_symbol_vocab(features: str | FeatureSpec = "basic") -> list[str]:
    """Vocab for CHONSP + common halogens/boron/selenium (Z in 1..34 subset)."""
    common_z = [1, 5, 6, 7, 8, 9, 11, 12, 14, 15, 16, 17, 34, 35, 53]
    symbols = [f"{_Z_PREFIX}{z}" for z in common_z]
    symbols.append(UNK_Z_SYMBOL)
    spec = _resolve_spec(features)
    for channel in spec.atom:
        symbols += ATOM_CHANNELS[channel]
    if spec.gnode:
        symbols.append(GNODE_SYMBOL)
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
    features: str | FeatureSpec = "basic",
) -> list[PlainGraph]:
    """Path 2: generic plain-python graphs (nodes with symbol sets, directed
    edges (src, dst, etype), symbol vocab). Unparseable SMILES are skipped."""
    if vocab is None:
        vocab = default_symbol_vocab(features)
    vocab = list(vocab)
    vocab_set = set(vocab)
    spec = _resolve_spec(features)
    graphs: list[PlainGraph] = []
    for smi in smiles:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            continue
        nodes = mol_to_node_symbols(mol, vocab_set, features=spec)
        graphs.append(PlainGraph(node_symbols=nodes,
                                 edges=mol_to_edges(mol, features=spec),
                                 vocab=vocab, name=smi))
    return graphs


def molecules_to_graphs(
    smiles: Iterable[str],
    vocab: Sequence[str] | None = None,
    hypervector_size: int = 128,
    hypervector_bits: int = 2,
    one_hot_encoding: bool = False,
    init_with=None,
    features: str | FeatureSpec = "basic",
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
    spec = _resolve_spec(features)
    for smi in smi_list:
        mol = Chem.MolFromSmiles(smi)
        per_mol.append((mol_to_node_symbols(mol, vocab_set, features=spec),
                        mol_to_edges(mol, features=spec)))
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


def molecules_to_graph_json(smiles: Iterable[str], vocab: Sequence[str] | None = None,
                            features: str | FeatureSpec = "basic") -> list[dict]:
    """Path-1-adjacent serialisation: JSON-able dicts (nodes with literal
    symbol lists, edges as {src, dst, edge_type}). The reference Graphs builder
    has no JSON loader (its API is method-based, graphs.py lines 88-162), so
    this dict form is the interchange format for the native pipeline; feed it
    to :func:`molecules_to_graphs` to obtain the real Graphs object."""
    plain = molecules_to_plain_graphs(smiles, vocab, features=features)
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
