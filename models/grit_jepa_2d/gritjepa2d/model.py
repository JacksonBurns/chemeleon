# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRITJEPA — the Atom-JEPA-2D objective on the plain-torch GRIT backbone.

P1 integration (structure mirrors ``models/atomjepa_2d/atomjepa2d/model.py``
``JEPA2D`` verbatim; that file is the READ-ONLY reference — this fork
swaps the D-MPNN modules for GRIT and parameterises d_h):

* ``encoder``          = ``GRITEncoder`` (d_h 720, L 10, H 10, RRWP 20, vn,
                         MH attention pool) — parity-gated in P0.
* ``target_encoder``   = ``copy.deepcopy(encoder)``, ``requires_grad_(False)``,
                         ``.eval()`` (dropout off, BatchNorm on running stats),
                         EMA tau 0.995 -> 1.0 linear, ``_foreach`` update.
* ``predictor``        = shallow GRIT stack d_p 384, L 3, H 8 (d_head 48) on
                         ``in_proj(s_ctx)``, fed the encoder node states, plus
                         graph head (MH attention pool -> MLP 384->384->720)
                         and atom head (MLP(720 + 4 x 128 -> 720 -> 720)) with
                         RPE embeddings from ``atomjepa2d.views``.
* loss = ``lambda_sub * 0.5*(L_sub_ab + L_sub_ba)
          + lambda_atom * 0.5*(L_atom_ab + L_atom_ba)`` (paper eq. 5 MSE,
         symmetric directions; ``--shuffle-targets`` rigor control).

GRIT-specific contract (DESIGN.md "Encoder contract (P3 drop-in)"):
``GRITEncoder.forward(bmg) -> [N, d_h]`` returns ATOM rows only (virtual-node
rows stripped), aligned with the target-atom indices ``tgt_a``/``tgt_b``
exactly like the D-MPNN path. ``pool(x, batch)`` (MH attention) replaces
``pool_mean`` for both pooled features on this path:

  * ``g_feat`` (atom-head context feature) = ``encoder.pool(s_ctx, ctx.batch)``
  * ``hbar``   (graph-head input)          = ``predictor.pool(node, ctx.batch)``

Head-count deviation: the reference graph head is 10 heads at d_h=720
(d_head 72); at d_p=384, 384/10 = 38.4 is not an integer, so the predictor
uses **8 heads (d_head 48)** — approved spec, documented in DESIGN.md.

Runtime imports: plain torch + numpy + chemprop (data contract) +
``atomjepa2d.views`` (RPE bucket constants only). NO torch_geometric /
torch_scatter / torch_sparse / opt_einsum / networkx (gate-tested).
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import torch
from torch import Tensor, nn
import torch.nn.functional as F

# --- import shim: models/atomjepa_2d is a sibling package (READ-ONLY) ------ #
# views.py is loaded BY FILE PATH (importlib), not by package import: the
# atomjepa2d/__init__.py eagerly pulls atomjepa2d.model -> chemprop, which is
# absent in the CPU parity env (gritpar). views.py itself needs only
# torch+numpy, so a direct file load keeps this module importable everywhere.
_MODELS = Path(__file__).resolve().parent.parent.parent          # models/
_ATOMJEPA = _MODELS / "atomjepa_2d"
if _ATOMJEPA.is_dir() and str(_ATOMJEPA) not in sys.path:
    sys.path.insert(0, str(_ATOMJEPA))

_VIEWS_PATH = _ATOMJEPA / "atomjepa2d" / "views.py"
if _VIEWS_PATH.is_file():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("atomjepa2d_views", _VIEWS_PATH)
    assert _spec is not None and _spec.loader is not None
    _views = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_views)
    RPE_DIST_BUCKETS = _views.RPE_DIST_BUCKETS
    RPE_CNT_BUCKETS = _views.RPE_CNT_BUCKETS
else:  # corpus/reference repo absent (fresh clone): published bucket values
    RPE_DIST_BUCKETS, RPE_CNT_BUCKETS = 10, 9

from gritjepa2d.config import GRITConfig                          # noqa: E402
from gritjepa2d.grit import GRITEncoder, GritTransformerLayer     # noqa: E402
from gritjepa2d.pooling import AttentionPooling                   # noqa: E402
from gritjepa2d.virtnode import VirtualNodeEncoder                # noqa: E402


# --------------------------------------------------------------------------- #
# schedules / EMA — verbatim from atomjepa2d.model (paper: atom-jepa
# pretraining/train.py). Kept local so this package has no train-time dep on
# the read-only reference's module identity.
# --------------------------------------------------------------------------- #
def linear_schedule(step: int, total_steps: int, start: float, end: float) -> float:
    p = step / max(1, total_steps - 1)
    p = min(max(p, 0.0), 1.0)
    return start + (end - start) * p


