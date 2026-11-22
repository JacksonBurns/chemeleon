# Copyright (c) 2026 Jackson Burns. MIT license.
"""Graph Convolutional Tsetlin Machine (GCTM): graph -> 2D grid -> ConvTM.

Design basis (Saeed et al. 2023, arXiv:2308.06368 "Explainable Graph-level
Tsetlin Machine Framework" and arXiv:2306.12171 "Graph Convolutional Tsetlin
Machine" applied to molecular property prediction): encode each molecular
graph as a 2D binary image = the node-adjacency block stacked with per-node
feature rows, pad with the value 2 (DON'T CARE for grid padding), and run a
classic pyTsetlinMachine ``MultiClassConvolutionalTsetlinMachine2D`` over
the image: clauses span a local filter window, shared literals over shifted
windows = "node + neighbourhood structure" motifs, shift-invariant across
the grid. Clauses keep TM interpretability: each clause is a conjunction of
window literals -> a human-readable local graph motif (:meth:`GCTM.explain`).

Grid geometry — all grids are SQUARE ``S x S`` (see :meth:`GridEncoder.fit`):
the C encoder ``Tools.c:tm_encode`` indexes image cells with ``dim_x`` =
``X.shape[1]`` as the row stride, so a non-square (H, W) array is read with
a skewed stride (windows stop corresponding to graph neighbourhoods —
verified: :mod:`scripts.gctm_time_probe`). We embed the ``H = W + F + B`` by
``W`` layout (W = node columns, F = feature rows, B = bond rows) inside a
square by setting ``S = W + F + B`` (rows stack; the node columns beyond
``n`` stay DON'T CARE pad), so stride == width == S.
Layout (top to bottom, columns = canonical node order)::

    rows [0, W)          adjacency block: A[i, j] = 1 iff bond i-j (binary)
    rows [W, W+F)        node feature rows (one cell per node column): one
                         atom-symbol row per element in the TRAIN vocab
                         (+ZUNK), AROM, HYB (S/SP/SP2/SP3/OTHER), plus
                         THERMOMETER-encoded numeric node features —
                         degree (>=2, >=3, >=4), total Hs (>=1, >=2, >=3),
                         formal charge (q<0, q>0), ring-size flags
                         (RIN3, RIN4, RIN5, RIN6P).
    rows [W+F, W+F+B)    bond-type rows: cell (row_b, column i) = 1 iff
                         atom i has an incident bond of type b (SINGLE /
                         DOUBLE / TRIPLE / AROMATIC).
    rest                 DONT_CARE pad (value 2).

Node order: canonical SMILES atom order (RDKit ``CanonicalRankAtoms``,
breakTies) over HEAVY atoms; graphs wider than the cap are pruned to the
largest connected component, then the highest-degree atoms up to the cap
(:func:`cap_nodes`, deterministic). The cap ``W`` is the dataset max heavy
atom count bounded by ``max_nodes`` (default 64) and auto-shrunk on large
datasets to keep one epoch inside the CPU time budget — runtime
~ k x n x S^3 per epoch (windows ~ S^2, literal chunks ~ S/8; calibrated
on the probe in ``output/gctm/time_probe.json``: 52.2 s/epoch at
n=3360, S=64, 500 clauses).

Padding: columns >= n (nodes) and rows >= n+F+B are 2 = DON'T CARE.
NOTE: the classic C ConvTM does NOT special-case the value 2 — in
``Tools.c`` only ``Xi == 1`` sets a positive literal bit and every other
value sets the negated bit (the MNIST demos binarise upstream with
``np.where(X >= 75, 1, 0)``). We keep the 2 coding for the documented grid
contract (pad is explicit in the array; a DON'T-CARE-aware kernel could use
it); in this C backend pad cells behave as all-negative literals. The
numpy encoder replication :func:`encode_packed` is verified BIT-EXACT
against the C kernel's own ``encoded_X`` (test_gctm.py).

Model paths (the established two-stage lesson: linear readout over clause
magnitudes wins; TM2 head lost):

* ``head='direct'``  - the ConvTM's own class-vote margin: parity-signed
  weighted sums of firing clauses (``ConvolutionalTsetlinMachine.c:
  sum_up_class_votes``), class1 - class0; regression: one binary ConvTM
  per TRAIN quantile threshold (hinge banks), mean margin squashed and
  mapped through the TRAIN label quantile function.
* ``head='readout'`` - the PROVEN pattern: frozen ConvTM -> clause-firing
  matrix (``transform``: 1 = clause fires on >=1 window) + per-group
  firing COUNTS thermometer-encoded (``two_stage.ThermometerEncoder``) ->
  LogisticRegression (cls) / Ridge (reg).

Usage::

    from gctm import GCTM
    m = GCTM(task="classification", n_clauses=500, patch_dim=(2, 2),
             epochs=25, head="readout")
    m.fit(train_smiles, y_train)          # grid vocab frozen on TRAIN only
    m.predict(test_smiles); m.score(test_smiles)   # driver aliases

Runtime: CPU (pyTsetlinMachine C lib, single-threaded). The C lib uses a
fixed fast_rand stream + global rand(); :func:`seed_libtm` reseeds rand()
so the training order is reproducible per process.
"""
from __future__ import annotations

