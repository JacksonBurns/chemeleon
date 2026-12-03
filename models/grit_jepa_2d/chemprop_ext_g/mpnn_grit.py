# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRITMPNN — the GRIT-JEPA 2D encoder as a chemprop ``MessagePassing`` module.

Port of ``atomjepa2d/chemprop_ext/mpnn_jepa.py`` (JEPAMP, phase C): the
pretraining checkpoints ``encoder_step<N>.pt`` are the BARE ``GRITEncoder``
state_dict (no submodule prefix — models/grit_jepa_2d/gritjepa2d/train.py::
save_encoder), so the identity trick is the same: GRITMPNN *inherits*
GRITEncoder (composition would add an ``encoder.`` prefix and break strict
loading) and layers the chemprop interface on top:

* ``forward(bmg, V_d=None) -> [N, d_h]`` atom-node features (V_d accepted for
  the MPNN call contract, unused — GRIT has no vertex-descriptor concat)
* ``output_dim`` property (== d_h) for MPNN's agg/predictor wiring
* ``hparams`` dict with ``cls`` (MPNN stores ``message_passing.hparams``;
  ``HasHParams`` protocol)
* registration in a local ``ClassRegistry`` under alias ``"grit"``
  (chemprop 2.3.1 ships no MessagePassingRegistry — same API-gap note as
  phase C; the PR moves it upstream).

Constructor defaults are the approved GRIT spec (GRITConfig: d_v=52, d_e=2,
d_h=720, depth=10 layers, heads=10, RRWP 20, virtual node) so
``GRITMPNN().load_state_dict(torch.load("encoder_step100000.pt"),
strict=True)`` works with zero adapter shim — the P5 gate.

