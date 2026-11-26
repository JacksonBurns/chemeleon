# Atom-JEPA 2D Research Campaign — Findings, Dead Ends, and Open Ideas

Concluded 2026-11-26. Branch `dev/atomjepa2d` (this file is the capstone;
phases A–F history in `STATUS.md`, per-phase commits 8252402..HEAD).
Campaign goal (Jackson): *Atom-JEPA (arXiv 2610.08400) went to 3D too fast;
the JEPA objective is native to 2D bond graphs.* Port the objective, swap
the EquiformerV3 backbone for chemprop's D-MPNN, pretrain on the identical
Uni-Mol corpus, benchmark on CheMeleon's canonical suites (28 Polaris +
30 MoleculeACE, 5 seeds 42/117/709/1701/9001) — **data-matched** against
CheMeleon (same 18.9M corpus, ~same 175M-sample budget).

## Thesis result — the 2D port works, and it is gated

**Model:** D-MPNN (`BondMessagePassing`, RIGR featurizer d_v=52/d_e=2,
d_h 2048, depth 6, MeanAggregation) pretrained with the Atom-JEPA ego-view
joint objective (λ_atom=λ_sub=1, EMA target τ 0.995→1.0), 684k steps × 256
= 175.1M samples ≈ 9.2 epochs over the 18,935,264-molecule canonical Uni-Mol
train split (official 100k valid excluded, zero overlap). Fine-tune: frozen
`encoder_step684000.pt` + paper H.1.4 recipe
(`atomjepa2d_sweep_config.yaml`).

| axis | result |
|---|---|
| vs Chemprop (same backbone, from scratch) | **55 W / 3 L** of 58 (25/28 polaris, 30/30 MACE) |
| vs CheMeleon (3D + descriptors pretrain) | **27 W / 31 L** (13/15 polaris, 14/16 MACE) — parity |
| MoleculeACE aggregate RMSE | overall **0.673** (CheMeleon 0.668, Chemprop 0.827, RF-Morgan 0.694); **cliff 0.766 — beats CheMeleon's 0.773** (Chemprop 0.891); noncliff 0.621 |
| Shuffled-target control (identical protocol, `pretrain_shuffle`) | joint beats shuffle **50/58** benchmarks, **37 unanimous 5/5 seeds**, mean Δquality +0.649 (polaris +1.32, MACE +0.023; MACE 0.673 vs 0.696, cliff +0.024, noncliff +0.025) |
| Inflation gate | **47/55 (85.5%)** of the Chemprop wins and **26/27 (96.3%)** of the CheMeleon wins survive the shuffled control (gated by real pretraining signal) |
| Leaderboard (this campaign, executed notebooks) | Polaris avg rank **4.32/16 = #1** (CheMeleon 4.57, CD 2.49 → tied); MACE avg rank **2.73/15 = #2** (behind CheMeleon 2.20, CD 2.26 → tied); Tukey winner sets **25/28 polaris + 26/30 MACE**; 0/30 nonsignificant cliff gaps (best-in-pool). `analysis/{hsd,cliffs}.ipynb`, digest `output/sweep_joint_full/stats_digest.md` |

Read: on a pure-2D graph featurization — no 3D coordinates, no descriptors,
no fingerprints — the JEPA objective beats vanilla Chemprop almost everywhere
and reaches statistical parity with CheMeleon, and the shuffled control proves
the pretraining (not the recipe) carries most of the headline wins.

## What WORKED (keep these)

1. **Data-matched 2D swap.** Same corpus, same sample budget, backbone swap
   EquiformerV3→D-MPNN, node-features→RIGR, centroid query→hop-RPE. The
   objective transfers; the 3D machinery was not load-bearing for ADMET.
2. **EMA stability without VICReg.** The paper ships vicreg weights 0.0; the
   EMA target (τ 0.995→1.0 linear, `_foreach` verbatim port) is the sole
   collapse guard and held: RankMe 18.9→**240.96** and α-ReQ 6.2→**7.06** at
   684k over 175M samples, skip rate 0.0, zero collapse events.
