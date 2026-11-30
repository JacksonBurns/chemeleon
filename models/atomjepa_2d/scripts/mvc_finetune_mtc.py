#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Atom-JEPA-2D **MT Custom** (``atomjepa2d_mtc``) on the MVC protocol.

Driver COPY of ``mvc_finetune.py`` (which stays intact): the split, seed,
masked-multitask loss, atomic-CSV and diagnostics machinery are imported from
it verbatim. What changes is the arm:

  1. **LoRA** (``atomjepa2d.lora.LoRAJEPAMP``): rank 8, alpha 16 on the three
     MPNN matrices ``W_i`` (2048x54), ``W_h`` (2048x2048 — the D-MPNN reuses
     it every step, so that single adapter is shared across all 6 MP steps),
     ``W_o`` (2048x2100). Zero-init B => dW = 0, so the encoder starts
     exactly at the pretrained function; base weights frozen.
  2. **Curated descriptors x_d** (``atomjepa2d.descriptors``): 16 RDKit
     descriptors, ``StandardScaler`` fit on the fold's TRAIN rows only,
     concatenated to the pooled embedding: head ``input_dim = 2048 + 16``.
  3. **Multitask per family**: masked Huber + Kendall uncertainty weighting —
     the same ``MaskedHuberKendallLoss`` as the ``mt`` arm, unchanged.
  4. **Small-fold-tuned schedule** (fixed for the arm): AdamW, LoRA lr 5e-4,
     head/trunk lr 5e-3, weight_decay 0.01 (LoRA matrices only; head, the
     ``W_o`` bias and the Kendall log-variances are undecayed), 20-epoch cap,
     cosine decay + 3-epoch linear warmup, early stopping on a **10% seeded
     carve of the fold-train** (patience 5) — the family recipe's leak-free
     val rule (``atomjepa2d_sweep_config.yaml``), NOT the protocol's
     held-out fifth, which stays fully untouched for epoch selection — grad
     clip 10 (norm), dropout 0.1, weight EMA 0.99, batch 50, fp32.

    The carve shrinks the training rows ~10% versus ``mt`` (which
    early-stops on the protocol fold); ``--val-mode protocol`` runs the arm
    on the protocol's held-out fifth with identical training rows to ``mt``
    if the confound matters. The arm as committed uses the spec default.

No encoder-freeze phase (the LoRA base is frozen for the whole run, which
supersedes it), no ridge row, no per-endpoint selection: one fixed schedule
for all 100 fits (3 expansion families x 25 + 1 biogen family x 25, the
Biogen set's 6 endpoints all live in ONE family per the study config).

Resumable: an existing output CSV skips its cell. Per-cell diagnostics ->
``diagnostics/<ds>/atomjepa2d_mtc_<family>_r{r}_f{f}.json``; ledger rows
``section="mvc"`` with ``arm="atomjepa2d_mtc"``.

Usage (chemeleon env):
    python mvc_finetune_mtc.py --study-dir ~/src/model-validation-central/studies/atomjepa2d \
        --ds expansion --unit metabolism --repeat 0 --fold 0
    python mvc_finetune_mtc.py ... --unit physchem_binding   # all 25 folds
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import socket
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler

MODELS_DIR = Path(__file__).resolve().parent.parent      # models/atomjepa_2d
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(MODELS_DIR / "scripts"))

import warnings  # noqa: E402
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

from atomjepa2d.descriptors import (                     # noqa: E402
    D_XD, compute_descriptors, fit_descriptor_scaler)
from atomjepa2d.lora import LoRAJEPAMP                   # noqa: E402
from atomjepa_2d.chemprop_ext.mpnn_jepa import JEPAMP_DEFAULTS  # noqa: E402

from mvc_finetune import (                               # noqa: E402
    N_REPEATS, N_SPLITS, _atomic_csv, fold_seed)
from mvc_cached_featurizer import CachedRIGRDataset, featurize_once  # noqa: E402
from mvc_masked_loss import MaskedHuberKendallLoss       # noqa: E402
from atomjepa_2d.chemprop_ext.datamodule import rigr_featurizer  # noqa: E402
from atomjepa_2d.chemprop_ext.ema import ModelEMA        # noqa: E402
from atomjepa_2d.chemprop_ext.finetune_model import JEPAMPNN  # noqa: E402

import result_ledger                                     # noqa: E402

METHOD_MTC = "atomjepa2d_mtc"


