# Iteration record

## V0 · peak feasibility

**Goal.** Resolve the harmonic indexing and check that averaging changes the near-edge response in the expected direction. **Change.** Implemented a direct odd-sine expansion for the half-duty wave, evaluated at its analytically known first peak. **Evidence.** Run `python pilot.py` and compare [four retained observations](evidence/v0.csv). Highest harmonics 7–63 produced 1.09211–1.08953 at the hard-cutoff peak. Fejér values at those same locations were 0.88417–0.88681. **Outstanding.** One position and one duty could neither locate the extrema in general nor measure edge width.

## V1 · whole-period experiment

**Goal.** Measure all frozen cases, errors and resolution costs, including failure to reconstruct a narrow pulse. **Change.** Added arbitrary-duty coefficient synthesis, selectable cutoffs, two reconstruction methods, full-period extrema search, local interpolated crossings, independent peak integral, smooth-mode and DC controls, sensitivity comparison, CSV/JSON output and reproducible figure. **Evidence.** `python margin.py experiment reproduced` reproduced four passing frozen checks with 48 pulse rows, 16 control rows, eight witness rows and 24 resolution comparisons. The 1/32 Fejér width was missing at cutoffs 7, 15 and 31 on both grids. See [measurements](evidence/pulses.csv) and [controls](evidence/controls.csv). **Outstanding.** Independent review and a quantitative connection between sampled extrema and continuous extrema.
