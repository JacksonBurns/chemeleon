# Copyright (c) 2026 Jackson Burns. MIT license.
"""P0 GPU smoke: 20 fwd+bwd steps at bs 64 (real corpus molecules, CPU
featurization), then batch-size probes 128/192/256 (OOM y/n + max feasible).

Throughput probe only — the loss is a dummy surrogate (mean squared node
activation), NOT the JEPA objective (that lands in P3). Purpose: measure
steps/s, peak VRAM, and feasibility of the target bs 256 at d_h=720/L=10.

Run:  cd ~/chemeleon-working/models/grit_jepa_2d
      ~/miniforge3/envs/chemeleon/bin/python gritjepa2d/_smoke.py \
          > output/smoke_p0/console.log 2>&1
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent))

from gritjepa2d.config import GRITConfig
from gritjepa2d.grit import GRITEncoder

CORPUS = "/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles"


def get_batch(featurizer, smiles):
    return featurizer(list(smiles))


def move(bmg, device):
    for f in ("V", "E", "edge_index", "rev_edge_index", "batch"):
        setattr(bmg, f, getattr(bmg, f).to(device))
    return bmg


def main():
    assert torch.cuda.is_available(), "CUDA required for the smoke"
    device = "cuda"
    torch.manual_seed(0)

    from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer
    feat = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")

    with open(CORPUS) as fh:
        pool = [next(fh).strip() for _ in range(512)]

    cfg = GRITConfig()
    model = GRITEncoder(cfg).to(device)
    nparam = sum(p.numel() for p in model.parameters())
    print(f"params: {nparam:,}")

    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)

    def step_batch(bmg):
        model.train()
        opt.zero_grad(set_to_none=True)
        x = model(bmg)
        loss = x.pow(2).mean()          # dummy surrogate (throughput probe)
        loss.backward()
        opt.step()
        return float(loss.detach())

    # ---- 20 steps @ bs 64 ---- #
    bs = 64
    losses = []
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    for i in range(20):
        s = pool[(i * bs) % len(pool):(i * bs) % len(pool) + bs]
        if len(s) < bs:                       # wrap-around slice
            s = s + pool[:bs - len(s)]
        bmg = move(get_batch(feat, s), device)
        losses.append(step_batch(bmg))
    dt = time.perf_counter() - t0
    peak = torch.cuda.max_memory_allocated() / 2**20
    print(f"bs={bs}: 20 steps in {dt:.2f}s -> {20 / dt:.2f} steps/s")
    print(f"bs={bs}: peak torch.cuda.max_memory_allocated = {peak:.1f} MiB")
    print(f"bs={bs}: loss start {losses[0]:.6f} -> end {losses[-1]:.6f} "
          f"(min {min(losses):.6f}, max {max(losses):.6f})")
    print("loss trajectory:", " ".join(f"{l:.4f}" for l in losses))

    # ---- bs probes 128 / 192 / 256: fwd+bwd feasibility ---- #
    results = {}
    for probe in (128, 192, 256):
        bmg = move(get_batch(feat, pool[:probe]), device)
        ok = True
        err = ""
        try:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            step_batch(bmg)
            pk = torch.cuda.max_memory_allocated() / 2**20
            err = f"peak {pk:.0f} MiB"
        except torch.cuda.OutOfMemoryError as e:
            ok = False
            err = "OOM"
        results[probe] = (ok, err)
        print(f"probe bs={probe}: {'OK' if ok else 'FAIL'} ({err})")
        del bmg

    feasible = [p for p, (ok, _) in results.items() if ok]
    max_bs = max([bs] + feasible)
    print(f"max feasible bs probed: {max_bs}")

    # ---- throughput at the largest feasible bs (P3 planning) ---- #
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    n_steps = 5
    t0 = time.perf_counter()
    for i in range(n_steps):
        s = pool[(i * max_bs) % len(pool):(i * max_bs) % len(pool) + max_bs]
        if len(s) < max_bs:
            s = s + pool[:max_bs - len(s)]
        bmg = move(get_batch(feat, s), device)
        step_batch(bmg)
    dt = time.perf_counter() - t0
    pk = torch.cuda.max_memory_allocated() / 2**20
    print(f"bs={max_bs}: {n_steps} steps in {dt:.2f}s -> {n_steps / dt:.2f} "
          f"steps/s (peak {pk:.0f} MiB)")
    print("SMOKE_DONE")


if __name__ == "__main__":
    main()
