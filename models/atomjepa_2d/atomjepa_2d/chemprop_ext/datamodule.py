# Copyright (c) 2026 Jackson Burns. MIT license.
"""RIGR data pipeline glue for chemprop 2.3.1 fine-tuning.

**chemprop 2.3.1 API gap #1:** the task brief's ``chemprop.data.MolGraphDatamodule``
does not exist in 2.3.1 (no ``*DataModule`` class anywhere in the package —
grep-verified; the PR will add it). 2.3.1's batch-featurizer path is:

    LazyMoleculeDatapoint(smiles, y=...)  ->  CuikmolmakerDataset(data, featurizer)
    ->  chemprop.data.build_dataloader(dataset, batch_size, ...)

``CuikmolmakerDataset`` featurizes per batch on the fly (``__getitems__`` ->
``featurizer(list_of_smiles) -> BatchCuikMolGraph``), collated by
``collate_cuik_batch`` — i.e. exactly the RIGR batch featurizer wiring,
verified end-to-end in ``tests/test_finetune.py``.

This module: benchmark row lists -> train/val/test loaders with per-task
label standardization (reg), official-split handling, 10% seeded val carve.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from rdkit import Chem
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader

from chemprop.data import (CuikmolmakerDataset, LazyMoleculeDatapoint,
                           build_dataloader)
from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer

__all__ = ["RIGR_FEATURIZER", "parseable_mask", "build_cuik_loaders",
           "carve_val", "BenchmarkSplit"]

# module-level factory helper; the featurizer object itself is created per
# dataset instance so workers fork a fresh Rust kernel handle.
def rigr_featurizer() -> CuikmolmakerMolGraphFeaturizer:
    return CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")


RIGR_FEATURIZER = rigr_featurizer()  # reusable (stateless) instance


def parseable_mask(smiles: Sequence[str]) -> np.ndarray:
    """RDKit-parsability mask (chemprop's make_mol raises on the rest)."""
    return np.array([Chem.MolFromSmiles(s) is not None for s in smiles],
                    dtype=bool)


def carve_val(n_train: int, seed: int, frac: float = 0.10) -> np.ndarray:
    """Indices of a seeded ``frac`` carve of the train rows (official polaris
    splits expose no val subset — polaris 0.13 ``get_train_test_split`` only)."""
    rng = np.random.RandomState(seed)
    idx = rng.permutation(n_train)
    return idx[: max(1, int(round(frac * n_train)))]


@dataclass
class BenchmarkSplit:
    """Cleaned per-benchmark arrays after parseability filtering."""
    train_smiles: np.ndarray
    y_train: np.ndarray
    val_smiles: np.ndarray
    y_val: np.ndarray
    test_smiles: np.ndarray
    y_test: np.ndarray | None       # None for polaris (hidden test)
    test_keep: np.ndarray           # parseability mask over ORIGINAL test rows
    is_cls: bool


def make_datasets(train: BenchmarkSplit, batch_size: int, num_workers: int,
                  seed: int, shuffle_train: bool = True
                  ) -> tuple[DataLoader, DataLoader, DataLoader, StandardScaler | None]:
    """CuikmolmakerDataset loaders for train/val/test; reg labels standardized
    on TRAIN-fold stats (scaler returned for the head's UnscaleTransform)."""
    feat = rigr_featurizer()
    y = train.y_train.reshape(-1, 1).astype(float)
    scaler: StandardScaler | None = None
    if not train.is_cls:
        scaler = StandardScaler().fit(y)
        y_tr = scaler.transform(y).ravel()
        y_val = scaler.transform(train.y_val.reshape(-1, 1)).ravel()
    else:
        y_tr = train.y_train.astype(float)
        y_val = train.y_val.astype(float)

    def datapoints(smis, ys):
        return [LazyMoleculeDatapoint(smi, y=None if ys is None
                                      else np.asarray([float(v) for v in np.atleast_1d(ys[i])]))
                for i, smi in enumerate(smis)]

    tr_ds = CuikmolmakerDataset(datapoints(train.train_smiles, y_tr), feat)
    va_ds = CuikmolmakerDataset(datapoints(train.val_smiles, y_val), feat)
    te_ds = CuikmolmakerDataset(datapoints(train.test_smiles, None), feat)

    train_dl = build_dataloader(tr_ds, batch_size=batch_size,
                                num_workers=num_workers, shuffle=shuffle_train,
                                seed=seed)
    val_dl = build_dataloader(va_ds, batch_size=batch_size,
                              num_workers=num_workers, shuffle=False)
    test_dl = build_dataloader(te_ds, batch_size=batch_size,
                               num_workers=num_workers, shuffle=False)
    return train_dl, val_dl, test_dl, scaler
