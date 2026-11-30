# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT-JEPA-2D pretraining loop — thin fork of
``models/atomjepa_2d/atomjepa2d/train.py`` with ``--arch grit``.

REUSE (imported, not copied — the atomjepa_2d tree is READ-ONLY):
  * data pipeline      : ``atomjepa2d.data.make_loader`` (RIGR + views + collate)
  * metrics            : ``atomjepa2d.metrics.rankme / alpha_req``
  * loop machinery     : ``atomjepa2d.train.move_batch / TextLog / save_state /
                         load_state / save_checkpoints`` and the optimizer
                         constants (AdamW wd 0.04, cosine + 15% warmup,
                         grad-clip 100, LOG_EVERY 100)
  * RPE vocab          : ``atomjepa2d.views`` (via gritjepa2d.model)

DIFFERENCES vs the D-MPNN reference:
  * model = ``gritjepa2d.model.GRITJEPA`` (online GRITEncoder d_h 720, EMA
    target, shallow GRIT predictor d_p 384 / L 3 / H 8).
  * dtype default **fp16** (Turing RTX 6000: bf16 is emulated — measured
    1.9 steps/s vs 8.2 steps/s on the D-MPNN arm; the P0 smoke measured
    1.74 steps/s at bs 256 for the GRIT backbone alone).
  * collapse metrics are reported for BOTH the EMA target rep and the ONLINE
    encoder pooled rep (P1 brief asks for the online encoder).
  * GradScaler inf-skip count is tracked explicitly (``n_inf_skips``) via the
    finite-ness of the clipped grad norm — the reference never counted it.
  * ``--smoke`` preset: 500 steps, bs 256, ckpt every 250, metrics every 100.

