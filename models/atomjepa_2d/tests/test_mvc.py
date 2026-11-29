# Copyright (c) 2026 Jackson Burns. MIT license.
"""Tests for the MVC fit driver (Atom-JEPA-2D arm).

CPU-only: batch-level parity of the cached RIGR featurizer against the live
CuikmolmakerDataset path, masked-loss math, and fold-split construction
against the published fold files.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

MODELS_DIR = Path(__file__).resolve().parent.parent    # models/atomjepa_2d
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(MODELS_DIR / "scripts"))

STUDY = Path.home() / "src" / "model-validation-central" / "studies" / "atomjepa2d"


def test_cached_featurizer_batch_parity():
    """Cached graphs == the live per-batch featurizer, tensor-for-tensor."""
    from chemprop.data import (CuikmolmakerDataset, LazyMoleculeDatapoint,
                               build_dataloader)
    from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer
    from mvc_cached_featurizer import CachedRIGRDataset, featurize_once

    md = pd.read_csv(STUDY / "data" / "biogen" / "master.csv")
    sub = md[md["ds"] == "test"].head(137)
    smis = [str(s) for s in sub["SMILES"]]
    y = sub[["LOG_SOL", "LOG_RPPB"]].to_numpy(dtype=float)

    feat = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")
    live = CuikmolmakerDataset([LazyMoleculeDatapoint(s, y=y[i])
                                for i, s in enumerate(smis)], feat)
    cached = CachedRIGRDataset(featurize_once(smis, feat), y)
    dl_l = list(build_dataloader(live, batch_size=64, num_workers=0,
                                 shuffle=False, seed=1))
    dl_c = list(build_dataloader(cached, batch_size=64, num_workers=0,
                                 shuffle=False, seed=1))
    assert len(dl_l) == len(dl_c)
    for a, b in zip(dl_l, dl_c):
        bmgA, _, _, YA, *_ = a
        bmgB, _, _, YB, *_ = b
        assert torch.allclose(bmgA.V, bmgB.V)
        assert torch.allclose(bmgA.E, bmgB.E)
        assert torch.equal(bmgA.edge_index, bmgB.edge_index)
        assert torch.equal(bmgA.rev_edge_index, bmgB.rev_edge_index)
        assert torch.equal(bmgA.batch, bmgB.batch)
        assert torch.allclose(YA, YB, equal_nan=True)


def test_masked_loss_zeroes_unmeasured():
    from mvc_masked_loss import MaskedHuberKendallLoss
    loss = MaskedHuberKendallLoss(n_tasks=3)
    preds = torch.randn(8, 3, requires_grad=True)
    targets = torch.randn(8, 3)
    mask = torch.zeros(8, 3, dtype=torch.bool)
    mask[0, 0] = mask[3, 2] = True
    L = loss(preds, torch.where(mask, targets, torch.zeros_like(targets)),
             mask, torch.ones(8, 1), None, None)
    assert torch.isfinite(L)
    p2 = preds.detach().clone()
    p2[~mask] = 1e6
    L2 = loss(p2, torch.where(mask, targets, torch.zeros_like(targets)),
              mask, torch.ones(8, 1), None, None)
    assert torch.allclose(L.detach(), L2)


def test_split_construction_counts():
    """load_split reproduces the published family fold counts
    (4435/831/2281 for expansion physchem_binding r0 f0), and the st split
    is endpoint-restricted (only molecules with that endpoint's label)."""
    from mvc_finetune import load_split
    tr, va, te, tg = load_split(STUDY, "expansion", "mt",
                                "physchem_binding", 0, 0)
    assert tg == ["LogD", "LogS", "LOG_MPPB", "LOG_MBPB", "LOG_MGMB"]
    assert (len(tr), len(va), len(te)) == (4435, 831, 2281)
    tr, va, te, tg = load_split(STUDY, "expansion", "st", "LogD", 0, 0)
    assert tg == ["LogD"]
    md = pd.read_csv(STUDY / "data" / "expansion" / "master.csv")
    tr_logd = md[(md["ds"] == "train") & md["LogD"].notna()]
    assert len(tr) + len(va) == len(tr_logd)
    n_test = int((md["ds"] == "test").to_numpy()[md["LogD"].notna().to_numpy()].sum())
    assert len(te) == n_test


def test_fold_seeds():
    from mvc_finetune import fold_seed
    assert fold_seed(0, 0) == 0xF00D
    assert fold_seed(4, 4) == 0xF00D + 404
    assert len({fold_seed(r, f) for r in range(5) for f in range(5)}) == 25
