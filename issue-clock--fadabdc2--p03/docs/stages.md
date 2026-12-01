# Development record

## V0 · Can completion time and pressure be checked exactly?

The first artifact was the project charter and a topological-order oracle, following remote registration #612. A hand-derived test used two independent constants and a four-cycle multiply that consumes the first constant twice. There are three legal issue orders. Issuing the multiply in cycle 1 allows the second constant in cycle 2 and finishes the graph in cycle 5, with peak pressure 1. This exposed the difference between last issue and last retirement before timing heuristics were written.

`python3 -B oracle.py` returned “3 legal orders; fastest completion cycle 5; peak 1; final issue cycle 2”.

## V1 · Auditable schedules and a frozen experiment

Implemented source order, latency-ready ID, critical-path and pressure-aware policies; external latency maps; exact Pareto enumeration; a text/JSON CLI; an independent chronological checker and source evaluator. Exhaustive enumeration and the heuristic scheduler use separate implementations. A second permutation-and-cut test cross-checks enumeration on six six-node graphs.

`python3 -B experiment.py` produced 2,880 measured schedules, 720 paired comparisons and 180 exact frontiers over 28,344 complete orders across both latency models. The witness was random.8.2, with a peak change from 4 to 3 and a makespan change from 9 to 11 cycles. No cases were discarded. The generated graphs, measurements, paired deltas, frontier traces and witness results live under evidence/.

`python3 -B verify.py` passed ten checks including a hand-computed long-sink case, wrapping arithmetic, shared operands, invalid inputs, corrupted schedules, the independent permutation oracle, text-entry CLI path to JSON, and byte-for-byte regeneration of every experimental output.

Independent review and subsequent revision are pending. Model limits include uniform issue width, no inter-instruction resource contention beyond issue width, no control flow, synthetic inputs, and a soft pressure target. Exact optimality is established only for graphs in the small size class.
