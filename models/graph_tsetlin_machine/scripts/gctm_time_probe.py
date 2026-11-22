#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""ConvolutionalTM timing + geometry probe (GCTM feasibility gate).

1) geometry: replicate Tools.c tm_encode in numpy and verify which grid
   cells land in which patch for NON-SQUARE images (stride semantics).
2) timing: fit 1-epoch cost at realistic grid sizes on the CPU, and
   memory of encoded_X, so the proxy plan (clauses x epochs x datasets)
   fits the 20-min budget.
Writes output/gctm/time_probe.json + prints flush lines.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "reference" / "pyTsetlinMachine"))

from pyTsetlinMachine.tm import MultiClassConvolutionalTsetlinMachine2D  # noqa: E402


def numpy_encode(X, patch, append_negated=True):
    """Reference replication of Tools.c:tm_encode for (n,H,W) uint8.

    Kernel: dim_x = X.shape[1] (used as the stride), dim_y = X.shape[2];
    patches iterate y over [0, dim_y-pw), x over [0, dim_x-ph) with
    image_pos = (y+py)*dim_x + (x+px). For a C-contiguous (n,H,W) array the
    memory stride is W, so the kernel's stride assumption (dim_x) is only
    correct when H == W. This reference implements the kernel formula
    verbatim on the FLATTENED array so we can see what the C code reads.
    """
    n, H, W = X.shape
    ph, pw = patch
    dim_x, dim_y = H, W
    flat = X.flatten()
    feats = ph * pw + (dim_x - ph) + (dim_y - pw)
    P = (dim_x - ph + 1) * (dim_y - pw + 1)
    out = np.zeros((n, P, feats * (2 if append_negated else 1)), dtype=np.uint8)
    for i in range(n):
        p = 0
        for y in range(dim_y - pw + 1):
            for x in range(dim_x - ph + 1):
                # y-coordinate literals
                for t in range(dim_y - pw):
                    if y > t:
                        out[i, p, t] = 1
                    elif append_negated:
                        out[i, p, feats + t] = 1
                base = (dim_y - pw)
                for t in range(dim_x - ph):
                    if x > t:
                        out[i, p, base + t] = 1
                    elif append_negated:
                        out[i, p, feats + base + t] = 1
                b2 = base + (dim_x - ph)
                for py in range(ph):
                    for px in range(ph):
                        v = flat[i * H * W + (y + py) * dim_x + (x + px)]
                        out[i, p, b2 + py * ph + px] = 1 if v == 1 else 0
                        if v != 1 and append_negated:
                            out[i, p, feats + b2 + py * ph + px] = 1
                p += 1
    return out


def patch_content_bits(X, patch, order="rowmajor"):
    """Numpy ground-truth: content bits of every sliding window."""
    n, H, W = X.shape
    ph, pw = patch
    wins = []
    if order == "true":
        for y in range(H - ph + 1):
            for x in range(W - pw + 1):
                wins.append(X[:, y:y + ph, x:x + pw].reshape(n, -1))
        return np.stack(wins, axis=1)
    # kernel order: outer y over [0,W-pw), inner x over [0,H-ph),
    # content = flat[(y+py)*H + (x+px)]
    flat = X.reshape(n, -1)
    for y in range(W - pw + 1):
        for x in range(H - ph + 1):
            idx = [(y + py) * H + (x + px) for py in range(ph) for px in range(pw)]
            wins.append(flat[:, idx])
    return np.stack(wins, axis=1)


def geometry_check():
    """Place a marker at (r0,c0); which patch windows contain it under the
    kernel's flat-index reading? Compare with numpy_encode on a non-square
    grid: find the patch index containing the positive content bit."""
    H, W, ph, pw = 6, 10, 2, 2
    X = np.zeros((1, H, W), dtype=np.uint8)
    r0, c0 = 3, 7
    X[0, r0, c0] = 1
    enc = numpy_encode(X, (ph, pw))
    # content bits start after the coord bits: feats_coord = (H-ph)+(W-pw)
    ncoord = (H - ph) + (W - pw)
    content = enc[0, :, ncoord:ncoord + ph * pw]
    hits = np.argwhere(content.sum(axis=1) > 0)[:, 0]
    # ground truth under the kernel's stride reading (dim_x=H as stride):
    flat_idx = r0 * W + c0  # memory offset in C-contiguous flatten
    # kernel reads flat[(y+py)*H + (x+px)] -> find (y,x) with that offset
    gt = []
    for y in range(W - pw + 1):
        for x in range(H - ph + 1):
            offs = [(y + py) * H + (x + px) for py in range(ph) for px in range(pw)]
            if flat_idx in offs:
                gt.append(y * (H - ph + 1) + x)
    ok = set(hits) == set(gt)
    msg = (f"non-square {H}x{W} marker at (r={r0},c={c0}): kernel sees patches "
           f"{sorted(set(hits))}, kernel-order predicted patches {sorted(gt)}")
    print("[probe] " + msg, flush=True)
    print(f"[probe] kernel-order match: {ok}", flush=True)
    return ok


def timing():
    rows = []
    cfgs = [
        # (n, S, filter, clauses)
        (303, 56, (2, 2), 500),
        (303, 64, (2, 2), 1000),
        (303, 92, (2, 2), 500),
        (3360, 64, (2, 2), 500),
        (3360, 64, (2, 2), 1000),
        (3360, 92, (2, 2), 500),
        (3360, 92, (2, 2), 1000),
        (3360, 92, (1, 2), 500),
    ]
    rng = np.random.default_rng(1)
    for n, S, fl, ecl in cfgs:
        X = rng.integers(0, 2, size=(n, S, S)).astype(np.uint8)
        Y = rng.integers(0, 2, size=n).astype(np.int32)
        np.random.seed(42)
        tm = MultiClassConvolutionalTsetlinMachine2D(
            ecl, 200 * 100, 2.0, fl, weighted_clauses=True,
            max_included_literals=8)
        t0 = time.time()
        tm.fit(X, Y, epochs=1)
        dt = time.time() - t0
        P = (S - fl[0] + 1) * (S - fl[1] + 1)
        feats = fl[0] * fl[1] + (S - fl[0]) + (S - fl[1])
        chunks = (2 * feats - 1) // 32 + 1
        mem_gb = n * P * chunks * 4 / 1e9
        t0 = time.time()
        tr = tm.transform(X, inverted=False)
        dtr = time.time() - t0
        row = dict(n=n, S=S, filt=list(fl), clauses=ecl, epoch_s=round(dt, 2),
                   epochs25_s=round(dt * 25, 1), P=P, chunks=chunks,
                   enc_gb=round(mem_gb, 2), transform_s=round(dtr, 2),
                   fire_rate=round(float(tr.mean()), 4))
        rows.append(row)
        print("[probe] " + json.dumps(row), flush=True)
        del X, Y, tm
    Path("output/gctm").mkdir(parents=True, exist_ok=True)
    with open("output/gctm/time_probe.json", "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    geometry_check()
    timing()
