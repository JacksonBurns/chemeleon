#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT-JEPA 2D on the model-validation-central (MVC) protocol.

Port of models/atomjepa_2d/scripts/mvc_finetune.py for the GRIT backbone:
one invocation fits every (repeat, fold) cell of one *unit* — an endpoint
(``--mode st``) or an assay family (``--mode mt``) of one MVC data set —
and writes the tidy per-fold prediction CSVs the study consumes:

    predictions/<ds>/<method>/<unit>_r{repeat}_f{fold}.csv
    columns: method, endpoint, repeat, fold, Name, SMILES, y_true, y_pred

Protocol identical to the atomjepa2d/bio arms (frozen and shared):
train = ``ds=='train'`` ^ (fold_of != fold), val = the held-out fifth,
test = labelled ``ds=='test'`` rows, 30% cluster-pure split,
``fold_seed(r,f) = 0xF00D + 100r + f``. 5 repeats x 5 splits.

Encoder: ``chemprop_ext_g.GRITMPNN`` (d_v 52 / d_e 2 / d_h 720 / depth 10 /
heads 10), STRICT-loaded from ``encoder_step684000.pt`` (the P5 identity
gate; dropout 0.1 knob-override keeps the 332-key state_dict identical).
Head/metrics/optimizer: the frozen H.1.4 regression family
(``gritjepa2d_sweep_config.yaml`` __default__, verbatim transfer of
atomjepa2d_sweep_config.yaml): AdamW encoder lr 5e-5, head x10, cosine +
10-epoch warmup, encoder frozen 10 epochs, dropout 0.1, grad clip 10,
Huber delta 1.0, weight EMA 0.99, 50-epoch cap, early stop patience 10,
batch 64. ``mt`` = per-target masked Huber + Kendall UW
(mvc_masked_loss.MaskedHuberKendallLoss, backbone-agnostic import).

Resumable: an existing output CSV skips its cell. Atomic writes
(temp+rename). Diagnostics JSONs land in ``diagnostics/<method>_*``
(outside predictions/). Ledger rows: result_ledger (grit tree),
section="mvc", source "mvc_g_<mode>:<ckpt-sha>".

Usage (chemeleon env):
    python mvc_finetune_g.py --study-dir <mvc>/studies/grit2d \
        --ds biogen --mode st --unit LOG_RPPB
    python mvc_finetune_g.py ... --mode mt --unit metabolism
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

MODELS_DIR = Path(__file__).resolve().parent.parent       # models/grit_jepa_2d
_ATOMJEPA = MODELS_DIR.parent / "atomjepa_2d"             # phase-C reference
# insert order = reverse priority; LAST insert wins the front:
# MODELS_DIR first for result_ledger (grit tree ledger isolation:
# models/grit_jepa_2d/output/ledger), _ATOMJEPA for the atomjepa_2d
# package + backbone-agnostic mvc helpers.
sys.path.insert(0, str(_ATOMJEPA / "scripts"))            # mvc helpers (backbone-agnostic)
sys.path.insert(0, str(_ATOMJEPA))                        # atomjepa_2d package
sys.path.insert(0, str(MODELS_DIR / "scripts"))           # this tree
sys.path.insert(0, str(MODELS_DIR))                       # grit result_ledger wins

torch.set_num_threads(int(os.getenv("GRIT_TORCH_THREADS", "4")))

# backbone-agnostic MVC plumbing (IMPORT, not copy)
from atomjepa_2d.chemprop_ext.datamodule import (         # noqa: E402
    parseable_mask, rigr_featurizer)
from atomjepa_2d.chemprop_ext.ema import ModelEMA         # noqa: E402
from atomjepa_2d.chemprop_ext.finetune_model import (     # noqa: E402
    EncoderFreezeCallback, JEPAMPNN)
from atomjepa_2d.chemprop_ext.losses import HuberLoss     # noqa: E402

from chemprop_ext_g import GRITMPNN, GRITMPNN_DEFAULTS    # noqa: E402

import result_ledger                                      # noqa: E402
import mvc_masked_loss                                    # noqa: E402  (registry side-effects not needed; class import)

