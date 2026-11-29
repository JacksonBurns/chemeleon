#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""WSP pilot phase II — weight-space edit search on the frozen ego-684k encoder.

Protocol: ``WSP_PILOT_PROTOCOL.md`` (pre-registered 2026-11-28; the gate is
FIXED). Phase-I priors: ``output/wsp/diagnostics.md`` (E1 > E3 > E4, E2
demoted to control).

All edits are deterministic functions delta(state_dict) -> new state_dict;
GPU proxy fits run through the existing ``scripts/run_finetune_sweep.py``
driver. Search scoring = VAL metrics only (phase D convention: cls val
AUROC, reg val MAE). Test splits are never consulted during search.

Subcommands
-----------
calibrate     seed-noise unit per core proxy = std of the val metric across
              the 7 ckpt-axis checkpoints @ seed 42 (ledger source
              finetune_pretrained:ckpt_axis_*; patchb excluded) ->
              output/wsp/noise_calibration.json
fitmaps     fit E3 (W_o rank-8, W_h rank-4) + E4 (52-wide descriptor block)
              maps on TRAIN-ONLY proxy data (official train splits of the 5
              core proxies) -> output/wsp/fitmaps.npz
materialize apply an edit-params JSON to the archived ckpt ->
              output/wsp/cand_<iter>_<name>.pt + .params.json (sha256)
run         evaluate one candidate: sweep driver over a proxy subset (seed
              42, max-epochs 20, frozen config), tag wsp_<iter>_<name>;
              finalize ledger rows to section="wsp"; print the val table
gate        pre-registered gate verdict for one candidate (pure function)
report      rebuild output/wsp/search_log.md leaderboard from eval dirs

Gate (verbatim, fixed): advance iff the best candidate beats identity on
>=3/5 CORE proxies by >2x that proxy's seed-noise std (quality-signed) AND
regresses NO core proxy >5% relative AND no regression >5% on the 2 BIG
proxies (pkis2-ret-wt-cls val AUROC, CHEMBL1862_Ki val MAE).

Usage:
    PY=/home/jackson/miniforge3/envs/chemeleon/bin/python
    $PY scripts/wsp_search.py calibrate
    $PY scripts/wsp_search.py materialize --iter 1 --name e1wo64 \
        --params-json '{"e1": {"k": 64, "target": "wo_rows"}}'
    $PY scripts/wsp_search.py run --iter 1 --name e1wo64 --proxies core3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent.parent            # models/atomjepa_2d
sys.path.insert(0, str(HERE))

PY = "/home/jackson/miniforge3/envs/chemeleon/bin/python"

D_V, D_E, D_H, DEPTH = 52, 2, 2048, 6
BASE_CKPT = HERE / "output" / "pretrain_joint" / "encoder_step684000.pt"
WSP = HERE / "output" / "wsp"
EVALS = WSP / "evals"
LEDGER = HERE / "output" / "ledger" / "runs.jsonl"

CORE = (
    "tdcommons/dili", "tdcommons/bbb-martins", "tdcommons/herg",
    "tdcommons/lipophilicity-astrazeneca", "polaris/adme-fang-solu-1",
)
BIG = ("polaris/pkis2-ret-wt-cls-v2", "CHEMBL1862_Ki")
ALL7 = CORE + BIG
CHEAP3 = ("tdcommons/dili", "tdcommons/herg", "polaris/adme-fang-solu-1")
PROXY_SETS = {
    "core5": CORE,
    "big2": BIG,
    "all7": ALL7,
    "cheap3": CHEAP3,
    "rest4": tuple(b for b in ALL7 if b not in CHEAP3),
}

PROPS = (
    "ExactMolWt", "TPSA", "MolLogP", "NumAromaticRings",
    "RingCount", "NumHalogenAtoms", "NumHDonors", "NumHAcceptors",
)
RIDGE_ALPHA = 1778.3          # modal chosen alpha from the D3 probes

KEY_WO, KEY_WH, KEY_WI = "W_o.weight", "W_h.weight", "W_i.weight"


# --------------------------------------------------------------------------- #
# metric conventions (phase D)
# --------------------------------------------------------------------------- #
def val_of(metrics: dict) -> tuple[str, float, bool]:
    """(metric name, value, higher_is_better) from a per_seed metrics dict."""
    if "val_auroc" in metrics:
        return "val_auroc", float(metrics["val_auroc"]), True
    return "val_mae", float(metrics["val_mae"]), False


