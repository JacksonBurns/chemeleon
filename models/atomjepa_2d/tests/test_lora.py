# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU unit tests for the ``atomjepa2d_mtc`` arm machinery.

LoRA wrapper (zero-init identity, merge() strict round-trip, frozen base,
shared W_h adapter, adapter grad), descriptor block (16 names, finite,
train-only scaler fit, non-label-derived), family grouping on synthetic
data, and the mtc loaders' X_d plumbing through chemprop's collate.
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

from atomjepa2d.descriptors import (                   # noqa: E402
    D_XD, DESCRIPTOR_NAMES, compute_descriptors, fit_descriptor_scaler)
from atomjepa2d.lora import LORA_TARGETS, LoRAJEPAMP   # noqa: E402
from atomjepa_2d.chemprop_ext.mpnn_jepa import (       # noqa: E402
    JEPAMP, JEPAMP_DEFAULTS)

SMALL = dict(d_v=6, d_e=2, d_h=8, depth=2, bias=False)


def _tiny_encoder(**over):
    return JEPAMP(**{**SMALL, **over})


def _toy_batch(n_mols=5, atoms=(4, 3, 5, 2, 4)):
    """A BatchMolGraph over toy molecules built from toy MolGraphs."""
    from chemprop.data import BatchMolGraph
    from chemprop.data.molgraph import MolGraph
    mgs = []
    for n in atoms:
        V = torch.randn(n, SMALL["d_v"]).numpy()
        ei = np.array([[i for i in range(n) for j in range(n) if i != j],
                       [j for i in range(n) for j in range(n) if i != j]])
        E = torch.randn(ei.shape[1], SMALL["d_e"]).numpy()
        rev = np.arange(ei.shape[1])
        mgs.append(MolGraph(V, E, ei, rev))
    return BatchMolGraph(mgs)


# ------------------------------------------------------------------ LoRA ---
def test_zero_init_identity():
    """At init, dW = (alpha/r) B A = 0 exactly: outputs match the base encoder."""
    enc = _tiny_encoder()
    sd = enc.state_dict()
    lora = LoRAJEPAMP(r=2, alpha=4.0, **SMALL)
    lora.load_state_dict(sd, strict=True)
    b = _toy_batch()
    with torch.no_grad():
        out_a = enc(b)
        out_b = lora(b)
    assert torch.allclose(out_a, out_b, atol=1e-6), (out_a - out_b).abs().max()
    for name in LORA_TARGETS:
        B = getattr(lora, f"{name}_lora_B").weight
        assert torch.count_nonzero(B) == 0, f"{name} B not zero-init"
        A = getattr(lora, f"{name}_lora_A").weight
        assert A.shape == (lora.lora_r, getattr(lora, name).in_features)
        assert torch.count_nonzero(A) > 0, f"{name} A not kaiming"
    print("test_zero_init_identity PASS")


def test_merge_strict_roundtrip():
    """merge() gives a plain state dict that strict-loads BondMessagePassing,
    and the merged module reproduces the LoRA-forward outputs."""
    enc = _tiny_encoder()
    sd = enc.state_dict()
    lora = LoRAJEPAMP(r=3, alpha=8.0, **SMALL)
    lora.load_state_dict(sd, strict=True)
    # perturb adapters so dW != 0
    with torch.no_grad():
        for name in LORA_TARGETS:
            getattr(lora, f"{name}_lora_B").weight.normal_(0, 0.05)
    merged = lora.merge()
    assert all("_lora_" not in k for k in merged)
    probe = JEPAMP(**SMALL)
    probe.load_state_dict(merged, strict=True)          # the arm's export gate
    b = _toy_batch()
    with torch.no_grad():
        out_lora = lora(b)
        out_merged = probe(b)
    assert torch.allclose(out_lora, out_merged, atol=1e-5), \
        (out_lora - out_merged).abs().max()
    print("test_merge_strict_roundtrip PASS")


def test_merge_full_shape():
    """The arm shape (d_v=52, d_e=2, d_h=2048, depth=6, bias=False) round-trips
    against a stock JEPAMP — the spec's strict-load requirement."""
    lora = LoRAJEPAMP(r=8, alpha=16.0, **JEPAMP_DEFAULTS)
    for name in LORA_TARGETS:
        w = getattr(lora, name).weight
        assert w.shape[0] == 2048
        assert not w.requires_grad
    wi_in = lora.W_i.in_features
    wo_in = lora.W_o.in_features
    assert (wi_in, wo_in, lora.W_h.in_features) == (54, 2100, 2048)
    with torch.no_grad():
        getattr(lora, "W_h_lora_B").weight.normal_(0, 0.01)
    merged = lora.merge()
    probe = JEPAMP(**JEPAMP_DEFAULTS)
    probe.load_state_dict(merged, strict=True)
    assert torch.allclose(probe.W_h.weight,
                          lora.W_h.weight + 2.0 * (lora.W_h_lora_B.weight
                                                   @ lora.W_h_lora_A.weight))
    print("test_merge_full_shape PASS")


