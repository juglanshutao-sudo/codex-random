# P01 independent reproduction · Crossing Drift

Reviewer C (`/root/research_reproduce`), independent reproduction and counterexamples. Frozen commit `60cd1f1686d97d77c675308ef4e1ad8d8c971f59`. Environment was CPython 3.12.14, Linux 6.18.64, x86_64, glibc 2.41. The optional scientific libraries were SciPy 1.17.0, Matplotlib 3.10.8 and mpmath 1.3.0. I extracted the tracked project from the stated commit into a separate temporary directory and ran the commands below there.

```sh
mkdir -p /tmp/af-researcher-c
git archive 60cd1f1686d97d77c675308ef4e1ad8d8c971f59 crossing-drift--af1d--p01 | tar -x -C /tmp/af-researcher-c
cd /tmp/af-researcher-c/crossing-drift--af1d--p01
```

## Replay of the registered grid

```sh
python3 -B crossing.py run --output /tmp/af-researcher-c/p01-out
diff -rq evidence/results /tmp/af-researcher-c/p01-out
python3 -B -m unittest -v
python3 -B figure.py /tmp/af-researcher-c/p01-out/summary.csv /tmp/af-researcher-c/p01.png
cmp evidence/crossing-drift.png /tmp/af-researcher-c/p01.png
```

The tests passed 7/7, including the SciPy comparison. The three output files and PNG matched byte for byte. The SHA-256 of the compressed 8,192-row observations table was `bd16c57fca8d9313f854655e8ed6c131abcaf62bde74b1069772419dad760a96`. The reported exact-source ratios were 15,443.979064 and 63,022.393672. Verlet yielded 0.986261 and 0.992237. The raw grazing observations at h=1/16 contained 116 matched upward brackets per locator among 256 expected events. The finite-grid criteria and measured signed errors have a defined physical reference and reproduce.

## Counterexample at the initial clock boundary

```sh
python3 -B crossing.py trace --source exact --phase-id 25 --step 0.0625 --level=-0.9569403357322088
```

The process exited 1 with `RuntimeError: observed event outside analytic windows: [('linear', -1), ('hermite', -1)]`. The level is one binary64 value above the rising starting position. An independent high-precision evaluation isolates the reference clock.

```python
import math, mpmath as mp
from crossing import analytic_clock
mp.mp.dps = 70
phase = math.tau * (25 + 0.5) / 32
level = math.nextafter(math.sin(phase), math.inf)
print(repr(level), analytic_clock(phase, level, 1)[0])
print(mp.nstr((mp.asin(mp.mpf(level)) - mp.mpf(phase)) % (2 * mp.pi), 12))
```

Output was `-0.9569403357322088 6.283185307179586` and `4.45904177008e-16`. Reducing the phase with binary64 arithmetic in `analytic_clock` loses the small positive interval. The locator correctly sees a first-step bracket, and `observe` then assigns it index −1. At exact equality to the stored starting position, phase 4 and level 0.773010453362737 produce a near-zero reference and a missing initial bracket. The physical and stored-state endpoint conventions can differ by an ulp there.

**Verdict.** The published hypothesis passes on its registered grid. Fix the legal trace input before release. Decide initial ownership from crossing direction and stored endpoint position, preserve genuine near-zero times using a stable phase difference on the ascending branch, and explain the equality convention. Retest phase 25 at adjacent levels on both sides, exact-start levels in both ascending phase quadrants, and the full original sweep. This review covers only the hash above.