def _clone_tensors(sd: dict) -> dict:
    return {k: (v.clone() if torch.is_tensor(v) else v)
            for k, v in sd.items() if not str(k).startswith("_")}


# --------------------------------------------------------------------------- #
# E1 — channel gains (pure function on a state_dict)
# --------------------------------------------------------------------------- #
def e1_channel_gains(sd: dict, k: int = 64, target: str = "wo_rows",
                     lo: float = 0.5, hi: float = 4.0) -> dict:
    """g[j] = median_norm / norm[j] clipped to [lo, hi] on the k lowest-norm
    W_o output ROWS (wo_rows) and/or W_h input COLS (wh_cols); 1 elsewhere."""
    out = _clone_tensors(sd)
    stats = {}
    if target in ("wo_rows", "both"):
        Wo = out[KEY_WO]
        rn = Wo.norm(dim=1)
        med = rn.median()
        idx = torch.argsort(rn)[: int(k)]
        g = (med / rn[idx]).clamp(lo, hi)
        Wo[idx] = Wo[idx] * g.unsqueeze(1)
        stats["wo_gains"] = dict(
            k=int(k), n_clipped_lo=int((g == lo).sum()),
            n_clipped_hi=int((g == hi).sum()),
            g_min=float(g.min()), g_max=float(g.max()),
            g_mean=float(g.mean()))
    if target in ("wh_cols", "both"):
        Wh = out[KEY_WH]
        cn = Wh.norm(dim=0)
        med = cn.median()
        idx = torch.argsort(cn)[: int(k)]
        g = (med / cn[idx]).clamp(lo, hi)
        Wh[:, idx] = Wh[:, idx] * g
        stats["wh_gains"] = dict(
            k=int(k), n_clipped_lo=int((g == lo).sum()),
            n_clipped_hi=int((g == hi).sum()),
            g_min=float(g.min()), g_max=float(g.max()),
            g_mean=float(g.mean()))
    out["_e1_stats"] = stats
    return out


# --------------------------------------------------------------------------- #
# E2 — atom-pathway boost (control; hypothesis falsified in phase I)
# --------------------------------------------------------------------------- #
def e2_atom_boost(sd: dict, alpha: float = 2.0) -> dict:
    out = _clone_tensors(sd)
    out[KEY_WO][:, :D_V] = out[KEY_WO][:, :D_V] * float(alpha)
    out["_e2_stats"] = {"alpha": float(alpha)}
    return out


# --------------------------------------------------------------------------- #
# E3 — low-rank additive patches (fit on TRAIN-only proxy residuals)
# --------------------------------------------------------------------------- #
def e3_lowrank(sd: dict, Uo: np.ndarray, Vo: np.ndarray,
               Uh: np.ndarray | None = None, Vh: np.ndarray | None = None,
               gain: float = 1.0, parts: str = "both") -> dict:
    """W_o += gain * (Uo Vo^T), W_h += gain * (Uh Vh^T) (parts selects
    which tensors receive a patch). The stored maps are pre-scaled to
    ||UV^T||_F = 1; the patch is rescaled to gain*0.25*||W||_F."""
    out = _clone_tensors(sd)
    if parts in ("wo", "both") and Uo is not None and Vo is not None:
        dWo = torch.tensor(np.asarray(Uo, dtype=np.float64)
                           @ np.asarray(Vo, dtype=np.float64).T,
                           dtype=out[KEY_WO].dtype)
        dWo = dWo * (float(gain) * 0.25 * float(out[KEY_WO].norm())
                     / max(float(dWo.norm()), 1e-12))
        out[KEY_WO] = out[KEY_WO] + dWo
    if parts in ("wh", "both") and Uh is not None and Vh is not None:
        dWh = torch.tensor(np.asarray(Uh, dtype=np.float64)
                           @ np.asarray(Vh, dtype=np.float64).T,
                           dtype=out[KEY_WH].dtype)
        dWh = dWh * (float(gain) * 0.25 * float(out[KEY_WH].norm())
                     / max(float(dWh.norm()), 1e-12))
        out[KEY_WH] = out[KEY_WH] + dWh
    out["_e3_stats"] = {
        "rank_wo": int(np.shape(Uo)[1]) if (Uo is not None and
                                            parts in ("wo", "both")) else 0,
        "rank_wh": int(np.shape(Uh)[1]) if (Uh is not None and
                                            parts in ("wh", "both")) else 0,
        "parts": parts,
        "gain": float(gain),
        "rel_fro_wo": float(gain) * 0.25, "rel_fro_wh": float(gain) * 0.25}
    return out


