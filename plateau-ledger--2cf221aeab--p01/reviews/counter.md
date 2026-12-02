# P01 independent reproduction and counterexamples

**Verdict: revise the fit CLI. The study and its rejection of H1 reproduce.**

Batch 20261201-2cf221aeab, source fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd. I used `git ls-tree` and `git show REV:path` to extract every project blob to a private temporary directory, and ran the commands there on Python 3.12.14. No author files were changed.

I read DESIGN.md, README.md, calibration.py, ledger.py and study.py. `./verify.sh` exited 0. It reran three tests, the example CLI, and the 576-row study with byte comparisons of the example, raw and summary outputs. For a separate numerical check, `python counter-check.py PROJECT_DIR` regenerates all training and independent held-out samples with the documented seeds, fits SciPy isotonic_regression, and uses NumPy interpolation and reductions. All four metrics for all 576 rows agreed within 2.09e-17. On the low-noise ramp both clean paired medians were 0. The local dip lost to the means in 32/32 pairs for each noise level, with median increases of 0.00776805 and 0.00621439. NumPy 2.3.5, SciPy 1.17.0.

**Open finding P01-R1 — valid signed measurements lose their pooled mean.** With the following UTF-8 CSV, `python ledger.py fit cancel.csv` succeeds and returns one three-sample block of mean 0.0 and fitted values [0,0,0].

```csv
x,y
0,1e16
1,1
2,-1e16
```

Every observation is exactly representable in binary64, the sequence decreases, and the single optimal block has mean 1/3. Merging the first two blocks rounds away the 1 before the opposite term arrives. The user sees a wrong fitted value at every level. Retain an accurate expansion or exact sum across level and block merges, or detect and reject values whose pooled fit cannot be computed reliably. Accept when this case returns the rounded 1/3 at all levels (or a documented precision error), and the ordinary study still reproduces.
