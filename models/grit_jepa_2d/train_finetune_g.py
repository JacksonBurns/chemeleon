# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT per-benchmark single-task fine-tune driver (P5 harness).

CPU-authored port of ``models/atomjepa_2d/train_finetune.py`` (phase C) onto
the GRIT backbone: encoder = ``chemprop_ext_g.GRITMPNN`` (d_v 52 / d_e 2 /
d_h 720 / depth 10 / heads 10, RIGR) initialized STRICT from a pretraining
``encoder_step<N>.pt``; head = ``GRITH14MPNN`` (alias of the phase-C
``JEPAMPNN`` LightningModule — the optimizer stack is name-based, so
message_passing==GRIT rides the identical 1x/10x param groups, cosine +
warmup, EMA, freeze, Huber/BCE wiring).

Frozen recipe (paper H.1.4, transferred verbatim — provenance in
gritjepa2d_sweep_config.yaml): encoder lr 5e-5, head lr x10, AdamW,
cosine + 10-epoch linear warmup, frozen-encoder 10 epochs, dropout 0.1,
grad clip 10, Huber (reg) / BCE (cls), per-task train-fold label
standardization + UnscaleTransform, weight EMA 0.99, max 50 epochs,
early stop patience 10 min_delta 0 on val_loss, 10% seeded val carve.

Single cell = (benchmark, seed, impl, ckpt). Called directly for proxies
and per-cell by scripts/run_finetune_sweep_g.py.

Usage (GPU1 on estes; CPU-only here):
    python train_finetune_g.py --benchmark tdcommons/dili --seed 42 \
        --impl pretrained --ckpt .../encoder_step300000.pt \
        --max-epochs 20 --out output/finetune_g/proxies

Prints one RESULT_JSON line; writes <out>/per_seed/<bench>__seed<seed>[__mode].json
and appends a section="finetune" row to the GRIT result ledger.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import torch

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

MODELS_DIR = Path(__file__).resolve().parent            # models/grit_jepa_2d
_ATOMJEPA = MODELS_DIR.parent / "atomjepa_2d"           # phase-C reference
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(_ATOMJEPA))                      # atomjepa_2d package

torch.set_num_threads(int(os.getenv("GRIT_TORCH_THREADS", "4")))

# backbone-agnostic phase-C glue (IMPORT, not copy — see __init__ docstring)
from atomjepa_2d.chemprop_ext.datamodule import (      # noqa: E402
    BenchmarkSplit, carve_val, make_datasets, parseable_mask)
from atomjepa_2d.chemprop_ext.ema import ModelEMA       # noqa: E402
from atomjepa_2d.chemprop_ext.finetune_model import (   # noqa: E402
    EncoderFreezeCallback, JEPAMPNN)
from atomjepa_2d.chemprop_ext.losses import HuberLoss   # noqa: E402

from chemprop_ext_g import GRITMPNN, GRITMPNN_DEFAULTS  # noqa: E402

import result_ledger                                     # noqa: E402

#: canonical name in the GRIT tree (same class; alias = zero-drift import)
GRITH14MPNN = JEPAMPNN

MACE_URL = ("https://raw.githubusercontent.com/molML/MoleculeACE/"
            "7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/"
            "benchmark_data/{name}.csv")
MACE_CACHE = MODELS_DIR.parent.parent / "data" / "moleculeace"


# ------------------------------------------------------------------ data ---
def load_benchmark_data(benchmark_name: str, seed: int):
    """(benchmark_obj|None, (smi_tr, y_tr, smi_te), meta) — verbatim
    phase-C loader: polaris official train/test (hidden test scored via
    benchmark.evaluate()), MoleculeACE fixed split + cliff flags."""
    if benchmark_name.startswith(("polaris/", "tdcommons/")):
        import polaris as po
        from polaris.utils.types import TargetType
        benchmark = po.load_benchmark(benchmark_name)
        smiles_col = list(benchmark.input_cols)[0]
        target_cols = list(benchmark.target_cols)
        train, test = benchmark.get_train_test_split()
        train_df, test_df = train.as_dataframe(), test.as_dataframe()
        task_type = benchmark.target_types[target_cols[0]]
        is_cls = task_type == TargetType.CLASSIFICATION
        y_tr = train_df[target_cols[0]].to_numpy().astype(
            int if is_cls else float)
        smi_tr = np.asarray(train_df[smiles_col])
        smi_te = np.asarray(test_df[smiles_col])
        meta = {"benchmark_set": "polaris", "smiles_col": smiles_col,
                "target_col": target_cols[0], "is_cls": is_cls}
    else:
        benchmark = None
        df = _read_mace_csv(benchmark_name)
        train_df = df[df["split"] == "train"]
        test_df = df[df["split"] == "test"]
        y_tr = train_df["y"].to_numpy().astype(float)
        smi_tr = np.asarray(train_df["smiles"])
        smi_te = np.asarray(test_df["smiles"])
        meta = {"benchmark_set": "moleculeace", "smiles_col": "smiles",
                "target_col": "y", "is_cls": False,
                "test_y": test_df["y"].to_numpy().astype(float),
                "cliff_mol": test_df["cliff_mol"].to_numpy().astype(int)}
    return benchmark, (smi_tr, y_tr, smi_te), meta


