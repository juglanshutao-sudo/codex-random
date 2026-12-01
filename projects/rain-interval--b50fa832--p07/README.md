# Where Did the Rain Fall?

A tipping-bucket gauge records the instant a bucket fills. A hydrologist choosing a minute-by-minute reconstruction also needs to know how much water could move across a minute boundary without changing a single tip. This command-line audit reports the sharp marginal range of depths compatible with the record and a declared upper bound on rainfall intensity. It also exports two continuous-time, piecewise-constant rain histories for a target period.

![Two cumulative histories nearly reverse the placement of 0.2 mm of rain across two minutes. A second panel shows mean envelope width rising as the cap increases.](results/identification.png)

**Reading the example.** After a reset at zero, a 0.2 mm bucket next tips at 120 s. At a cap of 12 mm/h, the first minute may contain 0.001 mm or 0.199 mm while yielding exactly the same tip. The supremum is 0.2 mm. Placing that entire depth before 60 s would trigger a premature tip. The right panel pools the synthetic experiment's different bin durations, phases and bucket depths, giving each evaluated bin equal weight.

## Audit a tip record

Requires Python 3.10+ (tested on 3.12.14). Analysis, tests and regeneration of all CSVs use the standard library. Run from this directory.

```sh
python rain.py bounds examples/offset.csv --bucket-mm 0.2 --cap-mm-h 36 --bin-s 60
python rain.py witness examples/pair.csv --bucket-mm 0.2 --cap-mm-h 12 --start-s 0 --end-s 60 --mix 0.01
```

Supply a UTF-8 CSV with a single header `tip_s` and strictly increasing times in elapsed seconds from a common origin. Use a decimal or a fraction such as `185/3`. The first timestamp establishes a reset. It may be a known empty start or an actual tip. Each subsequent timestamp must be a consecutive, observed tip. Choose a cap (mm/h) appropriate for the incoming rain at the instrument. The shortest interval can give a necessary minimum cap. The record alone cannot establish an upper cap. An infeasible cap produces an error naming the interval and required minimum.

`--origin-s` shifts the bin grid (default 0). Bin times are right-closed, `(start, end]`, for terminal-tip counting. The first and last grid bins can be partial. Use the reported `observed_start_s` and `observed_end_s` to identify the actual target. No rainfall outside the reset-to-last-tip observation span enters any result. Each output row gives, in mm, the infimum, supremum, midpoint, uniform inter-tip assignment and accumulated depth of tips ending within the bin. Outputs use exact rational values that can be read with Python's `fractions.Fraction`.

The CLI marks whether the terminal-count estimate falls within the closed marginal bounds in its final column. Counting a whole bucket at the tip instant can exceed the physical cap. With tips at 0 and 120 seconds, a 0.2 mm bucket and a cap of 6 mm/h, the final ten seconds must contain exactly 1/60 mm; assigning the entire bucket there gives 1/5 mm, twelve times that bound. A value inside the bounds can still coincide with an unattainable limit. [Reproduce the ten-second audit](results/terminal-boundary.csv).

For example, the first row of [the offset audit](results/offset-bounds.csv) covers seconds 17–60 of grid bin 0–60. Its interval is 0 to 0.2 mm and its terminal count is zero. Intermediate bins can span many tips. To assess a longer target, request that bin directly. Sums of marginal extremes can exaggerate the amount of rain compatible with a contiguous aggregate.

The [witness CSV](results/pair-witness.csv) has a separate sequence of segments for each of the two traces. Integrate `rate_mm_h × elapsed seconds / 3600`, or sum `segment_mm`. Rates cover the entire support for each trace. A user-selected `0 < mix ≤ 1` chooses the fraction of uniform rate in each trace; decreasing it approaches the corresponding limit. At 1 the traces coincide under the default mixed construction. With `--exact-if-attainable`, each trace uses its exact marginal endpoint when possible and otherwise uses the requested mixture. The grid output gives separate `inf_attained` and `sup_attained` flags. For the two-minute example, zero in the first minute is attained by a dry minute followed by 12 mm/h. Putting all 0.2 mm in the first minute would tip too early, so the upper trace approaches that value. [Exact-or-near witness](results/exact-witness.csv)

The criterion is interval-wise. If the last positive-duration piece before a tip lies inside the target, its assigned inside mass must be positive; if it lies outside, its outside mass must be positive. Zero mass there forces an earlier first passage. Positive mass is sufficient because the piecewise-constant construction spreads that mass across the relevant portion and has positive intensity right up to the tip. An aggregate marginal endpoint is attainable exactly when all intersecting intervals pass this check. This argument assumes continuous accumulation and allows zero intensity away from the tip.

## Why the bounds are sharp

In one complete interval of duration D the total depth is q. If the target covers u seconds and the rate cap in mm/s is R, then at most Ru can fall inside, and at most R(D−u) outside. The endpoints in closure are therefore

```
L = max(0, q − R(D−u))
U = min(q, Ru).
```