# --------------------------------------------------------------------------- #
# E4 — feature-residual readout: W_o[:, 0:52] += beta * B
# --------------------------------------------------------------------------- #
def e4_feature_residual(sd: dict, B: np.ndarray, beta: float = 1.0) -> dict:
    out = _clone_tensors(sd)
    Bt = torch.tensor(np.asarray(B), dtype=out[KEY_WO].dtype)
    out[KEY_WO][:, :D_V] = out[KEY_WO][:, :D_V] + float(beta) * Bt
    out["_e4_stats"] = {"beta": float(beta)}
    return out


# --------------------------------------------------------------------------- #
# canonical composition: additive (E2 -> E4 -> E3), multiplicative (E1) last
# --------------------------------------------------------------------------- #
def materialize_delta(sd: dict, params: dict, maps: dict | None = None) -> dict:
    out = _clone_tensors(sd)
    if "e2" in params:
        out = e2_atom_boost(out, **params["e2"])
    if "e4" in params:
        if maps is None:
            raise ValueError("fitmaps.npz required for E4")
        out = e4_feature_residual(out, maps["B_e4"], **params["e4"])
    if "e3" in params:
        if maps is None:
            raise ValueError("fitmaps.npz required for E3")
        out = e3_lowrank(out, maps.get("U_o"), maps.get("V_o"),
                         maps.get("U_h"), maps.get("V_h"), **params["e3"])
    if "e1" in params:
        out = e1_channel_gains(out, **params["e1"])
    stats = {k.strip("_"): out.pop(k) for k in list(out)
             if str(k).startswith("_e")}
    if stats:
        out["_edit_stats"] = stats
    return out


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# noise calibration (pure) + gate (pure)
# --------------------------------------------------------------------------- #
def calibrate_from_rows(rows: list[dict]) -> dict:
    """Per core proxy: std (ddof=1) of the val metric across ckpt_axis_* @
    seed 42 (patchb excluded)."""
    from collections import defaultdict
    data = defaultdict(dict)
    for r in rows:
        src = r.get("source", "")
        ex = r.get("extra") or {}
        if ex.get("section") not in ("finetune", "wsp"):
            continue
        if not src.startswith("finetune_pretrained:ckpt_axis_"):
            continue
        if "patchb" in src:
            continue
        if int(r.get("seed", -1)) != 42:
            continue
        b = r["benchmark"]
        if b not in CORE:
            continue
        name, v, hb = val_of(r["metrics"])
        data[b][src.rsplit("_", 1)[-1]] = (v, name, hb)
    out = {}
    for b, d in data.items():
        vals = [v for v, _, _ in d.values()]
        name = next(iter(d.values()))[1]
        hb = next(iter(d.values()))[2]
        out[b] = {"metric": name, "higher_is_better": hb, "n": len(vals),
                  "mean": float(np.mean(vals)),
                  "std": float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0,
                  "min": float(min(vals)), "max": float(max(vals))}
    return out


def gate_verdict(noise: dict, identity: dict, cand: dict,
                 rel_guard: float = 0.05, thresh_mult: float = 2.0) -> dict:
    """Fixed protocol gate. identity/cand: {bench: (metric, value)}.
    beat = quality-signed delta > thresh_mult * std(bench) on CORE proxies;
    regression guard (5% relative) on core AND big proxies."""
    wins, regress, details = 0, [], {}
    for b in CORE:
        if b not in cand or b not in identity:
            details[b] = {"status": "missing"}
            continue
        metric, cv = cand[b]
        _, iv = identity[b]
        hb = noise[b]["higher_is_better"]
        std = noise[b]["std"]
        delta = (cv - iv) if hb else (iv - cv)          # >0 = better
        beat = delta > thresh_mult * std
        regressed = (cv < iv * (1 - rel_guard)) if hb \
            else (cv > iv * (1 + rel_guard))
        wins += int(beat)
        if regressed:
            regress.append(b)
        details[b] = {"metric": metric, "identity": iv, "cand": cv,
                      "delta_quality": round(delta, 5),
                      "thr2": round(thresh_mult * std, 5),
                      "beat": beat, "regressed_5pct": regressed}
    big_ok = True
    for b in BIG:
        if b not in cand:
            details[b] = {"status": "missing"}
            big_ok = False
            continue
        metric, cv = cand[b]
        _, iv = identity[b]
        hb = metric == "val_auroc"
        regressed = (cv < iv * (1 - rel_guard)) if hb \
            else (cv > iv * (1 + rel_guard))
        details[b] = {"metric": metric, "identity": iv, "cand": cv,
                      "regressed_5pct": regressed}
        if regressed:
            big_ok = False
    passed = (wins >= 3 and not regress and big_ok
              and all(b in cand for b in CORE + BIG))
    return {"pass": passed, "core_wins_gt_2noise": wins,
            "core_regressions": regress, "big_ok": big_ok, "details": details}


