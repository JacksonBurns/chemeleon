# Copyright (c) 2026 Jackson Burns. MIT license.
"""JEPAMP — the Atom-JEPA 2D encoder as a chemprop ``MessagePassing`` module.

PR-shaped module: mirrors chemprop 2.3.1's ``BondMessagePassing`` exactly
(subclass, no behaviour change) so pretraining (``atomjepa2d.model.JEPA2D``)
and fine-tuning construct the identical class and the pretraining
checkpoints (``output/pretrain_joint/encoder_step<N>.pt`` — pure
``BondMessagePassing`` state_dicts: W_i/W_h/W_o keys) load **strictly** with
zero adapter shim.

Chemprop 2.3.1 does not ship a ``MessagePassingRegistry`` (unlike
``AggregationRegistry``/``LossFunctionRegistry``/``MetricRegistry``/
``PredictorRegistry`` in ``chemprop.nn``), so registration lives here using
the same public ``ClassRegistry.register()`` pattern; the final chemprop PR
adds the registry to ``chemprop/nn/message_passing/proto.py`` and this
decorator becomes ``@MessagePassingRegistry.register("jepa")`` upstream.

Architecture (DESIGN.md, Jackson 2026-11-22): RIGR featurizer dims
``d_v=52, d_e=2``; ``d_h=2048``; ``depth=6``; ``bias=False`` (chemprop D-MPNN
style: W_i/W_h bias-free; W_o keeps its default bias — matches the
``W_o.bias`` key present in the pretraining checkpoints).
"""
from __future__ import annotations

from torch import Tensor

from chemprop.data import BatchMolGraph
from chemprop.nn import BondMessagePassing
from chemprop.utils.registry import ClassRegistry

#: local registry mirroring the upstream PR API (see module docstring)
MessagePassingRegistry = ClassRegistry[BondMessagePassing]()

# chemprop 2.3.1 defaults for BondMessagePassing: 72/14/300/3 (simple
# featurizer). Atom-JEPA 2D uses RIGR (52/2) at CheMeleon capacity.
RIGR_D_V = 52
RIGR_D_E = 2
# v2 (Dec 11): width knob shared with atomjepa2d.model (ATOMJEPA_D_H) so
# pretrain encoder ckpts strict-load in fine-tune, eval, and MVC at the
# same width (768 = Monroe embedding size for AtomJEPA-2D-Bio-v2).
import os as _os
JEPAMP_DEFAULTS = dict(d_v=RIGR_D_V, d_e=RIGR_D_E,
                       d_h=int(_os.environ.get("ATOMJEPA_D_H", "2048")),
                       depth=6, bias=False)


@MessagePassingRegistry.register("jepa")
class JEPAMP(BondMessagePassing):
    """D-MPNN with the Atom-JEPA 2D pretraining shape as constructor defaults.

    State-dict identity with the pretraining encoder:
    ``JEPAMP().load_state_dict(torch.load("encoder_step<N>.pt"), strict=True)``
    """

    def __init__(self, d_v: int = RIGR_D_V, d_e: int = RIGR_D_E,
                 d_h: int = JEPAMP_DEFAULTS["d_h"], bias: bool = False,
                 depth: int = 6, **kwargs):
        super().__init__(d_v=d_v, d_e=d_e, d_h=d_h, bias=bias, depth=depth,
                         **kwargs)

    def forward(self, bmg: BatchMolGraph, V_d: Tensor | None = None) -> Tensor:
        return super().forward(bmg, V_d)


def load_encoder(state_dict: dict, **overrides) -> JEPAMP:
    """Strict-load a pretraining ``encoder_step<N>.pt`` state_dict into JEPAMP.

    Parameters
    ----------
    state_dict : dict
        raw value of ``torch.load(ckpt)`` (a plain ``BondMessagePassing``
        state dict: ``W_i.weight, W_h.weight, W_o.weight, W_o.bias``).
    overrides : kwargs
        forwarded to ``JEPAMP`` (e.g. ``dropout=0.1`` at fine-tune time).
    """
    mp = JEPAMP(**{**JEPAMP_DEFAULTS, **overrides})
    mp.load_state_dict(state_dict, strict=True)
    return mp


__all__ = ["JEPAMP", "MessagePassingRegistry", "load_encoder",
           "RIGR_D_V", "RIGR_D_E", "JEPAMP_DEFAULTS"]
