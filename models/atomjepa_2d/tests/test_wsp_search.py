# Copyright (c) 2026 Jackson Burns. MIT license.
"""WSP phase II tests (CPU, no GPU, no proxy evals).

Covers scripts/wsp_search.py:
  * edit materializers as pure functions: E1/E2/E3/E4 round-trip on a MOCK
    state dict (known norms/gains), determinism, no-op identity, composition
    order (additive then multiplicative), tensor clone semantics (the base
    state dict is never mutated);
  * noise calibration unit: per-proxy std across the ckpt-axis rows from a
    synthetic ledger (ddof=1, patchb excluded, seed-42 only);
  * gate arithmetic unit: wins > 2x std count, 5% relative regression guard
    on core AND big proxies, direction conventions (cls higher-better, reg
    lower-better), all-pass / all-fail / edge cases.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

MODELS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODELS))

import scripts.wsp_search as ws  # noqa: E402

# --------------------------------------------------------------------------- #
# mock state dict with the archived encoder's shapes
# --------------------------------------------------------------------------- #
def mock_sd(seed: int = 0) -> dict:
    g = torch.Generator().manual_seed(seed)
    d_h, d_v, d_e = ws.D_H, ws.D_V, ws.D_E
    sd = {
        ws.KEY_WI: torch.randn(d_h, d_v + d_e, generator=g) * 0.05,
        ws.KEY_WH: torch.randn(d_h, d_h, generator=g) * 0.03,
        ws.KEY_WO: torch.randn(d_h, d_v + d_h, generator=g) * 0.03,
        "W_o.bias": torch.randn(d_h, generator=g) * 0.01,
    }
    # plant known structure: the 32 lowest-index W_o rows are dead
    # (tiny norm) so E1 gains are analytic.
    order = torch.argsort(sd[ws.KEY_WO].norm(dim=1))
    dead = order[:32]
    sd[ws.KEY_WO][dead] = sd[ws.KEY_WO][dead] * 1e-6 + 1e-9
    return sd, dead


def small_sd() -> dict:
    g = torch.Generator().manual_seed(1)
    d_h, d_v, d_e = 16, 6, 2
    return {
        ws.KEY_WI: torch.randn(d_h, d_v + d_e, generator=g),
        ws.KEY_WH: torch.randn(d_h, d_h, generator=g),
        ws.KEY_WO: torch.randn(d_h, d_v + d_h, generator=g),
        "W_o.bias": torch.randn(d_h, generator=g),
    }


# --------------------------------------------------------------------------- #
# E1 channel gains
# --------------------------------------------------------------------------- #
def test_e1_gains_clipped_and_localized():
    sd, dead = mock_sd()
    out = ws.e1_channel_gains(sd, k=32, target="wo_rows", lo=0.5, hi=4.0)
    Wo, Wo0 = out[ws.KEY_WO], sd[ws.KEY_WO]
    # untouched rows identical
    untouched = torch.ones(Wo.shape[0], dtype=torch.bool)
    untouched[dead] = False
    assert torch.equal(Wo[untouched], Wo0[untouched])
    # every touched row norm moved toward the median: clipped [0.5,4]
    rn0 = Wo0.norm(dim=1)
    med = rn0.median().item()
    rn1 = Wo.norm(dim=1)
    g = (rn1[dead] / rn0[dead]).numpy()
    assert (g >= 0.5 - 1e-6).all() and (g <= 4.0 + 1e-6).all()
    # dead rows (norm ~1e-9): gain saturates at hi=4
    assert np.allclose(g, 4.0)
    # W_h untouched by wo_rows
    assert torch.equal(out[ws.KEY_WH], sd[ws.KEY_WH])


def test_e1_wh_cols_target():
    sd, _ = mock_sd()
    out = ws.e1_channel_gains(sd, k=16, target="wh_cols")
    cn0 = sd[ws.KEY_WH].norm(dim=0)
    cn1 = out[ws.KEY_WH].norm(dim=0)
    # 16 smallest col norms scaled up toward the median, rest untouched
    idx = torch.argsort(cn0)[:16]
    mask = torch.ones(cn0.shape[0], dtype=torch.bool)
    mask[idx] = False
    assert torch.equal(cn1[mask], cn0[mask])
    ratio = (cn1[idx] / cn0[idx]).numpy()
    assert (ratio >= 0.5 - 1e-6).all() and (ratio <= 4.0 + 1e-6).all()
    assert torch.equal(out[ws.KEY_WO], sd[ws.KEY_WO])


def test_e1_does_not_mutate_input():
    sd, _ = mock_sd()
    before = {k: v.clone() for k, v in sd.items()}
    ws.e1_channel_gains(sd, k=64, target="both")
    for k in before:
        assert torch.equal(sd[k], before[k])


# --------------------------------------------------------------------------- #
# E2 atom boost
# --------------------------------------------------------------------------- #
def test_e2_atom_slice_only():
    sd, _ = mock_sd()
    out = ws.e2_atom_boost(sd, alpha=2.0)
    assert torch.allclose(out[ws.KEY_WO][:, :ws.D_V],
                          sd[ws.KEY_WO][:, :ws.D_V] * 2.0)
    assert torch.equal(out[ws.KEY_WO][:, ws.D_V:], sd[ws.KEY_WO][:, ws.D_V:])
    assert torch.equal(out[ws.KEY_WH], sd[ws.KEY_WH])
    out1 = ws.e2_atom_boost(sd, alpha=1.0)   # identity round-trip
    for k in sd:
        assert torch.allclose(out1[k], sd[k])


# --------------------------------------------------------------------------- #
# E3 low-rank patch
# --------------------------------------------------------------------------- #
def test_e3_lowrank_shapes_and_scale():
    sd, _ = mock_sd()
    r = 8
    rng = np.random.default_rng(0)
    U = rng.normal(size=(ws.D_H, r)).astype(np.float32)
    V = rng.normal(size=(ws.D_V + ws.D_H, r)).astype(np.float32)
    out = ws.e3_lowrank(sd, U, V, gain=1.0)
    dWo = (out[ws.KEY_WO] - sd[ws.KEY_WO])
    assert dWo.shape == sd[ws.KEY_WO].shape
    assert torch.linalg.matrix_rank(dWo) <= r
    # rescaled to gain * 0.25 * ||W_o||_F
    assert dWo.norm().item() == pytest.approx(
        0.25 * sd[ws.KEY_WO].norm().item(), rel=1e-5)
    out2 = ws.e3_lowrank(sd, U, V, gain=0.5)
    assert (out2[ws.KEY_WO] - sd[ws.KEY_WO]).norm().item() == pytest.approx(
        0.125 * sd[ws.KEY_WO].norm().item(), rel=1e-5)
    # no Wh, no W_h change
    assert torch.equal(out[ws.KEY_WH], sd[ws.KEY_WH])


def test_e3_wh_patch():
    sd, _ = mock_sd()
    r = 4
    rng = np.random.default_rng(1)
    U = rng.normal(size=(ws.D_H, r)).astype(np.float32)
    V = rng.normal(size=(ws.D_H, r)).astype(np.float32)
    out = ws.e3_lowrank(sd, None, None, Uh=U, Vh=V, gain=1.0)
    dWh = out[ws.KEY_WH] - sd[ws.KEY_WH]
    assert torch.linalg.matrix_rank(dWh) <= r
    assert torch.equal(out[ws.KEY_WO], sd[ws.KEY_WO])


# --------------------------------------------------------------------------- #
# E4 feature residual
# --------------------------------------------------------------------------- #
def test_e4_block_slice_only():
    sd, _ = mock_sd()
    B = np.ones((ws.D_H, ws.D_V), dtype=np.float32)
    out = ws.e4_feature_residual(sd, B, beta=2.0)
    assert torch.allclose(out[ws.KEY_WO][:, :ws.D_V],
                          sd[ws.KEY_WO][:, :ws.D_V] + 2.0)
    assert torch.equal(out[ws.KEY_WO][:, ws.D_V:], sd[ws.KEY_WO][:, ws.D_V:])
    out0 = ws.e4_feature_residual(sd, B, beta=0.0)
    for k in sd:
        assert torch.allclose(out0[k], sd[k])


# --------------------------------------------------------------------------- #
# composition / determinism / round-trip
# --------------------------------------------------------------------------- #
def test_materialize_deterministic_and_composed():
    sd, _ = mock_sd()
    maps = {"B_e4": np.random.default_rng(2).normal(
                size=(ws.D_H, ws.D_V)).astype(np.float32),
            "U_o": np.random.default_rng(3).normal(
                size=(ws.D_H, 8)).astype(np.float32),
            "V_o": np.random.default_rng(4).normal(
                size=(ws.D_V + ws.D_H, 8)).astype(np.float32)}
    params = {"e2": {"alpha": 1.5},
              "e4": {"beta": 1.0},
              "e3": {"gain": 0.5},
              "e1": {"k": 16, "target": "both"}}
    a = ws.materialize_delta(sd, params, maps)
    b = ws.materialize_delta(sd, params, maps)
    for k in a:
        if torch.is_tensor(a[k]):
            assert torch.equal(a[k], b[k])
    # canonical order: additive first, E1 last -> E1 gains applied to rows
    # already containing the E2/E4/E3 deltas. Check W_o differs from each
    # single-edit version.
    only_e1 = ws.materialize_delta(sd, {"e1": params["e1"]}, None)
    assert not torch.allclose(a[ws.KEY_WO], only_e1[ws.KEY_WO])
    # stats recorded
    assert "e1_stats" in a["_edit_stats"]
    # tensors only + no mutation of sd
    assert torch.equal(sd[ws.KEY_WO], mock_sd()[0][ws.KEY_WO])


def test_materialize_empty_params_is_identity():
    sd, _ = mock_sd()
    out = ws.materialize_delta(sd, {}, None)
    for k in sd:
        assert torch.equal(out[k], sd[k])
    assert out.get("_edit_stats", {}) == {}


def test_strict_load_on_small_mock():
    """A materialized delta state dict round-trips through the module's
    strict load (key set + shapes unchanged) — the same contract the
    fine-tune driver relies on."""
    from chemprop.nn import BondMessagePassing
    d_h, d_v, d_e = 16, 6, 2
    ref = BondMessagePassing(d_v=d_v, d_e=d_e, d_h=d_h, depth=3, bias=False)
    sd = ref.state_dict()
    params = {"e1": {"k": 4, "target": "both"}, "e2": {"alpha": 1.5}}
    out = ws.materialize_delta(sd, params, None)
    ref2 = BondMessagePassing(d_v=d_v, d_e=d_e, d_h=d_h, depth=3, bias=False)
    ref2.load_state_dict({k: v for k, v in out.items()
                          if torch.is_tensor(v)}, strict=True)
    assert torch.allclose(ref2.W_o(torch.zeros(1, d_v + d_h)),
                          ref2.W_o(torch.zeros(1, d_v + d_h)))


# --------------------------------------------------------------------------- #
# noise calibration unit
# --------------------------------------------------------------------------- #
def _fake_ledger_rows():
    rows = []
    steps = [100000, 200000, 300000, 400000, 500000, 600000, 684000]
    vals = {  # (bench, step) -> val metric
        "tdcommons/dili": [0.79, 0.84, 0.81, 0.80, 0.78, 0.82, 0.82],
        "tdcommons/bbb-martins": [0.94, 0.91, 0.95, 0.93, 0.93, 0.93, 0.95],
        "tdcommons/herg": [0.81, 0.79, 0.84, 0.85, 0.81, 0.83, 0.83],
        "tdcommons/lipophilicity-astrazeneca":
            [0.46, 0.48, 0.49, 0.49, 0.48, 0.47, 0.47],
        "polaris/adme-fang-solu-1":
            [0.41, 0.40, 0.39, 0.40, 0.39, 0.39, 0.39],
    }
    for b, vv in vals.items():
        for s, v in zip(steps, vv):
            is_cls = b in ("tdcommons/dili", "tdcommons/bbb-martins",
                           "tdcommons/herg")
            m = ({"val_auroc": v} if is_cls else {"val_mae": v})
            rows.append({
                "source": f"finetune_pretrained:ckpt_axis_{s}",
                "benchmark": b, "seed": 42,
                "metrics": m,
                "extra": {"section": "finetune"},
            })
    # noise rows that must be EXCLUDED
    rows.append({"source": "finetune_pretrained:ckpt_axis_patchb_300000",
                 "benchmark": "tdcommons/dili", "seed": 42,
                 "metrics": {"val_auroc": 0.0},
                 "extra": {"section": "finetune"}})
    rows.append({"source": "finetune_pretrained:ckpt_axis_300000",
                 "benchmark": "tdcommons/dili", "seed": 117,
                 "metrics": {"val_auroc": 0.111},
                 "extra": {"section": "finetune"}})
    return rows


def test_calibrate_std_ddof1_and_filters():
    cal = ws.calibrate_from_rows(_fake_ledger_rows())
    assert set(cal) == set(ws.CORE)
    for b, v in cal.items():
        raw = [r["metrics"]["val_auroc" if "val_auroc" in r["metrics"]
                else "val_mae"]
               for r in _fake_ledger_rows()
               if r["benchmark"] == b and r["seed"] == 42
               and "patchb" not in r["source"]]
        assert v["n"] == 7
        assert v["std"] == pytest.approx(float(np.std(raw, ddof=1)), rel=1e-9)
        assert v["higher_is_better"] == (v["metric"] == "val_auroc")
    dili = cal["tdcommons/dili"]
    assert dili["metric"] == "val_auroc"
    assert cal["polaris/adme-fang-solu-1"]["metric"] == "val_mae"


# --------------------------------------------------------------------------- #
# gate arithmetic unit
# --------------------------------------------------------------------------- #
NOISE = {
    "tdcommons/dili": {"metric": "val_auroc", "higher_is_better": True,
                       "std": 0.02},
    "tdcommons/bbb-martins": {"metric": "val_auroc",
                              "higher_is_better": True, "std": 0.01},
    "tdcommons/herg": {"metric": "val_auroc", "higher_is_better": True,
                       "std": 0.02},
    "tdcommons/lipophilicity-astrazeneca":
        {"metric": "val_mae", "higher_is_better": False, "std": 0.01},
    "polaris/adme-fang-solu-1": {"metric": "val_mae",
                                 "higher_is_better": False, "std": 0.005},
}
IDENT = {
    "tdcommons/dili": ("val_auroc", 0.80),
    "tdcommons/bbb-martins": ("val_auroc", 0.90),
    "tdcommons/herg": ("val_auroc", 0.80),
    "tdcommons/lipophilicity-astrazeneca": ("val_mae", 0.50),
    "polaris/adme-fang-solu-1": ("val_mae", 0.40),
    "polaris/pkis2-ret-wt-cls-v2": ("val_auroc", 0.70),
    "CHEMBL1862_Ki": ("val_mae", 0.80),
}


def test_gate_all_wins_passes():
    cand = {
        "tdcommons/dili": ("val_auroc", 0.85),     # +0.05 > 0.04  win
        "tdcommons/bbb-martins": ("val_auroc", 0.93),  # +0.03 > 0.02 win
        "tdcommons/herg": ("val_auroc", 0.85),    # +0.05 > 0.04 win
        "tdcommons/lipophilicity-astrazeneca": ("val_mae", 0.47),  # win
        "polaris/adme-fang-solu-1": ("val_mae", 0.38),  # +0.02 > 0.01 win
        "polaris/pkis2-ret-wt-cls-v2": ("val_auroc", 0.71),
        "CHEMBL1862_Ki": ("val_mae", 0.79),
    }
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert v["pass"] and v["core_wins_gt_2noise"] == 5
    assert v["core_regressions"] == [] and v["big_ok"]


def test_gate_needs_three_wins():
    cand = dict(IDENT)
    cand["tdcommons/dili"] = ("val_auroc", 0.85)   # win
    cand["tdcommons/bbb-martins"] = ("val_auroc", 0.93)  # win
    # herg tiny gain (0.81): +0.01 < 0.04 -> not a win
    cand["tdcommons/herg"] = ("val_auroc", 0.81)
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert v["core_wins_gt_2noise"] == 2
    assert not v["pass"]


def test_gate_win_threshold_strict_2std():
    cand = dict(IDENT)
    thr = 2 * NOISE["tdcommons/dili"]["std"]          # 0.04
    cand["tdcommons/dili"] = ("val_auroc", 0.80 + thr - 1e-9)   # NOT > 2*std
    cand["tdcommons/bbb-martins"] = ("val_auroc", 0.95)
    cand["tdcommons/herg"] = ("val_auroc", 0.90)
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert not v["details"]["tdcommons/dili"]["beat"]  # strict >
    assert v["core_wins_gt_2noise"] == 2
    cand["tdcommons/dili"] = ("val_auroc", 0.80 + thr + 1e-9)   # > 2*std
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert v["details"]["tdcommons/dili"]["beat"]
    assert v["core_wins_gt_2noise"] == 3


def test_gate_core_regression_blocks():
    cand = {
        "tdcommons/dili": ("val_auroc", 0.90),
        "tdcommons/bbb-martins": ("val_auroc", 0.95),
        "tdcommons/herg": ("val_auroc", 0.88),
        # lipo MAE 0.545 > 0.50*1.05 = 0.525 -> >5% regression
        "tdcommons/lipophilicity-astrazeneca": ("val_mae", 0.545),
        "polaris/adme-fang-solu-1": ("val_mae", 0.37),
        "polaris/pkis2-ret-wt-cls-v2": ("val_auroc", 0.70),
        "CHEMBL1862_Ki": ("val_mae", 0.80),
    }
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert v["core_wins_gt_2noise"] >= 3
    assert "tdcommons/lipophilicity-astrazeneca" in v["core_regressions"]
    assert not v["pass"]


def test_gate_5pct_boundary_not_regressed():
    cand = dict(IDENT)
    cand["tdcommons/dili"] = ("val_auroc", 0.80 * 0.95)  # exactly -5%
    cand["tdcommons/bbb-martins"] = ("val_auroc", 0.95)
    cand["tdcommons/herg"] = ("val_auroc", 0.95)
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert "tdcommons/dili" not in v["core_regressions"]  # strict >


def test_gate_big_proxy_regression_blocks():
    cand = {
        "tdcommons/dili": ("val_auroc", 0.90),
        "tdcommons/bbb-martins": ("val_auroc", 0.95),
        "tdcommons/herg": ("val_auroc", 0.88),
        "tdcommons/lipophilicity-astrazeneca": ("val_mae", 0.47),
        "polaris/adme-fang-solu-1": ("val_mae", 0.37),
        "polaris/pkis2-ret-wt-cls-v2": ("val_auroc", 0.60),  # -14%
        "CHEMBL1862_Ki": ("val_mae", 0.80),
    }
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert not v["big_ok"] and not v["pass"]


def test_gate_identity_fails_on_itself():
    v = ws.gate_verdict(NOISE, IDENT, dict(IDENT))
    assert v["core_wins_gt_2noise"] == 0 and not v["pass"]
    assert not v["core_regressions"]


def test_gate_missing_proxy_blocks():
    cand = dict(IDENT)
    del cand["CHEMBL1862_Ki"]
    v = ws.gate_verdict(NOISE, IDENT, cand)
    assert not v["pass"]


def test_val_of_conventions():
    assert ws.val_of({"val_auroc": 0.9}) == ("val_auroc", 0.9, True)
    assert ws.val_of({"val_mae": 0.4}) == ("val_mae", 0.4, False)