import ctypes
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "reference", "pyTsetlinMachine")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rdkit import Chem, RDLogger  # noqa: E402
from rdkit.Chem.rdmolfiles import CanonicalRankAtoms  # noqa: E402

RDLogger.DisableLog("rdApp.*")

DONT_CARE = 2  # grid pad value (documented contract; the C kernel reads 2 as 0)

# ---------------------------------------------------------------------------
# node feature rows (fixed, compact — grid cost is O(S^3) in feature rows):
#   Z rows: one per element present in TRAIN + ZUNK fallback row
#   AROM: 1 row;  HYB: 5 rows (S, SP, SP2, SP3, OTHER)
#   THERMOMETERS: degree (>=2, >=3, >=4), total Hs (>=1, >=2, >=3),
#                 formal charge (q<0, q>0), ring-size flags (RIN3, RIN4,
#                 RIN5, RIN6P)
_HYB_ROWS = ("HYB_S", "HYB_SP", "HYB_SP2", "HYB_SP3", "HYB_OTHER")
_DEG_THERM = (2, 3, 4)
_NUMH_THERM = (1, 2, 3)
_RING_ROWS = (3, 4, 5, 6)  # RIN3, RIN4, RIN5, RIN6P (>=6 clamps)
BOND_ORDER_ROWS = ("BOND_SINGLE", "BOND_DOUBLE", "BOND_TRIPLE",
                   "BOND_AROMATIC")

_EDGE_ORDER = {
    Chem.BondType.SINGLE: "BOND_SINGLE",
    Chem.BondType.DOUBLE: "BOND_DOUBLE",
    Chem.BondType.TRIPLE: "BOND_TRIPLE",
    Chem.BondType.AROMATIC: "BOND_AROMATIC",
}

MAX_NODES_DEFAULT = 64
FIT_BUDGET_S_DEFAULT = 1200.0
# calibrated from output/gctm/time_probe.json: 52.17 s/epoch @ n=3360,S=64,
# 500 clauses (2x2 filter) -> k = 52.17 / (3360 * 64^3)
_PROBE_K = 52.17 / (3360.0 * 64 ** 3)


def seed_libtm(seed: int) -> None:
    """Seed the C TM library's training-order RNG (global rand(); the
    clause/feedback fast_rand stream is fixed-state). Best effort."""
    np.random.seed(int(seed) % (2 ** 31))
    try:
        ctypes.CDLL("libc.so.6").srand(ctypes.c_uint(int(seed) % (2 ** 31)))
    except OSError:  # pragma: no cover
        pass


# ---------------------------------------------------------------------------
# canonical node ordering + cap (deterministic)
# ---------------------------------------------------------------------------

def cap_nodes(mol: Chem.Mol, max_nodes: int) -> list[int]:
    """Heavy-atom node selection sorted by canonical SMILES atom rank.

    At or under ``max_nodes``: ALL heavy atoms (canonical order). Above:
    keep the LARGEST connected component (ties: the component containing
    the lowest canonical rank), then the highest-degree atoms (ties: lowest
    canonical rank) up to the cap. Deterministic per (mol, cap).
    """
    n = mol.GetNumAtoms()
    ranks = CanonicalRankAtoms(mol, breakTies=True)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for b in mol.GetBonds():
        ra, rb = find(b.GetBeginAtomIdx()), find(b.GetEndAtomIdx())
        if ra != rb:
            parent[ra] = rb
    comps: dict[int, list[int]] = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(i)
    best = min(comps.values(),
               key=lambda c: (-len(c), min(ranks[i] for i in c)))
    keep = best
    if len(keep) > max_nodes:
        keep = sorted(keep,
                      key=lambda i: (-mol.GetAtomWithIdx(i).GetDegree(),
                                     ranks[i]))[:max_nodes]
    return sorted(keep, key=lambda i: ranks[i])


# ---------------------------------------------------------------------------
# node feature vocabulary (frozen on TRAIN)
# ---------------------------------------------------------------------------

