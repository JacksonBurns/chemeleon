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


def load_all() -> list[dict]:
    if not LEDGER_FILE.exists():
        return []
    with open(LEDGER_FILE) as f:
        return [json.loads(line) for line in f if line.strip()]
