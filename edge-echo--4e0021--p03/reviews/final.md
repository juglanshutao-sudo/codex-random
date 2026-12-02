# Final independent replication · padding length sensitivity

Reviewer /root/catchword, 2026-12-02. Archived 59e329711ea4f9d3cc8997f4741dccbe949bcf91:edge-echo--4e0021--p03 into /tmp/cw-p03v3-XaoiYK. Linux, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. Scope covers V3’s 810 paired estimates, the conclusion about longer padding and regression of the frozen V1 study.

```sh
python -m unittest -v
python padding_sweep.py > fresh-padding.csv
cmp evidence/padding.csv fresh-padding.csv
python edge_echo.py study --out fresh-study
diff -qr evidence/study fresh-study
python independent.py
```

All nine tests passed. The padding table matched byte for byte (SHA-256 a64f7ff9f432d9690166740809d74cfde551e5b5e30b4e6a617460a097e69edf). All four frozen study files also matched. H1/H2/H3 qualifying counts were 13/54, 54/54 and 54/54.

For the independent.py check I reconstructed all five histories on indices −8192…8191, multiplied their Fourier coefficients by the squared digital Butterworth magnitude, inverse transformed, and took the observation window. For each padding method independently created the crop extension with NumPy edge/reflect padding and ran lfilter forward and backward, initializing each pass to its first sample times the constant-input steady state. From absolute errors recomputed the worst endpoint and enumerated every symmetric trim to identify the longest interval meeting tolerance 0.01. Repeated for both default length 3(order+1) and length N−1. No project functions were imported.

Across 1,620 estimates, largest discrepancy from reported endpoint error was 8.00e−15. Across 810 paired changes, largest discrepancy was 1.35e−14. All 1,620 retained counts matched. Using tolerance 1e−12, longer odd padding improved 119 cases and worsened 151; even padding improved 157 and worsened 113. Constant padding improved 164, worsened 57 and tied on 49. At N=32, phase 0, order 2, cutoff 0.06, longer odd padding reduced harmonic-history error by 0.05905237 and increased held-history error by 0.05905237. The same observation and filter therefore supply both signs.

**Disposition.** The V3 sensitivity result and V1 fixed panel reproduced. The frequency-domain check and comparator share the Butterworth family and synthetic input model. This comparison evaluates the two specified pad lengths, not an optimum over every length or unknown real-world continuation.
