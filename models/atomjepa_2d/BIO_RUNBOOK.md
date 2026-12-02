# Chemprop-JEPA-BIO stage-2 — launch runbook (post-GRIT)

Worktree: `/media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio`,
branch `dev/atomjepa2d-bio`, module dir `models/atomjepa_2d`.
Status: stage-2 code + tests repaired and CPU-validated (BIO_FIX_NOTES.md);
dry-run driver test green. **Nothing below is launched — this is the
immediate post-GRIT ladder.**

## Context

- Stage-1 (joint JEPA, 684k steps) encoder:
  `/home/jackson/chemeleon-working/models/atomjepa_2d/output/pretrain_joint/encoder_step684000.pt`
  (34 MB, pure `BondMessagePassing` state_dict) + `latest.pt` (364 MB:
  predictor/EMA-target/optimizer) — READ-ONLY reference, already wired as
  the launcher default.
- PCBA bio2d corpus: `/media/jackson/pciedisk/pcba/bio2d/` —
  train.smiles 1,337,298 lines, labels_train.npy 1,337,298×1089 float32
  (mmap, 5.84 GB file, row-slice access only), val 158,749, K=1089 assays.
- Objective: `L = 1.0·L_jepa + 10.0·L_uw` (masked focal γ=2.0 α=0.25 →
  uncertainty weighting, init −0.5, mask_absent, mean). LR frozen:
  `7e-5·sqrt(256/32) = 1.9799e-4` (--lr 0). bs 256, fp16 GradScaler,
  predictor warmup 1000 steps (encoder frozen, lr-enc 0).
- GPU: single shared RTX 6000. GRIT pretraining (PID 142302, ETA ≈ Dec 6)
  owns it until it exits. Every stage-2 run is the ONLY compute app.

## Ladder (exact, in order)

### 0. Gate on GRIT

```bash
nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader
# must be EMPTY before launching (GRIT done, no strays). GRIT's own ledger/
# STATUS must show DONE first.
cd /media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio/models/atomjepa_2d
git status --short          # clean
```

### 1. CPU sanity (10 s, GPU-free, safe while GRIT runs)

```bash
cd models/atomjepa_2d
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=4 \
  ~/miniforge3/envs/chemeleon/bin/python -m pytest -q tests/test_bio2d.py \
  -p no:cacheprovider
# expect: 15 passed (13 fixtures + 2 stage-2 CPU dry-runs)
```

### 2. MINI (pre-registered gate run: 100k-mol head, 5000 steps, seed 42)

```bash
cd /media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio/models/atomjepa_2d
mkdir -p output/pretrain_bio_mini
setsid nohup scripts/run_bio_stage2_mini.sh \
  > output/pretrain_bio_mini/console.log 2>&1 &
tail -f output/pretrain_bio_mini/train_log.txt
```

What to watch in `train_log.txt` / `metrics.jsonl`:
- `steps_per_s` ≥ ~3.5 (see projections; fp16 GradScaler active —
  `scaler._enabled` true on cuda).
- `focal_mean` ~0.6–0.7 at step 100 and falling; `sup_loss` finite;
  `tasks_present_frac` (≈ 12% label density ⇒ most of 1089 tasks present
  per bs-256 batch).
- `encoder_frozen=1` for steps < 1000 (predictor warmup), then 0;
  `lr_enc` ramps from 0 after unfreeze.
- If loss goes inf/nan or the scaler persistently skips (scale drops):
  grit-P1 lesson — set GradScaler `init_scale=4096` (one-line in
  `train2.py`: `torch.amp.GradScaler(device, enabled=..., init_scale=4096)`).
  Default 65536 overflowed the 1089-task focal in grit P1 on sm_75.
- Checkpoints: `encoder_step5000.pt` + `head_step5000.pt` + `latest.pt`
  (resume: `RESTART=1 scripts/run_bio_stage2_mini.sh`).

PROJECTED mini time: 5000 steps; stage-1 D-MPNN anchor 8.25 steps/s
(3 encoder fwd + 1 bwd). Stage-2 adds a 4th fwd (online full-mol encoder
for the supervised head) + a 2nd encoder bwd path ⇒ 4.5–6.5 steps/s ⇒
**≈ 13–19 min** + 5 val evals (20k mols, full_only: ~1.5–3 min each) ⇒
**≈ 25–35 min total (PROJECTED)**.

### 3. GATE (pre-registered, frozen — no gate-tuning after results)

Proxy family (6, seed 42, max-epochs 20, driver defaults), via
`scripts/finetune_proxy.sh` with its PROXIES overridden:

```bash
cd /media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio/models/atomjepa_2d
# bio-mini arm:
PROXIES="polaris/pkis2-ret-wt-cls-v2 tdcommons/pgp-broccatelli tdcommons/ames \
CHEMBL1862_Ki CHEMBL4005_Ki tdcommons/herg" \
CKPT=output/pretrain_bio_mini/encoder_step5000.pt \
OUT=output/finetune/proxies_bio_mini TAG=proxies_bio_mini \
  scripts/finetune_proxy.sh 42
# ego-684k baseline arm (identical protocol):
PROXIES=... CKPT=/home/jackson/chemeleon-working/models/atomjepa_2d/output/pretrain_joint/encoder_step684000.pt \
OUT=output/finetune/proxies_ego684k TAG=proxies_ego684k \
  scripts/finetune_proxy.sh 42
```

