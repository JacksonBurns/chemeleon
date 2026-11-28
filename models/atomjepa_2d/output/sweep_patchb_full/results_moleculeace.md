# Atom-JEPA 2D finetune — moleculeace (pretrained)

| benchmark | main metric | n seeds | value (mean ± std) | shuffled ctrl |
| CHEMBL1862_Ki | overall_test_rmse | 5 | 0.738 ± 0.008 | - |
| CHEMBL1871_Ki | overall_test_rmse | 5 | 0.652 ± 0.018 | - |
| CHEMBL2034_Ki | overall_test_rmse | 5 | 0.725 ± 0.019 | - |
| CHEMBL2047_EC50 | overall_test_rmse | 5 | 0.614 ± 0.009 | - |
| CHEMBL204_Ki | overall_test_rmse | 5 | 0.752 ± 0.015 | - |
| CHEMBL2147_Ki | overall_test_rmse | 5 | 0.627 ± 0.014 | - |
| CHEMBL214_Ki | overall_test_rmse | 5 | 0.648 ± 0.006 | - |
| CHEMBL218_EC50 | overall_test_rmse | 5 | 0.715 ± 0.009 | - |
| CHEMBL219_Ki | overall_test_rmse | 5 | 0.675 ± 0.009 | - |
| CHEMBL228_Ki | overall_test_rmse | 5 | 0.651 ± 0.022 | - |
| CHEMBL231_Ki | overall_test_rmse | 5 | 0.718 ± 0.011 | - |
| CHEMBL233_Ki | overall_test_rmse | 5 | 0.789 ± 0.010 | - |
| CHEMBL234_Ki | overall_test_rmse | 5 | 0.660 ± 0.006 | - |
| CHEMBL235_EC50 | overall_test_rmse | 5 | 0.677 ± 0.012 | - |
| CHEMBL236_Ki | overall_test_rmse | 5 | 0.740 ± 0.009 | - |
| CHEMBL237_EC50 | overall_test_rmse | 5 | 0.779 ± 0.013 | - |
| CHEMBL237_Ki | overall_test_rmse | 5 | 0.715 ± 0.008 | - |
| CHEMBL238_Ki | overall_test_rmse | 5 | 0.626 ± 0.011 | - |
| CHEMBL239_EC50 | overall_test_rmse | 5 | 0.712 ± 0.007 | - |
| CHEMBL244_Ki | overall_test_rmse | 5 | 0.705 ± 0.006 | - |
| CHEMBL262_Ki | overall_test_rmse | 5 | 0.706 ± 0.010 | - |
| CHEMBL264_Ki | overall_test_rmse | 5 | 0.614 ± 0.004 | - |
| CHEMBL2835_Ki | overall_test_rmse | 5 | 0.429 ± 0.022 | - |
| CHEMBL287_Ki | overall_test_rmse | 5 | 0.705 ± 0.009 | - |
| CHEMBL2971_Ki | overall_test_rmse | 5 | 0.601 ± 0.009 | - |
| CHEMBL3979_EC50 | overall_test_rmse | 5 | 0.658 ± 0.003 | - |
| CHEMBL4005_Ki | overall_test_rmse | 5 | 0.670 ± 0.021 | - |
| CHEMBL4203_Ki | overall_test_rmse | 5 | 0.896 ± 0.018 | - |
| CHEMBL4616_EC50 | overall_test_rmse | 5 | 0.687 ± 0.012 | - |
| CHEMBL4792_Ki | overall_test_rmse | 5 | 0.624 ± 0.007 | - |

## Main metric vs published baselines

