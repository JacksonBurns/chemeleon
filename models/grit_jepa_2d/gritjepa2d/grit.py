# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT transformer — plain-torch port of OpenGT's GRIT backbone.

Provenance (OpenGT @ b6201de):
* ``MultiHeadAttentionLayerGrit``   <- opengt/layer/grit_layer.py:43-141
  (MultiHeadAttentionLayerGritSparse)
* ``GritTransformerLayer``          <- opengt/layer/grit_layer.py:144-349
* ``get_log_deg``                   <- opengt/layer/grit_layer.py:352-367
* ``GRITEncoder`` wiring            <- opengt/network/grit_model.py:11-92
  (FeatureEncoder -> rrwp encoders -> L x GritTransformerLayer)

HARD RULE: no torch_geometric / torch_scatter / opt_einsum in this runtime
module. ``oe.contract("ehd, dhc->ehc", ..., backend="torch")`` and
``scatter(..., reduce='add')`` / ``pyg_softmax`` from the reference are
replaced by ``torch.einsum`` with the identical strings and by the
plain-torch helpers in ``gritjepa2d/scatter.py``.

Mol-config knobs honoured (configs/GRIT/ogbg-molpcba-GRIT.yaml + Monroe spec
overrides): full_attn=False (sparse edge-restricted attention),
edge_enhance=True, O_e=True, norm_e=True, attn clamp=5, attn act=relu,
batch_norm=True, layer_norm=False, deg_scaler=True.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import Tensor, nn
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint as _act_ckpt

from gritjepa2d.config import GRITConfig
from gritjepa2d.scatter import segment_softmax, segment_sum
from gritjepa2d.rrwp import compute_rrwp_batch
from gritjepa2d.virtnode import VirtualNodeEncoder


def get_log_deg(edge_index: Tensor, num_nodes: int,
                log_deg: Tensor | None = None) -> Tensor:
    """Port of ``get_log_deg`` (grit_layer.py:352-367) 'compute on the fly'
    branch: ``deg = pyg.utils.degree(edge_index[1], num_nodes, float)``;
    ``log_deg = log(deg + 1).view(num_nodes, 1)``. Degree = IN-degree
    (count of edges per destination node); plain-torch via bincount.
    If a precomputed log_deg is supplied (reference: batch.log_deg from the
    RRWP transform), it is used verbatim."""
    if log_deg is not None:
        return log_deg.view(num_nodes, 1)
    deg = torch.bincount(edge_index[1], minlength=num_nodes).to(torch.float32)
    return torch.log(deg + 1).view(num_nodes, 1)


