# Copyright (c) 2026 Jackson Burns. MIT license.
"""Parity gate: our plain-torch GRIT port vs the ORIGINAL OpenGT math.

Route A (live reference): imports the actual
``opengt.layer.grit_layer.MultiHeadAttentionLayerGritSparse`` /
``GritTransformerLayer`` from ~/src/OpenGT (sys.path via conftest) and
runs them side-by-side with our port on IDENTICAL fp32 CPU inputs,
identical weights (1:1 state_dict copy), eval mode, BN running stats
pre-seeded via the shared state_dict.

This test module is ONLY collected in the `gritpar` env (torch 2.14.0+cu130
== chemeleon's torch; + torch_geometric + torch_scatter + opt_einsum +
yacs). In the chemeleon env the module-level importorskip skips it.
"""
from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

pytest.importorskip("torch_geometric")
pytest.importorskip("torch_scatter")
pytest.importorskip("opt_einsum")
pytest.importorskip("yacs")

import torch
from yacs.config import CfgNode as CN

from gritjepa2d.grit import GritTransformerLayer, MultiHeadAttentionLayerGrit

OPENGT = Path.home() / "src" / "OpenGT"


def _load_ref(name: str, rel: str):
    """Load an opengt submodule by file path without triggering the heavy
    opengt/__init__.py (which drags in ogb/torch_sparse/signnet encoders)."""
    pkg = types.ModuleType("opengt")
    pkg.__path__ = [str(OPENGT / "opengt")]
    sys.modules.setdefault("opengt", pkg)
    parent = "opengt.layer"
    if parent not in sys.modules:
        lp = types.ModuleType(parent)
        lp.__path__ = [str(OPENGT / "opengt" / "layer")]
        sys.modules[parent] = lp
    spec = importlib.util.spec_from_file_location(name, OPENGT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_ref = _load_ref("opengt.layer.grit_layer", "opengt/layer/grit_layer.py")
RefMHA = _ref.MultiHeadAttentionLayerGritSparse
RefLayer = _ref.GritTransformerLayer


def _ref_cfg():
    cfg = CN()
    cfg.bn_momentum = 0.1
    cfg.bn_no_runner = False
    cfg.rezero = False
    cfg.update_e = True
    cfg.attn = CN({"use": True, "deg_scaler": True, "use_bias": False,
                   "clamp": 5.0, "act": "relu", "edge_enhance": True,
                   "full_attn": False, "norm_e": True, "O_e": True})
    return cfg


def _toy_graph(n=37, p=0.12, seed=7):
    g = torch.Generator().manual_seed(seed)
    ei = []
    for i in range(n):
        for j in range(i + 1, n):
            if torch.rand(1, generator=g).item() < p:
                ei.append((i, j))
                ei.append((j, i))
    ei = torch.tensor(ei, dtype=torch.long).t().contiguous()
    return ei


def _batch_obj(ei, n, ng=3):
    from torch_geometric.data import Data
    counts = [n // ng + (1 if k < n % ng else 0) for k in range(ng)]
    batch = torch.cat([torch.full((c,), k, dtype=torch.long)
                       for k, c in enumerate(counts)])
    b = Data(edge_index=ei, batch=batch, num_nodes=n)
    return b


D = 40      # parity dims: small for CPU fp32, exercises every code path
H = 5       # heads (d_head 8)
CLAMP = 5.0


def _make_pair(seed=1234):
    torch.manual_seed(seed)
    mine = MultiHeadAttentionLayerGrit(in_dim=D, out_dim=D // H, num_heads=H,
                                       use_bias=False, clamp=CLAMP,
                                       dropout=0.0, act="relu",
                                       edge_enhance=True)
    ref = RefMHA(in_dim=D, out_dim=D // H, num_heads=H, use_bias=False,
                 clamp=CLAMP, dropout=0.0, act="relu", edge_enhance=True,
                 cfg=CN())
    sd = mine.state_dict()
    missing, unexpected = ref.load_state_dict(sd, strict=True), None
    ref.eval(); mine.eval()
    return mine, ref


@torch.no_grad()
def test_mha_attn_parity():
    mine, ref = _make_pair()
    ei = _toy_graph()
    N = 37
    x = torch.randn(N, D)
    ea = torch.randn(ei.shape[1], D)
    b = _batch_obj(ei, N)
    b.x = x
    b.edge_attr = ea
    h_ref, e_ref = ref(b)
    h_mine, e_mine = mine(x, ei, ea)
    dh = (h_ref - h_mine).abs().max().item()
    de = (e_ref - e_mine).abs().max().item()
    print(f"MHA parity max-diff: h {dh:.3e}  e {de:.3e}")
    assert dh < 1e-5, f"node feats max diff {dh}"
    assert de < 1e-5, f"edge feats max diff {de}"


@torch.no_grad()
def test_grit_layer_parity():
    torch.manual_seed(99)
    mine = GritTransformerLayer(in_dim=D, out_dim=D, num_heads=H,
                                dropout=0.0, attn_dropout=0.0,
                                layer_norm=False, batch_norm=True,
                                residual=True, act="relu", norm_e=True,
                                O_e=True, bn_momentum=0.1, clamp=CLAMP,
                                use_bias=False, edge_enhance=True,
                                deg_scaler=True, attn_act="relu", ffn_mult=2)
    ref = RefLayer(in_dim=D, out_dim=D, num_heads=H, dropout=0.0,
                   attn_dropout=0.0, layer_norm=False, batch_norm=True,
                   residual=True, act="relu", norm_e=True, O_e=True,
                   cfg=_ref_cfg())
    # seed BN running stats identically via a shared pre-seeded state dict
    sd = mine.state_dict()
    for key in list(sd):
        if "running_mean" in key:
            sd[key] = torch.randn_like(sd[key]) * 0.3
        if "running_var" in key:
            sd[key] = torch.rand_like(sd[key]) * 2.0 + 0.5
    mine.load_state_dict(sd)
    ref.load_state_dict(sd, strict=True)
    mine.eval(); ref.eval()

    ei = _toy_graph()
    N = 37
    x = torch.randn(N, D)
    ea = torch.randn(ei.shape[1], D)
    b = _batch_obj(ei, N)
    b.x = x.clone()
    b.edge_attr = ea.clone()
    batch_ref = ref(b)
    h_mine, e_mine = mine(x, ei, ea)
    dh = (batch_ref.x - h_mine).abs().max().item()
    de = (batch_ref.edge_attr - e_mine).abs().max().item()
    print(f"GRIT layer parity max-diff: x {dh:.3e}  edge_attr {de:.3e}")
    assert dh < 1e-5, f"layer node feats max diff {dh}"
    assert de < 1e-5, f"layer edge feats max diff {de}"


@torch.no_grad()
def test_grit_layer_parity_stacked():
    """3 stacked layers (edge stream feedback) — drift check over depth."""
    torch.manual_seed(5)
    mine = GritTransformerLayer(in_dim=D, out_dim=D, num_heads=H,
                                dropout=0.0, attn_dropout=0.0,
                                layer_norm=False, batch_norm=True,
                                residual=True, act="relu", norm_e=True,
                                O_e=True, bn_momentum=0.1, clamp=CLAMP,
                                use_bias=False, edge_enhance=True,
                                deg_scaler=True, attn_act="relu", ffn_mult=2)
    ref = RefLayer(in_dim=D, out_dim=D, num_heads=H, dropout=0.0,
                   attn_dropout=0.0, layer_norm=False, batch_norm=True,
                   residual=True, act="relu", norm_e=True, O_e=True,
                   cfg=_ref_cfg())
    ref.load_state_dict(mine.state_dict(), strict=True)
    mine.eval(); ref.eval()

    ei = _toy_graph(n=37, p=0.2, seed=11)
    N = 37
    x = torch.randn(N, D)
    ea = torch.randn(ei.shape[1], D)
    b = _batch_obj(ei, N)
    b.x = x.clone(); b.edge_attr = ea.clone()
    xm, em = x, ea
    for _ in range(3):
        b = ref(b)
        xm, em = mine(xm, ei, em)
    dh = (b.x - xm).abs().max().item()
    de = (b.edge_attr - em).abs().max().item()
    print(f"GRIT layer x3 parity max-diff: x {dh:.3e}  e {de:.3e}")
    assert dh < 1e-4 and de < 1e-4


@torch.no_grad()
def test_log_deg_parity():
    ref_gld = _ref.get_log_deg
    from gritjepa2d.grit import get_log_deg as my_gld
    ei = _toy_graph(n=37, p=0.2, seed=3)
    b = _batch_obj(ei, 37)
    b.x = torch.randn(37, D)
    b.edge_index = ei
    b.num_nodes = 37
    a = ref_gld(b)
    c = my_gld(ei, 37)
    assert (a - c).abs().max().item() == 0.0


@torch.no_grad()
def test_segment_softmax_parity_vs_pyg():
    """Our plain-torch segment_softmax vs the reference pyg_softmax
    (torch_scatter scatter_max/scatter_add path) including the 1e-16 eps."""
    ref_sm = _ref.pyg_softmax
    from gritjepa2d.scatter import segment_softmax as my_sm
    torch.manual_seed(17)
    for shape, idx in (
        ((120, 5, 1), None),
        ((120, 8, 3), None),
        ((60, 4), None),
    ):
        src = torch.randn(*shape)
        n = shape[0]
        seg = torch.randint(0, 7, (n,)).sort().values
        a = ref_sm(src.reshape(n, -1), seg)
        b = my_sm(src.reshape(n, -1), seg, int(seg.max()) + 1)
        d = (a - b).abs().max().item()
        print(f"segment_softmax parity {shape}: max-diff {d:.3e}")
        assert d < 1e-7
    # multi-dim (the attention call site passes [E, heads, 1])
    src = torch.randn(90, 6, 1)
    seg = torch.randint(0, 9, (90,)).sort().values
    a = ref_sm(src, seg)
    b = my_sm(src, seg, int(seg.max()) + 1)
    d = (a - b).abs().max().item()
    print(f"segment_softmax parity 3-D: max-diff {d:.3e}")
    assert d < 1e-7
