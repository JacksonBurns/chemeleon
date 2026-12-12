# V3 Hypothesis — geometry-as-objective (NOT APPROVED — notes for after v2 rows land)

Status: documentation only. No code, no launches. Triggers and gates are
pre-registered below; Jackson approves before anything runs.

Date: 2026-12-12. Authors: Jackson Burns + Hermes. Branch:
dev/atomjepa2d-bio-v2 (swing in flight: v2 encoder done, TabPFN-2.0
probes running, fine-tuned sweeps queued overnight).

## 1. The evidence on disk

### 1.1 Geometry statistics (emb_stats3.py, 68,330 aligned molecules,
n=15,000 subsample, centered; canonical run 2026-12-12)

| cloud | d | eff. rank (PR) | var top-10 | var top-100 | var in tail>100 | aniso | dist conc |
|---|---|---|---|---|---|---|---|
| Monroe (3D graph SSL) | 720 | 15.1 | 62.3% | 97.6% | 2.4% | 0.010 | 8.0 |
| Bio-v1 (2D Atom-JEPA) | 2048 | 32.9 | 42.7% | 75.1% | 24.9% | 0.011 | 11.7 |
| **Bio-v2 (2D + global JEPA)** | 768 | **18.3** | **58.3%** | **89.8%** | **10.2%** | 0.010 | **8.4** |

(Note: the earlier two-way run emb_stats.py printed PR 19.3/35.1 —
small protocol/subsampling deltas; treat emb_stats3 as canonical.
Addendum 2026-12-12: v1-Bio embedded on Estes ckpt 2bc1819b, v2 local
6abd62c3, Monroe from monroe ckpt — all mean-pooled molecule vectors.)

PR/dimension ratios: Monroe 2.1%, Bio-v1 1.6%, Bio-v2 2.4% — raw PR is
dimension-sensitive; the **tail-variance fraction** (variance outside
the top-100 dims) is the cross-dimension-robust axis:
**24.9% → 10.2% → 2.4%** (v1 → v2 → Monroe): monotone ordering matching
ICL-quality ordering.

### 1.2 Performance under the SHARED TabPFN-2.0 head (audited tables,
self-contained pools, 2026-12-11/12)

| arm (same head, seeds 42–46) | Polaris | MACE | MVC ST (biogen+exp) |
|---|---|---|---|
| Monroe + TabPFN 2.0 | 19 | 23 | 5 + 5 = 10 |
| Bio-v1 + TabPFN 2.0 | 14 | 26 | 1 + 4 = 5 |

Head-swap on identical backbone (Bio-v1): fine-tuned 20 Polaris/14 MACE
vs TabPFN 14/26 — the ICL head wins where variance dominates (cliffs),
loses where geometry/ICL-suitability dominates (ADME, retrieval-like
Polaris small-data panels).

### 1.3 The intervention and its measured effect

v1 → v2 changed: + global JEPA term (pooled-context student → EMA-teacher
full-graph pooled embedding, λ=1), d_h 2048 → 768, mean pooling kept,
recipe/steps/corpus verbatim. Geometry moved sharply toward Monroe
(PR −44%, tail variance −59%, concentration 11.7 → 8.4) **without any
explicit geometric loss** — the global self-prediction objective produced
it implicitly.

## 2. The hypothesis (Jackson, 2026-12-12)

> The training objective's real job is to shape embedding geometry —
> effective rank / spectral concentration / distance structure — and
> geometry metrics are the latent objective that predicts readout
> compatibility (esp. ICL/TabPFN). If v2's ICL arms improve in
> proportion, V3 should add explicit geometric penalties ("free"
> regularizers riding the existing loss) to optimize the metric directly.

Supporting lineage (external): Gao et al. 2019 (isotropy in sentence
embeddings), Ethier et al. 2022 (EBRec: effective-rank maximization as
loss), MCR²/Ruan et al. 2023 (coding-rate = spectral functional as
explicit objective), Ansuini et al. 2019 + Marchi et al. 2024 (intrinsic
dimension of representations tracks generalization), VICReg/Barlow
decorrelation family, ZCA-whitening literature for tabular encodings.

## 3. My (Hermes) critical read

1. **Confirmed, weakly:** v1→v2 moved geometry exactly as predicted by
   the thesis. n=3 clouds is anecdote, not evidence. The cheap, honest
   test is a **correlation study on data we already have**: embed the
   full arm panel (CheMeleon, ego, GRIT, published Monroe-v3, + the 3
   we have) → 7–8 (geometry, ICL-credits) points. If tail-variance
   predicts ICL credits across architectures, the thesis has legs.