| benchmark | metric | Atom-JEPA-2D | RF-Morgan | RF-Mordred | CheMeleon | Chemprop | fastprop | GraphTM | Chemprop-Mordred | minimol | MolCLR | MoLFormer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CHEMBL1862_Ki | overall_test_rmse | 0.738 ± 0.008 | 0.7878 | 0.7779 | 0.7783 | 0.9475 | 0.7987 | 1.0964 | 0.8473 | 0.7162 | 1.0033 | 0.7848 |
| CHEMBL1871_Ki | overall_test_rmse | 0.652 ± 0.018 | 0.6665 | 0.7034 | 0.6770 | 0.8123 | 0.7237 | 0.8729 | 0.6862 | 0.7001 | 0.8824 | 0.7467 |
| CHEMBL2034_Ki | overall_test_rmse | 0.725 ± 0.019 | 0.7362 | 0.6825 | 0.6828 | 0.8946 | 0.7232 | 0.8669 | 0.7463 | 0.6491 | 0.9123 | 0.7526 |
| CHEMBL2047_EC50 | overall_test_rmse | 0.614 ± 0.009 | 0.6179 | 0.6440 | 0.6127 | 0.7207 | 0.6944 | 0.7749 | 0.7091 | 0.5863 | 0.8119 | 0.6315 |
| CHEMBL204_Ki | overall_test_rmse | 0.752 ± 0.015 | 0.7546 | 0.8349 | 0.6952 | 0.9397 | 0.8102 | 1.0846 | 0.8226 | 0.8312 | 1.1948 | 0.8113 |
| CHEMBL2147_Ki | overall_test_rmse | 0.627 ± 0.014 | 0.6715 | 0.7317 | 0.5668 | 0.8421 | 0.6612 | 1.0452 | 0.6643 | 0.6668 | 1.0908 | 0.6694 |
| CHEMBL214_Ki | overall_test_rmse | 0.648 ± 0.006 | 0.7047 | 0.7359 | 0.6519 | 0.7142 | 0.7143 | 0.9248 | 0.7480 | 0.6830 | 0.9702 | 0.7294 |
| CHEMBL218_EC50 | overall_test_rmse | 0.715 ± 0.009 | 0.6790 | 0.7480 | 0.6871 | 0.8285 | 0.7707 | 0.9515 | 0.7895 | 0.7094 | 0.9909 | 0.8145 |
| CHEMBL219_Ki | overall_test_rmse | 0.675 ± 0.009 | 0.7163 | 0.7823 | 0.6544 | 0.8392 | 0.7765 | 1.0072 | 0.7998 | 0.6836 | 1.0209 | 0.7540 |
| CHEMBL228_Ki | overall_test_rmse | 0.651 ± 0.022 | 0.6914 | 0.7583 | 0.6616 | 0.8110 | 0.7539 | 0.9373 | 0.7832 | 0.6975 | 1.0167 | 0.7958 |
| CHEMBL231_Ki | overall_test_rmse | 0.718 ± 0.011 | 0.7828 | 0.7312 | 0.6538 | 0.8251 | 0.7095 | 0.9546 | 0.7742 | 0.6847 | 0.9762 | 0.7640 |
| CHEMBL233_Ki | overall_test_rmse | 0.789 ± 0.010 | 0.7940 | 0.8219 | 0.7656 | 0.8873 | 0.8629 | 1.0865 | 0.8770 | 0.7986 | 1.0871 | 0.8320 |
| CHEMBL234_Ki | overall_test_rmse | 0.660 ± 0.006 | 0.6699 | 0.7331 | 0.6130 | 0.7545 | 0.6913 | 0.8724 | 0.7275 | 0.6858 | 0.9404 | 0.7430 |
| CHEMBL235_EC50 | overall_test_rmse | 0.677 ± 0.012 | 0.6394 | 0.6593 | 0.6845 | 0.7737 | 0.7127 | 0.9202 | 0.7509 | 0.6826 | 0.9096 | 0.7077 |
| CHEMBL236_Ki | overall_test_rmse | 0.740 ± 0.009 | 0.7129 | 0.7948 | 0.7199 | 0.8366 | 0.7637 | 0.9929 | 0.7998 | 0.7699 | 1.0221 | 0.8402 |
| CHEMBL237_EC50 | overall_test_rmse | 0.779 ± 0.013 | 0.7234 | 0.8406 | 0.7447 | 0.9816 | 0.8369 | 1.0807 | 0.9237 | 0.8318 | 1.1693 | 0.7990 |
| CHEMBL237_Ki | overall_test_rmse | 0.715 ± 0.008 | 0.7289 | 0.7852 | 0.6818 | 0.7678 | 0.7491 | 0.9333 | 0.8154 | 0.7237 | 1.0500 | 0.7761 |
| CHEMBL238_Ki | overall_test_rmse | 0.626 ± 0.011 | 0.6127 | 0.6866 | 0.6051 | 0.8273 | 0.7419 | 0.8491 | 0.7857 | 0.6633 | 0.9808 | 0.6709 |
| CHEMBL239_EC50 | overall_test_rmse | 0.712 ± 0.007 | 0.6928 | 0.7680 | 0.6893 | 0.8185 | 0.7429 | 0.9767 | 0.7519 | 0.7087 | 0.9763 | 0.7720 |
| CHEMBL244_Ki | overall_test_rmse | 0.705 ± 0.006 | 0.7352 | 0.8401 | 0.6922 | 0.8989 | 0.7985 | 1.1179 | 0.8220 | 0.8344 | 1.0992 | 0.8651 |
| CHEMBL262_Ki | overall_test_rmse | 0.706 ± 0.010 | 0.6877 | 0.7966 | 0.6762 | 0.9628 | 0.7945 | 0.9504 | 0.8652 | 0.7610 | 1.0254 | 0.7624 |
| CHEMBL264_Ki | overall_test_rmse | 0.614 ± 0.004 | 0.6584 | 0.6492 | 0.5901 | 0.7070 | 0.6084 | 0.9266 | 0.6820 | 0.6549 | 0.9171 | 0.6371 |
| CHEMBL2835_Ki | overall_test_rmse | 0.429 ± 0.022 | 0.3867 | 0.4121 | 0.4447 | 0.6946 | 0.4443 | 0.4068 | 0.4648 | 0.4330 | 0.6355 | 0.4578 |
| CHEMBL287_Ki | overall_test_rmse | 0.705 ± 0.009 | 0.7509 | 0.6883 | 0.6768 | 0.8156 | 0.7158 | 1.0072 | 0.7431 | 0.6434 | 0.8759 | 0.7421 |
| CHEMBL2971_Ki | overall_test_rmse | 0.601 ± 0.009 | 0.6403 | 0.6983 | 0.6337 | 0.8968 | 0.6626 | 1.0068 | 0.6904 | 0.6689 | 0.9428 | 0.6710 |
| CHEMBL3979_EC50 | overall_test_rmse | 0.658 ± 0.003 | 0.6452 | 0.6823 | 0.6068 | 0.7202 | 0.6468 | 0.8601 | 0.6687 | 0.6481 | 0.9044 | 0.6956 |
| CHEMBL4005_Ki | overall_test_rmse | 0.670 ± 0.021 | 0.6554 | 0.6775 | 0.6709 | 0.7060 | 0.6696 | 0.8253 | 0.6554 | 0.6545 | 0.9407 | 0.7021 |
| CHEMBL4203_Ki | overall_test_rmse | 0.896 ± 0.018 | 0.8509 | 0.9496 | 0.8872 | 0.9699 | 0.9247 | 1.0569 | 0.9971 | 0.8517 | 1.0299 | 0.9744 |
| CHEMBL4616_EC50 | overall_test_rmse | 0.687 ± 0.012 | 0.7062 | 0.7161 | 0.7770 | 0.8143 | 0.7327 | 0.7906 | 0.7619 | 0.7323 | 0.8690 | 0.7891 |
| CHEMBL4792_Ki | overall_test_rmse | 0.624 ± 0.007 | 0.7205 | 0.7443 | 0.5627 | 0.8084 | 0.6943 | 0.8483 | 0.7254 | 0.6902 | 0.9597 | 0.6841 |