3. **RankMe monitoring vindicated the 684k checkpoint (hypothesis for
   Jackson).** The pretraining train loss bottomed at 8.05e-4 @ step 144.8k
   and rose to 5.41e-3 @ 684k — suspected corpus-level overfitting. The
   ckpt-axis probe (phase D: 5 proxies × all 7 checkpoints, 35 cells, 0
   crashes) **falsified it**: 0/5 proxies degrade with pretraining length
   (all quality-signed Spearman ρ > 0, +0.14..+0.93); late window (600k/684k)
   beats early (100k/200k) 2.80 vs 4.80 mean rank; 684k best mean rank 2.00.
   Hypothesis for the rising loss: as τ→1.0 the EMA target freezes into the
   representation of a moving online encoder on a 18.9M-molecule corpus seen
   9 times — the MSE is against **drifting targets** (target drift), not
   memorization of labels; representation rank (RankMe keeps rising) and
   downstream transfer both keep improving. Train-loss curves under EMA
   self-distillation are not an early-stopping signal; **RankMe + a ckpt-axis
   transfer probe is.**
4. **Ledger + control discipline.** 648 ledger rows (290 joint + 290 shuffle
   + 35 ckpt-axis + 20 shoot-out + proxies + corpus/pretrain); `verify_sweep`
   PASS on every sweep (aggregate==per-seed JSON 1e-9); shuffle arm runs the
   EXACT frozen config — a parameterized one-line launch
   (`CKPT=... TAG=shuffle_full OUT=... bash scripts/run_sweep_joint_full.sh`).
5. **fp16 on Turing.** The RTX 6000 has no native bf16 MMA (emulated, 4.3×
   slower); fp16 + GradScaler ran 175M samples in ~23 h at 8.25 steps/s, peak
   6.4 GB, identical trajectory to bf16, zero overflows.

## Mini shoot-out (phase E, 20k-step budget — view/objective design space)

4 arms × 5 proxies × seed 42 (val convention: cls AUROC, reg MAE), all arms
pretrained at the matched mini budget (100k mols × 20k steps, `encoder_step20000.pt`):

| arm | view recipe | objective | mean rank |
|---|---|---|---|
| **minib** | **patch views (graph-JEPA recipe B)** | joint | **1.60** |
| mini_atomonly | ego (paper recipe A) | atom-only | 2.20 |
| mini_subonly | ego | sub-only | 3.00 |
| mini_jointA | ego (paper-faithful) | joint | 3.20 |

* **Patch views beat ego views at small scale** (1.60 vs 3.20; minib wins
  dili/bbb/solu, jointA wins herg/lipo). Mechanism guess: random-patch
  masking gives many more context/target partitions per molecule than
  anchor-ego balls, i.e. more gradient signal per sample when the encoder
  is still weak.
* **Single-objective ordering at small scale: atom-only (2.20) > sub-only
  (3.00) ≥ joint-A (3.20)** — the paper's joint-objective advantage did NOT
  materialize at 20k steps (jointA vs atom-only head-to-head 1/0/4). This
  matches the direction of the paper's own 130k-QM9-scale ablation (joint
  helps at large scale): **the joint objective is scale-dependent**; the
  per-atom prediction task alone carries the small-budget regime. Caveats:
  seed 42 only, n=1/proxy, 34× under the full pretrain — a design-space
  probe, not a leaderboard claim.
* The full sweep kept recipe-A joint `encoder_step684000.pt` (phase-D
  validated) per task spec — the shoot-out is recorded, config UNCHANGED.

## Dead ends / negatives (name them; don't re-try blind)

1. **pkis2-kit-wt-reg-v2: pretraining is a genuine NEGATIVE.** Joint arm
   MSE 845.08 vs shuffled arm 797.14 → **Δ = −47.94, 5/5 seeds** (worst
   bottom-5 row in `output/sweep_shuffle_full/shuffle_vs_joint.md`; also
   pkis2-kit-wt-cls −0.025 pr_auc 0/5). The pretraining actively hurts this
   task vs its own label-permuted twin. Family pattern: the kit regression
   joins the **126k-molecule pkis2 descriptor-heavy family** where the
   leaderboard is topped by descriptor-heavy models (kit-reg: CheMeleon
   832.2 and RF-Morgan 866.4 vs our 845.1 — we beat RF-Morgan, lose to
   CheMeleon; ret-reg: CheMeleon 664.3, minimol 688.7, RF-Morgan 700.8
   vs our 711.3). 2D message passing on
   the kinase KIT assay family transfers worse than no pretraining at all —
   likely corpus-domain mismatch (Uni-Mol is ZINC-like drugliks; pkis2
   actives are kinase chemotypes; the RIGR features are resonance-invariant
   and prune exactly the chemotype-detail descriptors reward on this task).