# ------------------------------------------------------- family grouping ---
def _study_cfg(study_dir: Path, ds: str):
    import importlib.util
    os.environ["ADME_DATASET"] = ds
    spec = importlib.util.spec_from_file_location(f"mvc_cfg_{ds}",
                                                  study_dir / "config.py")
    cfg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cfg)
    return cfg


def resolve_family(study_dir: Path, ds: str, unit: str) -> list[str]:
    """The family's endpoints, per the mtc arm spec.

    ExpansionRx: the study config's three assay families (metabolism =
    LOG_HLM+LOG_MLM, permeability = LOG_Caco_AB+LOG_Caco_Efflux,
    physchem_binding = LogD+LogS+LOG_MPPB+LOG_MBPB+LOG_MGMB) — identical to
    ``mt``. Biogen: ONE family of all 6 endpoints (unit name ``all``) — the
    arm spec's "biogen family = all 6 endpoints", so 3x25 + 1x25 = 100 fits.
    """
    cfg = _study_cfg(study_dir, ds)
    if unit in cfg.TARGET_GROUPS:
        return list(cfg.TARGET_GROUPS[unit])
    if unit == "all":
        return list(cfg.TARGET_COLS)
    raise SystemExit(f"unknown mtc family {unit!r} for {ds} "
                     f"(have {list(cfg.TARGET_GROUPS)} + 'all')")


def load_split_mtc(study_dir: Path, ds: str, unit: str, repeat: int,
                   fold: int):
    """Rows for one cell — ``mvc_finetune.load_split``'s mt logic with the
    mtc family map (biogen ``all``). train = labelled rows outside the
    held-out fifth, val = inside it, test = labelled ``ds=='test'`` rows."""
    master = pd.read_csv(study_dir / "data" / ds / "master.csv")
    folds = pd.read_csv(study_dir / "folds" / ds / "fold_assignments.csv")
    targets = resolve_family(study_dir, ds, unit)

    labelled = master[targets].notna().any(axis=1)
    is_test = (master["ds"] == "test").to_numpy()
    held_out = folds[folds["repeat"] == repeat].set_index("Name")["fold"]
    fold_of = master["Name"].map(held_out)

    train = master[~is_test & labelled & (fold_of != fold)].reset_index(drop=True)
    val = master[~is_test & labelled & (fold_of == fold)].reset_index(drop=True)
    test = master[is_test & labelled].reset_index(drop=True)
    return train, val, test, targets


# ---------------------------------------------------------- dataset (x_d) ---
class CachedRIGRDatasetXD(CachedRIGRDataset):
    """Cached graphs + per-molecule descriptor row in the chemprop ``Datum``.

    ``X_d`` lands in slot 2 of the Datum, so ``collate_batch`` builds a
    ``(b, 16)`` float tensor and ``MPNN.fingerprint`` concatenates it to the
    pooled embedding. The descriptors arrive PRE-scaled (train-fitted
    scaler applied in the driver), so the model needs no ``X_d_transform``
    — chemprop's ``ScaleTransform`` is identity in train mode, which would
    leave the training batch unscaled on this hand-rolled data path.
    """

    def __init__(self, graphs, y, x_d: np.ndarray):
        super().__init__(graphs, y)
        assert x_d.shape[0] == len(graphs) and x_d.shape[1] == D_XD, x_d.shape
        self.x_d = np.ascontiguousarray(x_d, dtype=np.float32)

    def __getitem__(self, idx):
        y = None if self.y is None else self.y[idx]
        return (self.graphs[idx], None, self.x_d[idx], y, 1.0, None, None)


def carve_val_mask(n_train: int, seed: int, frac: float) -> np.ndarray:
    """Boolean mask of a seeded ``frac`` carve of the fold-train rows."""
    rng = np.random.RandomState(seed)
    idx = rng.permutation(n_train)
    k = max(1, int(round(frac * n_train)))
    m = np.zeros(n_train, dtype=bool)
    m[idx[:k]] = True
    return m


