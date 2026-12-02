# Counter Eclipse · 饱和计数器的双解

这是一个理想探测器的模拟实验。相同的平均读数可以来自两种不同的入射光强。给光子计数器换上一片透过率已知的滤片，用两段曝光判别高低支。在预先登记的通量对上，分时法判对 **767/768**，单次无滤片的低支反演判对 **384/768**，全程加滤片的低支反演判对 **768/768**。在更强通量下，滤片自身也会饱和。

[模拟结果与失效种子](REPORT.md) · [登记设计](DESIGN.md) · [实验口径](PROTOCOL.md) · [迭代记录](ITERATIONS.md)

## Quick start

Run from this directory with Python 3.10+. The simulation, CLI, tests and numerical outputs use the standard library.

```sh
python3 eclipse.py --help
python3 eclipse.py trace --rate 3 --duration 10 --seed 41
python3 eclipse.py infer --open-count 152 --open-time 500 --filtered-count 166 --filtered-time 500
python3 -m unittest -v
python3 eclipse.py study --out /tmp/eclipse-reproduction
```

The trace gives separate time origins for the open and filtered exposures. Negative times give the stationary initialization history. A positive-time loss can shift `ready_after` even when the recorded count stays constant. Compare the same command with `--model nonprolongable`. Rate is incident arrivals per time unit, and total duration is shared between the arms according to `--open-fraction`. Choose one unit for all times.

For the example counts, the open mean admits incident rates 0.50243 and 1.75080. The independent filtered exposure gives a dual mean-ratio estimate of 1.75066. Under `infer`, single-arm estimates use that arm’s supplied duration. In `study`, the baselines each receive the whole time budget. All inversions assume the prolongable model. For zero dead time the dual formula changes to the ordinary pooled Poisson exposure estimator. See the recorded [trace](results/example-trace.csv) and [inference](results/example-inference.json).

## Reproduce and inspect

```sh
python3 probe.py
python3 validate.py
gzip -dc results/trials.csv.gz | head -n 3
cmp results/trials.csv.gz /tmp/eclipse-reproduction/trials.csv.gz
cmp results/summary.csv /tmp/eclipse-reproduction/summary.csv
cmp results/paired.json /tmp/eclipse-reproduction/paired.json
```

Raw rows identify a condition by `group,x,duration,open_fraction,nominal,actual,model` and replicate by `seed_index`. Two independent 64-bit seed fields reconstruct the stationary streams, which start at time zero with a generated prehistory. Each row keeps full and prefix counts, method statuses and incident-rate estimates. For a valid single-arm estimate its lower endpoint is the reported rate and its upper endpoint is stored alongside the number of mean-equation solutions. A blank estimate records rejection. A valid dual estimate is a single ratio estimate; its CLI `solutions` array is unused. To replay both primary prefixes of the lone failed ratio trial, run `python3 eclipse.py trace --rate .5 --duration 1000 --trial-index 382`. The event rows contain 170 counted open arrivals and 59 counted filtered arrivals. Use the published binary64 `x`, actual transmission, duration, allocation and model to replay other rows.

Each [summary row](results/summary.csv) records valid, wrong, correct and rejected counts and conditional median and 90th percentile absolute relative errors. Divide the counts by `n` for rates. The crest has blank branch statistics. Across condition grids, the same flux and seed index reuse underlying randomness. Primary intervals use only the two designated primary cells.

The optional research figure uses matplotlib 3.6+ and regenerates with `python3 figure.py`. [Download figure](results/regimes.png)

## Finite-count design diagnostic

```sh
python3 eclipse.py design --duration 100 --transmission .35 --open-fraction .5
python3 diagnostic.py --out /tmp/eclipse-design
```

The decision here assumes exactly two known candidate fluxes with equal prior weight. The analytic count distribution gives wrong-decision probabilities for open-only, filtered-only and split exposures. At T = 100 they are 50%, 0.305% and 2.683% respectively. The command uses normalized dead-time units and supports acquisitions up to 2000τ. [Derivation, assumptions and numerical controls](FINITE_COUNTS.md)

In `infer`, the CLI preserves the supplied decimal open time, filter time and transmission when comparing count ratios. A positive-count ratio exactly one returns `nonpositive`. A representable positive neighbor is preserved even if the two transmissions round to the same binary floating-point number. Printed rates are binary64 estimates.

## Provenance

Project owner P03 authored the software, protocol, generated synthetic timelines, bootstrap and figure for batch 20261201-fd6c785e3e. The experiment uses Python’s Mersenne Twister and exponential interarrival generator, with SHA-256 domain-separated seeds. Recorded outputs used CPython 3.12.14 on Linux. The reference links in [DESIGN.md](DESIGN.md) document the external detector work. There are no third-party datasets or copied figures. Source and generated materials are distributed under the [MIT license](LICENSE).
