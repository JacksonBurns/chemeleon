# AtomJEPA-2D-Bio-v2 — the global-JEPA swing (started 2026-12-12)

Goal: add table rows **AtomJEPA-2D-Bio-v2** (fine-tuned) and
**AtomJEPA-2D-Bio-v2 + TabPFN 2.0**. Thesis: our atom-level objective is
good; the embedding lacks a *global* self-prediction target (measured:
PR 35.1, 27% variance beyond top-100 dims vs Monroe 19.3 / 97% in 100).
Fix = train from scratch with the tri-objective; 2D is all you need.

Design decisions (Jackson, Dec 11): from scratch (no stage-3 on champion);
d_h = 768 (Monroe embedding size == chemprop hidden); **mean** aggregation
(v1 verbatim); lambda_global = 1.0 (equal weight, no mini/probe tuning);
no minis — straight to FULL runs; eval = full suite fine-tune + TabPFN-2.0.

Code (branch `dev/atomjepa2d-bio-v2`, worktree atomjepa2d-bio):
- `atomjepa2d/model.py`: D_H env knob (ATOMJEPA_D_H), PRED_D_H=D_H//2,
  predictor `global_head`, direction_loss L_global = MSE(student pooled
  ctx, EMA teacher pooled FULL-graph embedding), forward lambda_global.
- `atomjepa2d/train.py --lambda-global`; `train2.py --lambda-global`
  (env default ATOMJEPA_LAMBDA_GLOBAL).
- `chemprop_ext/mpnn_jepa.py`: JEPAMP_DEFAULTS d_h env-driven (fine-tune,
  eval, MVC inherit the width).
- Smoke verified: d_h 768 tri-loss forward + strict-load into stock
  chemprop BondMessagePassing(d_h=768) (`_smoke_v2.py`).
- Embed pipeline: `~/src/monroe/scripts/evaluation/bio_tabpfn2_embed.py`
  now takes AJ_EMB_CKPT / AJ_EMB_TAG / ATOMJEPA_D_H.
- `~/src/monroe`: monroe-v2 full-row pipeline (gpu venv
  /media/jackson/pciedisk/venvs/monroe-gpu, TABPFN_MODEL_VERSION=v2,
  spawn pools, 20G systemd scopes — Hermes worker scopes have MemoryMax).

Runs (local RTX 6000; Estes DNS unreachable Dec 12 00:45):
1. STAGE 1: scripts/run_v2_stage1_full.sh — UniMol 684k steps, bs 256,
   lr 4.84e-4, fp16, lam 1/1/1, out output/pretrain_joint_v2.
   Launched 00:45, 13.4 steps/s -> ETA ~15:00 Dec 12.
2. STAGE 2: scripts/run_v2_stage2_full.sh — PCBA-bio 52,238 steps
   (10 ep), lr 0 (=1.9799e-4), sup-weight 10, lam_global 1,
   continue from pretrain_joint_v2 ckpt. Auto-chained. ETA ~19:00 Dec 12.
3. EMBED: v2 encoder over 68,330 campaign molecules -> v2 embeddings npy.
4. FINE-TUNE EVAL: run_finetune_sweep (polaris/mace, 5 seeds) + MVC
   ST/MT sweeps with ATOMJEPA_D_H=768.
5. TABLES: wtl_final_table.py — add v2 rows (DISPLAY_ORDER/TRAINED),
   regenerate two-panel figure + audits.

Ledger: output/pretrain_joint_v2/train_log.txt, output/pretrain_bio_v2/.
Decision record: campaign closed Dec 11 (Monroe 52/52 tie panel A; Bio
crown panel B). v2 aims: leaderboard >= 42, MVC ST >= 10, fine-tuned
MACE >= 20, Panel B > 48 (beats Bio v1).
