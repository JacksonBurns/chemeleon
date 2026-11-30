# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT-JEPA-2D configuration.

Approved architecture spec (Jackson 2026-11-30, Monroe paper): d_h 720,
10 layers, 10 heads (d_head 72), FFN 720->1440->720, RRWP ksteps 20,
virtual node, multi-head attention pooling. Mirrors the OpenGT GRIT yacs
knobs (configs/GRIT/ogbg-molpcba-GRIT.yaml) with the spec's overrides.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GRITConfig:
    # ---- core widths ------------------------------------------------------ #
    d_h: int = 720            # node & edge hidden dim (cfg.gt.dim_hidden)
    layers: int = 10          # number of GritTransformerLayer blocks
    heads: int = 10           # attention heads (d_head = d_h // heads = 72)
    ffn_mult: int = 2         # FFN inner = d_h * ffn_mult (720 -> 1440 -> 720)

    # ---- attention (cfg.gt.attn) ------------------------------------------ #
    clamp: float = 5.0        # attn score clamp (+-5), reference default
    edge_enhance: bool = True
    full_attn: bool = False   # sparse edge-restricted attention O(|E|)
    norm_e: bool = True       # BN on the edge stream
    o_e: bool = True          # edge-output projection O_e
    use_bias: bool = False    # K/V bias in the attention (attn.use_bias)
    deg_scaler: bool = True   # learnable node-degree scaling
    act: str = "relu"         # FFN activation (gnn.act)
    attn_act: str = "relu"    # attention score activation (attn.act)

    # ---- regularisation ---------------------------------------------------- #
    # 0.1/0.1 is OUR choice (self-supervised pretraining convention), NOT the
    # paper's mol config 0.5/0.5 (which is tuned for supervised finetuning of
    # tiny d=48 models). Documented in DESIGN.md; stays configurable.
    dropout: float = 0.1
    attn_dropout: float = 0.1
    gate_dropout: float = 0.05   # attention-pooling gate dropout (spec)
    bn_momentum: float = 0.1     # cfg.bn_momentum; BatchNorm1d eps=1e-5
    batch_norm: bool = True
    layer_norm: bool = False

    # ---- positional encoding / global connectivity ------------------------- #
    rrwp: bool = True
    rw_len: int = 20             # posenc_RRWP.ksteps (Monroe R = 20)
    virtual_node: bool = True    # 1 virtual node per molecule

    # ---- memory ------------------------------------------------------------- #
    # Activation checkpointing of the transformer layers (TRAINING mode only;
    # eval/EMA-target path never recomputes). OFF = the exact P0 spec; enable
    # only when bs 256 does not fit VRAM (documented deviation if used).
    grad_checkpoint: bool = False

    # ---- data contract (chemprop RIGR featurizer) --------------------------- #
    d_v: int = 52                # atom feature width (RIGR)
    d_e: int = 2                 # bond feature width

    # ---- JEPA objective (P1: GRITJEPA) ------------------------------------- #
    # Approved spec (Jackson 2026-11-30). Predictor = shallow GRIT stack.
    d_p: int = 384               # predictor hidden width
    pred_layers: int = 3         # predictor GRIT blocks
    pred_heads: int = 8          # 384/8 = 48 (10 heads -> 38.4, non-integer)
    pred_dropout: float = 0.0    # predictor dropout (reference D-MPNN pred: 0)
    pred_attn_dropout: float = 0.0
    rpe_emb: int = 128           # RPE embedding width (atomjepa2d RPE_EMB)
    tau_start: float = 0.995     # EMA tau, linear 0.995 -> 1.0
    tau_end: float = 1.0
    lambda_atom: float = 1.0
    lambda_sub: float = 1.0
