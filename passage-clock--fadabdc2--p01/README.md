# Passage Clock · 双边界首达实验

Starting one step above ruin, a walk that moves right with probability 1/3 needs **3,141,249 independent trajectories** for a 95% chance of reaching state 20 at least once. In the archived run it reached state 20 zero times in 4,096 attempts. The mean time to either boundary was about three steps. The exact mean duration of paths that reached state 20 was about 51 steps.

A Doob h-transform run generated 4,096 successful width-20 paths with a mean duration of **50.8125 ± 0.2905 steps** (one standard error). A separate reversed-drift sampler estimated the original upper-hit probability from 2,077 proxy hits. [Conditional experiment, exact controls and measured cost](docs/conditioned-results.md)

Passage Clock measures how many observations a rare endpoint requires in a discrete-time birth–death chain. It also distinguishes two questions about duration: how long a trial lasts and how long a successful trial lasts. It uses two numerical solutions and complete simulated paths.

![Observed and predicted proportions of batches with no upper hits, beside exact unconditional and conditional durations](evidence/first-passage.svg)

## Run

From this directory, using Python 3.12.14 (tested), run the following commands. The simulator and verification use the Python standard library.

```sh
python3 -B passage.py --config study.json --out evidence
python3 -B conditioned.py --config study.json --out evidence
python3 -B verify.py
```

For a new experiment, copy [study.json](study.json), edit the width, interior start, hold or embedded up probabilities, and provide a new output directory. Each interior state receives the same hold probability. After deciding to move, the walker goes upward according to the scalar `up` or the corresponding entry in the length-(width−1) array. Integers and fraction strings give exact rational inputs. Paths finish at the first visit to either absorbing boundary. Case names must be unique and are part of the seed.

The optional figure renderer was tested with Matplotlib 3.10.8. Run `python3 -B figure.py` to regenerate the archived SVG. Use `--source path/to/summary.csv --out figure.svg` for a custom study.

Selected output from the registered run:

```text
case              P(upper)    E[steps]  E[steps|upper]   hits   zero batches   n95
adverse-short       0.0159       2.714           9.571     58     24/64        188
adverse-medium    0.000244       2.991          27.018      1     63/64      12267
adverse-wide      9.54e-07       3.000          51.000      0     64/64    3141249
```

## Experiment and results

[Preregistered charter](docs/charter.md) · [Stage record](docs/stages.md) · [All results](evidence/summary.csv) · [Batch observations](evidence/batches.csv) · [Per-state exact and matrix estimates](evidence/states.csv)

The nine cases include homogeneous fair, almost fair, favorable and unfavorable walks, plus a four-state barrier with embedded right probability 1/4. Increasing the upper boundary from 6 to 12 to 20 while holding the adverse walk's start and drift fixed reduced the exact upper hit probability from 1/63 to 1/4095 to 1/1048575. Only one width-12 trajectory hit the upper boundary. It lasted 35 steps, compared with the exact conditional expectation of 27.018. At width 20 the sample conditional mean is undefined. The one-sided 95% pooled upper probability bound for the zero-hit outcome is 0.0007311. Even that upper bound exceeds the exact probability by a factor greater than 760.

Holding in place with probability 1/2 doubled both exact duration means for the fair and barrier walks and preserved the endpoint probabilities. These statements were verified at every interior state. The maximum relative discrepancy of the two solvers for all three quantities was 2.67e−15 across 101 registered states.

Across 64 independent batches of 64 paths, 24 adverse-short batches had no hits, compared with 22.99 predicted. The 95% Wilson interval for the observed proportion was [0.267, 0.497], containing the theoretical 0.359. All nine cases satisfied the preregistered four-standard-deviation discrepancy check. The width-20 case predicts 0.999939 miss probability per batch, so zero observed successes give little resolution of its magnitude. Precise deterministic agreement and agreement of a stochastic indicator answer different questions.

## Methods and evidence provenance

For interior state i, let p and q be the actual right and left transition probabilities, including the common movement factor. Let Q contain all transitions between interior states. The upper hitting probability u solves (I−Q)u equal to the one-step upper-exit probability vector. The mean time t solves (I−Q)t=1. For m=E[T·1{upper}], the first-step decomposition gives (I−Q)m=u, with zero boundary values. Then m/u is the conditional upper duration. The rational solver propagates affine first differences from left to right and fixes the initial difference using the prescribed right boundary. The numerical solver eliminates the tridiagonal rows in binary64 arithmetic.

Synthetic laws and the master seed are recorded in [study.json](study.json). Each trajectory group uses a Python Random instance seeded with the first eight bytes of SHA-256 of the compact JSON array [master seed, case name, batch index]. For ordinary walks, the original seeded 53-bit uniform draw is used for well-resolved transition rows. If a positive down, up or hold probability falls below 2⁻⁵³, or rounding collapses the endpoints of a positive interval, the simulator samples an unbiased integer ticket from the exact rational row weights. Each group emits hit counts, step sums and squared sums for all paths and upper-hitting paths. Groups use independent pseudorandom streams under the simulation model. The raw record contains aggregates at the preregistered batch unit. All tables and the original plot were generated here from those laws. No external datasets, code or artwork are embedded. External works are linked under their publishers' respective terms.

A run of n complete paths misses the upper endpoint with probability (1−u)^n. The first-detection budget n95 is the smallest integer n with this probability at most 0.05. It measures the chance to observe one event. Estimating a probability or a conditional duration precisely can require many more observations. `se_t` and `se_upper_t` are empirical standard errors from the pooled samples. An empty field denotes an undefined estimate (zero hits for a conditional mean, fewer than two hits for its standard error). `zero_hit_upper95` uses 1−0.05^(1/n) for the pooled zero-hit case.

This version benchmarks short finite, time-homogeneous chains with strictly positive interior jump probabilities and constant hold. Extremely long trapping times can make uncapped trajectory simulation costly. Extremely small floating probabilities can exceed binary64 precision. The registered comparison covers the parameters in study.json. These results characterize the specified stochastic model, with no external population or field calibration.

## Sources and tooling

- Grinstead and Snell, *Introduction to Probability*, §11.2, theorems 11.4–11.6. The fundamental matrix maps first-step exits and ones to absorption probabilities and mean times. Passage Clock applies the same equations with tridiagonal elimination, checks them using rational first differences and adds the success-conditioned duration. [Dartmouth text](https://math.dartmouth.edu/~prob/prob/prob.pdf#page=427)
- Jeffrey Rosenthal's Gambler’s Ruin JavaScript program exposes individual paths, adjustable bias, width and starting state. This benchmark emphasizes repeated fixed-size groups and state-dependent drift. [Author’s simulator](https://probability.ca/jeff/js/gambler.html)
- NIST/SEMATECH e-Handbook §7.2.4.1 gives the Wilson score interval and exact binomial tail inversion. Our plot uses the Wilson interval for batch misses and the zero-count exact special case for pooled rare-event hits. [NIST methodology](https://itl.nist.gov/div898/handbook/prc/section2/prc241.htm)

The sources were opened on 2026-12-01. Research used the web connector and the brainstorming skill. Implementation used Python, the planning and verification skills, static scientific plotting and direct command-line replay.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
