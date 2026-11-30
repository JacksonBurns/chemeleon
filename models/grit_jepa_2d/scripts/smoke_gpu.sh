# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT-JEPA-2D P0 GPU smoke.
#
# Conventions (Jackson, non-negotiable):
#   * Idle-check the GPU FIRST — nvidia-smi must show ~0-900 MiB used
#     (839 MiB = idle baseline). If a heavy job is running, DO NOT launch.
#   * Long outputs go to a file, NEVER `conda run ... | tee`.
#   * One GPU job at a time on this shared box.
set -euo pipefail

MODEL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY=~/miniforge3/envs/chemeleon/bin/python
OUT="$MODEL_DIR/output/smoke_p0"
mkdir -p "$OUT"

echo "== GPU idle check (expect <= ~900 MiB used) =="
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv

"$PY" "$MODEL_DIR/gritjepa2d/_smoke.py" > "$OUT/console.log" 2>&1
echo "== smoke wrote $OUT/console.log =="
tail -n 40 "$OUT/console.log"
