# Copyright (c) 2026 Jackson Burns. MIT license.
"""Pooling tests: MH attention pooling parity vs supervised2d's gated
attention pool (the MONROE math we reuse), NaN safety on empty graphs,
gate dropout off in eval."""
from __future__ import annotations

import pytest
torch = pytest.importorskip("torch")
pytest.importorskip("chemprop")   # supervised2d imports chemprop (chemeleon env)

from atomjepa2d.supervised2d import (AttentionPooling as SupervisedPool,
                                     attention_pool_loop_reference)
from gritjepa2d.pooling import AttentionPooling


def _pair(dim=32, heads=1, gate_dropout=0.0, seed=0):
    torch.manual_seed(seed)
    a = AttentionPooling(dim, heads, gate_dropout)
    b = SupervisedPool(dim, heads, gate_dropout)
    b.load_state_dict(a.state_dict())
    return a.eval(), b.eval()


def test_pooling_parity_single_head_vs_supervised2d():
    a, b = _pair(heads=1)
    N, G = 29, 4
    torch.manual_seed(1)
    x = torch.randn(N, 32)
    idx = torch.tensor([g for g, c in enumerate([7, 8, 6, 8]) for _ in range(c)])
    with torch.no_grad():
        oa, ob = a(x, idx, G), b(x, idx, G)
    d = (oa - ob).abs().max().item()
    print(f"pooling parity (1 head) max-diff: {d:.2e}")
    assert d == 0.0


def test_pooling_parity_multi_head_and_loop_reference():
    a, b = _pair(dim=40, heads=5)
    N = 31
    torch.manual_seed(2)
    x = torch.randn(N, 40)
    idx = torch.randint(0, 3, (N,)); idx = idx.sort().values  # graph-contiguous
    with torch.no_grad():
        oa = a(x, idx, 3)
        ob = b(x, idx, 3)
        ref = attention_pool_loop_reference(x, idx, 3, a.gate, a.value_proj, 5)
    assert (oa - ob).abs().max().item() == 0.0
    d = (oa - ref).abs().max().item()
    print(f"pooling parity (5 heads vs loop oracle) max-diff: {d:.2e}")
    assert d < 1e-5


def test_pooling_empty_graph_nan_safe():
    """A graph id with no nodes -> zero-vector row, no NaNs (chemprop
    empty-graph convention)."""
    a, _ = _pair(heads=4, dim=32)
    x = torch.randn(5, 32)
    idx = torch.tensor([0, 0, 1, 1, 1])
    with torch.no_grad():
        out = a(x, idx, 3)     # graph 2 is empty
    assert out.shape == (3, 32)
    assert torch.isfinite(out).all()
    assert (out[2] == 0).all()


def test_gate_dropout_zero_in_eval():
    a, _ = _pair(heads=2, gate_dropout=0.05)
    torch.manual_seed(3)
    x = torch.randn(12, 32)
    idx = torch.tensor([0] * 6 + [1] * 6)
    a.eval()
    with torch.no_grad():
        o1, o2 = a(x, idx, 2), a(x, idx, 2)
    assert torch.equal(o1, o2), "gate dropout active in eval mode"
    a.train()
    torch.manual_seed(0)
    with torch.no_grad():
        o3, o4 = a(x, idx, 2), a(x, idx, 2)
    # train-mode gate dropout is stochastic: not bit-identical
    assert not torch.equal(o3, o4)
