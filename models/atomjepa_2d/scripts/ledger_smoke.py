# Copyright (c) 2026 Jackson Burns. MIT license.
"""Append the phase-B pretraining smoke run to the atomjepa_2d result ledger
(section="pretrain"). Reads the smoke run's metrics.jsonl + config.

Usage:
    conda run -n chemeleon --no-capture-output python scripts/ledger_smoke.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODELS_DIR))

from result_ledger import record, LEDGER_FILE  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", default=str(MODELS_DIR / "output" / "smoke_b"))
    ap.add_argument("--benchmark", default="unimol_2d/pretrain_smoke")
    ap.add_argument("--arm", default="joint")
    ap.add_argument("--dtype", default="bf16")
    args = ap.parse_args()

    run = Path(args.run_dir)
    recs = [json.loads(l) for l in open(run / "metrics.jsonl") if l.strip()]
    steps = [r for r in recs if "step" in r and "loss" in r]
    done = [r for r in recs if r.get("event") == "done"]
    if not steps:
        print("no step records found; nothing to ledger", flush=True)
        return 1
    first, last = steps[0], steps[-1]
    rms = [r["rankme"] for r in steps if "rankme" in r]
    ars = [r["alpha_req"] for r in steps if "alpha_req" in r]
    metrics = {
        "steps": last["step"],
        "loss_first": first["loss"],
        "loss_last": last["loss"],
        "L_sub_last": last.get("L_sub"),
        "L_atom_last": last.get("L_atom"),
        "steps_per_s_last": last.get("steps_per_s"),
        "mol_s_last": last.get("mol_s"),
        "peak_gb": last.get("peak_gb"),
        "rankme_first": rms[0] if rms else None,
        "rankme_last": rms[-1] if rms else None,
        "alpha_req_first": ars[0] if ars else None,
        "alpha_req_last": ars[-1] if ars else None,
        "n_skipped": done[-1]["skipped"] if done else last.get("n_skipped"),
        "n_samples": done[-1]["samples"] if done else last.get("n_samples"),
        "skip_rate": done[-1]["skip_rate"] if done else None,
    }
    record(
        source="pretrain",
        benchmark=args.benchmark,
        seed=42,
        params={"epochs": None, "batch_size": 256},
        metrics=metrics,
        extra={"section": "pretrain", "run_dir": str(run),
               "arm": args.arm, "dtype": args.dtype},
    )
    rows = [json.loads(l) for l in open(LEDGER_FILE) if l.strip()]
    assert rows[-1]["source"] == "pretrain", rows[-1]
    print(f"appended to {LEDGER_FILE}", flush=True)
    print(json.dumps(rows[-1], indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
