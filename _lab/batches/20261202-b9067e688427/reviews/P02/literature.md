# P02 independent research review · V1

Reviewer `/root/review_literature`, 2026-12-02. No design or implementation role in P01–P04. Reviewed P02 from `faabd524622a084894808943a13d246a1e8e0abc`, slot brief, preregistration, README, computed tables and implementation. Computation below used Python 3 standard-library exact rationals.

## LIT-02 · The fixed-discordance violation can disappear or persist under repeated sampling of pairs

V1 accurately bounds its finite conditional grid and gives a correct reconstruction of Bentur’s published paired table. A reader comparing the 7.6813% rejection rate at 16 discordances with the paper's lack of nominal-level violations in 9,595 scenarios needs an example with explicit between-pair sampling. I treated each of 16 independent pairs as discordant with probability ρ, then assigned either direction with probability 1/2 under the null. The concordant mass can be split evenly among the two diagonal cells. Thus D is binomial and joint cell probabilities, in row order, are ((1−ρ)/2,ρ/2,ρ/2,(1−ρ)/2).

| Discordance probability ρ | Unconditional size of exact conditional rule | Unconditional size of mid-p rule |
|---|---:|---:|
| 1/2 | 0.01960107 | 0.03970257 |
| 19/20 | 0.02534011 | 0.05632809 |
| 1 | 0.02127075 | 0.07681274 |

The threshold is 0.05 inclusive. The first and second rows straddle nominal size for the same N under a genuinely random D. The last row reduces to V1’s fixed-D baseline. In the second row the marginal success probabilities are each 1/2 and the within-pair odds ratio is 1/361. Fagerland et al. evaluated null sizes at N=10,15,…,100 and odds ratios 1,2,3,5,10. This new condition lies outside both grids. This averaging calculates how often each existing rule rejects over repeated data sets. The paper's exact unconditional hypothesis test is a different decision rule.

**Requested V2 action.** Document at least the two interior cases and the fixed-D control, show the mixing law and independently validate it by direct null multinomial enumeration or another equivalent oracle. Keep the original conditional grid and identify this as a post-review comparison. A separate boundary check of `mcnemar.py table 0 1 1 0 --alpha .8` returned mid-p=1. The paper’s central rule gives 3/4 here, changing this high-alpha decision exactly as V1's text anticipates.

Independent reproduction of table from any directory:

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from math import comb
for rho in map(F, ('1/2','19/20','1')):
    totals = [F(0),F(0)]
    for d in range(17):
        weight = comb(16,d)*rho**d*(1-rho)**(16-d)
        masses = [comb(d,b) for b in range(d+1)]
        for b,w in enumerate(masses):
            k = min(b,d-b)
            for i,cut in enumerate((2*sum(masses[:k+1]), 2*sum(masses[:k])+masses[k])):
                if F(cut,2**d) <= F(1,20):
                    totals[i] += weight*F(w,2**d)
    print(rho, *map(float,totals))
PY
```

I checked equations (3)–(6), the evaluation parameters and the reported general limitation directly in the journal article. The published Bentur example at the frozen CLI returned 9/128 and 5/128. I also checked the statsmodels exact option and the SciPy two-sided binomial API in their official documentation. [Fagerland et al.](https://link.springer.com/article/10.1186/1471-2288-13-91) · [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html)