def make_loaders_mtc(train_df, val_df, test_df, targets, batch_size,
                     num_workers, seed, eval_batch_size=256,
                     xd_scaler=None):
    """Loaders with train-fold label standardization + train-fitted x_d.

    Returns (train_dl, val_dl, test_dl, label_scaler, xd_scaler, x_stats).
    Mirrors ``mvc_finetune.make_loaders`` (same cached RIGR path, same
    per-column finite-TRAIN label stats) with the descriptor block added.
    """
    from chemprop.data import build_dataloader

    y_tr = train_df[targets].to_numpy(dtype=float)
    mean = np.zeros(y_tr.shape[1])
    scale = np.ones(y_tr.shape[1])
    for j in range(y_tr.shape[1]):
        col = y_tr[:, j]
        f = col[np.isfinite(col)]
        mean[j] = f.mean()
        scale[j] = f.std() if f.std() > 0 else 1.0

    def std_transform(df):
        y = df[targets].to_numpy(dtype=float)
        return (y - mean) / scale

    feat = rigr_featurizer()

    Xtr = compute_descriptors([str(s) for s in train_df["SMILES"]])
    Xva = compute_descriptors([str(s) for s in val_df["SMILES"]])
    Xte = compute_descriptors([str(s) for s in test_df["SMILES"]])
    if xd_scaler is None:
        xd_scaler = fit_descriptor_scaler(Xtr)
    x_stats = {"mean": [float(v) for v in xd_scaler.mean_],
               "scale": [float(v) for v in xd_scaler.scale_]}

    def ds_of(df, X, with_y):
        graphs = featurize_once([str(s) for s in df["SMILES"]], feat)
        Y = std_transform(df) if with_y else None
        return CachedRIGRDatasetXD(graphs, Y, xd_scaler.transform(X))

    tr_ds = ds_of(train_df, Xtr, True)
    va_ds = ds_of(val_df, Xva, True)
    te_ds = ds_of(test_df, Xte, False)

    train_dl = build_dataloader(tr_ds, batch_size=batch_size,
                                num_workers=num_workers, shuffle=True, seed=seed)
    val_dl = build_dataloader(va_ds, batch_size=eval_batch_size,
                              num_workers=num_workers, shuffle=False,
                              drop_last=False)
    test_dl = build_dataloader(te_ds, batch_size=eval_batch_size,
                               num_workers=num_workers, shuffle=False,
                               drop_last=False)

    scaler = StandardScaler()
    scaler.mean_ = mean
    scaler.scale_ = scale
    scaler.var_ = scale ** 2
    scaler.n_features_in_ = len(targets)
    scaler.n_samples_seen_ = int(np.isfinite(y_tr).any(axis=1).sum())
    return train_dl, val_dl, test_dl, scaler, xd_scaler, x_stats


# ------------------------------------------------------------------ model ---
class JEPAMPNNMTC(JEPAMPNN):
    """``JEPAMPNN`` with the mtc optimiser stack: LoRA lr, head/trunk lr.

    Three groups, AdamW:
      * ``lora``: the 2-D A/B matrices — lr ``lora_lr``, weight decay ``wd``
      * ``head``: everything under ``predictor`` (FFN + the Kendall
        log-variances) — lr ``head_lr``, no decay
      * ``trunk``: trainable encoder params that are not LoRA (``W_o.bias``)
        — lr ``head_lr``, no decay
    Cosine decay after ``warmup_epochs`` of linear warmup, floor ``final_lr``.
    """

    def __init__(self, *args, lora_lr: float = 5e-4, head_lr: float = 5e-3,
                 wd: float = 0.01, final_lr: float = 1e-6, **kwargs):
        kwargs.pop("weight_decay", None)
        super().__init__(*args, **kwargs)
        self.lora_lr = lora_lr
        self.head_lr = head_lr
        self.wd = wd
        self.final_lr_mtc = final_lr

    def _groups(self):
        lora_ids = {id(p) for p in self.message_passing.lora_parameters()}
        lora, head, trunk = [], [], []
        for name, p in self.named_parameters():
            if not p.requires_grad:
                continue
            if id(p) in lora_ids:
                if p.ndim > 1:
                    lora.append(p)
                else:
                    head.append(p)
            elif name.startswith("predictor"):
                head.append(p)
            else:
                trunk.append(p)
        return lora, head + trunk

    def configure_optimizers(self):
        from torch.optim import AdamW
        from torch.optim.lr_scheduler import LambdaLR

        decay, no_decay = self._groups()
        opt = AdamW(
            [{"params": decay, "lr": self.lora_lr, "weight_decay": self.wd},
             {"params": no_decay, "lr": self.head_lr, "weight_decay": 0.0}],
            lr=self.lora_lr,
        )

        if self.trainer.train_dataloader is None:
            self.trainer.estimated_stepping_batches
        steps_per_epoch = max(1, self.trainer.num_training_batches)
        warmup_steps = self.warmup_epochs * steps_per_epoch
        max_epochs = (self.trainer.max_epochs
                      if self.trainer.max_epochs > 0 else 20)
        total_steps = max(warmup_steps + 1, max_epochs * steps_per_epoch)
        base = [self.lora_lr, self.head_lr]

        def make_lambda(gi):
            b = base[gi]
            floor = self.final_lr_mtc / b

            def lr_lambda(step: int) -> float:
                if step < warmup_steps:
                    frac = (step + 1) / max(1, warmup_steps)
                    return 0.05 + 0.95 * frac
                prog = min(1.0, (step - warmup_steps) /
                           max(1, total_steps - warmup_steps))
                return floor + (1.0 - floor) * 0.5 * (1.0 + math.cos(math.pi * prog))
            return lr_lambda

        sched = LambdaLR(opt, [make_lambda(0), make_lambda(1)])
        return {"optimizer": opt,
                "lr_scheduler": {"scheduler": sched, "interval": "step"}}


