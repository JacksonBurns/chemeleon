# Atom-JEPA 2D finetune — polaris (pretrained)

| benchmark | main metric | n seeds | value (mean ± std) | shuffled ctrl |
| polaris/adme-fang-hclint-1 | pearsonr | 5 | 0.673 ± 0.008 | - |
| polaris/adme-fang-hppb-1 | pearsonr | 5 | 0.671 ± 0.010 | - |
| polaris/adme-fang-perm-1 | pearsonr | 5 | 0.789 ± 0.003 | - |
| polaris/adme-fang-rclint-1 | pearsonr | 5 | 0.718 ± 0.006 | - |
| polaris/adme-fang-rppb-1 | pearsonr | 5 | 0.574 ± 0.262 | - |
| polaris/adme-fang-solu-1 | pearsonr | 5 | 0.660 ± 0.007 | - |
| polaris/pkis2-egfr-wt-reg-v2 | mean_squared_error | 5 | 432.528 ± 11.387 | - |
| polaris/pkis2-kit-wt-cls-v2 | pr_auc | 5 | 0.708 ± 0.028 | - |
| polaris/pkis2-kit-wt-reg-v2 | mean_squared_error | 5 | 949.450 ± 25.416 | - |
| polaris/pkis2-ret-wt-cls-v2 | pr_auc | 5 | 0.660 ± 0.066 | - |
| polaris/pkis2-ret-wt-reg-v2 | mean_squared_error | 5 | 818.690 ± 97.931 | - |
| tdcommons/ames | roc_auc | 5 | 0.855 ± 0.002 | - |
| tdcommons/bbb-martins | roc_auc | 5 | 0.916 ± 0.004 | - |
| tdcommons/bioavailability-ma | roc_auc | 5 | 0.728 ± 0.020 | - |
| tdcommons/caco2-wang | mean_absolute_error | 5 | 0.402 ± 0.043 | - |
| tdcommons/clearance-hepatocyte-az | spearmanr | 5 | 0.413 ± 0.012 | - |
| tdcommons/clearance-microsome-az | spearmanr | 5 | 0.599 ± 0.008 | - |
| tdcommons/cyp2c9-substrate-carbonmangels | pr_auc | 5 | 0.479 ± 0.028 | - |
| tdcommons/cyp2d6-substrate-carbonmangels | pr_auc | 5 | 0.670 ± 0.135 | - |
| tdcommons/cyp3a4-substrate-carbonmangels | roc_auc | 5 | 0.640 ± 0.012 | - |
| tdcommons/dili | roc_auc | 5 | 0.931 ± 0.009 | - |
| tdcommons/half-life-obach | spearmanr | 5 | 0.291 ± 0.045 | - |
| tdcommons/herg | roc_auc | 5 | 0.800 ± 0.016 | - |
| tdcommons/ld50-zhu | mean_absolute_error | 5 | 0.579 ± 0.028 | - |
| tdcommons/lipophilicity-astrazeneca | mean_absolute_error | 5 | 0.472 ± 0.002 | - |
| tdcommons/pgp-broccatelli | roc_auc | 5 | 0.942 ± 0.002 | - |
| tdcommons/ppbr-az | mean_absolute_error | 5 | 7.723 ± 0.089 | - |
| tdcommons/vdss-lombardo | spearmanr | 5 | 0.495 ± 0.024 | - |

## Main metric vs published baselines