def cosine_lr(step: int, total_steps: int, base_lr: float, warmup_steps: int) -> float:
    if step < warmup_steps:
        return base_lr * (step + 1) / max(1, warmup_steps)
    p = (step - warmup_steps) / max(1, total_steps - warmup_steps)
    return 0.5 * base_lr * (1.0 + math.cos(math.pi * p))


@torch.no_grad()
def ema_update(target_params, online_params, tau: float) -> None:
    torch._foreach_mul_(target_params, tau)
    torch._foreach_add_(target_params, online_params, alpha=1.0 - tau)


def _mlp(d_in: int, d_hidden: int, d_out: int) -> nn.Sequential:
    return nn.Sequential(nn.Linear(d_in, d_hidden), nn.ReLU(),
                         nn.Linear(d_hidden, d_out))


def _permute_atom_features(H: Tensor, generator=None) -> Tensor:
    """Global atom-feature permutation (shuffled-label rigor control).

    Verbatim semantics of ``atomjepa2d.model._permute_atom_features``: rows
    of the EMA target node features are shuffled in place, the target-atom
    index vectors stay UNCHANGED, so every (context -> target) pair points at
    a uniformly random atom of the batch. Row multiset preserved -> identical
    feature statistics, destroyed signal.
    """
    perm = torch.randperm(H.shape[0], device=H.device, generator=generator)
    return H[perm]


def pool_mean(H: Tensor, batch: Tensor, n_graphs: int) -> Tensor:
    """Per-graph mean of node features (chemprop MeanAggregation semantics:
    empty graphs -> zero vector). Pure ``index_add_``. Retained for the
    substructure TARGET pooling (mean of EMA target atom features per graph),
    exactly as in the reference — only the CONTEXT pooled features move to
    the MH attention pool on the GRIT path.
    """
    out = H.new_zeros(n_graphs, H.shape[1])
    out.index_add_(0, batch, H)
    cnt = H.new_zeros(n_graphs, 1)
    cnt.index_add_(0, batch, torch.ones(H.shape[0], 1, dtype=H.dtype, device=H.device))
    return out / cnt.clamp_min(1.0)


