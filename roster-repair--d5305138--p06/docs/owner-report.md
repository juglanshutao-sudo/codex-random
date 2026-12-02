# P06 owner report

Source: roster.py (complete bounded DFS), verify.py (separate check), cli.py (repair/verify/export). Example: examples/club-week.json. User interface and rebuild commands: README.md. Source comparison/demand: docs/references.md. Protocol: docs/design.md.

Executed all five CLI commands in README, with evidence/ as destination prefix and --nodes 12 for cutoff. First solve 8753 nodes, [0,26]; absence with two pins 61 nodes, [1,28]; validator confirmed. Lock plus absence contradicted at root (1 node). Twelve-node cutoff returned unknown with a feasible [0,26]. Runtime Python 3.12.16. Ran python3 -m unittest -v; six passing tests including 90 exhaustive small-case comparisons, minute-accurate overnight rest, budget with/without incumbent, capacity, qualification and locks. Raw outputs: evidence/{week,illness,conflict,cutoff}, evidence/v{0-red,0-green,1-tests}.txt.

No external solver, services, fake data claims, GUI, or collection of personnel records. Example people and schedules are synthetic. Exponential complexity and fixed-offset civil timestamps limit scope. V2 awaits independent review. Proposed V3 improves the admissible fairness bound and measures proof effort; see docs/iterations.md.

## V3 final candidate

Independent V1 operations review was a pass, with no corrective V2 changes required (docs/reviews/ops-v1.md). Archived the exact V1 engine as experiments/v1_baseline.py and preserved original evidence. New code: relaxation.py and roster.py; experiments/prefix_oracle.py contains no production imports. experiments/validate_bounds.py drives the independent oracle and separately calls the production bound under test.

Ran python3 -m unittest -v: 9/9. Ran python3 experiments/validate_bounds.py: 101 instances, 62 feasible and 39 infeasible. All 1,228 completable prefixes had both bound components at or below their exact optimum; of 377 legal but incompletable prefixes, early checks caught 339. Remaining 38 were safely left to search. Priority witness [0,16] preserved. Candidate union checks do not test all Hall subsets, and future rest/streak interactions are relaxed. Both facts can weaken pruning but cannot discard feasible optima.

Ran python3 experiments/benchmark.py: three measured wall times per engine per case, identical deterministic branching and 12000-node limit. Original week 8753→26 nodes, partial-published repair 1548→23. Negative cases: simple sickness repair 61→23 but median 0.20→0.66 ms; contradictory pin and single seat no node reduction. Exploratory ten-day fixture V1 returned unknown with [1,100] at 12000; V3 proved [1,100] in 51. Raw outcomes and machine-local timing samples in evidence/v3/bench.json. This measures synthetic scenarios; scaling guarantees remain exponential.

Ran exported CLI solves from examples/club-week.json; passed its next-session.json to a second run with Jo absent for tech-4 and desk-1/tech-1 pinned. Impact shows tech-4 moved to Kai, nine unchanged. Reopened illness/session.json: result.json and schedule.csv byte-identical (cmp). Both illness and twelve-node unknown incumbent passed cli.py verify. Locked-absent case returns infeasible with exclusions. Ran and verified examples/ten-day-repair.json. See evidence/v3/{week,illness,reopened,cutoff,conflict,ten-day}/. Full unit and prefix checks in evidence/v3/tests.txt and prefix-oracle.json. Pending independent final V3 review.