# --------------------------------------------------------------------------- #
# fitmaps: encode proxy TRAIN splits, ridge maps, E3/E4 fits (CPU)
# --------------------------------------------------------------------------- #
def _encode_proxy_train(bench: str, seed: int = 42) -> dict:
    """Frozen-encoder pooled stats over the benchmark's OFFICIAL TRAIN split.

    Xp [n,2048] pooled node states; Zp [n,2100] pooled cat(x_v,m_v)
    (W_o input, captured by forward_pre_hook); Mp [n,2048] pooled message
    sums; Y [n,8] RDKit descriptors. TRAIN ONLY (protocol: no val/test).
    """
    import train_finetune as tf
    from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer
    from rdkit import Chem, RDLogger
    from atomjepa2d.model import pool_mean
    from atomjepa_2d.chemprop_ext.datamodule import parseable_mask
    import scripts.wsp_diagnostics as wd
    RDLogger.DisableLog("rdApp.*")

    _, (smi_tr, _y, _te), _meta = tf.load_benchmark_data(bench, seed)
    keep = parseable_mask(smi_tr)
    smis = np.asarray(smi_tr)[keep]

    enc = wd.load_encoder(BASE_CKPT)
    feat = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")

    cap: list[torch.Tensor] = []
    handle = enc.W_o.register_forward_pre_hook(
        lambda _m, inp: cap.append(inp[0].detach()))

    rows_Z, rows_X = [], []
    bs = 256
    for i in range(0, len(smis), bs):
        cap.clear()
        ch = list(smis[i:i + bs])
        bmg = feat(ch)
        with torch.no_grad():
            H = enc(bmg)                                   # [atoms, 2048]
        Zin = cap[0]                                       # [atoms, 2100]
        assert Zin.shape[1] == D_V + D_H
        n_g = int(bmg.batch.max()) + 1
        rows_Z.append(pool_mean(Zin, bmg.batch, n_g).numpy().astype(np.float32))
        rows_X.append(pool_mean(H, bmg.batch, n_g).numpy().astype(np.float32))
    handle.remove()
    Zp = np.concatenate(rows_Z)
    Xp = np.concatenate(rows_X)

    mols = [Chem.MolFromSmiles(s) for s in smis]
    props, keep2 = wd.descriptors(mols)
    k2 = np.asarray(keep2, dtype=int)
    Y = np.stack([props[pp] for pp in PROPS], axis=1)      # [n_kept, 8]
    assert Y.shape[0] == Xp[k2].shape[0], (Y.shape, Xp.shape)
    return {"bench": bench, "n": int(k2.size),
            "Xp": Xp[k2], "Zp": Zp[k2], "Mp": Zp[k2][:, D_V:],
            "Y": Y}


def _ridge(X: np.ndarray, Yt: np.ndarray, alpha: float):
    """Standardize X and Yt, ridge solve. Returns (Ws, Xs, G, mu, sd, ymu, ysd):
    Ws [d, t] maps STANDARDIZED X to standardized Y (yhat = Xs @ Ws * ysd + ymu)."""
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xs = (X - mu) / sd
    ymu, ysd = Yt.mean(0), Yt.std(0) + 1e-9
    Ys = (Yt - ymu) / ysd
    G = Xs.T @ Xs + alpha * np.eye(Xs.shape[1])
    Ws = np.linalg.solve(G, Xs.T @ Ys)                     # [d, t]
    return Ws, Xs, G, mu, sd, ymu, ysd


