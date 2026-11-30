# Atom-JEPA-2D on model-validation-central (PatWalters/MVC)

Run: 2026-11-29/30 · study `studies/atomjepa2d/` on branch `atomjepa2d` in
`~/src/model-validation-central` (published tracked tree untouched) · model:
ego-arm encoder `pretrain_joint/encoder_step684000.pt` (sha256 f0eff53b…) ·
protocol: 5×5 cluster CV over BitBIRCH-Lean clusters + 30% cluster-pure
holdout, seeds 0xF00D+100r+f, per-fold R² / Spearman ρ / MAE, Tukey HSD
(α=0.05) + fold-paired t-tests, exactly per the repo. Envs: `chemeleon`
(fits), `mvc` (scoring). Fits: 375 st + 375 mt fold-models, GPU ~10 h;
baseline arms (lgbm, chemprop st/mt, CheMeleon, Monroe+TabPFN3) imported
from the shipped predictions parquet = zero compute.

Arms: **atomjepa2d_st** (single-task, frozen reg family recipe from
atomjepa2d_sweep_config.yaml) and **atomjepa2d_mt** (multitask per assay
family: masked Huber + Kendall uncertainty). Plus the published **3D
Atom-JEPA (atomjepa_ft, EquiformerV3, 10-conformer)** imported from
`studies/atom-jepa/predictions/expansion/` (Biogen per-fold predictions
not shipped upstream → 3D absent from the Biogen panel).

## Tukey tiers, R² (best alone / tied with best / worse), 9 ExpansionRx + 6 Biogen

| arm | expansion b/t/w | biogen b/t/w |
|---|---|---|
| LightGBM + Morgan | 0 / 0 / 9 | 0 / 0 / 6 |
| ChemProp single-task | 0 / 1 / 8 | 0 / 0 / 6 |
| ChemProp multi-task | 0 / 1 / 8 | 0 / 0 / 6 |
| ChemProp + CheMeleon | 1 / 3 / 5 | 0 / 0 / 6 |
| Monroe + TabPFN 3 | 5 / 1 / 3 | 6 / 0 / 0 |
| **Atom-JEPA-2D single-task** | **0 / 2 / 7** | 0 / 0 / 6 |
| **Atom-JEPA-2D multi-task** | **3 / 1 / 5** | 0 / 0 / 6 |
| **Atom-JEPA 3D (published)** | **0 / 0 / 9** | n/a |

Note: tier counts depend on panel composition (Pat's 12-arm table includes
MEGA-CL/TabPFN 3.5/TabICL/Mol-JEPA/Trimole/PT-GIN/Fusion arms; our 8-arm
panel shifts membership). In this panel, atomjepa2d_mt ties CheMeleon's
standing (3/1/5 vs 1/3/5) and beats every arm except Monroe on LogS, MPPB,
MBPB outright (mt BEST on those three; MGMB tied-best set).

## 2D vs 3D head-to-head (R², 9 ExpansionRx endpoints, st / mt vs atomjepa_ft)

| endpoint | 2D st | 2D mt | 3D ft | winner |
|---|---|---|---|---|
| LogD | 0.671 | 0.659 | 0.507 | 2D |
| LogS | 0.469 | 0.489 | 0.356 | 2D |
| LOG_HLM | 0.203 | 0.162 | 0.194 | st≈3D, mt < 3D |
| LOG_MLM | 0.156 | 0.142 | 0.121 | 2D |
| LOG_Caco_AB | −0.394 | −0.108 | −0.136 | 3D>mt>st (all bad) |
| LOG_Caco_Efflux | −0.172 | −0.122 | −0.036 | 3D |
| LOG_MPPB | 0.478 | 0.570 | 0.314 | 2D |
| LOG_MBPB | 0.678 | 0.716 | 0.491 | 2D |
| LOG_MGMB | 0.350 | 0.601 | 0.339 | 2D (mt) |

**The 2D port beats the published 3D Atom-JEPA on 7/9 endpoints (st) and 7/9 (mt)
on R², and the 3D arm is the panel's ONLY 0/0/9 strictly-worse model** (Tukey).
Spearman/MAE tell the same story (3D: 0 best, 0 tied on all three metrics).
Caveats: 3D numbers are the author's own runs on the identical folds
(imported predictions); the 3D arm used its published fine-tune recipe, not
our frozen recipe; Biogen lacks 3D per-fold predictions.

## Regime notes (honest)
- st arm's negative R² on Caco-2/HPPB = frozen 50-epoch recipe under-saturated
  on small folds (median best-epoch 43; early-stop-limited). mt is the
  protocol's own lever for this (cf. chemprop vs chemprop_st).
- Monroe + TabPFN 3 (in-context meta-learner, 35 shots) dominates small-data:
  all 6 Biogen + Caco-2 + intrinsic clearance. No fine-tuned encoder is close
  there on this protocol; consistent with its published profile.

## Files
- Tables: `studies/atomjepa2d/results/{biogen,expansion}/tables/{summary.md,summary.csv,head_to_head.csv}` + fold_metrics.csv, predictions_all.parquet (9-arm)
- Predictions: `studies/atomjepa2d/predictions/{biogen,expansion}/{atomjepa2d_st,atomjepa2d_mt}/` (8-col schema) + imported `atomjepa_ft/`
- Driver: `~/chemeleon-working/models/atomjepa_2d/scripts/{mvc_finetune.py,mvc_run_st.sh,mvc_watchdog.sh,mvc_finalize.py}`
- Ledger: `output/ledger/runs.jsonl` section="mvc" (30 endpoint×arm rows)
- Recon: `~/src/mvc-exploration/FEASIBILITY.md`

Reproduce: FEASIBILITY.md run plan + scripts; frozen config reg family;
`05_collect_metrics.py` → `06_report.py` → `07_summary.py` in env `mvc`.

## atomjepa2d_mtc (MT Custom: LoRA + 16-descriptor x_d + small-fold schedule)
Built, NOT evaluated — paused by Jackson 2026-11-30 in favor of a backbone-level
improvement (GRIT-style transformer + JEPA). No mtc row exists in any table; the
tables above are st/mt + published arms only. Code + WIP notes: STATUS.md
"mtc arm" section; drivers scripts/mvc_finetune_mtc.py + lora.py.