def _read_mace_csv(name: str) -> pd.DataFrame:
    """Pinned MoleculeACE CSV from the shared repo cache (offline reruns)."""
    cache = MACE_CACHE / f"{name}.csv"
    if cache.exists():
        return pd.read_csv(cache)
    import urllib.request
    cache.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(MACE_URL.format(name=name), timeout=120) as r:
        data = r.read()
    cache.write_bytes(data)
    return pd.read_csv(cache)


def build_split(smi_tr, y_tr, smi_te, meta, seed: int,
                shuffle_labels: bool, val_frac: float) -> BenchmarkSplit:
    """Parseability filter + seeded 10% val carve + optional shuffled-label
    control (train labels only) — verbatim phase C."""
    keep_tr = parseable_mask(smi_tr)
    smi_tr, y_tr = smi_tr[keep_tr], np.asarray(y_tr)[keep_tr]
    if shuffle_labels:
        y_tr = np.random.RandomState(seed).permutation(y_tr)
    keep_te = parseable_mask(smi_te)
    smi_te_clean = smi_te[keep_te]

    val_idx = carve_val(len(smi_tr), seed=seed, frac=val_frac)
    tr_idx = np.setdiff1d(np.arange(len(smi_tr)), val_idx)

    y_test = meta.get("test_y")
    if y_test is not None:
        y_test = np.asarray(y_test, dtype=float)[keep_te]

    return BenchmarkSplit(
        train_smiles=smi_tr[tr_idx], y_train=y_tr[tr_idx],
        val_smiles=smi_tr[val_idx], y_val=y_tr[val_idx],
        test_smiles=smi_te_clean, y_test=y_test,
        test_keep=keep_te, is_cls=meta["is_cls"])


# ------------------------------------------------------------------ model ---
def build_model(args, is_cls: bool, scaler) -> GRITH14MPNN:
    """GRITMPNN encoder (strict from ckpt for --impl pretrained) + H.1.4
    LightningModule (mean-aggregation over the GRIT node states, single-task
    FFN head, Huber/BCE, 1x/10x param groups)."""
    from chemprop.nn import (BinaryClassificationFFN, MeanAggregation,
                             RegressionFFN)
    from chemprop.nn.metrics import MetricRegistry
    from chemprop.nn.transforms import UnscaleTransform

    dropout = None if args.dropout is None else float(args.dropout)
    overrides = dict(GRITMPNN_DEFAULTS)
    for k in ("d_h", "depth", "heads"):
        v = getattr(args, k, None)
        if v is not None:
            overrides[k] = int(v)
    if dropout is not None:
        overrides["dropout"] = dropout        # node FFN dropout
        overrides["attn_dropout"] = dropout   # attention dropout
    if args.impl == "pretrained":
        if not args.ckpt:
            raise ValueError("--ckpt required for --impl pretrained")
        sd = torch.load(args.ckpt, map_location="cpu", weights_only=True)
        mp = GRITMPNN(**overrides)
        mp.load_state_dict(sd, strict=True)   # P5 gate (identity)
    elif args.impl == "scratch":
        mp = GRITMPNN(**overrides)
    else:
        raise ValueError(f"unknown impl {args.impl}")

    output_transform = (UnscaleTransform.from_standard_scaler(scaler)
                        if (scaler is not None and not is_cls)
                        else torch.nn.Identity())
    head_kwargs = dict(n_tasks=1, input_dim=mp.output_dim,
                       hidden_dim=args.hidden_dim, n_layers=args.n_layers,
                       dropout=dropout if dropout is not None else 0.0,
                       activation="relu", output_transform=output_transform,
                       threshold=None)
    if is_cls:
        head = BinaryClassificationFFN(**head_kwargs)   # BCE criterion
    else:
        huber = HuberLoss(delta=args.huber_delta)
        head = RegressionFFN(**head_kwargs, criterion=huber)

    metrics = [MetricRegistry["mae"]()] if not is_cls else None
    agg = MeanAggregation()
    return GRITH14MPNN(
        mp, agg, head, metrics=metrics,
        encoder_lr=args.encoder_lr, head_lr_mult=args.head_lr_mult,
        weight_decay=args.weight_decay, warmup_epochs=args.warmup_epochs,
        final_lr=args.final_lr, init_lr=args.init_lr,
    )


