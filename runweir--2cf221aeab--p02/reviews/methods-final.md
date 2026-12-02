# Runweir independent methods retest

Reviewer `/root/methods`. Tested frozen Git blobs from `bab0dd95c8352c6e79703f3f67947645b3d53fc8` in a private directory. **Accept. Prior methods acceptance stands. Payload precision and sliding-rank changes passed additional checks.**

I reran the independent offline event audit that published accepted records by binary search over the full frontier trajectory. All trace hashes and all six measured columns agreed for 210/210 rows. The main hypotheses again scored 10/10 and 0/10. On the intersection of records published by adaptive and fixed32 policies, the adaptive p95 remained 40–44 versus 36–37.

For the new sliding quantile, I used seed 7112 and 10,800 rank certificates with window sizes 3, 29 and 107, q=1/17, 2/3 or 1, frequent ties and large outliers. For every returned v the count below v was less than the target rank and the count through v reached that rank. A real `python runweir.py replay - OUT` run with event times 9,3,18, nested high-precision numbers, exponents +8000 and −9000, and a lookalike string gave two main and one late record. Decimal readback preserved every payload. `./verify.sh` exited 0 and separately reported 50,240 matches to freshly sorted windows.
