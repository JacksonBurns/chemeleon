# Copyright (c) 2026 Jackson Burns. MIT license.
"""Multi-head gated attention pooling for the graph readout.

Math reused VERBATIM from ``atomjepa2d.supervised2d.AttentionPooling``
(models/atomjepa_2d/atomjepa2d/supervised2d.py:114-144) — MONROE's
MultiHeadAttentionPooling: ``gate = Linear(dim, num_heads)`` (with bias),
``value_proj = Linear(dim, dim, bias=False)`` xavier-initialized; gate
scores softmaxed over each graph's nodes (plain-torch ``segment_softmax``,
supervised2d.py:55-87 — clamp_min(1e-30) denominator guard preserved),
then a weighted sum of the head-split value projections concatenated back
to ``dim``.

Spec: 10 heads, gate_dropout = 0.05. Empty graphs (0 nodes) pool to the
zero vector — NaN-safe (the empty-segment rows are never written).
"""
from __future__ import annotations

import torch
from torch import Tensor, nn

from gritjepa2d.scatter import segment_softmax


class AttentionPooling(nn.Module):
    """Node feats [N, C] + graph ids [N] -> pooled [G, C]."""

    def __init__(self, dim: int, num_heads: int = 10, gate_dropout: float = 0.05):
        super().__init__()
        if dim % num_heads:
            raise ValueError(f"pool dim {dim} is not divisible by num_heads {num_heads}")
        self.dim = dim
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.gate = nn.Linear(dim, num_heads)
        self.gate_dropout = nn.Dropout(gate_dropout) if gate_dropout > 0 else nn.Identity()
        self.value_proj = nn.Linear(dim, dim, bias=False)
        nn.init.xavier_uniform_(self.value_proj.weight)

    def forward(self, x: Tensor, index: Tensor, num_graphs: int) -> Tensor:
        alpha = segment_softmax(self.gate_dropout(self.gate(x)), index, num_graphs)
        v = self.value_proj(x).view(-1, self.num_heads, self.head_dim)
        out = x.new_zeros(num_graphs, self.num_heads, self.head_dim)
        out.index_add_(0, index, v * alpha.unsqueeze(-1))
        return out.flatten(1)                            # [G, C]
