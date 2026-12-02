# Development log

## V0 — Can a conflict be traced to the exact row?

A four-event fixture places a three-edge contradiction in a component disconnected from the desk. Two cutoffs share endpoints. Predecessors retain the input ID and bound side. Run `python3 evidence/probe.py`; the archived output is v0-cycle.json. The selected cutoff is 4, the other two weights are −3 and −2, and their sum is −1. The loose parallel cutoff is absent. Remaining work at this point was feasible schedules, tight windows and a second implementation for checking a returned report.

## V1 — End-to-end solver and separate checker

Added the solve/verify CLI, bounded and open windows, a public release-calendar importer, examples and strict JSON validation. `./demo.sh` re-imported the source dates and verified all three reports (v1-demo.txt). `python3 -m unittest discover -s tests -v` passed six tests including all 160 exhaustively enumerated bounded networks (137 feasible and 23 infeasible, v1-tests.txt). Unconnected, one-sided, self-contradictory, parallel-edge and damaged-certificate cases are covered. The release-calendar result places final on day 91. The verifier is a separate implementation of the math and shares only JSON grammar with the solver. Independent V1 review pending. Outstanding comparison gap: a finite deadline has a number, but its causal path is not visible.

## V2 — Explain the bound on demand

The independent review of 669c736af2abf3d3a4b1e8ce3b0ff4ae359eea73 requested auditable endpoint paths and corrected multigraph complexity. Added `explain NETWORK EVENT min|max`, maintaining predecessor edges during the same signed shortest-path calculation. Finite paths retain original row IDs and sides. Unbounded answers give a closed cut and a feasible base schedule. The independent replay checks each edge, orientation and signed sum. At this stage finite optimality was independently recomputed by dynamic programming. Corrected preprocessing and lazy heap costs. Running `python3 -B timewitness.py explain examples/press.json proof max` gave print-cutoff.max then plate-change.min and 9 − 3 = 6, confirmed by the verifier (v2-proof-trace.txt). All six V1 tests passed. Remaining gap: hand checking the path proves a bound, but hand checking *tightness* also requires exhibiting a schedule attaining it.

## V3 — Show that each bound is attainable

Added an endpoint-specific legal schedule to a finite explanation. The reduced shortest distances capped at the requested endpoint's reduced distance yield a feasible shift of the existing schedule. Undoing the potential transform puts the queried event on the claimed endpoint. A reviewer can now establish tightness in one linear replay by checking each source constraint and summing the labelled path, without an additional optimization. In the unreachable case the verifier checks an explicit cut, allowing arbitrary shifts outside it. The parallel-rule example reconstructs both sides: proof has [−1, 9], shared-endpoint loose rules are excluded, and two different schedules attain the endpoints. The origin path is empty and the isolated and one-sided examples yield shiftable cuts.

`sh demo.sh` verified the three original cases and five endpoint explanations (v3-demo.txt). `python3 -B -m unittest discover -s tests -v` passed 11 tests (v3-tests.txt). All 1,096 finite endpoints on the 137 feasible oracle networks had an attaining schedule in the enumerated solution set. Tests also alter sides, direction, parallel labels, totals, targets, feasible schedules, cut closure and cut membership, and apply shifts of 10⁸⁰ ticks to unbounded events. The compare-and-replay coverage applies to integer simple temporal networks. Resource and alternative-order modeling remain outside the implemented input grammar.

[Independent V1 review](../reviews/ordinary.md)
