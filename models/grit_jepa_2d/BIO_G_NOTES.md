# GRIT-BIO stage-2 — CPU validation notes

Date: 2026-12-02. Branch `dev/gritjepa2d-bio` (worktree
`/media/jackson/pciedisk/chemeleon-worktrees/gritjepa2d-bio`), module
`models/grit_jepa_2d`. CPU-only (`CUDA_VISIBLE_DEVICES=""`), zero writes
to `~/chemeleon-working` (stage-1 ckpts read-only) and to the
`atomjepa2d-bio` worktree. Companion discipline to the D-MPNN side's
`models/atomjepa_2d/BIO_FIX_NOTES.md`.

## Harness / RAM (the 3.85 GB cgroup kill, predecessor)

Root cause: the GRIT branch was cut from `dev/gritjepa2d` @ 7ba8fa7,
whose `models/atomjepa_2d/` reference is the PRE-REPAIR code (merge base
ee609a8; the Bio repair is `dev/atomjepa2d-bio` @ f1c86b6..bce08ab, never
merged). The port's contract says it "reuses the repaired finite
`ShardedLabeledTextIterable`", but the pre-repair stream is `while True:`
(infinite). `test_sharded_stream_finite_and_index_aligned` does
`list(ds)` — the list grows unbounded. Under the harness 4 GB cgroup the
predecessor's pytest hit 3.85 GB and was SIGKILLed (output lost);
reproduced at 12 GB (scope `run-r141bd473e1af...` OOM-killed 2 min 6 s
after start, RC=137, journalctl: "killed by the OOM killer").

