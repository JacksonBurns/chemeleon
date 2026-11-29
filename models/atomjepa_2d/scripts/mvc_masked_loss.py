# Copyright (c) 2026 Jackson Burns. MIT license.
"""Masked multitask regression criterion for the Atom-JEPA-2D MVC ``mt`` arm.

Why this exists: chemprop 2.3.1's ``RegressionFFN`` criterion (``MSE`` and
our ``losses.HuberLoss``) reduces ``mean`` over every (batch, task) cell of
the loss matrix, and ``MPNN.training_step`` builds the inclusion mask from
``targets.isfinite()`` — so a *plain* Huber over a sparse family matrix
would (a) score the unmeasured cells against the nan_to_num(0.0) fill and
(b) divide by ``b x t`` cells, not by the measured ones. The MVC protocol
requires the opposite: "a molecule enters an endpoint's loss only where it
has a value" (studies/atom-jepa README; 04_run_finetune.py:120-123).

This module is the one new piece FEASIBILITY.md §3 calls for (~30-60 lines):

  * per-task masked Huber (``F.huber_loss(reduction='none')`` x the
    label-presence mask, per-task mean over measured rows — the
    ``focal_loss_per_task`` recipe of ``atomjepa2d/supervised2d.py:169-193``
    ported from focal/BCE to Huber, returning ``loss [t]`` + counts);
  * Kendall uncertainty weighting — learned ``s_t = log sigma_t^2``, each
    task contributes ``L_t / (2 exp(s_t)) + s_t / 2`` — the verbatim
    ``supervised2d.UncertaintyWeighting`` module (MONROE recipe,
    ``uw_mask_absent=True``, ``reduction='mean'``), reused by import.

The class subclasses chemprop's ``ChempropMetric`` so ``MPNN.training_step``
feeds it ``(preds b x t, targets b x t, mask b x t, ...)`` and the logged
``train_loss``/``val_loss`` is the weighted objective that early stopping
selects on — same plumbing as ``losses.HuberLoss`` (which registers itself
in the LossFunctionRegistry for the ``st`` arm).
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch
from torch import Tensor
from torch.nn import functional as F

from chemprop.nn.metrics import ChempropMetric

try:  # supervised2d lives in the model package, not next to this file
    _MODELS_DIR = Path(__file__).resolve().parent.parent
    if str(_MODELS_DIR) not in sys.path:
        sys.path.insert(0, str(_MODELS_DIR))
    from atomjepa2d.supervised2d import UncertaintyWeighting
except ImportError:  # pragma: no cover - the driver adds the path itself
    from supervised2d import UncertaintyWeighting

__all__ = ["MaskedHuberKendallLoss"]


class MaskedHuberKendallLoss(ChempropMetric):
    """Masked per-task Huber + Kendall uncertainty weighting.

    Parameters
    ----------
    n_tasks : int
        number of endpoints in the family (the width of the ``b x t`` head).
    delta : float
        Huber delta on the standardized labels (1.0 = the frozen recipe).
    init_logvar : float
        initial value of the learned ``log sigma_t^2`` (supervised2d default
        ``-0.5``; a task starts with loss weight ``0.5*exp(0.5) ~ 0.82``).
    """

    def __init__(self, n_tasks: int, delta: float = 1.0,
                 init_logvar: float = -0.5):
        super().__init__()  # registers task_weights + total_loss/num_samples
        self.delta = delta
        self.uncertainty = UncertaintyWeighting(
            n_tasks, init=init_logvar, mask_absent=True, reduction="mean")

    def _calc_unreduced_loss(self, preds: Tensor, targets: Tensor,
                             mask: Tensor | None = None, *args) -> Tensor:
        """Per-task masked Huber, broadcast over the batch rows.

        ``ChempropMetric.update`` multiplies the return by ``weights`` and
        ``mask`` and divides the epoch sum by ``mask.sum()``. We return the
        Kendall-weighted per-task loss replicated across rows so the logged
        ``epoch value = (b * sum_t uw_t) / (b * t_avg)`` tracks the weighted
        objective; the gradient path is the weighted sum itself, identical
        up to a constant of ``b`` that the mean reduction removes.
        """
        if mask is None:
            mask = targets.isfinite()
        y = torch.where(mask, targets, torch.zeros_like(targets))
        hub = F.huber_loss(preds, y, reduction="none", delta=self.delta)
        present = mask.to(hub.dtype)
        n = present.sum(dim=0)                                   # [t]
        per_task = (hub * present).sum(dim=0) / n.clamp(min=1)   # [t]
        total = self.uncertainty(per_task, n > 0)                # scalar
        # update() sums L*weights*mask over cells and divides by mask.sum():
        # replicating the scalar over the b x t grid makes compute() return
        # exactly the weighted objective.
        b, t = preds.shape[0], self.uncertainty.log_var.shape[0]
        return total.expand(b, t).clone()
