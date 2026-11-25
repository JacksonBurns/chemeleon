# Atom-JEPA 2D — Phase E full joint sweep (summary)

Date: 2026-11-25 · branch `dev/atomjepa2d` · ckpt `output/pretrain_joint/encoder_step684000.pt` (frozen, phase D) · seeds 42/117/709/1701/9001 · 28 polaris + 30 MoleculeACE · frozen family config `atomjepa2d_sweep_config.yaml` (paper H.1.4 recipe: 50 epochs, early-stop patience 10, encoder lr 5e-5 / head ×10, 10-epoch frozen-encoder warmup, EMA 0.99, Huber reg / BCE cls) · driver `scripts/run_sweep_joint_full.sh` (sweep_tag `joint_full`).

Cells complete: **290** over **58** benchmarks (target 290 = 58×5). Mean is over seeds; ± is population std (ddof=0).


## polaris — main metric vs published baselines

Baselines parsed from `analysis/polaris_results/*.md` (never fabricated; one cell = the md's published value for that benchmark's main metric).

| benchmark | metric | Atom-JEPA-2D | RF-Morgan | RF-Mordred | CheMeleon | Chemprop | fastprop | GraphTM | Chemprop-Mordred | minimol | MolCLR | MoLFormer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| polaris/adme-fang-hclint-1 | pearsonr | 0.698 ± 0.006 | 0.5153 | 0.6380 | 0.7201 | 0.6619 | 0.6582 | 0.2593 | 0.6495 | 0.7228 | 0.5110 | 0.7096 |
| polaris/adme-fang-hppb-1 | pearsonr | 0.708 ± 0.015 | 0.5707 | 0.8271 | 0.7330 | 0.5684 | 0.7990 | 0.6697 | 0.7401 | 0.6633 | 0.3265 | 0.7249 |
| polaris/adme-fang-perm-1 | pearsonr | 0.809 ± 0.002 | 0.6767 | 0.7224 | 0.7961 | 0.7146 | 0.7400 | 0.4346 | 0.7282 | 0.7839 | 0.4225 | 0.8005 |
| polaris/adme-fang-rclint-1 | pearsonr | 0.731 ± 0.004 | 0.5486 | 0.6494 | 0.7541 | 0.6952 | 0.6866 | 0.2704 | 0.6726 | 0.7361 | 0.5649 | 0.7163 |
| polaris/adme-fang-rppb-1 | pearsonr | 0.590 ± 0.328 | 0.7926 | 0.7099 | 0.7926 | 0.1993 | 0.8376 | 0.4836 | 0.8502 | 0.7297 | 0.0613 | 0.7627 |
| polaris/adme-fang-solu-1 | pearsonr | 0.676 ± 0.007 | 0.5285 | 0.5374 | 0.6769 | 0.5873 | 0.5410 | 0.3197 | 0.5396 | 0.6798 | 0.4934 | 0.5976 |
| polaris/pkis2-egfr-wt-reg-v2 | mean_squared_error | 432.554 ± 12.645 | 453.3990 | 503.6090 | 481.2250 | 685.8910 | 574.4870 | 789.5892 | 593.6270 | 545.0660 | 788.3120 | 700.6060 |
| polaris/pkis2-kit-wt-cls-v2 | pr_auc | 0.692 ± 0.037 | 0.6088 | 0.6265 | 0.7371 | 0.3773 | 0.4414 | 0.3359 | 0.3892 | 0.6762 | 0.3485 | 0.6704 |
| polaris/pkis2-kit-wt-reg-v2 | mean_squared_error | 845.079 ± 26.439 | 866.3890 | 892.6680 | 832.2300 | 1204.4300 | 965.0190 | 1288.6373 | 1182.7700 | 923.1330 | 1166.8900 | 1085.8700 |
| polaris/pkis2-ret-wt-cls-v2 | pr_auc | 0.793 ± 0.037 | 0.7120 | 0.4950 | 0.5945 | 0.3138 | 0.6659 | 0.4459 | 0.7132 | 0.8624 | 0.5431 | 0.7178 |
| polaris/pkis2-ret-wt-reg-v2 | mean_squared_error | 711.349 ± 56.013 | 700.7960 | 985.1270 | 664.2500 | 1092.7200 | 782.4440 | 1033.8454 | 968.8600 | 688.6880 | 1173.3300 | 1251.0600 |
| tdcommons/ames | roc_auc | 0.852 ± 0.002 | 0.8356 | 0.8555 | 0.8510 | 0.8425 | 0.8473 | 0.7221 | 0.8282 | 0.8505 | 0.7946 | 0.5392 |
| tdcommons/bbb-martins | roc_auc | 0.902 ± 0.003 | 0.8699 | 0.8828 | 0.8691 | 0.8852 | 0.9187 | 0.8528 | 0.9173 | 0.9135 | 0.8432 | 0.9029 |
| tdcommons/bioavailability-ma | roc_auc | 0.693 ± 0.026 | 0.6297 | 0.6581 | 0.6106 | 0.5966 | 0.6199 | 0.6748 | 0.6611 | 0.7359 | 0.6585 | 0.6664 |
| tdcommons/caco2-wang | mean_absolute_error | 0.402 ± 0.031 | 0.4309 | 0.3223 | 0.3560 | 0.3744 | 0.3095 | 0.4882 | 0.4440 | 0.3872 | 0.4478 | 0.3686 |
| tdcommons/clearance-hepatocyte-az | spearmanr | 0.399 ± 0.010 | 0.2671 | 0.3262 | 0.4026 | 0.3501 | 0.3369 | 0.2072 | 0.3263 | 0.3936 | 0.2821 | 0.2204 |
| tdcommons/clearance-microsome-az | spearmanr | 0.603 ± 0.005 | 0.4341 | 0.4994 | 0.5998 | 0.5699 | 0.5307 | 0.2479 | 0.5273 | 0.5895 | 0.3591 | 0.4202 |
| tdcommons/cyp2c9-substrate-carbonmangels | pr_auc | 0.538 ± 0.015 | 0.3655 | 0.3356 | 0.4387 | 0.4259 | 0.4451 | 0.3527 | 0.3884 | 0.4336 | 0.4166 | 0.3487 |
| tdcommons/cyp2d6-substrate-carbonmangels | pr_auc | 0.659 ± 0.117 | 0.6466 | 0.6345 | 0.6524 | 0.7015 | 0.5947 | 0.5419 | 0.6269 | 0.6494 | 0.6688 | 0.6609 |
| tdcommons/cyp3a4-substrate-carbonmangels | roc_auc | 0.629 ± 0.010 | 0.6563 | 0.6653 | 0.6132 | 0.6056 | 0.6224 | 0.6268 | 0.6141 | 0.6481 | 0.6035 | 0.6234 |
| tdcommons/dili | roc_auc | 0.941 ± 0.004 | 0.8789 | 0.9309 | 0.9226 | 0.9087 | 0.8865 | 0.8357 | 0.8222 | 0.9443 | 0.9026 | 0.8617 |
| tdcommons/half-life-obach | spearmanr | 0.301 ± 0.047 | 0.3105 | 0.3192 | 0.3398 | 0.2688 | 0.2491 | 0.3061 | 0.2818 | 0.3372 | 0.0169 | 0.3128 |
| tdcommons/herg | roc_auc | 0.811 ± 0.014 | 0.7957 | 0.8007 | 0.8558 | 0.7052 | 0.8270 | 0.7496 | 0.8246 | 0.8337 | 0.6750 | 0.7800 |
| tdcommons/ld50-zhu | mean_absolute_error | 0.551 ± 0.026 | 0.6299 | 0.6355 | 0.5364 | 0.6174 | 0.6312 | 0.7032 | 0.6326 | 0.5851 | 0.6814 | 0.6346 |
| tdcommons/lipophilicity-astrazeneca | mean_absolute_error | 0.467 ± 0.006 | 0.7160 | 0.5847 | 0.4446 | 0.4563 | 0.5266 | 0.9461 | 0.5510 | 0.4901 | 0.7477 | 0.5121 |
| tdcommons/pgp-broccatelli | roc_auc | 0.934 ± 0.002 | 0.9205 | 0.8868 | 0.9342 | 0.8794 | 0.9250 | 0.7544 | 0.9128 | 0.9455 | 0.8516 | 0.9191 |
| tdcommons/ppbr-az | mean_absolute_error | 7.694 ± 0.187 | 9.9500 | 8.6974 | 7.8029 | 8.2003 | 8.1464 | 10.5731 | 9.2072 | 9.6623 | 9.4606 | 10.3105 |
| tdcommons/vdss-lombardo | spearmanr | 0.540 ± 0.007 | 0.5216 | 0.4872 | 0.5368 | 0.3285 | 0.4879 | 0.4301 | 0.3767 | 0.2968 | 0.4179 | 0.5887 |