def fit_maps() -> dict:
    """Fit E3 (W_o rank-8 / W_h rank-4, residualized against the existing
    top-singular input subspace, injected along leading output directions)
    and the E4 B block from TRAIN-only proxy data."""
    cache = WSP / "proxytrain_stats.npz"
    keys = ("Xp", "Zp", "Mp", "Y")
    if cache.exists():
        z = np.load(cache)
        stats = {b: {k: z[f"{b}|{k}"] for k in keys} for b in CORE}
        print("[fitmaps] reusing cached proxy-train stats")
    else:
        stats = {}
        t0 = time.time()
        for b in CORE:
            print(f"[fitmaps] encoding TRAIN split of {b} ...", flush=True)
            stats[b] = _encode_proxy_train(b)
        z = {f"{b}|{k}": stats[b][k] for b in CORE for k in keys}
        WSP.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache, **z)
        print(f"[fitmaps] wrote {cache} in {time.time() - t0:.0f}s")

    Xp = np.concatenate([stats[b]["Xp"] for b in CORE]).astype(np.float64)
    Zp = np.concatenate([stats[b]["Zp"] for b in CORE]).astype(np.float64)
    Mp = np.concatenate([stats[b]["Mp"] for b in CORE]).astype(np.float64)
    Y = np.concatenate([stats[b]["Y"] for b in CORE]).astype(np.float64)
    n = Xp.shape[0]
    assert Y.shape[0] == n and Zp.shape[0] == n and Mp.shape[0] == n

    sd0 = torch.load(BASE_CKPT, map_location="cpu", weights_only=True)
    Wo = sd0[KEY_WO].numpy().astype(np.float64)
    Wh = sd0[KEY_WH].numpy().astype(np.float64)

    def top_svd(W, q=96):
        U, S, V = torch.svd_lowrank(torch.tensor(W), q=q, niter=8)
        return U.numpy(), S.numpy(), V.numpy()             # V = input side

    Uo_s, So_s, Vo_s = top_svd(Wo)
    Uh_s, Sh_s, Vh_s = top_svd(Wh)

    def patch(Xbig_raw: np.ndarray, U_svd: np.ndarray, Vtop: np.ndarray,
              r: int):
        """TRAIN-only supervised low-rank patch for one tensor:
        ridge map X -> 8 descriptors (LOO-corrected residuals), refit of the
        residual onto X, input directions residualized against span(Vtop)
        (the existing top-singular input subspace), rank-r truncation; output
        side = leading r left-singular directions of the target tensor;
        stored with ||UV^T||_F = 1 (e3_lowrank rescales to gain*0.25*||W||_F).
        Returns U [d_h, rr], V [d_in, rr], rr, per-target linear R^2."""
        Ws, Xs, G, _mu, _sd, ymu, ysd = _ridge(Xbig_raw, Y, RIDGE_ALPHA)
        GI = np.linalg.inv(G)
        hii = np.einsum("ij,jk,ik->i", Xs, GI, Xs)         # ridge leverages
        yhat = Xs @ Ws * ysd + ymu                         # raw-scale preds
        R = (Y - yhat) / np.maximum(1.0 - hii[:, None], 1e-3)   # LOO residual
        RS = (R - R.mean(0)) / (R.std(0) + 1e-12)
        A = np.linalg.solve(G, Xs.T @ RS)                  # [d_in, t]
        A_res = A - Vtop @ (Vtop.T @ A)                    # orthogonal to span
        Um, Sm, _ = np.linalg.svd(A_res, full_matrices=False)  # Um [d_in, k]
        rr = int(min(r, int((Sm > 1e-9 * max(Sm[0], 1e-12)).sum())))
        Vm = Um[:, :rr].copy()                             # [d_in, rr] input dirs
        Vm = Vm / (np.linalg.norm(Vm, axis=0, keepdims=True) + 1e-12)
        Ut = U_svd[:, :rr].copy()                          # unit left dirs
        fro = float(np.linalg.norm(Ut, axis=0).sum()
                    * np.linalg.norm(Vm, axis=0).mean())
        Vm = Vm / max(fro, 1e-12)                          # ||UV^T||_F ~ 1
        r2_lin = 1.0 - np.var(R, axis=0) / np.var(Y, axis=0)
        return Ut, Vm, rr, r2_lin

    U_o, V_o, r_o, r2_o = patch(Zp, Uo_s, Vo_s, r=8)
    U_h, V_h, r_h, r2_h = patch(Mp, Uh_s, Vh_s, r=4)

    # --- E4: B[:, 0:8] = LOO-residual ridge directions from the pooled
    #     embedding Xp, unit-normalized, scaled to the W_o atom-column norms
    #     -> beta=1 injects a descriptor-residual readout of the same
    #     strength as the existing direct atom pathway (D2 ratio ~0.9) ------
    B = np.zeros((D_H, D_V), dtype=np.float32)
    Ws, Xs, G, _mu, _sd, ymu, ysd = _ridge(Xp, Y, RIDGE_ALPHA)
    GI = np.linalg.inv(G)
    hii = np.einsum("ij,jk,ik->i", Xs, GI, Xs)
    yhat = Xs @ Ws * ysd + ymu
    R = (Y - yhat) / np.maximum(1.0 - hii[:, None], 1e-3)
    RS = (R - R.mean(0)) / (R.std(0) + 1e-12)
    A = np.linalg.solve(G, Xs.T @ RS)                      # [2048, 8]
    atom_col_norm = np.linalg.norm(Wo[:, :D_V], axis=0)    # [52]
    resid_r2 = {}
    for i, pp in enumerate(PROPS):
        v = A[:, i]
        v = v / (np.linalg.norm(v) + 1e-12) * atom_col_norm[i]
        B[:, i] = v.astype(np.float32)
        resid_r2[pp] = round(float(1 - np.var(R[:, i]) / np.var(Y[:, i])), 4)

    meta = {"n_train_mols": int(n), "r_wo": int(r_o), "r_wh": int(r_h),
            "e3_rel_fro_target": 0.25,
            "resid_r2": resid_r2,
            "r2_wo_patch": [round(float(x), 4) for x in np.atleast_1d(r2_o)],
            "r2_wh_patch": [round(float(x), 4) for x in np.atleast_1d(r2_h)]}
    out = {"U_o": U_o.astype(np.float32), "V_o": V_o.astype(np.float32),
           "U_h": U_h.astype(np.float32), "V_h": V_h.astype(np.float32),
           "B_e4": B}
    WSP.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(WSP / "fitmaps.npz", **out)
    (WSP / "fitmaps.meta.json").write_text(json.dumps(meta, indent=1))
    print("[fitmaps] wrote fitmaps.npz", json.dumps(meta))
    return {**out, "meta": meta}