class GridFeatureVocab:
    """The node-feature row ladder. The ladders are structural (fixed) and
    the element rows come from the TRAIN SMILES vocab, so once fitted, grid
    geometry is identical for train and test of a seed (fit on TRAIN only —
    task contract)."""

    def __init__(self) -> None:
        self.z_list: list[int] = []

    def fit(self, smiles) -> "GridFeatureVocab":
        zs: set[int] = set()
        for s in smiles:
            mol = Chem.MolFromSmiles(str(s))
            if mol is None:
                continue
            for a in mol.GetAtoms():
                if 1 <= a.GetAtomicNum() <= 128:
                    zs.add(a.GetAtomicNum())
        self.z_list = sorted(zs)
        return self

    @property
    def n_rows(self) -> int:
        return ((len(self.z_list) + 1) + 1 + len(_HYB_ROWS)
                + len(_DEG_THERM) + len(_NUMH_THERM) + 2 + len(_RING_ROWS))

    def row_names(self) -> list[str]:
        names = [f"Z{z}" for z in self.z_list] + ["ZUNK", "AROM"]
        names += list(_HYB_ROWS)
        names += [f"DEG>={k}" for k in _DEG_THERM]
        names += [f"H>={k}" for k in _NUMH_THERM]
        names += ["QNEG", "QPOS"]
        names += [f"RIN{r}" if r < 6 else "RIN6P" for r in _RING_ROWS]
        return names

    def node_vector(self, atom: Chem.Atom, ri) -> np.ndarray:
        """Binary feature vector (length ``n_rows``) for one heavy atom."""
        bits = np.zeros(self.n_rows, dtype=np.uint8)
        pos = 0
        z = atom.GetAtomicNum()
        if z in self.z_list:
            bits[pos + self.z_list.index(z)] = 1
        else:
            bits[pos + len(self.z_list)] = 1  # ZUNK
        pos += len(self.z_list) + 1
        bits[pos] = 1 if atom.GetIsAromatic() else 0
        pos += 1
        hname = "HYB_" + atom.GetHybridization().name.replace(
            "HYBRIDIZATION_", "")
        hyb_i = _HYB_ROWS.index(hname) if hname in _HYB_ROWS else \
            _HYB_ROWS.index("HYB_OTHER")
        bits[pos + hyb_i] = 1
        pos += len(_HYB_ROWS)
        deg = atom.GetDegree()
        for k, thr in enumerate(_DEG_THERM):
            if deg >= thr:
                bits[pos + k] = 1
        pos += len(_DEG_THERM)
        nh = atom.GetTotalNumHs()
        for k, thr in enumerate(_NUMH_THERM):
            if nh >= thr:
                bits[pos + k] = 1
        pos += len(_NUMH_THERM)
        q = atom.GetFormalCharge()
        bits[pos] = 1 if q < 0 else 0
        bits[pos + 1] = 1 if q > 0 else 0
        pos += 2
        if atom.IsInRing():
            rs = min(6, ri.MinAtomRingSize(atom.GetIdx()))
            for k, r in enumerate(_RING_ROWS):
                if (r == 6 and rs >= 6) or rs == r:
                    bits[pos + k] = 1
        pos += len(_RING_ROWS)
        assert pos == self.n_rows
        return bits

    def encode_mol_features(self, mol: Chem.Mol, idx: list[int]) -> np.ndarray:
        """[len(idx), n_rows] uint8 node-feature matrix for kept atoms."""
        if not idx:
            return np.zeros((0, self.n_rows), dtype=np.uint8)
        ri = mol.GetRingInfo()
        return np.stack([self.node_vector(mol.GetAtomWithIdx(i), ri)
                         for i in idx])


# ---------------------------------------------------------------------------
# graph -> grid encoder
# ---------------------------------------------------------------------------