def fit_one(args) -> dict:
    """Train one (benchmark, seed) cell; return the metrics dict.

    Phase-C flow verbatim: freeze callback (pretrained only) -> EMA ->
    early stop -> checkpoint (order: EMA weights are live when val_loss is
    read), reload best ckpt, apply saved EMA shadow, score test (polaris
    hidden-test evaluate() with neutral constants for unparseable rows /
    MoleculeACE overall-noncliff-cliff RMSE + Spearman), delete the
    Lightning ckpt dir after scoring unless --keep-ckpt.
    """
    from lightning import Trainer
    from lightning.pytorch.callbacks import EarlyStopping, ModelCheckpoint
    from sklearn.metrics import root_mean_squared_error

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    t0 = time.time()
    benchmark, (smi_tr, y_tr, smi_te), meta = load_benchmark_data(
        args.benchmark, args.seed)
    split = build_split(smi_tr, y_tr, smi_te, meta, args.seed,
                        args.shuffle_labels, args.val_frac)
    train_dl, val_dl, test_dl, scaler = make_datasets(
        split, batch_size=args.batch_size, num_workers=args.num_workers,
        seed=args.seed)

    model = build_model(args, meta["is_cls"], scaler)

    slug = args.benchmark.replace("/", "_")
    ckpt_dir = Path(args.out) / "lightning_ckpts" / (
        f"{slug}__seed{args.seed}"
        + ("__shuffled" if args.shuffle_labels else ""))
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    callbacks = [
        EncoderFreezeCallback(
            frozen_epochs=(args.frozen_encoder_epochs
                           if args.impl == "pretrained" else 0)),
        EarlyStopping(monitor="val_loss", mode="min", patience=args.patience,
                      min_delta=args.min_delta, verbose=False),
        ModelCheckpoint(monitor="val_loss", mode="min", save_top_k=1,
                        dirpath=ckpt_dir, filename="best-{epoch:02d}",
                        save_last=False),
    ]
    ema_cb = None
    if args.ema_decay is not None:
        ema_cb = ModelEMA(decay=args.ema_decay)
        # freeze, EMA, early stop, ckpt — EMA weights live when val_loss is read
        callbacks = [callbacks[0], ema_cb, callbacks[1], callbacks[2]]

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
    best_epoch = trainer.current_epoch
    best_val = (float(trainer.checkpoint_callback.best_model_score)
                if trainer.checkpoint_callback.best_model_score is not None
                else None)
    ckpt_path = trainer.checkpoint_callback.best_model_path
    ema_state = None

    def _predict(mod, loader):
        pt = Trainer(accelerator=trainer.accelerator,
                     devices=1 if torch.cuda.is_available() else "auto",
                     logger=False, enable_progress_bar=False,
                     enable_checkpointing=False)
        out = torch.vstack(pt.predict(mod, loader)).numpy(force=True)
        return out.reshape(len(loader.dataset), -1)

    # reload the best checkpoint (EMA-applied weights that produced best val)
    if ckpt_path:
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        cb_states = ck.get("callbacks") or {}
        for k, v in cb_states.items():
            if k.startswith("ModelEMA"):
                ema_state = v
        model = GRITH14MPNN.load_from_checkpoint(
            ckpt_path, message_passing=model.message_passing,
            agg=model.agg, predictor=model.predictor)
        if ema_cb is not None and ema_state is not None:
            ema_cb.load_state_dict(ema_state)
            ema_cb._apply_ema(model)

    preds = _predict(model, test_dl)
    secs = time.time() - t0

    # ---- score ----------------------------------------------------------------
    metrics: dict = {"wall_s": round(secs, 2),
                     "task": "classification" if meta["is_cls"] else "regression",
                     "benchmark_set": meta["benchmark_set"],
                     "n_train": int(len(split.train_smiles)),
                     "n_val": int(len(split.val_smiles)),
                     "n_test": int(len(split.test_smiles)),
                     "best_epoch": best_epoch,
                     "best_val_loss": best_val}
    val_preds = _predict(model, val_dl)
    if meta["is_cls"]:
        from sklearn.metrics import roc_auc_score
        metrics["val_auroc"] = float(roc_auc_score(
            split.y_val, val_preds[:, 0]))
        metrics["val_loss"] = best_val
    else:
        metrics["val_mae"] = float(np.abs(val_preds[:, 0] - split.y_val).mean())
        metrics["val_rmse"] = float(root_mean_squared_error(
            val_preds[:, 0], split.y_val))
        metrics["val_loss"] = best_val

    # ---- test scoring ----------------------------------------------------------
    if meta["benchmark_set"] == "polaris":
        # evaluate() needs predictions for EVERY original test row, in order:
        # unparseable SMILES -> neutral constant (0.5 cls / train-mean reg).
        full_len = int(len(smi_te))
        if meta["is_cls"]:
            full = np.full(full_len, 0.5)
            full[split.test_keep] = preds[:, 0]
            y_prob = full
            results = benchmark.evaluate(y_prob > 0.5, y_prob).results
        else:
            mean_pred = float(np.mean(split.y_train))
            full = np.full(full_len, mean_pred)
            full[split.test_keep] = preds[:, 0]
            results = benchmark.evaluate(full).results
        for _, row in results.iterrows():
            metrics[str(row["Metric"])] = float(row["Score"])
        metrics["main_metric"] = benchmark.main_metric.label
        metrics["main_value"] = float(results.query(
            f"Metric == '{benchmark.main_metric.label}'")["Score"].values[0])
    else:
        y_te = split.y_test
        p = preds[:, 0]
        metrics["overall_test_rmse"] = float(root_mean_squared_error(p, y_te))
        cm = meta["cliff_mol"][split.test_keep]
        m0, m1 = cm == 0, cm == 1
        if m0.any():
            metrics["noncliff_test_rmse"] = float(
                root_mean_squared_error(p[m0], y_te[m0]))
        if m1.any():
            metrics["cliff_test_rmse"] = float(
                root_mean_squared_error(p[m1], y_te[m1]))
        from scipy.stats import spearmanr
        metrics["spearman"] = float(spearmanr(p, y_te).statistic)
        metrics["main_metric"] = "overall_test_rmse"
        metrics["main_value"] = metrics["overall_test_rmse"]

    # disk discipline: 58x5 sweep, ~300 MB ckpt/cell — drop after scoring.
    if not getattr(args, "keep_ckpt", False) and ckpt_dir.exists():
        import shutil
        shutil.rmtree(ckpt_dir, ignore_errors=True)
    return metrics