2. **ames and the CHEMBL2034/219/233/234/236 MACE wins are inflation.**
   All 8 reproduce under shuffled targets (ames Δjoint−shuffle −0.0015, 2/3
   seeds) — they are recipe wins, not pretraining wins, and must be labeled
   as such in any paper text. Same for pkis2-kit-cls/reg vs baselines.
3. **L2-SP (paper Table 30 λ=1e-5) not implemented** — recorded simplification;
   encoder lr 5e-5 + 10-epoch freeze is the drift guard we shipped.
4. **bf16 on this GPU is a dead end** (Turing emulation, ~100 h projected
   full pretrain) — fp16+GradScaler is the box's fast path.

## Open ideas (ranked by expected payoff, evidence-linked)

1. **Patch views (recipe B) at full scale** — the mini shoot-out ranks it
   best (1.60 vs 3.20) and it is untested at 18.9M. The obvious follow-up:
   `--p-recipe-b 1.0` full pretrain, ckpt-axis + shuffle control, same
   frozen sweep. If the mini ordering holds at scale, this closes most of
   the remaining gap to CheMeleon; if not, the mini/interaction story is
   itself publishable.
2. **Recipe-A/B hybrid masking** — per-batch mixture p∈(0,1) of ego and
   patch partitions (both view functions already exist in `views.py`);
   cheap ablation of #1's mechanism (partition diversity vs ball structure).
3. **Uni-Mol2-scale 2D pretrain** — the Uni-Mol v2 corpus is ~47M; the
   objective is compute-hungry EMA self-distillation (no-collapse evidence
   at 175M samples), and the joint objective's scale-dependence (above)
   says more data is the lever the paper's ablations point at.
4. **chemprop PR integration** — the campaign's modules are PR-shaped; 8
   API gaps from phase C to upstream: (1) `MessagePassingRegistry` missing
   in 2.3.1; (2) no Huber in `LossFunctionRegistry` (torchmetrics 1.9 has
   none for regression); (3) no EMA support (Trainer/callbacks/MPNN);
   (4) no `MolGraphDatamodule` (working path is
   `CuikmolmakerDataset`+`build_dataloader`); (5) polaris 0.13 exposes no
   validation split (`get_train_test_split` only — framework note, carve
   10% seeded val); (6) `MPNN.configure_optimizers` hardcodes Adam +
   NoamLike — expose optimizer="adamw" + scheduler knobs; (7) no encoder
   freezing / per-group lr — promote `EncoderFreezeCallback` +
   `head_lr_mult` to model args; (8) `MPNN.__init__` hparams round-trip
   collision on `max_lr` (subclass rename breaks
   `load_from_checkpoint`) — store canonical names.
