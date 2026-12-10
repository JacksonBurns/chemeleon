# Bio D-MPNN (Chemprop-JEPA-BIO) — Phase 4 results digest

**Model:** the Atom-JEPA-2D encoder (chemprop D-MPNN, d_h 2048 / depth 6 /
RIGR features) given a **stage-2 on PCBA-bio2d** (1,337,298 molecules × 1,089
PCBA assay labels, 10 epochs = 52,238 steps, JEPA + 10×UW-focal objective,
seed 42, init from the joint encoder_step684000.pt). Checkpoint
`output/pretrain_bio_full/encoder_step52238.pt`, sha256 `2bc1819b…af61`.
Everything downstream (frozen H.1.4 fine-tune recipe, seeds 42/117/709/1701/
9001, 58-benchmark suite, ledger, verify) is byte-identical to the ego
Atom-JEPA-2D campaign — **the only change is the encoder**.

Sweep: 348/348 cells, 0 failures, `verify_sweep` PASS (Estes
`output/finetune/leaderboard_pretrained`, local mirror
`output/finetune_bio/leaderboard_pretrained`).

## Leaderboard integration (executed notebooks, 2026-12-04)

| suite | pool | statistic | Bio | reference |
|---|---|---|---|---|
| polaris (hsd.ipynb) | 17 models × 28 benchmarks | Friedman χ² | **200.63, p = 5.9e-34** | — |
| | | Nemenyi CD (α=.05) | 2.65 | — |
| | | avg rank (1 = best) | **3.71 — #1 in pool** | ego 5.07 · CheMeleon 5.29 · minimol 6.46 · Chemprop 11.07 |
| | | vs CheMeleon (Nemenyi) | −1.57, inside CD = **tied** | (fastprop and below are outside CD) |
| | | Tukey winner-set count | **26/28 = 92.9%** (top of pool) | ego 71.4% · CheMeleon 64.3% · Chemprop 14.3% |
| MACE (cliffs.ipynb) | 16 models × 30 targets | Friedman χ² | **361.55, p = 8.0e-68** | — |
| | | Nemenyi CD | 2.41 | — |
| | | avg rank | **3.17 — #2** | CheMeleon 2.50 (#1, diff 0.67 inside CD = tied) · ego 3.33 |
| | | cliff RMSE (mean over 30) | **0.759 — best in pool** | CheMeleon 0.7645 · ego 0.7663 · Chemprop 0.8955 |
| | | noncliff RMSE | 0.622 | CheMeleon 0.6135 |
| | | nonsignificant-vs-best | 3/30 = 10% | CheMeleon 10% · ego 0% |
| pooled 58 (digest script) | 16 models in both suites | avg rank | **3.31 — #1** | CheMeleon 4.00 · ego 4.16 · minimol 5.71 |

W/T/L across all 58 benchmarks (mean-of-seeds, direction-normalized;
`scripts/bio_digest_stats.py`):

| opponent | W | T | L |
|---|---|---|---|
| CheMeleon | 34 | 0 | 24 |
| Chemprop | 57 | 0 | 1 |
| ego Atom-JEPA-2D | 40 | 0 | 18 |
| RF_Morgan | 45 | 0 | 13 |
| minimol | 45 | 0 | 13 |
| fastprop | 51 | 0 | 7 |

Largest single gains (vs ego, from the sweep winloss): pkis2-reg MSE
−51 / −44 / −8; rppb +0.17 pearsonr; pgp / ames adjacent modest.

## Shuffle-control verdict

The pre-registered control is decisive: **the eval run beats the shuffled-42
control on 58/58 benchmarks** (polaris 28 + MACE 30; per-benchmark main
metric; `scripts/bio_digest_stats.py`, from
`results_*_pretrained[_shuffled].json`). Pooled gains are therefore gated by
real bio-pretraining signal, not label-noise exploitation — every headline
number above sits on top of that control.

## Caveats (read these before quoting)

