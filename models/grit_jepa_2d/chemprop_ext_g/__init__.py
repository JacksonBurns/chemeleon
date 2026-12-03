# Copyright (c) 2026 Jackson Burns. MIT license.
"""Chemprop-side modules for GRIT-JEPA-2D fine-tuning (P5 harness).

Port of ``models/atomjepa_2d/atomjepa2d/chemprop_ext/`` (phase C) with the
backbone swapped: ``mpnn_grit.GRITMPNN`` replaces ``mpnn_jepa.JEPAMP``.

Deliberately IMPORTS (does not copy) the backbone-agnostic phase-C modules
from the atomjepa_2d tree — same worktree, sibling model dir:

* ``atomjepa_2d.chemprop_ext.losses.HuberLoss``   (registered in chemprop's
  public LossFunctionRegistry at import; API gap: chemprop 2.3.1 has none)
* ``atomjepa_2d.chemprop_ext.ema.ModelEMA``        (API gap: no EMA in 2.3.1)
* ``atomjepa_2d.chemprop_ext.datamodule``          (RIGR CuikmolmakerDataset
  pipeline — featurizer-side only, backbone-agnostic)
* ``atomjepa_2d.chemprop_ext.finetune_model.(JEPAMPNN, EncoderFreezeCallback)``
  — the optimizer/param-group/freeze logic keys off the module NAMES
  (``predictor*`` vs ``message_passing``), not the D-MPNN class, so the
  GRIT encoder rides the identical LightningModule.

Only ``mpnn_grit`` is GRIT-specific (see module docstring).
"""
from __future__ import annotations  # noqa: F401

from chemprop_ext_g.mpnn_grit import (  # noqa: F401
    GRITMPNN,
    GRITMPNN_DEFAULTS,
    MessagePassingRegistryG,
    load_encoder_g,
)

__all__ = ["GRITMPNN", "GRITMPNN_DEFAULTS", "MessagePassingRegistryG",
           "load_encoder_g"]
