# Copyright (c) 2026 Jackson Burns. MIT license.
"""View construction (recipes A and B) on the 2D bond graph.

Pure torch + numpy on CPU. No torch_geometric / networkx / torch_scatter at
runtime (networkx is allowed in the tests for cross-checking).

Recipe A - ``ego_partition``: a faithful port of
``~/src/atom-jepa/atom_jepa/data/masking.py`` (``k_hop_ego_indices`` /
``ego_partition``) to the bond graph:

    * anchor ``c ~ Unif{0..n-1}``, ``k ~ Unif{1,3,5,10}``
    * ego  = {i : hop(c, i) <= k}, capped DOWN to the largest radius h <= k
      that leaves a NON-EMPTY complement (tiny/dense graphs shrink k to 0)
    * atoms unreachable from ``c`` always land in the complement
    * n < 2: both views are the whole sample, center 0  (single-atom guard)

Recipe B - ``patch_partition``: graph-JEPA random-patch views ported from
``~/src/graph-jepa/core/transform_utils/subgraph_extractors.py``
(``random_subgraph``) with the torch_sparse/metis dependency replaced by dense
N x N boolean propagation (fine at drug-like sizes, N <= 100):

    * n_patches = max(2, ceil(N / 8)), random membership (shuffled arange % P,
      shift so every patch id is used -- verbatim), k=1 expansion via the
      closed-adjacency boolean matrix,
    * one expanded patch acts as context, the complement atoms as target
      (guard: if expansion swallows the graph, fall back to the unexpanded
      patch so the complement stays non-empty, mirroring recipe A's cap).

Both functions take ONE graph (edge_index = the directed edge list, 2 x E,
both directions present) and return ``(idx_ctx, idx_tgt, anchor)`` as sorted
CPU long tensors. The RPE helper ``rpe_features`` computes the atom-level 2D
relative positional encoding features (DESIGN.md 'Atom-level 2D RPE').
"""
from __future__ import annotations

import math
from typing import List, Tuple

import numpy as np
import torch

EGO_HOPS: Tuple[int, ...] = (1, 3, 5, 10)

# RPE bucket vocabulary: distances 0..8 clamped, 9 = unreachable
RPE_DIST_BUCKETS = 10          # indices 0..8 dist, 9 unreachable
RPE_CNT_BUCKETS = 9            # counts 0..8 clamped


# --------------------------------------------------------------------------- #
# dense hop machinery (pure torch, no external graph libs)
# --------------------------------------------------------------------------- #
def dense_adjacency(edge_index: torch.Tensor, n: int) -> torch.Tensor:
    """Undirected boolean adjacency NxN from a directed 2xE edge_index."""
    A = torch.zeros(n, n, dtype=torch.bool)
    if edge_index.numel() > 0:
        A[edge_index[0], edge_index[1]] = True
        A[edge_index[1], edge_index[0]] = True
    return A


def bfs_hops_from(A: torch.Tensor, sources) -> torch.Tensor:
    """Multi-source BFS hop distances over boolean adjacency `A` (NxN).

    Returns long tensor of size N: hop distance from the nearest source,
    -1 for unreachable. Matches masking.py's BFS (undirected hops) exactly on
    the same graph.
    """
    n = A.shape[0]
    dist = torch.full((n,), -1, dtype=torch.long)
    src = torch.as_tensor(sources, dtype=torch.long)
    if src.numel() == 0:
        return dist
    frontier = torch.zeros(n, dtype=torch.bool)
    frontier[src] = True
    dist[frontier] = 0
    d = 0
    while bool(frontier.any()):
        d += 1
        frontier = A[frontier].any(dim=0) & (dist < 0)
        dist[frontier] = d
    return dist


def _adjacency_list(edge_index: torch.Tensor, n: int) -> List[List[int]]:
    """Undirected adjacency list (verbatim port of masking.py._build_adjacency)."""
    adj: List[List[int]] = [[] for _ in range(n)]
    if edge_index.numel() == 0:
        return adj
    src = edge_index[:, 0].tolist()
    dst = edge_index[:, 1].tolist()
    for a, b in zip(src, dst):
        adj[a].append(b)
        adj[b].append(a)
    return adj


