# Copyright (c) 2026 Jackson Burns. MIT license.
"""JEPA2D — Atom-JEPA objective on 2D bond graphs with chemprop D-MPNN.

Encoder = chemprop ``BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6,
bias=False)`` (RIGR featurizer). Target encoder = EMA copy (tau 0.995 -> 1.0
linear, ``_foreach`` update as in atom-jepa pretraining/train.py). Predictor =
BondMessagePassing(d_h=1024, depth=3) fed the encoder node states through an
in_proj Linear 2048->1024, plus:

* graph head: MeanAggregation pool of predictor node states ->
  MLP(1024, 1024, 2048)  [substructure objective]
* atom head: per target atom concat[pooled ctx graph feat (1024),
  RPE embedding (4 x 128)] -> MLP(1536, 2048, 2048)  [atom objective]

Targets are the EMA-target-encoder node features of the FULL graph (no extra
norm head), no_grad. Loss = MSE (paper eq. 5) with lambda_atom / lambda_sub
gating, symmetric directions (both partitions act as context once per step).

The encoder is stored as ``self.encoder`` (a bare BondMessagePassing) so a
checkpoint's encoder state_dict is IDENTICAL to chemprop 2.3.1
``BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)`` for the
fine-tune path (phase C).
"""
from __future__ import annotations

import copy
import dataclasses
import math
import os

import torch
from torch import Tensor, nn
import torch.nn.functional as F

from chemprop.nn import BondMessagePassing, MeanAggregation

from atomjepa2d.views import RPE_DIST_BUCKETS, RPE_CNT_BUCKETS

D_V = 52
D_E = 2
# v2 (Dec 11): width is an env knob so pretrain, fine-tune (JEPAMP), eval,
# and MVC all agree on one number. 768 = Monroe embedding size (the
# AtomJEPA-2D-Bio-v2 swing: global JEPA objective, matched width).
D_H = int(os.environ.get("ATOMJEPA_D_H", "2048"))
DEPTH = 6
PRED_D_H = D_H // 2          # 2048 -> 1024 (identity with v1), 768 -> 384
PRED_DEPTH = 3
RPE_EMB = 128

EMA_TAU_START = 0.995
EMA_TAU_END = 1.0


def linear_schedule(step: int, total_steps: int, start: float, end: float) -> float:
    """Verbatim from atom-jepa pretraining/train.py."""
    p = step / max(1, total_steps - 1)
    p = min(max(p, 0.0), 1.0)
    return start + (end - start) * p


def cosine_lr(step: int, total_steps: int, base_lr: float, warmup_steps: int) -> float:
    """Verbatim from atom-jepa pretraining/train.py."""
    if step < warmup_steps:
        return base_lr * (step + 1) / max(1, warmup_steps)
    p = (step - warmup_steps) / max(1, total_steps - warmup_steps)
    return 0.5 * base_lr * (1.0 + math.cos(math.pi * p))


@torch.no_grad()
def ema_update(target_params, online_params, tau: float) -> None:
    """Verbatim fused EMA update from atom-jepa pretraining/train.py."""
    torch._foreach_mul_(target_params, tau)
    torch._foreach_add_(target_params, online_params, alpha=1.0 - tau)


def _mlp(d_in: int, d_hidden: int, d_out: int) -> nn.Sequential:
    return nn.Sequential(nn.Linear(d_in, d_hidden), nn.ReLU(),
                         nn.Linear(d_hidden, d_out))


def _permute_atom_features(H: Tensor, generator=None) -> Tensor:
    """Global atom-feature permutation for the shuffled-label control arm.

    Rows of H ([N, C] EMA target node features) are shuffled in place: the
    target-atom index vectors (tgt_idx / gtgt) are left UNCHANGED, so each
    (context -> target) pair points at a uniformly random atom of the batch
    and every graph's target multiset is drawn across the whole corpus
    batch. Row multiset is preserved, so per-dim feature statistics and loss
    scale are identical to the real arm — only the signal is destroyed.
    If downstream gains survive this arm, they are inflation, not signal."""
    perm = torch.randperm(H.shape[0], device=H.device, generator=generator)
    return H[perm]


def pool_mean(H: Tensor, batch: Tensor, n_graphs: int) -> Tensor:
    """Mean of node features per graph (chemprop MeanAggregation semantics:
    empty graphs -> zero vector). Pure index_add_, no torch_scatter."""
    out = H.new_zeros(n_graphs, H.shape[1])
    out.index_add_(0, batch, H)
    cnt = H.new_zeros(n_graphs, 1)
    cnt.index_add_(0, batch, torch.ones(H.shape[0], 1, dtype=H.dtype, device=H.device))
    return out / cnt.clamp_min(1.0)