Checkpoints:
  * ``encoder_step<N>.pt`` — pure GRITEncoder state_dict (fine-tune load path;
    same keyless-prefix convention as the reference's BondMessagePassing ckpt)
  * ``latest.pt`` — full resumable train_state (online/target/predictor/opt/
    scaler/step/rng).

Ledger: on ``--ledger`` the run appends one row to
``models/grit_jepa_2d/output/ledger/runs.jsonl`` via ``result_ledger.record``
(section semantics per result_ledger.py).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent                     # .../grit_jepa_2d/gritjepa2d
_ROOT = _HERE.parent                                        # .../grit_jepa_2d
_MODELS = _ROOT.parent                                      # .../models
for _p in (str(_ROOT), str(_MODELS / "atomjepa_2d")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np                                          # noqa: E402
import torch                                                # noqa: E402

from atomjepa2d.data import make_loader                     # noqa: E402
from atomjepa2d.metrics import alpha_req, rankme            # noqa: E402
# Loop machinery imported verbatim from the read-only reference train.py.
from atomjepa2d.train import (move_batch, TextLog, save_state, load_state,  # noqa: E402
                              GRAD_CLIP, WARMUP_FRAC, WEIGHT_DECAY,
                              BASE_LR_AT_BS128, LOG_EVERY)

from gritjepa2d.config import GRITConfig                    # noqa: E402
from gritjepa2d.model import (GRITJEPA, cosine_lr, linear_schedule)  # noqa: E402

TRAIN_FILE = "/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles"
# bs 256 x 684k steps ~= 175M samples ~= 9.2 epochs over 18.94M
# (paper budget 1.364M x 128)
DEFAULT_STEPS = 684_000
DEFAULT_BS = 256
METRIC_EVERY = 4000


def save_encoder(model: GRITJEPA, outdir: Path, step: int) -> None:
    """Bare GRITEncoder state_dict for the fine-tune path (the encoder
    submodule carries no prefix — same convention as the reference's
    BondMessagePassing ckpt, keys are GRIT's)."""
    torch.save({k: v.cpu().clone() for k, v in model.encoder.state_dict().items()},
               outdir / f"encoder_step{step}.pt")


# --------------------------------------------------------------------------- #
def train(args) -> None:
    if args.arch != "grit":
        raise SystemExit(f"--arch {args.arch!r} not supported by this fork "
                         f"(only 'grit'); use models/atomjepa_2d for the D-MPNN arm")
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

    cfg = GRITConfig(d_h=args.d_h, d_p=args.d_p, pred_layers=args.pred_layers,
                     pred_heads=args.pred_heads,
                     grad_checkpoint=bool(args.grad_checkpoint))
    log(f"start: arch={args.arch} device={device} bs={args.batch_size} "
        f"steps={args.steps} lr={lr:.3e} warmup={warmup} "
        f"d_h={cfg.d_h} d_p={cfg.d_p} pred_layers={cfg.pred_layers} "
        f"pred_heads={cfg.pred_heads} grad_ckpt={cfg.grad_checkpoint} "
        f"p_recipe_b={args.p_recipe_b} "
        f"lam_atom={args.lambda_atom} lam_sub={args.lambda_sub} "
        f"dtype={args.dtype} seed={args.seed} smiles_limit={args.smiles_limit}")

    model = GRITJEPA(cfg).to(device)
    model.refresh_param_cache()
    n_online = sum(p.numel() for p in model.encoder.parameters())
    n_pred = sum(p.numel() for p in model.predictor.parameters())
    n_all = sum(p.numel() for p in model.parameters())
    log(f"params: online={n_online/1e6:.2f}M predictor={n_pred/1e6:.2f}M "
        f"total={n_all/1e6:.2f}M")

    params = list(model.encoder.parameters()) + list(model.predictor.parameters())
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=WEIGHT_DECAY,
                            betas=(0.9, 0.999), eps=1e-8)
    # fp16 needs loss scaling; bf16/fp32 run with an always-disabled scaler
    # (identical code path).
    # init_scale: GRIT's init dual-MSE loss is O(1) (BatchNorm'd activations
    # on both sides), unlike the D-MPNN reference arm (loss ~O(0.01) at
    # init, default 65536 scale fine). 65536 * O(1) exceeds fp16 max (65504)
    # at the loss node -> early GradScaler inf-skips. Fixed 2**12 = 4096
    # headroom for O(1) loss; growth_interval default (2000) raises it if
    # the run stays clean.
    scaler = torch.amp.GradScaler(
        device, enabled=(device.startswith("cuda") and args.dtype == "fp16"),
        init_scale=4096.0)

    shuffle_gen = None
    if args.shuffle_targets:
        shuffle_gen = (torch.Generator(device=device).manual_seed(args.seed + 1234)
                       if device.startswith("cuda") else None)
        log("SHUFFLED-TARGET control arm: EMA target atom features globally "
            "permuted per step (seed+1234 generator); signal destroyed, "
            "stats preserved")

    start_step = 0
    n_skipped = 0
    n_samples = 0
    n_inf_skips = 0
    if args.resume:
        p = outdir / "latest.pt"
        if p.exists():
            start_step, n_skipped, n_samples = load_state(model, opt, scaler, p, device)
            log(f"RESUMED from {p} at step {start_step} "
                f"(n_skipped={n_skipped}, n_samples={n_samples})")
        else:
            log(f"resume=true but {p} missing; starting fresh")

    if args.smiles_limit:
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

    model.train()
    step = start_step
    running = 0.0
    running_sub = 0.0
    running_atom = 0.0
    t_last = time.perf_counter()
    steps_last = 0
    first_loss = None
    min_loss = None
    last_rec: dict = {}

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
        tau = linear_schedule(step, args.steps, cfg.tau_start, cfg.tau_end)
        for pg in opt.param_groups:
            pg["lr"] = lr_now

        amp_on = device.startswith("cuda") and args.dtype in ("bf16", "fp16")
        amp_dtype = torch.bfloat16 if args.dtype == "bf16" else torch.float16
        with torch.amp.autocast(device, dtype=amp_dtype, enabled=amp_on):
            loss, parts = model(batch, lambda_atom=args.lambda_atom,
                                lambda_sub=args.lambda_sub,
                                use_atom=use_atom, use_sub=use_sub,
                                shuffle_targets=args.shuffle_targets,
                                generator=shuffle_gen)

        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        total_norm = torch.nn.utils.clip_grad_norm_(params, GRAD_CLIP)
        if not bool(torch.isfinite(total_norm)):
            n_inf_skips += 1                     # GradScaler skips this step
        scaler.step(opt)
        scaler.update()
        model.ema(tau)

        li = float(loss.detach().item())
        if first_loss is None:
            first_loss = li
        if min_loss is None or li < min_loss:
            min_loss = li
        running += li
        running_sub += float(parts["L_sub"])
        running_atom += float(parts["L_atom"])
        step += 1

        if step % LOG_EVERY == 0:
            now = time.perf_counter()
            dt = now - t_last
            sps = (step - steps_last) / max(dt, 1e-9)
            mean_loss = running / LOG_EVERY
            rec = {"step": step, "loss": mean_loss,
                   "L_sub": running_sub / LOG_EVERY,
                   "L_atom": running_atom / LOG_EVERY,
                   "lr": lr_now, "tau": tau, "steps_per_s": round(sps, 3),
                   "mol_s": round(sps * args.batch_size, 1),
                   "grad_norm": float(total_norm),
                   "loss_scale": scaler.get_scale(),
                   "n_skipped": n_skipped, "n_inf_skips": n_inf_skips,
                   "n_samples": n_samples,
                   "peak_gb": (round(torch.cuda.max_memory_allocated() / 1e9, 2)
                               if device.startswith("cuda") else None)}
            running = 0.0
            running_sub = 0.0
            running_atom = 0.0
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
            save_encoder(model, outdir, step)
            save_state(model, opt, scaler, step, outdir, vars(args),
                       n_skipped, n_samples)
            log(f"checkpointed at step {step} (encoder_step{step}.pt + latest.pt)")

    # final
    save_encoder(model, outdir, step)
    save_state(model, opt, scaler, step, outdir, vars(args), n_skipped, n_samples)
    tau_final = linear_schedule(max(0, step - 1), args.steps,
                                cfg.tau_start, cfg.tau_end)
    skip_rate = n_skipped / max(1, n_samples + n_skipped)
    peak_gb = (round(torch.cuda.max_memory_allocated() / 1e9, 2)
               if device.startswith("cuda") else None)
    log(f"DONE step={step} samples={n_samples} data_skipped={n_skipped} "
        f"skip_rate={skip_rate:.5f} inf_skips={n_inf_skips} "
        f"first_loss={first_loss:.6f} min_loss={min_loss:.6f} "
        f"peak_gb={peak_gb} tau_final={tau_final:.6f}")
    jline({"event": "done", "step": step, "samples": n_samples,
           "skipped": n_skipped, "skip_rate": skip_rate,
           "n_inf_skips": n_inf_skips, "first_loss": first_loss,
           "min_loss": min_loss,
           "last": last_rec, "peak_gb": peak_gb, "tau_final": tau_final})

    if args.ledger:
        _record_ledger(args, cfg, step, start_step, first_loss, min_loss, last_rec,
                       n_samples, n_skipped, n_inf_skips, peak_gb, tau_final,
                       n_online, n_pred, lr, outdir)
    jsonl.close()


def _record_ledger(args, cfg, step, start_step, first_loss, min_loss, last_rec,
                   n_samples, n_skipped, n_inf_skips, peak_gb, tau_final,
                   n_online, n_pred, lr, outdir) -> None:
    # MY ledger module, by absolute path: sys.path also carries
    # models/atomjepa_2d (its collate/metrics are reused), and a bare
    # `import result_ledger` resolves to the REFERENCE's module (first on
    # sys.path) -> rows in the wrong file. Load ours explicitly.
    import importlib.util as _ilu
    _mod_path = _ROOT / "result_ledger.py"
    _spec = _ilu.spec_from_file_location("gritjepa2d_result_ledger", _mod_path)
    assert _spec is not None and _spec.loader is not None
    result_ledger = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(result_ledger)
    record = result_ledger.record
    windows = []
    mp = outdir / "metrics.jsonl"
    if mp.exists():
        with open(mp) as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if "steps_per_s" in d:
                    windows.append((int(d["step"]), float(d["steps_per_s"])))
    tail = [s for st, s in windows if st > step - 200]
    sps_tail = round(sum(tail) / len(tail), 3) if tail else None
    record(
        source=args.ledger_source,
        benchmark=args.ledger_benchmark,
        seed=args.seed,
        params={
            "impl": f"gritjepa2d GRITJEPA (--arch {args.arch})",
            "d_v": cfg.d_v, "d_e": cfg.d_e, "d_h": cfg.d_h,
            "n_layers": cfg.layers, "hidden_dim": cfg.d_p,
            "dropout": cfg.dropout, "batch_size": args.batch_size,
            "weight_decay": WEIGHT_DECAY, "grad_clip": GRAD_CLIP,
            "ema_decay": round(tau_final, 6), "loss": "dual-MSE (sub+atom)",
            "ckpt": str(outdir / "latest.pt"),
        },
        metrics={
            "steps": step, "resumed_from_step": start_step,
            "steps_per_s_last200": sps_tail,
            "steps_per_s_last_window": last_rec.get("steps_per_s"),
            "peak_vram_gb": peak_gb,
            "loss_first": round(first_loss, 6) if first_loss is not None else None,
            "loss_last_window": last_rec.get("loss"),
            "L_sub_last": last_rec.get("L_sub"), "L_atom_last": last_rec.get("L_atom"),
            "loss_min": round(min_loss, 6) if min_loss is not None else None,
            "n_inf_skips": n_inf_skips, "n_data_skipped": n_skipped,
            "rankme_online": last_rec.get("rankme_online"),
            "alpha_req_online": last_rec.get("alpha_req_online"),
            "rankme_target": last_rec.get("rankme_target"),
            "alpha_req_target": last_rec.get("alpha_req_target"),
            "tau_final": round(tau_final, 6),
            "params_online": n_online, "params_predictor": n_pred,
            "lr": lr, "dtype": args.dtype,
            "recipe": "A (ego k in 1,3,5,10)" if args.p_recipe_b == 0 else f"mixed b={args.p_recipe_b}",
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        },
        extra={"section": "smoke", "arch": args.arch, "data": args.data,
               "log": str(outdir / "console.log"),
               "objective": "JEPA dual-MSE symmetric (P1 integration smoke)"},
    )
    print(f"[ledger] appended row to output/ledger/runs.jsonl "
          f"(benchmark={args.ledger_benchmark})", flush=True)


# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", choices=["grit"], default="grit",
                    help="encoder family (this fork implements the GRIT backbone)")
    ap.add_argument("--data", default=TRAIN_FILE)
    ap.add_argument("--smiles-limit", type=int, default=0,
                    help="use the head of the file (smoke); 0 = full stream")
    ap.add_argument("--outdir", default=str(_ROOT / "output" / "pretrain_grit"))
    ap.add_argument("--run-name", default="gritjepa2d_joint")
    ap.add_argument("--steps", type=int, default=DEFAULT_STEPS)
    ap.add_argument("--batch-size", type=int, default=DEFAULT_BS)
    ap.add_argument("--lr", type=float, default=0.0,
                    help="0 = 2.42e-4 linear-scaled from bs 128")
    ap.add_argument("--num-workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dtype", choices=["bf16", "fp16", "fp32"], default="fp16",
                    help="fp16 + GradScaler is the measured fast path on Turing "
                         "(RTX 6000); bf16 is emulated there")
    ap.add_argument("--d-h", type=int, default=720, help="encoder hidden width")
    ap.add_argument("--d-p", type=int, default=384, help="predictor hidden width")
    ap.add_argument("--pred-layers", type=int, default=3)
    ap.add_argument("--pred-heads", type=int, default=8,
                    help="predictor heads (d_p/heads must be an integer)")
    ap.add_argument("--grad-checkpoint", action="store_true",
                    help="activation-checkpoint the GRIT layers (training "
                         "mode only); trades compute for VRAM. P1 measured "
                         "bs 256 fp16 fits at 9.5 GiB WITHOUT it — off by "
                         "default (exact P0 spec)")
    ap.add_argument("--p-recipe-b", type=float, default=0.0,
                    help="fraction of samples using recipe B patches; 0 = recipe A")
    ap.add_argument("--lambda-atom", type=float, default=1.0)
    ap.add_argument("--lambda-sub", type=float, default=1.0)
    ap.add_argument("--shuffle-targets", action="store_true",
                    help="rigor control: globally permute EMA target atom "
                         "features each step")
    ap.add_argument("--ckpt-every", type=int, default=100_000)
    ap.add_argument("--metric-every", type=int, default=METRIC_EVERY)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--ledger", action="store_true",
                    help="append a run row to output/ledger/runs.jsonl at DONE")
    ap.add_argument("--ledger-source", default="smoke")
    ap.add_argument("--ledger-benchmark", default="grit_jepa_2d/p1_jepa_smoke")
    ap.add_argument("--smoke", action="store_true",
                    help="P1 preset: 500 steps, bs 256, ckpt every 250, "
                         "metrics every 100, fp16, recipe A, real corpus")
    return ap


def apply_smoke_preset(args: argparse.Namespace) -> argparse.Namespace:
    """P1 smoke preset: 500 steps, bs 256, ckpt@250, metrics@100, fp16,
    recipe A, real corpus, ledgered."""
    if args.smoke:
        args.steps = args.steps if args.steps != DEFAULT_STEPS else 500
        args.batch_size = args.batch_size if args.batch_size != DEFAULT_BS else 256
        args.ckpt_every = min(args.ckpt_every, 250)
        args.metric_every = min(args.metric_every, 100)
        args.dtype = "fp16"
        args.p_recipe_b = 0.0
        args.ledger = True
        if args.outdir == str(_ROOT / "output" / "pretrain_grit"):
            args.outdir = str(_ROOT / "output" / "p1_smoke")
    return args


def main(argv: list[str] | None = None) -> None:
    args = apply_smoke_preset(build_parser().parse_args(argv))
    train(args)


if __name__ == "__main__":
    main()