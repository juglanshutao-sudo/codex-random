# Experiment history

## V0 · A probe with five vertices

The 17-point impulse exposed a measurement conflict before the full study. Placing an apex into the selected set alone raised interpolation RMSE from 0.2425 to 0.3214. Keeping its two neighboring baseline samples reduced RMSE to zero. A runnable probe now regenerates this hand-constructed comparison. [Probe script](../probe.py) · [Saved output](../results/probe.json)

## V1 · Exact budgets and matched cases

Added the CSV selector, an exact-count extrema policy for ties and odd budgets, the deterministic raster metric and the prespecified two-family sweep. Indexed apices distinguish actually selected observations from interpolated near-hits. The study writes 960 raw rows, 30 budget-stratified records and complete CSV/JSON witnesses for both metric reversals. Narrow pulses retained anywhere in a busy bucket frequently broaden under straight-line interpolation. For the registered grid, 135/160 pulse cases show higher extrema recall alongside higher RMSE than uniform.

Tests cover all budgets for input sizes 2…34 on both tied and changing values, endpoint-only and all-sample outputs, pulse reconstruction, a hand-counted pixel overlap, nonuniform time, label generation and a valid/invalid CSV call. The sweep uses predefined deterministic conditions without random seeds. Result files were regenerated and compared by directory diff.
