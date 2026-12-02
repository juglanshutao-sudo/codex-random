# Iteration record

## V0 · adjacent-route spike

Goal: test whether a whole-person transfer along the two published boundary entries always suffices. After freezing PREREGISTRATION.md, implemented an independent sort of all exact squared priorities and enumerated physical transfers. Command: `python spike.py`. The first finite, distinct-boundary counterexample was (2, 4, 4), five seats. Moving two from C to B succeeds; one from B to A also succeeds. Raw zero-indexed output is in evidence/v0.txt. This refuted the shortcut on a small case, but the spike lacked population-file input, a minimality certificate, census validation and broad coverage. V1 addresses those gaps.

## V1 · full audit and frozen matrix

Implemented end-to-end CSV auditing, exact heap allocation, three monotone crossover comparisons per route, independent frontier certification at the lower endpoint, routed CSV export, one-sided additions and an exhaustive re-sort oracle. Verified 50 state allocations, all 395 published priority positions and the 20-person conserving transfer on the official table. Ran the 29,898-case preregistered matrix: zero oracle mismatches; 454 finite shortcut overestimates on distinct boundaries in the grid. Recomputed 384 tiny allocations with all legal pair routes in unit tests. Saved real CLI, oracle and test output; rendered and inspected the figure. Scope remains single-route transfers with a fixed row-based tie rule. No preregistered case was dropped.

## V2 · certificate and output scaling

The literature reviewer distinguished route counts from output ledger length. The lead reran three-state examples for house sizes 5, 50 and 500: routes remained 6 while the ledger grew to 2, 47 and 497 rows. The README now gives both output sizes separately. The saved Census results are unaffected.

## V3 · verify a saved result independently of the optimizing solver

A recipient can now validate a saved transfer-radius JSON using only integer populations, seat-frontier inequalities and deterministic row-based tie order. The checker tests every lower-bound route and the claimed upper-bound seat changes, without calling the original allocation/threshold methods. Tests reject forged larger/null/boolean radii and falsified seat changes. The independent path verified the official 20-person radius on 2,450 directions.
