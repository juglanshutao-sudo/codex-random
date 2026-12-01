# Iteration record

## Before V0 · 2026-12-01

The registry assigned paired trajectory measurement with renewal, alternating-load and Poisson arrivals. Inspected the three mathematical references in sources.md. Wrote protocol.md, including controls, seed range, window, uncertainty and rejection rules before measuring any generated trajectory. First check will be an independent deterministic four-cycle fixture; the stochastic outcomes are still unknown.

## V0 · measurable trajectory

Implemented FCFS completion scheduling and the paired occupancy accumulator. Ran `python -B queue_lens.py measure examples/periodic.csv --end 40` on the four-cycle fixture. The raw JSON in examples/periodic.measurement.json records 4 empty-system observations, 4 idle time units and 36 busy time units. The paired gap is −0.9, as independently predicted. At this stage the multi-replication comparison had no results yet.

## V1 · complete paired study

Added three trajectory generators, per-repeat sufficient statistics, raw trace storage, paired Student intervals and geometric calibration. Ran `python -B -m unittest -v` (6 passed) and `python -B study.py evidence/study`. Mean paired gaps were −0.00096, −0.69912 and +0.17378 in protocol order. Reopened the ZIP using Python's zipfile module, verified its CRCs, and replayed all 120 primary/short rows against saved gaps; all matched. Conditions, decisions, the short-window failure example and precise scope are in README.md. The alternating-load phase explanation is an interpretation of the paired result; a phase-stratified decomposition could measure its contribution directly.