def build_model_mtc(args, targets, scaler):
    from chemprop.nn import MeanAggregation, RegressionFFN
    from chemprop.nn.metrics import MetricRegistry
    from chemprop.nn.transforms import UnscaleTransform

    n_tasks = len(targets)
    sd = torch.load(args.ckpt, map_location="cpu", weights_only=True)
    sha = args.ckpt_sha
    mp = LoRAJEPAMP.from_pretrained(sd, r=args.lora_r, alpha=args.lora_alpha,
                                    dropout=args.dropout)

    criterion = MaskedHuberKendallLoss(
        n_tasks=n_tasks, delta=args.huber_delta,
        init_logvar=args.kendall_init_logvar)
    head = RegressionFFN(
        n_tasks=n_tasks, input_dim=mp.output_dim + D_XD,
        hidden_dim=args.hidden_dim, n_layers=args.n_layers,
        dropout=args.dropout, activation="relu",
        output_transform=UnscaleTransform.from_standard_scaler(scaler),
        threshold=None, criterion=criterion)

    model = JEPAMPNNMTC(
        mp, MeanAggregation(), head, metrics=[MetricRegistry["mae"]()],
        encoder_lr=args.lora_lr, head_lr_mult=1.0,
        lora_lr=args.lora_lr, head_lr=args.head_lr, wd=args.weight_decay,
        final_lr=args.final_lr, warmup_epochs=args.warmup_epochs,
        init_lr=args.init_lr,
    )
    return model, sha


# ----------------------------------------------------------------- epochs ---
class EpochTrace:
    """Per-epoch train/val loss + lr + Kendall log-var, for the smoke checks and the diag file.

    Lightning 2.6 REMOVED the ``on_fit_epoch_end`` callback hook (it is not on
    ``Callback``, so the dispatcher never calls it — an empty trace was the
    first smoke's symptom). The per-epoch moment with both losses present is
    ``on_train_epoch_end``: the epoch's validation has already run
    (``val_loss`` is in ``callback_metrics``, as EarlyStopping relies on), but
    ``update_train_epoch_metrics`` runs after the hooks (fit_loop.py:482→497),
    so the logged ``train_loss`` at that point is the PREVIOUS epoch's — each
    hook back-fills the open row's train loss and ``on_train_end`` closes the
    final one.
    """

    def __init__(self):
        self.rows = []

    def on_train_epoch_end(self, trainer, pl_module):
        tb = trainer.callback_metrics
        if self.rows:
            self.rows[-1]["train_loss"] = _f(tb.get("train_loss"))
        self.rows.append({
            "epoch": int(trainer.current_epoch),
            "train_loss": None,
            "val_loss": _f(tb.get("val_loss")),
            "lr0": _f(trainer.optimizers[0].param_groups[0]["lr"]),
            "lr1": _f(trainer.optimizers[0].param_groups[1]["lr"]),
            "log_var": [round(float(v), 4) for v in
                        pl_module.predictor.criterion.uncertainty.log_var.detach()],
        })

    def on_train_end(self, trainer, pl_module):
        if self.rows:
            self.rows[-1]["train_loss"] = _f(
                trainer.callback_metrics.get("train_loss"))