GRITH14MPNN = JEPAMPNN

RANDOM_SEED = 0xF00D          # config.fold_seed protocol
N_REPEATS, N_SPLITS = 5, 5


def fold_seed(repeat: int, fold: int) -> int:
    return RANDOM_SEED + 100 * repeat + fold


def _atomic_csv(df: pd.DataFrame, path: Path) -> None:
    """temp+rename: resume checks out_csv.exists(); never observe a half file."""
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    df.to_csv(tmp, index=False)
    os.replace(tmp, path)


# ------------------------------------------------------------------ data ---
def load_split(study_dir: Path, ds: str, mode: str, unit: str,
               repeat: int, fold: int):
    """Rows for one cell (identical protocol to mvc_finetune.py).

    Returns (train_df, val_df, test_df, targets).
    """
    master = pd.read_csv(study_dir / "data" / ds / "master.csv")
    folds = pd.read_csv(study_dir / "folds" / ds / "fold_assignments.csv")

    if mode == "st":
        targets = [unit]
    else:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "mvc_cfg", study_dir / "config.py")
        cfg = importlib.util.module_from_spec(spec)
        os.environ.setdefault("ADME_DATASET", ds)
        spec.loader.exec_module(cfg)
        targets = list(cfg.TARGET_GROUPS[unit])

    labelled = master[targets].notna().any(axis=1)
    is_test = (master["ds"] == "test").to_numpy()
    held_out = folds[folds["repeat"] == repeat].set_index("Name")["fold"]
    fold_of = master["Name"].map(held_out)

    train = master[~is_test & labelled & (fold_of != fold)].reset_index(drop=True)
    val = master[~is_test & labelled & (fold_of == fold)].reset_index(drop=True)
    test = master[is_test & labelled].reset_index(drop=True)
    return train, val, test, targets


def make_loaders(train_df, val_df, test_df, targets, batch_size, num_workers,
                 seed, featurizer_mode="cached", eval_batch_size=256):
    """Loaders with per-target train-fold standardization (frozen recipe)."""
    from chemprop.data import (CuikmolmakerDataset, LazyMoleculeDatapoint,
                               build_dataloader)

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

    if featurizer_mode == "cached":
        from mvc_cached_featurizer import CachedRIGRDataset, featurize_once

        def ds_cached(df):
            smis = [str(s) for s in df["SMILES"].to_numpy()]
            graphs = featurize_once(smis, feat)
            Y = std_transform(df)
            return CachedRIGRDataset(graphs, Y)

        tr_ds = ds_cached(train_df)
        va_ds = ds_cached(val_df)
        te_ds = CachedRIGRDataset(
            featurize_once([str(s) for s in test_df["SMILES"].to_numpy()], feat),
            None)
    else:
        def datapoints(df, with_y):
            smis = df["SMILES"].to_numpy()
            Y = std_transform(df) if with_y else None
            return [LazyMoleculeDatapoint(smi, y=None if Y is None else Y[i])
                    for i, smi in enumerate(smis)]

        tr_ds = CuikmolmakerDataset(datapoints(train_df, True), feat)
        va_ds = CuikmolmakerDataset(datapoints(val_df, True), feat)
        te_ds = CuikmolmakerDataset(datapoints(test_df, False), feat)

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
    return train_dl, val_dl, test_dl, scaler