# --------------------------------------------------------------------------- #
class GRITPredictor(nn.Module):
    """Shallow GRIT body (d_p 384, L 3, H 8) + graph & atom readout heads.

    Mirrors ``atomjepa2d.model.Predictor``: ``in_proj`` maps the online
    encoder's node states (d_h 720) to d_p; the GRIT stack runs on the ctx
    batch with V replaced by ``in_proj(s_ctx)`` and E re-encoded at d_p
    (chemprop's raw bond features are d_e=2 — the D-MPNN reference consumed
    them directly at d_e; GRIT layers require the edge stream at the layer
    width). No RRWP inside the predictor: the positional work is the
    encoder's job (P0 spec), and the reference's 3-layer D-MPNN predictor
    carried neither.

    Virtual node: APPLIED (deviation D10, DESIGN.md). Two reasons —
      1. Correctness: an ego context can be a SINGLE atom with zero internal
         edges (recipe A shrinks k to 0 on tiny/dense graphs), and
         ``BatchNorm1d`` over an empty edge stream raises in train mode. The
         vn adds 2 edges per atom, so the edge stream is never empty.
      2. It matches the encoder, which also uses the vn.
    The vn rows are stripped from the pooled output (pooling runs on ATOM
    rows with ``ctx.batch``, the same convention as ``GRITEncoder.pool``).
    """

    def __init__(self, cfg: GRITConfig):
        super().__init__()
        d, dp, Hh = cfg.d_h, cfg.d_p, cfg.pred_heads
        if dp % Hh:
            raise ValueError(f"d_p {dp} not divisible by pred_heads {Hh}")
        self.cfg = cfg
        self.in_proj = nn.Linear(d, dp)
        self.edge_enc = nn.Linear(cfg.d_e, dp)
        self.vn = VirtualNodeEncoder(dp)
        self.layers = nn.ModuleList([
            GritTransformerLayer(
                in_dim=dp, out_dim=dp, num_heads=Hh,
                dropout=cfg.pred_dropout, attn_dropout=cfg.pred_attn_dropout,
                layer_norm=cfg.layer_norm, batch_norm=cfg.batch_norm,
                residual=True, act=cfg.act, norm_e=cfg.norm_e, O_e=cfg.o_e,
                bn_momentum=cfg.bn_momentum, clamp=cfg.clamp,
                use_bias=cfg.use_bias, edge_enhance=cfg.edge_enhance,
                deg_scaler=cfg.deg_scaler, attn_act=cfg.attn_act,
                ffn_mult=cfg.ffn_mult,
            ) for _ in range(cfg.pred_layers)
        ])
        self.pooler = AttentionPooling(dp, Hh, cfg.gate_dropout)
        self.graph_head = _mlp(dp, dp, d)                     # 384->384->720
        self.rpe_emb = nn.ModuleList([
            nn.Embedding(RPE_DIST_BUCKETS, cfg.rpe_emb),      # dist to ctx subgraph
            nn.Embedding(RPE_DIST_BUCKETS, cfg.rpe_emb),      # dist to anchor
            nn.Embedding(RPE_CNT_BUCKETS, cfg.rpe_emb),       # ctx neighbours r=1
            nn.Embedding(RPE_CNT_BUCKETS, cfg.rpe_emb),       # ctx neighbours r=2
        ])
        self.atom_head = _mlp(d + 4 * cfg.rpe_emb, d, d)      # 1232->720->720

    def forward(self, ctx, s_ctx: Tensor) -> Tensor:
        """Returns the predictor's attention-pooled ctx ATOM states [G, d_p]."""
        n_atoms = s_ctx.shape[0]
        h = self.in_proj(s_ctx)
        e = self.edge_enc(ctx.E)
        g = self.vn(h, e, ctx.edge_index, ctx.rev_edge_index, ctx.batch)
        h, e, edge_index = g.V, g.E, g.edge_index
        for layer in self.layers:
            h, e = layer(h, edge_index, e)
        atoms = h[:n_atoms]
        return self.pooler(atoms, ctx.batch, int(ctx.batch.max().item()) + 1)

    def predict_graph(self, hbar: Tensor) -> Tensor:
        return self.graph_head(hbar)

    def predict_atoms(self, g_feat: Tensor, g_tgt: Tensor, rpe: Tensor) -> Tensor:
        """g_feat: [G, d_h] attention-pooled CONTEXT (online encoder) feats."""
        feats = torch.cat([emb(rpe[:, i]) for i, emb in enumerate(self.rpe_emb)], dim=1)
        u = torch.cat([g_feat[g_tgt], feats], dim=1)
        return self.atom_head(u)


