# P04 independent research review · V1

Reviewer `/root/review_literature`, 2026-12-02. No design or implementation role in P01–P04. Reviewed P04 tree from `faabd524622a084894808943a13d246a1e8e0abc`, slot brief, hypotheses, source, references and risk outputs. All checks use integer labels and uniform unordered k-subsets.

## LIT-04 · An exact contiguous-label crossover and an interior-gap reversal in trend

At N=12 the two estimators tie in V1's contiguous baseline only for a census. To test how this reference comparison depends on print count I derived a boundary for contiguous labels 1…N. With Δ=MSE(U,N)−MSE(M,N), E[M]=k(N+1)/(k+1) and Var(M)=k(N+1)(N−k)/[(k+1)²(k+2)], algebra gives

`Δ=(N−k)[k²+k+1−(k−1)N]/[k(k+1)(k+2)]`.

I checked the identity in all 91 pairs of N=1…13, k=1…N against full subset enumeration. At N=7 the Δ values in increasing k are 3, 0, −1/15, 0, 1/35, 1/42, 0. The interior ties at k=2 and 4 show why an analytically calibrated reference row matters. The normal CLI at N=7,k=2 returned exactly 5 for both MSEs.

For a gap of one number after j actual copies, N=12 and k=3, moving it later first increases Δ and eventually decreases it. At j=0,6,11,12 the exact Δ values are 653/180, 7493/1980, 49/90, −33/20. At j=11 there is a genuine internal gap and endpoint 13; at j=12 the reserved last label is unobserved by design and the actual endpoint is 12. The location pattern follows from comparing squared errors, whose dependence on the maximum need not be monotone.

**Requested V2 action.** Derive and check the exact contiguous crossover or add an equivalent analytic benchmark giving both interior ties. Cover actual interior gap locations between the preset start/middle/end fixtures and explain the dependence on location. Present any supplemental sweep as a post-review analysis, with precise N,k,g conditions.

Independent reproduction from any directory:

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from itertools import combinations
def gap_delta(n,k,g,j):
    labels=[r+g*(r>j) for r in range(1,n+1)]
    diff=[(F((k+1)*max(s),k)-1-n)**2-(max(s)-n)**2 for s in combinations(labels,k)]
    return sum(diff)/len(diff)
for n in range(1,14):
    for k in range(1,n+1):
        assert gap_delta(n,k,0,0)==F((n-k)*(k*k+k+1-(k-1)*n),k*(k+1)*(k+2))
print([gap_delta(7,k,0,0) for k in range(1,8)])
print([gap_delta(12,3,1,j) for j in range(13)])
PY
```

The frozen `shelf.py layout --count 12 --draw 3 --gap 1 --after 11` gave MSE(M)=97/10 and MSE(U)=461/45 for eligible count. O’Neill's SRSWOR derivation and arbitrary-population extension, Simon's sequential sampling design and MathWorld's continuous-label example were independently checked. The NGA collection record confirms the inscription 73/100. It supplies an illustration of labeling conventions only. [O’Neill](https://link.springer.com/article/10.1007/s44199-025-00125-y) · [Simon](https://link.springer.com/article/10.1007/s00283-023-10274-6) · [MathWorld](https://mathworld.wolfram.com/GermanTankProblem.html) · [National Gallery of Art](https://www.nga.gov/artworks/78865-self-portrait-grimace)
