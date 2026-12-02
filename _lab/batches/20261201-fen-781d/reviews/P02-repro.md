# P02 independent reproduction and counterexamples

Reviewer /root/p12. Author /root/p02. Read and executed frozen project 1a61dcbff88645c08d4289a536a7dda3434956b3 on Linux, CPython 3.12.14. All reviewer outputs were in fresh /tmp directories.

Ran `python3 -B -m unittest -v` (5 pass) and `python3 -B experiment.py --out /tmp/fen-p12-independent-p02`. Each output matched its frozen counterpart byte for byte (SHA-256 observations 9f11f8874d744803c79f4152c86f09b5501546fa0a49c82682cea9db7d1ebd7d, seed table ecb24c153dc4af175dd8b3e5eaa01e3397df6c3443e18d15af5cb86917d217c1, results 3a500b00f804a63a9ac05e960b31623f1042aded14736fa7563b38f53f08545c). An independent CSV scan checked that the inspection falls in its half-open cycle, full wait equals cycle end minus tick, recorded wait is the minimum of horizon and residual, and censoring is strict. All 73,728 observations passed, 8,192 in each of nine conditions.

Independently summed min(h,r) over every residual and closing horizon for constant gaps. For (gap,window) (1,1), (4,1), (4,256), (256,1) mean recorded waits were 1, 1, 1275/512, 1 respectively, exactly matching renewal.exact. A constant gap has zero inspection-length inflation yet can have arbitrarily severe truncation as the gap grows for window 1. This supports the separation of the two effects.

Ran an additional holdout using `--first-seed 2020 --seeds 8 --paths 128`. Both capped-law thresholds still held (W16 67.95%, W256 17.23%). The two-point W256 estimate became −2.05%, corroborating the README's point about ratios to a theoretical denominator. This holdout does not increase the scope of the registered evidence. No blocking reproduction issue. The registered result is supported in its stated discrete finite setting.
