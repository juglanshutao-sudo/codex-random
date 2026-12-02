# Thermal Step Atlas independent methods retest

Reviewer `/root/methods`. Tested frozen Git blobs from `bab0dd95c8352c6e79703f3f67947645b3d53fc8` in a private directory. **Accept within documented numerical scope. V1 methods finding M1 closed.**

I replayed the original unit-capacity weak bridge at e=1e−16 with `python atlas.py trace input.json --step .1 --duration .1`. The forward and backward WRMS values fell from the erroneous 0.3849 K to 5.77e−18 K and 1.28e−16 K. I compared the third node to an independent 70-digit Decimal solution for rates (1+e)±sqrt(1−e+e²), using the product 3e to evaluate the slow root. For e=10⁻⁸, 10⁻¹², 10⁻¹⁶, 10⁻²⁰ and 10⁻³⁰ at t=.1 and 1/e, the largest absolute discrepancy was 1.23e−16 K.

I also used a separate four-node path with capacities [1,2,3,4], initial temperatures [3,0,12,20] and conductances 1, 1e−15, 0.2. At steps 0.2, 1e13 and 1e15 s, I compared the reference to a directly assembled 75-digit matrix exponential and the backward update to 75-digit LU. The largest discrepancies were 3.56e−15 K and 7.11e−15 K. The latter two steps invoked the multiprecision factorization. A flagged 33-node path correctly returned a clear nonzero precision-limit diagnostic.

For the V3 truncation budget I checked the scalar gain argument and tested `python atlas.py budget` on a pair with λ=1 at tolerances 0.0001, .07, .2 and .9. On 1,600 samples of irregular positive substeps up to the returned limits, the largest observed accumulated gain error was 0.240 times the requested tolerance. `./verify.sh` exited 0 and retained the registered two-node results. The stated truncation bound assumes exact arithmetic. Output and diagnostics use float64, and the documented multiprecision size caps still apply.
