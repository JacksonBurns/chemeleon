# Two-stage GraphTM dev-proxy validation (hpopt 80/20 protocol)

## tdcommons/dili (classification) — baseline val_auc 0.7422

- stage-1 single-stage val: d2/g0=0.7263, d2/g1=0.7297, d4/g0=0.7030, d4/g1=0.7013
- **best two-stage: logistic/counts-thermometer/counts d4/g1 -> 0.7893  (WIN vs 0.7422)  feats=150 wall=0.0s
  - best tm2: full-binary/all d4/g0 = 0.6067
  - best logistic: counts-thermometer/counts d4/g1 = 0.7893
  - SHUFFLED-STAGE2 control (logistic/counts-thermometer/counts): 0.3895 — margin over control: +0.3999 (PASS)

## tdcommons/bbb-martins (classification) — baseline val_auc 0.8361

- stage-1 single-stage val: d2/g0=0.8616, d2/g1=0.8590, d4/g0=0.8635, d4/g1=0.8621
- **best two-stage: logistic/full-binary/all d4/g0 -> 0.8697  (WIN vs 0.8361)  feats=2000 wall=0.82s
  - best tm2: counts-thermometer/counts d2/g0 = 0.6400
  - best logistic: full-binary/all d4/g0 = 0.8697
  - SHUFFLED-STAGE2 control (logistic/full-binary/all): 0.5865 — margin over control: +0.2832 (PASS)

## tdcommons/herg (classification) — baseline val_auc 0.8070

- stage-1 single-stage val: d2/g0=0.8034, d2/g1=0.8036, d4/g0=0.8121, d4/g1=0.8007
- **best two-stage: logistic/counts-thermometer/all d4/g1 -> 0.8548  (WIN vs 0.8070)  feats=2256 wall=0.18s
  - best tm2: counts-thermometer/counts d4/g0 = 0.6297
  - best logistic: counts-thermometer/all d4/g1 = 0.8548
  - SHUFFLED-STAGE2 control (logistic/counts-thermometer/all): 0.4302 — margin over control: +0.4246 (PASS)

## tdcommons/lipophilicity-astrazeneca (regression) — baseline val_mae 0.9353

- stage-1 single-stage val: d2/g0=0.9346, d2/g1=0.9307, d4/g0=0.9404, d4/g1=0.9299
- **best two-stage: ridge/full-binary/all d2/g1 -> 0.8645  (WIN vs 0.9353)  feats=2000 wall=0.2s
  - best tm2: counts-thermometer/counts d2/g1 = 3.5401
  - best ridge: full-binary/all d2/g1 = 0.8645
  - SHUFFLED-STAGE2 control (ridge/full-binary/all): 0.9793 — margin over control: +0.1148 (PASS)

## polaris/adme-fang-solu-1 (regression) — baseline val_mae 0.3989

- stage-1 single-stage val: d2/g0=0.4016, d2/g1=0.3989, d4/g0=0.3962, d4/g1=0.4011
- **best two-stage: ridge/full-binary/all d2/g1 -> 0.4609  (LOSS vs 0.3989)  feats=2000 wall=0.08s
  - best tm2: counts-thermometer/counts d4/g1 = 2.2215
  - best ridge: full-binary/all d2/g1 = 0.4609
  - SHUFFLED-STAGE2 control (ridge/full-binary/all): 0.5060 — margin over control: +0.0451 (PASS)

## CHEMBL1862_Ki (regression) — baseline val_mae 0.8236

- stage-1 single-stage val: d2/g0=0.8112, d2/g1=0.8234, d4/g0=0.8626, d4/g1=0.8602
- **best two-stage: ridge/counts-thermometer/counts d2/g0 -> 0.7971  (WIN vs 0.8236)  feats=380 wall=0.02s
  - best tm2: counts-thermometer/counts d4/g0 = 2.2808
  - best ridge: counts-thermometer/counts d2/g0 = 0.7971
  - SHUFFLED-STAGE2 control (ridge/counts-thermometer/counts): 1.4738 — margin over control: +0.6767 (PASS)

## CHEMBL4005_Ki (regression) — baseline val_mae 0.7076

- stage-1 single-stage val: d2/g0=0.7304, d2/g1=0.7376, d4/g0=0.7432, d4/g1=0.7432
- **best two-stage: ridge/full-binary/all d2/g0 -> 0.6760  (WIN vs 0.7076)  feats=2000 wall=0.02s
  - best tm2: counts-thermometer/counts d2/g1 = 2.4509
  - best ridge: full-binary/all d2/g0 = 0.6760
  - SHUFFLED-STAGE2 control (ridge/full-binary/all): 0.9090 — margin over control: +0.2330 (PASS)

## CHEMBL234_Ki (regression) — baseline val_mae 0.8396

- stage-1 single-stage val: d2/g0=0.8426, d2/g1=0.8293, d4/g0=0.8394, d4/g1=0.8384
- **best two-stage: ridge/full-binary/all d4/g1 -> 0.7539  (WIN vs 0.8396)  feats=2000 wall=0.19s
  - best tm2: counts-thermometer/counts d2/g1 = 3.0441
  - best ridge: full-binary/all d4/g1 = 0.7539
  - SHUFFLED-STAGE2 control (ridge/full-binary/all): 0.9865 — margin over control: +0.2326 (PASS)

**Win count: 7/8 proxies beat the single-stage family-best baseline.**
