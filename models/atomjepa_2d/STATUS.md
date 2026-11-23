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
