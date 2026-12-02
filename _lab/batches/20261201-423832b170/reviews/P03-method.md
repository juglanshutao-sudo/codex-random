# P03 · Method and implementation review

Reviewer `/root/p05`, independent of P03 design and code. Frozen V1 tree `89df7e1d1dbc35edadbfa819476a9aeadc944814`, CPython 3.12.14, Linux. Read the cost model, primal/equalizing law, dual witness, response experiment and raw CSV tables.

I solved an independent finite-horizon LP with scipy.optimize.linprog. I allowed thresholds t=1,…,2B+1 with horizons h=1,…,2B. The final threshold represents pure rent across this horizon set. Each constraint was sum over t of p(t)[min(t−1,h)+B·1(h≥t)]/min(B,h) ≤ r with sum p=1. The LP minimized r. Its objective matched the analytical upper bound within 1e-8 for every case tested.

|B|Independent optimum|
|---:|---:|
|1|1.000000000|
|2|1.333333333|
|3|1.421052632|
|4|1.462857143|
|8|1.523481997|
|16|1.552973793|

With `python -B -`, I independently took the Cartesian product of the buy-day marginal from purchase.csv. Joint mass at (t,h) was (1−λ)p(t)p(h)+λp(t)·1(t=h). I used fractions for every joint outcome, directly summed costs, offline costs and per-season ratios, and recovered both tabulated ratios for all 54 rows of coupling.csv. To regenerate the tables use `python -B rental.py experiment --out NEW_DIRECTORY`.

The same-horizon deterministic comparator evaluates the fixed marginal that results from the randomized policy. It measures a different question from applying the reactive stopping rule to a different policy. The README labels these quantities. No method-blocking issue found for this one-response mechanism.
