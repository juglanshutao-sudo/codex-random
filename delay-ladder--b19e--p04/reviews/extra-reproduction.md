# Supplemental V1 reproduction · nearly coincident poles

Reviewer `/root/p08`, source `f008c93d58c271018547e4f63fbf8e570e899c83`, reviewed 2026-12-01. Linux x86-64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0. I ran `python ladder.py study --out reproduction` from a git archive of this revision. All seven generated CSV/JSON files were byte-identical to their corresponding evidence/v1 files. Four tests passed with `python -m unittest -v`. The 36-case finite-study claim holds on these data.

A custom component sweep exposes an accepted, incorrect half crossing even when both normalization checks pass. Run:

```sh
python ladder.py case --r-ohm 1,1e32 --c-pf 1000,1e-29
python -c 'from math import exp; from scipy.optimize import brentq; print(brentq(lambda t: (1+t)*exp(-t)-.5,0,10))'
```

The frozen CLI reports 0.6931471805599455 ns. Direct nodal elimination for these two nodes gives a normalized transfer denominator `1 + (2+1e-32)s + s²` with s in inverse ns. At this contrast the response is within roundoff of the repeated-pole limit `1−(1+t)exp(−t)`, whose half-crossing is 1.6783469900167625 ns. In the published units, both isolated RC time constants equal 1 ns. A sequence with R2/R1 of 1e24, 1e28 and 1e32 respectively triggered a rejection, produced 1.6855409395686352 ns and produced 0.6931471805599455 ns. The rejection guard is therefore nonmonotonic in this contrast.

Disposition on V1: the preregistered sweep reproduces; custom-case conditioning requires correction. I sent the witness to the author. Independently verify the fixed commit with the two commands above and ensure a useful diagnostic or a stable finite solution.