# --------------------------------------------------------------------------- #
# eval plumbing
# --------------------------------------------------------------------------- #
def cand_name(iter_n: int, name: str) -> str:
    return f"cand_{iter_n:03d}_{name}"


def read_eval(tag_dir: Path) -> dict:
    out = {}
    ps = tag_dir / "per_seed"
    if not ps.exists():
        return out
    for f in ps.glob("*.json"):
        try:
            d = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        name, v, _hb = val_of(d["metrics"])
        out[d["benchmark"]] = (name, v)
    return out


def finalize_ledger(name: str, iter_n: int) -> int:
    """Rewrite ledger rows produced by candidate `name` (matched on
    extra.ckpt = output/wsp/<name>.pt) -> section='wsp' + sweep_tag."""
    if not LEDGER.exists():
        return 0
    lines = LEDGER.read_text().splitlines()
    short = name.split("_", 2)[2] if name.startswith("cand_") else name
    tag = f"wsp_{iter_n:03d}_{short}"
    ck = str(Path("output") / "wsp" / f"{name}.pt")
    n = 0
    outl = []
    for l in lines:
        if not l.strip():
            continue
        r = json.loads(l)
        ex = r.get("extra") or {}
        if ex.get("section") == "finetune" and \
                (str(ex.get("ckpt", "")).endswith(f"/{name}.pt")
                 or ex.get("ckpt") == ck):
            ex["section"] = "wsp"
            ex["sweep_tag"] = tag
            r["extra"] = ex
            n += 1
        outl.append(json.dumps(r))
    tmp = LEDGER.with_suffix(".jsonl.tmp")
    tmp.write_text("\n".join(outl) + "\n")
    tmp.replace(LEDGER)
    return n