def _bfs_hops_list(center: int, n: int, adj: List[List[int]]) -> List[int]:
    """Hop-distance from `center` (unreachable -> n+1). Verbatim masking.py."""
    INF = n + 1
    dist = [INF] * n
    dist[center] = 0
    frontier = [center]
    d = 0
    while frontier:
        d += 1
        nxt: List[int] = []
        for u in frontier:
            for v in adj[u]:
                if dist[v] == INF:
                    dist[v] = d
                    nxt.append(v)
        frontier = nxt
    return dist


# --------------------------------------------------------------------------- #
# recipe A: k-hop ego partition (masking.py port)
# --------------------------------------------------------------------------- #
def k_hop_ego_indices(center: int, edge_index: torch.Tensor, n: int, k: int,
                      A: torch.Tensor | None = None) -> torch.Tensor:
    """Sorted node indices of the k-hop ego-net around `center`, CAPPED so the
    complement is always non-empty. Verbatim semantics of masking.py
    (`hops` list replaced by the dense boolean adjacency `A`, both undirected
    BFS from `center`)."""
    if n <= 1:
        return torch.arange(n)
    if A is None:
        A = dense_adjacency(edge_index, n)
    dist = bfs_hops_from(A, [center])          # -1 == unreachable
    INF = n + 1
    dist = torch.where(dist < 0, torch.full_like(dist, INF), dist)
    finite = dist[dist <= n]
    reachable_max = int(finite.max().item()) if finite.numel() else 0
    hi = min(k, reachable_max)
    for h in range(hi, -1, -1):
        sel = torch.nonzero(dist <= h, as_tuple=False).view(-1)
        if sel.numel() < n:  # non-empty complement
            return sel
    return torch.tensor([center], dtype=torch.long)


def ego_partition(n: int, edge_index: torch.Tensor, rng: np.random.Generator,
                  ego_hops: Tuple[int, ...] = EGO_HOPS
                  ) -> Tuple[torch.Tensor, torch.Tensor, int]:
    """Split one graph into a k-hop ego subset and its complement.

    Returns (idx_a, idx_b, center). n < 2: both views are the whole sample.
    """
    if n < 2:
        idx = torch.arange(n)
        return idx, idx, 0
    ks = [int(h) for h in ego_hops]
    k = ks[int(rng.integers(len(ks)))]
    center = int(rng.integers(n))
    A = dense_adjacency(edge_index, n)
    idx_a = k_hop_ego_indices(center, edge_index, n, k, A=A)
    mask = torch.ones(n, dtype=torch.bool)
    mask[idx_a] = False
    idx_b = torch.nonzero(mask, as_tuple=False).view(-1)
    return idx_a, idx_b, center


# --------------------------------------------------------------------------- #
# recipe B: graph-JEPA random patches
# --------------------------------------------------------------------------- #
def patch_partition(n: int, edge_index: torch.Tensor, rng: np.random.Generator,
                    num_hops: int = 1, patch_div: int = 8
                    ) -> Tuple[torch.Tensor, torch.Tensor, int]:
    """graph-JEPA `random_subgraph` port: one expanded patch is context, the
    complement atoms are the target. Returns (idx_ctx, idx_tgt, anchor)."""
    if n < 2:
        idx = torch.arange(n)
        return idx, idx, 0
    n_patches = max(2, math.ceil(n / patch_div))
    membership = np.arange(n)
    rng.shuffle(membership)
    membership = torch.tensor(membership % n_patches)
    max_patch_id = torch.max(membership) + 1
    membership = membership + (n_patches - max_patch_id)  # verbatim shift

    seeds = torch.stack([membership == i for i in range(n_patches)])  # P x N
    node_mask = seeds.clone()
    if num_hops > 0:
        A = dense_adjacency(edge_index, n)
        closed = A.clone()
        closed.fill_diagonal_(True)          # k=1 closed neighbourhood, dense
        cur = seeds.clone()
        for _ in range(num_hops):
            cur = _bool_propagate(cur, closed)
        node_mask |= cur
    p = int(rng.integers(n_patches))
    # patch-pair edge mask (graph-JEPA `edge_mask`) is implicit: the
    # subgraph extraction keeps edges with both endpoints in ctx.
    ctx = torch.nonzero(node_mask[p], as_tuple=False).view(-1)
    if ctx.numel() >= n:
        # expansion swallowed the graph: fall back to the unexpanded seeds so
        # the complement stays non-empty (mirrors recipe A's cap).
        ctx = torch.nonzero(seeds[p], as_tuple=False).view(-1)
        if ctx.numel() >= n:
            ctx = ctx[:n - 1]
    anchor = int(torch.nonzero(seeds[p], as_tuple=False).view(-1)[0].item())
    keep = torch.ones(n, dtype=torch.bool)
    keep[ctx] = False
    tgt = torch.nonzero(keep, as_tuple=False).view(-1)
    return ctx, tgt, anchor


