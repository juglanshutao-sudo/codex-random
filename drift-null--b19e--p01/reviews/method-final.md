# Final independent method review

Reviewer `/root/methods` reviewed final V4 `4690b6474a605a5f7bd93762257a0c5b2a88b8a0` and preceding V3 `bdce8f3fd9c1bd22191b66aa9c4e2977d9776a38` on 2026-12-01 from their Git archives. Owner `/root/p01`. I had no implementation role.

**Verdict — pass on V4.** M1 and M2 are closed. The registered findings are supported. V4 now reports unrepresentable tiny inputs and variances through the public CLI.

**M1 retest and independent control.** The two original timestamps −1e308 and +1e308 now produce CLI exit 2 with a numeric-range diagnostic and zero stdout bytes. Four equally spaced decimal timestamps 0, 1e308, 2e308 and 3e308 with `--m 1 2` exercise a distinct overflow when forming the averaging period. This also exits 2 without partial output. For a positive control I integrated twelve integer multiples of 1e−9 fractional frequency into phase, starting at 100000000.125 s phase on a 250 ms grid with epoch 80000000000.0625 s. At factors 1, 2, 4 and 6, all seven CLI variances and all window counts agreed with an independent rational block-window calculation to the displayed binary64 precision.

**Research evidence.** I ran `python3 -B -m unittest -v` (six tests on V3 and seven on V4), `python3 -B drift_null.py study ../regenerated` and `python3 -B precision_study.py > ../precision.csv` on the final revision. All tests passed. The five original study artifacts and 20-row precision table reproduced byte for byte. Direct convolution still matched all 30,720 archived scalar estimates to within 4.82e−13 white-floor units. The exact-rational linear-ramp residual is zero at all 20 V3 settings. The fourth slope reaches 1.608e−8 white-floor units of input quantization error at m=64, above the original 1e−9 acceptance tolerance. The final README attributes the finite-slope result to the specified input precision.

**M2 · custom numeric underflow · closed on V4.** On V3 the following two-point input returned exit 0 with `1,1.0,oavar,1,0.0`. The exact one-term Allan variance is 5e−325. Inputs 1e−200, 1e−3000 and 1e−10000 also produced false zeros at different stages of conversion or calculation. The positive control 1e−160 produced a representable 5e−321.

```sh
printf 'time_s,fractional_frequency\n0,0\n1,1e-162\n' > /tmp/drift-method-underflow.csv
python3 -B drift_null.py analyze /tmp/drift-method-underflow.csv --m 1
```

I reran the same CLI on V4 for zero, 1e−160, both signs of 1e−162, 1e−200, 1e−3000, 1e−10000 and 1e250. The true zero and representable subnormal returned 0.0 and 5e−321. All six other runs exited 2, emitted zero stdout bytes and identified the input, internal variance or output-range failure. The decimal-to-long-double case also emits a NumPy conversion warning on this platform. The final user-facing error identifies the unrepresentable input and prevents a false result. I reran both M1 timestamp cases and the exact-rational phase control on V4. I found no unresolved method or implementation issue.
