# GRIT-BIO stage-2 (PCBA multitask + GRIT-JEPA) — launch runbook

Worktree: `/media/jackson/pciedisk/chemeleon-worktrees/gritjepa2d-bio`,
branch `dev/gritjepa2d-bio` (from dev/gritjepa2d), module dir
`models/grit_jepa_2d`. Status: stage-2 code + CPU tests validated on this
box **while the GRIT stage-1 pretrain owns the GPU** (zero-GPU discipline
per campaign rule). Nothing below is GPU-launched until the pretrain is
DONE — the runbook is the post-P3 ladder for queue step 8.

## Context (plan queue)

The campaign plan (`~/.hermes/plans/2026-11-30_monroe-jepa-2d-grit-plan.md`)
runs the Bio ladder for GRIT **after** the D-MPNN Bio ladder
(atomjepa2d-bio @ bce08ab — repaired reference this port mirrors) and after
GRIT stage-1 P3 finishes (684k steps, ETA ≈ Dec 6). Dependencies:

* **Encoder init = the GRIT stage-1 ckpt SELECTED BY P4** (ckpt-axis
  proxy sweep). Default placeholder: `<GRIT_CKPT>` =
  `~/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint/encoder_step684000.pt`
  (the full-budget recipe). Probes (`encoder_step100000.pt`, …, every
  ~19 h) exist DURING pretraining — pipeline tests use `GRIT_STEP=100000`.
  Paired `latest.pt` supplies the strict predictor + EMA-target init
  (same file, live as of the last ckpt cadence).
* PCBA bio2d corpus (shared, committed): `/media/jackson/pciedisk/pcba/bio2d/`
  — train.smiles 1,337,298 lines, labels_train.npy 1,337,298×1089 float32
  **memmap row-slice only** (5.8 GB file, NEVER fully loaded), val 158,749,
  K=1089 assays, strict benchmark-aware leakage exclusion (audit.json).
* Objective: `L = 1.0·L_GRITJEPA + 10.0·L_uw` — online GRITEncoder(d_h 720)
  atom feats → MH attention pool → Linear(720, 1089) → masked focal
  (γ=2.0, α=0.25) → uncertainty weighting (init −0.5, mask_absent, mean).
  LR frozen sqrt-rule: `7e-5·sqrt(256/32) = 1.9799e-4` (`--lr 0`).
  bs 256, fp16 + GradScaler(**init_scale=4096** — the GRIT P1 lesson:
  O(1) loss at 65536 overflows fp16), predictor warmup 1000 steps
  (encoder frozen), stage-2 EMA tau 0.998→1.0, wd 0.04, grad-clip 100,
  warmup 15% + cosine.

## Files (this port)

| file | role |
|---|---|
| `gritjepa2d/supervised2d_g.py` | SupervisedHeadG (MH pool + Linear(720,1089)); focal/UW/evaluate re-exported VERBATIM from the repaired atomjepa supervised2d.py (file-path import, P1 shim) |
| `gritjepa2d/bio2d.py` | thin re-export of the repaired atomjepa bio2d pipeline (backbone-agnostic) + contract-key assertions |
| `gritjepa2d/train2_g.py` | stage-2 driver: strict init, combined loss, fp16 scaler 4096 + disabled-CPU path, resume, ledger isolation (path-loaded) |
| `tests/test_bio_g.py` | CPU suite incl. real-ckpt strict-init dry-run + driver/resume round-trips |
| `scripts/run_bio_g_mini.sh` / `run_bio_g_full.sh` | detached launchers (`RESTART=1` = `--resume`) |
| `scripts/bio_mini_g_gate.py` | 2σ gate arithmetic (smoke-tested on synthetic JSONs) |

## Ladder (exact, in order)

### 0. Gate on the GPU (campaign rule: CPU-only until P3 DONE)

```bash
nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader
# must show NO compute app (P3 exited cleanly + STATUS/ledger shows DONE)
# before ANY GPU launch below. CPU validation below runs at ALL times
# with CUDA_VISIBLE_DEVICES="" .
cd /media/jackson/pciedisk/chemeleon-worktrees/gritjepa2d-bio/models/grit_jepa_2d
git status --short          # clean
```

### 1. CPU sanity (safe while GRIT runs; minutes)

```bash
cd models/grit_jepa_2d
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=4 \
  ~/miniforge3/envs/chemeleon/bin/python -m pytest -q tests/test_bio_g.py \
  -p no:cacheprovider
# expect: all green (2 tests exercise the REAL 233 MB ckpt read-only;
# suite RSS peak < 4 GB — ckpt loads are once-per-test, labels mmap-only)
```

### 2. MINI (pre-registered gate run: 100k-mol head, 5000 steps, seed 42)

