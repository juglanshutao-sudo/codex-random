# Reproduction and counterexample retest

**Project** P03 · 20261201-3b56c536-P03  
**Reviewed commit** `715604ebd399dfabb9732cadd137c14b8f400fdf`  
**Reviewer** `/root/research_reproduction`  
**Verdict** PASS. No open release-blocking findings in this review scope.

## Results

I reproduced the three main evidence files and analytic CSV byte for byte. The compressed trial table contains 42,000 rows. Against a separate 200-digit normal-CDF and binomial-tail construction, the greatest absolute discrepancy over all 84 model probabilities was 4.47×10⁻¹⁴. For an n=51, width-20 grid with phase 0.2, a direct high-precision binomial sum gave latent percentile coverage 3.749353985956145×10⁻¹⁵⁸. The final program gave 3.74935398595618×10⁻¹⁵⁸, relative error 9.60×10⁻¹⁵.

The original release-blocking witness is resolved. For n=15 and 100 paired seeds, raw sign coverage was 97/100 with zero collapsed intervals both at zero location and after translation to 1000000000000000000.1. Scaling to one third at the same location also preserved every inclusion indicator. Every rational endpoint in every paired method row obeyed the exact affine transformation. Rational endpoints and the exported exact target independently reproduce the flags.

My subsequent overflow witness had failed at 28c3f3b56fdedc2d193c4bce465f40a7866fd0d7 when a rational standardized distance exceeded float range. On the final pin, a valid study with width 1e300, phase .2 and scale 1e-300 generated a complete 12-row analytic CSV. At positive width the six results were 0, 1, 0, 1, 1, 1 for percentile, sign and expanded sign, each against latent then rounded target. Creating on an existing result path preserved every byte. An intentionally invalid second sample size failed after valid first-size rows were generated in staging and left neither the public file nor a temporary file. A separate alternative plot rendered successfully with n of 7, 9 and 11, the two actual phases, both target labels and measurement-unit axis labels. Fontconfig printed cache-directory diagnostics from the sandbox. PNG generation and assertions succeeded.

The numeric comparison is against the specified normal population, quantization convention and stated finite-sample intervals. Raw unbounded affine input precision is tracked in exported exact fields. The analytic probability result is reported to finite floating-point precision.

## Executed commands

The archive, verifiers and reviewer runs used CPython 3.12.14 on Linux x86_64. P03 used mpmath 1.3.0 for the reviewer oracle and Matplotlib 3.10.8 to inspect the alternate chart. Each command below completed successfully. Additional CLI invocations, including intentional failures, are recorded in the linked reviewer script.

```bash
git -C /workspace/20261201-3b56c536 archive 715604ebd399dfabb9732cadd137c14b8f400fdf projects/panel-rank-weighting--3b56c536--p01 projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 projects/tree-route-stretch--3b56c536--p04 | tar -x -C /tmp/reproduction-final-Cruuvu6O
cd /tmp/reproduction-final-Cruuvu6O/projects/rounded-bootstrap-coverage--3b56c536--p03
python3 -B study.py --out /tmp/reproduction-final-Cruuvu6O/p03-main
python3 -B verify.py
MPLCONFIGDIR=/tmp/reproduction-final-Cruuvu6O/mpl python3 -B /workspace/scratch/reviews/P03/research_reproduction/final-oracle.py /tmp/reproduction-final-Cruuvu6O/p03-main
```

[Reviewer code](final-oracle.py) · [Raw reviewer observations](final-oracle.log) · [Verifier output](final-verify.log) · [Study output](final-entry.log) · [Original overflow traceback](v3-zlimit.log)

Signed by `/root/research_reproduction` on 2026-12-02 UTC.
