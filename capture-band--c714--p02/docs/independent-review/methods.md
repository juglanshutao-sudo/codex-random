# G2 independent method review · Capture Band

**Pass.** Frozen commit `1df8ae1d9e72b810c78f87cd899eea21fc7981ed`. Reviewer `/root/methods`, using the read-only project snapshot. I did not implement, edit, or select parameters for this project. Linux, CPython 3.12.14, SciPy 1.17.0. Run 2026-12-01 UTC.

## Experimental logic

I inspected the advance protocol, methods, tie follow-up, results, and the code paths from `capture.py` into `intervals.py`. All methods evaluate the same Bernoulli truth, outer count probabilities, nominal level and inclusive coverage event. Their widths use proportion units. The simulated unit is a complete independently drawn conditional table across x. Sharing it across true proportions is appropriate for paired comparisons and does not increase the number of independent repetitions. The point estimates operate without an outer Monte Carlo layer. True p enters evaluation weights and inclusion tests, while the empirical distribution and its percentiles depend on observed x alone. The integer inverse-CDF convention and finite order ranks both implement the frozen definition. Wilson uses the uncorrected score interval. The post-primary tie study is identified as a follow-up.

## Commands and measurements

From the frozen project directory, with reviewer outputs under `/tmp/c714-g2/P02`:

```sh
python -B -m unittest -v
python -B capture.py --out /tmp/c714-g2/P02/study
python -B audit.py /tmp/c714-g2/P02/study evidence/tie evidence/control
diff -qr evidence/main /tmp/c714-g2/P02/study
python -B capture.py --n 3 --b 4 --level .6 --p 0 1/9 1/3 1/2 2/3 1 --runs 18 --out /tmp/c714-g2/P02/exhaustive
python -B /workspace/c714-reviews/P02/methods-probe.py
```

Six unit tests passed. The default four output files were byte-identical. The audit reconstructed 204 primary and 32 follow-up summaries. I independently recomputed all 34 Wilson coverage values via the score inequality weighted by exact rational binomial probabilities. Maximum absolute deviation was 1.11e-16. At n=8, p=.01, x=0 alone accounts for .9227446944279201 of the outer distribution. Its [0,0] interval misses. The ideal rule covers .077201372250882.

My additional rational enumeration used n=3, B=4, confidence 60%. For each of 4 outer counts I enumerated every one of the 4⁴ ordered inner-count tuples, multiplied their four exact binomial masses, sorted the tuple, and used order ranks 1 and 4. I summed coverage and proportion width over those 1,024 weighted terms per truth. Six true proportions including endpoints and noninteger np matched the fresh CLI to 5.56e-17 or better. At p=1/2 the exact coverage was 92260/177147 and exact mean width 23348/59049.

## Scope and disposition

No material methodological or implementation defect in the tested claims. Reported Monte Carlo SE describes the mean of independently replicated tables. The numerical study has fixed n, independent Bernoulli observations, and one discrete quantile convention. The tie follow-up gives a falsifiable example showing why convergence to a deterministic endpoint can fail at an exact jump. The audit reconstructs Wilson summaries from exported witnesses, so I separately checked the score rule rather than relying on that audit for baseline validation.

The independent probe is distributed alongside this report, takes no arguments, and runs from the frozen project root. Its custom fixtures, where used, are generated inside a temporary directory. SHA-256 `20f249401f2603538f598b95c987ca73aab6e50290576e502b937c55732f6f4d`. [Portable probe](methods-probe.py)
