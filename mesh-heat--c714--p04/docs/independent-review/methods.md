# G2 independent method review · Mesh Heat

**Pass after independent retest of frozen commit `d2d9362df91333a090d0d2f58391395441927cc5`.** Original reviewed commit `735fe4fba4b789fb5c50529d0c5e69b43d987e9d`. Reviewer `/root/methods`, CPython 3.12.14, Linux, 2026-12-01 UTC. I originated the midpoint counterexample and did not edit the solver, adjudicator or tests at either revision.

## Model, baseline and data

I traced the wall JSON through mesh generation, material classification, conductance assembly, tridiagonal solve and face recovery. The physical reference separately integrates the actual layer resistances and does not use cell labels. Both averaging rules use the same centre locations, coefficients, boundary conditions and conservation equations. Conductance is distance-weighted on unequal meshes. The interface-fitting intervention requires known material geometry and changes the number of cells. The fitted/unfitted comparison correctly records this extra resolution. Physical temperature, flux and local balance have separate metrics. No data fitting or train/test leakage applies to the deterministic verification problem.

## Numerical replay

From the revised frozen directory, using a fresh temporary tree:

```sh
python -B -m unittest -v
python -B mesh_heat.py examples/study.json --out /tmp/c714-g2/P04/retest/study
python -B analyze.py /tmp/c714-g2/P04/retest/study
python -B mesh_heat.py examples/barrier.json --out /tmp/c714-g2/P04/retest/barrier
python -B analyze.py /tmp/c714-g2/P04/retest/barrier --barrier
python -B mesh_heat.py /tmp/c714-g2/P04/custom.json --out /tmp/c714-g2/P04/retest/novel
python -B /workspace/c714-reviews/P04/methods-probe.py
```

Ten unit tests, eight main checks, and five follow-up checks passed. Both study output directories matched the committed input copies and raw CSVs byte-for-byte. The 70 main runs had maximum scaled local balance 8.45012e-13. The four-cell aligned arithmetic relative error was 31.6131%. The fitted barrier's worst harmonic relative flux error was 7.12978e-13 across its five levels.

My independent oracle read the exported decimal data into 50-digit arithmetic. I separately integrated each physical material from its endpoint data to every centre. I computed the discrete series flux by summing the reciprocals of the exported face conductances, and rebuilt every face flux from its adjoining temperatures and boundary values. Across 70 main and 20 barrier cases (1,806 and 536 faces), the largest difference between the independent series result and reported left flux, scaled by max(1, absolute reference), was 7.13e-13. The independent physical-reference centre temperatures differed by at most 8.59e-14 K, and face reassembly agreed within 6.21e-13 of flux scale.

## Issue G2-M1 · decimal interface and midpoint

Initially a valid four-material fitted case exited 2 with “a cell is too narrow to resolve numerically.” Its wall extended to 1.1 m, base faces were [0,.01,.2,.7,1.1], layer ends [.12,.45,.52,1.1] and conductivities [.6,12,.2,8], temperatures [−30,23.6], and the design bisected three times. Mathematically .45 is the midpoint of [.2,.7]. Binary arithmetic created the neighboring value .44999999999999996, then fitting inserted a spurious nonresolvable cell. Severity was moderate for custom meshes, with no effect on the frozen study. Requested behavior was to retain the known interface without creating that artificial interval.

On the corrected commit this exact custom input ran in both fitted and as-given modes, producing 16 runs and 274 exported faces. Fitted cell counts were 7, 10, 18 and 34, physical flux was −82.46153846153847 W/m², and the maximum fitted harmonic relative error was 7.60e-14. All physical layers were represented at every fitted level. The same independent physical/discrete oracle found maximum scaled flux discrepancy 8.66e-14. The retained single-step tolerance applies to newly calculated refinement midpoints. Genuinely unresolved input geometries can still fail as documented.

**Disposition.** G2-M1 closed. The same revised snapshot rejects invalid saved residuals in the new regression tests. The accepted benchmark is limited to steady 1-D source-free conduction with fixed temperatures, known layers, and representable mesh spacing.

The independent probe is distributed alongside this report, takes no arguments, and runs from the frozen project root. Its custom fixtures, where used, are generated inside a temporary directory. SHA-256 `4094389173e5b2a5930276c7f1cd480b27a84ca6fb459b2cce78c4d9dbf6e335`. [Portable probe](methods-probe.py)
