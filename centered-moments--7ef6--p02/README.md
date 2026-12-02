# 方差的有效位 · Centered Moments

A partitioned sensor stream can have a baseline of 10¹² and ordinary fluctuations around one unit. Which aggregation can recover their variance? Feed in decimal readings, shift their baseline, change the arrival order or partition size, and compare five implementations against the exact variance of the numbers actually stored.

## Run a measurement

Use Python 3.12 with IEEE 754 binary64 floats. The project uses only the standard library. From this directory, run:

```sh
python variance.py --input examples/telemetry.txt --offset 1e12 --chunk 2
python variance.py --input examples/telemetry.txt --offset 1e12 --chunk 2 --trace --json
python variance.py --offset 1e9 --order sorted --seed 3 --chunk 16
python variance.py --offset 1e9 --order shuffled --seed 3 --chunk 16
python variance.py --help
```

For your own measurements, put one or several finite decimal numbers on each line. Spaces and newlines delimit readings, and a hash starts a comment. Specify the file with `--input` or pipe it through `--input -`. The default `given` order preserves arrival order. The decimal shift is applied to each exact input before a single conversion to binary64. Generated data uses the same pipeline. Change `--chunk` to control the size of successive partitions. In JSON, trace leaf ranges are zero-based with an exclusive end of `start+n`. Each tree's join refers to earlier IDs in that tree. Each record supplies count, mean and M2.

The first example's twelve readings produce stored sample variance 7666078763/8858370048, about 0.865405. Raw moments produce −195225786.18. Absolute errors for balanced and left merges are 0.000045837 and 0.000057062, respectively. Two-pass error is 5.53×10⁻⁹. The sign on the separate storage delta tells you how the initial binary conversion changed the source variance. If stored variance is zero, relative error is undefined and absolute error still has a meaning. In JSON, exact fractional fields retain values even when binary64 approximations underflow to zero or overflow to null. Individual methods report a nonfinite arithmetic status on overflow.

## What is being measured?

Every method uses the same ordered binary64 values and the sample denominator n−1. The raw method adds x and x² in ordinary sequential floating-point arithmetic and evaluates (sum(x²) − sum(x) × (sum(x)/n))/(n−1). Two-pass first estimates the mean with math.fsum, then uses math.fsum on squared deviations. Sequential Welford maintains (n, mean, M2) as values arrive.

Partitioned methods compute Welford states on contiguous leaves. For A and B, let d be mean(B) − mean(A) and w = nB/(nA+nB). The merged mean is mean(A) + d×w and the merged M2 is M2(A) + M2(B) + d²×nA×w. This last term captures spread *between* partitions. Empty states are identities. The balanced tree joins neighbors each round and promotes an odd tail. The left tree repeatedly adds the next leaf to the running aggregate. They use identical leaves.

The oracle converts each stored float to a Fraction and computes the mean and squared deviations in rational arithmetic. A second rational calculation uses the original decimals. Source-to-storage variance change and estimate-to-stored-reference error therefore have separate fields. The CLI buffers data to let the oracle, two-pass baseline, order experiments and trace see the same samples. The online kernels use constant state per accumulator.

## Registered results · V1

On 96 deterministic trials, the ratio of median absolute errors met the registered 100× criterion separately at 10⁹ and 10¹². None of the four centered methods yielded a negative variance. There were 24 trials per offset, comprising two orders of 12 seeded samples. The medians below are absolute errors in squared measurement units. The last column divides the raw median by the balanced median.

| Offset | Raw | Two-pass | Welford | Balanced | Left | Raw / balanced |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 2.00e−16 | 4.37e−17 | 2.09e−16 | 7.18e−17 | 1.20e−16 | 2.78 |
| 10⁶ | 5.96e−4 | 3.54e−17 | 4.11e−11 | 2.56e−11 | 2.57e−11 | 2.33e7 |
| 10⁹ | 639 | 1.41e−15 | 4.64e−8 | 1.74e−8 | 3.05e−8 | 3.68e10 |
| 10¹² | 6.71e8 | 3.95e−9 | 5.25e−5 | 2.13e−5 | 2.08e−5 | 3.15e13 |

Raw output was negative in 13/24 trials at 10⁹ and 14/24 at 10¹². The left tree had slightly smaller median error than the balanced tree at 10¹². Two-pass centered summation had the smallest median error at all four offsets. An operator who can reread these records has the option to exploit that second pass. A system that receives only partition summaries can use the merge and examine tree sensitivity.