```bash
cd /media/jackson/pciedisk/chemeleon-worktrees/gritjepa2d-bio/models/grit_jepa_2d
mkdir -p output/pretrain_bio_grit_mini
GRIT_STEP=<N> setsid nohup scripts/run_bio_g_mini.sh \
  > output/pretrain_bio_grit_mini/console.log 2>&1 &
tail -f output/pretrain_bio_grit_mini/train_log.txt
```

`GRIT_STEP` = the P4-selected ckpt (default 684000; the launcher pins
`--encoder-ckpt`/`--state-ckpt` to the main-checkout files READ-ONLY).
Watch in `train_log.txt` / `metrics.jsonl`:

- `steps_per_s` (fp16 GradScaler enabled on cuda; GRIT stage-1 anchor
  1.51 sps at bs 256 — stage-2 adds a 4th encoder fwd + the 1089-task
  head fwd/bwd + PCBA label-row I/O ⇒ expect ≈ 1.1–1.4 sps, PROJECTED,
  §5).
- `focal_mean` finite and falling; `sup_loss` finite;
  `tasks_present_frac` ≈ 1 (bs 256 × 1089 tasks, ~12% label density:
  nearly every task has ≥1 label per batch).
- `encoder_frozen=1` while step < 1000 (predictor warmup), `lr_enc` ramps
  after; `n_inf_skips` stays 0 (scaler 4096 headroom — if it grows, the
  fp16 recipe regressed; do NOT raise the scale past 65504/loss).
- Checkpoints: `encoder_step5000.pt` (pure GRITEncoder sd) +
  `head_step5000.pt` + rolling `latest.pt`. Resume:
  `RESTART=1 GRIT_STEP=<N> scripts/run_bio_g_mini.sh`.

### 3. GATE (pre-registered, frozen — no gate-tuning after results)

Baseline = **the ego GRIT ckpt** (the P4-selected `encoder_step<N>.pt`
that initialized the mini), scored on the 6-proxy family with the
frozen P5/P6 proxy recipe (`scripts/finetune_proxy.sh` pattern of the
D-MPNN ladder; the GRIT proxy driver is P5/P6's artifact — if P5/P6
proxy JSONs for the ego ckpt already exist, reuse them, identical
protocol). Data-rich proxies: polaris/pkis2-ret-wt-cls-v2,
tdcommons/pgp-broccatelli, tdcommons/ames, CHEMBL1862_Ki, CHEMBL4005_Ki,
tdcommons/herg.

```bash
# bio-g-mini arm:
PROXIES="polaris/pkis2-ret-wt-cls-v2 tdcommons/pgp-broccatelli tdcommons/ames \
CHEMBL1862_Ki CHEMBL4005_Ki tdcommons/herg" \
CKPT=output/pretrain_bio_grit_mini/encoder_step5000.pt \
OUT=output/finetune/proxies_bio_g_mini TAG=proxies_bio_g_mini \
  scripts/finetune_proxy.sh 42
# ego baseline arm (identical protocol): CKPT=<P4-selected encoder_stepN.pt>
# then:
~/miniforge3/envs/chemeleon/bin/python scripts/bio_mini_g_gate.py \
  --mini output/finetune/proxies_bio_g_mini --ego output/finetune/proxies_grit_ego
```

PASS iff mini beats the ego baseline on **≥ 2 of the 6** by MORE THAN
2×σ (cls = val_auroc higher-better; reg = val_mae lower-better). The
σ defaults compiled into `bio_mini_g_gate.py` are the D-MPNN campaign's
published noise calibrations (herg 0.0220, ames 0.0055, 1862 0.0217,
4005 0.0321, pkis2 0.0860, pgp 0.0300). **σ is protocol-dependent —
re-calibrate on the GRIT proxy axis (7 ckpts) at P5/P6 before gating**
and pass overrides with `--sigma BENCH=VAL`; record the sigma source in
STATUS.md next to the verdict. If the repaired **Bio D-MPNN stage-2**
finished its own ladder, its proxy JSONs (`proxies_bio_mini` /
`proxies_ego684k`) are the secondary comparison (GRIT-bio mini should
land within the D-MPNN-bio spread on the 6 proxies).
On FAIL: do NOT launch full; write the verdict in STATUS.md.

### 4. FULL (10 epochs, 1.34M mols, 52,238 steps @ bs 256, seed 42)

```bash
cd /media/jackson/pciedisk/chemeleon-worktrees/gritjepa2d-bio/models/grit_jepa_2d
mkdir -p output/pretrain_bio_grit_full
GRIT_STEP=<N> setsid nohup scripts/run_bio_g_full.sh \
  > output/pretrain_bio_grit_full/console.log 2>&1 &
tail -f output/pretrain_bio_grit_full/train_log.txt
```

- ckpt cadence 5000 (10×: encoder_step<N>.pt 233 MB + head_step<N>.pt
  ~9 MB + rolling latest.pt ≈ 1.0 GB ⇒ ~13 GB disk on the nvme — fine;
  the root disk is NOT involved).
