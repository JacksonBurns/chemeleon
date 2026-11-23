# Copyright (c) 2026 Jackson Burns. MIT license.
"""``JEPAMPNN`` — chemprop ``MPNN`` wired for the Atom-JEPA paper H.1.4
fine-tuning recipe.

Recipe (reference/atom-jepa-2610.08400-fulltext.txt, Table 30 + H.1.1)
mapped onto chemprop 2.3.1:

====================  ====================================================
paper knob            implementation here
====================  ====================================================
AdamW                 ``configure_optimizers`` (2.3.1's MPNN hardcodes
                      Adam + NoamLike — we override; **API gap #2**: the
                      PR should make optimizer a Trainer/model arg)
encoder lr 5e-5       ``encoder_lr``; head lr = ``head_lr_mult`` x (10)
                      -> two param groups (message_passing+agg vs
                      predictor.ffn); tested in tests/test_finetune.py
cosine + warmup 10ep  LambdaLR, step interval: linear ramp from
                      ``init_lr`` (0.1x) over warmup steps, cosine decay
                      to ``final_lr`` (paper min lr 1e-7)
frozen-encoder 10ep   ``EncoderFreezeCallback`` (10 epochs encoder params
                      requires_grad=False, then unfreeze; **API gap #3**:
                      no encoder-freezing in 2.3.1)
grad clip 10          Trainer(gradient_clip_val=10)
dropout 0.1           JEPAMP(dropout=0.1) + FFN(dropout=0.1)
weight EMA 0.99       ``ema.ModelEMA`` callback (**API gap #4**: no EMA
                      support in chemprop 2.3.1's Trainer args)
reg loss huber        ``losses.HuberLoss`` registered in
                      LossFunctionRegistry (**API gap #5**: no huber in
                      2.3.1); cls loss bce (BCELoss, native)
label standardization ``UnscaleTransform.from_standard_scaler`` on the
                      train-fold scaler -> predictions come out in raw
                      units for ``benchmark.evaluate()``
max epochs 50, early  Trainer(max_epochs, patience 10, min_delta 0) on
stop val              val_loss
====================  ====================================================

Single-task (n_tasks=1) by construction: the CheMeleon benchmark lists are
all single-target; the paper's per-task MLP heads + multi-task tricks are
out of scope (one fit per benchmark).
"""
from __future__ import annotations

import math
from typing import Iterable

import torch
from lightning.pytorch import Callback
from torch import Tensor, nn, optim
from torch.optim.lr_scheduler import LambdaLR

from chemprop.models import MPNN
from chemprop.nn import Aggregation, ChempropMetric, MessagePassing, Predictor
from chemprop.nn.metrics import MetricRegistry

__all__ = ["JEPAMPNN", "EncoderFreezeCallback"]


class JEPAMPNN(MPNN):
    """MPNN with the H.1.4 optimizer stack: AdamW, two lr groups
    (encoder / head x10), cosine + linear warmup (step-level)."""

    def __init__(
        self,
        message_passing: MessagePassing,
        agg: Aggregation,
        predictor: Predictor,
        metrics: Iterable[ChempropMetric] | None = None,
        *,
        encoder_lr: float = 5e-5,
        head_lr_mult: float = 10.0,
        weight_decay: float = 0.0,
        warmup_epochs: int = 10,
        final_lr: float = 1e-7,
        init_lr: float | None = None,   # warmup floor; default 0.1x encoder_lr
        **kwargs,
    ):
        # MPNN.save_hyperparameters stores max_lr/init_lr/final_lr; on
        # load_from_checkpoint those flow back through **kwargs -> drop the
        # colliding aliases (our canonical names win).
        for alias in ("max_lr",):
            kwargs.pop(alias, None)
        super().__init__(message_passing, agg, predictor, metrics=metrics,
                         warmup_epochs=warmup_epochs, init_lr=init_lr or 5e-6,
                         max_lr=encoder_lr, final_lr=final_lr, **kwargs)
        self.encoder_lr = encoder_lr
        self.head_lr_mult = head_lr_mult
        self.weight_decay = weight_decay
        self.init_lr = init_lr or 0.1 * encoder_lr

    def configure_optimizers(self):
        head_params, enc_params = [], []
        for name, p in self.named_parameters():
            if not p.requires_grad:
                continue
            (head_params if name.startswith("predictor") else enc_params).append(p)
        param_groups = [
            {"params": enc_params, "lr": self.encoder_lr},
            {"params": head_params, "lr": self.encoder_lr * self.head_lr_mult},
        ]
        opt = optim.AdamW(param_groups, lr=self.encoder_lr,
                          weight_decay=self.weight_decay)

        if self.trainer.train_dataloader is None:
            self.trainer.estimated_stepping_batches
        steps_per_epoch = max(1, self.trainer.num_training_batches)
        warmup_steps = self.warmup_epochs * steps_per_epoch
        max_epochs = self.trainer.max_epochs if self.trainer.max_epochs > 0 else 50
        total_steps = max(warmup_steps + 1, max_epochs * steps_per_epoch)
        floor = self.final_lr / self.encoder_lr

        def lr_lambda(step: int) -> float:
            if step < warmup_steps:                       # linear warmup
                frac = (step + 1) / max(1, warmup_steps)
                init_ratio = self.init_lr / self.encoder_lr
                return init_ratio + (1.0 - init_ratio) * frac
            prog = (step - warmup_steps) / max(1, total_steps - warmup_steps)
            prog = min(1.0, prog)
            return floor + (1.0 - floor) * 0.5 * (1.0 + math.cos(math.pi * prog))

        sched = LambdaLR(opt, lr_lambda)
        return {"optimizer": opt,
                "lr_scheduler": {"scheduler": sched, "interval": "step"}}


class EncoderFreezeCallback(Callback):
    """Paper schedule: train the head with the pretrained encoder FROZEN for
    ``frozen_epochs`` epochs (0 disables), then unfreeze end-to-end.

    Implementation: the encoder parameters STAY in the optimizer (Lightning
    builds ``configure_optimizers`` once, so toggling ``requires_grad``
    mid-fit would leave the encoder untrained after unfreeze — and toggling
    before construction drops it from the groups entirely). Instead,
    ``on_before_optimizer_step`` zeroes every encoder grad while frozen:
    AdamW with zero grads and ``weight_decay=0`` (the H.1.4 setting — the
    paper's L2-SP is out of scope, see STATUS) is a no-op update, and the
    same optimizer trains the encoder normally from epoch ``frozen_epochs``
    on.
    """

    def __init__(self, frozen_epochs: int = 10):
        super().__init__()
        self.frozen_epochs = frozen_epochs

    def on_before_optimizer_step(self, trainer, pl_module, optimizer):
        if trainer.current_epoch < self.frozen_epochs:
            for p in pl_module.message_passing.parameters():
                p.grad = None