# ------------------------------------------------------------------ model ---
def build_model(args, targets, scaler):
    """GRITMPNN encoder (strict) + H.1.4 LightningModule (regression)."""
    from chemprop.nn import MeanAggregation, RegressionFFN
    from chemprop.nn.metrics import MetricRegistry
    from chemprop.nn.transforms import UnscaleTransform

    n_tasks = len(targets)
    dropout = args.dropout

    overrides = dict(GRITMPNN_DEFAULTS)
    overrides["dropout"] = dropout
    overrides["attn_dropout"] = dropout

    sd = torch.load(args.ckpt, map_location="cpu", weights_only=True)
    mp = GRITMPNN(**overrides)
    mp.load_state_dict(sd, strict=True)      # P5 identity gate

    output_transform = UnscaleTransform.from_standard_scaler(scaler)
    head_kwargs = dict(n_tasks=n_tasks, input_dim=mp.output_dim,
                       hidden_dim=args.hidden_dim, n_layers=args.n_layers,
                       dropout=dropout, activation="relu",
                       output_transform=output_transform, threshold=None)

    if n_tasks == 1:
        criterion = HuberLoss(delta=args.huber_delta)
    else:
        criterion = mvc_masked_loss.MaskedHuberKendallLoss(
            n_tasks=n_tasks, delta=args.huber_delta,
            init_logvar=args.kendall_init_logvar)
    head = RegressionFFN(**head_kwargs, criterion=criterion)

    metrics = [MetricRegistry["mae"]()]
    model = GRITH14MPNN(
        mp, MeanAggregation(), head, metrics=metrics,
        encoder_lr=args.encoder_lr, head_lr_mult=args.head_lr_mult,
        weight_decay=args.weight_decay, warmup_epochs=args.warmup_epochs,
        final_lr=args.final_lr, init_lr=args.init_lr,
    )
    return model


