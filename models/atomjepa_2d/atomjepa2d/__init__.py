# Copyright (c) 2026 Jackson Burns. MIT license.
"""Atom-JEPA 2D — JEPA pretraining on 2D bond graphs (chemprop D-MPNN backbone)."""
from atomjepa2d.model import JEPA2D, EMA_TAU_START, EMA_TAU_END

__all__ = ["JEPA2D", "EMA_TAU_START", "EMA_TAU_END"]
