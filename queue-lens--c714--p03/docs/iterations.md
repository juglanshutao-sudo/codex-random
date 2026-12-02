# Iteration record

## Before V0 · 2026-12-01

The registry assigned paired trajectory measurement with renewal, alternating-load and Poisson arrivals. Inspected the three mathematical references in sources.md. Wrote protocol.md, including controls, seed range, window, uncertainty and rejection rules before measuring any generated trajectory. First check will be an independent deterministic four-cycle fixture; the stochastic outcomes are still unknown.

## V0 · measurable trajectory

Implemented FCFS completion scheduling and the paired occupancy accumulator. Ran `python -B queue_lens.py measure examples/periodic.csv --end 40` on the four-cycle fixture. The raw JSON in examples/periodic.measurement.json records 4 empty-system observations, 4 idle time units and 36 busy time units. The paired gap is −0.9, as independently predicted. At this stage the multi-replication comparison had no results yet.

## V1 · complete paired study

Added three trajectory generators, per-repeat sufficient statistics, raw trace storage, paired Student intervals and geometric calibration. Ran `python -B -m unittest -v` (6 passed) and `python -B study.py evidence/study`. Mean paired gaps were −0.00096, −0.69912 and +0.17378 in protocol order. Reopened the ZIP using Python's zipfile module, verified its CRCs, and replayed all 120 primary/short rows against saved gaps; all matched. Conditions, decisions, the short-window failure example and precise scope are in README.md. The alternating-load phase explanation is an interpretation of the paired result; a phase-stratified decomposition could measure its contribution directly.

## V3 · exploratory phase decomposition after V1 freeze

The V1 comparison quantified the aggregate difference but did not separate within-phase sampling from the mix of high/low phases. Added independent busy-service interval integration (single pass, constant auxiliary memory for two phases), an exact two-term decomposition, and plotted observations using the exported data. This analysis was designed after examining the primary results. It uses their original ZIP without resampling.

Ran `python -B phase.py study evidence/study/traces.zip evidence/phases` and `python -B -m unittest -v` (9 passed). The mean composition and within-phase terms are +0.17953723 and −0.00575924. The two terms recover each of the 20 original primary gaps to floating precision. Verified a hand-calculated crossing-boundary example (−5/12), zero arrivals in a phase, and irregular clipped windows. Generated and inspected evidence/observer-bias.png. Independent V2 review was still pending when this analysis was recorded; its follow-up will be recorded separately.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `13d1100e8a522287194d8f56bbc999cf70bf6903`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