class MultiHeadAttentionLayerGrit(nn.Module):
    """Sparse edge-restricted GRIT attention, O(|E|).

    Line-for-line port of ``MultiHeadAttentionLayerGritSparse``
    (grit_layer.py:43-141). ``out_dim`` here is the PER-HEAD dim
    (reference call site: out_dim=cfg.out_dim // num_heads,
    grit_layer.py:208-221).
    """

    def __init__(self, in_dim, out_dim, num_heads, use_bias,
                 clamp=5., dropout=0., act="relu",
                 edge_enhance=True):
        super().__init__()
        self.out_dim = out_dim
        self.num_heads = num_heads
        self.dropout = nn.Dropout(dropout)
        self.clamp = np.abs(clamp) if clamp is not None else None
        self.edge_enhance = edge_enhance

        self.Q = nn.Linear(in_dim, out_dim * num_heads, bias=True)
        self.K = nn.Linear(in_dim, out_dim * num_heads, bias=use_bias)
        self.E = nn.Linear(in_dim, out_dim * num_heads * 2, bias=True)
        self.V = nn.Linear(in_dim, out_dim * num_heads, bias=use_bias)
        nn.init.xavier_normal_(self.Q.weight)
        nn.init.xavier_normal_(self.K.weight)
        nn.init.xavier_normal_(self.E.weight)
        nn.init.xavier_normal_(self.V.weight)

        self.Aw = nn.Parameter(torch.zeros(self.out_dim, self.num_heads, 1),
                               requires_grad=True)
        nn.init.xavier_normal_(self.Aw)

        # reference: act_dict[act]() (graphgym); 'relu' -> nn.ReLU
        self.act = nn.ReLU() if act == "relu" else nn.Identity()

        if self.edge_enhance:
            self.VeRow = nn.Parameter(
                torch.zeros(self.out_dim, self.num_heads, self.out_dim),
                requires_grad=True)
            nn.init.xavier_normal_(self.VeRow)

    def propagate_attention(self, x, edge_index, edge_attr):
        """grit_layer.py:84-122. x is the node tensor; Q_h/K_h/V_h are
        computed here (reference does it in forward, lines 124-136)."""
        num_nodes = x.shape[0]
        Q_h = self.Q(x).view(-1, self.num_heads, self.out_dim)
        K_h = self.K(x).view(-1, self.num_heads, self.out_dim)
        V_h = self.V(x).view(-1, self.num_heads, self.out_dim)
        if edge_attr is not None:
            E = self.E(edge_attr).view(-1, self.num_heads, self.out_dim * 2)
            E_w, E_b = E[:, :, :self.out_dim], E[:, :, self.out_dim:]
        else:
            E = E_w = E_b = None

        src = K_h[edge_index[0]]      # (num relative) x num_heads x out_dim
        dest = Q_h[edge_index[1]]     # (num relative) x num_heads x out_dim
        score = src + dest            # element-wise addition

        if E is not None:
            score = score * E_w
            # signed-sqrt-relu (grit_layer.py:94)
            score = torch.sqrt(torch.relu(score)) - torch.sqrt(torch.relu(-score))
            score = score + E_b

        score = self.act(score)
        e_t = score

        # output edge (grit_layer.py:101-102)
        wE = score.flatten(1) if E is not None else None

        # final attn: oe.contract("ehd, dhc->ehc") -> torch.einsum
        score = torch.einsum("ehd,dhc->ehc", score, self.Aw)
        if self.clamp is not None:
            score = torch.clamp(score, min=-self.clamp, max=self.clamp)

        score = segment_softmax(score, edge_index[1], num_nodes)  # pyg_softmax
        score = self.dropout(score)

        # Aggregate with Attn-Score (grit_layer.py:115-122)
        msg = V_h[edge_index[0]] * score
        # autocast note: `score` is fp32 under fp16 autocast (exp in the
        # softmax promotes), so msg is promoted; build wV in msg's dtype
        # (index_add_ requires self.dtype == source.dtype). Identical in fp32.
        wV = msg.new_zeros(V_h.shape)
        wV.index_add_(0, edge_index[1], msg)       # scatter(..., reduce='add')

        if self.edge_enhance and E is not None:
            rowV = segment_sum(e_t * score, edge_index[1], num_nodes)
            rowV = torch.einsum("nhd,dhc->nhc", rowV, self.VeRow)
            wV = wV + rowV
        return wV, wE

    def forward(self, x, edge_index, edge_attr):
        return self.propagate_attention(x, edge_index, edge_attr)


