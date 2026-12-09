# STATUS — GRIT-JEPA-2D campaign

## P3 (2026-11-30→): FULL PRETRAIN LAUNCHED — 684k steps, running detached

**Status: RUNNING** as of 2026-11-30 19:53:45 EST (2026-12-01T00:53:45Z).
PID/PGID/SID **142302** (own session, ppid=1772 `systemd --user`, no tty —
survives agent/gateway exit). Log: `output/pretrain_grit_joint/console.log`
+ `train_log.txt` + `metrics.jsonl` (every 100 steps). Launcher:
`scripts/run_pretrain_full.sh`. Ledger launch row
`grit_jepa_2d/p3_pretrain_launch` appended to `output/ledger/runs.jsonl`
(MY ledger only — reference atomjepa_2d ledger untouched).

### Config (Jackson's decisions 2026-11-30, locked)

| Field | Value |
|---|---|
| arch / model | grit (GRITJEPA, online 58.26M + predictor 7.21M, EMA target) |
| steps | **684,000** (175.1M samples = 1.364M×128 paper budget) |
| batch size | 256 · lr **1e-4** (NOT the D-MPNN 4.84e-4) · wd 0.04 · clip 100 |
| schedule | cosine + 15% warmup (warmup = 102,600 steps) · tau 0.995→1.0 linear |
| recipe | A ego only (`--p-recipe-b 0.0`) · λ_atom = λ_sub = 1.0 |
| dtype | fp16 + GradScaler init_scale 4096 |
| seed | 42 · workers 8 · ckpt-every **100,000** (encoder_step{100k..684k}.pt + latest.pt → P4's 7-ckpt grid) |
| outdir | `output/pretrain_grit_joint/` · run-name `grit_jointA_full` |
| ledger at DONE | `--ledger --ledger-source final --ledger-benchmark grit_jepa_2d/p3_pretrain_full` |

### Health window (steps 100 → 2300, ~27 min) — PASS

- steps/s: mean **1.462** (min 1.368, max 1.516) ≈ P1's 1.511. GPU util 98%.
- loss (window mean): 0.143 @100 → 0.222 @500 → 0.401 @1000 → **peaks 0.499
  @1600 → 0.456 @2300 and declining**; L_sub 0.0575→0.0678, L_atom
  0.0856→0.3885; grad_norm decays monotonically 0.209→0.057. All finite.
  NOTE the P3 loss trajectory does NOT overlay P1's (0.062→0.0116): P1 ran
  the full 500-step cosine to lr→0; here lr is still ~2e-6 deep in the
  102.6k-step warmup — expected, not a bug.
- n_inf_skips = **0**, data skips = 0; loss_scale grew 4096→8192 at step
  ~1500 (scaler's clean-run response, normal).
- VRAM: main proc RSS 2.23 GB flat, 8 workers ~0.96 GB each; peak GPU
  13.44 / 24 GB, total GPU mem 20.1 GB (cache) — fits. 3 transient
  CUDACachingAllocator OOM-**retry** warnings (self-recovered; same as P1).
- lr schedule verified vs cosine+warmup formula (lr@900 = 8.77e-7 exact);
  tau advancing 0.995001→0.995017.
- Anomaly watch for the first ckpt at step 100k (~19 h): ~13 GB write
  (encoder + latest + optimizer state), disk has 479 GB.

### Control commands

```bash
# check:
watch -n 60 "tail -2 ~/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint/console.log"
ps -o pid,etime,rss -p 142302 && nvidia-smi --query-gpu=memory.used --format=csv
# STOP (kills main + all 8 workers in the process group):
kill -- -142302
# RESUME (after crash/reboot; auto-finds latest.pt in the outdir):
cd ~/chemeleon-working/models/grit_jepa_2d && mkdir -p output/pretrain_grit_joint && \
setsid nohup bash scripts/run_pretrain_full.sh --resume > output/pretrain_grit_joint/launch.out 2>&1 &
# (CKPT=/path/to/latest.pt overrides which state is resumed; metrics.jsonl appends.)
```

### ETA & environment notes

- Projection: 684k / 1.511 sps = **125.7 h → finish ≈ 2026-12-06 06:35Z**
  (measured 1.462 sps → ≈ 2026-12-06 07:45Z). ~5.3 days.
- Disk: `/media/jackson/pciedisk` (volume hosting this output/) has
  **479 GB free** (916G total, 45% used) — ckpt grid ≈ 90 GB worst case. Fine.
- NVMe: `udisksctl` auto-mounts on desktop login; **headless reboots leave it
  unmounted** (fstab NOT configured; known pitfall, skill
  `conda-envs-on-nvme`). The launcher hard-fails (exit 1) if
  `train_canonical.smiles` is missing → remount
  `udisksctl mount -b /dev/nvme0n1p1` then `--resume`. A reboot mid-run costs
  at most the steps since the last 100k ckpt.
- RAM: 31 GB total; main 2.2 + 8×~1 GB workers ≈ 10.3 GB, 19-20 GB avail at
  launch — no worker creep observed.
- Do not start any other GPU job until DONE (single-GPU box; console.log
  prints `DONE step=684000 …` and appends the `p3_pretrain_full` ledger row).

## P8 prep (2026-12-02): GRIT-BIO stage-2 — CPU port of the Bio ladder (queue step 8)

**Status: code + tests GREEN, CPU-only, NOT launched** (the P3 pretrain owns
the GPU; PID 142302). Branch `dev/gritjepa2d-bio` (worktree
`/media/jackson/pciedisk/chemeleon-worktrees/gritjepa2d-bio`, from
dev/gritjepa2d @ 7ba8fa7, never pushed). Ports the REPAIRED D-MPNN Bio
ladder (`dev/atomjepa2d-bio` @ bce08ab, BIO_FIX_NOTES.md) onto GRIT.

### Files (new; atomjepa_2d untouched — READ-ONLY reference)

| file | LOC | imported vs forked |
|---|---|---|
| `gritjepa2d/supervised2d_g.py` | ~190 | **imports** focal/UW/evaluate VERBATIM from atomjepa supervised2d.py (file-path shim); **forks** only `SupervisedHeadG` (d_h 720, pool_heads 10) + `make_head_and_uw`/`supervised_loss` glue |
| `gritjepa2d/bio2d.py` | ~100 | **re-exports** the repaired atomjepa bio2d pipeline (backbone-agnostic; batch keys == GRITJEPA.forward contract) + `assert_contract` |
| `gritjepa2d/train2_g.py` | ~470 | **forks** the D-MPNN train2.py loop for GRITJEPA (strict init, L=jepa+10·uw, fp16 scaler 4096, disabled-CPU scaler path, resume, `--mini` preset); **imports** TextLog/optimizer-consts from atomjepa train.py + rankme/alpha_req from metrics; **path-loads** OUR result_ledger (never the reference's) |
| `tests/test_bio_g.py` | ~500 | 14 tests (see `## P8 test evidence` tail below) |
| `scripts/run_bio_g_{mini,full}.sh`, `scripts/bio_mini_g_gate.py` | — | launchers + 2σ gate (smoke-tested PASS/FAIL/σ-override) |
| `BIO_G_RUNBOOK.md` | ~200 | ladder: mini(100k×5000,seed42) → 2σ proxy gate → full(10 ep,52238) |

Key GRIT deviations from the D-MPNN port: head width 2048→**720**, pool
heads 8→**10** (uses `gritjepa2d.pooling.AttentionPooling`, the fp16-fixed
`segment_softmax`); GradScaler **init_scale 4096** (P1 lesson, the D-MPNN
side defaulted 65536); stage-1 init defaults to the **100k probe**
(`encoder_step100000.pt`) since 684k doesn't exist yet — launcher
`GRIT_STEP` selects the P4-chosen ckpt. `latest.pt` is 1.0 GB (optimizer
states) → driver loads it `mmap=True` (anon RSS peak ~1.8 GB, <4 GB cap).

### D-MPNN trap catalog re-checked against the GRIT port

- finite streams (test 8/9 hang): reuses repaired finite
  `ShardedLabeledTextIterable`; `test_sharded_stream_finite_and_index_aligned`
  iterates 2000 rows to exhaustion twice.
- n_graphs in full_only (test 7): reuses repaired collate;
  `test_collate_real_pcba_head_bounded` asserts it on the full_only batch.
- label-count guard (test 9): reused; mini launcher head-subset relies on it.
- focal NaN counts / formula drift (tests 4,5): SAME function object
  (file-path import), `test_focal_parity_vs_atomjepa_formula` bit-exact.
- NaN label equality: tests use isnan-mask compare, never torch.equal on y.
- disabled-GradScaler unscale_ crash (latent 2): driver's `is_enabled()`
  branch; `test_driver_steps_and_resume_roundtrip_cpu` runs fp32 (CPU)
  through train() → the disabled path, + resume round-trip.
- move_batch NameError (latent 1): imported from repaired bio2d, used in loop.
- grad-dead final-layer edge params (P0): dry-run masks
  layers.9.{O_e,batch_norm1_e} + predictor layers.2.* (GRIT pred_layers=3).

### CPU test tail (this run, `tests/test_bio_g.py`)

See the `## P8 test evidence` block below (appended by the run that produced
this commit) — full-suite tail + banned-imports status + peak RSS.

### GPU-side verification later (P3 DONE → runbook ladder)

1. mini GPU run at bs 256 fp16: watch `n_inf_skips==0` (scaler 4096) and
   steps_per_s (PROJECTED 1.1–1.4; replace the runbook's projected full time
   with the measured rate).
2. strict-init of the P4-SELECTED ckpt (684k once it exists) — the driver's
   default points at the 100k probe; the launcher pins BOTH enc+state to one
   step via `GRIT_STEP`.
3. fp16 head numerics on sm_75 (Turing, no native bf16): the focal fp32-cast
   is inherited; confirm the 1089-logit head doesn't overflow at 4096 scale.
4. val AUROC path (`evaluate_supervised_2d`) on real 158,749-mol val (the
   CPU tests only exercise synthetic-8-task; the real 1089-task AUROC is a
   GPU-side smoke, min_positives=10 filter).
5. proxy gate needs the P5/P6 GRIT finetune_proxy driver + GRIT σ calibration
   (the D-MPNN σ are compiled as placeholders — re-measure on the GRIT axis).

### Ledger isolation

`train2_g._record_ledger` importlib-loads **`_ROOT/result_ledger.py` by
absolute path** (P1 shim). A bare `import result_ledger` resolves to the
atomjepa_2d module (sys.path carries it for the reused data/metrics/loop
machinery) → rows in the WRONG file. Tests route rows to `TM_LEDGER_DIR`
(tmp) and assert the tracked grit `runs.jsonl` size is unchanged AND the
atomjepa_2d ledger never contains the GRIT benchmark tag.

## P8 test evidence (2026-12-02, validation run — completion agent)

All commands: `systemd-run --user --scope -p MemoryMax=12G env
CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
PYTHONDONTWRITEBYTECODE=1 ~/miniforge3/envs/chemeleon/bin/python -m pytest -q
... -p no:cacheprovider` (campaign OOM workaround — the harness
background cgroup caps ~4 GB; the predecessor's piped pytest hit 3.85 GB
and was cgroup-killed; file logging, never pipes).

**Structural fix first**: the branch merged `dev/atomjepa2d-bio`
(bce08ab Bio repair) into `dev/gritjepa2d-bio` (c1df167, conflict-free).
Root cause of the 3.85 GB blowup: the port's contract requires the
REPAIRED reference (finite `ShardedLabeledTextIterable`,
`n_graphs`-emitting full_only collate) but the branch carried the
PRE-repair `models/atomjepa_2d/` — `list(ds)` on the infinite stream
grew until the cgroup OOM-killed it. Not a test bug; the test asserted
exactly the repair (2000 rows, twice, to exhaustion).

`tests/test_bio_g.py` (chemeleon env, 14 tests):

```
14 passed in 25.31s
```

Full grit suite `pytest -q tests/` (chemeleon env):

```
41 passed, 2 skipped in 27.24s
SKIPPED [1] tests/test_grit_parity.py:24: no torch_geometric (by design)
SKIPPED [1] tests/test_rrwp_parity.py:147: no torch_sparse (by design)
```

Peak RSS of the whole suite, one process, `/usr/bin/time -v`: **1.94 GB**
(bio file alone: 1.89 GB) — under both the 4 GB harness cap and the
12 GB scope. No in-process ckpt duplication: the real-ckpt strict-init
dry-run runs in a subprocess probe (session-ckpt loaded once, mmap=True,
del+gc between loads); labels mmap row-slices only.

gritpar env (chemprop-free, the P2 parity env): `11 passed, 4 skipped` —
the 4 skips are the chemprop-importorskip guards (bio_g, contract,
jepa_model, pooling) — by design; parity tests RUN there (OpenGT).

Bugs the validation found (full root causes: `BIO_G_NOTES.md`):
1. `train2_g` never passed `--layers` (driver hard-wired spec 10) →
   mini-spec (3-layer) stage-1 strict-load failed; parser + cfg fixed,
   spec default unchanged.
2. Resume SIGBUS: `mmap=True` on the driver's OWN latest.pt —
   `Optimizer.load_state_dict` keeps matching tensors by reference, so
   opt state aliased the file the next `save()` truncates → Bus error
   mid-rewrite (the D-MPNN reference never mmaps at resume). Fixed
   (resume loads non-mmap; rng-state `.clone()` kept).
3. `torch.isfinite(li)` on a Python float → TypeError on the driver's
   FIRST step (the CPU path had never run end-to-end before this suite);
   `math.isfinite` fix.
4. Test-code: probe JSON `uw_ok` tensor → `bool()`; focal NaN-count
   expectation `[3,3,1]` transcribed from the reference fixture's
   DIFFERENT y — this fixture's col2 has 2 labels → `[3,3,2]` (verified
   by hand; parity + zero-grad asserts untouched, strengthened).

All prior tests stay green (banned-imports gate included). Nothing
launched on GPU; zero writes to `~/chemeleon-working` and the
atomjepa2d-bio worktree (merge commits land on dev/gritjepa2d-bio only).
Launch ladder + gate + projected GPU time: `BIO_G_RUNBOOK.md` (unchanged;
mini = `GRIT_STEP=<P4 ckpt> setsid nohup scripts/run_bio_g_mini.sh >
output/pretrain_bio_grit_mini/console.log 2>&1 &` after P3 DONE).

## P5 harness (2026-12-02): GRIT fine-tune / sweep infrastructure — CPU build

**Status: COMPLETE, CPU-green.** Zero GPU used (CUDA_VISIBLE_DEVICES="" on
every command; nvidia-smi compute-apps shows only P3 PID 142302 at start and
end). Zero writes to ~/chemeleon-working, the atomjepa2d-bio worktree, or
estes. Commits on dev/gritjepa2d-bio: 258a0c2 (ext wrapper + identity),
4dab172 (drivers + frozen recipe), 26a8c0c (tests + fixes). Never pushed.

### Files (all new, models/grit_jepa_2d/)

| File | LOC | Role |
|---|---|---|
| `chemprop_ext_g/mpnn_grit.py` | 159 | **GRITMPNN** — GRITEncoder subclass + chemprop MessagePassing interface (forward(bmg,V_d)->[N,d_h], output_dim, hparams, ClassRegistry alias "grit"); ctor maps chemprop knobs (depth=layers) + dropout overrides onto GRITConfig; `load_encoder_g` strict loader |
| `chemprop_ext_g/__init__.py` | 32 | package; IMPORTS (no copies) the backbone-agnostic phase-C modules |
| `train_finetune_g.py` | 477 | per-cell fine-tune driver (benchmark,seed,impl,ckpt); CLI = frozen H.1.4; RESULT_JSON + per_seed JSON (atomic temp+rename) + ledger section="finetune" extra.arch="grit" |
| `evaluate_g.py` | 305 | sweep driver; canonical 28 polaris + 30 MoleculeACE lists (mirror-tested); --benchmarks polaris/molace/all/subset; per-seed JSONs + results aggregate |
| `gritjepa2d_sweep_config.yaml` | 58 | FROZEN recipe — verbatim transfer of the D-MPNN H.1.4 config (asserted value-equal __default__ in tests) |
| `scripts/run_finetune_sweep_g.py` | 296 | sequential subprocess sweep; **--ckpts LIST** (P4 addition): per-ckpt sub-dir `ckpt_<step>/`, resume, failures.jsonl, frozen-merge, nvidia-smi headroom gate |
| `scripts/run_ckpt_axis_g.sh` | 82 | P4 grid: 5 proxies x available ckpts x seed 42, max_epochs 20, 2-pass retry; CKPT_DIR/CKPTS/STEPS/OUTDIR/PROXIES env knobs |
| `tests/test_finetune_g.py` | 559 | 22 CPU tests (see below) |
| `_spec_smoke_g.py` | 31 | real-spec CPU smoke harness (d_h 720, bs 16) — wall/RSS probe, not a test |

**Imported, not copied (all from `models/atomjepa_2d/atomjepa_2d/chemprop_ext/`,
path-inserted in every entry point — same-tree sibling, backbone-agnostic):**
`losses.HuberLoss` (chemprop LossFunctionRegistry "huber"), `ema.ModelEMA`,
`datamodule.{BenchmarkSplit,carve_val,make_datasets,parseable_mask,rigr_featurizer}`,
`finetune_model.{JEPAMPNN,EncoderFreezeCallback}` — the LightningModule is
alias-re-exported as `GRITH14MPNN` (param groups key off module NAMES:
`predictor*` vs `message_passing`, so GRIT rides the identical optimizer
stack verbatim). GRIT-specific: only `mpnn_grit.py`.

### The identity gate (P5 spec)

`encoder_step<N>.pt` = bare GRITEncoder state_dict (train.py::save_encoder,
332 keys, no prefix). GRITMPNN **inherits** GRITEncoder (composition would
add an `encoder.` prefix and break strict), so:
- `test_strict_state_dict_roundtrip_synthetic_grit_ckpt` — synthetic tiny
  encoder -> file -> strict load -> re-export bit-identical; dropout-knob
  override keeps the key set identical (stateless dropout).
- `test_strict_load_identity_real_encoder_step100000` — **THE gate**: real
  233 MB ckpt, subprocess probe (4 GB cgroup pattern), strict=True, all 332
  keys bit-equal, fine-tune dropout override re-loads strict, peak RSS
  asserted < 4 GB (~1.4 GB), 0.4 s load. PASSED.
- No chemprop MessagePassing-base fight: MPNN's `on_train_start` touches
  `message_passing.V_d_transform` (models/model.py:165) -> GRITMPNN sets
  stateless `nn.Identity()` V_d_transform/graph_transform (zero state_dict
  effect — asserted by the round-trip keys).

### Recipe (frozen, provenance)

H.1.4 verbatim transfer, encoder lr 5e-5 / head x10 / AdamW / cosine+10ep
warmup / frozen-encoder 10 ep / dropout 0.1 (maps to GRIT cfg dropout +
attn_dropout) / grad clip 10 / EMA 0.99 / Huber reg (train-fold
standardize + UnscaleTransform) / BCE cls / max 50 ep / early stop
patience 10 min_delta 0 / val carve 10% seeded / seeds 42 117 709 1701
9001. NO per-benchmark selection; the yaml __default__ is asserted EQUAL to
the D-MPNN atomjepa2d_sweep_config.yaml __default__ (test). head
hidden_dim 256 n_layers 1 on input_dim=720 (D-MPNN was 2048).

### Tests (CPU, systemd-run --user --scope -p MemoryMax=12G, file-logged)

`tests/test_finetune_g.py` — 22 tests: registry/class, spec defaults
(52/2/720/10/10), knob mapping, V_d rejection, identity synthetic + REAL
100k (subprocess), huber registry parity, BCE native, RIGR datamodule ->
GRIT MPNN forward shapes ([N,720] node rows, [G,1] preds), carve_val,
param-groups 1x/10x (real Lightning fit), freeze-callback zeroes GRIT
grads, EMA update/apply/round-trip on a GRITMPNN, canonical-list mirror vs
rf_fingerprint, train+evaluate CLI defaults = frozen recipe + cross-parity,
yaml = D-MPNN verbatim, merge_overrides precedence + ckpt_slug, run_ckpt_axis_g
bash -n + driver DRY-RUN grid (2 ckpts x proxy -> per-ckpt out-dirs, frozen
flags on the command), atomic per_seed write, banned-import scan of the new
tree, END-TO-END tiny fit through fit_one+main (strict ckpt -> Lightning ->
EMA -> metrics -> JSON -> ledger extra.arch="grit" -> ckpt dir deleted).

Tail: `22 passed, 11 warnings in 16.70s`.
Full suite tail (P0-P8 + P5): `63 passed, 2 skipped, 11 warnings in 39.19s`
(prior baseline 41+2 skip + 22 new - the 2 skips are corpus-gated; run 3x
consecutive, stable). Baseline bio test
`test_strict_init_and_combined_loss_real_ckpt_cpu` PASSED in isolation
(11.45 s) and in the full-suite runs above — the ONE transient failure seen
in the pre-work baseline run is the UW-combined-loss near-zero dip at
boundary steps (latest.pt was being rewritten mid-run by P3 at that moment);
flagged under RISKS, not fixed here (bio's own gate).

### Real-spec CPU smoke (GPU wall projection)

`_spec_smoke_g.py`: d_h=720 spec encoder strict-loaded from the 100k ckpt,
1 epoch on 58 train mols bs 16 (no workers): **wall 18.5 s, val_mae 0.264
finite, peak RSS 5.98 GB** (model 233 MB + AdamW states + 10-layer
activations). CPU per-sample ~0.32 s; at bs 64 on GPU1 (RTX A6000, 24 GB —
model ~0.5 GB, optim ~1 GB, activations bs 64 x ~130 nodes ~3-4 GB: fits)
project **~2-5 min/proxy-cell at max_epochs 20** (dili/bbb/herg sizes;
featurization is the shared cost, 0.19 s/mol-batch in P3 smoke) —
GPU-side validation explicitly OUT of scope here; first GPU1 smoke = ONE
dili fit via `CKPT_DIR=... SEED=42 bash scripts/run_ckpt_axis_g.sh`.

### P4 command (estes GPU1)

```
ssh estes.mit.edu 'cd ~/chemeleon && git checkout dev/gritjepa2d-bio'  # main session merges first
CKPT_DIR=/home/jwburns/.../pretrain_grit_joint \
  setsid nohup bash scripts/run_ckpt_axis_g.sh > output/finetune_g/ckpt_axis/console.log 2>&1 &
```
Driver takes the ckpt LIST (auto-discovers encoder_step*.pt under CKPT_DIR
for STEPS=100000..684000, skips missing); available at build time: 100k,
200k (300k lands ~23:40 EST Dec 2). OUTDIR overridable; sequential single
GPU; per-cell subprocess crash isolation + resume + failures.jsonl; headroom
gate --max-gpu-used-mib 20480 default. Ledger: source
finetune_pretrained:ckpt_axis_g__step<N> on the GRIT ledger (TM_LEDGER_DIR
env isolates test rows from the tracked output/ledger).

### What P5/P6 need

- P5 (58x5): `python scripts/run_finetune_sweep_g.py --benchmark-set all
  --seeds 42 117 709 1701 9001 --ckpts <P4-chosen ckpt> --out-dir
  output/finetune_g/main_pretrain --params-yaml gritjepa2d_sweep_config.yaml`
  (the D-MPNN proxy fast-pass discipline: cls first, ~10 min/cell cap).
- P6 MVC: GRITMPNN.forward_graph is exposed (MH attention pool) — the MVC
  driver (mvc_finetune.py pattern) can consume it, or MeanAggregation over
  forward() as here; ckpt-axis convention = one out-dir per ckpt.
- P4 selection metric: cls val AUROC / reg val MAE from per_seed JSONs
  (summarize_ckpt_axis.py parses the identical shape).

## P1 (2026-11-30): GRITJEPA integration + 500-step GPU smoke (real corpus)

Branch `dev/gritjepa2d` (never pushed). The Atom-JEPA-2D objective (validated
in `models/atomjepa_2d/`, READ-ONLY reference) is wired onto the P0-verified
GRIT backbone. Commits: "P1: GRITJEPA model + train fork", "P1: GPU smoke
500 steps + ledger + STATUS".

### Files (new/changed, LOC)

| File | LOC | Role |
|---|---|---|
| `gritjepa2d/model.py` | 342 | `GRITJEPA` + `GRITPredictor` (shallow GRIT d_p 384/L3/H8 + graph/atom heads + RPE), schedules/EMA/permute |
| `gritjepa2d/train.py` | 444 | `--arch grit` fork of atomjepa2d train.py (reuses its data/views/metrics + loop machinery by import) |
| `gritjepa2d/config.py` | +19 | JEPA fields: d_p 384, pred_layers 3, pred_heads 8, pred_dropout 0, rpe_emb 128, tau 0.995->1.0, lambda 1/1; `grad_checkpoint` flag |
| `gritjepa2d/grit.py` | +13 | training-only activation checkpointing (cfg-gated, OFF default) + fp16 autocast dtype fix (wV) |
| `gritjepa2d/scatter.py` | +3 | fp16 autocast dtype fix (segment_softmax denom follows exp's fp32 promotion) |
| `tests/test_jepa_model.py` | 253 | 10 JEPA unit tests |
| `gritjepa2d/_probe_vram.py` | 84 | bs256 VRAM probe (ckpt on/off) |
| `scripts/p1_smoke.sh` | 42 | smoke launcher (idle check, mkdir-before-redirect) |

Param counts: online encoder 58,261,690 (= P0), EMA target 58,261,690
(frozen), predictor 7,207,416, **trainable 65,469,106**.

### Integration decisions (spec-exact, plus P3-deferred calls resolved)

- `GRITEncoder.forward(bmg) -> [N,720]` atom rows feed `s_ctx` directly;
  target-atom indices `tgt_a/tgt_b` align (contract-tested). MH attention
  `pool()` replaces `pool_mean` for BOTH the atom-head `g_feat` and the
  predictor's `hbar` (DESIGN D8); `pool_mean` stays for the substructure
  TARGET pooling (mean of EMA atom feats per graph, as in the reference).
- EMA target: `.eval()` + **BN running-stat buffers are EMA'd with the same
  tau** (params + float buffers; `num_batches_tracked` copied). The P0
  STATUS left this to P3; with BN in the backbone, a smooth-snapshot target
  needs the running stats to track (the D-MPNN reference had no BN).
- Predictor GRIT stack runs with a **virtual node** (deviation D10) — an ego
  ctx can be 1 atom with 0 internal edges (recipe A shrinks k to 0), which
  crashes BatchNorm1d on the empty edge stream in train mode; the vn makes
  the stream >= 2 edges/atom and matches the encoder. No RRWP inside the
  predictor (the encoder carries the PE).
- fp16: GradScaler `init_scale=4096` (not the default 65536). GRIT's init
  dual-MSE loss is O(1) (BN'd on both sides, measured first-step ~0.11);
  65536 x O(1) overflows fp16 (max 65504) at the loss node -> inf-skips.
  Measured: 0 inf-skips across 650 total steps at 4096.

### fp16 autocast bug fixed (P0 backbone had never run under autocast)

`segment_softmax` (`scatter.py`) and the attention aggregation (`grit.py`
`wV`): `torch.exp` promotes fp16 -> fp32 under autocast, so the scatter
buffers built from the input dtype (`torch.zeros_like(V_h)`, the denom)
crashed with "index_add_(): self (Half) and source (Float) must have the
same scalar type". Both now follow the source dtype — no-ops in fp32, all
P0 parity suites stay green (gritpar 11 passed / 3 skipped).

### Unit tests (chemeleon env)

`pytest -q tests/` = **27 passed, 2 skipped** in 6.2s (P0 was 17/2; the 10
new JEPA tests: construction + param counts, full-spec instantiate, CPU
fp32 fwd+bwd (grads on online+predictor, target grads None, final-layer
edge-stream mask), target eval/no-grad, EMA moves params (exact
`tau*a+(1-tau)*b`), EMA copies BN buffers, schedules, shuffle-targets
changes loss, state_dict strict round-trip + `refresh_param_cache` rebind,
atom-row/target-index alignment, `--arch grit` CLI + smoke preset).
`gritpar` env: 11 passed, 3 skipped (JEPA module chemprop-skips by design).
`test_no_banned_imports` green — runtime imports stay plain torch/numpy/
chemprop (+ views by importlib file-load, chemprop-free).

### P1 GPU smoke (bs 256, recipe A, fp16, real corpus stream, seed 42)

Quadro RTX 6000 24G; idle pre-flight 685 MiB (no compute apps).
Two segments: run1 steps 1-400 (SIGTERM for the resume test), run2 resumed
from the step-250 `latest.pt` -> steps 251-500.

| Metric | Value |
|---|---|
| steps/s (mean last 200) | **1.511** (windows 1.493/1.523/1.484/1.487/1.527/1.495) |
| peak VRAM | **13.02 GB** (of 24; bs256 fits without checkpointing) |
| loss start (step-100 window mean) | 0.062394 |
| loss end (step-500 window mean) | 0.011604 (L_sub 0.001785, L_atom 0.009818) |
| loss min (per-step, resumed segment) | 0.010407 |
| GradScaler inf-skips | **0** (loss_scale 4096 -> 4096, no over/undershoot) |
| data skips | 0 |
| RankMe online / alpha-ReQ online (end) | **41.68 / 3.357** |
| RankMe target / alpha-ReQ target (end) | 4.875 / 4.085 |
| tau at end | **1.0** (0.995 -> 1.0 linear) |
| resume verified | **y** — resumed at exactly step 250, n_samples=64000=250x256, lr matches the schedule (4.5755e-05 at step 300 in both segments), loss continuous (run1 step-400 window 0.011193; first resumed step 0.011143) |
| ckpt files | encoder_step250.pt, encoder_step500.pt, latest.pt |
| ledger | `output/ledger/runs.jsonl` row `grit_jepa_2d/p1_jepa_smoke` (section=smoke) |

Logs: `output/p1_smoke/console.log` (run1) + `console_resume.log` (run2);
metrics `output/p1_smoke/metrics.jsonl`. CUDACachingAllocator OOM *warnings*
at ~4-5 GB single-alloc requests are recoverable cache-flush retries (the
run completes; 0 skips). Note: the first step after resume logs sps=8.7 —
that window includes no warmup artifact, it is the prefetch queue filling;
steady windows are ~1.5.

### Projection (data-matched budget: 175M samples = 684k steps @ bs 256)

- 684,000 steps / 1.511 sps = **125.7 h ≈ 5.24 days** on this box.
- Mini-budget gate NOT met: 1.511 << 5.5 steps/s (20k steps < 1h). 20k
  steps = 3.67 h. STOPPED at 500 steps per the gate; the mini-budget
  decision is Jackson's at Check-in B.
- **bs 128 fallback (measured, 80-step probe `output/p1_probe_bs128/`):**
  2.42 steps/s, peak 7.29 GB, 0 inf-skips, loss 0.187 -> 0.0185. Same
  175M-sample budget = 1.368M steps @ bs128 = 157.0 h ≈ 6.5 days (worse
  than bs256's 5.24 days: 310 mol/s vs 387 mol/s — bs256 is the efficient
  point; bs128 only matters if VRAM gets tight).
- bs 256 fits (13 GB); bs 512 untested. `--grad-checkpoint` measured 2.86 GB
  peak at bs256 (3-step probe, `output/p1_probe/console.log`: 1.48 sps with
  ckpt ON vs 0.97 OFF — too noisy for a projection; expect <= native sps).

### Gotchas for P3

- GRIT+JEPA is compute-bound: ~1.5 steps/s bs256 = ~380 mol/s. A full
  684k-step arm = ~5.2 days; two arms (A/B recipe, shuffle control) need
  sequencing (single-GPU box).
- The 8-head predictor (not 10) at d_p=384 — documented D-Dev; the graph
  head reads 384-dim hbar, not 1024 (D-MPNN) — fine-tune-phase loaders
  must not assume 1024.
- Encoder ckpt `encoder_step<N>.pt` = bare GRITEncoder state_dict (GRIT key
  names) — the phase-C chemprop-BondMessagePassing loader does NOT apply;
  GRIT fine-tune needs the GRIT encoder class (models/grit_jepa_2d).
- BN-buffer EMA is ON (params + float buffers, nbt copied). If P3 wants the
  target fully static (no BN drift), set buffers to copy-only-on-load.
- `atomjepa2d`'s train.py `save_checkpoints`/`load_state` are reused VERBATIM
  (they read `model.encoder/target_encoder/predictor` attrs — same names).
- Import shim: model.py loads views.py BY FILE PATH (importlib) — the
  atomjepa2d package __init__ drags chemprop; gritpar env lacks it.
- `result_ledger` import must be by absolute path (`_ROOT/result_ledger.py`)
  — sys.path carries atomjepa_2d/ first and a bare import writes rows to
  the REFERENCE's ledger (fixed; hit live in P1).
- Corpus: stream is fine, 0 data skips; 6 workers keep bs256 fed
  (collate ~1.5 s/bs256 on the head subset vs 0.66 s/step GPU).

## P0 (2026-11-30): scaffold + plain-torch GRIT port + parity + contract + GPU smoke

Branch `dev/gritjepa2d` from `dev/atomjepa2d` HEAD ee609a8. Model dir
`models/grit_jepa_2d/`. Commits: scaffold+port, tests, status (see
`git log --oneline`). **Never pushed.**

### Files (LOC)

| File | LOC | Role |
|---|---|---|
| `gritjepa2d/__init__.py` | 24 | exports |
| `gritjepa2d/config.py` | 51 | `GRITConfig` (spec defaults) |
| `gritjepa2d/scatter.py` | 57 | segment_softmax (pyg_softmax 1e-16 port) + segment_sum |
| `gritjepa2d/rrwp.py` | 126 | RRWP (add_full_rrwp semantics, on-the-fly dense, batched) |
| `gritjepa2d/virtnode.py` | 99 | virtual node (exp_edge_fixer convention, rev rebuild) |
| `gritjepa2d/grit.py` | 377 | MH attention + layer + GRITEncoder (line-for-line port) |
| `gritjepa2d/pooling.py` | 44 | MH gated attention pool (supervised2d math) |
| `gritjepa2d/_smoke.py` | 125 | GPU smoke driver (run; log at output/smoke_p0/console.log) |
| `tests/test_grit_parity.py` | 248 | Route-A parity vs live OpenGT classes |
| `tests/test_rrwp_parity.py` | 186 | RRWP parity (numpy oracle + live add_full_rrwp) |
| `tests/test_grit_contract.py` | 191 | encoder contract on 20 real corpus mols |
| `tests/test_pooling.py` | 80 | pooling parity vs supervised2d + NaN safety |
| `tests/test_no_banned_imports.py` | 41 | runtime-import hygiene gate |
| `DESIGN.md` | ~157 | spec, source mapping, deviations D1-D9 |

### Parity gate — ROUTE A (live OpenGT reference)

Env `gritpar`: python 3.11, torch 2.14.0+cu130 (**identical torch to
chemeleon**), torch_geometric 2.8.1, torch_scatter 2.1.2 (CPU source build —
parity is CPU fp32; `CUDA_VISIBLE_DEVICES=` + `--no-build-isolation` needed),
torch_sparse 0.6.18 (same), opt_einsum, yacs. Reference classes imported
from `~/src/OpenGT` (opengt/__init__ bypassed via importlib shim — its
encoder chain drags in ogb).

Max abs diff, fp32, eval mode, BN running stats pre-seeded identical,
identical weights via strict `load_state_dict` (name-matched 1:1):

| Test | max abs diff |
|---|---|
| `test_mha_attn_parity` (N=37, d=40, H=5, 3 graphs) | h **2.384e-07**, e **0.0** |
| `test_grit_layer_parity` (full layer incl. deg scaler, BN1/BN2, FFN) | x **3.576e-07**, edge_attr **0.0** |
| `test_grit_layer_parity_stacked` (3 layers, edge feedback) | x **7.153e-07**, e **9.537e-07** |
| `test_log_deg_parity` (vs pyg.utils.degree branch) | **0.0** (bit-exact) |
| `test_segment_softmax_parity_vs_pyg` (4 shapes) | **0.0** (bit-exact) |
| `test_rrwp_shapes_and_values_numpy_oracle` (chain/cycle/star/disc/1-atom/tree20) | ≤ **1.51e-07** (tree20; batched matmul fp32 assoc), chain/cycle/disc/1-atom = 0.0, star 4.97e-09 |
| `test_rrwp_against_reference_transform` (live `add_full_rrwp`, coo edge lookup) | abs **0.0**, edge **0.0** (bit-exact) |

All under the 1e-5 gate; the non-zeros are fp32 summation-order residuals
between matmul layouts.

### Contract (chemeleon env, 20 real Uni-Mol corpus molecules, RIGR)

- `pytest -q tests/` (chemeleon): **17 passed, 2 skipped** in 5.1s
  (skips = the torch_geometric/torch_sparse parity modules — by design).
- `pytest -q tests/` (gritpar, CPU): **11 passed, 2 skipped** in 2.7s
  (skips = chemprop-dependent modules: contract + pooling).
- Verified invariants: node feats [N,720] finite; graph feat [G,720];
  G>1; single-atom graph (V[1,52], E=[]) no crash; disconnected C.C graph;
  induced_subgraph_batch(ctx) encodes; eval determinism (bit-equal forwards);
  grads finite for all params except structurally-dead final-layer edge
  stream (O_e, BN1_e) — identical in the reference; rev[rev[i]]==i involution
  + (src,dst) swap after virtual-node insertion (also asserted for the vn
  star edges: deg_in == deg_out == n_atoms per graph).
- Full-spec instantiation (d_h 720, L 10, H 10, RRWP 20, vn): CPU forward
  finite. **Param count: 58,261,690.**

### GPU smoke (section="smoke", ledgered; output/smoke_p0/console.log)

Quadro RTX 6000 24G; idle baseline 683-684 MiB (pre-run check passed).
Loss = dummy surrogate (mean squared node activation) — throughput probe
only, NOT the JEPA objective.

- 20 steps fwd+bwd @ bs 64: **5.16 steps/s** (3.88 s), peak
  `torch.cuda.max_memory_allocated` = **5023.1 MiB**.
- loss trajectory 0.5944 → 0.0438 (min 0.0292) — backbone trains (loss
  decreasing under AdamW 1e-4 on the surrogate).
- bs probes (1 fwd+bwd step): **128 OK (8138 MiB), 192 OK (10228 MiB),
  256 OK (13086 MiB)** — no OOM; max feasible probed = **256** (fits with
  ~11.5 GB headroom on 24 GB).
- sustained 5-step run @ bs 256: **1.74 steps/s** (peak 13087 MiB).
  → data-matched budget (684k steps) at bs256 ≈ 109 h on this box: feasible
  but multi-day (HANDOFF anticipated this).

### Deviations from OpenGT

See DESIGN.md D1–D9 (linear feature encoders, on-the-fly dense RRWP,
molecule-graph PE w/ vn stripped, sparse-only RRWP edge add, dropout
0.1/0.1 = our choice, vn appended per-graph + rev rebuild, tensor API
(no Batch obj), on-the-fly in-degree log_deg, MH attention pool replaces
san_graph head, use_bias=False). All parity-verified above.

### For P3 (JEPA integration)

- `GRITEncoder(bmg) -> [N, d_h]` atom rows only (vn stripped at rows
  0..N-1) — drop-in for the injected BondMessagePassing in
  `atomjepa2d/model.py`; `forward_graph(bmg) -> (node, graph_feat)`;
  `pool(x, batch)` is the attention pool (replaces pool_mean for g_feat).
- EMA target: deepcopy + `.eval()` (dropout off, BN running stats —
  determinism tested). BN running-stat buffers are in the state_dict;
  EMA-copying them is your choice (target BN stats track online by EMA of
  params only, like the D-MPNN path did with plain BN — decide at P3).
- ctx subgraphs from induced_subgraph_batch feed `forward()` directly.
- The last layer's O_e/BN1-e gradients are structurally dead (mask them
  out of any grad-norm asserts; optimizer wd on them is harmless).
- d_h 720 ≠ D-MPNN 2048: `Predictor.in_proj` d_h must be set from cfg
  (JEPA2D ctor hard-codes D_H=2048 — parameterize it).
- Corpus featurization (CPU) is included in the smoke steps/s: ~0.19 s/mol
  batch overhead per step at bs64 — dataloader workers recommended (the
  atomjepa2d data.py pipeline is backbone-agnostic and reusable as-is).
- bs 256 fits; bs 512 untested. LR/wd for GRIT pretraining = P3's call
  (GRIT reference uses AdamW lr 1e-3 wd 1e-5; atomjepa2d used wd 0.04).

### Environment incident (fixed)

`~/miniforge3/envs` symlink target (NVMe /media/jackson/pciedisk) was
unmounted at session start (headless boot — known pitfall, skill
`conda-envs-on-nvme`); remounted with `udisksctl mount -b /dev/nvme0n1p1`.
The corpus file and all conda envs live on that drive.

## P8 endgame chain wired (2026-12-04, session 20261204)

Jackson directive: resume the intermediate-ckpt feed (confirmed live —
encoder_step100k..500k all on Estes, axis grid completed through step500000,
EXIT=0, 25 cells; esotes-ckpt-feed fires 600k automatically) and, at P3
DONE, run joint + bio benchmarks on ALL relevant GPUs **simultaneously**
with the bio fine-tune.

Chain (commits dd82a87 Estes clone, 91c8637):
- `scripts/p8_bio_ladder.sh` (local GPU0): waits for P3 exit -> launches
  mini (5000 steps) -> feeds mini ckpt to Estes -> polls Estes gate verdict ->
  on PASS launches FULL (52,238 steps) -> rsyncs bio encoder ckpts to Estes
  (.bio_full_landed). Gate FAIL = full NOT launched (pre-registered rule);
  STATUS records verdict.
- `grit_p3_watchdog.sh` completion branch: on 684k, touch DONE_FLAG +
  setsid-launches the local ladder (the Estes ladder fires from the local
  ladder's step 1 via ssh screen 'grit_ladder').
- `scripts/p8_estes_ladder.sh` (Estes, deployed in chemeleon-grit clone):
  waits for 684k feed, then GPU0 = joint leaderboard (polaris 28 + molace 30,
  seeds 42/117/709/1701/9001 + shuf42 controls, frozen gritjepa2d_sweep_config)
  and GPU1 (bg) = ego + mini 6-proxy gate arms -> bio_mini_g_gate.py ->
  gate_output.txt; GPU0 then queues the bio_g leaderboard on .bio_full_landed.
  GJ_PY+PY exported (inner-python default path trap, remote-gpu-box-workflow).
- `scripts/p8_axis_select.py`: best-avg-rank selector over ckpt_axis per_seed
  JSONs (P4 selection; validated on synthetic grid).

Timeline (projected): P3 done ~Dec 6 04:00 -> 684k feed + Estes ladders fire
immediately; mini ~1.5 h local; gate arms run GPU1 in parallel; FULL ~5 d on
local GPU0; bio leaderboard auto-queues on Estes GPU0 after the joint sweep.
MVC arms for GRIT joint/bio = next queue step after leaderboards land.

### P8 GATE RECORD (2026-12-06, record-only per standing auth)

Mini bio-G (5000 steps on 100k-mol PCBA head, seed 42) vs ego GRIT-684k on
the 6-proxy family, Estes GPU1 arms (frozen H.1.4, max-epochs 20):
verdict **0/6 wins by >2σ = FAIL** (ames/pgp proxies MISSING on both arms —
driver skips them for GRIT spec; recorded as such). Deltas: herg -0.054,
1862 +0.012, 4005 -0.004, pkis2-ret-cls -0.007.
FULL launched unconditionally at 13:37 per Jackson standing authorization
(2026-12-05), exactly as the D-MPNN ladder precedent (gate FAIL + override,
original verdict text preserved above). σ source: GRIT-axis recalibration
in bio_mini_g_gate.py defaults (herg .0220->.044 2σ etc.). Watch the full
leaderboard, not the mini proxy signal, for the bio-GRIT verdict.

## CAMPAIGN STOPPED (Jackson decision, 2026-12-09)

Decision after GRIT-bio Polaris landed (23/28, 2nd best of 20): stop the
remaining eval tail. Winner is Bio_AtomJEPA-2D (61 total). Cancelled
mid-flight: bio leaderboard (245/348: Polaris complete, MACE 22/30),
bio-MVC (biogen ST 150 complete/0 scored, expansion ST 115/225),
joint-MVC MT (0/150) + expansion ST (168/225 partial). All procs stopped
local+Estes, 6 crons paused, ladder chain decommissioned.

Final table = complete panels only (joint GRIT: Polaris 28/28, MACE 30/30,
biogen MVC 6/6 scored 0/6-wins; GRIT-bio row excluded as incomplete, gated
via GRIT_BIO=1 in wtl generators for a future completion). Records:
chemeleon dev/gritjepa2d 956f52a; mvc grit2dbio 5f8e00f.
Artifacts on Estes: leaderboard_bio_g (245), grit2dbio_st biogen (150),
expansion (115) — resumable if ever revived. Joint GRIT MVC biogen scored:
summary_grit_joint.csv. Queue-11 (CheMeleon bio) + GRIT-bio completion
remain backlog, not scheduled.
