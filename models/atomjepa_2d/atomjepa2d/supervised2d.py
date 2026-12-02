# Copyright (c) 2026 Jackson Burns. MIT license.
"""Supervised multi-task objective for stage-2 (Chemprop-JEPA-BIO) pretraining.

Port of ``~/src/atom-jepa/pretraining/supervised.py`` (MONROE recipe) to the 2D
chemprop D-MPNN encoder:

    online encoder (FULL molecule) -> per-atom invariant features
        -> multi-head gated attention pooling -> Linear(2048, K) -> K logits
    loss: masked binary focal loss per task -> uncertainty weighting (Kendall)

Labels are ``y [G, K]`` (K = 1089 MONROE PCBA assays) with NaN for unmeasured
(molecule, task) pairs.

HARD CONSTRAINT — no torch_geometric
------------------------------------
``supervised.py`` imports ``torch_geometric.utils.softmax`` for the per-graph
segment softmax. This module reimplements it in plain torch
(:func:`segment_softmax`: per-segment max subtraction via
``scatter_reduce(amax)`` + ``exp`` + ``index_add_`` denominator), which is the
identical numerical recipe PyG uses (max-subtract, exp, segment-sum, divide),
and is parity-tested against an explicit per-graph python loop in
``tests/test_bio2d.py``.

3D invariants -> 2D node features (documented reduction)
--------------------------------------------------------
The upstream head consumes the equivariant encoder's full irreps
``node_full [N, (lmax+1)^2, C]`` and builds per-atom rotation invariants
``[h_l0, |h_l1|, ..., |h_lmax|]`` — the l=0 channels as-is plus the
per-channel norm of every l>0 block — then LayerNorms the l>0 block (its
norms are non-negative and on a different scale).

The 2D D-MPNN carries no angular features: its node states ``[N, 2048]`` are
already invariants (a single l=0-like block). So ``degrees=[0]`` and the
invariant map reduces to the identity:

    invariant_features_2d(h) = h                      # [N, 2048], one block

and the ``n_high * dim`` LayerNorm of upstream (built only when l>0 degrees
are present, ``supervised.py:85-87``) is absent. The head input width is
``len(degrees) * C = 2048`` and ``pool_heads=8`` divides it (head_dim 256),
matching ``supervised.pool_heads`` in conf/pretrain2.yaml.
"""
from __future__ import annotations

from typing import Dict, Iterable, Sequence

import numpy as np
import torch
from torch import Tensor, nn
import torch.nn.functional as F

# --------------------------------------------------------------------------- #
# plain-torch segment softmax (torch_geometric.utils.softmax replacement)
# --------------------------------------------------------------------------- #
def segment_softmax(src: Tensor, index: Tensor, num_segments: int,
                    dim: int = 0) -> Tensor:
    """Softmax of ``src`` over the segments given by ``index`` (dim 0).

    Same recipe as PyG's scatter softmax: subtract the per-segment max
    (numerical stability, no-op on the result), exponentiate, divide by the
    per-segment sum. Implemented with ``scatter_reduce(amax)`` +
    ``index_add_`` only — no torch_geometric, no torch_scatter.

    Empty segments (no node assigned) produce 1/0-guarded zeros on the
    numerator side and never contribute to the output.
    """
    assert dim == 0, "only dim=0 segment softmax is used by the pooling head"
    shape = src.shape
    flat = src.reshape(shape[0], -1)                      # [N, P]
    idx = index
    nseg = num_segments
    nfeat = flat.shape[1]

    # per-segment max: reduce "amax" over each segment. include_self=True with
    # a -inf fill so segments that own no rows keep -inf (their output rows are
    # never read); finite-ness is restored for the gather below.
    m = torch.full((nseg, nfeat), float("-inf"),
                   dtype=flat.dtype, device=flat.device)
    m = m.scatter_reduce(0, idx.unsqueeze(-1).expand(-1, nfeat), flat,
                         reduce="amax", include_self=True)
    m = torch.where(torch.isfinite(m), m, torch.zeros_like(m))

    e = (flat - m[idx]).exp()
    # autocast note (same fix as gritjepa2d/scatter.py, P1): torch.exp runs
    # under the fp32 cast policy, so `e` can be fp32 while `flat` is fp16 —
    # build the denominator in e's dtype (index_add_ requires self.dtype ==
    # source.dtype). Mathematically a no-op in fp32.
    denom = torch.zeros(nseg, nfeat, dtype=e.dtype, device=flat.device)
    denom.index_add_(0, idx, e)
    out = e / denom[idx].clamp_min(1e-30)
    return out.reshape(shape)