def run_eval(iter_n: int, name: str, benches: tuple[str, ...],
             timeout: int = 1200) -> dict:
    """Sequential GPU proxy fits via the standard driver (two invocations:
    polaris set + moleculeace set), resumable via the per-cell JSONs.

    Integrity guard: evaluate.py swallows cell failures (rc=0 + "CELL FAIL"
    line), so after each sweep we REQUIRE the per-cell JSON for every
    requested benchmark; missing = the ckpt path was bogus / the fit crashed
    -> raise (a vacuous 5-second 'OK' is never scored)."""
    name = cand_name(iter_n, name)
    ckpt_p = WSP / f"{name}.pt"
    if not ckpt_p.exists():
        raise FileNotFoundError(f"candidate ckpt missing: {ckpt_p}")
    out_dir = EVALS / name
    pol = [b for b in benches if b.startswith(("polaris/", "tdcommons/"))]
    mol = [b for b in benches if b not in pol]
    short = name.split("_", 2)[2] if name.startswith("cand_") else name
    tag = f"wsp_{iter_n:03d}_{short}"
    for bset, blist in (("polaris", pol), ("moleculeace", mol)):
        if not blist:
            continue
        cmd = [PY, str(HERE / "scripts" / "run_finetune_sweep.py"),
               "--benchmark-set", bset, "--benchmarks", *blist,
               "--seeds", "42", "--impl", "pretrained",
               "--ckpt", f"output/wsp/{name}.pt",
               "--out-dir", str(out_dir),
               "--params-yaml", str(HERE / "atomjepa2d_sweep_config.yaml"),
               "--max-epochs", "20", "--patience", "10",
               "--timeout", str(timeout), "--tag", tag]
        print("[eval]", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=str(HERE), capture_output=True,
                           text=True, timeout=timeout * (len(blist) + 1) + 600)
        if r.returncode != 0:
            print(r.stdout[-2000:], r.stderr[-2000:], flush=True)
        for b in blist:
            cell = out_dir / "per_seed" / (
                f"{b.replace('/', '_')}__seed42.json")
            if not cell.exists():
                raise RuntimeError(
                    f"cell missing after sweep: {b} ({name}) — "
                    "fit crashed (see last_errors/)")
    vals = read_eval(out_dir)
    finalize_ledger(name, iter_n)
    return vals


# --------------------------------------------------------------------------- #
# leaderboard
# --------------------------------------------------------------------------- #
def build_report() -> str:
    cal = json.loads((WSP / "noise_calibration.json").read_text())
    ident = read_eval(EVALS / "cand_000_identity")
    lines = ["# WSP phase II — search log (live leaderboard)",
             "",
             "Noise unit (std of core-proxy val metric across the 7 "
             "ckpt-axis ckpts @ seed 42): "
             + ", ".join(f"{b.split('/')[-1]}={c['std']:.4f}"
                         for b, c in cal.items()),
             "",
             "| cand | params | " +
             " | ".join(b.split("/")[-1] for b in ALL7) +
             " | wins>2σ | core regr | big ok | gate |",
             "|---|---|" + "---|" * (len(ALL7) + 4)]
    rows = []
    for d in sorted(EVALS.glob("cand_*")):
        vals = read_eval(d)
        pj = WSP / f"{d.name}.params.json"
        params = json.loads(pj.read_text()) if pj.exists() else {}
        pv = " ".join(f"{k}={json.dumps(v, separators=(',', ':'))}"
                      for k, v in (params.get("params") or {}).items())
        gv = gate_verdict(cal, ident, vals)
        n_done = sum(1 for b in ALL7 if b in vals)
        cells = []
        for b in ALL7:
            if b in vals:
                m, v = vals[b]
                base = ident.get(b)
                mark = ""
                if base:
                    dlt = (v - base[1] if m == "val_auroc" else base[1] - v)
                    mark = f" ({dlt:+.3f})"
                cells.append(f"{v:.4f}{mark}")
            else:
                cells.append("—")
        gate = "PASS" if gv["pass"] else (
            f"{gv['core_wins_gt_2noise']}W/{len(gv['core_regressions'])}R"
            + ("" if gv["big_ok"] else "/BIG"))
        rows.append((d.name, pv, n_done, cells, gate, gv))
    # sort: full-7 pass/fail first, then wins desc, then name
    rows.sort(key=lambda r: (-int(r[5]["pass"]), -r[5]["core_wins_gt_2noise"],
                             -r[2], r[0]))
    for nm, pv, n_done, cells, gate, gv in rows:
        lines.append(f"| {nm.replace('cand_', '')} | {pv} | "
                     + " | ".join(cells) + f" | {gate} ({n_done}/7) |")
    lines.append("")
    lines.append("Values are phase-D val metrics: cls val AUROC (higher "
                 "better), reg val MAE raw units (lower better). "
                 "Parentheses = quality-signed delta vs identity.")
    (WSP / "search_log.md").write_text("\n".join(lines) + "\n")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def cmd_calibrate(args):
    rows = [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]
    cal = calibrate_from_rows(rows)
    WSP.mkdir(parents=True, exist_ok=True)
    (WSP / "noise_calibration.json").write_text(json.dumps(cal, indent=1))
    for b, c in cal.items():
        print(f"{b:42s} {c['metric']:10s} n={c['n']} mean={c['mean']:.4f} "
              f"std={c['std']:.5f} 2x={2 * c['std']:.5f}")
    return 0


