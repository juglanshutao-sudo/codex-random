# Capture Band · 小样本自助区间实验

Eight independent trials, each with a 1% success probability. How often will the ordinary nominal 95% bootstrap percentile interval contain 1%? **7.72%**, even when every possible resample is accounted for. In 92.27% of experiments every observation is zero, so the interval becomes [0,0].

![Coverage and expected width of percentile and Wilson score intervals near the Bernoulli boundary for eight trials.](evidence/coverage.png)

## Run the experiment

Python 3.12, SciPy and Matplotlib. The checked-in sweep takes about a second on the development machine. Use a fresh output directory for each run.

```bash
python -m pip install -r requirements.txt
python capture.py --out my-study
python figure.py my-study my-figure.png
python capture.py --n 2 --p 1/2 --b 1 --runs 96 --seed 71402 --out tiny
python -m unittest -v
```

Open [the measured results](docs/results.md) or [the full table](evidence/main/coverage.csv). In the tiny run, the ideal percentile rule covers .5 and the randomized one-resample rule covers .25. To explore another design, set one or more sample sizes with `--n`, true proportions with `--p`, inner resample counts with `--b` and independent Monte Carlo repeats with `--runs`. Set the confidence probability with `--level`. Decimal and rational proportions are supported.

## Inspect an experiment

- **coverage.csv** has a row per method and condition. `ideal-bootstrap` enumerates conditional and outer binomial counts. `finite-bootstrap` integrates the randomized order statistics for B draws. `simulation` estimates that finite-B quantity and reports the Monte Carlo SE. `wilson` is the uncorrected score baseline. Differences and widths use proportion units. Blank cells are inapplicable.
- **witnesses.csv** links each observed count to its outer probability, ideal and Wilson endpoints, and two closed-interval inclusion flags. Divide the ideal endpoint counts by n. Filter n=8, p=1/100, x=0 to see the dominant miss.
- **resamples.csv** contains the lower and upper count for every simulated interval. Group by (n,B,run) and weight the outcomes across x using witnesses.csv to recover each replicate.
- **settings.json** records the full design, seed and rank convention. The frozen default grid includes both exact boundaries and values close to them. The figure uses only positive p up to .5 for a readable logarithmic axis.

The [protocol](docs/protocol.md), [derivation](docs/methods.md), [reference comparison](docs/references.md), [iteration evidence](docs/iterations.md) and [license](LICENSE) accompany the data.

## What changes as B grows?

With two trials and a 50% confidence level, the percentile targets can land exactly on a jump of the conditional CDF. At p=1/4 the ideal rule covers .375, yet finite resampling at B=1999 covers only .18879. The limiting coverage is .1875. The [follow-up derivation](docs/ties.md) explains the discrepancy and compares a 60% control.

```bash
python capture.py --n 2 --p 1/4 3/4 --level .5 --b 19 199 1999 --out my-ties
python capture.py --n 2 --p 1/4 3/4 --level .6 --b 19 199 1999 --out my-control
python audit.py my-study my-ties my-control
```

The audit reopens all four exported files, checks the expected rows, independently reconstructs the finite-B law via binomial survival probabilities, and rebuilds simulated coverage and precision from the recorded endpoints.

[独立审查、反例与复验记录](docs/independent-review/README.md)
