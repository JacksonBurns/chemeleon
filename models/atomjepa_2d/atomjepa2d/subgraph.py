# Copyright (c) 2026 Jackson Burns. MIT license.
"""Induced-subgraph extraction from a ``BatchCuikMolGraph``.

Pure torch (no torch_geometric / torch_scatter): given a per-graph keep-atom
set, produce a reindexed ``BatchCuikMolGraph`` containing exactly the kept
atoms, the edges with BOTH endpoints kept (reindexed), and a rebuilt
``rev_edge_index``.

chemprop 2.3.1 ``BatchCuikMolGraph`` invariants used:
    * ``edge_index`` is (2, E) directed COO; every bond appears twice.
    * ``rev_edge_index`` is an involution mapping edge row i (v->w) to the
      row of the reverse edge (w->v)  (verified empirically).
    * ``batch`` is non-decreasing (concatenation order of the graphs).

Layout note: the sub-batch's ``edge_index`` rows are re-sorted in ascending
(src, dst) order via a stable sort. The bond message-passing loop uses edge
rows only as a set (scatter on dst, gather on src, reverse pairs via
rev_edge_index) and ``initialize``'s ``W_i`` is row-local, so any permutation
of the edge rows -- applied consistently to ``E`` and conjugated through
``rev_edge_index`` -- leaves the encoder output IDENTICAL. Sorting restores
the featurizer's own convention.
"""
from __future__ import annotations

from typing import List

import torch
from torch import Tensor

from chemprop.featurizers import BatchCuikMolGraph


def induced_subgraph_batch(bmg: BatchCuikMolGraph,
                           keep: List[Tensor]
                           ) -> BatchCuikMolGraph:
    """Induced subgraph per graph in a batch.

    Parameters
    ----------
    bmg : the full batched molecular graph (fields V, E, edge_index,
        rev_edge_index, batch; CPU tensors)
    keep : one 1-D long tensor per graph (len == number of graphs in bmg) of
        atom indices to KEEP in that graph (need not be sorted; duplicates
        are dropped)

    Returns
    -------
    BatchCuikMolGraph with only kept atoms and fully-internal edges, atoms
    reindexed graph-by-graph, and a rebuilt rev_edge_index. Graphs keeping 0
    atoms are represented by 0 nodes (chemprop's Aggregation tolerates empty
    graphs; our pipeline always keeps >= 1 atom per graph).
    """
    V, E, ei, rev, batch = bmg.V, bmg.E, bmg.edge_index, bmg.rev_edge_index, bmg.batch
    n_total = V.shape[0]
    n_graphs = len(keep)

    # graph boundaries on the global atom axis (batch is non-decreasing)
    counts = torch.bincount(batch, minlength=n_graphs)
    starts = torch.cat([torch.zeros(1, dtype=torch.long), counts.cumsum(0)[:-1]])

    # global keep mask -> global atom -> new atom id (-1 = dropped)
    keep_mask = torch.zeros(n_total, dtype=torch.bool)
    for g, kg in enumerate(keep):
        kg = torch.unique(kg.to(torch.long))
        keep_mask[starts[g] + kg] = True
    kept_atoms = torch.nonzero(keep_mask, as_tuple=False).view(-1)   # ascending
    new_atom = torch.full((n_total,), -1, dtype=torch.long)
    new_atom[kept_atoms] = torch.arange(kept_atoms.numel(), dtype=torch.long)
    g_of_atom = torch.searchsorted(starts, torch.arange(n_total), right=True) - 1
    g_new = g_of_atom[kept_atoms]                 # non-decreasing: graph order kept

    # global edge -> new edge ids: keep edges with BOTH endpoints kept
    ns = new_atom[ei[0]]
    nd = new_atom[ei[1]]
    kept_rows = torch.nonzero((ns >= 0) & (nd >= 0), as_tuple=False).view(-1)
    edge_lut = torch.full((ei.shape[1],), -1, dtype=torch.long)
    edge_lut[kept_rows] = torch.arange(kept_rows.numel(), dtype=torch.long)
    rev_new = edge_lut[rev[kept_rows]]            # -1 can't occur (rev of kept
    assert bool((rev_new >= 0).all()), "rev_edge_index not closed under kept edges"

    # stable-sort kept edge rows by (new src, new dst) -> chemprop convention
    ks, kd = ns[kept_rows], nd[kept_rows]
    order = torch.argsort(ks * (kept_atoms.numel() + 1) + kd, stable=True)
    inv = torch.empty_like(order)
    inv[order] = torch.arange(order.numel())
    # row i (kept space) moves to sorted position inv[i]; conjugate rev:
    # rev_sorted[j] = inv[ rev_pre[ order[j] ] ]
    rev_new = inv[rev_new[order]]
    eidx_new = torch.stack([ks[order], kd[order]])
    E_new = E[kept_rows[order]]

    return BatchCuikMolGraph(
        V=V[kept_atoms],
        E=E_new,
        edge_index=eidx_new,
        rev_edge_index=rev_new,
        batch=g_new,
    )