PASS iff bio-mini beats ego on **≥ 2 of the 6** by MORE THAN 2×σ
(σ: herg 0.0220, ames 0.0055, 1862 0.0217, 4005 0.0321, pkis2 0.0860,
pgp 0.0300; 2σ: 0.0439/0.0110/0.0434/0.0642/0.1719/0.0599; cls =
val_auroc higher-better, reg = val_mae lower-better). Arithmetic belongs in
`scripts/bio_mini_gate.py` per train2.py — **not yet written** (see Risks).
PROJECTED proxy time: 2×6 proxies × max-epochs 20; phase-C/D 8-proxy passes
ran ~1.5–3 h ⇒ **≈ 3–6 h (PROJECTED)**.
On FAIL: do NOT launch full; write the verdict in STATUS.md phase IV.

### 4. FULL (10 epochs, 1.34M mols, 52,238 steps @ bs 256, seed 42)

```bash
cd /media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio/models/atomjepa_2d
mkdir -p output/pretrain_bio_full
setsid nohup scripts/run_bio_stage2_full.sh \
  > output/pretrain_bio_full/console.log 2>&1 &
tail -f output/pretrain_bio_full/train_log.txt
```

- ckpt cadence 5000 (10×: encoder_step<N>.pt 34 MB + head_step<N>.pt ~9 MB +
  rolling latest.pt 364 MB ⇒ ~0.8 GB disk; nvme has 479 GB — fine; the
  root disk (12 GB free) is NOT involved).
- eval-every 1000, val-limit 20k: 52 evals ≈ 1.3–2.6 h (PROJECTED) —
  raise `EVAL_EVERY=2000` to halve.
- best-auroc saves `best_encoder.pt`/`best_head.pt` continuously.
- rankme/alpha_req every 4000 on pooled target reps (collapse watchdog —
  rankme should not flatline; stage-1 fell 35→18.9 under collapse risk,
  that's what this is for).
- Ledger row at exit: `section="pretrain_bio"` (`result_ledger.record`,
  source `pretrain_bio:bio2d_stage2_full`).
- Resume: `RESTART=1 scripts/run_bio_stage2_full.sh` (loads latest.pt:
  step/optimizer/scaler/RNG; proven round-trip by the CPU dry-run test).

PROJECTED full time: 52,238 / (4.5–6.5 sps) = 7.4–10.8 days of steady
compute ⇒ **≈ 7.5–11 days (PROJECTED)** + evals. Stage-1's 8.25 sps anchor
was 3 fwd/1 bwd; stage-2 is 4 fwd/2 bwd + 1089-task head + CPU featurizer
load (1.34M mols × 10 epochs through 8 workers — keep workers ≥ 8; if
`steps_per_s` < 3, check `mol_s` vs featurizer throughput: workers are the
usual bottleneck on this box). Do not schedule anything else on the GPU for
1–1.5 weeks.

## Watchdog pattern (mvc_watchdog.sh style, notes)

```bash
# after launch, detached:
setsid nohup bash -c '
  while true; do
    if grep -q "DONE step=" output/pretrain_bio_full/train_log.txt; then break; fi
    if ! pgrep -f "atomjepa2d.train2.*pretrain_bio_full" > /dev/null; then
      echo "$(date): driver dead; relaunching with resume" >> output/pretrain_bio_full/watchdog.log
      RESTART=1 scripts/run_bio_stage2_full.sh >> output/pretrain_bio_full/console.log 2>&1
    fi
    sleep 300
  done' >> output/pretrain_bio_full/watchdog.log 2>&1 &
```

Resume-safe by construction (latest.pt written at every ckpt step; a crash
between ckpts costs ≤ ckpt-every steps). Never `renice`; keep
`--num-workers 8`.

## Risks

1. **`scripts/bio_mini_gate.py` missing** — train2.py's pre-registered gate
   names it for the 2σ arithmetic; write it before running the gate (reads
   the two proxy OUT dirs, prints per-proxy Δ vs 2σ, PASS/FAIL).
2. **fp16 overflow on the 1089-task focal** — mitigations: focal casts
   logits to fp32 (done), GradScaler auto-skips; if scale collapses,
   init_scale=4096 (grit P1 lesson).
3. **Featurizer throughput** — 1.34M mols/epoch × 10; RIGR RDKit is the
   CPU bottleneck at 8 workers (stage-1 experience: ~1000–2100 mol/s
   GPU-side; featurizer ~3–5k mol/s multicore). Watch `mol_s` vs
   `steps_per_s*256` — mismatch = workers starved ⇒ bump
   `--num-workers` (env RAM: each worker ~200–400 MB RSS + 5.84 GB label
   mmap shared).
4. **Val NaN AUROC tasks** — min_positives=10 gate; with 20k-mol val
   limit expect ~400–700 of 1089 tasks scored; record `val/auroc_tasks`
   for comparability.
5. **Ledger writes** land in worktree `output/ledger/runs.jsonl`
   (gitignored) — main checkout untouched.
6. GRIT ETA slip ⇒ mini gate can run its CPU parts (step 1) anytime, GPU
   parts strictly after nvidia-smi empties.