class Predictor(nn.Module):
    """Shallow D-MPNN body (d_h 1024, depth 3) + graph & atom readout heads.

    Graph head consumes the predictor's pooled ctx node states (1024) ->
    MLP(1024,1024,2048). Atom head consumes
    concat[pooled_ctx_graph_feat (2048, the ONLINE ENCODER's MeanAggregation
    pool of s_ctx), rpe_emb (4 x 128)] -> MLP(2560, 2048, 2048) -- per the
    task/DESIGN spec (the paper's 3D atom head is MLP(u_i) over
    [\bar{h}_x, q_i]; the 2D analogue feeds the concatenated 2048 graph feat
    + bucketed-RPE embeddings).
    """

    def __init__(self, d_v: int = D_V, d_e: int = D_E, d_h: int = D_H,
                 pred_d_h: int = PRED_D_H, pred_depth: int = PRED_DEPTH,
                 rpe_vocab: int = RPE_DIST_BUCKETS, rpe_cnt_vocab: int = RPE_CNT_BUCKETS,
                 rpe_emb: int = RPE_EMB):
        super().__init__()
        self.in_proj = nn.Linear(d_h, pred_d_h)
        # the predictor mp runs on the ctx batch with V replaced by in_proj(s)
        self.mp = BondMessagePassing(d_v=pred_d_h, d_e=d_e, d_h=pred_d_h,
                                     depth=pred_depth, bias=False)
        self.pool = MeanAggregation()
        self.graph_head = _mlp(pred_d_h, pred_d_h, d_h)          # 1024->1024->2048
        # v2: molecule-level JEPA target — the EMA teacher's FULL-graph pooled
        # embedding (the exact inference-time product embedding) regressed
        # from the context. Forces the pooled global vector to be a coherent,
        # self-predictable manifold (the Monroe geometry our atom-only
        # objective leaves unshaped).
        self.global_head = _mlp(pred_d_h, pred_d_h, d_h)
        self.rpe_emb = nn.ModuleList([
            nn.Embedding(rpe_vocab, rpe_emb),      # dist to ctx subgraph
            nn.Embedding(rpe_vocab, rpe_emb),      # dist to anchor
            nn.Embedding(rpe_cnt_vocab, rpe_emb),  # ctx neighbours radius 1
            nn.Embedding(rpe_cnt_vocab, rpe_emb),  # ctx neighbours radius 2
        ])
        self.atom_head = _mlp(d_h + 4 * rpe_emb, d_h, d_h)       # 2560->2048->2048

    def forward(self, ctx, s_ctx: Tensor) -> Tensor:
        """Returns the predictor's pooled ctx node states hbar [G, pred_d_h]."""
        h0 = self.in_proj(s_ctx)
        ctx_feat = dataclasses.replace(ctx, V=h0)
        node = self.mp(ctx_feat)                 # [Nc, 1024]
        hbar = self.pool(node, ctx.batch)        # [G, 1024]
        return hbar

    def predict_graph(self, hbar: Tensor) -> Tensor:
        return self.graph_head(hbar)

    def predict_global(self, hbar: Tensor) -> Tensor:
        return self.global_head(hbar)

    def predict_atoms(self, g_feat: Tensor, g_tgt: Tensor, rpe: Tensor) -> Tensor:
        """g_feat: [G, 2048] pooled CONTEXT (encoder) graph features."""
        feats = torch.cat([e(rpe[:, i]) for i, e in enumerate(self.rpe_emb)], dim=1)
        u = torch.cat([g_feat[g_tgt], feats], dim=1)
        return self.atom_head(u)