# --------------------------------------------------------------------------- #
class GRITJEPA(nn.Module):
    """Atom-JEPA-2D on GRIT. ``forward(batch)`` = one full symmetric step."""

    def __init__(self, cfg: GRITConfig | None = None):
        super().__init__()
        self.cfg = cfg or GRITConfig()
        self.encoder = GRITEncoder(self.cfg)
        self.target_encoder = copy.deepcopy(self.encoder)
        for p in self.target_encoder.parameters():
            p.requires_grad_(False)
        self.target_encoder.eval()
        self.predictor = GRITPredictor(self.cfg)
        self._target_params: list[Tensor] | None = None
        self._online_params: list[Tensor] | None = None
        self._target_bufs: list[Tensor] = []
        self._online_bufs: list[Tensor] = []
        self._int_bufs: list[tuple[Tensor, Tensor]] = []

    # -- EMA hot path (cached lists; rebuild after load_state_dict) --------- #
    def refresh_param_cache(self) -> None:
        self._target_params = list(self.target_encoder.parameters())
        self._online_params = list(self.encoder.parameters())
        # BatchNorm running stats are the EMA-teacher choice for GRIT (the
        # P0 STATUS left this to P3): float buffers track the online encoder
        # by the same EMA, num_batches_tracked (int64) is copied. The D-MPNN
        # reference had no BN so it had nothing to mirror. With eval() +
        # EMA'd running stats the target encoder is a true smooth snapshot.
        tb, ob = [], []
        ib = []
        for (n, bv), (_, ov) in zip(
                self.target_encoder.named_buffers(),
                self.encoder.named_buffers()):
            if n == "num_batches_tracked" or not torch.is_floating_point(bv):
                ib.append((bv, ov))
            else:
                tb.append(bv)
                ob.append(ov)
        self._target_bufs, self._online_bufs, self._int_bufs = tb, ob, ib

    @torch.no_grad()
    def ema(self, tau: float) -> None:
        if self._target_params is None:
            self.refresh_param_cache()
        ema_update(self._target_params, self._online_params, tau)
        if self._target_bufs:
            ema_update(self._target_bufs, self._online_bufs, tau)
        for bv, ov in self._int_bufs:
            bv.copy_(ov)

    def tau_at(self, step: int, total_steps: int) -> float:
        return linear_schedule(step, total_steps,
                               self.cfg.tau_start, self.cfg.tau_end)

    # -- encoders ------------------------------------------------------------ #
    def encode_target_full(self, full) -> Tensor:
        """EMA-target node features of the FULL graph, no_grad (JEPA targets)."""
        self.target_encoder.eval()
        return self.target_encoder(full)

    def encode_context(self, ctx) -> Tensor:
        return self.encoder(ctx)

    # -- objective ----------------------------------------------------------- #
    def direction_loss(self, s_ctx: Tensor, ctx, tgt_idx: Tensor,
                       g_tgt: Tensor, rpe: Tensor, h_full: Tensor,
                       n_graphs: int, use_atom: bool, use_sub: bool
                       ) -> tuple[Tensor, Tensor, Tensor, Tensor, Tensor]:
        """One prediction direction (ctx = context, tgt_idx = atoms of the
        FULL graph = target atoms).

        Returns ``(L_sub, L_atom, sub_tgt, sub_pred, target_rep)``;
        ``target_rep`` = the pooled per-graph target means — the representation
        fed to rankme/alpha-Req. The atom head consumes the ONLINE encoder's
        MH-attention-pooled ctx graph feature (d_h) + RPE embeddings.
        """
        g_feat = self.encoder.pool(s_ctx, ctx.batch)                # [G, d_h]
        hbar = self.predictor(ctx, s_ctx)                           # [G, d_p]
        g_pred = self.predictor.predict_graph(hbar)                 # [G, d_h]
        tgt_atom_feats = h_full[tgt_idx]                            # [T, d_h]
        sub_tgt = pool_mean(tgt_atom_feats, g_tgt, n_graphs)        # [G, d_h]
        L_sub = F.mse_loss(g_pred, sub_tgt) if use_sub else g_pred.new_zeros(())
        if use_atom:
            a_pred = self.predictor.predict_atoms(g_feat, g_tgt, rpe)   # [T, d_h]
            L_atom = F.mse_loss(a_pred, tgt_atom_feats)
        else:
            L_atom = g_pred.new_zeros(())
        return L_sub, L_atom, sub_tgt, g_pred, sub_tgt

    def forward(self, batch, lambda_atom: float = 1.0, lambda_sub: float = 1.0,
                use_atom: bool = True, use_sub: bool = True,
                shuffle_targets: bool = False, generator=None):
        """Symmetric dual-MSE step (identical structure to JEPA2D.forward).

        Returns ``(loss, parts)`` with detached loss terms, the target reps
        (``parts["target_rep"]``) and the ONLINE encoder's pooled ctx graph
        features (``parts["online_rep"]``) for the collapse metrics.
        """
        n_graphs = int(batch["n_graphs"])
        full, ctx_a, ctx_b = batch["full_obj"], batch["ctxa_obj"], batch["ctxb_obj"]

        with torch.no_grad():
            h_full = self.encode_target_full(full)
        if shuffle_targets:
            h_full = _permute_atom_features(h_full, generator)

        s_a = self.encode_context(ctx_a)
        s_b = self.encode_context(ctx_b)

        sub_a, atom_a, subtgt_a, gpred_a, rep_a = self.direction_loss(
            s_a, ctx_a, batch["tgt_a"], batch["gtgt_a"], batch["rpe_a"],
            h_full, n_graphs, use_atom, use_sub)
        sub_b, atom_b, subtgt_b, gpred_b, rep_b = self.direction_loss(
            s_b, ctx_b, batch["tgt_b"], batch["gtgt_b"], batch["rpe_b"],
            h_full, n_graphs, use_atom, use_sub)

        loss = lambda_sub * 0.5 * (sub_a + sub_b) + lambda_atom * 0.5 * (atom_a + atom_b)

        parts = {
            "L_sub": (0.5 * (sub_a + sub_b)).detach(),
            "L_atom": (0.5 * (atom_a + atom_b)).detach(),
            "target_rep": torch.cat([rep_a, rep_b], dim=0),    # [2G, d_h]
            # ONLINE encoder pooled ctx graph feats (detached; collapse
            # metrics only — no extra graph through the pooler)
            "online_rep": torch.cat([self.encoder.pool(s_a, ctx_a.batch),
                                     self.encoder.pool(s_b, ctx_b.batch)],
                                    dim=0).detach(),
        }
        return loss, parts


__all__ = ["GRITJEPA", "GRITPredictor", "linear_schedule", "cosine_lr",
           "ema_update", "pool_mean", "_mlp", "_permute_atom_features"]
