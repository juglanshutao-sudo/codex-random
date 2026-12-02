# P06 owner report

Source: roster.py (complete bounded DFS), verify.py (separate check), cli.py (repair/verify/export). Example: examples/club-week.json. User interface and rebuild commands: README.md. Source comparison/demand: docs/references.md. Protocol: docs/design.md.

Executed all five CLI commands in README, with evidence/ as destination prefix and --nodes 12 for cutoff. First solve 8753 nodes, [0,26]; absence with two pins 61 nodes, [1,28]; validator confirmed. Lock plus absence contradicted at root (1 node). Twelve-node cutoff returned unknown with a feasible [0,26]. Runtime Python 3.12.16. Ran python3 -m unittest -v; six passing tests including 90 exhaustive small-case comparisons, minute-accurate overnight rest, budget with/without incumbent, capacity, qualification and locks. Raw outputs: evidence/{week,illness,conflict,cutoff}, evidence/v{0-red,0-green,1-tests}.txt.

No external solver, services, fake data claims, GUI, or collection of personnel records. Example people and schedules are synthetic. Exponential complexity and fixed-offset civil timestamps limit scope. V2 awaits independent review. Proposed V3 improves the admissible fairness bound and measures proof effort; see docs/iterations.md.
