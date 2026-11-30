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
    counts = torch.bincount(batch, minlength=num_nodes)
    G = int(counts.numel())
    starts = torch.zeros(G + 1, dtype=torch.long, device=dev)
    starts[1:] = counts.cumsum(0).to(dev)
    Nmax = int(counts.max().item()) if G else 0

    src, dst = edge_index[0], edge_index[1]
    g_of_edge = batch[src]
    lu = src - starts[g_of_edge]
    lv = dst - starts[g_of_edge]

    A = torch.zeros(G, Nmax, Nmax, dtype=torch.float32, device=dev)
    if edge_index.shape[1]:
        A[g_of_edge, lu, lv] = 1.0

    deg = A.sum(dim=2)                                  # raw row sums [G, N]
    deg_inv = 1.0 / deg
    deg_inv[torch.isinf(deg_inv)] = 0.0
    A = A * deg_inv.unsqueeze(-1)                       # D^{-1} A

    eye = torch.zeros(G, Nmax, Nmax, dtype=torch.float32, device=dev)
    ar = torch.arange(Nmax, device=dev)
    eye[:, ar, ar] = 1.0

    pe = torch.zeros(G, Nmax, Nmax, K, dtype=torch.float32, device=dev)
    pe[..., 0] = eye
    out = A
    pe[..., 1] = out
    for k in range(2, K):
        out = out @ A
        pe[..., k] = out

    # node abs: diagonal over the node axes -> [G, Nmax, K]
    diag = pe.diagonal(dim1=1, dim2=2).transpose(1, 2)  # [G, Nmax, K]
    node_idx = torch.arange(num_nodes, device=dev)
    g_of_node = batch
    local = node_idx - starts[g_of_node]
    node_rrwp = diag[g_of_node, local]                  # [N, K]

    edge_rrwp = pe[g_of_edge, lv, lu]                   # [E, K] pe[dst, src]
    return node_rrwp, edge_rrwp