| benchmark | metric | Atom-JEPA-2D | RF-Morgan | RF-Mordred | CheMeleon | Chemprop | fastprop | GraphTM | Chemprop-Mordred | minimol | MolCLR | MoLFormer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| polaris/adme-fang-hclint-1 | pearsonr | 0.673 ± 0.008 | 0.5153 | 0.6380 | 0.7201 | 0.6619 | 0.6582 | 0.2593 | 0.6495 | 0.7228 | 0.5110 | 0.7096 |
| polaris/adme-fang-hppb-1 | pearsonr | 0.671 ± 0.010 | 0.5707 | 0.8271 | 0.7330 | 0.5684 | 0.7990 | 0.6697 | 0.7401 | 0.6633 | 0.3265 | 0.7249 |
| polaris/adme-fang-perm-1 | pearsonr | 0.789 ± 0.003 | 0.6767 | 0.7224 | 0.7961 | 0.7146 | 0.7400 | 0.4346 | 0.7282 | 0.7839 | 0.4225 | 0.8005 |
| polaris/adme-fang-rclint-1 | pearsonr | 0.718 ± 0.006 | 0.5486 | 0.6494 | 0.7541 | 0.6952 | 0.6866 | 0.2704 | 0.6726 | 0.7361 | 0.5649 | 0.7163 |
| polaris/adme-fang-rppb-1 | pearsonr | 0.574 ± 0.262 | 0.7926 | 0.7099 | 0.7926 | 0.1993 | 0.8376 | 0.4836 | 0.8502 | 0.7297 | 0.0613 | 0.7627 |
| polaris/adme-fang-solu-1 | pearsonr | 0.660 ± 0.007 | 0.5285 | 0.5374 | 0.6769 | 0.5873 | 0.5410 | 0.3197 | 0.5396 | 0.6798 | 0.4934 | 0.5976 |
| polaris/pkis2-egfr-wt-reg-v2 | mean_squared_error | 432.528 ± 11.387 | 453.3990 | 503.6090 | 481.2250 | 685.8910 | 574.4870 | 789.5892 | 593.6270 | 545.0660 | 788.3120 | 700.6060 |
| polaris/pkis2-kit-wt-cls-v2 | pr_auc | 0.708 ± 0.028 | 0.6088 | 0.6265 | 0.7371 | 0.3773 | 0.4414 | 0.3359 | 0.3892 | 0.6762 | 0.3485 | 0.6704 |
| polaris/pkis2-kit-wt-reg-v2 | mean_squared_error | 949.450 ± 25.416 | 866.3890 | 892.6680 | 832.2300 | 1204.4300 | 965.0190 | 1288.6373 | 1182.7700 | 923.1330 | 1166.8900 | 1085.8700 |
| polaris/pkis2-ret-wt-cls-v2 | pr_auc | 0.660 ± 0.066 | 0.7120 | 0.4950 | 0.5945 | 0.3138 | 0.6659 | 0.4459 | 0.7132 | 0.8624 | 0.5431 | 0.7178 |
| polaris/pkis2-ret-wt-reg-v2 | mean_squared_error | 818.690 ± 97.931 | 700.7960 | 985.1270 | 664.2500 | 1092.7200 | 782.4440 | 1033.8454 | 968.8600 | 688.6880 | 1173.3300 | 1251.0600 |
| tdcommons/ames | roc_auc | 0.855 ± 0.002 | 0.8356 | 0.8555 | 0.8510 | 0.8425 | 0.8473 | 0.7221 | 0.8282 | 0.8505 | 0.7946 | 0.5392 |
| tdcommons/bbb-martins | roc_auc | 0.916 ± 0.004 | 0.8699 | 0.8828 | 0.8691 | 0.8852 | 0.9187 | 0.8528 | 0.9173 | 0.9135 | 0.8432 | 0.9029 |
| tdcommons/bioavailability-ma | roc_auc | 0.728 ± 0.020 | 0.6297 | 0.6581 | 0.6106 | 0.5966 | 0.6199 | 0.6748 | 0.6611 | 0.7359 | 0.6585 | 0.6664 |
| tdcommons/caco2-wang | mean_absolute_error | 0.402 ± 0.043 | 0.4309 | 0.3223 | 0.3560 | 0.3744 | 0.3095 | 0.4882 | 0.4440 | 0.3872 | 0.4478 | 0.3686 |
| tdcommons/clearance-hepatocyte-az | spearmanr | 0.413 ± 0.012 | 0.2671 | 0.3262 | 0.4026 | 0.3501 | 0.3369 | 0.2072 | 0.3263 | 0.3936 | 0.2821 | 0.2204 |
| tdcommons/clearance-microsome-az | spearmanr | 0.599 ± 0.008 | 0.4341 | 0.4994 | 0.5998 | 0.5699 | 0.5307 | 0.2479 | 0.5273 | 0.5895 | 0.3591 | 0.4202 |
| tdcommons/cyp2c9-substrate-carbonmangels | pr_auc | 0.479 ± 0.028 | 0.3655 | 0.3356 | 0.4387 | 0.4259 | 0.4451 | 0.3527 | 0.3884 | 0.4336 | 0.4166 | 0.3487 |
| tdcommons/cyp2d6-substrate-carbonmangels | pr_auc | 0.670 ± 0.135 | 0.6466 | 0.6345 | 0.6524 | 0.7015 | 0.5947 | 0.5419 | 0.6269 | 0.6494 | 0.6688 | 0.6609 |
| tdcommons/cyp3a4-substrate-carbonmangels | roc_auc | 0.640 ± 0.012 | 0.6563 | 0.6653 | 0.6132 | 0.6056 | 0.6224 | 0.6268 | 0.6141 | 0.6481 | 0.6035 | 0.6234 |
| tdcommons/dili | roc_auc | 0.931 ± 0.009 | 0.8789 | 0.9309 | 0.9226 | 0.9087 | 0.8865 | 0.8357 | 0.8222 | 0.9443 | 0.9026 | 0.8617 |
| tdcommons/half-life-obach | spearmanr | 0.291 ± 0.045 | 0.3105 | 0.3192 | 0.3398 | 0.2688 | 0.2491 | 0.3061 | 0.2818 | 0.3372 | 0.0169 | 0.3128 |
| tdcommons/herg | roc_auc | 0.800 ± 0.016 | 0.7957 | 0.8007 | 0.8558 | 0.7052 | 0.8270 | 0.7496 | 0.8246 | 0.8337 | 0.6750 | 0.7800 |
| tdcommons/ld50-zhu | mean_absolute_error | 0.579 ± 0.028 | 0.6299 | 0.6355 | 0.5364 | 0.6174 | 0.6312 | 0.7032 | 0.6326 | 0.5851 | 0.6814 | 0.6346 |
| tdcommons/lipophilicity-astrazeneca | mean_absolute_error | 0.472 ± 0.002 | 0.7160 | 0.5847 | 0.4446 | 0.4563 | 0.5266 | 0.9461 | 0.5510 | 0.4901 | 0.7477 | 0.5121 |
| tdcommons/pgp-broccatelli | roc_auc | 0.942 ± 0.002 | 0.9205 | 0.8868 | 0.9342 | 0.8794 | 0.9250 | 0.7544 | 0.9128 | 0.9455 | 0.8516 | 0.9191 |
| tdcommons/ppbr-az | mean_absolute_error | 7.723 ± 0.089 | 9.9500 | 8.6974 | 7.8029 | 8.2003 | 8.1464 | 10.5731 | 9.2072 | 9.6623 | 9.4606 | 10.3105 |
| tdcommons/vdss-lombardo | spearmanr | 0.495 ± 0.024 | 0.5216 | 0.4872 | 0.5368 | 0.3285 | 0.4879 | 0.4301 | 0.3767 | 0.2968 | 0.4179 | 0.5887 |
