# Rental Horizon reproduction

Independent reviewer `/root/p06`, no implementation role. Reviewed frozen V1 tree `89df7e1d1dbc35edadbfa819476a9aeadc944814` in CPython 3.12.14.

`python3 -B -m unittest -v` passed 5/5. `python3 -B rental.py experiment --prices 1,2,4,8,16,32 --out /tmp/p06-review-p03` followed by `diff -qr evidence/run /tmp/p06-review-p03` matched all six tables byte-for-byte.

Independently enumerated a full joint matrix with exact Fraction arithmetic at B=1,3,7,11 and response 0,3/7,1. Computed p(t) from the normalized geometric progression, assigned joint probabilities (1−λ)p(t)p(h)+λp(t)[t=h], evaluated each cell's paid cost and optimum, and checked both ratio-of-means and mean-of-ratios against coupling(). All 12 matched exactly. The B=1 boundary is degenerate as documented.

**Counterexample to wider extrapolation.** For B=2, put mass 1/3 on each (T,H)=(1,2),(2,1),(2,2). Each marginal still has probabilities 1/3 and 2/3. The costs are 2,1,3, and optima 2,1,2. The pooled ratio is 6/5, below the independent 4/3 and below the full-response 8/5. The README properly restricts the interpolation result to its specified family. No blocking finding in this scope.
