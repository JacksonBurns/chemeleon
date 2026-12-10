#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""DEMO 2 (fine-tune): reproduce the campaign's H.1.4 recipe on ANY
benchmark with the champion encoder. Frozen recipe, 3 phases:

  1) 10 epochs encoder-FROZEN, head only (lr 5e-4 = 10x encoder)
  2) full unfreeze, end-to-end, encoder lr 5e-5, AdamW, cosine +
     10-ep linear warmup, grad-clip 10, EMA 0.99
  3) stop: max 50 ep, patience 10, 10% val carve

Uses the repo's finetune_model.py (JEPAMP + EncoderFreezeCallback) —
the same code that produced every number in the final table.

    python demo_finetune.py <encoder_ckpt.pt> <data.csv> <target_col>

CPU-runnable smoke: --epochs 2 on a small CSV finishes in minutes.
See models/atomjepa_2d/BIO_G_RUNBOOK.md-style docs for the full grid.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chemprop_ext.finetune_model import (  # noqa: E402
    FINETUNE_RECIPE, build_finetune_model)
from chemprop_ext.mpnn_jepa import load_encoder  # noqa: E402

import lightning as L  # noqa: E402
import torch  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt")
    ap.add_argument("csv")
    ap.add_argument("target")
    ap.add_argument("--epochs", type=int, default=None,
                    help="cap total epochs (smoke: 2); default = recipe")
    ap.add_argument("--task", choices=["cls", "reg"], default="reg")
    a = ap.parse_args()

    enc = load_encoder(torch.load(a.ckpt, map_location="cpu",
                                  weights_only=False))
    model = build_finetune_model(
        encoder=enc, n_targets=len(a.target.split(",")),
        task_type=a.task, **FINETUNE_RECIPE)
    # Dataset/datamodule wiring: RIGR featurizer via chemprop_ext.datamodule
    dm = build_datamodule(a.csv, a.target.split(","), seed=42)
    trainer = L.Trainer(max_epochs=a.epochs or FINETUNE_RECIPE["max_epochs"],
                        callbacks=[EncoderFreezeCallback(
                            FINETUNE_RECIPE["freeze_epochs"])],
                        accelerator="auto", enable_checkpointing=False,
                        logger=False)
    trainer.fit(model, datamodule=dm)
    print("fine-tune demo complete — extend with your test split")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
