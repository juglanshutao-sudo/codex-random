# Iteration record

## V0 · peak feasibility

**Goal.** Resolve the harmonic indexing and check that averaging changes the near-edge response in the expected direction. **Change.** Implemented a direct odd-sine expansion for the half-duty wave, evaluated at its analytically known first peak. **Evidence.** Run `python pilot.py` and compare [four retained observations](evidence/v0.csv). Highest harmonics 7–63 produced 1.09211–1.08953 at the hard-cutoff peak. Fejér values at those same locations were 0.88417–0.88681. **Outstanding.** One position and one duty could neither locate the extrema in general nor measure edge width.

## V1 · whole-period experiment

**Goal.** Measure all frozen cases, errors and resolution costs, including failure to reconstruct a narrow pulse. **Change.** Added arbitrary-duty coefficient synthesis, selectable cutoffs, two reconstruction methods, full-period extrema search, local interpolated crossings, independent peak integral, smooth-mode and DC controls, sensitivity comparison, CSV/JSON output and reproducible figure. **Evidence.** `python margin.py experiment reproduced` reproduced four passing frozen checks with 48 pulse rows, 16 control rows, eight witness rows and 24 resolution comparisons. The 1/32 Fejér width was missing at cutoffs 7, 15 and 31 on both grids. See [measurements](evidence/pulses.csv) and [controls](evidence/controls.csv). **Outstanding.** Independent review and a quantitative connection between sampled extrema and continuous extrema.

## V2 · review corrections

**Goal.** Address L1 from the source review and the custom-width accuracy findings from both numerical reviews of V1 commit 321021b. **Change.** The comparison CLI now adds a second width estimate at 64(K+1) points for sparse grids and reports changes in threshold availability. The README identifies the observable as out-of-range excursion and gives a measured in-range ripple. **Evidence.** Run `python review_checks.py`. At duty 1/3 and K=14 the hard width changed from 0.0451567 to 0.0297042 turns after refinement. At K=31 it changed from 0.0212159 to 0.0141596. The exterior Fejér ripple increased by 0.00003486 and then decreased, entirely within the unit range. See [four width comparisons and ripple samples](evidence/v2-checks.json). All five registered numerical output files reproduced byte for byte. **Outstanding.** Grid refinement estimates sensitivity empirically. A bound on interpolation error in continuous extrema and a whole-period fidelity measure would answer additional questions from V1.
