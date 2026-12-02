# P02 correction signoff

Project ID `20261201-3b56c536-P02`. Reviewer `/root/research_methods`. Corrected pin `567da97e9f5fd1e3f57ed0d079f3d75b761fab42`. Tested common delivery commit `1d6b5d7bd09030d8cc46d751d062c015e33fde32`.

**PASS at 567da97e9f5fd1e3f57ed0d079f3d75b761fab42. Open findings: none.** The project tree is `53e77a513d049b3d89377a1679dda985c79d93da` at both this pin and the final common pin. On the first V3 pin, the sweep records and estimates were correct, but the attached protocol still declared the original single penalty, cap, and duration grid. The corrected protocol specifies all sweep levels, the capped-squared loss, the artifact condition and the tested-majority rule.

All 5,184 unique keys form the complete 3-penalty × 3-cap × 2-amplitude × 12-duration × 24-seed product. I recomputed thresholds from the per-trial indicators. Sixteen of eighteen first majorities hit the isolated noiseless prediction; the remaining two did not cross within twelve tested durations against a prediction of thirteen. These settings reuse 24 independent noise traces. They do not supply 5,184 independent error draws. An independent quadratic-time partitioner using exact fractions and independently regenerated signals matched the persistent indicator, event indicator and extra cuts on 32 pseudorandomly selected rows. All released sensitivity artifacts reproduced byte for byte.

The originally reported underflow is fixed. The one-sample fit at 1e−200 exits 2 with a representability diagnostic. A zero residual still reports 0 and the representable subnormal loss from 1e−160 still reports 1e−320. The documented nine-place measurement quantization continues to define the synthetic data model. Pending changes on the original V1 and first V3 protocol findings are closed.

The exact commands and environment are recorded in [the complete V3 retest](retest-b527ba16.md). [Independent executable check](retest-567da97e-driver.md) · [Independent raw results](retest-567da97e-driver.log) · [Project verifier raw output](retest-567da97e-verify.log).
