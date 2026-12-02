# Copyright (c) 2026 Jackson Burns. MIT license.
"""Supervised multi-task head for GRIT-BIO stage-2 (MONROE recipe on GRIT).

Port of ``models/atomjepa_2d/atomjepa2d/supervised2d.py`` (itself the port of
``~/src/atom-jepa/pretraining/supervised.py``) to the GRIT backbone:

    online GRITEncoder (FULL molecule) -> atom node feats [N, 720]
        -> multi-head gated attention pooling (gritjepa2d.pooling)
        -> Linear(720, K) -> K logits
    loss: masked binary focal loss per task -> uncertainty weighting (Kendall)

Labels are ``y [G, K]`` (K = 1089 MONROE PCBA assays), NaN = unmeasured.

REUSE (imported, not forked) — attribution
------------------------------------------
``focal_loss_per_task``, ``UncertaintyWeighting`` and
``evaluate_supervised_2d`` are loaded VERBATIM from
``models/atomjepa_2d/atomjepa2d/supervised2d.py`` by FILE PATH
(importlib, the P1 shim pattern used by ``gritjepa2d/model.py`` for
views.py). They are backbone-agnostic (pure torch + numpy; that module
imports NO chemprop, so this file is importable in chemprop-free envs),
and the D-MPNN repair (BIO_FIX_NOTES.md, bce08ab) fixed their test drift —
re-exporting the repaired code keeps a single source of truth and the
parity test (tests/test_bio_g.py) asserts bit-identical behavior on
identical inputs. The functions are duck-typed on ``(encoder(bmg) ->
[N, C], head(node, batch, n_graphs) -> [G, K])`` — the exact
``GRITEncoder`` contract (grit.py docstring: "the SAME contract as the
... BondMessagePassing encoder of atomjepa2d").

WHAT CHANGES for GRIT
---------------------
* head width ``d_h``: 2048 (D-MPNN shared dropout encoder width) -> 720
  (GRIT spec). Pool input is the GRITEncoder's ATOM rows (virtual-node
  rows stripped by ``encode`` — same row space as the D-MPNN node states).
* pool heads: 8 (D-MPNN, 2048/8=256) -> 10 (GRIT spec heads, 720/10=72);
  the pooling module itself is ``gritjepa2d.pooling.AttentionPooling`` —
  already a verbatim port of MONROE's MultiHeadAttentionPooling with the
  plain-torch fp16-fixed ``segment_softmax`` (scatter.py). NO
  torch_geometric (HARD RULE; test_no_banned_imports gate).
* fp16 recipe: focal casts logits to fp32 BEFORE any loss math (imported
  verbatim); the stage-2 driver runs GradScaler init_scale=4096 — the GRIT
  P1 lesson (O(1) dual-MSE loss at 65536 scale overflows fp16; see
  train.py scaler comment).

3D invariants -> 2D (unchanged reduction, supervised2d.py docstring):
the GRIT node states [N, 720] are already invariants (one l=0-like block);
``invariant_features_2d`` is the identity.
"""
from __future__ import annotations

import importlib.util as _ilu
import sys
from pathlib import Path
from typing import Dict, Iterable

import torch
from torch import Tensor, nn

from gritjepa2d.pooling import AttentionPooling

# --------------------------------------------------------------------------- #
# import shim: load atomjepa2d.supervised2d BY FILE PATH (READ-ONLY reference).
# Package import would pull atomjepa2d/__init__ -> chemprop (absent in the
# CPU parity env); supervised2d.py itself needs only torch + numpy.
# --------------------------------------------------------------------------- #
_MODELS = Path(__file__).resolve().parent.parent.parent           # models/
_SUP_PATH = _MODELS / "atomjepa_2d" / "atomjepa2d" / "supervised2d.py"
if _SUP_PATH.is_file():
    _spec = _ilu.spec_from_file_location("atomjepa2d_supervised2d", _SUP_PATH)
    assert _spec is not None and _spec.loader is not None
    _sup = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_sup)
    focal_loss_per_task = _sup.focal_loss_per_task
    UncertaintyWeighting = _sup.UncertaintyWeighting
    evaluate_supervised_2d = _sup.evaluate_supervised_2d