class JEPA2D(nn.Module):
    def __init__(self, d_v: int = D_V, d_e: int = D_E, d_h: int = D_H,
                 depth: int = DEPTH, pred_d_h: int = PRED_D_H,
                 pred_depth: int = PRED_DEPTH, dropout: float = 0.0):
        super().__init__()
        self.encoder = BondMessagePassing(d_v=d_v, d_e=d_e, d_h=d_h, depth=depth,
                                          bias=False, dropout=dropout)
        self.target_encoder = copy.deepcopy(self.encoder)
        for p in self.target_encoder.parameters():
            p.requires_grad_(False)
        self.target_encoder.eval()
        self.predictor = Predictor(d_v=d_v, d_e=d_e, d_h=d_h,
                                   pred_d_h=pred_d_h, pred_depth=pred_depth)
        self._target_params: list[Tensor] | None = None
        self._online_params: list[Tensor] | None = None

    # -- params for EMA hot path (cached; rebuild after load_state_dict) ----- #
    def refresh_param_cache(self) -> None:
        self._target_params = list(self.target_encoder.parameters())
        self._online_params = list(self.encoder.parameters())

    @torch.no_grad()
    def ema(self, tau: float) -> None:
        if self._target_params is None:
            self.refresh_param_cache()
        ema_update(self._target_params, self._online_params, tau)

    # -- encoders ------------------------------------------------------------- #
    def encode_target_full(self, full) -> Tensor:
        """EMA-target node features of the FULL graph, no_grad (the JEPA targets)."""
        self.target_encoder.eval()
        return self.target_encoder(full)

    def encode_context(self, ctx) -> Tensor:
        return self.encoder(ctx)

    # -- objective ------------------------------------------------------------ #
    def direction_loss(self, model_out_ctx: Tensor, ctx, tgt_idx: Tensor,
                       g_tgt: Tensor, rpe: Tensor, h_full: Tensor,
                       full, n_graphs: int, use_atom: bool, use_sub: bool,
                       use_global: bool = False
                       ) -> tuple[Tensor, Tensor, Tensor, Tensor, Tensor, Tensor]:
        """One prediction direction: ctx as context, tgt_idx (atoms of the FULL
        graph) as target atoms.

        Returns (L_sub, L_atom, sub_tgt, sub_pred, target_rep) where
        target_rep = mean over the target atoms of the EMA full-graph features
        (pooled per graph) — the representation fed to rankme/alpha_req.
        The atom head consumes the ONLINE encoder's pooled ctx graph feature
        (MeanAggregation of s_ctx, 2048) + RPE embeddings.
        """
        g_feat = pool_mean(model_out_ctx, ctx.batch, n_graphs)   # [G, 2048]
        hbar = self.predictor(ctx, model_out_ctx)                # [G, 1024]
        g_pred = self.predictor.predict_graph(hbar)              # [G, 2048]
        # substructure target: mean over target atoms of (complement) partition
        tgt_atom_feats = h_full[tgt_idx]                                # [T, 2048]
        sub_tgt = pool_mean(tgt_atom_feats, g_tgt, n_graphs)            # [G, 2048]
        L_sub = F.mse_loss(g_pred, sub_tgt) if use_sub else g_pred.new_zeros(())
        # v2 global JEPA: student's pooled CONTEXT vector predicts the
        # teacher's pooled FULL-graph embedding — the molecule embedding is
        # the target of the loss, not a pooling side-effect.
        ctx_glob = pool_mean(model_out_ctx, ctx.batch, n_graphs)        # [G, D_H]
        tgt_glob = pool_mean(h_full, full.batch, n_graphs)              # [G, D_H]
        glpred = self.predictor.predict_global(hbar)                    # [G, D_H]
        L_global = (F.mse_loss(glpred, tgt_glob)
                    if use_global else g_pred.new_zeros(()))
        if use_atom:
            a_pred = self.predictor.predict_atoms(g_feat, g_tgt, rpe)   # [T, 2048]
            L_atom = F.mse_loss(a_pred, tgt_atom_feats)
        else:
            L_atom = g_pred.new_zeros(())
        return L_sub, L_atom, L_global, sub_tgt, g_pred, sub_tgt

    def forward(self, batch, lambda_atom: float = 1.0, lambda_sub: float = 1.0,
                lambda_global: float = 0.0,
                use_atom: bool = True, use_sub: bool = True,
                shuffle_targets: bool = False, generator=None):
        """Full symmetric step. `batch` is the collate dict (tensors on device).

        Loss = lambda_sub * 0.5*(L_sub_ab + L_sub_ba)
             + lambda_atom * 0.5*(L_atom_ab + L_atom_ba)   (paper eq. 5 MSE,
        symmetric directions: both partitions act as context once per step).

        shuffle_targets: rigor control (Jackson rule). The EMA target-atom
        features are globally permuted (batch ids reassigned) BEFORE pooling,
        so every (context -> target) pair is a random molecule. Feature
        statistics (norms, per-dim variance) are preserved exactly — the loss
        scale stays identical — while the signal is destroyed. If downstream
        gains survive this arm, they are inflation, not signal.

        Returns (loss, parts dict with detached loss terms + target reps for
        the collapse metrics).
        """
        n_graphs = int(batch["n_graphs"])
        full = batch["full_obj"]
        ctx_a = batch["ctxa_obj"]
        ctx_b = batch["ctxb_obj"]

        with torch.no_grad():
            h_full = self.encode_target_full(full)

        if shuffle_targets:
            h_full = _permute_atom_features(h_full, generator)

        s_a = self.encode_context(ctx_a)
        s_b = self.encode_context(ctx_b)

        sub_a, atom_a, glob_a, subtgt_a, gpred_a, rep_a = self.direction_loss(
            s_a, ctx_a, batch["tgt_a"], batch["gtgt_a"], batch["rpe_a"],
            h_full, full, n_graphs, use_atom, use_sub,
            use_global=lambda_global > 0.0)
        sub_b, atom_b, glob_b, subtgt_b, gpred_b, rep_b = self.direction_loss(
            s_b, ctx_b, batch["tgt_b"], batch["gtgt_b"], batch["rpe_b"],
            h_full, full, n_graphs, use_atom, use_sub,
            use_global=lambda_global > 0.0)

        loss = (lambda_sub * 0.5 * (sub_a + sub_b)
                + lambda_atom * 0.5 * (atom_a + atom_b)
                + lambda_global * 0.5 * (glob_a + glob_b))

        parts = {
            "L_sub": (0.5 * (sub_a + sub_b)).detach(),
            "L_atom": (0.5 * (atom_a + atom_b)).detach(),
            "L_global": (0.5 * (glob_a + glob_b)).detach(),
            "target_rep": torch.cat([rep_a, rep_b], dim=0),  # [2G, 2048] fp
        }
        return loss, parts