The registered distribution is bounded, nearly unit-standard-deviation noise, with 257 values and leaf size 16. Results depend on distribution, chunking, arithmetic and order. They establish neither a universal error bound nor execution speed. Seed/order repetitions share samples. With offsets above source resolution, variability can disappear on storage: the sub-ULP edge fixture contains two distinct decimal readings around 10¹² and one distinct binary64 value. No aggregation scheme can recover the lost variation. Kernels can overflow at extreme magnitudes; exact-reference evaluation is intended for audit-sized datasets.

## Reproduce and inspect

```sh
python verify.py
python probe.py
python study.py /tmp/centered-moments-results
python -m unittest -v
```

`verify.py` runs eight kernel tests, regenerates the retained V0 probe, the 96-row matrix, six edge outcomes and the traced CLI demo, then checks the outputs byte for byte and exercises invalid input paths. A failed comparison exits nonzero. The study command prints its empirical verdict and writes raw data even when the hypothesis fails. The comparator gate and sampling design were fixed in [PROTOCOL.md](PROTOCOL.md).

| Stage | Goal and change | Result | Remaining question |
|---|---|---|---|
| V0 | Test a one-seed cancellation witness, identity and between-group correction before the full sweep | Both identities held. Two zero-spread groups merged to M2=16. Raw error at 10⁹ exceeded 641 in both orders. [Raw probe](evidence/v0.json) | A single seed could not decide the median threshold. |
| V1 | Add generated and file inputs, five baselines/trees, exact error decomposition, traces and the registered sweep | [All 96 trials](evidence/trials.csv), [order-specific summaries](evidence/summary.json), [edge cases](evidence/edge_cases.json), [demo trace](evidence/demo.json) | Heavy-tailed data, arbitrary partitioning, larger offsets and non-binary64 implementations are outside this registration. |

## Comparator evidence and provenance

Sources inspected 2026-12-01. The implementation, experimental protocol, generator and twelve-reading fixture are original work for this project. The examples are synthetic and contain no third-party measurements. All three references are cited for their descriptions and conventions. Their prose and example code are not bundled.

| Comparator | Observed capability | What this project adds for the operator |
|---|---|---|
| [John D. Cook, Accurately computing running variance](https://www.johndcook.com/blog/standard_deviation/) · page undated | Derives the one-pass Welford update, discusses cancellation and supplies a C++ accumulator. | Paired partition-tree experiments and exact source/storage error separation. |
| [Python statistics documentation](https://docs.python.org/3/library/statistics.html#statistics.variance) · rolling Python 3 reference | Defines sample and population variance, supports Fraction and specifies the minimum sample count. Documentation is distributed under the PSF license. | Exposes the reduction path and measures each method against the exact stored-input variance. |
| [Philippe Pébay, Sandia SAND2008-6212](https://www.sandia.gov/research/publications/details/formulas-for-robust-one-pass-parallel-computation-of-covariances-and-arbitr-2008-09-01/) · 2008-09-01 | Develops pairwise and incremental updates for centered moments and describes instability of raw power sums in distributed calculations. | Gives a runnable second-moment experiment, controlled order comparison and per-merge records. |

The need for numerical diagnostics is documented in Cook's cancellation example and Pébay's distributed-moment motivation. Applying those observations to partitioned telemetry is the project's use-case inference.


## Independent review and ULP-scale stress study

V2 reproduces the order-sensitive examples from all three [independent reviews](reviews/). Two exactly stored adjacent numbers at 2^52 have sample variance 1/2; two adjacent numbers at 2^53 have variance 2. A rounded running mean can collapse one order to zero. These discrepancies occur after storing the inputs. Regression tests cover both orders at both offsets and singleton versus two-sample leaves.

V3 adds `--shifted` to the public CLI. It translates samples by the first stored value, sums squared deviations around the mean of those offsets, and applies the residual-sum correction before dividing by n−1. This baseline preserves both adjacent-number variances, at the cost of extra materialized data and passes. On an extreme span an unrepresentable intermediate is recorded as nonfinite. The original five methods and frozen V1 evidence remain reproducible.

The supplement crosses three exponents, three spreads in representable units, two orders, four chunk sizes and four seeds. Against the exact stored-input reference, translated correction had smaller absolute error in **288/288** rows, tied in **0** and was worse in **0**. The rows reuse samples across chunk settings, so these counts are descriptive. The V1 hypothesis remains supported only for its specified data and partitions. Reproduce with `python sensitivity.py`. [Raw per-run exact errors](evidence/ulp-sweep.csv)