class GritTransformerLayer(nn.Module):
    """One GRIT block: sparse MH attention + deg-scaler + O_h/O_e + residual
    + BatchNorm (pre-activation residual layout) + FFN. Port of
    ``GritTransformerLayer`` (grit_layer.py:144-349) with
    layer_norm=False, batch_norm=True, residual=True, rezero=False,
    update_e=True, O_e=True, norm_e=True, deg_scaler=True,
    full_attn=False, edge_enhance=True."""

    def __init__(self, in_dim, out_dim, num_heads,
                 dropout=0.0, attn_dropout=0.0,
                 layer_norm=False, batch_norm=True,
                 residual=True, act="relu", norm_e=True, O_e=True,
                 bn_momentum=0.1, clamp=5.0, use_bias=False,
                 edge_enhance=True, deg_scaler=True, attn_act="relu",
                 ffn_mult=2):
        super().__init__()
        self.in_channels = in_dim
        self.out_channels = out_dim
        self.in_dim = in_dim
        self.out_dim = out_dim
        self.num_heads = num_heads
        self.dropout = dropout
        self.residual = residual
        self.layer_norm = layer_norm
        self.batch_norm = batch_norm
        self.update_e = True                     # cfg.get("update_e", True)
        self.deg_scaler = deg_scaler

        self.act = nn.ReLU() if act == "relu" else nn.Identity()

        self.attention = MultiHeadAttentionLayerGrit(
            in_dim=in_dim,
            out_dim=out_dim // num_heads,
            num_heads=num_heads,
            use_bias=use_bias,
            dropout=attn_dropout,
            clamp=clamp,
            act=attn_act,
            edge_enhance=edge_enhance,
        )

        self.O_h = nn.Linear(out_dim // num_heads * num_heads, out_dim)
        self.O_e = (nn.Linear(out_dim // num_heads * num_heads, out_dim)
                    if O_e else nn.Identity())

        if self.deg_scaler:
            self.deg_coef = nn.Parameter(
                torch.zeros(1, out_dim // num_heads * num_heads, 2))
            nn.init.xavier_normal_(self.deg_coef)

        if self.layer_norm:
            self.layer_norm1_h = nn.LayerNorm(out_dim)
            self.layer_norm1_e = nn.LayerNorm(out_dim) if norm_e else nn.Identity()

        if self.batch_norm:
            self.batch_norm1_h = nn.BatchNorm1d(out_dim, track_running_stats=True,
                                                 eps=1e-5, momentum=bn_momentum)
            self.batch_norm1_e = (nn.BatchNorm1d(out_dim, track_running_stats=True,
                                                  eps=1e-5, momentum=bn_momentum)
                                  if norm_e else nn.Identity())

        # FFN for h (grit_layer.py:263-264: out_dim -> out_dim*2 -> out_dim;
        # Monroe spec FFN 720 -> 1440 -> 720 == ffn_mult=2)
        self.FFN_h_layer1 = nn.Linear(out_dim, out_dim * ffn_mult)
        self.FFN_h_layer2 = nn.Linear(out_dim * ffn_mult, out_dim)

        if self.layer_norm:
            self.layer_norm2_h = nn.LayerNorm(out_dim)
        if self.batch_norm:
            self.batch_norm2_h = nn.BatchNorm1d(out_dim, track_running_stats=True,
                                                 eps=1e-5, momentum=bn_momentum)

    def forward(self, x: Tensor, edge_index: Tensor, edge_attr: Tensor,
                log_deg: Tensor | None = None) -> tuple[Tensor, Tensor]:
        """Port of grit_layer.py:277-341 (batch-object -> tensors).
        Returns (h, e) — updated node and edge features."""
        num_nodes = x.shape[0]
        h_in1 = x                              # first residual
        e_in1 = edge_attr
        h = x

        log_deg = get_log_deg(edge_index, num_nodes, log_deg)

        h_attn_out, e_attn_out = self.attention(x, edge_index, edge_attr)

        h = h_attn_out.view(num_nodes, -1)
        h = F.dropout(h, self.dropout, training=self.training)

        if self.deg_scaler:
            h = torch.stack([h, h * log_deg], dim=-1)
            h = (h * self.deg_coef).sum(dim=-1)

        h = self.O_h(h)
        e = None
        if e_attn_out is not None:
            e = e_attn_out.flatten(1)
            e = F.dropout(e, self.dropout, training=self.training)
            e = self.O_e(e)

        if self.residual:
            h = h_in1 + h
            if e is not None:
                e = e + e_in1

        if self.layer_norm:
            h = self.layer_norm1_h(h)
            if e is not None:
                e = self.layer_norm1_e(e)
        if self.batch_norm:
            h = self.batch_norm1_h(h)
            if e is not None:
                e = self.batch_norm1_e(e)

        # FFN for h
        h_in2 = h
        h = self.FFN_h_layer1(h)
        h = self.act(h)
        h = F.dropout(h, self.dropout, training=self.training)
        h = self.FFN_h_layer2(h)

        if self.residual:
            h = h_in2 + h
        if self.layer_norm:
            h = self.layer_norm2_h(h)
        if self.batch_norm:
            h = self.batch_norm2_h(h)

        if not self.update_e:
            e = e_in1
        return h, e


class GRITEncoder(nn.Module):
    """Full GRIT backbone over the chemprop BatchCuikMolGraph contract.

    ``forward(bmg) -> node feats [N, d_h]`` — the SAME contract as the
    injected chemprop ``BondMessagePassing`` encoder of atomjepa2d
    (models/atomjepa_2d/atomjepa2d/model.py:19-25), so P3 can drop this in
    as the online/EMA-target encoder. ``forward_graph(bmg)`` additionally
    returns the attention-pooled graph feature ``[G, d_h]``.

    Composition (grit_model.py:33-86):
      node_enc Linear(d_v -> d_h), edge_enc Linear(d_e -> d_h)
        (deviation: OpenGT Atom/Bond encoders are vocab nn.Embedding sums —
        RIGR feats are continuous, linear projections are the analogue;
        DESIGN.md),
      + RRWP node/edge encoders Linear(rw_len -> d_h, bias=False,
        xavier_uniform — rrwp_encoder.py:61-99,102-193),
      + virtual node (exp_edge_fixer convention, applied on the d_h features),
      + L x GritTransformerLayer,
      + AttentionPooling (gate d_h -> heads; MONROE-style MH gated pool).

    EMA-target safe: eval() -> dropout off, BatchNorm on running stats.
    """

    def __init__(self, cfg: GRITConfig | None = None):
        super().__init__()
        cfg = cfg or GRITConfig()
        self.cfg = cfg
        d, Hh = cfg.d_h, cfg.heads
        if d % Hh:
            raise ValueError(f"d_h {d} not divisible by heads {Hh}")

        self.node_enc = nn.Linear(cfg.d_v, d)
        self.edge_enc = nn.Linear(cfg.d_e, d)

        if cfg.rrwp:
            self.rrwp_node = nn.Linear(cfg.rw_len, d, bias=False)
            self.rrwp_edge = nn.Linear(cfg.rw_len, d, bias=False)
            nn.init.xavier_uniform_(self.rrwp_node.weight)
            nn.init.xavier_uniform_(self.rrwp_edge.weight)

        if cfg.virtual_node:
            self.vn = VirtualNodeEncoder(d)

        self.layers = nn.ModuleList([
            GritTransformerLayer(
                in_dim=d, out_dim=d, num_heads=Hh,
                dropout=cfg.dropout, attn_dropout=cfg.attn_dropout,
                layer_norm=cfg.layer_norm, batch_norm=cfg.batch_norm,
                residual=True, act=cfg.act, norm_e=cfg.norm_e, O_e=cfg.o_e,
                bn_momentum=cfg.bn_momentum, clamp=cfg.clamp,
                use_bias=cfg.use_bias, edge_enhance=cfg.edge_enhance,
                deg_scaler=cfg.deg_scaler, attn_act=cfg.attn_act,
                ffn_mult=cfg.ffn_mult,
            ) for _ in range(cfg.layers)
        ])

        from gritjepa2d.pooling import AttentionPooling
        self.pooler = AttentionPooling(d, Hh, cfg.gate_dropout)

    def encode(self, bmg) -> tuple[Tensor, Tensor, Tensor, int]:
        """Returns (atom node feats [N, d_h], edge_index, batch, n_graphs)."""
        cfg = self.cfg
        x = self.node_enc(bmg.V)
        e = self.edge_enc(bmg.E)
        edge_index, rev, batch = bmg.edge_index, bmg.rev_edge_index, bmg.batch
        n_atoms = x.shape[0]

        if cfg.rrwp:
            node_pe, edge_pe = compute_rrwp_batch(edge_index, n_atoms, batch,
                                                  cfg.rw_len)
            x = x + self.rrwp_node(node_pe)
            e = e + self.rrwp_edge(edge_pe)

        if cfg.virtual_node:
            g = self.vn(x, e, edge_index, rev, batch)
            x, e, edge_index, batch = g.V, g.E, g.edge_index, g.batch
            num_nodes = x.shape[0]
        else:
            num_nodes = n_atoms

        # Activation checkpointing (TRAINING-ONLY, cfg.grad_checkpoint):
        # trades ~1.5x compute for O(L) -> O(1) layer activations. BatchNorm
        # running stats update on BOTH the initial forward and the recompute
        # in backward (known checkpoint+BN caveat: effective momentum ~2x
        # during training, harmless — eval mode never recomputes).
        use_ckpt = (cfg.grad_checkpoint and self.training
                    and torch.is_grad_enabled())
        for layer in self.layers:
            if use_ckpt:
                x, e = _act_ckpt(layer, x, edge_index, e, use_reentrant=False)
            else:
                x, e = layer(x, edge_index, e)
        return x[:n_atoms], edge_index, batch, num_nodes

    def forward(self, bmg) -> Tensor:
        """Encoder contract: (bmg) -> node features [N, d_h] (post all L
        layers, pre-pooling; virtual nodes excluded — same row space as the
        D-MPNN's node states)."""
        x, _, _, _ = self.encode(bmg)
        return x

    def pool(self, x: Tensor, batch: Tensor) -> Tensor:
        """MH attention pooling over each graph's node feats [N, d_h]
        (+ batch [N] graph ids) -> [G, d_h]. G = batch.max()+1."""
        n_graphs = int(batch.max().item()) + 1 if x.shape[0] else 0
        return self.pooler(x, batch, n_graphs)

    def forward_graph(self, bmg) -> tuple[Tensor, Tensor]:
        """(node feats [N, d_h], attention-pooled graph feat [G, d_h]).
        Pooling is over ATOM nodes with bmg.batch (drop-in for
        atomjepa2d's pool_mean(s_ctx, ctx.batch, G))."""
        x, _, _, _ = self.encode(bmg)
        return x, self.pool(x, bmg.batch)