class GridEncoder:
    """Molecules -> fixed ``S x S`` uint8 grids (values {0,1,2}; 2 = pad).

    ``fit(smiles)`` freezes: element vocab (Z rows from TRAIN), node cap W
    (dataset max heavy atoms, bounded by ``max_nodes`` and auto-shrunk so
    the PREDICTED total ConvTM fit cost ~ ``epochs x n_banks x _PROBE_K x
    n x S^3`` (clauses/500) stays inside ``fit_budget_s`` seconds), and
    the square side ``S = W + F + B``.
    """

    def __init__(self, max_nodes: int = MAX_NODES_DEFAULT,
                 fit_budget_s: float = FIT_BUDGET_S_DEFAULT,
                 n_banks: int = 1, gnode: bool = False,
                 n_clauses: int = 500, epochs: int = 1):
        self.max_nodes = int(max_nodes)
        self.fit_budget_s = float(fit_budget_s)
        self.n_banks = max(1, int(n_banks))
        self.n_clauses = max(1, int(n_clauses))
        self.epochs = max(1, int(epochs))
        self.gnode = bool(gnode)
        self.vocab = GridFeatureVocab()
        self.bond_list = list(BOND_ORDER_ROWS)
        self.n_nodes = 0     # node columns W (incl. hub if gnode)
        self.S = 0           # grid side
        self.cap = 0         # atom cap (W - hub)
        self._b_index = {b: k for k, b in enumerate(self.bond_list)}

    def fit(self, smiles) -> "GridEncoder":
        smiles = [str(s) for s in smiles]
        self.vocab.fit(smiles)
        F, B = self.vocab.n_rows, len(self.bond_list)
        n = len(smiles)
        nmax = 0
        for s in smiles:
            m = Chem.MolFromSmiles(s)
            if m is not None:
                nmax = max(nmax, m.GetNumAtoms())
        # predicted-cost cap: total fit time ~ epochs x banks x k x n x S^3
        # (clauses scale: k was measured at 500) -> S^3 <= budget/(that)
        cost_mult = max(1.0, self.n_clauses / 500.0) * self.n_banks \
            * self.epochs
        S_bud = (self.fit_budget_s
                 / (_PROBE_K * max(1, n) * cost_mult)) ** (1.0 / 3.0)
        cap = int(S_bud) - F - B
        cap = max(16, min(cap, self.max_nodes, nmax))
        self.cap = cap
        self.n_nodes = cap + (1 if self.gnode else 0)
        self.S = self.n_nodes + F + B
        return self

    def encode_mol_grid(self, mol: Chem.Mol) -> np.ndarray:
        idx = cap_nodes(mol, self.cap)
        pos_of = {a: k for k, a in enumerate(idx)}
        nn = len(idx)
        grid = np.full((self.S, self.S), DONT_CARE, dtype=np.uint8)
        W = self.n_nodes
        # adjacency block (pad columns stay DONT_CARE)
        if nn:
            grid[:nn, :nn] = 0
            for b in mol.GetBonds():
                u, v = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
                if u in pos_of and v in pos_of:
                    i, j = pos_of[u], pos_of[v]
                    grid[i, j] = 1
                    grid[j, i] = 1
        # node feature rows
        Fm = self.vocab.encode_mol_features(mol, idx)
        if nn:
            grid[W:W + Fm.shape[1], :nn] = Fm.T
        # bond-type rows: atom i incident to bond type b -> cell 1
        if nn:
            r0 = W + Fm.shape[1]
            for bd in mol.GetBonds():
                et = _EDGE_ORDER.get(bd.GetBondType())
                if et is None:
                    continue
                k = self._b_index[et]
                for e in (bd.GetBeginAtomIdx(), bd.GetEndAtomIdx()):
                    if e in pos_of:
                        grid[r0 + k, pos_of[e]] = 1
        # virtual global hub node (opt-in): fully connected
        if self.gnode:
            h = W - 1
            grid[:nn, h] = 1
            grid[h, :nn] = 1
            grid[h, h] = 0
        return grid.astype(np.uint8)

    def encode_one(self, smiles: str) -> np.ndarray | None:
        mol = Chem.MolFromSmiles(str(smiles))
        if mol is None:
            return None
        return self.encode_mol_grid(mol)

    def encode_all(self, smiles) -> tuple[np.ndarray, np.ndarray]:
        """(X [n, S, S] uint8, keep mask); unparseable SMILES drop out."""
        xs, keep = [], []
        for s in smiles:
            g = self.encode_one(s)
            if g is None:
                keep.append(False)
                continue
            keep.append(True)
            xs.append(g)
        if not xs:
            return (np.zeros((0, self.S, self.S), dtype=np.uint8),
                    np.zeros(0, dtype=bool))
        return np.stack(xs).astype(np.uint8), np.array(keep, dtype=bool)

    # -- serialisation (grid caches keep the geometry contract) ---------------

    def get_state(self) -> dict:
        return dict(z_list=list(self.vocab.z_list),
                    bond_list=list(self.bond_list),
                    n_nodes=self.n_nodes, S=self.S, cap=self.cap,
                    max_nodes=self.max_nodes,
                    fit_budget_s=self.fit_budget_s,
                    n_banks=self.n_banks, gnode=self.gnode,
                    n_clauses=self.n_clauses, epochs=self.epochs)

    @classmethod
    def from_state(cls, st: dict) -> "GridEncoder":
        enc = cls(max_nodes=int(st["max_nodes"]),
                  fit_budget_s=float(st["fit_budget_s"]),
                  n_banks=int(st["n_banks"]), gnode=bool(st["gnode"]),
                  n_clauses=int(st["n_clauses"]))
        enc.vocab.z_list = [int(z) for z in st["z_list"]]
        enc.bond_list = list(st["bond_list"])
        enc._b_index = {b: k for k, b in enumerate(enc.bond_list)}
        enc.n_nodes = int(st["n_nodes"])
        enc.S = int(st["S"])
        enc.cap = int(st["cap"])
        return enc

    # -- geometry helpers (kernel contract) ------------------------------------

    def n_windows(self, patch: tuple[int, int]) -> int:
        ph, pw = patch
        return (self.S - ph + 1) * (self.S - pw + 1)

    def n_literals(self, patch: tuple[int, int]) -> int:
        ph, pw = patch
        return ph * pw + (self.S - ph) + (self.S - pw)


# ---------------------------------------------------------------------------
# kernel-exact window encoding (numpy) — geometry contract + interpretability
# ---------------------------------------------------------------------------

