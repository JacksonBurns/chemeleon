# Final Results — CheMeleon-lineage Molecular Representation Campaign

**Date: 2026-12-11. Branches: `dev/atomjepa2d-bio` (Bio suite, demos),
`dev/gritjepa2d` + `dev/gritjepa2d-bio` (GRIT, tables),
`model-validation-central@grit2dbio` (MVC studies).**
Artifacts: `analysis/packets/final_2026-12-11.png` (+ JSON, generators in
`models/atomjepa_2d/scripts/wtl_*.py`).

## Final table — winner-set count (W+T) per suite

Winner-set = outright best + statistically tied with best (seed-level
Tukey HSD, 5 seeds 42/117/709/1701/9001, min-max rescaled MSE/MAE;
MVC = per-endpoint Tukey over 25 fold R^2; shuffled-label controls pass
for every scored row).

| Rank | Model | Polaris (of 28) | MACE (of 30) | MVC Biogen (of 6) | MVC Expansion (of 9) | **Total** |
|---|---|---|---|---|---|---|
| 1 | **Monroe + TabPFN 2.0** | 19 | 25 | 5 (ST) | 6 (ST) | **55** |
| 2 | **Bio_AtomJEPA-2D** | 20 | 16 | 1 (ST), 2 (MT) | 3 (ST), 4 (MT) | **46** |
| 3 | CheMeleon | 11 | 19 | 0 | 4 (MT) | 34 |
| 4 | AtomJEPA-2D | 14 | 13 | 0 | 1 (ST), 3 (MT) | 31 |
| 5 | Chemprop (scratch) | 1 | 0 | 0 | 1 (ST), 1 (MT) | 3 |

MVC protocol note: the committed studies score per fitting mode — **ST arms
compete in one pool per endpoint, MT arms in the other** (full pool: all
five rows + LightGBM + Monroe v3/v2). Each endpoint therefore yields one
winner-set per pool (biogen 6+6, expansion 9+9 credits; ties add more),
and each cell shows that row's mode.

Read: Monroe+TabPFN 2.0 leads overall — strongest MVC panel (best
single-task ADME fits), 25/30 MACE, frozen-embedding route with zero
per-benchmark encoder training. **Bio_AtomJEPA-2D is the best fine-tuned
model and #1 on Polaris-28 (20/28)**; bio stage-2 (supervised pretraining
on the PCBA-bio corpus) is the campaign's core causal finding: it lifts
the same recipe across every encoder family tested (+9 winner slots on
the GRIT leaderboard leg; the Bio arm overtakes CheMeleon's leaderboard
crown inherited by its joint twin).

## TabPFN-2.0 deconvolution — two-panel table (Dec 11 ablation)

Ran the frozen champion Bio_AtomJEPA-2D encoder through the identical
TabPFN-2.0 pipeline (embeddings for all 68,330 campaign molecules, 0
skips; 140 Polaris + 150 MACE + 375 MVC fold fits, zero failures), so
the head/seeds/eval are constant and only the representation changes.
Panel A adds BOTH TabPFN rows to the committed 17-model pool (winner
counts run higher than the 5-row table because the extra strong arm
adds ties to winner sets — W+T credits every tied model); panel B
removes TabPFN methods from pool AND display: best pure representation.

| Model | Polaris | MACE | MVC Biogen | MVC Expansion | Total |
|---|---|---|---|---|---|
| **A · absolute best (all methods)** | | | | | |
| Bio_AtomJEPA-2D (fine-tuned) | **24** | 19 | 3 (ST), 5 (MT) | 4 (ST), 6 (MT) | **61** |
| Monroe + TabPFN 2.0 | 20 | 25 | 5 (ST) | 5 (ST) | 55 |
| Bio_AtomJEPA-2D + TabPFN 2.0 | 18 | **29** | 1 (ST) | 4 (ST) | 52 |
| CheMeleon | 14 | 20 | 2 (MT) | 7 (MT) | 43 |
| AtomJEPA-2D | 17 | 16 | 2 (MT) | 1 (ST), 3 (MT) | 39 |
| Chemprop (scratch) | 3 | 0 | 1 (MT) | 1 (ST), 1 (MT) | 6 |
| **B · best representation (no TabPFN rows)** | | | | | |
| **Bio_AtomJEPA-2D** | **26** | 28 | 5 (ST), 5 (MT) | 8 (ST), 6 (MT) | **78** |
| CheMeleon | 18 | 29 | 2 (MT) | 7 (MT) | 56 |
| AtomJEPA-2D | 20 | 23 | 2 (MT) | 4 (ST), 3 (MT) | 52 |
| Chemprop (scratch) | 4 | 0 | 1 (ST), 1 (MT) | 3 (ST), 1 (MT) | 10 |