- eval-every 1000, val-limit 20k: 52 evals (full_only path; each eval is
  20k GRIT encodes ≈ 20k/1.4 sps-batch·256… see §5) — budget inside the
  wall time below.
- ledger row → `models/grit_jepa_2d/output/ledger/runs.jsonl` ONLY
  (section `pretrain_bio`, benchmark `pcba_bio2d/grit_stage2`; the
  driver loads OUR result_ledger by absolute path — the atomjepa_2d
  ledger is NEVER written; asserted in tests).
- Resume: `RESTART=1 scripts/run_bio_g_full.sh` (latest.pt incl.
  optimizer/scaler/RNG/step + head/UW).

### 5. PROJECTED runtimes (measure first, then lock)

Anchors (measured): GRIT stage-1 sustained **1.462 steps/s** @ bs 256
(GPU, P3 health window, steps 100→2300; P1 smoke 1.511, latest P3 window
@step 222200 1.463 — the number is stable). GPU peak 13.44/24 GB.
Stage-2 per step adds: +1 online encoder forward
(full molecule; the JEPA loss term runs 2 ctx forwards + 1 EMA-target
forward, the supervised term adds a 4th full forward), the head
(pool+Linear 720→1089) fwd+bwd (~1.3 M params — marginal), the focal
over G×1089 (elementwise), and PCBA label-row I/O (256×1089 f32 rows
= 1.1 MB/batch from page cache — negligible). Encoder backward is the
dominant cost and the supervised path adds ~1/3 of its graph width
(1 full forward vs the JEPA term's 3) ⇒ **PROJECTED 1.1–1.4 steps/s
(GPU)** (≈20% below stage-1, not measured).

- MINI (5000 steps): **≈ 1.1–1.3 h** at 1.1–1.4 sps + 5 val evals × 20k mols
  (≈ 20k/256 ≈ 78 batches eval-only, target-mode, ~0.5× fwd rate ⇒
  ~5 min/eval) ⇒ **≈ 1.4–1.8 h total (PROJECTED)**.
- GATE proxies: 2 arms × 6 proxies, max-epochs 20, GRIT encoders
  (the P5/P6 proxy passes are the anchor; D-MPNN analog 3–6 h) ⇒
  **≈ 6–14 h (PROJECTED, GRIT ~4× slower backbone)**.
- FULL (52,238 steps): 52,238/1.25 sps ≈ **11.6 h compute + 52 evals
  ≈ 4.3 h ⇒ ≈ 14–18 h (PROJECTED)**. CPU-only feasibility: the CPU
  featurizer anchor is ~0.19 s/mol at bs 64 batch overhead (P0 note);
  at bs 256 with 8 workers the data pipeline sustains ~1.5–2 mol/s/core
  × 4 cores ⇒ ~6–12 mol/s = 0.02–0.05 sps ⇒ **CPU full run is NOT
  viable (~48–83 days)**; the CPU box is for tests/dry-runs only.
  The driver measures the REAL steps/s in metrics.jsonl — replace these
  PROJECTED numbers with the measured first-window rate before
  committing to the full launch.

## Risks

1. **fp16 overflow on the supervised term.** The focal loss casts logits
   to fp32 (verbatim), so the 1089-task loss node is fp32; but the UW
   multiply + `10.0·` runs inside autocast. GradScaler init 4096 gives
   headroom for O(1)-O(10) losses; `n_inf_skips` in every metrics row is
   the tripwire. If it grows: drop `--sup-weight`? NO — recipe is frozen;
   the fix is the scaler scale (document, do not tune the recipe).
2. **latest.pt drift.** The pretrain OVERWRITES latest.pt every 19 h.
   A stage-2 strict-init run must pin BOTH ckpts to one step (the
   launcher does: GRIT_STEP + the paired latest.pt at launch time);
   record `encoder_ckpt` in the ledger `extra` (done).
3. **Target-encoder BN buffers EMA'd** (P1 choice): stage-2 tau starts at
   0.998 (pretrain2.yaml) vs stage-1 0.995 — the tau re-warm moves the
   target FAST early; symmetric loss, no divergence seen on the D-MPNN
   ladder (documented, mirrored).
4. **Memory on CPU tests:** 1.0 GB latest.pt + 233 MB enc + full-spec
   model ⇒ ~3.1 GB peak under the 4 GB cgroup. Any future test that
   loads latest.pt a second time in the same process risks the cap.
5. **Gate ordering:** if the Bio D-MPNN ladder has NOT finished, the
   secondary comparison is skipped; the 2σ ego-GRIT gate stands alone.
6. **Throughput projections are PROJECTED** (CPU box cannot measure GPU
   stage-2 speed). First mini window updates §5 — verify before trusting
   the 14–18 h full estimate.
