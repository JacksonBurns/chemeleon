# Copyright (c) 2026 Jackson Burns. MIT license.
"""Persistent per-run ledger of GraphTM results (hyperparameters + scores).

Every fit (hpopt trial or final benchmark evaluation) appends one JSON line to
runs.jsonl so we accumulate a corpus of "which TM settings work for which
chemistry task" -> intelligent defaults for future projects. Callers do NOT
need to dedupe; this appends.

Usage:
    from result_ledger import record
    record(
        source="hpopt", benchmark="tdcommons/dili", seed=42,
        params={...hyperparameters...},
        metrics={"auc": 0.71, "pr_auc": 0.4, "wall_s": 14.2, "n_train": 379},
    )
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

LEDGER_DIR = Path(os.getenv("TM_LEDGER_DIR", Path(__file__).resolve().parent / "output" / "ledger"))
LEDGER_FILE = LEDGER_DIR / "runs.jsonl"

PARAM_KEYS = (
    "clauses", "T", "s", "depth", "epochs", "hypervector_size",
    "hypervector_bits", "one_hot", "message_size", "message_bits",
    "max_included_literals", "task", "reg_mode", "n_bins", "s_norm",
    "n_thresholds", "features", "ensemble",
    # --- phase C (finetune) additions; phases A/B rows leave these null ---
    "impl", "ckpt", "encoder_lr", "head_lr", "head_lr_mult", "weight_decay",
    "batch_size", "max_epochs", "early_stop_patience", "min_delta",
    "grad_clip", "dropout", "ema_decay", "frozen_encoder_epochs",
    "warmup_epochs", "loss", "shuffle_labels", "hidden_dim", "n_layers",
    "activation", "d_v", "d_e", "d_h",
)


def record(source: str, benchmark: str, seed: int, params: dict,
           metrics: dict, extra: dict | None = None) -> None:
    """Append one run record (never raises on I/O: best-effort, prints warning)."""
    row = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": source,           # hpopt | final | dev
        "benchmark": benchmark,
        "seed": seed,
        "params": {k: params.get(k) for k in PARAM_KEYS},
        "metrics": metrics,
    }
    if extra:
        row["extra"] = extra
    try:
        LEDGER_DIR.mkdir(parents=True, exist_ok=True)
        with open(LEDGER_FILE, "a") as f:
            f.write(json.dumps(row) + "\n")
    except OSError as e:  # pragma: no cover
        print(f"[ledger] WARN: could not append: {e}")


def record_finetune(source: str, benchmark: str, seed: int, params: dict,
                    metrics: dict, extra: dict | None = None) -> None:
    """Phase-C convenience: section="finetune" + full params passthrough.

    The TM-era record() keeps only PARAM_KEYS; the finetune recipe keys were
    added to PARAM_KEYS, and anything else lives under extra["finetune_params"]
    so the ledger never silently drops the recipe that produced a row.
    """
    known = {k: params.get(k) for k in PARAM_KEYS}
    unknown = {k: v for k, v in params.items() if k not in PARAM_KEYS}
    ex = {"section": "finetune", **(extra or {})}
    if unknown:
        ex["finetune_params"] = unknown
    record(source, benchmark, seed, params, metrics, extra=ex)


def load_all() -> list[dict]:
    if not LEDGER_FILE.exists():
        return []
    with open(LEDGER_FILE) as f:
        return [json.loads(line) for line in f if line.strip()]