def attention_pool_loop_reference(x: Tensor, index: Tensor, num_graphs: int,
                                  gate: nn.Linear, value_proj: nn.Linear,
                                  num_heads: int) -> Tensor:
    """Explicit per-graph loop implementation of the pooling (test oracle).

    Deliberately naive: for each graph, softmax(gate(x_g)) over its atoms and
    a weighted sum of the head-split value projections. Used ONLY by the CPU
    parity test.
    """
    dim = x.shape[1]
    head_dim = dim // num_heads
    scores = gate(x)                                     # [N, H]
    values = value_proj(x).view(-1, num_heads, head_dim)
    out = x.new_zeros(num_graphs, num_heads * head_dim)
    for g in range(num_graphs):
        sel = (index == g).nonzero(as_tuple=True)[0]
        if sel.numel() == 0:
            continue
        a = torch.softmax(scores[sel], dim=0)            # [Ng, H]
        v = values[sel]                                  # [Ng, H, D]
        out[g] = (v * a.unsqueeze(-1)).sum(dim=0).flatten()
    return out


class AttentionPooling(nn.Module):
    """Multi-head gated attention pooling (MONROE's MultiHeadAttentionPooling).

    Mirrors ``pretraining/supervised.py::AttentionPooling`` exactly:
    ``gate = Linear(dim, num_heads)`` (with bias), ``value_proj =
    Linear(dim, dim, bias=False)`` xavier-initialized; the gate scores are
    softmaxed over each graph's nodes and split into ``num_heads`` weighted
    sums of width ``dim // num_heads``, concatenated back to ``dim``.

    Input ``x [N, C]`` node features + ``index [N]`` graph ids ->
    ``[G, C]`` per-graph pooled vectors.
    """

    def __init__(self, dim: int, num_heads: int = 8, gate_dropout: float = 0.0):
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
        msg = v * alpha.unsqueeze(-1)  # alpha may promote to fp32 under autocast
        out = msg.new_zeros(num_graphs, self.num_heads, self.head_dim)
        out.index_add_(0, index, msg)
        return out.flatten(1)                            # [G, C]


def invariant_features_2d(h: Tensor) -> Tensor:
    """Per-atom rotation invariants in 2D: the identity (see module docstring)."""
    return h


class SupervisedHead2D(nn.Module):
    """Node features -> attention pooling -> ``Linear(dim, K)`` (one logit/task).

    2D analogue of ``pretraining/supervised.py::SupervisedHead`` with
    ``degrees=[0]``: the linear's rows are logistic-regression heads on the
    pooled representation (a linear probe, as in MONROE).
    """

    def __init__(self, dim: int, num_tasks: int, pool_heads: int = 8,
                 pool_dropout: float = 0.0):
        super().__init__()
        self.dim = dim
        self.num_tasks = num_tasks
        self.pool = AttentionPooling(dim, pool_heads, pool_dropout)
        self.linear = nn.Linear(dim, num_tasks)

    def forward(self, node: Tensor, index: Tensor, num_graphs: int) -> Tensor:
        """node [N, C] ONLINE-encoder features of the FULL graph -> [G, K] logits."""
        return self.linear(self.pool(invariant_features_2d(node), index, num_graphs))


# --------------------------------------------------------------------------- #
# losses (verbatim ports of pretraining/supervised.py)
# --------------------------------------------------------------------------- #
def focal_loss_per_task(logits: Tensor, y: Tensor, gamma: float = 2.0,
                        alpha: float | None = 0.25) -> tuple[Tensor, Tensor]:
    """Masked binary focal loss (Lin et al. 2017), averaged per task.

    Verbatim ``pretraining/supervised.py::focal_loss_per_task``. NaN entries
    of ``y [G, K]`` are UNMEASURED pairs: their per-entry loss is zeroed, so
    they contribute exactly zero gradient. Returns ``(loss [K], n_labels [K])``;
    a task with no labels in the batch has loss 0 (n=0, guarded by clamp_min).
    """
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