To realize either allocation in the relaxed model, distribute its inside and outside depths at constant rates on those respective portions, skipping empty portions. These rates fit their capacities. Intervals reset separately, so summing contributions gives sharp bounds for the same chosen target. To enforce strict first passage at the right endpoint, mix the relaxed construction with a fraction e of the positive uniform rate q/D. This preserves every interval total and cap and gives positive rate up to the stated tip. Inside-target volume becomes (1−e) times the endpoint plus e times the uniform contribution. Taking e down to zero proves sharpness even when an endpoint is unattainable.

For one bin, worst-case absolute error is the larger distance from an estimate to its two limits. Their midpoint minimizes that quantity, yielding half the width as a worst-case supremum. Marginal midpoints can fail mass conservation. A single 1 mm bucket split across three equal bins, with enough capacity for a full bucket per bin, has midpoint 0.5 mm in each bin but total true rain of 1 mm.

## Reproduce the experiment

```sh
python spike.py
python -m unittest -v
python experiment.py
python rain.py bounds examples/offset.csv --bucket-mm 0.2 --cap-mm-h 36 --bin-s 60 > results/offset-bounds.csv
python rain.py witness examples/pair.csv --bucket-mm 0.2 --cap-mm-h 12 --start-s 0 --end-s 60 --mix 0.01 > results/pair-witness.csv
# Optional, to rebuild the figure
python -m pip install matplotlib==3.10.8
python figure.py
```

[Preregistered protocol](PREREGISTRATION.md) · [Iteration notebook](ITERATIONS.md) · [Raw verification](evidence/).

The small-grid oracle enumerates allocations without using the bound formula. All 834 closure comparisons agreed. An independent forward threshold-crossing simulator then verifies the mixed witnesses, including partial and multi-tip targets. The synthetic experiment uses eight realizations per family, three bucket sizes, three grid widths, two phases and three cap multipliers. The 864 runs produced 21,084 bin comparisons, including clipped boundary bins. All truths fell within the envelopes under the declared model. Many comparisons share one simulated storm.

| Rain family | Cap / true peak | Mean width (mm) | Midpoint MAE (mm) | Uniform MAE (mm) | Terminal MAE (mm) |
|---|---:|---:|---:|---:|---:|
| Box pulses | 1 | .312 | .078 | .079 | .070 |
| Box pulses | 3 | .379 | .086 | .079 | .070 |
| Intermittent drizzle | 1 | .151 | .035 | .025 | .063 |
| Intermittent drizzle | 3 | .257 | .074 | .025 | .063 |

The table weights each evaluated bin equally. For drizzle a generous cap increased the width and midpoint error even while coverage stayed perfect. Midpoint optimality concerns worst-case loss given a record. It offers no general ordering of average error for a specific storm family.

- [Storm truth](results/storm-truth.csv) gives every generated rate segment. [Grid runs](results/runs.csv) report each cell of the experiment, including coverage counts, maximum and mean absolute errors. [Regime summaries](results/regimes.csv) give bin-weighted aggregates.
- [Paired comparisons](results/paired.csv) weight every design cell equally within each storm and every storm equally within a family. Paired resampling preserves all observations within each storm. For drizzle, midpoint minus uniform mean error is +0.0242 mm (simulation bootstrap range +0.0203 to +0.0287 mm). Changing weight schemes changes the population being summarized. Eight storms per family do not establish field performance.
- [Stress records](results/stress.csv) show a low declared cap rejected by the feasibility check. Rounding a 125 s tip to 120 s passes the check but forces 0.200 mm where true depth is 0.192 mm. Dropping an interior tip leaves only half the true depth assigned over the support. Verify continuity and timing of your record before interpreting its bounds.

## Instrument scope and related work

The model assumes exact timestamps, constant bucket depth, immediate reset, no leakage, no mechanical delay, complete tip capture and a known valid cap. Caps constrain incoming gauge-equivalent rain. Wind undercatch, funnel storage, clock quantization, unobserved initial fill and siphon dynamics require additional instrument models. These are deterministic marginal identification intervals. The experiment uses original synthetic fixtures; no empirical rainfall observations or publisher figures are redistributed.

1. Stagnaro et al. compared time-of-tip reconstructions with a drop-counter reference across eight events at Hong Kong International Airport. Their study motivates uniform inter-tip allocation and distinguishes sampling from mechanical effects. Here uniform spreading is a compatible baseline, and the cap determines how far alternative histories can depart from it. [Atmospheric Measurement Techniques (2016)](https://amt.copernicus.org/articles/9/5699/2016/).
2. Muñoz, Célleri and Feyen evaluated resolution, aggregation and interpolation against disdrometer measurements in an Andean setting. Their cubic spline comparator estimates a single intensity curve. Our experiment varies bucket size and bin width to measure how much local depth the timestamps determine; it does not implement their spline. [Water (2016)](https://www.mdpi.com/2073-4441/8/11/534).
3. Dunkerley showed how siphon cycling can vary inter-tip times even at constant incoming intensity. This motivates the straight-through restriction. Using an incoming rain cap with siphon release timestamps can invalidate the guarantee. [Water (2024)](https://www.mdpi.com/2073-4441/16/7/998).

The articles are credited as scientific context and published under Creative Commons Attribution licenses. All software, fixtures, CSVs and the figure here were generated for this project.