def encode_packed(X: np.ndarray, patch: tuple[int, int]) -> np.ndarray:
    """numpy replication of ``Tools.c:tm_encode`` (bit-exact, test-verified)
    for SQUARE grids and SQUARE filters: [n, nwin, chunks] uint32 words.

    Windows iterate y (rows) outer over [0, S-f), x (cols) inner over
    [0, S-f). Literal vector (before the negated mirror) =
    ``[ y-coord (S-f) | x-coord (S-f) | content f*f row-major ]``; word k,
    bit i = literal 32k+i. Content (py, px) positive iff
    ``Xi[(y+py)*S + (x+px)] == 1``; the negated mirror iff the cell != 1
    (the C kernel treats DONT_CARE=2 as 0 — documented pad behaviour).
    """
    ph, pw = patch
    if ph != pw:
        raise ValueError("square filters only (kernel px/py ranges)")
    f = ph
    n, H, W = X.shape
    if H != W:
        raise ValueError("square grids required (kernel stride = dim_x)")
    S = H
    feats = f * f + 2 * (S - f)
    m = S - f + 1                          # windows per axis
    nwin = m * m
    chunks = (2 * feats - 1) // 32 + 1
    words = np.zeros((n, nwin, chunks), dtype=np.uint32)
    flat = X.reshape(n, S * S)
    ys, xs = np.divmod(np.arange(nwin), m)  # window (row, col) anchors
    ks = np.arange(S - f)
    rows_hit = ys[:, None] > ks[None, :]    # [nwin, S-f] coord literals
    cols_hit = xs[:, None] > ks[None, :]
    b1 = 2 * (S - f)
    # content cell offsets for every (py, px): [f*f, nwin] memory indices
    offs = np.stack([(ys + py) * S + (xs + px)
                     for py in range(f) for px in range(f)])
    B = max(1, min(n, int(2e7 // max(1, nwin * 2 * feats))))  # row batch cap
    for lo in range(0, n, B):
        hi = min(n, lo + B)
        nb = hi - lo
        bits = np.zeros((nb, nwin, 2 * feats), dtype=np.uint8)
        for k in range(S - f):
            w = rows_hit[:, k]
            bits[:, w, k] = 1
            bits[:, ~w, feats + k] = 1
            w = cols_hit[:, k]
            bits[:, w, (S - f) + k] = 1
            bits[:, ~w, feats + (S - f) + k] = 1
        ones = flat[lo:hi][:, offs] == 1   # [nb, f*f, nwin]
        for c in range(f * f):
            bits[:, :, b1 + c] = ones[:, c, :]
            bits[:, :, feats + b1 + c] = ~ones[:, c, :]
        packed = np.packbits(bits, axis=2, bitorder="little")
        pad = chunks * 4 - packed.shape[2]
        if pad > 0:
            packed = np.concatenate(
                [packed, np.zeros(packed.shape[:2] + (pad,), np.uint8)],
                axis=2)
        words[lo:hi] = packed.view(np.uint32)
    return words


def clause_fire_windows(model: "GCTM", X: np.ndarray, clause: int,
                        cls: int = 1, bank: int = 0) -> np.ndarray:
    """Boolean [n, nwin]: does clause fire at each window? (numpy mirror of
    the C clause-output scan: AND over chunks of (literal-mask & window)
    == literal-mask, with the last-chunk filter.)"""
    tm = model.models[bank]
    ph, _pw = model.patch_dim
    S = model.encoder.S
    n_lit = 2 * (ph * ph + 2 * (S - ph))      # literals incl. negated mirror
    enc = encode_packed(X, model.patch_dim)
    chunks = enc.shape[2]
    nbits = tm.number_of_state_bits
    st = tm.get_state()[cls][1].reshape(tm.number_of_clauses, chunks, nbits)
    act = st[clause][:, nbits - 1].astype(np.uint32)
    last = (np.uint32((1 << (n_lit % 32)) - 1) if n_lit % 32
            else np.uint32(0xFFFFFFFF))
    ok = np.ones(enc.shape[:2], dtype=bool)
    has_include = False
    for k in range(chunks):
        mask = act[k] & (last if k == chunks - 1 else np.uint32(0xFFFFFFFF))
        if mask == 0:
            continue
        has_include = True
        ok &= (enc[:, :, k] & mask) == mask
    # predict mode: an all-exclude clause (no include literals) never fires
    if not has_include:
        ok[:] = False
    return ok


# ---------------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------------

def _make_ctm(n_clauses, T, s, patch, mil, weighted=True):
    from pyTsetlinMachine.tm import MultiClassConvolutionalTsetlinMachine2D
    return MultiClassConvolutionalTsetlinMachine2D(
        int(n_clauses), int(T), float(s), tuple(patch),
        weighted_clauses=weighted, max_included_literals=mil)


class GCTM:
    """Graph Convolutional Tsetlin Machine (module docstring = design).

    ``task='classification'``: one binary/multiclass ConvTM over the grids.
    ``task='regression'``: ``n_thresholds`` hinge banks — one ConvTM per
    TRAIN quantile threshold on binarized targets (y > tau); the readout
    (ridge) sees the concatenated firing matrices (+ thermometer counts of
    positives/negatives per bank/class), the direct head averages the
    per-bank class-1 margins.
    """

    def __init__(self, task: str = "classification", n_clauses: int = 500,
                 T: int = 1000, s: float = 2.0, patch_dim=(2, 2),
                 epochs: int = 25, max_included_literals: int = 8,
                 head: str = "readout", head_features: str = "all",
                 bits_per_count: int = 32, ridge_alpha: float = 1.0,
                 logistic_C: float = 1.0, max_nodes: int = MAX_NODES_DEFAULT,
                 fit_budget_s: float = FIT_BUDGET_S_DEFAULT,
                 gnode: bool = False, n_thresholds: int = 6,
                 seed: int = 42, shuffle_labels: bool = False,
                 shuffle_stage2: bool = False, verbose: bool = False):
        if task not in ("classification", "regression"):
            raise ValueError(f"bad task {task!r}")
        if head not in ("direct", "readout"):
            raise ValueError(f"bad head {head!r}")
        if head_features not in ("binary", "counts", "all"):
            raise ValueError(f"bad head_features {head_features!r}")
        self.task = task
        self.n_clauses = int(n_clauses)
        self.T = int(T)
        self.s = float(s)
        self.patch_dim = tuple(int(v) for v in patch_dim)
        self.epochs = int(epochs)
        self.mil = int(max_included_literals)
        self.head = head
        self.head_features = head_features
        self.bits_per_count = int(bits_per_count)
        self.ridge_alpha = float(ridge_alpha)
        self.logistic_C = float(logistic_C)
        self.max_nodes = int(max_nodes)
        self.fit_budget_s = float(fit_budget_s)
        self.gnode = bool(gnode)
        self.n_thresholds = int(n_thresholds)
        self.seed = int(seed)
        self.shuffle_labels = bool(shuffle_labels)
        self.shuffle_stage2 = bool(shuffle_stage2)
        self.verbose = bool(verbose)
        self.encoder: GridEncoder | None = None
        self.models: list = []
        self.thresholds_: np.ndarray | None = None
        self.classes_: np.ndarray | None = None
        self.timings: dict = {}
        self.n_features = 0
        self._readout = None
        self._therm = None
        self._y_lo = 0
        self._y_min = 0.0
        self._y_max = 1.0
        self._y_mean = 0.5

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(f"[gctm] {msg}", flush=True)

    def encode(self, smiles) -> tuple[np.ndarray, np.ndarray]:
        """Grids for new SMILES + keep mask (encoder geometry frozen)."""
        assert self.encoder is not None, "fit the model first"
        return self.encoder.encode_all([str(s) for s in smiles])

    # -- fit -------------------------------------------------------------------

    def fit(self, smiles, y, vocab=None):
        """Fit the grid vocab (TRAIN only), encode, the ConvTM bank(s), and
        the head. ``vocab`` accepted for driver compatibility (the grid
        vocab is the encoder's own — the graph-level symbol vocab is not
        used)."""
        smiles = [str(s) for s in smiles]
        y = np.asarray(y)
        n_banks = self.n_thresholds if self.task == "regression" else 1
        t0 = time.time()
        self.encoder = GridEncoder(max_nodes=self.max_nodes,
                                   fit_budget_s=self.fit_budget_s,
                                   n_banks=n_banks, gnode=self.gnode,
                                   n_clauses=self.n_clauses,
                                   epochs=self.epochs)
        self.encoder.fit(smiles)
        self.timings["encode_fit_s"] = time.time() - t0
        self._log(f"grid S={self.encoder.S} W={self.encoder.n_nodes} "
                  f"F={self.encoder.vocab.n_rows} "
                  f"B={len(self.encoder.bond_list)} n_banks={n_banks}")
        X, keep = self.encode(smiles)
        return self._fit_core(X, np.asarray(y)[keep])

    def fit_grids(self, X: np.ndarray, y, encoder_state: dict):
        """Fit from PRECOMPUTED grids (validation driver: encode once, run
        many head variants) with a restored frozen encoder."""
        self.encoder = GridEncoder.from_state(encoder_state)
        return self._fit_core(np.asarray(X, dtype=np.uint8), np.asarray(y))

    def _fit_core(self, X: np.ndarray, y):
        if self.shuffle_labels:
            y = np.random.RandomState(self.seed).permutation(y)
        seed_libtm(self.seed)
        t1 = time.time()
        if self.task == "classification":
            self._y_lo = int(np.min(y))
            self.classes_ = np.unique(y)
            if self.classes_.size < 2:
                raise ValueError("classification needs >= 2 train classes")
            tm = _make_ctm(self.n_clauses, self.T, self.s, self.patch_dim,
                           self.mil)
            tm.fit(X, (y.astype(int) - self._y_lo).astype(np.int32),
                   epochs=self.epochs)
            self.models = [tm]
        else:
            yv = y.astype(float)
            self._y_min, self._y_max = float(yv.min()), float(yv.max())
            self._y_mean = float(yv.mean())
            qs = np.unique(np.quantile(
                yv, np.linspace(0.1, 0.9, self.n_thresholds)))
            # drop degenerate hinge banks: the C mc_tm_update samples a
            # negative class in a while-loop that NEVER terminates when
            # number_of_classes == 1 (all-negative bank) -> require BOTH
            # classes present in the binarized targets.
            qs = np.array([t for t in qs
                           if 0.0 < float(np.mean(yv > t)) < 1.0])
            if qs.size == 0:
                qs = np.array([float(np.median(yv))]) \
                    if np.any(yv > np.median(yv)) else qs
            if qs.size == 0:
                raise ValueError("constant train target: no hinge thresholds")
            self.thresholds_ = qs
            self.models = []
            self.n_banks_fit = int(qs.size)
            for j, tau in enumerate(qs):
                yb = (yv > tau).astype(np.int32)
                tm = _make_ctm(self.n_clauses, self.T, self.s,
                               self.patch_dim, self.mil)
                tm.fit(X, yb, epochs=self.epochs)
                self.models.append(tm)
                self._log(f"bank {j + 1}/{len(qs)} tau={tau:.3f} "
                          f"({time.time() - t1:.0f}s elapsed)")
        self.timings["tm_fit_s"] = time.time() - t1
        self._log(f"ConvTM fit {len(self.models)} bank(s) in "
                  f"{self.timings['tm_fit_s']:.1f}s on {X.shape}")
        if self.head == "readout":
            t2 = time.time()
            Xf = self.head_features_matrix(X)
            yfit = (np.random.RandomState(self.seed + 7).permutation(y)
                    if self.shuffle_stage2 else y)
            self._fit_readout(Xf, yfit)
            self.timings["readout_s"] = time.time() - t2
            self.n_features = int(Xf.shape[1])
        return self

    # -- representation ---------------------------------------------------------

    def firing(self, X: np.ndarray) -> np.ndarray:
        """[n, n_banks * n_classes * n_clauses] int8: 1 = the clause fires
        on >=1 window of the grid (ConvTM ``transform``)."""
        parts = [tm.transform(X, inverted=False).astype(np.int8)
                 for tm in self.models]
        return np.concatenate(parts, axis=1)

    def counts_from_firing(self, F: np.ndarray) -> np.ndarray:
        """Per-group firing counts (the two-stage magnitude idea): for each
        bank and class, POSITIVE clauses (parity-even, add +weight to the
        vote) and NEGATIVE clauses (parity-odd) that fire.
        [n, 2 * n_banks * n_classes] int32."""
        ncls = self.models[0].number_of_classes
        C = self.n_clauses
        parts = []
        for b, _tm in enumerate(self.models):
            f = F[:, (b * ncls * C):((b + 1) * ncls * C)].reshape(-1, ncls, C)
            ev = f[:, :, 0::2].sum(axis=2)
            od = f[:, :, 1::2].sum(axis=2)
            parts.append(np.concatenate([ev, od], axis=1))
        return np.concatenate(parts, axis=1).astype(np.int32)

    def head_features_matrix(self, X: np.ndarray) -> np.ndarray:
        """Stage-2 features: thermometer(counts) bits FIRST (encoder fitted
        on TRAIN), binary firing matrix LAST, per ``head_features``."""
        F = self.firing(X)
        if self.head_features == "binary":
            return F.astype(np.uint8)
        counts = self.counts_from_firing(F)
        if self._therm is None:
            from two_stage import ThermometerEncoder
            self._therm = ThermometerEncoder(self.bits_per_count).fit(counts)
        therm = self._therm.transform(counts)
        if self.head_features == "counts":
            return therm.astype(np.uint8)
        return np.concatenate([therm, F], axis=1).astype(np.uint8)

    def _fit_readout(self, Xf: np.ndarray, y) -> None:
        from sklearn.linear_model import LogisticRegression, Ridge
        if self.task == "classification":
            self._readout = LogisticRegression(C=self.logistic_C,
                                               max_iter=5000,
                                               solver="liblinear")
            self._readout.fit(Xf.astype(np.float64), np.asarray(y).astype(int))
        else:
            self._readout = Ridge(alpha=self.ridge_alpha)
            self._readout.fit(Xf.astype(np.float64),
                              np.asarray(y, dtype=float))
        self._log(f"readout ({self.task}) fitted on {Xf.shape}")

    # -- scoring -----------------------------------------------------------------

    def margins(self, X: np.ndarray) -> np.ndarray:
        """Direct ConvTM class-vote margins per bank [n, n_banks]:
        parity-signed weighted sums over firing clauses
        (``sum_up_class_votes``), clipped to +-T, class1 - class0."""
        F = self.firing(X)
        ncls = self.models[0].number_of_classes
        C = self.n_clauses
        out = np.zeros((X.shape[0], len(self.models)))
        for b, tm in enumerate(self.models):
            f = F[:, (b * ncls * C):((b + 1) * ncls * C)].reshape(-1, ncls, C)
            parity = np.where(np.arange(C) % 2 == 0, 1.0, -1.0)
            votes = []
            for ci in range(ncls):
                w = np.asarray(tm.get_state()[ci][0], dtype=np.float64)
                votes.append((f[:, ci, :] * (w * parity)[None, :]).sum(axis=1))
            votes = np.clip(np.stack(votes, axis=1), -self.T, self.T)
            out[:, b] = ((votes[:, 1] - votes[:, 0]) if ncls > 1
                         else votes[:, 0])
        return out

    def direct_scores(self, X: np.ndarray) -> np.ndarray:
        if self.task == "classification":
            return self.margins(X)[:, 0]
        m = self.margins(X).mean(axis=1)               # ~[-2T, 2T]
        u = 1.0 / (1.0 + np.exp(-m / (self.T / 4.0)))  # squash
        anchors = np.concatenate(
            [[self._y_min], self.thresholds_, [self._y_max]])
        grid = np.linspace(0.0, 1.0, len(anchors))
        return np.interp(u, grid, anchors)

    def scores(self, smiles):
        """cls: positive-class score (readout P1 / direct margin); reg:
        predicted value. Rows aligned to PARSEABLE inputs (the
        evaluate.py driver pads unparseable rows itself via keep masks)."""
        smiles = [str(s) for s in smiles]
        X, keep = self.encode(smiles)
        if self.head == "direct":
            s = self.direct_scores(X)
        else:
            Xf = self.head_features_matrix(X)
            if self.task == "classification":
                p = self._readout.predict_proba(Xf.astype(np.float64))
                s = p[:, 1] if p.shape[1] == 2 else p
            else:
                s = self._readout.predict(Xf.astype(np.float64))
        return np.asarray(s, dtype=float)

    # -- driver aliases (evaluate.py; mirrors TwoStageGraphTM) ------------------

    def score(self, smiles):
        s = np.asarray(self.scores(smiles), dtype=float)
        if self.task == "regression":
            return np.clip(s, self._y_min, self._y_max).reshape(-1, 1)
        return np.column_stack([np.zeros_like(s), s])

    def predict(self, smiles):
        s = np.asarray(self.scores(smiles), dtype=float)
        if self.task == "regression":
            return s
        thr = 0.5 if self.head == "readout" else 0.0
        lo, hi = int(self.classes_.min()), int(self.classes_.max())
        return np.where(s > thr, hi, lo)

    def predict_value(self, smiles):
        return self.score(smiles)[:, 0]

    # -- interpretability ------------------------------------------------------------

    def literal_names(self) -> list[str]:
        """Names of the per-window literal vector (coord bits, content
        cells row-major, then the negated mirror). Content literals are
        relative to the window anchor, so each is named by its structural
        role: an offset cell of the adjacency block ('bond motif at
        (+py,+px)'), a feature row at a node offset, or a bond-type row at
        a node offset. ``self._content_roles`` keeps the block layout."""
        ph, pw = self.patch_dim
        S = self.encoder.S
        W, F = self.encoder.n_nodes, self.encoder.vocab.n_rows
        fnames = self.encoder.vocab.row_names()
        names: list[str] = []
        names += [f"anchor row>{t}" for t in range(S - ph)]
        names += [f"anchor col>{t}" for t in range(S - pw)]
        b1 = (S - ph) + (S - pw)
        for py in range(ph):
            for px in range(pw):
                names.append(self._cell_role(py, px, W, F, fnames))
        names += [f"NOT {n}" for n in names]
        self._content_roles = names[b1:b1 + ph * pw]
        return names

    def _cell_role(self, py: int, px: int, W: int, F: int,
                   fnames: list[str]) -> str:
        """The literal fires when grid cell (anchor_r + py, anchor_c + px)
        is 1. py shifts the window by rows: py=0 -> same node block (adj
        rows / feature rows for the anchor node), py=1 -> one row down."""
        B = self.encoder.bond_list
        off = f"(+{py},+{px})"
        if py < W:  # adjacency-row band: bond between nodes (r+py, c+px)
            if py == px:
                return f"adjacency diagonal {off}"
            return f"bond motif {off}"
        r = py - W
        if r < F:
            return f"feature {fnames[r]} of node {off}"
        k = r - F
        if k < len(B):
            return f"{B[k]} at node {off}"
        return f"pad cell {off}"

    def clause_config(self, clause: int, cls: int = 1, bank: int = 0):
        """(literal indices, weight, readable literals) of one clause."""
        tm = self.models[bank]
        names = self.literal_names()
        cfg = np.zeros(len(names), dtype=np.uint32)
        from pyTsetlinMachine import tm as _tmmod
        _tmmod._lib.mc_tm_clause_configuration(
            tm.mc_ctm, int(cls), int(clause), np.ascontiguousarray(cfg))
        w = int(np.asarray(tm.get_state()[cls][0])[clause])
        inc = [k for k in range(len(names)) if cfg[k] == 1]
        return inc, w, [names[k] for k in inc]

    def explain(self, n: int = 5, cls: int = 1, bank: int = 0):
        """Top clauses of one bank/class by weight:
        list of (weight, POS/NEG, literal descriptions)."""
        tm = self.models[bank]
        w = np.asarray(tm.get_state()[cls][0])
        order = np.argsort(-w)[:n]
        out = []
        for c in order:
            _inc, ww, lits = self.clause_config(int(c), cls, bank)
            out.append((int(ww), "POS" if int(c) % 2 == 0 else "NEG", lits))
        return out