else:  # reference tree absent (fresh clone): grit-local verbatim fallbacks
    import torch.nn.functional as F

    def focal_loss_per_task(logits: Tensor, y: Tensor, gamma: float = 2.0,
                            alpha: float | None = 0.25):
        """Verbatim supervised2d.py:176-194 (masked binary focal, per-task)."""
        mask = ~torch.isnan(y)
        y0 = torch.where(mask, y, torch.zeros_like(y))
        logits = logits.float()
        bce = F.binary_cross_entropy_with_logits(logits, y0, reduction="none")
        weight = (1.0 - torch.exp(-bce)).pow(gamma)
        if alpha is not None:
            weight = weight * (y0 * alpha + (1.0 - y0) * (1.0 - alpha))
        loss = torch.where(mask, weight * bce, torch.zeros_like(bce))
        n = mask.sum(dim=0)
        return loss.sum(dim=0) / n.clamp(min=1), n

    class UncertaintyWeighting(nn.Module):  # type: ignore[no-redef]
        """Verbatim supervised2d.py:197-231 (Kendall UW, mask_absent, mean)."""

        def __init__(self, num_tasks: int, init: float = -0.5,
                     mask_absent: bool = True, reduction: str = "mean"):
            super().__init__()
            if reduction not in ("sum", "mean"):
                raise ValueError(f"reduction must be 'sum' or 'mean', got {reduction!r}")
            self.mask_absent = mask_absent
            self.reduction = reduction
            self.log_var = nn.Parameter(torch.full((num_tasks,), float(init)))

        def weights(self) -> Tensor:
            return 0.5 * torch.exp(-self.log_var)

        def included(self, present: Tensor) -> Tensor:
            return present if self.mask_absent else torch.ones_like(present)

        def reduce(self, terms: Tensor, present: Tensor) -> Tensor:
            terms = terms[self.included(present)]
            return terms.mean() if self.reduction == "mean" and terms.numel() else terms.sum()

        def forward(self, task_losses: Tensor, present: Tensor) -> Tensor:
            return self.reduce(task_losses * self.weights() + 0.5 * self.log_var, present)

    evaluate_supervised_2d = None  # needs sklearn-free loop: build via head


class SupervisedHeadG(nn.Module):
    """GRIT node feats -> MH attention pooling -> ``Linear(720, K)``.

    2D MONROE supervised head (supervised2d.py:152-170) on the GRIT width:
    ``pool = AttentionPooling(d_h, pool_heads)`` (gritjepa2d.pooling, the
    module GRITEncoder.pool itself uses), ``linear = Linear(d_h, K)``.
    ``forward(node [N, d_h], index [N] graph ids, num_graphs) -> [G, K]``.
    """

    def __init__(self, dim: int = 720, num_tasks: int = 1089,
                 pool_heads: int = 10, pool_dropout: float = 0.0):
        super().__init__()
        self.dim = dim
        self.num_tasks = num_tasks
        self.pool = AttentionPooling(dim, pool_heads, pool_dropout)
        self.linear = nn.Linear(dim, num_tasks)

    def forward(self, node: Tensor, index: Tensor, num_graphs: int) -> Tensor:
        """node = ONLINE GRITEncoder atom feats of the FULL graph -> [G, K] logits."""
        return self.linear(self.pool(node, index, num_graphs))


def make_head_and_uw(d_h: int, num_tasks: int, pool_heads: int = 10,
                     uw_init: float = -0.5, device="cpu"):
    """Stage-2 head+UW pair (random init — 'the supervised head always starts
    from random init', pretrain2 recipe), matching the train2.py construction."""
    head = SupervisedHeadG(d_h, num_tasks, pool_heads=pool_heads,
                           pool_dropout=0.0).to(device)
    uw = UncertaintyWeighting(num_tasks, init=uw_init, mask_absent=True,
                              reduction="mean").to(device)
    return head, uw


def supervised_loss(head: SupervisedHeadG, uw: UncertaintyWeighting,
                    encoder: nn.Module, full_obj, y: Tensor, n_graphs: int,
                    gamma: float = 2.0, alpha: float | None = 0.25
                    ) -> tuple[Tensor, Tensor, Tensor]:
    """One supervised forward: encoder atom feats -> head logits -> masked
    focal per task -> UW. Returns ``(sup_loss, task_losses [K], present [K])``.

    fp16-safe: focal_loss_per_task casts logits to fp32 first (verbatim
    upstream); the head linear runs under autocast (fp16 in, fp32 out after
    the cast). The node features come from the SAME online encoder call the
    JEPA term backprops through when the driver reuses them; here the driver
    may pass the full-graph node feats precomputed.
    """
    node = encoder(full_obj)
    logits = head(node, full_obj.batch, int(n_graphs))
    task_losses, n_labels = focal_loss_per_task(logits, y, gamma, alpha)
    present = n_labels > 0
    return uw(task_losses, present), task_losses, present


__all__ = ["SupervisedHeadG", "focal_loss_per_task", "UncertaintyWeighting",
           "make_head_and_uw", "supervised_loss", "AttentionPooling"]
