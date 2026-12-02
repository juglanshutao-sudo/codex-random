# Experiment history

## V0 · A probe with five vertices

The 17-point impulse exposed a measurement conflict before the full study. Placing an apex into the selected set alone raised interpolation RMSE from 0.2425 to 0.3214. Keeping its two neighboring baseline samples reduced RMSE to zero. A runnable probe now regenerates this hand-constructed comparison. [Probe script](../probe.py) · [Saved output](../results/probe.json)

## V1 · Exact budgets and matched cases

Added the CSV selector, an exact-count extrema policy for ties and odd budgets, the deterministic raster metric and the prespecified two-family sweep. Indexed apices distinguish actually selected observations from interpolated near-hits. The study writes 960 raw rows, 30 budget-stratified records and complete CSV/JSON witnesses for both metric reversals. Narrow pulses retained anywhere in a busy bucket frequently broaden under straight-line interpolation. For the registered grid, 135/160 pulse cases show higher extrema recall alongside higher RMSE than uniform.

Tests cover all budgets for input sizes 2…34 on both tied and changing values, endpoint-only and all-sample outputs, pulse reconstruction, a hand-counted pixel overlap, nonuniform time, label generation and a valid/invalid CSV call. The sweep uses predefined deterministic conditions without random seeds. Result files were regenerated and compared by directory diff.

## V2 · Score small differences in signal units

The method reviewer supplied four samples with one huge negative outlier. The CLI reported a zero error although one of four observations was off by one unit. The regression reproduced this. Interpolation residuals now combine local endpoint differences on the physical time axis; a scaled sum of squares avoids overflow on large residuals. The original CLI witness reports 0.5 and a separate 10³⁰⁰ pulse produces a finite score. All thirteen tests pass. Re-evaluating all 960 entries changed floating-point rounding while preserving the published reversal counts at the original tolerance.

## V3 · Repeat the visual comparison across four rasters

The question reviewer showed that doubling the raster width can reverse the visual ranking. The follow-up fixes each of the 160 sine inputs and their selected vertices and changes only the camera. It records both methods' losses, signal errors, the winner and whether two strict wins exchanged places. Relative to 96×40, 41 cases switch at 48×40, 30 at 192×40 and 29 at 192×80. Ties count as neither selector winning. All 640 paired camera observations are in results/cameras.csv. This software raster uses a one-pixel binary line.

## V4 · Independent cancellation counterexample

A second independent review checked a chord with endpoints −10³⁰ and +10³⁰ and a central observation of 1. Its first local-difference implementation rounded both large terms to opposite, equal values. The new regression failed with 0.0 against 1/√3. When the weighted terms cancel near their floating-point resolution, the scorer now computes the determinant from exact rational representations of the input floats. All 14 tests pass. Both the original experiment and the four-size camera follow-up were rerun. Their conclusions and strict reversal counts are unchanged.
