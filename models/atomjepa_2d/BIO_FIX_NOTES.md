# Chemprop-JEPA-BIO stage-2 — CPU repair notes (phase IV)

Date: 2026-12-02. Branch `dev/atomjepa2d-bio`, worktree
`/media/jackson/pciedisk/chemeleon-worktrees/atomjepa2d-bio`. CPU-only
(`CUDA_VISIBLE_DEVICES=""`), zero writes to `~/chemeleon-working`.

Baseline (at ee609a8, before fixes): `pytest -q tests/test_bio2d.py` →
`F..FF.F.` + test #9 (real-corpus loader) hung forever (SIGKILL by harness at
10 min; suite "≈224 s" from predecessor = the hang being truncated by their
timeout). After fixes: **13 passed in 4.54 s**.

## Root causes, per test

| # | Test | Verdict | Root cause | Fix |
|---|------|---------|-----------|-----|
| 1 | `test_segment_softmax_parity_vs_loop` | TEST bug | `out.sum(0)` is fp64 (inputs float64); `torch.full((H,), 3.0)` is fp32 → `allclose` raises "Double did not match Float". The kernel itself is correct (per-segment parity passed). | dtype the reference: `torch.full(..., dtype=torch.float64)`. |
| 4 | `test_focal_nan_entries_have_zero_gradient` | TEST bug (arithmetic) | Expected `n == [3,2,1]`; the fixture's y has 3 labeled entries in col 1 (rows 0,2,3), not 2. Code returns the provably-correct `[3,3,1]` (verified by hand: col0 rows{0,1,3}, col1 rows{0,2,3}, col2 row{2}). | Expectation corrected to `[3, 3, 1]` — strengthened, not weakened (zero-grad and nonzero-grad asserts untouched). |
| 5 | `test_focal_all_labeled_matches_reference` | TEST bug (formula drift) | gamma=0 + alpha=0.5 → plain-BCE assertion. MONROE's focal keeps the alpha factor at every gamma: weight = α_t (α_t = 0.5 for both classes at α=0.5), so the loss is **0.5 × BCE**, matching upstream `supervised.py` verbatim. The gamma=2 α=0.25 reference assert (the real contract) passed. | Assert `loss0 == 0.5*ref0` AND `alpha=None → lossN == ref0` (α-weighting fully disabled) — strictly more coverage than before. |
| 7 | `test_label_memmap_collate_synthetic_100_rows` | CODE bug | `make_bio2d_collate(..., full_only=True)` omitted the `"n_graphs"` key (only `views_for_batch` set it) → KeyError in the batch dict; the val path (`evaluate_supervised_2d` reads `batch["n_graphs"]`) was broken. Second latent issue: `torch.equal` fails on NaN labels (NaN != NaN) — exact-match semantics on the label rows is the test's whole point. | collate always emits `n_graphs` (= rows in bmg, overwritten identically by the views path); test compares with `assert_nan_equal` (identical NaN mask + identical finite values — strict equality with NaN-as-equal, no tolerance). |
| 8 | `test_bio2d_collate_tracks_indices_with_forced_crash` | HUNG → CODE bug | `ShardedLabeledTextIterable.__iter__` streamed `while True:` (infinite epochs, same as stage-1 `data.ShardedTextIterable`), so `for batch in collate(pairs)`-driven DataLoader exhaustion never returns; test 9's loader loop over the 1.34M-line corpus hung (SIGKILL). Test 8 passed only because it calls the collate directly. | One pass per `iter()` (finite stream); `train2.train` already re-creates the iterator on `StopIteration`, so epoch cycling stays the train loop's job. Documented in the class docstring. |
| 9 | `test_dataloader_idx_smiles_alignment_real_head` | CODE bug (over-strict guard) | `make_bio2d_loader` demanded `labels.shape[0] == count_lines(smiles)`; the test's 1000-line head + full 1.34M-row labels tripped it. Alignment is by row index, so a head subset is legal (and this is exactly the mini run's shape: 100k smiles head + full labels). | Guard relaxed **only in the safe direction**: reject `labels < lines` (missing labels); accept `labels > lines` (head subset). Also unblocked by the finite-stream fix. |
| 2, 3, 6, 10–13 | parity/grad/UW/strict-load/LR/head tests | PASS | — | — |

## Latent bugs found by code audit (not covered by tests; fixed)

1. `train2.py` line 372: `move_batch_from_data(batch, device)` — **NameError**
   (imported name is `move_batch`); the train loop would crash on step 1.
   Fixed to `move_batch`.
2. `train2.py` step loop: `scaler.unscale_(opt)` raises when the GradScaler
   is disabled (CPU/fp32: "unscale is disabled, called by
   previous step"). Added `if scaler.is_enabled():` branch (GPU fp16 path
   unchanged) → clip + `opt.step()` directly on the disabled path. This is
   what makes a CPU smoke of the real driver possible.

Neither touched stage-1 behaviour: `train.py`/`data.py` untouched;
`train2.py` is Bio-only code.

## Validation commands (CPU, no bytecode, no cacheprovider)

```
cd models/atomjepa_2d
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=4 \
  ~/miniforge3/envs/chemeleon/bin/python -m pytest -q tests/test_bio2d.py \
  -p no:cacheprovider
```

## Test tails

Baseline (predecessors, ee609a8): `F..FF.F.` then hang on test #9 (SIGKILL).

After fixes (this file's commit 1):

```
13 passed in 4.54s
```

CPU dry-run tests added (commit 2), run of `-k dryrun`:

```
2 passed, 13 deselected in 21.49s
```

Full atomjepa_2d suite, `pytest -q tests/ --ignore=tests/test_lora.py`
(lora = parked mtc WIP, red ACCEPTED per campaign convention):

```
128 passed, 1 skipped, 6 warnings in 43.54s
SKIPPED [1] tests/test_wsp.py:199: archived encoder ckpt not on disk
```

(The 128th-pass includes the 2 new dry-run tests. One flake was fixed
en route: `tests/test_finetune.py::test_hstate_dict_roundtrip_strict_from_smoke_ckpt`
needs the gitignored smoke artifact `output/smoke_b/encoder_step500.pt` —
restored read-only copy from `~/chemeleon-working/.../output/smoke_b/` into
the worktree's output/ dir (output/ is gitignored; no repo files touched).)

Gate arithmetic `scripts/bio_mini_gate.py` smoke-tested on synthetic
per_seed JSONs: 2-sigma wins table + PASS/FAIL exit code verified.
