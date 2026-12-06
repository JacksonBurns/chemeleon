# Copyright (c) 2026 Jackson Burns. MIT license.
"""RRWP — Random-Walk Return Probabilities positional encoding.

Plain-torch port of OpenGT ``opengt/transform/rrwp.py::add_full_rrwp``
(lines 37-102), the encoder GRIT uses (registered PE for
``posenc_RRWP``, invoked from opengt/transform/posenc_stats.py:196-204 with
``add_identity=True``). The reference caches the encoding per dataset; here
it is computed ON-THE-FLY per batch (dense per-graph — drug-like molecules
have N <= 100 atoms, so a [N, N, K] tensor per graph is cheap).

Semantics replicated exactly (walk_length = K = 20 here):

* row-normalised adjacency A = D^{-1} (the reference builds
  ``adj * deg_inv.view(-1, 1)``, deg = row sums of the binary adjacency;
  isolated nodes get a zero row — ``deg_inv[deg_inv == inf] = 0``).
* ``pe_list`` = [I, A, A^2, ..., A^{K-1}] (identity at column 0 via the
  add_identity=True convention -> K columns total, walks k = 0..K-1).
* abs (node) features: ``pe.diagonal()`` per walk -> [N, K]; column 0 is 1.
* rel (edge/pair) features: for a directed edge (src=u, dst=v) the value is
  ``pe[v, u, :]`` — the reference stacks ``[rel_pe_col, rel_pe_row]`` into
  edge_index (rrwp.py:80-83) so index row 0 (src) = col, row 1 (dst) = row,
  i.e. value at (src=u, dst=v) is pe[row=v, col=u]. (Row-normalised walks
  propagate right-to-left; this is the "right-mul" switch documented in
  rrwp.py:84-86.)
* ``deg`` (for log_deg) = unnormalised adjacency row sums of the ORIGINAL
  graph (rrwp.py:99-100).
"""
from __future__ import annotations

import torch
from torch import Tensor


@torch.no_grad()
def rrwp_dense(adj: Tensor, K: int) -> Tensor:
    """Dense per-graph RRWP tensor pe [N, N, K] following add_full_rrwp.

    ``adj`` is the binary [N, N] adjacency of one undirected graph stored
    with both directions (every bond appears as (u,v) and (v,u)).
    """
    N = adj.shape[0]
    dev, dt = adj.device, torch.float32
    adj = adj.to(dt)
    deg = adj.sum(dim=1)
    deg_inv = 1.0 / deg
    deg_inv[torch.isinf(deg_inv)] = 0.0
    A = adj * deg_inv.view(-1, 1)                      # D^{-1} A

    pe_list = [torch.eye(N, dtype=dt, device=dev)]     # add_identity: k=0
    out = A
    pe_list.append(out)                                # k=1
    for _ in range(2, K):
        out = out @ A
        pe_list.append(out)                            # k=2..K-1
    return torch.stack(pe_list, dim=-1)                # [N, N, K]


@torch.no_grad()
def compute_rrwp_batch(edge_index: Tensor, num_nodes: int, batch: Tensor,
                       K: int = 20) -> tuple[Tensor, Tensor]:
    """Batched RRWP on a concatenated molecule batch.

    Vectorised equivalent of the per-graph dense computation (graphs padded
    to a shared [G, Nmax, Nmax] adjacency; Nmax <= 100 for drug-like
    molecules, so the whole batch walks fit in one strided tensor). Padding
    rows of the adjacency are all-zero, so walk powers k >= 1 are exactly 0
    on padded nodes and the real-node slices are unaffected (the k=0
    identity on padded diagonal entries is never read).

    Parameters
    ----------
    edge_index : (2, E) long — directed edges, both directions per bond,
        graph-contiguous atoms (chemprop BatchCuikMolGraph convention).
    num_nodes  : N (total atoms in the batch).
    batch      : [N] graph id per atom.
    K          : walk length (posenc_RRWP.ksteps).

    Returns
    -------
    node_rrwp : [N, K] — abs features = diagonal of each walk power
        (pe.diagonal().transpose(0, 1) of the reference, rrwp.py:78).
    edge_rrwp : [E, K] — rel features for the GIVEN directed edges: row i is
        pe[dst, src] of the edge's graph (the right-mul switch, rrwp.py:80-86).
    """
    dev = edge_index.device
    # G = number of GRAPHS, not atoms. (minlength=num_nodes was padding the
    # graph axis with all-zero empty slivers: pe was [N_atoms, Nmax, Nmax, K]
    # ~30x oversized -> PCBA stage-2 CUDA OOM at bs 256, 2026-12-06.)
    graphs = int(batch.max().item()) + 1 if batch.numel() else 0
    counts = torch.bincount(batch, minlength=graphs)
    G = int(counts.numel())
    starts = torch.zeros(G + 1, dtype=torch.long, device=dev)
    starts[1:] = counts.cumsum(0).to(dev)
    Nmax = int(counts.max().item()) if G else 0

    src, dst = edge_index[0], edge_index[1]
    g_of_edge = batch[src]
    lu = src - starts[g_of_edge]
    lv = dst - starts[g_of_edge]

    # PER-GRAPH dense RRWP (opengt's per-molecule caching semantics), NOT a
    # batch-wide [G, Nmax, Nmax, K] slab: PCBA batches carry huge molecules
    # (Nmax ~ 400+), and padding every graph to Nmax costs 10-100x (OOM
    # 2026-12-06). Per-graph pe is [N_g, N_g, K]; only the walk-power loop
    # runs at the true graph size. K = 20.
    # The whole computation is fp32 (the batched path's slab was float32 and
    # autocast's fp16 matmuls cast INTO it on slice-assign; index_put is
    # strict, so pin the math to fp32 explicitly).
    dt = torch.float32
    node_rrwp = torch.zeros(num_nodes, K, dtype=dt, device=dev)
    edge_rrwp = torch.zeros(edge_index.shape[1], K, dtype=dt, device=dev)
    with torch.autocast(device_type=dev.type, enabled=False):
        _fill_rrwp(node_rrwp, edge_rrwp, G, starts, lu, lv, g_of_edge, dev, K)
    return node_rrwp, edge_rrwp


def _fill_rrwp(node_rrwp, edge_rrwp, G, starts, lu, lv, g_of_edge, dev, K):
    # group edges by graph (nodes are graph-contiguous)
    for g in range(G):
        n0, n1 = int(starts[g]), int(starts[g + 1])
        ng = n1 - n0
        if ng == 0:
            continue
        emask = (g_of_edge == g)
        eidx = emask.nonzero(as_tuple=True)[0]
        eg_src = lu[eidx]
        eg_dst = lv[eidx]
        A = torch.zeros(ng, ng, dtype=torch.float32, device=dev)
        if eidx.numel():
            A[eg_src, eg_dst] = 1.0
        deg = A.sum(dim=1)
        deg_inv = 1.0 / deg
        deg_inv[torch.isinf(deg_inv)] = 0.0
        An = A * deg_inv.view(-1, 1)                      # D^{-1} A
        # pe powers: I, A, A^2, ..., A^{K-1}
        node_rrwp[n0:n1, 0] = 1.0                          # diag(I)
        out = An
        node_rrwp[n0:n1, 1] = torch.diagonal(out)
        if eidx.numel():
            edge_rrwp[eidx, 1] = out[eg_dst, eg_src]
        for k in range(2, K):
            out = out @ An
            node_rrwp[n0:n1, k] = torch.diagonal(out)
            if eidx.numel():
                edge_rrwp[eidx, k] = out[eg_dst, eg_src]
