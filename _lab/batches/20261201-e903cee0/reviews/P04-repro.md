# Curve Budget independent reproduction and counterexample

**Disposition: pass for the specified comparison.** Reviewer `/root/p09` did not implement or edit P04. Reviewed `20261201-e903cee0-P04`, commit `ef00d8a0540330fea3f0b0dc578cb7c3be72561a`, Linux, CPython 3.12.14. Materialized all files from `git ls-tree -r ef00d8a:curve-budget--e903cee0--p04` and the listed Git blobs in an isolated directory.

```sh
python -m unittest discover -s tests -v
python probe.py > /tmp/review-p09/probe.json
cmp /tmp/review-p09/probe.json results/probe.json
python study.py --out /tmp/review-p09/out4
diff -ru --exclude=witnesses.svg --exclude=probe.json results /tmp/review-p09/out4
sha256sum results/raw.csv results/summary.json
```

11 tests passed. The V0 JSON and all study-generated CSV, example and summary files matched byte for byte. Raw CSV SHA-256 was `038ddae526b565e2b91350ea38386d4f7e1931115f1a4edc929801a3e3a9c067`. The 320 cases produced 960 evaluations, 135 pulse reversals and 57 sine reversals. The SVG is a presentation illustration outside the numerical reproduction.

I designed a nonuniform-sampling counterexample. Set `y=[0,0,0,0,1,0,0,0,0]` and run the following from the project directory. This independently computes rational squared error from timestamps and selected y values.

```python
from fractions import Fraction as F
from curve_budget import METHODS, Series
for x in [list(range(9)), [0,1,2,2.99,3,3.01,6,7,8]]:
    y = [0,0,0,0,1,0,0,0,0]
    s = Series(x,y)
    for method in METHODS:
        idx = s.select(method,4)
        sse = sum((F(y[i])-F(y[a])-(F(str(x[i]))-F(str(x[a]))) /
                   (F(str(x[b]))-F(str(x[a])))*(y[b]-y[a]))**2
                  for a,b in zip(idx,idx[1:]) for i in range(a,b))
        print(x[3], method, idx, sse, s.scores(idx)['rmse'])
```

With regular timing, LTTB selected [0,3,4,8] and beat uniform [0,3,5,8] in RMSE (0.311805 vs 0.333333). With clustered timestamps both selections stayed identical and the ranking reversed (0.364540 vs 0.333333). Exact LTTB sums of squared errors were 7/8 and 299001/250000, compared with 1 for uniform on both. The documented regular-timing limitation is consequential and correctly scoped. No required fix.
