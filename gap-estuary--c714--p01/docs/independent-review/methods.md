# G2 independent method review · Gap Estuary

**Pass after two independent retests.** Accepted frozen revision `dfade51b4e39f39bedca5b20d7120dd0455e4e65`. Original `f5e95a105af29f6f9e1bad0d1ca7d11a66ac0f8f`; intermediate `b3618412b625e7665c2f4b4f585e7dfa6fa64f93`. Reviewer `/root/methods`, Linux, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, 2026-12-01 UTC. I separately constructed both boundary probes and did not edit project code or research evidence.

## Design and blind estimation

I inspected the preregistration, simulation, frequency search, classification, paired bootstrap, diagnostic path, and raw study exports. Each trial reuses its phase, visit-index noise and underlying timing offsets across calendar treatments. All treatments get 33 visits, span 32 days, and use the same grid and unweighted floating-mean estimator. The signal generator and post-estimation classifier know the injected truth. The projected power and global peak candidates use only the observed calendar and responses, so ground truth does not leak into selection. Classifying separated equal maxima as ambiguous avoids rewarding an arbitrary grid order. The all-daily tie is an algebraic feature of the baseline. Its interpretation as failure to uniquely resolve the frequency is explicit. The degenerate paired bootstrap interval cannot quantify rare missed recoveries. Wilson's 95% lower hit-rate bound is .94337594.

## Replay

From the accepted project root:

```sh
python -B -m unittest discover -s tests -v
python -B estuary.py study --out /tmp/c714-g2/P01/retest
python -B estuary.py case --trial 8 --sigma 1.2 --out /tmp/c714-g2/P01/retest-case
python -B diagnose.py examples/reflected/observations.csv --pair .2775 .73 --out /tmp/c714-g2/P01/retest-diag
python -B verify_reference.py
python -B /workspace/c714-reviews/P01/methods-probe.py
```

Ten tests passed. All three study export files and four saved-case files matched the revised frozen evidence byte-for-byte. The four numerical diagnosis exports also matched. All 64 registered daily cases were ambiguous, and all 64 paired .25-day-jitter cases hit. At higher noise the replayed trial 8 chose .2775 and fit RSS 31.83290 rather than the injected .73 with RSS 32.71925. The optional SciPy floating-mean reference agreed on all 321 frequencies of the saved case within 1.56e-15.

The portable probe regenerated eight registered seeds across all twelve stress/control settings. Independently fitting the full three-column design at each individual frequency with SciPy/LAPACK, then classifying its global maxima, gave the same outcome and tie multiplicity in all 96 combinations (30,816 separate fits). The greatest peak-power or truth-minus-alias band-margin discrepancy was 1.34e-15. This checks resolved, ambiguous, reflected and other peaks.

## Boundary findings and recheck

1. **Moderate, closed.** Six observations all equal to decimal 0.1 on days 0–5 passed the original variance check because the rounded mean differed from every observation. The fixed models reported power 1.0, with grid maximum 1.03e-31. Intermediate revision b3618412 explicitly rejects equal measurements. The final independent CLI test exits nonzero with a variance message before creating a result directory.
2. **Moderate, closed.** On days 0–7 with y = 10¹⁶ + [0,0,2,2,0,0,2,2], the intermediate grid gave .5 for an exactly representable, perfectly fitted .25-cycle/day signal. Fixed-fit .20 gave .75 when the origin-subtracted fit gave .71937445. A rounded absolute mean and reconstructed absolute predictions discarded information. The final revision centers representable differences and computes residuals in that domain. My independent CLI tests at intercepts 0 and 10¹⁶ produced the same grid powers .9999999999999997 and .7193744509658758 for .25 and .20, respectively. The .20 RSS was 2.2450043922729956. The exported centered residuals reproduced both RSS values, and origin-relative predictions reconstructed all variations.

Some persisted numerical fields changed in the final revision. Comparing old and new 768-row studies gave zero outcome changes; the largest peak-power and band-margin differences were each 9.9921e-16. The revised large-intercept record contains the exact fixture, model, grid and exported-residual measurements. The registered recovery fraction applies to this seed ensemble, single-frequency noise model, search grid, schedule, and visit budget. It does not establish real-observation recovery probabilities. [Revised large-intercept data](../evidence/large-intercept.json) · [Revised per-trial study](../evidence/study/trials.csv)

The independent script is distributed alongside this report and takes no parameters. Set the working directory to the frozen project root. SHA-256 `92d7fc2b03018250bcf267c03389ac44bb1d93f6061897b73c9645bebf003aaa`. [Portable probe](methods-probe.py)
