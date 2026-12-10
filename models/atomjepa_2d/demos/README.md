# Demos — what the campaign ships

The product of this campaign is a **plain chemprop D-MPNN message-passing
checkpoint**: the Atom-JEPA-2D bio-stage encoder (`encoder_step52238.pt`,
sha256 `2bc1819b03f1…`, 8,607,744 params). Consumers need **no custom
code** — stock `chemprop==2.3.1` loads it strict, and the campaign's
frozen H.1.4 recipe reproduces any leaderboard cell.

## 1. Drop-in load — `demo_dropin.py` (verified 2026-12-10)

```bash
pip install chemprop==2.3.1
python demos/demo_dropin.py /path/to/encoder_step52238.pt
# STRICT LOAD OK: 8,607,744 params, keys=['W_i.weight','W_h.weight',
# 'W_o.weight','W_o.bias']
```

Geometry (constructor): `d_v=52` (RIGR atom features), `d_e=2`,
`d_h=2048`, `depth=6`, `bias=False` (W_o carries the bias term).
State-dict identity with the pretraining encoder is a tested property
(`tests/`), and `chemprop_ext.mpnn_jepa.load_encoder()` is the in-repo
equivalent.

## 2. Fine-tune a benchmark — `demo_finetune.sh`

```bash
./demos/demo_finetune.sh /path/to/encoder_step52238.pt tdcommons/dili 42
# full H.1.4 grid = scripts/run_finetune_sweep.py (5 seeds + shuffle-42)
# fast CPU smoke:   ... 42 --max-epochs 2
```

Wraps `train_finetune.py` (the production cell runner — same file that
produced every table number; see `../BIO_RESULTS.md` for the protocol).

## 3. Pretrain your own — `../DESIGN.md` + `scripts/`

Stage-1 Atom-JEPA-2D (atom-level masked-feature prediction, EMA teacher)
then stage-2 bio corpus (supervised, PCBA-bio). Entry: `train.py` /
`train2.py` with the mini→full budget pattern in `BIO_G_RUNBOOK.md`
(GRIT variant: `models/grit_jepa_2d/`).

## 4. MVC folds — `scripts/run_mvc_*_sweep.sh` + mvc repo

`model-validation-central` study protocol (25 folds, ST + masked-MT);
drivers: `models/*/scripts/mvc_finetune*.py`.

## What the numbers say

Champion: **Bio_AtomJEPA-2D — 61 winner-set wins of 73 benchmarks**
(Polaris-28 + MACE-30 + MVC-15; Tukey HSD / Cliff's, 5 seeds, shuffled
controls). Full table: `../analysis/` + packets. External positioning:
M-JEPA (JCIM 2026) validates the predictive-SSL direction at single-
endpoint scale; see `BIO_RESULTS.md` "External context".
