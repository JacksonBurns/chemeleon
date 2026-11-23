# Copyright (c) 2026 Jackson Burns. MIT license.
"""Task 5: append the corpus audit run to the atomjepa_2d result ledger.

Reads /media/jackson/pciedisk/unimol/unimol_2d/audit.json (incl. rigr_gate
merged by rigr_audit.py) and appends one row with section="corpus".

Usage:
    conda run -n chemeleon --no-capture-output python scripts/ledger_corpus.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODELS_DIR))

from result_ledger import record, LEDGER_FILE  # noqa: E402

AUDIT = Path("/media/jackson/pciedisk/unimol/unimol_2d/audit.json")


def main() -> int:
    a = json.loads(AUDIT.read_text())
    gate = a.get("rigr_gate", {})
    record(
        source="corpus",
        benchmark="unimol_19m/atomjepa2d_canonical_split",
        seed=0,
        params={"min_atoms": a["filters"]["min_atoms"],
                "max_atoms": a["filters"]["max_atoms"],
                "drop_multi_fragment": a["filters"]["drop_multi_fragment"],
                "workers": a["workers"]},
        metrics={
            "raw_lines": a["raw_lines"],
            "parse_failures": a["parse_failures"],
            "dropped_by_size": a["dropped_by_size"],
            "dropped_by_fragment": a["dropped_by_fragment"],
            "excluded_valid_overlap": a["excluded_valid_overlap"],
            "duplicates_removed": a["duplicates_removed"],
            "final_train_count": a["final_train_count"],
            "final_valid_count": a["final_valid_count"],
            "overlap_of_valid_with_train": a["overlap_of_valid_with_train"],
            "avg_atoms_final_train": a["avg_atoms_final_train"],
            "max_atoms_final_train": a["max_atoms_final_train"],
            "rigr_success_frac": gate.get("success_frac"),
            "rigr_d_v": gate.get("d_v"),
            "rigr_d_e": gate.get("d_e"),
            "rigr_mol_per_s_per_core": gate.get("mol_per_s_per_core"),
            "rigr_gate_pass": gate.get("gate", {}).get("ALL"),
            "wall_s": a.get("wall_s"),
        },
        extra={"section": "corpus",
               "audit_path": str(AUDIT),
               "train_path": "/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles",
               "valid_path": "/media/jackson/pciedisk/unimol/unimol_2d/valid_canonical.smiles",
               "built_at": a.get("built_at")},
    )
    print(f"appended to {LEDGER_FILE}", flush=True)
    # verify it landed
    rows = [json.loads(l) for l in open(LEDGER_FILE) if l.strip()]
    assert rows[-1]["source"] == "corpus", rows[-1]
    print(json.dumps(rows[-1], indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