2. **Confound: width.** v2 changed objective AND width. PR mechanically
   scales with d. Mitigations: (a) use dimensionless statistics
   (tail-variance fraction, PR/d); (b) the pending Polaris/MACE probes
   compare v2 to v1 under the identical head — if ICL gaps close, that
   is functional (not just geometric) confirmation.
3. **Geometry is necessary, not sufficient.** ICL also depends on
   label-feature alignment and local smoothness; the same encoder flips
   winners across suites by head (cliffs: our 2048 atom states win).
   Optimize geometry on the **global/pooled path only** — never touch
   atom states: that's where the MACE 26/30 lives.
4. **Goodhart warning (biggest risk):** directly minimizing rank collapses
   dimensions (the BYOL/SimSiam dimensional-collapse literature;
   EBRec *maximizes* rank for exactly this reason). Monroe's win is not
   "small rank" — it's "compact top-k structure + suppressed tail + no
   collapse." V3 penalties must be **hinge-style with budgets**, not
   minimizers: penalize variance beyond a top-k budget; leave the
   head alone. EMA teacher + atom term anchored v2 away from collapse;
   a naked spectral penalty has no such anchor.
5. **Free-lunch audit:** the penalty costs a covariance eigendecomposition
   per step — use stochastic bounds (logdet via Hutchinson + Lanczos,
   EBRec's conjugate-gradient bound, or top-k via power iteration).
   Cheap, existing code in the MCR²/EBRec repos.

## 4. V3 design sketch (NOT APPROVED — for discussion after v2 rows)

Trigger: v2 table rows land; ICL arms improved (Polaris ≥ 17 and MVC
ST ≥ 8 on the shared head); correlation study (3.1) positive.

Backbone/pipeline: v2 verbatim (D-MPNN 768, RIGR-2D, mean pool,
tri-objective, same 2 stages, same gates/eval). ONE addition:

L_v3 = L_v2 + β · R_spec(global pooled embeddings)

Candidate penalties (pick ≤2, λ-grid = {0, mid, high} — one mini
sweep, declared, then frozen):
- **(P1) Tail-variance hinge**: R = max(0, Var_total − Var_topk + ε·Var_total)
  with k = 128–256 on the 768-d cloud (direct optimization of the
  measured winning axis; no incentive to shrink the head).
- (P2) Coding-rate term (MCR²-style): log det(I + α C / N), minimization
  compresses the whole spectrum — stronger Goodhart risk, needs the
  invariance anchors.
- (P3) Barlow off-diagonal on a whitened view: decorrelates (raises
  isotropy) — direction is opposite to our axis; keep λ tiny.
Recommendation: **P1 alone** (it is the literal statistic in §1.1),
β mid, applied to the global path only, atom loss and JEPA terms
untouched.

Companion zero-cost experiment (run in parallel with the correlation
study, before any V3 training): **inference-side whitening** —
ZCA-whiten v1-Bio and v2-Bio embeddings to the top-128 spectrum,
re-run TabPFN-2.0 Polaris+MVC (~2 h GPU per arm, pipeline exists,
PCA machinery from the pkis2 era in repo). If whitening alone closes
most of v1's ICL gap, geometry is causally implicated and V3's penalty
is well-aimed; if it doesn't, the hypothesis needs the label-alignment
axis and V3 should be redesigned. This is the causal test; the
correlation study is the associational one.

Gates for V3 (pre-registered, on top of v2's): Polaris ICL ≥ 19,
MVC ST ≥ 10 (Monroe parity), fine-tuned MACE ≥ 20 (no cliffs tax),
tail-variance ≤ 5% measured at eval steps (add trajectory tracking to
train2 eval — 5 lines).

## 5. Where the data lives

- Geometry: ~/src/monroe/scripts/evaluation/emb_stats3.py (canonical),
  emb_stats.py (2-way); embeddings: ~/src/monroe/data/monroe_v2_full/
  {embeddings.npy (Monroe-720), bio_embeddings.npy (v1-2048),
  bio_embeddings_v2.npy (v2-768)} + *_index.json (aligned 68,330)
- v2 campaign: branch dev/atomjepa2d-bio-v2; V2_PLAN.md; ckpts
  output/pretrain_joint_v2/encoder_step684000.pt,
  output/pretrain_bio_v2/encoder_step52238.pt (sha 6abd62c368c8);
  queues /tmp/v2_eval_queue.sh, /tmp/v2_ft_queue.sh;
  logs /tmp/v2_eval.log, /tmp/v2_ft.log
- Tables/Tukey: chemeleon dev/gritjepa2d scripts/wtl_final_table.py
  (+ audit_two_tables.py); packets in analysis/packets/
- Ledger: output/ledger/runs.jsonl (stage-1/2 rows incl. v1/v2 AUROC:
  v1 0.8529, v2 0.8454)
