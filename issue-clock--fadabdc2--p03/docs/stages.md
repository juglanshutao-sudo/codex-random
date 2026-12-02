# Development record

## V0 · Can completion time and pressure be checked exactly?

The first artifact was the project charter and a topological-order oracle, following remote registration #612. A hand-derived test used two independent constants and a four-cycle multiply that consumes the first constant twice. There are three legal issue orders. Issuing the multiply in cycle 1 allows the second constant in cycle 2 and finishes the graph in cycle 5, with peak pressure 1. This exposed the difference between last issue and last retirement before timing heuristics were written.

`python3 -B oracle.py` returned “3 legal orders; fastest completion cycle 5; peak 1; final issue cycle 2”.

## V1 · Auditable schedules and a frozen experiment

Implemented source order, latency-ready ID, critical-path and pressure-aware policies; external latency maps; exact Pareto enumeration; a text/JSON CLI; an independent chronological checker and source evaluator. Exhaustive enumeration and the heuristic scheduler use separate implementations. A second permutation-and-cut test cross-checks enumeration on six six-node graphs.

`python3 -B experiment.py` produced 2,880 measured schedules, 720 paired comparisons and 180 exact frontiers over 28,344 complete orders across both latency models. The witness was random.8.2, with a peak change from 4 to 3 and a makespan change from 9 to 11 cycles. No cases were discarded. The generated graphs, measurements, paired deltas, frontier traces and witness results live under evidence/.

`python3 -B verify.py` passed ten checks including a hand-computed long-sink case, wrapping arithmetic, shared operands, invalid inputs, corrupted schedules, the independent permutation oracle, text-entry CLI path to JSON, and byte-for-byte regeneration of every experimental output.

The V1 limits were recorded for independent review. Model limits include uniform issue width, in the V1 model, no inter-instruction resource contention beyond issue width, no control flow, synthetic inputs, and a soft pressure target. Exact optimality is established only for graphs in the small size class.

## V2 · Respond to independent research review

Three reviewers independently reproduced the small-graph exact frontiers and matched comparison counts. We adopted alpha's suggestion to compute the best completion time at each pressure policy's achieved peak. The seven qualifying pairs contain nine unavoidable extra cycles and two cycles of heuristic regret. Beta's full-matrix tests and gamma's latency boundary probe support the retained numerical results. The additional analysis is labeled post-review and its provenance and limits are explicit. [Review response and all seven rows](review-response.md)

`python3 -B frontier_audit.py` reconstructs the seven-case table from the frozen raw measurements. Verification checks its decomposition identity and compares every value with the committed CSV.

## V3 · Hard constraints and independently checkable results

Added a hard pressure-cap query and optional shared issue-unit gaps. Each exact result binds its graph digest, cap, latency and unit configuration to a replayable certificate. An independent verifier iterates permutations, applies pairwise issue-gap constraints, counts live definitions at dependency cuts and reconstructs the constrained optimum or infeasibility. A mutable next-admission time per unit is used only on the solver side. The original V1 experiment regenerates byte-for-byte under its original machine configuration.

On the recorded eight-node witness, cap 2 is infeasible, cap 3 costs 11 cycles with independent units, and cap 3 costs 19 cycles with a shared arithmetic unit admitting an operation every three cycles. The two deposited certificates were checked via the public entry point. All 15 acceptance tests passed, including 24 seeded hard-cap checks under overlapping resource groups, invalid inputs and tamper detection. [Queries and certificate examples](hard-budget.md)

```sh
python3 -B verify.py
python3 -B issue_clock.py check examples/tradeoff.json evidence/infeasible-cap2.json --cap 2
python3 -B issue_clock.py check examples/tradeoff.json evidence/shared-unit-cap3.json --cap 3 --resources examples/shared-unit.json
```

The hard query is limited to eight nodes. Shared units use a fixed issue gap for all member operations and cannot express disjunctive port choice or multi-cycle reservation patterns. The V2 and V3 changes were implemented by the project owner after the three V1 reviews.
