# Copyright (c) 2026 Jackson Burns. MIT license.
"""Featurization caching for the Atom-JEPA-2D MVC driver.

``CuikmolmakerDataset`` featurizes SMILES per batch on every epoch (2.3.1
refuses to cache: the ``cache`` setter raises NotImplementedError). RIGR
featurization is deterministic and per-molecule (the atom/bond features of a
graph depend on no batch context), so 50 epochs re-featurize the same
molecules 50 times — at ~0.004 s/molecule that is ~half of every cell's wall
clock.

``featurize_once`` runs the batched cuik featurizer over the split in large
batches and slices each ``BatchCuikMolGraph`` back into per-molecule
``MolGraph`` objects (V, E, edge_index, rev_edge_index with local indices) —
the exact tensors the on-the-fly path produces, verified by
``tests/test_mvc_cached_featurizer.py`` against the live dataset path.

``CachedRIGRDataset`` is a chemprop-compatible Dataset yielding the same
``Datum`` the MoleculeDataset path yields, collated by the standard
``collate_batch``. MPNN training/validation/prediction is unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch

from chemprop.data.collate import Datum
from chemprop.data.molgraph import MolGraph
from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer

__all__ = ["featurize_once", "CachedRIGRDataset"]


def featurize_once(smiles: list[str],
                   featurizer: CuikmolmakerMolGraphFeaturizer,
                   batch: int = 2048) -> list[MolGraph]:
    """Per-molecule MolGraphs from the batched RIGR featurizer, computed once."""
    graphs: list[MolGraph] = []
    for start in range(0, len(smiles), batch):
        chunk = smiles[start:start + batch]
        bmg = featurizer(chunk)
        V, E = bmg.V, bmg.E
        ei, rev, b = bmg.edge_index, bmg.rev_edge_index, bmg.batch
        n_graphs = int(b.max().item()) + 1

        # atom ranges: cumulative count of atoms per graph (graphs in order)
        atom_counts = torch.bincount(b, minlength=n_graphs)
        a_end = torch.cumsum(atom_counts, 0)
        a_start = a_end - atom_counts

        # edge ranges: edges sorted by source atom, and source atoms are
        # sorted by graph, so edges of graph g form a contiguous block.
        edge_graph = b[ei[0]]
        edge_counts = torch.bincount(edge_graph, minlength=n_graphs)
        e_end = torch.cumsum(edge_counts, 0)
        e_start = e_end - edge_counts

        for g in range(n_graphs):
            va, vb = int(a_start[g]), int(a_end[g])
            ea, eb = int(e_start[g]), int(e_end[g])
            graphs.append(MolGraph(
                V[va:vb], E[ea:eb],
                ei[:, ea:eb] - va,
                rev[ea:eb] - ea,
            ))
    return graphs


@dataclass
class _Point:
    mol: MolGraph
    y: np.ndarray | None
    weight: float = 1.0
    lt_mask: np.ndarray | None = None
    gt_mask: np.ndarray | None = None


class CachedRIGRDataset(torch.utils.data.Dataset):
    """Dataset over cached MolGraphs, yielding chemprop ``Datum`` tuples.

    Mirrors MoleculeDataset.__getitem__ (the standard collate_batch path):
    ``(mol, V_d=None, X_d=None, Y, weight, lt_mask, gt_mask)``.
    """

    def __init__(self, graphs: list[MolGraph], y: np.ndarray | None = None):
        self.graphs = graphs
        self.y = y
        self.n_tasks = 1 if y is None else y.shape[1]

    def __len__(self) -> int:
        return len(self.graphs)

    def __getitem__(self, idx: int) -> Datum:
        y = None if self.y is None else self.y[idx]
        return Datum(self.graphs[idx], None, None, y, 1.0, None, None)
