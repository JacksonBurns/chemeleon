# GraphTM Research Campaign — Findings, Dead Ends, and Open Ideas

Concluded 2026-11-22. Branch `dev/tsetlin` (this file is the capstone).
Campaign goal: evaluate the Graph Tsetlin Machine (arXiv:2507.14874) as a
baseline on the CheMeleon benchmark suites (28 Polaris + 30 MoleculeACE,
5 seeds: 42/117/709/1701/9001).

## Final state of the art we built

| Model | Path | Hidden-test standing |
|---|---|---|
| Single-stage CUDA GraphTM (cls + RTM-ported reg head) | `graph_tm_single.py` | last place both suites (avg rank 14.86/15 polaris, 13.93/14 MACE) |
| **Two-stage GraphTM** (frozen GraphTM → clause-firing vector → ridge/logistic) | `two_stage.py`, `--impl two-stage` | polaris 13.75, MACE 13.07; beats single-stage 55/58; wins bioavailability (0.652 > CheMeleon 0.579), ties RF-Morgan on bbb (0.863 vs 0.867) |
| **GCTM** (graph→adjacency/feature grid → ConvolutionalTM, CPU) | `gctm.py`, `--impl gctm` | dev-proxy classification wins over 2s: DILI 0.845/0.839 (+0.12 dev), herg 0.851/0.825; regression loses (grid caps prune atom-count signal) |

Config of record: `twostage_sweep_config.yaml` (frozen per-family: cls
rich,xtra1/2000cl/d2/logistic/full-binary; polaris-reg +gnode/24thr/ridge;
molace-reg rich/T1000/ridge). Sweep data: `output/benchmark_{polaris,moleculeace}_2s/`,
analysis leaderboards in `analysis/{polaris,moleculeace}_results/GraphTM.md`
+ `analysis/graph_tm_statistical_digest.md`.

## What WORKED (keep these)

1. **RTM threshold-decomposition port** (commit `95f5611`). The naive single
   vote-sum regression head mean-collapsed (vote floor at Σ|w|). Faithful
   port of pyTsetlinMachine `RegressionTsetlinMachine` semantics — K=16 hinge
   outputs (y−τj)⁺, per-threshold clause banks, signed bounded ±1 weights,
   per-bank clip [0, T−τj], ρ-shrinkage rank calibration — fixed it. All
   regression gates beat mean-baseline AND shuffled control.
2. **CUDA grid/IMA fix** (commit `0020cac` era, `CAPACITY_REPORT.md`). Root
   cause: curand state pool = SMs×1024 slots (73,728) vs launch grid
   106,496 threads → 31% of threads OOB on EVERY launch (upstream bug;
   compute-sanitizer: 7,186 errors at `prepare+0x60`). Fixed: grid clamp +
   per-fit exact buffer sizing. Scale is now unlimited (10k clauses stable,
   sanitizer 0 errors, VRAM 1.2 GB peak).
3. **Two-stage split (representation → linear readout)**. The single biggest
   performance lever found. Frozen GraphTM clause-firing vector + Ridge
   (reg) / logistic (cls) beats single-stage on 55/58 benchmarks, and the
   shuffled-stage2 control passes on every win. Mechanism: the linear head
   restores *magnitude weighting* of patterns that the TM's clipped ±1
   signed vote-sum structurally cannot express.
