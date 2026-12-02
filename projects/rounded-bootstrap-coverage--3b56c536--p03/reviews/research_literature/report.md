# P03 independent problem and literature review

Project ID `20261201-3b56c536-P03`. Reviewer `/root/research_literature`. Frozen commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. Scope covers the V1 implementation, registered brief, results and comparison materials.

**Verdict. FAIL pending correction of alternate-location sampling. The prespecified study and primary coverage effect pass.**

## Estimand and literature

The distinction between the continuous median and the lower median of a recorded instrument matters. The observed rounded-data distribution cannot recover an arbitrary within-bin distribution. Jentsch and Leucht analyze the behavior of bootstrap quantiles even for IID discrete observations. Their target is a discrete population quantile, while this study additionally evaluates latent continuous coverage. Its novelty lies in comparing these targets across instrument alignment and including the half-bin uncertainty allowance. [Jentsch and Leucht](https://www.ism.ac.jp/editsec/aism/68/0491.pdf)

The DescTools median routine supports exact and bootstrap options with percentile as a bootstrap choice, SciPy’s manual describes with-replacement draws and percentile intervals, and NumPy’s percentile documentation distinguishes inverted-CDF from its linear default. They support the stated choices. The project’s infinite-resampling exact rank convention does not establish identical floating results to a finite SciPy run. [DescTools](https://andrisignorell.github.io/DescTools/reference/MedianCI.html) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) · [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.percentile.html)

## Precommitment and independent analytic check

The ancestor brief fixes N(0,1), n=51, grid width 2, center offset 0.4, the five-point loss cutoff and paired uncertainty before the main result. The exact 1,000 replicates and master seed appear with the released run. The pilot used separate seeds; the main records retain individual sample seeds. The defined inference is descriptive of simulation under the model.

For ranks l,u, write p_less=P(Y<t) and p_atmost=P(Y≤t). Coverage is 1 minus the probability of fewer than l observations ≤t minus the probability of fewer than n+1−u observations ≥t. These are two disjoint events and both probabilities are binomial tails. I evaluated them without importing project code, obtaining all 14 latent coverage predictions from the normal CDF. At the primary grid the rounded prediction was 0.0811320 and the raw prediction 0.9511261. The expected 0.8699941 loss agrees with the observed 0.8670. At n=15, same grid, prediction 0.6227682 versus observed 0.611. The massive reported loss follows from rounding across the specified cutpoints. The computation corroborates the half-bin argument’s measurement model and provides a more direct check than the software references alone.

## Required correction

High for the supported custom parameter path. At n=7, raw width 0, μ=0.1 and σ=1e−20, the CLI exits successfully yet produces 0/100 raw sign coverage and 100/100 collapsed intervals. Under the continuous model, the extreme order-statistic interval has sign coverage 126/128, or 0.984375. The generator computes a floating location-plus-noise sum before lifting the sample to a Fraction; the evaluator compares those samples with the exact decimal target. Their difference exceeds the selected σ hundreds of times. Even an unrounded instrument therefore appears to have zero raw coverage. Generate standardized normal deviates, lift each to a Fraction and perform the affine transformation with the declared exact parameters before quantizing. Preserve enough precision in exported endpoints or describe/provide exact values where binary64 display collapses distinct bounds. An alternate defensible repair is to explicitly reject unresolved settings with a precise diagnostic before writing data. Recheck the original CLI case, an exactly binary-representable μ with tiny σ and the main standard-normal run.

## Reproduction evidence

The review used a clean git archive from the author-independent review snapshot and CPython 3.12.14 (Clang 22.1.3), Linux x86_64. The steps below give the executed archive, project and independent-check commands. The last two commands each exited 0. [Full verifier output](verify.txt) · [Independent check source](independent.py) · [Raw independent observations](independent.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-927b8b
git archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-927b8b
git log --format='%h %s' 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects/*p03 _lab/batches/20261201-3b56c536/briefs/P03.json
cd /tmp/research_literature-927b8b/projects/rounded-bootstrap-coverage--3b56c536--p03
python3 -B verify.py > /workspace/scratch/reviews/P03/research_literature/verify.txt 2>&1
python3 -B /workspace/scratch/reviews/P03/research_literature/independent.py > /workspace/scratch/reviews/P03/research_literature/independent.txt
```
