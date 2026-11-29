"""CPU unit tests for the masked multitask machinery (mt arm)."""
import sys
from pathlib import Path

import numpy as np
import torch

MODELS = Path.home() / "chemeleon-working" / "atomjepa_2d"
sys.path.insert(0, str(MODELS))
sys.path.insert(0, str(MODELS / "scripts"))

from mvc_masked_loss import MaskedHuberKendallLoss  # noqa: E402


def make_batch(b=8, t=3, nan_frac=0.4, seed=0):
    rng = np.random.RandomState(seed)
    y = rng.randn(b, t)
    mask = rng.rand(b, t) > nan_frac
    y = np.where(mask, y, np.nan)
    preds = rng.randn(b, t)
    return (torch.tensor(preds), torch.tensor(y),
            torch.tensor(mask), torch.ones(b, 1), None, None)


def test_grad_flows_and_masked():
    loss = MaskedHuberKendallLoss(n_tasks=3)
    preds, targets, mask, w, lt, gt = make_batch()
    # emulate MPNN.training_step: mask from finite targets
    m = targets.isfinite()
    targets = targets.nan_to_num(nan=0.0)
    L = loss(preds, targets, m, w, lt, gt)
    assert torch.isfinite(L), "loss not finite"
    L.backward()
    g = loss.uncertainty.log_var.grad
    assert g is not None and torch.isfinite(g).all(), "kendall grad"
    # unmeasured cells contribute zero grad: set preds of NaN cells huge
    loss.zero_grad()
    preds2 = preds.clone()
    preds2[~m] = 1e6
    L2 = loss(preds2, targets, m, w, lt, gt)
    assert torch.allclose(L, L2), "NaN cells leaked into the loss"
    print("test_grad_flows_and_masked PASS")


def test_matches_plain_huber_single_task():
    """With full labels and equal weights, per-task masked Huber mean == plain
    Huber mean (delta 1.0) up to the Kendall weights."""
    from torch.nn import functional as F
    loss = MaskedHuberKendallLoss(n_tasks=2, init_logvar=0.0)
    # weights at s=0: 0.5*exp(-0)=0.5, + s/2 = 0
    b, t = 16, 2
    preds = torch.randn(b, t, requires_grad=True)
    targets = torch.randn(b, t)
    m = torch.ones(b, t, dtype=torch.bool)
    L = loss(preds, targets, m, torch.ones(b, 1), None, None)
    per_task = F.huber_loss(preds.detach(), targets, reduction="none").mean(dim=0)
    uw = 0.5 * per_task  # + 0
    expect = uw.mean()
    assert torch.isclose(L.detach(), expect, atol=1e-6), (L.detach(), expect)
    print("test_matches_plain_huber_single_task PASS")


def test_update_compute_logging():
    """ChempropMetric.update/compute returns the weighted objective per batch."""
    loss = MaskedHuberKendallLoss(n_tasks=3)
    preds, targets, mask, w, lt, gt = make_batch()
    m = targets.isfinite()
    targets = targets.nan_to_num(nan=0.0)
    loss.update(preds, targets, m, w, lt, gt)
    v = loss.compute()
    assert torch.isfinite(v), v
    print("test_update_compute_logging PASS  epoch value:", float(v))


if __name__ == "__main__":
    test_grad_flows_and_masked()
    test_matches_plain_huber_single_task()
    test_update_compute_logging()
    print("ALL MASKED-LOSS TESTS PASS")