5. **Combine with CheMeleon-style descriptors for the descriptor-heavy
   pkis2 tasks** — the one family where we lose to CheMeleon by a lot
   (ret 711 vs 664, kit 845 vs 832) and where pretraining is net-negative
   (kit) is exactly the family where the leaderboard is descriptor-driven
   (RF-Mordred beats RF-Morgan there). A concat-encoder descriptor block
   (DESIGN.md's "no x_d block" decision) attacks the known loss mode;
   the 3D conformer route (CheMeleon's other lever) is open-ended GPU cost.

## Exact reproduction recipe (per phase)

```bash
cd ~/chemeleon-working/models/atomjepa_2d
PY=/home/jackson/miniforge3/envs/chemeleon/bin/python

# PHASE A — corpus (CPU, ~20 min; needs lmdb)
$PY scripts/extract_valid_lmdb.py
$PY scripts/build_corpus.py --stage all          # audit.json, coverage+leak asserts
$PY scripts/rigr_audit.py --sample 10000 --reps 3

# PHASE B — pretraining (GPU ~23 h fp16; shuffle twin with --shuffle-targets)
nohup scripts/run_pretrain_full.sh > output/pretrain_joint_console.log 2>&1 &
nohup scripts/run_pretrain_shuffle.sh > output/pretrain_shuffle_console.log 2>&1 &

# PHASE C — proxies + config freeze
CKPT=output/pretrain_joint/encoder_step684000.pt OUT=output/finetune/proxies_full \
  TAG=proxies_full bash scripts/finetune_proxy.sh 42

# PHASE D — checkpoint axis (GPU ~45 min)
bash scripts/ckpt_axis_proxy.sh
$PY scripts/summarize_ckpt_axis.py

# PHASE E — mini shoot-out (GPU ~1 h) + full joint sweep (GPU ~9.3 h)
conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
  --data /media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles \
  --smiles-limit 100000 --steps 20000 --batch-size 256 --lr 4.84e-4 --seed 42 \
  --dtype fp16 --p-recipe-b 0.0 --lambda-atom 1.0 --lambda-sub 1.0 \
  --ckpt-every 20000 --num-workers 8 --outdir output/mini_jointA --run-name mini_jointA
bash scripts/mini_shootout_proxy.sh && $PY scripts/summarize_mini_shootout.py
bash scripts/run_sweep_joint_full.sh
$PY scripts/verify_sweep.py output/sweep_joint_full polaris pretrained joint_full
$PY scripts/verify_sweep.py output/sweep_joint_full moleculeace pretrained joint_full
$PY scripts/make_phase_e_summary.py               # summary.md + winloss.json

# PHASE F — shuffle control (GPU ~10 h)
CKPT=output/pretrain_shuffle/encoder_step684000.pt TAG=shuffle_full \
  OUT=output/sweep_shuffle_full bash scripts/run_sweep_joint_full.sh
$PY scripts/verify_sweep.py output/sweep_shuffle_full polaris pretrained shuffle_full
$PY scripts/verify_sweep.py output/sweep_shuffle_full moleculeace pretrained shuffle_full
$PY scripts/compare_shuffle_vs_joint.py output/sweep_joint_full output/sweep_shuffle_full

# LEADERBOARD — md emission + parse verify (CPU)
PROV="provenance: Atom-JEPA 2D JOINT sweep (...), ckpt encoder_step684000.pt, \
commit f1e8121, seeds 42/117/709/1701/9001, date 2026-11-26"
$PY scripts/make_analysis_md.py output/sweep_joint_full polaris \
  ../../analysis/polaris_results/AtomJEPA_2D.md --impl pretrained "$PROV"
$PY scripts/make_analysis_md.py output/sweep_joint_full moleculeace \
  ../../analysis/moleculeace_results/AtomJEPA_2D.md --impl pretrained "$PROV"
$PY scripts/verify_analysis_md.py polaris moleculeace --model AtomJEPA_2D

# STATS — notebooks (CPU, ~4 min)
cd ../../analysis
/home/jackson/miniforge3/envs/chemeleon/bin/jupyter nbconvert --to notebook \
  --execute --inplace --ExecutePreprocessor.kernel_name=chemeleon hsd.ipynb
/home/jackson/miniforge3/envs/chemeleon/bin/jupyter nbconvert --to notebook \
  --execute --inplace --ExecutePreprocessor.kernel_name=chemeleon cliffs.ipynb

# TESTS
cd ../models/atomjepa_2d && $PY -m pytest -q tests/
```

## Practical notes for resuming

- Env `chemeleon` for everything (chemprop 2.3.1 + polaris 0.13 + torch
  2.14/cu130); corpus at `/media/jackson/pciedisk/unimol/unimol_2d/`
  (train_canonical.smiles 18,935,264 lines, sorted).
- polaris 0.13.0: `po.load_benchmark('owner/slug')` crashes on 2-segment
  paths (hub-client signature drift) — metadata loads in
  `make_analysis_md.py` use `PolarisHubClient().get_benchmark(owner, slug)`;
  `target_cols` is a set.
- One GPU job at a time; sweep driver gates on nvidia-smi headroom
  (`--max-gpu-used-mib`); every sweep is resumable (per_seed scan) and
  ledgered. Jupyter kernel `chemeleon` lives at
  `~/.local/share/jupyter/kernels/chemeleon` (written this phase).
- Checkpoints `encoder_step<N>.pt` load `strict=True` into a bare chemprop
  `BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)` —
  state_dict identity is tested, keep it for the PR.
- Test suite: see STATUS footer; leaderboard rows are the published numbers
  (scores come from per-seed JSONs, never recomputed).
