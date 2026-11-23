# Copyright (c) 2026 Jackson Burns. MIT license.
"""Model-EMA (weight averaging) for the Atom-JEPA 2D fine-tune recipe.

Paper H.1.4: "Weight EMA decay .99", "We select EMA weights by the lowest
validation [metric]". chemprop 2.3.1's ``MPNN`` and the Lightning ``Trainer``
have NO built-in EMA support (no trainer arg, no callback — API gap; the
final chemprop PR could add ``ModelEMA`` as a first-class callback), so this
callback lives in the model directory.

Semantics: shadow weights ``s <- d*s + (1-d)*w`` after every training batch;
validation and prediction run with the shadow weights applied (raw weights
saved + restored around validation so training continues unbiased); shadow
state is saved in Lightning checkpoints via ``state_dict``/``load_state_dict``.
"""
from __future__ import annotations

import torch
from lightning.pytorch import Callback
from torch import Tensor

__all__ = ["ModelEMA"]


class ModelEMA(Callback):
    def __init__(self, decay: float = 0.99):
        super().__init__()
        self.decay = decay
        self._shadow: dict[str, Tensor] = {}
        self._backup: dict[str, Tensor] = {}
        self._initialized = False

    # ---- init / update --------------------------------------------------
    @torch.no_grad()
    def on_fit_start(self, trainer, pl_module):
        if not self._initialized:
            device = next(pl_module.parameters()).device
            self._shadow = {
                k: v.detach().to(device).clone()
                for k, v in pl_module.named_parameters()
                if v.requires_grad
            }
            self._initialized = True

    @torch.no_grad()
    def on_train_batch_end(self, trainer, pl_module, *args):
        if not self._initialized:  # resumed from checkpoint before fit_start
            self.on_fit_start(trainer, pl_module)
        d = self.decay
        for k, v in pl_module.named_parameters():
            if not v.requires_grad:
                continue
            s = self._shadow[k].to(v.device)
            s.mul_(d).add_(v.detach().to(s.dtype), alpha=1.0 - d)
            self._shadow[k] = s

    # ---- validation / prediction use EMA weights ------------------------
    @torch.no_grad()
    def _apply_ema(self, pl_module):
        self._backup = {k: p.detach().clone() for k, p in pl_module.named_parameters()}
        pl_module.load_state_dict({k: v for k, v in self._shadow.items()}, strict=False)

    @torch.no_grad()
    def _restore(self, pl_module):
        if self._backup:
            pl_module.load_state_dict(self._backup, strict=False)
            self._backup = {}

    def on_validation_start(self, trainer, pl_module):
        self._apply_ema(pl_module)

    def on_validation_end(self, trainer, pl_module):
        self._restore(pl_module)

    def on_predict_start(self, trainer, pl_module):
        self._apply_ema(pl_module)

    def on_test_start(self, trainer, pl_module):
        self._apply_ema(pl_module)

    # ---- checkpoint round-trip ------------------------------------------
    def state_dict(self):
        return {"decay": self.decay, "ema_model": self._shadow,
                "initialized": self._initialized}

    def load_state_dict(self, state):
        self.decay = state.get("decay", self.decay)
        self._shadow = {k: v.detach().float().cpu().clone()
                        for k, v in (state.get("ema_model") or {}).items()}
        self._initialized = bool(state.get("initialized", True))
