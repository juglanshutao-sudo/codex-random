# Hankel Decay

How closely can two overlapping, exponentially decaying modes sit before a short noisy observation fails to distinguish them? This runnable experiment compares a Hankel matrix pencil against interpolated spectral peak picking on the same signals. It records every estimate, including growing poles and failures, so readers can compare success and inspect what went wrong.

## Reproduce

Python 3.12 and NumPy 2.3.5 were used on Linux x86-64. NumPy is the only dependency.

```sh
python -m pip install -r requirements.txt
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -m unittest -v
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python decay.py --out reproduced
```

Inspect `summary.json` for the prespecified contrast, `cells.csv` for all factor combinations, and `trials.jsonl` for seed, paired predictions, and truth. Exit code zero means the experiment ran. The hypothesis judgment is the `primary.supported` field. Last-bit floating point values can vary across BLAS builds.

## Question and results

The [experiment protocol](protocol.md) specifies the factor grid and a 25 percentage-point threshold for the primary comparison. In that contrast, the pencil found both frequencies within 2 Hz in 64 of 64 trials, compared with 0 for the Hann baseline and 6 for rectangular FFT. The result supports the specific claim on this synthetic grid. Across all 768 trials the counts were 639, 202 and 364 respectively. See the [aggregate output](evidence/summary.json) and [cell table](evidence/cells.csv).

Damping was estimated by the pencil only. Among trials with two reported modes, it achieved 0.504 s⁻¹ mean absolute damping error in the primary contrast and 9.92 s⁻¹ over the full grid. Nine trials produced fewer than two positive-angle poles. The largest signed damping error was +1240.47 s⁻¹, showing why frequency resolution and damping error need to be assessed separately.

The V0 noiseless check recovered tones at 177 and 184 Hz with decay rates of 7 and 11 s⁻¹ to better than 0.001 in each unit. Its calculation and the FFT frequency check are in `test_decay.py`. V1 introduces the paired parameter sweep, bounded frequency criterion, alternative FFT window, machine-readable raw trials, and explicit failure accounting.

## Method

Successive length-40 blocks of the 96 samples form two Hankel arrays offset by one sample. For the first array's rank-four SVD, the algorithm projects the offset array onto the retained left and right spaces and divides by the retained singular values. Eigenvalues of that reduced matrix give poles. Pole angle gives frequency and negative log magnitude gives decay rate. Two positive-angle poles are expected for two real modes under the assumptions. This needs enough signal energy in the fourth singular direction and distinct poles away from DC and Nyquist.

The baseline takes the strongest two local maxima of a zero-padded magnitude spectrum and refines each on three adjacent log-magnitude values. The Hann window suppresses sidelobes at the cost of a wider main lobe. The rectangular check helps identify how much that choice matters. This compares with a common peak-picking workflow. More elaborate frequency estimators such as nonlinear variable projection are outside the comparison.

Both methods receive the number of modes. Equal initial amplitudes, a narrow frequency region, constant exponential rates and additive Gaussian noise limit inference. Trials reuse seeds across conditions to preserve phase and noise direction for factorial comparison, so results pooled across cells are descriptive counts. The broad-grid result also includes easier cases and cannot set a single separation requirement for measurements. Colored noise, unknown order, weak secondary modes and systematic outliers remain untested.

## References and decisions

- Hua and Sarkar established the matrix-pencil method for damped and undamped sinusoids in noise. The publication identity was checked against Crossref. The project applies its parameter-estimation question to a compact paired resolution benchmark. [Paper record](https://doi.org/10.1109/29.56027)
- SciPy's periodogram documentation was consulted for the distinction between window length and FFT length. The baseline implements magnitude peak selection with NumPy and keeps the FFT length and two windows explicit. [SciPy periodogram documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html)
- Julius O. Smith's spectral analysis chapter supplied the quadratic interpolation rule. The benchmark includes interpolation in both baselines so coarse bin rounding does not account for the observed advantage. [Quadratic interpolation](https://www.dsprelated.com/freebooks/sasp/Quadratic_Interpolation_Spectral_Peaks.html)
- NumPy's v2.3.5 linear-algebra implementation was checked for thin SVD shape conventions and eigenvalue semantics. The benchmark uses only public APIs and records the installed version. [NumPy source](https://github.com/numpy/numpy/blob/v2.3.5/numpy/linalg/_linalg.py)

All signals are generated from the stated equations and seeds. No external data or model is required. Independent reviews, V2 and V3 are pending.
