# Hankel Decay

How closely can two overlapping, exponentially decaying modes sit before a short noisy observation fails to distinguish them? This runnable experiment compares a Hankel matrix pencil against interpolated spectral peak picking on the same signals. It records every estimate, including growing poles and failures, so readers can compare success and inspect what went wrong.

## Reproduce

Python 3.12.14, NumPy 2.3.5 and SciPy 1.17.0 were used on Linux x86-64.

```sh
python -m pip install -r requirements.txt
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -m unittest -v
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python decay.py --out reproduced
```

Inspect `summary.json` for the prespecified contrast, `cells.csv` for all factor combinations, and `trials.jsonl` for seed, paired predictions, and truth. Exit code zero means the experiment ran. The hypothesis judgment is the `primary.supported` field. Last-bit floating point values can vary across BLAS builds.

## Question and results

The experiment uses a 25 percentage-point advantage over Hann FFT as its primary threshold. In the 64 trials in the primary contrast, both sorted frequency estimates came within 2 Hz of their targets in 64 pencil trials, 0 Hann trials and 6 rectangular FFT trials. The result supports the claim on this synthetic grid. Across all 768 trials the corresponding counts were 639, 202 and 364. The metric tests absolute frequency accuracy without a separate minimum estimate separation. [Protocol](protocol.md) · [Aggregate output](evidence/summary.json) · [Cell table](evidence/cells.csv)

### Damping accuracy

Each included trial contributes two errors, paired by sorted frequency with the true modes. The bounded refinement holds the pencil frequencies fixed and adjusts damping using waveform residuals.

| Trial group | Trials / rate estimates | Pencil MAE (s⁻¹) | Refined MAE (s⁻¹) |
| --- | ---: | ---: | ---: |
| All with two pencil modes | 759 / 1518 | 9.922 | 3.843 |
| Both frequencies within 2 Hz | 639 / 1278 | 1.743 | 1.407 |
| Primary contrast | 64 / 128 | 0.5041 | 0.5043 |

Nine trials had fewer than two positive-angle poles and are excluded from both damping estimates. The fitted method returned rates for all 759 eligible trials without fallback. It met the V3 threshold with a 61.3% pooled MAE reduction and 19.2% reduction in the subset meeting the frequency tolerance. The largest signed error by absolute value went from +1240.47 to +73.00 s⁻¹ pooled, and from +25.97 to +20.26 s⁻¹ in that subset. The imposed 0–80 s⁻¹ bound directly limits the pooled worst error. A post hoc check that clips the original pencil rates to the same bounds yields pooled MAE of 4.728 s⁻¹ and conditional MAE of 1.743 s⁻¹. All three comparisons use the same eligible trials. [Per-trial evidence](evidence/trials.jsonl)

The V0 noiseless check recovered tones at 177 and 184 Hz with decay rates of 7 and 11 s⁻¹ to better than 0.001 in each unit. Its calculation and the FFT frequency check are in `test_decay.py`. V1 introduces the paired parameter sweep, bounded frequency criterion, alternative FFT window, machine-readable raw trials, and explicit failure accounting.

## Method

Successive length-40 blocks of the 96 samples form two Hankel arrays offset by one sample. For the first array's rank-four SVD, the algorithm projects the offset array onto the retained left and right spaces and divides by the retained singular values. Eigenvalues of that reduced matrix give poles. Pole angle gives frequency and negative log magnitude gives decay rate. Two positive-angle poles are expected for two real modes under the assumptions. This needs enough signal energy in the fourth singular direction and distinct poles away from DC and Nyquist.

The baseline takes the strongest two local maxima of a zero-padded magnitude spectrum and refines each on three adjacent log-magnitude values. The Hann window suppresses sidelobes at the cost of a wider main lobe. The rectangular check helps identify how much that choice matters. This compares with a common peak-picking workflow. More elaborate frequency estimators such as nonlinear variable projection are outside the comparison.

Both methods receive the number of modes. Equal initial amplitudes, a narrow center-frequency range and constant exponential rates limit inference. Noise uses a Gaussian draw rescaled to the exact target SNR. The resulting direction is uniform on the sample-space sphere, and fixing its length couples the samples. Trials reuse seeds across conditions to preserve the midpoint, phases and noise direction, so results pooled across cells are descriptive counts. The broad-grid result also includes easier cases and cannot set a single separation requirement for measurements. Colored noise, unknown order, weak secondary modes and systematic outliers remain untested.

## References and decisions

- Hua and Sarkar established the matrix-pencil method for damped and undamped sinusoids in noise. The project applies its parameter-estimation question to a paired benchmark and uses the paper’s shifted Hankel construction and SVD truncation. [Hua and Sarkar paper](https://www.math.ucdavis.edu/~saito/data/sonar/HuaSarkarPencilMethod.pdf)
- SciPy's periodogram documentation was consulted for the distinction between window length and FFT length. The baseline implements magnitude peak selection with NumPy and keeps the FFT length and two windows explicit. [SciPy periodogram documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html)
- Julius O. Smith's spectral analysis chapter supplied the quadratic interpolation rule. The benchmark includes interpolation in both baselines so coarse bin rounding does not account for the observed advantage. [Quadratic interpolation](https://www.dsprelated.com/freebooks/sasp/Quadratic_Interpolation_Spectral_Peaks.html)
- NumPy's v2.3.5 linear-algebra implementation was checked for thin SVD shape conventions and eigenvalue semantics. The benchmark uses only public APIs and records the installed version. [NumPy source](https://github.com/numpy/numpy/blob/v2.3.5/numpy/linalg/_linalg.py)

All signals are generated from the stated equations and seeds. No external data or model is required. The V1 research design, implementation and reproduction were independently reviewed at commit `fbf8bf0`. See the review notes for fixes and the current independent verification status. [Review notes](review.md)
