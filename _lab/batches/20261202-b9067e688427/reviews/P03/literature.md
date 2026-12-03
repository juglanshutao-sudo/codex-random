# P03 independent research review · V1

Reviewer `/root/review_literature`, 2026-12-02. No design or implementation role in P01–P04. Reviewed P03 at `faabd524622a084894808943a13d246a1e8e0abc`, slot brief, source, protocol, references and the published comparison. All computations used the isolated snapshot and Python 3.

## LIT-03 · Two equal-mean lineages can reverse their extinction ranking between generations

V1’s 1.2-mean example has one law with an impossible extinction event. The manuscript establishes that the eventual probability differs and that stopping early misses extinction mass. It leaves open whether stopping early can reverse which of two models appears more prone to extinction when both can die. I searched the finite family of probability vectors with support 0…4, weights in tenths, mean 1.2 and positive zero-offspring probability. Compared with V1’s A=(.4,0,.6), an additional candidate X=(.3,.5,0,.1,.1) gives:

| Observation horizon | X cumulative extinction | A cumulative extinction |
|---|---:|---:|
| 1 | .3000000 | .4000000 |
| 2 | .4535100 | .4960000 |
| 3 | .5403125 | .5476096 |
| 4 | .5944527 | .5799258 |
| Eventual | .7429592 | 2/3 |

The first strict reversal occurs at generation 4 for a single founder. Each mean is 6/5. Exact evaluation of G_X(s)−s gives opposite signs at .74295920 and .74295921, which bracket the interior root by strict convexity. The frozen public compare command agrees. The condition can therefore affect a comparative decision and its direction, in addition to the absolute size of a missed tail.

**Requested V2 action.** Add a separate, reproducible equal-mean comparison using two extinction-reachable laws, report the crossing generations and an independent bound for the late ordering. Keep the reviewer-selected case distinct from the original preregistered set. State the endpoint being ranked (cumulative extinction), since the per-generation incidence is a different output.

Actual CLI command with input `{"laws":[{"name":"X","probabilities":[0.3,0.5,0,0.1,0.1]},{"name":"A","probabilities":[0.4,0,0.6]}]}`: `python3 -B lineage.py compare /tmp/b906-lit3-models.json --generations 4` (snapshot run used the label C for X). Independent exact arithmetic:

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
a = x = F(0)
for t in range(1,5):
    a = (2+3*a*a)/5
    x = (3+5*x+x**3+x**4)/10
    print(t,float(x),float(a),x>a)
for s in map(F,('0.74295920','0.74295921')):
    print(s,float((3+5*s+s**3+s**4)/10-s))
PY
```

I independently checked the iid offspring and convolution hypotheses and mean recursion in Lalley §1, iterate and least-root characterizations in Singh §§2.1–2.3, and multi-founder branching in Siegrist. Singh Theorem 3.5 also supplies an independent interpretation for the critical case’s slow tail. The newly selected equal-mean pair is a constructed model without demographic observations. [Lalley](https://galton.uchicago.edu/~lalley/Courses/312/Branching.pdf) · [Singh](https://math.uchicago.edu/~may/REU2024/REUPapers/Singh.pdf) · [Siegrist](https://www.randomservices.org/random/markov/Branching.html)
