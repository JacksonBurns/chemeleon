# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT-BIO stage-2: supervised PCBA multitask + GRIT-JEPA (MONROE recipe).

Port of the REPAIRED D-MPNN Bio driver ``models/atomjepa_2d/atomjepa2d/
train2.py`` (branch dev/atomjepa2d-bio @ bce08ab; traps catalogued in
BIO_FIX_NOTES.md) onto ``gritjepa2d.model.GRITJEPA``:

    L = jepa_weight * L_GRITJEPA  +  supervised.weight * L_uw

* ``L_GRITJEPA`` — stage-1 objective unchanged (symmetric dual-MSE,
  lambda_atom = lambda_sub = 1, ``GRITJEPA.forward``).
* ``L_uw`` — supervised head on the FULL molecule: online GRITEncoder atom
  feats [N, 720] -> MH attention pooling -> Linear(720, 1089) -> masked
  binary focal per task -> uncertainty weighting (supervised2d_g.py).

Initialization (GRIT stage-1 artifacts, STRICT):
* encoder          <- ``output/pretrain_grit_joint/encoder_step<N>.pt``
                      (bare GRITEncoder state_dict, strict=True)
* predictor        <- ``latest.pt``[\"predictor\"] (strict)
* EMA target       <- ``latest.pt``[\"target\"] (strict)
* supervised head / UW: random init (upstream: "The supervised head always
  starts from random init").
The N to use is SELECTED BY P4 (ckpt axis); default here is the 100k probe
checkpoint that exists during pretraining; full recipe = 684000.

LR arithmetic (mirrors conf/data/pcba.yaml, sqrt-scaling rule — verbatim
from train2.py): Atom-JEPA-Bio ran 32 GPUs x bs 32 with lr = 7e-5*sqrt(32)
= 3.9598e-4 (base 7e-5 stated at per-GPU bs 32, sqrt(world_size) batch
scaling). Our global batch 256 on one GPU = batch factor 256/32 = 8:

    lr = 7e-5 * sqrt(256/32) = 7e-5 * sqrt(8) = 1.9799e-4   (bs 256)

``--lr 0`` computes exactly this from ``--batch-size``.

Other mirrored defaults (conf/pretrain2.yaml via train2.py): epochs 10
(52,238 steps @ bs 256 over 1,337,298), warmup 15% linear then cosine,
grad_clip 100, weight_decay 0.04 (start==end), stage-2 EMA tau 0.998 -> 1.0
linear (NOTE: stage-1 GRIT uses 0.995 -> 1.0; the stage-2 yaml override is
kept, deviation documented in BIO_G_RUNBOOK.md), jepa_weight 1.0,
supervised weight 10.0, focal gamma 2.0 / alpha 0.25, uw_init -0.5,
uw_mask_absent true, uw_reduction mean, predictor_warmup_steps 1000
(encoder frozen for the first 1000 steps; encoder LR gets its own
warmup+cosine over the remaining steps).

Precision: fp16 autocast + GradScaler(init_scale=4096) — the GRIT P1 lesson
(O(1) loss at the default 65536 scale overflows fp16 -> early inf-skips;
see train.py scaler comment). CPU (this campaign's stage while the pretrain
owns the GPU) runs the SAME code path with the scaler DISABLED: the
disabled path clips in plain fp32 and calls opt.step() directly —
``scaler.unscale_``/``scaler.step`` raise when disabled (latent bug 2 in
BIO_FIX_NOTES.md; the branch fixed it in the D-MPNN driver, honored here).

MINI GATE (pre-registered, frozen — same shape as the D-MPNN Bio ladder):
  bio-mini = 100k-mol head of train.smiles x 5000 steps, bs 256, seed 42,
  fp16, LR sqrt-rule. Baseline: the ego GRIT ckpt (encoder_step<N>.pt that
  initialized the mini, P5/P6 frozen proxy recipe). PASS iff bio-mini beats
  the baseline on >= 2 of the 6 data-rich proxies by MORE THAN 2x the
  per-proxy seed-noise sigma (scripts/bio_mini_gate.py arithmetic; sigmas
  from the D-MPNN noise calibration are the published starting point —
  re-calibrate on GRIT proxies at P5/P6 before gating, see runbook).
  On FAIL: do NOT launch full.

Checkpoints (ckpt_axis-style, same cadence as stage-1 machinery):
* ``encoder_step<N>.pt`` — pure GRITEncoder state_dict (the P3 resume
  convention: loads strict into a fresh GRITJEPA.encoder, keys unprefixed).
* ``head_step<N>.pt`` — supervised head + UW (+dim/num_tasks metadata).
* ``latest.pt`` — full resumable state: online/target/predictor/opt/scaler/
  step/cfg/RNG + supervised_head/uw/best_auroc. ``--resume`` reloads it.

LEDGER ISOLATION (hard rule): rows go ONLY to
``models/grit_jepa_2d/output/ledger/runs.jsonl``. The P1 path-loading shim
is used (importlib by file path from _ROOT/result_ledger.py) because
sys.path also carries models/atomjepa_2d (whose collate/metrics/loop
machinery we reuse) — a bare ``import result_ledger`` would resolve to the
REFERENCE's module and write rows to the atomjepa_2d ledger. NEVER.
RankMe/alpha-Req (target + online reps) every --metric-every. Logs:
train_log.txt + metrics.jsonl, flushed per line.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent                        # gritjepa2d/
_ROOT = _HERE.parent                                           # models/grit_jepa_2d
_MODELS = _ROOT.parent                                         # models/
for _p in (str(_ROOT), str(_MODELS / "atomjepa_2d")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np                                             # noqa: E402
import torch                                                   # noqa: E402

# loop machinery imported verbatim from the read-only D-MPNN reference
# (same pattern as gritjepa2d/train.py P1 fork): NameError traps fixed in
# bce08ab are inherited by import, not re-forked.
from atomjepa2d.train import (TextLog, GRAD_CLIP, WARMUP_FRAC, WEIGHT_DECAY,
                              LOG_EVERY)                        # noqa: E402
from atomjepa2d.metrics import alpha_req, rankme               # noqa: E402

from gritjepa2d.config import GRITConfig                       # noqa: E402
from gritjepa2d.model import GRITJEPA, cosine_lr, linear_schedule  # noqa: E402
from gritjepa2d.bio2d import (K_PCBA, TRAIN_SMILES, TRAIN_LABELS,
                              VAL_SMILES, VAL_LABELS, make_bio2d_loader,
                              move_batch)                       # noqa: E402
from gritjepa2d.supervised2d_g import (SupervisedHeadG, UncertaintyWeighting,
                                       focal_loss_per_task)     # noqa: E402

# stage-1 artifacts. The checkpoints live ONLY in the main checkout
# (untracked runtime outputs of the RUNNING pretrain) — reference them
# READ-ONLY by absolute path; never copy, never write. P4 selects the real
# init ckpt; 100000 exists during pretraining (probes every ~19 h);
# full recipe = encoder_step684000.pt.
_MAIN = Path("/home/jackson/chemeleon-working/models/grit_jepa_2d")
STAGE1_DIR = str(_MAIN / "output" / "pretrain_grit_joint")
STAGE1_ENCODER = f"{STAGE1_DIR}/encoder_step100000.pt"
STAGE1_STATE = f"{STAGE1_DIR}/latest.pt"

# ---- stage-2 recipe (conf/pretrain2.yaml + conf/data/pcba.yaml) -----------
BASE_LR_AT_BS32 = 7e-5            # yaml base stated at bs 32/GPU
STAGE2_EMA_TAU_START = 0.998      # pretrain2.yaml optim.ema_tau_start
STAGE2_EMA_TAU_END = 1.0
JEPA_WEIGHT = 1.0
SUP_WEIGHT = 10.0
FOCAL_GAMMA = 2.0
FOCAL_ALPHA = 0.25
UW_INIT = -0.5
POOL_HEADS = 10                   # GRIT spec heads (720/10 = 72)
PREDICTOR_WARMUP_STEPS = 1000     # encoder frozen; predictor+head train
EPOCHS = 10
BS = 256
N_TRAIN = 1_337_298               # audit.json; 10 epochs @ bs256 = 52,238
FULL_STEPS = 52_238               # 10 x floor(1,337,298/256) = 10 x 5223
METRIC_EVERY = 4000


def stage2_lr(batch_size: int) -> float:
    """sqrt-scaling rule of conf/data/pcba.yaml (verbatim arithmetic from
    the D-MPNN train2.py): 7e-5 stated at bs 32; bs 256 -> 7e-5*sqrt(8)
    = 1.979899e-4."""
    return BASE_LR_AT_BS32 * math.sqrt(batch_size / 32.0)


# --------------------------------------------------------------------------- #
def build_model_from_stage1(cfg: GRITConfig, enc_ckpt: str, state_ckpt: str,
                            device: str, log: TextLog) -> GRITJEPA:
    """Strict inits: encoder <- encoder_step<N>.pt (bare GRITEncoder
    state_dict), predictor + EMA target <- stage-1 latest.pt. Head/UW
    (built by the caller) stay random — upstream contract."""
    model = GRITJEPA(cfg).to(device)
    # mmap=True keeps the 233 MB encoder + ~1.0 GB latest.pt (incl.
    # optimizer states) FILE-BACKED — under the 4 GB RAM budget page-cache
    # pages are reclaimable, anon RSS stays ~1.8 GB peak (measured).
    enc_sd = torch.load(enc_ckpt, map_location="cpu", weights_only=True,
                        mmap=True)
    model.encoder.load_state_dict(enc_sd, strict=True)
    rs = torch.load(state_ckpt, map_location="cpu", weights_only=False,
                    mmap=True)
    step1 = int(rs["step"])
    n_pred_t = len(rs["predictor"])
    model.predictor.load_state_dict(rs["predictor"], strict=True)
    model.target_encoder.load_state_dict(rs["target"], strict=True)
    del enc_sd, rs
    import gc
    gc.collect()   # the stage-1 latest.pt carries optimizer states (~1 GB):
                   # free it right after the strict copy (4 GB RSS budget).
    for p in model.target_encoder.parameters():
        p.requires_grad_(False)
    model.target_encoder.eval()
    model.refresh_param_cache()
    log(f"stage-1 init STRICT: encoder<={enc_ckpt} ({n_pred_t} predictor tensors), "
        f"predictor+EMA-target<={state_ckpt} (step {step1})")
    return model


# --------------------------------------------------------------------------- #
def train(args) -> None:
    torch.set_num_threads(min(4, os.cpu_count() or 1))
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
    log(f"start stage2-grit: device={device} bs={args.batch_size} "
        f"steps={args.steps} lr={lr:.6e} (= 7e-5*sqrt({args.batch_size}/32)) "
        f"warmup={warmup} unfreeze={unfreeze} enc_lr={lr_enc:.6e} "
        f"wd={WEIGHT_DECAY} sup_weight={args.sup_weight} "
        f"jepa_weight={JEPA_WEIGHT} focal(g={FOCAL_GAMMA},a={FOCAL_ALPHA}) "
        f"uw(init={UW_INIT},mask_absent,mean) seed={args.seed} "
        f"smiles_limit={args.smiles_limit} dtype={args.dtype} "
        f"shuffle_targets={args.shuffle_targets}")

    cfg = GRITConfig(d_h=args.d_h, layers=args.layers, heads=args.heads,
                     d_p=args.d_p,
                     pred_layers=args.pred_layers,
                     pred_heads=args.pred_heads,
                     grad_checkpoint=bool(args.grad_checkpoint))
    model = build_model_from_stage1(cfg, args.encoder_ckpt, args.state_ckpt,
                                    device, log)
    head = SupervisedHeadG(cfg.d_h, args.num_tasks, pool_heads=args.pool_heads,
                           pool_dropout=0.0).to(device)
    uw = UncertaintyWeighting(args.num_tasks, init=UW_INIT, mask_absent=True,
                              reduction="mean").to(device)
    n_head = sum(p.numel() for p in head.parameters())
    log(f"supervised: {args.num_tasks} tasks, pool heads {args.pool_heads} "
        f"(dim {cfg.d_h}), Linear({cfg.d_h}, {args.num_tasks}), "
        f"head params={n_head/1e6:.2f}M")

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
    # fp16 needs loss scaling. init_scale 4096 (GRIT P1 lesson: O(1) loss
    # at 65536 overflows fp16 -> inf-skips). CPU/bf16/fp32: always-disabled
    # scaler, identical code path (the disabled branch below never calls
    # unscale_/step — latent-bug-2 fix inherited from bce08ab).
    scaler = torch.amp.GradScaler(
        device, enabled=(device.startswith("cuda") and args.dtype == "fp16"),
        init_scale=4096.0)

    shuffle_gen = None
    if args.shuffle_targets:
        shuffle_gen = (torch.Generator(device=device).manual_seed(args.seed + 1234)
                       if device.startswith("cuda") else None)
        log("SHUFFLED-TARGET control arm: EMA target atom features globally "
            "permuted per step (seed+1234 generator)")

    # data (finite streams; loop re-creates iterator on StopIteration)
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
    n_inf_skips = 0
    best_auroc = None
    if args.resume:
        p = outdir / "latest.pt"
        if p.exists():
            # mmap=False HERE (unlike stage-1 init): this is OUR OWN latest.pt
            # and the next save() truncates it. torch's Optimizer.load_state_dict
            # cast is a NO-OP when dtype/device match -> opt state would alias
            # the mmap view; serializing it mid-rewrite SIGBUSes (validation
            # found: Bus error in save()). Full ~1 GB fits the RAM budget.
            rs = torch.load(p, map_location=device, weights_only=False)
            model.encoder.load_state_dict(rs["online"], strict=True)
            model.target_encoder.load_state_dict(rs["target"], strict=True)
            model.predictor.load_state_dict(rs["predictor"], strict=True)
            head.load_state_dict(rs["supervised_head"], strict=True)
            uw.load_state_dict(rs["uw"], strict=True)
            opt.load_state_dict(rs["optimizer"])
            try:
                scaler.load_state_dict(rs["scaler"])
            except Exception:
                pass  # scaler disabled / old format: keep fresh
            # .clone(): rs is mmap=True — a file-backed view of THIS
            # outdir/latest.pt. torch.set_rng_state keeps the tensor alive;
            # the next save() truncates the file -> serializing the stale
            # mmap view SIGBUSes (Bus error, found in validation). Clone
            # materializes it in RAM.
            torch.set_rng_state(rs["torch_rng_state"].clone().cpu())
            if rs.get("cuda_rng_state") is not None and torch.cuda.is_available():
                torch.cuda.set_rng_state_all([s.clone().cpu() for s in rs["cuda_rng_state"]])
            model.refresh_param_cache()
            start_step = int(rs["step"])
            n_skipped = int(rs.get("n_skipped", 0))
            n_samples = int(rs.get("n_samples", 0))
            n_inf_skips = int(rs.get("n_inf_skips", 0))
            best_auroc = rs.get("best_auroc")
            del rs
            import gc
            gc.collect()   # release the mmap'd resume file (RAM discipline)
            log(f"RESUMED from {p} at step {start_step} "
                f"(n_skipped={n_skipped}, n_samples={n_samples}, "
                f"n_inf_skips={n_inf_skips})")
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
        head_sd = {"supervised_head": {k: v.cpu().clone() for k, v in head.state_dict().items()},
                   "uw": {k: v.cpu().clone() for k, v in uw.state_dict().items()},
                   "num_tasks": args.num_tasks, "pool_heads": args.pool_heads,
                   "dim": cfg.d_h, "step": step}
        torch.save(head_sd, outdir / f"head_step{step}.pt")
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
            "n_inf_skips": n_inf_skips,
            "best_auroc": best_auroc,
            "torch_rng_state": torch.get_rng_state(),
            "cuda_rng_state": (torch.cuda.get_rng_state_all()
                               if torch.cuda.is_available() else None),
        }, outdir / "latest.pt")
        if final:
            torch.save(head_sd, outdir / "head_last.pt")

    def evaluate(step: int) -> dict:
        """Validation focal + AUROC on held-out PCBA (--val-limit caps cost;
        evaluate_supervised_2d is backbone-agnostic, imported from the
        repaired supervised2d source)."""
        nonlocal best_auroc
        if val_loader is None:
            return {}
        if device.startswith("cuda"):
            torch.cuda.empty_cache()
        from gritjepa2d.supervised2d_g import evaluate_supervised_2d
        if evaluate_supervised_2d is None:
            return {}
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
        jline({"event": "val", "step": step,
               **{k: (None if (isinstance(v, float) and math.isnan(v)) else v)
                  for k, v in metrics.items()}})
        if not math.isnan(auroc) and (best_auroc is None or auroc > best_auroc):
            best_auroc = auroc
            torch.save({"supervised_head": head.state_dict(),
                        "uw": uw.state_dict(), "num_tasks": args.num_tasks,
                        "pool_heads": args.pool_heads, "dim": cfg.d_h,
                        "step": step, "val/auroc_mean": auroc},
                       outdir / "best_head.pt")
            torch.save({k: v.cpu().clone()
                        for k, v in model.encoder.state_dict().items()},
                       outdir / "best_encoder.pt")
            log(f"[val] new best auroc_mean {auroc:.4f} -> best_encoder.pt/"
                f"best_head.pt (step {step})")
        model.train()
        head.train()
        return metrics

    def ckpt_and_eval(step: int) -> None:
        save(step)
        log(f"checkpointed at step {step} (encoder_step{step}.pt + head_step "
            f"+ latest.pt)")
        if val_loader is not None and step % args.eval_every == 0:
            evaluate(step)

    model.train()
    head.train()
    step = start_step
    running = running_jepa = running_sup = 0.0
    first_loss = None
    min_loss = None
    t_last = time.perf_counter()
    steps_last = 0
    last_rec: dict = {}
    task_losses = present = None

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
        tau = linear_schedule(step, args.steps,
                              STAGE2_EMA_TAU_START, STAGE2_EMA_TAU_END)
        encoder_frozen = step < unfreeze

        amp_on = device.startswith("cuda") and args.dtype in ("bf16", "fp16")
        amp_dtype = torch.bfloat16 if args.dtype == "bf16" else torch.float16
        with torch.amp.autocast(device, dtype=amp_dtype, enabled=amp_on):
            # --- JEPA term (stage-1 objective, symmetric, lambda 1/1) ------
            with torch.set_grad_enabled(not encoder_frozen):
                jepa_loss, parts = model(batch, lambda_atom=1.0,
                                         lambda_sub=1.0,
                                         use_atom=True, use_sub=True,
                                         shuffle_targets=args.shuffle_targets,
                                         generator=shuffle_gen)
            # --- supervised term: online encoder on the FULL molecule ------
            with torch.set_grad_enabled(not encoder_frozen):
                node = model.encoder(batch["full_obj"])
            logits = head(node, batch["full_obj"].batch,
                          int(batch["n_graphs"]))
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
        li = float(loss.detach().item())
        if not (torch.isfinite(loss.detach()) and math.isfinite(li)):
            n_inf_skips += 1
        if first_loss is None:
            first_loss = li
        if min_loss is None or li < min_loss:
            min_loss = li
        if scaler.is_enabled():
            scaler.unscale_(opt)
            total_norm = torch.nn.utils.clip_grad_norm_(all_params, GRAD_CLIP)
            if not bool(torch.isfinite(total_norm)):
                n_inf_skips += 1     # GradScaler skips this step
            scaler.step(opt)
            scaler.update()
        else:
            # CPU / fp32: GradScaler disabled (unscale_/step raise) — clip in
            # plain fp32 and step directly (BIO_FIX_NOTES latent bug 2).
            total_norm = torch.nn.utils.clip_grad_norm_(all_params, GRAD_CLIP)
            if not bool(torch.isfinite(total_norm)):
                n_inf_skips += 1
            opt.step()
        model.ema(tau)

        running += li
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
                   "focal_mean": (float(task_losses[present].mean().item())
                                  if present is not None and present.any()
                                  else None),
                   "uw_weighted_focal": (float(uw.reduce(task_losses * uw.weights(),
                                                         present).item())
                                         if present is not None else None),
                   "tasks_present_frac": (float(present.float().mean().item())
                                          if present is not None else None),
                   "lr": lrs_now["heads"], "lr_enc": lrs_now["encoder"],
                   "tau": tau, "encoder_frozen": int(encoder_frozen),
                   "steps_per_s": round(sps, 3),
                   "mol_s": round(sps * args.batch_size, 1),
                   "grad_norm": float(total_norm),
                   "loss_scale": scaler.get_scale(),
                   "n_skipped": n_skipped, "n_samples": n_samples,
                   "n_inf_skips": n_inf_skips,
                   "peak_gb": (round(torch.cuda.max_memory_allocated() / 1e9, 2)
                               if device.startswith("cuda") else None)}
            running = running_jepa = running_sup = 0.0
            t_last = now
            steps_last = step
            if step % args.metric_every == 0:
                with torch.no_grad():
                    tgt = parts["target_rep"].float()
                    onl = parts["online_rep"].float()
                    rec["rankme_target"] = rankme(tgt)
                    rec["alpha_req_target"] = alpha_req(tgt)
                    rec["rankme_online"] = rankme(onl)
                    rec["alpha_req_online"] = alpha_req(onl)
            v = " ".join(f"{k}={x}" for k, x in rec.items()
                         if isinstance(x, (int, float, str)))
            log(f"[step {step}/{args.steps}] {v}")
            jline(rec)
            last_rec = rec

        if step % args.ckpt_every == 0 and step > start_step:
            ckpt_and_eval(step)

    save(step, final=True)
    final = evaluate(step) if val_loader is not None else {}
    skip_rate = n_skipped / max(1, n_samples + n_skipped)
    log(f"DONE step={step} samples={n_samples} skipped={n_skipped} "
        f"skip_rate={skip_rate:.5f} inf_skips={n_inf_skips} "
        f"first_loss={first_loss:.6f} min_loss={min_loss:.6f} "
        f"best_auroc={best_auroc}")
    jline({"event": "done", "step": step, "samples": n_samples,
           "skipped": n_skipped, "skip_rate": skip_rate,
           "n_inf_skips": n_inf_skips, "first_loss": first_loss,
           "min_loss": min_loss, "best_auroc": best_auroc,
           "last": last_rec, **final})
    jsonl.close()

    if args.ledger:
        _record_ledger(args, cfg, step, start_step, first_loss, min_loss,
                       last_rec, n_samples, n_skipped, n_inf_skips, lr,
                       head, best_auroc, outdir, log=log)


def _record_ledger(args, cfg, step, start_step, first_loss, min_loss,
                   last_rec, n_samples, n_skipped, n_inf_skips, lr, head,
                   best_auroc, outdir, log=None) -> None:
    # MY ledger module, by absolute path (P1 shim): sys.path also carries
    # models/atomjepa_2d, whose result_ledger would capture a bare import
    # and write rows to the WRONG file (atomjepa_2d ledger). Never.
    import importlib.util as _ilu
    _mod_path = _ROOT / "result_ledger.py"
    _spec = _ilu.spec_from_file_location("gritjepa2d_result_ledger", _mod_path)
    assert _spec is not None and _spec.loader is not None
    result_ledger = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(result_ledger)
    record = result_ledger.record
    if log is None:
        def log(msg: str) -> None:
            print(f"[ledger] {msg}", flush=True)
    record(
        source=args.ledger_source,
        benchmark=args.ledger_benchmark, seed=args.seed,
        params={"impl": "gritjepa2d GRITJEPA stage2 (train2_g)",
                "batch_size": args.batch_size,
                "epochs": math.ceil(args.steps / max(1, N_TRAIN // args.batch_size)),
                "lr": lr, "max_epochs": args.steps,
                "d_h": cfg.d_h, "hidden_dim": cfg.d_p,
                "n_layers": cfg.layers, "weight_decay": WEIGHT_DECAY,
                "grad_clip": GRAD_CLIP,
                "ckpt": str(outdir / "latest.pt")},
        metrics={"steps": step, "resumed_from_step": start_step,
                 "loss_first": first_loss, "loss_min": min_loss,
                 "loss_last": last_rec.get("loss"),
                 "jepa_loss_last": last_rec.get("jepa_loss"),
                 "sup_loss_last": last_rec.get("sup_loss"),
                 "best_val_auroc_mean": best_auroc,
                 "n_samples": n_samples, "n_skipped": n_skipped,
                 "n_inf_skips": n_inf_skips,
                 "steps_per_s_last_window": last_rec.get("steps_per_s"),
                 "rankme_online": last_rec.get("rankme_online"),
                 "alpha_req_online": last_rec.get("alpha_req_online"),
                 "rankme_target": last_rec.get("rankme_target"),
                 "alpha_req_target": last_rec.get("alpha_req_target"),
                 "head_params": sum(p.numel() for p in head.parameters()),
                 "lr_used": lr, "dtype": args.dtype,
                 "gpu": (torch.cuda.get_device_name(0)
                         if torch.cuda.is_available() else "cpu")},
        extra={"section": "pretrain_bio", "arch": "grit",
               "smiles_limit": args.smiles_limit,
               "sup_weight": args.sup_weight,
               "encoder_ckpt": args.encoder_ckpt,
               "state_ckpt": args.state_ckpt,
               "shuffle_targets": bool(args.shuffle_targets),
               "outdir": str(outdir)},
    )
    log(f"ledger row appended ({args.ledger_benchmark}, "
        f"section=pretrain_bio, source={args.ledger_source})")


# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=TRAIN_SMILES)
    ap.add_argument("--labels", default=TRAIN_LABELS)
    ap.add_argument("--val-data", default=VAL_SMILES)
    ap.add_argument("--val-labels", default=VAL_LABELS)
    ap.add_argument("--val-limit", type=int, default=20_000,
                    help="cap val mols per eval (full 158,749 costs ~6 min/eval)")
    ap.add_argument("--val-batch-size", type=int, default=256)
    ap.add_argument("--val-workers", type=int, default=4)
    ap.add_argument("--eval-every", type=int, default=1000,
                    help="validate every N steps (0 = only at the end)")
    ap.add_argument("--no-val", action="store_true")
    ap.add_argument("--smiles-limit", type=int, default=0,
                    help="head subset of train.smiles (mini); 0 = full")
    ap.add_argument("--outdir", default=str(_ROOT / "output" / "pretrain_bio_grit"))
    ap.add_argument("--run-name", default="bio_g_stage2")
    ap.add_argument("--steps", type=int, default=FULL_STEPS,
                    help="10 epochs x floor(1,337,298/256)=5223 -> 52,238")
    ap.add_argument("--batch-size", type=int, default=BS)
    ap.add_argument("--lr", type=float, default=0.0,
                    help="0 = 7e-5*sqrt(bs/32) sqrt-scaling (pcba.yaml rule)")
    ap.add_argument("--encoder-lr-scale", type=float, default=1.0)
    ap.add_argument("--predictor-warmup-steps", type=int,
                    default=PREDICTOR_WARMUP_STEPS)
    ap.add_argument("--num-tasks", type=int, default=K_PCBA)
    ap.add_argument("--grad-checkpoint", action="store_true",
                    help="activation checkpointing over GRIT layers: O(L) -> "
                         "O(1) layer activations (BN running-stat double "
                         "update on recompute: known checkpoint+BN caveat, "
                         "train-mode only; stage-2 VRAM fix 2026-12-06)")
    ap.add_argument("--sup-weight", type=float, default=SUP_WEIGHT)
    ap.add_argument("--pool-heads", type=int, default=POOL_HEADS)
    ap.add_argument("--num-workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dtype", choices=["fp16", "bf16", "fp32"], default="fp16")
    ap.add_argument("--p-recipe-b", type=float, default=0.0)
    ap.add_argument("--encoder-ckpt", default=STAGE1_ENCODER)
    ap.add_argument("--state-ckpt", default=STAGE1_STATE)
    ap.add_argument("--d-h", type=int, default=720)
    ap.add_argument("--heads", type=int, default=10,
                    help="encoder attention heads (d_h must divide; GRIT spec 10)")
    ap.add_argument("--d-p", type=int, default=384)
    ap.add_argument("--layers", type=int, default=10,
                    help="GRIT encoder blocks (spec 10; the ckpt defines the "
                         "contract — mini-spec validation runs use 3)")
    ap.add_argument("--pred-layers", type=int, default=3)
    ap.add_argument("--pred-heads", type=int, default=8)
    ap.add_argument("--shuffle-targets", action="store_true",
                    help="rigor control passthrough (permute EMA target rows)")
    ap.add_argument("--ckpt-every", type=int, default=5_000)
    ap.add_argument("--metric-every", type=int, default=METRIC_EVERY)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--ledger", action="store_true",
                    help="append a row to models/grit_jepa_2d/output/ledger/"
                         "runs.jsonl at DONE (path-loaded: NEVER the "
                         "atomjepa_2d ledger)")
    ap.add_argument("--ledger-source", default="pretrain_bio")
    ap.add_argument("--ledger-benchmark", default="pcba_bio2d/grit_stage2")
    ap.add_argument("--mini", action="store_true",
                    help="pre-registered mini gate preset: 5000 steps, "
                         "smiles-limit 100000, ckpt@5000")
    return ap


def apply_mini_preset(args: argparse.Namespace) -> argparse.Namespace:
    """Pre-registered mini = 100k mols x 5000 steps seed 42 (frozen budget
    from the D-MPNN Bio ladder; identical shape on GRIT)."""
    if args.mini:
        args.steps = args.steps if args.steps != FULL_STEPS else 5000
        args.smiles_limit = args.smiles_limit or 100_000
        args.ckpt_every = min(args.ckpt_every, 5000)
        args.ledger = True
        if args.outdir == str(_ROOT / "output" / "pretrain_bio_grit"):
            args.outdir = str(_ROOT / "output" / "pretrain_bio_grit_mini")
    return args


def main(argv: list[str] | None = None) -> None:
    args = apply_mini_preset(build_parser().parse_args(argv))
    train(args)


if __name__ == "__main__":
    main()