def _bool_propagate(mask_rows: torch.Tensor, closed: torch.Tensor) -> torch.Tensor:
    """mask_rows (P x N) boolean -> union with one closed-neighbourhood step."""
    out = mask_rows.clone()
    for i in range(mask_rows.shape[0]):
        nb = closed[mask_rows[i]].any(dim=0)
        out[i] |= nb
    return out


# --------------------------------------------------------------------------- #
# Atom-level 2D RPE features (DESIGN.md 'Atom-level 2D RPE')
# --------------------------------------------------------------------------- #
def rpe_features(n: int, edge_index: torch.Tensor, idx_ctx: torch.Tensor,
                 idx_tgt: torch.Tensor, anchor: int
                 ) -> torch.Tensor:
    """Integer RPE feature codes per target atom, shape (|idx_tgt|, 4):

    col 0: min hop-distance from target atom to the CONTEXT subgraph
           (bucketed 0..8, 9 = unreachable from any ctx atom)
    col 1: hop-distance to the anchor c (bucketed 0..8, 9 = unreachable)
    col 2: count of context neighbours at radius 1 (bucketed 0..8)
    col 3: count of context neighbours at radius 2 (bucketed 0..8)
    """
    A = dense_adjacency(edge_index, n)
    tgt = torch.as_tensor(idx_tgt, dtype=torch.long)
    ctx = torch.as_tensor(idx_ctx, dtype=torch.long)
    if tgt.numel() == 0:
        return torch.zeros(0, 4, dtype=torch.long)
    d_ctx = bfs_hops_from(A, ctx)          # dist to nearest context atom
    d_anch = bfs_hops_from(A, [anchor])
    f_d_ctx = torch.where(d_ctx[tgt] < 0,
                          torch.full_like(d_ctx[tgt], RPE_DIST_BUCKETS - 1),
                          d_ctx[tgt].clamp(max=RPE_DIST_BUCKETS - 2))
    f_d_anch = torch.where(d_anch[tgt] < 0,
                           torch.full_like(d_anch[tgt], RPE_DIST_BUCKETS - 1),
                           d_anch[tgt].clamp(max=RPE_DIST_BUCKETS - 2))
    ctx_mask = torch.zeros(n, dtype=torch.bool)
    ctx_mask[ctx] = True
    nb1 = A[tgt]                                    # (T, N) radius-1 neighbours
    cnt1 = (nb1 & ctx_mask).sum(dim=1)
    # radius-2 shell: neighbours-of-neighbours minus radius-1 (dense boolean
    # propagation via matmul, graph-JEPA style, plain torch)
    reach2 = (nb1.to(torch.float32) @ A.to(torch.float32)) > 0
    nb2 = reach2 & ~nb1
    cnt2 = (nb2 & ctx_mask).sum(dim=1)
    f_c1 = cnt1.clamp(max=RPE_CNT_BUCKETS - 1)
    f_c2 = cnt2.clamp(max=RPE_CNT_BUCKETS - 1)
    return torch.stack([f_d_ctx, f_d_anch, f_c1, f_c2], dim=1).long()
