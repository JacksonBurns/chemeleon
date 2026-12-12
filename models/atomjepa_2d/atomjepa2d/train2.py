# Copyright (c) 2026 Jackson Burns. MIT license.
"""Chemprop-JEPA-BIO stage-2: supervised PCBA multitask + JEPA continued
pretraining on the 2D D-MPNN.

Port of ``~/src/atom-jepa/pretraining/train2.py`` (conf/pretrain2.yaml) to
``atomjepa2d``:

    L = jepa_weight * L_jepa  +  supervised.weight * L_uw

* ``L_jepa`` — the stage-1 objective, unchanged (symmetric, lambda_atom =
  lambda_sub = 1, paper eq. 5 MSE; ``model.JEPA2D.forward``).
* ``L_uw``   — supervised multi-task head on the FULL molecule (online encoder
  node features -> attention pooling -> Linear(2048, 1089) -> masked focal
  loss per task -> uncertainty weighting): ``supervised2d.py``.

Initialization (stage-1 artifacts):
* encoder           <- ``output/pretrain_joint/encoder_step684000.pt``
                       (pure BondMessagePassing state_dict, strict=True)
* predictor         <- ``output/pretrain_joint/latest.pt``["predictor"] (strict)
* EMA target        <- ``output/pretrain_joint/latest.pt``["target"] (strict)
* supervised head / UW: random init (upstream: "The supervised head always
  starts from random init").

LR arithmetic (mirrors conf/data/pcba.yaml, sqrt-scaling rule)
--------------------------------------------------------------
Atom-JEPA-Bio ran 32 GPUs x bs 32 = global batch 1024 with
``lr = 7e-5 * sqrt(32) = 3.9598e-4``: the base 7e-5 is stated at per-GPU
batch 32, and the batch is scaled by sqrt(world_size) = sqrt(32).
Our global batch is 256 on one GPU, i.e. batch factor 256/32 = 8:

    lr = 7e-5 * sqrt(256/32) = 7e-5 * sqrt(8) = 1.9799e-4   (bs 256)

(Their per-GPU lr at bs 32 is 7e-5; the same sqrt rule applied to OUR batch
gives 1.9799e-4. 7e-5*sqrt(32) is the peak at global 1024; at global 256 the
sqrt-scaled peak is 1.9799e-4, NOT 1.12e-3 — 1.12e-3 would be linear
scaling.) ``--lr 0`` computes exactly this from ``--batch-size``.

Other mirrored defaults (conf/pretrain2.yaml): epochs 10, warmup 15% linear
then cosine, grad_clip 100, weight_decay 0.04 (start == end), EMA tau
0.998 -> 1.0 linear, symmetric JEPA, graph/tgt-atom weights 1/1,
jepa_weight 1.0, supervised weight 10.0, focal gamma 2.0 / alpha 0.25,
uw_init -0.5, uw_mask_absent true, uw_reduction mean,
predictor_warmup_steps 1000 (encoder frozen for the first 1000 steps; the
encoder LR gets its own warmup+cosine over the remaining steps).

Precision: Turing (RTX 6000, sm_75) has no native bf16 MMA — torch emulates
it ~4.3x slower (phase-B smoke), so stage 2 runs fp16 autocast + GradScaler
(the yaml's ``amp: true, amp_dtype: bfloat16`` intent on Ampere+ hardware;
"only float16 actually scales" per the yaml comment).

MINI GATE (pre-registered — fixed, no gate-tuning after results):
  proxies (seed 42, max-epochs 20, frozen family config, driver defaults):
    polaris/pkis2-ret-wt-cls-v2, tdcommons/pgp-broccatelli, tdcommons/ames,
    MACE CHEMBL1862_Ki, CHEMBL4005_Ki, tdcommons/herg
  metric: phase-D val convention (cls val_auroc higher-better, reg val_mae
  lower-better). bio-mini (100k mols, 5000 steps, seed 42) vs the ego-684k
  baseline ckpt (output/pretrain_joint/encoder_step684000.pt), identical
  protocol.
  PASS iff bio-mini beats ego on >= 2 of the 6 by MORE THAN 2x the per-proxy
  seed-noise sigma:
      sigma(herg)   = 0.0220  (ckpt_axis noise_calibration.json, 7 ckpts)
      sigma(ames)   = 0.0055  (phase-E 5-seed per-seed std, joint_full)
      sigma(1862)   = 0.0217  (phase-E 5-seed per-seed std)
      sigma(4005)   = 0.0321  (phase-E 5-seed per-seed std)
      sigma(pkis2)  = 0.0860  (phase-E 5-seed per-seed std)
      sigma(pgp)    = 0.0300  (phase-E 5-seed per-seed std)
  2-sigma thresholds: herg 0.0439, ames 0.0110, 1862 0.0434, 4005 0.0642,
  pkis2 0.1719, pgp 0.0599. Arithmetic in scripts/bio_mini_gate.py; report
  in STATUS.md phase IV. On PASS: launch FULL (1,337,298 mols, 10 epochs =
  52,300 steps @ bs 256, seed 42). On FAIL: do NOT launch full.

Checkpoints (ours, ckpt_axis-style): every ``--ckpt-every`` (5000):
``encoder_step<N>.pt`` (pure chemprop BondMessagePassing state_dict — loads
strict into JEPAMP/phase-C driver, identity verified in tests) +
``head_step<N>.pt`` (supervised head + UW) + ``latest.pt`` (full resumable
train state incl. optimizer/scaler/RNG/step). ``--resume`` reloads latest.pt.

rankme/alpha_req every ``--metric-every`` (4000) on the pooled target reps
(stage-1 convention). Ledger section="pretrain_bio" summary row at exit.
Logs: train_log.txt + metrics.jsonl, flushed per line (single-GPU workflow).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

from atomjepa2d.model import (D_E, D_H, D_V, DEPTH, EMA_TAU_END, PRED_D_H,
                              PRED_DEPTH, JEPA2D, cosine_lr, linear_schedule)
from atomjepa2d.bio2d import K_PCBA, make_bio2d_loader, move_batch
from atomjepa2d.metrics import alpha_req, rankme
from atomjepa2d.supervised2d import (SupervisedHead2D, UncertaintyWeighting,
                                     evaluate_supervised_2d, focal_loss_per_task)

# ---- corpus ----------------------------------------------------------------
import os as _os
BIO_DIR = _os.environ.get("AJ_BIO_DIR", "/home/jwburns/pciedisk/pcba/bio2d")
TRAIN_SMILES = f"{BIO_DIR}/train.smiles"
TRAIN_LABELS = f"{BIO_DIR}/labels_train.npy"
VAL_SMILES = f"{BIO_DIR}/val.smiles"
VAL_LABELS = f"{BIO_DIR}/labels_val.npy"

# ---- stage-1 artifacts -------------------------------------------------------
STAGE1_ENCODER = "output/pretrain_joint/encoder_step684000.pt"
STAGE1_STATE = "output/pretrain_joint/latest.pt"

# ---- stage-2 recipe (conf/pretrain2.yaml + conf/data/pcba.yaml) ------------
BASE_LR_AT_BS32 = 7e-5            # the yaml's unscaled base, stated at bs 32/GPU
STAGE1_EMA_TAU_START = 0.998      # pretrain2.yaml optim.ema_tau_start (stage 2)
STAGE1_EMA_TAU_END = 1.0
WEIGHT_DECAY = 0.04               # weight_decay_start == end
WARMUP_FRAC = 0.15
GRAD_CLIP = 100.0
JEPA_WEIGHT = 1.0
SUP_WEIGHT = 10.0                 # supervised.weight
FOCAL_GAMMA = 2.0
FOCAL_ALPHA = 0.25
UW_INIT = -0.5
POOL_HEADS = 8
PREDICTOR_WARMUP_STEPS = 1000     # encoder frozen; predictor+head train
EPOCHS = 10
BS = 256
N_TRAIN = 1_337_298               # audit.json; 10 epochs @ bs256 = 52,238 steps
LOG_EVERY = 100
METRIC_EVERY = 4000


def stage2_lr(batch_size: int) -> float:
    """sqrt-scaling rule of conf/data/pcba.yaml: 7e-5 stated at bs 32.
    Their global 1024 = 32x32 -> 7e-5*sqrt(32) = 3.96e-4. Ours: bs 256 ->
    7e-5*sqrt(256/32) = 7e-5*sqrt(8) = 1.979899e-4."""
    return BASE_LR_AT_BS32 * math.sqrt(batch_size / 32.0)


class TextLog:
    """Stage-2 log: same flushed-line discipline as train.py (imported lazily
    to keep this module torch-light for tests)."""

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


def build_model_from_stage1(enc_ckpt: str, state_ckpt: str, device: str,
                            log: TextLog) -> JEPA2D:
    """Strict inits: encoder from encoder_step684000.pt, predictor + EMA
    target from stage-1 latest.pt (schema: online/target/predictor/optimizer/
    scaler/step/cfg/n_skipped/n_samples/rng)."""
    model = JEPA2D(d_v=D_V, d_e=D_E, d_h=D_H, depth=DEPTH,
                   pred_d_h=PRED_D_H, pred_depth=PRED_DEPTH).to(device)
    enc_sd = torch.load(enc_ckpt, map_location="cpu", weights_only=True)
    model.encoder.load_state_dict(enc_sd, strict=True)
    rs = torch.load(state_ckpt, map_location="cpu", weights_only=False)
    model.predictor.load_state_dict(rs["predictor"], strict=True)
    model.target_encoder.load_state_dict(rs["target"], strict=True)
    for p in model.target_encoder.parameters():
        p.requires_grad_(False)
    model.target_encoder.eval()
    model.refresh_param_cache()
    log(f"stage-1 init STRICT: encoder<={enc_ckpt} ({len(enc_sd)} tensors), "
        f"predictor+EMA-target<={state_ckpt} (step {rs['step']})")
    return model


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

    lr = args.lr if args.lr > 0 else stage2_lr(args.batch_size)
    warmup = int(WARMUP_FRAC * args.steps)
    unfreeze = min(int(args.predictor_warmup_steps), args.steps - 1)
    enc_warmup = int(WARMUP_FRAC * (args.steps - unfreeze))
    lr_enc = lr * args.encoder_lr_scale
    log(f"start stage2: device={device} bs={args.batch_size} steps={args.steps} "
        f"lr={lr:.6e} (= 7e-5*sqrt({args.batch_size}/32)) warmup={warmup} "
        f"unfreeze={unfreeze} enc_lr={lr_enc:.6e} wd={WEIGHT_DECAY} "
        f"sup_weight={args.sup_weight} jepa_weight={JEPA_WEIGHT} "
        f"focal(g={FOCAL_GAMMA},a={FOCAL_ALPHA}) uw(init={UW_INIT},mask_absent,"
        f"mean) seed={args.seed} smiles_limit={args.smiles_limit} dtype={args.dtype}")

    model = build_model_from_stage1(args.encoder_ckpt, args.state_ckpt, device, log)
    head = SupervisedHead2D(D_H, args.num_tasks, pool_heads=POOL_HEADS,
                            pool_dropout=0.0).to(device)
    uw = UncertaintyWeighting(args.num_tasks, init=UW_INIT, mask_absent=True,
                              reduction="mean").to(device)
    n_head = sum(p.numel() for p in head.parameters())
    log(f"supervised: {args.num_tasks} tasks, pool heads {POOL_HEADS} (dim {D_H}), "
        f"Linear({D_H}, {args.num_tasks}), head params={n_head/1e6:.2f}M")

    # param groups (upstream): encoder, heads (predictor+sup head), uw (no decay)
    enc_params = list(model.encoder.parameters())
    head_params = list(model.predictor.parameters()) + list(head.parameters())
    uw_params = list(uw.parameters())
    opt = torch.optim.AdamW(
        [{"name": "encoder", "params": enc_params},
         {"name": "heads", "params": head_params},
         {"name": "uw", "params": uw_params, "no_decay": True}],
        lr=lr, weight_decay=WEIGHT_DECAY, betas=(0.9, 0.999), eps=1e-8)
    all_params = enc_params + head_params + uw_params
    scaler = torch.amp.GradScaler(device, enabled=(device.startswith("cuda")
                                                   and args.dtype == "fp16"))

    # data
    train_loader = make_bio2d_loader(
        args.data, args.labels, args.batch_size, args.num_workers,
        seed=args.seed, p_recipe_b=args.p_recipe_b,
        limit=(args.smiles_limit or 0), shuffle=not args.smiles_limit,
        drop_last=True)
    val_loader = None
    if args.eval_every and not args.no_val:
        val_loader = make_bio2d_loader(
            args.val_data, args.val_labels, args.val_batch_size,
            args.val_workers, seed=args.seed, full_only=True,
            shuffle=False, limit=args.val_limit, drop_last=False)

    start_step = 0
    n_skipped = 0
    n_samples = 0
    best_auroc = None
    if args.resume:
        p = outdir / "latest.pt"
        if p.exists():
            rs = torch.load(p, map_location=device, weights_only=False)
            model.encoder.load_state_dict(rs["online"])
            model.target_encoder.load_state_dict(rs["target"])
            model.predictor.load_state_dict(rs["predictor"])
            head.load_state_dict(rs["supervised_head"])
            uw.load_state_dict(rs["uw"])
            opt.load_state_dict(rs["optimizer"])
            try:
                scaler.load_state_dict(rs["scaler"])
            except Exception:
                pass
            torch.set_rng_state(rs["torch_rng_state"].cpu())
            if rs.get("cuda_rng_state") is not None and torch.cuda.is_available():
                torch.cuda.set_rng_state_all([s.cpu() for s in rs["cuda_rng_state"]])
            model.refresh_param_cache()
            start_step = int(rs["step"])
            n_skipped = int(rs.get("n_skipped", 0))
            n_samples = int(rs.get("n_samples", 0))
            best_auroc = rs.get("best_auroc")
            log(f"RESUMED from {p} at step {start_step}")
        else:
            log(f"resume=true but {p} missing; starting fresh")

    def lrs(step: int) -> dict:
        head_lr = cosine_lr(step, args.steps, lr, warmup)
        if step < unfreeze:
            return {"encoder": 0.0, "heads": head_lr, "uw": head_lr}
        return {"encoder": cosine_lr(step - unfreeze, args.steps - unfreeze,
                                     lr_enc, enc_warmup),
                "heads": head_lr, "uw": head_lr}

    def save(step: int, final: bool = False) -> None:
        enc_sd = {k: v.cpu().clone() for k, v in model.encoder.state_dict().items()}
        torch.save(enc_sd, outdir / f"encoder_step{step}.pt")
        torch.save({"supervised_head": {k: v.cpu().clone() for k, v in head.state_dict().items()},
                    "uw": {k: v.cpu().clone() for k, v in uw.state_dict().items()},
                    "num_tasks": args.num_tasks, "pool_heads": POOL_HEADS,
                    "dim": D_H, "step": step},
                   outdir / f"head_step{step}.pt")
        torch.save({
            "online": model.encoder.state_dict(),
            "target": model.target_encoder.state_dict(),
            "predictor": model.predictor.state_dict(),
            "supervised_head": head.state_dict(),
            "uw": uw.state_dict(),
            "optimizer": opt.state_dict(),
            "scaler": scaler.state_dict(),
            "step": step,
            "cfg": vars(args),
            "n_skipped": n_skipped,
            "n_samples": n_samples,
            "best_auroc": best_auroc,
            "torch_rng_state": torch.get_rng_state(),
            "cuda_rng_state": (torch.cuda.get_rng_state_all()
                               if torch.cuda.is_available() else None),
        }, outdir / "latest.pt")
        if final:
            torch.save({"supervised_head": head.state_dict(), "uw": uw.state_dict(),
                        "num_tasks": args.num_tasks, "pool_heads": POOL_HEADS,
                        "dim": D_H, "step": step},
                       outdir / "head_last.pt")

    def evaluate(step: int) -> dict:
        """Validation AUROC on held-out PCBA (full val is 158,749 mols;
        --val-limit caps the eval cost; smoke/mini cap it)."""
        nonlocal best_auroc
        if val_loader is None:
            return {}
        torch.cuda.empty_cache() if device.startswith("cuda") else None
        with torch.no_grad():
            metrics = evaluate_supervised_2d(
                model.encoder, head,
                (move_batch({k: v for k, v in b.items()
                             if k in ("full_obj", "y", "n_graphs")}, device)
                 for b in val_loader),
                device, gamma=FOCAL_GAMMA, alpha=FOCAL_ALPHA,
                min_positives=10)
        auroc = metrics.get("val/auroc_mean", float("nan"))
        log(f"[val] step {step}: auroc_mean={auroc:.4f} "
            f"auroc_median={metrics.get('val/auroc_median'):.4f} "
            f"focal={metrics.get('val/focal_loss'):.5f} "
            f"tasks={metrics.get('val/auroc_tasks')}")
        jline({"event": "val", "step": step, **{k: (None if (isinstance(v, float) and math.isnan(v)) else v)
                 for k, v in metrics.items()}})
        if not math.isnan(auroc) and (best_auroc is None or auroc > best_auroc):
            best_auroc = auroc
            torch.save({"supervised_head": head.state_dict(), "uw": uw.state_dict(),
                        "num_tasks": args.num_tasks, "pool_heads": POOL_HEADS,
                        "dim": D_H, "step": step, "val/auroc_mean": auroc},
                       outdir / "best_head.pt")
            torch.save({k: v.cpu().clone() for k, v in model.encoder.state_dict().items()},
                       outdir / "best_encoder.pt")
            log(f"[val] new best auroc_mean {auroc:.4f} -> best_encoder.pt/best_head.pt "
                f"(step {step})")
        model.train(); head.train()
        return metrics

    def ckpt_and_eval(step: int) -> None:
        save(step)
        log(f"checkpointed at step {step} (encoder_step{step}.pt + head_step + latest.pt)")
        if val_loader is not None and step % args.eval_every == 0:
            evaluate(step)

    model.train()
    head.train()
    step = start_step
    running = 0.0
    running_jepa = 0.0
    running_sup = 0.0
    t_last = time.perf_counter()
    steps_last = 0

    it = iter(train_loader)
    while step < args.steps:
        try:
            batch = next(it)
        except StopIteration:
            it = iter(train_loader)
            batch = next(it)
        n_skipped += int(batch.get("n_skipped", 0))
        n_samples += int(batch["n_graphs"])
        batch = move_batch(batch, device)

        lrs_now = lrs(step)
        for pg in opt.param_groups:
            pg["lr"] = lrs_now[pg["name"]]
            pg["weight_decay"] = 0.0 if pg.get("no_decay") else WEIGHT_DECAY
        tau = linear_schedule(step, args.steps, STAGE1_EMA_TAU_START, STAGE1_EMA_TAU_END)
        encoder_frozen = step < unfreeze

        amp_on = device.startswith("cuda") and args.dtype in ("bf16", "fp16")
        amp_dtype = torch.bfloat16 if args.dtype == "bf16" else torch.float16
        with torch.amp.autocast(device, dtype=amp_dtype, enabled=amp_on):
            # --- JEPA term (stage-1 objective, symmetric, lambda 1/1) --------
            with torch.set_grad_enabled(not encoder_frozen):
                jepa_loss, parts = model(batch, lambda_atom=1.0, lambda_sub=1.0,
                                         lambda_global=args.lambda_global,
                                         use_atom=True, use_sub=True)
            # --- supervised term: online encoder on the FULL molecule --------
            with torch.set_grad_enabled(not encoder_frozen):
                node = model.encoder(batch["full_obj"])
            logits = head(node, batch["full_obj"].batch, int(batch["n_graphs"]))
            task_losses, n_labels = focal_loss_per_task(
                logits, batch["y"], FOCAL_GAMMA, FOCAL_ALPHA)
            present = n_labels > 0
            sup_loss = uw(task_losses, present)
            loss = JEPA_WEIGHT * jepa_loss + args.sup_weight * sup_loss

        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        if encoder_frozen:
            for p in enc_params:
                p.grad = None
        if scaler.is_enabled():
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(all_params, GRAD_CLIP)
            scaler.step(opt)
            scaler.update()
        else:
            # CPU / fp32: the GradScaler is disabled (unscale_/step raise);
            # clip in plain fp32 and step the optimizer directly.
            torch.nn.utils.clip_grad_norm_(all_params, GRAD_CLIP)
            opt.step()
        model.ema(tau)

        running += float(loss.detach().item())
        running_jepa += float(jepa_loss.detach().item())
        running_sup += float(sup_loss.detach().item())
        step += 1

        if step % LOG_EVERY == 0:
            now = time.perf_counter()
            dt = now - t_last
            sps = (step - steps_last) / max(dt, 1e-9)
            rec = {"step": step,
                   "loss": running / LOG_EVERY,
                   "jepa_loss": running_jepa / LOG_EVERY,
                   "sup_loss": running_sup / LOG_EVERY,
                   "focal_mean": float(task_losses[present].mean().item()) if present.any() else None,
                   "uw_weighted_focal": float(uw.reduce(task_losses * uw.weights(), present).item()),
                   "tasks_present_frac": float(present.float().mean().item()),
                   "lr": lrs_now["heads"], "lr_enc": lrs_now["encoder"],
                   "tau": tau, "encoder_frozen": int(encoder_frozen),
                   "steps_per_s": round(sps, 3),
                   "mol_s": round(sps * args.batch_size, 1),
                   "n_skipped": n_skipped, "n_samples": n_samples,
                   "peak_gb": (round(torch.cuda.max_memory_allocated() / 1e9, 2)
                               if device.startswith("cuda") else None)}
            running = running_jepa = running_sup = 0.0
            t_last = now
            steps_last = step
            if step % args.metric_every == 0:
                with torch.no_grad():
                    rep = parts["target_rep"].float()
                    rec["rankme"] = rankme(rep)
                    rec["alpha_req"] = alpha_req(rep)
            v = " ".join(f"{k}={x}" for k, x in rec.items()
                         if isinstance(x, (int, float, str)))
            log(f"[step {step}/{args.steps}] {v}")
            jline(rec)

        if step % args.ckpt_every == 0 and step > start_step:
            ckpt_and_eval(step)

    save(step, final=True)
    final = evaluate(step) if val_loader is not None else {}
    skip_rate = n_skipped / max(1, n_samples + n_skipped)
    log(f"DONE step={step} samples={n_samples} skipped={n_skipped} "
        f"skip_rate={skip_rate:.5f} best_auroc={best_auroc}")
    jline({"event": "done", "step": step, "samples": n_samples,
           "skipped": n_skipped, "skip_rate": skip_rate,
           "best_auroc": best_auroc, **final})
    jsonl.close()

    # ledger summary row (section="pretrain_bio")
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import result_ledger
        steps_recs = [json.loads(l) for l in open(outdir / "metrics.jsonl")
                      if l.strip() and '"step"' in l]
        step_recs = [r for r in steps_recs if "loss" in r]
        result_ledger.record(
            source=f"pretrain_bio:{args.run_name}",
            benchmark="pcba_bio2d/stage2", seed=args.seed,
            params={"batch_size": args.batch_size, "epochs": math.ceil(args.steps / max(1, N_TRAIN // args.batch_size)),
                    "lr": lr, "max_epochs": args.steps},
            metrics={"steps": step, "loss_first": step_recs[0]["loss"] if step_recs else None,
                     "loss_last": step_recs[-1]["loss"] if step_recs else None,
                     "jepa_loss_last": step_recs[-1]["jepa_loss"] if step_recs else None,
                     "sup_loss_last": step_recs[-1]["sup_loss"] if step_recs else None,
                     "best_val_auroc_mean": best_auroc,
                     "final_val": {k: (None if isinstance(v, float) and math.isnan(v) else v)
                                   for k, v in final.items()},
                     "n_samples": n_samples, "n_skipped": n_skipped,
                     "skip_rate": skip_rate, "steps_per_s_last": step_recs[-1]["steps_per_s"] if step_recs else None,
                     "peak_gb": step_recs[-1]["peak_gb"] if step_recs else None},
            extra={"section": "pretrain_bio", "dtype": args.dtype,
                   "smiles_limit": args.smiles_limit,
                   "sup_weight": args.sup_weight,
                   "encoder_ckpt": args.encoder_ckpt, "state_ckpt": args.state_ckpt,
                   "outdir": str(outdir)},
        )
        log("ledger row appended (section=pretrain_bio)")
    except Exception as e:  # never die on bookkeeping
        log(f"WARN ledger: {e}")


# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=TRAIN_SMILES)
    ap.add_argument("--labels", default=TRAIN_LABELS)
    ap.add_argument("--val-data", default=VAL_SMILES)
    ap.add_argument("--val-labels", default=VAL_LABELS)
    ap.add_argument("--val-limit", type=int, default=20_000,
                    help="cap val mols per eval (default 20k: the full 158,749 "
                         "mols cost ~6 min/eval; AUROC over 20k x 1089 tasks is "
                         "stable to ~1e-3)")
    ap.add_argument("--val-batch-size", type=int, default=256)
    ap.add_argument("--val-workers", type=int, default=4)
    ap.add_argument("--eval-every", type=int, default=1000,
                    help="validate every N steps (0 = only at the end)")
    ap.add_argument("--no-val", action="store_true")
    ap.add_argument("--smiles-limit", type=int, default=0,
                    help="head subset of train.smiles (smoke/mini); 0 = full")
    ap.add_argument("--outdir", default="output/pretrain_bio")
    ap.add_argument("--run-name", default="bio2d_stage2")
    ap.add_argument("--steps", type=int, default=52_300,
                    help="10 epochs x (1,337,298/256 = 5223 steps) = 52,238")
    ap.add_argument("--batch-size", type=int, default=BS)
    ap.add_argument("--lr", type=float, default=0.0,
                    help="0 = 7e-5*sqrt(bs/32) sqrt-scaling (pcba.yaml rule)")
    ap.add_argument("--encoder-lr-scale", type=float, default=1.0)
    ap.add_argument("--predictor-warmup-steps", type=int,
                    default=PREDICTOR_WARMUP_STEPS)
    ap.add_argument("--num-tasks", type=int, default=K_PCBA)
    ap.add_argument("--sup-weight", type=float, default=SUP_WEIGHT)
    ap.add_argument("--lambda-global", type=float,
                    default=float(os.environ.get("ATOMJEPA_LAMBDA_GLOBAL", "0")),
                    help="v2: molecule-level JEPA weight in the stage-2 "
                         "term (0 = exact v1 objective)")
    ap.add_argument("--num-workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dtype", choices=["fp16", "bf16", "fp32"], default="fp16")
    ap.add_argument("--p-recipe-b", type=float, default=0.0)
    ap.add_argument("--encoder-ckpt", default=STAGE1_ENCODER)
    ap.add_argument("--state-ckpt", default=STAGE1_STATE)
    ap.add_argument("--ckpt-every", type=int, default=5_000)
    ap.add_argument("--metric-every", type=int, default=METRIC_EVERY)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    train(args)


if __name__ == "__main__":
    main()
