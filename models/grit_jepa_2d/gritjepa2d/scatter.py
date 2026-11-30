# Copyright (c) 2026 Jackson Burns. MIT license.
"""Plain-torch scatter helpers.

Replacements for the ``torch_scatter`` primitives used by OpenGT's
``grit_layer.py`` (scatter_max / scatter_add / scatter via 'add'), in the
identical numerical recipe, with no torch_scatter / torch_geometric imports.
"""
from __future__ import annotations

import torch
from torch import Tensor


def segment_softmax(src: Tensor, index: Tensor, num_segments: int) -> Tensor:
    """Sparsely-evaluated softmax over segments — plain-torch port of
    ``pyg_softmax`` (OpenGT opengt/layer/grit_layer.py:17-39), which itself is
    ``torch_geometric.utils.softmax``: per-segment max subtraction, exp,
    per-segment sum, divide, with the ``1e-16`` denominator epsilon of the
    OpenGT implementation preserved exactly.

    Also the recipe of ``atomjepa2d.supervised2d.segment_softmax`` (scattered
    ``scatter_reduce(amax)`` + ``index_add_``); here the OpenGT eps
    (1e-16 additive) is used because the GRIT attention parity is checked
    against the OpenGT math, and supervised2d's clamp_min(1e-30) is used by
    the pooling module (parity against supervised2d's AttentionPooling).
    """
    nseg = num_segments
    shape = src.shape
    flat = src.reshape(shape[0], -1)                    # [rows, P]
    nfeat = flat.shape[1]

    # per-segment max (torch_scatter.scatter_max semantics: segments with no
    # rows get 0 — torch_scatter fills with the max of the *initial* values,
    # which for its internal -inf init yields -inf; OpenGT's scatter_max
    # returns -inf for empty segments, and empty segments are never read via
    # the gather below, so we normalise non-finite to 0 for safety).
    m = torch.full((nseg, nfeat), float("-inf"), dtype=flat.dtype, device=flat.device)
    m = m.scatter_reduce(0, index.unsqueeze(-1).expand(-1, nfeat), flat,
                         reduce="amax", include_self=True)
    m = torch.where(torch.isfinite(m), m, torch.zeros_like(m))

    out = (flat - m[index]).exp()
    # autocast note: torch.exp runs in the fp32 cast policy, so `out` can be
    # fp32 while `flat` is fp16 — build the denominator in out's dtype
    # (index_add_ requires self.dtype == source.dtype). Mathematically a no-op.
    denom = torch.zeros(nseg, nfeat, dtype=out.dtype, device=flat.device)
    denom.index_add_(0, index, out)
    out = out / (denom[index] + 1e-16)                  # OpenGT eps 1e-16
    return out.reshape(shape)


def segment_sum(src: Tensor, index: Tensor, num_segments: int,
                out_shape: tuple | None = None) -> Tensor:
    """``torch_scatter.scatter(..., reduce='add')`` replacement: index_add_
    into zeros. ``src`` rows are added into ``out[index[row]]``."""
    if out_shape is None:
        out_shape = (num_segments,) + tuple(src.shape[1:])
    out = src.new_zeros(out_shape)
    out.index_add_(0, index, src)
    return out
