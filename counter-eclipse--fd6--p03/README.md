# Counter Eclipse · 饱和计数器的双解

相同的平均读数可以来自两种不同的入射光强。给光子计数器换上一片透过率已知的滤片，用两段曝光判别高低支。在预先登记的通量对上，分时法判对 **767/768**，单次无滤片的低支反演判对 **384/768**，全程加滤片的低支反演判对 **768/768**。在更强通量下，滤片自身也会饱和。

[实测结果与失效种子](REPORT.md) · [登记设计](DESIGN.md) · [实验口径](PROTOCOL.md) · [迭代记录](ITERATIONS.md)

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

Raw rows identify a condition by `group,x,duration,open_fraction,nominal,actual,model` and replicate by `seed_index`. Two independent 64-bit seed fields reconstruct the stationary streams, which start at time zero with a generated prehistory. Each row keeps full and prefix counts, method statuses and incident-rate estimates. For a valid single-arm estimate its lower endpoint is the reported rate and its upper endpoint is stored alongside the number of mean-equation solutions. A blank estimate records rejection. A valid dual estimate is a single ratio estimate; its CLI `solutions` array is unused. Each [summary row](results/summary.csv) records valid, wrong, correct and rejected counts and conditional median and 90th percentile absolute relative errors. Divide the counts by `n` for rates. The crest has blank branch statistics. Across condition grids, the same flux and seed index reuse underlying randomness. Primary intervals use only the two designated primary cells.

The optional research figure uses matplotlib 3.6+ and regenerates with `python3 figure.py`. [Download figure](results/regimes.png)

## Provenance

Project owner P03 authored the software, protocol, generated synthetic timelines, bootstrap and figure for batch 20261201-fd6c785e3e. The experiment uses Python’s Mersenne Twister and exponential interarrival generator, with SHA-256 domain-separated seeds. Recorded outputs used CPython 3.12.14 on Linux. The reference links in [DESIGN.md](DESIGN.md) document the external detector work. There are no third-party datasets or copied figures. Source and generated materials are distributed under the [MIT license](LICENSE).