Fix (structural, not a test weakening): merged `dev/atomjepa2d-bio` into
`dev/gritjepa2d-bio` (c1df167, conflict-free — the repair touches only
`models/atomjepa_2d/*` + its docs/tests, zero overlap with
`models/grit_jepa_2d/*`). The reference stream is now finite (one pass
per `iter()`, BIO_FIX_NOTES #8) and the collate emits `n_graphs` in
`full_only` mode (BIO_FIX_NOTES #7) — both required by the port docstrings.

RAM after the merge, all tests in ONE pytest process under
`systemd-run --user --scope -p MemoryMax=12G`: **peak RSS 1.89 GB**
(`/usr/bin/time -v`), no test loads the 233 MB ckpt in-process —
`test_strict_init_and_combined_loss_real_ckpt_cpu` runs its probe
subprocess (`sys.executable`, CUDA off, 4 threads), which loads
`encoder_step100000.pt` + `latest.pt` exactly once each with `mmap=True`
and `del + gc.collect()` between the strict copies. Labels ride
`np.load(mmap_mode="r")` row slices only.

The campaign heavy-stage pattern (file logging, NO pipes into the
harness; scope not service) is in every validation command below.

## Port bugs found in validation (fixed in train2_g.py)

1. **`--layers` never passed to the driver.** `train2_g.build_parser()`
   had `d_h/heads/d_p/pred_layers/pred_heads` knobs but no `--layers`, so
   `train()` hard-wired `GRITConfig(layers=10)` (spec). The driver cannot
   express the GRIT architecture of any stage-1 ckpt with a different
   depth: the mini-spec test (3-layer synthetic stage-1 pair) died on
   `load_state_dict(strict=True)` with ~180 missing `layers.3..9.*` keys.
   Production P8 uses layers=10 so the default is right, but mini/ladder
   validation and any depth ablation were impossible. Fix: `--layers`
   (default 10) → `GRITConfig(d_h, layers, heads, d_p, ...)`; test driver
   args carry `layers=3` matching `_mini_stage1`.
2. **SIGBUS on resume: `mmap=True` + self-truncation.** The resume branch
   loaded OUR OWN `outdir/latest.pt` with `mmap=(device=="cpu")`; torch's
   `Optimizer.load_state_dict` keeps device-dtype-matching state tensors
   by REFERENCE (the `_local_trans` cast is a no-op), so `opt.state`
   aliased file-backed pages. The next `save()` truncates that same
   `latest.pt` while serializing the aliased views → `Fatal Python error:
   Bus error` in `torch/serialization.py _save` (stack through
   `ckpt_and_eval → save`, resume arm of the driver test). The 233 MB
   stage-1 ckpts are external read-only files (mmap safe); the driver's
   own ckpts are rewrite targets (mmap UNSAFE). Fix: resume loads
   `mmap=False` (the ~1 GB full copy fits the 12 GB scope; the D-MPNN
   reference train2.py does the same — it never mmaps at resume). The
   `torch_rng_state` clone (`.clone().cpu()` — `.cpu()` on a CPU tensor is
   a no-op view, so `torch.get_rng_state()` after resume kept aliasing the
   file) and the `del rs + gc.collect()` added with it stay as
   belt-and-braces + RAM discipline.
3. **`torch.isfinite(li)` on a float** (line 448): `li = float(...)` is a
   Python float; `torch.isfinite(float)` raises `TypeError: argument
   'input' must be Tensor, not float`. The driver's FIRST train step
   crashed — the CPU smoke path had never been executed end-to-end
   before this suite (the predecessor died at the cgroup kill before this
   test ran). Fix: `math.isfinite(li)` (semantics identical: NaN/inf
   detection on the scalar).
4. **Probe JSON serialization** (test-code): `uw_ok` was a 0-dim tensor →
   `json.dumps` TypeError; the `float(loss)` on a `requires_grad` tensor
   emitted the autograd scalar-conversion UserWarning. Fixed in the probe
   source (`bool(...)` + `.detach()`) — assertions unchanged.
5. **Focal count expectation** (test-code): the parity test's own `yy`
   matrix has col2 = [1, nan, 1, nan] → 2 labels; the expected `[3,3,1]`
   was transcribed from the D-MPNN test's *different* fixture
   (test_bio2d.py:116). The code's counts are provably correct (verified
   by hand); expectation corrected to `[3,3,2]` = the col sums of `yy`,
   with a note. Parity asserts (bit-exact vs the reference function on 4
   (γ,α) combos) untouched.

## D-MPNN trap catalog (BIO_FIX_NOTES.md) vs the GRIT port — checked

| D-MPNN trap | GRIT port status after the merge |
|---|---|
| #1 segment_softmax dtype parity | N/A — GRIT uses `gritjepa2d.scatter.segment_softmax` (plain torch, fp16-fixed); pooling parity covered by `test_pool_parity_vs_loop_reference` (allclose vs the reference loop oracle) GREEN |
| #4 focal NaN counts / formula drift | SAME function object (file-path import) — `test_focal_parity_vs_atomjepa_formula` bit-exact GREEN (count expectation fixed to the fixture's true col sums, see bug 5) |
| #5 UW units / mask_absent / reduction | `test_uw_parity_and_units` GREEN (allclose vs reference module, zero-tolerance) |
| #7 n_graphs in full_only | REPAIRED reference now emits it — `test_collate_real_pcba_head_bounded` asserts it GREEN (this was the pre-merge failure) |
| #8 infinite stream hang | REPAIRED reference is finite — `test_sharded_stream_finite_and_index_aligned` iterates 2000 rows to exhaustion twice, GREEN (this was the OOM source) |
| #9 label guard (head subset) | reused repaired loader; driver test head-subset corpus (8 rows) + mini launcher 100k head ride on it |
| latent 1 move_batch NameError | imported from repaired bio2d, exercised by the driver test GREEN |
| latent 2 disabled-GradScaler unscale_ crash | driver `is_enabled()` branch; `test_driver_steps_and_resume_roundtrip_cpu` runs fp32 CPU through `train()` + resume GREEN |
| P0 grad-dead final-layer edge params | dry-run masks `layers.9.{O_e,batch_norm1_e}` + predictor `layers.2.*` (GRIT pred_layers=3); probe asserts grads live elsewhere GREEN |
| NaN label equality (torch.equal on NaN) | bio suite compares with isnan masks / counts, never `torch.equal` on y |

## Validation commands (all CPU, systemd-run scope, file-logged)

```
cd models/grit_jepa_2d
mkdir -p /tmp/gritbio
systemd-run --user --scope -p MemoryMax=12G env CUDA_VISIBLE_DEVICES="" \
  OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 \
  /usr/bin/time -v ~/miniforge3/envs/chemeleon/bin/python -m pytest -q \
  tests/test_bio_g.py -p no:cacheprovider --tb=short \
  > /tmp/gritbio/bio_g_run4.log 2>&1
```

## Test tails

- Pre-merge reproduction (RC=137, journalctl OOM kill at 2 min 6 s):
  `...F....F` (12 shown of 14; killed on test 9).
- Post-merge, post-fixes, `tests/test_bio_g.py` (chemeleon env):
  **14 passed in 25.31 s**, peak RSS 1.89 GB (`/usr/bin/time -v`).
- Full grit suite: see the `## P8 test evidence` block in STATUS.md.

## GPU-side remains (unchanged, runbook §2-§5)

Nothing here ran on GPU. fp16/scaler-4096 on-device behavior, the real
1089-task AUROC eval path, the P4 ckpt selection, and the GRIT σ
proxy-gate calibration all stay GPU-side after P3 completes.
