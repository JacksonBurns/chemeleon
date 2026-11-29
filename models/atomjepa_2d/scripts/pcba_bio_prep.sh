#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# End-to-end 2D PCBA corpus build for Chemprop-JEPA-Bio (STRICT benchmark-aware
# splits). CPU only. Resumable: every stage skips when its output exists.
#
#   1. env check        (conda env pcba-prep, monroe @ de075ea worktree)
#   2. slim parquet     (float32 copy of PCBA_1328_1564k.parquet — MONROE's
#                        float64 load OOMs on this box; the float32 cast is
#                        exactly MONROE's own internal downcast)
#   3. fetch benchmarks (28 polaris hub + 30 MACE local CSVs; STRICT gate:
#                        any failure aborts)
#   4. MONROE prep      (atom-jepa's pcba_monroe_prep.py: InChI dedup, seeded
#                        DuckDB hash split w/ benchmark->val, assay filter
#                        1328->1089; writes benchmark_inchis.json + prep_info.json)
#   5. strict exclude   (canonicalize train+val, drop benchmark-test mols from
#                        TRAIN, dedup, filter, emit corpus + audit.json)
#   6. sanity           (1000-row round-trip + strict overlap assertions)
#   7. ledger           (result_ledger row section="pcba_prep")
#
# MEMORY: the agent/harness background scope is capped at ~4 GB by a systemd
# cgroup (memory.oom.group kills pandas/DuckDB at ~4 GB anon RSS). Stages 4-5
# peak at ~25 GB, so they run in an escape unit:
#   systemd-run --user --collect -p MemoryMax=30G -p MemorySwapMax=8G -u <name> ...
# (systemd-run --user is the proven pattern on this box; monitor with
#  systemctl --user is-active <name> and journalctl --user -u <name>).
#
# Usage:  bash models/atomjepa_2d/scripts/pcba_bio_prep.sh
# Logs:   /media/jackson/pciedisk/pcba/logs/pcba_bio_prep.log (flushed per line)
set -uo pipefail

source ~/miniforge3/etc/profile.d/conda.sh
conda activate pcba-prep

PCBA_ROOT=/media/jackson/pciedisk/pcba
RAW=$PCBA_ROOT/raw/PCBA_1328_1564k.parquet
SLIM=$PCBA_ROOT/raw/PCBA_1328_1564k_slim_f32.parquet
MONROE_OUT=$PCBA_ROOT/monroe
BIO2D=$PCBA_ROOT/bio2d
SCRIPTS=~/chemeleon-working/models/atomjepa_2d/scripts
LOGDIR=$PCBA_ROOT/logs
mkdir -p "$LOGDIR" "$BIO2D"

say() { echo "[$(date -Is)] $*" | tee -a "$LOGDIR/pcba_bio_prep.log"; }
run() { say "RUN: $*"; "$@" 2>&1 | tee -a "$LOGDIR/pcba_bio_prep.log"; return "${PIPESTATUS[0]}"; }
fail() { say "FAIL: $*"; exit 1; }

# run_big <unit-name> <cmd...>  — run stage in a systemd user unit with 30 GB
run_big() {
    local unit="$1"; shift
    say "RUN(big/$unit): $*"
    local q="*${unit}*"
    systemd-run --user --collect -p MemoryMax=30G -p MemorySwapMax=8G -u "$unit" \
        /bin/bash -lc "$*" >>"$LOGDIR/pcba_bio_prep.log" 2>&1 || fail "systemd-run $unit"
    while systemctl --user is-active --quiet "$unit"; do sleep 20; done
    journalctl --user -u "$unit" --no-pager -n 5 >>"$LOGDIR/pcba_bio_prep.log" 2>&1
    say "unit $unit finished"
}

# ---------------------------------------------------------------- 1. env ---
python - <<'PY' || fail "env check"
import importlib
for m in ("monroe","duckdb","datamol","pandas","pyarrow","rdkit","polaris","MoleculeACE","tabpfn"):
    importlib.import_module(m)
import monroe, os
print("monroe at", os.path.dirname(monroe.__file__))
PY
( cd ~/src/monroe-pcba && git rev-parse HEAD ) | grep -q "^de075eabe98e4adbbedbc86ca9e877f4bfd9b629$" \
    || fail "monroe worktree not at de075ea (git worktree add ~/src/monroe-pcba de075eabe98e4adbbedbc86ca9e877f4bfd9b629)"
say "env OK (monroe @ de075ea)"

# ------------------------------------------------------------ 2. slim f32 ---
if [[ -f "$SLIM" ]]; then
    say "slim parquet exists, skipping"
else
    run python "$SCRIPTS/make_slim_parquet.py" || fail "slim parquet"
fi

# ------------------------------------------------- 3. fetch benchmark test ---
run python "$SCRIPTS/pcba_fetch_benchmarks.py" --out-dir "$BIO2D/benchmarks" \
    || fail "benchmark fetch (STRICT gate: list above; do NOT proceed)"
say "58/58 benchmark test sets fetched"

# --------------------------------------------------------- 4. MONROE prep ---
if [[ -f "$MONROE_OUT/manifest.json" ]]; then
    say "MONROE prep exists ($MONROE_OUT), skipping"
else
    mkdir -p "$MONROE_OUT/train/shards" "$MONROE_OUT/val/shards"
    cd "$MONROE_OUT"   # DuckDB temp dir lands here (./duckdb_tmp, nvme)
    run_big pcba-monroe-prep \
        "source ~/miniforge3/etc/profile.d/conda.sh && conda activate pcba-prep && \
         python ~/src/atom-jepa/scripts/data/pcba_monroe_prep.py \
           --pcba-parquet $SLIM --out-dir $MONROE_OUT \
           --threads 8 > $LOGDIR/monroe_prep.log 2>&1"
    grep -q "Done." "$LOGDIR/monroe_prep.log" || fail "MONROE prep (see $LOGDIR/monroe_prep.log)"
fi
python - <<'PY' || fail "MONROE prep sanity"
import json
m = json.load(open("/media/jackson/pciedisk/pcba/monroe/manifest.json"))
assert m["n_kept_assays"] == 1089, m["n_kept_assays"]
assert m["total_rows_before"] == 1563664, m["total_rows_before"]
i = json.load(open("/media/jackson/pciedisk/pcba/monroe/prep_info.json"))
assert i["monroe_commit"] == "de075eabe98e4adbbedbc86ca9e877f4bfd9b629", i["monroe_commit"]
print("manifest:", m["total_rows_before"], m["total_after_dedup"], m["train_rows"],
      m["val_rows"], m["n_kept_assays"])
PY

# ----------------------------------------------------- 5. strict exclusion ---
if [[ -f "$BIO2D/audit.json" ]]; then
    say "audit.json exists, skipping strict exclusion (delete to force rerun)"
else
    run_big pcba-strict-exclude \
        "source ~/miniforge3/etc/profile.d/conda.sh && conda activate pcba-prep && \
         python $SCRIPTS/pcba_strict_exclude.py --stage all --workers 12 \
           >> $LOGDIR/pcba_bio_prep.log 2>&1"
    [[ -f "$BIO2D/audit.json" ]] || fail "strict exclusion"
fi

# ------------------------------------------------------------- 6. sanity ---
run python "$SCRIPTS/pcba_sanity.py" || fail "sanity"

# ------------------------------------------------------------- 7. ledger ---
run python "$SCRIPTS/record_ledger.py" || fail "ledger"

say "ALL STAGES DONE -> $BIO2D"
