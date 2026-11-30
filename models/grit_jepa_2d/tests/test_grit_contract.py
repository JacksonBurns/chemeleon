# Copyright (c) 2026 Jackson Burns. MIT license.
"""Encoder contract tests — the (bmg) -> [N, d_h] interface P3 relies on.

20 REAL molecules from the Uni-Mol corpus, RIGR-featurized with chemprop's
CuikmolmakerMolGraphFeaturizer (same substrate as atomjepa2d/data.py).
"""
from __future__ import annotations

import math

import pytest
torch = pytest.importorskip("torch")
pytest.importorskip("chemprop")   # contract tests run in the chemeleon env

from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer

from gritjepa2d.config import GRITConfig
from gritjepa2d.grit import GRITEncoder

CORPUS = "/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles"
D_H = 720


def _smiles(n=20):
    with open(CORPUS) as fh:
        return [next(fh).strip() for _ in range(n)]


def _featurizer():
    return CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")


def _small_cfg():
    """Contract tests run a small GRIT (same class, d_h=64, 3 layers, 4
    heads) for CPU speed; a full-spec instantiation test lives in
    test_param_count."""
    return GRITConfig(d_h=64, layers=3, heads=4)


def test_encoder_contract_real_molecules():
    feat = _featurizer()
    bmg = feat(_smiles(20))
    enc = GRITEncoder(_small_cfg())
    enc.eval()
    with torch.no_grad():
        node = enc(bmg)
        node2, graph = enc.forward_graph(bmg)
    G = int(bmg.batch.max().item()) + 1
    assert node.shape == (bmg.V.shape[0], 64)
    assert node2.shape == node.shape
    assert graph.shape == (G, 64)
    assert G > 1
    assert torch.isfinite(node).all()
    assert torch.isfinite(graph).all()


def test_single_atom_graph_no_crash():
    """V [1,52], E [] — no edges at all."""
    feat = _featurizer()
    bmg = feat(["C"])
    assert bmg.V.shape == (1, 52) and bmg.E.shape[0] == 0
    enc = GRITEncoder(_small_cfg())
    enc.eval()
    with torch.no_grad():
        node = enc(bmg)
        x, g = enc.forward_graph(bmg)
    # forward() returns ATOM rows only (virtual node stripped): [1, d]
    assert node.shape == (1, 64)
    assert g.shape == (1, 64)
    assert torch.isfinite(node).all() and torch.isfinite(g).all()


def test_disconnected_graph():
    """C.C — one chemprop graph, 2 atoms, 0 bonds (disconnected)."""
    feat = _featurizer()
    bmg = feat(["C.C"])
    assert bmg.V.shape == (2, 52) and bmg.E.shape[0] == 0
    enc = GRITEncoder(_small_cfg())
    enc.eval()
    with torch.no_grad():
        node = enc(bmg)
    assert node.shape == (2, 64)
    assert torch.isfinite(node).all()


def test_induced_subgraph_context_shapes():
    """atomjepa2d.subgraph.induced_subgraph_batch(ctx) + GRIT: reindexed
    batches must encode cleanly (the P3 JEPA path feeds ctx subgraphs)."""
    from atomjepa2d.subgraph import induced_subgraph_batch
    feat = _featurizer()
    bmg = feat(_smiles(8))
    keep = []
    for g in range(int(bmg.batch.max().item()) + 1):
        rows = (bmg.batch == g).nonzero(as_tuple=True)[0]
        keep.append(rows[::2] - int(rows[0]))  # local ids, every other atom
    ctx = induced_subgraph_batch(bmg, keep)
    enc = GRITEncoder(_small_cfg())
    enc.eval()
    with torch.no_grad():
        node = enc(ctx)
    assert node.shape == (ctx.V.shape[0], 64)
    assert torch.isfinite(node).all()


def test_eval_mode_determinism():
    feat = _featurizer()
    bmg = feat(_smiles(4))
    enc = GRITEncoder(_small_cfg())
    enc.eval()
    with torch.no_grad():
        a = enc(bmg)
        b = enc(bmg)
    assert torch.equal(a, b)