## moleculeace — main metric vs published baselines

Baselines parsed from `analysis/moleculeace_results/*.md` (never fabricated; one cell = the md's published value for that benchmark's main metric).

| benchmark | metric | Atom-JEPA-2D | RF-Morgan | RF-Mordred | CheMeleon | Chemprop | fastprop | GraphTM | Chemprop-Mordred | minimol | MolCLR | MoLFormer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CHEMBL1862_Ki | overall_test_rmse | 0.723 ± 0.009 | 0.7878 | 0.7779 | 0.7783 | 0.9475 | 0.7987 | 1.0964 | 0.8473 | 0.7162 | 1.0033 | 0.7848 |
| CHEMBL1871_Ki | overall_test_rmse | 0.646 ± 0.012 | 0.6665 | 0.7034 | 0.6770 | 0.8123 | 0.7237 | 0.8729 | 0.6862 | 0.7001 | 0.8824 | 0.7467 |
| CHEMBL2034_Ki | overall_test_rmse | 0.721 ± 0.016 | 0.7362 | 0.6825 | 0.6828 | 0.8946 | 0.7232 | 0.8669 | 0.7463 | 0.6491 | 0.9123 | 0.7526 |
| CHEMBL2047_EC50 | overall_test_rmse | 0.588 ± 0.011 | 0.6179 | 0.6440 | 0.6127 | 0.7207 | 0.6944 | 0.7749 | 0.7091 | 0.5863 | 0.8119 | 0.6315 |
| CHEMBL204_Ki | overall_test_rmse | 0.742 ± 0.007 | 0.7546 | 0.8349 | 0.6952 | 0.9397 | 0.8102 | 1.0846 | 0.8226 | 0.8312 | 1.1948 | 0.8113 |
| CHEMBL2147_Ki | overall_test_rmse | 0.599 ± 0.012 | 0.6715 | 0.7317 | 0.5668 | 0.8421 | 0.6612 | 1.0452 | 0.6643 | 0.6668 | 1.0908 | 0.6694 |
| CHEMBL214_Ki | overall_test_rmse | 0.651 ± 0.004 | 0.7047 | 0.7359 | 0.6519 | 0.7142 | 0.7143 | 0.9248 | 0.7480 | 0.6830 | 0.9702 | 0.7294 |
| CHEMBL218_EC50 | overall_test_rmse | 0.693 ± 0.008 | 0.6790 | 0.7480 | 0.6871 | 0.8285 | 0.7707 | 0.9515 | 0.7895 | 0.7094 | 0.9909 | 0.8145 |
| CHEMBL219_Ki | overall_test_rmse | 0.699 ± 0.012 | 0.7163 | 0.7823 | 0.6544 | 0.8392 | 0.7765 | 1.0072 | 0.7998 | 0.6836 | 1.0209 | 0.7540 |
| CHEMBL228_Ki | overall_test_rmse | 0.633 ± 0.016 | 0.6914 | 0.7583 | 0.6616 | 0.8110 | 0.7539 | 0.9373 | 0.7832 | 0.6975 | 1.0167 | 0.7958 |
| CHEMBL231_Ki | overall_test_rmse | 0.693 ± 0.008 | 0.7828 | 0.7312 | 0.6538 | 0.8251 | 0.7095 | 0.9546 | 0.7742 | 0.6847 | 0.9762 | 0.7640 |
| CHEMBL233_Ki | overall_test_rmse | 0.809 ± 0.010 | 0.7940 | 0.8219 | 0.7656 | 0.8873 | 0.8629 | 1.0865 | 0.8770 | 0.7986 | 1.0871 | 0.8320 |
| CHEMBL234_Ki | overall_test_rmse | 0.655 ± 0.011 | 0.6699 | 0.7331 | 0.6130 | 0.7545 | 0.6913 | 0.8724 | 0.7275 | 0.6858 | 0.9404 | 0.7430 |
| CHEMBL235_EC50 | overall_test_rmse | 0.665 ± 0.015 | 0.6394 | 0.6593 | 0.6845 | 0.7737 | 0.7127 | 0.9202 | 0.7509 | 0.6826 | 0.9096 | 0.7077 |
| CHEMBL236_Ki | overall_test_rmse | 0.735 ± 0.013 | 0.7129 | 0.7948 | 0.7199 | 0.8366 | 0.7637 | 0.9929 | 0.7998 | 0.7699 | 1.0221 | 0.8402 |
| CHEMBL237_EC50 | overall_test_rmse | 0.735 ± 0.025 | 0.7234 | 0.8406 | 0.7447 | 0.9816 | 0.8369 | 1.0807 | 0.9237 | 0.8318 | 1.1693 | 0.7990 |
| CHEMBL237_Ki | overall_test_rmse | 0.720 ± 0.010 | 0.7289 | 0.7852 | 0.6818 | 0.7678 | 0.7491 | 0.9333 | 0.8154 | 0.7237 | 1.0500 | 0.7761 |
| CHEMBL238_Ki | overall_test_rmse | 0.638 ± 0.010 | 0.6127 | 0.6866 | 0.6051 | 0.8273 | 0.7419 | 0.8491 | 0.7857 | 0.6633 | 0.9808 | 0.6709 |
| CHEMBL239_EC50 | overall_test_rmse | 0.719 ± 0.006 | 0.6928 | 0.7680 | 0.6893 | 0.8185 | 0.7429 | 0.9767 | 0.7519 | 0.7087 | 0.9763 | 0.7720 |
| CHEMBL244_Ki | overall_test_rmse | 0.682 ± 0.004 | 0.7352 | 0.8401 | 0.6922 | 0.8989 | 0.7985 | 1.1179 | 0.8220 | 0.8344 | 1.0992 | 0.8651 |
| CHEMBL262_Ki | overall_test_rmse | 0.705 ± 0.007 | 0.6877 | 0.7966 | 0.6762 | 0.9628 | 0.7945 | 0.9504 | 0.8652 | 0.7610 | 1.0254 | 0.7624 |
| CHEMBL264_Ki | overall_test_rmse | 0.599 ± 0.007 | 0.6584 | 0.6492 | 0.5901 | 0.7070 | 0.6084 | 0.9266 | 0.6820 | 0.6549 | 0.9171 | 0.6371 |
| CHEMBL2835_Ki | overall_test_rmse | 0.428 ± 0.013 | 0.3867 | 0.4121 | 0.4447 | 0.6946 | 0.4443 | 0.4068 | 0.4648 | 0.4330 | 0.6355 | 0.4578 |
| CHEMBL287_Ki | overall_test_rmse | 0.673 ± 0.007 | 0.7509 | 0.6883 | 0.6768 | 0.8156 | 0.7158 | 1.0072 | 0.7431 | 0.6434 | 0.8759 | 0.7421 |
| CHEMBL2971_Ki | overall_test_rmse | 0.573 ± 0.007 | 0.6403 | 0.6983 | 0.6337 | 0.8968 | 0.6626 | 1.0068 | 0.6904 | 0.6689 | 0.9428 | 0.6710 |
| CHEMBL3979_EC50 | overall_test_rmse | 0.642 ± 0.005 | 0.6452 | 0.6823 | 0.6068 | 0.7202 | 0.6468 | 0.8601 | 0.6687 | 0.6481 | 0.9044 | 0.6956 |
| CHEMBL4005_Ki | overall_test_rmse | 0.655 ± 0.019 | 0.6554 | 0.6775 | 0.6709 | 0.7060 | 0.6696 | 0.8253 | 0.6554 | 0.6545 | 0.9407 | 0.7021 |
| CHEMBL4203_Ki | overall_test_rmse | 0.887 ± 0.014 | 0.8509 | 0.9496 | 0.8872 | 0.9699 | 0.9247 | 1.0569 | 0.9971 | 0.8517 | 1.0299 | 0.9744 |
| CHEMBL4616_EC50 | overall_test_rmse | 0.675 ± 0.010 | 0.7062 | 0.7161 | 0.7770 | 0.8143 | 0.7327 | 0.7906 | 0.7619 | 0.7323 | 0.8690 | 0.7891 |
| CHEMBL4792_Ki | overall_test_rmse | 0.609 ± 0.020 | 0.7205 | 0.7443 | 0.5627 | 0.8084 | 0.6943 | 0.8483 | 0.7254 | 0.6902 | 0.9597 | 0.6841 |

