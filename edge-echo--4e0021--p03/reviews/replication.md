# Independent replication and counterexamples · P03

Reviewer /root/catchword, independent of authorship. 2026-12-01. Source edge-echo--4e0021--p03 at 84a4301acddc0947dd3a1739c2acee1bf60b68c9 in fresh /tmp/cw-replica03. Linux x86_64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. Scope covers the fixed panel, extrapolation, independent reference generation, margins and the figure-input counterexample.

```sh
git archive 84a4301acddc0947dd3a1739c2acee1bf60b68c9:edge-echo--4e0021--p03 | tar -x -C /tmp/cw-replica03
cd /tmp/cw-replica03
python -m unittest -v
python edge_echo.py study --out new-study
diff -qr evidence/study new-study
python verify_independent.py
python edge_echo.py twins --length 63 --phase 0.25 --cutoff .9 --order 2
python edge_echo.py study --out new-study
```

All six tests passed. All four study files matched byte for byte, including gzip headers. The second attempt to use new-study returned status 2. The run produced 1,080 summaries and 20,160 sample/history rows. The largest context doubling difference was 5.162537064506978e−15.

I independently implemented periodic frequency-domain convolution on a 16,384-sample vector indexed −8192…8191, rebuilding all five history types from the protocol. At positive FFT-bin frequencies f in cycles/sample I multiplied the real FFT of each constructed history by 1/(1+(tan(πf)/tan(πc/2))^(2q)), then inverse transformed and extracted indices 0…N−1. This uses the squared bilinear Butterworth gain directly and neither SOS filtering nor the authors' long-context generator. Across all 270 histories the largest absolute reference discrepancy was 8.78×10⁻¹⁵. Independently scanning every candidate nonempty symmetric interval gave 51/44/44/49 missing for odd/even/constant/Gustafsson. The recomputed H1/H2/H3 numerators were 13/54, 54/54 and 54/54.

**Counterexample outside the frozen panel.** At N=63, phase 0.25, order 2, cutoff 0.9, even the largest half-gap was 0.05487279479674434 (index 0). The geometric half-gap argument survives and the 0.20 threshold depends on filter choice, consistent with the captioned scope.

**Figure defect.** I copied only the CSV header from new-study/samples.csv.gz into partial/samples.csv.gz, then ran `MPLCONFIGDIR=/tmp/cw-replica03/mpl python draw_demo.py --study partial --out partial/empty-curve.png`. It exited 0 and wrote a figure with the normal scientific title, axis labels and legends even though the dataset contained no observations. draw() selects rows without checking count or correspondence. Reject anything other than matching, unique indices 0…31 in both histories, identical crops and finite values, before creating the output. Recheck truncated, misordered and complete tables. The fixed released table is complete.

**Disposition.** Fixed research results reproduced unchanged. Repair and retest the optional figure path. This independent check addresses synthetic finite records and does not establish the plausibility of the hidden jumps for a physical sensor.
