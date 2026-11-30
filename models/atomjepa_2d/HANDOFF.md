# HANDOFF — Chemprop-JEPA -> GRIT-JEPA (next session)

Written 2026-11-30 when the atomjepa_2d campaign was paused by Jackson.
Purpose: a fresh agent implements a **GRIT-style graph transformer** (Monroe's
backbone class — GNN-informed transformer; Jackson will supply the reference
implementation) combined with the **JEPA pretraining objective we built and
validated**, then runs the **two benchmark suites** end-to-end, autonomously.

## Jackson's thesis for this step
The MVC results showed Monroe+TabPFN3 beating every fine-tuned arm on small
data. Part is the tabular FM head (in-context fitting); part is the
**architecture**: GRIT transformers generally outperform D-MPNN message
passing. Test: JEPA objective + GRIT backbone vs JEPA objective + D-MPNN
(ours) vs published baselines, on both suites, data-matched.

## What exists and is directly reusable (all verified on disk)

### Pretraining code — ~/chemeleon-working/models/atomjepa_2d/
- `atomjepa2d/views.py` — view construction, BACKBONE-AGNOSTIC: recipe A
  (k-hop ego nets, k∈{1,3,5,10}, faithful Atom-JEPA port) + recipe B (graph-jepa
  patches) + graph-distance RPE features. GRIT takes the same inputs.
- `atomjepa2d/model.py` — JEPA2D: online encoder / EMA target (τ 0.995→1.0)
  / shallow predictor, symmetric dual-objective MSE (λ_atom/λ_sub), shuffle-targets
  control flag. The encoder is an injected `BondMessagePassing`; swap in a GRIT
  module with the same (batch)->node-features contract + a matching predictor body.
- `atomjepa2d/data.py` — byte-range-sharded SMILES IterableDataset + RIGR batch
  featurization collate (CPU 11.7k mol/s/core; on-the-fly, no cache needed).
- `atomjepa2d/train.py` — full loop: AdamW, cosine+15% warmup, wd 0.04, grad clip,
  fp16+GradScaler (Turing! bf16 emulated 4.3x slower), ckpt cadence, resume,
  RankMe/α-ReQ collapse metrics (metrics.py verbatim port), ledger hooks.
  Launcher: `scripts/run_pretrain_full.sh` (684k steps @ bs256 ≈ 25 h on RTX 6000).
- Corpus: `/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles`
  (18,935,264 = the official Uni-Mol 19M ligands, canonical/deduped, 100k valid
  held out, 0 overlap; audit.json).
- Reference repos: `~/src/atom-jepa` (3D original), `~/src/graph-jepa` (2D patch
  JEPA). HARD RULE from Jackson: **no torch_geometric/torch_sparse/torch_scatter/
  metis/networkx in runtime code** (tests may use networkx). chemprop 2.3.1 (env
  `chemeleon`, editable at ~/chemprop) is the featurizer/data substrate; PR-shaped
  extension modules live in `chemprop_ext/` (see 8 documented API gaps in STATUS.md).

### Checkpoints / archives
- Flagship encoder: `output/pretrain_joint/encoder_step684000.pt` (sha256
  f0eff53b...), archived + PROVENANCE.md at `~/Desktop/atomjepa2d_archive/`.
  Archive NEW milestones alongside (never replace).

### Benchmark suite 1 — CheMeleon (28 polaris + 30 MoleculeACE, 5 seeds)
- Driver: `evaluate.py` + `train_finetune.py` + `scripts/run_benchmark_sweep.py`
  (per-cell subprocess, resumable, sequential GPU) + `verify_sweep.py`
  (recompute from per-seed JSONs; must PASS before reporting).
- Frozen per-family recipe: `atomjepa2d_sweep_config.yaml` (H.1.4 from the
  Atom-JEPA paper). Baselines parsed from `analysis/{polaris,moleculeace}_results/*.md`.
- Leaderboard integration: `scripts/make_analysis_md.py --model <Name>` +
  `verify_analysis_md.py`, then execute `analysis/{hsd,cliffs,hsd_subset,cliffs_subset}.ipynb`
  (kernel `chemeleon`; jupyter binary from env `graph-tm`; subset notebooks =
  the 9-model published-paper pool). Extract PNGs via `scripts/export_notebook_pngs.py`.
- Result so far (D-MPNN+JEPA): polaris avg rank #1, 55W/3L vs Chemprop, tied
  CheMeleon, MACE cliff 0.766 < CheMeleon 0.773; shuffle control 50/58.

### Benchmark suite 2 — model-validation-central (Pat Walters protocol)
- Repo: `~/src/model-validation-central` (branch `atomjepa2d`), study dir
  `studies/atomjepa2d/`. Recon: `~/src/mvc-exploration/FEASIBILITY.md` (562 lines,
  authoritative run plan) + `export_predictions.py` + `smoke_evidence/`.
- Protocol: 5×5 GroupKFold over BitBIRCH-Lean clusters + 30% cluster-pure
  holdout; seeds 0xF00D+100r+f; ExpansionRx 9 + Biogen 6 endpoints; metrics
  R²/ρ/MAE per fold; Tukey HSD + fold-paired t; env `mvc`.
