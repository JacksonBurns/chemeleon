# Copyright (c) 2026 Jackson Burns. MIT license.
"""Atom-JEPA-2D pretraining loop (plain torch, no Lightning).

Optimization follows the paper (Appendix G.1) with DESIGN.md overrides:
AdamW, lr 2.42e-4 @ bs 128 linear-scaled to the actual bs, wd 0.04 const,
cosine schedule + 15% linear warmup, grad-clip norm 100, EMA tau 0.995->1.0
linear, bf16 autocast on encoder/predictor forwards (metrics fp32),
symmetric directions, L = lambda_sub*L_sub + lambda_atom*L_atom.

Checkpoints:
  * encoder_step<N>.pt  — pure BondMessagePassing state_dict (phase-C load)
  * latest.pt           — full resumable train_state
RankMe / alpha-ReQ on the pooled target-encoder reps every 4000 steps; loss
every 100 steps; both to a jsonl + text log (flushed).
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import torch

from atomjepa2d.data import make_loader
from atomjepa2d.metrics import alpha_req, rankme
from atomjepa2d.model import (EMA_TAU_END, EMA_TAU_START, D_E, D_H, D_V, DEPTH,
                              PRED_D_H, PRED_DEPTH, JEPA2D, cosine_lr,
                              linear_schedule)

TRAIN_FILE = "/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles"
# bs 256 x 684k steps ~= 175M samples ~= 9.2 epochs over 18.94M
# (paper's 1.364M x 128 sample budget)
DEFAULT_STEPS = 684_000
DEFAULT_BS = 256
BASE_LR_AT_BS128 = 2.42e-4
GRAD_CLIP = 100.0
WARMUP_FRAC = 0.15
WEIGHT_DECAY = 0.04
LOG_EVERY = 100
METRIC_EVERY = 4000  # overridable via --metric-every (smoke runs use ~100)


# --------------------------------------------------------------------------- #
def move_batch(batch: dict, device: str | torch.device) -> dict:
    from chemprop.featurizers import BatchCuikMolGraph
    out = {}
    for k, v in batch.items():
        if isinstance(v, BatchCuikMolGraph):
            v = BatchCuikMolGraph(V=v.V.to(device), E=v.E.to(device),
                                  edge_index=v.edge_index.to(device),
                                  rev_edge_index=v.rev_edge_index.to(device),
                                  batch=v.batch.to(device))
        elif torch.is_tensor(v):
            v = v.to(device, non_blocking=True)
        out[k] = v
    return out


class TextLog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, "a")

    def __call__(self, msg: str) -> None:
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
        print(line, flush=True)
        self.fh.write(line + "\n")
        self.fh.flush()
        os.fsync(self.fh.fileno())


# --------------------------------------------------------------------------- #
def save_checkpoints(model: JEPA2D, outdir: Path, step: int) -> None:
    # bare BondMessagePassing state_dict (keys W_i.*, W_h.*, W_o.*): the
    # encoder submodule carries NO prefix, so this is a state_dict identity
    # for chemprop 2.3.1 BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6,
    # bias=False) -- phase C loads it directly.
    torch.save({k: v.cpu().clone() for k, v in model.encoder.state_dict().items()},
               outdir / f"encoder_step{step}.pt")


def save_state(model: JEPA2D, opt, scaler, step: int, outdir: Path, cfg: dict,
               n_skipped: int, n_samples: int) -> None:
    st = {
        "online": model.encoder.state_dict(),
        "target": model.target_encoder.state_dict(),
        "predictor": model.predictor.state_dict(),
        "optimizer": opt.state_dict(),
        "scaler": scaler.state_dict(),
        "step": step,
        "cfg": cfg,
        "n_skipped": n_skipped,
        "n_samples": n_samples,
        "torch_rng_state": torch.get_rng_state(),
        "cuda_rng_state": (torch.cuda.get_rng_state_all()
                           if torch.cuda.is_available() else None),
    }
    torch.save(st, outdir / "latest.pt")


def load_state(model: JEPA2D, opt, scaler, path: Path, device) -> tuple[int, int, int]:
    rs = torch.load(path, map_location=device, weights_only=False)
    model.encoder.load_state_dict(rs["online"])
    model.target_encoder.load_state_dict(rs["target"])
    model.predictor.load_state_dict(rs["predictor"])
    opt.load_state_dict(rs["optimizer"])
    if "scaler" in rs:
        try:
            scaler.load_state_dict(rs["scaler"])
        except Exception:
            pass  # scaler disabled (bf16/fp32) or old-format state: keep fresh
    torch.set_rng_state(rs["torch_rng_state"].cpu())
    if rs.get("cuda_rng_state") is not None and torch.cuda.is_available():
        torch.cuda.set_rng_state_all([s.cpu() for s in rs["cuda_rng_state"]])
    model.refresh_param_cache()
    return int(rs["step"]), int(rs.get("n_skipped", 0)), int(rs.get("n_samples", 0))


# --------------------------------------------------------------------------- #
def train(args) -> None:
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        torch.set_float32_matmul_precision("high")
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    log = TextLog(outdir / "train_log.txt")
    jsonl = open(outdir / "metrics.jsonl", "a")

    def jline(d: dict) -> None:
        jsonl.write(json.dumps(d) + "\n")
        jsonl.flush()

    use_atom = args.lambda_atom > 0.0
    use_sub = args.lambda_sub > 0.0
    if not (use_atom or use_sub):
        raise ValueError("both objectives disabled")

    lr = args.lr if args.lr > 0 else BASE_LR_AT_BS128 * args.batch_size / 128.0
    warmup = int(WARMUP_FRAC * args.steps)

    log(f"start: device={device} bs={args.batch_size} steps={args.steps} "
        f"lr={lr:.3e} warmup={warmup} recipe_b={args.p_recipe_b} "
        f"lam_atom={args.lambda_atom} lam_sub={args.lambda_sub} seed={args.seed} "
        f"smiles_limit={args.smiles_limit}")

    model = JEPA2D(d_v=D_V, d_e=D_E, d_h=D_H, depth=DEPTH,
                   pred_d_h=PRED_D_H, pred_depth=PRED_DEPTH).to(device)
    model.refresh_param_cache()
    n_online = sum(p.numel() for p in model.encoder.parameters())
    n_pred = sum(p.numel() for p in model.predictor.parameters())
    log(f"params: online={n_online/1e6:.2f}M predictor={n_pred/1e6:.2f}M")

    params = list(model.encoder.parameters()) + list(model.predictor.parameters())
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=WEIGHT_DECAY,
                            betas=(0.9, 0.999), eps=1e-8)
    # fp16 needs loss scaling; bf16/fp32 run with an always-disabled scaler
    # (identical code path).
    scaler = torch.amp.GradScaler(
        device, enabled=(device.startswith("cuda") and args.dtype == "fp16"))

    shuffle_gen = None
    if args.shuffle_targets:
        shuffle_gen = (torch.Generator(device=device).manual_seed(args.seed + 1234)
                       if device.startswith("cuda") else None)
        log(f"SHUFFLED-TARGET control arm: EMA target atom features globally "
          f"permuted per step (seed+1234 generator); signal destroyed, stats preserved")

    start_step = 0
    n_skipped = 0
    n_samples = 0
    if args.resume:
        p = outdir / "latest.pt"
        if p.exists():
            start_step, n_skipped, n_samples = load_state(model, opt, scaler, p, device)
            log(f"RESUMED from {p} at step {start_step} "
                f"(n_skipped={n_skipped}, n_samples={n_samples})")
        else:
            log(f"resume=true but {p} missing; starting fresh")

    if args.smiles_limit:
        # smoke: deterministic head subset of the corpus
        head = outdir / f"smoke_head_{args.smiles_limit}.smiles"
        if not head.exists():
            with open(args.data, "r") as fin, open(head, "w") as fout:
                for i, line in enumerate(fin):
                    if i >= args.smiles_limit:
                        break
                    fout.write(line)
            log(f"wrote head subset {head}")
        data_path = str(head)
        shuffle = False
    else:
        data_path = args.data
        shuffle = True

    loader = make_loader(data_path, args.batch_size, args.num_workers,
                         seed=args.seed, p_recipe_b=args.p_recipe_b,
                         shuffle=shuffle)

    if args.wandb:
        import wandb
        wandb.init(project="atomjepa2d", name=args.run_name,
                   config=vars(args))

    model.train()
    step = start_step
    running = 0.0
    t_last = time.perf_counter()
    steps_last = 0

    it = iter(loader)
    while step < args.steps:
        try:
            batch = next(it)
        except StopIteration:
            it = iter(loader)
            batch = next(it)
        n_skipped += int(batch.get("n_skipped", 0))
        n_samples += int(batch["n_graphs"])
        batch = move_batch(batch, device)

        lr_now = cosine_lr(step, args.steps, lr, warmup)
        tau = linear_schedule(step, args.steps, EMA_TAU_START, EMA_TAU_END)
        for pg in opt.param_groups:
            pg["lr"] = lr_now

        amp_on = device.startswith("cuda") and args.dtype in ("bf16", "fp16")
        amp_dtype = torch.bfloat16 if args.dtype == "bf16" else torch.float16
        with torch.amp.autocast(device, dtype=amp_dtype, enabled=amp_on):
            loss, parts = model(batch, lambda_atom=args.lambda_atom,
                                lambda_sub=args.lambda_sub,
                                lambda_global=args.lambda_global,
                                use_atom=use_atom, use_sub=use_sub,
                                shuffle_targets=args.shuffle_targets,
                                generator=shuffle_gen)

        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(params, GRAD_CLIP)
        scaler.step(opt)
        scaler.update()
        model.ema(tau)

        running += float(loss.detach().item())
        step += 1

        if step % LOG_EVERY == 0:
            now = time.perf_counter()
            dt = now - t_last
            sps = (step - steps_last) / max(dt, 1e-9)
            mean_loss = running / LOG_EVERY
            running = 0.0
            t_last = now
            steps_last = step
            rec = {"step": step, "loss": mean_loss,
                   "L_sub": float(parts["L_sub"]),
                   "L_atom": float(parts["L_atom"]),
                   "lr": lr_now, "tau": tau, "steps_per_s": round(sps, 3),
                   "mol_s": round(sps * args.batch_size, 1),
                   "n_skipped": n_skipped, "n_samples": n_samples,
                   "peak_gb": (round(torch.cuda.max_memory_allocated() / 1e9, 2)
                               if device.startswith("cuda") else None)}
            if step % args.metric_every == 0:
                with torch.no_grad():
                    rep = parts["target_rep"].float()
                    rm = rankme(rep)
                    ar = alpha_req(rep)
                rec["rankme"] = rm
                rec["alpha_req"] = ar
            v = " ".join(f"{k}={x}" for k, x in rec.items()
                         if isinstance(x, (int, float, str)))
            log(f"[step {step}/{args.steps}] {v}")
            jline(rec)
            if args.wandb:
                import wandb
                wandb.log(rec, step=step)

        if step % args.ckpt_every == 0 and step > start_step:
            save_checkpoints(model, outdir, step)
            save_state(model, opt, scaler, step, outdir, vars(args), n_skipped, n_samples)
            log(f"checkpointed at step {step} (encoder_step{step}.pt + latest.pt)")

    # final
    save_checkpoints(model, outdir, step)
    save_state(model, opt, scaler, step, outdir, vars(args), n_skipped, n_samples)
    skip_rate = n_skipped / max(1, n_samples + n_skipped)
    log(f"DONE step={step} samples={n_samples} skipped={n_skipped} "
        f"skip_rate={skip_rate:.5f}")
    jline({"event": "done", "step": step, "samples": n_samples,
           "skipped": n_skipped, "skip_rate": skip_rate})
    jsonl.close()
    if args.wandb:
        import wandb
        wandb.finish()


# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=TRAIN_FILE)
    ap.add_argument("--smiles-limit", type=int, default=0,
                    help="use the head of the file (smoke); 0 = full stream")
    ap.add_argument("--outdir", default=str(Path(__file__).resolve().parent.parent
                                            / "output" / "pretrain_joint"))
    ap.add_argument("--run-name", default="atomjepa2d_joint")
    ap.add_argument("--steps", type=int, default=DEFAULT_STEPS)
    ap.add_argument("--batch-size", type=int, default=DEFAULT_BS)
    ap.add_argument("--lr", type=float, default=0.0,
                    help="0 = 2.42e-4 linear-scaled from bs 128")
    ap.add_argument("--num-workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dtype", choices=["bf16", "fp16", "fp32"], default="bf16",
                    help="autocast dtype; fp16 uses a GradScaler and is ~3-5x "
                         "faster than emulated bf16 on Turing (RTX 6000)")
    ap.add_argument("--p-recipe-b", type=float, default=0.0,
                    help="fraction of samples using recipe B patches (proxy shoot-out)")
    ap.add_argument("--lambda-atom", type=float, default=1.0)
    ap.add_argument("--lambda-sub", type=float, default=1.0)
    ap.add_argument("--lambda-global", type=float, default=0.0,
                    help="v2: molecule-level JEPA weight (student pooled "
                         "context -> teacher pooled full-graph embedding); "
                         "0 disables = v1 objective exactly")
    ap.add_argument("--shuffle-targets", action="store_true",
                    help="rigor control: globally permute EMA target atom "
                         "features each step (destroys signal, preserves "
                         "feature statistics)")
    ap.add_argument("--ckpt-every", type=int, default=100_000)
    ap.add_argument("--metric-every", type=int, default=METRIC_EVERY)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--wandb", action="store_true", help="enable wandb (off by default)")
    args = ap.parse_args()
    train(args)


if __name__ == "__main__":
    main()
