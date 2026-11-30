# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT-JEPA-2D — plain-torch GRIT graph-transformer backbone for the
Atom-JEPA-2D objective (P0: backbone + parity gates; objective lands in P3).

Runtime imports: torch + numpy only (plus chemprop for the data contract).
No torch_geometric / torch_scatter / torch_sparse / opt_einsum / networkx.
"""
from gritjepa2d.config import GRITConfig
from gritjepa2d.grit import (
    GRITEncoder,
    GritTransformerLayer,
    MultiHeadAttentionLayerGrit,
)
from gritjepa2d.pooling import AttentionPooling
from gritjepa2d.rrwp import compute_rrwp_batch
from gritjepa2d.model import GRITJEPA, GRITPredictor

__all__ = [
    "GRITConfig",
    "GRITEncoder",
    "GritTransformerLayer",
    "MultiHeadAttentionLayerGrit",
    "AttentionPooling",
    "compute_rrwp_batch",
    "GRITJEPA",
    "GRITPredictor",
]