1. **Gate FAIL + override.** The pre-registered mini-gate (5,000 steps, 6
   proxies, >2σ rule) **failed (1/6)** on 2026-12-03. Jackson explicitly
   authorized launching the full stage-2 and the benchmarking anyway
   (commit `b84b916`). Everything here is *post-override exploratory*
   evidence, not a pre-registered pass.
2. **Margin over ego is inside the noise.** polaris avg-rank 3.71 vs ego
   5.07 (diff 1.36 < CD 2.65); MACE 3.17 vs 3.33. The Nemenyi reading is a
   **tie with both ego and CheMeleon** on each suite. The W/T/L record
   (40/0/18 vs ego) is the sharper signal; pooled rank #1 is suggestive, not
   significant.
3. **Single-sweep provenance.** One sweep dir, one stage-2 run (seed 42
   pretrain), no stage-2 seed replicates; the 5-seed variance is
   fine-tuning-only. A stage-2 seed axis would price the pretraining
   variance and has not been run.
4. **Selection context.** Pool-composition dependent (17-model polaris,
   16-model MACE — RF_Morgan_Physchem is polaris-only); the MVC 5×5
   cluster-CV suite (arms `bio2d_st` / `bio2d_mt`, Pat Walters protocol)
   is the independent replication in flight — see STATUS.md Phase 4.

## Files

- `analysis/polaris_results/Bio_AtomJEPA_2D.md`,
  `analysis/moleculeace_results/Bio_AtomJEPA_2D.md` (results_dict format,
  parse-verify PASS: 140 + 300 rows, 5 seed blocks, canonical lists complete)
- `analysis/hsd.ipynb` + `analysis/hsd/` and `analysis/cliffs.ipynb` +
  `analysis/cliffs/` re-executed with Bio in the pool (outputs committed)
- `models/atomjepa_2d/scripts/{make_analysis_md,verify_analysis_md,bio_digest_stats}.py`
- sweep: `models/atomjepa_2d/output/finetune_bio/leaderboard_pretrained/`
  (mirror; canonical copy on Estes)

## External context: M-JEPA (JCIM 2026) — positioning & citation

Iyer, S.; Sabar, S. **M-JEPA: Joint Predictive Masked Autoencoders
Enable Robust Molecular Property Prediction with Minimal Labels.**
*J. Chem. Inf. Model.* **2026**. DOI: 10.1021/acs.jcim.6c00828.

Independent, protocol-rigorous support for the same intervention family
we run at scale: (i) **predictive SSL > contrastive SSL** (compute-matched
InfoNCE control; ESOL RMSE 2.12 vs 3.75, paired Wilcoxon p=2.4e-4) —
matches our atom- and graph-level JEPA arms being predictive; (ii)
**augmentation regime dominates objective micro-tuning** (~1.6 RMSE swing)
— the reason our arms are frozen-protocol; (iii) **staged hybrid
fine-tuning** (15 ep frozen → top-2 layers → full FT, Tox21 0.561→0.609)
is structurally our H.1.4 recipe (10 ep frozen → full FT), so our numbers
use the protocol they identify as best.

**Contrast (our delta):** scale & breadth — 73 endpoints (Polaris-28,
MACE-30, MVC-15) vs their 1 (Tox21) + ESOL proxy; 4.4M-molecule pretrain
vs 10M ZINC single-objective; shuffled-label controls and 5-seed Tukey
pools vs paired-Wilcoxon on a single benchmark. Our 2×2 {joint,bio} ×
{atom (Atom-JEPA-2D), graph (GRIT-JEPA-2D)} design also settles the
granularity question their single-arm design leaves open, and our
graph-level arm is a documented *negative* at scale (15/28, 16/30) —
the answer to their "other endpoints" future-work. Their absolute
Tox21 ~0.61 sits far under our pool's tox-endpoint performance
(ames/dili/herg 0.75–0.95), consistent with our full-pool pretraining
+ bio-stage pipeline. Axes they add that we should adopt for release:
**calibration (ECE)** and **compute-matched controls** as standard.
Repo: https://github.com/Kar488/M-JEPA
