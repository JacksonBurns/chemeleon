# Copyright (c) 2026 Jackson Burns. MIT license.
"""LoRA on the Atom-JEPA-2D D-MPNN encoder (``atomjepa2d_mtc`` arm).

The ``mtc`` arm adapts the pretrained encoder with **rank-8 LoRA on the three
message-passing matrices** of ``JEPAMP`` (chemprop 2.3.1
``BondMessagePassing``, RIGR shape ``d_v=52, d_e=2, d_h=2048, depth=6,
bias=False``) instead of full fine-tuning:

======================  ==================  ==========================
matrix                  shape (out x in)    adapters
======================  ==================  ==========================
``W_i`` (init message)  2048 x 54           one (input dim d_v + d_e)
``W_h`` (update)        2048 x 2048         ONE, shared by all 5 MP steps
``W_o`` (finalize)      2048 x 2100         one (input dim d_v + d_h)
======================  ==================  ==========================

``W_h`` is the weight the D-MPNN reuses at every message-passing iteration
(``_MessagePassingBase.update`` calls ``self.W_h``), so a single adapter on it
is applied at every step by construction — the "shared adapter across the MP
steps" of the arm spec is the natural reading of the module, not an extra
mechanism. ``W_o`` carries the bias chemprop always gives it (``bias=False``
only strips the ``W_i``/``W_h`` biases); the bias is left trainable.

Adapter form (LoRA, Hu et al. 2021): ``y = W x + (alpha / r) B (A x)`` with

* ``A``: ``nn.Linear(in, r, bias=False)``, kaiming-uniform init,
* ``B``: ``nn.Linear(r, out, bias=False)``, **zero init**,

so ``dW == 0`` at initialisation and the wrapped encoder reproduces the
pretrained function exactly (verified in ``tests/test_lora.py``). Base weights
are frozen (``requires_grad=False``); only the adapters train, and adapters
are excluded from AdamW weight decay (``no_decay_params``/``decay_params``).

Two exits:

* ``merge()`` — fold ``(alpha/r) B A`` into the base weights and return a
  **plain** ``BondMessagePassing`` state dict (keys ``W_i.weight, W_h.weight,
  W_o.weight, W_o.bias``) that ``JEPAMP(d_v=52, d_e=2, d_h=2048, depth=6,
  bias=False).load_state_dict(sd, strict=True)`` accepts;
* ``forward`` — the adapters stay live, so the encoder trains end-to-end.
"""
from __future__ import annotations

import torch
from torch import Tensor, nn

from chemprop.data import BatchMolGraph

from atomjepa_2d.chemprop_ext.mpnn_jepa import JEPAMP, JEPAMP_DEFAULTS

__all__ = ["LORA_TARGETS", "LoRAJEPAMP", "lora_from_state_dict"]

#: the three message-passing matrices, by chemprop attribute name
LORA_TARGETS = ("W_i", "W_h", "W_o")


def _lora_linear(base: nn.Linear, rank: int, alpha: float) -> tuple[nn.Linear, nn.Linear]:
    """A (in -> r, kaiming) and B (r -> out, zero) for one ``nn.Linear``."""
    A = nn.Linear(base.in_features, rank, bias=False)
    B = nn.Linear(rank, base.out_features, bias=False)
    nn.init.kaiming_uniform_(A.weight, a=5 ** 0.5)   # nn.Linear's own init
    nn.init.zeros_(B.weight)
    return A, B