def cmd_fitmaps(args):
    fit_maps()
    return 0


def cmd_materialize(args):
    params = json.loads(Path(args.params).read_text()) if args.params \
        else json.loads(args.params_json)
    sd = torch.load(BASE_CKPT, map_location="cpu", weights_only=True)
    maps = None
    if "e3" in params or "e4" in params:
        maps = dict(np.load(WSP / "fitmaps.npz", allow_pickle=True))
    out = materialize_delta(sd, params, maps)
    stats = out.pop("_edit_stats", {})
    name = cand_name(args.iter, args.name)
    pth = WSP / f"{name}.pt"
    WSP.mkdir(parents=True, exist_ok=True)
    torch.save({k: v for k, v in out.items() if torch.is_tensor(v)}, pth)
    sha_pt = sha256_file(pth)
    # strict-load verification
    from chemprop.nn import BondMessagePassing
    enc = BondMessagePassing(d_v=D_V, d_e=D_E, d_h=D_H, depth=DEPTH, bias=False)
    enc.load_state_dict(torch.load(pth, map_location="cpu",
                                   weights_only=True), strict=True)
    delta_sha = hashlib.sha256()
    for k in sd:
        d = (out[k] - sd[k]).numpy().tobytes()
        delta_sha.update(k.encode())
        delta_sha.update(d)
    meta = {"name": name, "iter": args.iter, "params": params,
            "base": str(BASE_CKPT), "file": str(pth),
            "sha256": sha_pt, "delta_sha256": delta_sha.hexdigest(),
            "edit_stats": stats}
    (WSP / f"{name}.params.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))
    return 0


def cmd_run(args):
    benches = PROXY_SETS[args.proxies]
    vals = run_eval(args.iter, args.name, benches)
    cal = json.loads((WSP / "noise_calibration.json").read_text())
    ident = read_eval(EVALS / "cand_000_identity")
    print(json.dumps(vals, indent=1))
    if set(vals) >= set(CORE):
        print(json.dumps(gate_verdict(cal, ident, vals), indent=1))
    build_report()
    return 0


def cmd_gate(args):
    cal = json.loads((WSP / "noise_calibration.json").read_text())
    ident = read_eval(EVALS / "cand_000_identity")
    name = cand_name(args.iter, args.name)
    cand = read_eval(EVALS / name)
    print(json.dumps(gate_verdict(cal, ident, cand), indent=1))
    return 0


def cmd_report(args):
    print(build_report())
    return 0


def cmd_record_cand(args):
    """Append the candidate-level summary row (section='wsp')."""
    import result_ledger
    name = cand_name(args.iter, args.name)
    meta = json.loads((WSP / f"{name}.params.json").read_text())
    result_ledger.record(
        source=f"wsp_candidate:{name}", benchmark="cand_" + name, seed=42,
        params={"ckpt": f"output/wsp/{name}.pt"},
        metrics={"sha256": meta["sha256"],
                 "delta_sha256": meta["delta_sha256"]},
        extra={"section": "wsp", "sweep_tag": f"wsp_{name.split('_')[1]}_{name.split('_', 2)[2]}",
               "edit_params": meta["params"], "edit_stats": meta["edit_stats"]})
    print("recorded", name)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("calibrate")
    sub.add_parser("fitmaps")
    m = sub.add_parser("materialize")
    m.add_argument("--iter", type=int, required=True)
    m.add_argument("--name", required=True)
    m.add_argument("--params", help="path to params JSON file")
    m.add_argument("--params-json", help="inline params JSON")
    r = sub.add_parser("run")
    r.add_argument("--iter", type=int, required=True)
    r.add_argument("--name", required=True)
    r.add_argument("--proxies", choices=list(PROXY_SETS), default="all7")
    g = sub.add_parser("gate")
    g.add_argument("--iter", type=int, required=True)
    g.add_argument("--name", required=True)
    sub.add_parser("report")
    c = sub.add_parser("record-cand")
    c.add_argument("--iter", type=int, required=True)
    c.add_argument("--name", required=True)
    args = ap.parse_args()
    return {"calibrate": cmd_calibrate, "fitmaps": cmd_fitmaps,
            "materialize": cmd_materialize, "run": cmd_run, "gate": cmd_gate,
            "report": cmd_report, "record-cand": cmd_record_cand}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