class UncertaintyWeighting(nn.Module):
    """Uncertainty weighting (Kendall et al. 2018) as in MONROE — verbatim
    ``pretraining/supervised.py::UncertaintyWeighting``.

    s_t = log sigma_t^2 learned per task; each task contributes

        L_t / (2 exp(s_t)) + s_t / 2

    ``mask_absent=True`` (pretrain2.yaml ``uw_mask_absent``) drops tasks with no
    labels in the batch; ``reduction="mean"`` keeps L_uw O(1) (yaml default;
    MONROE's "sum" grows with the number of present tasks).
    """

    def __init__(self, num_tasks: int, init: float = -0.5,
                 mask_absent: bool = True, reduction: str = "mean"):
        super().__init__()
        if reduction not in ("sum", "mean"):
            raise ValueError(f"reduction must be 'sum' or 'mean', got {reduction!r}")
        self.mask_absent = mask_absent
        self.reduction = reduction
        self.log_var = nn.Parameter(torch.full((num_tasks,), float(init)))

    def weights(self) -> Tensor:
        """1/(2 exp(s_t)) — the per-task loss weight (units: 1/loss)."""
        return 0.5 * torch.exp(-self.log_var)

    def included(self, present: Tensor) -> Tensor:
        return present if self.mask_absent else torch.ones_like(present)

    def reduce(self, terms: Tensor, present: Tensor) -> Tensor:
        terms = terms[self.included(present)]
        return terms.mean() if self.reduction == "mean" and terms.numel() else terms.sum()

    def forward(self, task_losses: Tensor, present: Tensor) -> Tensor:
        return self.reduce(task_losses * self.weights() + 0.5 * self.log_var, present)


# --------------------------------------------------------------------------- #
# validation (2D port of evaluate_supervised)
# --------------------------------------------------------------------------- #
@torch.no_grad()
def evaluate_supervised_2d(encoder: nn.Module, head: SupervisedHead2D,
                           loader: Iterable[Dict[str, object]], device,
                           gamma: float = 2.0, alpha: float | None = 0.25,
                           min_positives: int = 10,
                           dtype: torch.dtype | None = None) -> Dict[str, float]:
    """Mean masked focal loss + mean/median AUROC over the val split.

    Mirrors ``supervised.py::evaluate_supervised`` (AUROC only for tasks with
    ``>= min_positives`` positives and at least one negative). ``loader`` yields
    dicts with ``"full_obj"`` (BatchCuikMolGraph on ``device``) and ``"y"``
    ``[G, K]``. Metrics in fp32 (logits cast).
    """
    from sklearn.metrics import roc_auc_score

    encoder.eval(); head.eval()
    loss_sum = n_sum = None
    tasks, scores, labels = [], [], []
    for batch in loader:
        full = batch["full_obj"]
        y = batch["y"]
        node = encoder(full)
        if dtype is not None:
            node = node.float()
        logits = head(node, full.batch, int(batch["n_graphs"])).float()
        l, n = focal_loss_per_task(logits, y, gamma, alpha)
        loss_sum = l * n if loss_sum is None else loss_sum + l * n
        n_sum = n if n_sum is None else n_sum + n
        rows, cols = torch.nonzero(~torch.isnan(y), as_tuple=True)
        tasks.append(cols.cpu()); scores.append(logits[rows, cols].cpu()); labels.append(y[rows, cols].cpu())

    if n_sum is None:
        raise ValueError("PCBA validation split is empty")
    tasks = torch.cat(tasks).numpy(); scores = torch.cat(scores).numpy(); labels = torch.cat(labels).numpy()
    order = np.argsort(tasks, kind="stable")
    tasks, scores, labels = tasks[order], scores[order], labels[order]
    bounds = np.searchsorted(tasks, np.arange(len(n_sum) + 1))
    aurocs = []
    for t in range(len(n_sum)):
        yt = labels[bounds[t]:bounds[t + 1]]
        n_pos = int(yt.sum())
        if n_pos >= min_positives and n_pos < len(yt):
            aurocs.append(roc_auc_score(yt, scores[bounds[t]:bounds[t + 1]]))

    present = n_sum > 0
    task_loss = loss_sum[present] / n_sum[present]
    encoder.train(); head.train()
    return {
        "val/focal_loss": float(task_loss.mean().item()),
        "val/auroc_mean": float(np.mean(aurocs)) if aurocs else float("nan"),
        "val/auroc_median": float(np.median(aurocs)) if aurocs else float("nan"),
        "val/auroc_tasks": len(aurocs),
    }
