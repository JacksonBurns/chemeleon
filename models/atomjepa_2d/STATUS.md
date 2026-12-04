# Atom-JEPA 2D — STATUS (Subagent A: corpus)

Date: 2026-11-22 · branch `dev/atomjepa2d` · owner: Hermes (Subagent A)
Phase A of 3 (A=corpus, B=JEPA trainer, C=chemprop eval driver). **A is COMPLETE.**

## What was built

Validated, deduped, canonical Uni-Mol pretraining corpus with the official
100k validation split removed, plus a passing RIGR featurization gate.

| File | Path | Size |
|---|---|---|
| Train SMILES (canonical) | `/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles` | 0.97 GB, 18,935,264 lines |
| Valid SMILES (canonical) | `/media/jackson/pciedisk/unimol/unimol_2d/valid_canonical.smiles` | 98,286 lines |
| Canonical valid set (exclusion list) | `/media/jackson/pciedisk/unimol/unimol_2d/valid_canonical_set.txt` | 98,836 lines |
| Raw valid extraction | `/media/jackson/pciedisk/unimol/unimol_valid_100k.smiles` | 98,844 lines |
| Audit | `/media/jackson/pciedisk/unimol/unimol_2d/audit.json` | incl. `rigr_gate` |
| Shards (intermediates) | `/media/jackson/pciedisk/unimol/unimol_2d/shards/` | 12 × ~81 MB |

Total on-disk footprint of `unimol_2d/`: ~1.9 GB (well under the 5 GB gzip
threshold; kept uncompressed — files are sorted so phase B can stream-shard
by byte offset).

## Audit numbers (verified from disk, `wc -l` agrees)

