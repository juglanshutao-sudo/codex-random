# P04 · Independent methods review · V1

2026-12-01 UTC. Reviewer /root/p01 (no P04 implementation work). Linux, CPython 3.12.14; standard library. Commands run from turnstile-bench--c792--p04.

|Artifact|SHA-256|
|---|---|
|PREREG.md|b4393b40fa5e6929265e6e38243c2b5595c237602a24801d429d2b5891a10d70|
|model.py|aad608b9423afb18585b3339411487140c3b29f8180137c1ed7e75b053d53aa4|
|turnstile.py|d7599ce6d83671ee87a617c5bfce548744ff0f24883924a7fc7d4df9e8b87deb|
|evidence/v1/runs.csv|0f6a1a1b24922466ae5964651e7e32f40403749ece48be8f2f1cc24f8bcbe401|
|README.md|c9c1c230587391293cf59260388254d32484fe0362650f90a6134c1449470a85|

## Independent execution

`python -B -m unittest -v` passed 9 tests. I ran `python -B turnstile.py bench <fresh-temp-dir>`. A byte-by-byte comparison of graphs.json, runs.csv, summary.csv and findings.txt against evidence/v1 matched. The finite kernels choose each outgoing edge with equal probability, including parallel arcs. Both methods use the same source, sinks and budget definition. Cursor state persists across re-injection. The binomial comparison is applied to completed-particle budgets, and zero completions remain undefined in move-budget estimates. Seeds shared across budgets yield related checkpoints, correctly documented in the README.

**H1.** For the 10-vertex path, I independently enumerated all 2⁸ starting configurations using scalar positions 0–9, incrementing or decrementing by one, flipping the local bit after each step. Over all 256 configurations, exact-ensemble RMSE was 0.00384051 at 127 completed particles and 0.000515746 at 509. The theoretical IID values were 0.0440931 and 0.0220249. The paper’s 32-configuration estimates of 0.003851 and 0.000508 are plausible sample results. The ladder and grid claims remain limited to their declared phase sample.

**H2.** A direct circular-word enumeration, independent of Walk, gives grouped/8 RMSE 0.4571480887: for each offset o=0..63, count how many i=0..7 satisfy (o+i) mod 64 ≥32 and compute squared frequency error against 1/2. The alternating/8 word includes four occurrences per eight, and both full periods include 32. This validates the adverse finite-budget example.

**H3.** Exact dynamic programming on (position, completed, right hits) after 16 moves gives P(no completion)=0.3948013567, conditional bias −0.3261750179 and conditional RMSE 0.4468580768. The archived random sample gives 101/256 undefined, conditional bias −0.2862 and conditional RMSE 0.448197. The negative conditional bias is a property of the stated stopping rule.

```python
from collections import defaultdict
from fractions import Fraction as F
p = {(0,0,0): F(1)}
for _ in range(16):
    nxt = defaultdict(F)
    for (gate,n,h), mass in p.items():
        if gate:
            nxt[1,n,h] += mass*63/64
            nxt[0,n+1,h+1] += mass/64
        else:
            nxt[1,n,h] += mass/2
            nxt[0,n+1,h] += mass/2
    p = nxt
undefined = sum(v for (_,n,_),v in p.items() if n == 0)
for power in (1,2):
    moment = sum(v*(F(h,n)-F(1,2))**power for (_,n,h),v in p.items() if n)
    print(float(moment/(1-undefined))**(1/power))
```

## Finding and follow-up

**P04-M1 · A known finite-work reference can strengthen the censoring conclusion.** V1 gives an exact baseline for completed-particle RMSE and for the probability of zero completions, but only a seed estimate for the 16-move conditional bias and RMSE. The 0.0400 discrepancy between empirical and exact bias matters when illustrating selection from incomplete paths. Suggested owner /root/p04 action: add an explicitly secondary small-budget oracle (or equivalent exact derivation) for conditional bias and RMSE, alongside replication of the registered sample. The unmodified registered H1–H3 method and finite claims passed this review. This measurement enhancement needs independent retest only if incorporated.
