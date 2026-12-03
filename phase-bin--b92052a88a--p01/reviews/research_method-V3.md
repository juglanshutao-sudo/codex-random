# P01 V3 independent method check

**通过（预设总体方差实验、审查所列稀有格挑战及均匀分布连续相位解）。** Reviewer `/root/research_method`. Frozen V3 `ab57542e5c46076c82ec6915e7e44f77eccfc682`, compared to my V1 `56949631ef0c2dc276ecfa8d570ecc3e864dd726`. Independent tracked-blob checkout, Linux, CPython 3.12.14 standard library.

I ran the following in the V3 project with fresh output directories.

```sh
python verify.py
python phasebin.py case --shape mixture --step 5 --phase .17 --width .075 --out rare
python phasebin.py case --shape mixture --step 5 --phase .83 --width .075 --out mirror
python phasebin.py sweep examples/hidden-window.json --out hidden
```

V1 reported zero variance for my first input. The revised CLI and its archived per-cell records support a variance of 1.9985469253065454e-17. Independent normal-tail integration from my V1 report gives 1.998546925306457e-17, a relative difference of 4.42e-14. Reflecting the phase to .83 gives the same variance and reverses the sign of the error mean (+.85 to −.85). The two-pass weighted calculation anchors the coordinates on the dominant cell and avoids subtracting two nearly equal origin-based moments.

The new uniform run with h=.64 gives 32 corrected winners on its 32 distinct sampled phases, zero sampled crossings, and four roots in the separate analytic output. The raw-favouring intervals have lengths .006824851132941344 apiece. The endpoint-cell decomposition exhausts the uniform support transitions over one period; its roots and midpoint labels refer to the continuous ideal model. All 594 archived sweep rows, 54×5 independent bin comparisons, 640 analytic biases and 160 analytic roots passed the supplied verifier. Both compared estimators share the same probabilities and population variance target.

The two uniform endpoint cases now credit Schneeweiss et al. and reproduce their respective biases. The piecewise phase solver adds a continuous uniform result. Gaussian and mixture roots remain sampled; frequency-domain quantisation theorems, finite-sample noise and clipped instruments are outside the implemented scope. V1 M1 is closed.