def _f(v):
    try:
        return None if v is None else round(float(v), 6)
    except Exception:
        return None


# ------------------------------------------------------------------- fit ---
def fit_cell(args, study_dir: Path, ds: str, unit: str, repeat: int,
             fold: int) -> dict:
    from lightning import Trainer
    from lightning.pytorch.callbacks import (Callback, EarlyStopping,
                                             ModelCheckpoint)

    seed = fold_seed(repeat, fold)
    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.use_deterministic_algorithms(False)

    t0 = time.time()
    train_df, val_df, test_df, targets = load_split_mtc(
        study_dir, ds, unit, repeat, fold)

    if args.val_mode == "carve":
        keep = ~carve_val_mask(len(train_df), seed, args.val_frac)
        val_df = train_df[~keep].reset_index(drop=True)
        train_df = train_df[keep].reset_index(drop=True)

    train_dl, val_dl, test_dl, scaler, xd_scaler, x_stats = make_loaders_mtc(
        train_df, val_df, test_df, targets,
        batch_size=args.batch_size, num_workers=args.num_workers, seed=seed)

    model, sha = build_model_mtc(args, targets, scaler)

    ckpt_dir = study_dir / "scratch" / ds / f"mtc_{unit}_r{repeat}_f{fold}"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ema_cb = ModelEMA(decay=args.ema_decay)
    trace = EpochTrace()

    class _Trace(Callback):
        def on_train_epoch_end(self, trainer, pl_module):
            trace.on_train_epoch_end(trainer, pl_module)

        def on_train_end(self, trainer, pl_module):
            trace.on_train_end(trainer, pl_module)

    callbacks = [
        ema_cb,
        EarlyStopping(monitor="val_loss", mode="min", patience=args.patience,
                      min_delta=args.min_delta, verbose=False),
        ModelCheckpoint(monitor="val_loss", mode="min", save_top_k=1,
                        dirpath=ckpt_dir, filename="best-{epoch:02d}",
                        save_last=False),
        _Trace(),
    ]

    trainer = Trainer(
        max_epochs=args.max_epochs,
        accelerator="gpu" if torch.cuda.is_available() else "cpu",
        devices=1 if torch.cuda.is_available() else "auto",
        gradient_clip_val=args.grad_clip, gradient_clip_algorithm="norm",
        precision="32-true", deterministic=False,
        logger=False, enable_progress_bar=False, enable_checkpointing=True,
        callbacks=callbacks, check_val_every_n_epoch=1,
        num_sanity_val_steps=0, enable_model_summary=False,
    )
    trainer.fit(model, train_dl, val_dl)
    best_epoch = int(trainer.current_epoch)
    best_val = (float(trainer.checkpoint_callback.best_model_score)
                if trainer.checkpoint_callback.best_model_score is not None
                else None)
    ckpt_path = trainer.checkpoint_callback.best_model_path

    # best-epoch (EMA-applied) weights for prediction
    if ckpt_path:
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        cb_states = ck.get("callbacks") or {}
        ema_state = None
        for k, v in cb_states.items():
            if k.startswith("ModelEMA"):
                ema_state = v
        model = JEPAMPNNMTC.load_from_checkpoint(
            ckpt_path, message_passing=model.message_passing,
            agg=model.agg, predictor=model.predictor)
        if ema_state is not None:
            ema_cb.load_state_dict(ema_state)
            ema_cb._apply_ema(model)

    # LoRA merged in -> the encoder is a plain D-MPNN for inference; merge()
    # writes (alpha/r) B A into the base weights and drops the adapters, so
    # the arm's encoder is exportable to the stock chemprop class.
    merge_ok = None
    if args.merge_on_predict:
        merge_ok = _merge_roundtrip(model.message_passing)
        model.message_passing = model.message_passing.merged_encoder()

    pt = Trainer(accelerator=trainer.accelerator,
                 devices=1 if torch.cuda.is_available() else "auto",
                 logger=False, enable_progress_bar=False,
                 enable_checkpointing=False)
    preds = torch.vstack(pt.predict(model, test_dl)).numpy(force=True)
    preds = preds.reshape(len(test_df), len(targets))
    secs = time.time() - t0

    out_dir = study_dir / "predictions" / ds / METHOD_MTC
    out_dir.mkdir(parents=True, exist_ok=True)
    n_rows = {}
    frames = []
    for j, t in enumerate(targets):
        has = test_df[t].notna().to_numpy()
        rows = pd.DataFrame({
            "method": METHOD_MTC,
            "endpoint": t,
            "repeat": repeat,
            "fold": fold,
            "Name": test_df.loc[has, "Name"].to_numpy(),
            "SMILES": test_df.loc[has, "SMILES"].to_numpy(),
            "y_true": test_df.loc[has, t].to_numpy(dtype=float),
            "y_pred": np.asarray(preds[has, j], dtype=float),
        })
        n_rows[t] = len(rows)
        frames.append(rows)
    _atomic_csv(pd.concat(frames, ignore_index=True),
                out_dir / f"{unit}_r{repeat}_f{fold}.csv")

    lv0 = None
    if trace.rows:
        lv0 = trace.rows[0].get("log_var")
    diag = {"repeat": repeat, "fold": fold, "seed": seed,
            "seconds": round(secs, 2), "host": socket.gethostname(),
            "gpu": (torch.cuda.get_device_name()
                    if torch.cuda.is_available() else "cpu"),
            "num_workers": args.num_workers,
            "best_epoch": best_epoch, "best_val_loss": best_val,
            "peak_mem_gb": (torch.cuda.max_memory_allocated() / 1e9
                            if torch.cuda.is_available() else 0.0),
            "n_train": len(train_df), "n_val": len(val_df),
            "n_test": len(test_df), "unit": unit, "mode": "mtc",
            "method": METHOD_MTC, "targets": targets, "n_pred_rows": n_rows,
            "arm": METHOD_MTC,
            "lora_r": args.lora_r, "lora_alpha": args.lora_alpha,
            "d_xd": D_XD, "val_mode": args.val_mode,
            "xd_scaler_mean": x_stats["mean"], "xd_scaler_scale": x_stats["scale"],
            "log_var_first_epoch": lv0,
            "log_var_last_epoch": (trace.rows[-1].get("log_var")
                                   if trace.rows else None),
            "epoch_trace": trace.rows,
            "merged_state_dict_strict": merge_ok,
            "overrides": []}

    metrics = {"wall_s": round(secs, 2), "task": "regression",
               "benchmark_set": "mvc", "n_train": len(train_df),
               "n_val": len(val_df), "n_test": len(test_df),
               "best_epoch": best_epoch, "best_val_loss": best_val,
               "peak_mem_gb": diag["peak_mem_gb"]}
    result_ledger.record_finetune(
        source=f"mvc_mtc:{sha}",
        benchmark=f"mvc/{ds}/{unit}__r{repeat}_f{fold}", seed=seed,
        params={
            "impl": "pretrained_lora", "ckpt": str(args.ckpt),
            "lora_r": args.lora_r, "lora_alpha": args.lora_alpha,
            "d_xd": D_XD, "xd_scaler": "train-fold StandardScaler",
            "lora_lr": args.lora_lr, "head_lr": args.head_lr,
            "weight_decay": args.weight_decay,
            "warmup_epochs": args.warmup_epochs, "final_lr": args.final_lr,
            "max_epochs": args.max_epochs, "early_stop_patience": args.patience,
            "min_delta": args.min_delta, "grad_clip": args.grad_clip,
            "dropout": args.dropout, "ema_decay": args.ema_decay,
            "hidden_dim": args.hidden_dim, "n_layers": args.n_layers,
            "batch_size": args.batch_size, "activation": "relu",
            "loss": "masked_huber_kendall", "shuffle_labels": False,
            "d_v": 52, "d_e": 2, "d_h": 2048, "depth": 6,
        },
        metrics=metrics,
        extra={"section": "mvc", "arm": METHOD_MTC, "dataset": ds,
               "mode": "mtc", "unit": unit, "repeat": repeat, "fold": fold,
               "targets": targets, "ckpt": str(args.ckpt),
               "ckpt_sha256": sha, "benchmark_set": "mvc",
               "val_mode": args.val_mode})

    print(f"=== {ds}/mtc/{unit} r{repeat} f{fold} seed {seed}: "
          f"train {len(train_df)} val {len(val_df)} test {len(test_df)} "
          f"best_epoch {best_epoch} val_loss {best_val} {secs:.0f}s", flush=True)
    return diag


