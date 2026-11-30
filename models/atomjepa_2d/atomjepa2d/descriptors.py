# Copyright (c) 2026 Jackson Burns. MIT license.
"""Curated molecular descriptors ``x_d`` for the ``atomjepa2d_mtc`` arm.

Sixteen RDKit descriptors, computed from SMILES, concatenated to the pooled
message-passing embedding in front of the FFN head
(``input_dim = d_h(2048) + 16``). The arm spec fixes the list — cheap,
universal, ADME-interpretable 2D descriptors — and forbids label-derived
features (nothing here reads a target column).

``MPNN.fingerprint`` already provides the concatenation point:
``torch.cat((agg(H_v), X_d_transform(X_d)), dim=1)``. The descriptor block is
scaled by a ``StandardScaler`` **fit on the fold's TRAIN rows only** (the
val/test rows are transformed with those train statistics — the same
leak-free rule the labels already follow), handed to the model as
``X_d_transform=ScaleTransform.from_standard_scaler(scaler)`` exactly as
chemprop's own ``normalize_inputs`` CLI path does.
"""
from __future__ import annotations

import numpy as np
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdMolDescriptors
from sklearn.preprocessing import StandardScaler

RDLogger.DisableLog("rdApp.*")

__all__ = ["DESCRIPTOR_NAMES", "compute_descriptors", "fit_descriptor_scaler"]


def _first(module, *names):
    """First callable attribute present on ``module`` (RDKit renames across releases)."""
    for n in names:
        fn = getattr(module, n, None)
        if callable(fn):
            return fn
    return None


def _formal_charge(mol) -> float:
    return float(Chem.GetFormalCharge(mol))


def _n_halogens(mol) -> float:
    return float(sum(1 for a in mol.GetAtoms() if a.GetAtomicNum() in (9, 17, 35, 53)))


def _aromatic_proportion(mol) -> float:
    n_arom = rdMolDescriptors.CalcNumAromaticRings(mol)
    n_rings = rdMolDescriptors.CalcNumRings(mol)
    return n_arom / n_rings if n_rings else 0.0


# name -> callable(Mol) -> float. Each resolves through the RDKit names that
# exist in this env (2026.03.6: MolMR not MolarRefractivity, fr_halogen not
# CalcNumHalogenAtoms, Chem.GetFormalCharge not Descriptors.FormalCharge).
_DESCRIPTOR_FNS: dict[str, object] = {
    "ExactMolWt": Descriptors.ExactMolWt,
    "TPSA": Descriptors.TPSA,
    "MolLogP": Descriptors.MolLogP,
    "NumRotatableBonds": rdMolDescriptors.CalcNumRotatableBonds,
    "NumHBD": rdMolDescriptors.CalcNumHBD,
    "NumHBA": rdMolDescriptors.CalcNumHBA,
    "NumAromaticRings": rdMolDescriptors.CalcNumAromaticRings,
    "RingCount": Descriptors.RingCount,
    "FractionCSP3": Descriptors.FractionCSP3,
    "HeavyAtomCount": Descriptors.HeavyAtomCount,
    "NumHalogenAtoms": _n_halogens,
    "FormalCharge": _formal_charge,
    "BertzCT": Descriptors.BertzCT,
    "NumHeteroatoms": rdMolDescriptors.CalcNumHeteroatoms,
    "AromaticProportion": _aromatic_proportion,
    "MolarRefractivity": _first(Descriptors, "MolarRefractivity", "MolMR"),
}
assert all(callable(f) for f in _DESCRIPTOR_FNS.values()), \
    "descriptor resolver missing an RDKit function in this env"

DESCRIPTOR_NAMES: list[str] = list(_DESCRIPTOR_FNS)
D_XD = len(DESCRIPTOR_NAMES)          # 16


def compute_descriptors(smiles: list[str]) -> np.ndarray:
    """(n, 16) float64 descriptor matrix in ``DESCRIPTOR_NAMES`` order.

    Unparseable SMILES raise: the MVC master tables are 100% parseable
    (study README), so a NaN block would flag a data bug rather than paper
    over it.
    """
    X = np.zeros((len(smiles), D_XD), dtype=np.float64)
    for i, smi in enumerate(smiles):
        mol = Chem.MolFromSmiles(str(smi))
        if mol is None:
            raise ValueError(f"unparseable SMILES in descriptor block: {smi!r}")
        for j, name in enumerate(DESCRIPTOR_NAMES):
            X[i, j] = float(_DESCRIPTOR_FNS[name](mol))
    return X


def fit_descriptor_scaler(X_train: np.ndarray) -> StandardScaler:
    """``StandardScaler`` fit on the fold's TRAIN descriptor rows only.

    Degenerate columns (zero train variance) get scale 1.0 (identity) —
    sklearn does the same — and non-finite values are zeroed so a constant
    descriptor cannot inject NaN into the head.
    """
    X = np.where(np.isfinite(X_train), X_train, 0.0)
    scaler = StandardScaler().fit(X)
    scale = np.asarray(scaler.scale_, dtype=float)
    scale[~np.isfinite(scale) | (scale <= 0)] = 1.0
    scaler.scale_ = scale
    scaler.var_ = scale ** 2
    return scaler