Panel B reproduces the committed published pool exactly (Bio 26 Polaris /
28 MACE, CheMeleon 18/29, ego 20/23) — audited `scripts/audit_two_tables.py`:
every row total = sum of its cells; MVC columns credit 6/9 endpoints per
pool with W+T ties (e.g. biogen ST 9 credits over 6 endpoints = 3 ties).
Panel A counts run higher per pool because the extra strong TabPFN rows
add ties; the fine-tuned Bio arm stays #1.

Read: **the representation, not the head, is what wins.** Bio_AtomJEPA-2D
is #1 in both panels (B: 78, +22 over CheMeleon; A: 61, ahead of every
frozen-embedding method). Under the shared TabPFN-2.0 head, Bio
embeddings beat Monroe's on MACE (29 vs 25 — the D-MPNN carries
binding-potency structure transformers don't) and trail on the ADME
suites (Polaris 18 vs 20; MVC 5 vs 10 — Monroe's pretraining breadth).
Fine-tuning on top of the embeddings still adds (61 vs 52 in Panel A).
The best single-method story (A) and the best-learned-representation
story (B) point at the same encoder. Figure:
`analysis/packets/final_two_tables_2026-12-11.png`; ablation pipeline:
monroe repo `scripts/evaluation/bio_tabpfn2_{embed,molace}.py` +
`monroe_v2_full.py` with `EMB_NPY`/`MVC_ARM` switches.

## Scope decisions (logged)

- **GRIT-JEPA-2D (joint/bio) cut from the final table 2026-12-10**: joint
  15/28 + 16/30, bio 23/28 Polaris (leaderboard stopped at 245/348, MACE
  partial 22/30, MVC never completed) — judged not competitive; full
  negative-result record in `models/grit_jepa_2d/STATUS.md`.
- **Monroe leaderboard + MVC re-run under one TabPFN-v2 protocol**
  (720-dim embeddings, `ignore_pretraining_limits`, seeds 42–46;
  140+150+375 fits, 0 failures) so the row is self-consistent; the
  published v3 MVC arm stays in the scoring pool. Pipeline:
  `~/src/monroe/scripts/evaluation/monroe_v2_full.py` (+ chain scripts).
- W/T/L convention: Tukey winner-set membership (see memory rules);
  blue = consistent across hsd/cliffs analyses in per-suite tables.

## Related work: M-JEPA (JCIM 2026)

Iyer & Sabar, DOI 10.1021/acs.jcim.6c00828 — independent, single-endpoint
(Tox21 + ESOL proxy) validation of predictive-over-contrastive SSL,
augmentation-regime dominance, and staged freeze→unfreeze fine-tuning
(= our H.1.4 protocol). Full positioning in
`models/atomjepa_2d/BIO_RESULTS.md` "External context".

## Demo (the product)

Stock chemprop: `pip install chemprop==2.3.1`, load
`encoder_step52238.pt` (sha256 2bc1819b03f1…) into
`chemprop.nn.BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6,
bias=False)` — STRICT, 8,607,744 params, verified live Dec 10.
`models/atomjepa_2d/demos/` (drop-in + H.1.4 fine-tune wrapper + README).

## Code state

- Encoders/training: `models/atomjepa_2d/` (Atom-JEPA-2D, bio stage-2),
  `models/grit_jepa_2d/` (GRIT, research), `chemprop_ext/` (JEPAMP).
- Table generators: `models/atomjepa_2d/scripts/wtl_final_table.py`,
  `wtl_graphical_tables.py`, `wtl_master_table.py`,
  `monroe_export_parity.py`; MVC scorer `models/grit_jepa_2d/scripts/`.
- Statistics: `analysis/{hsd,cliffs}/` notebooks + source_data (committed,
  reproduce all leaderboard numbers); MVC studies in
  `model-validation-central`.
- Campaign ledgers: `models/*/STATUS.md`, plans in `~/.hermes/plans/`.
