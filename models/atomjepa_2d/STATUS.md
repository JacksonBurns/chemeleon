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