def _merge_roundtrip(mp: LoRAJEPAMP) -> bool:
    """merge() must strict-load into the stock BondMessagePassing shape."""
    from atomjepa_2d.chemprop_ext.mpnn_jepa import JEPAMP
    try:
        probe = JEPAMP(**JEPAMP_DEFAULTS)
        probe.load_state_dict(mp.merge(), strict=True)
        return True
    except Exception as e:                                   # pragma: no cover
        print(f"[mtc] merge round-trip FAILED: {e}", flush=True)
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--study-dir", required=True)
    ap.add_argument("--ds", required=True, choices=("expansion", "biogen"))
    ap.add_argument("--unit", default=None, help="assay family")
    ap.add_argument("--repeat", type=int, default=None)
    ap.add_argument("--fold", type=int, default=None)
    ap.add_argument("--max-epochs", type=int, default=20)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ckpt-sha", default="f0eff53b5275")
    ap.add_argument("--merge-on-predict", action="store_true", default=True,
                    help="merge the LoRA adapters into the base weights before "
                         "prediction (arm ships a plain D-MPNN encoder)")
    ap.add_argument("--no-merge-on-predict", dest="merge_on_predict",
                    action="store_false")
    # --- arm spec defaults ---
    ap.add_argument("--ckpt", default=str(
        MODELS_DIR / "output" / "pretrain_joint" / "encoder_step684000.pt"))
    ap.add_argument("--lora-r", type=int, default=8)
    ap.add_argument("--lora-alpha", type=float, default=16.0)
    ap.add_argument("--lora-lr", type=float, default=5e-4)
    ap.add_argument("--head-lr", type=float, default=5e-3)
    ap.add_argument("--weight-decay", type=float, default=0.01)
    ap.add_argument("--warmup-epochs", type=int, default=3)
    ap.add_argument("--final-lr", type=float, default=1e-6)
    ap.add_argument("--init-lr", type=float, default=None)
    ap.add_argument("--patience", type=int, default=5)
    ap.add_argument("--min-delta", type=float, default=0.0)
    ap.add_argument("--grad-clip", type=float, default=10.0)
    ap.add_argument("--dropout", type=float, default=0.1)
    ap.add_argument("--ema-decay", type=float, default=0.99)
    ap.add_argument("--hidden-dim", type=int, default=256)
    ap.add_argument("--n-layers", type=int, default=1)
    ap.add_argument("--huber-delta", type=float, default=1.0)
    ap.add_argument("--kendall-init-logvar", type=float, default=-0.5)
    ap.add_argument("--batch-size", type=int, default=50)
    ap.add_argument("--num-workers", type=int,
                    default=int(os.getenv("AJ_NUM_WORKERS", "0")))
    ap.add_argument("--val-mode", choices=("carve", "protocol"),
                    default="carve",
                    help="arm spec: 10%% seed-carve val from the fold-train; "
                         "'protocol' early-stops on the held-out fifth like mt")
    ap.add_argument("--val-frac", type=float, default=0.10)
    args = ap.parse_args(argv)

    study_dir = Path(args.study_dir).resolve()
    assert args.unit, "--unit required"

    if args.dry_run:
        tr, va, te, tg = load_split_mtc(study_dir, args.ds, args.unit,
                                        args.repeat or 0, args.fold or 0)
        print(f"dry: {args.ds}/mtc/{args.unit} r{args.repeat} f{args.fold} "
              f"train={len(tr)} val={len(va)} test={len(te)} targets={tg}",
              flush=True)
        return 0

    os.environ.setdefault("OMP_NUM_THREADS", "2")
    cells = ([(args.repeat, args.fold)]
             if args.repeat is not None and args.fold is not None
             else [(r, f) for r in range(N_REPEATS) for f in range(N_SPLITS)])

    for repeat, fold in cells:
        out_csv = (study_dir / "predictions" / args.ds / METHOD_MTC /
                   f"{args.unit}_r{repeat}_f{fold}.csv")
        if out_csv.exists() and not args.force:
            print(f"skip existing {out_csv.name}", flush=True)
            continue
        diag = fit_cell(args, study_dir, args.ds, args.unit, repeat, fold)
        diag_dir = study_dir / "diagnostics" / args.ds
        diag_dir.mkdir(parents=True, exist_ok=True)
        (diag_dir / f"{METHOD_MTC}_{args.unit}_r{repeat}_f{fold}.json").write_text(
            json.dumps(diag, indent=1))
        shutil.rmtree(study_dir / "scratch" / args.ds /
                      f"mtc_{args.unit}_r{repeat}_f{fold}", ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