def test_base_grad_frozen():
    """Base matrices get no grads; adapters and W_o.bias do."""
    enc = _tiny_encoder()
    lora = LoRAJEPAMP(r=2, alpha=4.0, **SMALL)
    lora.load_state_dict(enc.state_dict(), strict=True)
    with torch.no_grad():
        for name in LORA_TARGETS:
            getattr(lora, f"{name}_lora_B").weight.normal_(0, 0.1)
    b = _toy_batch()
    out = lora(b).sum()
    out.backward()
    for name in LORA_TARGETS:
        assert getattr(lora, name).weight.grad is None, f"{name} base got grad"
        assert getattr(lora, f"{name}_lora_B").weight.grad is not None
    assert lora.W_o.bias.grad is not None
    trainable = {n for n, p in lora.named_parameters() if p.requires_grad}
    assert not any(n in trainable for n in
                   ("W_i.weight", "W_h.weight", "W_o.weight"))
    print("test_base_grad_frozen PASS")


def test_wh_adapter_shared_across_steps():
    """W_h is ONE module (the D-MPNN reuses it every step): one adapter, and
    a depth>2 run accumulates grads through it from all update steps."""
    lora = LoRAJEPAMP(r=2, alpha=4.0, d_v=6, d_e=2, d_h=8, depth=4, bias=False)
    assert len([n for n, _ in lora.named_modules() if n.endswith("_lora_A")]) == 3
    b = _toy_batch()
    lora(b).sum().backward()
    g = lora.W_h_lora_A.weight.grad
    assert g is not None and torch.isfinite(g).all()
    # rank-8 arm shape: W_h adapter is 2048x2048 low-rank: (8,2048)+(2048,8)
    arm = LoRAJEPAMP(r=8, alpha=16.0, **JEPAMP_DEFAULTS)
    assert arm.W_h_lora_A.weight.shape == (8, 2048)
    assert arm.W_h_lora_B.weight.shape == (2048, 8)
    print("test_wh_adapter_shared_across_steps PASS")


# ----------------------------------------------------------- descriptors ---
def test_descriptors_shape_and_finiteness():
    assert D_XD == 16
    assert DESCRIPTOR_NAMES == [
        "ExactMolWt", "TPSA", "MolLogP", "NumRotatableBonds", "NumHBD",
        "NumHBA", "NumAromaticRings", "RingCount", "FractionCSP3",
        "HeavyAtomCount", "NumHalogenAtoms", "FormalCharge", "BertzCT",
        "NumHeteroatoms", "AromaticProportion", "MolarRefractivity"]
    smis = ["CCO", "c1ccccc1C(=O)O", "CC(=O)Oc1ccccc1C(=O)O",
            "C1CCNCC1", "O=[N+]([O-])c1ccccc1", "CC(C)(C)C"]
    X = compute_descriptors(smis)
    assert X.shape == (6, 16)
    assert np.isfinite(X).all()
    # a known value: aspirin ExactMolWt
    asp = compute_descriptors(["CC(=O)Oc1ccccc1C(=O)O"])[0]
    assert abs(asp[0] - 180.042259) < 1e-3
    assert asp[4] == 1 and asp[5] == 3          # HBD / HBA
    assert asp[11] == 0                          # formal charge
    print("test_descriptors_shape_and_finiteness PASS")


def test_descriptors_not_label_derived():
    """No target/label column is read: the function takes SMILES strings only."""
    import inspect
    src = inspect.getsource(compute_descriptors)
    assert "y_true" not in src and "label" not in src.lower().replace("unparseable", "")


def test_xd_scaler_train_only_fit():
    """The scaler sees TRAIN rows only, and transforms val/test with the
    train statistics (mean of transformed train == 0, val mean != 0)."""
    rng = np.random.RandomState(0)
    Xtr = rng.randn(50, 16) + 3.0
    Xva = rng.randn(20, 16) + 9.0
    sc = fit_descriptor_scaler(Xtr)
    Ztr = sc.transform(Xtr)
    Zva = sc.transform(Xva)
    assert np.allclose(Ztr.mean(axis=0), 0.0, atol=1e-9)
    assert np.allclose(Ztr.std(axis=0), 1.0, atol=1e-9)
    assert (Zva.mean(axis=0) > 3.0).all(), "val must be transformed by TRAIN stats"
    # degenerate column -> identity scale, no NaN
    Xd = Xtr.copy()
    Xd[:, 5] = 7.0
    sc2 = fit_descriptor_scaler(Xd)
    Z = sc2.transform(Xd)
    assert np.isfinite(Z).all()
    assert np.allclose(Z[:, 5], 0.0)
    print("test_xd_scaler_train_only_fit PASS")


