# Frozen per-family two-stage configs — proxy validation

Dev 80/20 internal split of TRAIN (hpopt protocol), seeds 42+117.
`base` = single-stage family-best val from hpopt (BASELINE_VAL,
seed-42 reference); `ss_fit` = single-stage val of the SAME stage-1
fit at that seed (paired criterion, used for the freeze rule).
`ctrl` = shuffled-stage2 at seed 42 (PASS = eval beats control).
Runner: scripts/twostage_config_freeze.py; cells in
output/twostage/cells.jsonl (mode *_freeze).

| family | proxy | metric | s42 | s117 | base | ss_fit s42 | ss_fit s117 | ctrl s42 | wins@base 42/117 | wins@paired 42/117 |
|---|---|---|---|---|---|---|---|---|---|---|
| cls | `tdcommons/dili` | val_auc | 0.7235 | 0.7665 | 0.7422 | 0.7505 | 0.7072 | 0.5357 (PASS) | 0/1 | 0/1 |
| cls | `tdcommons/bbb-martins` | val_auc | 0.8386 | 0.8746 | 0.8361 | 0.7886 | 0.8223 | 0.4902 (PASS) | 1/1 | 1/1 |
| cls | `tdcommons/herg` | val_auc | 0.8235 | 0.8225 | 0.8070 | 0.7438 | 0.6690 | 0.3198 (PASS) | 1/1 | 1/1 |

**cls: PAIRED wins 2/3 @s42, 3/3 @s117 (need >= 2 at both): PASS** — vs fixed hpopt base: 2/3 @s42, 3/3 @s117

| polaris-reg | `tdcommons/lipophilicity-astrazeneca` | val_mae | 0.8645 | 0.8684 | 0.9353 | 0.9307 | 0.9334 | 0.9793 (PASS) | 1/1 | 1/1 |

**polaris-reg: PAIRED wins 1/1 @s42, 1/1 @s117 (need >= 1 at both): PASS** — vs fixed hpopt base: 1/1 @s42, 1/1 @s117

| moleculeace-reg | `CHEMBL1862_Ki` | val_mae | 0.8401 | 0.8288 | 0.8236 | 0.8112 | 0.8253 | 1.5174 (PASS) | 0/0 | 0/0 |
| (alt counts-thermo) | `CHEMBL1862_Ki` | val_mae | 0.7971 | 0.8567 | 0.8236 | 0.8112 | 0.8253 | - | - | 1/0 |
| moleculeace-reg | `CHEMBL4005_Ki` | val_mae | 0.6760 | 0.7077 | 0.7076 | 0.7304 | 0.7622 | 0.9090 (PASS) | 1/0 | 1/1 |
| (alt counts-thermo) | `CHEMBL4005_Ki` | val_mae | 0.7280 | 0.7478 | 0.7076 | 0.7304 | 0.7622 | - | - | 1/1 |
| moleculeace-reg | `CHEMBL234_Ki` | val_mae | 0.7886 | 0.7699 | 0.8396 | 0.8511 | 0.8489 | 0.9908 (PASS) | 1/1 | 1/1 |
| (alt counts-thermo) | `CHEMBL234_Ki` | val_mae | 0.8017 | 0.8071 | 0.8396 | 0.8511 | 0.8489 | - | - | 1/1 |

**moleculeace-reg: PAIRED wins 2/3 @s42, 2/3 @s117 (need >= 2 at both): PASS** — vs fixed hpopt base: 2/3 @s42, 1/3 @s117

Shuffled-stage2 control PASS on 7/7 proxies (the stage-2 readout reads real label structure).

**Overall freeze verdict (paired rule): PASS**
