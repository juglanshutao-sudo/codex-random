# Curve Budget

A five-vertex chart can keep three of four single-sample incidents and still have **4.6 times the reconstruction error** of a five-vertex chart that misses all four. The kept peaks spread slopes across long, quiet intervals. This repository lets you reproduce that example, compare three fixed-budget selectors on your own CSV, and inspect where each method wins on 320 synthetic cases.

![Original traces and three decimations of each, with RMSE and pixel loss](results/witnesses.svg)

## Run

Use Python 3.10+ from this directory. The decimator, study and tests use the standard library.

```sh
python curve_budget.py results/examples/pulse-reversal.csv --budget 5 --method extrema
python probe.py
python study.py --out results
python -m unittest discover -s tests -v
```

The first command emits JSON containing original row indices, x–y vertices, count, rendering dimensions and both errors. Input is UTF-8 CSV with exactly two columns `x,y`, at least two finite rows, and strictly increasing timestamps. Use relative timestamps for closely spaced events at large epoch values. Coordinates and spans must remain representable in double precision. The vertex budget is an integer from two through the input length. Add `--width 192 --height 80` to rescore the shape at a different resolution. To redraw the optional overview figure, install Matplotlib and run `python figure.py`.

## What the comparison measures

All methods return exactly the requested count, including both endpoints, and select observed values. Uniform rounds equally spaced row positions to nearest, breaking half ties upward. LTTB uses equal-count interior slots, the preceding winner and the next slot's centroid, selecting the earliest maximum-area candidate. The extrema variant pairs adjacent slots and takes their earliest minimum and latest maximum. If the interior count is odd, the final slot contributes the earliest point with greatest vertical deviation from its bordering chord. This explicit rule also works on constant traces.

Signal error is RMSE after linear interpolation at the original timestamps, in y units. Shape error is the fraction of the foreground pixel union occupied by only one of the two polylines, ranging from zero to one. Both use the full-trace bounds on a 96 × 40 raster, round vertices half upward and connect them using one-pixel Bresenham segments. The overview above uses a presentation renderer. Reported pixel scores come from the specified raster. Apex recall measures the fraction of injected pulse centers whose exact row is selected.

## Experiment

Each trace has 257 samples. The pulse family contains four alternating-sign triangular events, swept over four half-widths and eight positions. The sine family spans four frequencies and eight phases. Both families use budgets 5, 8, 16, 33 and 65. Each of the three methods sees the same 320 inputs and budgets. Cases have equal weight. The design fixes the hypotheses and the comparison tolerance. [Prespecified design and primary sources](docs/design.md)

| Prespecified prediction | Measured result |
| --- | --- |
| Paired extrema retain more pulse apices on average than uniform | 608/640 apex opportunities (95.0%) vs 60/640 (9.375%). LTTB retained 589/640 (92.03%). |
| Greater apex recall can accompany higher RMSE | Extrema had both higher recall and higher RMSE than uniform in 135/160 pulse cases. |
| Sine rankings depend on the error metric | Strict RMSE and pixel-loss rankings of extrema versus LTTB reversed in 57/160 sine cases. |

In the pulse witness (half-width 1, offset 0, budget 5), uniform RMSE is 0.125 and extrema RMSE is 0.572. In the sine witness (2 cycles, phase 0, budget 8), extrema has lower RMSE (0.150 versus 0.158) and LTTB has lower pixel loss (0.849 versus 0.880). Across all pulse cases LTTB has lower RMSE than extrema in 128, with extrema lower in the remaining 32. [Witness inputs and selections](results/examples) · [Paired comparisons and ties](results/summary.json) · [All 960 rows](results/raw.csv) · [Budget breakdown](results/by-budget.csv)

These counts describe a deterministic grid. They give no estimate of event prevalence, perceptual accuracy or population-level uncertainty. Pulse offsets sample only eight placements and sine frequencies are powers of two. The study uses regular timing, no measurement noise, a fixed viewport, equal-count buckets and two constructed families. Binary pixel loss is sensitive to a one-pixel shift. Diagnose event retention, reconstruction and rendering individually for the intended use.

## Iterations

[Development and verification record](docs/iterations.md)

### How much does the display change the result?

For the saved sine witness, the winner on occupied pixels changes when width goes from 96 to 192 at a fixed height of 40. Among all 160 sine conditions, 30 strict rankings reversed at that wider size. The selected vertices and their reconstruction errors stay the same. Run `python cameras.py --out /tmp/curve-cameras` to reproduce the four-size follow-up. [640 paired measurements](results/cameras.csv)