def fit_cell(args, study_dir: Path, ds: str, mode: str, unit: str,
             repeat: int, fold: int, out_csv: Path) -> dict:
    from lightning import Trainer
    from lightning.pytorch.callbacks import EarlyStopping, ModelCheckpoint

    seed = fold_seed(repeat, fold)
    torch.manual_seed(seed)
    np.random.seed(seed)

    t0 = time.time()
    train_df, val_df, test_df, targets = load_split(
        study_dir, ds, mode, unit, repeat, fold)
    train_dl, val_dl, test_dl, scaler = make_loaders(
        train_df, val_df, test_df, targets,
        batch_size=args.batch_size, num_workers=args.num_workers, seed=seed,
        featurizer_mode=args.featurizer)

    model = build_model(args, targets, scaler)

    ckpt_dir = study_dir / "scratch" / ds / f"{unit}_r{repeat}_f{fold}"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ema_cb = ModelEMA(decay=args.ema_decay)
    callbacks = [
        EncoderFreezeCallback(frozen_epochs=args.frozen_encoder_epochs),
        ema_cb,
        EarlyStopping(monitor="val_loss", mode="min", patience=args.patience,
                      min_delta=args.min_delta, verbose=False),
        ModelCheckpoint(monitor="val_loss", mode="min", save_top_k=1,
                        dirpath=ckpt_dir, filename="best-{epoch:02d}",
                        save_last=False),
    ]

    trainer = Trainer(
        max_epochs=args.max_epochs,
        accelerator="gpu" if torch.cuda.is_available() else "cpu",
        devices=1 if torch.cuda.is_available() else "auto",
        gradient_clip_val=args.grad_clip, gradient_clip_algorithm="norm",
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

    # reload best (EMA-applied) weights for prediction
    if ckpt_path:
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        cb_states = ck.get("callbacks") or {}
        ema_state = None
        for k, v in cb_states.items():
            if k.startswith("ModelEMA"):
                ema_state = v
        model = GRITH14MPNN.load_from_checkpoint(
            ckpt_path, message_passing=model.message_passing,
            agg=model.agg, predictor=model.predictor)
        if ema_state is not None:
            ema_cb.load_state_dict(ema_state)
            ema_cb._apply_ema(model)

    pt = Trainer(accelerator=trainer.accelerator,
                 devices=1 if torch.cuda.is_available() else "auto",
                 logger=False, enable_progress_bar=False,
                 enable_checkpointing=False)
    preds = torch.vstack(pt.predict(model, test_dl)).numpy(force=True)
    preds = preds.reshape(len(test_df), len(targets))
    secs = time.time() - t0

    # ---- tidy per-endpoint writes --------------------------------------
    out_dir = Path(study_dir) / "predictions" / ds / (
        args.method_st if mode == "st" else args.method_mt)
    out_dir.mkdir(parents=True, exist_ok=True)
    n_rows = {}
    frames = []
    for j, t in enumerate(targets):
        has = test_df[t].notna().to_numpy()
        rows = pd.DataFrame({
            "method": args.method_st if mode == "st" else args.method_mt,
            "endpoint": t,
            "repeat": repeat,
            "fold": fold,
            "Name": test_df.loc[has, "Name"].to_numpy(),
            "SMILES": test_df.loc[has, "SMILES"].to_numpy(),
            "y_true": test_df.loc[has, t].to_numpy(dtype=float),
            "y_pred": np.asarray(preds[has, j], dtype=float),
        })
        n_rows[t] = len(rows)
        if mode == "st":
            _atomic_csv(rows, out_dir / f"{t}_r{repeat}_f{fold}.csv")
        else:
            frames.append(rows)
    if mode == "mt":
        _atomic_csv(pd.concat(frames, ignore_index=True),
                    out_dir / f"{unit}_r{repeat}_f{fold}.csv")

    diag = {"repeat": repeat, "fold": fold, "seed": seed,
            "seconds": round(secs, 2), "host": socket.gethostname(),
            "gpu": (torch.cuda.get_device_name()
                    if torch.cuda.is_available() else "cpu"),
            "arch": "grit",
            "num_workers": args.num_workers,
            "best_epoch": best_epoch, "best_val_loss": best_val,
            "peak_mem_gb": (torch.cuda.max_memory_allocated() / 1e9
                            if torch.cuda.is_available() else 0.0),
            "n_train": len(train_df), "n_val": len(val_df),
            "n_test": len(test_df), "unit": unit, "mode": mode,
            "targets": targets, "n_pred_rows": n_rows, "overrides": []}

    # ---- ledger: one row per fold-fit, section="mvc" --------------------
    metrics = {"wall_s": round(secs, 2), "task": "regression",
               "benchmark_set": "mvc", "n_train": len(train_df),
               "n_val": len(val_df), "n_test": len(test_df),
               "best_epoch": best_epoch, "best_val_loss": best_val,
               "peak_mem_gb": diag["peak_mem_gb"]}
    result_ledger.record_finetune(
        source=f"mvc_g_{mode}:{args.ckpt_sha}",
        benchmark=f"mvc/{ds}/{unit}__r{repeat}_f{fold}", seed=seed,
        params={
            "impl": "pretrained", "ckpt": str(args.ckpt),
            "encoder_lr": args.encoder_lr, "head_lr_mult": args.head_lr_mult,
            "weight_decay": args.weight_decay,
            "warmup_epochs": args.warmup_epochs, "final_lr": args.final_lr,
            "init_lr": args.init_lr,
            "frozen_encoder_epochs": args.frozen_encoder_epochs,
            "max_epochs": args.max_epochs, "early_stop_patience": args.patience,
            "min_delta": args.min_delta, "grad_clip": args.grad_clip,
            "dropout": args.dropout, "ema_decay": args.ema_decay,
            "hidden_dim": args.hidden_dim, "n_layers": args.n_layers,
            "batch_size": args.batch_size, "activation": "relu",
            "loss": "masked_huber_kendall" if len(targets) > 1 else "huber",
            "shuffle_labels": False,
            "arch": "grit",
            "d_v": GRITMPNN_DEFAULTS["d_v"], "d_e": GRITMPNN_DEFAULTS["d_e"],
            "d_h": GRITMPNN_DEFAULTS["d_h"], "depth": GRITMPNN_DEFAULTS["depth"],
            "heads": GRITMPNN_DEFAULTS["heads"],
        },
        metrics=metrics,
        extra={"section": "mvc", "dataset": ds, "mode": mode, "unit": unit,
               "repeat": repeat, "fold": fold, "targets": targets,
               "ckpt": str(args.ckpt),
               "ckpt_sha256": args.ckpt_sha,
               "arch": "grit",
               "benchmark_set": "mvc"})

    print(f"=== {ds}/{mode}/{unit} r{repeat} f{fold} seed {seed}: "
          f"train {len(train_df)} val {len(val_df)} test {len(test_df)} "
          f"best_epoch {best_epoch} val_loss {best_val} "
          f"{secs:.0f}s", flush=True)
    return diag


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--study-dir", required=True,
                    help="studies/grit2d (or grit2dbio) dir of the MVC clone")
    ap.add_argument("--ds", required=True, choices=("expansion", "biogen"))
    ap.add_argument("--mode", required=True, choices=("st", "mt"))
    ap.add_argument("--unit", default=None,
                    help="endpoint (st) or assay family (mt)")
    ap.add_argument("--endpoint", default=None, help="alias of --unit (st)")
    ap.add_argument("--repeat", type=int, default=None)
    ap.add_argument("--fold", type=int, default=None)
    ap.add_argument("--all-folds", action="store_true",
                    help="run every (repeat, fold) of the unit, skipping "
                         "existing outputs (default)")
    ap.add_argument("--max-epochs", type=int, default=50)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the split sizes, do not train")
    ap.add_argument("--method-st", default="grit2d_st")
    ap.add_argument("--method-mt", default="grit2d_mt")
    ap.add_argument("--ckpt-sha", default="pending684k")
    # frozen recipe defaults (gritjepa2d_sweep_config.yaml reg family)
    ap.add_argument("--ckpt", default=str(
        MODELS_DIR / "output" / "pretrain_grit_joint" / "encoder_step684000.pt"))
    ap.add_argument("--encoder-lr", type=float, default=5e-5)
    ap.add_argument("--head-lr-mult", type=float, default=10.0)
    ap.add_argument("--weight-decay", type=float, default=0.0)
    ap.add_argument("--warmup-epochs", type=int, default=10)
    ap.add_argument("--final-lr", type=float, default=1e-7)
    ap.add_argument("--init-lr", type=float, default=None)
    ap.add_argument("--frozen-encoder-epochs", type=int, default=10)
    ap.add_argument("--patience", type=int, default=10)
    ap.add_argument("--min-delta", type=float, default=0.0)
    ap.add_argument("--grad-clip", type=float, default=10.0)
    ap.add_argument("--dropout", type=float, default=0.1)
    ap.add_argument("--ema-decay", type=float, default=0.99)
    ap.add_argument("--hidden-dim", type=int, default=256)
    ap.add_argument("--n-layers", type=int, default=1)
    ap.add_argument("--huber-delta", type=float, default=1.0)
    ap.add_argument("--kendall-init-logvar", type=float, default=-0.5)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--num-workers", type=int,
                    default=int(os.getenv("MG_NUM_WORKERS", "4")))
    ap.add_argument("--featurizer", choices=("cached", "live"), default="cached")
    args = ap.parse_args(argv)

    study_dir = Path(args.study_dir).resolve()
    unit = args.unit or args.endpoint
    assert unit, "--unit required"

    if args.dry_run:
        tr, va, te, tg = load_split(study_dir, args.ds, args.mode, unit,
                                    args.repeat or 0, args.fold or 0)
        print(f"dry: {args.ds}/{args.mode}/{unit} r{args.repeat} f{args.fold} "
              f"train={len(tr)} val={len(va)} test={len(te)} targets={tg}",
              flush=True)
        return 0

    os.environ.setdefault("OMP_NUM_THREADS", "2")
    cells = ([(args.repeat, args.fold)]
             if args.repeat is not None and args.fold is not None
             else [(r, f) for r in range(N_REPEATS) for f in range(N_SPLITS)])

    method_dir = args.method_st if args.mode == "st" else args.method_mt
    for repeat, fold in cells:
        out_csv = (study_dir / "predictions" / args.ds / method_dir /
                   f"{unit}_r{repeat}_f{fold}.csv")
        if out_csv.exists() and not args.force:
            print(f"skip existing {out_csv.name}", flush=True)
            continue
        diag = fit_cell(args, study_dir, ds=args.ds, mode=args.mode, unit=unit,
                        repeat=repeat, fold=fold, out_csv=out_csv)
        diag_dir = study_dir / "diagnostics" / args.ds
        diag_dir.mkdir(parents=True, exist_ok=True)
        (diag_dir / f"{method_dir}_{unit}_r{repeat}_f{fold}.json").write_text(
            json.dumps(diag, indent=1))
        import shutil
        shutil.rmtree(study_dir / "scratch" / args.ds /
                      f"{unit}_r{repeat}_f{fold}", ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