def test_grad_flows_to_all_params():
    """Backward on forward_graph() output: every parameter gets finite grads
    EXCEPT the final layer's edge-stream params (O_e, batch_norm1_e) — the
    last layer's edge output is structurally dead in GRIT (the reference has
    the identical property: post-mp consumes batch.x only)."""
    feat = _featurizer()
    bmg = feat(_smiles(6))
    cfg = _small_cfg()
    enc = GRITEncoder(cfg)
    enc.train()
    x, g = enc.forward_graph(bmg)
    (x.sum() + g.sum()).backward()
    dead = {f"layers.{cfg.layers - 1}.O_e.weight",
            f"layers.{cfg.layers - 1}.O_e.bias",
            f"layers.{cfg.layers - 1}.batch_norm1_e.weight",
            f"layers.{cfg.layers - 1}.batch_norm1_e.bias"}
    missing = [n for n, p in enc.named_parameters()
               if (p.grad is None or not torch.isfinite(p.grad).all())
               and n not in dead]
    assert not missing, f"no/NaN grads: {missing}"
    for n, p in enc.named_parameters():
        if n in dead:
            assert p.grad is None


def test_full_spec_param_count_and_forward():
    """Instantiate the EXACT spec config (d_h 720, L 10, H 10, RRWP 20, vn)
    on CPU: forward a tiny batch, count params."""
    feat = _featurizer()
    bmg = feat(_smiles(2))
    enc = GRITEncoder(GRITConfig())     # defaults == approved spec
    enc.eval()
    with torch.no_grad():
        node = enc(bmg)
    n_atom = bmg.V.shape[0]
    assert node.shape == (n_atom, D_H)
    assert torch.isfinite(node).all()
    nparam = sum(p.numel() for p in enc.parameters())
    print(f"SPEC param count: {nparam:,}")
    # per-layer attention: Q(720x720)+K+E(720x1440)+V+Aw+VeRow+O_h+O_e+deg
    # ~ 10 layers * ~1.6M + FFN ~2.1M/layer + embeds — sanity band:
    assert 4.0e7 < nparam < 6.0e7, nparam


def test_virtnode_rev_invariants():
    """After the virtual-node transform: rev[rev[i]] == i (involution) and
    rev swaps (src, dst)."""
    from gritjepa2d.virtnode import VirtualNodeEncoder
    feat = _featurizer()
    bmg = feat(_smiles(5))
    d = 8
    vn = VirtualNodeEncoder(d)
    V = torch.randn(bmg.V.shape[0], d)
    E = torch.randn(bmg.E.shape[0], d)
    g = vn(V, E, bmg.edge_index, bmg.rev_edge_index, bmg.batch)
    rev, ei = g.rev_edge_index, g.edge_index
    assert rev.numel() == ei.shape[1]
    assert bool((rev[rev] == torch.arange(rev.numel())).all()), "not involution"
    pairs = set(zip(ei[0].tolist(), ei[1].tolist()))
    assert len(pairs) == ei.shape[1], "duplicate (src,dst) rows"
    for i in range(ei.shape[1]):
        assert (ei[1, i].item(), ei[0, i].item()) in pairs, f"rev[{i}] not swap"
        r = int(rev[i])
        assert ei[0, r].item() == ei[1, i].item()
        assert ei[1, r].item() == ei[0, i].item()
    # atom rows keep the original bond edges first
    assert ei.shape[1] == bmg.edge_index.shape[1] + 2 * bmg.V.shape[0]
    assert g.batch.numel() == bmg.V.shape[0] + int(bmg.batch.max().item()) + 1
    assert g.virt_mask.sum() == int(bmg.batch.max().item()) + 1
    # virtual nodes: exactly 1 per graph, each connected to every atom +vn
    for gv in range(int(bmg.batch.max().item()) + 1):
        n_g = int((bmg.batch == gv).sum())
        vnid = bmg.V.shape[0] + gv
        deg_out = int((ei[0] == vnid).sum())
        deg_in = int((ei[1] == vnid).sum())
        assert deg_out == n_g and deg_in == n_g
