#!/bin/bash
# Complete the GRIT-joint MVC arms on the LOCAL RTX 6000 (campaign closed,
# card free): expansion ST tail (57 cells) -> full MT panel (150) -> custom
# scorer (auto-detects complete endpoints; study 05 refuses partial panels).
# Resumable: completed cell CSVs skip. Detached via setsid by caller.
set -u
WT=/media/jackson/pciedisk/chemeleon-worktrees/gritjepa2d-bio/models/grit_jepa_2d
S=/home/jackson/src/model-validation-central/studies/grit2dbio
CK=/home/jackson/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint/encoder_step684000.pt
SHA=$(sha256sum $CK | cut -c1-12)
cd $WT
export GPU=0 MVC_G_POOL=2 MG_PY=$HOME/miniforge3/envs/chemeleon/bin/python
export MVC_G_STUDY=$S METHOD_ST=grit2d_st METHOD_MT=grit2d_mt CKPT=$CK SHA=$SHA
echo "joint-MVC completion start $(date) sha=$SHA" >> $S/logs/complete_joint.log
bash scripts/run_mvc_g_st_sweep.sh 2 >> $S/logs/complete_joint.log 2>&1
echo "ST DONE $(date)" >> $S/logs/complete_joint.log
bash scripts/run_mvc_g_mt_sweep.sh 2 >> $S/logs/complete_joint.log 2>&1
echo "MT DONE $(date)" >> $S/logs/complete_joint.log
$HOME/miniforge3/envs/chemeleon/bin/python $WT/scripts/mvc_joint_mvc_score.py biogen >> $S/logs/complete_joint.log 2>&1
$HOME/miniforge3/envs/chemeleon/bin/python $WT/scripts/mvc_joint_mvc_score.py expansion >> $S/logs/complete_joint.log 2>&1
touch $S/.joint_mvc_complete
echo "ALL DONE $(date)" >> $S/logs/complete_joint.log
