"""Append the pcba_prep corpus row to models/atomjepa_2d/output/ledger/runs.jsonl."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.home() / "chemeleon-working/models/atomjepa_2d"))
import result_ledger

AUDIT = Path("/media/jackson/pciedisk/pcba/bio2d/audit.json")
PREP = Path("/media/jackson/pciedisk/pcba/monroe/prep_info.json")
BENCH = Path("/media/jackson/pciedisk/pcba/bio2d/benchmarks/benchmarks.json")

audit = json.loads(AUDIT.read_text())
prep = json.loads(PREP.read_text())
bench = json.loads(BENCH.read_text())
pt = audit["positive_rate_stats_train"]

metrics = {
    "raw_parquet_rows": audit["raw_parquet_rows"],
    "raw_rows_nominal": audit["raw_rows"],
    "dedup_by_inchi": audit["dedup_by_inchi"],
    "assays_in": audit["assay_filter"]["input"],
    "assays_kept": audit["assay_filter"]["kept"],
    "train_canon_parse_fail": audit["canonicalize"]["train"]["parse_fail"],
    "train_canon_drop_size": audit["canonicalize"]["train"]["drop_size"],
    "train_canon_drop_fragment": audit["canonicalize"]["train"]["drop_fragment"],
    "train_canon_dups_removed": audit["canonicalize"]["train"]["duplicates_removed"],
    "val_canon_parse_fail": audit["canonicalize"]["val"]["parse_fail"],
    "val_canon_drop_size": audit["canonicalize"]["val"]["drop_size"],
    "val_canon_drop_fragment": audit["canonicalize"]["val"]["drop_fragment"],
    "val_canon_dups_removed": audit["canonicalize"]["val"]["duplicates_removed"],
    "excluded_as_benchmark_test_from_train": audit["excluded_as_benchmark_test_from_train"],
    "final_train_count": audit["final_train_count"],
    "final_val_count": audit["final_val_count"],
    "train_test_smiles_overlap": audit["train_test_smiles_overlap"],
    "label_density_train": pt["label_density"],
    "pos_rate_median_train": pt["pos_rate_median"],
    "pos_rate_mean_train": pt["pos_rate_mean"],
    "benchmark_test_canonical_union": audit["benchmark_test_smiles"]["canonical_union"],
    "benchmark_test_mols_in_val": audit["monroe_routing_audit"]["test_mols_found_in_val"],
    "benchmark_test_mols_in_pcba_pct": round(100.0 * audit["monroe_routing_audit"]["test_mols_found_in_val"] / audit["benchmark_test_smiles"]["canonical_union"], 2),
    "n_benchmarks": bench["n_polaris_ok"] + bench["n_mace_ok"],
}
result_ledger.record(
    source="corpus",
    benchmark="pcba/bio2d_strict_benchmark_aware",
    seed=audit["manifest"]["seed"],
    params={},
    metrics=metrics,
    extra={"section": "pcba_prep",
           "audit_path": str(AUDIT),
           "corpus_dir": "/media/jackson/pciedisk/pcba/bio2d",
           "monroe_dir": "/media/jackson/pciedisk/pcba/monroe",
           "monroe_commit": prep.get("monroe_commit"),
           "versions": prep.get("versions"),
           "strict_mode": True},
)
print("ledger row appended:", json.dumps(metrics, indent=2)[:400])
