# Copyright (c) 2026 Jackson Burns. MIT license.
"""Huber loss for chemprop 2.3.1 (PR-shaped: lands in ``chemprop/nn/metrics.py``).

Paper H.1.4: regression fine-tuning objective is Huber. chemprop 2.3.1's
``LossFunctionRegistry`` has mse/mae/rmse/... but no Huber (torchmetrics
1.9.0 in the chemeleon env also lacks a regression HuberLoss class), so this
module implements it against ``F.huber_loss`` with the standard
``ChempropMetric`` update/compute plumbing (mirrors ``MSE`` in
``chemprop/nn/metrics.py:137``).

Registered in chemprop's public ``LossFunctionRegistry`` at import time
(``huber`` alias) — the PR only moves the class upstream.
"""
from __future__ import annotations

from torch import Tensor
from torch.nn import functional as F

from chemprop.nn.metrics import ChempropMetric, LossFunctionRegistry

__all__ = ["HuberLoss"]


@LossFunctionRegistry.register("huber")
class HuberLoss(ChempropMetric):
    """Smooth-L1 (Huber) loss, ``delta=1.0`` default, unreduced ``b x t``."""

    def __init__(self, task_weights=1.0, delta: float = 1.0):
        super().__init__(task_weights)
        self.delta = delta

    def _calc_unreduced_loss(self, preds: Tensor, targets: Tensor, *args) -> Tensor:
        return F.huber_loss(preds, targets, reduction="none", delta=self.delta)
