# Copyright (c) 2026 Jackson Burns. MIT license.
"""Chemprop-side modules for Atom-JEPA 2D fine-tuning (phase C).

PR shape (final chemprop PR lands these upstream):
- ``mpnn_jepa.JEPAMP`` -> ``chemprop/nn/message_passing/jepa.py``, registered
  in ``MessagePassingRegistry`` (which does NOT exist in chemprop 2.3.1 —
  see STATUS.md phase C "chemprop 2.3.1 API gaps"; here we keep a local
  registry with the identical ``register()``/dict API from
  ``chemprop.utils.registry.ClassRegistry`` so the PR is a pure move).
- ``losses.HuberLoss`` -> ``chemprop/nn/metrics.py`` (2.3.1 has no Huber in
  ``LossFunctionRegistry``; paper H.1.4 reg objective is Huber).

Everything else in this package is phase-C-only glue and stays in the model
directory.
"""
from atomjepa_2d.chemprop_ext.mpnn_jepa import (  # noqa: F401
    JEPAMP,
    MessagePassingRegistry,
)
from atomjepa_2d.chemprop_ext.losses import HuberLoss  # noqa: F401

__all__ = ["JEPAMP", "MessagePassingRegistry", "HuberLoss"]