class LoRAJEPAMP(JEPAMP):
    """``JEPAMP`` + rank-``r`` low-rank sidecars on ``W_i`` / ``W_h`` / ``W_o``.

    Constructed as a ``JEPAMP`` subclass, so the module layout (and therefore
    the pretraining checkpoint's keys) is untouched: ``load_state_dict(sd,
    strict=True)`` loads the pretrained encoder, and ``base_state_dict()``
    gives the plain keys back.

    Parameters
    ----------
    r : int
        LoRA rank for every target matrix (arm spec: 8).
    alpha : float
        LoRA scaling; the effective factor on ``B @ A`` is ``alpha / r``
        (arm spec: 16 at r=8 -> 2.0).
    """

    def __init__(self, *args, r: int = 8, alpha: float = 16.0, **kwargs):
        super().__init__(*args, **kwargs)
        self.lora_r = int(r)
        self.lora_alpha = float(alpha)
        self.scale = self.lora_alpha / self.lora_r

        for name in LORA_TARGETS:
            A, B = _lora_linear(getattr(self, name), self.lora_r, self.lora_alpha)
            self.add_module(f"{name}_lora_A", A)
            self.add_module(f"{name}_lora_B", B)

        # the base matrices are frozen; adapters (and the W_o bias) train
        for name in LORA_TARGETS:
            getattr(self, name).weight.requires_grad_(False)
        if self.W_o.bias is not None:
            self.W_o.bias.requires_grad_(True)

    # ---------------------------------------------------------------- init ---
    def load_state_dict(self, state_dict, strict: bool = True):
        """``nn.Module.load_state_dict`` that also accepts a PLAIN encoder dict.

        The pretraining checkpoints carry only ``W_i/W_h/W_o`` — the adapter
        rows are absent — so missing ``*_lora_*`` keys are filled from this
        module's own (zero-B) initialisation and every other key is checked
        with the caller's ``strict`` flag. A full wrapper state dict (e.g. a
        Lightning checkpoint restore) passes through untouched.
        """
        sd = dict(state_dict)
        own = super().state_dict()
        for k, v in own.items():
            if "_lora_" in k and k not in sd:
                sd[k] = v.clone()
        return super().load_state_dict(sd, strict=strict)

    @classmethod
    def from_pretrained(cls, ckpt_path_or_state_dict, *, r: int = 8,
                        alpha: float = 16.0, dropout: float = 0.0,
                        **overrides) -> "LoRAJEPAMP":
        """Strict-load an ``encoder_step<N>.pt`` state dict into the wrapper.

        ``overrides`` merge into ``JEPAMP_DEFAULTS`` (d_v/d_e/d_h/depth/bias).
        """
        sd = ckpt_path_or_state_dict
        if not isinstance(sd, dict):
            sd = torch.load(sd, map_location="cpu", weights_only=True)
        mp = cls(**{**JEPAMP_DEFAULTS, "dropout": dropout, "r": r,
                    "alpha": alpha, **overrides})
        mp.load_state_dict(sd, strict=True)   # plain encoder keys only
        return mp

    # -------------------------------------------------------------- forward ---
    def _lora(self, x: Tensor, name: str) -> Tensor:
        return self.scale * getattr(self, f"{name}_lora_B")(
            getattr(self, f"{name}_lora_A")(x))

    def initialize(self, bmg: BatchMolGraph) -> Tensor:
        x = torch.cat([bmg.V[bmg.edge_index[0]], bmg.E], dim=1)
        return self.W_i(x) + self._lora(x, "W_i")

    def update(self, M_t: Tensor, H_0: Tensor) -> Tensor:
        H_t = self.W_h(M_t) + self._lora(M_t, "W_h")
        H_t = self.tau(H_0 + H_t)
        return self.dropout(H_t)

    def finalize(self, M: Tensor, V: Tensor, V_d: Tensor | None) -> Tensor:
        x = torch.cat((V, M), dim=1)
        H = self.W_o(x) + self._lora(x, "W_o")
        H = self.tau(H)
        H = self.dropout(H)
        if V_d is not None:                                    # unused: d_vd=None
            V_d = self.V_d_transform(V_d)
            H = self.dropout(self.W_d(torch.cat((H, V_d), dim=1)))
        return H

    def forward(self, bmg: BatchMolGraph, V_d: Tensor | None = None) -> Tensor:
        return super().forward(bmg, V_d)

    # -------------------------------------------------------------- exports ---
    def adapter_state_dict(self) -> dict:
        """Only the LoRA tensors (A/B weights), keyed ``<matrix>_lora_{A,B}.weight``."""
        return {k: v for k, v in self.state_dict().items() if "_lora_" in k}

    def base_state_dict(self) -> dict:
        """The plain encoder tensors, with the chemprop keys (no LoRA rows)."""
        return {k: v for k, v in self.state_dict().items()
                if "_lora_" not in k}

    def merge(self) -> dict:
        """Fold the adapters into the base weights -> plain encoder state dict.

        ``dW = (alpha / r) * B @ A``. The returned dict loads **strictly** into
        ``BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)``.
        """
        with torch.no_grad():
            out = {}
            for k, v in self.base_state_dict().items():
                out[k] = v.detach().cpu().clone()
            for name in LORA_TARGETS:
                A = getattr(self, f"{name}_lora_A").weight.detach().cpu()
                B = getattr(self, f"{name}_lora_B").weight.detach().cpu()
                out[f"{name}.weight"] = out[f"{name}.weight"] + self.scale * (B @ A)
        return out

    def merged_encoder(self, dropout: float | None = None) -> JEPAMP:
        """A plain ``JEPAMP`` holding the merged weights (strict round-trip)."""
        mp = JEPAMP(**{**JEPAMP_DEFAULTS,
                       "dropout": self.dropout.p if dropout is None else dropout})
        mp.load_state_dict(self.merge(), strict=True)
        return mp

    # ----------------------------------------------------------- optimizer ---
    def lora_parameters(self):
        for name in LORA_TARGETS:
            for prefix in (f"{name}_lora_A", f"{name}_lora_B"):
                yield from getattr(self, prefix).parameters()

    def decay_params(self) -> list[nn.Parameter]:
        """Trainable params weight decay SHOULD touch (the LoRA matrices)."""
        return [p for p in self.lora_parameters() if p.ndim > 1]

    def no_decay_params(self) -> list[nn.Parameter]:
        """Trainable params AdamW must NOT decay: the ``W_o`` bias."""
        ps = []
        if self.W_o.bias is not None and self.W_o.bias.requires_grad:
            ps.append(self.W_o.bias)
        return ps


def lora_from_state_dict(state_dict: dict, *, r: int = 8, alpha: float = 16.0,
                         dropout: float = 0.0, **overrides) -> LoRAJEPAMP:
    """Build a ``LoRAJEPAMP`` from a pretraining state dict (CPU)."""
    return LoRAJEPAMP.from_pretrained(state_dict, r=r, alpha=alpha,
                                      dropout=dropout, **overrides)