## Win / tie / loss vs CheMeleon and Chemprop (direction-aware, main metric, per benchmark)

Win = our seed-mean beats the published value (roc_auc/pr_auc/pearsonr/spearmanr/accuracy/f1/mcc/r2 higher better; MAE/RMSE/MSE lower better). Tie = exact equality.

| baseline | set | win | tie | loss | n |
|---|---|---|---|---|---|
| CheMeleon | polaris | 13 | 0 | 15 | 28 |
| CheMeleon | moleculeace | 14 | 0 | 16 | 30 |
| CheMeleon | overall | 27 | 0 | 31 | 58 |
| Chemprop | polaris | 25 | 0 | 3 | 28 |
| Chemprop | moleculeace | 30 | 0 | 0 | 30 |
| Chemprop | overall | 55 | 0 | 3 | 58 |

## Key proxies — Atom-JEPA-2D vs CheMeleon vs Chemprop

| benchmark | metric | Atom-JEPA-2D (mean ± popstd) | CheMeleon | Chemprop |
|---|---|---|---|---|
| polaris/pkis2-ret-wt-reg-v2 | mean_squared_error | 711.349 ± 56.013 | 664.2500 | 1092.7200 |
| polaris/adme-fang-solu-1 | pearsonr | 0.676 ± 0.007 | 0.6769 | 0.5873 |
| tdcommons/dili | roc_auc | 0.941 ± 0.004 | 0.9226 | 0.9087 |
| tdcommons/bbb-martins | roc_auc | 0.902 ± 0.003 | 0.8691 | 0.8852 |
| tdcommons/herg | roc_auc | 0.811 ± 0.014 | 0.8558 | 0.7052 |
| tdcommons/lipophilicity-astrazeneca | mean_absolute_error | 0.467 ± 0.006 | 0.4446 | 0.4563 |
| tdcommons/pgp-broccatelli | roc_auc | 0.934 ± 0.002 | 0.9342 | 0.8794 |
| tdcommons/ames | roc_auc | 0.852 ± 0.002 | 0.8510 | 0.8425 |

## MoleculeACE aggregate (mean over the 30 tasks)

| metric | Atom-JEPA-2D mean over tasks | CheMeleon | Chemprop | RF-Morgan |
|---|---|---|---|---|
| overall_test_rmse | 0.6730 (n=30) | 0.6681 (n=30) | 0.8272 (n=30) | 0.6940 (n=30) |
| cliff_test_rmse | 0.7663 (n=30) | 0.7733 (n=30) | 0.8908 (n=30) | 0.7799 (n=30) |
| noncliff_test_rmse | 0.6212 (n=30) | 0.6113 (n=30) | 0.7974 (n=30) | 0.6445 (n=30) |

## Crashes / retries

failures.jsonl entries across passes: **0**.


---
*Generated by `scripts/make_phase_e_summary.py` from the per-seed JSONs, `verify_sweep.py` PASS (see commit history), `winloss.json`, and the published baseline md files under `analysis/`.*
