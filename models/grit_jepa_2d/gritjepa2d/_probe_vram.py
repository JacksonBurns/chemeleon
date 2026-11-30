# Copyright (c) 2026 Jackson Burns. MIT license.
"""P1 VRAM probe: full GRITJEPA step (2 online ctx encoders + EMA target
forward + GRIT predictor + dual-MSE backward) at bs 256 fp16, with and
without activation checkpointing. 3 steps each, reports peak allocated.

Run: ~/miniforge3/envs/chemeleon/bin/python gritjepa2d/_probe_vram.py \
       > output/p1_probe/console.log 2>&1
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent))
sys.path.insert(0, str(_HERE.parent.parent / "atomjepa_2d"))

import torch
from atomjepa2d.data import collate_fn
from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer
from gritjepa2d.config import GRITConfig
from gritjepa2d.model import GRITJEPA
from atomjepa2d.train import move_batch

CORPUS = "/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles"


def main():
    assert torch.cuda.is_available(), "CUDA required"
    device = "cuda"
    torch.manual_seed(0)
    torch.set_float32_matmul_precision("high")
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True

    with open(CORPUS) as fh:
        smi = [next(fh).strip() for _ in range(256 * 4)]

    feat = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")
    t0 = time.perf_counter()
    batches = [move_batch(collate_fn(smi[i * 256:(i + 1) * 256]), device)
               for i in range(4)]
    print(f"collate 4 x bs256 (CPU, main process): {time.perf_counter() - t0:.1f} s")

    for ckpt_on in (False, True):
        cfg = GRITConfig(grad_checkpoint=ckpt_on)
        model = GRITJEPA(cfg).to(device)
        model.refresh_param_cache()
        params = list(model.encoder.parameters()) + list(model.predictor.parameters())
        opt = torch.optim.AdamW(params, lr=1e-4, weight_decay=0.04)
        scaler = torch.amp.GradScaler(device, enabled=True, init_scale=4096.0)
        model.train()
        torch.cuda.reset_peak_memory_stats()
        losses, t0 = [], time.perf_counter()
        ok, err = True, ""
        try:
            for b in batches:
                opt.zero_grad(set_to_none=True)
                with torch.amp.autocast(device, dtype=torch.float16):
                    loss, _ = model(b)
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                tn = torch.nn.utils.clip_grad_norm_(params, 100.0)
                scaler.step(opt)
                scaler.update()
                model.ema(0.999)
                losses.append(float(loss.detach()))
                del loss, tn
        except torch.cuda.OutOfMemoryError as e:
            ok, err = False, str(e).splitlines()[0]
        dt = time.perf_counter() - t0
        pk = torch.cuda.max_memory_allocated() / 2**20
        free, total = torch.cuda.mem_get_info()
        print(f"grad_checkpoint={ckpt_on}: ok={ok} peak_allocated={pk:.0f} MiB "
              f"free_now={free/2**20:.0f}/{total/2**20:.0f} MiB "
              f"3 steps in {dt:.1f}s -> {3/dt:.2f} steps/s "
              f"losses={['%.4f' % l for l in losses]} {err}")
        del model, opt, scaler, params
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
