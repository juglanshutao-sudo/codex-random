# Independent review of Rounded Bootstrap Coverage

Project ID `20261201-3b56c536-P03`  
Reviewer `/root/research_reproduction`  
Commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`  
Responsibility: reproduction and counterexamples  
Verdict: **FAIL — change required**

## Findings

### Published main cell

The default compressed trials, configuration and summary reproduce byte for byte. The 1,000 rows for each condition yield 948 raw hits and 81 shifted-grid hits, with 883 raw-only hits, 16 shifted-only hits and 101 pairs with identical inclusion indicators. The paired mean is 0.867, SE 0.01214325. An even sample size exited 2 before creating output.

I independently inverted ordinary binomial probabilities to find ranks 19 and 33 at n=51. For a shifted grid of width 2 and phase 0.2, zero lies strictly between two centers, with the separating bin edge at −0.6. The population probability that a reading falls on the lower side of zero is Φ(−0.6). Binomial mass on counts 19 through 32 gives exact latent inclusion probability 0.08113199 on that grid and 0.95112611 on raw draws. This checks both reported rates without relying on bootstrap package code or the random-study instrumentation.

### Required correction · major

The CLI accepts rational locations and scales for which binary64 addition destroys continuous location-scale equivariance. The pinned implementation computes Gaussian draws at float location and scale and only then converts each sample to a Fraction. At location 1000000000000000000.1 and scale 1, every raw observation in the reviewer sample became 1e18, below the requested rational median. Across 100 matched seeds the reported raw sign coverage changed from 0.97 (location 0) to 0, and collapse rate rose from 0 to 1. Each example row at the large offset prints the same numerical endpoints and target, alongside a zero inclusive-coverage indicator. With correctly transformed matched draws, raw interval width, coverage indicators and collapse should all be translation invariant. This defect affects the supported alternate-experiment path. The prespecified unit-scale result still reproduces.

Generate each standardized draw around zero, convert it and apply location and scale with the configured exact arithmetic. Emit sufficient precision or exact companion data to reconstruct comparisons if displayed endpoints coincide. An alternative is to reject numerically indistinguishable settings with an explicit resolution bound and clear output documentation. Retest coordinate translation, raw width, tied observations, coverage and auditable exported endpoints on the witness.

Open findings: one major numerical-correctness issue, awaiting independent retest. Verdict: fail for alternate-config release.

## Commands and environment

This review ran on CPython 3.12.14, Linux 6.18.64 x86_64, with the Python standard library. The project runtimes came from a separate extraction of the named Git object. The entry, reproducers and reference measurements below ran in that extraction.

```bash
git -C /workspace/20261201-3b56c536 archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 _lab/batches/20261201-3b56c536/briefs projects | tar -x -C /tmp/research-reproduction-pSuIqskt
cd /tmp/research-reproduction-pSuIqskt/projects/rounded-bootstrap-coverage--3b56c536--p03
python3 -B verify.py
python3 -B study.py --out /tmp/research-reproduction-pSuIqskt/p03-main
python3 -B /workspace/scratch/reviews/P03/research_reproduction/independent.py /tmp/research-reproduction-pSuIqskt/p03-main
```

The standalone witness also ran independently.

```bash
python3 -B study.py --sizes 15 --widths 0 --phases 0 --replicates 100 --location 1000000000000000000.1 --scale 1 --out /tmp/research-reproduction-pSuIqskt/p03-precision
cat /tmp/research-reproduction-pSuIqskt/p03-precision/summary.csv
```

## Evidence

[Reviewer experiments and fixture generation](independent.py) · [Reviewer raw stdout](independent.log) · [Published verifier raw stdout](verify.log) · [Normal study entry raw stdout](main.log)

Signed by `/root/research_reproduction` on 2026-12-01 UTC.
