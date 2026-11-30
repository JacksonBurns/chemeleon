# Copyright (c) 2026 Jackson Burns. MIT license.
"""RRWP parity: our on-the-fly dense port vs the ORIGINAL OpenGT formula.

Primary oracle: the reference ``opengt/transform/rrwp.py::add_full_rrwp``
math (lines 37-102) recomputed explicitly in numpy per its documented
semantics (D^{-1}A row-normalised; pe = [I, A, ..., A^{K-1}] with the
add_identity=True convention; abs = pe.diagonal().transpose(0,1); rel at
directed edge (src=u, dst=v) = pe[v, u] — the right-mul switch of
rrwp.py:80-86; deg = raw adjacency row sums).

Secondary oracle (skips without torch_sparse): the reference function
itself, run on a torch_geometric Data.

Graphs (spec): chain, cycle, star, disconnected, single atom, n=20 tree.
K = 20 (Monroe rw_len).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
import torch

from gritjepa2d.rrwp import compute_rrwp_batch

K = 20


def _graphs():
    """(name, edges) — undirected bond lists; single-atom has no edges."""
    g = {}
    g["chain"] = [(i, i + 1) for i in range(6)]
    g["cycle"] = [(i, (i + 1) % 8) for i in range(8)]
    g["star"] = [(0, i) for i in range(1, 7)]
    g["disconnected"] = [(0, 1), (1, 2), (5, 6)]           # N=7, 2 comps
    g["single_atom"] = []                                    # N=1
    g["tree20"] = [((i - 1) // 2, i) for i in range(1, 20)]  # n=20 tree
    return g


def _n_nodes(name, edges):
    if name == "single_atom":
        return 1
    if name == "disconnected":
        return 7
    return max(max(e) for e in edges) + 1


def _to_directed(edges, N):
    """(2, 2E) long tensor, both directions per bond."""
    src = [u for u, v in edges] + [v for u, v in edges]
    dst = [v for u, v in edges] + [u for u, v in edges]
    return torch.tensor([src, dst], dtype=torch.long)


def _numpy_reference(edges, N, K):
    adj = np.zeros((N, N))
    for u, v in edges:
        adj[u, v] = 1.0
        adj[v, u] = 1.0
    deg = adj.sum(axis=1)
    deg_inv = np.where(deg > 0, 1.0 / np.where(deg > 0, deg, 1.0), 0.0)
    A = adj * deg_inv[:, None]
    pe_list = [np.eye(N), A]
    out = A
    for _ in range(2, K):
        out = out @ A
        pe_list.append(out)
    pe = np.stack(pe_list, axis=-1)                       # [N, N, K]
    abs_pe = np.stack([p.diagonal() for p in pe_list], axis=-1)  # [N, K]
    return abs_pe, pe, deg


def test_rrwp_shapes_and_values_numpy_oracle():
    for name, edges in _graphs().items():
        N = _n_nodes(name, edges)
        ei = _to_directed(edges, N)
        batch = torch.zeros(N, dtype=torch.long)
        abs_pe, pe, deg = _numpy_reference(edges, N, K)
        node_rrwp, edge_rrwp = compute_rrwp_batch(ei, N, batch, K)
        assert node_rrwp.shape == (N, K)
        assert edge_rrwp.shape == (ei.shape[1], K)
        d_abs = (node_rrwp - torch.from_numpy(abs_pe)).abs().max().item()
        if ei.shape[1]:
            ref_edge = pe[ei[1].numpy(), ei[0].numpy()]   # pe[dst, src]
            d_edge = (edge_rrwp - torch.from_numpy(ref_edge)).abs().max().item()
        else:
            d_edge = 0.0
        print(f"RRWP {name}: node diff {d_abs:.2e}, edge diff {d_edge:.2e}")
        assert d_abs < 1e-6, (name, d_abs)
        assert d_edge < 1e-6, (name, d_edge)
        # k=0 column = identity -> 1.0 for every node (add_identity)
        assert torch.allclose(node_rrwp[:, 0], torch.ones(N))


def test_rrwp_batched_equals_per_graph():
    """Concatenated multi-graph batch == per-graph results (no cross-graph
    walk leakage)."""
    g = _graphs()
    ei_parts, batch_parts, lo, edge_lo = [], [], 0, 0
    per = []
    for name, edges in g.items():
        N = _n_nodes(name, edges)
        ei = _to_directed(edges, N) + lo
        ei_parts.append(ei)
        batch_parts.append(torch.full((N,), len(batch_parts), dtype=torch.long))
        per.append((name, edges, N, lo, edge_lo))
        edge_lo += ei.shape[1]
        lo += N
    ei = torch.cat(ei_parts, dim=1)
    batch = torch.cat(batch_parts)
    n_all, e_all = compute_rrwp_batch(ei, lo, batch, K)
    for name, edges, N, base, erow in per:
        abs_pe, pe, _ = _numpy_reference(edges, N, K)
        d = (n_all[base:base + N] - torch.from_numpy(abs_pe)).abs().max().item()
        assert d < 1e-6, (name, d)
        E = 2 * len(edges)
        if E:
            sub = ei[:, erow:erow + E] - base
            ref = pe[sub[1].numpy(), sub[0].numpy()]
            d = (e_all[erow:erow + E] - torch.from_numpy(ref)).abs().max().item()
            assert d < 1e-6, (name, d)


def test_deg_log_matches_reference_semantics():
    """Reference rrwp.py:99 sets log_deg = log(deg+1) with deg = RAW
    adjacency row sums. GRIT's get_log_deg counts IN-degree on the directed
    batch — identical on symmetric (both-direction) graphs."""
    from gritjepa2d.grit import get_log_deg
    for name, edges in _graphs().items():
        N = _n_nodes(name, edges)
        ei = _to_directed(edges, N)
        _, _, deg = _numpy_reference(edges, N, K)
        ld = get_log_deg(ei, N)
        ref = np.log(deg + 1.0)
        d = float(np.abs(ld.view(-1).numpy() - ref).max())
        assert d < 1e-6, (name, d)


def test_rrwp_against_reference_transform():
    """Secondary oracle: the reference add_full_rrwp itself (needs
    torch_sparse). Skips if unavailable."""
    pytest.importorskip("torch_sparse")
    pytest.importorskip("torch_geometric")
    OpenGT = Path.home() / "src" / "OpenGT"
    pkg = ModuleType("opengt")
    pkg.__path__ = [str(OpenGT / "opengt")]
    sys.modules.setdefault("opengt", pkg)
    spec = importlib.util.spec_from_file_location(
        "opengt.transform.rrwp_ref", OpenGT / "opengt" / "transform" / "rrwp.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from torch_geometric.data import Data

    g = _graphs()
    ei_parts, batch_parts, lo = [], [], 0
    for name, edges in g.items():
        N = _n_nodes(name, edges)
        ei_parts.append(_to_directed(edges, N) + lo)
        batch_parts.append(torch.full((N,), len(batch_parts), dtype=torch.long))
        lo += N
    ei = torch.cat(ei_parts, dim=1)
    batch = torch.cat(batch_parts)

    d = Data(edge_index=ei, batch=batch, num_nodes=lo)
    d = mod.add_full_rrwp(d, walk_length=K, add_identity=True)
    node_ref, edge_ref = compute_rrwp_batch(ei, lo, batch, K)
    d_abs = (d.rrwp - node_ref).abs().max().item()
    print(f"RRWP-vs-reference abs max diff: {d_abs:.2e}")
    assert d_abs < 1e-6
    # rel: reference rrwp_index = [col, row] stacked -> row0 = src
    idx, val = d.rrwp_index, d.rrwp_val
    lut = {(int(a), int(b)): val[i] for i, (a, b)
           in enumerate(zip(idx[0].tolist(), idx[1].tolist()))}
    diffs = [(edge_ref[j] - lut[(int(ei[0, j]), int(ei[1, j]))]).abs().max().item()
             for j in range(ei.shape[1])]
    d_edge = max(diffs) if diffs else 0.0
    print(f"RRWP-vs-reference edge max diff: {d_edge:.2e}")
    assert d_edge < 1e-6
