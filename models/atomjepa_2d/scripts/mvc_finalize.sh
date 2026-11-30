#!/bin/bash
# Finalize: fill study.json/STATUS placeholders, build MVC_RESULTS.md, commit
# both repos. Run after "WATCHDOG ALL DONE".
set -u
export PATH=/media/jackson/pciedisk/conda-envs/mvc/bin:$PATH
S=~/src/model-validation-central/studies/atomjepa2d

# GPU hours from the ledger (solo-equivalent serialized sum)
GH=$(/media/jackson/pciedisk/conda-envs/mvc/bin/python \
     ~/chemeleon-working/models/atomjepa_2d/scripts/mvc_gpu_hours.py)
echo "$GH"

# study.json findings
python ~/src/mvc-exploration/fill_findings.py

# MVC_RESULTS.md
python ~/src/mvc-exploration/build_mvc_results_md.py \
    --gpu-hours "$(echo $GH | grep -oP 'total \K[0-9.]+')"

# STATUS.md placeholders
TOT=$(/media/jackson/pciedisk/conda-envs/mvc/bin/python - <<'PY'
import json
from pathlib import Path
L = Path.home()/"chemeleon-working/models/atomjepa_2d/output/ledger/runs.jsonl"
st=mt=0.0; nst=nmt=0
for line in L.read_text().splitlines():
    r=json.loads(line)
    if r.get("extra",{}).get("section")!="mvc": continue
    if r["source"].startswith("mvc_st"): st+=r["metrics"]["wall_s"]; nst+=1
    elif r["source"].startswith("mvc_mt"): mt+=r["metrics"]["wall_s"]; nmt+=1
print(f"{nst}|{nmt}|{(st+mt)/3600:.1f}")
PY
)
IFS='|' read -r NST NMT GPUH <<< "$TOT"
STC=$(ls $S/predictions/biogen/atomjepa2d_st $S/predictions/expansion/atomjepa2d_st 2>/dev/null | grep -c csv)
MTC=$(ls $S/predictions/biogen/atomjepa2d_mt $S/predictions/expansion/atomjepa2d_mt 2>/dev/null | grep -c csv)
sed -i "s/__ST_CELLS__/${STC}/; s/__MT_CELLS__/${MTC}/; s/__GPUH__/${GPUH}/" \
    ~/chemeleon-working/models/atomjepa_2d/STATUS.md
echo "ST files: $STC  MT files: $MTC  GPU-h: $GPUH"

# commit MVC branch
cd ~/src/model-validation-central
git add studies/atomjepa2d 2>/dev/null
git -c user.name="Hermes" -c user.email="hermes@local" commit -q -m "Atom-JEPA-2D study complete: st (375) + mt (150) arms, scored

Both fitted arms complete: predictions/<ds>/atomjepa2d_{st,mt} (225+150
and 75+75 CSVs), fold_metrics, Tukey/summary tables, figures,
diagnostics + timing, calls/levers/size/cost. Frozen H.1.4 recipe
throughout; seeds 0xF00D+100r+f; ckpt sha f0eff53b5275...
study.json + README findings filled from the scored tables." 2>/dev/null \
  || echo "nothing new to commit"
git log --oneline -1

# commit chemeleon-working artifacts
cd ~/chemeleon-working
git add models/atomjepa_2d/STATUS.md models/atomjepa_2d/MVC_RESULTS.md 2>/dev/null
git -c user.name="Hermes" -c user.email="hermes@local" commit -q -m "MVC benchmark: Atom-JEPA-2D results vs all published baselines

MVC_RESULTS.md: head-to-head st+mt vs lgbm, chemprop_st, chemprop,
chemeleon, monroe, atomjepa_ft (3D, fold_metrics-level join); per-
endpoint ranks, Tukey tiers, fold-paired win/tie/loss. STATUS.md:
the 'MVC benchmark' section (protocol gates, files, regime note).
Ledger: one section=mvc row per fold-fit (${NST} st + ${NMT} mt)." 2>/dev/null \
  || echo "nothing new to commit"
git log --oneline -1
echo "FINALIZE DONE"