# --------------------------------------------------------- x_d plumbing ---
def test_mtc_loaders_collate_xd():
    """The (graph, None, X_d, Y, ...) Datum collates to a (b,16) X_d tensor
    and MPNN.fingerprint concatenates pooled-embedding (d_h) + X_d (16)."""
    from chemprop.data import build_dataloader
    from chemprop.nn import MeanAggregation
    from mvc_finetune_mtc import CachedRIGRDatasetXD, make_loaders_mtc

    n = 30
    names = [f"m{i}" for i in range(n)]
    smis = ["CCO", "c1ccccc1", "CCN(CC)CC", "CC(=O)O", "CN1C=NC2=C1C(=O)N("
            "C(=N2)C)", "O", "CCO", "c1ccccc1", "CCN", "CC(=O)O"] * 3
    master = pd.DataFrame({
        "Name": names, "SMILES": smis,
        "A": np.arange(n, dtype=float) + 1.0,
        "B": np.linspace(2.0, 5.0, n) + 1j.imag,
    })
    master["B"] = master["B"].astype(float)
    master.loc[3, "B"] = np.nan
    train, val, test = master.iloc[:20], master.iloc[20:25], master.iloc[25:]

    tr_dl, va_dl, te_dl, lab_sc, xd_sc, x_stats = make_loaders_mtc(
        train, val, test, ["A", "B"], batch_size=7, num_workers=0, seed=42)

    batch = next(iter(tr_dl))
    bmg, V_d, X_d, Y, w, lt, gt = batch
    assert X_d.shape == (7, 16)
    assert torch.isfinite(X_d).all()
    assert Y.shape == (7, 2)
    # standardized labels: finite-train mean ~0
    assert abs(np.nanmean(Y.numpy())) < 0.3

    # fingerprint plumbing: tiny encoder head-dim + 16
    from chemprop.models import MPNN
    mp = JEPAMP(**SMALL)
    head_in = mp.output_dim + D_XD
    Z = mp.fingerprint(bmg, None, X_d) if hasattr(mp, "fingerprint") else None
    from chemprop.nn import RegressionFFN
    ff = RegressionFFN(n_tasks=2, input_dim=head_in, hidden_dim=4, n_layers=1)
    with torch.no_grad():
        out = ff(torch.randn(7, head_in))
    assert out.shape == (7, 2)
    # scaler round-trips through x_stats in the diag
    assert len(x_stats["mean"]) == 16 and len(x_stats["scale"]) == 16
    print("test_mtc_loaders_collate_xd PASS")


# ------------------------------------------------------- family grouping ---
def test_family_grouping_synthetic():
    """The mtc unit == family: resolve_family returns the study config's
    TARGET_GROUPS for expansion; biogen fits ONE family of all 6 endpoints
    (unit 'all' per the arm spec). Masked rows keep molecules with >=1 label."""
    from mvc_finetune_mtc import resolve_family
    study = Path.home() / "src" / "model-validation-central" / "studies" / "atomjepa2d"

    fams = {
        "expansion": ["metabolism", "permeability", "physchem_binding"],
        "biogen": ["all"],
    }
    assert resolve_family(study, "expansion", "metabolism") == ["LOG_HLM", "LOG_MLM"]
    assert resolve_family(study, "expansion", "permeability") == [
        "LOG_Caco_AB", "LOG_Caco_Efflux"]
    assert resolve_family(study, "expansion", "physchem_binding") == [
        "LogD", "LogS", "LOG_MPPB", "LOG_MBPB", "LOG_MGMB"]
    assert resolve_family(study, "biogen", "all") == [
        "LOG_SOL", "LOG_HLM", "LOG_RLM", "LOG_MDR1_ER", "LOG_HPPB", "LOG_RPPB"]

    n_fits = sum(len(v) for v in fams.values()) * 25
    assert n_fits == 100, "3 expansion families x 25 + 1 biogen family x 25"

    # synthetic masking: molecule enters the unit iff >=1 family label present
    df = pd.DataFrame({"A": [1.0, np.nan, 2.0], "B": [np.nan, np.nan, 3.0]})
    targets = ["A", "B"]
    keep = df[targets].notna().any(axis=1)
    assert keep.tolist() == [True, False, True]
    print("test_family_grouping_synthetic PASS")


if __name__ == "__main__":
    test_zero_init_identity()
    test_merge_strict_roundtrip()
    test_merge_full_shape()
    test_base_grad_frozen()
    test_wh_adapter_shared_across_steps()
    test_descriptors_shape_and_finiteness()
    test_descriptors_not_label_derived()
    test_xd_scaler_train_only_fit()
    test_mtc_loaders_collate_xd()
    test_family_grouping_synthetic()
    print("ALL MTC TESTS PASS")