# -------------------------------------------------------------------- cli ---
def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--benchmark", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--impl", choices=("scratch", "pretrained"),
                    default="pretrained")
    ap.add_argument("--ckpt", default=None,
                    help="GRIT pretraining encoder_step<N>.pt (required "
                         "for --impl pretrained)")
    ap.add_argument("--out", default=None,
                    help="run dir; default output/finetune_g/dev")
    # recipe (defaults = paper H.1.4 FROZEN config, transferred from D-MPNN)
    ap.add_argument("--encoder-lr", type=float, default=5e-5)
    ap.add_argument("--head-lr-mult", type=float, default=10.0)
    ap.add_argument("--weight-decay", type=float, default=0.0)
    ap.add_argument("--warmup-epochs", type=int, default=10)
    ap.add_argument("--final-lr", type=float, default=1e-7)
    ap.add_argument("--init-lr", type=float, default=None,
                    help="warmup floor lr (default 0.1x encoder lr)")
    ap.add_argument("--frozen-encoder-epochs", type=int, default=10)
    ap.add_argument("--max-epochs", type=int, default=50)
    ap.add_argument("--patience", type=int, default=10)
    ap.add_argument("--min-delta", type=float, default=0.0)
    ap.add_argument("--grad-clip", type=float, default=10.0)
    ap.add_argument("--dropout", type=float, default=0.1,
                    help="encoder (node+attn) and FFN dropout "
                         "(pass <0 to inherit pretraining's cfg value)")
    ap.add_argument("--ema-decay", type=float, default=0.99,
                    help="pass -1 to disable (phase-C ModelEMA callback)")
    ap.add_argument("--hidden-dim", type=int, default=256)
    ap.add_argument("--n-layers", type=int, default=1)
    ap.add_argument("--huber-delta", type=float, default=1.0)
    # GRIT spec knobs (defaults = GRITMPNN_DEFAULTS / P3 pretrain config);
    # shrinking d_h/depth/heads is for CPU smoke tests ONLY.
    ap.add_argument("--d-h", type=int, default=None)
    ap.add_argument("--depth", type=int, default=None)
    ap.add_argument("--heads", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--num-workers", type=int,
                    default=int(os.getenv("GJ_NUM_WORKERS", "2")))
    ap.add_argument("--val-frac", type=float, default=0.10)
    ap.add_argument("--shuffle-labels", action="store_true",
                    help="shuffled-label control (permute TRAIN labels)")
    ap.add_argument("--keep-ckpt", action="store_true",
                    help="keep the best Lightning checkpoint dir (default: "
                         "delete after scoring to bound sweep disk use)")
    ap.add_argument("--sweep-tag", default=None)
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.impl == "pretrained" and not args.ckpt:
        print("ERROR: --ckpt required for --impl pretrained", flush=True)
        return 2
    if args.dropout is not None and args.dropout < 0:
        args.dropout = None
    if args.ema_decay is not None and args.ema_decay < 0:
        args.ema_decay = None
    if args.out is None:
        args.out = str(MODELS_DIR / "output" / "finetune_g" / "dev")
    Path(args.out).mkdir(parents=True, exist_ok=True)

    metrics = fit_one(args)

    mode = "shuffled" if args.shuffle_labels else "eval"
    slug = args.benchmark.replace("/", "_")
    row = {
        "benchmark": args.benchmark, "seed": args.seed,
        "task": metrics["task"],
        "mode": mode, "sweep_tag": args.sweep_tag,
        "benchmark_set": (metrics.get("benchmark_set")
                          or ("polaris" if args.benchmark.startswith(
                              ("polaris/", "tdcommons/")) else "moleculeace")),
        "params": {
            "impl": args.impl, "ckpt": str(args.ckpt),
            "encoder_lr": args.encoder_lr, "head_lr_mult": args.head_lr_mult,
            "weight_decay": args.weight_decay,
            "warmup_epochs": args.warmup_epochs, "final_lr": args.final_lr,
            "init_lr": args.init_lr,
            "frozen_encoder_epochs": (args.frozen_encoder_epochs
                                      if args.impl == "pretrained" else 0),
            "max_epochs": args.max_epochs, "early_stop_patience": args.patience,
            "min_delta": args.min_delta, "grad_clip": args.grad_clip,
            "dropout": args.dropout, "ema_decay": args.ema_decay,
            "hidden_dim": args.hidden_dim, "n_layers": args.n_layers,
            "batch_size": args.batch_size, "activation": "relu",
            "loss": "bce" if "val_auroc" in metrics else "huber",
            "shuffle_labels": args.shuffle_labels,
            "d_v": GRITMPNN_DEFAULTS["d_v"], "d_e": GRITMPNN_DEFAULTS["d_e"],
            "d_h": GRITMPNN_DEFAULTS["d_h"], "depth": GRITMPNN_DEFAULTS["depth"],
        },
        "metrics": metrics,
    }
    ps = Path(args.out) / "per_seed"
    ps.mkdir(parents=True, exist_ok=True)
    suffix = "" if mode == "eval" else f"__{mode}"
    # temp + os.replace (MVC driver hardening): a watchdog kill never leaves
    # a truncated per_seed JSON the resume logic would read.
    tmp = ps / f"{slug}__seed{args.seed}{suffix}.json.tmp{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump(row, f, indent=2)
    os.replace(tmp, ps / f"{slug}__seed{args.seed}{suffix}.json")

    result_ledger.record_finetune(
        source=f"finetune_{args.impl}"
        + (f":{args.sweep_tag}" if args.sweep_tag else ""),
        benchmark=args.benchmark, seed=args.seed,
        params=row["params"], metrics=metrics,
        extra={"benchmark_set": row["benchmark_set"], "mode": mode,
               "ckpt": str(args.ckpt), "arch": "grit"})

    print("RESULT_JSON " + json.dumps(row), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
