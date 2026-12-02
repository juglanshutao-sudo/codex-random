# Ratio Compass

给定一对均值估计及其已知采样协方差，分母接近零时，95% 比值置信集可能由两条无界射线组成，也可能覆盖整条实数轴。在本次 27 个配对条件中，弱分母下 Fieller 集合有 94.04% 无界。相同样本上的一阶 delta 区间覆盖率从 51.99% 到 100%。

Ratio Compass lets a statistics student or quantitative analyst inspect a ratio confidence set, then reproduce a matched simulation of its coverage. It targets the ratio of two population means, with a nonzero population denominator. Its inputs are jointly normal estimates and their known sampling standard errors and correlation.

![Observed coverage of nominal 95% Fieller and delta sets across 27 conditions](evidence/coverage.png)

## Try one observation

Run from this directory. Tested with CPython 3.12.14 and NumPy 2.3.5. To install the single runtime dependency in a fresh environment, use `python3 -m pip install -r requirements.txt`.

```sh
python3 compass.py case --x 0.4 --y 3 --sx 1 --sy 1 --corr 0.25
```

Here X is the denominator. This example yields Fieller components (−∞, −1.251] and [1.120, ∞), whereas delta gives approximately [−28.340, 43.340]. Fieller excludes zero and accepts very large magnitudes. The difference matters whenever a finite interval would conceal a weak denominator. JSON encodes each component as a pair of closed finite bounds or null infinite ends. Decimal strings retain the platform's extended precision. Null for the entire delta interval indicates division by a zero observed denominator. [Recorded CLI output](evidence/disconnected.json)

## Reproduce the study

```sh
python3 compass.py run --out /tmp/ratio-compass-run
python3 -m unittest -v
python3 verify.py
```

The run writes three files into the specified directory, replacing files of the same names. Each row of summary.csv corresponds to one of 27 paired conditions. The three signal strengths reuse the same residual random numbers, so at a fixed ratio and correlation the Fieller hit flags are identical across strengths. For a saturated cell, an empirical MCSE of zero reflects the realized sample. More simulations may reveal rare failures.

| Artifact | Contents |
|---|---|
| [Protocol](PROTOCOL.md) | Frozen hypotheses, scenarios, analytic fixtures and thresholds |
| [Full report](results/report.md) | All 27 rows with coverage, topology and widths |
| [Summary CSV](results/summary.csv) | Exact counts, paired and marginal Monte Carlo errors, conditional and unconditional width comparisons |
| [Raw arrays](results/raw.npz) | draws has 8192 pairs of independent normal variates. outcomes has one row per summary row and one column per draw. Bits 0–2 encode bounded=0, disconnected=1, all=2, left ray=3, right ray=4. Bits 3 and 4 are Fieller and delta membership indicators. |
| [Reference comparisons](REFERENCES.md) · [Rounds](ROUNDS.md) | Sources and evidence by stage |

The Gaussian contrast Y−tX has variance sy²−2tρ sx sy+t²sx². The Fieller set contains every real t whose standardized contrast lies within the two-sided normal cutoff. A quadratic solver in standardized coordinates finds its components, including the exact one-sided boundary. The delta interval propagates uncertainty through the observed quotient using its gradient. Paired Monte Carlo errors reflect how often the methods disagree on the same trials.

This is a simulation with known covariance and no selection. A covariance matrix estimated from data, non-Gaussian mean estimates and an exactly zero population denominator require separate treatment. Finite width summaries select the observations yielding bounded Fieller answers. At d=0.25 this is about 6% of trials.

## Provenance

The study design, code, fixtures, simulation arrays and figure were created for this project. Numerical methods are attributed in the source comparisons. NumPy is a separately installed BSD-licensed dependency. Figure rendering optionally uses Matplotlib 3.10.8 under its own license; run `python3 figure.py` to regenerate the included PNG from the saved summary. The CLI and verification use only Python and NumPy. No source paper text, figures or third-party datasets are bundled.

## Tangency stress test

A second panel targets ellipses just touching the origin and denominator-zero axis. Against exact rational geometry, the first solver misclassified 24 of 838 deliberately difficult input tuples. The revised solver uses exact rational signs for ill-conditioned comparisons and 80-digit decimal arithmetic for their boundary roots. On this Linux build it classified all 838 correctly, including correlations one binary64 step from ±1 and a factor of 2⁴⁰ between measurement units. All 4,190 tested slope memberships matched the exact contrast inequality. This adversarial panel measures numerical reliability on chosen fixtures. The original 27-cell simulation supplies the coverage estimates. [Sensitivity protocol](SENSITIVITY.md) · [Full panel](evidence/stress/panel.csv) · [Earlier mismatches](evidence/stress/v2-mismatches.csv)

```sh
python3 stress.py --out /tmp/ratio-compass-stress
python3 compass.py case --x 2 --y 1 --confidence 1e-18
```

Tiny positive confidence levels use the central normal probability directly. The example yields a bounded set straddling 0.5. A confidence level too narrow to produce distinct endpoints in this build's floating-point format yields an explicit precision error. Endpoint rounding and the representation of long doubles depend on the target platform.