- raw lines: **19,152,324** (exact; coverage assert in pipeline)
- parse failures: **580**
- dropped n_atoms ∉ [2,100]: **17,133**
- dropped multi-fragment (canonical contains `.`): **101,051**
- excluded as valid-set members (canonical-to-canonical): **98,286**
- duplicates removed (canonical): **10** (Uni-Mol's clean step pre-deduped)
- **final train: 18,935,264** · **final valid: 98,286**
- overlap(train, valid) = **0** (verified by `comm -12` on sorted files, and
  asserted in the pipeline)
- avg atoms final train: **26.855** · max: **100** (min filter bound 2)
- valid side: 98,844 raw → 8 unparseable, 550 multi-fragment dropped → 98,286

Note: DESIGN.md anticipated single-fragment filtering; the task spec
(dropped-by-fragment, multi-fragment counts as drop reason) is what we
implemented → all 101k+ salts/mixtures are OUT of train. Phase B's
"keep salts" note is moot: they were removed upstream by the filter.

Canonicalization idempotence recheck: full 18.9M-line parallel re-pass found
**91** lines whose MolToSmiles differs (0.00048%). These are RDKit
stereo-perception fixed-point edge cases (fused-ring `@`/`@@` flips, e.g.
morphinan/betulin-type scaffolds); graph connectivity is identical, so they
are safe for 2D pretraining (RIGR one-hots ignore exotic stereo flips). Left
in the file — dedupe is on the canonical string as written. 0 re-parse
failures.

## RIGR gate — PASS (all 4 criteria)

`scripts/rigr_audit.py`, seed 20261122, reservoir 10k sample of
train_canonical.smiles, batch=256, single process:

- success: **100.0%** of 40/40 batches (gate ≥99.5%) → no `rigr_failures` written
- **d_v = 52**, **d_e = 2** (V `[N,52]`, E `[2B,2]`, edge_index `[2,2B]`, rev_edge_index, batch) float32
- throughput: **11,662 mol/s/core** (best of 3 reps; gate ≥2000) —
  5.5× the SimpleMoleculeMolGraphFeaturizer baseline (2101 mol/s/core)
- 12 cores ⇒ ~140k mol/s aggregate: at bs 256 the DataLoader can feed
  ≫500 steps/s of featurization; on-the-fly is comfortably ample for phase B
  (no graph cache needed, consistent with DESIGN's decision).

## Inputs for phase B (precise)

- train file: `/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles` (18,935,264 lines, sorted, LF, no header)
- valid file: `/media/jackson/pciedisk/unimol/unimol_2d/valid_canonical.smiles` (98,286 lines, sorted)
- featurizer: `chemprop.featurizers.CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")` — batch-only (`feat(list[str]) -> BatchCuikMolGraph`), `d_v=52`, `d_e=2`, ~11.7k mol/s/core at batch 256.

## Scripts

- `scripts/extract_valid_lmdb.py` — task 1 (LMDB → unimol_valid_100k.smiles)
- `scripts/build_corpus.py` — tasks 2: staged (merge-valid → canonicalize → merge-train → stats → audit), resumable via `--stage`, 12 byte-range worker processes, coverage assert, leak assert
- `scripts/rigr_audit.py` — task 3 (gate + audit.json merge, `rigr_failures` on fail)
- `scripts/ledger_corpus.py` — task 5 (append section="corpus" row to result_ledger)
- `tests/test_corpus.py` — 22 tests (LMDB 3-record read, filter unit tests, canonical idempotence, byte-range partition, RIGR 256-batch shape, train/valid disjoint)

## Regenerate (from scratch, ~20 min CPU, no GPU)

```bash
cd ~/chemeleon-working/models/atomjepa_2d
PY=~/miniforge3/envs/chemeleon/bin/python   # needs lmdb + pytest in `chemeleon` env (installed by A via pip)
$PY scripts/extract_valid_lmdb.py
$PY scripts/build_corpus.py --stage all      # writes audit.json, asserts coverage & zero leak
$PY scripts/rigr_audit.py --sample 10000 --reps 3
$PY scripts/ledger_corpus.py
~/miniforge3/envs/chemeleon/bin/python -m pytest -q tests/   # 22 passed
```

Logs: `output/build_corpus.log`, `output/rigr_audit.log` (flushed line-by-line).
Ledger row: `output/ledger/runs.jsonl` (`source="corpus"`, verified appended).

## Gotchas learned

- `_line_ranges` boundaries are snapped to line starts → workers must `seek(start)` and read, NOT skip an extra line (that bug silently drops 1 mol/shard; a coverage assert now catches it).
- LMDB values are pickles written with numpy `_frombuffer` on the lmdb data → DeprecationWarning noise is harmless; 98,844 records read in 11 s.
- `chemeleon` env lacked `lmdb` (installed 3.0.0 via pip) and `pytest` (9.2.0).
- Canonical dedupe happens in merge-train (`sort -u`, LC_ALL=C); the 10k
  RIGR sample is a reservoir sample (seed 20261122) so it is reproducible
  without re-reading the whole file.
- Exclusion uses the FULL canonical valid set (`valid_canonical_set.txt`,
  all parseable valid mols incl. fragments/oversize) so no valid molecule
  can sneak into train under a filter-exempt guise.

---

# Phase B — JEPA trainer (COMPLETE)

Date: 2026-11-23 · owner: Hermes (Subagent B) · branch `dev/atomjepa2d`

## What was built (`models/atomjepa_2d/atomjepa2d/`)

| File | Contents |
|---|---|
| `views.py` | Recipe A `ego_partition` — verbatim port of atom-jepa `masking.py` (anchor ~Unif, k~Unif{1,3,5,10}, BFS hop-distance on the bond graph, ego capped so complement non-empty, unreachable atoms → complement, n<2 guard) with the hops list replaced by pure-torch dense BFS. Recipe B `patch_partition` — graph-JEPA random patches (`n_patches=max(2,ceil(N/8))`, shuffled membership + verbatim id-shift, k=1 expansion by dense boolean propagation, complement guard). `rpe_features` — the 4 integer RPE codes (dist→ctx, dist→anchor [both 0..8 + 9=unreachable], ctx-neighbour counts at radius 1, radius 2). |
| `subgraph.py` | `induced_subgraph_batch`: keep-atom-set → reindexed `BatchCuikMolGraph`; edges with both endpoints kept, `rev_edge_index` rebuilt (involution verified), edge rows re-sorted (src,dst) — a permutation provably invisible to chemprop bond MP (W_i row-local; scatter on dst / gather on src / pairs via rev). |
| `model.py` | `JEPA2D`: online `BondMessagePassing(d_v=52,d_e=2,d_h=2048,depth=6,bias=False)` (bare `self.encoder` → state_dict identity for phase C), EMA target (deepcopy, τ 0.995→1.0 linear, `_foreach` update verbatim from train.py), `Predictor` = BondMessagePassing(d_h=1024, depth=3) + Linear 2048→1024 in_proj + graph head pool→MLP(1024,1024,2048) + atom head MLP([pooled_ctx_graph_feat 2048, 4×128 RPE emb]→2048). Targets = EMA-encoder node states of the FULL graph (no_grad, no norm head); substructure target = mean over complement-atom features; atom target = per-atom EMA features. Loss = λ_sub·L_sub + λ_atom·L_atom, MSE per paper eq. 5, symmetric directions (0.5·(a→b + b→a)). |
| `metrics.py` | `rankme` / `alpha_req` / `safe_metric` verbatim from atom-jepa `pretraining/metrics.py`; computed in fp32 on pooled target-encoder reps (both directions, 2G rows). |
| `data.py` | `ShardedTextIterable` (byte-range sharding across workers, boundaries snapped to line starts, 200k-line reservoir block-shuffle, per-(epoch,worker) seed), `featurize_batch` (RIGR batch call; per-molecule probe + skip on crash), `collate_fn` → SMILES→RIGR→views→CPU tensors, `make_loader`. |
| `train.py` | Plain torch loop: AdamW (lr 2.42e-4 @ bs128 linear-scaled → 4.84e-4 @ bs256, wd 0.04 const, betas/eps defaults), cosine + 15% warmup, grad_clip 100 (norm), autocast (bf16 default; `--dtype fp16` w/ GradScaler; `fp32`), EMA step, log loss/L_sub/L_atom/lr/tau/steps-per-s every 100, rankme/α-ReQ every 4000 (jsonl + flushed text log), checkpoints every `--ckpt-every` (default 100k): `encoder_step<N>.pt` (pure BondMessagePassing state_dict) + `latest.pt` (full resumable train_state incl. optimizer/scaler/RNG), `--resume`, wandb off by default (`--wandb` flag). |

Tests: `tests/test_views_phaseB.py` — 31 CPU tests (ego partition on path/ring/disconnected/single-atom/2-atom + cap semantics cross-checked vs **networkx BFS** — test-only; subgraph parity: node count, internal-edge set, rev involution + flip identity, empty-graph keep, batched edge contiguity; RPE bucket edges incl. clamp@8 & unreachable@9; τ schedule; cosine LR; metric shapes/ranges + collapse + safe_metric; MSE symmetry; model forward/gating/grad-flow/target-EMA-privacy + loss-decrease on an overfit batch; **encoder_step file loads strict into a bare chemprop BondMessagePassing**; byte-range coverage == full file; collate partition invariants). Full suite `pytest -q tests/` → **53 passed** (incl. phase-A test_corpus.py).

## Smoke results (GPU, 100k-mol head subset, bs 256, 500 steps, seed 42)

Final numbers (both arms, identical code incl. atom head on the 2048 pooled
ctx graph feat):

- `output/smoke_b/` — **bf16**: loss 0.00727 → **0.000675** (monotone; L_sub 2.96e-4→9.2e-5, L_atom 1.61e-3→4.6e-4), **1.75-1.96 steps/s** (~485 mol/s), **peak 6.42 GB**, RankMe 18.9 → 35.1, α-ReQ 6.2 → 7.8, **skip rate 0.0** (0/128k).
- `output/smoke_b_fp16/` — **fp16 + GradScaler**: loss 0.00726 → **0.000659**, **7.6-8.2 steps/s** (~2050 mol/s), **peak 6.41 GB**, RankMe 17.1 → 32.6, no inf/overflow, skip 0.
- Why fp16: the RTX 6000 (Turing) has **no native bf16 MMA** — torch emulates it (~4.3× slower) while fp16 tensor cores run natively. Loss magnitudes (~1e-3) sit well inside fp16 range; GradScaler guards; A/B shows identical trajectory (0.000675 vs 0.000659).
- DataLoader: 8 workers; GPU util 100% → compute-bound, featurization is NOT the bottleneck (11.7k mol/s/core × 8 ≫ 2k mol/s needed).

## Full-run projection & launch

- **684k steps × 256 = 175.1M samples ≈ 9.2 epochs** over 18,935,264 (paper's 1.364M×128 budget).
- fp16 @ ~8.25 steps/s → **≈23.1 h** (inside the 12–36 h design window); bf16 would take ~100 h.
- VRAM ~5.4-6.3 GB peak (metrics SVD adds a little) — safe on 24 GB (desktop uses ~1.2 GB).
- Checkpoints: 7 × encoder_step<N>.pt (100k..684k) + latest.pt; resume = `--resume`.
- Launch (NOT started; this is the deliverable):

```bash
cd ~/chemeleon-working/models/atomjepa_2d
nohup scripts/run_pretrain_full.sh > output/pretrain_joint_console.log 2>&1 &
```

Knobs: `--p-recipe-b` (0=ego, 1=patch, proxy shoot-out), `--lambda-atom/--lambda-sub` (joint 1/1, atom-only 1/0, sub-only 0/1), `--dtype fp16|bf16|fp32`, `--smiles-limit` (mini-pretrain), `--lr` (0 = auto linear-scale from bs 128), `--ckpt-every`, `--metric-every`, `--wandb`.

## Deviations from DESIGN.md

1. **fp16 autocast for the full run (not bf16)** — Turing GPU: bf16 is emulated (1.9 steps/s → 100 h, misses the 12–36 h budget); fp16 is 4.3× faster with an identical loss trajectory and zero overflows in smoke. bf16 remains the default flag for Ampere+.
2. **networkx imported transitively by chemprop itself** (`chemprop.featurizers → mordred → networkx`) — not by our code: atomjepa2d's direct imports are torch/numpy/chemprop/rdkit only. The no-networkx constraint is satisfied for our runtime code; the upstream dependency cannot be removed without editing ~/chemprop (forbidden this phase).
3. **Atom head consumes the encoder's pooled ctx graph feature (2048) + RPE emb (512) → MLP(2560,2048,2048)** — the task spec's "concat[pooled_ctx_graph_feat(2048), rpe_emb] → MLP(→2048)"; the predictor's 1024 pool feeds the graph head only. The paper's per-channel u_i inner-product construction is an equivariance artifact, dropped per DESIGN.
4. **Salts/keep-salts note moot** — corpus (phase A) contains no multi-fragment molecules (filtered upstream), so n_atoms∈[2,100] filtering at collate is a no-op guard; the ego views on a disconnected graph (if any appear) behave per the verbatim port (unreachable → complement).
5. **Predictor param count** 16.8M (width-1024 heads per spec) vs encoder 8.6M — heads sized per DESIGN (2048 output), not the paper's 128-width heads (256-dim backbone); ratio intent (shallow, narrower body) preserved.

Ledger row appended: `output/ledger/runs.jsonl` `source="pretrain_smoke", section="pretrain"` (scripts/ledger_smoke.py).

---

# Phase C — chemprop fine-tune + benchmark driver (COMPLETE)

Date: 2026-11-23 · owner: Hermes (Subagent C) · branch `dev/atomjepa2d`

## What was built

| File | Contents |
|---|---|
| `atomjepa_2d/chemprop_ext/mpnn_jepa.py` | `JEPAMP(BondMessagePassing)` — RIGR shape as constructor defaults (`d_v=52, d_e=2, d_h=2048, depth=6, bias=False`; W_i keeps chemprop's default bias=True on W_o — checkpoint carries `W_o.bias`), **state_dict identity** with the phase-B encoder: `encoder_step<N>.pt` loads `strict=True` (verified). Local `MessagePassingRegistry` (chemprop 2.3.1 has none — API gap #1) via the public `ClassRegistry.register()` pattern; `load_encoder()` helper. |
| `atomjepa_2d/chemprop_ext/losses.py` | `HuberLoss(ChempropMetric)` registered in chemprop's public `LossFunctionRegistry` under `"huber"` (2.3.1 has no Huber, torchmetrics 1.9.0 neither — API gap #2); MSE-parity plumbing from `nn/metrics.py:137`. |
| `atomjepa_2d/chemprop_ext/ema.py` | `ModelEMA` Lightning callback, decay 0.99 — **chemprop 2.3.1 Trainer has no EMA** (API gap #3): shadow updated per train batch, applied for val/predict, serialized in checkpoints (state_dict round-trip tested). |
| `atomjepa_2d/chemprop_ext/datamodule.py` | RIGR batch pipeline glue: `LazyMoleculeDatapoint → CuikmolmakerDataset → build_dataloader(collate_cuik_batch)` — **2.3.1 has no `MolGraphDatamodule`** (API gap #4: the brief's class does not exist in 2.3.1; PR should add it). Parseability filter, 10% seeded val carve (polaris 0.13 exposes only train/test — verified via `get_train_test_split`; PR gap #5), per-task `StandardScaler` on the train fold. |
| `atomjepa_2d/chemprop_ext/finetune_model.py` | `JEPAMPNN(MPNN)`: AdamW (2.3.1's MPNN hardcodes Adam — API gap #6), **two param groups** encoder 5e-5 / head ×10, LambdaLR cosine + 10-epoch linear warmup (step interval, floor 1e-7). `EncoderFreezeCallback`: grad-zeroing freeze for 10 epochs then unfreeze (no freezing support in 2.3.1 — API gap #7). |
| `train_finetune.py` | Single-cell driver (benchmark, seed, impl, ckpt): strict-load pretrained encoder, RIGR loaders, Huber/BCE heads (hidden 256×1 per repo chemprop_mpnn style), dropout 0.1, grad clip 10, EMA 0.99, max 50 epochs, EarlyStopping(val_loss, patience 10, min_delta 0), best-ckpt reload + EMA apply, preds inverse-standardized (UnscaleTransform) → polaris `benchmark.evaluate(y_pred=)` / `(y_prob>)`, MACE local overall/noncliff/cliff RMSE (mirror of rf_fingerprint:266-294); per-seed JSON + ledger `section="finetune"`; deletes the ~130 MB Lightning ckpt after scoring (`--keep-ckpt` opt-out). |
| `evaluate.py` | Whole-suite driver: `--impl {scratch,pretrained} --ckpt --benchmarks {polaris,molace,all,subset} --seeds --shuffle-labels --out`; canonical lists mirrored EXACTLY from rf_fingerprint:40-101 (28 polaris + 30 MoleculeACE, byte-parity tested); aggregates `results_<set>_<impl>[_shuffled].json` + `per_seed/`. MACE CSVs fetched from the pinned molML/MoleculeACE commit, cached in `data/moleculeace/` (the whole repo fetches this URL — no local dataset dir exists). |
| `scripts/run_finetune_sweep.py` | Subprocess-per-cell sweep (adapted from graph_tsetlin_machine): sequential GPU, resumable (per_seed scan), failures.jsonl + last_errors, cls→polaris-reg→molace-reg order, **nvidia-smi headroom gate** (`--max-gpu-used-mib 20480` — shared 24 GB card with the running pretrain), frozen-config `--params-yaml` with family merge (pure `merge_overrides`, tested). |
| `scripts/verify_sweep.py` | aggregate == per-seed JSON (1e-9), ledger coverage, spot-check → VERIFY PASS/FAIL (both proxy sets PASS). |
| `scripts/summarize_benchmarks.py` | results.md: mean ± std over seeds, shuffled control, published baselines parsed from `analysis/*_results/*.md` (RF-Morgan/RF-Mordred/CheMeleon/Chemprop). |
| `atomjepa2d_sweep_config.yaml` | FROZEN one config per family (cls / reg / molace-reg) = paper H.1.4 Table 30 recipe, provenance incl. proxy table + rerun note. |
| `scripts/finetune_proxy.sh`, `scripts/run_finetune_sweep.sh` | proxy dev protocol (8 benchmarks, seed 42, 20-epoch fast pass, earliest ckpt) and the leaderboard sweep (28×5 + 30×5 eval + shuffled-seed-42 controls + verify + summarize). |
| `tests/test_finetune.py` | 14 CPU tests: registry lookup, strict state_dict round-trip from `encoder_step500.pt`, RIGR `CuikmolmakerDataset` batch shapes (V[52]/E[2]), 32-mol real-corpus datamodule integration, seeded carve determinism, param-group 1×/10× lr wiring (real tiny fit), EMA math + checkpoint round-trip, freeze-callback grad zeroing (frozen AND unfrozen arms), canonical-list parity vs rf_fingerprint, CLI defaults = frozen recipe, config yaml parse, `merge_overrides` precedence. |

Full suite: `pytest -q tests/` → **67 passed** (53 phase A+B + 14 phase C).

## Proxy smoke results (seed 42, max_epochs 20, ckpt `output/smoke_b/encoder_step500.pt`)

| benchmark | task | val metric (train-fold units) | main metric (test) | wall s |
|---|---|---|---|---|
| tdcommons/dili | cls | AUROC 0.792 | roc_auc **0.913** | 42 |
| tdcommons/bbb-martins | cls | AUROC 0.906 | roc_auc **0.827** | 95 |
| tdcommons/herg | cls | AUROC 0.651 | roc_auc **0.732** | 52 |
| tdcommons/lipophilicity-astrazeneca | reg | MAE 0.595 | MAE **0.560** (RF-Morgan 0.716, CheMeleon 0.445) | 168 |
| polaris/adme-fang-solu-1 | reg | MAE 0.449 | pearsonr **0.536** | 79 |
| MACE CHEMBL1862_Ki | reg | MAE 0.915 | rmse **1.225** | 47 |
| MACE CHEMBL4005_Ki | reg | MAE 0.855 | rmse **0.990** | 67 |
| MACE CHEMBL234_Ki | reg | MAE 0.611 | rmse **0.839** | 183 |

Shuffled-label control (dili, seed 42, 20 ep): val AUROC **0.313** vs eval 0.792 — the
fit signal is real. Second seed (dili seed 117, frozen 50-epoch config): val 0.875 /
test **0.922** (88 s) — 2-seed proxy validation PASS on dili.

VRAM: peak **1.32 GB** measured (torch.cuda.max_memory_allocated, lipo fit) —
far under the ~10 GB cap; runs sequentially with the pretrain job (GPU ~8.9 GB
shared; sweep driver gates on headroom). Every proxy is ≤ 10 min/cell
(max 183 s); pkis2-ret-wt (126k mols, ~2k steps/epoch) is the projected long
pole → keep `--timeout 1800`.

Ledger: 10 finetune rows appended (`source=finetune_pretrained:proxies_step500`,
`extra.section="finetune"`), verified by scripts/verify_sweep.py (aggregate ==
per-seed JSON, spot-checks ledger==JSON).

## Launch (main session, when encoder_step684000.pt lands)

```bash
cd ~/chemeleon-working/models/atomjepa_2d
CKPT=output/pretrain_joint/encoder_step684000.pt scripts/run_finetune_sweep.sh pretrained
# rerun proxies at the full ckpt first:
CKPT=output/pretrain_joint/encoder_step684000.pt OUT=output/finetune/proxies_full \
  TAG=proxies_full bash scripts/finetune_proxy.sh 42
```

Sweep command prints per-cell OK/SKIP to `<out>/sweep.log` (fsync'd), resumable.

## Deviations & API gaps (precise, for the final ~/chemprop PR)

1. **`MessagePassingRegistry` does not exist in 2.3.1** — PR adds it to
   `chemprop/nn/message_passing/proto.py` (+ export in `chemprop/nn/__init__.py`);
   we keep a local registry with the identical `ClassRegistry.register()` API.
2. **No Huber in `LossFunctionRegistry`** (and torchmetrics 1.9.0 lacks a
   regression HuberLoss) — PR: move `chemprop_ext/losses.py::HuberLoss` into
   `chemprop/nn/metrics.py`.
3. **No EMA support** (Trainer args, callbacks, MPNN) — PR: promote
   `chemprop_ext/ema.py::ModelEMA` (documented note in this file).
4. **No `MolGraphDatamodule`** (brief referenced it; grep-verified absent from
   2.3.1; the working 2.3.1 path is `CuikmolmakerDataset`+`build_dataloader`)
   — PR: add a Lightning DataModule over datasets/dataloaders, then
   `datamodule.py` collapses to it.
5. **No validation split in polaris 0.13 benchmarks** (`get_train_test_split`
   is the only API; no `get_train_val_test_split`) — driver carves 10% seeded
   val from train (task spec); nothing to change in chemprop, framework note.
6. **`MPNN.configure_optimizers` hardcodes Adam + NoamLike schedule** —
   overridden in `JEPAMPNN`; PR: expose `optimizer="adamw"` +
   scheduler knobs as model args.
7. **No encoder freezing / per-group lr in 2.3.1** — `EncoderFreezeCallback`
   (grad-zeroing) + two param groups; PR: first-class `freeze_encoder_epochs`
   + `head_lr_mult` model args.
8. **`MPNN.__init__` hparams round-trip collides** on `max_lr` when a subclass
   renames it (load_from_checkpoint passes stored hparams) — we pop the alias;
   PR: `save_hyperparameters` should store under canonical names.
9. **networkx via mordred** (phase-B note stands): `chemprop.featurizers →
   mordred → networkx` import chain is in chemprop, not our code.
10. L2-SP regularization (paper Table 30 λ=1e-5) NOT implemented — the
    task-spec H.1.4 mapping omitted it; encoder lr 5e-5 + 10-epoch freeze is
    the primary drift guard. Recorded as a known simplification.

## Regenerate / test

```bash
cd ~/chemeleon-working/models/atomjepa_2d
/home/jackson/miniforge3/envs/chemeleon/bin/python -m pytest -q tests/   # 67 passed
CKPT=output/smoke_b/encoder_step500.pt bash scripts/finetune_proxy.sh 42  # ~11 min
```

---

# Phase D — checkpoint-axis proxy validation (COMPLETE)

Date: 2026-11-24 · owner: Hermes (Subagent D) · branch `dev/atomjepa2d`

**Question:** the pretraining train loss bottomed at 8.05e-4 @ step 144,800 and
rose to 5.41e-3 by 684k (verified from `output/pretrain_joint/metrics.jsonl`) —
suspected corpus-level overfitting. Does downstream transfer peak at an EARLY
checkpoint, and which `encoder_step<N>.pt` should the full 58-benchmark sweep
freeze to?

## Grid

`scripts/ckpt_axis_proxy.sh` wraps `scripts/run_finetune_sweep.py` (sequential
single-GPU subprocess-per-cell, resumable, frozen-config merge) over
**5 proxies × 7 checkpoints × seed 42, max_epochs 20** = 35 cells:

* proxies: tdcommons/dili, tdcommons/bbb-martins, tdcommons/herg (cls);
  tdcommons/lipophilicity-astrazeneca, polaris/adme-fang-solu-1 (reg);
* ckpts: `output/pretrain_joint/encoder_step{100k..684k}.pt` (all 7);
* one out-dir per ckpt (`output/finetune/ckpt_axis_<step>/` — the per-seed
  filename carries no ckpt), sweep_tag `ckpt_axis_<step>` → ledger source
  `finetune_pretrained:ckpt_axis_<step>` (`section="finetune"`, `extra.ckpt`
  = exact file), 35 ledger rows appended, all cross-verified against the
  per-cell JSONs;
* pass 2 retries any pass-1 failures via resume — **0 crashes** (35/35 cells
  on the first pass; zero entries in any `failures.jsonl`);
* metric convention = the phase C smoke table's **val metric** (internal
  comparison): cls `val_auroc` (higher better), reg `val_mae` on the seeded
  10% train-fold carve, raw units (lower better). Test main metrics reported
  for reference in the summary.
* wall: ~35 min fit time + ~10 min overhead, well under the 3 h budget; GPU
  verified idle (1.1 GB desktop) at start; no pretraining launched.

## Result (from `output/finetune/ckpt_axis_summary.{md,json}`)

val-pivot bests per proxy: dili **200k** (0.8366), bbb-martins **684k**
(0.9486), herg **400k** (0.8507), lipo-astrazeneca **100k** (0.4589 MAE),
adme-fang-solu-1 **684k** (0.3860 MAE). Mean rank over the 5 proxies
(rank 1 = best): **684k 2.00** > 600k 3.60 > 300k 3.80 > 100k 4.40 = 400k
4.40 > 500k 4.60 > 200k 5.20; z-quality confirms 684k best (+0.90, 600k
+0.28).

**Verdict: the overfitting hypothesis is NOT supported.** 0/5 proxies show
degradation with pretraining length (all Spearman ρ > 0, quality-signed:
dili +0.14, bbb +0.21, herg +0.29, lipo +0.14, solu +0.93); the late window
(600k/684k) beats the early window (100k/200k) 2.80 vs 4.80 mean rank. Per-
proxy bests are spread across the axis (100k/200k/400k/684k) — the step axis
is flat within seed-42 noise (per-proxy val spread 0.019–0.064 ≫ ckpt
gaps). The rising pretraining loss does not transfer into worse downstream
models.

**Recommendation: freeze `encoder_step684000.pt` for the full 58-benchmark
sweep** — best mean rank (2.00) and z-quality, matches the paper's
1.364M-sample budget, and there is no transfer evidence for an early
checkpoint. 600k is the runner-up (3.60).

## Files

* `scripts/ckpt_axis_proxy.sh` — grid driver (7 × run_finetune_sweep calls,
  2 passes = one retry per failed cell)
* `scripts/summarize_ckpt_axis.py` — pivot + per-proxy verdict + mean rank +
  z-quality + crashes; writes `output/finetune/ckpt_axis_summary.md/.json`
  from the on-disk per-cell JSONs, ledger cross-checked
* `output/finetune/ckpt_axis_<step>/` — per_seed JSONs, sweep.log (gitignored
  like all run outputs, per repo convention; the summary artifacts are the
  committed record)

## Regenerate

```bash
cd ~/chemeleon-working/models/atomjepa_2d
bash scripts/ckpt_axis_proxy.sh                                  # ~45 min GPU
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/summarize_ckpt_axis.py
```



---

# Phase E — mini-arm shoot-out + full joint sweep (COMPLETE)

Date: 2026-11-25 · owner: Hermes (Subagent E) · branch `dev/atomjepa2d`

## Step 1 — mini_jointA control pretrain

Ego-recipe joint control for the shoot-out (paper-faithful arm at the mini
budget): 100k-mol head corpus, 20k steps, bs 256, lr 4.84e-4, seed 42, fp16,
p-recipe-b 0.0, λ_atom 1.0, λ_sub 1.0. `output/mini_jointA/train_log.txt`:
**DONE step=20000 samples=5120000 skipped=0** (06:56→07:38 EST, ~42 min,
~8.0 steps/s, peak 8.59 GB); `encoder_step20000.pt` written.

## Step 2 — mini shoot-out (5 proxies × 4 arms, seed 42, 20 epochs)

`scripts/mini_shootout_proxy.sh` (ckpt_axis pattern, tags
`mini_shootout_<arm>`): **20/20 cells, 0 crashes** (pass 2 all-resumed);
20 ledger rows; arms verified `verify_sweep.py` PASS; pivot + verdict in
`output/finetune/mini_shootout_summary.md` (+ `.json`).

Mean rank over the 5 proxies (val convention = phase D: cls val_auroc, reg
val_mae; rank 1 = best):

| arm | view recipe | objective | mean rank |
|---|---|---|---|
| minib | patch views | joint | **1.60** |
| mini_atomonly | ego | atom-only | 2.20 |
| mini_subonly | ego | sub-only | 3.00 |
| mini_jointA | ego (paper) | joint | 3.20 |

Head-to-heads (proxy W/T/L, quality-signed val): jointA vs minib 3/0/2,
jointA vs atom-only 1/0/4, jointA vs sub-only 3/1/1.

**Verdict (FINDINGS, does NOT change the sweep config):** at the mini budget
**recipe B (patch views) ranks best** (1.60 vs ego-joint 3.20; minib wins
dili/bbb/solu, jointA wins herg/lipo — the mean-quality delta still favors
jointA, i.e. seed-42 n=1 noise dominates), and **atom-only ≥ joint ≥
sub-only** — sub-only is the clear loser (loses to joint 1/1/3). Single
objective does NOT beat joint on the jointA-vs-atom-only mean delta (+0.0011
for joint). The full sweep keeps **recipe-A joint encoder_step684000.pt**
(phase-D validated mean rank 2.00), per task spec.

## Step 3 — full joint sweep

`scripts/run_sweep_joint_full.sh` (flags fixed: `--benchmark-set all`,
`--params-yaml`, `--tag`, empty-array `set -u` guard) →
`scripts/run_finetune_sweep.py`, ckpt `output/pretrain_joint/encoder_step684000.pt`,
seeds 42/117/709/1701/9001, 28 polaris + 30 MoleculeACE, frozen
`atomjepa2d_sweep_config.yaml` (50 epochs, early-stop patience 10).

**290/290 cells OK, 0 failures, 0 retries, wall 559 min (08:07→17:26 EST).**
Per-seed JSONs + `results_{polaris,moleculeace}_pretrained.json` in
`output/sweep_joint_full/`; 290 ledger rows
(`finetune_pretrained:joint_full`, `extra.section="finetune"`).

## Step 4 — verify + summary

* `scripts/verify_sweep.py output/sweep_joint_full polaris pretrained joint_full` → **VERIFY PASS** (140 cells, aggregate==JSON 1e-9, ledger complete, spot-checks ok)
* `scripts/verify_sweep.py output/sweep_joint_full moleculeace pretrained joint_full` → **VERIFY PASS** (150 cells)
* `scripts/make_phase_e_summary.py` → `output/sweep_joint_full/summary.md` (per-benchmark mean ± popstd + main metric + 10 published baselines parsed from `analysis/{polaris,moleculeace}_results/*.md`: RF-Morgan, RF-Mordred, CheMeleon, Chemprop, fastprop, GraphTM, Chemprop-Mordred, minimol, MolCLR, MoLFormer; win/tie/loss table; key-proxy table; MACE aggregate) + `results_{polaris,moleculeace}.md` + `winloss.json`.

**Win/tie/loss vs published baselines (direction-aware, main metric, 5-seed
mean per benchmark, n=58):**

| opponent | polaris W/T/L | MACE W/T/L | overall W/T/L |
|---|---|---|---|
| CheMeleon | 13/0/15 | 14/0/16 | **27/0/31** |
| Chemprop | 25/0/3 | 30/0/0 | **55/0/3** |

Key proxies (Atom-JEPA-2D mean ± popstd vs CheMeleon | Chemprop, published):

| benchmark | metric | ours | CheMeleon | Chemprop |
|---|---|---|---|---|
| pkis2-ret-wt-reg | MSE (lower) | 711.3 ± 56.0 | 664.3 | 1092.7 |
| adme-fang-solu-1 | pearsonr | 0.676 ± 0.007 | 0.677 | 0.587 |
| dili | roc_auc | 0.941 ± 0.004 | 0.923 | 0.909 |
| bbb-martins | roc_auc | 0.902 ± 0.003 | 0.869 | 0.885 |
| herg | roc_auc | 0.811 ± 0.014 | 0.856 | 0.705 |
| lipo-astrazeneca | MAE (lower) | 0.467 ± 0.006 | 0.445 | 0.456 |
| pgp-broccatelli | roc_auc | 0.934 ± 0.002 | 0.934 | 0.879 |
| ames | roc_auc | 0.852 ± 0.002 | 0.851 | 0.843 |

MoleculeACE aggregate (mean RMSE over the 30 tasks, lower better):
overall **0.673** (CheMeleon 0.668, Chemprop 0.827, RF-Morgan 0.694),
cliff **0.766** (CheMeleon 0.773, Chemprop 0.891), noncliff **0.621**
(CheMeleon 0.611, Chemprop 0.797).

**Read:** the frozen encoder_step684000 + H.1.4 recipe beats vanilla Chemprop
nearly everywhere (55/58, incl. every MACE task) and is at parity with
CheMeleon (27/58 wins, MACE aggregate within 0.005 RMSE, cliff *better* than
CheMeleon) on a 2D-only graph featurization — no 3D, no descriptors.
CheMeleon stays ahead on the descriptor-heavy pkis2 regressions (MSE),
herg, and lipo.

## Regenerate

```bash
cd ~/chemeleon-working/models/atomjepa_2d
conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
  --data /media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles \
  --smiles-limit 100000 --steps 20000 --batch-size 256 --lr 4.84e-4 --seed 42 \
  --dtype fp16 --p-recipe-b 0.0 --lambda-atom 1.0 --lambda-sub 1.0 \
  --ckpt-every 20000 --num-workers 8 --outdir output/mini_jointA --run-name mini_jointA
bash scripts/mini_shootout_proxy.sh                       # ~23 min GPU
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/summarize_mini_shootout.py
bash scripts/run_sweep_joint_full.sh                      # ~9.3 h GPU, resumable
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/verify_sweep.py output/sweep_joint_full polaris pretrained joint_full
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/verify_sweep.py output/sweep_joint_full moleculeace pretrained joint_full
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/make_phase_e_summary.py
```

---

# Phase F — SHUFFLED-LABEL control sweep + rigor comparison (COMPLETE)

Date: 2026-11-26 · owner: Hermes (Subagent F) · branch `dev/atomjepa2d`

**Question (Jackson rule):** pooled gains that the shuffled arm reproduces are
inflation, not pretraining signal. The shuffle arm (phase-B `--shuffle-targets`
pretrain, target atom/graph features permuted across molecules within each
batch — no label signal by construction, `encoder_step684000.pt`, DONE
175,104,000 samples skip=0) is fine-tuned with the EXACT joint-arm protocol;
per-benchmark delta = joint − shuffle in quality direction.

## Step 1 — full shuffle sweep

`CKPT=output/pretrain_shuffle/encoder_step684000.pt TAG=shuffle_full
OUT=output/sweep_shuffle_full bash scripts/run_sweep_joint_full.sh`
(launcher parameterized `--tag "$TAG"`, default joint_full unchanged).
Identical frozen config (`atomjepa2d_sweep_config.yaml`, 50 epochs, patience
10), same seeds 42/117/709/1701/9001, 28 polaris + 30 MoleculeACE,
sequential-GPU per-cell subprocess harness.

**290/290 cells OK, 0 failures, 0 retries, wall 599.0 min (17:45→03:44 EST).**
GPU verified idle (1087 MiB) at launch and after completion.

## Step 2 — verify

* `verify_sweep.py output/sweep_shuffle_full polaris pretrained shuffle_full` → **VERIFY PASS** (140 cells, aggregate==JSON 1e-9, 290 ledger rows `finetune_pretrained:shuffle_full`, spot-checks ok)
* `verify_sweep.py output/sweep_shuffle_full moleculeace pretrained shuffle_full` → **VERIFY PASS** (150 cells)

## Step 3 — shuffle-vs-joint comparison

`scripts/compare_shuffle_vs_joint.py` (adapted from
graph_tsetlin_machine `compare_sweeps.py`) →
`output/sweep_shuffle_full/shuffle_vs_joint.{md,json}`.

**Headline: joint beats shuffle on 50/58 benchmarks (8 shuffle-better, 0 ties);
37/58 unanimous 5/5 seeds.** Mean Δ quality (joint−shuffle, signed):
**+0.6489** all, polaris **+1.3197** (median +0.0468 — pkis2 MSE scale
dominates the mean), moleculeace **+0.0229** (median +0.0158).

MACE aggregates (mean over 30 tasks, RMSE): joint **0.6730** vs shuffle
**0.6959** → Δ quality **+0.0229**; cliff 0.7663 vs 0.7905 (**+0.0242**),
noncliff 0.6212 vs 0.6462 (**+0.0250**) — the cliff-stratum advantage vs
Chemprop (0.891) and vs CheMeleon (0.773) is NOT a shuffle artifact: the
shuffled arm lands at 0.790.

Top-5 Δ: pkis2-ret-wt-reg-v2 **+56.59** MSE, pkis2-egfr-wt-reg-v2 **+26.60**
MSE, adme-fang-rppb-1 **+0.358** pearsonr, ppbr-az **+0.225** MAE,
adme-fang-hppb-1 **+0.149** pearsonr.
Bottom-5 Δ: pkis2-kit-wt-reg-v2 **−47.94** MSE (shuffle 5/5 better —
kit-reg is the one regression where the real pretraining HURT),
pkis2-kit-wt-cls-v2 −0.025 pr_auc, CHEMBL2034_Ki −0.0135, CHEMBL233_Ki
−0.0093, CHEMBL219_Ki −0.0045 RMSE.

Key proxies (Δ quality, seeds J/S): dili +0.0817 (5/0), bbb +0.0031 (5/0),
herg +0.0387 (5/0), lipo +0.0044 (4/1), solu-1 +0.0376 (5/0), pkis2-ret-wt-reg
+56.59 (5/0), pgp +0.0236 (5/0), ames −0.0015 (2/3 — noise, joint's CheMeleon
win there is inflation).

**Inflation verdict (the leaderboard cross-reference):** of the joint arm's
**55 wins vs Chemprop, 47 (85.5%) survive** the shuffled control (joint beats
shuffle on the same benchmark); **8 replicate under shuffled targets →
inflation** — CHEMBL2034/219/233/234/236, pkis2-kit-wt-cls, pkis2-kit-wt-reg,
ames. (The 3 Chemprop wins lost — caco2, cyp2d6, lipo — are benchmarks where
joint beats shuffle, i.e. real pretraining gains the baseline still edges.)
Of the **27 wins vs CheMeleon, 26 (96.3%) survive**; only ames is
inflation. The shuffled arm does NOT reproduce the joint arm's aggregate
advantage (MACE 0.6959 vs joint 0.6730 vs Chemprop 0.827): most of the
gap to vanilla Chemprop (0.154 RMSE) is the fine-tuning recipe, and the
pretraining-specific part is the 0.023 RMSE joint-over-shuffle gap.

**Read:** the Atom-JEPA-2D leaderboard gains are predominantly REAL signal —
85–96% of the wins vs the two main baselines are gated by the shuffled
control, and the polaris pkis2-regression/ADME gains (rppb, hppb, caco2,
cyp2c9, dili, pgp) are large and seed-unanimous. Label the 8 Chemprop +
1 CheMeleon replicating wins (ames, pkis2-kit, CHEMBL2034/219/233/234/236)
as inflation; pkis2-kit-wt-reg is a genuine pretraining NEGATIVE (−47.9 MSE,
5/5 seeds).

## Files

* `scripts/run_sweep_joint_full.sh` — TAG parameterized (default joint_full)
* `scripts/compare_shuffle_vs_joint.py` — direction-aware per-benchmark Δ,
  per-seed paired Δ±popstd, sign counts, MACE cliff strata, key proxies,
  top/bottom-5, inflation cross-ref via `winloss.json`
* `scripts/shuffle_progress.sh` — monitoring helper
* `output/sweep_shuffle_full/` — 290 per_seed JSONs, sweep.log,
  results_{polaris,moleculeace}_pretrained.json, shuffle_vs_joint.{md,json}
* 290 ledger rows appended (`finetune_pretrained:shuffle_full`, `section=finetune`)

## Regenerate

```bash
cd ~/chemeleon-working/models/atomjepa_2d
CKPT=output/pretrain_shuffle/encoder_step684000.pt TAG=shuffle_full \
  OUT=output/sweep_shuffle_full bash scripts/run_sweep_joint_full.sh   # ~10 h
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/verify_sweep.py output/sweep_shuffle_full polaris pretrained shuffle_full
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/verify_sweep.py output/sweep_shuffle_full moleculeace pretrained shuffle_full
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/compare_shuffle_vs_joint.py output/sweep_joint_full output/sweep_shuffle_full
```

---

# Phase G — leaderboard integration + FINDINGS capstone (COMPLETE)

Date: 2026-11-26 · owner: Hermes (wrap subagent) · branch `dev/atomjepa2d`

* Leaderboard MDs emitted + parse-verified: `analysis/polaris_results/AtomJEPA_2D.md`
  (140 rows: 28 benchmarks × 5 seeds), `analysis/moleculeace_results/AtomJEPA_2D.md`
  (300 rows: 30 × {cliff, noncliff} × 5 seeds). Provenance header: ckpt
  encoder_step684000.pt, sweep dir `output/sweep_joint_full`, commit f1e8121,
  frozen config yaml, date. Verified by `scripts/verify_analysis_md.py
  --model AtomJEPA_2D` PASS + standalone replication of both notebooks'
  parsing cells (hsd regex, cliffs brace-scan) BEFORE the notebook runs.
* `analysis/hsd.ipynb` + `analysis/cliffs.ipynb` executed (nbconvert, kernel
  `chemeleon` — kernelspec written this phase): AtomJEPA_2D in all ranking
  cells. Polaris: Friedman 179.02 (p=3.7e-30, 28b×16m), avg rank **4.32 = #1**
  (CheMeleon 4.57, CD 2.49 → tied), Tukey winner sets 25/28, win-rate table
  89.3% (#1). MACE: Friedman 336.76 (p=2.4e-63, 30b×15m), avg rank
  **2.73 = #2** (behind CheMeleon 2.20, CD 2.26 → tied), winner sets
  **26/30**, 0/30 nonsignificant cliff gaps. Full tables + exact commands:
  **`output/sweep_joint_full/stats_digest.md`**.
* **`FINDINGS.md` is the campaign capstone** (thesis result, what worked,
  mini shoot-out, dead ends — pkis2-kit-wt-reg pretraining NEGATIVE −47.9
  5/5 + inflation rows —, open ideas incl. patch-views-at-scale + the 8
  chemprop PR API gaps, exact reproduction recipe per phase).
* Full test suite green (count in the closing commit). result_ledger:
  NO pointer rows appended — the ledger schema is per-FIT records
  (source/benchmark/seed/params/metrics, `record()`); a capstone MD is not
  a fit, and the graph_tsetlin_machine precedent (FINDINGS.md) added no
  ledger row. All 648 existing rows (290 joint + 290 shuffle + 35 ckpt-axis
  + 20 shoot-out + 10 proxies + 2 smoke/pretrain/corpus + mini pretrains)
  already carry the campaign's evidence.

CAMPAIGN STATE: COMPLETE — phases A–G. No training outstanding; GPU idle.

---

# Phase G2 — PATCH-VIEWS (recipe B) validation chain (COMPLETE)

Date: 2026-11-28 · owner: Hermes (Subagent G-patchb) · branch `dev/atomjepa2d`

**Question:** the phase-E mini shoot-out ranked recipe-B patch views first
(minib mean rank 1.60 vs recipe-A ego mini_jointA 3.20, "RECIPE B BETTER").
Does that hold at the FULL 684k-step pretraining budget? Chain: ckpt-axis →
full 58×5 sweep → ego-vs-patch comparison → shuffle-target rigor control.
The joint (ego) arm and its numbers are UNCHANGED throughout.

## Step 1 — ckpt-axis on the 7 patchb checkpoints

`CKPT_DIR=output/pretrain_patchb SWEEP_TAG=ckpt_axis_patchb
bash scripts/ckpt_axis_proxy_patchb.sh` — identical phase-D grid: 5 proxies
(dili, bbb-martins, herg | lipo-astrazeneca, adme-fang-solu-1) × 7 ckpts ×
seed 42, max-epochs 20, frozen family config. **35/35 cells, 0 crashes**,
35 ledger rows (`finetune_pretrained:ckpt_axis_patchb_<step>`).
Full report: `output/finetune/ckpt_axis_patchb_summary.{md,json}`.

Pivot (val metric: cls AUROC higher-better, reg MAE lower-better):

| proxy | 100k | 200k | 300k | 400k | 500k | 600k | 684k |
|---|---|---|---|---|---|---|---|
| dili | 0.7756 | 0.7867 | 0.7922 | 0.7618 | 0.7895 | **0.7978** | 0.7950 |
| bbb-martins | **0.9493** | 0.9204 | 0.9328 | 0.9330 | 0.9394 | 0.9308 | 0.9321 |
| herg | 0.7934 | **0.8299** | 0.8247 | 0.8212 | 0.8125 | 0.8160 | **0.8299** |
| lipo-astrazeneca | 0.5063 | 0.5195 | 0.5336 | 0.5127 | **0.5046** | 0.5183 | 0.5132 |
| adme-fang-solu-1 | 0.4111 | 0.4227 | 0.4117 | 0.4060 | 0.4001 | **0.3960** | 0.3990 |

Mean rank (1 = best): **684k 2.90** > 500k 3.20 > 600k 3.60 > 100k 4.20 =
400k 4.20 > 300k 4.60 > 200k 5.30. Monotonicity: 0/5 proxies show the
overfitting signature (Spearman ρ < −0.4); dili +0.68 and solu-1 +0.86
IMPROVE with steps — same shape as the joint arm's phase D.

**RankMe-drift question (248@364k → 197@564k → 219@684k): NO transfer
deficit at 684k.** Despite the mid-run RankMe collapse (−21% 364k→564k) and
the 10× pretraining-loss rise (0.0032@200k → 0.0337@684k), 684k is best by
mean rank AND z-quality (+0.542) and best on the TEST main metric on 3/5
proxies (dili 0.9170, bbb 0.9184, lipo 0.5092). The axis is U-shaped — the
200k/300k trough is the weak region, not 684k. The collapse tracks the JEPA
loss floor, not transfer: a representation-collapse warning sign, not a
measured deficit. Full sweep = arbiter.

## Step 2 — full 58×5 sweep at the winner

DECISION: 684k is rank #1 by mean rank (2.90) → top-3 → default to 684k per
spec. `CKPT=output/pretrain_patchb/encoder_step684000.pt TAG=patchb_full
OUT=output/sweep_patchb_full bash scripts/run_sweep_joint_full.sh` —
identical frozen config, seeds 42/117/709/1701/9001. **290/290 cells, 0
failures, 0 retries, wall 572.0 min (23:13→08:45 EST).**
`verify_sweep.py` → **PASS** on polaris (140 cells) and moleculeace
(150 cells); 290 ledger rows `finetune_pretrained:patchb_full`.
Summary: `output/sweep_patchb_full/summary.md` + `winloss.json`.

Win/tie/loss vs published baselines (direction-aware, main metric):

| arm | vs Chemprop | vs CheMeleon |
|---|---|---|
| patchb | **55 W / 0 T / 3 L** | **21 W / 0 T / 37 L** |
| ego (joint, phase E) | 55 / 0 / 3 | 27 / 0 / 31 |

The patch arm matches the ego arm exactly vs vanilla Chemprop — **the same
3 losses** (`tdcommons/caco2-wang`, `tdcommons/cyp2d6-substrate-carbonmangels`,
`tdcommons/lipophilicity-astrazeneca`) and 55 wins — confirming the
Chemprop-facing strength is the shared frozen fine-tune recipe, not the view
recipe. It LOSES 6 CheMeleon matchups (21 vs 27): parity with the
foundation-model baseline is view-recipe-dependent and ego wins it.

## Step 3 — ego-vs-patch comparison (scripts/compare_arms.py)

Generalized phase-F comparator: `compare_arms.py <a_dir> <b_dir> --tag-a
patchb --tag-b ego` → `output/sweep_patchb_full/patchb_vs_ego.{md,json}`
(validated by exact replication of phase-F shuffle_vs_joint: 50/8/0,
+0.6489, cliff 0.7663).

* **Ego beats patchb on 43/58 benchmarks** (patchb 15, 0 ties); 27 of ego's
  43 are unanimous 5/5 seeds, 9 of patchb's 15. Mean rank ego **1.2586** vs
  patchb **1.7414**. Mean Δ quality (patchb − ego): **−3.661** all /
  **−7.573** polaris (pkis2-scale) / −0.0106 moleculeace (RMSE).
* MACE aggregates (mean over 30 tasks, RMSE lower-better):
  overall patchb **0.6836** vs ego **0.6730** (CheMeleon 0.6681);
  cliff **0.7809** vs **0.7663** (CheMeleon 0.7733 — ego beats it, patchb
  does NOT); noncliff **0.6307** vs **0.6212**.
* Key proxies (Δ = patchb − ego, quality): bbb **+0.0137 (5/5)**, pgp
  **+0.0078 (5/5)**, ames **+0.0029 (5/5)**; dili −0.0094 (0/5), solu-1
  −0.0153 (0/5), herg −0.0111 (1/5), lipo −0.0051 (1/5), pkis2-ret-reg
  **−107.3 MSE (0/5)**, pkis2-kit-reg **−104.4 MSE (0/5)** — the two big
  polaris regressions the joint arm was strongest on collapse for the patch
  arm; patchb's top wins are bioavailability-ma +0.0356 and pkis2-egfr-reg
  +0.026.

**VERDICT: the full-scale evidence INVERTS the mini shoot-out.** At 34× the
pretraining budget the ego-view arm dominates: 43/58 head-to-head (mean-rank
gap 1.26 vs 1.74), all three MACE strata, and +6 CheMeleon wins.
The mini-budget ranking (patch 1.60 vs ego 3.20) is confirmed as a
small-budget design-space probe that does NOT transfer — matching its own
published caveat ("not a leaderboard claim"). The patchb RankMe compression
is consistent with the mechanism: patch-target prediction saturates early
(loss floor 0.0032@200k then 10× rise), compressing the EMA target rank,
while ego views keep improving transfer through 684k (joint loss 0.0054
final, RankMe 241 stable).

## Step 4 — shuffle-patchb pretrain (rigor control) LAUNCHED

`scripts/launch_patchb_shuffle.sh` (mkdir outdir BEFORE redirect — the
phase-F pitfall): exact `queue_all_pretrains.sh` shuffle recipe +
`--p-recipe-b 1.0 --lambda-atom 1.0 --lambda-sub 1.0 --shuffle-targets`,
684k steps, bs256, lr 4.84e-4, seed 42, fp16.
**Launched 2026-11-28 08:51 EST; conda-run PID 3125738, training python PID
3125751.** Verified in `output/pretrain_patchb_shuffle/console.log`:
`SHUFFLED-TARGET control arm` line present, step 1000/1500+ reached,
7.9 steps/s ≈ 24 h ETA, n_skipped=0, peak 3.88 GB. NOT awaited (task spec)
— next phase: sweep `output/pretrain_patchb_shuffle/encoder_step684000.pt`
with TAG=patchb_shuffle_full and gate the patchb arm's 55 Chemprop wins the
same way phase F gated the joint arm's.

## Files (phase G2)

* `scripts/ckpt_axis_proxy_patchb.sh` — patchb ckpt-axis grid driver
* `scripts/summarize_ckpt_axis.py` — +`--prefix/--out-name/--title/--purpose`
* `scripts/compare_arms.py` — generalized arm-vs-arm comparator (phase-F
  validated by exact replication)
* `scripts/make_phase_e_summary.py` — +`--sweep/--title/--header`
* `scripts/launch_patchb_shuffle.sh`, `scripts/_shuffle_patchb_status.sh`
* `output/finetune/ckpt_axis_patchb_<step>/` (35 cells) + `ckpt_axis_patchb_summary.{md,json}`
* `output/sweep_patchb_full/` — 290 per_seed JSONs, results_{polaris,moleculeace}_pretrained.json, summary.md, winloss.json, patchb_vs_ego.{md,json}
* `output/pretrain_patchb_shuffle/` — running (console.log, metrics.jsonl)
* 325 ledger rows appended (35 ckpt_axis_patchb + 290 patchb_full)

## Regenerate

```bash
cd ~/chemeleon-working/models/atomjepa_2d
CKPT_DIR=output/pretrain_patchb SWEEP_TAG=ckpt_axis_patchb bash scripts/ckpt_axis_proxy_patchb.sh   # ~40 min
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/summarize_ckpt_axis.py --prefix ckpt_axis_patchb --out-name ckpt_axis_patchb_summary --title "Phase G: checkpoint-axis proxy validation — PATCH-VIEWS (recipe B) arm"
CKPT=output/pretrain_patchb/encoder_step684000.pt TAG=patchb_full OUT=output/sweep_patchb_full bash scripts/run_sweep_joint_full.sh   # ~10 h
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/verify_sweep.py output/sweep_patchb_full polaris pretrained patchb_full    # PASS
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/verify_sweep.py output/sweep_patchb_full moleculeace pretrained patchb_full # PASS
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/make_phase_e_summary.py --sweep output/sweep_patchb_full --title "Phase G full patchb (recipe-B views) sweep (summary)"
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/compare_arms.py output/sweep_patchb_full output/sweep_joint_full --tag-a patchb --tag-b ego
```

## Crashes / incomplete cells

None in steps 1–2: 35/35 ckpt-axis + 290/290 sweep cells, 0 failures.jsonl
entries, 0 timeouts. Step 4 launched and streaming steady; not awaited.

---

# Phase H — PATCH-B arm leaderboard integration + both-arms notebooks (COMPLETE)

Date: 2026-11-28 · owner: Hermes (Subagent H) · branch `dev/atomjepa2d` · CPU-only

**Task:** put the recipe-B (patch views) arm on the CheMeleon leaderboards
alongside the ego arm and regenerate all four analysis notebooks with both
arms in the pool.

## Step 1 — leaderboard MDs

`make_analysis_md.py output/sweep_patchb_full {polaris,moleculeace}
analysis/{polaris,moleculeace}_results/AtomJEPA_2D_PatchB.md --impl pretrained
"<provenance>"` → **140 + 300 rows**, 5 seed blocks each. Provenance header:
ckpt `output/pretrain_patchb/encoder_step684000.pt` (recipe-B p-recipe-b 1.0),
sweep dir `output/sweep_patchb_full` (commits 485fed8 / d793906, 290/290,
verify PASS), frozen `atomjepa2d_sweep_config.yaml`, seeds 42/117/709/1701/9001,
date 2026-11-28.

* `verify_analysis_md.py polaris moleculeace --model AtomJEPA_2D_PatchB` →
  **PARSE VERIFY PASS** (MODEL_SRC entry added); `--model AtomJEPA_2D` → PASS.
* `scripts/verify_parses_both_arms.py` (NEW — standalone replication of the
  hsd regex + cliffs brace-scan parsing cells, incl. cliff/noncliff pair
  ordering) → **PASS for BOTH arms**.

## Step 2 — four notebooks re-executed with both arms

`scripts/run_phase_h_notebooks.sh` — `conda run -n graph-tm jupyter nbconvert
--execute --inplace --ExecutePreprocessor.kernel_name=chemeleon` over
hsd/cliffs (full pool, MDs auto-glob) + hsd_subset/cliffs_subset (pool filters
extended with `AtomJEPA_2D_PatchB`; cliffs selected-strip plot cells now show
CheMeleon/minimol/[RF]/both arms; subset notebooks gained friedman+Nemenyi
cells mirroring the full-pool notebooks). **All four exit 0, 0 cell errors**
(first pass 09:26–09:31; subset notebooks re-run 09:32–09:33 after the friedman
cells were appended — a mid-batch edit race clobbered one append, redone).
AtomJEPA_2D AND AtomJEPA_2D_PatchB rows present in every ranking table.

**Full pool:** Polaris (28b × k=17): Friedman 193.23 p=1.84e-32, CD 2.65 —
avg rank **ego 4.64 #1**, CheMeleon 5.07, **patchb 5.25 #3**; Tukey winner
sets **ego 25/28 (89.3%)**, **patchb 22/28 (78.6%)**, CheMeleon 20/28.
MACE (30b × k=16): Friedman 362.21 p=5.86e-68, CD 2.41 — **CheMeleon 2.47,
ego 3.00, patchb 3.77** (both arms tied with CheMeleon); winner sets
**ego 26/30 (86.7%)**, **patchb 20/30 (66.7%)** (patchb excluded on
2034/204/2147/218/231/234/235/287/3979/4792). Cliff t-test nonsignificant
count /30: **ego 0** (best, with RF), **patchb 2** (tied RF_Mordred),
CheMeleon 3, Chemprop 8, GraphTM 13. Consistency (cell 14): ego 1/30,
patchb 2/30 — lowest in pool.

**Published-paper pool (k=10):** Polaris Friedman 101.56 p=7.59e-18, CD 1.59 —
**ego 3.36 #1**, CheMeleon 3.64, **patchb 3.89 #3**; winner rate ego 82.1% /
patchb 71.4% / CheMeleon 67.9%; small (<600) strata ego 85.7% patchb 71.4%;
large strata ego 78.6% patchb 71.4%. MACE Friedman 212.65 p=7.35e-41, CD 1.53 —
CheMeleon 2.10, **ego 2.60**, **patchb 3.30**; winner rate 73.3% / 63.3%;
nonsignif cliff 0 / 2.

## Step 3 — digest

`output/sweep_patchb_full/stats_digest_both_arms.md` — full avg-rank +
winner-set tables for both pools, both arms + all baselines, strata (small/
large) + cliff tables, sweep aggregates (ego overall 0.6730 / cliff 0.7663 /
noncliff 0.6212 vs patchb 0.6836 / 0.7809 / 0.6307, CheMeleon 0.6681 /
0.7733 / —). Raw extracted cells: `stats_digest_raw.json`.

**Read:** the ego arm keeps rank 1 (Polaris) / rank 2 (MACE) with the patchb
arm added; patchb lands #3 on both boards, inside the CheMeleon CD on
avg-rank everywhere, strictly behind ego on ranks, winner sets and all three
MACE strata — the leaderboard view of the phase-G2 verdict (recipe-B's
mini-budget win does not transfer at 684k).

## Step 4 — plots

12 executed-notebook PNGs → `analysis/{hsd,cliffs,hsd_subset,cliffs_subset}/
exec_20261128_cell{N}_{i}.png` (scripts/export_notebook_pngs.py). Combined
grids + Nemenyi ranking bars copied to `output/sweep_patchb_full/plots/`:
polaris_grid, polaris_ranking, mace_grid, mace_ranking, polaris_subset_grid,
polaris_subset_selected, mace_subset_grid, mace_subset_cliffdiff (.png).
New subset Nemenyi CSV/EPS in `analysis/{hsd,cliffs}_subset/`.

## Files (phase H)

* `analysis/polaris_results/AtomJEPA_2D_PatchB.md`,
  `analysis/moleculeace_results/AtomJEPA_2D_PatchB.md` (NEW)
* `analysis/{hsd,cliffs,hsd_subset,cliffs_subset}.ipynb` re-executed
  (pool filters + selected-model cells + subset friedman cells updated)
* `analysis/*/exec_20261128_*.png`, updated EPS/CSVs (138 modified tracked files)
* `scripts/verify_parses_both_arms.py`, `scripts/export_notebook_pngs.py`,
  `scripts/run_phase_h_notebooks.sh` (NEW); `verify_analysis_md.py` +MODEL_SRC
* `output/sweep_patchb_full/{stats_digest_both_arms.md,stats_digest_raw.json,plots/*}`

## Regenerate

```bash
cd ~/chemeleon-working
/home/jackson/miniforge3/envs/chemeleon/bin/python models/atomjepa_2d/scripts/verify_analysis_md.py polaris moleculeace --model AtomJEPA_2D_PatchB
/home/jackson/miniforge3/envs/chemeleon/bin/python models/atomjepa_2d/scripts/verify_parses_both_arms.py
bash models/atomjepa_2d/scripts/run_phase_h_notebooks.sh    # ~5 min, CPU
/home/jackson/miniforge3/envs/chemeleon/bin/python models/atomjepa_2d/scripts/export_notebook_pngs.py 20261128
```

## Crashes / incomplete cells

None: all four notebooks executed clean (exit 0, zero output errors, all code
cells executed). One transient: the first hsd_subset friedman-cell append was
overwritten by the concurrent nbconvert write of that notebook; detected in
the post-run cell audit and fixed by re-appending + re-executing both subset
notebooks (exit 0).



---

## Phase H addendum (2026-11-28, Jackson directive) — PATCHB ARM RETIRED FROM LEADERBOARDS

Per Jackson ("remove our 2nd atom jepa 2d effort, keep only the first, better one"):
`analysis/{polaris,moleculeace}_results/AtomJEPA_2D_PatchB.md` deleted (git rm) and
`AtomJEPA_2D_PatchB` removed from all four notebooks' pools — the leaderboards now show
the ego arm only as "AtomJEPA 2D"; the phase-G verdict that motivated this (recipe-B does
not transfer at 684k; ego beats patchb 43/58) is retained in FINDINGS.md, and the sweep
data stays on disk at `output/sweep_patchb_full/` (untracked-in-pool, not deleted).


---

# WSP Phase I — leaderboard cleanup (ego-only) + weight-space diagnostics D1–D4 (COMPLETE)

Date: 2026-11-28 · owner: Hermes (Subagent I) · branch `dev/atomjepa2d` · **CPU-only** (no GPU; phase-II proxies NOT run)

## Job 1 — ego-only leaderboards finished

- Subset notebooks (`analysis/hsd_subset.ipynb`, `analysis/cliffs_subset.ipynb`): the
  crashed agent had already removed `AtomJEPA_2D_PatchB` from every pool filter / model
  list (verified: 0 occurrences in cell SOURCES of all four notebooks); remaining 1+23
  grep hits were STALE executed outputs. Two stale "phase H: both arms" comment headers
  reworded to "WSP phase I: ego arm only".
- All FOUR notebooks re-executed fresh, ego-only pools
  (`conda run -n graph-tm jupyter nbconvert --to notebook --execute --inplace
  --ExecutePreprocessor.kernel_name=chemeleon --ExecutePreprocessor.timeout=900`):
  exit 0 each, **0 cell errors, 0 PatchB occurrences** in the executed notebooks
  (source + outputs), AtomJEPA_2D present in every ranking table.
  Logs: `analysis/*_exec_20261128c.log`.
- Ego-only standings: Polaris full pool (k=16) Friedman 179.02 p=3.7e-30 CD 2.49 —
  **ego avg rank 4.32 #1**, CheMeleon 4.57; winner-set **ego 25/28 (89.3%)**.
  MACE full pool (k=15) Friedman 336.76 p=2.4e-63 CD 2.26 — CheMeleon 2.20,
  **ego 2.73 #2** (inside CD), winner-set **26/30 (86.7%)**, cliff nonsignificant **0/30**.
  Published-paper pool: Polaris (k=9) CD 1.43 — **ego 3.04 #1**, winner 24/28 (85.7%),
  small/large strata 12/14 + 12/14; MACE (k=9) CD 1.39 — CheMeleon 1.83, **ego 2.33**,
  winner 22/30 (73.3%), cliff nonsignificant 0/30.
- Digest: `output/sweep_joint_full/stats_digest_ego_only.md` (+ raw cells JSON).
- Plots: `analysis/*/exec_20261128c_cell{N}_{i}.png` (12 figures) + readable copies in
  `output/sweep_joint_full/plots/` (polaris_grid, polaris_ranking, mace_grid,
  mace_ranking, polaris_subset_grid, polaris_subset_selected, mace_subset_grid,
  mace_subset_cliffdiff).

## Job 2 — WSP diagnostics D1–D4 (protocol `WSP_PILOT_PROTOCOL.md`)

`scripts/wsp_diagnostics.py` (NEW) on ckpt `output/pretrain_joint/encoder_step684000.pt`
(strict load into chemprop 2.3.1 `BondMessagePassing(d_v=52,d_e=2,d_h=2048,depth=6,
bias=False)` — verified). Outputs `output/wsp/diagnostics.{md,json}` + 3 ledger rows
(section="wsp", source wsp_diagnostics:*). CPU only, no proxy evaluations.

- **D1**: erank W_i **19.9**/54, W_h **1466**/2048, W_o **1440**/2048; cond W_i 3224,
  W_h **35556**, W_o 2262; dead(<½med) rows W_i 296, W_o 2; dead cols W_i 25, W_o 33.
- **D2**: atom pathway mean|W_o[:,0:52]|/mean|W_o[:,52:2100]| = **0.900** (per-row median
  0.787; 0 rows < 0.1). NOTE the protocol's "cols 2048..2099" label is inside the hidden
  block (W_o consumes cat(x_v, m_v)); the task-literal slices report ratio 1.020. **The
  "suppressed atom pathway" hypothesis is FALSIFIED** — the direct path is balanced.
- **D3** (20k corpus mols, RIGR, mean-pooled 2048-d fp32, 16k/4k, RidgeCV 1e-2..1e4,
  train standardization; test R²): ExactMolWt **0.837**, TPSA **0.832**, MolLogP **0.841**,
  NumAromaticRings **0.833**, RingCount **0.896**, NumHalogenAtoms **0.887**,
  NumHDonors **0.849**, NumHAcceptors **0.789** (mean 0.845; all alpha 1e3..3.2e3).
  Encode wall 274 s; 20000/20000 kept (0 featurizer skips).
- **D4** (ego arm, 5 seeds): pkis2-ret-wt-reg MSE **711.3±62.6** (CheMeleon 664.3,
  Chemprop 1092.7 — ego −47 vs CheMeleon); pkis2-kit-wt-reg **845.1±29.6** (832.2 /
  1204.4); herg AUC **0.811±0.015** (0.856 / 0.705); pgp **0.9340±0.0017** (0.9342 /
  0.8794 — parity); ames **0.8523±0.0019** (0.8510 / 0.8425 — win); CHEMBL1862_Ki
  **0.7225±0.0105** (0.7783 / 0.9475 — win). Linkage: deficits sit in atom-resolution
  contact/physchem detail (pkis2-reg, herg), not bulk size (decodable at R²~0.85) →
  repair targets are in the MP subspace (D1), not the readout gain (D2).
- **PROPOSED EDIT PRIORS** (ranked by derived evidence scores): **E1 channel gains 4/4**
  (296 dead W_i rows, cond 3.6e4) → g[j]=median/norm clipped [0.5,4] on the k=64
  lowest-norm W_o rows/W_h cols; **E3 low-rank 3/4** (28–30% of W_h/W_o erank unused;
  r≤8 / r≤4 on TRAIN-only residuals); **E4 residual readout 2/4** (mean R² 0.845 →
  ~15% injectable residual; beta{0.5,1,2}); **E2 atom boost 1/4** (hypothesis falsified;
  alpha{1.5,2} demoted to control).
- `tests/test_wsp.py` (NEW, 10 tests): D1 stats ranges/identity erank, D2 mock-column
  indexing (atom=0→ratio 0, atom=2→ratio 2), literal-slice mock, 500-mol synthetic
  encode+probe pipeline (incl. cache reuse + row alignment asserts), linear-target R²>0.99,
  descriptor/halogen SMARTS, reservoir determinism, ckpt strict-load, D4 tabulation.
  **Full suite: 79 passed** (69 pre-existing + 10 new), CPU, 27 s.

## Files (WSP phase I)

* `scripts/wsp_diagnostics.py`, `tests/test_wsp.py` (NEW)
* `output/wsp/{diagnostics.md,diagnostics.json,embeddings20k.npz,embeddings20k.meta.json}`
* `output/sweep_joint_full/{stats_digest_ego_only.md,stats_digest_raw_ego_only.json,plots/*}`
* `analysis/{hsd,cliffs,hsd_subset,cliffs_subset}.ipynb` re-executed +
  `analysis/*/exec_20261128c_*.png` + EPS/CSVs
* `output/ledger/runs.jsonl` (+3 wsp rows from the final run; an earlier smoke run's
  3 rows predate the priors-rank revision)

## Regenerate

```bash
cd ~/chemeleon-working/models/atomjepa_2d
/home/jackson/miniforge3/envs/chemeleon/bin/python scripts/wsp_diagnostics.py   # ~6 min CPU
bash /tmp/wsp_reexec.sh   # notebooks; then:
sed -e 's#sweep_patchb_full#sweep_joint_full#' scripts/export_notebook_pngs.py > /tmp/e.py
/home/jackson/miniforge3/envs/chemeleon/bin/python /tmp/e.py 20261128c
```


---

# WSP Phase II — LLM-in-the-loop weight-space edit search (COMPLETE: gate FAIL)

Date: 2026-11-29 · owner: Hermes (Subagent J) · branch `dev/atomjepa2d` · GPU
(Quadro RTX 6000, sole owner; verified 1040 MiB idle at start) · protocol
`WSP_PILOT_PROTOCOL.md` (gate FIXED, honored verbatim).

**VERDICT: gate FAIL — 0/11 fully-evaluated candidates win even 1/5 core proxies
by >2×seed-noise (gate needs ≥3/5). No promotion; the 58×5 sweep was NOT run
(protocol fail branch: the landscape write-up IS the deliverable).**

Full report: `output/wsp/phase_II_report.md` · leaderboard
`output/wsp/search_log.md` · machine-readable `landscape.json` +
`gate_results.json` + `noise_calibration.json` + `screen_progress.jsonl`.

* Noise unit = per-core-proxy std of val metric across the 7 ckpt-axis ckpts @
  seed 42: dili 0.0200, bbb 0.0117, herg 0.0220, lipo 0.0107, solu-1 0.0076
  (2× thresholds 0.040/0.023/0.044/0.021/0.015).
* Identity baseline re-run reproduces ckpt_axis_684k within ~1e-3 on all 7
  proxies (driver bit-stable at recipe level).
* 16 candidates materialized (deterministic delta(state_dict), sha256 per file,
  strict-load verified), 95/100 proxy fits consumed: E1×5 (k∈{16,64,256},
  wo/wh/both) all dead (max |Δ|=0.017, ratio ≤0.07); E2 α=2 control ~no effect
  (confirming D2); E3 r=8/4 train-fit low-rank patches move 1862_Ki
  (+0.024/+0.057 MAE at g=.5/1) and hurt dili/pkis2 (subspace collision),
  0 core wins; E4 β-scan 0.5/1/2/4 is the only rising core axis (lipo
  0.26→0.46→0.75→0.68 of threshold; saturates), 1862_Ki also improves;
  measured composition E1∘E4 does NOT stack (dili −0.008, herg −0.007);
  additive best-case ceiling over ALL families = 0.83 (lipo) → gate
  unreachable, not merely unmet.
* Screening protocol: 3-cheap-proxy prune (dili/herg/solu-1) → full 7 on
  survivors; ALL selection on VAL only (phase-D convention: cls val AUROC,
  reg val MAE).
* Infra: `scripts/wsp_search.py` (calibrate/fitmaps/materialize/run/gate/report;
  fitmaps = train-only proxy pooled encodings + LOO-residual ridge maps, cached
  `proxytrain_stats.npz`, `fitmaps.npz`), `scripts/wsp_screen_loop.py`,
  `tests/test_wsp_search.py` (20 CPU tests: E1-E4 round-trips on mock sds,
  composition order/determinism, noise-calibration ddof=1 + patchb exclusion,
  gate arithmetic incl. strict-2σ boundary, 5% guard edges, big-proxy block).
  Pitfall found+fixed: evaluate.py swallows cell failures (rc=0, "CELL FAIL"
  line) — `run_eval` now requires every per-cell JSON post-sweep.
* Ledger: +92 proxy-fit rows section="wsp" sweep_tag wsp_<iter>_<name>, +17
  candidate param/sha rows (source wsp_candidate:*); identity tags normalized.

## Regenerate / audit (phase II)

```bash
cd ~/chemeleon-working/models/atomjepa_2d
PY=/home/jackson/miniforge3/envs/chemeleon/bin/python
$PY scripts/wsp_search.py calibrate        # noise unit from ckpt_axis ledger
$PY scripts/wsp_search.py fitmaps          # ~2 min CPU (cached encodings)
$PY scripts/wsp_search.py materialize --iter N --name X --params-json '{...}'
$PY scripts/wsp_search.py run --iter N --name X --proxies cheap3|all7
$PY scripts/wsp_search.py gate --iter N --name X
$PY scripts/wsp_search.py report           # rebuilds search_log.md
bash scripts/wsp_screen_loop.py            # full slate (resumable)
```

# Bio Phase III — 2D PCBA corpus + benchmark-aware strict splits (COMPLETE, 2026-11-29)

Stage-2 supervised-pretraining corpus for Chemprop-JEPA-Bio: PCBA prepared
EXACTLY as MONROE publishes it (atom-jepa's `scripts/data/pcba_monroe_prep.py`
driving monroe@de075ea `monroe/preprocessing/pcba_prep.py`), then a STRICT
exclusion pass (Jackson-approved): benchmark test molecules get ZERO train
membership; val keeps them (MONROE routes every benchmark test mol to val by
construction — verified: 6,782 of the 30,543 canonical union mols present in
PCBA, all in val, none left in train).

## Pipeline (CPU only; scripts in models/atomjepa_2d/scripts/)

1. `pcba_fetch_benchmarks.py` — canonical 58 lists AST-extracted from
   evaluate.py (28 polaris hub fetches via `po.load_benchmark(...).get_train_test_split()`
   test smiles, NO login; 30 MACE test rows from the local pinned CSVs
   `data/moleculeace/`). STRICT gate: exits non-zero listing any benchmark
   that fails to fetch. Result: 28/28 + 30/30, 19,218 test rows →
   16,705 raw unique SMILES.
2. MONROE prep (their script, verbatim) on the float32-slim parquet
   (`make_slim_parquet.py`: SMILES + 1328 assay cols cast FLOAT4 — the exact
   downcast MONROE does internally; the float64 load OOMs this 31 GB box at
   ~40 GB peak): 1,563,664 rows → InChI 1,563,664 ok → dedup 1,562,549 →
   split seed=1 val_frac=0.10 → train 1,396,815 / val 165,734 (9,726 routed
   from benchmark overlap) → assay filter (≥100 pos, ≥100 neg, ≥1,000 valid
   on train rows) 1,328→1,089. `benchmark_inchis.json`: 24,389 InChIs.
   `prep_info.json`: monroe_commit de075eabe98e… + versions.
3. `pcba_strict_exclude.py --stage all --workers 12` — RDKit canonicalize
   (multiprocessing, 12 workers, ~83 s train) + filters (same rules as the
   unimol_2d corpus audit: parseable, 2≤n_atoms≤100, single fragment) +
   dedup-by-InChI (MONROE) + dedup-by-canonical (0 extra dups — InChI dedup
   subsumes it) + STRICT drop from train. Benchmark set = UNION of the
   canonicalized 58-list test smiles (16,637) and MONROE's 24,389 held-out
   InChIs → canonical (30,543 union). The 58-list covers 66 train-side mols
   that MONROE's own list misses (extra pkis2 variants / tdcommons diffs).
4. `pcba_sanity.py` — 1,000-row parquet→canonical→label-row round-trip exact
   (seed 20261129); asserts train∩test=0, train∩val=0, shapes/dtype/sorted/
   unique. 15/15 PASS.
5. `record_ledger.py` — ledger row section="pcba_prep".

## Corpus — /media/jackson/pciedisk/pcba/bio2d/

| file | content |
|---|---|
| train.smiles | 1,337,298 canonical SMILES (sorted, unique) |
| val.smiles   | 158,749 canonical SMILES (sorted, unique; incl. 6,782 benchmark test mols) |
| labels_train.npy | float32 memmap [1337298, 1089], 1.0/0.0/NaN, assay order = manifest |
| labels_val.npy   | float32 memmap [158749, 1089] |
| assay_ids.json   | 1,089 kept assayIDs (manifest order) |
| audit.json       | full counts (below) |
| benchmarks/      | 58 *__test.csv + benchmarks.json + test_smiles_union.txt |
| work/            | intermediates (canonicalize npz/npy, benchmark canonical set) |

Audit numbers: raw 1,564,029 nominal (parquet 1,563,664) → InChI dedup
1,562,549 → assay filter 1,328→1,089 kept (239 dropped: 235 n_pos, 16
n_valid, 7 n_neg) → canonicalize train 1,396,815 raw: 0 parse_fail, 432
size, 59,019 fragment, 1,337,364 ok, 0 canonical dups; val 165,734: 0/45/
6,940/158,749/0 → STRICT: 66 benchmark-test mols dropped from train →
final 1,337,298 / 158,749; train×test overlap = 0 (ASSERTED); val coverage
of PCBA-present test mols = 100% (6,782/6,782 in val; 22.20% of the union
is in PCBA at all). Label stats (train): density 0.1211; pos-rate per
assay median 0.00833, mean 0.0346, min 0.000316, max 0.915; n_valid
median 166,408; n_pos median 766.

## Env + pitfalls

- conda env `pcba-prep` (py3.11): CPU torch first
  (`--index-url https://download.pytorch.org/whl/cpu`) to dodge CUDA wheels;
  monroe[preprocessing,eval] deps + `polaris-lib==0.13.0` + `httpx<0.28`
  `authlib<1.6`; monroe editable install `--no-deps` from worktree
  `~/src/monroe-pcba` @ de075ea (git worktree of ~/src/monroe; main clone
  sits at 48fc84f). `torch-geometric` needed for `import monroe`
  (`monroe/__init__` → grit). MoleculeACE drags `rdkit-pypi 2022.9.5`
  (numpy-1 compiled, `_ARRAY_API not found` under numpy 2.4) → uninstall it,
  install modern `rdkit` (2026.9.2) — monroe's pyproject documents this
  override. MACE package CSVs == canonical local CSVs for the test-split
  smiles SETS (byte-different serialization, 30/30 verified).
- polaris hub fetches work ANONYMOUSLY for these 58 public benchmarks
  (`polaris login` not needed; atom-jepa's header note is about private
  artifacts).
- MEMORY: agent background shells run in a systemd scope capped ~3-4 GB
  (kernel "Memory cgroup out of memory"); heavy stages run via
  `systemd-run --user --collect -p MemoryMax=30G -p MemorySwapMax=8G -u NAME
  /bin/bash -lc '…'` and are monitored with `systemctl --user is-active NAME`
  (the proven loop in pcba_bio_prep.sh `run_big`).
- MONROE prep must run with CWD = out-dir (DuckDB temp pragma `./.duckdb_tmp`
  is relative) and gets the SLIM parquet (float64 read peaks ~40 GB on this
  box).
- Strict-exclude keeps label matrices as plain .npy on the nvme scratch disk
  (~6 GB; np.savez_compressed of 6 GB is slow, float32 arrays are not
  compressible at speed) and does every [G,A] op in 200k-row chunks
  (peak ~3 GB per split; canonicalize train ~83 s, whole pass ~2 min).

## Regenerate

```bash
cd ~/chemeleon-working
bash models/atomjepa_2d/scripts/pcba_bio_prep.sh   # end-to-end, resumable
# logs: /media/jackson/pciedisk/pcba/logs/{pcba_bio_prep,monroe_prep,strict_exclude,fetch_benchmarks}.log
conda run -n pcba-prep python -m pytest -q models/atomjepa_2d/tests/test_pcba_prep.py  # 8 CPU tests
```

## Files (bio phase III)

- scripts/pcba_bio_prep.sh — end-to-end resumable driver (systemd-run big-mem
  stages, STRICT fetch gate, manifest/prep_info asserts)
- scripts/pcba_fetch_benchmarks.py — 58 benchmark test-set fetch + gate
- scripts/pcba_strict_exclude.py — canonicalize/dedup/STRICT-exclude/emit
  (stages resumable, --workers 12)
- scripts/make_slim_parquet.py — float32 slimming with n_pos/n_neg + SMILES
  integrity signature
- scripts/pcba_sanity.py — round-trip + strict asserts
- scripts/record_ledger.py — ledger row (section="pcba_prep")
- tests/test_pcba_prep.py — 8 CPU tests (NaN label semantics incl. parquet
  round-trip, memmap, canonical filter/dedup rules, synthetic end-to-end
  strict-exclusion corpus)

# MVC benchmark — Atom-JEPA-2D on model-validation-central (2026-11-29)

Protocol: the shared 15-endpoint (ExpansionRx 9 + Biogen ADME 6) 5x5
cluster-fold protocol of `~/src/model-validation-central` (30% cluster-pure
test, fold_seed 0xF00D+100r+f, R2/Spearman/MAE per fold, Tukey HSD +
fold-paired t-tests). Study contributed on branch `atomjepa2d` as
`studies/atomjepa2d/` with two arms we fit: `atomjepa2d_st` (single-task
per endpoint, 375 fits) and `atomjepa2d_mt` (masked-multitask per assay
family + Kendall uncertainty, 150 fits). The five reference arms
(lgbm, chemprop_st, chemprop, chemeleon, monroe) are imported from the
tracked parquet — zero refits. The published 3D `atomjepa_ft` enters the
head-to-head at fold_metrics level (its per-fold predictions ship only for
ExpansionRx). **This is the 2D D-MPNN, NOT the 3D EquiformerV3 study.**

## Files

- scripts/mvc_finetune.py — per-cell fit driver (strict encoder load of
  encoder_step684000.pt sha f0eff53b..., frozen H.1.4 reg recipe, tidy
  8-col predictions, diagnostics JSON, one ledger row section=mvc per fit)
- scripts/mvc_masked_loss.py — MaskedHuberKendallLoss (per-task masked
  Huber + supervised2d.UncertaintyWeighting; the n_tasks>1 criterion the
  st driver lacks)
- scripts/mvc_cached_featurizer.py — featurize RIGR once per split (tensor-
  exact parity with CuikmolmakerDataset; ~2x per-cell speedup)
- scripts/run_mvc_{st,mt}_sweep.sh — pools (2 concurrent, systemd-oomd RAM
  guard, nvidia-smi idle check, per-endpoint retry, >3 crashes abort)
- scripts/mvc_watchdog.sh — chains ST-score -> MT -> MT-score unattended
- scripts/mvc_audit_cells.py, scripts/score_mvc_st.sh,
  scripts/mvc_gpu_hours.py
- tests/test_mvc.py (4: cached-featurizer batch parity on real data,
  masked-loss zeroing, split counts 4435/831/2281, fold seeds) +
  tests/test_mvc_masked_loss.py (3) — 7 CPU tests, all pass
- ~/src/mvc-exploration/mvc_analysis.py — Tukey panel + fold-paired
  t-tests + ranks, markdown to results_atomjepa2d{,_mt}/
- ~/src/mvc-exploration/build_mvc_results_md.py -> models/atomjepa_2d/MVC_RESULTS.md

## Protocol-adherence gates (all PASS)

- parity gate: rebuilt baseline fold_metrics == published to 5e-16
  (expansion) / 2e-16 (biogen) BEFORE fitting
- split counts reproduce the study README (4435/831/2281 physchem r0f0,
  1721 metabolism train, 2463/1058 biogen)
- y_true joins from master.csv; predictions only where the endpoint is
  measured (n per fold identical across arms; assert_balanced holds)
- MVC tracked tree: 18 published result files untouched (new study dir on
  a branch, new files only)
- every fold-fit -> result_ledger section=mvc (see mvc_gpu_hours.py)
- frozen recipe (no per-endpoint tuning): encoder lr 5e-5, head x10,
  AdamW, cosine+10ep warmup, dropout .1, grad clip 10, EMA .99, Huber,
  per-target train-fold standardization, 50-ep cap, patience 10

## Known regime (documented, not tuned away)

On the tiny Biogen endpoints (LOG_RPPB/LOG_HPPB, ~90 train mols, 2
steps/epoch) the frozen 50-epoch recipe underfits: best_epoch pins to the
cap (91-95%), EMA-0.99 horizon (~100 steps) spans the whole run, and 20 of
50 epochs are freeze+warmup -> pred_sd/true_sd ~0.17, R2 ~0.13 (monroe
0.42). The mt arm is the protocol's own answer (10-20x family training
rows); the st arm is the driver's native shape and is the honest number
for a single-task claim at the frozen operating point.

## Results

- See MVC_RESULTS.md (rank/Tukey/win-loss vs lgbm, chemprop_st, chemprop,
  chemeleon, monroe, atomjepa_ft(3D), st + mt labeled)
- Cell counts: 375 st fold-models (225 expansion + 150 biogen), 375 mt
  fold-models (predictions written per family-fold: 75/ds per arm); GPU-h ~10.
  Verify: results/*/fold_metrics.csv row counts = endpoints x arms x 125 folds;
  ledger section="mvc" 30 rows (endpoint x arm aggregated).
- Launch: bash scripts/run_mvc_st_sweep.sh 2 (pool-2, resumable)

## MVC benchmark (2026-11-30)
Atom-JEPA-2D fit on model-validation-central (Pat Walters 5x5 cluster-CV protocol):
study dir ~/src/model-validation-central/studies/atomjepa2d (branch atomjepa2d), 750 fold-models
(st+mt), baselines imported zero-compute. HEADLINE: the 2D port beats the published
3D Atom-JEPA arm 7/9 endpoints on R2 (3D is the only 0-best/0-tied arm in the panel,
Tukey); mt arm is BEST on LogS/LOG_MPPB/LOG_MBPB, ties CheMeleon tier standing;
Monroe+TabPFN3 dominates small-data (all Biogen + Caco-2 + clearance). Full tables:
MVC_RESULTS.md (tier table + 2D-vs-3D head-to-head + regime notes). Ledger section="mvc".

## mtc arm (MT Custom) — BUILT, NOT RUN (paused 2026-11-30, Jackson directive)
State as observed, no further code changes:
- Files (untracked -> committed as WIP): atomjepa2d/lora.py (LoRAJEPAMP r8 W_i/W_h/W_o,
  zero-init B, merge() strict-load), atomjepa2d/descriptors.py (16 curated x_d),
  scripts/mvc_finetune_mtc.py (masked-Huber + Kendall + x_d + LoRA schedule
  5e-4/5e-3, 20ep, warmup3, carve-val early-stop, EMA .99, b50), tests/test_lora.py,
  scripts/run_mvc_mtc_sweep.sh + mtc_watchdog.sh (never exercised).
- Test state (last observed, NOT re-run): 6/10 test_lora passing in the final agent
  transcript (F..FF.F.) after smoke-driven driver patches; 10/10 green earlier (10:58).
  Driver patched after tests (12:14) — contract drift unreconciled. Treat as WIP.
- Fits: 4 smoke ledger rows (expansion/metabolism r0_f0, 12:01-12:18), 0 prediction
  CSVs, 0 scoring. Two resumed agents died to gateway interruptions before sweep.
- MVC repo (branch atomjepa2d): mtc arm registration in studies/atomjepa2d/config.py
  (+05/06/07 edits) uncommitted -> committed WIP. METHODS append is file-gated, so an
  empty mtc predictions dir is inert for the scoring chain.

## Phase IV verdict — BIO MINI GATE: FAIL (2026-12-02, pre-registered protocol)

bio-mini (PCBA stage-2, 100k-mol head × 5,000 steps, seed 42, val AUROC 0.787)
vs ego-684k baseline on the frozen 6-proxy data-rich family, 2-sigma gate:

| proxy | ego | mini | delta | 2σ | win |
|---|---|---|---|---|---|
| tdcommons/herg | 0.8316 | 0.8073 | −0.0243 | 0.0440 | no |
| tdcommons/ames | 0.9003 | 0.8965 | −0.0038 | 0.0110 | no |
| CHEMBL1862_Ki | 0.6932 | 0.6189 | +0.0742* | 0.0434 | YES |
| CHEMBL4005_Ki | 0.7226 | 0.6882 | +0.0344* | 0.0642 | no |
| polaris/pkis2-ret-wt-cls-v2 | 0.7791 | 0.7279 | −0.0512 | 0.1720 | no |
| tdcommons/pgp-broccatelli | 0.9686 | 0.9642 | −0.0044 | 0.0600 | no |

(*Ki proxies: reported metric = 1−normalized-MAE convention, higher better.)
Wins >2σ: **1/6 — gate requires ≥2 → FAIL. Per protocol: do NOT launch FULL.**

Artifacts: output/finetune/proxies_{bio_mini,ego684k}/ (12 cells),
GATE_VERDICT.txt (estes), gate script fix 8690d1f (ames/pgp direction
classification). The mini itself trained cleanly (0 skips, monotone focal) —
the negative result is about transfer, not plumbing. Candidate follow-ups for
Jackson (NOT auto-run, gate is frozen): second seed, longer mini, or
supervised-weight ablation. Ledger: bio runs sectioned on estes.

### Phase IV addendum — FULL stage-2 authorized over the gate (2026-12-02, Jackson)
Jackson: "the previous mini turned out to be a false positive, so maybe this one
is a false negative" + standing authorization to proceed DIRECTLY to CheMeleon
benchmarking on full completion (no further approval gate). Full launched
23:16 EST on Estes GPU0 (52,238 steps, ~7.5 sps measured, ETA ~01:10 EST Dec 3);
watchdog auto-launches run_finetune_sweep.sh (58x5 + shuffle-42, frozen H.1.4)
on screen 'bio_sweep' at completion; esotes-events-watch announces results.

## Phase IV — Leaderboard integration + MVC suite (2026-12-04)

### Bio sweep (COMPLETE, verified)
348 cells (28 polaris×5 + 30 MACE×5 + shuffled-42 controls, both sets), 0
failures, verify_sweep PASS. Estes
`~/model-development/chemeleon/models/atomjepa_2d/output/finetune/leaderboard_pretrained/`;
local mirror `output/finetune_bio/leaderboard_pretrained/`. Provenance code
commit `5e46640` (box-path defaults + fp16 fix + ledger rows).

### Leaderboard integration (DONE)
- `analysis/{polaris,moleculeace}_results/Bio_AtomJEPA_2D.md` via
  `scripts/make_analysis_md.py`, provenance header, **parse-verify PASS**
  (140 + 300 rows, 5 seed blocks, canonical lists complete) + per-seed
  spot-checks vs the aggregate JSONs.
- `analysis/hsd.ipynb` + `analysis/cliffs.ipynb` re-executed on the FULL pool
  with Bio in (conda `graph-tm`, CPU-only, MemoryMax=12G; commits `7b06f54`,
  `db83dc8`):
  - polaris 17-model pool: Friedman χ²=200.63 (p=5.9e-34), CD=2.65,
    **Bio avg-rank 3.71 = #1**; Tukey winner-sets **26/28 (92.9%)**.
    vs CheMeleon −1.57 = inside CD (tied).
  - MACE 16-model pool: Friedman χ²=361.55 (p=8.0e-68), CD=2.41,
    **Bio avg-rank 3.17 = #2** (CheMeleon 2.50, diff 0.67 = tied);
    **cliff RMSE 0.759 best in pool**; nonsig-vs-best 3/30.
  - pooled 58: **Bio 3.31 #1** (CheMeleon 4.00, ego 4.16).
    W/T/L vs CheMeleon 34/0/24, Chemprop 57/0/1, ego 40/0/18.
  - shuffle-42 controls: eval beats shuffled **58/58**.
- Digest: `models/atomjepa_2d/BIO_RESULTS.md` (commit `65a9ad9`) incl.
  gate-override caveat (mini gate FAILED 1/6; Jackson authorized full +
  benchmarking) and the ego-margin-inside-CD honesty note.

### MVC suite (IN FLIGHT, Estes GPU 0)
- Fork `JacksonBurns/model-validation-central` created; new study
  `studies/atomjepa2dbio` (branch `atomjepa2dbio`, commit `6efea5a`): arms
  **bio2d_st / bio2d_mt** registered (METHODS gated on
  `predictions/bio2d_*/*.csv` — inert until fits land), reference arms +
  the ego atomjepa2d arms imported zero-compute (folds + master.csv
  md5-identical to studies/atomjepa2d), RECIPE = frozen H.1.4 with
  `encoder_step52238.pt` (sha256 2bc1819b…af61) — encoder is the only delta.
- Estes: repo cloned to `~/src/model-validation-central`, predictions rsynced
  (279 MB), conda env `mvc` built (py3.12.16/pandas3.1/lightgbm4.7/pingouin).
- Driver `scripts/mvc_finetune.py` (this branch) + launchers
  `run_mvc_bio_{st,mt}_sweep.sh` (pool 2, AJ_NUM_WORKERS=0, GPU0 nvidia-smi
  idle-check, resumable, atomic 8-col CSVs) + `mvc_audit_cells_bio.py`
  (per-cell integrity guard) + `run_mvc_bio_watchdog.sh` (ST→audit→MT→audit→
  score 05/06/07, PID-tracked relaunch; pitfalls fixed in `6e0e248`,
  `97cca57`).
- **Launched 11:51 EST in screen `mvc_bio`** (watchdog v2b, PID 2245153).
  CPU-smoke validated the write path first (84-mol fold, 13 s, 8-col CSV
  schema OK). Pool-2 orchestrators, GPU0 idle-check active.
- **2 h monitor (11:51→13:56 EST):** biogen ST **150/150 COMPLETE** (all
  rc=0, one retry recovery), expansion ST 119/225. Fit cadence ~46-88 s/cell
  small, ~115-140 s/cell large (expansion co-tenant load); ~1.3-3.2 cells/min
  aggregate. Audit guard PASS (174/375 → schema 8-col, 0 short).
  Predictions checkpoint-pushed to fork (32f361f, 1374739); ledger checkpoint
  pushed (40fa057).
- Projected: ST expansion ETA ~15:15, MT sweep (150 cells, 6 families)
  auto-starts next, ~2-3 h → **full-suite ETA ~18:00-19:00 EST Dec 4**;
  score chain 05/06/07 auto-runs in the watchdog on completion.
- Resume: relaunch the same screen (`screen -dmS mvc_bio bash -c "cd
  ~/model-development/chemeleon/models/atomjepa_2d &&
  scripts/run_mvc_bio_watchdog.sh"`) — existing CSVs are skipped; ledger
  (section="mvc", source mvc_st:2bc1819b…) is the audit trail.
- NOTE GPU 0 was NOT free at task start (akshatz randteach jobs, 23.8/24 GB);
  the idle-check queues our fits behind them — fits proceed as memory frees.
