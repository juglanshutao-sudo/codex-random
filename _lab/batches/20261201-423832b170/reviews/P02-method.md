# P02 · Method and implementation review

Reviewer `/root/p05`, independent of P02 design and code. Frozen V1 tree `b07120879fba51ca5370a79fd483b122dbc8051d`, CPython 3.12.14, Linux. Reviewed `geometry.py`, `study.py`, the registered protocol, CLI and recorded per-ray data.

I checked the rational stepping, parallel-ray half-open convention, and simultaneous crossings. The author's per-cell oracle uses independent axis slabs. Both fixed-budget and matched-read quadrature use the same clipped path and density as traversal. Matched quadrature is given the traversal visit count; this is a comparison of density reads, and the README makes no speed claim.

Independent countercheck, run with `python -B -`. I used all 64 integer vertices in {-1,0,1,2}³ as both endpoints on a 2³ grid. I directly sorted all global plane crossing times between t=0 and t=1 and took floor at exact rational interval midpoints. Surviving intervals and their cell indices matched the implementation for 4,096 directed segments, including zero-length and upper-boundary segments.

A separate standard-library read of `evidence/rays.csv` recomputed mean absolute errors using `statistics.mean(abs(method-oracle))`. Each field has 144 rows. DDA and 16-midpoint MAEs respectively were uniform 5.79783e-16 and 5.79783e-16, sheet 2.57510e-16 and 1.29559, checkerboard 1.03312e-15 and 2.05552, pockets 2.46716e-16 and 0.64212. Reproduction command `python -B chord.py bench --out NEW_DIRECTORY`. No method-blocking issue found for the registered phantoms and coordinate conventions.
