| benchmark | metric | untuned | tuned | delta | RF-Morgan | CheMeleon |
|---|---|---|---|---|---|---|
| `CHEMBL1862_Ki` | mae | 0.870 ± 0.045 | 0.910 ± 0.005 | +0.040 | - | - |
| `CHEMBL231_Ki` | mae | 1.094 ± 0.019 | 1.053 ± 0.009 | -0.041 * | - | - |
| `CHEMBL233_Ki` | mae | 0.968 ± 0.017 | 1.005 ± 0.015 | +0.037 | - | - |
| `CHEMBL234_Ki` | mae | 0.826 ± 0.007 | 0.856 ± 0.008 | +0.030 | - | - |
| `CHEMBL235_EC50` | mae | 0.799 ± 0.015 | 0.825 ± 0.011 | +0.026 | - | - |
| `CHEMBL237_Ki` | mae | 0.893 ± 0.014 | 0.925 ± 0.021 | +0.032 | - | - |
| `CHEMBL238_Ki` | mae | 0.897 ± 0.022 | 0.937 ± 0.007 | +0.040 | - | - |
| `CHEMBL239_EC50` | mae | 0.841 ± 0.018 | 0.842 ± 0.008 | +0.001 | - | - |
| `CHEMBL244_Ki` | mae | 1.137 ± 0.009 | 1.203 ± 0.024 | +0.065 | - | - |
| `CHEMBL262_Ki` | mae | 0.924 ± 0.016 | 0.915 ± 0.004 | -0.010 * | - | - |
| `CHEMBL2835_Ki` | mae | 0.387 ± 0.022 | 0.393 ± 0.009 | +0.007 | - | - |
| `CHEMBL4005_Ki` | mae | 0.801 ± 0.009 | 0.767 ± 0.010 | -0.034 * | - | - |

tuned beats untuned on 3/12 common benchmarks
tuned-only (new canonical) benchmarks: ['CHEMBL1871_Ki', 'CHEMBL2034_Ki', 'CHEMBL2047_EC50', 'CHEMBL204_Ki', 'CHEMBL2147_Ki', 'CHEMBL214_Ki', 'CHEMBL218_EC50', 'CHEMBL219_Ki', 'CHEMBL228_Ki', 'CHEMBL236_Ki', 'CHEMBL237_EC50', 'CHEMBL264_Ki', 'CHEMBL287_Ki', 'CHEMBL2971_Ki', 'CHEMBL3979_EC50', 'CHEMBL4203_Ki', 'CHEMBL4616_EC50', 'CHEMBL4792_Ki']