4. **Feature presets + gnode hub** (`molecule_graph.py`: basic/rich/xtra1/
   xtra2/ringsz/bondx/gnode). Rich symbols consistently help (logD is
   fragment-additive; Z/DEG/H alphabet can't express it). Virtual global
   hub node is sanitizer-clean at d4/d5 and helps some cells.
5. **Ledger discipline**: every fit recorded (`output/ledger/runs.jsonl`,
   ~1,600 rows) + per-seed JSONs + `verify_sweep.py` re-averification.
   Full audit trail; negative results documented as commits too.

## What DID NOT work (dead ends — don't re-try without new information)

1. **Clause scaling alone.** 1,000 → 10,000 clauses (10×, fully stable):
   avg rank moved 14.41 → 14.86 (polaris), 13.87 → 13.93 (MACE). Capacity is
   NOT the bottleneck; the clause language is.
2. **Hyperparameter search.** 296 trials across two campaigns (hpopt,
   hpopt2): gains bounded at +0.05–0.08 AUC / 1.5–8% MAE on proxies,
   rank-level movement ≈ 0. Two kernel facts discovered: `s=0.2` is
   structurally invalid (1/s > 1 kernel assert), and **`s_norm` is a no-op
   dim in the reference kernels** (S_NORM #defined, never read).
3. **TM2 second-stage Tsetlin Machine head.** Loses on every proxy
   (0.33–0.64 AUC, 2.2–3.5 MAE) vs the linear readout on the same features.
   A TM stacking on TM features does not help; a regression does.
4. **Proxy-selection overfit.** depth-4 + gnode cells that won proxies
   (dili dev 0.789) lost on hidden test (0.738 vs single-stage 0.830
   seed-42). Rule learned: freeze ONE simple config per family (d2, gnode
   off unless validated), select on proxies at 2+ seeds, expect transfer
   attrition. Paired rule (same stage-1 fit for 1s vs 2s comparison) added
   in the 2s sweep — that config transfers.
5. **GCTM for regression.** ConvTM-firing → ridge cannot match CUDA
   GraphTM stage-1; and square-grid atom caps (32–128) prune exactly the
   molecule-size/magnitude signal lipo/solu need. GCTM is a classification
   tool in its current form.

## The diagnosis (why GraphTM trails the leaderboard)

Benchmarks here reward **magnitudes and counts of substructures**
(RF-Morgan = count FP, RF-Mordred = descriptors, CheMeleon = descriptor
pretraining). A TM clause asserts **existence of a local categorical
pattern**. The two-stage linear readout patches this partially (weights
= magnitudes over patterns) and is the reason 2s moved from 15th to mid-
table. Remaining gap to CheMeleon/RF-Morgan concentrates in data-rich
classification (pkis2-ret, pgp, ames: −0.13 to −0.17 AUC) and high-capacity
MACE regression (RMSE gap 0.12–0.4; 0/30 Tukey winner sets). Notably,
GraphTM is the ONLY model in the pool whose cliff-vs-noncliff gaps are
mostly nonsignificant (43%): its weakness is uniform low skill, not
SAR-cliff collapse — it is genuinely a rule-extraction machine.

## Open ideas (ranked by expected payoff, evidence-linked)

1. **GCTM hidden-test pilots (dili, herg, bbb, pkis2-cls, ames)** —
   `scripts/gctm_pilot.py` is wired. Dev margins (+0.12 AUC dili, both
   seeds) clear the proxy-transfer bar that killed d4·gnode cells; run at
   3+ seeds, freeze per-family config first. If ~half the dev delta
   transfers, DILI lands in RF-Morgan territory (0.87+) — first winner-set
   candidate.
2. **Hybrid ensemble: GCTM(cls) + 2sCUDA(reg)** — take per-family best of
   {GCTM, 2sCUDA, 1sCUDA} per task type with 2-seed dev selection;
   cheap, uses only validated components.
3. **Magnitude-preserving grid for GCTM regression** — no atom cap for a
   dedicated molecule-level feature block (thermometer MW, heavy-atom
   count, TPSA, rotatable bonds rows repeated across the grid width).
   Directly attacks the observed regression loss mode.
4. **Graph-structured convolution (true GCN-TM)** — replace adjacency-grid
   windows with the GraphTsetlinMachine message-passing kernels themselves
   as the "convolution" (clauses over depth-d messages at the hub node),
   i.e., a GCTM native to the graph, no grid rasterization. Harder CUDA
   work; the message machinery + bank routing from the rtm port exist.
5. **Pretraining the stage-1 GraphTM** (foundation-model angle, CheMeleon-
   style: masked feature/edge prediction on ~10M Mordred ZINC) then freeze
   → linear readout. All our models are from-scratch on 126–5,900
   molecules; the leaderboard's top models are pretrained. Biggest
   structural asymmetry remaining.
6. **Continuous-attribute TM research port** (CLOMA / arithmetic TM line of
   work) — natively thresholded numeric literals instead of thermometer
   bloat; would give per-atom magnitudes inside clauses. Research-grade,
   not a weekend.
7. **Position as interpretable-rule baseline** — if paper-facing: GraphTM
   2s + clause-extraction (get_clauses_as_nodes / GCTM explain dumps) is
   the only model in the suite emitting human-readable substructure rules
   (see `output/gctm/explain_tdcommons_dili_s42.md`), with the cleanest
   cliff-stratum uniformity. That is its differentiated selling point.

## Practical notes for resuming

- Env `graph-tm` (conda); kernels JIT via pycuda (nvcc 12.0); CPU TM =
  `reference/pyTsetlinMachine` (installed -e). Never bare-system python.
- `graph_tm_single.py` is GENERATED: edit `scripts/graph_tm_single_host/` +
  `scripts/regression_kernels_*.cuh`, run builder, verify md5-reproducible.
- Sweep driver: `scripts/run_benchmark_sweep.py --params-yaml` (crash-isolated,
  resumable, one subprocess per cell). Summarize/verify: `summarize_benchmarks.py`,
  `verify_sweep.py`, `compare_sweeps.py`. Controls via `--shuffle-labels`,
  `--shuffle-stage2`, `--mean-baseline`.
- One GPU job at a time; ≤10k clauses safe; d4/d5 = ~50× fit cost;
  ConvolutionalTM CPU fits ≤9 min/proxy on this box (timing table
  `output/gctm/timing_table.md`).
- Test suite: 86 (`pytest models/graph_tsetlin_machine -q`).