Dropout knobs (dropout/attn_dropout/gate_dropout) are STATELESS (nn.Dropout
has no buffers): changing them at fine-tune time keeps state_dict identity.
BatchNorm running stats ARE in the checkpoint and load with it.
"""
from __future__ import annotations

from dataclasses import fields as _dc_fields

from torch import Tensor, nn

from chemprop.data import BatchMolGraph
from chemprop.nn import MessagePassing
from chemprop.utils.registry import ClassRegistry

from gritjepa2d.config import GRITConfig
from gritjepa2d.grit import GRITEncoder

#: local registry mirroring the upstream PR API (phase-C note in __init__)
MessagePassingRegistryG = ClassRegistry[MessagePassing]()

#: chemprop-facing aliases for GRITConfig knobs exposed in the ctor
_DEPTH_TO = "layers"          # chemprop "depth" == GRITConfig.layers

_GRIT_CFG_FIELDS = {f.name for f in _dc_fields(GRITConfig)}

# RIGR featurizer dims (same data contract as the D-MPNN arm) + spec width.
RIGR_D_V = 52
RIGR_D_E = 2
GRITMPNN_DEFAULTS = dict(d_v=RIGR_D_V, d_e=RIGR_D_E, d_h=720, depth=10,
                         heads=10)


@MessagePassingRegistryG.register("grit")
class GRITMPNN(GRITEncoder, MessagePassing):
    """GRIT transformer with the chemprop MessagePassing contract.

    ``GRITMPNN(**overrides)`` builds a ``GRITEncoder`` whose state_dict is
    IDENTICAL to the pretraining export, so::

        mp = GRITMPNN(dropout=0.1)
        mp.load_state_dict(torch.load(ckpt, weights_only=True), strict=True)

    loads any ``encoder_step<N>.pt`` with no key remapping.
    """

    def __init__(self, d_v: int = RIGR_D_V, d_e: int = RIGR_D_E,
                 d_h: int = 720, depth: int = 10, heads: int = 10,
                 dropout: float | None = None, attn_dropout: float | None = None,
                 gate_dropout: float | None = None,
                 **cfg_overrides):
        """Parameters
        ----------
        d_v, d_e, d_h, depth (=GRIT layers), heads
            the spec knobs (defaults = the P3 pretraining config).
        dropout, attn_dropout, gate_dropout
            fine-tune-time regularisation (H.1.4 dropout 0.1 -> pass
            ``dropout=0.1, attn_dropout=0.1``; pretraining cfg is already
            0.1/0.1/0.05, ``None`` inherits the config default).
        **cfg_overrides
            any remaining GRITConfig field name (rrwp, rw_len,
            virtual_node, ffn_mult, ...) forwarded verbatim.
        """
        cfg_kwargs = dict(GRITConfig_kwargs_from(d_v=d_v, d_e=d_e, d_h=d_h,
                                                 depth=depth, heads=heads,
                                                 dropout=dropout,
                                                 attn_dropout=attn_dropout,
                                                 gate_dropout=gate_dropout,
                                                 **cfg_overrides))
        super().__init__(cfg=GRITConfig(**cfg_kwargs))  # GRITEncoder.__init__
        # chemprop _MessagePassingBase attributes MPNN touches
        # (models/model.py:165 on_train_start -> V_d_transform.train()). Both
        # are stateless Identity (GRIT ignores V_d and pre-pass graph
        # transforms) — zero effect on the state_dict identity.
        self.V_d_transform = nn.Identity()
        self.graph_transform = nn.Identity()
        # HasHParams protocol: MPNN stores this dict (nested) on the model.
        self.hparams = {"cls": self.__class__,
                        "d_v": d_v, "d_e": d_e, "d_h": d_h, "depth": depth,
                        "heads": heads,
                        "V_d_transform": self.V_d_transform,
                        "graph_transform": self.graph_transform}

    # ---- chemprop MessagePassing contract ---------------------------------
    @property
    def output_dim(self) -> int:
        return self.cfg.d_h

    def forward(self, bmg: BatchMolGraph, V_d: Tensor | None = None) -> Tensor:
        """Encode atom nodes -> ``[N, d_h]``. ``V_d`` (extra vertex
        descriptors) is accepted for call-signature compatibility and
        ignored — the GRIT arm never uses chemprop's vertex-descriptor path."""
        if V_d is not None:
            raise NotImplementedError(
                "GRITMPNN does not support V_d vertex descriptors "
                "(pretraining contract is bmg-only)")
        return super().forward(bmg)

    def forward_graph(self, bmg: BatchMolGraph, V_d: Tensor | None = None
                      ) -> tuple[Tensor, Tensor]:
        """(node feats, attention-pooled graph feats) — GRIT's native MH
        pooling path (the chemprop MPNN arm uses MeanAggregation on
        ``forward``; MVC/P6 may prefer this)."""
        return super().forward_graph(bmg)


def GRITConfig_kwargs_from(d_v: int, d_e: int, d_h: int, depth: int,
                           heads: int, dropout, attn_dropout, gate_dropout,
                           **extra) -> dict:
    """chemprop-facing ctor kwargs -> GRITConfig fields."""
    kw = {"d_v": d_v, "d_e": d_e, "d_h": d_h, "layers": depth, "heads": heads}
    for name, val in (("dropout", dropout), ("attn_dropout", attn_dropout),
                      ("gate_dropout", gate_dropout)):
        if val is not None:
            kw[name] = val
    for name, val in extra.items():
        if name not in _GRIT_CFG_FIELDS:
            raise TypeError(f"GRITMPNN: {name!r} is not a GRITConfig field")
        kw[name] = val
    return kw


def load_encoder_g(state_dict: dict, **overrides) -> GRITMPNN:
    """Strict-load a pretraining ``encoder_step<N>.pt`` state_dict.

    Mirrors phase-C ``load_encoder``: construct at the spec defaults (+
    fine-tune overrides like ``dropout=0.1``), load ``strict=True``.
    """
    mp = GRITMPNN(**{**GRITMPNN_DEFAULTS, **overrides})
    mp.load_state_dict(state_dict, strict=True)
    return mp


__all__ = ["GRITMPNN", "MessagePassingRegistryG", "load_encoder_g",
           "GRITMPNN_DEFAULTS", "RIGR_D_V", "RIGR_D_E",
           "GRITConfig_kwargs_from"]
