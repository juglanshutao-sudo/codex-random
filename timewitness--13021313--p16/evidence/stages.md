# Development log

## V0 — Can a conflict be traced to the exact row?

A four-event fixture places a three-edge contradiction in a component disconnected from the desk. Two cutoffs share endpoints. Predecessors retain the input ID and bound side. Run `python3 evidence/probe.py`; the archived output is v0-cycle.json. The selected cutoff is 4, the other two weights are −3 and −2, and their sum is −1. The loose parallel cutoff is absent. Remaining work at this point was feasible schedules, tight windows and a second implementation for checking a returned report.

## V1 — End-to-end solver and separate checker

Added the solve/verify CLI, bounded and open windows, a public release-calendar importer, examples and strict JSON validation. `./demo.sh` re-imported the source dates and verified all three reports (v1-demo.txt). `python3 -m unittest discover -s tests -v` passed six tests including all 160 exhaustively enumerated bounded networks (137 feasible and 23 infeasible, v1-tests.txt). Unconnected, one-sided, self-contradictory, parallel-edge and damaged-certificate cases are covered. The release-calendar result places final on day 91. The verifier is a separate implementation of the math and shares only JSON grammar with the solver. Independent V1 review pending. Outstanding comparison gap: a finite deadline has a number, but its causal path is not visible.
