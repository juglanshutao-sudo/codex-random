# Independent reproduction and counterexample review

Reviewed project **P01** at `864d26c6623eff7aba84551ccb30f66187b8d600` on 2026-12-01. Reviewer task ID `/root/research_reproduce`. I copied all 20 Git-tree files to a fresh temporary directory after comparing their bytes against the blob IDs recorded at that revision. CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8 were installed. All paths below are relative to that snapshot.

## Reproduction

```sh
python study.py case --amplitude 2.5 --periods 8 --calls 64 --out output/example
python study.py sweep --out output/sweep
python figure.py output/sweep/runs.csv output/clock-errors.png
python -m unittest discover -s tests -v
python protocol/v0_probe.py > output/v0.txt
diff -r evidence/sweep output/sweep
diff -r evidence/example output/example
cmp evidence/clock-errors.png output/clock-errors.png
cmp evidence/v0.txt output/v0.txt
sha256sum output/sweep/*
```

Seven unit tests passed. Directory diffs, the figure comparison and the V0 comparison all exited 0. Every one of the 48 rows satisfied the measured force budget. There were 4,245 descending events. The regenerated sweep hashes were:

| File | SHA-256 |
| --- | --- |
| crossings.csv | `fe0e38e3fffcd4a99010208e886663e31b56701e16b43f5fa707f17699315cc7` |
| runs.csv | `b7e93e28b1c3b2c7849e62e4a5b7d440c191de89b48bc4c629bca44f4c8183ab` |
| summary.json | `511ce1587e6c1cfa8d72641a9e54b12547d9f635814f9439e5258cde6055caa8` |

Directly reading the CSV gave Verlet and RK4 energy drifts of −3.49480e−8 and −0.0579813 at A=0.3, −3.12816e−9 and −0.0797367 at A=1.5, and +2.65190e−9 and −0.403648 at A=2.5. The frozen H1 and H2 decisions reproduced, as did the six groups with different energy and timing winners.

## Medium · Valid small inputs give misleading energy errors

```sh
python study.py case --amplitude 4e-162 --periods 8 --calls 64 --out output/tiny
python - <<'PY'
import numpy as np
from clock import METHODS,integrate
a=4e-162
for m in METHODS:
    tr=integrate(m,a,8,64)
    relative=(tr.p / (2*np.sin(a/2)))**2 + (np.sin(tr.q/2)/np.sin(a/2))**2
    print(m, np.max(abs(relative-1)))
PY
```

| Method | CLI peak relative energy error | Same trajectory, scaled identity |
| --- | ---: | ---: |
| Symplectic Euler | 1 | 0.05155735930489547 |
| Velocity Verlet | 1 | 0.0024190040853463435 |
| RK4 | 0.5 | 0.0063739171939033445 |

The orbit has representable coordinates but its energy is subnormal. Computing absolute energies first quantizes the ratio. Dividing momentum by `2 sin(A/2)` and the sine of the half angle by `sin(A/2)` before squaring is algebraically equivalent and recovers relative energy. A separate `match(1e-120, 8, 64)` run returned the same timing and scaled errors to rounding precision. This is a custom-case accuracy bug outside the preregistered matrix. **Close** by calculating the relative diagnostics with a scaled identity or rejecting amplitudes whose energy resolution is insufficient. Add a regression with this amplitude and verify that its relative errors agree with the linear-amplitude control.

## Additional scope check

At `match(3.13, 8, 64)`, just beyond the largest library amplitude but still in the libration domain, RK4 produced 31 descending crossings in eight exact periods, its matched time was 5.01278 periods early, and its observed angle never crossed ±π. The Verlet time was 0.03197 periods late. This supports retaining separate event-count, phase and escape diagnostics. The documented finite-matrix conclusions survived the reproduction.

## Independent V3 retest

Reviewer task `/root/research_reproduce` reran revision `b25c329ce73e232588da6c917bc2e6280ada8a94` from its 31 Git-verified files in a fresh directory on 2026-12-01. The following commands ran with CPython 3.12.14, NumPy 2.3.5 and SciPy 1.17.0.

```sh
python -m unittest discover -s tests -v
python phase_study.py --out output/phase
diff -r evidence/phase output/phase
python study.py sweep --out output/sweep
diff -r evidence/sweep output/sweep
python study.py case --amplitude 4e-162 --periods 8 --calls 64 --out output/tiny
cat output/phase/summary.json
sha256sum output/phase/*
```

All 12 tests passed. The original 48-run sweep and all four V3 files matched the snapshot byte for byte. The phase-event CSV SHA-256 was `bd8e2a5fd9c2d25d2deca8b6a2117e001d0adbd192b2ddd1997efc59693e0a1a`. From the 120 per-launch rows, classifying escape by recorded maximum absolute angle independently recovered 37 mutually confined pairs, 20 bottom-only escapes and three double escapes. The 9,900-event file yielded both timing errors for every eligible pair within 1e−12 cycles using each launch's exact phase offset.

**Verdict**. Independent replication passed for the 80-period phase comparison. The V1 subnormal-energy finding is closed for the reported reproducer. With `4e-162` rad, eight periods and 64 calls per period, peak energy errors were 0.0515574, 0.00241900 and 0.00637392 in solver order, matching the independent scaled calculation above.