- Interface: predictions tree `<study>/predictions/<ds>/<method>/<unit|family>_r{r}_f{f}.csv`
  (8 cols: method,endpoint,repeat,fold,Name,SMILES,y_true,y_pred); register the arm
  in `config.py` METHODS/METHOD_LABELS/PALETTE (gated on file existence — inert
  until predictions land); score via `05_collect_metrics.py` → `06_report.py` →
  `07_summary.py`. All baseline arms (lgbm, chemprop st/mt, CheMeleon,
  Monroe+TabPFN3, published 3D atomjepa_ft) import from shipped parquet —
  **zero compute**.
- Fit driver: `scripts/mvc_finetune.py` (st + mt modes; masked Huber + Kendall
  per-family multitask; atomic CSV writes; pool-2 + watchdog launcher; ledger
  section="mvc"). mtc (LoRA+x_d) variant built, NOT run — see STATUS.md WIP note.
- Results: `models/atomjepa_2d/MVC_RESULTS.md` (tier tables + 2D-vs-3D head-to-head:
  our 2D port beats the published 3D Atom-JEPA 7/9 endpoints; Monroe owns small data).

## Suggested shape for the new arm (Jackson's call, not binding)
1. GRIT backbone as a drop-in for `model.py`'s encoder contract
   (list[str] -> node features [N, d_h] + graph pool); keep views/data/train/
   metrics as-is. Pretrain: ego recipe A, joint λ 1/1, bs 256, budget matched to
   ours (684k steps @ 175M samples = the data-matched claim; GRIT is heavier,
   measure steps/s first — the 100k-subset smoke protocol from phase B settles
   feasibility, expect multi-day on this box; patient is fine, checkpoint every
   100k and run the ckpt-axis proxy pass (phase D pattern, 35 fits ~1 h) to pick
   the sweep ckpt).
2. Eval BOTH suites, frozen recipes, 5 seeds, verify_sweep PASS, shuffle control
   pretrain arm (the --shuffle-targets flag exists), leaderboard MDs + all four
   notebooks + a new MVC arm row (name e.g. `gritjepa_st`/`_mt`).
3. Report = the same tables Jackson knows: tier table (best/tied/worse per
   dataset), per-endpoint R² vs CheMeleon/Monroe/3D-atomjepa, avg-rank + Tukey,
   cliff strata, 2D-vs-3D, mtc pending row filled if the sweep happens.

## Conventions Jackson has reinforced (non-negotiable)
- **Subagents: ONE at a time, dispatch then END THE TURN and fully block.**
  No polling, no tails, no list checks, and NO main-thread side work while a
  child runs (shared single inference box — polling starves the child).
  Long GPU runs: tracked background jobs + notify_on_complete, never nohup.
  Completion notice = only wake. On return: verify claims ON DISK (counts,
  ledger rows, hashes, recompute headline numbers) before reporting.
- **Ledger everything** (result_ledger.py JSONL; nothing claimed that isn't
  ledgered). **verify_sweep PASS before any number is reported.** Shuffled-label
  control for every claimed pretraining gain (pooled gains shuffle reproduces =
  inflation). Config-freeze per task family before full sweeps (no per-benchmark
  post-hoc selection). Hidden polaris test scored ONLY via benchmark.evaluate().
- GPU: one heavy job at a time, nvidia-smi idle-check before launches, no renice
  (Jackson manages his own load), flush logs to files, never `conda run | tee`.
- Git: branch + local commits (Hermes <hermes@local>), **never push**; Jackson
  decides pushes/PRs/portal uploads. Contribute to others' repos on branches,
  new study dirs, never rewriting published result files.
- Style: concise tables + plain-language bullets; flag honest caveats (regime
  notes, panel-composition dependence, self-reported-then-verified numbers);
  archive milestones with PROVENANCE.md alongside, never replace prior archive.
- Naming: "Chemprop-JEPA" is Jackson's conversation name for atomjepa_2d (no
  repo renames). Model dirs: ~/chemeleon-working/models/<arch>/.
- Paper PDFs >20 MB: Telegram rejects; full text cached at
  `models/atomjepa_2d/reference/atom-jepa-2610.08400-fulltext.txt`.

## Known loose ends (documented, intentionally not fixed)
- mtc arm: code WIP committed (e9acaab / fa9f39e); last observed test state
  6/10 green (test/driver contract drift); sweep never launched.
- Bio stage-2 (PCBA supervised): Phase III corpus DONE (pcba/bio2d: 1.337M
  train/159k val × 1,089 assays, strict leakage-verified); trainer code
  (supervised2d/train2/bio2d + tests) committed in 5253dd2; smoke/mini/gate
  never run. Parked by Jackson: "unlikely to close the Monroe gap."
- MVC studies/combined-head2head/ scratch dir untracked (exploratory 3D import;
  superseded by the main study dir which now carries atomjepa_ft).
- Upstream 3D Atom-JEPA Biogen per-fold predictions not shipped (3D absent
  from Biogen panel — protocol fact, noted in study config docstring).
