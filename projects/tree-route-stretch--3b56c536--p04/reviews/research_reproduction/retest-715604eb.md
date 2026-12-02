# Reproduction and counterexample retest

**Project** P04 · 20261201-3b56c536-P04  
**Reviewed commit** `715604ebd399dfabb9732cadd137c14b8f400fdf`  
**Reviewer** `/root/research_reproduction`  
**Verdict** PASS. No open release-blocking findings in this review scope.

## Results

The 4×3 complete graph census reproduced both saved result files byte for byte. I formed the grid Laplacian independently, deleted a row and column, and evaluated the determinant by exact rational elimination. Kirchhoff’s theorem gives 2,415 spanning trees. All 2,415 CSV masks were distinct. Each described eleven grid edges forming a connected tree. This establishes complete enumeration.

Independent all-pairs distances for every mask gave p95 counts of 16, 584, 1,155, 636 and 24 for stretches 3, 5, 7, 9 and 11, respectively. The exact count of trees preserving all corner-root distances was 64. Mask 16339 yields smaller mean stretch 33/17 and larger p95 of 7, while mask 128362 yields 35/17 and 5. These two actual trees show that mean and p95 may rank routes differently. Because there are 17 grid edges, the nearest-rank p95 equals the maximum in this census.

The 1×4 corridor produced exactly one tree and stretch one. The 3×2 ladder produced fifteen trees with p95 frequencies 9 at 3 and 6 at 5. The 5×4 input exceeded the documented budget, returned status 2 and created no output. The release verifier separately reproduced the larger sampled-grid study with 240 tree masks and 60,720 trips. Exhaustive claims above apply to the small grids only. The larger study compares sampled distributions.

## Executed commands

The archive, verifiers and reviewer runs used CPython 3.12.14 on Linux x86_64. P03 used mpmath 1.3.0 for the reviewer oracle and Matplotlib 3.10.8 to inspect the alternate chart. Each command below completed successfully. Additional CLI invocations, including intentional failures, are recorded in the linked reviewer script.

```bash
git -C /workspace/20261201-3b56c536 archive 715604ebd399dfabb9732cadd137c14b8f400fdf projects/panel-rank-weighting--3b56c536--p01 projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 projects/tree-route-stretch--3b56c536--p04 | tar -x -C /tmp/reproduction-final-Cruuvu6O
cd /tmp/reproduction-final-Cruuvu6O/projects/tree-route-stretch--3b56c536--p04
python3 -B census.py 4 3 /tmp/reproduction-final-Cruuvu6O/p04-census
python3 -B verify.py
python3 -B /workspace/scratch/reviews/P04/research_reproduction/v3-oracle.py /tmp/reproduction-final-Cruuvu6O/p04-census
```

[Reviewer code](v3-oracle.py) · [Raw reviewer observations](final-oracle.log) · [Verifier output](final-verify.log) · [Study output](final-entry.log)

Signed by `/root/research_reproduction` on 2026-12-02 UTC.
